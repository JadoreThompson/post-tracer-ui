from __future__ import annotations

from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from post_tracer_api_client.models import (
    CampaignResponse,
    DashboardResponse,
    PaginatedResponseCampaignResponse,
    PaginatedResponsePostResponse,
    Platform,
    PostAnalyticsResponse,
    PostDashboardSummary,
    PostMetrics,
    PostResponse,
    PostSnapshotResponse,
    PostUrlAnalyticsResponse,
    WindowAnalytics,
)
from post_tracer_api_client.types import UNSET, Unset

from post_tracer_ui.api import ApiError


def _metrics_from_snapshot(snapshot: PostSnapshotResponse) -> PostMetrics:
    return PostMetrics(
        views=snapshot.views,
        likes=snapshot.likes,
        comments=snapshot.comments,
        shares=snapshot.shares,
        saves=snapshot.saves,
    )


def _delta(current: PostMetrics, baseline: PostMetrics) -> PostMetrics:
    return PostMetrics(
        views=current.views - baseline.views,
        likes=current.likes - baseline.likes,
        comments=current.comments - baseline.comments,
        shares=current.shares - baseline.shares,
        saves=current.saves - baseline.saves,
    )


def _build_window(
    hours: int,
    target_at: datetime,
    snapshots: list[PostSnapshotResponse],
) -> WindowAnalytics:
    candidates = [
        snapshot
        for snapshot in snapshots
        if abs((snapshot.captured_at - target_at).total_seconds()) <= 12 * 3600
    ]
    if not candidates:
        return WindowAnalytics(window_hours=hours, target_at=target_at)

    sampled = min(
        candidates,
        key=lambda snapshot: abs((snapshot.captured_at - target_at).total_seconds()),
    )
    baseline = None
    for snapshot in snapshots:
        if snapshot.captured_at < sampled.captured_at:
            baseline = snapshot
    metrics = _metrics_from_snapshot(sampled)
    delta = (
        _delta(metrics, _metrics_from_snapshot(baseline))
        if baseline is not None
        else None
    )
    return WindowAnalytics(
        window_hours=hours,
        target_at=target_at,
        sampled_at=sampled.captured_at,
        metrics=metrics,
        delta=delta,
        error_hours=abs((sampled.captured_at - target_at).total_seconds()) / 3600,
    )


def build_analytics(
    post: PostResponse,
    snapshots: list[PostSnapshotResponse],
) -> PostAnalyticsResponse:
    ordered = sorted(snapshots, key=lambda snapshot: snapshot.captured_at)
    latest = ordered[-1] if ordered else None
    return PostAnalyticsResponse(
        post_id=post.id,
        campaign_id=post.campaign_id,
        platform=post.platform,
        url=post.url,
        uploaded_at=post.uploaded_at,
        timeline=ordered,
        latest=latest if latest is not None else UNSET,
        analytics_24h=_build_window(
            24, post.uploaded_at + timedelta(hours=24), ordered
        ),
        analytics_48h=_build_window(
            48, post.uploaded_at + timedelta(hours=48), ordered
        ),
    )


class FakeAPI:
    """In-memory stand-in for PostTracerAPI used by UI tests."""

    def __init__(self) -> None:
        base = datetime(2026, 12, 11, 10, 0, tzinfo=UTC)
        self.now = base
        self.campaign_a = CampaignResponse(
            id=UUID("11111111-1111-1111-1111-111111111111"),
            name="Launch",
            description="Winter launch",
            created_at=base - timedelta(days=3),
            updated_at=base - timedelta(days=3),
        )
        self.campaign_b = CampaignResponse(
            id=UUID("22222222-2222-2222-2222-222222222222"),
            name="Always On",
            description=None,
            created_at=base - timedelta(days=1),
            updated_at=base - timedelta(days=1),
        )
        self.campaigns = [self.campaign_a, self.campaign_b]

        self.post_a = PostResponse(
            id=UUID("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"),
            campaign_id=self.campaign_a.id,
            platform=Platform.TIKTOK,
            url="https://www.tiktok.com/@demo/video/1001",
            uploaded_at=base,
            created_at=base + timedelta(hours=1),
            updated_at=base + timedelta(hours=1),
        )
        self.post_b = PostResponse(
            id=UUID("bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb"),
            campaign_id=self.campaign_b.id,
            platform=Platform.YOUTUBE,
            url="https://www.youtube.com/watch?v=demo",
            uploaded_at=base - timedelta(days=1),
            created_at=base,
            updated_at=base,
        )
        self.posts = [self.post_a, self.post_b]

        self.snapshots: dict[UUID, list[PostSnapshotResponse]] = {
            self.post_a.id: self._make_snapshots(
                self.post_a,
                [
                    (6, 100, 10, 1, 2, 3),
                    (24, 1200, 100, 12, 20, 30),
                    (48, 5000, 400, 35, 70, 110),
                    (60, 7500, 620, 50, 90, 150),
                ],
            ),
            self.post_b.id: self._make_snapshots(
                self.post_b,
                [(12, 400, 30, 4, 5, 8)],
            ),
        }

        self.uploaded_overrides: dict[UUID, datetime] = {}
        self.deleted_campaigns: list[UUID] = []
        self.deleted_posts: list[UUID] = []
        self.list_campaign_names: list[str | None] = []
        self.dashboard_campaign_ids: list[UUID | None] = []
        self.fail_with: ApiError | None = None
        self.created_posts = 0

    def _make_snapshots(
        self,
        post: PostResponse,
        values: list[tuple[int, int, int, int, int, int]],
    ) -> list[PostSnapshotResponse]:
        snapshots = []
        for offset_hours, views, likes, comments, shares, saves in values:
            snapshots.append(
                PostSnapshotResponse(
                    id=uuid4(),
                    post_id=post.id,
                    captured_at=post.uploaded_at + timedelta(hours=offset_hours),
                    views=views,
                    likes=likes,
                    comments=comments,
                    shares=shares,
                    saves=saves,
                )
            )
        return snapshots

    def _check_failure(self) -> None:
        if self.fail_with is not None:
            raise self.fail_with

    def _analytics_for(self, post: PostResponse) -> PostAnalyticsResponse:
        post = PostResponse(
            id=post.id,
            campaign_id=post.campaign_id,
            platform=post.platform,
            url=post.url,
            uploaded_at=self.uploaded_overrides.get(post.id, post.uploaded_at),
            created_at=post.created_at,
            updated_at=post.updated_at,
        )
        return build_analytics(post, self.snapshots.get(post.id, []))

    def _summary_for(self, post: PostResponse) -> PostDashboardSummary:
        analytics = self._analytics_for(post)
        return PostDashboardSummary(
            post_id=post.id,
            campaign_id=post.campaign_id,
            platform=post.platform,
            url=post.url,
            uploaded_at=analytics.uploaded_at,
            latest=analytics.latest,
            analytics_24h=analytics.analytics_24h,
            analytics_48h=analytics.analytics_48h,
        )

    async def close(self) -> None:
        return None

    async def list_campaigns(
        self,
        *,
        name: str | None = None,
        page: int = 1,
        size: int = 100,
    ) -> PaginatedResponseCampaignResponse:
        self._check_failure()
        self.list_campaign_names.append(name)
        campaigns = self.campaigns
        if name:
            lowered = name.lower()
            campaigns = [c for c in campaigns if lowered in c.name.lower()]
        return PaginatedResponseCampaignResponse(
            page=page,
            size=size,
            data=campaigns,
            has_next=False,
        )

    async def get_campaign(self, campaign_id: UUID) -> CampaignResponse:
        self._check_failure()
        for campaign in self.campaigns:
            if campaign.id == campaign_id:
                return campaign
        raise ApiError("Campaign not found", status_code=404)

    async def create_campaign(
        self,
        name: str,
        description: str | None = None,
    ) -> CampaignResponse:
        self._check_failure()
        if not name.strip():
            raise ApiError("name: String should have at least 1 character", 422)
        campaign = CampaignResponse(
            id=uuid4(),
            name=name,
            description=description,
            created_at=self.now,
            updated_at=self.now,
        )
        self.campaigns.append(campaign)
        return campaign

    async def update_campaign(
        self,
        campaign_id: UUID,
        *,
        name: str | None = None,
        description: str | None = None,
        update_description: bool = False,
    ) -> CampaignResponse:
        self._check_failure()
        for index, campaign in enumerate(self.campaigns):
            if campaign.id != campaign_id:
                continue
            updated = CampaignResponse(
                id=campaign.id,
                name=name if name is not None else campaign.name,
                description=(
                    description if update_description else campaign.description
                ),
                created_at=campaign.created_at,
                updated_at=self.now,
            )
            self.campaigns[index] = updated
            return updated
        raise ApiError("Campaign not found", status_code=404)

    async def delete_campaign(self, campaign_id: UUID) -> None:
        self._check_failure()
        self.campaigns = [c for c in self.campaigns if c.id != campaign_id]
        self.posts = [p for p in self.posts if p.campaign_id != campaign_id]
        self.deleted_campaigns.append(campaign_id)

    async def list_posts(
        self,
        *,
        campaign_id: UUID | None = None,
        platform: Platform | None = None,
        page: int = 1,
        size: int = 100,
    ) -> PaginatedResponsePostResponse:
        self._check_failure()
        posts = self.posts
        if campaign_id is not None:
            posts = [p for p in posts if p.campaign_id == campaign_id]
        if platform is not None:
            posts = [p for p in posts if p.platform == platform]
        return PaginatedResponsePostResponse(
            page=page,
            size=size,
            data=posts,
            has_next=False,
        )

    async def get_post(self, post_id: UUID) -> PostResponse:
        self._check_failure()
        for post in self.posts:
            if post.id == post_id:
                return post
        raise ApiError("Post not found", status_code=404)

    async def create_post(self, campaign_id: UUID, url: str) -> PostResponse:
        self._check_failure()
        if "fail" in url:
            raise ApiError("Social media provider unavailable", status_code=502)
        if not url.startswith("https://www.tiktok.com/"):
            raise ApiError("Value error, Unsupported platform URL.", status_code=422)
        post = PostResponse(
            id=uuid4(),
            campaign_id=campaign_id,
            platform=Platform.TIKTOK,
            url=url,
            uploaded_at=self.now,
            created_at=self.now,
            updated_at=self.now,
        )
        self.posts.append(post)
        self.snapshots[post.id] = self._make_snapshots(
            post,
            [(1, 50, 5, 1, 0, 0)],
        )
        self.created_posts += 1
        return post

    async def update_post(
        self,
        post_id: UUID,
        *,
        campaign_id: UUID | None = None,
        url: str | None = None,
        uploaded_at: object = UNSET,
    ) -> PostResponse:
        self._check_failure()
        for index, post in enumerate(self.posts):
            if post.id != post_id:
                continue
            new_uploaded = post.uploaded_at
            if not isinstance(uploaded_at, Unset) and uploaded_at is not None:
                new_uploaded = uploaded_at  # type: ignore[assignment]
                if new_uploaded.tzinfo is None:  # type: ignore[union-attr]
                    new_uploaded = new_uploaded.replace(tzinfo=UTC)  # type: ignore[union-attr]
                self.uploaded_overrides[post.id] = new_uploaded
            new_url = url if url is not None else post.url
            new_platform = post.platform
            if url is not None and url != post.url:
                new_platform = (
                    Platform.TIKTOK if "tiktok.com" in url else post.platform
                )
            updated = PostResponse(
                id=post.id,
                campaign_id=campaign_id if campaign_id is not None else post.campaign_id,
                platform=new_platform,
                url=new_url,
                uploaded_at=new_uploaded,
                created_at=post.created_at,
                updated_at=self.now,
            )
            self.posts[index] = updated
            return updated
        raise ApiError("Post not found", status_code=404)

    async def delete_post(self, post_id: UUID) -> None:
        self._check_failure()
        self.posts = [p for p in self.posts if p.id != post_id]
        self.snapshots.pop(post_id, None)
        self.deleted_posts.append(post_id)

    async def get_dashboard(self, campaign_id: UUID | None = None) -> DashboardResponse:
        self._check_failure()
        self.dashboard_campaign_ids.append(campaign_id)
        posts = self.posts
        if campaign_id is not None:
            posts = [p for p in posts if p.campaign_id == campaign_id]

        summaries = [self._summary_for(post) for post in posts]
        latest_metrics = []
        metrics_24h = []
        metrics_48h = []
        for summary in summaries:
            latest = summary.latest
            if not isinstance(latest, Unset) and latest is not None:
                latest_metrics.append(
                    PostMetrics(
                        views=latest.views,
                        likes=latest.likes,
                        comments=latest.comments,
                        shares=latest.shares,
                        saves=latest.saves,
                    )
                )
            w24 = summary.analytics_24h
            w48 = summary.analytics_48h
            if not isinstance(w24.metrics, Unset) and w24.metrics is not None:
                metrics_24h.append(w24.metrics)
            if not isinstance(w48.metrics, Unset) and w48.metrics is not None:
                metrics_48h.append(w48.metrics)

        def _sum(items: list[PostMetrics]) -> PostMetrics:
            return PostMetrics(
                views=sum(item.views for item in items),
                likes=sum(item.likes for item in items),
                comments=sum(item.comments for item in items),
                shares=sum(item.shares for item in items),
                saves=sum(item.saves for item in items),
            )

        return DashboardResponse(
            campaign_id=campaign_id,
            total_posts=len(posts),
            posts_with_metrics=len(latest_metrics),
            totals=_sum(latest_metrics),
            metrics_24h=_sum(metrics_24h),
            metrics_48h=_sum(metrics_48h),
            posts=summaries,
        )

    async def get_post_analytics(self, post_id: UUID) -> PostAnalyticsResponse:
        self._check_failure()
        for post in self.posts:
            if post.id == post_id:
                return self._analytics_for(post)
        raise ApiError("Post not found", status_code=404)

    async def fetch_url_analytics(self, url: str) -> PostUrlAnalyticsResponse:
        self._check_failure()
        if "tiktok.com" not in url:
            raise ApiError(
                "Value error, Unsupported platform URL. Supported platforms: tiktok",
                status_code=422,
            )
        return PostUrlAnalyticsResponse(
            platform=Platform.TIKTOK,
            url=url,
            uploaded_at=self.now,
            metrics=PostMetrics(
                views=12345,
                likes=678,
                comments=45,
                shares=23,
                saves=90,
            ),
        )
