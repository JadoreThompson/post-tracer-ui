"use client";

import { useParams, useRouter } from "next/navigation";
import { useQueryClient } from "@tanstack/react-query";
import { Badge, Chips, Count, Delta, Pill, PlatformPill, StatusPill } from "@/components/chips";
import { useActions } from "@/components/actions";
import { useShell, useView } from "@/components/shell";
import { Empty, LoadState, SectionTitle, StatCard, Table, type Column } from "@/components/ui";
import { ViewsChart } from "@/components/views-chart";
import { ICONS } from "@/lib/commands";
import { useCampaign, usePost } from "@/lib/data";
import { ago, compact, signed, stamp } from "@/lib/format";
import { METRIC_FIELDS, PLATFORM_LABEL, type Snapshot, type Window } from "@/lib/models";
import { useSettings } from "@/lib/settings";

function WindowCard({ window: w, hours }: { window: Window; hours: number }) {
  const sampled = w.metrics !== null;
  const err = w.errorHours !== null ? Math.abs(w.errorHours) : null;
  return (
    <div className="card">
      <Chips>
        <Badge tone="primary">{hours}h window</Badge>
        {sampled ? (
          <Pill tone="success" icon={ICONS.check}>
            sampled
          </Pill>
        ) : (
          <Pill tone="warning" icon={ICONS.ring}>
            pending
          </Pill>
        )}
        {sampled && err !== null && (
          <Pill tone={err <= 1 ? "success" : err <= 3 ? "warning" : "error"}>±{Number(err.toFixed(2))}h</Pill>
        )}
      </Chips>
      <div className="window-grid">
        <span className="muted">target</span>
        <span>{stamp(w.targetAt)}</span>
        <span />
        <span className="muted">sampled</span>
        <span>{stamp(w.sampledAt)}</span>
        <span />
        <span className="spacer" />
        {METRIC_FIELDS.map((f) => (
          <span key={f} style={{ display: "contents" }}>
            <span className="muted">{f}</span>
            <span className="num">{compact(sampled ? w.metrics![f] : null)}</span>
            <span>
              <Delta value={sampled && w.delta ? w.delta[f] : null} />
            </span>
          </span>
        ))}
      </div>
    </div>
  );
}

export default function PostDetailPage() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const queryClient = useQueryClient();
  const { notify } = useShell();
  const { settings } = useSettings();
  const actions = useActions();
  const post = usePost(id);
  const p = post.data;
  const campaign = useCampaign(p?.campaignId);
  const c = p ? campaign.data : undefined;

  const openUrl = () => p && window.open(p.url, "_blank", "noopener");
  const copyUrl = async () => {
    if (!p) return;
    await navigator.clipboard.writeText(p.url);
    notify("URL copied to clipboard");
  };
  const goCampaign = () => p && router.push(`/campaigns/${p.campaignId}`);

  useView({
    crumbs: [
      { label: "Posts", href: "/posts" },
      p && c ? { label: c.name, href: `/campaigns/${c.id}` } : "…",
      p ? `${PLATFORM_LABEL[p.platform]} post` : "…",
    ],
    hints: [
      ["o", "open"],
      ["y", "copy url"],
      ["c", "campaign"],
      ["d", "delete"],
      ["esc", "back"],
    ],
    commands: [
      { id: "post.open_url", title: "Open post in browser", category: "Post", run: openUrl, key: "o" },
      { id: "post.copy_url", title: "Copy post URL", category: "Post", run: copyUrl, key: "y" },
      { id: "post.campaign", title: "Go to campaign", category: "Post", run: goCampaign, key: "c" },
      { id: "post.delete", title: "Delete post", category: "Post", run: () => actions.deletePost(id), key: "d" },
    ],
    keys: { o: openUrl, y: copyUrl, c: goCampaign, d: () => actions.deletePost(id) },
  });

  if (post.data === null)
    return (
      <div className="page">
        <Empty>Post no longer exists.</Empty>
      </div>
    );
  if (!p || post.error) {
    return (
      <div className="page">
        <LoadState error={post.error} retry={() => queryClient.invalidateQueries()} />
      </div>
    );
  }

  const timeline = p.timeline;
  const prev = timeline.length > 1 ? timeline[timeline.length - 2].metrics : null;
  const rows = [...timeline].reverse();
  const columns: Column<Snapshot>[] = [
    { header: "Captured", className: "muted", render: (s) => stamp(s.capturedAt) },
    { header: "Views", numeric: true, render: (s) => compact(s.metrics.views) },
    {
      header: "Δ views",
      numeric: true,
      render: (s) => {
        const i = rows.indexOf(s);
        const d = i + 1 < rows.length ? s.metrics.views - rows[i + 1].metrics.views : null;
        return <span style={{ color: d ? "var(--pt-success)" : "var(--pt-muted)" }}>{signed(d)}</span>;
      },
    },
    ...METRIC_FIELDS.slice(1).map((f) => ({
      header: f[0].toUpperCase() + f.slice(1),
      numeric: true,
      render: (s: Snapshot) => compact(s.metrics[f]),
    })),
  ];

  return (
    <div className="page">
      <div className="meta-line">
        <Chips>
          <PlatformPill platform={p.platform} />
          <StatusPill status={p.status} />
          <Pill tone="primary" icon={ICONS.diamond}>
            {c?.name ?? "—"}
          </Pill>
          <span className="muted">
            uploaded {ago(p.uploadedAt)} · {stamp(p.uploadedAt)}
          </span>
        </Chips>
      </div>
      <div className="url-line">
        <a href={p.url} target="_blank" rel="noopener noreferrer">
          {p.url}
        </a>
      </div>
      <div className="cards">
        {METRIC_FIELDS.map((f) => {
          const latest = p.latest;
          const change = latest && prev ? latest[f] - prev[f] : null;
          return (
            <StatCard
              key={f}
              label={f}
              value={compact(latest?.[f])}
              rows={[["last poll", change !== null ? <Delta value={change} /> : "—"]]}
            />
          );
        })}
      </div>
      <div className="windows">
        <WindowCard window={p.window24h} hours={24} />
        <WindowCard window={p.window48h} hours={48} />
      </div>
      <SectionTitle extra={<Count n={timeline.length} />}>Views over time</SectionTitle>
      {timeline.length ? (
        <ViewsChart post={p} showLegend={settings.showChartLegend} />
      ) : (
        <Empty>No snapshots captured yet.</Empty>
      )}
      <SectionTitle>Snapshots</SectionTitle>
      <div className="table-wrap">
        <Table
          label="Snapshots"
          columns={columns}
          rows={rows}
          rowKey={(s) => s.capturedAt.toISOString()}
          autoFocus={false}
        />
      </div>
    </div>
  );
}
