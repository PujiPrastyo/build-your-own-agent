[English](README.md) · [简体中文](README.zh-CN.md) · [Bahasa Indonesia](README.id.md) · বাংলা

# Build Your Own Agent

[![CI](https://github.com/PujiPrastyo/build-your-own-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/PujiPrastyo/build-your-own-agent/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/downloads/)

AI coding agent আসলে কীভাবে কাজ করে, তা একটি agent নিজে শুরু থেকে তৈরি করে শিখুন। প্রতি অধ্যায়ে একটি করে ছোট Python ফাইল, কোনো framework নেই, কিছুই আড়াল করা হয়নি।

বেশিরভাগ agent tutorial হলো একটি framework-এর API tour। এটি নয়। এখানে আপনি নিজে tool call, loop আর context লেখেন — তারপর memory, RAG, MCP, skills আর subagent যোগ করেন। প্রতিটি অধ্যায় একটি ফাইল যা আপনি কয়েক মিনিটে পড়তে পারেন, তারপর নিজে লিখে ফেলতে পারেন।

## অধ্যায়সমূহ

| # | অধ্যায় | আপনি যা তৈরি করবেন | মূল ধারণা |
|---|---|---|---|
| 1 | [The Loop](01-the-loop/) | একটি LLM-এর চারপাশে একটি tool-calling loop | agent *মানেই* loop |
| 2 | [Tools](02-tools/) | read, write, edit, bash | schema, dispatch, নিরাপত্তা |
| 3 | [Coding Agent](03-coding-agent/) | 1 + 2 মিলে একটি কাজ করা coding agent | একটি আসল কাজ, শেষ পর্যন্ত |
| 4 | [Memory](04-memory/) | session-এর মধ্যে টিকে থাকা ফাইল-ভিত্তিক memory | context window ≠ memory |
| 5 | [RAG](05-rag/) | আপনার নিজের document-এর ওপর retrieval | retrieve, তারপর generate |
| 6 | [MCP](06-mcp/) | একটি MCP server-এর client এবং একটি server | অন্যের tool, একটি protocol-এর মাধ্যমে |
| 7 | [Skills](07-skills/) | একটি ফোল্ডার থেকে লোড করা নির্দেশনা | prompt হিসেবে capability |
| 8 | [Subagents](08-subagents/) | যে agent আরেকটি agent চালু করে | context isolation |

প্রতিটি অধ্যায়ের নিজস্ব README আছে যা ব্যাখ্যা করে *কেন*, তারপর একটি ফাইল। অধ্যায়গুলো পরপর পড়ুন — প্রতিটি আগেরটির ওপর দাঁড়িয়ে।

## Quickstart

```bash
git clone https://github.com/PujiPrastyo/build-your-own-agent.git
cd build-your-own-agent
pip install -r requirements.txt

# একটি API key বেছে নিন (যেকোনো OpenAI-compatible provider চলবে)
export OPENAI_API_KEY=sk-...          # অথবা ANTHROPIC_API_KEY / GEMINI_API_KEY
python 01-the-loop/agent.py "What is 17 * 23? Use the calculator."
```

শুধু standard library। `requirements.txt`-এ একটি মাত্র dependency (`requests`) আছে, আর সেটি ইচ্ছাকৃতভাবেই একটি dependency — যাতে আপনি দেখতে পান wire-এ আসলে কী যায়।

যেকোনো OpenAI-compatible provider ব্যবহার করুন: OpenAI, Anthropic (তাদের compatibility endpoint-এর মাধ্যমে), Gemini, OpenRouter, Groq, Together, অথবা local Ollama / LM Studio। অধ্যায় 1-এর README-তে বিস্তারিত দেওয়া আছে।

## এটি কার জন্য

- **Python ডেভেলপার** যারা agent ব্যবহার করেছেন কিন্তু কখনো একটি তৈরি করেননি।
- **Framework ব্যবহারকারী** যারা `create_react_agent()`-এর ভেতরে কী হয় তা জানতে চান।
- **শিক্ষার্থী ও শিক্ষক** যাদের এমন code দরকার যা একবার বসেই পড়া যায়।

আপনার দরকার Python-এর প্রাথমিক জ্ঞান এবং একটি API key। Machine learning-এর দরকার নেই।

## শেষে আপনি যা ব্যাখ্যা করতে পারবেন

- একটি tool call আসলে কী (এটি শুধুই text)
- কেন loop-ই agent, model নয়
- আসল agent-গুলো context window কীভাবে সামলায়
- Memory, RAG আর skills-এর মধ্যে পার্থক্য (এগুলো আলাদা সমস্যা সমাধান করে)
- MCP আসলে কী করে — এবং কখন আপনার এটি দরকার নেই
- কেন subagent context isolation-এর জন্য, parallelism-এর জন্য নয়

## Roadmap

| অবস্থা | বিষয় |
|---|---|
| ✅ | অধ্যায় 1–8 |
| 🔜 | Context compaction (একটি লম্বা conversation সংক্ষেপ করা) |
| 🔜 | Human-in-the-loop approval gate |
| 🔜 | Planning / todo tool |
| 💡 | আপনার প্রস্তাব — [একটি issue খুলুন](https://github.com/PujiPrastyo/build-your-own-agent/issues) |

## FAQ

**কোনো framework ব্যবহার করা হয়নি কেন?**
Framework সিদ্ধান্তগুলো লুকিয়ে রাখে। পুরো বিষয়টাই হলো সেই সিদ্ধান্তগুলো দেখা।

**আমি কি production-এ এটি ব্যবহার করতে পারি?**
Code-টি ইচ্ছাকৃতভাবে ছোট এবং পড়ার মতো। Pattern-গুলো production-এ চলে; error handling আপনার যোগ করতে হবে।

**কোন model ব্যবহার করা হয়েছে?**
OpenAI-compatible যেকোনোটিই। উদাহরণগুলো default হিসেবে একটি ছোট, সস্তা model নেয় — পুরো কোর্সের খরচ এক ডলারেরও কম।

**আমি কি অনুবাদে সাহায্য করতে পারি?**
হ্যাঁ — [issue #2](https://github.com/PujiPrastyo/build-your-own-agent/issues/2) দেখুন।

**এটি অন্য "build your own X" repo-গুলোর থেকে কীভাবে আলাদা?**
প্রতি ধারণার জন্য একটি করে ফাইল, এবং প্রতিটি অধ্যায় একটি কাজ করা agent-এ শেষ হয় — কোনো টুকরোতে নয়।

## অবদান

[CONTRIBUTING.md](CONTRIBUTING.md) দেখুন। অনুবাদ, typo ঠিক করা আর নতুন অধ্যায়ের প্রস্তাব স্বাগতম।

## লাইসেন্স

MIT — [LICENSE](LICENSE) দেখুন।
