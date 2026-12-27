import { byHour, TRUTH } from "../lib/seat.mjs";
export const ARGS = { start_timestamp: "2025-03-28", end_timestamp: "2025-03-29", max_count: 5000 };
export default (req, res) => res.json({ args: ARGS, truth: TRUTH, byHour: byHour(ARGS, Math.floor(Date.now() / 1000)) });
