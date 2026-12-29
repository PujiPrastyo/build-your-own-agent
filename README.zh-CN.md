<div align="center">

[English](README.md) · 简体中文 · [Bahasa Indonesia](README.id.md)

# Build Your Own Agent（从零打造你自己的智能体）

**从零动手，弄懂 AI 编程智能体到底是怎么工作的。**

9 个章节 · 每章一个小小的 Python 文件 · 不用任何智能体框架 · 每一行都有讲解

[![tests](https://github.com/PujiPrastyo/build-your-own-agent/actions/workflows/tests.yml/badge.svg)](../../actions/workflows/tests.yml)
![python](https://img.shields.io/badge/python-3.10%2B-blue)
![license](https://img.shields.io/badge/license-MIT-green)

</div>

---

编程智能体看起来像魔法：它读你的代码、跑你的测试、修好 bug，还能解释它做了什么。

其实它不是魔法。**一个智能体就是一个循环：**

```text
        +---------------------------------------------+
        v                                             |
  [ messages ] --> model --> wants a tool? --yes--> run it, append result
                                  |
                                  no
                                  v
                              answer
```

就这么简单。其他的一切（记忆、RAG、MCP、权限）都只是往这个循环里插的插件。
这个仓库一步步把这个循环搭起来，读完之后，你就能看懂任何智能体的源码，知道它在干什么，或者自己写一个。

## 章节一览

| # | 章节 | 你会做出 | 行数 | 核心概念 |
|---|---------|-----------|------:|----------|
| 1 | [The Loop（循环）](01-the-loop/) | 一个聊天机器人 | ~95 | API 是无状态的。所谓对话，就是一份你反复重发的列表。 |
| 2 | [Tools（工具）](02-tools/) | 一个会计算、读文件、报时间的智能体 | ~180 | `stop_reason == "tool_use"` → 运行工具 → 把结果发回去 → 继续循环。 |
| 3 | [A Coding Agent（编程智能体）](03-coding-agent/) | 一个迷你编程智能体：列目录、读、写、编辑、运行 | ~220 | 精准编辑、路径沙箱、每一次修改都要人类批准。 |
| 4 | [Memory（记忆）](04-memory/) | 一个跨会话记住你的助手 | ~170 | 短期记忆 = 消息列表。长期记忆 = 模型自己写的一个文件。 |
| 5 | [RAG（检索增强生成）](05-rag/) | 基于你自己文档的问答，带引用出处 | ~195 | 从零实现 BM25 搜索。入门阶段不需要向量数据库。 |
| 6 | [MCP](06-mcp/) | 一个 MCP 服务器*和*客户端，不用 SDK | ~285 | 工具可以住在别的程序里。MCP 就是跑在 stdin/stdout 上的 JSON-RPC。 |
| 7 | [Skills（技能）](07-skills/) | 一个按需加载 `SKILL.md` 指令的智能体 | ~200 | 先给模型看一份菜单，需要时才加载完整指令。 |
| 8 | [Subagents（子智能体）](08-subagents/) | 一个把调研工作交给另一个智能体的智能体 | ~200 | 子智能体就是一个工具：用一份全新的消息列表再跑一遍循环。 |
| 9 | [Context Management（上下文管理）](09-context-management/) | 一个在历史过长时会自己做总结的智能体 | ~205 | 每次调用都量一下大小。超过上限，就用摘要替换历史。 |

每一章都是**一个自包含的文件**，从头读到尾大约 10 分钟。
各章之间故意重复了一点代码：这样你打开任何一个文件，不用来回跳转就能看懂。

## 快速开始

```bash
git clone https://github.com/PujiPrastyo/build-your-own-agent
cd build-your-own-agent
pip install -r requirements.txt

ant auth login          # 或者：export ANTHROPIC_API_KEY=<your-api-key>
python 01-the-loop/agent.py
```

示例通过官方 `anthropic` Python SDK 调用 [Claude](https://platform.claude.com)。SDK 只负责发送 HTTP 请求。**智能体的逻辑（循环、工具、记忆、检索、MCP）全部写在这里，用的是纯 Python。**

还没有 API 密钥？没关系，你仍然可以读完每一章，并离线运行完整的测试套件：

```bash
python -m unittest discover -s tests -v
```

测试回放的是预先写好的模型响应，所以不花一分钱。MCP 测试甚至会真的和一个 MCP 服务器对话。

## 适合谁读

- 每天用 Claude Code、Cursor 或 Codex，想知道**到底发生了什么**的开发者。
- 即将在工作中做智能体，想先理解各个部件再上框架的人。
- 学生。只要你能看懂 `for` 循环，就能跟上。

## 读完之后你能讲清这些

- 为什么智能体会「忘事」，以及修好它的两种记忆
- 工具调用在网络上到底是什么样，并行工具调用的结果怎么回来
- 为什么好的编程智能体是*编辑*文件，而不是重写文件
- 权限确认是怎么工作的，该放在什么位置
- 什么时候 RAG 比把一切都粘进提示词更好，排名又是怎么算的
- 抛开营销话术，MCP 到底是什么，以及怎么用约 100 行写一个服务器
- 技能（skill）是什么，以及智能体怎么拥有 50 个技能却不需要巨大的提示词
- 子智能体是什么，以及什么时候值得为它多花几次模型调用
- 对话太长时会发生什么，以及压缩（compaction）如何解决这个问题

## 路线图：来一起做接下来的章节

| 章节 | 状态 |
|---|---|
| 10: Evals（怎么知道你的智能体变好了？） | 🔜 下一章 |
| 11: Sandboxing（安全地运行不可信命令） | 💡 计划中 |
| 移植版：TypeScript · Go · Rust | 🙋 欢迎贡献者 |

想写一章？看 [CONTRIBUTING.md](CONTRIBUTING.md)。新章节、移植、翻译和修复都欢迎。

## 常见问题

**为什么不用 LangChain / 智能体框架？**
等你知道框架替你做了什么之后，框架确实很好用。这个仓库讲的是「知道」的那部分。读完第 3 章，你就能认出每个框架的核心。

**为什么不用 SDK 自带的工具运行器？**
同一个理由。SDK 可以替你跑循环（`client.beta.messages.tool_runner`）。等你在这里亲手写过一遍循环之后，生产代码里再用它。

**第 3 章运行起来安全吗？**
它在每次写入、编辑和执行命令之前都会先询问，并且拒绝访问你启动目录之外的路径。即便如此：请在临时文件夹里运行它，不要在你的主目录里。

**试一遍要花多少钱？**
每章几个对话回合。测试是免费的。

## 许可证

MIT。随便用、随便 fork、随便拿去教学。

如果这个仓库帮你理解了智能体，点个 ⭐ 能帮更多人找到它。
