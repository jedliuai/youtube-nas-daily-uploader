import json
import time
from datetime import datetime

from .config import DATA_DIR, STATE_FILE, UPLOAD_TIME
from .uploader import upload_next


def load_state() -> dict:
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    return {}


def save_state(state: dict) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")


def due_now(now: datetime, state: dict) -> bool:
    today = now.strftime("%Y-%m-%d")
    if state.get("last_upload_date") == today:
        return False

    hour, minute = [int(part) for part in UPLOAD_TIME.split(":", 1)]
    scheduled = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    return now >= scheduled


def main() -> None:
    print(f"Daily YouTube uploader started. Upload time: {UPLOAD_TIME}")
    while True:
        state = load_state()
        now = datetime.now()

        if due_now(now, state):
            try:
                uploaded = upload_next()
            except Exception as exc:
                state["last_checked_at"] = now.isoformat(timespec="seconds")
                state["last_result"] = "error"
                state["last_error"] = str(exc)
                save_state(state)
                print(f"Upload attempt failed, queue is preserved: {exc}")
                time.sleep(15 * 60)
                continue

            state["last_upload_date"] = now.strftime("%Y-%m-%d")
            state["last_checked_at"] = now.isoformat(timespec="seconds")
            state["last_result"] = "uploaded" if uploaded else "empty"
            save_state(state)

        time.sleep(60)


if __name__ == "__main__":
    main()
