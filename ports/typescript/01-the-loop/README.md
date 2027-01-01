# Chapter 1: The Loop (TypeScript)

The TypeScript version of [Chapter 1](../../../01-the-loop/). Same model, same steps, same output. Read that chapter's README for the idea; this page covers running it and what looks different in TypeScript.

## Run it

You need Node.js 22 or newer.

```bash
cd ports/typescript
npm install

ant auth login          # or: export ANTHROPIC_API_KEY=...
cd 01-the-loop
npx tsx agent.ts
```

Tell it your name, then ask "What's my name?". It knows, because every call sends the whole `messages` array again.

## Read the code

Open [`agent.ts`](agent.ts). The functions match the Python file one to one:

| Python | TypeScript | Job |
|---|---|---|
| `ask_claude` | `askClaude` | One API call. |
| `text_of` | `textOf` | Pull the text out of the reply's content blocks. |
| `chat_turn` | `chatTurn` | Append user message → call → append reply. |
| `api_problem` | `apiProblem` | Turn an API error into one line you can act on. |
| `main` | `main` | Read a line, run a turn, print the answer. |

Three things look different:

1. **`await`.** The TypeScript SDK returns promises, so `chatTurn` is `async`.
2. **Types.** `MessageParam` is a message we send, `Message` is a reply we get. The reply's `content` can go straight back into the history, and the compiler checks that.
3. **`instanceof`.** `apiProblem` checks the SDK's error classes. The Python version compares class names instead, because it only imports the SDK inside `main()`.

## Run the tests

From `ports/typescript`. They are offline and free, like the Python ones:

```bash
npm test
npm run typecheck
```

The "Try it yourself" exercises in the [Python chapter](../../../01-the-loop/#try-it-yourself) work here too.
