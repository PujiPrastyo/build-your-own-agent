"""
Chapter 9 - Context Management
==============================

The `messages` list only ever grows. Every file read and every answer is resent
on every call, so a long session gets slower and more expensive, until it no
longer fits in the model's context window and the API refuses the request.

The fix is called *compaction*, and it has three steps:

    1. measure:    the API reports how many tokens each call used
    2. summarize:  past a limit, ask the model to write down what matters
    3. replace:    start a new messages list from that summary

Run it (default: ask about this repo). The limit is tiny so you can watch it work:
    python 09-context-management/agent.py
    python 09-context-management/agent.py path/to/a/project
"""

import glob
import json
import os
import sys

MODEL = "claude-opus-5-6"
MAX_STEPS = 50
# Real agents compact at 100,000+ tokens. Keep the limit well below the model's
# window: the next tool results and the summary request itself must still fit.
CONTEXT_LIMIT = 10_000
DEFAULT_PROJECT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")

SYSTEM = """You answer questions about a software project. Use list_files and
read_file to find the answer, and cite files like [README.md:12]."""


# --- 1. Two read-only tools: an easy way to fill up the context --------------------

def make_tools(root):
    root = os.path.realpath(root)

    def list_files(pattern="**/*"):
        if ".." in pattern or os.path.isabs(pattern):
            raise PermissionError("pattern must stay inside the project folder")
        paths = [p.replace("\\", "/") for p in glob.glob(pattern, root_dir=root, recursive=True)
                 if os.path.isfile(os.path.join(root, p))]
        skip = ("node_modules", "__pycache__", "venv")
        paths = [p for p in paths if not any(part in skip for part in p.split("/"))]
        return "\n".join(sorted(paths)[:300]) or "(no matches)"

    def read_file(path, start=1):
        full = os.path.realpath(os.path.join(root, path))
        if os.path.commonpath([full, root]) != root:
            raise PermissionError(f"{path} is outside the project folder")
        with open(full, encoding="utf-8", errors="replace") as f:
            lines = f.readlines()
        # The cheapest token is the one you never add: read in pages of 200 lines.
        page = lines[start - 1:start + 199]
        text = "".join(f"{i:>5}  {line}" for i, line in enumerate(page, start))
        more = len(lines) - (start + 199)
        return text + (f"\n({more} more lines)" if more > 0 else "") or "(empty)"

    return {"list_files": list_files, "read_file": read_file}


TOOL_SCHEMAS = [
    {"name": "list_files", "description": "List files matching a glob pattern (default '**/*').",
     "input_schema": {"type": "object", "properties": {"pattern": {"type": "string"}}}},
    {"name": "read_file", "description": "Read 200 lines of a file, from line `start` (default 1).",
     "input_schema": {"type": "object",
                      "properties": {"path": {"type": "string"},
                                     "start": {"type": "integer", "minimum": 1}},
                      "required": ["path"]}},
]


def run_tool(tools, block):
    try:
        if block.name not in tools:
            raise ValueError(f"unknown tool {block.name}")
        content, is_error = tools[block.name](**block.input), False
    except Exception as e:
        content, is_error = f"Error: {e}", True
    return {"type": "tool_result", "tool_use_id": block.id,
            "content": content, "is_error": is_error}


# --- 2. Compaction ---------------------------------------------------------------

SUMMARIZE = """The conversation is getting too long, so it will be replaced by a
summary. Write that summary now, in under 400 words. Do not answer the latest
request: it will be kept word for word next to your summary. Include:
- what the user wants, plus any preferences or decisions they stated
- facts you found, with file names and line numbers
- what is already done, and what is left to do
Anything you leave out is forgotten."""


def compact(client, messages, request, log=print):
    """Return a new, short messages list that replaces the old one."""
    # Same conversation plus one instruction. tool_choice "none": write, don't act.
    response = ask_claude(client, messages + [{"role": "user", "content": SUMMARIZE}],
                          tool_choice={"type": "none"})
    summary = "".join(b.text for b in response.content if b.type == "text").strip()
    if response.stop_reason != "end_turn" or not summary:
        log("  [context] no usable summary, keeping the full history")
        return messages  # a long history beats a broken one
    log(f"  [context] compacted {len(messages)} messages into a {len(summary):,}-char summary")
    # Everything old goes, even the last few messages. The README explains why
    # keeping a few of them is harder than it looks.
    return [{"role": "user", "content":
             f"Summary of our conversation so far:\n<summary>\n{summary}\n</summary>\n\n"
             f"Continue from there. My latest request:\n{request}"}]


# --- 3. The loop, now with a size check -------------------------------------------

def ask_claude(client, messages, **extra):
    return client.beta.messages.create(
        model=MODEL,
        max_tokens=16000,
        system=SYSTEM,
        tools=TOOL_SCHEMAS,
        messages=messages,
        output_config={"effort": "medium"},
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        **extra,
    )


def run_agent(client, tools, chat, request, log=print):
    """`chat` holds the messages and the size of the last call, in tokens."""
    chat["messages"].append({"role": "user", "content": request})
    for _ in range(MAX_STEPS):
        # Check on every step, not once per question: one question can read 30 files.
        if chat["tokens"] > CONTEXT_LIMIT:
            chat["messages"] = compact(client, chat["messages"], request, log)
        response = ask_claude(client, chat["messages"])
        # What we sent + what came back = what the next call starts with.
        chat["tokens"] = response.usage.input_tokens + response.usage.output_tokens
        log(f"  [context] {chat['tokens']:,} of {CONTEXT_LIMIT:,} tokens")
        chat["messages"].append({"role": "assistant", "content": response.content})
        if response.stop_reason == "refusal":
            return "[the model declined]"
        if response.stop_reason != "tool_use":
            return "".join(b.text for b in response.content if b.type == "text")
        results = []
        for block in response.content:
            if block.type == "tool_use":
                log(f"  -> {block.name}({json.dumps(block.input)})")
                results.append(run_tool(tools, block))
        chat["messages"].append({"role": "user", "content": results})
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

    root = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_PROJECT
    if not os.path.isdir(root):
        sys.exit(f"Not a folder: {root}")
    client = anthropic.Anthropic()
    tools = make_tools(root)
    chat = {"messages": [], "tokens": 0}
    print(f"Chapter 9: context management, compacting above {CONTEXT_LIMIT:,} tokens")
    print("Try: 'Read the agent.py of every chapter and tell me how the loop changes.'\n")
    while True:
        try:
            user_text = input("you> ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if user_text in ("exit", "quit"):
            break
        if user_text:
            # Compaction swaps the list, so keep a copy instead of a position in it.
            before = {"messages": list(chat["messages"]), "tokens": chat["tokens"]}
            try:
                print(f"\nclaude> {run_agent(client, tools, chat, user_text)}\n")
            except Exception as error:
                problem = api_problem(error)
                if problem is None:
                    raise  # a bug in our code: keep the full traceback
                chat = before  # drop the failed turn so the history stays valid
                print(f"\n[!] {problem}\n")


if __name__ == "__main__":
    main()
