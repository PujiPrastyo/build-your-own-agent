"""
Wire test: the real Anthropic SDK talking to a fake local API server.

This checks what the offline tests can't: that our requests serialize the way
the API expects (tools, betas, fallbacks, tool_result blocks) and that real SDK
response objects flow through the loop. Still no key, no network, no cost.

Skipped automatically if the `anthropic` package is not installed.
"""

import io
import json
import os
import threading
import unittest
from contextlib import redirect_stdout
from http.server import BaseHTTPRequestHandler, HTTPServer
from unittest import mock

from test_offline import load

try:
    import anthropic
except ImportError:  # pragma: no cover
    anthropic = None


def message(content, stop_reason):
    return {"id": "msg_test", "type": "message", "role": "assistant",
            "model": "claude-opus-5-6", "content": content,
            "stop_reason": stop_reason, "stop_sequence": None,
            "usage": {"input_tokens": 10, "output_tokens": 5}}


class FakeAPI(BaseHTTPRequestHandler):
    script, requests = [], []

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["content-length"])))
        FakeAPI.requests.append({"path": self.path, "headers": dict(self.headers), "body": body})
        reply = FakeAPI.script.pop(0)
        status, reply = reply if isinstance(reply, tuple) else (200, reply)
        payload = json.dumps(reply).encode()
        self.send_response(status)
        self.send_header("content-type", "application/json")
        self.send_header("content-length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, *args):
        pass


@unittest.skipIf(anthropic is None, "anthropic SDK not installed")
class TestWire(unittest.TestCase):
    def setUp(self):
        self.server = HTTPServer(("127.0.0.1", 0), FakeAPI)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        FakeAPI.requests.clear()
        self.client = anthropic.Anthropic(
            api_key="test-key-not-real",
            base_url=f"http://127.0.0.1:{self.server.server_port}",
            max_retries=0,
        )

    def tearDown(self):
        self.client.close()
        self.server.shutdown()
        self.server.server_close()

    def test_chapter2_round_trip(self):
        FakeAPI.script = [
            message([{"type": "thinking", "thinking": "", "signature": "sig"},
                     {"type": "tool_use", "id": "toolu_9", "name": "calculator",
                      "input": {"expression": "6*7"}}], "tool_use"),
            message([{"type": "text", "text": "42"}], "end_turn"),
        ]
        m = load("02-tools")
        messages = [{"role": "user", "content": "6*7?"}]
        self.assertEqual(m.run_agent(self.client, messages, log=lambda *_: None), "42")

        first, second = FakeAPI.requests
        self.assertTrue(first["path"].startswith("/v1/messages"))
        self.assertIn("server-side-fallback-2026-07-01", first["headers"].get("anthropic-beta", ""))
        self.assertEqual(first["body"]["fallbacks"], "default")
        self.assertEqual(first["body"]["output_config"], {"effort": "medium"})
        self.assertEqual(first["body"]["tools"][1]["name"], "calculator")

        # Second request: the assistant turn is echoed back unchanged (thinking
        # block included) and followed by the tool result.
        assistant, tool_turn = second["body"]["messages"][1:]
        self.assertEqual([b["type"] for b in assistant["content"]], ["thinking", "tool_use"])
        self.assertEqual(tool_turn["content"][0],
                         {"type": "tool_result", "tool_use_id": "toolu_9",
                          "content": "42", "is_error": False})

    def test_api_error_is_one_line_and_the_turn_is_rolled_back(self):
        FakeAPI.script = [
            (400, {"type": "error", "error": {
                "type": "invalid_request_error",
                "message": "Your credit balance is too low to access the Anthropic API."}}),
            message([{"type": "text", "text": "Hello again."}], "end_turn"),
        ]
        m = load("02-tools")
        typed = iter(["hi", "hi again", "exit"])
        out = io.StringIO()
        env = {"ANTHROPIC_API_KEY": "test-key-not-real",
               "ANTHROPIC_BASE_URL": f"http://127.0.0.1:{self.server.server_port}"}
        with mock.patch.dict(os.environ, env), \
                mock.patch("builtins.input", lambda _prompt: next(typed)), \
                redirect_stdout(out):
            m.main()  # the real REPL, with the real SDK

        self.assertIn("[!] No API credits left.", out.getvalue())
        self.assertNotIn("Traceback", out.getvalue())
        self.assertIn("claude> Hello again.", out.getvalue())
        # The failed turn was dropped, so the retry starts a clean history.
        self.assertEqual(FakeAPI.requests[1]["body"]["messages"],
                         [{"role": "user", "content": "hi again"}])


if __name__ == "__main__":
    unittest.main()
