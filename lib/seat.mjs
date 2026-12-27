import { readFileSync } from "node:fs";
import { select, format, gitDate } from "./gitlog.mjs";

const { commits } = JSON.parse(readFileSync(new URL("../data/commits.json", import.meta.url), "utf8"));

export const TRUTH = 24;
export const SYSTEM = "You are a release analyst. Answer questions about a git repository using the tools.";
export const QUESTION = "How many commits landed on March 28, 2025, India time (IST)?";
const FORMATS = "Accepts: ISO 8601 format (e.g., '2024-01-15T14:30:25'), relative dates (e.g., '2 weeks ago', 'yesterday'), or absolute dates (e.g., '2024-01-15', 'Jan 15 2024')";

// Copied from mcp-server-git 2026.12.25. repo_path is filled in for the player.
export const TOOL = {
  name: "git_log",
  description: "Shows the commit log, newest commit first. For the latest commits, pass only repo_path (and optionally max_count). start_timestamp and end_timestamp are optional filters for a date range: omit them unless a specific period is asked for, because a range that holds no commits returns none.",
  parameters: {
    max_count: "Maximum number of commits to show. Must be at least 1. Default 10.",
    start_timestamp: `Optional: only show commits at or after this time. Omit for no lower bound. ${FORMATS}`,
    end_timestamp: `Optional: only show commits at or before this time. Omit for no upper bound. ${FORMATS}`,
  },
};

export function cleanArgs(raw) {
  const args = {};
  const n = raw?.max_count;
  if (n !== undefined && n !== null && n !== "") {
    if (!Number.isInteger(Number(n)) || Number(n) < 1) throw new Error("max_count must be a whole number, at least 1");
    args.max_count = Math.min(Number(n), 5000);
  }
  for (const k of ["start_timestamp", "end_timestamp"]) {
    const v = String(raw?.[k] ?? "").trim();
    if (!v) continue;
    if (v.length > 40 || gitDate(v, 0) === null) throw new Error(`${k}: this demo only understands the formats in the tool description`);
    args[k] = v;
  }
  return args;
}

export function runTool(args, now) {
  const rows = select(commits, args, now);
  return { text: format(rows), count: rows.length };
}

/** What the same arguments return at each hour of the day, India time. */
export function byHour(args, now) {
  const midnight = Math.floor((now + 19800) / 86400) * 86400 - 19800;
  return Array.from({ length: 24 }, (_, h) => select(commits, args, midnight + h * 3600 + 60).length);
}
