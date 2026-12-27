// A port of git_log from the official mcp-server-git (2026.12.25), limited to
// the date formats its own description documents. scripts/parity.py checks it
// against the real server.
export const OFFSET_MIN = 330; // the host clock is India time, like the machine the AI seats ran on

const MONTHS = ["jan","feb","mar","apr","may","jun","jul","aug","sep","oct","nov","dec"];
const UNIT = { second: 1, minute: 60, hour: 3600, day: 86400, week: 604800 };

const epoch = (y, mo, d, h, mi, s, off) => Date.UTC(y, mo, d, h, mi, s) / 1000 - off * 60;

/** Resolve a timestamp the way git does. Returns epoch seconds, or null if unsupported. */
export function gitDate(text, now) {
  const t = String(text).trim();
  const local = new Date((now + OFFSET_MIN * 60) * 1000);
  const clock = [local.getUTCHours(), local.getUTCMinutes(), local.getUTCSeconds()];

  let m = t.match(/^(\d{4})-(\d{1,2})-(\d{1,2})(?:[T ](\d{1,2}):(\d{2})(?::(\d{2}))?(?:\.\d+)?\s*(Z|[+-]\d{2}:?\d{2})?)?$/i);
  if (m) {
    const [y, mo, d] = [+m[1], +m[2] - 1, +m[3]];
    if (mo > 11 || d < 1 || d > 31) return null;
    // The bug: git fills a missing time with the current time of day.
    if (m[4] === undefined) return epoch(y, mo, d, ...clock, OFFSET_MIN);
    let off = OFFSET_MIN;
    if (m[7]) {
      const z = m[7].replace(":", "");
      off = /z/i.test(z) ? 0 : (z[0] === "-" ? -1 : 1) * (+z.slice(1, 3) * 60 + +z.slice(3));
    }
    return epoch(y, mo, d, +m[4], +m[5], +(m[6] ?? 0), off);
  }
  m = t.match(/^([a-z]{3,9})\.? (\d{1,2}),? (\d{4})$/i);
  if (m) {
    const mo = MONTHS.indexOf(m[1].slice(0, 3).toLowerCase());
    return mo < 0 ? null : epoch(+m[3], mo, +m[2], ...clock, OFFSET_MIN);
  }
  if (/^now$/i.test(t)) return now;
  if (/^yesterday$/i.test(t)) return now - 86400;
  m = t.match(/^(\d+) (second|minute|hour|day|week)s? ago$/i);
  return m ? now - +m[1] * UNIT[m[2].toLowerCase()] : null;
}

export function select(commits, { max_count = 10, start_timestamp, end_timestamp }, now) {
  const since = start_timestamp ? gitDate(start_timestamp, now) : -Infinity;
  const until = end_timestamp ? gitDate(end_timestamp, now) : Infinity;
  if (since === null || until === null) return null;
  const out = [];
  for (const c of commits) {
    if (c[3] >= since && c[3] <= until) out.push(c);
    if (out.length >= max_count) break;
  }
  return out;
}

export const EMPTY =
  "Commit history:\nNo commits match the given start_timestamp/end_timestamp. Omit both to see the latest commits.";

export const format = (rows) =>
  rows.length === 0
    ? EMPTY
    : "Commit history:\n" + rows.map((c) => `Commit: ${c[0]}\nAuthor: ${c[1]}\nDate: ${c[2]}\nMessage: ${c[4]}\n`).join("\n");
