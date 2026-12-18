from openpyxl import Workbook, load_workbook
from database import get_books, add_book
import os
from datetime import date, datetime


def _default_export_path(filename="books.xlsx") -> str:
    """Save into the user's Documents folder by default so the export
    doesn't depend on whatever directory the app happened to launch
    from (which may not be writable)."""
    docs = os.path.join(os.path.expanduser("~"), "Documents")
    os.makedirs(docs, exist_ok=True)
    return os.path.join(docs, filename)


def export_excel(filename="books.xlsx", *, get_books_fn=None) -> str:
    """Export all books to an Excel file. Returns the full path that was
    written to, so the caller can show it to the user."""
    # If a bare filename (no folder) was passed, resolve it into Documents.
    if not os.path.isabs(filename) and os.path.dirname(filename) == "":
        filename = _default_export_path(filename)

    wb = Workbook()
    ws = wb.active
    ws.title = "Books"

    ws.append([
        "ID",
        "Title",
        "Author",
        "Translator",
        "Publisher",
        "Pages",
        "Status",
        "Rating",
        "Progress",
        "Category",
        "Publish Date",
        "Print Edition",
        "Start Date",
        "End Date",
        "Notes"
    ])

    books = (get_books_fn or get_books)()

    for book in books:
        ws.append([
            book.get("id"),
            book.get("title"),
            book.get("author"),
            book.get("translator"),
            book.get("publisher"),
            book.get("pages"),
            book.get("status"),
            book.get("rating"),
            book.get("progress"),
            book.get("category"),
            book.get("publish_date"),
            book.get("print_edition"),
            book.get("start_date"),
            book.get("end_date"),
            book.get("notes"),
        ])

    wb.save(filename)
    return filename


def _excel_text(value) -> str:
    if value is None:
        return ""
    if isinstance(value, (datetime, date)):
        return value.strftime("%Y/%m/%d")
    return str(value)


def _excel_number(value, default=0, *, integer=False):
    if value is None or value == "":
        return default
    try:
        number = float(value)
        return int(number) if integer else number
    except (TypeError, ValueError):
        return default


def import_excel(filepath: str, *, add_book_fn=None) -> int:
    """Import books from an Excel file previously produced by
    export_excel (same column order). Skips the header row and any
    row without a title. Returns how many books were added."""
    wb = load_workbook(filepath, read_only=True)
    ws = wb.active

    added = 0
    add_book_record = add_book_fn or add_book
    try:
        for i, row in enumerate(ws.iter_rows(values_only=True)):
            if i == 0:
                continue  # header row
            if not row or len(row) < 2 or not row[1]:  # column B = Title
                continue
            def cell(index, default=None):
                return row[index] if index < len(row) and row[index] is not None else default

            book = {
                "title": _excel_text(cell(1)),
                "author": _excel_text(cell(2)),
                "translator": _excel_text(cell(3)),
                "publisher": _excel_text(cell(4)),
                "pages": _excel_number(cell(5), integer=True),
                "status": _excel_text(cell(6, "نخوانده")) or "نخوانده",
                "rating": _excel_number(cell(7)),
                "progress": _excel_number(cell(8), integer=True),
                "category": _excel_text(cell(9)),
                "publish_date": _excel_text(cell(10)),
                "print_edition": _excel_text(cell(11)),
                "start_date": _excel_text(cell(12)),
                "end_date": _excel_text(cell(13)),
                "notes": _excel_text(cell(14)),
            }
            add_book_record(book)
            added += 1

    finally:
        wb.close()

    return added
