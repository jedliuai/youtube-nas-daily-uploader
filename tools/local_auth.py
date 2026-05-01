from pathlib import Path

from google_auth_oauthlib.flow import InstalledAppFlow


ROOT = Path(__file__).resolve().parents[1]
CONFIG_DIR = ROOT / "config"
CLIENT_SECRET_FILE = CONFIG_DIR / "client_secret.json"
TOKEN_FILE = CONFIG_DIR / "token.json"
SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.force-ssl",
]


def main() -> None:
    if not CLIENT_SECRET_FILE.exists():
        raise FileNotFoundError(f"Missing client secret: {CLIENT_SECRET_FILE}")

    flow = InstalledAppFlow.from_client_secrets_file(str(CLIENT_SECRET_FILE), SCOPES)
    credentials = flow.run_local_server(
        host="localhost",
        port=0,
        authorization_prompt_message="Open this URL for YouTube authorization: {url}",
        success_message="Authorization complete. You can close this browser tab.",
        open_browser=True,
        prompt="consent",
    )

    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    TOKEN_FILE.write_text(credentials.to_json(), encoding="utf-8")
    print(f"Saved token to {TOKEN_FILE}")


if __name__ == "__main__":
    main()
