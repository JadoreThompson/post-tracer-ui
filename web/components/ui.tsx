"use client";

/** Shared building blocks for pages. */
import Link from "next/link";
import { useEffect, useEffectEvent, useRef, useState, type ReactNode } from "react";
import { Chips, Count, Pill, PlatformPill, StatusPill } from "@/components/chips";
import { ICONS } from "@/lib/commands";
import { ago, compact, shortUrl } from "@/lib/format";
import { METRIC_FIELDS, type Dashboard, type Post } from "@/lib/models";

export function SectionTitle({ children, extra }: { children: ReactNode; extra?: ReactNode }) {
  return (
    <h2 className="section-title">
      {children}
      {extra !== undefined && <> {extra}</>}
    </h2>
  );
}

/**
 * A KPI tile:   VIEWS        <- muted label
 *               228.2k       <- headline, bold, unit muted
 *               24h   92.4k  <- secondary rows, value right-aligned
 */
export function StatCard({ label, value, rows = [] }: { label: string; value: string; rows?: [string, ReactNode][] }) {
  const match = /^(-?[\d.]+)([kMB])$/.exec(value);
  return (
    <div className="card stat-card">
      <div className="stat-label">{label.toUpperCase()}</div>
      <div className="stat-value">
        {match ? (
          <>
            {match[1]}
            <span className="stat-unit">{match[2]}</span>
          </>
        ) : (
          value
        )}
      </div>
      {rows.length > 0 && (
        <dl className="stat-rows">
          {rows.map(([k, v]) => (
            <div key={k}>
              <dt>{k}</dt>
              <dd>{v}</dd>
            </div>
          ))}
        </dl>
      )}
    </div>
  );
}

export function Empty({ children }: { children: ReactNode }) {
  return <p className="empty">{children}</p>;
}

/** Loading / error states shared by every data-backed page. */
export function LoadState({ error, retry }: { error?: unknown; retry: () => void }) {
  if (!error) return <p className="state muted">Loading…</p>;
  return (
    <div className="state">
      <Chips>
        <Pill tone="error" icon={ICONS.dot}>
          Couldn&apos;t load
        </Pill>
        <span>{error instanceof Error ? error.message : String(error)}</span>
      </Chips>
      <p className="muted">
        <button type="button" className="link-key" onClick={retry}>
          ctrl+r
        </button>{" "}
        retry · check the API base URL in{" "}
        <Link href="/settings" className="link-key">
          Settings
        </Link>{" "}
        (3)
      </p>
    </div>
  );
}

export interface Column<T> {
  header: string;
  numeric?: boolean;
  render: (row: T) => ReactNode;
  className?: string;
}

/**
 * A row-cursor table, like the TUI's DataTable: ↑/↓ (or j/k) move, enter opens,
 * click opens. The selected row is reported so page keys (e, d) can act on it.
 */
export function Table<T>({
  columns,
  rows,
  rowKey,
  onOpen,
  onSelect,
  autoFocus = true,
  label,
}: {
  columns: Column<T>[];
  rows: T[];
  rowKey: (row: T) => string;
  onOpen?: (row: T) => void;
  onSelect?: (row: T | null) => void;
  autoFocus?: boolean;
  label?: string;
}) {
  const [cursor, setCursor] = useState(0);
  const ref = useRef<HTMLTableElement>(null);
  const index = Math.min(cursor, rows.length - 1);
  const selected = index >= 0 ? rows[index] : null;
  const selectedKey = selected ? rowKey(selected) : null;

  const reportSelection = useEffectEvent(() => onSelect?.(selected));
  useEffect(() => reportSelection(), [selectedKey]);

  useEffect(() => {
    if (autoFocus && !document.activeElement?.closest("input, textarea, select, .dialog")) {
      ref.current?.focus({ preventScroll: true });
    }
  }, [autoFocus]);

  useEffect(() => {
    if (document.activeElement === ref.current) {
      ref.current?.querySelector('[aria-selected="true"]')?.scrollIntoView({ block: "nearest" });
    }
  }, [index]);

  const onKeyDown = (e: React.KeyboardEvent) => {
    if (e.ctrlKey || e.metaKey || e.altKey || !rows.length) return;
    const page = Math.max(1, Math.floor(window.innerHeight / 36) - 4);
    const moves: Record<string, number> = { ArrowDown: 1, j: 1, ArrowUp: -1, k: -1, PageDown: page, PageUp: -page };
    if (e.key in moves) setCursor(Math.max(0, Math.min(rows.length - 1, index + moves[e.key])));
    else if (e.key === "Home") setCursor(0);
    else if (e.key === "End") setCursor(rows.length - 1);
    else if (e.key === "Enter" && selected && onOpen) onOpen(selected);
    else return;
    e.preventDefault();
  };

  return (
    <table className="table" tabIndex={0} ref={ref} onKeyDown={onKeyDown} aria-label={label}>
      <thead>
        <tr>
          {columns.map((c) => (
            <th key={c.header} className={c.numeric ? "num" : undefined}>
              {c.header}
            </th>
          ))}
        </tr>
      </thead>
      <tbody>
        {rows.map((row, i) => (
          <tr
            key={rowKey(row)}
            aria-selected={i === index}
            className={onOpen ? "clickable" : undefined}
            onClick={() => {
              setCursor(i);
              onOpen?.(row);
            }}
          >
            {columns.map((c) => (
              <td key={c.header} className={[c.numeric ? "num" : "", c.className ?? ""].join(" ").trim() || undefined}>
                {c.render(row)}
              </td>
            ))}
          </tr>
        ))}
      </tbody>
    </table>
  );
}

/** Posts + one card per metric (totals, with 24h / 48h rows). */
export function MetricCards({ dash }: { dash: Dashboard }) {
  return (
    <div className="cards">
      <StatCard
        label="Posts"
        value={String(dash.totalPosts)}
        rows={[
          ["with metrics", String(dash.postsWithMetrics)],
          ["no metrics", String(dash.totalPosts - dash.postsWithMetrics)],
        ]}
      />
      {METRIC_FIELDS.map((f) => (
        <StatCard
          key={f}
          label={f}
          value={compact(dash.totals[f])}
          rows={[
            ["24h", compact(dash.metrics24h[f])],
            ["48h", compact(dash.metrics48h[f])],
          ]}
        />
      ))}
    </div>
  );
}

/** A posts table. Pass campaign `names` (id -> name) to show a Campaign column. */
export function PostsTable({
  posts,
  names,
  onOpen,
}: {
  posts: Post[];
  names?: Map<string, string>;
  onOpen: (post: Post) => void;
}) {
  const columns: Column<Post>[] = [
    { header: "Platform", render: (p) => <PlatformPill platform={p.platform} /> },
    { header: "Post", render: (p) => <span title={p.url}>{shortUrl(p.url, 30)}</span> },
    ...(names ? [{ header: "Campaign", render: (p: Post) => names.get(p.campaignId) ?? "—" }] : []),
    { header: "Status", render: (p) => <StatusPill status={p.status} /> },
    { header: "Views", numeric: true, render: (p) => compact(p.latest?.views) },
    { header: "Likes", numeric: true, render: (p) => compact(p.latest?.likes) },
    { header: "24h views", numeric: true, render: (p) => compact(p.window24h.metrics?.views) },
    { header: "48h views", numeric: true, render: (p) => compact(p.window48h.metrics?.views) },
    { header: "Uploaded", className: "muted", render: (p) => ago(p.uploadedAt) },
  ];
  return <Table label="Posts" columns={columns} rows={posts} rowKey={(p) => p.id} onOpen={onOpen} />;
}

export { Count };
