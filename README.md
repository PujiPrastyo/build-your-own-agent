<div align="center">

English · [简体中文](README.zh-CN.md) · [Bahasa Indonesia](README.id.md)

# Build Your Own Agent

**Learn how AI coding agents really work by building one from scratch.**

9 chapters · one small Python file each · no agent framework · every line explained

[![tests](https://github.com/PujiPrastyo/build-your-own-agent/actions/workflows/tests.yml/badge.svg)](../../actions/workflows/tests.yml)
![python](https://img.shields.io/badge/python-3.10%2B-blue)
![license](https://img.shields.io/badge/license-MIT-green)

</div>

---

Coding agents feel like magic: they read your code, run your tests, fix the bug, and explain what they did.

They aren't magic. **An agent is a loop:**

```text
        +---------------------------------------------+
        v                                             |
  [ messages ] --> model --> wants a tool? --yes--> run it, append result
                                  |
                                  no
                                  v
                              answer
```

That's it. Everything else (memory, RAG, MCP, permissions) is something you plug into that loop.
This repo builds it step by step, so by the end you can read any agent's source code and know what's going on, or write your own.

## The chapters

| # | Chapter | You build | Lines | Key idea |
|---|---------|-----------|------:|----------|
| 1 | [The Loop](01-the-loop/) | A chatbot | ~95 | The API is stateless. The conversation is just a list you resend. |
| 2 | [Tools](02-tools/) | An agent that can calculate, read files, tell time | ~180 | `stop_reason == "tool_use"` → run it → send the result back → loop. |
| 3 | [A Coding Agent](03-coding-agent/) | A mini coding agent: list, read, write, edit, run | ~220 | Precise edits, sandboxed paths, and a human approves every change. |
| 4 | [Memory](04-memory/) | An assistant that remembers you across sessions | ~170 | Short-term = the messages list. Long-term = a file the model writes to. |
| 5 | [RAG](05-rag/) | Q&A over your own docs, with citations | ~195 | BM25 search from scratch. No vector DB needed to start. |
| 6 | [MCP](06-mcp/) | An MCP server *and* client, no SDK | ~285 | Tools can live in other programs. MCP is JSON-RPC over stdin/stdout. |
| 7 | [Skills](07-skills/) | An agent that loads `SKILL.md` instructions on demand | ~200 | Show the model a menu. Load the full instructions only when needed. |
| 8 | [Subagents](08-subagents/) | An agent that delegates research to another agent | ~200 | A subagent is a tool that runs the loop again with a fresh messages list. |
| 9 | [Context Management](09-context-management/) | An agent that summarizes its own history when it gets too long | ~205 | Measure every call. Past a limit, replace the history with a summary. |

Each chapter is **one self-contained file** you can read top to bottom in ~10 minutes.
Chapters repeat a little code on purpose: you can open any single file and understand it without jumping around.

## Quickstart

```bash
git clone https://github.com/PujiPrastyo/build-your-own-agent
cd build-your-own-agent
pip install -r requirements.txt

ant auth login          # or: export ANTHROPIC_API_KEY=...
python 01-the-loop/agent.py
```

The examples use [Claude](https://platform.claude.com) through the official `anthropic` Python SDK. The SDK only sends the HTTP request. **The agent logic (the loop, the tools, memory, retrieval, MCP) is all written here, in plain Python.**

No API key yet? You can still read every chapter and run the full test suite offline:

```bash
python -m unittest discover -s tests -v
```

The tests replay scripted model responses, so they cost nothing. The MCP test even talks to a real MCP server.

## Who this is for

- Developers who use Claude Code, Cursor or Codex every day and want to know **what's actually happening**.
- Anyone about to build an agent at work who wants to understand the moving parts before reaching for a framework.
- Students. If you can read a `for` loop, you can follow this.

## What you'll be able to explain after this

- Why agents "forget", and the two kinds of memory that fix it
- What a tool call actually is on the wire, and how parallel tool calls come back
- Why good coding agents *edit* files instead of rewriting them
- How permission prompts work, and where to put them
- When RAG beats pasting everything into the prompt, and how ranking works
- What MCP is under the marketing, and how to write a server in ~100 lines
- What a skill is, and how an agent can have 50 of them without a giant prompt
- What a subagent is, and when delegating is worth the extra model calls
- What happens when a conversation gets too long, and how compaction fixes it

## Roadmap: help build the next chapters

| Chapter | Status |
|---|---|
| 10: Evals (how do you know your agent got better?) | 🔜 next |
| 11: Sandboxing (run untrusted commands safely) | 💡 planned |
| Ports: TypeScript · Go · Rust | 🙋 open for contributors |

Want to write one? See [CONTRIBUTING.md](CONTRIBUTING.md). Chapters, ports, translations and fixes are all welcome.

## FAQ

**Why not LangChain / an agent framework?**
Frameworks are great once you know what they do for you. This repo is the "knowing" part. After chapter 3 you'll recognize every framework's core.

**Why not the SDK's built-in tool runner?**
Same reason. The SDK can run the loop for you (`client.beta.messages.tool_runner`). Use it in production code once you've written the loop yourself here.

**Is chapter 3 safe to run?**
It asks before every write, edit and command, and refuses paths outside the folder you start it in. Still: run it in a scratch folder, not in your home directory.

**How much does it cost to try?**
A few chat turns per chapter. The tests are free.

**It says "Not signed in" or "No API credits left".**
Run `ant auth login` (or set `ANTHROPIC_API_KEY`). API usage is billed to your Claude Console organization, separately from any claude.ai subscription, so it needs credits: [platform.claude.com/buy_credits](https://platform.claude.com/buy_credits).

## License

MIT. Use it, fork it, teach with it.

If this helped you understand agents, a ⭐ helps others find it.
