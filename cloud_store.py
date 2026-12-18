"""PostgreSQL storage for the hosted Book Manager API (Neon compatible)."""
import os, secrets, datetime, re
import psycopg
from psycopg.rows import dict_row
from auth_service import _hash_password, _verify_password, AuthResult, EMAIL_RE

DATABASE_URL = os.environ.get("DATABASE_URL", "").strip()

def _connect():
    if not DATABASE_URL:
        raise RuntimeError("DATABASE_URL is not configured. Add your Neon PostgreSQL connection string to the server environment.")
    return psycopg.connect(DATABASE_URL, row_factory=dict_row, connect_timeout=10, sslmode="require")

def init_db():
    with _connect() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS users (
            id BIGSERIAL PRIMARY KEY, email TEXT UNIQUE NOT NULL, username TEXT NOT NULL,
            password_hash TEXT NOT NULL, is_verified BOOLEAN NOT NULL DEFAULT FALSE,
            verification_code TEXT, verification_expires TIMESTAMPTZ,
            reset_code TEXT, reset_expires TIMESTAMPTZ, created_at TIMESTAMPTZ NOT NULL DEFAULT NOW())""")
        c.execute("""CREATE TABLE IF NOT EXISTS sessions (
            token TEXT PRIMARY KEY, email TEXT NOT NULL REFERENCES users(email) ON DELETE CASCADE,
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(), expires_at TIMESTAMPTZ NOT NULL)""")
        c.execute("""CREATE TABLE IF NOT EXISTS books (
            id BIGSERIAL PRIMARY KEY, owner_email TEXT NOT NULL REFERENCES users(email) ON DELETE CASCADE,
            title TEXT NOT NULL DEFAULT '', author TEXT NOT NULL DEFAULT '', pages INTEGER DEFAULT 0,
            status TEXT DEFAULT '', rating DOUBLE PRECISION DEFAULT 0, category TEXT DEFAULT '',
            progress INTEGER DEFAULT 0, start_date TEXT DEFAULT '', end_date TEXT DEFAULT '', notes TEXT DEFAULT '',
            cover_path TEXT DEFAULT '', translator TEXT DEFAULT '', publisher TEXT DEFAULT '',
            publish_date TEXT DEFAULT '', print_edition TEXT DEFAULT '', is_public BOOLEAN NOT NULL DEFAULT FALSE,
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW())""")
        # Backward-compatible migration: accounts created by the previous
        # email-verification flow are now active because this build does not
        # use email delivery or verification codes.
        c.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS is_verified BOOLEAN NOT NULL DEFAULT TRUE")
        c.execute("UPDATE users SET is_verified=TRUE WHERE is_verified=FALSE")
        c.execute("CREATE INDEX IF NOT EXISTS idx_books_owner ON books(owner_email)")
        c.execute("CREATE INDEX IF NOT EXISTS idx_books_public ON books(is_public)")

def _user(email):
    return {"email": email, "username": ""}

def signup(email, username, password, confirm):
    """Create an immediately usable password account; no email is sent."""
    email = (email or '').strip().lower()
    username = (username or '').strip()
    if not EMAIL_RE.match(email):
        return AuthResult(False, "لطفاً یک ایمیل معتبر وارد کنید")
    if not username:
        return AuthResult(False, "لطفاً نام کاربری خود را وارد کنید")
    if len(password or '') < 8:
        return AuthResult(False, "رمز عبور باید حداقل ۸ کاراکتر باشد")
    if password != confirm:
        return AuthResult(False, "رمز عبور و تکرار آن با هم مطابقت ندارند")
    try:
        with _connect() as c:
            c.execute(
                "INSERT INTO users(email,username,password_hash,is_verified) VALUES(%s,%s,%s,TRUE)",
                (email, username, _hash_password(password)),
            )
    except psycopg.errors.UniqueViolation:
        return AuthResult(False, "این ایمیل قبلاً حساب کاربری دارد. وارد شوید.")
    return AuthResult(True, "حساب ساخته شد. اکنون وارد شوید.", user={"email": email, "username": username})


def verify_email(email, code):
    # Kept only for compatibility with older clients. Verification is disabled.
    return AuthResult(False, "تایید ایمیل در این نسخه غیرفعال است")


def resend(email):
    return AuthResult(False, "ارسال ایمیل در این نسخه غیرفعال است")


def login(email, password):
    email = (email or '').strip().lower()
    if not email or not password:
        return AuthResult(False, "ایمیل و رمز عبور را وارد کنید")
    with _connect() as c:
        row = c.execute("SELECT username,password_hash FROM users WHERE email=%s", (email,)).fetchone()
        if not row or not _verify_password(password, row['password_hash']):
            return AuthResult(False, "ایمیل یا رمز عبور اشتباه است")
        token = secrets.token_urlsafe(40)
        c.execute(
            "INSERT INTO sessions(token,email,expires_at) VALUES(%s,%s,%s)",
            (token, email, datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=30)),
        )
    return AuthResult(True, "ورود موفقیت‌آمیز بود", user={"email": email, "username": row['username']}, session_token=token)


def session_user(token):
    if not token: return None
    with _connect() as c:
        row=c.execute("SELECT u.email,u.username FROM sessions s JOIN users u ON u.email=s.email WHERE s.token=%s AND s.expires_at>NOW() AND u.is_verified=TRUE",(token,)).fetchone()
        return dict(row) if row else None

def logout(token):
    with _connect() as c: c.execute("DELETE FROM sessions WHERE token=%s",(token or '',))

def change_password(email,current,new):
    if len(new or '')<8: return AuthResult(False,"رمز عبور جدید باید حداقل ۸ کاراکتر باشد")
    with _connect() as c:
        row=c.execute("SELECT password_hash FROM users WHERE email=%s",(email.lower(),)).fetchone()
        if not row or not _verify_password(current or '',row['password_hash']): return AuthResult(False,"رمز عبور فعلی اشتباه است")
        c.execute("UPDATE users SET password_hash=%s WHERE email=%s",(_hash_password(new),email.lower()))
    return AuthResult(True,"رمز عبور با موفقیت تغییر کرد")

def forgot_password(email):
    return AuthResult(False, "بازیابی ایمیلی غیرفعال است. برای تغییر رمز وارد حساب شوید.")


def reset_password(email, code, new):
    return AuthResult(False, "بازیابی ایمیلی غیرفعال است. برای تغییر رمز وارد حساب شوید.")


BOOK_FIELDS=['title','author','pages','status','rating','category','progress','start_date','end_date','notes','cover_path','translator','publisher','publish_date','print_edition']
def _book(row):
    d=dict(row); d.pop('owner_email',None); d.pop('created_at',None); return d

def get_books(email):
    with _connect() as c: rows=c.execute("SELECT * FROM books WHERE owner_email=%s ORDER BY id",(email,)).fetchall()
    return [_book(r) for r in rows]
def search_books(email,q):
    with _connect() as c: rows=c.execute("SELECT * FROM books WHERE owner_email=%s AND (title ILIKE %s OR author ILIKE %s) ORDER BY id",(email,f'%{q}%',f'%{q}%')).fetchall()
    return [_book(r) for r in rows]
def add_book(email,b):
    vals=[b.get(k) for k in BOOK_FIELDS]; public=bool(b.get('is_public',False))
    with _connect() as c:
        row=c.execute(f"INSERT INTO books(owner_email,{','.join(BOOK_FIELDS)},is_public) VALUES(%s,{','.join(['%s']*len(BOOK_FIELDS))},%s) RETURNING id",[email,*vals,public]).fetchone()
    return row['id']
def update_book(email,bid,b):
    fields=[k for k in BOOK_FIELDS if k in b]; fields.append('is_public')
    vals=[b.get(k) for k in fields[:-1]]+[bool(b.get('is_public',False)),email,bid]
    with _connect() as c:
        cur=c.execute(f"UPDATE books SET {','.join(k+'=%s' for k in fields)} WHERE owner_email=%s AND id=%s",vals)
        return cur.rowcount>0
def delete_book(email,bid):
    with _connect() as c: cur=c.execute("DELETE FROM books WHERE owner_email=%s AND id=%s",(email,bid)); return cur.rowcount>0
def clear_books(email):
    with _connect() as c: cur=c.execute("DELETE FROM books WHERE owner_email=%s",(email,)); return cur.rowcount
def filter_books(email,filters):
    clauses=['owner_email=%s']; vals=[email]; q=(filters.get('query') or '').strip()
    if q:
        clauses.append('(title ILIKE %s OR author ILIKE %s OR translator ILIKE %s OR publisher ILIKE %s OR category ILIKE %s OR notes ILIKE %s)'); vals += [f'%{q}%']*6
    for field in ('status','category'):
        items=filters.get(field)
        if items: clauses.append(field+' = ANY(%s)'); vals.append(items)
    for field in ('author','translator','publisher'):
        if filters.get(field): clauses.append(field+' ILIKE %s'); vals.append('%'+filters[field]+'%')
    for field,op in [('min_rating','>='),('max_rating','<='),('min_pages','>='),('max_pages','<=')]:
        if filters.get(field) is not None: clauses.append(('rating' if 'rating' in field else 'pages')+op+'%s'); vals.append(filters[field])
    for field,op in [('start_date_from','>='),('start_date_to','<='),('end_date_from','>='),('end_date_to','<=')]:
        if filters.get(field): clauses.append(('start_date' if field.startswith('start') else 'end_date')+op+'%s'); vals.append(filters[field])
    allowed={'id','title','author','pages','rating','progress','start_date','end_date','category'}; sort=filters.get('sort_by','id'); sort=sort if sort in allowed else 'id'
    with _connect() as c: rows=c.execute('SELECT * FROM books WHERE '+' AND '.join(clauses)+f" ORDER BY {sort} {'DESC' if filters.get('sort_desc') else 'ASC'}",vals).fetchall()
    return [_book(r) for r in rows]
def facets(email):
    with _connect() as c:
        cats=c.execute("SELECT DISTINCT category FROM books WHERE owner_email=%s AND category<>'' ORDER BY category",(email,)).fetchall()
        stats=c.execute("SELECT DISTINCT status FROM books WHERE owner_email=%s AND status<>'' ORDER BY status",(email,)).fetchall()
    return {'categories':[r['category'] for r in cats],'statuses':[r['status'] for r in stats]}
def duplicates(email):
    books=get_books(email); groups={}
    for b in books:
        key=((b.get('title') or '').strip().lower(),(b.get('author') or '').strip().lower())
        if key[0]: groups.setdefault(key,[]).append(b)
    return [v for v in groups.values() if len(v)>1]
def public_books(q='',limit=100):
    # Never reveal the owner's email or their personal reading notes/progress.
    with _connect() as c:
        rows=c.execute("""SELECT b.id,b.title,b.author,b.pages,b.category,b.translator,
            b.publisher,b.publish_date,b.print_edition,u.username AS shared_by
            FROM books b JOIN users u ON u.email=b.owner_email
            WHERE b.is_public=TRUE AND (b.title ILIKE %s OR b.author ILIKE %s)
            ORDER BY b.created_at DESC LIMIT %s""",(f'%{q}%',f'%{q}%',limit)).fetchall()
    return [dict(r) for r in rows]
def copy_public_book(email,bid):
    # Copy bibliographic metadata only. Never copy the original owner's
    # private notes, rating, reading progress, dates, or local cover path.
    with _connect() as c:
        row=c.execute("SELECT * FROM books WHERE id=%s AND is_public=TRUE",(bid,)).fetchone()
        if not row: return False
        data=dict(row)
        public_fields=['title','author','pages','category','translator','publisher','publish_date','print_edition']
        vals=[data.get(k) for k in public_fields]
        c.execute(f"INSERT INTO books(owner_email,{','.join(public_fields)},is_public) VALUES(%s,{','.join(['%s']*len(public_fields))},FALSE)",[email,*vals])
        return True


def set_public_visibility(email, book_id, is_public):
    with _connect() as c:
        cur=c.execute("UPDATE books SET is_public=%s WHERE owner_email=%s AND id=%s",(bool(is_public),email,book_id))
        return cur.rowcount > 0
