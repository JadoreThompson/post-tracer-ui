"""`DataSource` backed by the Post Tracer HTTP API (via the generated client)."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import Any
from urllib.parse import urlparse
from uuid import UUID

import httpx2
from post_tracer_api_client import Client
from post_tracer_api_client.api.campaigns import (
    create_campaign_api_v1_campaigns_post as create_campaign_ep,
    delete_campaign_api_v1_campaigns_id_delete as delete_campaign_ep,
    get_campaign_api_v1_campaigns_id_get as get_campaign_ep,
    list_campaigns_api_v1_campaigns_get as list_campaigns_ep,
    update_campaign_api_v1_campaigns_id_patch as update_campaign_ep,
)
from post_tracer_api_client.api.posts import (
    create_post_api_v1_posts_post as create_post_ep,
    delete_post_api_v1_posts_id_delete as delete_post_ep,
    get_dashboard_api_v1_posts_analytics_dashboard_get as dashboard_ep,
    get_post_analytics_api_v1_posts_id_analytics_get as post_analytics_ep,
)
from post_tracer_api_client.models import (
    CampaignCreate,
    CampaignUpdate,
    PostCreate,
)
from post_tracer_api_client.types import UNSET

from .data import ApiUnavailable, DataError, build_dashboard
from .models import Campaign, Dashboard, Metrics, Platform, Post, PostStatus, Snapshot, Window

DEFAULT_BASE_URL = "http://localhost:8000"
API_PREFIX = "/api/v1"  # the generated client adds this to every path


def validate_base_url(value: str) -> str | None:
    """Return an error message, or None if `value` is a usable base URL."""
    parsed = urlparse(value)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        return "Use an absolute http(s) URL, e.g. http://localhost:8000"
    return None


def normalize_base_url(value: str) -> str:
    """The server root for `value`; a URL ending in the API prefix would double it."""
    url = value.strip().rstrip("/")
    if url.endswith(API_PREFIX):
        url = url[: -len(API_PREFIX)].rstrip("/")
    return url


# -- mapping ------------------------------------------------------------------
def _opt(value: Any) -> Any:
    return None if value is UNSET else value


def _dt(value: Any) -> datetime | None:
    """API timestamps are UTC; SQLite-backed servers may omit the offset."""
    value = _opt(value)
    if value is None:
        return None
    return value if value.tzinfo else value.replace(tzinfo=UTC)


def _metrics(m: Any) -> Metrics | None:
    m = _opt(m)
    if m is None:
        return None
    return Metrics(m.views, m.likes, m.comments, m.shares, m.saves)


def _snapshot(s: Any) -> Snapshot | None:
    s = _opt(s)
    if s is None:
        return None
    return Snapshot(_dt(s.captured_at), Metrics(s.views, s.likes, s.comments, s.shares, s.saves))


def _window(w: Any) -> Window:
    return Window(
        hours=w.window_hours,
        target_at=_dt(w.target_at),
        sampled_at=_dt(w.sampled_at),
        metrics=_metrics(w.metrics),
        delta=_metrics(w.delta),
        error_hours=_opt(w.error_hours),
    )


def _campaign(c: Any) -> Campaign:
    return Campaign(str(c.id), c.name, _opt(c.description), _dt(c.created_at), _dt(c.updated_at))


def _post_summary(p: Any) -> Post:
    """PostDashboardSummary / PostAnalyticsResponse -> Post."""
    post = Post(
        id=str(p.post_id),
        campaign_id=str(p.campaign_id),
        platform=Platform(p.platform.value),
        url=p.url,
        status=PostStatus(p.status.value),
        uploaded_at=_dt(p.uploaded_at),
        window_24h=_window(p.analytics_24h),
        window_48h=_window(p.analytics_48h),
        latest_snapshot=_snapshot(getattr(p, "latest", UNSET)),
    )
    timeline = getattr(p, "timeline", None)
    if timeline:
        post.timeline = sorted((_snapshot(s) for s in timeline), key=lambda s: s.captured_at)
    return post


def _backfill(data: Any) -> Any:
    """Fill fields that older API servers don't send yet.

    Posts gained `status` after the first API release; servers without it
    only track live posts, which the backend defaults to `active`.
    """
    if isinstance(data, list):
        return [_backfill(item) for item in data]
    if isinstance(data, dict):
        data = {key: _backfill(value) for key, value in data.items()}
        if "platform" in data and "url" in data and "status" not in data:
            data["status"] = PostStatus.ACTIVE.value
    return data


def _error_detail(response: httpx2.Response) -> str:
    try:
        detail = json.loads(response.content).get("detail")
    except (ValueError, AttributeError):
        detail = None
    if isinstance(detail, list):  # FastAPI validation errors
        detail = "; ".join(str(d.get("msg", d)) for d in detail if isinstance(d, dict)) or None
    code = int(response.status_code)
    return f"{detail} ({code})" if detail else f"API returned HTTP {code}"


# -- source -------------------------------------------------------------------
class ApiDataSource:
    """Talks to a running Post Tracer API."""

    def __init__(
        self,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = 8.0,
        transport: httpx2.AsyncBaseTransport | None = None,
    ) -> None:
        self.base_url = normalize_base_url(base_url)
        httpx_args = {"transport": transport} if transport else {}
        self.client = Client(base_url=self.base_url, timeout=httpx2.Timeout(timeout), httpx_args=httpx_args)

    @property
    def label(self) -> str:
        return urlparse(self.base_url).netloc or self.base_url

    async def aclose(self) -> None:
        try:
            await self.client.get_async_httpx_client().aclose()
        except Exception:
            pass

    async def _call(
        self, endpoint: Any, ok: tuple[int, ...] = (200,), *, missing_ok: bool = False, **kwargs
    ) -> Any:
        """Send `endpoint`'s request, then parse with the generated client's own parser.

        The request is sent here rather than through `asyncio_detailed` so the
        JSON can be made compatible (see `_backfill`) before the strict
        generated models see it.
        """
        try:
            response = await self.client.get_async_httpx_client().request(**endpoint._get_kwargs(**kwargs))
        except httpx2.TimeoutException as exc:
            raise ApiUnavailable(f"Timed out talking to {self.base_url}") from exc
        except httpx2.HTTPError as exc:
            raise ApiUnavailable(f"Can't reach the API at {self.base_url}") from exc
        code = int(response.status_code)
        if code == 404:
            if missing_ok:  # a single resource that doesn't exist
                return None
            # A collection endpoint never 404s on the right server.
            raise DataError(f"No Post Tracer API at {response.url} (404). Check the base URL in Settings.")
        if code not in ok:
            raise DataError(_error_detail(response))
        if not response.content:
            return None
        try:
            data = _backfill(response.json())
            return endpoint._parse_response(client=self.client, response=httpx2.Response(code, json=data))
        except (KeyError, TypeError, ValueError) as exc:
            # A shape mismatch means the server isn't the API version this UI expects.
            raise DataError(f"Unexpected response from the API at {self.base_url}") from exc

    # campaigns
    async def campaigns(self) -> list[Campaign]:
        items, page = [], 1
        while True:
            result = await self._call(list_campaigns_ep, page=page, size=100)
            if result is None:
                break
            items += [_campaign(c) for c in result.data]
            if not result.has_next:
                break
            page += 1
        return items

    async def campaign(self, campaign_id: str) -> Campaign | None:
        result = await self._call(get_campaign_ep, missing_ok=True, id=UUID(campaign_id))
        return _campaign(result) if result else None

    async def create_campaign(self, name: str, description: str | None) -> Campaign:
        body = CampaignCreate(name=name, description=description)
        return _campaign(await self._call(create_campaign_ep, ok=(201,), body=body))

    async def update_campaign(self, campaign_id: str, name: str, description: str | None) -> Campaign:
        body = CampaignUpdate(name=name, description=description)
        result = await self._call(update_campaign_ep, missing_ok=True, id=UUID(campaign_id), body=body)
        if result is None:
            raise DataError("Campaign no longer exists.")
        return _campaign(result)

    async def delete_campaign(self, campaign_id: str) -> None:
        await self._call(delete_campaign_ep, missing_ok=True, ok=(204,), id=UUID(campaign_id))

    # posts
    async def posts(self, campaign_id=None, platform=None, status=None) -> list[Post]:
        # The dashboard endpoint returns every post with its latest metrics and
        # windows in one request, which is exactly what the lists need.
        posts = (await self.dashboard(campaign_id)).posts
        posts = [
            p for p in posts
            if (platform is None or p.platform == platform) and (status is None or p.status == status)
        ]
        return sorted(posts, key=lambda p: p.uploaded_at, reverse=True)

    async def post(self, post_id: str) -> Post | None:
        result = await self._call(post_analytics_ep, missing_ok=True, id=UUID(post_id))
        return _post_summary(result) if result else None

    async def create_post(self, campaign_id: str, url: str) -> Post:
        body = PostCreate(campaign_id=UUID(campaign_id), url=url)
        created = await self._call(create_post_ep, ok=(201,), body=body)
        post = await self.post(str(created.id))
        if post is None:
            raise DataError("Post was created but could not be loaded.")
        return post

    async def delete_post(self, post_id: str) -> None:
        await self._call(delete_post_ep, missing_ok=True, ok=(204,), id=UUID(post_id))

    # analytics
    async def dashboard(self, campaign_id: str | None = None) -> Dashboard:
        kwargs = {"campaign_id": UUID(campaign_id)} if campaign_id else {}
        result = await self._call(dashboard_ep, **kwargs)
        if result is None:
            return build_dashboard([])
        posts = [_post_summary(p) for p in result.posts]
        return build_dashboard(
            posts,
            totals=_metrics(result.totals),
            m24=_metrics(result.metrics_24h),
            m48=_metrics(result.metrics_48h),
            with_metrics=result.posts_with_metrics,
        )
