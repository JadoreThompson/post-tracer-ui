"use client";

/**
 * The app frame:
 *
 *   ◆ post tracer  Campaigns › Summer Launch                  ● localhost:8888
 *    <view>
 *   enter open  a add  esc back                       ctrl+p commands  ? keys
 *
 * Pages describe themselves with `useView` (crumbs, status-bar hints, palette
 * commands and key bindings). Everything is reachable from the command palette.
 */
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useEffectEvent,
  useLayoutEffect,
  useRef,
  useState,
  Suspense,
  type ReactNode,
  type RefObject,
} from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Pill } from "@/components/chips";
import { ICONS, categoryRank, type Command } from "@/lib/commands";
import { DEFAULT_BASE_URL, hostLabel, normalizeBaseUrl } from "@/lib/base-url";
import { useConnection } from "@/lib/connection";
import { useSettings } from "@/lib/settings";
import { SelectDialog, type SelectOption } from "@/components/select-dialog";
import { useAppearanceCommands } from "@/components/actions";
import { listCampaigns } from "@/lib/api/generated/campaigns/campaigns";

export type Crumb = string | { label: string; href: string };
export type Hint = [key: string, label: string];

export interface ViewSpec {
  crumbs: Crumb[];
  hints?: Hint[];
  commands?: Command[];
  /** Key bindings while no input or dialog has focus, e.g. `{ n: newCampaign }`. */
  keys?: Record<string, () => void>;
}

type Severity = "info" | "warning" | "error";
interface Toast {
  id: number;
  message: string;
  title?: string;
  severity: Severity;
}

interface ShellContext {
  register: (spec: ViewSpec) => void;
  /** Show a dialog; resolves with whatever the dialog passes to `done` (null = dismissed). */
  ask: <T>(render: (done: (value: T | null) => void) => ReactNode) => Promise<T | null>;
  notify: (message: string, options?: { title?: string; severity?: Severity }) => void;
  openCommands: () => void;
  runKey: (key: string) => void;
}

const Ctx = createContext<ShellContext | null>(null);

export function useShell(): ShellContext {
  const ctx = useContext(Ctx);
  if (!ctx) throw new Error("useShell must be used inside <Shell>");
  return ctx;
}

/** Describe the current page to the shell. Call once per render from a page. */
export function useView(spec: ViewSpec) {
  const { register } = useShell();
  // Re-register on every render so commands/keys always close over fresh state.
  useLayoutEffect(() => register(spec));
}

const isTyping = (el: EventTarget | null) =>
  el instanceof HTMLElement && (el.isContentEditable || ["INPUT", "TEXTAREA", "SELECT"].includes(el.tagName));

/** Normalise a KeyboardEvent to the names used in hints: `ctrl+p`, `esc`, `/`, `R`. */
function keyName(e: KeyboardEvent): string {
  const map: Record<string, string> = { Escape: "esc", Enter: "enter", " ": "space", ArrowUp: "up", ArrowDown: "down" };
  const base = map[e.key] ?? e.key;
  return (e.ctrlKey || e.metaKey ? "ctrl+" : "") + (e.altKey ? "alt+" : "") + base;
}

const NAV: [string, string, string][] = [
  ["1", "Campaigns", "/campaigns"],
  ["2", "Posts", "/posts"],
  ["3", "Settings", "/settings"],
  ["4", "Admin", "/admin"],
];

export function Shell({ children }: { children: ReactNode }) {
  const router = useRouter();
  const pathname = usePathname();
  const queryClient = useQueryClient();
  const { settings } = useSettings();
  // Keeps the header's connection pill accurate on every page, even ones that
  // don't load API data (Settings, Keybindings).
  useQuery({
    queryKey: ["health", settings.apiBaseUrl],
    queryFn: ({ signal }) => listCampaigns({ size: 1 }, { signal }),
    refetchInterval: 60_000,
    retry: false,
  });

  const specRef = useRef<ViewSpec>({ crumbs: [] });
  const [chrome, setChrome] = useState<{ crumbs: Crumb[]; hints: Hint[] }>({ crumbs: [], hints: [] });
  const [dialogs, setDialogs] = useState<{ id: number; node: ReactNode }[]>([]);
  const [toasts, setToasts] = useState<Toast[]>([]);
  const ids = useRef(0);
  // App-wide commands (appearance, new campaign, ...) are contributed via this ref.
  const extraCommands = useRef<(() => Command[]) | null>(null);

  const register = useCallback((spec: ViewSpec) => {
    specRef.current = spec;
    const next = { crumbs: spec.crumbs, hints: spec.hints ?? [] };
    setChrome((prev) => (JSON.stringify(prev) === JSON.stringify(next) ? prev : next));
  }, []);

  const ask = useCallback(<T,>(render: (done: (value: T | null) => void) => ReactNode) => {
    return new Promise<T | null>((resolve) => {
      const id = ++ids.current;
      const done = (value: T | null) => {
        setDialogs((d) => d.filter((x) => x.id !== id));
        resolve(value);
      };
      setDialogs((d) => [...d, { id, node: render(done) }]);
    });
  }, []);

  const notify = useCallback((message: string, options: { title?: string; severity?: Severity } = {}) => {
    const id = ++ids.current;
    setToasts((t) => [...t.slice(-3), { id, message, title: options.title, severity: options.severity ?? "info" }]);
    setTimeout(() => setToasts((t) => t.filter((x) => x.id !== id)), options.severity === "error" ? 7000 : 4000);
  }, []);

  const back = () => {
    if (window.history.length > 1) router.back();
  };

  const globalCommands = (): Command[] => [
    { id: "nav.campaigns", title: "Campaigns", category: "Navigate", run: () => router.push("/campaigns"), key: "1" },
    { id: "nav.posts", title: "Posts", category: "Navigate", run: () => router.push("/posts"), key: "2" },
    { id: "nav.back", title: "Back", category: "Navigate", run: back, key: "esc" },
    {
      id: "system.refresh",
      title: "Reload from the API",
      category: "System",
      run: () => queryClient.invalidateQueries(),
      key: "ctrl+r",
    },
    { id: "system.settings", title: "Settings", category: "System", run: () => router.push("/settings"), key: "3" },
    { id: "system.admin", title: "Admin", category: "System", run: () => router.push("/admin"), key: "4" },
    { id: "system.help", title: "Keybindings", category: "System", run: () => router.push("/help"), key: "?" },
  ];

  const openCommands = () => {
    if (dialogs.length) return;
    // Contextual commands win over global ones with the same id.
    const merged = [
      ...(specRef.current.commands ?? []),
      ...(extraCommands.current?.() ?? []),
      ...globalCommands(),
    ].filter((c, i, all) => all.findIndex((x) => x.id === c.id) === i);
    const commands = merged
      .map((c, i) => [c, i] as const)
      .sort(([a, i], [b, j]) => categoryRank(a.category) - categoryRank(b.category) || i - j)
      .map(([c]) => c);
    const options: SelectOption<string>[] = commands.map((c) => ({
      title: c.title,
      value: c.id,
      description: c.description,
      category: c.category,
      footer: c.key,
      search: c.search,
    }));
    ask<string>((done) => (
      <SelectDialog title="Commands" options={options} placeholder="Search commands" onDone={done} />
    )).then((id) => {
      if (id) commands.find((c) => c.id === id)?.run();
    });
  };

  const runKey = (key: string) => {
    const viewKey = specRef.current.keys?.[key];
    if (viewKey) return viewKey();
    if (key === "ctrl+p" || key === "ctrl+k") return openCommands();
    if (key === "ctrl+r") return void queryClient.invalidateQueries();
    if (key === "esc") return back();
    if (key === "?") return router.push("/help");
    const nav = NAV.find(([k]) => k === key);
    if (nav) router.push(nav[2]);
  };

  const onKey = useEffectEvent((e: KeyboardEvent) => {
    if (e.defaultPrevented) return;
    const key = keyName(e);
    if (key === "ctrl+p" || key === "ctrl+k" || key === "ctrl+r") {
      e.preventDefault();
      if (!dialogs.length) runKey(key);
      return;
    }
    if (dialogs.length) return; // dialogs handle their own keys
    if (isTyping(e.target)) {
      if (key === "esc") (e.target as HTMLElement).blur();
      return;
    }
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    const handled = specRef.current.keys?.[key] || ["esc", "?", ...NAV.map(([k]) => k)].includes(key);
    if (handled) {
      e.preventDefault();
      runKey(key);
    }
  });

  useEffect(() => {
    const listener = (e: KeyboardEvent) => onKey(e);
    window.addEventListener("keydown", listener);
    return () => window.removeEventListener("keydown", listener);
  }, []);

  // Stable context value; each function calls the handler from the latest render.
  const latest = useRef({ register, ask, notify, openCommands, runKey });
  useLayoutEffect(() => {
    latest.current = { register, ask, notify, openCommands, runKey };
  });
  const [value] = useState<ShellContext>(() => ({
    register: (spec) => latest.current.register(spec),
    ask: (render) => latest.current.ask(render),
    notify: (message, options) => latest.current.notify(message, options),
    openCommands: () => latest.current.openCommands(),
    runKey: (key) => latest.current.runKey(key),
  }));

  return (
    <Ctx.Provider value={value}>
      <ExtraCommandsSlot targetRef={extraCommands} />
      <div className="app">
        <header className="topbar">
          <Link href="/campaigns" className="brand">
            ◆ post tracer
          </Link>
          <nav className="crumbs" aria-label="Breadcrumb">
            {chrome.crumbs.map((c, i) => {
              const last = i === chrome.crumbs.length - 1;
              const label = typeof c === "string" ? c : c.label;
              return (
                <span key={i}>
                  {i > 0 && <span className="muted"> › </span>}
                  {typeof c !== "string" && !last ? (
                    <Link href={c.href} className="crumb">
                      {label}
                    </Link>
                  ) : (
                    <span className={last ? "crumb-current" : "crumb"}>{label}</span>
                  )}
                </span>
              );
            })}
          </nav>
          <nav className="topnav">
            {NAV.map(([key, label, href]) => (
              <Link key={href} href={href} className={pathname.startsWith(href) ? "active" : ""}>
                <span className="hint-key">{key}</span> {label}
              </Link>
            ))}
          </nav>
          <SourceChip baseUrl={normalizeBaseUrl(settings.apiBaseUrl || DEFAULT_BASE_URL)} />
        </header>
        <main className="body">
          <Suspense fallback={<p className="state muted">Loading…</p>}>{children}</Suspense>
        </main>
        <footer className="statusbar">
          <span className="hints">
            {chrome.hints.map(([key, label]) => (
              <HintButton key={key + label} k={key} label={label} onClick={() => runKey(key)} />
            ))}
          </span>
          <span className="hints">
            <HintButton k="ctrl+p" label="commands" onClick={openCommands} />
            <HintButton k="?" label="keys" onClick={() => runKey("?")} />
          </span>
        </footer>
      </div>
      {dialogs.map((d) => (
        <div key={d.id}>{d.node}</div>
      ))}
      <div className="toasts" role="status">
        {toasts.map((t) => (
          <div key={t.id} className={`toast toast-${t.severity}`}>
            {t.title && <div className="toast-title">{t.title}</div>}
            <div>{t.message}</div>
          </div>
        ))}
      </div>
    </Ctx.Provider>
  );
}

function HintButton({ k, label, onClick }: { k: string; label: string; onClick: () => void }) {
  return (
    <button type="button" className="hint" onClick={onClick}>
      <span className="hint-key">{k}</span> {label}
    </button>
  );
}

function SourceChip({ baseUrl }: { baseUrl: string }) {
  const { ok, message } = useConnection();
  const label = hostLabel(baseUrl);
  return (
    <span className="source" title={message || baseUrl}>
      {ok ? (
        <Pill tone="success" icon={ICONS.dot}>
          {label}
        </Pill>
      ) : ok === false ? (
        <Pill tone="error" icon={ICONS.dot}>
          {label} offline
        </Pill>
      ) : (
        <Pill tone="muted" icon={ICONS.ring}>
          {label}
        </Pill>
      )}
    </span>
  );
}

// Appearance and data commands live in actions.tsx; they're available on every page.
function ExtraCommandsSlot({ targetRef }: { targetRef: RefObject<(() => Command[]) | null> }) {
  const commands = useAppearanceCommands();
  useLayoutEffect(() => {
    targetRef.current = commands;
  });
  return null;
}
