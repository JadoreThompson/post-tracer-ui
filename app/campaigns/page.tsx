"use client";

import { useRouter } from "next/navigation";
import { useMemo, useRef, useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { AnalyticsPill, Chips, Count, Pill } from "@/components/chips";
import { useActions } from "@/components/actions";
import { useView } from "@/components/shell";
import { Empty, LoadState, SectionTitle, Table, type Column } from "@/components/ui";
import { ICONS, type Command } from "@/lib/commands";
import { useCampaigns, useDashboard } from "@/lib/data";
import { ago, compact } from "@/lib/format";
import { POST_STATUSES, STATUS_TONE, type Campaign, type Post } from "@/lib/models";

interface Row {
  campaign: Campaign;
  posts: Post[];
}

export default function CampaignsPage() {
  const router = useRouter();
  const queryClient = useQueryClient();
  const actions = useActions();
  const campaigns = useCampaigns();
  const dashboard = useDashboard();
  const [query, setQuery] = useState("");
  const [selected, setSelected] = useState<Row | null>(null);
  const search = useRef<HTMLInputElement>(null);

  const rows = useMemo(() => {
    const byCampaign = new Map<string, Post[]>();
    for (const p of dashboard.data?.posts ?? [])
      byCampaign.set(p.campaignId, [...(byCampaign.get(p.campaignId) ?? []), p]);
    const q = query.toLowerCase();
    return (campaigns.data ?? [])
      .filter((c) => c.name.toLowerCase().includes(q))
      .map((c) => ({ campaign: c, posts: byCampaign.get(c.id) ?? [] }));
  }, [campaigns.data, dashboard.data, query]);

  const open = (row: Row) => router.push(`/campaigns/${row.campaign.id}`);
  const id = selected?.campaign.id;

  const commands: Command[] = [
    { id: "campaign.new", title: "New campaign", category: "Campaign", run: actions.newCampaign, key: "n" },
    ...(id
      ? [
          {
            id: "campaign.open",
            title: "Open campaign",
            category: "Campaign",
            run: () => open(selected!),
            key: "enter",
          },
          {
            id: "campaign.edit",
            title: "Edit campaign",
            category: "Campaign",
            run: () => actions.editCampaign(id),
            key: "e",
          },
          {
            id: "campaign.analytics",
            title: `${selected!.campaign.analyticsEnabled ? "Pause" : "Resume"} analytics polling`,
            category: "Campaign",
            run: () => actions.toggleAnalytics(id),
            key: "t",
          },
          {
            id: "campaign.delete",
            title: "Delete campaign",
            category: "Campaign",
            run: () => actions.deleteCampaign(id),
            key: "d",
          },
        ]
      : []),
    {
      id: "campaign.search",
      title: "Filter campaigns by name",
      category: "Filter",
      run: () => search.current?.focus(),
      key: "/",
    },
  ];

  useView({
    crumbs: ["Campaigns"],
    hints: [
      ["enter", "open"],
      ["n", "new"],
      ["e", "edit"],
      ["t", "analytics"],
      ["d", "delete"],
      ["/", "filter"],
    ],
    commands,
    keys: {
      n: actions.newCampaign,
      e: () => id && actions.editCampaign(id),
      t: () => id && actions.toggleAnalytics(id),
      d: () => id && actions.deleteCampaign(id),
      "/": () => search.current?.focus(),
      enter: () => selected && open(selected),
    },
  });

  const loading = campaigns.isPending || dashboard.isPending;
  const error = campaigns.error ?? dashboard.error;
  if (loading || error) {
    return (
      <div className="page">
        <LoadState error={error} retry={() => queryClient.invalidateQueries()} />
      </div>
    );
  }

  const columns: Column<Row>[] = [
    { header: "Name", render: (r) => <strong>{r.campaign.name}</strong> },
    { header: "Posts", numeric: true, render: (r) => r.posts.length },
    {
      header: "Health",
      render: (r) => {
        const counts = POST_STATUSES.map((s) => [s, r.posts.filter((p) => p.status === s).length] as const).filter(
          ([, n]) => n,
        );
        return counts.length ? (
          <Chips>
            {counts.map(([s, n]) => (
              <Pill key={s} tone={STATUS_TONE[s]} icon={ICONS.dot}>
                {n}
              </Pill>
            ))}
          </Chips>
        ) : (
          <span className="muted">—</span>
        );
      },
    },
    { header: "Analytics", render: (r) => <AnalyticsPill enabled={r.campaign.analyticsEnabled} /> },
    { header: "Views", numeric: true, render: (r) => compact(r.posts.reduce((n, p) => n + (p.latest?.views ?? 0), 0)) },
    {
      header: "24h views",
      numeric: true,
      render: (r) => compact(r.posts.reduce((n, p) => n + (p.window24h.metrics?.views ?? 0), 0)),
    },
    { header: "Created", className: "muted", render: (r) => ago(r.campaign.createdAt) },
  ];

  return (
    <div className="page">
      <SectionTitle extra={<Count n={rows.length} />}>Campaigns</SectionTitle>
      <input
        ref={search}
        className="field search"
        placeholder="/  filter by name"
        value={query}
        onChange={(e) => setQuery(e.target.value)}
        onKeyDown={(e) => {
          if (e.key === "Enter" || e.key === "ArrowDown") {
            e.preventDefault();
            (document.querySelector(".table") as HTMLElement | null)?.focus();
          }
        }}
      />
      {!rows.length && <Empty>No campaigns match. Press n to create one.</Empty>}
      <div className="table-wrap">
        <Table
          label="Campaigns"
          columns={columns}
          rows={rows}
          rowKey={(r) => r.campaign.id}
          onOpen={open}
          onSelect={setSelected}
        />
      </div>
    </div>
  );
}
