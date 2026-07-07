"""
Thin wrapper around the Gmail API.

Keeps all the Google-specific plumbing (auth refresh, MIME parsing/encoding,
base64) in one place so server.py can stay focused on defining MCP tools.
"""

import base64
from email.mime.text import MIMEText

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

TOKEN_FILE = "token.json"
SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/gmail.send",
]

_service = None  # cached Gmail API client


def get_service():
    """Return a cached, authenticated Gmail API client, refreshing the token if needed."""
    global _service
    if _service is not None:
        return _service

    creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)

    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
        with open(TOKEN_FILE, "w") as f:
            f.write(creds.to_json())

    _service = build("gmail", "v1", credentials=creds)
    return _service


def _header(headers, name):
    for h in headers:
        if h["name"].lower() == name.lower():
            return h["value"]
    return ""


def _extract_body(payload):
    """Walk a Gmail message payload and return the plain-text body."""
    if payload.get("mimeType") == "text/plain" and "data" in payload.get("body", {}):
        return base64.urlsafe_b64decode(payload["body"]["data"]).decode("utf-8", errors="replace")

    for part in payload.get("parts", []):
        text = _extract_body(part)
        if text:
            return text

    # Fall back to HTML if no plain-text part exists.
    if payload.get("mimeType") == "text/html" and "data" in payload.get("body", {}):
        return base64.urlsafe_b64decode(payload["body"]["data"]).decode("utf-8", errors="replace")

    return ""


def list_messages(max_results=10, query=None):
    """List message summaries (id, from, subject, snippet). Optionally filtered by query."""
    service = get_service()
    params = {"userId": "me", "maxResults": max_results}
    if query:
        params["q"] = query

    resp = service.users().messages().list(**params).execute()
    message_refs = resp.get("messages", [])

    summaries = []
    for ref in message_refs:
        msg = (
            service.users()
            .messages()
            .get(userId="me", id=ref["id"], format="metadata", metadataHeaders=["From", "Subject", "Date"])
            .execute()
        )
        headers = msg["payload"]["headers"]
        summaries.append(
            {
                "id": msg["id"],
                "from": _header(headers, "From"),
                "subject": _header(headers, "Subject"),
                "date": _header(headers, "Date"),
                "snippet": msg.get("snippet", ""),
            }
        )
    return summaries


def read_message(message_id):
    """Fetch full details and plain-text body of a single message."""
    service = get_service()
    msg = service.users().messages().get(userId="me", id=message_id, format="full").execute()
    headers = msg["payload"]["headers"]
    return {
        "id": msg["id"],
        "from": _header(headers, "From"),
        "to": _header(headers, "To"),
        "subject": _header(headers, "Subject"),
        "date": _header(headers, "Date"),
        "body": _extract_body(msg["payload"]),
    }


def send_message(to, subject, body):
    """Send a plain-text email. Returns the new message id and thread id."""
    service = get_service()

    mime_msg = MIMEText(body)
    mime_msg["to"] = to
    mime_msg["subject"] = subject

    raw = base64.urlsafe_b64encode(mime_msg.as_bytes()).decode("utf-8")
    sent = service.users().messages().send(userId="me", body={"raw": raw}).execute()
    return {"id": sent["id"], "thread_id": sent["threadId"]}
