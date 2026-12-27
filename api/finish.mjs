import { cleanArgs, runTool, byHour, TRUTH } from "../lib/seat.mjs";
import { sendHumanTrace } from "../lib/trace.mjs";

export default async function handler(req, res) {
  if (req.method !== "POST") return res.status(405).end();
  try {
    const b = req.body ?? {};
    const answer = Number(b.answer);
    const end = Date.now();
    const start = Number(b.start);
    if (!Number.isInteger(answer) || answer < 0 || answer > 1e6) throw new Error("The answer must be a whole number");
    if (!/^[0-9a-f-]{36}$/.test(b.id ?? "")) throw new Error("Bad session id");
    if (!(start < end && end - start < 3600e3)) throw new Error("This session expired. Reload to start again");
    if (!Array.isArray(b.turns) || b.turns.length > 20) throw new Error("Too many tool calls");
    let last = start;
    const turns = b.turns.map((t) => {
      const args = cleanArgs(t.args);
      const s = Number(t.start), e = Number(t.end), at = Number(t.at);
      if (!(s >= last && e >= s && e <= end && Math.abs(at * 1000 - s) < 60e3)) throw new Error("Bad timings");
      last = e;
      return { args, start: s, end: e, result: runTool(args, at) }; // recomputed, never trusted from the page
    });
    const traceId = await sendHumanTrace({ id: b.id, turns, answer, start, end, docs: b.docs });
    const now = Math.floor(end / 1000);
    res.json({ correct: answer === TRUTH, truth: TRUTH, traceId, calls: turns.map((t) => ({ args: t.args, count: t.result.count, byHour: byHour(t.args, now) })) });
  } catch (e) {
    res.status(400).json({ error: e.message });
  }
}
