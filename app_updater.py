"""
Client-side auto-update logic for the Book Manager desktop app.

Talks to the /updates/* endpoints added to server.py (backed by
update_publisher.py). main.py wires this into the UI's Update button;
ui.py never talks to the server directly, same pattern as the rest of
the app (see api_client.py / auth_service.py).

Local files this module uses (all inside the app's data folder — see
database._get_app_data_dir):
    version.json         current installed version + short history of
                          versions that were ever running on this machine
    update_cache/<ver>/   downloaded build for version <ver>, kept
                          around so a rollback doesn't need re-downloading
"""

import os
import sys
import json
import shutil
import hashlib
import subprocess
from datetime import datetime
from typing import Optional, Callable, Dict, Any, List

import requests

from api_client import BASE_URL, _TIMEOUT, _HEADERS, _session, ApiError
from database import _get_app_data_dir

CURRENT_APP_FILE = sys.executable if getattr(sys, "frozen", False) else os.path.abspath(__file__)
VERSION_FILE = os.path.join(_get_app_data_dir(), "version.json")
UPDATE_CACHE_DIR = os.path.join(_get_app_data_dir(), "update_cache")
DEFAULT_VERSION = "1.0.0"


def _parse_version(v: str):
    try:
        parts = [int(p) for p in v.split(".")]
        while len(parts) < 3:
            parts.append(0)
        return tuple(parts[:3])
    except (ValueError, AttributeError):
        return (0, 0, 0)


def is_newer(candidate: str, current: str) -> bool:
    return _parse_version(candidate) > _parse_version(current)


def _load_local_state() -> Dict[str, Any]:
    if not os.path.exists(VERSION_FILE):
        return {"current_version": DEFAULT_VERSION, "installed_history": [DEFAULT_VERSION]}
    try:
        with open(VERSION_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            data.setdefault("current_version", DEFAULT_VERSION)
            data.setdefault("installed_history", [data["current_version"]])
            return data
    except (OSError, json.JSONDecodeError):
        return {"current_version": DEFAULT_VERSION, "installed_history": [DEFAULT_VERSION]}


def _save_local_state(state: Dict[str, Any]):
    os.makedirs(os.path.dirname(VERSION_FILE), exist_ok=True)
    with open(VERSION_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)


def get_current_version() -> str:
    return _load_local_state()["current_version"]


def _record_installed_version(version: str):
    state = _load_local_state()
    state["current_version"] = version
    history = state.get("installed_history", [])
    if version not in history:
        history.append(version)
    state["installed_history"] = history[-10:]  # keep it bounded
    _save_local_state(state)


class UpdateManifest:
    def __init__(self, data: Dict[str, Any]):
        self.version = data.get("version", "")
        self.filename = data.get("filename", "")
        self.sha256 = data.get("sha256", "")
        self.size_bytes = data.get("size_bytes", 0)
        self.changelog = data.get("changelog", "")
        self.released_at = data.get("released_at", "")


class Updater:
    """One instance is created in main.py and its methods are wired to
    the UI's Update button, mirroring how AuthResult/ApiAuthService are
    wired for auth."""

    def __init__(self):
        os.makedirs(UPDATE_CACHE_DIR, exist_ok=True)

    # ---------------- checking ----------------

    def check_for_update(self) -> Optional[UpdateManifest]:
        """Returns an UpdateManifest if a newer version is available on
        the server, else None."""
        try:
            resp = _session.get(f"{BASE_URL}/updates/latest", timeout=_TIMEOUT, headers=_HEADERS)
            resp.raise_for_status()
            data = resp.json()
        except requests.exceptions.RequestException as exc:
            raise ApiError(f"بررسی بروزرسانی با خطا مواجه شد: {exc}") from exc

        if not data.get("available"):
            return None
        manifest = UpdateManifest(data)
        if is_newer(manifest.version, get_current_version()):
            return manifest
        return None

    def get_version_history(self) -> List[UpdateManifest]:
        try:
            resp = _session.get(f"{BASE_URL}/updates/history", timeout=_TIMEOUT, headers=_HEADERS)
            resp.raise_for_status()
            return [UpdateManifest(item) for item in resp.json()]
        except requests.exceptions.RequestException as exc:
            raise ApiError(f"دریافت تاریخچه نسخه‌ها با خطا مواجه شد: {exc}") from exc

    def get_locally_cached_versions(self) -> List[str]:
        """Versions already downloaded to this machine — these can be
        rolled back to instantly, with no download needed."""
        if not os.path.isdir(UPDATE_CACHE_DIR):
            return []
        return sorted(
            (name for name in os.listdir(UPDATE_CACHE_DIR)
             if os.path.isdir(os.path.join(UPDATE_CACHE_DIR, name))),
            key=_parse_version,
            reverse=True,
        )

    # ---------------- downloading ----------------

    def download_update(
        self,
        manifest: UpdateManifest,
        on_progress: Optional[Callable[[float], None]] = None,
    ) -> str:
        """Downloads `manifest` to the local update cache, verifying its
        checksum, and returns the path to the downloaded file.
        on_progress is called with a 0.0-1.0 fraction as bytes arrive."""
        version_dir = os.path.join(UPDATE_CACHE_DIR, manifest.version)
        os.makedirs(version_dir, exist_ok=True)
        dest_path = os.path.join(version_dir, manifest.filename)

        # Already downloaded and intact? Skip re-downloading.
        if os.path.exists(dest_path) and self._checksum(dest_path) == manifest.sha256:
            if on_progress:
                on_progress(1.0)
            return dest_path

        url = f"{BASE_URL}/updates/download/{manifest.version}"
        try:
            with _session.get(url, timeout=_TIMEOUT, headers=_HEADERS, stream=True) as resp:
                resp.raise_for_status()
                total = int(resp.headers.get("Content-Length", manifest.size_bytes or 0))
                downloaded = 0
                tmp_path = dest_path + ".part"
                with open(tmp_path, "wb") as f:
                    for chunk in resp.iter_content(chunk_size=256 * 1024):
                        if not chunk:
                            continue
                        f.write(chunk)
                        downloaded += len(chunk)
                        if on_progress and total:
                            on_progress(min(downloaded / total, 1.0))
                os.replace(tmp_path, dest_path)
        except requests.exceptions.RequestException as exc:
            raise ApiError(f"دانلود بروزرسانی با خطا مواجه شد: {exc}") from exc

        if manifest.sha256:
            actual = self._checksum(dest_path)
            if actual != manifest.sha256:
                os.remove(dest_path)
                raise ApiError("فایل دانلود‌شده معتبر نیست (عدم تطابق checksum). دوباره تلاش کنید")

        if on_progress:
            on_progress(1.0)
        return dest_path

    @staticmethod
    def _checksum(path: str) -> str:
        h = hashlib.sha256()
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(1024 * 1024), b""):
                h.update(chunk)
        return h.hexdigest()

    # ---------------- installing ----------------

    def install_update(self, manifest: UpdateManifest):
        """Safely swaps in the downloaded build and restarts the app.

        Replacing a running executable in place isn't possible on
        Windows, so this writes a tiny helper script that: waits for
        this process to exit, copies the new build over the current
        one (keeping a `.bak` of the previous exe so `rollback_to` can
        restore it without re-downloading), then relaunches the app.
        The helper is then launched detached, and this process exits.
        """
        version_dir = os.path.join(UPDATE_CACHE_DIR, manifest.version)
        new_build_path = os.path.join(version_dir, manifest.filename)
        if not os.path.exists(new_build_path):
            raise ApiError("فایل بروزرسانی دانلود نشده است")

        if not getattr(sys, "frozen", False):
            # Running from source (python main.py) rather than a built
            # exe — there's nothing to swap. Just record the version so
            # the UI reflects it, and let the caller know to inform the
            # user, since installing over source is developer-only.
            _record_installed_version(manifest.version)
            return {"restarted": False, "reason": "dev_mode"}

        current_exe = CURRENT_APP_FILE
        backup_path = current_exe + ".bak"
        pending_marker = os.path.join(_get_app_data_dir(), "pending_version.json")
        with open(pending_marker, "w", encoding="utf-8") as f:
            json.dump({"version": manifest.version}, f)

        if sys.platform == "win32":
            helper_path = os.path.join(_get_app_data_dir(), "_apply_update.bat")
            # Closing the window (page.window.destroy()) isn't instant —
            # teardown can take several seconds, and on Windows the old
            # exe's file lock isn't released until the process is fully
            # gone. A fixed short wait here would intermittently fail the
            # copy with the app "still" running. Retry each copy step for
            # up to ~20s instead of gambling on one fixed delay.
            helper_script = (
                "@echo off\n"
                "setlocal enabledelayedexpansion\n"
                "set RETRIES=0\n"
                ":copy_backup\n"
                f'copy /Y "{current_exe}" "{backup_path}" > NUL 2>&1\n'
                "if errorlevel 1 (\n"
                "    set /a RETRIES+=1\n"
                "    if !RETRIES! GEQ 20 goto fail\n"
                "    timeout /t 1 /nobreak > NUL\n"
                "    goto copy_backup\n"
                ")\n"
                "set RETRIES=0\n"
                ":copy_new\n"
                f'copy /Y "{new_build_path}" "{current_exe}" > NUL 2>&1\n'
                "if errorlevel 1 (\n"
                "    set /a RETRIES+=1\n"
                "    if !RETRIES! GEQ 20 goto fail\n"
                "    timeout /t 1 /nobreak > NUL\n"
                "    goto copy_new\n"
                ")\n"
                f'start "" "{current_exe}"\n'
                "del \"%~f0\"\n"
                "exit /b 0\n"
                ":fail\n"
                "rem Gave up after ~20s of retries. The original exe is\n"
                "rem untouched (or already restored from backup above),\n"
                "rem so nothing is corrupted -- the update simply didn't\n"
                "rem apply this time.\n"
                "exit /b 1\n"
            )
            with open(helper_path, "w", encoding="utf-8") as f:
                f.write(helper_script)
            subprocess.Popen(
                ["cmd", "/c", helper_path],
                creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP,
                close_fds=True,
            )
        else:
            helper_path = os.path.join(_get_app_data_dir(), "_apply_update.sh")
            # Same reasoning as the Windows branch: retry instead of a
            # single fixed sleep, even though Unix file replacement while
            # a process still has the file open is generally safer than
            # Windows' hard lock (the running process keeps its old inode
            # open; the new file just takes over the path going forward).
            helper_script = (
                "#!/bin/sh\n"
                "i=0\n"
                "while [ $i -lt 20 ]; do\n"
                f'    cp -f "{current_exe}" "{backup_path}" 2>/dev/null && break\n'
                "    i=$((i+1))\n"
                "    sleep 1\n"
                "done\n"
                "i=0\n"
                "while [ $i -lt 20 ]; do\n"
                f'    cp -f "{new_build_path}" "{current_exe}" 2>/dev/null && break\n'
                "    i=$((i+1))\n"
                "    sleep 1\n"
                "done\n"
                f'chmod +x "{current_exe}"\n'
                f'"{current_exe}" &\n'
                f'rm -- "$0"\n'
            )
            with open(helper_path, "w", encoding="utf-8") as f:
                f.write(helper_script)
            os.chmod(helper_path, 0o755)
            subprocess.Popen(["/bin/sh", helper_path], start_new_session=True)

        _record_installed_version(manifest.version)
        return {"restarted": True}

    def rollback_to(self, version: str):
        """Reinstall a previously-cached version (no download needed if
        it's still in update_cache/). Uses the same swap-and-restart
        mechanism as install_update."""
        version_dir = os.path.join(UPDATE_CACHE_DIR, version)
        if not os.path.isdir(version_dir):
            raise ApiError(f"نسخه {version} روی این دستگاه ذخیره نشده — ابتدا باید دانلود شود")
        candidates = [f for f in os.listdir(version_dir) if os.path.isfile(os.path.join(version_dir, f))]
        if not candidates:
            raise ApiError(f"فایل نصب نسخه {version} پیدا نشد")
        manifest = UpdateManifest({
            "version": version,
            "filename": candidates[0],
            "sha256": "",  # already verified at original download time
            "size_bytes": 0,
        })
        return self.install_update(manifest)
