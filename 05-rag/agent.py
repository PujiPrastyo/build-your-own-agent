"""
Chapter 5 - RAG (Retrieval-Augmented Generation)
================================================

The model doesn't know your documents. You could paste them all into the
prompt - until they don't fit, or cost too much.

RAG = give the agent a *search tool* over your documents. It searches,
reads the few chunks that matter, and answers with citations.

No vector database, no embeddings: we write BM25 - the ranking function
behind classic search engines - in about 30 lines. It is a strong baseline,
and you will understand every number it produces.

Run it (default corpus: this repo's own Markdown files):
    python 05-rag/agent.py
    python 05-rag/agent.py path/to/your/notes
"""

import json
import math
import os
import re
import sys
from collections import Counter

MODEL = "claude-opus-5-6"
MAX_STEPS = 50
DEFAULT_CORPUS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


# --- 1. Chunking: split documents into searchable pieces --------------------------

def load_chunks(folder, exts=(".md", ".txt"), max_chars=1200):
    chunks = []
    for dirpath, dirnames, filenames in os.walk(folder):
        dirnames[:] = [d for d in dirnames if not d.startswith(".") and d != "node_modules"]
        for name in sorted(filenames):
            if not name.endswith(exts):
                continue
            path = os.path.join(dirpath, name)
            with open(path, encoding="utf-8", errors="replace") as f:
                lines = f.read().splitlines()
            source = os.path.relpath(path, folder).replace("\\", "/")
            buf, start = [], 1
            for i, line in enumerate(lines + [""], 1):
                buf.append(line)
                text = "\n".join(buf).strip()
                # Cut at blank lines once the chunk is big enough.
                if (not line.strip() and len(text) > max_chars // 3) or len(text) > max_chars:
                    if text:
                        chunks.append({"source": f"{source}:{start}", "text": text})
                    buf, start = [], i + 1
            if "\n".join(buf).strip():
                chunks.append({"source": f"{source}:{start}", "text": "\n".join(buf).strip()})
    return chunks


# --- 2. BM25: rank chunks by relevance to a query -------------------------------

def tokenize(text):
    return re.findall(r"\w+", text.lower())


class BM25:
    def __init__(self, chunks, k1=1.5, b=0.75):
        self.chunks, self.k1, self.b = chunks, k1, b
        self.docs = [Counter(tokenize(c["text"])) for c in chunks]
        self.lengths = [sum(d.values()) for d in self.docs]
        self.avg_len = sum(self.lengths) / max(1, len(self.docs))
        df = Counter(term for d in self.docs for term in d)  # docs containing term
        n = len(self.docs)
        # Rare words matter more: "bm25" says more about a chunk than "the".
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}

    def search(self, query, k=5):
        scores = []
        for i, doc in enumerate(self.docs):
            score = 0.0
            for term in set(tokenize(query)):
                tf = doc.get(term, 0)
                if tf:
                    norm = 1 - self.b + self.b * self.lengths[i] / self.avg_len
                    score += self.idf[term] * tf * (self.k1 + 1) / (tf + self.k1 * norm)
            if score > 0:
                scores.append((score, i))
        return [self.chunks[i] for _, i in sorted(scores, reverse=True)[:k]]


# --- 3. The search tool + the loop ------------------------------------------------

def make_search_tool(index):
    def search_docs(query):
        hits = index.search(query)
        if not hits:
            return "No results. Try different keywords."
        return "\n\n".join(f"[{h['source']}]\n{h['text']}" for h in hits)
    return search_docs


SYSTEM = """You answer questions using ONLY the user's documents.
Use search_docs to find relevant passages. Search several times with different
keywords when the first results are not enough. Cite every claim with its
source in square brackets, like [README.md:12]. If the documents don't contain
the answer, say so instead of guessing."""

SEARCH_SCHEMA = {
    "name": "search_docs",
    "description": "Keyword search (BM25) over the user's documents. Returns the top 5 passages with their sources.",
    "input_schema": {"type": "object",
                     "properties": {"query": {"type": "string"}},
                     "required": ["query"]},
}


def ask_claude(client, messages):
    return client.beta.messages.create(
        model=MODEL,
        max_tokens=16000,
        system=SYSTEM,
        tools=[SEARCH_SCHEMA],
        messages=messages,
        output_config={"effort": "medium"},
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
    )


def run_agent(client, messages, search_docs, log=print):
    for _ in range(MAX_STEPS):
        response = ask_claude(client, messages)
        messages.append({"role": "assistant", "content": response.content})
        if response.stop_reason == "refusal":
            return "[the model declined]"
        if response.stop_reason != "tool_use":
            return "".join(b.text for b in response.content if b.type == "text")
        results = []
        for block in response.content:
            if block.type == "tool_use":
                log(f"  [search] {json.dumps(block.input.get('query'))}")
                results.append({"type": "tool_result", "tool_use_id": block.id,
                                "content": search_docs(str(block.input.get("query", "")))})
        messages.append({"role": "user", "content": results})
    return "[stopped: reached MAX_STEPS]"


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

    folder = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_CORPUS
    chunks = load_chunks(folder)
    search_docs = make_search_tool(BM25(chunks))
    print(f"Chapter 5: RAG over {len(chunks)} chunks from {os.path.abspath(folder)}")
    print("Try: 'how does the agent loop know when to stop?'\n")

    client = anthropic.Anthropic()
    messages = []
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
                messages.append({"role": "user", "content": user_text})
                print(f"\nclaude> {run_agent(client, messages, search_docs)}\n")
            except Exception as error:
                problem = api_problem(error)
                if problem is None:
                    raise  # a bug in our code: keep the full traceback
                del messages[start:]  # drop the failed turn so the history stays valid
                print(f"\n[!] {problem}\n")


if __name__ == "__main__":
    main()
