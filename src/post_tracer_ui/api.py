from __future__ import annotations

import json
from typing import Any
from uuid import UUID

import httpx2
from post_tracer_api_client import Client
from post_tracer_api_client.api.campaigns import (
    create_campaign_api_v1_campaigns_post as create_campaign,
    delete_campaign_api_v1_campaigns_id_delete as delete_campaign,
    get_campaign_api_v1_campaigns_id_get as get_campaign,
    list_campaigns_api_v1_campaigns_get as list_campaigns,
    update_campaign_api_v1_campaigns_id_patch as update_campaign,
)
from post_tracer_api_client.api.posts import (
    create_post_api_v1_posts_post as create_post,
    delete_post_api_v1_posts_id_delete as delete_post,
    fetch_post_analytics_api_v1_posts_analytics_post as fetch_url_analytics,
    get_dashboard_api_v1_posts_analytics_dashboard_get as get_dashboard,
    get_post_analytics_api_v1_posts_id_analytics_get as get_post_analytics,
    get_post_api_v1_posts_id_get as get_post,
    list_posts_api_v1_posts_get as list_posts,
    update_post_api_v1_posts_id_patch as update_post,
)
from post_tracer_api_client.models import (
    CampaignCreate,
    CampaignResponse,
    CampaignUpdate,
    DashboardResponse,
    PaginatedResponseCampaignResponse,
    PaginatedResponsePostResponse,
    Platform,
    PostAnalyticsResponse,
    PostCreate,
    PostResponse,
    PostUpdate,
    PostUrlAnalyticsRequest,
    PostUrlAnalyticsResponse,
)
from post_tracer_api_client.types import UNSET, Response


class ApiError(Exception):
    """An error raised when an API request fails."""

    def __init__(self, message: str, status_code: int | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def _extract_error(response: Response[Any]) -> str:
    try:
        payload = json.loads(response.content)
    except (ValueError, TypeError):
        payload = None

    if isinstance(payload, dict):
        detail = payload.get("detail")
        if isinstance(detail, str):
            return detail
        if isinstance(detail, list):
            messages = []
            for entry in detail:
                if not isinstance(entry, dict):
                    messages.append(str(entry))
                    continue
                location = ".".join(
                    str(part) for part in entry.get("loc", []) if part != "body"
                )
                message = str(entry.get("msg", "Invalid value"))
                messages.append(f"{location}: {message}" if location else message)
            if messages:
                return "; ".join(messages)

    text = response.content.decode(errors="replace").strip()
    if text:
        return text[:300]
    return f"Request failed with status {response.status_code}"


class PostTracerAPI:
    """Async-friendly facade over the generated Post Tracer API client."""

    def __init__(self, base_url: str, timeout: float = 60.0) -> None:
        self.base_url = base_url.rstrip("/")
        self._client = Client(
            base_url=self.base_url,
            timeout=httpx2.Timeout(timeout),
        )

    async def open(self) -> None:
        await self._client.__aenter__()

    async def close(self) -> None:
        if self._client._async_client is not None:
            await self._client.__aexit__(None, None, None)

    async def _request(self, endpoint: Any, **kwargs: Any) -> Any:
        try:
            response = await endpoint(client=self._client, **kwargs)
        except httpx2.HTTPError as exc:
            detail = str(exc) or exc.__class__.__name__
            raise ApiError(f"Could not reach API at {self.base_url}: {detail}") from exc
        except ApiError:
            raise
        except Exception as exc:  # pragma: no cover - defensive boundary
            raise ApiError(f"Unexpected error talking to API: {exc}") from exc

        status_code = int(response.status_code)
        if status_code >= 400:
            raise ApiError(_extract_error(response), status_code=status_code)
        if status_code == 204:
            return None
        if response.parsed is None:
            raise ApiError(
                f"API returned an empty response (status {status_code})",
                status_code=status_code,
            )
        return response.parsed

    async def list_campaigns(
        self,
        *,
        name: str | None = None,
        page: int = 1,
        size: int = 100,
    ) -> PaginatedResponseCampaignResponse:
        return await self._request(
            list_campaigns.asyncio_detailed,
            name=name if name else UNSET,
            page=page,
            size=size,
        )

    async def get_campaign(self, campaign_id: UUID) -> CampaignResponse:
        return await self._request(get_campaign.asyncio_detailed, id=campaign_id)

    async def create_campaign(
        self,
        name: str,
        description: str | None = None,
    ) -> CampaignResponse:
        body = CampaignCreate(name=name, description=description)
        return await self._request(create_campaign.asyncio_detailed, body=body)

    async def update_campaign(
        self,
        campaign_id: UUID,
        *,
        name: str | None = None,
        description: str | None = None,
        update_description: bool = False,
    ) -> CampaignResponse:
        kwargs: dict[str, Any] = {}
        if name is not None:
            kwargs["name"] = name
        if update_description:
            kwargs["description"] = description
        body = CampaignUpdate(**kwargs)
        return await self._request(
            update_campaign.asyncio_detailed,
            id=campaign_id,
            body=body,
        )

    async def delete_campaign(self, campaign_id: UUID) -> None:
        await self._request(delete_campaign.asyncio_detailed, id=campaign_id)

    async def list_posts(
        self,
        *,
        campaign_id: UUID | None = None,
        platform: Platform | None = None,
        page: int = 1,
        size: int = 100,
    ) -> PaginatedResponsePostResponse:
        return await self._request(
            list_posts.asyncio_detailed,
            campaign_id=campaign_id if campaign_id is not None else UNSET,
            platform=platform if platform is not None else UNSET,
            page=page,
            size=size,
        )

    async def get_post(self, post_id: UUID) -> PostResponse:
        return await self._request(get_post.asyncio_detailed, id=post_id)

    async def create_post(self, campaign_id: UUID, url: str) -> PostResponse:
        body = PostCreate(campaign_id=campaign_id, url=url)
        return await self._request(create_post.asyncio_detailed, body=body)

    async def update_post(
        self,
        post_id: UUID,
        *,
        campaign_id: UUID | None = None,
        url: str | None = None,
        uploaded_at: Any = UNSET,
    ) -> PostResponse:
        kwargs: dict[str, Any] = {}
        if campaign_id is not None:
            kwargs["campaign_id"] = campaign_id
        if url is not None:
            kwargs["url"] = url
        if uploaded_at is not UNSET:
            kwargs["uploaded_at"] = uploaded_at
        body = PostUpdate(**kwargs)
        return await self._request(
            update_post.asyncio_detailed,
            id=post_id,
            body=body,
        )

    async def delete_post(self, post_id: UUID) -> None:
        await self._request(delete_post.asyncio_detailed, id=post_id)

    async def get_dashboard(self, campaign_id: UUID | None = None) -> DashboardResponse:
        return await self._request(
            get_dashboard.asyncio_detailed,
            campaign_id=campaign_id if campaign_id is not None else UNSET,
        )

    async def get_post_analytics(self, post_id: UUID) -> PostAnalyticsResponse:
        return await self._request(
            get_post_analytics.asyncio_detailed,
            id=post_id,
        )

    async def fetch_url_analytics(self, url: str) -> PostUrlAnalyticsResponse:
        body = PostUrlAnalyticsRequest(url=url)
        return await self._request(fetch_url_analytics.asyncio_detailed, body=body)
