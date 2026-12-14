// Light emphasis for multi-line agent text: a title line, warning lines, verdict lines and
// bracketed markers such as [PRIVATE] or [1]. It only adds styling: the text itself, newlines
// included, is never changed, so what is shown is exactly what the agent sent.

export type Tag = "private" | "shared" | "public" | "claim" | "pending" | "cite";
export type Seg = { text: string; tag?: Tag };
export type LineKind = "title" | "warn" | "verdict" | "label" | "plain";

const TOKEN = /\[(PRIVATE|SHARED|CLAIM|pending|public · source|\d{1,2})\]/g;

function tagOf(inner: string): Tag {
  switch (inner) {
    case "PRIVATE":
      return "private";
    case "SHARED":
      return "shared";
    case "CLAIM":
      return "claim";
    case "pending":
      return "pending";
    case "public · source":
      return "public";
    default:
      return "cite";
  }
}

/** Split one line into plain text and bracketed markers. Joining the pieces gives the line back. */
export function markLine(line: string): Seg[] {
  const out: Seg[] = [];
  let last = 0;
  for (const m of line.matchAll(TOKEN)) {
    const start = m.index ?? 0;
    if (start > last) out.push({ text: line.slice(last, start) });
    out.push({ text: m[0], tag: tagOf(m[1]) });
    last = start + m[0].length;
  }
  if (last < line.length) out.push({ text: line.slice(last) });
  return out;
}

/** How a line is emphasised. Only the first line can be a title ("RESEARCH NOTE (draft)"). */
export function lineKind(line: string, first: boolean): LineKind {
  const t = line.trim();
  if (t.startsWith("⚠")) return "warn";
  if (first && /^[A-Z][A-Z]+(?: [A-Z·]+)+/.test(t)) return "title";
  if (/^\d+ (?:held )?claims? (?:held|removed|released)\b/.test(t)) return "verdict";
  if (/^[A-Z][a-z]+(?: [a-z]+)*:$/.test(t)) return "label";
  return "plain";
}
