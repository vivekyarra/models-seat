import test from "node:test";
import assert from "node:assert/strict";
import http from "node:http";
import * as Sentry from "@sentry/node";

process.env.SENTRY_DSN = "https://public@localhost/1";
const { sendHumanTrace } = await import("../lib/trace.mjs");

test("a player's trace carries no request data or IP address", async () => {
  const seen = [];
  Sentry.getClient().on("beforeEnvelope", (e) => seen.push(JSON.stringify(e)));
  const server = http.createServer(async (req, res) => {
    const end = Date.now();
    await sendHumanTrace({ id: crypto.randomUUID(), start: end - 9000, end, answer: 10, turns: [] });
    res.end("ok");
  }).listen(0);
  await fetch(`http://localhost:${server.address().port}/`, { headers: { "x-forwarded-for": "203.0.113.77", "user-agent": "secret-agent" } });
  server.close();
  const all = seen.join("\n");
  assert.match(all, /invoke_agent/);
  assert.match(all, /chat human/);
  assert.match(all, /parent_span_id/);
  assert.match(all, /gen_ai\.conversation\.id/);
  assert.doesNotMatch(all, /203\.0\.113\.77|secret-agent|127\.0\.0\.1|::1|http\.server|\{\{auto\}\}|"infer_ip":"auto"/);
});
