import sqlite3
import os
import sys
import json
from typing import Optional, List, Dict, Any


def save_settings(settings: dict):
    """Save UI settings (e.g. chosen colors) to a JSON file in the app's
    data folder, so they persist across restarts."""
    path = os.path.join(_get_app_data_dir(), "settings.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(settings, f, ensure_ascii=False, indent=2)


def load_settings() -> dict:
    """Load previously saved UI settings. Returns {} if none saved yet."""
    path = os.path.join(_get_app_data_dir(), "settings.json")
    if not os.path.exists(path):
        return {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return {}


def _get_app_data_dir() -> str:
    """Return a writable folder for this app's data (the database file,
    book covers, settings, crash logs).

    This folder is placed right next to the program itself — next to
    main.py when run via run.bat/python, or next to the .exe when built —
    inside a "data" subfolder, so the database file is a real, visible
    file the user can find and back up, instead of being hidden away in
    an OS-level per-user folder.

    If that location isn't writable for some reason (e.g. the program is
    installed under Program Files without admin rights), this falls back
    to a per-user OS data folder so the app still works.
    """
    if getattr(sys, "frozen", False):
        # Running as a PyInstaller-built exe: sys.executable is the .exe
        # itself, so its folder is where the exe lives.
        base = os.path.dirname(sys.executable)
    else:
        # Running as a normal .py file (via run.bat / python main.py).
        base = os.path.dirname(os.path.abspath(__file__))

    app_dir = os.path.join(base, "data")

    try:
        os.makedirs(app_dir, exist_ok=True)
        # Confirm it's actually writable, not just creatable.
        probe = os.path.join(app_dir, ".write_test")
        with open(probe, "w") as f:
            f.write("ok")
        os.remove(probe)
        return app_dir
    except OSError:
        pass

    # Fallback: per-user OS data folder (only used if the app's own
    # folder isn't writable).
    if sys.platform == "win32":
        fallback_base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
    elif sys.platform == "darwin":
        fallback_base = os.path.expanduser("~/Library/Application Support")
    else:
        fallback_base = os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")

    fallback_dir = os.path.join(fallback_base, "BookManager")
    os.makedirs(fallback_dir, exist_ok=True)
    return fallback_dir


DB_NAME = os.path.join(_get_app_data_dir(), "books.db")


def connect():
    return sqlite3.connect(DB_NAME)


# Columns beyond the original set, added later. Kept in one place so
# init_db() can both create them fresh and migrate older database files
# that predate them, without duplicating the column list.
_NEW_COLUMNS = [
    ("translator", "TEXT"),      # مترجم
    ("publisher", "TEXT"),       # انتشارات
    ("publish_date", "TEXT"),    # تاریخ انتشار
    ("print_edition", "TEXT"),   # نوبت چاپ
]


def init_db():

    conn = connect()
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS books (
        id INTEGER PRIMARY KEY,
        title TEXT,
        author TEXT,
        pages INTEGER,
        status TEXT,
        rating INTEGER,
        category TEXT,
        progress INTEGER,
        start_date TEXT,
        end_date TEXT,
        notes TEXT,
        cover_path TEXT,
        translator TEXT,
        publisher TEXT,
        publish_date TEXT,
        print_edition TEXT
    )
    """)

    # If this is an existing database file created before the four
    # columns above existed, add whichever of them are missing so old
    # data keeps working without the user losing anything.
    cursor.execute("PRAGMA table_info(books)")
    existing_columns = {row[1] for row in cursor.fetchall()}
    for column_name, column_type in _NEW_COLUMNS:
        if column_name not in existing_columns:
            cursor.execute(f"ALTER TABLE books ADD COLUMN {column_name} {column_type}")

    conn.commit()
    conn.close()


def _renumber_ids(cursor):
    """Reassign book IDs to a clean 1..N sequence (in their existing
    order), closing any gap left by a deleted book. Safe to call inside
    the same transaction as a DELETE: since the new id for each row is
    always <= its current id, and rows are processed in ascending
    current-id order, no UPDATE can ever collide with another row's
    still-current id."""
    cursor.execute("SELECT id FROM books ORDER BY id")
    ids = [row[0] for row in cursor.fetchall()]
    for new_id, old_id in enumerate(ids, start=1):
        if new_id != old_id:
            cursor.execute("UPDATE books SET id=? WHERE id=?", (new_id, old_id))


def _row_to_book(row) -> dict:
    return {
        "id": row[0],
        "title": row[1],
        "author": row[2],
        "pages": row[3],
        "status": row[4],
        "rating": row[5],
        "category": row[6],
        "progress": row[7],
        "start_date": row[8],
        "end_date": row[9],
        "notes": row[10],
        "cover_path": row[11],
        "translator": (row[12] or "") if len(row) > 12 else "",
        "publisher": (row[13] or "") if len(row) > 13 else "",
        "publish_date": (row[14] or "") if len(row) > 14 else "",
        "print_edition": (row[15] or "") if len(row) > 15 else "",
    }


def add_book(book):

    conn = connect()
    cursor = conn.cursor()

    cursor.execute("""
    INSERT INTO books
    (
        title,
        author,
        pages,
        status,
        rating,
        category,
        progress,
        start_date,
        end_date,
        notes,
        cover_path,
        translator,
        publisher,
        publish_date,
        print_edition
    )
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """,
    (
        book["title"],
        book["author"],
        int(book["pages"]) if book["pages"] else 0,
        book["status"],
        float(book["rating"]) if book["rating"] else 0,
        book["category"],
        book["progress"],
        book["start_date"],
        book["end_date"],
        book["notes"],
        book.get("cover_path", ""),
        book.get("translator", ""),
        book.get("publisher", ""),
        book.get("publish_date", ""),
        book.get("print_edition", ""),
    ))

    conn.commit()
    conn.close()



def clear_all_books() -> int:
    """Delete every book from the library. Returns how many rows were
    removed, so the caller can confirm to the user what happened."""
    conn = connect()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM books")
    count = cursor.fetchone()[0]
    cursor.execute("DELETE FROM books")
    conn.commit()
    conn.close()
    return count


def get_books():

    conn = connect()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM books ORDER BY id")

    rows = cursor.fetchall()

    conn.close()

    return [_row_to_book(row) for row in rows]



def search_books(text):

    conn = connect()
    cursor = conn.cursor()

    cursor.execute("""
    SELECT * FROM books
    WHERE title LIKE ?
    OR author LIKE ?
    ORDER BY id
    """,
    (
        f"%{text}%",
        f"%{text}%"
    ))

    rows = cursor.fetchall()

    conn.close()

    return [_row_to_book(row) for row in rows]


# ------------------------------------------------------------------
# Smart search + advanced filtering
# ------------------------------------------------------------------
# One flexible entry point used by both the desktop app (via
# api_client.py -> server.py, or directly when running local-only) and
# the HTTP API. Every field is optional, so callers only send the
# filters they actually set.
_SORT_COLUMNS = {
    "id": "id",
    "title": "title",
    "author": "author",
    "pages": "pages",
    "rating": "rating",
    "progress": "progress",
    "start_date": "start_date",
    "end_date": "end_date",
    "category": "category",
}


def filter_books(
    query: str = "",
    status: Optional[List[str]] = None,
    category: Optional[List[str]] = None,
    author: str = "",
    translator: str = "",
    publisher: str = "",
    min_rating: Optional[float] = None,
    max_rating: Optional[float] = None,
    min_pages: Optional[int] = None,
    max_pages: Optional[int] = None,
    start_date_from: str = "",
    start_date_to: str = "",
    end_date_from: str = "",
    end_date_to: str = "",
    sort_by: str = "id",
    sort_desc: bool = False,
) -> List[Dict[str, Any]]:
    """Smart search + advanced filtering over the books table.

    `query` is a free-text search across title/author/translator/
    publisher/category/notes (a "smart search" — matches any of those
    fields instead of just title/author like the older search_books).
    Every other argument narrows the result set further; leave any of
    them empty/None to not filter on that field. Results are sorted by
    `sort_by` (must be one of _SORT_COLUMNS, falls back to "id").
    """
    conn = connect()
    cursor = conn.cursor()

    clauses = []
    params: List[Any] = []

    query = (query or "").strip()
    if query:
        like = f"%{query}%"
        clauses.append(
            "(title LIKE ? OR author LIKE ? OR translator LIKE ? OR "
            "publisher LIKE ? OR category LIKE ? OR notes LIKE ?)"
        )
        params.extend([like, like, like, like, like, like])

    if status:
        placeholders = ",".join("?" for _ in status)
        clauses.append(f"status IN ({placeholders})")
        params.extend(status)

    if category:
        placeholders = ",".join("?" for _ in category)
        clauses.append(f"category IN ({placeholders})")
        params.extend(category)

    if author:
        clauses.append("author LIKE ?")
        params.append(f"%{author}%")

    if translator:
        clauses.append("translator LIKE ?")
        params.append(f"%{translator}%")

    if publisher:
        clauses.append("publisher LIKE ?")
        params.append(f"%{publisher}%")

    if min_rating is not None:
        clauses.append("rating >= ?")
        params.append(min_rating)

    if max_rating is not None:
        clauses.append("rating <= ?")
        params.append(max_rating)

    if min_pages is not None:
        clauses.append("pages >= ?")
        params.append(min_pages)

    if max_pages is not None:
        clauses.append("pages <= ?")
        params.append(max_pages)

    if start_date_from:
        clauses.append("start_date >= ?")
        params.append(start_date_from)
    if start_date_to:
        clauses.append("start_date <= ?")
        params.append(start_date_to)
    if end_date_from:
        clauses.append("end_date >= ?")
        params.append(end_date_from)
    if end_date_to:
        clauses.append("end_date <= ?")
        params.append(end_date_to)

    sql = "SELECT * FROM books"
    if clauses:
        sql += " WHERE " + " AND ".join(clauses)

    sort_col = _SORT_COLUMNS.get(sort_by, "id")
    sql += f" ORDER BY {sort_col} {'DESC' if sort_desc else 'ASC'}"

    cursor.execute(sql, params)
    rows = cursor.fetchall()
    conn.close()

    return [_row_to_book(row) for row in rows]


def get_distinct_categories() -> List[str]:
    conn = connect()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT DISTINCT category FROM books WHERE category IS NOT NULL AND category != '' ORDER BY category"
    )
    values = [row[0] for row in cursor.fetchall()]
    conn.close()
    return values


def get_distinct_statuses() -> List[str]:
    conn = connect()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT DISTINCT status FROM books WHERE status IS NOT NULL AND status != '' ORDER BY status"
    )
    values = [row[0] for row in cursor.fetchall()]
    conn.close()
    return values


def find_duplicate_books() -> List[List[Dict[str, Any]]]:
    """Group books that look like duplicates of each other: same title
    AND author, case/whitespace-insensitive. Returns a list of groups
    (each group is a list of 2+ book dicts) — callers decide what to do
    with them (show a merge/delete UI, etc.)."""
    books = get_books()
    groups: Dict[tuple, List[Dict[str, Any]]] = {}
    for b in books:
        key = (
            (b.get("title") or "").strip().lower(),
            (b.get("author") or "").strip().lower(),
        )
        if not key[0]:
            continue
        groups.setdefault(key, []).append(b)
    return [g for g in groups.values() if len(g) > 1]



def delete_book(book_id):

    conn = connect()
    cursor = conn.cursor()

    cursor.execute(
        "DELETE FROM books WHERE id=?",
        (book_id,)
    )

    # Close the gap left behind so IDs stay a clean, consecutive
    # sequence (e.g. deleting book #2 out of 1,2,3 leaves 1,2 instead
    # of 1,3).
    _renumber_ids(cursor)

    conn.commit()
    conn.close()



def update_book(book):

    conn = connect()
    cursor = conn.cursor()

    cursor.execute("""
    UPDATE books
    SET
        title=?,
        author=?,
        pages=?,
        status=?,
        rating=?,
        category=?,
        progress=?,
        start_date=?,
        end_date=?,
        notes=?,
        cover_path=?,
        translator=?,
        publisher=?,
        publish_date=?,
        print_edition=?
    WHERE id=?
    """,
    (
        book["title"],
        book["author"],
        int(book["pages"]) if book["pages"] else 0,
        book["status"],
        float(book["rating"]) if book["rating"] else 0,
        book["category"],
        book["progress"],
        book["start_date"],
        book["end_date"],
        book["notes"],
        book.get("cover_path", ""),
        book.get("translator", ""),
        book.get("publisher", ""),
        book.get("publish_date", ""),
        book.get("print_edition", ""),
        book["id"]
    ))

    conn.commit()
    conn.close()
