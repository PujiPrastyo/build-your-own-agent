"""
Chapter 6 - An MCP server from scratch (no SDK)
===============================================

MCP (Model Context Protocol) is a standard way to plug tools into ANY agent.
Under the hood it is small: JSON-RPC 2.0 messages, one per line, over
stdin/stdout. This server speaks just enough of it to offer tools:

    initialize   ->  "hi, I'm a server and I have tools"
    tools/list   ->  the tool names + JSON schemas
    tools/call   ->  run a tool, return its output

Because it follows the standard, this server also works in other MCP clients
(Claude Code, Claude Desktop, ...), not just in our agent.

Run directly to poke at it by hand (type JSON, one message per line):
    python 06-mcp/mcp_server.py
"""

import json
import os
import sys

NOTES_FILE = os.environ.get("NOTES_FILE", "notes.json")
SUPPORTED_VERSIONS = ["2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05"]


# --- The tools this server offers ------------------------------------------------

def _load():
    if not os.path.exists(NOTES_FILE):
        return []
    with open(NOTES_FILE, encoding="utf-8") as f:
        return json.load(f)


def add_note(title, body):
    notes = _load() + [{"title": title, "body": body}]
    with open(NOTES_FILE, "w", encoding="utf-8") as f:
        json.dump(notes, f, indent=2)
    return f"Saved note #{len(notes)}: {title}"


def search_notes(query=""):
    hits = [n for n in _load() if query.lower() in (n["title"] + n["body"]).lower()]
    return "\n".join(f"- {n['title']}: {n['body']}" for n in hits) or "No notes found."


S = {"type": "string"}
TOOLS = {
    "add_note": (add_note, "Save a note with a title and a body.",
                 {"type": "object", "properties": {"title": S, "body": S},
                  "required": ["title", "body"]}),
    "search_notes": (search_notes, "Find notes containing some text (empty = all notes).",
                     {"type": "object", "properties": {"query": S}}),
}


# --- The protocol: JSON-RPC 2.0 over stdio -----------------------------------------

def handle(method, params):
    if method == "initialize":
        asked = params.get("protocolVersion")
        return {
            "protocolVersion": asked if asked in SUPPORTED_VERSIONS else SUPPORTED_VERSIONS[0],
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "notes-from-scratch", "version": "1.0.0"},
        }
    if method == "ping":
        return {}
    if method == "tools/list":
        return {"tools": [{"name": name, "description": desc, "inputSchema": schema}
                          for name, (_, desc, schema) in TOOLS.items()]}
    if method == "tools/call":
        name, args = params["name"], params.get("arguments") or {}
        if name not in TOOLS:
            raise LookupError(f"Unknown tool: {name}")
        try:
            text, is_error = str(TOOLS[name][0](**args)), False
        except Exception as e:  # a failing tool is a result, not a protocol error
            text, is_error = f"Error: {e}", True
        return {"content": [{"type": "text", "text": text}], "isError": is_error}
    raise LookupError(f"Method not found: {method}")


def main():
    # stdout is the protocol channel: log to stderr only.
    print("notes MCP server ready", file=sys.stderr)
    for line in sys.stdin:
        if not line.strip():
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": None,
                                         "error": {"code": -32700, "message": "Parse error"}}) + "\n")
            sys.stdout.flush()
            continue
        if "id" not in msg:
            continue  # a notification (e.g. notifications/initialized): no reply
        try:
            reply = {"jsonrpc": "2.0", "id": msg["id"],
                     "result": handle(msg.get("method"), msg.get("params") or {})}
        except LookupError as e:
            reply = {"jsonrpc": "2.0", "id": msg["id"],
                     "error": {"code": -32601, "message": str(e)}}
        sys.stdout.write(json.dumps(reply) + "\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
