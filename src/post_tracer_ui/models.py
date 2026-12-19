"""UI-side domain models, mirroring the Post Tracer API schemas.

The UI only depends on these types; a future API-backed data source maps the
generated client models onto them.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum


class Platform(StrEnum):
    TIKTOK = "tiktok"
    INSTAGRAM = "instagram"
    YOUTUBE = "youtube"
    FACEBOOK = "facebook"
    X = "x"
    THREADS = "threads"

    @property
    def label(self) -> str:
        return {
            Platform.TIKTOK: "TikTok",
            Platform.INSTAGRAM: "Instagram",
            Platform.YOUTUBE: "YouTube",
            Platform.FACEBOOK: "Facebook",
            Platform.X: "X",
            Platform.THREADS: "Threads",
        }[self]


class PostStatus(StrEnum):
    ACTIVE = "active"
    NOT_FOUND = "not_found"
    ERROR = "error"

    @property
    def label(self) -> str:
        return {
            PostStatus.ACTIVE: "Active",
            PostStatus.NOT_FOUND: "Not found",
            PostStatus.ERROR: "Error",
        }[self]


@dataclass(slots=True)
class Metrics:
    views: int = 0
    likes: int = 0
    comments: int = 0
    shares: int = 0
    saves: int = 0

    FIELDS = ("views", "likes", "comments", "shares", "saves")

    def __add__(self, other: Metrics) -> Metrics:
        return Metrics(*(getattr(self, f) + getattr(other, f) for f in self.FIELDS))

    def __sub__(self, other: Metrics) -> Metrics:
        return Metrics(*(getattr(self, f) - getattr(other, f) for f in self.FIELDS))


@dataclass(slots=True)
class Campaign:
    id: str
    name: str
    description: str | None
    created_at: datetime
    updated_at: datetime


@dataclass(slots=True)
class Snapshot:
    captured_at: datetime
    metrics: Metrics


@dataclass(slots=True)
class Window:
    hours: int
    target_at: datetime
    sampled_at: datetime | None = None
    metrics: Metrics | None = None
    delta: Metrics | None = None
    error_hours: float | None = None


@dataclass(slots=True)
class Post:
    id: str
    campaign_id: str
    platform: Platform
    url: str
    status: PostStatus
    uploaded_at: datetime
    created_at: datetime | None = None
    updated_at: datetime | None = None
    timeline: list[Snapshot] = field(default_factory=list)
    window_24h: Window | None = None
    window_48h: Window | None = None
    # Summary endpoints send only the latest snapshot, not the full timeline.
    latest_snapshot: Snapshot | None = None

    @property
    def latest(self) -> Metrics | None:
        if self.timeline:
            return self.timeline[-1].metrics
        return self.latest_snapshot.metrics if self.latest_snapshot else None


@dataclass(slots=True)
class Dashboard:
    total_posts: int
    posts_with_metrics: int
    totals: Metrics
    metrics_24h: Metrics
    metrics_48h: Metrics
    status_counts: dict[PostStatus, int]
    platform_counts: dict[Platform, int]
    posts: list[Post]
