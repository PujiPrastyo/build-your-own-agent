# CLAUDE.md

A tutorial that builds an AI coding agent from scratch in 9 chapters. The code is teaching material: a beginner should be able to read any chapter file top to bottom. Clarity beats cleverness and reuse.

## Commands

```bash
pip install -r requirements.txt                      # only dependency: anthropic (Python 3.10+)
python -m unittest discover -s tests -v              # all tests: offline, no API key, free
python -m unittest discover -s tests -k TestChapter3 # one test class
python 01-the-loop/agent.py                          # run a chapter
```

There is no build step or linter. Running a chapter calls the paid API and needs `ant auth login` or `ANTHROPIC_API_KEY`; use the tests to verify changes. Run chapter 3 only from a scratch folder, since it edits files and runs commands in the current directory.

CI runs the tests on Ubuntu and Windows with Python 3.10 and 3.13, so keep paths and subprocess calls portable.

## Layout

- `NN-name/agent.py` + `README.md`: one standalone chapter each (loop, tools, coding agent, memory, RAG, MCP, skills, subagents, context management). `06-mcp/mcp_server.py` is the MCP server that chapter's client starts by default. `07-skills/skills/` holds example skills.
- `tests/test_offline.py`: every chapter, driven by `FakeClient` with scripted responses. Chapters are imported with `load("NN-name")` because their folder names aren't valid module names.
- `tests/test_wire.py`: the real SDK against a local fake API server; checks request format and error handling.

## Conventions

- **Never share code between chapters.** The duplication is deliberate. A fix to repeated code (`ask_claude`, `run_agent`, `api_problem`, the `main` REPL, `MODEL`) usually has to be made in every chapter that has it.
- One idea per chapter, ideally under ~250 lines. Standard library plus the `anthropic` SDK only: no frameworks, no SDK tool runner.
- Import `anthropic` inside `main()` and pass `client` into functions, so chapters load and test without the SDK.
- Comments explain why, not what. Each file opens with a docstring giving the idea and how to run it.
- Agent loop rules:
  - Append the full `response.content` to history, not just its text.
  - Return all tool results from one turn in a single user message.
  - Report tool failures to the model with `is_error: True` instead of crashing.
  - Never edit or drop earlier messages while keeping later ones: the API rejects `thinking` blocks whose history changed. To shorten a conversation, start a new list (see chapter 9).
  - Handle `refusal`, and cap tool loops with `MAX_STEPS`.
- In chapter 3, file paths go through `safe_path`, and every write, edit or command goes through `require_approval`.
- A new chapter needs a README (idea, code tour, how to run, 3–4 "Try it yourself" exercises), offline tests, an entry in `TestFriendlyErrors.CHAPTERS`, and a row in the root README's chapter table.
- `README.md` has translations in `README.id.md` and `README.zh-CN.md`; keep all three in sync.

See `CONTRIBUTING.md` for the contribution rules.
