import json
import shutil
from datetime import datetime
from pathlib import Path

from googleapiclient.http import MediaFileUpload

from .config import (
    FAILED_DIR,
    LOG_FILE,
    MADE_FOR_KIDS,
    METADATA_DIR,
    PRIVACY_STATUS,
    THUMBNAILS_DIR,
    UPLOADED_DIR,
    VIDEOS_DIR,
)
from .youtube_client import get_youtube_service


SHORTS_HASHTAG = "#Shorts"


def append_log(message: str) -> None:
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    line = f"{datetime.now().isoformat(timespec='seconds')} {message}\n"
    LOG_FILE.open("a", encoding="utf-8").write(line)


def next_metadata_file() -> Path | None:
    files = sorted(METADATA_DIR.glob("*.json"))
    return files[0] if files else None


def load_metadata(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def apply_shorts_defaults(metadata: dict) -> dict:
    description = metadata.get("description", "").strip()
    if SHORTS_HASHTAG.lower() not in description.lower():
        description = f"{description}\n\n{SHORTS_HASHTAG}".strip()
    metadata["description"] = description

    tags = list(metadata.get("tags", []))
    normalized = {str(tag).lower() for tag in tags}
    if "shorts" not in normalized:
        tags.append("Shorts")
    if "youtube shorts" not in normalized:
        tags.append("YouTube Shorts")
    metadata["tags"] = tags
    return metadata


def upload_video(metadata: dict, progress_callback=None) -> str:
    metadata = apply_shorts_defaults(metadata)
    video_path = VIDEOS_DIR / metadata["video_file"]
    thumbnail_path = THUMBNAILS_DIR / metadata["thumbnail_file"]

    if not video_path.exists():
        raise FileNotFoundError(f"Missing video: {video_path}")

    youtube = get_youtube_service()
    body = {
        "snippet": {
            "title": metadata["title"],
            "description": metadata["description"],
            "tags": metadata.get("tags", []),
            "categoryId": str(metadata.get("categoryId", "22")),
        },
        "status": {
            "privacyStatus": metadata.get("privacyStatus") or PRIVACY_STATUS,
            "selfDeclaredMadeForKids": bool(metadata.get("madeForKids", MADE_FOR_KIDS)),
        },
    }

    media = MediaFileUpload(str(video_path), chunksize=8 * 1024 * 1024, resumable=True)
    request = youtube.videos().insert(
        part="snippet,status",
        body=body,
        media_body=media,
    )

    response = None
    while response is None:
        status, response = request.next_chunk()
        if status and progress_callback:
            progress_callback(round(status.progress() * 100, 1))

    video_id = response["id"]

    if thumbnail_path.exists():
        try:
            youtube.thumbnails().set(
                videoId=video_id,
                media_body=MediaFileUpload(str(thumbnail_path)),
            ).execute()
        except Exception as exc:
            message = f"Thumbnail upload failed, video remains uploaded: {exc}"
            print(message)
            append_log(
                f"THUMBNAIL_FAILED id={metadata.get('id')} title={metadata.get('title')} error={exc}"
            )

    return video_id


def archive_item(metadata_path: Path, metadata: dict, video_id: str) -> None:
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    item_dir = UPLOADED_DIR / f"{stamp}_{metadata_path.stem}"
    item_dir.mkdir(parents=True, exist_ok=True)

    metadata["youtubeVideoId"] = video_id
    metadata["uploadedAt"] = datetime.now().isoformat(timespec="seconds")
    (item_dir / metadata_path.name).write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    for source_dir, file_key in ((VIDEOS_DIR, "video_file"), (THUMBNAILS_DIR, "thumbnail_file")):
        source = source_dir / metadata[file_key]
        if source.exists():
            shutil.move(str(source), str(item_dir / source.name))

    metadata_path.unlink(missing_ok=True)
    append_log(f"SUCCESS id={metadata.get('id')} title={metadata.get('title')} youtube_id={video_id}")


def fail_item(metadata_path: Path, metadata: dict, error: str, attempts: int) -> None:
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    item_dir = FAILED_DIR / f"{stamp}_{metadata_path.stem}"
    item_dir.mkdir(parents=True, exist_ok=True)

    metadata["failedAt"] = datetime.now().isoformat(timespec="seconds")
    metadata["failedAttempts"] = attempts
    metadata["failureReason"] = error
    (item_dir / metadata_path.name).write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    for source_dir, file_key in ((VIDEOS_DIR, "video_file"), (THUMBNAILS_DIR, "thumbnail_file")):
        filename = metadata.get(file_key)
        if not filename:
            continue
        source = source_dir / filename
        if source.is_file():
            shutil.move(str(source), str(item_dir / source.name))

    metadata_path.unlink(missing_ok=True)
    (item_dir / "error.log").write_text(error, encoding="utf-8")
    append_log(
        f"FAILED id={metadata.get('id')} title={metadata.get('title')} attempts={attempts} error={error}"
    )


def upload_next(metadata_path: Path | None = None, metadata: dict | None = None, progress_callback=None) -> bool:
    metadata_path = metadata_path or next_metadata_file()
    if not metadata_path:
        print("No pending videos.")
        return False

    metadata = metadata or load_metadata(metadata_path)
    print(f"Uploading: {metadata['title']}")
    video_id = upload_video(metadata, progress_callback=progress_callback)

    archive_item(metadata_path, metadata, video_id)
    print(f"Uploaded: https://www.youtube.com/watch?v={video_id}")
    return True
