import threading
import time
from datetime import datetime, timedelta
from pathlib import Path

from .config import UPLOAD_LOCK_FILE
from .store import load_settings, load_state, save_state
from .uploader import append_log, fail_item, load_metadata, next_metadata_file, upload_next


UPLOAD_LOCK = threading.Lock()
COOLDOWN_SECONDS = 60 * 60
MAX_UPLOAD_ATTEMPTS = 1
RETRY_DELAY_SECONDS = 30
SCHEDULE_GRACE_SECONDS = 5 * 60
STALE_LOCK_SECONDS = 6 * 60 * 60
RUNNER_STATUS = {
    "busy": False,
    "message": "Ready",
    "active_title": None,
    "started_at": None,
    "progress": 0,
    "cooldown_until": None,
}


def acquire_file_lock(path: Path) -> bool:
    path.parent.mkdir(parents=True, exist_ok=True)
    now = datetime.now()
    if path.exists():
        try:
            age = now.timestamp() - path.stat().st_mtime
            if age > STALE_LOCK_SECONDS:
                path.unlink(missing_ok=True)
                append_log(f"STALE_LOCK_REMOVED path={path} age_seconds={int(age)}")
        except OSError:
            return False

    try:
        fd = path.open("x", encoding="utf-8")
    except FileExistsError:
        return False

    with fd:
        fd.write(f"pidless started_at={now.isoformat(timespec='seconds')}\n")
    return True


def release_file_lock(path: Path) -> None:
    try:
        path.unlink(missing_ok=True)
    except OSError as exc:
        append_log(f"LOCK_RELEASE_FAILED path={path} error={exc}")


def slot_due(now: datetime, previous: datetime, state: dict, upload_time: str) -> bool:
    today = now.strftime("%Y-%m-%d")
    completed_slots = state.get("completed_upload_slots", {}).get(today, [])
    if upload_time in completed_slots:
        return False
    hour, minute = [int(part) for part in upload_time.split(":", 1)]
    scheduled = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    if not previous < scheduled <= now:
        return False
    return now - scheduled <= timedelta(seconds=SCHEDULE_GRACE_SECONDS)


def due_slot(now: datetime, state: dict, upload_times: list[str]) -> str | None:
    last_scheduler_check = state.get("last_scheduler_check")
    if not last_scheduler_check:
        return None

    previous = datetime.fromisoformat(last_scheduler_check)
    for upload_time in sorted(upload_times):
        if slot_due(now, previous, state, upload_time):
            return upload_time
    return None


def mark_slot_complete(slot: str, now: datetime) -> None:
    state = load_state()
    today = now.strftime("%Y-%m-%d")
    completed = state.setdefault("completed_upload_slots", {})
    slots = completed.setdefault(today, [])
    if slot not in slots:
        slots.append(slot)
        slots.sort()
    save_state(state)


def parse_time(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return None


def cooldown_message(now: datetime, state: dict) -> str | None:
    cooldown_until = parse_time(state.get("upload_cooldown_until"))
    if not cooldown_until or now >= cooldown_until:
        return None

    remaining = int((cooldown_until - now).total_seconds())
    minutes = max(1, (remaining + 59) // 60)
    return f"Safety cooldown active. Next upload allowed in {minutes} minute(s)."


def save_runner_progress(percent: float) -> None:
    state = load_state()
    state["active_upload_progress"] = percent
    state["last_progress_at"] = datetime.now().isoformat(timespec="seconds")
    save_state(state)
    RUNNER_STATUS["progress"] = percent
    RUNNER_STATUS["message"] = f"Uploading... {percent:.1f}%"


def run_upload_locked(reason: str) -> dict:
    file_lock_acquired = False
    try:
        file_lock_acquired = acquire_file_lock(UPLOAD_LOCK_FILE)
        if not file_lock_acquired:
            message = "Upload already running in another process."
            RUNNER_STATUS.update({"busy": False, "message": message, "progress": 0})
            append_log(f"LOCKED_OUT reason={reason}")
            return {"ok": False, "message": message}

        now = datetime.now()
        state = load_state()

        blocked = cooldown_message(now, state)
        if blocked:
            RUNNER_STATUS.update({"busy": False, "message": blocked, "progress": 0})
            return {"ok": False, "message": blocked}

        metadata_path = next_metadata_file()
        if not metadata_path:
            RUNNER_STATUS.update({"busy": False, "message": "No videos in queue.", "progress": 0})
            return {"ok": True, "uploaded": False, "message": "No videos in queue."}

        metadata = load_metadata(metadata_path)
        cooldown_until = now + timedelta(seconds=COOLDOWN_SECONDS)
        state.update(
            {
                "active_upload_id": metadata.get("id", metadata_path.stem),
                "active_upload_title": metadata.get("title", metadata_path.stem),
                "active_upload_started_at": now.isoformat(timespec="seconds"),
                "active_upload_progress": 0,
                "upload_cooldown_until": cooldown_until.isoformat(timespec="seconds"),
                "last_checked_at": now.isoformat(timespec="seconds"),
                "last_result": "running",
            }
        )
        save_state(state)

        RUNNER_STATUS.update(
            {
                "busy": True,
                "message": f"{reason} upload running",
                "active_title": metadata.get("title", metadata_path.stem),
                "started_at": now.isoformat(timespec="seconds"),
                "progress": 0,
                "cooldown_until": cooldown_until.isoformat(timespec="seconds"),
            }
        )

        uploaded = False
        last_error = None
        for attempt in range(1, MAX_UPLOAD_ATTEMPTS + 1):
            state = load_state()
            state["active_upload_attempt"] = attempt
            state["active_upload_max_attempts"] = MAX_UPLOAD_ATTEMPTS
            save_state(state)
            RUNNER_STATUS["message"] = f"{reason} upload running"
            append_log(
                f"ATTEMPT id={metadata.get('id')} title={metadata.get('title')} attempt={attempt}/{MAX_UPLOAD_ATTEMPTS} reason={reason}"
            )

            try:
                uploaded = upload_next(
                    metadata_path=metadata_path,
                    metadata=metadata,
                    progress_callback=save_runner_progress,
                )
                last_error = None
                break
            except Exception as exc:
                last_error = exc
                append_log(
                    f"ATTEMPT_FAILED id={metadata.get('id')} title={metadata.get('title')} attempt={attempt}/{MAX_UPLOAD_ATTEMPTS} error={exc}"
                )
                if attempt < MAX_UPLOAD_ATTEMPTS:
                    RUNNER_STATUS["message"] = "Upload failed once. Retrying same video in 30 seconds."
                    time.sleep(RETRY_DELAY_SECONDS)

        if last_error:
            fail_item(metadata_path, metadata, str(last_error), MAX_UPLOAD_ATTEMPTS)
            raise last_error

        state = load_state()
        finished_at = datetime.now()
        final_cooldown_until = finished_at + timedelta(seconds=COOLDOWN_SECONDS)
        state["last_checked_at"] = datetime.now().isoformat(timespec="seconds")
        state["last_result"] = "uploaded" if uploaded else "empty"
        state["active_upload_progress"] = 100 if uploaded else 0
        state["upload_cooldown_until"] = final_cooldown_until.isoformat(timespec="seconds")
        state.pop("active_upload_id", None)
        state.pop("active_upload_title", None)
        state.pop("active_upload_attempt", None)
        state.pop("active_upload_max_attempts", None)
        if reason == "scheduled" and uploaded:
            state["last_upload_date"] = now.strftime("%Y-%m-%d")
        save_state(state)
        RUNNER_STATUS["progress"] = 100 if uploaded else 0
        RUNNER_STATUS["cooldown_until"] = final_cooldown_until.isoformat(timespec="seconds")
        RUNNER_STATUS["message"] = "Uploaded next video." if uploaded else "No videos in queue."
        return {"ok": True, "uploaded": uploaded, "message": RUNNER_STATUS["message"]}
    except Exception as exc:
        state = load_state()
        finished_at = datetime.now()
        final_cooldown_until = finished_at + timedelta(seconds=COOLDOWN_SECONDS)
        state["last_checked_at"] = finished_at.isoformat(timespec="seconds")
        state["last_result"] = "error"
        state["last_error"] = str(exc)
        state["upload_cooldown_until"] = final_cooldown_until.isoformat(timespec="seconds")
        state.pop("active_upload_id", None)
        state.pop("active_upload_title", None)
        state.pop("active_upload_attempt", None)
        state.pop("active_upload_max_attempts", None)
        save_state(state)
        RUNNER_STATUS["cooldown_until"] = final_cooldown_until.isoformat(timespec="seconds")
        RUNNER_STATUS["message"] = f"Upload failed: {exc}"
        return {"ok": False, "message": str(exc)}
    finally:
        if file_lock_acquired:
            release_file_lock(UPLOAD_LOCK_FILE)
        RUNNER_STATUS["busy"] = False
        RUNNER_STATUS["active_title"] = None
        UPLOAD_LOCK.release()


def run_upload(reason: str) -> dict:
    if not UPLOAD_LOCK.acquire(blocking=False):
        return {"ok": False, "message": "Upload already running."}
    return run_upload_locked(reason)


def start_manual_upload() -> dict:
    if not UPLOAD_LOCK.acquire(blocking=False):
        RUNNER_STATUS["message"] = "Upload already running."
        return {"started": False, "message": "Upload already running."}

    now = datetime.now()
    blocked = cooldown_message(now, load_state())
    if blocked:
        RUNNER_STATUS.update({"busy": False, "message": blocked, "progress": 0})
        UPLOAD_LOCK.release()
        return {"started": False, "message": blocked}

    thread = threading.Thread(target=run_upload_locked, args=("manual",), daemon=True)
    thread.start()
    return {"started": True, "message": "Manual upload started."}


def scheduler_loop() -> None:
    print("Web scheduler started.")
    while True:
        state = load_state()
        settings = load_settings()
        now = datetime.now()

        slot = due_slot(now, state, settings["upload_times"])
        if slot:
            result = run_upload(f"scheduled:{slot}")
            mark_slot_complete(slot, now)
            if not result["ok"]:
                state = load_state()
                state["last_scheduler_check"] = now.isoformat(timespec="seconds")
                save_state(state)
                time.sleep(15 * 60)
                continue

        state = load_state()
        state["last_scheduler_check"] = now.isoformat(timespec="seconds")
        save_state(state)

        time.sleep(30)


def start_scheduler() -> None:
    thread = threading.Thread(target=scheduler_loop, daemon=True)
    thread.start()
