/** Tiny fuzzy matcher used by the command palette (ported from fuzzy.py). */

const isAlnum = (ch: string | undefined) => !!ch && /[\p{L}\p{N}]/u.test(ch);

/** Score `text` against `query`; null if it is not a subsequence match. */
export function score(query: string, text: string): number | null {
  if (!query) return 0;
  const q = query.toLowerCase();
  const t = text.toLowerCase();
  if (!t) return null;
  const start = t.indexOf(q);
  if (start >= 0) {
    const bonus = start === 0 || !isAlnum(t[start - 1]) ? 12 : 6;
    return 100 + bonus + q.length * 4 - t.length * 0.05;
  }
  let total = 0;
  let ti = 0;
  let prev = -2;
  for (const ch of q) {
    const found = t.indexOf(ch, ti);
    if (found < 0) return null;
    total += 1;
    if (found === prev + 1) total += 3;
    if (found === 0 || !isAlnum(t[found - 1])) total += 4;
    total -= Math.min(found - ti, 5) * 0.3;
    prev = found;
    ti = found + 1;
  }
  return total;
}

/** Title matches count double, as in opencode's palette. */
export function weighted(query: string, title: string, category = "", extra = ""): number | null {
  const parts: [string, number][] = [
    [title, 2],
    [category, 1],
    [extra, 1],
  ];
  const hits = parts
    .filter(([text]) => text)
    .map(([text, w]) => [score(query, text), w] as const)
    .filter(([s]) => s !== null)
    .map(([s, w]) => s! * w);
  if (!hits.length) {
    // Allow a query to span title + category, e.g. "post open".
    const combined = score(query, `${category} ${title} ${extra}`);
    return combined !== null ? combined * 0.5 : null;
  }
  return hits.reduce((a, b) => a + b, 0);
}
