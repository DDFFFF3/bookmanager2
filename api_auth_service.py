"""
Client-side replacement for auth_service.auth_service.

Mirrors the same interface LocalAuthService already has (signup, login,
verify_email, resend_verification_code, get_user_by_session,
forgot_password, reset_password, logout) — this is exactly the swap
point auth_service.py's own module docstring already anticipated, just
implemented as an HTTP client instead of a FastAPI-backed class living
in auth_service.py itself.

main.py only needs to import `auth_service` FROM HERE instead of from
auth_service.py — nothing else changes.
"""

import requests
from api_client import BASE_URL, _TIMEOUT, _session, _HEADERS, ApiError
from database import load_settings


class AuthResult:
    def __init__(self, ok, message="", user=None, needs_verification=False, session_token=None):
        self.ok = ok
        self.message = message
        self.user = user
        self.needs_verification = needs_verification
        # A real, server-issued session credential — see auth_service.py's
        # sessions table. Never a bare email.
        self.session_token = session_token


def _request(method, path, **kwargs):
    try:
        settings = load_settings()
        token = settings.get("session_token")
        auth_headers = {"Authorization": f"Bearer {token}"} if token else {}
        headers = {**_HEADERS, **auth_headers, **kwargs.pop("headers", {})}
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


class ApiAuthService:
    def signup(self, email, username, password, confirm_password):
        data = _request("POST", "/auth/signup", json={
            "email": email, "username": username,
            "password": password, "confirm_password": confirm_password,
        })
        return AuthResult(**data)

    def login(self, email, password):
        data = _request("POST", "/auth/login", json={"email": email, "password": password})
        return AuthResult(**data)

    def verify_email(self, email, code):
        data = _request("POST", "/auth/verify", json={"email": email, "code": code})
        return AuthResult(**data)

    def resend_verification_code(self, email):
        data = _request("POST", "/auth/resend", json={"email": email})
        return AuthResult(**data)

    def get_user_by_session(self, token):
        """Replaces the old get_verified_user(email) — restoring a saved
        session now requires a real, unguessable session token instead
        of trusting a bare email (see server.py's /auth/session)."""
        if not token:
            return None
        data = _request("GET", "/auth/session", params={"token": token})
        return data.get("user")

    def forgot_password(self, email):
        data = _request("POST", "/auth/forgot-password", json={"email": email})
        return AuthResult(**data)

    def reset_password(self, email, code, new_password):
        data = _request("POST", "/auth/reset-password", json={
            "email": email, "code": code, "new_password": new_password,
        })
        return AuthResult(**data)

    def change_password(self, email, current_password, new_password):
        data = _request("POST", "/auth/change-password", json={
            "email": email, "current_password": current_password,
            "new_password": new_password,
        })
        return AuthResult(**data)

    def logout(self, token=None):
        """Invalidates the session server-side too, not just locally."""
        if token:
            try:
                _request("POST", "/auth/logout", json={"token": token})
            except ApiError:
                pass  # best-effort — local logout proceeds either way


auth_service = ApiAuthService()
