"""
Minimal MCP client.

Starts server.py as a subprocess over stdio, lists the tools it exposes,
then calls a couple of them as a demo. No LLM involved here -- this proves
the client <-> server protocol plumbing works on its own.
"""

import asyncio
import json

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

SERVER_PARAMS = StdioServerParameters(
    command="python",
    args=["server.py"],
)


def _print_result(result):
    # Tool results come back as a list of content blocks; for our tools
    # that's a single text block containing JSON.
    for block in result.content:
        if block.type == "text":
            try:
                print(json.dumps(json.loads(block.text), indent=2))
            except json.JSONDecodeError:
                print(block.text)


async def main():
    async with stdio_client(SERVER_PARAMS) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            tools = await session.list_tools()
            print("=== Available tools ===")
            for tool in tools.tools:
                print(f"- {tool.name}: {tool.description}")
            print()

            print("=== Calling list_messages(max_results=5) ===")
            result = await session.call_tool("list_messages", {"max_results": 5})
            _print_result(result)
            print()

            print('=== Calling search_messages(query="is:unread") ===')
            result = await session.call_tool("search_messages", {"query": "is:unread", "max_results": 5})
            _print_result(result)

            # Uncomment to test sending an email (be careful -- this sends for real):
            # print("\n=== Calling send_message ===")
            # result = await session.call_tool(
            #     "send_message",
            #     {"to": "yourself@example.com", "subject": "Test from MCP", "body": "Hello from my Gmail MCP client!"},
            # )
            # _print_result(result)


if __name__ == "__main__":
    asyncio.run(main())
