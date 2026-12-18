"""
Book Manager API server.

This is the Client-Server piece requested: it takes the EXACT SAME
business logic that already existed in database.py and auth_service.py
(nothing in those two files was changed beyond auth_service.py's own
security fixes — see its module docstring) and exposes it over HTTP, so
any number of desktop clients can share one central set of data instead
of each having their own local books.db.

Run it with:
    uvicorn server:app --host 0.0.0.0 --port 8000

Then point the desktop app at it (see HOW_TO_RUN_SERVER.txt) with:
    API_BASE_URL=http://<server-ip>:8000

SECURITY NOTES (read this before exposing the server to the internet):
  - Set API_KEY (see below) — it now gates EVERY route, /auth/* included.
  - Login/signup/resend/forgot-password are rate-limited per IP+email,
    in-memory (see _RateLimiter below). That's a real but modest
    mitigation: it resets on restart and isn't shared across multiple
    server processes/instances. For serious abuse resistance behind a
    load balancer, put a proper rate limiter (e.g. Redis-backed) in
    front of this.
  - Sessions are real, random, server-issued tokens (see auth_service.py)
    — never a bare email — with a 30-day expiry, invalidated on logout.
"""

import hmac
import logging
import os
import sqlite3
import time
from collections import defaultdict, deque
from typing import Optional, List

from fastapi import FastAPI, HTTPException, Depends, Header, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse
from pydantic import BaseModel

# These imports are your existing files. The server just calls the same
# functions your desktop app used to call directly.
import database
import auth_service
import update_publisher
import cloud_store

# ------------------------------------------------------------------
# Logging — auth failures, unhandled errors, and publish events all
# land in one file so you can actually see what's going wrong/who's
# hammering the login endpoint, instead of it vanishing silently.
# ------------------------------------------------------------------
_log_path = os.path.join(database._get_app_data_dir(), "server.log")
logging.basicConfig(
    filename=_log_path,
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)
logger = logging.getLogger("book_manager")
# Also echo to console, since that's where most people will actually
# notice something during local testing / `uvicorn` foreground runs.
_console = logging.StreamHandler()
_console.setLevel(logging.INFO)
_console.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
logger.addHandler(_console)

app = FastAPI(title="Book Manager API")


@app.exception_handler(Exception)
async def _unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception(f"Unhandled exception on {request.method} {request.url.path}: {exc}")
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})


# ------------------------------------------------------------------
# CORS — lets clients connect from anywhere (any origin/IP/domain).
# Needed if you ever call this API from a browser-based client or a
# webview; plain desktop clients (requests/httpx) aren't affected by
# CORS at all, but this makes sure nothing is blocked either way.
#
# By default this allows every origin ("*"), which is fine for a
# small/private tool. If you want to restrict it to specific
# websites later, set the CORS_ORIGINS env var to a comma-separated
# list, e.g.:
#     CORS_ORIGINS=https://mybookapp.com,https://admin.mybookapp.com
# ------------------------------------------------------------------
_cors_origins_env = os.environ.get("CORS_ORIGINS", "*")
_allow_origins = (
    ["*"] if _cors_origins_env.strip() == "*"
    else [o.strip() for o in _cors_origins_env.split(",") if o.strip()]
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=_allow_origins,
    allow_credentials=False,  # must be False when allow_origins is "*"
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def _startup():
    cloud_store.init_db()

    # Password-based accounts: no email provider or verification service is used.

    if not os.environ.get("API_KEY"):
        logger.warning(
            "API_KEY is not set — every route (including all book data and "
            "auth) is reachable by anyone who can reach this server. Set "
            "API_KEY before exposing this to the internet."
        )
    if not os.environ.get("UPDATE_SIGNING_KEY"):
        logger.warning(
            "UPDATE_SIGNING_KEY is not set — published update manifests "
            "will be unsigned (see update_publisher.py)."
        )

    # Auto-publish anything already sitting in updates/incoming/ so a
    # build dropped there before the server was (re)started still goes
    # live immediately, without needing update_publisher.py run by hand.
    published = update_publisher.publish_pending()
    if published:
        logger.info(f"Published update versions on startup: {published}")


@app.get("/health")
def health():
    """Actually exercises the database instead of always saying ok —
    a server that can't reach/write its own DB is not healthy, even if
    the HTTP process itself is still up."""
    try:
        with cloud_store._connect() as conn:
            conn.execute("SELECT 1")
        return {"status": "ok", "db": True}
    except Exception as exc:
        logger.error(f"Health check failed: {exc}")
        return JSONResponse(status_code=503, content={"status": "error", "db": False})


# ------------------------------------------------------------------
# API key protection — applies to EVERY route below, /auth/* included.
#
# Once this server is reachable from "everywhere" (the whole
# internet), anyone with the URL can read/write your books, or hit
# your auth endpoints, unless something checks who's allowed in. To
# turn this on, set an API_KEY environment variable on the SERVER
# before starting it:
#
#     Windows (Command Prompt):  set API_KEY=some-long-random-value
#     Windows (PowerShell):      $env:API_KEY="some-long-random-value"
#
# Then every client must send that same value in an "X-API-Key" header
# (api_client.py / api_auth_service.py already do this automatically
# if you set API_KEY the same way on the client machine). If API_KEY
# is not set on the server, this check is skipped entirely, so
# existing setups keep working unchanged — but see the startup warning
# above.
# ------------------------------------------------------------------
_SERVER_API_KEY = os.environ.get("API_KEY")


def require_api_key(x_api_key: Optional[str] = Header(default=None)):
    if _SERVER_API_KEY:
        # hmac.compare_digest instead of `!=` — a plain string comparison
        # short-circuits on the first mismatched byte, which leaks (via
        # response-time differences) how many leading characters of a
        # guessed key were correct. compare_digest runs in constant time
        # regardless of where the mismatch is.
        provided = x_api_key or ""
        if not hmac.compare_digest(provided, _SERVER_API_KEY):
            raise HTTPException(status_code=401, detail="Missing or invalid API key")
    return True


def require_user(authorization: Optional[str] = Header(default=None), _auth: bool = Depends(require_api_key)):
    scheme, _, token = (authorization or "").partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise HTTPException(status_code=401, detail="Please log in")
    user = cloud_store.session_user(token)
    if not user:
        raise HTTPException(status_code=401, detail="Session expired. Please log in again")
    return user


# ------------------------------------------------------------------
# Rate limiting — simple in-memory sliding window, keyed by client IP
# + email, applied to login/signup/resend/forgot-password. Prevents
# casual brute-force and email-bombing without adding a dependency.
# LIMITATION: in-memory only — resets on restart, not shared across
# multiple server processes/instances. Fine for a single small
# deployment; swap for a Redis-backed limiter if you scale out.
# ------------------------------------------------------------------
_rate_buckets: dict = defaultdict(deque)
_RATE_LIMIT_WINDOW_SECONDS = 60
_RATE_LIMIT_MAX_REQUESTS = 5


def _check_rate_limit(key: str):
    now = time.time()
    bucket = _rate_buckets[key]
    while bucket and now - bucket[0] > _RATE_LIMIT_WINDOW_SECONDS:
        bucket.popleft()
    if len(bucket) >= _RATE_LIMIT_MAX_REQUESTS:
        logger.warning(f"Rate limit exceeded for {key}")
        raise HTTPException(status_code=429, detail="تعداد درخواست‌ها بیش از حد مجاز است. کمی صبر کنید")
    bucket.append(now)


def _client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


# ============================================================
# Books
# ============================================================

class Book(BaseModel):
    id: Optional[int] = None
    title: str = ""
    author: str = ""
    pages: Optional[int] = 0
    status: str = ""
    rating: Optional[float] = 0
    category: str = ""
    progress: Optional[int] = 0
    start_date: str = ""
    end_date: str = ""
    notes: str = ""
    cover_path: str = ""
    translator: str = ""
    publisher: str = ""
    publish_date: str = ""
    print_edition: str = ""
    is_public: bool = False


@app.get("/books")
def get_books(user: dict = Depends(require_user)):
    return cloud_store.get_books(user["email"])


@app.get("/books/search")
def search_books(q: str = "", user: dict = Depends(require_user)):
    return cloud_store.search_books(user["email"], q)


class BookFilterRequest(BaseModel):
    query: str = ""
    status: Optional[List[str]] = None
    category: Optional[List[str]] = None
    author: str = ""
    translator: str = ""
    publisher: str = ""
    min_rating: Optional[float] = None
    max_rating: Optional[float] = None
    min_pages: Optional[int] = None
    max_pages: Optional[int] = None
    start_date_from: str = ""
    start_date_to: str = ""
    end_date_from: str = ""
    end_date_to: str = ""
    sort_by: str = "id"
    sort_desc: bool = False


@app.post("/books/filter")
def filter_books(req: BookFilterRequest, user: dict = Depends(require_user)):
    return cloud_store.filter_books(user["email"], req.dict())


@app.get("/books/facets")
def book_facets(user: dict = Depends(require_user)):
    """Distinct categories/statuses currently in use, for populating
    filter dropdowns without shipping a hardcoded list."""
    return {
        "categories": cloud_store.facets(user["email"])["categories"],
        "statuses": cloud_store.facets(user["email"])["statuses"],
    }


@app.get("/books/duplicates")
def book_duplicates(user: dict = Depends(require_user)):
    return cloud_store.duplicates(user["email"])


@app.post("/books")
def add_book(book: Book, user: dict = Depends(require_user)):
    return {"ok": True, "id": cloud_store.add_book(user["email"], book.dict())}


@app.put("/books/{book_id}")
def update_book(book_id: int, book: Book, user: dict = Depends(require_user)):
    if not cloud_store.update_book(user["email"], book_id, book.dict()):
        raise HTTPException(status_code=404, detail="Book not found")
    return {"ok": True}


@app.delete("/books/{book_id}")
def delete_book(book_id: int, user: dict = Depends(require_user)):
    if not cloud_store.delete_book(user["email"], book_id):
        raise HTTPException(status_code=404, detail="Book not found")
    return {"ok": True}


class VisibilityRequest(BaseModel):
    is_public: bool


@app.patch("/books/{book_id}/visibility")
def set_book_visibility(book_id: int, req: VisibilityRequest, user: dict = Depends(require_user)):
    if not cloud_store.set_public_visibility(user["email"], book_id, req.is_public):
        raise HTTPException(status_code=404, detail="Book not found")
    return {"ok": True, "is_public": req.is_public}


@app.post("/books/clear")
def clear_books(user: dict = Depends(require_user)):
    """Deletes every book in one atomic operation. Deliberately NOT
    implemented client-side as 'fetch all books, then call DELETE on
    each one by one' — delete_book() renumbers remaining IDs after
    every single delete (see database.py), so looping over a list of
    IDs fetched once at the start deletes the wrong books partway
    through once enough of them shift. A single bulk operation sidesteps
    that entirely."""
    count = cloud_store.clear_books(user["email"])
    return {"ok": True, "deleted": count}


class PublicSearchRequest(BaseModel):
    q: str = ""
    limit: int = 50


@app.get("/public/books")
def discover_public_books(q: str = "", limit: int = 50, _auth: bool = Depends(require_api_key)):
    return cloud_store.public_books(q, max(1, min(limit, 100)))


@app.post("/public/books/{book_id}/copy")
def copy_public_book(book_id: int, user: dict = Depends(require_user)):
    if not cloud_store.copy_public_book(user["email"], book_id):
        raise HTTPException(status_code=404, detail="Public book not found")
    return {"ok": True}


# ============================================================
# Auth — every route requires the API key too (see require_api_key
# above): that key is an app-level gate (configured once by whoever
# runs the server, baked into every legitimate client), separate from
# per-user login. It stops the auth endpoints being open to the entire
# internet, same as /books/* already was.
# ============================================================

class SignupRequest(BaseModel):
    email: str
    username: str
    password: str
    confirm_password: str


class LoginRequest(BaseModel):
    email: str
    password: str


class VerifyRequest(BaseModel):
    email: str
    code: str


class ResendRequest(BaseModel):
    email: str


class ChangePasswordRequest(BaseModel):
    email: str
    current_password: str
    new_password: str


class SessionRequest(BaseModel):
    token: str


class LogoutRequest(BaseModel):
    token: str


class ForgotPasswordRequest(BaseModel):
    email: str


class ResetPasswordRequest(BaseModel):
    email: str
    code: str
    new_password: str


def _auth_result_to_dict(result):
    return {
        "ok": result.ok,
        "message": result.message,
        "user": result.user,
        "needs_verification": result.needs_verification,
        "session_token": result.session_token,
    }


@app.post("/auth/signup")
def signup(req: SignupRequest, request: Request, _auth: bool = Depends(require_api_key)):
    _check_rate_limit(f"signup:{_client_ip(request)}:{req.email.lower()}")
    result = cloud_store.signup(
        req.email, req.username, req.password, req.confirm_password
    )
    return _auth_result_to_dict(result)


@app.post("/auth/login")
def login(req: LoginRequest, request: Request, _auth: bool = Depends(require_api_key)):
    _check_rate_limit(f"login:{_client_ip(request)}:{req.email.lower()}")
    result = cloud_store.login(req.email, req.password)
    if not result.ok:
        logger.warning(f"Failed login attempt for {req.email} from {_client_ip(request)}")
    return _auth_result_to_dict(result)


@app.post("/auth/verify")
def disabled_verify():
    raise HTTPException(status_code=410, detail="Email verification and email password recovery are disabled. Use password login and authenticated password change.")

@app.post("/auth/resend")
def disabled_resend():
    raise HTTPException(status_code=410, detail="Email verification and email password recovery are disabled. Use password login and authenticated password change.")

@app.get("/auth/session")
def session_check(token: str, _auth: bool = Depends(require_api_key)):
    """Replaces the old /auth/verified-user?email=... endpoint, which
    trusted a bare email as proof of identity — anyone could restore
    ANY account's session just by knowing (or guessing) their email.
    This requires a real, unguessable, server-issued session token."""
    user = cloud_store.session_user(token)
    return {"user": user}


@app.post("/auth/logout")
def logout(req: LogoutRequest, _auth: bool = Depends(require_api_key)):
    cloud_store.logout(req.token)
    return {"ok": True}


@app.post("/auth/forgot-password")
def disabled_forgot_password():
    raise HTTPException(status_code=410, detail="Email verification and email password recovery are disabled. Use password login and authenticated password change.")

@app.post("/auth/reset-password")
def disabled_reset_password():
    raise HTTPException(status_code=410, detail="Email verification and email password recovery are disabled. Use password login and authenticated password change.")

@app.post("/auth/change-password")
def change_password(req: ChangePasswordRequest, user: dict = Depends(require_user)):
    if req.email.strip().lower() != user["email"].lower():
        raise HTTPException(status_code=403, detail="You can only change your own password")
    result = cloud_store.change_password(user["email"], req.current_password, req.new_password)
    if not result.ok:
        logger.warning(f"Failed change-password attempt for {user['email']}")
    return _auth_result_to_dict(result)


# ============================================================
# Auto-update publishing
#
# Drop a new build into updates/incoming/ (see update_publisher.py's
# module docstring) and it becomes available here automatically — the
# server re-checks incoming/ on every /updates/latest call, so nothing
# needs restarting to pick up a freshly-dropped build.
#
# Manifests are signed with UPDATE_SIGNING_KEY if you set it (see
# update_publisher.py) — the client (app_updater.py) verifies that
# signature before installing, so a compromised/MITM'd download can't
# just recompute a matching SHA-256 the way it could when the checksum
# came from the same unauthenticated channel as the binary.
# ============================================================

@app.get("/updates/latest")
def updates_latest(_auth: bool = Depends(require_api_key)):
    published = update_publisher.publish_pending()
    if published:
        logger.info(f"Published update versions: {published}")
    manifest = update_publisher.get_latest_manifest()
    if not manifest:
        return {"available": False}
    return {"available": True, **manifest}


@app.get("/updates/history")
def updates_history(_auth: bool = Depends(require_api_key)):
    published = update_publisher.publish_pending()
    if published:
        logger.info(f"Published update versions: {published}")
    # Most recent first, so a rollback list reads naturally.
    return list(reversed(update_publisher.get_history()))


@app.get("/updates/download/{version}")
def updates_download(version: str, _auth: bool = Depends(require_api_key)):
    path, manifest = update_publisher.get_release_file_path(version)
    if not path:
        raise HTTPException(status_code=404, detail="Version not found")
    return FileResponse(path, filename=manifest["filename"], media_type="application/octet-stream")
