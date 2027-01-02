/**
 * UI-side models. API payloads from the orval-generated client are mapped onto
 * these so the pages don't deal with string timestamps or missing fields.
 */
import type {
  CampaignResponse,
  DashboardResponse,
  PostAnalyticsResponse,
  PostDashboardSummary,
  PostMetrics,
  PostSnapshotResponse,
  WindowAnalytics,
} from "@/lib/api/generated/model";
import { Platform, PostStatus } from "@/lib/api/generated/model";

export { Platform, PostStatus };

export const PLATFORMS = Object.values(Platform) as Platform[];

export const PLATFORM_LABEL: Record<Platform, string> = {
  tiktok: "TikTok",
  instagram: "Instagram",
  youtube: "YouTube",
  facebook: "Facebook",
  x: "X",
  threads: "Threads",
};

export const POST_STATUSES = Object.values(PostStatus) as PostStatus[];

export const STATUS_LABEL: Record<PostStatus, string> = { active: "Active", not_found: "Not found", error: "Error" };
export const STATUS_TONE: Record<PostStatus, string> = { active: "success", not_found: "warning", error: "error" };

export const METRIC_FIELDS = ["views", "likes", "comments", "shares", "saves"] as const;
export type MetricField = (typeof METRIC_FIELDS)[number];
export type Metrics = Record<MetricField, number>;

/** Server-side limit on CampaignCreate / CampaignUpdate `notes`. */
export const NOTES_MAX = 1000;

export interface Campaign {
  id: string;
  name: string;
  description: string | null;
  /** Free-form campaign notes, up to NOTES_MAX characters. */
  notes: string | null;
  /** Whether the server polls analytics for this campaign's posts. */
  analyticsEnabled: boolean;
  createdAt: Date;
  updatedAt: Date;
}

export interface Snapshot {
  capturedAt: Date;
  metrics: Metrics;
}

export interface Window {
  hours: number;
  targetAt: Date;
  sampledAt: Date | null;
  metrics: Metrics | null;
  delta: Metrics | null;
  errorHours: number | null;
}

export interface Post {
  id: string;
  campaignId: string;
  platform: Platform;
  url: string;
  status: PostStatus;
  uploadedAt: Date;
  timeline: Snapshot[];
  window24h: Window;
  window48h: Window;
  latest: Metrics | null;
}

export interface Dashboard {
  totalPosts: number;
  postsWithMetrics: number;
  totals: Metrics;
  metrics24h: Metrics;
  metrics48h: Metrics;
  posts: Post[];
}

/** API timestamps are UTC; SQLite-backed servers omit the offset. */
export function parseDate(value: string): Date;
export function parseDate(value: string | null | undefined): Date | null;
export function parseDate(value: string | null | undefined): Date | null {
  if (!value) return null;
  return new Date(/[zZ]|[+-]\d\d:?\d\d$/.test(value) ? value : `${value}Z`);
}

const metrics = (m: Partial<PostMetrics> | null | undefined): Metrics | null =>
  m
    ? {
        views: m.views ?? 0,
        likes: m.likes ?? 0,
        comments: m.comments ?? 0,
        shares: m.shares ?? 0,
        saves: m.saves ?? 0,
      }
    : null;

const snapshot = (s: PostSnapshotResponse): Snapshot => ({
  capturedAt: parseDate(s.captured_at),
  metrics: metrics(s)!,
});

const windowOf = (w: WindowAnalytics): Window => ({
  hours: w.window_hours,
  targetAt: parseDate(w.target_at),
  sampledAt: parseDate(w.sampled_at),
  metrics: metrics(w.metrics),
  delta: metrics(w.delta),
  errorHours: w.error_hours ?? null,
});

export const toCampaign = (c: CampaignResponse): Campaign => ({
  id: c.id,
  name: c.name,
  description: c.description || null,
  notes: c.notes || null,
  // Servers older than the analytics toggle poll every campaign.
  analyticsEnabled: c.analytics_enabled ?? true,
  createdAt: parseDate(c.created_at),
  updatedAt: parseDate(c.updated_at),
});

/** PostDashboardSummary / PostAnalyticsResponse -> Post. */
export function toPost(p: PostDashboardSummary | PostAnalyticsResponse): Post {
  const timeline = "timeline" in p ? p.timeline.map(snapshot).sort((a, b) => +a.capturedAt - +b.capturedAt) : [];
  const latest = timeline.length ? timeline[timeline.length - 1].metrics : p.latest ? snapshot(p.latest).metrics : null;
  return {
    id: p.post_id,
    campaignId: p.campaign_id,
    platform: p.platform,
    url: p.url,
    // Servers older than post status only track live posts.
    status: POST_STATUSES.includes(p.status) ? p.status : PostStatus.active,
    uploadedAt: parseDate(p.uploaded_at),
    timeline,
    window24h: windowOf(p.analytics_24h),
    window48h: windowOf(p.analytics_48h),
    latest,
  };
}

export const toDashboard = (d: DashboardResponse): Dashboard => ({
  totalPosts: d.total_posts,
  postsWithMetrics: d.posts_with_metrics,
  totals: metrics(d.totals)!,
  metrics24h: metrics(d.metrics_24h)!,
  metrics48h: metrics(d.metrics_48h)!,
  posts: d.posts.map(toPost),
});

export function detectPlatform(url: string): Platform | null {
  const host = url
    .replace(/^[a-z]+:\/\//i, "")
    .split("/")[0]
    .toLowerCase()
    .replace(/^www\./, "");
  const table: [string, Platform][] = [
    ["tiktok.com", "tiktok"],
    ["instagram.com", "instagram"],
    ["youtube.com", "youtube"],
    ["youtu.be", "youtube"],
    ["facebook.com", "facebook"],
    ["x.com", "x"],
    ["twitter.com", "x"],
    ["threads.net", "threads"],
  ];
  return table.find(([suffix]) => host === suffix || host.endsWith("." + suffix))?.[1] ?? null;
}
