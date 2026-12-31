"use client";

/** Pick a token on the left, type a colour on the right; the UI updates live. */
import { useSearchParams } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { Badge, Chips, Delta, Keycap, Pill, PlatformPill, StatusPill } from "@/components/chips";
import { useAppearance } from "@/components/actions";
import { useShell, useView } from "@/components/shell";
import { SectionTitle } from "@/components/ui";
import { ICONS, type Command } from "@/lib/commands";
import { PLATFORMS, POST_STATUSES } from "@/lib/models";
import { TOKENS, TOKEN_NAMES, derivedFrom, exportPalette, isColor } from "@/lib/palette";
import { useSettings } from "@/lib/settings";

/** A colour as #rrggbb for <input type="color">, via the browser's colour parser. */
function toHex(color: string): string {
  if (/^#[0-9a-f]{6}$/i.test(color)) return color;
  if (typeof document === "undefined") return "#000000";
  const ctx = document.createElement("canvas").getContext("2d");
  if (!ctx) return "#000000";
  ctx.fillStyle = color;
  return /^#[0-9a-f]{6}$/i.test(ctx.fillStyle) ? ctx.fillStyle : "#000000";
}

export default function PaletteEditorPage() {
  const params = useSearchParams();
  const { settings, update, palette, colors } = useSettings();
  const { notify } = useShell();
  const appearance = useAppearance();
  const initial = params.get("token");
  const [token, setTokenState] = useState(initial && initial in TOKENS ? initial : "primary");
  // Text being typed for the current token; null shows the token's colour.
  const [typed, setTyped] = useState<string | null>(null);
  const draft = typed ?? colors[token];
  const setDraft = setTyped;
  const setToken = (t: string) => {
    setTokenState(t);
    setTyped(null);
  };

  // Jumping here from "Edit chart colours" while already open.
  const [lastInitial, setLastInitial] = useState(initial);
  if (initial !== lastInitial) {
    setLastInitial(initial);
    if (initial && initial in TOKENS) {
      setTokenState(initial);
      setTyped(null);
    }
  }
  const listRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  const overrides = settings.overrides[palette.name] ?? {};

  useEffect(() => {
    listRef.current?.focus({ preventScroll: true });
  }, []);
  useEffect(() => {
    listRef.current?.querySelector('[aria-selected="true"]')?.scrollIntoView({ block: "nearest" });
  }, [token]);

  const setColor = (t: string, value: string | null) => {
    const next = { ...overrides };
    if (value === null) delete next[t];
    else next[t] = value;
    const all = { ...settings.overrides };
    if (Object.keys(next).length) all[palette.name] = next;
    else delete all[palette.name];
    update({ overrides: all });
  };

  const apply = () => {
    const value = draft.trim();
    if (!isColor(value)) return notify(`'${value}' isn't a colour`, { severity: "error" });
    setColor(token, value);
    setTyped(null);
    listRef.current?.focus();
  };

  const resetToken = () => {
    setColor(token, null);
    setTyped(null);
  };
  const resetAll = () => {
    const all = { ...settings.overrides };
    delete all[palette.name];
    update({ overrides: all });
    setTyped(null);
    notify(`Reset ${palette.name} to its defaults`);
  };
  const doExport = () => {
    const { filename, json } = exportPalette(palette, overrides);
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([json], { type: "application/json" }));
    a.download = filename;
    a.click();
    URL.revokeObjectURL(a.href);
    notify(`Exported ${filename}`, { title: "Palette" });
  };
  const edit = () => {
    inputRef.current?.focus();
    inputRef.current?.select();
  };

  const commands: Command[] = [
    { id: "palette.edit", title: "Edit colour", category: "Palette", run: edit, key: "enter" },
    { id: "palette.reset", title: "Reset colour", category: "Palette", run: resetToken, key: "r" },
    { id: "palette.reset_all", title: "Reset all colours", category: "Palette", run: resetAll, key: "R" },
    { id: "palette.export", title: "Export palette file", category: "Palette", run: doExport, key: "x" },
    { id: "palette.switch", title: "Switch palette…", category: "Palette", run: appearance.pickPalette },
  ];

  useView({
    crumbs: [{ label: "Settings", href: "/settings" }, "Palette", palette.name],
    hints: [
      ["enter", "edit"],
      ["r", "reset"],
      ["R", "reset all"],
      ["x", "export"],
      ["esc", "back"],
    ],
    commands,
    keys: { r: resetToken, R: resetAll, x: doExport },
  });

  const move = (delta: number) => {
    const i = TOKEN_NAMES.indexOf(token);
    setToken(TOKEN_NAMES[Math.max(0, Math.min(TOKEN_NAMES.length - 1, i + delta))]);
  };
  const onListKey = (e: React.KeyboardEvent) => {
    if (e.key === "ArrowDown" || e.key === "j") move(1);
    else if (e.key === "ArrowUp" || e.key === "k") move(-1);
    else if (e.key === "Enter") edit();
    else return;
    e.preventDefault();
  };

  const [group, help] = TOKENS[token];
  const follows = derivedFrom(token, palette, overrides);
  const valid = isColor(draft.trim());

  return (
    <div className="page">
      <SectionTitle
        extra={
          <Pill tone="primary" icon={ICONS.half}>
            {palette.name}
          </Pill>
        }
      >
        Palette
      </SectionTitle>
      <div className="muted">source: {palette.source}</div>
      <div className="editor">
        <div
          className="option-list"
          tabIndex={0}
          ref={listRef}
          onKeyDown={onListKey}
          role="listbox"
          aria-label="Colour tokens"
        >
          {TOKEN_NAMES.map((t, i) => {
            const [g] = TOKENS[t];
            const header = i === 0 || TOKENS[TOKEN_NAMES[i - 1]][0] !== g;
            const source = derivedFrom(t, palette, overrides);
            return (
              <div key={t}>
                {header && <div className="option-group">{g}</div>}
                <button
                  type="button"
                  tabIndex={-1}
                  className="option token-row"
                  role="option"
                  aria-selected={t === token}
                  onClick={() => setToken(t)}
                  onDoubleClick={edit}
                >
                  <span className="swatch-dot" style={{ background: colors[t] }} />
                  <span>
                    {t}
                    {t in overrides ? (
                      <strong style={{ color: "var(--pt-warning)" }}> •</strong>
                    ) : source ? (
                      <span className="muted"> → {source}</span>
                    ) : null}
                  </span>
                  <span className="muted">{colors[t]}</span>
                </button>
              </div>
            );
          })}
        </div>
        <div>
          <Chips>
            <strong>{token}</strong>
            {token in overrides ? (
              <Badge tone="warning">modified</Badge>
            ) : follows ? (
              <Pill tone="muted">follows {follows}</Pill>
            ) : null}
          </Chips>
          <div className="muted">
            {group} · {help}
          </div>
          <form
            className="color-row"
            onSubmit={(e) => {
              e.preventDefault();
              apply();
            }}
          >
            <input
              ref={inputRef}
              className="field"
              placeholder="#rrggbb or a colour name"
              value={draft}
              aria-invalid={!!draft && !valid}
              onChange={(e) => setDraft(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Escape") {
                  e.preventDefault();
                  setTyped(null);
                  listRef.current?.focus();
                }
              }}
            />
            <input
              type="color"
              aria-label="Pick colour"
              value={valid ? toHex(draft.trim()) : "#000000"}
              onChange={(e) => {
                setDraft(e.target.value);
                setColor(token, e.target.value);
              }}
            />
          </form>
          <div className="swatch" style={{ background: valid ? draft.trim() : colors[token] }} />
          <SectionTitle>Preview</SectionTitle>
          <div className="preview-box preview-lines">
            <Chips>
              {POST_STATUSES.map((s) => (
                <StatusPill key={s} status={s} />
              ))}
            </Chips>
            <Chips>
              {PLATFORMS.map((p) => (
                <PlatformPill key={p} platform={p} />
              ))}
            </Chips>
            <Chips>
              <Badge tone="primary">24h</Badge>
              <Badge tone="info">info</Badge>
              <Delta value={1520} format={String} />
              <Delta value={-12} format={String} />
              <Keycap>ctrl+p</Keycap>
            </Chips>
            <div>
              Body text <span className="muted">muted hint </span>
              <strong style={{ color: "var(--pt-accent)" }}>accent heading</strong>
            </div>
          </div>
          <div className="dialog-hints">
            <span>
              <span className="hint-key">enter</span> apply
            </span>
            <span>
              <span className="hint-key">esc</span> cancel edit
            </span>
          </div>
        </div>
      </div>
    </div>
  );
}
