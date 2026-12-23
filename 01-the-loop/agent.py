"""
Chapter 1 - The Loop
====================

Every chatbot and every agent starts here: a list of messages and a loop.

The Claude API is *stateless*. It remembers nothing between calls. The
"memory" of a conversation is just a Python list that we send in full,
every single time.

Run it:
    python 01-the-loop/agent.py
"""

MODEL = "claude-opus-5-6"


def ask_claude(client, messages):
    """One call to the model. Everything else in this repo is built around this."""
    return client.beta.messages.create(
        model=MODEL,
        max_tokens=16000,
        messages=messages,
        output_config={"effort": "medium"},  # low | medium | high | xhigh | max
        # If the model declines a request, let the API retry it on a fallback model.
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
    )


def text_of(response):
    """A response is a list of content blocks. We only want the text ones."""
    return "".join(block.text for block in response.content if block.type == "text")


def chat_turn(client, messages, user_text):
    # 1. Add what the user said to the history.
    messages.append({"role": "user", "content": user_text})

    # 2. Send the *whole* history to the model.
    response = ask_claude(client, messages)

    # 3. Add the model's reply to the history. We append the full content
    #    (not just the text) so nothing the API needs later gets lost.
    messages.append({"role": "assistant", "content": response.content})

    if response.stop_reason == "refusal":
        return "[the model declined to answer]"
    return text_of(response)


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

    client = anthropic.Anthropic()  # reads `ant auth login` or ANTHROPIC_API_KEY
    messages = []  # <- this list IS the conversation

    print("Chapter 1: the loop. Type 'exit' to quit.\n")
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
                print(f"\nclaude> {chat_turn(client, messages, user_text)}\n")
            except Exception as error:
                problem = api_problem(error)
                if problem is None:
                    raise  # a bug in our code: keep the full traceback
                del messages[start:]  # drop the failed turn so the history stays valid
                print(f"\n[!] {problem}\n")


if __name__ == "__main__":
    main()
