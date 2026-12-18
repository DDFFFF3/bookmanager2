"""
Client-side replacement for the book-related functions in database.py.

This is a drop-in module: it exposes the exact same function names/
signatures main.py already calls (init_db, get_books, add_book,
update_book, delete_book, search_books) — but instead of touching
SQLite directly, it makes HTTP requests to server.py.

main.py only needs to import book functions FROM HERE instead of froms
database.py — nothing else changes. (Settings/session data — colors,
saved login — stay local via database.py's save_settings/load_settings,
since those are per-machine, not shared server data.)

Point this at your server via the API_BASE_URL environment variable,
e.g.:
    API_BASE_URL=http://192.168.1.50:8000
Defaults to http://127.0.0.1:8000 (server running on the same machine)
if not set.
"""

import os
import requests
from database import load_settings

BASE_URL = os.environ.get("API_BASE_URL", "http://127.0.0.1:8000").rstrip("/")
_TIMEOUT = 60
# If the server has an API_KEY set (see server.py / HOW_TO_MAKE_IT_PUBLIC.txt),
# set the same value here so requests are accepted.
_API_KEY = os.environ.get("API_KEY")
_HEADERS = {"X-API-Key": _API_KEY} if _API_KEY else {}

# This app always talks to a server YOU run (local machine or your own
# LAN/VPS) — never through a third-party proxy. But `requests` picks up
# system/VPN/antivirus proxy settings (HTTP_PROXY, Windows system proxy,
# etc.) by default, which on some machines breaks even localhost
# connections with a confusing ProxyError. A dedicated session with
# trust_env=False ignores all of that, so this always connects directly.
_session = requests.Session()
_session.trust_env = False
_session.proxies = {}


class ApiError(Exception):
    """Raised when the server can't be reached or returns an error."""
    pass


def _request(method, path, **kwargs):
    # The session token is stored locally per desktop installation and is
    # sent on every private-data request. Never trust an email address as identity.
    settings = load_settings()
    token = settings.get("session_token")
    auth_headers = {"Authorization": f"Bearer {token}"} if token else {}
    headers = {**_HEADERS, **auth_headers, **kwargs.pop("headers", {})}
    try:
        resp = _session.request(method, f"{BASE_URL}{path}", timeout=_TIMEOUT, headers=headers, **kwargs)
        resp.raise_for_status()
        return resp.json()
    except requests.exceptions.HTTPError as exc:
        response = exc.response
        try:
            detail = response.json().get("detail", response.text)
        except Exception:
            detail = response.text
        raise ApiError(f"Server error ({response.status_code}): {detail}") from exc
    except requests.exceptions.RequestException as exc:
        raise ApiError(
            f"Could not reach the Book Manager server at {BASE_URL}. "
            f"Check your internet connection and server URL. ({exc})"
        ) from exc


def init_db():
    """Confirms the server is reachable. The server creates/migrates
    its own database on startup, so there's nothing to create here."""
    _request("GET", "/health")


def get_books():
    return _request("GET", "/books")


def search_books(text):
    return _request("GET", "/books/search", params={"q": text})


def filter_books(**filters):
    """Smart search + advanced filtering. Accepts the same keyword
    arguments as database.filter_books (query, status, category,
    author, translator, publisher, min_rating, max_rating, min_pages,
    max_pages, start_date_from/to, end_date_from/to, sort_by,
    sort_desc)."""
    return _request("POST", "/books/filter", json=filters)


def get_book_facets():
    """Distinct categories/statuses currently in the library, for
    populating filter dropdowns."""
    return _request("GET", "/books/facets")


def get_duplicate_books():
    return _request("GET", "/books/duplicates")


def add_book(book):
    _request("POST", "/books", json=book)


def update_book(book):
    book_id = book["id"]
    _request("PUT", f"/books/{book_id}", json=book)


def delete_book(book_id):
    _request("DELETE", f"/books/{book_id}")


def clear_all_books():
    """Deletes every book in one atomic server-side operation. NEVER
    implement this as a client-side loop of delete_book(id) calls —
    the server renumbers remaining book IDs after every delete, so a
    loop over a list of IDs fetched once at the start ends up deleting
    the wrong books partway through."""
    return _request("POST", "/books/clear")


def discover_public_books(query="", limit=50):
    return _request("GET", "/public/books", params={"q": query, "limit": limit})


def copy_public_book(book_id):
    return _request("POST", f"/public/books/{int(book_id)}/copy")


def set_book_public(book_id, is_public=True):
    return _request("PATCH", f"/books/{int(book_id)}/visibility", json={"is_public": bool(is_public)})
