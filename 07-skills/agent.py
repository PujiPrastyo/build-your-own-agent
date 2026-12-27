"""
Chapter 7 - Skills
==================

You want your agent to follow your team's way of doing things: how to write
release notes, how to review code, how to name branches... Put it all in the
system prompt and you pay for every word on every call, even for "hello".

A skill is a folder with a SKILL.md file: a short description on top, full
instructions below. The trick is *when* each part reaches the model:

    1. always:       every skill's name + description (one line each)
    2. on demand:    the full SKILL.md, when the task matches a description
    3. if needed:    extra files in the folder that SKILL.md points to

This is called progressive disclosure. It takes one small tool.

Run it (default: the example skills next to this file):
    python 07-skills/agent.py
    python 07-skills/agent.py path/to/your/skills
"""

import json
import os
import sys

MODEL = "claude-opus-5-6"
MAX_STEPS = 50
DEFAULT_SKILLS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "skills")


# --- 1. Discover: find the skills, keep only what the model needs to choose ----

def parse_skill(text):
    """Split SKILL.md into its header (`key: value` lines between ---) and body."""
    if not text.startswith("---\n"):
        return {}, text
    header, _, body = text[4:].partition("\n---\n")
    meta = {}
    for line in header.splitlines():
        key, colon, value = line.partition(":")  # first colon only: values may contain more
        if colon:
            meta[key.strip()] = value.strip().strip("\"'")
    return meta, body.strip()


def find_skills(root):
    """Return {name: {"description", "folder"}} for every <root>/*/SKILL.md."""
    skills = {}
    for entry in sorted(os.listdir(root)):
        folder = os.path.join(root, entry)
        path = os.path.join(folder, "SKILL.md")
        if not os.path.isfile(path):
            continue
        with open(path, encoding="utf-8") as f:
            meta, _ = parse_skill(f.read())
        # Without a description the model can't know when to use the skill.
        if meta.get("description"):
            skills[meta.get("name") or entry] = {
                "description": meta["description"], "folder": folder}
    return skills


def build_system_prompt(skills):
    menu = "\n".join(f"- {name}: {s['description']}" for name, s in skills.items())
    return f"""You are a helpful assistant with skills: instructions for specific tasks.

Available skills:
{menu or "(none)"}

When a request matches a skill's description, call `read_skill` BEFORE you
answer, then follow its instructions. If they mention another file, read it with
the same tool when you need it. If no skill matches, just answer normally."""


# --- 2. Load on demand: the one tool ---------------------------------------------

def make_read_skill(skills):
    def read_skill(name, file="SKILL.md"):
        if name not in skills:
            raise ValueError(f"unknown skill {name!r}. Available: {', '.join(skills)}")
        # The model picks the file name, so keep it inside the skill's folder.
        folder = os.path.realpath(skills[name]["folder"])
        path = os.path.realpath(os.path.join(folder, file))
        if os.path.commonpath([path, folder]) != folder:
            raise PermissionError(f"{file} is outside the skill folder")
        with open(path, encoding="utf-8") as f:
            text = f.read()
        # The model has already seen the header in the system prompt.
        return parse_skill(text)[1] if file == "SKILL.md" else text
    return read_skill


READ_SKILL_SCHEMA = {
    "name": "read_skill",
    "description": "Read a skill's full instructions, or another file from its folder.",
    "input_schema": {"type": "object",
                     "properties": {
                         "name": {"type": "string", "description": "Skill name"},
                         "file": {"type": "string",
                                  "description": "File in the skill folder (default SKILL.md)"}},
                     "required": ["name"]},
}


# --- 3. The loop (same as before) ------------------------------------------------

def ask_claude(client, system, messages):
    return client.beta.messages.create(
        model=MODEL,
        max_tokens=16000,
        system=system,
        tools=[READ_SKILL_SCHEMA],
        messages=messages,
        output_config={"effort": "medium"},
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
    )


def run_tool(block, read_skill):
    try:
        if block.name != "read_skill":
            raise ValueError(f"unknown tool {block.name}")
        content, is_error = read_skill(**block.input), False
    except Exception as e:
        content, is_error = f"Error: {e}", True
    return {"type": "tool_result", "tool_use_id": block.id,
            "content": content, "is_error": is_error}


def run_agent(client, system, messages, read_skill, log=print):
    for _ in range(MAX_STEPS):
        response = ask_claude(client, system, messages)
        messages.append({"role": "assistant", "content": response.content})
        if response.stop_reason == "refusal":
            return "[the model declined]"
        if response.stop_reason != "tool_use":
            return "".join(b.text for b in response.content if b.type == "text")
        results = []
        for block in response.content:
            if block.type == "tool_use":
                log(f"  [skill] {block.name}({json.dumps(block.input)})")
                results.append(run_tool(block, read_skill))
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

    root = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_SKILLS
    if not os.path.isdir(root):
        sys.exit(f"Not a folder: {root}")
    skills = find_skills(root)
    system = build_system_prompt(skills)
    read_skill = make_read_skill(skills)
    client = anthropic.Anthropic()
    messages = []
    print(f"Chapter 7: skills ({', '.join(skills) or 'none found'})")
    print("Watch for [skill] lines: that's the model loading instructions.\n")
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
                print(f"\nclaude> {run_agent(client, system, messages, read_skill)}\n")
            except Exception as error:
                problem = api_problem(error)
                if problem is None:
                    raise  # a bug in our code: keep the full traceback
                del messages[start:]  # drop the failed turn so the history stays valid
                print(f"\n[!] {problem}\n")


if __name__ == "__main__":
    main()
