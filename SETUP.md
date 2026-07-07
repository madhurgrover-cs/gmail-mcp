# Setup Guide

Do these two things once, then you're ready to run the code.

## Part A — Google Cloud Console (one-time, ~10 min)

1. Go to https://console.cloud.google.com/ and log in with the Gmail account you want the server to control.
2. **Create a project**: top-left project dropdown → "New Project" → name it e.g. `gmail-mcp` → Create.
3. **Enable the Gmail API**: in the search bar at the top, type "Gmail API" → open it → click **Enable**.
4. **Configure the OAuth consent screen**:
   - Left sidebar → "APIs & Services" → "OAuth consent screen"
   - User Type: **External** → Create
   - Fill in app name (e.g. "Gmail MCP Intern Project"), your email as support/developer contact → Save and Continue through the remaining steps (you can skip scopes/test users screens for now, or add yourself as a test user when prompted — recommended).
5. **Create OAuth credentials**:
   - Left sidebar → "APIs & Services" → "Credentials" → "+ Create Credentials" → "OAuth client ID"
   - Application type: **Desktop app**
   - Name it anything → Create
   - Click **Download JSON** on the credential you just created.
6. Rename the downloaded file to `credentials.json` and place it in this project folder (`gmail-mcp/`).

That's it for Google Cloud. You now have a `credentials.json` that lets your app request access to your own Gmail account.

## Part B — Python environment

```bash
cd gmail-mcp
python3 -m venv venv
source venv/bin/activate      # on Windows: venv\Scripts\activate
pip install -r requirements.txt
```

## Part C — One-time login (generates token.json)

```bash
python auth.py
```

This opens your browser, asks you to log into the Gmail account and approve the requested permissions (read + send). After approving, it saves a `token.json` in this folder — this is your saved login, so you won't need to repeat this step. **Never commit or share `credentials.json` or `token.json`** — both grant access to your inbox.

## Part D — Run it

**Test the server alone with the MCP Inspector (recommended sanity check):**
```bash
npx @modelcontextprotocol/inspector python server.py
```
This opens a browser UI where you can manually call each tool and see the raw response.

**Or run the included client, which starts the server itself and calls a couple of tools automatically:**
```bash
python client.py
```

## Troubleshooting

- "Access blocked: app not verified" → click "Advanced" → "Go to [app name] (unsafe)". This is expected for apps in testing mode with only you as a test user.
- `token.json` exists but auth fails → delete it and re-run `python auth.py`.
- 403 errors calling Gmail API → make sure the Gmail API is enabled (Part A, step 3) and you approved both scopes during login.
