import test from "node:test";
import assert from "node:assert/strict";
import { runTool, cleanArgs, TRUTH } from "../lib/seat.mjs";

const at = (h) => Date.UTC(2026, 11, 27, h) / 1000 - 19800; // hour h, India time
const day = (s, e) => ({ max_count: 5000, start_timestamp: s, end_timestamp: e });

test("explicit times give the true count at any hour", () => {
  for (const h of [1, 9, 17, 23]) assert.equal(runTool(day("2025-03-28T00:00:00", "2025-03-28T23:59:59"), at(h)).count, TRUTH);
});
test("the bug: a one-day range written as bare dates is always empty", () => {
  assert.equal(runTool(day("2025-03-28", "2025-03-28"), at(17)).count, 0);
});
test("the bug: bare dates return different commits at different hours", () => {
  const counts = [1, 6, 12, 23].map((h) => runTool(day("2025-03-28", "2025-03-29"), at(h)).count);
  assert.ok(new Set(counts).size > 1, String(counts));
});
test("arguments are checked", () => {
  assert.throws(() => cleanArgs({ max_count: 0 }));
  assert.throws(() => cleanArgs({ start_timestamp: "noon-ish" }));
  assert.deepEqual(cleanArgs({ max_count: "", start_timestamp: " " }), {});
});
