# Contributing

Thanks for helping people understand agents! All of these are welcome:

- **New chapters** from the [roadmap](README.md#roadmap-help-build-the-next-chapters), or propose your own in an issue first
- **Ports** to other languages (`ports/typescript/`, `ports/go/`, ...)
- **Translations** of the READMEs (`README.<lang>.md`, e.g. `README.id.md`)
- **Fixes**: bugs, unclear explanations, typos

## The rules for chapters

The whole point of this repo is that a beginner can read one file top to bottom and get it. So:

1. **One idea per chapter.** If you need to explain two big things, that's two chapters.
2. **One self-contained file**, ideally under ~250 lines. Repeating a little code from earlier chapters is fine. Hiding things in shared helpers is not.
3. **No frameworks.** The standard library plus the provider's official SDK, for the HTTP call only.
4. **Readable over clever.** Comments should explain *why*, not *what*.
5. **A README** with: the idea, a short tour of the code, how to run it, and 3–4 "Try it yourself" exercises.
6. **Offline tests** in `tests/` using the `FakeClient` pattern. CI must pass without an API key.

## Running the tests

```bash
pip install -r requirements.txt
python -m unittest discover -s tests -v
```

## Pull requests

- Keep PRs focused: one chapter, one port, or one fix.
- Describe what a reader learns from your change.
- Be kind in reviews. Everyone here is learning.
