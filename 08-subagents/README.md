# Chapter 8: Subagents

> **Goal:** let an agent hand work to another agent, and see that this takes one tool and no new machinery.

## The idea

Everything an agent reads stays in its `messages` list and is resent on every call (Chapter 1). Ask about a large project and the list fills up with files that mattered for one step only. Calls get slower and more expensive, and the model has more noise to look through.

A **subagent** does the reading somewhere else:

```text
main agent's messages              subagent's messages (thrown away)
---------------------              ---------------------------------
user: how does X work?
delegate("find out ...")  ----->   user: find out ...
                                   read_file(a.py) -> 9,000 chars
                                   read_file(b.py) -> 7,000 chars
report: 600 chars         <-----   answer: "X works by ..."
answer
```

The main agent pays for 600 characters instead of 16,000, on this call and on every later one.

## Read the code

In [`agent.py`](agent.py):

1. `run_agent(client, agent, messages)` is the loop you know, but the system prompt and tools are now a parameter. One function runs both agents.
2. `delegate(task)` is the whole chapter: a tool that calls `run_agent` with a **new** `messages` list and returns only the final text.
3. `make_agents()` gives each agent its own tools. The main agent can't read files, so it has to delegate. The subagent has no `delegate`, so it can't start more subagents.

## The hard part is the task

The subagent can't see your conversation. "Check the other file too" means nothing to it. The main agent has to write a complete task: what to find out, where to look, what to report back. That's why the tool description says so.

The report works the same way in the other direction: whatever the subagent leaves out is lost.

## When not to use one

Subagents aren't free. Each one starts from zero, makes its own model calls, and can lose details in its summary. For "what's in `requirements.txt`?", one `read_file` in the main agent is cheaper and more accurate. Delegate when the work is **big to do but small to report**.

## Run it

```bash
python 08-subagents/agent.py                     # ask about THIS repo
python 08-subagents/agent.py path/to/a/project   # or any other folder (read-only)
```

Try: *"How do chapters 4 and 7 differ in what they put in the system prompt?"* The `[main]` and `[researcher]` labels show who is working, and each report ends with a line like `read 21,480 chars, reported 912`.

## Try it yourself

1. Run several `delegate` calls from one turn in parallel with `ThreadPoolExecutor`. Keep the results in the same order as the calls.
2. Add a second kind of subagent, such as a critic that checks the final answer against the files. What should its system prompt say?
3. Give the main agent `read_file` too. When does it still choose to delegate?
4. Use a smaller, cheaper model for the researcher. Do the reports get worse?

---

**You made it.** You've built a chatbot, a tool-using agent, a coding agent, memory, RAG, MCP, skills and subagents from scratch.

**Next up:** [Roadmap](../README.md#roadmap-help-build-the-next-chapters). Help write chapter 9!
