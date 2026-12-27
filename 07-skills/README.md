# Chapter 7: Skills

> **Goal:** teach your agent new procedures by dropping a Markdown file in a folder, without bloating every prompt.

## The idea

Tools give an agent new *abilities*. Skills give it *know-how*: your release-note style, your review checklist, your way of explaining things.

You could paste all of that into the system prompt. With 3 procedures that's fine. With 50, you pay for all of them on every call, and the one that matters is buried among 49 that don't.

A **skill** is a folder with a `SKILL.md` file:

```markdown
---
name: release-notes
description: Write release notes in our house style. Use when the user lists changes to announce.
---

1. Read `template.md` in this folder and follow its layout exactly.
2. ...
```

The model sees it in three steps, called **progressive disclosure**:

| Level | What | When it reaches the model |
|---|---|---|
| 1 | Name + description | Always, in the system prompt |
| 2 | The rest of `SKILL.md` | When a request matches the description |
| 3 | Other files in the folder | When the instructions point to them |

It's like a bookshelf: you read the spines, take down one book, and open the page you need.

## Read the code

In [`agent.py`](agent.py):

1. `find_skills()` scans the folder and keeps each skill's name and description.
2. `build_system_prompt()` turns them into a menu, one line per skill.
3. `read_skill(name, file)` is the only tool. It covers levels 2 **and** 3.

The loop hasn't changed. A skill is just text that arrives as a tool result.

**The description does the real work.** It's all the model sees when it decides whether to load a skill, so say what the skill does *and* when to use it.

## Skills vs. what you've already built

- **Memory** (Chapter 4): facts the *model* writes, all loaded at the start.
- **RAG** (Chapter 5): code ranks *documents* by keywords. With skills, the model picks from a menu.
- **MCP** (Chapter 6): adds *tools*. Skills add *instructions* for using tools well.

## Run it

```bash
python 07-skills/agent.py                    # the two example skills in this folder
python 07-skills/agent.py path/to/skills     # or your own folder of skills
```

Try these and watch the `[skill]` lines:

- *"Release notes for 2.1: added dark mode, fixed the crash on empty files, refactored the parser."* It loads `SKILL.md`, then `template.md`.
- *"I'm new to this. What is a hash table?"* It loads the other skill.
- *"What's 2 + 2?"* It should load nothing.

`SKILL.md` is the same format coding agents like Claude Code use. Our header parser is tiny, though: it only reads one-line `key: value` pairs, and this agent can't run scripts that a skill ships with.

> **Only load skills you trust.** A skill is instructions your agent will follow. Read it first, like you would read a script before running it.

## Try it yourself

1. Write your own skill. No code changes needed: add a folder with a `SKILL.md` and restart.
2. Make a description vague ("Helps with text"). Does the model still load the skill at the right time?
3. Print `len(system)` and compare it with the total size of all the skill files. How does the gap grow with 50 skills?
4. Add `read_skill` to the coding agent from Chapter 3, so a skill can ship a script the agent runs (with your approval).

---

**You made it.** You've built a chatbot, a tool-using agent, a coding agent, memory, RAG, MCP and skills from scratch.

**Next up:** [Roadmap](../README.md#roadmap-help-build-the-next-chapters). Help write chapter 8!
