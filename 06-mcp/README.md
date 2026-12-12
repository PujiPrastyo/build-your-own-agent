# Chapter 6: MCP, Tools From Anywhere

> **Goal:** write an MCP server *and* an MCP client from scratch, with no SDK, and see that MCP is smaller than it sounds.

## The idea

Until now, every tool lived inside our agent as a Python function. That doesn't scale: every agent would need its own GitHub tool, its own database tool, and so on.

**MCP (Model Context Protocol)** moves tools into separate programs called *servers*. Any agent (*client*) can start a server, ask what tools it has, and call them. Write a tool once, use it everywhere.

On the wire it's surprisingly small: **JSON-RPC 2.0, one JSON object per line, over stdin/stdout.**

```text
client -> {"jsonrpc":"2.0","id":1,"method":"initialize","params":{...}}
server <- {"jsonrpc":"2.0","id":1,"result":{"serverInfo":{"name":"notes-from-scratch"},...}}
client -> {"jsonrpc":"2.0","method":"notifications/initialized"}
client -> {"jsonrpc":"2.0","id":2,"method":"tools/list"}
server <- {"jsonrpc":"2.0","id":2,"result":{"tools":[{"name":"add_note","inputSchema":{...}}]}}
client -> {"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"add_note","arguments":{...}}}
server <- {"jsonrpc":"2.0","id":3,"result":{"content":[{"type":"text","text":"Saved note #1"}]}}
```

## Read the code

- [`mcp_server.py`](mcp_server.py): a notes server. `handle()` answers `initialize`, `tools/list` and `tools/call`. Notice that **stdout is the protocol**, so logs go to stderr.
- [`agent.py`](agent.py): `MCPClient` starts any server as a subprocess, then converts MCP tools into Claude tools. That's nearly a no-op, since both use JSON Schema. The loop is the same as in Chapter 2, except `run_tool` forwards the call to the server.

## Run it

```bash
python 06-mcp/agent.py                                   # uses our notes server
python 06-mcp/agent.py npx -y @modelcontextprotocol/server-filesystem .   # any stdio MCP server
```

Because the server follows the standard, it also works in other MCP clients. For example, with Claude Code:

```bash
claude mcp add notes -- python /full/path/to/06-mcp/mcp_server.py
```

## Try it yourself

1. Type JSON into `python 06-mcp/mcp_server.py` by hand. Be the client!
2. Connect to **two** servers at once. How do you handle tools with the same name?
3. Add a `resources/list` method to the server (MCP can serve data, not just tools).
4. Rewrite the server in another language. The client won't notice.

---

**You made it.** You've built a chatbot, a tool-using agent, a coding agent, memory, RAG and MCP from scratch.

**Next up:** [Roadmap](../README.md#roadmap-help-build-the-next-chapters). Help write chapter 7!
