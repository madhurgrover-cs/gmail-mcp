# Gmail MCP Server

A lightweight [Model Context Protocol (MCP)](https://modelcontextprotocol.io/) server that exposes your Gmail inbox to an LLM as a set of tools, along with a reference client that connects those tools to Google's Gemini API.

This lets you interact with your Gmail account using natural language.

### Example

```text
You: show me my last 3 emails

[calling tool: list_messages({'max_results': 3})]

Assistant: Here are your 3 most recent messages:

1. GitHub — "[gmail-mcp] CI passed" (today 09:14)
2. Jane Doe — "Re: lunch?" (yesterday 18:02)
3. AWS — "Your monthly invoice is ready" (Mon 06:00)
```

---

## What's Included

| File               | Purpose                                                                                                               |
| ------------------ | --------------------------------------------------------------------------------------------------------------------- |
| `server.py`        | MCP server that defines and exposes the Gmail tools over stdio.                                                       |
| `gmail_service.py` | Thin wrapper around the Gmail API for authentication, MIME parsing, message decoding, and API operations.             |
| `auth.py`          | Handles one-time Google OAuth authentication and generates `token.json`.                                              |
| `client.py`        | Reference Gemini client that launches the MCP server, exposes its tools to Gemini, and runs an interactive chat loop. |
| `SETUP.md`         | Detailed, step-by-step Google Cloud and environment setup instructions.                                               |
| `requirements.txt` | Python dependencies required by the server and client.                                                                |

---

## Tools Exposed by the Server

The MCP server provides four Gmail tools:

| Tool                                     | Description                                                                             |
| ---------------------------------------- | --------------------------------------------------------------------------------------- |
| `list_messages(max_results=10)`          | Lists the most recent messages in the inbox.                                            |
| `search_messages(query, max_results=10)` | Searches messages using Gmail search syntax, such as `from:boss@company.com is:unread`. |
| `read_message(message_id)`               | Fetches the full headers and plain-text body of a specific message.                     |
| `send_message(to, subject, body)`        | Sends a plain-text email.                                                               |

### Message Results

Each message returned by `list_messages` or `search_messages` contains:

* `id`
* `from`
* `subject`
* `date`
* `snippet`

---

## Requirements

* Python 3.10+
* A Google account
* A Google Cloud project with the Gmail API enabled
* A Gemini API key (only required when using `client.py`)

All required Python dependencies, including `google-genai`, are listed in `requirements.txt`.

---

## Setup

For the complete Google Cloud configuration and OAuth walkthrough, see [`SETUP.md`](SETUP.md).

The basic setup is:

### 1. Create a virtual environment

#### Windows

```powershell
python -m venv venv
venv\Scripts\activate
```

#### macOS / Linux

```bash
python3 -m venv venv
source venv/bin/activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure Google OAuth

Create a desktop OAuth client in Google Cloud Console and download the credentials file.

Place the downloaded file in the project root and rename it:

```text
credentials.json
```

### 4. Authenticate with Google

Run:

```bash
python auth.py
```

A browser window will open asking you to authorize the application.

After successful authentication, the OAuth token will be saved as:

```text
token.json
```

The server requests the following OAuth scopes:

* `gmail.readonly` — required for listing, searching, and reading messages
* `gmail.send` — required for sending messages

---

## Running the Server

### Option 1: MCP Inspector

You can run the server directly with the MCP Inspector:

```bash
npx @modelcontextprotocol/inspector python server.py
```

This opens a browser-based interface where you can:

* Inspect the available MCP tools
* Call tools manually
* View tool inputs and outputs
* Debug the MCP server

---

## Running the Gemini Client

`client.py` provides an interactive natural-language interface to your Gmail account.

It:

1. Starts `server.py` as a subprocess.
2. Connects to the server over MCP/stdio.
3. Converts the MCP tool definitions into Gemini function declarations.
4. Sends your request to Gemini.
5. Executes any Gmail tools requested by Gemini.
6. Sends the tool results back to Gemini.
7. Prints Gemini's final response.

### Windows PowerShell

```powershell
$env:GEMINI_API_KEY="your-key-here"
python client.py
```

### macOS / Linux

```bash
export GEMINI_API_KEY="your-key-here"
python client.py
```

You can obtain a Gemini API key from [Google AI Studio](https://aistudio.google.com/apikey).

### Example

```text
You: Find unread emails from my professor

Gemini: I'll search your inbox for unread messages from your professor.

[calling tool: search_messages(...)]
```

Type:

```text
quit
```

to exit the client.

### Email Confirmation

Before sending an email on your behalf, the client is instructed to confirm the following with you:

* Recipient
* Subject
* Body

This provides an additional confirmation step before an email is sent.

---

## Using the Server with Another MCP Client

The server can also be connected to any MCP-compatible client.

Example configuration:

```json
{
  "command": "python",
  "args": ["server.py"],
  "cwd": "/path/to/gmail-mcp"
}
```

The exact configuration format may vary depending on the MCP client you are using.

---

## Architecture

```text
                    ┌─────────────────┐
                    │    User Input   │
                    └────────┬────────┘
                             │
                             ▼
                    ┌─────────────────┐
                    │    client.py    │
                    │                 │
                    │  Gemini API     │
                    │  Tool Calling   │
                    └───────┬─────────┘
                            │
                     MCP over stdio
                            │
                            ▼
                    ┌─────────────────┐
                    │    server.py    │
                    │                 │
                    │   MCP Tools     │
                    └───────┬─────────┘
                            │
                            ▼
                  ┌─────────────────────┐
                  │  gmail_service.py   │
                  │                     │
                  │ Gmail API wrapper   │
                  └──────────┬──────────┘
                             │
                             ▼
                    ┌─────────────────┐
                    │    Gmail API    │
                    └─────────────────┘
```

Gemini decides which tool to call based on the user's request. The MCP server executes the requested operation against the Gmail API and returns the result to the client.

---

## Security

This project handles access to your Gmail account. Keep your credentials secure.

### Never commit these files

```text
credentials.json
token.json
```

Both files provide access to your Google account and are included in `.gitignore`.

**Never commit or share them publicly.**

If authentication stops working, remove the existing token and authenticate again:

```bash
rm token.json
python auth.py
```

On Windows:

```powershell
Remove-Item token.json
python auth.py
```

### OAuth Verification

If you see:

```text
Access blocked: App has not completed the Google verification process
```

when using a project in testing mode, follow Google's displayed testing/authorization flow. For a personal development project, Google may show an advanced option allowing you to continue to the configured application.

---

## Project Flow

```text
User
 │
 ▼
client.py
 │
 ├──────────────► Gemini API
 │                    │
 │              decides which
 │              tool to call
 │                    │
 │◄───────────────────┘
 │
 │ MCP over stdio
 ▼
server.py
 │
 ▼
gmail_service.py
 │
 ▼
Gmail API
```

The separation between the MCP server and the Gemini client means the Gmail tools can be reused by other MCP-compatible clients without requiring `client.py`.

---


