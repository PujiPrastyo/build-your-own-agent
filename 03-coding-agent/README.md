# Chapter 3: A Coding Agent

> **Goal:** a mini coding agent that explores a project, writes and edits code, runs tests, and asks your permission first.

## The idea

Take the loop from Chapter 2. Change the tools. That's a coding agent:

| Tool | Why it exists |
|---|---|
| `list_files` | Agents start by exploring, just like you do in a new repo. |
| `read_file` | Returns **line numbers** so the model can point at exact places. |
| `write_file` | For new files. |
| `edit_file` | Replace one **exact** snippet. The secret weapon. |
| `run_command` | Run tests and builds, so the agent checks its own work. |

The interesting part isn't the AI. It's two engineering decisions:

### 1. Edit, don't rewrite

Asking a model to rewrite a 500-line file to change one line is slow, expensive and risky: it can silently drop code. `edit_file(path, old_text, new_text)` changes only what it must, and **refuses if `old_text` matches zero or several places.** That error goes back to the model, which then includes more context. Most serious coding agents use some version of this.

### 2. The human stays in control

```python
def require_approval(action):
    if not approve(action):
        raise Declined("The user declined this action...")
```

Every write, edit and command asks you `[y/N]` first. If you say no, the agent is *told* so (as a tool error) and can adapt instead of crashing. And `safe_path()` refuses any path outside the project folder.

## Run it

Use a **scratch folder**:

```bash
mkdir playground && cd playground
python ../03-coding-agent/agent.py
```

Try: *"Create fizzbuzz.py with unit tests, run them, and fix anything that fails."*

## Try it yourself

1. Add an "auto-approve reads, ask for writes" mode. Where's the line between safe and unsafe?
2. Make `run_command` refuse `rm -rf` and friends. Why is a blocklist never enough? (Chapter 11 will cover sandboxing.)
3. Point it at a real bug in a small repo of yours. Watch how it explores before editing.
4. Change `effort` from `"high"` to `"low"`. What changes in how it works?

**Next:** [Chapter 4: Memory →](../04-memory/)
