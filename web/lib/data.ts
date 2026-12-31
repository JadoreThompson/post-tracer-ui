"use client";

/**
 * Page-level data hooks built on the orval-generated TanStack Query hooks.
 * They map API payloads onto the UI models in `lib/models.ts`.
 */
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { ApiError } from "@/lib/api/fetcher";
import { getListCampaignsQueryKey, listCampaigns, useGetCampaign } from "@/lib/api/generated/campaigns/campaigns";
import { useGetDashboard, useGetPostAnalytics } from "@/lib/api/generated/posts/posts";
import type { CampaignResponse } from "@/lib/api/generated/model";
import { toCampaign, toDashboard, toPost, type Campaign } from "@/lib/models";

const notFound = (error: unknown) => error instanceof ApiError && error.status === 404;

/** Don't retry errors the API returned on purpose; retry network blips once. */
export const retry = (count: number, error: unknown) =>
  !(error instanceof ApiError && !error.unavailable && error.status < 500) && count < 1;

/** Every campaign, following pagination. */
export function useCampaigns() {
  return useQuery({
    queryKey: [...getListCampaignsQueryKey(), "all"],
    queryFn: async ({ signal }) => {
      const items: CampaignResponse[] = [];
      for (let page = 1; ; page++) {
        const result = await listCampaigns({ page, size: 100 }, { signal });
        items.push(...result.data);
        if (!result.has_next) break;
      }
      return items;
    },
    select: (items): Campaign[] => items.map(toCampaign),
  });
}

/** A campaign, or null if it no longer exists. */
export function useCampaign(id: string | null | undefined) {
  const query = useGetCampaign(id ?? "", { query: { select: toCampaign, retry, enabled: !!id } });
  return notFound(query.error) ? { ...query, data: null, error: null, isPending: false } : query;
}

export function useDashboard(campaignId?: string | null) {
  return useGetDashboard(campaignId ? { campaign_id: campaignId } : undefined, { query: { select: toDashboard } });
}

/** A post with its full timeline, or null if it no longer exists. */
export function usePost(id: string) {
  const query = useGetPostAnalytics(id, { query: { select: toPost, retry } });
  return notFound(query.error) ? { ...query, data: null, error: null, isPending: false } : query;
}

/** After a mutation, reload everything currently shown. */
export function useInvalidate() {
  const client = useQueryClient();
  return () => client.invalidateQueries();
}
