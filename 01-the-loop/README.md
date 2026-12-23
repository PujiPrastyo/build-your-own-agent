# Chapter 1: The Loop

> **Goal:** a working chatbot in about 70 lines, and the one idea every agent is built on.

## The idea

The model has no memory. Each API call starts from zero.

So how does a chatbot remember what you said three messages ago? **You send it again.** Every time.

```python
messages = []                                   # the whole conversation

messages.append({"role": "user", "content": "I'm Ana"})
response = ask_claude(client, messages)         # sends ALL messages
messages.append({"role": "assistant", "content": response.content})

messages.append({"role": "user", "content": "What's my name?"})
response = ask_claude(client, messages)         # sends all 3 messages
```

That list *is* the conversation. Delete it and the bot forgets you. Edit it and you rewrite history.

## Read the code

Open [`agent.py`](agent.py). Three functions:

| Function | Job |
|---|---|
| `ask_claude` | One API call. Every chapter has one of these. |
| `text_of` | A reply is a list of *content blocks* (text, thinking, tool calls...). Pull out the text. |
| `chat_turn` | Append user message → call → append reply. |

Two details worth noticing:

1. **We append `response.content`, not just the text.** A reply can contain more than text (for example `thinking` blocks). Sending the reply back exactly as it came keeps the conversation valid. This matters a lot from Chapter 2 on.
2. **`stop_reason`** tells you *why* the model stopped. Here we only check for `"refusal"`. In Chapter 2 a new value, `"tool_use"`, turns this chatbot into an agent.

## When a call fails

Networks drop, sign-ins expire, credits run out. `main()` catches those and prints one line you can act on (`api_problem` decides what it says). Two choices in there apply to every agent:

- **Undo the failed turn.** If the call fails, `del messages[start:]` removes the user message that never got a reply, so the next request is still a valid conversation.
- **Don't hide bugs.** `api_problem` returns `None` for errors that don't come from the API, and those still crash with a full traceback.

## Run it

```bash
python 01-the-loop/agent.py
```

## Try it yourself

1. Print `len(messages)` after every turn. Watch it grow by 2.
2. Add a `system=` prompt to `ask_claude` ("You are a pirate"). The system prompt sits *outside* the messages list. Why might that be useful?
3. Print `response.usage.input_tokens` each turn. Why does it keep growing even for short messages? (This is why long conversations get expensive, and why Chapter 4 matters.)

**Next:** [Chapter 2: Tools →](../02-tools/)
