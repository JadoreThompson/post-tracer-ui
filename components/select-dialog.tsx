"use client";

/**
 * An opencode-style select dialog: search box over a categorised list. Used for
 * the command palette and every picker (palettes, filters, ...).
 */
import { useEffect, useEffectEvent, useMemo, useRef, useState, type ReactNode } from "react";
import { categoryRank } from "@/lib/commands";
import { weighted } from "@/lib/fuzzy";
import { Keycap } from "@/components/chips";

export interface SelectOption<T> {
  title: string;
  value: T;
  description?: string;
  category?: string;
  footer?: string;
  search?: string;
  current?: boolean;
}

export function Modal({
  children,
  onClose,
  width = 560,
  top = false,
}: {
  children: ReactNode;
  onClose: () => void;
  width?: number;
  top?: boolean;
}) {
  return (
    <div
      className={`overlay${top ? " overlay-top" : ""}`}
      onMouseDown={(e) => e.target === e.currentTarget && onClose()}
    >
      <div className="dialog" style={{ width }} role="dialog" aria-modal="true">
        {children}
      </div>
    </div>
  );
}

export function DialogHeader({ title, onClose }: { title: string; onClose: () => void }) {
  return (
    <div className="dialog-header">
      <span className="dialog-title">{title}</span>
      <button type="button" className="hint" onClick={onClose}>
        esc
      </button>
    </div>
  );
}

export function SelectDialog<T>({
  title,
  options,
  placeholder = "Search",
  onDone,
  onMove,
}: {
  title: string;
  options: SelectOption<T>[];
  placeholder?: string;
  onDone: (value: T | null) => void;
  /** Called as the highlight moves (live preview). */
  onMove?: (value: T) => void;
}) {
  const [query, setQuery] = useState("");
  const listRef = useRef<HTMLDivElement>(null);

  const results = useMemo(() => {
    if (!query.trim()) return options;
    return options
      .map((o, i) => ({
        o,
        i,
        s: weighted(query.trim(), o.title, o.category, `${o.description ?? ""} ${o.search ?? ""}`),
      }))
      .filter((r) => r.s !== null)
      .sort((a, b) => b.s! - a.s! || a.i - b.i)
      .map((r) => r.o);
  }, [options, query]);

  // Group by category, keeping the result order within each group when searching.
  const grouped = useMemo(() => {
    const groups = new Map<string, SelectOption<T>[]>();
    const ordered = query.trim()
      ? results
      : [...results].sort((a, b) => categoryRank(a.category ?? "") - categoryRank(b.category ?? ""));
    for (const o of ordered) {
      const key = o.category ?? "";
      groups.set(key, [...(groups.get(key) ?? []), o]);
    }
    return [...groups.entries()];
  }, [results, query]);
  const flat = useMemo(() => grouped.flatMap(([, items]) => items), [grouped]);

  const initial = Math.max(
    0,
    flat.findIndex((o) => o.current),
  );
  const [index, setIndex] = useState(initial);
  const highlighted = flat[Math.min(index, flat.length - 1)];

  const search = (value: string) => {
    setQuery(value);
    setIndex(value ? 0 : initial);
  };

  const preview = useEffectEvent((value: T) => onMove?.(value));
  useEffect(() => {
    if (highlighted) preview(highlighted.value);
  }, [highlighted]);

  useEffect(() => {
    listRef.current?.querySelector('[data-highlighted="true"]')?.scrollIntoView({ block: "nearest" });
  }, [index, query]);

  const move = (delta: number) =>
    setIndex((i) => (flat.length ? (Math.min(i, flat.length - 1) + delta + flat.length) % flat.length : 0));

  const onKeyDown = (e: React.KeyboardEvent) => {
    const k = e.key;
    if (k === "ArrowDown" || (e.ctrlKey && (k === "j" || k === "n"))) move(1);
    else if (k === "ArrowUp" || (e.ctrlKey && (k === "k" || k === "p"))) move(-1);
    else if (k === "PageDown") move(8);
    else if (k === "PageUp") move(-8);
    else if (k === "Enter") {
      if (highlighted) onDone(highlighted.value);
    } else if (k === "Escape") onDone(null);
    else return;
    e.preventDefault();
    e.stopPropagation();
  };

  return (
    <Modal onClose={() => onDone(null)} top width={620}>
      <div onKeyDown={onKeyDown}>
        <DialogHeader title={title} onClose={() => onDone(null)} />
        <input
          autoFocus
          className="field select-search"
          placeholder={placeholder}
          value={query}
          onChange={(e) => search(e.target.value)}
        />
        <div className="select-list" ref={listRef}>
          {grouped.map(([category, items]) => (
            <div key={category} className="select-group">
              {category && <div className="select-category">{category}</div>}
              {items.map((o) => {
                const active = o === highlighted;
                return (
                  <button
                    type="button"
                    key={String(o.value) + o.title}
                    className="select-option"
                    role="option"
                    aria-selected={active}
                    data-highlighted={active}
                    onMouseMove={() => !active && setIndex(flat.indexOf(o))}
                    onClick={() => onDone(o.value)}
                  >
                    <span className="select-title">
                      {o.current && <span className="select-current">● </span>}
                      {o.title}
                    </span>
                    {o.description && <span className="select-description">{o.description}</span>}
                    {o.footer && <span className="select-footer">{o.footer}</span>}
                  </button>
                );
              })}
            </div>
          ))}
          {!flat.length && <div className="empty">No matches.</div>}
        </div>
        <div className="dialog-hints">
          <Keycap>↑↓</Keycap> move <Keycap>enter</Keycap> select <Keycap>pgup/pgdn</Keycap> page
        </div>
      </div>
    </Modal>
  );
}
