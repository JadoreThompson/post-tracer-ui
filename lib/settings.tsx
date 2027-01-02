"use client";

/**
 * User settings, kept in localStorage and read through `useSyncExternalStore`
 * (the server renders with the defaults). The API base URL is also mirrored to a
 * cookie so the `/api/v1` proxy route knows where to forward requests, and the
 * applied theme is cached for the pre-paint script in `app/layout.tsx`.
 */
import { createContext, useContext, useEffect, useMemo, useState, useSyncExternalStore, type ReactNode } from "react";
import { BASE_URL_COOKIE } from "@/lib/base-url";
import { BUILTINS, DEFAULT_PALETTE, cssVariables, resolveColors, type PaletteSpec } from "@/lib/palette";

export const PILL_CAPS = ["none", "round"] as const;
export const BADGE_VARIANTS = ["soft", "solid"] as const;

export interface Settings {
  palette: string;
  /** Empty means "use the default" (shown as the input's placeholder). */
  apiBaseUrl: string;
  showScrollbars: boolean;
  pillCaps: (typeof PILL_CAPS)[number];
  badgeVariant: (typeof BADGE_VARIANTS)[number];
  showChartLegend: boolean;
  /** palette name -> token -> colour */
  overrides: Record<string, Record<string, string>>;
  customPalettes: PaletteSpec[];
}

export const DEFAULT_SETTINGS: Settings = {
  palette: DEFAULT_PALETTE,
  apiBaseUrl: "",
  showScrollbars: false,
  pillCaps: "none",
  badgeVariant: "soft",
  showChartLegend: true,
  overrides: {},
  customPalettes: [],
};

const STORAGE_KEY = "post-tracer-ui:settings";
/** Read by the inline theme script before the first paint. */
export const THEME_KEY = "post-tracer-ui:theme";

function parse(raw: string | null): Settings {
  try {
    const s = { ...DEFAULT_SETTINGS, ...JSON.parse(raw || "{}") } as Settings;
    if (!PILL_CAPS.includes(s.pillCaps)) s.pillCaps = "none";
    if (!BADGE_VARIANTS.includes(s.badgeVariant)) s.badgeVariant = "soft";
    return s;
  } catch {
    return DEFAULT_SETTINGS;
  }
}

// -- store -----------------------------------------------------------------------
const listeners = new Set<() => void>();
let cache: { raw: string | null; value: Settings } | null = null;

function getSnapshot(): Settings {
  const raw = localStorage.getItem(STORAGE_KEY);
  if (!cache || cache.raw !== raw) cache = { raw, value: parse(raw) };
  return cache.value;
}

function subscribe(listener: () => void) {
  listeners.add(listener);
  // Keep tabs in sync.
  const onStorage = (e: StorageEvent) => e.key === STORAGE_KEY && listener();
  window.addEventListener("storage", onStorage);
  return () => {
    listeners.delete(listener);
    window.removeEventListener("storage", onStorage);
  };
}

function writeCookie(value: string) {
  document.cookie = value
    ? `${BASE_URL_COOKIE}=${encodeURIComponent(value)}; path=/; max-age=31536000; samesite=lax`
    : `${BASE_URL_COOKIE}=; path=/; max-age=0`;
}

function update(changes: Partial<Settings>) {
  const next = { ...getSnapshot(), ...changes };
  localStorage.setItem(STORAGE_KEY, JSON.stringify(next));
  if ("apiBaseUrl" in changes) writeCookie(next.apiBaseUrl);
  listeners.forEach((l) => l());
}

// -- context ---------------------------------------------------------------------
interface SettingsContext {
  settings: Settings;
  update: (changes: Partial<Settings>) => void;
  palettes: PaletteSpec[];
  palette: PaletteSpec;
  colors: Record<string, string>;
  /** Preview a palette without saving it (null restores the saved one). */
  preview: (name: string | null) => void;
}

const Ctx = createContext<SettingsContext | null>(null);

export function SettingsProvider({ children }: { children: ReactNode }) {
  const settings = useSyncExternalStore(subscribe, getSnapshot, () => DEFAULT_SETTINGS);
  const [previewName, setPreviewName] = useState<string | null>(null);

  // Keep the proxy cookie in step with stored settings (e.g. after clearing cookies).
  // Read storage directly: on the first pass `settings` is still the hydration
  // default, and writing that would drop the cookie while the first requests run.
  useEffect(() => writeCookie(getSnapshot().apiBaseUrl), [settings.apiBaseUrl]);

  const palettes = useMemo(() => {
    const byName = new Map<string, PaletteSpec>();
    for (const p of [...BUILTINS, ...settings.customPalettes]) byName.set(p.name, p);
    return [...byName.values()];
  }, [settings.customPalettes]);

  const activeName = previewName ?? settings.palette;
  const palette = palettes.find((p) => p.name === activeName) ?? BUILTINS[0];
  const colors = useMemo(() => resolveColors(palette, settings.overrides[palette.name]), [palette, settings.overrides]);

  useEffect(() => {
    const root = document.documentElement;
    const vars = cssVariables(colors);
    const data = {
      scrollbars: settings.showScrollbars ? "on" : "off",
      caps: settings.pillCaps,
      variant: settings.badgeVariant,
    };
    const scheme = palette.dark ? "dark" : "light";
    for (const [k, v] of Object.entries(vars)) root.style.setProperty(k, v);
    Object.assign(root.dataset, data);
    root.style.colorScheme = scheme;
    if (previewName === null) localStorage.setItem(THEME_KEY, JSON.stringify({ vars, data, scheme }));
  }, [colors, palette.dark, previewName, settings.showScrollbars, settings.pillCaps, settings.badgeVariant]);

  const value = useMemo(
    () => ({ settings, update, palettes, palette, colors, preview: setPreviewName }),
    [settings, palettes, palette, colors],
  );
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useSettings(): SettingsContext {
  const ctx = useContext(Ctx);
  if (!ctx) throw new Error("useSettings must be used inside <SettingsProvider>");
  return ctx;
}
