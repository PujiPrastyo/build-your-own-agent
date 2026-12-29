# Chapter 9: Context Management

> **Goal:** an agent that can work for hours without its conversation growing until it breaks.

## The idea

The API is stateless, so every call resends the whole `messages` list (Chapter 1). In a long session that hurts in three ways: calls get slower, they cost more, and at some point the list no longer fits in the model's **context window**.

**Compaction** fixes this by replacing the history with a summary of it:

```text
before:  [question 1, read, read, answer 1, question 2, read, read, read]   10,400 tokens
                                   |
                        "write down what matters"
                                   v
after:   [summary + question 2]                                                700 tokens
```

The agent then carries on as if nothing happened.

## Read the code

In [`agent.py`](agent.py):

1. **Measure.** Every response has a `usage` field. Input plus output tokens is the size the next call starts with. No guessing needed.
2. **Summarize.** `compact()` sends the same conversation plus one instruction: write a summary with goals, facts, and what is left to do. `tool_choice: none` stops the model from calling more tools.
3. **Replace.** The new list has one message: the summary and the user's latest request, word for word.

The check runs on **every step** of the loop. A single question can trigger 30 file reads, so checking once per question is too late.

If the summary fails or is cut off, we keep the full history. Replacing it with half a summary would lose everything at once.

## Why not keep the last few messages?

"Summary + the last 5 messages" sounds better, and many agents did exactly that. There are two traps:

- **Tool pairs.** Every `tool_result` needs the `tool_use` before it. Cut between the two and the API returns an error.
- **Thinking blocks.** On recent Claude models, each `thinking` block is tied to the messages that came before it. Replace those with a summary, keep the block, and the API rejects the request.

Starting over from a single message avoids both. The price: recent details survive only if the summary mentions them.

## Four ways to keep the context small

| Technique | Chapter | Use it when |
|---|---|---|
| Don't add it: read in pages, limit tool output | 9 | Always |
| Load it only when needed: search, skills | 5, 7 | The agent needs a small part of a lot of text |
| Do it elsewhere: subagents | 8 | The work is big but the answer is small |
| Compact it | 9 | The conversation itself got long |

The Claude API can also compact for you on the server (in beta). See [Compaction](https://platform.claude.com/docs/en/build-with-claude/compaction) in the docs. Use it in production, now that you know what it does.

## Run it

```bash
python 09-context-management/agent.py                     # ask about THIS repo
python 09-context-management/agent.py path/to/a/project   # or any other folder (read-only)
```

Try: *"Read the agent.py of every chapter and tell me how the loop changes."* Watch the `[context]` lines: the token count climbs, a compaction happens, and it drops.

The limit is only 10,000 tokens so you can see this quickly. Real agents use 100,000 or more.

## Try it yourself

1. Tell the agent your favorite color, then make it compact. Does it still know? What about something you mentioned only in passing?
2. Set `CONTEXT_LIMIT` to 3,000. The agent starts reading files again that it already read. Why?
3. Print the summary. What would you add to the `SUMMARIZE` prompt for a coding agent?
4. Save the facts with `remember` from Chapter 4 before compacting. What does that give you that a summary doesn't?

---

**You made it.** You've built a chatbot, a tool-using agent, a coding agent, memory, RAG, MCP, skills, subagents and context management from scratch.

**Next up:** [Roadmap](../README.md#roadmap-help-build-the-next-chapters). Help write chapter 10!
