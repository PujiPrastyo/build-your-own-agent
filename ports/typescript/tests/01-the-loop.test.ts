/**
 * Offline tests for chapter 1: no API key, no network, no cost.
 *
 * The same checks as tests/test_offline.py and tests/test_wire.py make for the
 * Python version: scripted responses first, then the real program and the real
 * SDK talking to a fake API server on localhost.
 *
 *     npm test
 */

import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { createServer } from "node:http";
import type { AddressInfo } from "node:net";
import { test } from "node:test";
import { fileURLToPath } from "node:url";
import Anthropic from "@anthropic-ai/sdk";
import { apiProblem, chatTurn, textOf } from "../01-the-loop/agent.ts";

type Message = Anthropic.Beta.BetaMessage;

function reply(content: object[], stop_reason = "end_turn") {
  return {
    id: "msg_test", type: "message", role: "assistant", model: "claude-opus-5-6",
    content, stop_reason, stop_sequence: null,
    usage: { input_tokens: 10, output_tokens: 5 },
  };
}

const text = (t: string) => ({ type: "text", text: t });

/** Mimics client.beta.messages.create() with scripted responses. */
function fakeClient(...responses: object[]) {
  const calls: any[] = [];
  const create = async (params: any) => {
    // Snapshot the messages: the agent keeps appending to the same array.
    calls.push({ ...params, messages: [...params.messages] });
    return responses.shift();
  };
  return { client: { beta: { messages: { create } } } as unknown as Anthropic, calls };
}

test("the whole history is resent every turn", async () => {
  const { client, calls } = fakeClient(reply([text("Hi Ana!")]), reply([text("Your name is Ana.")]));
  const messages: Anthropic.Beta.BetaMessageParam[] = [];
  assert.equal(await chatTurn(client, messages, "I'm Ana"), "Hi Ana!");
  assert.equal(await chatTurn(client, messages, "Who am I?"), "Your name is Ana.");
  assert.deepEqual(calls[1].messages.map((m: any) => m.role), ["user", "assistant", "user"]);
  assert.equal(calls[0].model, "claude-opus-5-6");
});

test("a refusal is reported, and stays in the history", async () => {
  const { client } = fakeClient(reply([], "refusal"));
  const messages: Anthropic.Beta.BetaMessageParam[] = [];
  assert.equal(await chatTurn(client, messages, "..."), "[the model declined to answer]");
  assert.equal(messages.length, 2);
});

test("textOf joins the text blocks and skips the rest", () => {
  const thinking = { type: "thinking", thinking: "hmm", signature: "sig" };
  assert.equal(textOf(reply([thinking, text("a"), text("b")]) as Message), "ab");
});

test("API errors are explained in one line", () => {
  const apiError = (status: number, message: string) =>
    Anthropic.APIError.generate(status, { error: { message } }, undefined, new Headers());
  const cases: [Error, string][] = [
    [apiError(401, "invalid x-api-key"), "Not signed in"],
    [new Anthropic.CredentialsError("Could not resolve authentication method."), "Not signed in"],
    [apiError(400, "Your credit balance is too low to access the API"), "No API credits left"],
    [apiError(529, "overloaded"), "busy"],
    [apiError(429, "rate limit"), "busy"],
    [new Anthropic.APIConnectionError({ message: "Connection refused" }), "Could not reach the API"],
    [new Anthropic.APIConnectionTimeoutError(), "Could not reach the API"],
  ];
  for (const [error, expected] of cases) {
    assert.ok(apiProblem(error)?.includes(expected), `${error.message} -> ${apiProblem(error)}`);
  }
  assert.equal(apiProblem(apiError(404, "model: not-a-model\nmore details")), "404 model: not-a-model");
});

test("bugs in our own code are not hidden behind a friendly message", () => {
  assert.equal(apiProblem(new TypeError("x is not a function")), null);
  assert.equal(apiProblem("not even an Error"), null);
});

/** Run agent.ts for real, typing `input`, against a fake API that replays `script`. */
async function runAgent(input: string, script: [status: number, body: object][]) {
  const requests: any[] = [];
  const server = createServer(async (req, res) => {
    let body = "";
    for await (const chunk of req) body += chunk;
    requests.push({ url: req.url, headers: req.headers, body: JSON.parse(body) });
    const [status, answer] = script.shift()!;
    res.writeHead(status, { "content-type": "application/json" }).end(JSON.stringify(answer));
  });
  await new Promise<void>((ready) => server.listen(0, "127.0.0.1", ready));
  const { port } = server.address() as AddressInfo;
  try {
    const agent = fileURLToPath(new URL("../01-the-loop/agent.ts", import.meta.url));
    const child = spawn(process.execPath, ["--import", "tsx", agent], {
      cwd: fileURLToPath(new URL("..", import.meta.url)),
      env: {
        ...process.env,
        ANTHROPIC_API_KEY: "test-key-not-real",
        ANTHROPIC_BASE_URL: `http://127.0.0.1:${port}`,
      },
    });
    let stdout = "", stderr = "";
    child.stdout.on("data", (chunk) => (stdout += chunk));
    child.stderr.on("data", (chunk) => (stderr += chunk));
    child.stdin.end(input);
    const code = await new Promise((done) => child.on("close", done));
    return { stdout, stderr, code, requests };
  } finally {
    server.close();
  }
}

test("the real program remembers the conversation", async () => {
  const thinking = { type: "thinking", thinking: "", signature: "sig" };
  const { stdout, stderr, code, requests } = await runAgent("I'm Ana\n\nWho am I?\nexit\nnot sent\n", [
    [200, reply([thinking, text("Hi Ana!")])],
    [200, reply([text("Your name is Ana.")])],
  ]);
  assert.equal(stderr, "");
  assert.equal(code, 0);
  assert.match(stdout, /claude> Hi Ana!/);
  assert.match(stdout, /claude> Your name is Ana\./);

  assert.equal(requests.length, 2); // the blank line and everything after "exit" send nothing
  const [first, second] = requests;
  assert.ok(first.url.startsWith("/v1/messages"));
  assert.match(first.headers["anthropic-beta"], /server-side-fallback-2026-07-01/);
  assert.deepEqual(first.body, {
    model: "claude-opus-5-6",
    max_tokens: 16000,
    messages: [{ role: "user", content: "I'm Ana" }],
    output_config: { effort: "medium" },
    fallbacks: "default",
  });
  // The reply is echoed back unchanged, thinking block included.
  assert.deepEqual(second.body.messages, [
    { role: "user", content: "I'm Ana" },
    { role: "assistant", content: [thinking, text("Hi Ana!")] },
    { role: "user", content: "Who am I?" },
  ]);
});

test("a failed turn is explained and rolled back, and end of input quits", async () => {
  const noCredits = {
    type: "error",
    error: {
      type: "invalid_request_error",
      message: "Your credit balance is too low to access the Anthropic API.",
    },
  };
  const { stdout, stderr, code, requests } = await runAgent("hi\nhi again\n", [
    [400, noCredits],
    [200, reply([text("Hello again.")])],
  ]);
  assert.equal(stderr, "");
  assert.equal(code, 0);
  assert.match(stdout, /\[!\] No API credits left\./);
  assert.match(stdout, /claude> Hello again\./);
  assert.deepEqual(requests[1].body.messages, [{ role: "user", content: "hi again" }]);
});

test("a bug still crashes with a stack trace", async () => {
  // A reply without content makes textOf throw a TypeError, which is not an API problem.
  const { stderr, code } = await runAgent("hi\n", [[200, { ...reply([]), content: null }]]);
  assert.notEqual(code, 0);
  assert.match(stderr, /TypeError/);
});
