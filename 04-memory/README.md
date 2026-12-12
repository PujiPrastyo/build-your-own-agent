# Chapter 4: Memory

> **Goal:** an assistant that still knows you tomorrow.

## The idea

Agents have two kinds of memory:

| | Short-term | Long-term |
|---|---|---|
| What | The `messages` list | A file (or database) outside the model |
| Lifetime | Until the program exits | Forever |
| Who writes it | Every turn, automatically | The model, **when it decides something is worth keeping** |

The design in [`agent.py`](agent.py):

1. Two tools, `remember(fact)` and `forget(text)`, read and write a plain `memory.md`.
2. At the start of each session, `build_system_prompt()` loads that file into the **system prompt**.
3. The prompt tells the model *what* is worth saving (preferences, decisions, names) and what isn't (small talk).

Open `memory.md` after a session. It's just Markdown. You can read it, edit it, and version it in git. This is the same idea behind files like `CLAUDE.md` that coding agents load at startup.

## A detail that saves money

We build the system prompt **once per session**, not on every turn. A stable prefix (system prompt + earlier messages) lets the API cache it, so later turns are cheaper and faster. New memories reach the model through tool results during the session, and through the system prompt in the next session.

## Run it

```bash
python 04-memory/agent.py
# "I'm Rina, I write Go at work but prefer Python for side projects."
# exit, then run it again:
python 04-memory/agent.py
# "What language should I use for my weekend project?"
```

## Try it yourself

1. Store a date with each memory. Should old memories fade?
2. What happens with 1,000 memories? (Hint: combine with Chapter 5. Search memories instead of loading them all.)
3. Add a `recall(query)` tool so the model can look things up mid-conversation.
4. Should the agent ask before remembering something? When would that matter?

**Next:** [Chapter 5: RAG →](../05-rag/)
