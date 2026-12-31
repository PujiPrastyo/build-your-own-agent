[English](README.md) · [简体中文](README.zh-CN.md) · [Bahasa Indonesia](README.id.md) · বাংলা

# Build Your Own Agent

AI coding agent আসলে কীভাবে কাজ করে শিখুন — শুরু থেকে একটি তৈরি করে। প্রতি অধ্যায়ে একটি ছোট Python ফাইল। কোনো framework নেই। কোনো জাদু নেই।

LangChain নেই, LangGraph নেই, agent SDK নেই। শুধু `anthropic` package এবং standard library। কারণ একবার loop-টি নিজে লিখলে, প্রতিটি framework-ই হঠাৎ সহজ মনে হয় — আর আপনি বুঝতে পারেন কোনগুলোর আপনার আসলে দরকার নেই।

```
         ┌──────────────────────────────────────┐
         │                                      │
         ▼                                      │
  ┌─────────────┐   tool_use    ┌───────────┐   │
  │    model    │ ─────────────▶│ your code │   │
  │  (Claude)   │◀───────────── │  runs it  │───┘
  └─────────────┘  tool_result  └───────────┘
         │
         │ end_turn
         ▼
       answer
```

এটাই পুরো ধারণা। বাকি সবই বিস্তারিত।

## অধ্যায়সমূহ

| # | অধ্যায় | লাইন | মূল ধারণা |
|---|---------|-------|----------|
| 01 | [The loop](01-the-loop/) | ~90 | API stateless। আপনি একটি list আবার পাঠান। |
| 02 | [Tools](02-tools/) | ~180 | `stop_reason` আপনাকে বলে কখন থামতে হবে। |
| 03 | [Coding agent](03-coding-agent/) | ~230 | সুনির্দিষ্ট edit, sandboxed path, মানুষ প্রতিটি পরিবর্তন অনুমোদন করে। |
| 04 | [Memory](04-memory/) | ~170 | Short-term হলো messages list। Long-term হলো একটি ফাইল যাতে model লেখে। |
| 05 | [RAG](05-rag/) | ~200 | শুরু থেকে BM25। শুরু করতে vector DB লাগে না। |
| 06 | [MCP](06-mcp/) | ~190 | Tool অন্য program-এ থাকতে পারে। MCP হলো stdin/stdout-এর ওপর JSON-RPC। |
| 07 | [Skills](07-skills/) | ~150 | Model-কে একটি মেনু দেখান। দরকার হলেই পুরো নির্দেশনা লোড করুন। |
| 08 | [Subagents](08-subagents/) | ~170 | একটি subagent হলো এমন একটি tool যা নতুন messages list নিয়ে আবার loop চালায়। |

প্রতিটি অধ্যায়ে একটি README (ধারণা, একটি diagram, চালানোর উপায়, নিজে চেষ্টা করার অনুশীলনী) এবং একটি `agent.py` আছে। পরপর পড়ুন, অথবা যেটিতে আগ্রহ সেখানে যান — প্রতিটি অধ্যায় নিজে নিজে চলে।

## Quickstart

```bash
git clone https://github.com/PujiPrastyo/build-your-own-agent.git
cd build-your-own-agent
pip install -r requirements.txt
export ANTHROPIC_API_KEY="sk-ant-..."

python 01-the-loop/agent.py "What is 2 + 2?"
python 03-coding-agent/agent.py "Add a docstring to every function in utils.py"
```

Python 3.10+। একটি Anthropic API key লাগবে — [console.anthropic.com](https://console.anthropic.com) থেকে নিন। অধ্যায়গুলো default হিসেবে `claude-sonnet-5` ব্যবহার করে; সস্তা চালানোর জন্য যেকোনো ফাইলের ওপরে `MODEL` বদলে দিন।

> **খরচ:** এই অধ্যায়গুলো ছোট। পুরো repo একবার চালাতে কয়েক সেন্টের বেশি খরচ হওয়ার কথা নয়।

Test চালান (কোনো API key লাগে না — model mock করা):

```bash
python -m pytest tests/ -q
```

## এটি কার জন্য

- আপনি Claude Code / Cursor / Copilot ব্যবহার করেছেন এবং ভেতরে কী ঘটে তা জানতে চান
- আপনি একটি agent framework চেষ্টা করেছেন এবং মনে হয়েছে এটি প্রয়োজনের চেয়ে বেশি কিছু লুকিয়ে রাখছে
- আপনি একটি interview-র জন্য প্রস্তুতি নিচ্ছেন এবং "agent কীভাবে কাজ করে" — এর আসল উত্তর চান
- আপনি Python জানেন। এটুকুই যথেষ্ট।

## শেষে আপনি যা ব্যাখ্যা করতে পারবেন

- কেন "memory" বেশিরভাগ ক্ষেত্রে শুধুই একটি list যা আপনি আবার পাঠান
- Tool calling আসলে কী (একটি schema, একটি নাম, এবং আপনার code dispatch করছে)
- RAG আর long context-এর মধ্যে পার্থক্য, এবং কখন কোনটি
- MCP কী সমস্যা সমাধান করে, আর কখন এটি অতিরিক্ত জটিলতা
- Skills কেন progressive disclosure, কোনো plugin system নয়
- Subagent কেন context বিচ্ছিন্ন রাখার বিষয়, parallelism-এর নয়

## Roadmap

| অধ্যায় | বিষয় | অবস্থা |
|---------|-------|--------|
| 09 | Context compaction — conversation খুব বড় হয়ে গেলে তা সংক্ষেপ করা | পরিকল্পিত |
| 10 | Streaming ও token বাজেট | পরিকল্পিত |
| 11 | Evaluation — আপনার agent আদৌ কাজ করে কিনা কীভাবে বুঝবেন | পরিকল্পিত |

কোনোটি চান? [একটি issue খুলুন](../../issues)। যেগুলোতে সবচেয়ে বেশি 👍 পাব, সেগুলো আগে লিখব।

## FAQ

**কেন শুধু Claude?** একটি API ভালোভাবে শিখলে বাকিগুলোও বোঝা যায় — এগুলো সবই একই loop, field-এর নাম আলাদা। OpenAI-তে port করা একটি ভালো অনুশীলনী এবং PR হিসেবে স্বাগতম।

**কেন কোনো framework নেই?** এটাই মূল বিষয়। পরে framework ব্যবহার করুন, যখন আপনি জানবেন এটি আপনার জন্য কী করছে।

**এটি কি production-এর জন্য প্রস্তুত?** না, এবং ইচ্ছাকৃতভাবেই। এটি পড়ার মতো করে তৈরি। Production-এ error handling, retry, logging আর একটি আসল sandbox লাগে। অধ্যায় 03 দেখায় কোথায় সেই সীমাগুলো।

**আমি কি অনুবাদ করতে পারি?** হ্যাঁ — [issue #2](../../issues/2) দেখুন।

**আমি একটি bug পেয়েছি / আরও ভালো উপায় জানি।** দারুণ, [CONTRIBUTING.md](CONTRIBUTING.md) দেখুন।

## লাইসেন্স

MIT। যা খুশি করুন, শুধু কিছু তৈরি করুন।
