"use client";

import { useParams, useRouter } from "next/navigation";
import { useQueryClient } from "@tanstack/react-query";
import { AnalyticsPill, Chips, Count, Pill } from "@/components/chips";
import { useActions } from "@/components/actions";
import { useView } from "@/components/shell";
import { Empty, LoadState, MetricCards, PostsTable, SectionTitle } from "@/components/ui";
import { useCampaign, useDashboard } from "@/lib/data";
import { ago } from "@/lib/format";

export default function CampaignDetailPage() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const queryClient = useQueryClient();
  const actions = useActions();
  const campaign = useCampaign(id);
  const dashboard = useDashboard(id);
  const c = campaign.data;

  useView({
    crumbs: [{ label: "Campaigns", href: "/campaigns" }, c?.name ?? "…"],
    hints: [
      ["enter", "open post"],
      ["a", "add post"],
      ["e", "edit"],
      ["t", "analytics"],
      ["d", "delete"],
      ["esc", "back"],
    ],
    commands: [
      { id: "post.add", title: "Add post to campaign", category: "Campaign", run: () => actions.addPost(id), key: "a" },
      {
        id: "campaign.edit",
        title: "Edit campaign",
        category: "Campaign",
        run: () => actions.editCampaign(id),
        key: "e",
      },
      {
        id: "campaign.analytics",
        title: `${c?.analyticsEnabled === false ? "Resume" : "Pause"} analytics polling`,
        category: "Campaign",
        run: () => actions.toggleAnalytics(id),
        key: "t",
      },
      {
        id: "campaign.delete",
        title: "Delete campaign",
        category: "Campaign",
        run: () => actions.deleteCampaign(id, { leave: true }),
        key: "d",
      },
      {
        id: "campaign.posts",
        title: "Show in posts list",
        category: "Campaign",
        run: () => router.push(`/posts?campaign=${id}`),
      },
    ],
    keys: {
      a: () => actions.addPost(id),
      e: () => actions.editCampaign(id),
      t: () => actions.toggleAnalytics(id),
      d: () => actions.deleteCampaign(id, { leave: true }),
    },
  });

  if (campaign.data === null)
    return (
      <div className="page">
        <Empty>Campaign no longer exists.</Empty>
      </div>
    );
  const error = campaign.error ?? dashboard.error;
  if (!c || !dashboard.data || error) {
    return (
      <div className="page">
        <LoadState error={error} retry={() => queryClient.invalidateQueries()} />
      </div>
    );
  }
  const dash = dashboard.data;
  const posts = [...dash.posts].sort((a, b) => +b.uploadedAt - +a.uploadedAt);

  return (
    <div className="page">
      <div className="heading">
        <h1>{c.name}</h1>
        <Chips>
          <Pill tone="info">{dash.totalPosts} posts</Pill>
          <AnalyticsPill enabled={c.analyticsEnabled} />
          <Pill tone="muted">created {ago(c.createdAt)}</Pill>
        </Chips>
      </div>
      <p className="description">{c.description || "No description."}</p>
      <MetricCards dash={dash} />
      <SectionTitle>Notes</SectionTitle>
      {c.notes ? <p className="notes">{c.notes}</p> : <Empty>No notes. Press e to add some.</Empty>}
      <SectionTitle extra={<Count n={dash.totalPosts} />}>Posts</SectionTitle>
      <div className="table-wrap">
        <PostsTable posts={posts} onOpen={(p) => router.push(`/posts/${p.id}`)} />
      </div>
      {!dash.totalPosts && <Empty>No posts yet. Press a to add one.</Empty>}
    </div>
  );
}
