import { SYSTEM, QUESTION, TOOL } from "../lib/seat.mjs";
export default (req, res) => { res.setHeader("cache-control", "no-store"); res.json({ system: SYSTEM, question: QUESTION, tool: TOOL, now: Date.now() }); };
