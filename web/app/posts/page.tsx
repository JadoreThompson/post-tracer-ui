"use client";

import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { useQueryClient } from "@tanstack/react-query";
import { Chips, Count, Pill } from "@/components/chips";
import { useActions } from "@/components/actions";
import { SelectDialog, type SelectOption } from "@/components/select-dialog";
import { useShell, useView } from "@/components/shell";
import { Empty, LoadState, PostsTable, SectionTitle } from "@/components/ui";
import { ICONS, type Command } from "@/lib/commands";
import { useCampaigns, useDashboard } from "@/lib/data";
import {
  PLATFORMS,
  PLATFORM_LABEL,
  POST_STATUSES,
  STATUS_LABEL,
  STATUS_TONE,
  type Platform,
  type PostStatus,
} from "@/lib/models";

type Filter = "campaign" | "platform" | "status";

export default function PostsPage() {
  const router = useRouter();
  const pathname = usePathname();
  const params = useSearchParams();
  const queryClient = useQueryClient();
  const { ask } = useShell();
  const actions = useActions();

  const campaignId = params.get("campaign");
  const platform = PLATFORMS.find((p) => p === params.get("platform")) ?? null;
  const status = POST_STATUSES.find((s) => s === params.get("status")) ?? null;

  const campaigns = useCampaigns();
  const dashboard = useDashboard(campaignId);

  const set = (changes: Partial<Record<Filter, string | null>>) => {
    const next = new URLSearchParams(params);
    for (const [k, v] of Object.entries(changes)) {
      if (v) next.set(k, v);
      else next.delete(k);
    }
    const qs = next.toString();
    router.replace(qs ? `${pathname}?${qs}` : pathname);
  };

  async function pick<T extends string>(
    title: string,
    key: Filter,
    current: string | null,
    options: SelectOption<T>[],
  ) {
    const value = await ask<T | "*">((done) => (
      <SelectDialog
        title={title}
        options={[
          { title: `Any ${key}`, value: "*" as const, current: current === null },
          ...options.map((o) => ({ ...o, current: o.value === current })),
        ]}
        onDone={done}
      />
    ));
    if (value !== null) set({ [key]: value === "*" ? null : value });
  }

  const filterPlatform = () =>
    pick<Platform>(
      "Filter by platform",
      "platform",
      platform,
      PLATFORMS.map((p) => ({ title: PLATFORM_LABEL[p], value: p })),
    );
  const filterStatus = () =>
    pick<PostStatus>(
      "Filter by status",
      "status",
      status,
      POST_STATUSES.map((s) => ({ title: STATUS_LABEL[s], value: s })),
    );
  const filterCampaign = () =>
    pick<string>(
      "Filter by campaign",
      "campaign",
      campaignId,
      (campaigns.data ?? []).map((c) => ({ title: c.name, value: c.id, description: c.description ?? "" })),
    );
  const clear = () => router.replace(pathname);
  const filtered = !!(campaignId || platform || status);

  const commands: Command[] = [
    { id: "post.add", title: "Add post", category: "Post", run: () => actions.addPost(campaignId), key: "a" },
    { id: "filter.platform", title: "Filter by platform…", category: "Filter", run: filterPlatform, key: "p" },
    { id: "filter.status", title: "Filter by status…", category: "Filter", run: filterStatus, key: "s" },
    { id: "filter.campaign", title: "Filter by campaign…", category: "Filter", run: filterCampaign, key: "c" },
    ...(filtered ? [{ id: "filter.clear", title: "Clear filters", category: "Filter", run: clear, key: "x" }] : []),
  ];

  useView({
    crumbs: ["Posts"],
    hints: [
      ["enter", "open"],
      ["a", "add"],
      ["p", "platform"],
      ["s", "status"],
      ["c", "campaign"],
      ["x", "clear"],
    ],
    commands,
    keys: { a: () => actions.addPost(campaignId), p: filterPlatform, s: filterStatus, c: filterCampaign, x: clear },
  });

  const error = campaigns.error ?? dashboard.error;
  if (!campaigns.data || !dashboard.data || error) {
    return (
      <div className="page">
        <LoadState error={error} retry={() => queryClient.invalidateQueries()} />
      </div>
    );
  }

  const posts = dashboard.data.posts
    .filter((p) => (!platform || p.platform === platform) && (!status || p.status === status))
    .sort((a, b) => +b.uploadedAt - +a.uploadedAt);
  const names = new Map(campaigns.data.map((c) => [c.id, c.name]));
  const campaign = campaigns.data.find((c) => c.id === campaignId);

  return (
    <div className="page">
      <SectionTitle extra={<Count n={posts.length} />}>Posts</SectionTitle>
      <div className="meta-line">
        <Chips>
          <span className="muted">Filters</span>
          {!filtered && <span className="muted">none · press p, s or c to filter</span>}
          {campaign && (
            <button type="button" className="hint" onClick={filterCampaign}>
              <Pill tone="primary" icon={ICONS.diamond}>
                Campaign: {campaign.name}
              </Pill>
            </button>
          )}
          {platform && (
            <button type="button" className="hint" onClick={filterPlatform}>
              <Pill tone={platform}>Platform: {PLATFORM_LABEL[platform]}</Pill>
            </button>
          )}
          {status && (
            <button type="button" className="hint" onClick={filterStatus}>
              <Pill tone={STATUS_TONE[status]} icon={ICONS.dot}>
                Status: {STATUS_LABEL[status]}
              </Pill>
            </button>
          )}
          {filtered && (
            <button type="button" className="hint" onClick={clear}>
              · <span className="hint-key">x</span> to clear
            </button>
          )}
        </Chips>
      </div>
      <div className="table-wrap">
        <PostsTable posts={posts} names={names} onOpen={(p) => router.push(`/posts/${p.id}`)} />
      </div>
      {!posts.length && <Empty>No posts match these filters. Press x to clear them.</Empty>}
    </div>
  );
}
