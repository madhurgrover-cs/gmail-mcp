"""
Run this once to authenticate with Google and generate token.json.

Requires credentials.json in this same folder (see SETUP.md, Part A).
"""

from google_auth_oauthlib.flow import InstalledAppFlow

# Read-only access to list/search/read mail, plus permission to send mail.
# (gmail.send does NOT grant read access, and gmail.readonly does NOT grant
# send access, which is why we request both.)
SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/gmail.send",
]

CREDENTIALS_FILE = "credentials.json"
TOKEN_FILE = "token.json"


def main():
    flow = InstalledAppFlow.from_client_secrets_file(CREDENTIALS_FILE, SCOPES)
    creds = flow.run_local_server(port=0)

    with open(TOKEN_FILE, "w") as f:
        f.write(creds.to_json())

    print(f"Success. Saved credentials to {TOKEN_FILE}.")
    print("You can now run: python server.py  (or python client.py)")


if __name__ == "__main__":
    main()
