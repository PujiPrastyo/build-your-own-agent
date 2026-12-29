"""
Offline tests: no API key, no network, no cost.

A FakeClient replays scripted model responses, so we can check that every
chapter's loop handles tool calls, results and stopping correctly.

    python -m unittest discover tests
"""

import importlib.util
import json
import os
import sys
import tempfile
import unittest
from types import SimpleNamespace as NS

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load(chapter, filename="agent.py"):
    path = os.path.join(REPO, chapter, filename)
    spec = importlib.util.spec_from_file_location(f"{chapter}_{filename}", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def text(t):
    return NS(type="text", text=t)


def tool_use(name, input, id="toolu_1"):
    return NS(type="tool_use", name=name, input=input, id=id)


def reply(*blocks, stop=None, tokens=0):
    if stop is None:
        stop = "tool_use" if any(b.type == "tool_use" for b in blocks) else "end_turn"
    return NS(content=list(blocks), stop_reason=stop,
              usage=NS(input_tokens=tokens, output_tokens=0))


class FakeClient:
    """Mimics client.beta.messages.create() with scripted responses."""

    def __init__(self, *responses):
        self.responses = list(responses)
        self.calls = []
        self.beta = NS(messages=NS(create=self._create))

    def _create(self, **kwargs):
        # Snapshot the messages: the agent keeps appending to the same list.
        self.calls.append({**kwargs, "messages": list(kwargs["messages"])})
        return self.responses.pop(0)


def quiet(*_):
    pass


class TestChapter1(unittest.TestCase):
    def test_history_is_resent_every_turn(self):
        m = load("01-the-loop")
        client = FakeClient(reply(text("Hi Ana!")), reply(text("Your name is Ana.")))
        messages = []
        self.assertEqual(m.chat_turn(client, messages, "I'm Ana"), "Hi Ana!")
        self.assertEqual(m.chat_turn(client, messages, "Who am I?"), "Your name is Ana.")
        self.assertEqual(len(client.calls[1]["messages"]), 3)  # user, assistant, user
        self.assertEqual(client.calls[0]["model"], "claude-opus-5-6")

    def test_refusal(self):
        m = load("01-the-loop")
        client = FakeClient(reply(stop="refusal"))
        self.assertIn("declined", m.chat_turn(client, [], "..."))


class TestChapter2(unittest.TestCase):
    def test_tool_loop(self):
        m = load("02-tools")
        client = FakeClient(
            reply(tool_use("calculator", {"expression": "2**10 + 1"})),
            reply(text("It is 1025.")),
        )
        messages = [{"role": "user", "content": "2**10+1?"}]
        self.assertEqual(m.run_agent(client, messages, log=quiet), "It is 1025.")
        result = client.calls[1]["messages"][-1]["content"][0]
        self.assertEqual(result["tool_use_id"], "toolu_1")
        self.assertEqual(result["content"], "1025")
        self.assertFalse(result["is_error"])

    def test_parallel_tools_and_errors_go_back_together(self):
        m = load("02-tools")
        client = FakeClient(
            reply(tool_use("calculator", {"expression": "__import__('os')"}, "a"),
                  tool_use("no_such_tool", {}, "b"),
                  tool_use("get_time", {}, "c")),
            reply(text("done")),
        )
        m.run_agent(client, [{"role": "user", "content": "x"}], log=quiet)
        results = client.calls[1]["messages"][-1]["content"]
        self.assertEqual([r["tool_use_id"] for r in results], ["a", "b", "c"])
        self.assertEqual([r["is_error"] for r in results], [True, True, False])

    def test_schemas(self):
        m = load("02-tools")
        names = [s["name"] for s in m.tool_schemas(m.TOOLS)]
        self.assertEqual(names, ["get_time", "calculator", "list_dir", "read_file"])


class TestChapter3(unittest.TestCase):
    def setUp(self):
        self.m = load("03-coding-agent")
        self.tmp = tempfile.TemporaryDirectory()
        self.m.ROOT = os.path.realpath(self.tmp.name)
        self.m.approve = lambda action: True

    def tearDown(self):
        self.tmp.cleanup()

    def test_write_edit_run(self):
        m = self.m
        client = FakeClient(
            reply(tool_use("write_file", {"path": "hello.py", "content": "print('hi')\n"})),
            reply(tool_use("edit_file", {"path": "hello.py", "old_text": "'hi'",
                                         "new_text": "'hello'"})),
            reply(tool_use("run_command", {"command": f'"{sys.executable}" hello.py'})),
            reply(text("Works.")),
        )
        self.assertEqual(m.run_agent(client, [{"role": "user", "content": "go"}], log=quiet),
                         "Works.")
        last = client.calls[3]["messages"][-1]["content"][0]
        self.assertIn("exit code 0", last["content"])
        self.assertIn("hello", last["content"])

    def test_cannot_escape_project(self):
        with self.assertRaises(PermissionError):
            self.m.read_file("../../etc/passwd")
        with self.assertRaises(PermissionError):
            self.m.list_files("../*")

    def test_declined_action_is_reported_to_model(self):
        m = self.m
        m.approve = lambda action: False
        client = FakeClient(
            reply(tool_use("write_file", {"path": "x.txt", "content": "x"})),
            reply(text("OK, I won't.")),
        )
        m.run_agent(client, [{"role": "user", "content": "go"}], log=quiet)
        result = client.calls[1]["messages"][-1]["content"][0]
        self.assertTrue(result["is_error"])
        self.assertIn("declined", result["content"])
        self.assertFalse(os.path.exists(os.path.join(m.ROOT, "x.txt")))

    def test_edit_requires_unique_match(self):
        path = os.path.join(self.m.ROOT, "a.txt")
        with open(path, "w") as f:
            f.write("x x")
        with self.assertRaises(ValueError):
            self.m.edit_file("a.txt", "x", "y")


class TestChapter4(unittest.TestCase):
    def test_memory_survives_sessions(self):
        m = load("04-memory")
        with tempfile.TemporaryDirectory() as tmp:
            m.MEMORY_FILE = os.path.join(tmp, "memory.md")
            client = FakeClient(
                reply(tool_use("remember", {"fact": "Prefers Python over Go"})),
                reply(text("Noted!")),
            )
            m.run_agent(client, m.build_system_prompt(),
                        [{"role": "user", "content": "I love Python"}], log=quiet)
            # A brand-new session starts with the memory in its system prompt.
            self.assertIn("Prefers Python over Go", m.build_system_prompt())
            self.assertEqual(m.forget("python"), "Forgot 1 memories.")
            self.assertEqual(m.load_memories(), [])


class TestChapter5(unittest.TestCase):
    def test_bm25_ranks_relevant_chunk_first(self):
        m = load("05-rag")
        chunks = [
            {"source": "a.md:1", "text": "Cats sleep most of the day."},
            {"source": "b.md:1", "text": "The BM25 ranking function scores documents."},
            {"source": "c.md:1", "text": "Dogs like walks. Dogs like the park."},
        ]
        hits = m.BM25(chunks).search("how does bm25 ranking work")
        self.assertEqual(hits[0]["source"], "b.md:1")
        self.assertEqual(m.BM25(chunks).search("zebra"), [])

    def test_loads_this_repo_and_answers_with_search(self):
        m = load("05-rag")
        chunks = m.load_chunks(REPO)
        self.assertGreater(len(chunks), 10)
        search = m.make_search_tool(m.BM25(chunks))
        self.assertIn("[", search("agent loop tool_use stop_reason"))
        client = FakeClient(reply(tool_use("search_docs", {"query": "BM25"})),
                            reply(text("See [05-rag/README.md:1].")))
        out = m.run_agent(client, [{"role": "user", "content": "?"}], search, log=quiet)
        self.assertIn("05-rag", out)


class TestChapter6(unittest.TestCase):
    def test_real_mcp_handshake_and_tool_call(self):
        m = load("06-mcp")
        with tempfile.TemporaryDirectory() as tmp:
            os.environ["NOTES_FILE"] = os.path.join(tmp, "notes.json")
            mcp = m.MCPClient([sys.executable, os.path.join(REPO, "06-mcp", "mcp_server.py")])
            try:
                self.assertEqual(mcp.server_name, "notes-from-scratch")
                tools = mcp.list_tools()
                self.assertEqual({t["name"] for t in tools}, {"add_note", "search_notes"})
                client = FakeClient(
                    reply(tool_use("add_note", {"title": "Launch", "body": "Jan 2027"})),
                    reply(tool_use("search_notes", {"query": "launch"}, "toolu_2")),
                    reply(text("Your launch is in Jan 2027.")),
                )
                out = m.run_agent(client, [{"role": "user", "content": "x"}], mcp, tools,
                                  log=quiet)
                self.assertEqual(out, "Your launch is in Jan 2027.")
                found = client.calls[2]["messages"][-1]["content"][0]["content"]
                self.assertIn("Launch: Jan 2027", found)
                with self.assertRaisesRegex(RuntimeError, "Unknown tool"):
                    mcp.call_tool("nope", {})
            finally:
                mcp.close()
                os.environ.pop("NOTES_FILE", None)


class TestChapter7(unittest.TestCase):
    def setUp(self):
        self.m = load("07-skills")
        self.skills = self.m.find_skills(self.m.DEFAULT_SKILLS)
        self.read_skill = self.m.make_read_skill(self.skills)

    def test_prompt_has_descriptions_but_not_instructions(self):
        system = self.m.build_system_prompt(self.skills)
        self.assertEqual(set(self.skills), {"release-notes", "explain-simply"})
        for skill in self.skills.values():
            self.assertIn(skill["description"], system)
        self.assertNotIn("Sort every change", system)

    def test_instructions_then_extra_file_are_loaded_on_demand(self):
        client = FakeClient(
            reply(tool_use("read_skill", {"name": "release-notes"})),
            reply(tool_use("read_skill", {"name": "release-notes", "file": "template.md"}, "b")),
            reply(text("## 2.1: Dark mode")),
        )
        out = self.m.run_agent(client, self.m.build_system_prompt(self.skills),
                               [{"role": "user", "content": "notes for 2.1"}],
                               self.read_skill, log=quiet)
        self.assertEqual(out, "## 2.1: Dark mode")
        instructions = client.calls[1]["messages"][-1]["content"][0]
        template = client.calls[2]["messages"][-1]["content"][0]
        self.assertIn("Sort every change", instructions["content"])
        self.assertNotIn("description:", instructions["content"])
        self.assertIn("**Breaking**", template["content"])
        self.assertFalse(instructions["is_error"] or template["is_error"])

    def test_bad_requests_are_reported_to_the_model(self):
        client = FakeClient(
            reply(tool_use("read_skill", {"name": "nope"}, "a"),
                  tool_use("read_skill", {"name": "release-notes",
                                          "file": "../explain-simply/SKILL.md"}, "b"),
                  tool_use("no_such_tool", {}, "c")),
            reply(text("Sorry.")),
        )
        self.m.run_agent(client, "", [{"role": "user", "content": "x"}],
                         self.read_skill, log=quiet)
        results = client.calls[1]["messages"][-1]["content"]
        self.assertEqual([r["is_error"] for r in results], [True, True, True])
        self.assertIn("Available: explain-simply", results[0]["content"])
        self.assertIn("outside the skill folder", results[1]["content"])

    def test_header_parsing_and_discovery(self):
        meta, body = self.m.parse_skill('---\nname: x\ndescription: "Use when: a"\n---\n\nDo it.\n')
        self.assertEqual(meta, {"name": "x", "description": "Use when: a"})
        self.assertEqual(body, "Do it.")
        with tempfile.TemporaryDirectory() as tmp:
            for folder, content in [("good", "---\ndescription: Works\n---\nHi"),
                                    ("no-description", "just text")]:
                os.mkdir(os.path.join(tmp, folder))
                with open(os.path.join(tmp, folder, "SKILL.md"), "w", encoding="utf-8") as f:
                    f.write(content)
            os.mkdir(os.path.join(tmp, "not-a-skill"))
            self.assertEqual(list(self.m.find_skills(tmp)), ["good"])


class TestChapter8(unittest.TestCase):
    def setUp(self):
        self.m = load("08-subagents")
        self.tmp = tempfile.TemporaryDirectory()
        with open(os.path.join(self.tmp.name, "big.txt"), "w", encoding="utf-8") as f:
            f.write("SECRET_DETAIL\n" * 100)

    def tearDown(self):
        self.tmp.cleanup()

    def run_main(self, *responses):
        client = FakeClient(*responses)
        self.log = []
        agent = self.m.make_agents(client, self.tmp.name, log=self.log.append)
        messages = [{"role": "user", "content": "What is in big.txt?"}]
        return client, messages, self.m.run_agent(client, agent, messages, log=self.log.append)

    def test_only_the_report_reaches_the_main_agent(self):
        client, messages, out = self.run_main(
            reply(tool_use("delegate", {"task": "Summarize big.txt"})),     # main
            reply(tool_use("read_file", {"path": "big.txt"}, "sub_1")),     # subagent
            reply(text("One line, 100 times.")),                            # subagent
            reply(text("It repeats one line.")),                            # main
        )
        self.assertEqual(out, "It repeats one line.")
        # The subagent starts with nothing but its task...
        self.assertEqual(client.calls[1]["messages"],
                         [{"role": "user", "content": "Summarize big.txt"}])
        # ...it did read the file...
        self.assertIn("SECRET_DETAIL", client.calls[2]["messages"][-1]["content"][0]["content"])
        # ...and the main agent's history holds the report, not the file.
        self.assertEqual(messages[2]["content"][0]["content"], "One line, 100 times.")
        self.assertNotIn("SECRET_DETAIL", str(messages))
        self.assertTrue(any("reported 20" in line for line in self.log))

    def test_each_agent_has_its_own_tools(self):
        client, _, _ = self.run_main(
            reply(tool_use("delegate", {"task": "t"})),
            reply(tool_use("delegate", {"task": "nested"}, "sub_1")),  # not allowed
            reply(text("Can't delegate.")),
            reply(text("ok")),
        )
        names = [[t["name"] for t in call["tools"]] for call in client.calls]
        self.assertEqual(names[0], ["list_files", "delegate"])
        self.assertEqual(names[1], ["list_files", "read_file"])
        nested = client.calls[2]["messages"][-1]["content"][0]
        self.assertTrue(nested["is_error"])
        self.assertIn("unknown tool", nested["content"])

    def test_files_stay_inside_the_project(self):
        tools = self.m.make_file_tools(self.tmp.name)
        self.assertEqual(tools["list_files"]["fn"](), "big.txt")
        with self.assertRaises(PermissionError):
            tools["read_file"]["fn"]("../../etc/passwd")
        with self.assertRaises(PermissionError):
            tools["list_files"]["fn"]("../*")


class TestChapter9(unittest.TestCase):
    def setUp(self):
        self.m = load("09-context-management")
        self.tmp = tempfile.TemporaryDirectory()
        with open(os.path.join(self.tmp.name, "big.txt"), "w", encoding="utf-8") as f:
            f.write("".join(f"line {i}\n" for i in range(1, 251)))
        self.tools = self.m.make_tools(self.tmp.name)
        self.big = self.m.CONTEXT_LIMIT + 1

    def tearDown(self):
        self.tmp.cleanup()

    def ask(self, client, chat, request):
        return self.m.run_agent(client, self.tools, chat, request, log=quiet)

    def test_short_conversations_are_left_alone(self):
        client = FakeClient(reply(text("a"), tokens=self.m.CONTEXT_LIMIT), reply(text("b")))
        chat = {"messages": [], "tokens": 0}
        self.ask(client, chat, "one")
        self.ask(client, chat, "two")
        self.assertEqual(len(client.calls), 2)
        self.assertEqual(len(chat["messages"]), 4)

    def test_compacts_in_the_middle_of_a_tool_loop(self):
        client = FakeClient(
            reply(tool_use("read_file", {"path": "big.txt"}), tokens=self.big),
            reply(text("big.txt counts lines.")),              # the summary
            reply(text("It has 250 lines."), tokens=50),       # back to work
        )
        chat = {"messages": [], "tokens": 0}
        self.assertEqual(self.ask(client, chat, "How long is big.txt?"), "It has 250 lines.")

        summary_call, next_call = client.calls[1], client.calls[2]
        # The summary call sees the whole history, tool result included, and can't use tools.
        self.assertEqual(summary_call["tool_choice"], {"type": "none"})
        self.assertIn("line 1\n", summary_call["messages"][2]["content"][0]["content"])
        # The next call starts over: one message with the summary and the exact request.
        self.assertEqual(len(next_call["messages"]), 1)
        self.assertIn("big.txt counts lines.", next_call["messages"][0]["content"])
        self.assertIn("How long is big.txt?", next_call["messages"][0]["content"])
        self.assertEqual(chat["tokens"], 50)
        self.assertEqual([m["role"] for m in chat["messages"]], ["user", "assistant"])

    def test_compacts_before_a_new_question(self):
        client = FakeClient(reply(text("a"), tokens=self.big), reply(text("S")), reply(text("b")))
        chat = {"messages": [], "tokens": 0}
        self.ask(client, chat, "one")
        self.assertEqual(self.ask(client, chat, "two"), "b")
        self.assertTrue(client.calls[2]["messages"][0]["content"].endswith("two"))

    def test_failed_summary_keeps_the_history(self):
        for bad in (reply(text("half a summ"), stop="max_tokens"), reply(stop="refusal"), reply()):
            client = FakeClient(bad, reply(text("ok")))
            chat = {"messages": [{"role": "user", "content": "one"},
                                 {"role": "assistant", "content": "a"}], "tokens": self.big}
            self.assertEqual(self.ask(client, chat, "two"), "ok")
            self.assertEqual(client.calls[1]["messages"][0]["content"], "one")
            self.assertEqual(len(chat["messages"]), 4)

    def test_files_are_read_in_pages(self):
        read_file = self.tools["read_file"]
        self.assertIn("line 200\n", read_file("big.txt"))
        self.assertNotIn("line 201\n", read_file("big.txt"))
        self.assertIn("(50 more lines)", read_file("big.txt"))
        self.assertIn("  250  line 250", read_file("big.txt", start=201))
        self.assertNotIn("more lines", read_file("big.txt", start=201))
        with self.assertRaises(PermissionError):
            read_file("../../etc/passwd")


class FakeAPIError(Exception):
    def __init__(self, message, status_code=None):
        super().__init__(message)
        self.status_code = status_code


class TestFriendlyErrors(unittest.TestCase):
    CHAPTERS = ["01-the-loop", "02-tools", "03-coding-agent", "04-memory", "05-rag", "06-mcp",
                "07-skills", "08-subagents", "09-context-management"]

    def test_every_chapter_explains_api_errors_in_one_line(self):
        connection = type("APIConnectionError", (Exception,), {})
        cases = [
            (FakeAPIError("401 invalid x-api-key", 401), "Not signed in"),
            (TypeError("Could not resolve authentication method. Expected..."), "Not signed in"),
            (FakeAPIError("400 Your credit balance is too low to access the API", 400),
             "No API credits left"),
            (FakeAPIError("529 overloaded", 529), "busy"),
            (FakeAPIError("429 rate limit", 429), "busy"),
            (connection("Connection refused"), "Could not reach the API"),
            (FakeAPIError("404 model: not-a-model\nmore details", 404), "404 model: not-a-model"),
        ]
        for chapter in self.CHAPTERS:
            explain = load(chapter).api_problem
            for error, expected in cases:
                with self.subTest(chapter=chapter, error=str(error)):
                    self.assertIn(expected, explain(error))
            # Bugs in our own code are not hidden behind a friendly message.
            self.assertIsNone(explain(ValueError("bad value")))
            self.assertIsNone(explain(TypeError("unsupported operand")))


if __name__ == "__main__":
    unittest.main()
