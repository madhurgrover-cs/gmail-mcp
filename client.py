

import asyncio
import json
import os

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from google import genai
from google.genai import types

SERVER_PARAMS = StdioServerParameters(
    command="python",
    args=["server.py"],
)

MODEL_NAME = "gemini-2.5-flash"  # fast + free-tier friendly

SYSTEM_INSTRUCTION = (
    "You are a helpful Gmail assistant. You have tools to list, search, read, "
    "and send emails. Use them when the user's request needs real inbox data "
    "or needs an email sent. When you get tool results back, summarize them "
    "for the user in clear, natural language -- don't just dump raw JSON. "
    "Before sending an email on the user's behalf, briefly confirm the "
    "recipient, subject, and body with the user if they weren't explicit."
)


def mcp_tools_to_gemini_tool(mcp_tools) -> types.Tool:
    """Convert MCP Tool objects (name, description, inputSchema) into a single
    Gemini Tool made up of FunctionDeclarations. MCP's inputSchema is already
    JSON Schema, so we can pass it straight through as parameters_json_schema.
    """
    declarations = []
    for tool in mcp_tools:
        declarations.append(
            types.FunctionDeclaration(
                name=tool.name,
                description=tool.description or "",
                parameters_json_schema=tool.inputSchema,
            )
        )
    return types.Tool(function_declarations=declarations)


def _extract_tool_text(result) -> str:
    """Pull text content out of an MCP CallToolResult (same shape the old
    client's _print_result used)."""
    parts = []
    for block in result.content:
        if block.type == "text":
            parts.append(block.text)
    return "\n".join(parts) if parts else "(no content returned)"


async def run_turn(session: ClientSession, gemini_client: genai.Client, gemini_tool: types.Tool, contents: list):
    """Send the conversation so far to Gemini, handle any function calls by
    executing them against the real MCP server, and loop until Gemini
    produces a final text answer (not just more function calls)."""

    config = types.GenerateContentConfig(
        system_instruction=SYSTEM_INSTRUCTION,
        tools=[gemini_tool],
    )

    while True:
        response = gemini_client.models.generate_content(
            model=MODEL_NAME,
            contents=contents,
            config=config,
        )

        candidate = response.candidates[0]
        function_calls = [
            part.function_call
            for part in candidate.content.parts
            if part.function_call is not None
        ]

        # Always append the model's turn (text and/or function calls) to history
        contents.append(candidate.content)

        if not function_calls:
            # No tool calls -- this is Gemini's final answer for this turn
            return response.text

        # Execute each requested tool call for real, via MCP
        function_response_parts = []
        for fc in function_calls:
            tool_name = fc.name
            tool_args = dict(fc.args) if fc.args else {}
            print(f"  [calling tool: {tool_name}({tool_args})]")

            try:
                result = await session.call_tool(tool_name, tool_args)
                result_text = _extract_tool_text(result)
                # Gmail data often isn't valid JSON as a single string already,
                # but try to parse it so Gemini gets structured data if possible
                try:
                    payload = json.loads(result_text)
                except json.JSONDecodeError:
                    payload = {"result": result_text}
            except Exception as e:
                payload = {"error": str(e)}

            function_response_parts.append(
                types.Part.from_function_response(
                    name=tool_name,
                    response=payload,
                )
            )

        # Feed the tool results back to Gemini as a "user" turn (function role)
        contents.append(types.Content(role="user", parts=function_response_parts))
        # Loop again -- Gemini may call more tools, or may now answer in text


async def main():
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        print("ERROR: GEMINI_API_KEY environment variable is not set.")
        print('Get a free key at https://aistudio.google.com/apikey, then run:')
        print('  $env:GEMINI_API_KEY="your-key-here"   (PowerShell)')
        return

    gemini_client = genai.Client(api_key=api_key)

    async with stdio_client(SERVER_PARAMS) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            tools = await session.list_tools()
            print("=== Available tools ===")
            for tool in tools.tools:
                print(f"- {tool.name}: {tool.description}")
            print()

            gemini_tool = mcp_tools_to_gemini_tool(tools.tools)

            contents: list[types.Content] = []

            print("Gmail assistant ready. Type a request, or 'quit' to exit.")
            print("e.g. 'show me my last 5 emails' or 'search for unread emails'")
            print()

            while True:
                user_input = input("You: ").strip()
                if not user_input:
                    continue
                if user_input.lower() in ("quit", "exit"):
                    break

                contents.append(types.Content(role="user", parts=[types.Part.from_text(text=user_input)]))

                try:
                    answer = await run_turn(session, gemini_client, gemini_tool, contents)
                except Exception as e:
                    answer = f"(error talking to Gemini: {e})"

                print(f"\nAssistant: {answer}\n")


if __name__ == "__main__":
    asyncio.run(main())
