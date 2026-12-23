"""
Chapter 6 - MCP: tools from anywhere
====================================

Until now every tool was a Python function inside our agent. MCP flips that:
tools live in separate programs (servers), written in any language, and any
agent can discover and use them at runtime.

This file is an MCP *client* in ~60 lines (no SDK): it starts a server as a
subprocess, asks what tools it has, and forwards the model's tool calls to it.

Run with our from-scratch server:
    python 06-mcp/agent.py python 06-mcp/mcp_server.py

...or with any other stdio MCP server, for example:
    python 06-mcp/agent.py npx -y @modelcontextprotocol/server-filesystem .
"""

import json
import os
import subprocess
import sys

MODEL = "claude-opus-5-6"
MAX_STEPS = 50
PROTOCOL_VERSION = "2025-06-18"


class MCPClient:
    def __init__(self, command):
        self.proc = subprocess.Popen(
            command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            text=True, encoding="utf-8", bufsize=1,
            shell=sys.platform == "win32",  # lets Windows find npx.cmd and friends
        )
        self.next_id = 0
        info = self.request("initialize", {
            "protocolVersion": PROTOCOL_VERSION,
            "capabilities": {},
            "clientInfo": {"name": "build-your-own-agent", "version": "1.0.0"},
        })
        self.server_name = info.get("serverInfo", {}).get("name", "server")
        self.notify("notifications/initialized")

    def _send(self, msg):
        self.proc.stdin.write(json.dumps(msg) + "\n")
        self.proc.stdin.flush()

    def notify(self, method, params=None):
        self._send({"jsonrpc": "2.0", "method": method, **({"params": params} if params else {})})

    def request(self, method, params=None):
        self.next_id += 1
        self._send({"jsonrpc": "2.0", "id": self.next_id, "method": method,
                    "params": params or {}})
        while True:  # skip server notifications/logs until our answer arrives
            line = self.proc.stdout.readline()
            if not line:
                raise ConnectionError("MCP server exited")
            msg = json.loads(line)
            if msg.get("id") == self.next_id and "method" not in msg:
                if "error" in msg:
                    raise RuntimeError(msg["error"].get("message"))
                return msg["result"]

    def list_tools(self):
        """MCP tool -> Claude tool. The schemas are already JSON Schema."""
        return [{"name": t["name"], "description": t.get("description", ""),
                 "input_schema": t.get("inputSchema", {"type": "object"})}
                for t in self.request("tools/list")["tools"]]

    def call_tool(self, name, arguments):
        result = self.request("tools/call", {"name": name, "arguments": arguments})
        text = "\n".join(c.get("text", f"[{c.get('type')} content]")
                         for c in result.get("content", []))
        return text, bool(result.get("isError"))

    def close(self):
        self.proc.stdin.close()  # EOF on stdin = "please shut down"
        self.proc.wait(timeout=5)
        self.proc.stdout.close()


# --- The loop: exactly Chapter 2, but tools come from the server -----------------

def ask_claude(client, messages, tools):
    return client.beta.messages.create(
        model=MODEL,
        max_tokens=16000,
        tools=tools,
        messages=messages,
        output_config={"effort": "medium"},
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
    )


def run_agent(client, messages, mcp, tools, log=print):
    for _ in range(MAX_STEPS):
        response = ask_claude(client, messages, tools)
        messages.append({"role": "assistant", "content": response.content})
        if response.stop_reason == "refusal":
            return "[the model declined]"
        if response.stop_reason != "tool_use":
            return "".join(b.text for b in response.content if b.type == "text")
        results = []
        for block in response.content:
            if block.type == "tool_use":
                log(f"  -> [{mcp.server_name}] {block.name}({json.dumps(block.input)})")
                try:
                    content, is_error = mcp.call_tool(block.name, block.input)
                except Exception as e:
                    content, is_error = f"Error: {e}", True
                results.append({"type": "tool_result", "tool_use_id": block.id,
                                "content": content, "is_error": is_error})
        messages.append({"role": "user", "content": results})
    return "[stopped: reached MAX_STEPS]"


def api_problem(error):
    """Turn an API error into one line you can act on. None means: a real bug."""
    text, status = str(error), getattr(error, "status_code", None)
    kind = type(error).__name__
    if status == 401 or kind == "CredentialsError" or "resolve authentication" in text:
        return "Not signed in. Run `ant auth login` (or set ANTHROPIC_API_KEY), then retry."
    if "credit balance" in text:
        return "No API credits left. Add some at https://platform.claude.com/buy_credits"
    if status == 429 or (status or 0) >= 500:
        return "The API is busy or rate-limited. Wait a moment, then try again."
    if kind in ("APIConnectionError", "APITimeoutError"):
        return "Could not reach the API. Check your internet connection."
    return text.splitlines()[0][:300] if status else None


def main():
    import anthropic

    here = os.path.dirname(os.path.abspath(__file__))
    command = sys.argv[1:] or [sys.executable, os.path.join(here, "mcp_server.py")]
    mcp = MCPClient(command)
    tools = mcp.list_tools()
    print(f"Chapter 6: connected to '{mcp.server_name}' with tools: "
          f"{', '.join(t['name'] for t in tools)}\n")

    client = anthropic.Anthropic()
    messages = []
    try:
        while True:
            try:
                user_text = input("you> ").strip()
            except (EOFError, KeyboardInterrupt):
                break
            if user_text in ("exit", "quit"):
                break
            if user_text:
                start = len(messages)
                try:
                    messages.append({"role": "user", "content": user_text})
                    print(f"\nclaude> {run_agent(client, messages, mcp, tools)}\n")
                except Exception as error:
                    problem = api_problem(error)
                    if problem is None:
                        raise  # a bug in our code: keep the full traceback
                    del messages[start:]  # drop the failed turn so the history stays valid
                    print(f"\n[!] {problem}\n")
    finally:
        mcp.close()


if __name__ == "__main__":
    main()
