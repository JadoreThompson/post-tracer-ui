"use client";

import { Keycap } from "@/components/chips";
import { useView } from "@/components/shell";
import { SectionTitle } from "@/components/ui";

const GLOBAL_KEYS: [string, string][] = [
  ["ctrl+p / ctrl+k", "Command palette"],
  ["pgup / pgdn", "Scroll the current view / page lists"],
  ["1 2 3 4", "Campaigns, Posts, Settings, Admin"],
  ["ctrl+r", "Reload the current view from the API"],
  ["esc", "Back / close dialog"],
  ["?", "This screen"],
  ["tab / shift+tab", "Move focus"],
  ["↑ ↓  j k", "Move the row cursor in tables and lists"],
  ["enter", "Open the selected row"],
];

const PALETTE_KEYS: [string, string][] = [
  ["type", "Fuzzy filter; title matches rank highest"],
  ["↑ ↓  ctrl+k ctrl+j", "Move selection (skips category headers)"],
  ["pgup / pgdn", "Page through results"],
  ["enter", "Run command"],
  ["esc", "Close"],
];

function Keys({ rows }: { rows: [string, string][] }) {
  return (
    <div className="keys">
      {rows.map(([key, label]) => (
        <span key={key} style={{ display: "contents" }}>
          <Keycap>{key}</Keycap>
          <span>{label}</span>
        </span>
      ))}
    </div>
  );
}

export default function HelpPage() {
  useView({ crumbs: ["Keybindings"], hints: [["esc", "back"]] });
  return (
    <div className="page">
      <SectionTitle>Global</SectionTitle>
      <Keys rows={GLOBAL_KEYS} />
      <SectionTitle>Command palette</SectionTitle>
      <Keys rows={PALETTE_KEYS} />
      <SectionTitle>In this view</SectionTitle>
      <p className="muted">Each view shows its own keys in the status bar, and lists them in the palette.</p>
    </div>
  );
}
