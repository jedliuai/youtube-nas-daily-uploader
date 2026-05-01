import json
from datetime import datetime
from pathlib import Path

from .config import (
    DATA_DIR,
    FAILED_DIR,
    LOG_FILE,
    METADATA_DIR,
    SETTINGS_FILE,
    STATE_FILE,
    THUMBNAILS_DIR,
    UPLOAD_TIMES,
    UPLOADED_DIR,
    VIDEOS_DIR,
)


def read_json(path: Path, default):
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError:
        return default


def write_json(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")


def load_state() -> dict:
    return read_json(STATE_FILE, {})


def save_state(state: dict) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    write_json(STATE_FILE, state)


def load_settings() -> dict:
    settings = read_json(SETTINGS_FILE, {})
    if "upload_times" not in settings:
        if settings.get("upload_time"):
            settings["upload_times"] = [settings["upload_time"]]
        else:
            settings["upload_times"] = UPLOAD_TIMES
    settings["upload_times"] = sorted(settings["upload_times"])
    settings["upload_time"] = settings["upload_times"][0]
    return settings


def save_settings(settings: dict) -> None:
    write_json(SETTINGS_FILE, settings)


def pending_items(limit: int | None = None) -> list[dict]:
    items = []
    for path in sorted(METADATA_DIR.glob("*.json")):
        metadata = read_json(path, {})
        if not metadata:
            continue
        video_path = VIDEOS_DIR / metadata.get("video_file", "")
        thumb_path = THUMBNAILS_DIR / metadata.get("thumbnail_file", "")
        items.append(
            {
                "id": metadata.get("id", path.stem),
                "title": metadata.get("title", path.stem),
                "video_file": metadata.get("video_file"),
                "thumbnail_file": metadata.get("thumbnail_file"),
                "video_exists": video_path.exists(),
                "thumbnail_exists": thumb_path.exists(),
            }
        )
        if limit and len(items) >= limit:
            break
    return items


def uploaded_items(limit: int = 5) -> list[dict]:
    if not UPLOADED_DIR.exists():
        return []

    items = []
    for item_dir in sorted(UPLOADED_DIR.iterdir(), reverse=True):
        if not item_dir.is_dir():
            continue
        metadata_files = sorted(item_dir.glob("*.json"))
        if not metadata_files:
            continue
        metadata = read_json(metadata_files[0], {})
        items.append(
            {
                "id": metadata.get("id", item_dir.name),
                "title": metadata.get("title", item_dir.name),
                "youtubeVideoId": metadata.get("youtubeVideoId"),
                "uploadedAt": metadata.get("uploadedAt"),
            }
        )
        if len(items) >= limit:
            break
    return items


def uploaded_count() -> int:
    if not UPLOADED_DIR.exists():
        return 0
    return sum(1 for item in UPLOADED_DIR.iterdir() if item.is_dir())


def failed_count() -> int:
    if not FAILED_DIR.exists():
        return 0
    return sum(1 for item in FAILED_DIR.iterdir() if item.is_dir())


def recent_log_lines(limit: int = 20) -> list[str]:
    if not LOG_FILE.exists():
        return []
    lines = LOG_FILE.read_text(encoding="utf-8").splitlines()
    return lines[-limit:]


def queue_snapshot() -> dict:
    settings = load_settings()
    state = load_state()
    pending = pending_items(limit=5)
    now = datetime.now()
    cooldown_until = state.get("upload_cooldown_until")
    cooldown_remaining_seconds = 0
    if cooldown_until:
        try:
            cooldown_remaining_seconds = max(
                0,
                int((datetime.fromisoformat(cooldown_until) - now).total_seconds()),
            )
        except ValueError:
            cooldown_remaining_seconds = 0
    return {
        "now": now.isoformat(timespec="seconds"),
        "upload_time": settings["upload_time"],
        "upload_times": settings["upload_times"],
        "ready_count": len(list(METADATA_DIR.glob("*.json"))),
        "uploaded_count": uploaded_count(),
        "failed_count": failed_count(),
        "pending": pending,
        "recent": uploaded_items(limit=5),
        "logs": recent_log_lines(limit=10),
        "state": state,
        "cooldown_until": cooldown_until,
        "cooldown_remaining_seconds": cooldown_remaining_seconds,
        "active_upload_progress": state.get("active_upload_progress", 0),
    }
