"use client";

import { useRef, useState, type ReactNode } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { Badge, Chips, Delta, Keycap, Pill, PlatformPill, StatusPill } from "@/components/chips";
import { useAppearance } from "@/components/actions";
import { useShell, useView } from "@/components/shell";
import { SectionTitle } from "@/components/ui";
import { listCampaigns } from "@/lib/api/generated/campaigns/campaigns";
import { ApiError } from "@/lib/api/fetcher";
import { DEFAULT_BASE_URL, normalizeBaseUrl, validateBaseUrl } from "@/lib/base-url";
import { ICONS } from "@/lib/commands";
import { resetConnection, setConnection, useConnection } from "@/lib/connection";
import { PLATFORMS, POST_STATUSES } from "@/lib/models";
import { parsePaletteFile } from "@/lib/palette";
import { useSettings } from "@/lib/settings";

type RowKey =
  "palette" | "editPalette" | "showScrollbars" | "pillCaps" | "badgeVariant" | "showChartLegend" | "importPalette";

const ROWS: [RowKey, string, string][] = [
  ["palette", "Colour palette", "Base palette for the whole UI"],
  ["editPalette", "Edit palette colours", "Adjust any colour token live"],
  ["importPalette", "Import palette", "Load a {name, dark, colors} JSON file"],
  ["showScrollbars", "Show scrollbars", "Scrolling always works with the wheel and pgup/pgdn"],
  ["pillCaps", "Pill end caps", "none is square-ish, round is fully rounded"],
  ["badgeVariant", "Badge style", "soft tinted or solid filled badges and pills"],
  ["showChartLegend", "Chart legend", "Legend on post charts; colours live in the palette"],
];

export default function SettingsPage() {
  const { settings, update, palette } = useSettings();
  const appearance = useAppearance();
  const queryClient = useQueryClient();
  const { notify } = useShell();
  const connection = useConnection();
  // What's typed in the base URL field; null shows the saved value.
  const [typed, setUrl] = useState<string | null>(null);
  const url = typed ?? settings.apiBaseUrl;
  const [cursor, setCursor] = useState(0);
  const listRef = useRef<HTMLDivElement>(null);
  const fileRef = useRef<HTMLInputElement>(null);
  const invalid = !!url.trim() && !!validateBaseUrl(url.trim());

  const baseUrl = normalizeBaseUrl(settings.apiBaseUrl || DEFAULT_BASE_URL);

  async function saveUrl() {
    const value = url.trim();
    const error = value ? validateBaseUrl(value) : null;
    if (error) return notify(error, { title: "Base URL", severity: "error" });
    const normalized = value ? normalizeBaseUrl(value) : "";
    setUrl(null);
    update({ apiBaseUrl: normalized });
    resetConnection();
    listRef.current?.focus();
    const target = normalizeBaseUrl(normalized || DEFAULT_BASE_URL);
    try {
      await listCampaigns({ size: 1 });
      setConnection({ ok: true, message: "" });
      notify(`Connected to ${target}`, { title: "Base URL saved" });
    } catch (e) {
      const unavailable = e instanceof ApiError && e.unavailable;
      setConnection({ ok: !unavailable, message: e instanceof Error ? e.message : String(e) });
      notify(e instanceof Error ? e.message : String(e), { title: "Base URL saved", severity: "warning" });
    }
    queryClient.invalidateQueries();
  }

  async function importPalette(file: File) {
    const spec = parsePaletteFile(await file.text(), file.name.replace(/\.json$/i, ""));
    if (!spec) return notify("That file isn't a palette.", { title: "Palette", severity: "error" });
    update({
      customPalettes: [...settings.customPalettes.filter((p) => p.name !== spec.name), spec],
      palette: spec.name,
    });
    notify(`Imported ${spec.name}`, { title: "Palette" });
  }

  const activate = (key: RowKey) => {
    switch (key) {
      case "palette":
        return appearance.pickPalette();
      case "editPalette":
        return appearance.editPalette();
      case "importPalette":
        return fileRef.current?.click();
      case "showScrollbars":
        return appearance.toggleScrollbars();
      case "showChartLegend":
        return appearance.toggleLegend();
      case "pillCaps":
        return appearance.cyclePillCaps();
      case "badgeVariant":
        return appearance.cycleBadgeVariant();
    }
  };

  useView({
    crumbs: ["Settings"],
    hints: [
      ["enter", "change / save"],
      ["tab", "next field"],
      ["↑↓", "move"],
    ],
  });

  const value = (key: RowKey): ReactNode => {
    if (key === "palette")
      return (
        <Pill tone="primary" icon={ICONS.half}>
          {settings.palette}
        </Pill>
      );
    if (key === "editPalette") {
      const n = Object.keys(settings.overrides[palette.name] ?? {}).length;
      return n ? (
        <Pill tone="info">
          {n} override{n === 1 ? "" : "s"}
        </Pill>
      ) : (
        <Pill tone="muted">none</Pill>
      );
    }
    if (key === "importPalette") {
      const n = settings.customPalettes.length;
      return <Pill tone={n ? "info" : "muted"}>{n} custom</Pill>;
    }
    if (key === "showScrollbars" || key === "showChartLegend") {
      return settings[key] ? (
        <Pill tone="success" icon={ICONS.dot}>
          On
        </Pill>
      ) : (
        <Pill tone="muted" icon={ICONS.ring}>
          Off
        </Pill>
      );
    }
    return <Pill tone="info">{settings[key]}</Pill>;
  };

  const onListKey = (e: React.KeyboardEvent) => {
    if (e.key === "ArrowDown" || e.key === "j") setCursor((c) => Math.min(ROWS.length - 1, c + 1));
    else if (e.key === "ArrowUp" || e.key === "k") setCursor((c) => Math.max(0, c - 1));
    else if (e.key === "Enter" || e.key === " ") activate(ROWS[cursor][0]);
    else return;
    e.preventDefault();
  };

  const { ok, message } = connection;

  return (
    <div className="page">
      <SectionTitle>API</SectionTitle>
      <label className="field-label" htmlFor="base-url">
        <strong style={{ color: "var(--pt-foreground)" }}>Base URL</strong>
        <span className="muted"> where the Post Tracer API is running</span>
      </label>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          saveUrl();
        }}
      >
        <input
          id="base-url"
          className="field search"
          style={{ marginTop: "0.5rem" }}
          placeholder={DEFAULT_BASE_URL}
          value={url}
          aria-invalid={invalid}
          onChange={(e) => setUrl(e.target.value)}
        />
      </form>
      <div className="state">
        <Chips>
          {ok ? (
            <Pill tone="success" icon={ICONS.dot}>
              connected
            </Pill>
          ) : ok === false ? (
            <Pill tone="error" icon={ICONS.dot}>
              unreachable
            </Pill>
          ) : (
            <Pill tone="muted" icon={ICONS.ring}>
              not checked
            </Pill>
          )}
          <span className="muted">using {baseUrl}</span>
        </Chips>
        {ok === false && message && <div className="muted">{message}</div>}
        <div className="muted">
          <span className="hint-key">enter</span> save and reconnect · leave empty for the default
        </div>
      </div>

      <SectionTitle>Appearance</SectionTitle>
      <div
        className="option-list"
        tabIndex={0}
        ref={listRef}
        onKeyDown={onListKey}
        role="listbox"
        aria-label="Appearance settings"
      >
        {ROWS.map(([key, label, help], i) => (
          <button
            type="button"
            tabIndex={-1}
            key={key}
            className="option"
            role="option"
            aria-selected={i === cursor}
            onMouseMove={() => setCursor(i)}
            onClick={() => activate(key)}
          >
            <span className="option-label">{label}</span>
            <span className="option-help">{help}</span>
            <span>{value(key)}</span>
          </button>
        ))}
      </div>
      <input
        ref={fileRef}
        type="file"
        accept="application/json,.json"
        hidden
        onChange={(e) => {
          const file = e.target.files?.[0];
          if (file) importPalette(file);
          e.target.value = "";
        }}
      />

      <SectionTitle>Preview</SectionTitle>
      <div className="preview-lines">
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
          <Badge tone="info">new</Badge>
          <Badge tone="muted">3</Badge>
          <Delta value={1200} format={String} />
          <Delta value={-40} format={String} />
          <Keycap>ctrl+p</Keycap>
        </Chips>
      </div>

      <div className="paths">
        <span className="muted">Settings</span>
        <span>this browser&apos;s localStorage</span>
        <span className="muted">Custom palettes</span>
        <span>{settings.customPalettes.map((p) => p.name).join(", ") || "none — import a JSON file above"}</span>
      </div>
    </div>
  );
}
