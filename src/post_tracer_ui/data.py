"""Data access for the UI.

`DataSource` is the seam a future API integration plugs into. For now the UI
runs entirely on `MockDataSource`, a deterministic in-memory dataset shaped like
the Post Tracer API responses.
"""

from __future__ import annotations

import random
import uuid
from collections import Counter
from datetime import UTC, datetime, timedelta
from typing import Protocol

from .models import (
    Campaign,
    Dashboard,
    Metrics,
    Platform,
    Post,
    PostStatus,
    Snapshot,
    Window,
)


class DataError(Exception):
    """A data source failed; the message is safe to show to the user."""


class ApiUnavailable(DataError):
    """The API couldn't be reached at all (connection refused, DNS, timeout)."""


class DataSource(Protocol):
    """Everything the UI reads or writes. All methods are async so network
    calls never block the interface. Failures raise `DataError`."""

    label: str

    async def campaigns(self) -> list[Campaign]: ...
    async def campaign(self, campaign_id: str) -> Campaign | None: ...
    async def create_campaign(self, name: str, description: str | None) -> Campaign: ...
    async def update_campaign(self, campaign_id: str, name: str, description: str | None) -> Campaign: ...
    async def delete_campaign(self, campaign_id: str) -> None: ...
    async def posts(
        self,
        campaign_id: str | None = None,
        platform: Platform | None = None,
        status: PostStatus | None = None,
    ) -> list[Post]: ...
    async def post(self, post_id: str) -> Post | None: ...
    async def create_post(self, campaign_id: str, url: str) -> Post: ...
    async def delete_post(self, post_id: str) -> None: ...
    async def dashboard(self, campaign_id: str | None = None) -> Dashboard: ...


def build_dashboard(posts: list[Post], totals=None, m24=None, m48=None, with_metrics=None) -> Dashboard:
    """Assemble a Dashboard, computing any aggregate the source didn't supply."""
    if totals is None:
        totals, m24, m48, with_metrics = Metrics(), Metrics(), Metrics(), 0
        for p in posts:
            if p.latest:
                with_metrics += 1
                totals = totals + p.latest
            if p.window_24h and p.window_24h.metrics:
                m24 = m24 + p.window_24h.metrics
            if p.window_48h and p.window_48h.metrics:
                m48 = m48 + p.window_48h.metrics
    return Dashboard(
        total_posts=len(posts),
        posts_with_metrics=with_metrics,
        totals=totals,
        metrics_24h=m24,
        metrics_48h=m48,
        status_counts=Counter(p.status for p in posts),
        platform_counts=Counter(p.platform for p in posts),
        posts=sorted(posts, key=lambda p: p.latest.views if p.latest else -1, reverse=True),
    )


def detect_platform(url: str) -> Platform | None:
    host = url.split("://", 1)[-1].split("/", 1)[0].lower().removeprefix("www.")
    table = {
        "tiktok.com": Platform.TIKTOK,
        "instagram.com": Platform.INSTAGRAM,
        "youtube.com": Platform.YOUTUBE,
        "youtu.be": Platform.YOUTUBE,
        "facebook.com": Platform.FACEBOOK,
        "x.com": Platform.X,
        "twitter.com": Platform.X,
        "threads.net": Platform.THREADS,
    }
    for suffix, platform in table.items():
        if host == suffix or host.endswith("." + suffix):
            return platform
    return None


def _nearest(timeline: list[Snapshot], target: datetime) -> Snapshot | None:
    if not timeline:
        return None
    best = min(timeline, key=lambda s: abs((s.captured_at - target).total_seconds()))
    # Only accept samples within 6h of the target, like a poller window would.
    if abs((best.captured_at - target).total_seconds()) > 6 * 3600:
        return None
    return best


def compute_windows(post: Post) -> None:
    previous = Metrics()
    for hours in (24, 48):
        target = post.uploaded_at + timedelta(hours=hours)
        snap = _nearest(post.timeline, target)
        window = Window(hours=hours, target_at=target)
        if snap is not None:
            window.sampled_at = snap.captured_at
            window.metrics = snap.metrics
            window.delta = snap.metrics - previous
            window.error_hours = round((snap.captured_at - target).total_seconds() / 3600, 1)
            previous = snap.metrics
        setattr(post, f"window_{hours}h", window)


class MockDataSource:
    """Deterministic sample data so the UI can be designed without the API."""

    label = "mock data"

    CAMPAIGNS = [
        ("Summer Launch", "Hero product launch across short-form video."),
        ("Creator Collab Q3", "Paid creator partnerships, wave 2."),
        ("Evergreen Tutorials", None),
        ("Holiday Teasers", "Countdown teasers leading into December."),
    ]
    HANDLES = ["nova.studio", "glowlab", "the.daily.drop", "kitchenhacks", "trailmix", "pixelpals"]

    def __init__(self, seed: int = 7, now: datetime | None = None) -> None:
        self.now = now or datetime.now(UTC).replace(minute=0, second=0, microsecond=0)
        self._rng = random.Random(seed)
        self._campaigns: dict[str, Campaign] = {}
        self._posts: dict[str, Post] = {}
        self._seed()

    # -- generation ------------------------------------------------------
    def _seed(self) -> None:
        rng = self._rng
        for i, (name, desc) in enumerate(self.CAMPAIGNS):
            created = self.now - timedelta(days=30 - i * 6)
            c = Campaign(str(uuid.UUID(int=rng.getrandbits(128))), name, desc, created, created + timedelta(days=1))
            self._campaigns[c.id] = c
        weights = [70, 10, 8, 4, 4, 4]
        for campaign in self._campaigns.values():
            for _ in range(rng.randint(4, 8)):
                platform = rng.choices(list(Platform), weights)[0]
                status = rng.choices(list(PostStatus), [85, 9, 6])[0]
                uploaded = self.now - timedelta(hours=rng.randint(6, 24 * 12))
                self._posts_add(campaign.id, platform, status, uploaded)

    def _url(self, platform: Platform) -> str:
        rng = self._rng
        handle = rng.choice(self.HANDLES)
        vid = rng.randint(10**18, 10**19 - 1)
        return {
            Platform.TIKTOK: f"https://www.tiktok.com/@{handle}/video/{vid}",
            Platform.INSTAGRAM: f"https://www.instagram.com/reel/{vid:x}/",
            Platform.YOUTUBE: f"https://www.youtube.com/shorts/{vid:x}",
            Platform.FACEBOOK: f"https://www.facebook.com/{handle}/videos/{vid}",
            Platform.X: f"https://x.com/{handle}/status/{vid}",
            Platform.THREADS: f"https://www.threads.net/@{handle}/post/{vid:x}",
        }[platform]

    def _timeline(self, uploaded: datetime, status: PostStatus) -> list[Snapshot]:
        rng = self._rng
        if status is PostStatus.NOT_FOUND and rng.random() < 0.6:
            return []
        scale = rng.choice([2_000, 15_000, 80_000, 400_000, 1_500_000])
        rates = [0.08 + rng.random() * 0.06, 0.004 + rng.random() * 0.004, 0.003, 0.006]
        timeline: list[Snapshot] = []
        t = uploaded + timedelta(hours=rng.randint(1, 3))
        end = self.now if status is PostStatus.ACTIVE else self.now - timedelta(hours=rng.randint(6, 48))
        while t <= end:
            age_h = (t - uploaded).total_seconds() / 3600
            views = int(scale * (1 - 0.92 ** (age_h / 3)) * (0.95 + rng.random() * 0.1))
            likes = int(views * rates[0])
            m = Metrics(views, likes, int(views * rates[1]), int(views * rates[2]), int(views * rates[3]))
            if timeline:
                prev = timeline[-1].metrics
                m = Metrics(*(max(getattr(m, f), getattr(prev, f)) for f in Metrics.FIELDS))
            timeline.append(Snapshot(t, m))
            t += timedelta(hours=3)
        return timeline

    def _posts_add(self, campaign_id: str, platform: Platform, status: PostStatus, uploaded: datetime) -> Post:
        post = Post(
            id=str(uuid.UUID(int=self._rng.getrandbits(128))),
            campaign_id=campaign_id,
            platform=platform,
            url=self._url(platform),
            status=status,
            uploaded_at=uploaded,
            created_at=uploaded + timedelta(hours=1),
            updated_at=self.now,
        )
        post.timeline = self._timeline(uploaded, status)
        compute_windows(post)
        self._posts[post.id] = post
        return post

    # -- campaigns -------------------------------------------------------
    async def campaigns(self) -> list[Campaign]:
        return sorted(self._campaigns.values(), key=lambda c: c.created_at, reverse=True)

    async def campaign(self, campaign_id: str) -> Campaign | None:
        return self._campaigns.get(campaign_id)

    async def create_campaign(self, name: str, description: str | None) -> Campaign:
        c = Campaign(str(uuid.uuid4()), name, description, datetime.now(UTC), datetime.now(UTC))
        self._campaigns[c.id] = c
        return c

    async def update_campaign(self, campaign_id: str, name: str, description: str | None) -> Campaign:
        c = self._campaigns[campaign_id]
        c.name, c.description, c.updated_at = name, description, datetime.now(UTC)
        return c

    async def delete_campaign(self, campaign_id: str) -> None:
        self._campaigns.pop(campaign_id, None)
        for pid in [p.id for p in self._posts.values() if p.campaign_id == campaign_id]:
            del self._posts[pid]

    # -- posts -----------------------------------------------------------
    def _filter(self, campaign_id=None, platform=None, status=None) -> list[Post]:
        items = [
            p
            for p in self._posts.values()
            if (campaign_id is None or p.campaign_id == campaign_id)
            and (platform is None or p.platform == platform)
            and (status is None or p.status == status)
        ]
        return sorted(items, key=lambda p: p.uploaded_at, reverse=True)

    async def posts(self, campaign_id=None, platform=None, status=None) -> list[Post]:
        return self._filter(campaign_id, platform, status)

    async def post(self, post_id: str) -> Post | None:
        return self._posts.get(post_id)

    async def create_post(self, campaign_id: str, url: str) -> Post:
        platform = detect_platform(url)
        if platform is None:
            raise DataError("That platform isn't supported.")
        post = self._posts_add(campaign_id, platform, PostStatus.ACTIVE, datetime.now(UTC))
        post.url = url
        return post

    async def delete_post(self, post_id: str) -> None:
        self._posts.pop(post_id, None)

    # -- analytics -------------------------------------------------------
    async def dashboard(self, campaign_id: str | None = None) -> Dashboard:
        return build_dashboard(self._filter(campaign_id=campaign_id))
