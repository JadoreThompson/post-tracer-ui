from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from post_tracer_api_client.models import Platform, PostMetrics, PostSnapshotResponse
from rich.text import Text

PLATFORM_COLORS = {
    Platform.TIKTOK: "#f472b6",
    Platform.INSTAGRAM: "#e879f9",
    Platform.YOUTUBE: "#fb7185",
    Platform.X: "#cbd5e1",
    Platform.FACEBOOK: "#60a5fa",
    Platform.THREADS: "#a78bfa",
}
PLATFORM_LABELS = {
    Platform.TIKTOK: "TikTok",
    Platform.INSTAGRAM: "Instagram",
    Platform.YOUTUBE: "YouTube",
    Platform.X: "X",
    Platform.FACEBOOK: "Facebook",
    Platform.THREADS: "Threads",
}

METRIC_FIELDS = ("views", "likes", "comments", "shares", "saves")
METRIC_LABELS = {
    "views": "Views",
    "likes": "Likes",
    "comments": "Comments",
    "shares": "Shares",
    "saves": "Saves",
}


def format_number(value: int | None) -> str:
    if value is None:
        return "—"
    return f"{value:,}"


def format_compact(value: int | None) -> str:
    if value is None:
        return "—"
    magnitude = abs(value)
    if magnitude >= 1_000_000_000:
        return f"{value / 1_000_000_000:.1f}B"
    if magnitude >= 1_000_000:
        return f"{value / 1_000_000:.1f}M"
    if magnitude >= 10_000:
        return f"{value / 1_000:.1f}K"
    return f"{value:,}"


def format_delta(value: int | None) -> Text:
    if value is None:
        return Text("—", style="dim")
    if value > 0:
        return Text(f"+{value:,}", style="bold #34d399")
    if value < 0:
        return Text(f"{value:,}", style="bold #f87171")
    return Text("0", style="dim")


def to_local_datetime(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)
    return value.astimezone()


def format_datetime(value: datetime | None, *, include_time: bool = True) -> str:
    local = to_local_datetime(value)
    if local is None:
        return "—"
    if include_time:
        return local.strftime("%Y-%m-%d %H:%M")
    return local.strftime("%Y-%m-%d")


def format_relative(value: datetime | None) -> str:
    local = to_local_datetime(value)
    if local is None:
        return "—"
    now = datetime.now(UTC)
    delta = now - local.astimezone(UTC)
    seconds = int(delta.total_seconds())
    if seconds < 0:
        return format_datetime(value)
    if seconds < 60:
        return "just now"
    minutes = seconds // 60
    if minutes < 60:
        return f"{minutes}m ago"
    hours = minutes // 60
    if hours < 24:
        return f"{hours}h ago"
    days = hours // 24
    if days < 30:
        return f"{days}d ago"
    return format_datetime(value, include_time=False)


def short_id(value: UUID | str) -> str:
    return str(value)[:8]


def platform_text(platform: Platform | str) -> Text:
    try:
        normalized = Platform(platform)
    except ValueError:
        return Text(str(platform).title())
    return Text(
        PLATFORM_LABELS.get(normalized, normalized.value.title()),
        style=f"bold {PLATFORM_COLORS.get(normalized, '#cbd5e1')}",
    )


def metrics_from_snapshot(snapshot: PostSnapshotResponse) -> PostMetrics:
    return PostMetrics(
        views=snapshot.views,
        likes=snapshot.likes,
        comments=snapshot.comments,
        shares=snapshot.shares,
        saves=snapshot.saves,
    )


def truncate(text: str, max_length: int) -> str:
    if len(text) <= max_length:
        return text
    return text[: max(0, max_length - 1)] + "…"
