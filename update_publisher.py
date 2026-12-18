"""
Automatic update publisher for the Book Manager desktop app.

HOW TO PUBLISH A NEW UPDATE (this is the entire manual process):

    1. Build your new app (PyInstaller exe, zip, whatever your build step
       produces) as ONE file.
    2. Drop that file into the  updates/incoming/  folder next to this
       script (created automatically the first time this runs).
    3. Optionally, drop a matching text file with the SAME NAME plus
       ".changelog.txt" next to it, containing what changed — e.g. for
       "BookManager.exe" -> "BookManager.exe.changelog.txt". If you skip
       this, a minimal default changelog is generated.
    4. Optionally, drop a ".bump" file next to the build containing the
       word "major" or "minor" (default is "patch") to control how the
       version number increments.
    5. Run this script:  python update_publisher.py
       (or run it with --watch to leave it running and auto-publish any
       file dropped into incoming/ from then on).

That's it — everything else (assigning the next version number,
computing a checksum, writing the manifest, updating the version
history, and making it available through the API server's /updates/*
endpoints, which the app's Update button calls) happens automatically.

Version history is kept forever under updates/releases/<version>/, so
rollback is just re-serving an older release — nothing is ever deleted
by this script.
"""

import os
import sys
import json
import time
import shutil
import hashlib
import argparse
from datetime import datetime, timezone

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPDATES_DIR = os.path.join(BASE_DIR, "updates")
INCOMING_DIR = os.path.join(UPDATES_DIR, "incoming")
RELEASES_DIR = os.path.join(UPDATES_DIR, "releases")
HISTORY_PATH = os.path.join(UPDATES_DIR, "history.json")

# Files with these extensions (or no extension at all, e.g. a Linux
# AppImage/binary) dropped into incoming/ are treated as a build.
# Anything ending in these suffixes is treated as metadata, not a build.
_METADATA_SUFFIXES = (".changelog.txt", ".bump", ".sha256")


def _ensure_dirs():
    os.makedirs(INCOMING_DIR, exist_ok=True)
    os.makedirs(RELEASES_DIR, exist_ok=True)
    if not os.path.exists(HISTORY_PATH):
        _save_history({"current_version": None, "releases": []})


def _load_history() -> dict:
    _ensure_dirs()
    try:
        with open(HISTORY_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError):
        return {"current_version": None, "releases": []}


def _save_history(history: dict):
    with open(HISTORY_PATH, "w", encoding="utf-8") as f:
        json.dump(history, f, ensure_ascii=False, indent=2)


def _parse_version(v: str):
    try:
        parts = [int(p) for p in v.split(".")]
        while len(parts) < 3:
            parts.append(0)
        return tuple(parts[:3])
    except (ValueError, AttributeError):
        return (1, 0, 0)


def _format_version(t) -> str:
    return ".".join(str(p) for p in t)


def _next_version(current: str, bump: str) -> str:
    major, minor, patch = _parse_version(current or "1.0.0")
    if bump == "major":
        return _format_version((major + 1, 0, 0))
    if bump == "minor":
        return _format_version((major, minor + 1, 0))
    return _format_version((major, minor, patch + 1))


def _sha256_of(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _find_pending_builds():
    """Any file in incoming/ that isn't a metadata sidecar file."""
    if not os.path.isdir(INCOMING_DIR):
        return []
    builds = []
    for name in sorted(os.listdir(INCOMING_DIR)):
        full = os.path.join(INCOMING_DIR, name)
        if not os.path.isfile(full):
            continue
        if any(name.endswith(suffix) for suffix in _METADATA_SUFFIXES):
            continue
        builds.append(full)
    return builds


def publish_pending() -> list:
    """Scan incoming/ and publish every build waiting there. Returns the
    list of newly-created version strings (empty if nothing to do)."""
    _ensure_dirs()
    history = _load_history()
    published = []

    for build_path in _find_pending_builds():
        filename = os.path.basename(build_path)
        changelog_path = build_path + ".changelog.txt"
        bump_path = build_path + ".bump"

        bump = "patch"
        if os.path.exists(bump_path):
            try:
                bump = (open(bump_path, "r", encoding="utf-8").read().strip().lower() or "patch")
                if bump not in ("major", "minor", "patch"):
                    bump = "patch"
            except OSError:
                bump = "patch"

        changelog = f"بروزرسانی به نسخه جدید ({filename})."
        if os.path.exists(changelog_path):
            try:
                changelog = open(changelog_path, "r", encoding="utf-8").read().strip() or changelog
            except OSError:
                pass

        new_version = _next_version(history.get("current_version"), bump)
        release_dir = os.path.join(RELEASES_DIR, new_version)
        os.makedirs(release_dir, exist_ok=True)
        dest_path = os.path.join(release_dir, filename)

        shutil.move(build_path, dest_path)
        checksum = _sha256_of(dest_path)
        file_size = os.path.getsize(dest_path)

        manifest = {
            "version": new_version,
            "filename": filename,
            "sha256": checksum,
            "size_bytes": file_size,
            "changelog": changelog,
            "released_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        }
        with open(os.path.join(release_dir, "manifest.json"), "w", encoding="utf-8") as f:
            json.dump(manifest, f, ensure_ascii=False, indent=2)

        # Clean up the sidecar files now that they've been folded into
        # the manifest, so incoming/ doesn't accumulate stale leftovers.
        for sidecar in (changelog_path, bump_path):
            if os.path.exists(sidecar):
                try:
                    os.remove(sidecar)
                except OSError:
                    pass

        history["releases"].append(manifest)
        history["current_version"] = new_version
        _save_history(history)
        published.append(new_version)
        print(f"[update_publisher] Published version {new_version} ({filename}, {file_size} bytes)")

    return published


def get_latest_manifest() -> dict:
    history = _load_history()
    if not history.get("releases"):
        return {}
    return history["releases"][-1]


def get_history() -> list:
    return _load_history().get("releases", [])


def get_release_file_path(version: str):
    manifest = next((r for r in get_history() if r["version"] == version), None)
    if not manifest:
        return None, None
    path = os.path.join(RELEASES_DIR, version, manifest["filename"])
    if not os.path.exists(path):
        return None, None
    return path, manifest


def watch(poll_seconds: int = 5):
    print(f"[update_publisher] Watching {INCOMING_DIR} every {poll_seconds}s. Ctrl+C to stop.")
    try:
        while True:
            publish_pending()
            time.sleep(poll_seconds)
    except KeyboardInterrupt:
        print("\n[update_publisher] Stopped.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Publish app updates dropped into updates/incoming/")
    parser.add_argument("--watch", action="store_true", help="Keep running and auto-publish new drops")
    parser.add_argument("--interval", type=int, default=5, help="Seconds between checks in --watch mode")
    args = parser.parse_args()

    _ensure_dirs()
    if args.watch:
        watch(args.interval)
    else:
        newly_published = publish_pending()
        if not newly_published:
            print("[update_publisher] Nothing new in updates/incoming/.")
