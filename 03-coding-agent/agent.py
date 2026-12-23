"""
Chapter 3 - A Coding Agent
==========================

Same loop as Chapter 2. Different tools. Suddenly it can write software.

A coding agent is mostly five tools: list, read, write, edit, run.
The hard parts are not the AI - they are *safety* (ask before changing
anything) and *good tool design* (precise edits instead of rewriting files).

Run it inside a project folder you don't mind it touching:
    cd some/scratch/project
    python path/to/03-coding-agent/agent.py
"""

import glob
import json
import os
import platform
import subprocess

MODEL = "claude-opus-5-5"
MAX_STEPS = 100
ROOT = os.path.abspath(os.getcwd())


# --- Safety: stay inside the project, ask before acting -----------------------

def safe_path(path):
    """Resolve a path and refuse anything outside the project folder."""
    full = os.path.abspath(os.path.join(ROOT, path))
    if os.path.commonpath([full, ROOT]) != ROOT:
        raise PermissionError(f"{path} is outside the project folder")
    return full


def ask_human(action):
    """Human-in-the-loop: the agent proposes, you decide."""
    answer = input(f"\n  ? Allow: {action}\n    [y/N] ").strip().lower()
    return answer in ("y", "yes")


approve = ask_human  # tests swap this for an auto-approver


class Declined(Exception):
    pass


def require_approval(action):
    if not approve(action):
        raise Declined("The user declined this action. Ask them what to do instead.")


# --- The five tools -----------------------------------------------------------

def list_files(pattern="**/*"):
    if ".." in pattern or os.path.isabs(pattern):
        raise PermissionError("pattern must stay inside the project folder")
    skip = (".git", "node_modules", "__pycache__", ".venv")
    paths = [p for p in glob.glob(pattern, root_dir=ROOT, recursive=True)
             if not any(part in skip for part in p.replace("\\", "/").split("/"))]
    return "\n".join(sorted(paths)[:500]) or "(no matches)"


def read_file(path):
    with open(safe_path(path), encoding="utf-8", errors="replace") as f:
        lines = f.readlines()
    # Line numbers help the model point at exact places.
    return "".join(f"{i:>5}  {line}" for i, line in enumerate(lines[:2000], 1))


def write_file(path, content):
    full = safe_path(path)
    require_approval(f"write {len(content)} chars to {path}")
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8") as f:
        f.write(content)
    return f"Wrote {path}"


def edit_file(path, old_text, new_text):
    """Replace one exact snippet. Much safer than rewriting a whole file."""
    full = safe_path(path)
    with open(full, encoding="utf-8") as f:
        text = f.read()
    count = text.count(old_text)
    if count != 1:
        raise ValueError(f"old_text must appear exactly once, found {count} times. "
                         "Include more surrounding lines to make it unique.")
    require_approval(f"edit {path}:\n    - {old_text[:200]!r}\n    + {new_text[:200]!r}")
    with open(full, "w", encoding="utf-8") as f:
        f.write(text.replace(old_text, new_text))
    return f"Edited {path}"


def run_command(command):
    require_approval(f"run `{command}`")
    proc = subprocess.run(command, shell=True, cwd=ROOT, capture_output=True,
                          text=True, timeout=120)
    out = (proc.stdout + proc.stderr)[-10000:]  # keep the tail: errors live there
    return f"exit code {proc.returncode}\n{out}"


def tool(fn, description, properties=None, required=()):
    return {"fn": fn, "schema": {
        "name": fn.__name__, "description": description,
        "input_schema": {"type": "object", "properties": properties or {},
                         "required": list(required)},
    }}


S = {"type": "string"}
TOOLS = {t["schema"]["name"]: t for t in [
    tool(list_files, "List project files matching a glob pattern (default '**/*').",
         {"pattern": S}),
    tool(read_file, "Read a file. Output has line numbers (not part of the file).",
         {"path": S}, ["path"]),
    tool(write_file, "Create or overwrite a file. Prefer edit_file for existing files.",
         {"path": S, "content": S}, ["path", "content"]),
    tool(edit_file, "Replace an exact snippet that occurs once in a file.",
         {"path": S, "old_text": S, "new_text": S}, ["path", "old_text", "new_text"]),
    tool(run_command, "Run a shell command in the project folder (tests, builds, git...).",
         {"command": S}, ["command"]),
]}

SYSTEM = f"""You are a coding agent working in the project folder {ROOT}
on {platform.system()}. Explore the code before changing it, make small precise
edits, and run the tests or the program to check your work before you say you
are done. If the user declines an action, stop and ask how to proceed."""


# --- The loop (identical to Chapter 2) ---------------------------------------

def ask_claude(client, messages):
    return client.beta.messages.create(
        model=MODEL,
        max_tokens=16000,
        system=SYSTEM,
        tools=[t["schema"] for t in TOOLS.values()],
        messages=messages,
        output_config={"effort": "high"},  # coding rewards more thinking
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
    )


def run_tool(block):
    try:
        if block.name not in TOOLS:
            raise ValueError(f"unknown tool {block.name}")
        content, is_error = str(TOOLS[block.name]["fn"](**block.input)), False
    except Exception as e:
        content, is_error = f"Error: {e}", True
    return {"type": "tool_result", "tool_use_id": block.id,
            "content": content, "is_error": is_error}


def run_agent(client, messages, log=print):
    for _ in range(MAX_STEPS):
        response = ask_claude(client, messages)
        messages.append({"role": "assistant", "content": response.content})
        for block in response.content:
            if block.type == "text" and response.stop_reason == "tool_use":
                log(f"  {block.text}")  # progress notes between tool calls
        if response.stop_reason == "refusal":
            return "[the model declined]"
        if response.stop_reason != "tool_use":
            return "".join(b.text for b in response.content if b.type == "text")
        results = []
        for block in response.content:
            if block.type == "tool_use":
                log(f"  -> {block.name}({json.dumps(block.input)[:120]})")
                results.append(run_tool(block))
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

    client = anthropic.Anthropic()
    messages = []
    print(f"Chapter 3: coding agent in {ROOT}\nTry: 'write fizzbuzz.py with tests and run them'\n")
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
                print(f"\nclaude> {run_agent(client, messages)}\n")
            except Exception as error:
                problem = api_problem(error)
                if problem is None:
                    raise  # a bug in our code: keep the full traceback
                del messages[start:]  # drop the failed turn so the history stays valid
                print(f"\n[!] {problem}\n")


if __name__ == "__main__":
    main()
