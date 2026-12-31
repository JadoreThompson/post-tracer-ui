/** Display formatting helpers (ported from the TUI's format.py). */

export function compact(n: number | null | undefined): string {
  if (n === null || n === undefined) return "—";
  const sign = n < 0 ? "-" : "";
  const abs = Math.abs(n);
  for (const [div, suffix] of [
    [1e9, "B"],
    [1e6, "M"],
    [1e3, "k"],
  ] as const) {
    if (abs >= div) return `${sign}${(abs / div).toFixed(1).replace(/\.0$/, "")}${suffix}`;
  }
  return `${sign}${abs}`;
}

export function signed(n: number | null | undefined): string {
  if (n === null || n === undefined) return "—";
  return (n > 0 ? "+" : "") + compact(n);
}

export function ago(when: Date | null | undefined, now: Date = new Date()): string {
  if (!when) return "—";
  let seconds = Math.trunc((now.getTime() - when.getTime()) / 1000);
  const future = seconds < 0;
  seconds = Math.abs(seconds);
  for (const [unit, size] of [
    ["d", 86400],
    ["h", 3600],
    ["m", 60],
  ] as const) {
    if (seconds >= size) {
      const text = `${Math.floor(seconds / size)}${unit}`;
      return future ? `in ${text}` : `${text} ago`;
    }
  }
  return "now";
}

const pad = (n: number) => String(n).padStart(2, "0");

/** Local time as `YYYY-MM-DD HH:MM`. */
export function stamp(when: Date | null | undefined): string {
  if (!when) return "—";
  return `${when.getFullYear()}-${pad(when.getMonth() + 1)}-${pad(when.getDate())} ${pad(when.getHours())}:${pad(when.getMinutes())}`;
}

export function shortUrl(url: string, width = 48): string {
  const text = url.replace(/^[a-z]+:\/\//i, "").replace(/^www\./, "");
  return text.length <= width ? text : text.slice(0, width - 1) + "…";
}

/** Duration in seconds as a compact label for chart ticks: 6h, 1d 12h. */
export function duration(seconds: number): string {
  const h = Math.round(seconds / 3600);
  if (h < 24) return `${h}h`;
  const d = Math.floor(h / 24);
  return h % 24 ? `${d}d ${h % 24}h` : `${d}d`;
}
