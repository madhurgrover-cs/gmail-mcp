"""
Gmail MCP Server.

Exposes 4 tools over MCP (stdio transport by default):
  - list_messages
  - search_messages
  - read_message
  - send_message

Run standalone for testing with the MCP Inspector:
    npx @modelcontextprotocol/inspector python server.py

Or launched automatically by client.py.
"""

from mcp.server.fastmcp import FastMCP

import gmail_service

mcp = FastMCP("Gmail MCP Server")


@mcp.tool()
def list_messages(max_results: int = 10) -> list[dict]:
    """List the most recent messages in the inbox.

    Args:
        max_results: maximum number of messages to return (default 10).
    Returns:
        A list of message summaries: id, from, subject, date, snippet.
    """
    return gmail_service.list_messages(max_results=max_results)


@mcp.tool()
def search_messages(query: str, max_results: int = 10) -> list[dict]:
    """Search messages using Gmail's search syntax.

    Args:
        query: a Gmail search query, e.g. "from:boss@company.com is:unread"
               or "subject:invoice after:2026/01/01".
        max_results: maximum number of messages to return (default 10).
    Returns:
        A list of matching message summaries: id, from, subject, date, snippet.
    """
    return gmail_service.list_messages(max_results=max_results, query=query)


@mcp.tool()
def read_message(message_id: str) -> dict:
    """Read the full content of a single message.

    Args:
        message_id: the id of the message, as returned by list_messages or search_messages.
    Returns:
        Full message details including from, to, subject, date, and plain-text body.
    """
    return gmail_service.read_message(message_id)


@mcp.tool()
def send_message(to: str, subject: str, body: str) -> dict:
    """Send a plain-text email.

    Args:
        to: recipient email address.
        subject: email subject line.
        body: plain-text email body.
    Returns:
        The id and thread_id of the sent message.
    """
    return gmail_service.send_message(to, subject, body)


if __name__ == "__main__":
    mcp.run(transport="stdio")
