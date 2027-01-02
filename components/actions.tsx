"use client";

/**
 * App-wide actions (create / edit / delete flows, appearance toggles), shared by
 * pages and the command palette. Mutations use the orval-generated hooks.
 */
import { useRouter } from "next/navigation";
import { useQueryClient } from "@tanstack/react-query";
import { useShell } from "@/components/shell";
import {
  CampaignForm,
  ConfirmDialog,
  IntervalForm,
  PostForm,
  type CampaignInput,
  type PostInput,
} from "@/components/forms";
import { SelectDialog, type SelectOption } from "@/components/select-dialog";
import { ApiError } from "@/lib/api/fetcher";
import {
  getCampaign,
  listCampaigns,
  useCreateCampaign,
  useDeleteCampaign,
  useUpdateCampaign,
} from "@/lib/api/generated/campaigns/campaigns";
import { getDashboard, useCreatePost, useDeletePost } from "@/lib/api/generated/posts/posts";
import {
  getGetPollerIntervalQueryKey,
  getGetPollerNextRunQueryKey,
  getPollerInterval,
  useUpdatePollerInterval,
} from "@/lib/api/generated/admin/admin";
import type { Command } from "@/lib/commands";
import { span } from "@/lib/format";
import { toCampaign, type Campaign } from "@/lib/models";
import { BADGE_VARIANTS, PILL_CAPS, useSettings, type Settings } from "@/lib/settings";

const message = (error: unknown) => (error instanceof Error ? error.message : String(error));

/** Run a mutation; return an error message for the form, or null. */
async function attempt(run: () => Promise<unknown>): Promise<string | null> {
  try {
    await run();
    return null;
  } catch (error) {
    return message(error);
  }
}

async function allCampaigns(): Promise<Campaign[]> {
  const items: Campaign[] = [];
  for (let page = 1; ; page++) {
    const result = await listCampaigns({ page, size: 100 });
    items.push(...result.data.map(toCampaign));
    if (!result.has_next) return items;
  }
}

export function useActions() {
  const router = useRouter();
  const queryClient = useQueryClient();
  const { ask, notify } = useShell();
  const createCampaign = useCreateCampaign();
  const updateCampaign = useUpdateCampaign();
  const removeCampaign = useDeleteCampaign();
  const createPost = useCreatePost();
  const removePost = useDeletePost();
  const updateInterval = useUpdatePollerInterval();

  const refresh = () => queryClient.invalidateQueries();
  const apiError = (error: unknown) => notify(message(error), { title: "API error", severity: "error" });

  async function loadCampaign(id: string): Promise<Campaign | null> {
    try {
      return toCampaign(await getCampaign(id));
    } catch (error) {
      if (error instanceof ApiError && error.status === 404) {
        notify("Campaign no longer exists.", { severity: "warning" });
      } else apiError(error);
      return null;
    }
  }

  return {
    async newCampaign() {
      const result = await ask<CampaignInput>((done) => (
        <CampaignForm onDone={done} submit={(v) => attempt(() => createCampaign.mutateAsync({ data: v }))} />
      ));
      if (result) {
        notify(`Created ${result.name}`);
        refresh();
      }
    },

    async editCampaign(id: string) {
      const campaign = await loadCampaign(id);
      if (!campaign) return;
      const result = await ask<CampaignInput>((done) => (
        <CampaignForm
          campaign={campaign}
          onDone={done}
          submit={(v) => attempt(() => updateCampaign.mutateAsync({ id, data: v }))}
        />
      ));
      if (result) {
        notify("Campaign updated");
        refresh();
      }
    },

    async toggleAnalytics(id: string) {
      const campaign = await loadCampaign(id);
      if (!campaign) return;
      const enabled = !campaign.analyticsEnabled;
      try {
        await updateCampaign.mutateAsync({ id, data: { analytics_enabled: enabled } });
      } catch (error) {
        return apiError(error);
      }
      notify(`Analytics ${enabled ? "resumed" : "paused"} for ${campaign.name}`);
      refresh();
    },

    async deleteCampaign(id: string, { leave = false } = {}) {
      const campaign = await loadCampaign(id);
      if (!campaign) return;
      let n = 0;
      try {
        n = (await getDashboard({ campaign_id: id })).total_posts;
      } catch (error) {
        return apiError(error);
      }
      const ok = await ask<boolean>((done) => (
        <ConfirmDialog
          title="Delete campaign"
          message={`Delete “${campaign.name}” and its ${n} posts? This can't be undone.`}
          onDone={done}
        />
      ));
      if (!ok) return;
      try {
        await removeCampaign.mutateAsync({ id });
      } catch (error) {
        return apiError(error);
      }
      notify(`Deleted ${campaign.name}`, { severity: "warning" });
      if (leave) router.push("/campaigns");
      refresh();
    },

    async addPost(campaignId?: string | null) {
      let campaigns: Campaign[];
      try {
        campaigns = await allCampaigns();
      } catch (error) {
        return apiError(error);
      }
      if (!campaigns.length) return notify("Create a campaign first.", { severity: "warning" });
      const result = await ask<PostInput>((done) => (
        <PostForm
          campaigns={campaigns}
          campaignId={campaignId}
          onDone={done}
          submit={(v) => attempt(() => createPost.mutateAsync({ data: { campaign_id: v.campaignId, url: v.url } }))}
        />
      ));
      if (result) {
        notify("Post added");
        refresh();
      }
    },

    async deletePost(id: string) {
      const ok = await ask<boolean>((done) => (
        <ConfirmDialog title="Delete post" message="Delete this post and its snapshots?" onDone={done} />
      ));
      if (!ok) return;
      try {
        await removePost.mutateAsync({ id });
      } catch (error) {
        return apiError(error);
      }
      notify("Post deleted", { severity: "warning" });
      router.back();
      refresh();
    },

    async changePollerInterval(current?: number) {
      let seconds = current;
      if (seconds === undefined) {
        try {
          seconds = (await getPollerInterval()).interval_seconds;
        } catch (error) {
          return apiError(error);
        }
      }
      const result = await ask<number>((done) => (
        <IntervalForm
          seconds={seconds}
          onDone={done}
          submit={(v) => attempt(() => updateInterval.mutateAsync({ data: { interval_seconds: v } }))}
        />
      ));
      if (result) {
        notify(`Polling every ${span(result)}`, { title: "Poller" });
        queryClient.invalidateQueries({ queryKey: getGetPollerIntervalQueryKey() });
        queryClient.invalidateQueries({ queryKey: getGetPollerNextRunQueryKey() });
      }
    },
  };
}

export function useAppearance() {
  const router = useRouter();
  const { ask } = useShell();
  const { settings, update, palettes, preview } = useSettings();

  const cycle = (key: "pillCaps" | "badgeVariant") => {
    const choices: readonly string[] = key === "pillCaps" ? PILL_CAPS : BADGE_VARIANTS;
    const next = choices[(choices.indexOf(settings[key]) + 1) % choices.length];
    update({ [key]: next } as Partial<Settings>);
  };

  return {
    async pickPalette() {
      const options: SelectOption<string>[] = palettes.map((p) => ({
        title: p.name,
        value: p.name,
        description: p.dark ? "dark" : "light",
        category: p.source === "built-in" ? "Built-in" : "Custom",
        footer: settings.overrides[p.name] && Object.keys(settings.overrides[p.name]).length ? "modified" : "",
        current: p.name === settings.palette,
      }));
      const name = await ask<string>((done) => (
        <SelectDialog title="Palette" options={options} placeholder="Search palettes" onDone={done} onMove={preview} />
      ));
      preview(null);
      if (name) update({ palette: name });
    },
    editPalette(token?: string) {
      router.push(token ? `/settings/palette?token=${encodeURIComponent(token)}` : "/settings/palette");
    },
    toggleScrollbars: () => update({ showScrollbars: !settings.showScrollbars }),
    toggleLegend: () => update({ showChartLegend: !settings.showChartLegend }),
    cyclePillCaps: () => cycle("pillCaps"),
    cycleBadgeVariant: () => cycle("badgeVariant"),
  };
}

/** Global commands contributed to the palette on every page. */
export function useAppearanceCommands(): () => Command[] {
  const actions = useActions();
  const a = useAppearance();
  const { settings } = useSettings();
  return () => [
    { id: "campaign.new", title: "New campaign", category: "Campaign", run: actions.newCampaign },
    { id: "post.add", title: "Add post", category: "Post", run: () => actions.addPost(null) },
    {
      id: "appearance.palette",
      title: "Switch palette…",
      category: "Appearance",
      run: a.pickPalette,
      description: "live preview",
      search: "theme colors",
    },
    {
      id: "appearance.edit",
      title: "Edit palette colours",
      category: "Appearance",
      run: () => a.editPalette(),
      search: "theme customise colors",
    },
    {
      id: "appearance.scrollbars",
      title: `${settings.showScrollbars ? "Hide" : "Show"} scrollbars`,
      category: "Appearance",
      run: a.toggleScrollbars,
    },
    {
      id: "appearance.legend",
      title: `${settings.showChartLegend ? "Hide" : "Show"} chart legend`,
      category: "Appearance",
      run: a.toggleLegend,
    },
    {
      id: "appearance.chart_colours",
      title: "Edit chart colours",
      category: "Appearance",
      run: () => a.editPalette("chart-line"),
      search: "graph plot axis legend ticks line colors",
    },
    {
      id: "appearance.caps",
      title: "Cycle pill end caps",
      category: "Appearance",
      run: a.cyclePillCaps,
      description: settings.pillCaps,
    },
    {
      id: "appearance.variant",
      title: "Cycle badge style",
      category: "Appearance",
      run: a.cycleBadgeVariant,
      description: settings.badgeVariant,
    },
  ];
}
