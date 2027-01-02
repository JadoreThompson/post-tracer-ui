/**
 * Badges and pills, like their HTML counterparts:
 *  - a badge is a compact rectangular label (`24H`, counts, `MOCK DATA`)
 *  - a pill is a rounded label (`● Active`, `TikTok`, filter chips)
 *
 * Both take a palette tone and follow the Settings variant (soft / solid) and
 * pill end caps (none / round). Icons always sit before the label.
 */
import type { CSSProperties, ReactNode } from "react";
import { ICONS } from "@/lib/commands";
import { compact } from "@/lib/format";
import { PLATFORM_LABEL, STATUS_LABEL, STATUS_TONE, type Platform, type PostStatus } from "@/lib/models";

const tone = (t: string) =>
  ({ "--tone": `var(--pt-${t})`, "--tone-contrast": `var(--pt-${t}-contrast)` }) as CSSProperties;

export function Badge({ children, tone: t = "info", title }: { children: ReactNode; tone?: string; title?: string }) {
  return (
    <span className="chip badge" style={tone(t)} title={title}>
      {children}
    </span>
  );
}

export function Pill({ children, tone: t = "info", icon }: { children: ReactNode; tone?: string; icon?: string }) {
  return (
    <span className="chip pill" style={tone(t)}>
      {icon && <span className="chip-icon">{icon}</span>}
      {children}
    </span>
  );
}

export function Keycap({ children }: { children: ReactNode }) {
  return <kbd className="chip keycap">{children}</kbd>;
}

export function StatusPill({ status }: { status: PostStatus }) {
  return (
    <Pill tone={STATUS_TONE[status]} icon={ICONS.dot}>
      {STATUS_LABEL[status]}
    </Pill>
  );
}

export function AnalyticsPill({ enabled }: { enabled: boolean }) {
  return enabled ? (
    <Pill tone="success" icon={ICONS.dot}>
      Polling
    </Pill>
  ) : (
    <Pill tone="muted" icon={ICONS.ring}>
      Paused
    </Pill>
  );
}

export function PlatformPill({ platform }: { platform: Platform }) {
  return <Pill tone={platform}>{PLATFORM_LABEL[platform]}</Pill>;
}

export function Delta({
  value,
  format = compact,
}: {
  value: number | null | undefined;
  format?: (n: number) => string;
}) {
  if (value === null || value === undefined) return <Badge tone="muted">—</Badge>;
  const t = value > 0 ? "success" : value < 0 ? "error" : "muted";
  const icon = value > 0 ? ICONS.up : value < 0 ? ICONS.down : ICONS.flat;
  return (
    <Pill tone={t} icon={icon}>
      {format(Math.abs(value))}
    </Pill>
  );
}

export function Count({ n, tone: t = "muted" }: { n: number; tone?: string }) {
  return <Badge tone={t}>{n}</Badge>;
}

export function Chips({ children }: { children: ReactNode }) {
  return <span className="chips">{children}</span>;
}
