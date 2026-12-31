/**
 * Colour palettes (ported from the TUI's palette.py).
 *
 * A palette is a flat mapping of tokens to colours. Everything is drawn from
 * `--pt-<token>` CSS variables, so a palette can be swapped or edited at
 * runtime and the whole UI follows.
 *
 * Palettes come from: built-ins below, imported JSON files
 * (`{"name", "dark", "colors": {token: "#hex"}}`), then per-token overrides.
 */

export const TOKENS: Record<string, [group: string, description: string]> = {
  primary: ["Interface", "Focus, selection and headings"],
  secondary: ["Interface", "Secondary highlights"],
  accent: ["Interface", "Category headers and links"],
  background: ["Interface", "App background"],
  surface: ["Interface", "Cards and dialogs"],
  panel: ["Interface", "Header, footer and table headers"],
  foreground: ["Interface", "Body text"],
  muted: ["Interface", "Secondary text and hints"],
  border: ["Interface", "Borders and dividers"],
  success: ["Status", "Active posts, positive deltas"],
  warning: ["Status", "Not found, stale samples"],
  error: ["Status", "Errors, destructive actions"],
  info: ["Status", "Neutral badges"],
  tiktok: ["Platforms", "TikTok pill"],
  instagram: ["Platforms", "Instagram pill"],
  youtube: ["Platforms", "YouTube pill"],
  facebook: ["Platforms", "Facebook pill"],
  x: ["Platforms", "X pill"],
  threads: ["Platforms", "Threads pill"],
  "chart-background": ["Chart", "Plot area background"],
  "chart-line": ["Chart", "Views line"],
  "chart-marker": ["Chart", "24h / 48h window markers"],
  "chart-axis": ["Chart", "Axis lines"],
  "chart-axis-focus": ["Chart", "Axis lines while the chart is hovered"],
  "chart-ticks": ["Chart", "Tick labels"],
  "chart-labels": ["Chart", "Axis titles"],
  "legend-text": ["Chart", "Legend text"],
  "legend-border": ["Chart", "Legend border"],
  "legend-background": ["Chart", "Legend background"],
};

export const TOKEN_NAMES = Object.keys(TOKENS);

/** Tokens that follow another token unless a palette or override sets them. */
export const DERIVED: Record<string, string> = {
  "chart-background": "surface",
  "chart-line": "primary",
  "chart-marker": "accent",
  "chart-axis": "border",
  "chart-axis-focus": "primary",
  "chart-ticks": "muted",
  "chart-labels": "muted",
  "legend-text": "foreground",
  "legend-border": "border",
  "legend-background": "surface",
};

const PLATFORMS_DARK = {
  tiktok: "#25f4ee",
  instagram: "#e1306c",
  youtube: "#ff4e45",
  facebook: "#4c8bf5",
  x: "#d0d4dc",
  threads: "#b78cff",
};

export interface PaletteSpec {
  name: string;
  dark: boolean;
  colors: Record<string, string>;
  source: "built-in" | "custom";
}

export const BUILTINS: PaletteSpec[] = [
  {
    name: "midnight",
    dark: true,
    source: "built-in",
    colors: {
      primary: "#7aa2ff",
      secondary: "#9d7cd8",
      accent: "#f5a97f",
      background: "#0e1117",
      surface: "#161b24",
      panel: "#1c2230",
      foreground: "#dfe3ec",
      muted: "#7c8597",
      border: "#2a3242",
      success: "#7fd88f",
      warning: "#f2c46d",
      error: "#f07178",
      info: "#6cc4e8",
      ...PLATFORMS_DARK,
    },
  },
  {
    name: "ember",
    dark: true,
    source: "built-in",
    colors: {
      primary: "#ff9e64",
      secondary: "#e0af68",
      accent: "#f7768e",
      background: "#16110f",
      surface: "#1f1815",
      panel: "#29201c",
      foreground: "#eee2d8",
      muted: "#9a8a7e",
      border: "#3a2e28",
      success: "#a6d189",
      warning: "#e5c890",
      error: "#e78284",
      info: "#8caaee",
      ...PLATFORMS_DARK,
    },
  },
  {
    name: "paper",
    dark: false,
    source: "built-in",
    colors: {
      primary: "#3b5bdb",
      secondary: "#7048e8",
      accent: "#d9480f",
      background: "#fafaf8",
      surface: "#f1f1ee",
      panel: "#e7e7e2",
      foreground: "#1f2328",
      muted: "#6e7681",
      border: "#d0d0c8",
      success: "#2b8a3e",
      warning: "#b8860b",
      error: "#c92a2a",
      info: "#1c7ed6",
      tiktok: "#0aa6a1",
      instagram: "#c2185b",
      youtube: "#d32f2f",
      facebook: "#1877f2",
      x: "#14171a",
      threads: "#7b3fe4",
    },
  },
];

export const DEFAULT_PALETTE = "midnight";

export function isColor(value: string): boolean {
  if (typeof CSS !== "undefined" && CSS.supports) return CSS.supports("color", value.trim());
  return /^#([0-9a-f]{3}|[0-9a-f]{6}|[0-9a-f]{8})$/i.test(value.trim());
}

/** Effective colours: default base, then the palette, overrides, then derived tokens. */
export function resolveColors(spec: PaletteSpec, overrides: Record<string, string> = {}): Record<string, string> {
  const valid = Object.fromEntries(Object.entries(overrides).filter(([k, v]) => k in TOKENS && isColor(v)));
  const merged: Record<string, string> = { ...BUILTINS[0].colors, ...spec.colors, ...valid };
  for (const [token, source] of Object.entries(DERIVED)) {
    if (!(token in spec.colors) && !(token in valid)) merged[token] = merged[source];
  }
  return merged;
}

/** The token this one currently follows, if it isn't set explicitly. */
export function derivedFrom(token: string, spec: PaletteSpec, overrides: Record<string, string> = {}): string | null {
  return token in DERIVED && !(token in spec.colors) && !(token in overrides) ? DERIVED[token] : null;
}

/** Black or white, whichever reads better on `color` (for solid chips). */
function contrastText(color: string): string {
  const hex = color.trim().replace("#", "");
  if (!/^[0-9a-f]{6}$/i.test(hex)) return "#ffffff";
  const [r, g, b] = [0, 2, 4].map((i) => {
    const c = parseInt(hex.slice(i, i + 2), 16) / 255;
    return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b > 0.4 ? "#0b0d12" : "#ffffff";
}

export function cssVariables(colors: Record<string, string>): Record<string, string> {
  const vars: Record<string, string> = {};
  for (const token of TOKEN_NAMES) {
    vars[`--pt-${token}`] = colors[token];
    vars[`--pt-${token}-contrast`] = contrastText(colors[token]);
  }
  return vars;
}

/** Parse an imported palette file; null if it isn't one. */
export function parsePaletteFile(text: string, fallbackName: string): PaletteSpec | null {
  try {
    const spec = JSON.parse(text);
    if (!spec || typeof spec !== "object" || typeof spec.colors !== "object") return null;
    const colors = Object.fromEntries(
      Object.entries(spec.colors as Record<string, unknown>).filter(
        ([k, v]) => k in TOKENS && typeof v === "string" && isColor(v),
      ),
    ) as Record<string, string>;
    return { name: String(spec.name || fallbackName), dark: spec.dark !== false, colors, source: "custom" };
  } catch {
    return null;
  }
}

/** The effective palette as a JSON file; tokens still following another stay linked. */
export function exportPalette(
  spec: PaletteSpec,
  overrides: Record<string, string>,
): { filename: string; json: string } {
  const colors = resolveColors(spec, overrides);
  const linked = Object.fromEntries(Object.entries(colors).filter(([k]) => !derivedFrom(k, spec, overrides)));
  const name = spec.source === "built-in" ? `${spec.name}-custom` : spec.name;
  return { filename: `${name}.json`, json: JSON.stringify({ name, dark: spec.dark, colors: linked }, null, 2) };
}
