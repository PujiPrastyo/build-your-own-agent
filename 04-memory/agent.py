"""
Chapter 4 - Memory
==================

Close the program and the `messages` list is gone. Your agent forgets you.

Agents have two kinds of memory:
  * short-term: the messages list (Chapter 1). Lost when the program exits.
  * long-term:  anything you save outside the model - here, a Markdown file.

The model decides *what* is worth remembering by calling a tool. We decide
*how* it is stored and how it comes back: we load the file into the system
prompt at the start of every session.

Run it twice and see that it remembers:
    python 04-memory/agent.py
"""

import json
import os

MODEL = "claude-opus-5-5"
MAX_STEPS = 50
MEMORY_FILE = os.environ.get("AGENT_MEMORY_FILE", "memory.md")


# --- Long-term memory = a file ------------------------------------------------

def load_memories():
    if not os.path.exists(MEMORY_FILE):
        return []
    with open(MEMORY_FILE, encoding="utf-8") as f:
        return [line[2:].strip() for line in f if line.startswith("- ")]


def save_memories(memories):
    with open(MEMORY_FILE, "w", encoding="utf-8") as f:
        f.write("# Agent memory\n\n" + "".join(f"- {m}\n" for m in memories))


def remember(fact):
    memories = load_memories()
    if fact in memories:
        return "Already remembered."
    save_memories(memories + [fact])
    return f"Saved. ({len(memories) + 1} memories)"


def forget(text):
    memories = load_memories()
    kept = [m for m in memories if text.lower() not in m.lower()]
    save_memories(kept)
    return f"Forgot {len(memories) - len(kept)} memories."


def build_system_prompt():
    memories = load_memories()
    known = "\n".join(f"- {m}" for m in memories) or "(nothing yet)"
    # Built ONCE per session. Keeping the system prompt stable during a session
    # lets the API cache it; new memories reach the model via tool results.
    return f"""You are a personal assistant with long-term memory.

What you remember about the user from earlier sessions:
{known}

When the user tells you something worth keeping for future sessions
(preferences, projects, names, decisions), call `remember` with one short,
self-contained fact. Call `forget` when something is no longer true.
Don't save small talk or one-off details."""


S = {"type": "string"}
TOOLS = {
    "remember": (remember, "Save one durable fact about the user for future sessions.",
                 {"fact": S}),
    "forget": (forget, "Delete memories that contain this text.", {"text": S}),
}


# --- The loop (same as before, plus a system prompt) ---------------------------

def ask_claude(client, system, messages):
    return client.beta.messages.create(
        model=MODEL,
        max_tokens=16000,
        system=system,
        tools=[{"name": name, "description": desc,
                "input_schema": {"type": "object", "properties": props,
                                 "required": list(props)}}
               for name, (_, desc, props) in TOOLS.items()],
        messages=messages,
        output_config={"effort": "medium"},
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
    )


def run_tool(block):
    try:
        content, is_error = TOOLS[block.name][0](**block.input), False
    except Exception as e:
        content, is_error = f"Error: {e}", True
    return {"type": "tool_result", "tool_use_id": block.id,
            "content": content, "is_error": is_error}


def run_agent(client, system, messages, log=print):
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
                log(f"  [memory] {block.name}({json.dumps(block.input)})")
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
    system = build_system_prompt()
    messages = []
    print(f"Chapter 4: memory ({len(load_memories())} memories in {MEMORY_FILE})")
    print("Tell it about yourself, quit, run again, and ask what it knows.\n")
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
                print(f"\nclaude> {run_agent(client, system, messages)}\n")
            except Exception as error:
                problem = api_problem(error)
                if problem is None:
                    raise  # a bug in our code: keep the full traceback
                del messages[start:]  # drop the failed turn so the history stays valid
                print(f"\n[!] {problem}\n")


if __name__ == "__main__":
    main()
