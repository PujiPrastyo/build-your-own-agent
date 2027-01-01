/**
 * Chapter 1 - The Loop
 * ====================
 *
 * Every chatbot and every agent starts here: a list of messages and a loop.
 *
 * The Claude API is *stateless*. It remembers nothing between calls. The
 * "memory" of a conversation is just an array that we send in full,
 * every single time.
 *
 * Run it:
 *     npx tsx agent.ts
 */

import { realpathSync } from "node:fs";
import { createInterface } from "node:readline";
import Anthropic from "@anthropic-ai/sdk";

// The SDK's types for one message we send, and for the reply we get back.
type MessageParam = Anthropic.Beta.BetaMessageParam;
type Message = Anthropic.Beta.BetaMessage;

const MODEL = "claude-opus-5-6";

/** One call to the model. Everything else in this repo is built around this. */
export function askClaude(client: Anthropic, messages: MessageParam[]): Promise<Message> {
  return client.beta.messages.create({
    model: MODEL,
    max_tokens: 16000,
    messages,
    output_config: { effort: "medium" }, // low | medium | high | xhigh | max
    // If the model declines a request, let the API retry it on a fallback model.
    betas: ["server-side-fallback-2026-07-01"],
    fallbacks: "default",
  });
}

/** A response is a list of content blocks. We only want the text ones. */
export function textOf(response: Message): string {
  return response.content.map((block) => (block.type === "text" ? block.text : "")).join("");
}

export async function chatTurn(client: Anthropic, messages: MessageParam[], userText: string) {
  // 1. Add what the user said to the history.
  messages.push({ role: "user", content: userText });

  // 2. Send the *whole* history to the model.
  const response = await askClaude(client, messages);

  // 3. Add the model's reply to the history. We append the full content
  //    (not just the text) so nothing the API needs later gets lost.
  messages.push({ role: "assistant", content: response.content });

  if (response.stop_reason === "refusal") return "[the model declined to answer]";
  return textOf(response);
}

/** Turn an API error into one line you can act on. null means: a real bug. */
export function apiProblem(error: unknown): string | null {
  const notSignedIn = "Not signed in. Run `ant auth login` (or set ANTHROPIC_API_KEY), then retry.";
  if (error instanceof Anthropic.CredentialsError) return notSignedIn;
  if (error instanceof Anthropic.APIConnectionError) {
    return "Could not reach the API. Check your internet connection.";
  }
  if (!(error instanceof Anthropic.APIError) || !error.status) return null;

  if (error.status === 401) return notSignedIn;
  if (error.message.includes("credit balance")) {
    return "No API credits left. Add some at https://platform.claude.com/buy_credits";
  }
  if (error.status === 429 || error.status >= 500) {
    return "The API is busy or rate-limited. Wait a moment, then try again.";
  }
  return error.message.split("\n")[0].slice(0, 300);
}

async function main() {
  const client = new Anthropic(); // reads `ant auth login` or ANTHROPIC_API_KEY
  const messages: MessageParam[] = []; // <- this array IS the conversation

  console.log("Chapter 1: the loop. Type 'exit' to quit.\n");
  process.stdout.write("you> ");
  for await (const line of createInterface({ input: process.stdin })) {
    const userText = line.trim();
    if (userText === "exit" || userText === "quit") break;
    if (userText) {
      const start = messages.length;
      try {
        console.log(`\nclaude> ${await chatTurn(client, messages, userText)}\n`);
      } catch (error) {
        const problem = apiProblem(error);
        if (problem === null) throw error; // a bug in our code: keep the full stack trace
        messages.length = start; // drop the failed turn so the history stays valid
        console.log(`\n[!] ${problem}\n`);
      }
    }
    process.stdout.write("you> ");
  }
}

// Only start chatting when this file is run directly, not when a test imports it.
if (realpathSync(process.argv[1]) === import.meta.filename) await main();
