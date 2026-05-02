import os
from pathlib import Path


DATA_DIR = Path(os.environ.get("DATA_DIR", "/data"))
CONFIG_DIR = Path(os.environ.get("CONFIG_DIR", "/config"))

PENDING_DIR = DATA_DIR / "pending"
VIDEOS_DIR = PENDING_DIR / "videos"
THUMBNAILS_DIR = PENDING_DIR / "thumbnails"
METADATA_DIR = PENDING_DIR / "metadata"
UPLOADED_DIR = DATA_DIR / "uploaded"
FAILED_DIR = DATA_DIR / "failed"
LOGS_DIR = DATA_DIR / "logs"
LOG_FILE = LOGS_DIR / "uploader.log"
STATE_FILE = DATA_DIR / "state.json"
SETTINGS_FILE = DATA_DIR / "settings.json"
UPLOAD_LOCK_FILE = DATA_DIR / "upload.lock"

CLIENT_SECRET_FILE = CONFIG_DIR / "client_secret.json"
TOKEN_FILE = CONFIG_DIR / "token.json"

UPLOAD_TIMES = [
    item.strip()
    for item in os.environ.get("UPLOAD_TIMES", os.environ.get("UPLOAD_TIME", "08:00,20:00")).split(",")
    if item.strip()
]
WEB_PORT = int(os.environ.get("WEB_PORT", "8090"))
PRIVACY_STATUS = os.environ.get("PRIVACY_STATUS", "public")
MADE_FOR_KIDS = os.environ.get("MADE_FOR_KIDS", "false").lower() == "true"

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.force-ssl",
]

