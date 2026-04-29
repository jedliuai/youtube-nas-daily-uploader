from pathlib import Path
from urllib.parse import parse_qs, urlparse
from wsgiref.simple_server import make_server

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

from .config import CLIENT_SECRET_FILE, SCOPES, TOKEN_FILE
import os


def save_credentials(credentials: Credentials) -> None:
    TOKEN_FILE.parent.mkdir(parents=True, exist_ok=True)
    TOKEN_FILE.write_text(credentials.to_json(), encoding="utf-8")


def load_credentials() -> Credentials:
    credentials = None

    if TOKEN_FILE.exists():
        credentials = Credentials.from_authorized_user_file(str(TOKEN_FILE), SCOPES)

    if credentials and credentials.expired and credentials.refresh_token:
        credentials.refresh(Request())
        save_credentials(credentials)

    if not credentials or not credentials.valid:
        raise RuntimeError(
            f"YouTube is not authorized yet. Run: python -m app.auth. "
            f"Expected token at {Path(TOKEN_FILE)}"
        )

    return credentials


def get_youtube_service():
    return build("youtube", "v3", credentials=load_credentials())


def authorize_from_console() -> None:
    if not CLIENT_SECRET_FILE.exists():
        raise FileNotFoundError(f"Missing OAuth client file: {CLIENT_SECRET_FILE}")

    port = int(os.environ.get("AUTH_PORT", "8080"))
    redirect_uri = f"http://localhost:{port}/"
    flow = InstalledAppFlow.from_client_secrets_file(str(CLIENT_SECRET_FILE), SCOPES)
    flow.redirect_uri = redirect_uri
    auth_url, expected_state = flow.authorization_url(
        access_type="offline",
        include_granted_scopes="true",
        prompt="consent",
    )

    print("Open this URL in your browser:")
    print(auth_url)

    result = {}

    def app(environ, start_response):
        query = parse_qs(urlparse(environ.get("RAW_URI") or environ.get("REQUEST_URI", "")).query)
        if not query:
            query = parse_qs(environ.get("QUERY_STRING", ""))

        result["code"] = query.get("code", [None])[0]
        result["state"] = query.get("state", [None])[0]
        result["error"] = query.get("error", [None])[0]

        body = "Authorization received. You can close this page."
        start_response("200 OK", [("Content-Type", "text/plain; charset=utf-8")])
        return [body.encode("utf-8")]

    with make_server("0.0.0.0", port, app) as server:
        server.handle_request()

    if result.get("error"):
        raise RuntimeError(f"OAuth authorization failed: {result['error']}")
    if result.get("state") != expected_state:
        raise RuntimeError("OAuth state mismatch.")
    if not result.get("code"):
        raise RuntimeError("OAuth callback did not include an authorization code.")

    code = result["code"]
    flow.fetch_token(code=code)
    save_credentials(flow.credentials)
    print(f"Authorization saved to {TOKEN_FILE}")
