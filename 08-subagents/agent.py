"""
Chapter 8 - Subagents
=====================

Ask an agent about a big project and it reads file after file. Every one of
them stays in the `messages` list, gets resent on every call, and buries the
thing you asked about.

The fix: let the agent hand the reading to a *subagent*. That sounds fancy, but
a subagent is only this:

    a tool whose function runs the agent loop again, with a NEW messages list

The subagent reads 20 files, writes a short report, and its messages are thrown
away. The main agent only ever sees the report.

Run it (default: ask about this repo):
    python 08-subagents/agent.py
    python 08-subagents/agent.py path/to/a/project
"""

import glob
import json
import os
import sys

MODEL = "claude-opus-5-6"
MAX_STEPS = 50
DEFAULT_PROJECT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


# --- 1. The loop: same as before, but the agent is now a parameter ---------------

def ask_claude(client, agent, messages):
    return client.beta.messages.create(
        model=MODEL,
        max_tokens=16000,
        system=agent["system"],
        tools=[t["schema"] for t in agent["tools"].values()],
        messages=messages,
        output_config={"effort": "medium"},
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
    )


def run_tool(agent, block):
    try:
        if block.name not in agent["tools"]:
            raise ValueError(f"unknown tool {block.name}")
        content, is_error = agent["tools"][block.name]["fn"](**block.input), False
    except Exception as e:
        content, is_error = f"Error: {e}", True
    return {"type": "tool_result", "tool_use_id": block.id,
            "content": content, "is_error": is_error}


def run_agent(client, agent, messages, log=print):
    """An agent = a system prompt + tools. This runs any of them."""
    for _ in range(MAX_STEPS):
        response = ask_claude(client, agent, messages)
        messages.append({"role": "assistant", "content": response.content})
        if response.stop_reason == "refusal":
            return "[the model declined]"
        if response.stop_reason != "tool_use":
            return "".join(b.text for b in response.content if b.type == "text")
        results = []
        for block in response.content:
            if block.type == "tool_use":
                log(f"  [{agent['name']}] {block.name}({json.dumps(block.input)[:150]})")
                results.append(run_tool(agent, block))
        messages.append({"role": "user", "content": results})
    return "[stopped: reached MAX_STEPS]"


# --- 2. Two read-only tools ------------------------------------------------------

def tool(fn, description, properties, required=()):
    return {"fn": fn, "schema": {
        "name": fn.__name__, "description": description,
        "input_schema": {"type": "object", "properties": properties,
                         "required": list(required)},
    }}


def make_file_tools(root):
    root = os.path.realpath(root)

    def list_files(pattern="**/*"):
        if ".." in pattern or os.path.isabs(pattern):
            raise PermissionError("pattern must stay inside the project folder")
        skip = ("node_modules", "__pycache__", "venv")
        paths = [p.replace("\\", "/") for p in glob.glob(pattern, root_dir=root, recursive=True)
                 if os.path.isfile(os.path.join(root, p))]
        paths = [p for p in paths if not any(part in skip for part in p.split("/"))]
        return "\n".join(sorted(paths)[:500]) or "(no matches)"

    def read_file(path):
        full = os.path.realpath(os.path.join(root, path))
        if os.path.commonpath([full, root]) != root:
            raise PermissionError(f"{path} is outside the project folder")
        with open(full, encoding="utf-8", errors="replace") as f:
            lines = f.readlines()[:2000]
        return "".join(f"{i:>5}  {line}" for i, line in enumerate(lines, 1)) or "(empty file)"

    S = {"type": "string"}
    return {
        "list_files": tool(list_files, "List files matching a glob pattern (default '**/*').",
                           {"pattern": S}),
        "read_file": tool(read_file, "Read a text file, with line numbers.",
                          {"path": S}, ["path"]),
    }


# --- 3. The subagent: a tool that runs the loop ------------------------------------

def make_delegate(client, subagent, log=print):
    def delegate(task):
        messages = [{"role": "user", "content": task}]  # <- the whole trick: a fresh list
        report = run_agent(client, subagent, messages, log)
        read = sum(len(result["content"]) for m in messages[1:] if m["role"] == "user"
                   for result in m["content"])
        log(f"  [{subagent['name']}] read {read:,} chars, reported {len(report):,}")
        return report  # `messages` disappears here; only the report survives

    return tool(delegate,
                "Give a research task to a subagent that can list and read the project's "
                "files. It can NOT see this conversation, so the task must be complete: "
                "what to find out, where to look, and what to report back.",
                {"task": {"type": "string"}}, ["task"])


def make_agents(client, root, log=print):
    files = make_file_tools(root)
    researcher = {
        "name": "researcher",
        "system": "You research a project's files for another agent. Read what you need, "
                  "then answer the task in under 200 words. Cite files like [README.md:12]. "
                  "Your answer is all the other agent will see. Say so if you can't find "
                  "something; don't guess.",
        "tools": files,  # no `delegate`: subagents can't start more subagents
    }
    return {
        "name": "main",
        "system": "You answer questions about a software project. You can list its files but "
                  "not read them: delegate the reading to a subagent. Split a big question "
                  "into separate tasks. Then combine the reports into one answer and keep "
                  "their file citations.",
        "tools": {"list_files": files["list_files"],
                  "delegate": make_delegate(client, researcher, log)},
    }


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
    agent = make_agents(client, root)
    messages = []
    print(f"Chapter 8: subagents, working in {os.path.realpath(root)}")
    print("Try: 'How do chapters 4 and 7 differ in what they put in the system prompt?'\n")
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
                print(f"\nclaude> {run_agent(client, agent, messages)}\n")
            except Exception as error:
                problem = api_problem(error)
                if problem is None:
                    raise  # a bug in our code: keep the full traceback
                del messages[start:]  # drop the failed turn so the history stays valid
                print(f"\n[!] {problem}\n")


if __name__ == "__main__":
    main()
