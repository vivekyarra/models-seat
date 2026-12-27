import { cleanArgs, runTool } from "../lib/seat.mjs";

export default function handler(req, res) {
  if (req.method !== "POST") return res.status(405).end();
  try {
    const now = Math.floor(Date.now() / 1000);
    const { text } = runTool(cleanArgs(req.body), now);
    res.json({ text, at: now });
  } catch (e) {
    res.status(400).json({ error: e.message });
  }
}
