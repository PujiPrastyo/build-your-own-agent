# Chapter 5: RAG (Retrieval-Augmented Generation)

> **Goal:** ask questions about your own documents and get answers with citations, using a search engine you write yourself.

## The idea

The model hasn't read your notes, docs or codebase. Two options:

1. **Paste everything into the prompt.** Simple, and fine for small corpora. It breaks down when the documents don't fit or each question costs too much.
2. **Give the agent a search tool.** It searches, reads only the few relevant chunks, and answers. That's RAG.

In agent form, RAG is just Chapter 2 with one tool: `search_docs(query)`. The model decides what to search for, and searches again if the first results aren't good enough.

## The search engine: BM25 in ~30 lines

Tutorials usually start with embeddings and a vector database. We start with **BM25**, the ranking function behind classic search engines:

- A chunk scores higher when it contains the query's words **often** (term frequency)...
- ...especially **rare** words: "bm25" says more than "the" (inverse document frequency)...
- ...adjusted for **length**, so long chunks don't win just by being long.

```python
score += idf[term] * tf * (k1 + 1) / (tf + k1 * (1 - b + b * doc_len / avg_len))
```

It's fast, needs no extra dependencies, and you can explain every score it gives. It's also a strong baseline. When you later add embeddings, compare against it.

## Run it

```bash
python 05-rag/agent.py                  # ask questions about THIS repo
python 05-rag/agent.py ~/my-notes       # or any folder of .md / .txt files
```

Try: *"How does the agent loop know when to stop?"* and check its citations.

## Try it yourself

1. Change `max_chars` in `load_chunks`. How do tiny vs huge chunks affect answers?
2. Find a question BM25 fails on (synonyms: "car" vs "automobile"). That's the case for embeddings.
3. Add hybrid search: BM25 + embeddings, merged with reciprocal rank fusion.
4. Index `.py` files too. What chunking makes sense for code?

**Next:** [Chapter 6: MCP →](../06-mcp/)
