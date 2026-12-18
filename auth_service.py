"""Password hashing helpers retained for the hosted Book Manager API.

The desktop application authenticates through ApiAuthService and the
FastAPI server. The server stores accounts, sessions, and books in Neon
PostgreSQL. This module provides PBKDF2 hashing helpers; it does not
configure or send email.
"""

import os
import re
import sqlite3
import hashlib
import hmac
import secrets
import logging
from datetime import datetime, timedelta
from typing import Optional, Dict, Any

from database import DB_NAME, _get_app_data_dir

logger = logging.getLogger("book_manager")

# ============================================================
# Password hashing — stdlib only, no extra dependency
# ============================================================

_PBKDF2_ITERATIONS = 200_000
_HASH_ALGO = "pbkdf2_sha256"


def _hash_password(password: str, salt: Optional[bytes] = None) -> str:
    if salt is None:
        salt = secrets.token_bytes(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, _PBKDF2_ITERATIONS)
    # Tagged format: algo$iterations$salt$hash — so a future change to
    # the algorithm or iteration count never breaks verification of
    # passwords hashed under the old settings (each stored hash carries
    # the exact parameters it was created with).
    return f"{_HASH_ALGO}${_PBKDF2_ITERATIONS}${salt.hex()}${dk.hex()}"


def _verify_password(password: str, stored: str) -> bool:
    parts = stored.split("$")
    try:
        if len(parts) == 4:
            algo, iterations_str, salt_hex, hash_hex = parts
            if algo != _HASH_ALGO:
                return False
            iterations = int(iterations_str)
        elif len(parts) == 2:
            # Legacy format from before the algo/iteration tag was added
            # (salt$hash, always at the iteration count hardcoded then).
            # Keeping this branch means every account created before this
            # change still logs in correctly — nothing needs re-hashing.
            salt_hex, hash_hex = parts
            iterations = _PBKDF2_ITERATIONS
        else:
            return False
        salt = bytes.fromhex(salt_hex)
        dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
        return hmac.compare_digest(dk.hex(), hash_hex)
    except (ValueError, TypeError):
        return False


EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _gen_code() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"


def _connect():
    return sqlite3.connect(DB_NAME)


def init_auth_db() -> None:
    """Creates the `users` and `sessions` tables if they don't exist yet.
    Lives in the same physical database file as books.db, but in totally
    separate tables — the existing `books` table/schema is never touched
    here."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            username TEXT,
            password_hash TEXT NOT NULL,
            is_verified INTEGER NOT NULL DEFAULT 0,
            verification_code TEXT,
            verification_expires TEXT,
            reset_code TEXT,
            reset_expires TEXT,
            created_at TEXT
        )
        """
    )
    # Migrate any users table created before reset_code/reset_expires
    # existed, so existing accounts keep working with the new
    # forgot-password flow without losing anything.
    cur.execute("PRAGMA table_info(users)")
    existing_columns = {row[1] for row in cur.fetchall()}
    for column_name in ("reset_code", "reset_expires"):
        if column_name not in existing_columns:
            cur.execute(f"ALTER TABLE users ADD COLUMN {column_name} TEXT")

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS sessions (
            token TEXT PRIMARY KEY,
            email TEXT NOT NULL,
            created_at TEXT,
            expires_at TEXT
        )
        """
    )
    conn.commit()
    conn.close()


_SESSION_TTL_DAYS = 30


def _create_session(email: str) -> str:
    token = secrets.token_urlsafe(32)
    now = datetime.now()
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO sessions (token, email, created_at, expires_at) VALUES (?, ?, ?, ?)",
        (token, email, now.isoformat(), (now + timedelta(days=_SESSION_TTL_DAYS)).isoformat()),
    )
    conn.commit()
    conn.close()
    return token


def get_user_by_session(token: str) -> Optional[Dict[str, Any]]:
    """The ONLY correct way to restore a saved session — a bare email is
    never proof of identity (anyone could type any email into settings.json
    and be treated as that user). This checks a real, unguessable,
    server-issued token against the sessions table, and that it hasn't
    expired."""
    token = (token or "").strip()
    if not token:
        return None
    conn = _connect()
    cur = conn.cursor()
    cur.execute("SELECT email, expires_at FROM sessions WHERE token=?", (token,))
    row = cur.fetchone()
    if not row:
        conn.close()
        return None
    email, expires_at = row
    try:
        if expires_at and datetime.now() > datetime.fromisoformat(expires_at):
            cur.execute("DELETE FROM sessions WHERE token=?", (token,))
            conn.commit()
            conn.close()
            return None
    except ValueError:
        pass
    cur.execute("SELECT username, is_verified FROM users WHERE email=?", (email,))
    user_row = cur.fetchone()
    conn.close()
    if not user_row or not user_row[1]:
        return None
    return {"email": email, "username": user_row[0]}


def invalidate_session(token: str) -> None:
    token = (token or "").strip()
    if not token:
        return
    conn = _connect()
    cur = conn.cursor()
    cur.execute("DELETE FROM sessions WHERE token=?", (token,))
    conn.commit()
    conn.close()


class AuthResult:
    """Simple result object so UI/main.py code can check `.ok` and read
    `.message` / `.user` without needing exception handling."""

    def __init__(
        self,
        ok: bool,
        message: str = "",
        user: Optional[Dict[str, Any]] = None,
        needs_verification: bool = False,
        session_token: Optional[str] = None,
    ):
        self.ok = ok
        self.message = message
        self.user = user
        self.needs_verification = needs_verification
        # A real, server-issued session credential — see the `sessions`
        # table below. NEVER trust a bare email as proof of identity;
        # every authenticated action after login must present this
        # token instead (that used to not be true — see get_verified_user
        # docstring for what that let anyone do).
        self.session_token = session_token


class LocalAuthService:
    """
    Local (sqlite-backed) authentication.

    Implements the interface a future `ApiAuthService` (talking to your
    FastAPI backend) should also implement: signup, login, verify_email,
    resend_verification_code, get_user_by_session, forgot_password,
    reset_password, logout.
    """

    def __init__(self):
        init_auth_db()

    # ---------------- signup / verification ----------------

    def signup(self, email: str, username: str, password: str, confirm_password: str) -> AuthResult:
        email = (email or "").strip().lower()
        username = (username or "").strip()

        if not email or not EMAIL_RE.match(email):
            return AuthResult(False, "لطفاً یک ایمیل معتبر وارد کنید")
        if not username:
            return AuthResult(False, "لطفاً نام کاربری خود را وارد کنید")
        if not password or len(password) < 6:
            return AuthResult(False, "رمز عبور باید حداقل ۶ کاراکتر باشد")
        if password != confirm_password:
            return AuthResult(False, "رمز عبور و تکرار آن با هم مطابقت ندارند")

        conn = _connect()
        cur = conn.cursor()
        cur.execute("SELECT id, is_verified FROM users WHERE email=?", (email,))
        existing = cur.fetchone()

        code = _gen_code()
        expires = (datetime.now() + timedelta(minutes=15)).isoformat()
        pw_hash = _hash_password(password)

        if existing and existing[1]:
            # Account already exists and is verified. Do NOT reveal that
            # via the API response — that's exactly the email-enumeration
            # channel that let anyone probe which emails have accounts.
            # Return the EXACT SAME response (message included) a
            # brand-new signup gets — any wording difference at all is
            # itself a side channel.
            conn.close()
            return AuthResult(
                True,
                "کد تایید ۶ رقمی برای ایمیل شما ارسال شد",
                user={"email": email, "username": username},
            )

        if existing:
            # Account exists but was never verified — refresh it with the
            # newly submitted details and issue a fresh code. Not an
            # enumeration risk: an unverified signup is indistinguishable
            # from a brand-new one from the outside.
            cur.execute(
                "UPDATE users SET username=?, password_hash=?, verification_code=?, verification_expires=? WHERE email=?",
                (username, pw_hash, code, expires, email),
            )
        else:
            cur.execute(
                """INSERT INTO users
                   (email, username, password_hash, is_verified, verification_code, verification_expires, created_at)
                   VALUES (?, ?, ?, 0, ?, ?, ?)""",
                (email, username, pw_hash, code, expires, datetime.now().isoformat()),
            )
        conn.commit()
        conn.close()

        _send_email_in_background(email, code)

        return AuthResult(
            True,
            "کد تایید ۶ رقمی برای ایمیل شما ارسال شد",
            user={"email": email, "username": username},
        )

    def verify_email(self, email: str, code: str) -> AuthResult:
        email = (email or "").strip().lower()
        code = (code or "").strip()

        conn = _connect()
        cur = conn.cursor()
        cur.execute(
            "SELECT verification_code, verification_expires, is_verified FROM users WHERE email=?",
            (email,),
        )
        row = cur.fetchone()
        if not row:
            conn.close()
            return AuthResult(False, "حسابی با این ایمیل پیدا نشد")

        stored_code, expires, is_verified = row
        if is_verified:
            conn.close()
            return AuthResult(True, "این ایمیل قبلاً تایید شده است")

        if not code or not stored_code or code != stored_code:
            conn.close()
            return AuthResult(False, "کد وارد شده صحیح نیست")

        if expires:
            try:
                if datetime.now() > datetime.fromisoformat(expires):
                    conn.close()
                    return AuthResult(False, "کد منقضی شده است. کد جدید درخواست کنید")
            except ValueError:
                pass

        cur.execute("UPDATE users SET is_verified=1, verification_code=NULL WHERE email=?", (email,))
        conn.commit()
        conn.close()
        return AuthResult(True, "ایمیل شما با موفقیت تایید شد")

    def resend_verification_code(self, email: str) -> AuthResult:
        email = (email or "").strip().lower()

        conn = _connect()
        cur = conn.cursor()
        cur.execute("SELECT is_verified FROM users WHERE email=?", (email,))
        row = cur.fetchone()
        if not row:
            conn.close()
            return AuthResult(False, "حسابی با این ایمیل پیدا نشد")
        if row[0]:
            conn.close()
            return AuthResult(False, "این ایمیل قبلاً تایید شده است")

        code = _gen_code()
        expires = (datetime.now() + timedelta(minutes=15)).isoformat()
        cur.execute(
            "UPDATE users SET verification_code=?, verification_expires=? WHERE email=?",
            (code, expires, email),
        )
        conn.commit()
        conn.close()

        _send_email_in_background(email, code)

        return AuthResult(True, "کد جدید برای ایمیل شما ارسال شد")

    # ---------------- login / session ----------------

    def login(self, email: str, password: str) -> AuthResult:
        email = (email or "").strip().lower()
        if not email or not password:
            return AuthResult(False, "لطفاً ایمیل و رمز عبور را وارد کنید")

        conn = _connect()
        cur = conn.cursor()
        cur.execute("SELECT username, password_hash, is_verified FROM users WHERE email=?", (email,))
        row = cur.fetchone()
        conn.close()

        if not row:
            return AuthResult(False, "ایمیل یا رمز عبور اشتباه است")

        username, pw_hash, is_verified = row
        if not _verify_password(password, pw_hash):
            return AuthResult(False, "ایمیل یا رمز عبور اشتباه است")

        if not is_verified:
            return AuthResult(
                False,
                "ابتدا باید ایمیل خود را تایید کنید",
                user={"email": email, "username": username},
                needs_verification=True,
            )

        token = _create_session(email)
        return AuthResult(True, "ورود موفقیت‌آمیز بود", user={"email": email, "username": username}, session_token=token)

    def change_password(self, email: str, current_password: str, new_password: str) -> AuthResult:
        """Verify the current password, then store a hash of the new one."""
        email = (email or "").strip().lower()
        if not current_password or not new_password:
            return AuthResult(False, "لطفاً همه فیلدها را پر کنید")
        if len(new_password) < 6:
            return AuthResult(False, "رمز عبور جدید باید حداقل 6 کاراکتر باشد")

        conn = _connect()
        cur = conn.cursor()
        cur.execute("SELECT password_hash FROM users WHERE email=?", (email,))
        row = cur.fetchone()
        if not row:
            conn.close()
            return AuthResult(False, "کاربر یافت نشد")

        if not _verify_password(current_password, row[0]):
            conn.close()
            return AuthResult(False, "رمز عبور فعلی اشتباه است")

        new_hash = _hash_password(new_password)
        cur.execute("UPDATE users SET password_hash=? WHERE email=?", (new_hash, email))
        conn.commit()
        conn.close()
        return AuthResult(True, "رمز عبور با موفقیت تغییر کرد")

    def get_verified_user(self, email: str) -> Optional[Dict[str, Any]]:
        """DEPRECATED — trusts a bare email as proof of identity, which is
        exactly what let anyone impersonate anyone by editing settings.json.
        Kept only so old callers fail loudly instead of silently trusting
        input; use get_user_by_session(token) instead."""
        raise NotImplementedError(
            "get_verified_user(email) is insecure and has been removed — "
            "use get_user_by_session(token) with a real session token instead."
        )

    def get_user_by_session(self, token: str) -> Optional[Dict[str, Any]]:
        return get_user_by_session(token)

    def forgot_password(self, email: str) -> AuthResult:
        """Sends a password-reset code, reusing the same code/expiry
        pattern as email verification. Deliberately returns the same
        generic message whether or not the account exists, to avoid
        another email-enumeration channel."""
        email = (email or "").strip().lower()
        generic_ok = AuthResult(True, "اگر این ایمیل معتبر باشد، کد بازیابی رمز عبور برایش ارسال می‌شود")
        if not email or not EMAIL_RE.match(email):
            return generic_ok

        conn = _connect()
        cur = conn.cursor()
        cur.execute("SELECT is_verified FROM users WHERE email=?", (email,))
        row = cur.fetchone()
        if not row or not row[0]:
            conn.close()
            return generic_ok

        code = _gen_code()
        expires = (datetime.now() + timedelta(minutes=15)).isoformat()
        cur.execute("UPDATE users SET reset_code=?, reset_expires=? WHERE email=?", (code, expires, email))
        conn.commit()
        conn.close()

        _send_email_in_background(email, code)
        return generic_ok

    def reset_password(self, email: str, code: str, new_password: str) -> AuthResult:
        email = (email or "").strip().lower()
        code = (code or "").strip()
        if not new_password or len(new_password) < 6:
            return AuthResult(False, "رمز عبور جدید باید حداقل ۶ کاراکتر باشد")

        conn = _connect()
        cur = conn.cursor()
        cur.execute("SELECT reset_code, reset_expires FROM users WHERE email=?", (email,))
        row = cur.fetchone()
        if not row:
            conn.close()
            return AuthResult(False, "کد بازیابی صحیح نیست یا منقضی شده است")

        stored_code, expires = row
        if not code or not stored_code or code != stored_code:
            conn.close()
            return AuthResult(False, "کد بازیابی صحیح نیست یا منقضی شده است")
        try:
            if expires and datetime.now() > datetime.fromisoformat(expires):
                conn.close()
                return AuthResult(False, "کد بازیابی صحیح نیست یا منقضی شده است")
        except ValueError:
            pass

        new_hash = _hash_password(new_password)
        cur.execute("UPDATE users SET password_hash=?, reset_code=NULL, reset_expires=NULL WHERE email=?", (new_hash, email))
        conn.commit()
        conn.close()
        return AuthResult(True, "رمز عبور با موفقیت بازیابی شد. اکنون وارد شوید")

    def logout(self, token: Optional[str] = None) -> None:
        """Invalidates the session server-side (in addition to main.py
        clearing the saved token from settings.json)."""
        if token:
            invalidate_session(token)


# Swap point for the future FastAPI-backed implementation — see the
# module docstring at the top of this file.
auth_service = LocalAuthService()
