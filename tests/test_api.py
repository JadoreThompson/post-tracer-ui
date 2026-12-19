"""ApiDataSource against a fake HTTP transport shaped like the Post Tracer API."""

import json
import uuid

import httpx2
import pytest

from post_tracer_ui.api import ApiDataSource, normalize_base_url, validate_base_url
from post_tracer_ui.data import ApiUnavailable, DataError
from post_tracer_ui.models import Platform, PostStatus

CAMPAIGN_ID = str(uuid.uuid4())
POST_ID = str(uuid.uuid4())
TS = "2026-12-01T10:00:00Z"


def snapshot(views, at=TS):
    return {"id": str(uuid.uuid4()), "post_id": POST_ID, "captured_at": at,
            "views": views, "likes": views // 10, "comments": 1, "shares": 2, "saves": 3}


def window(hours, views=None):
    w = {"window_hours": hours, "target_at": TS}
    if views is not None:
        m = {"views": views, "likes": 0, "comments": 0, "shares": 0, "saves": 0}
        w |= {"sampled_at": TS, "metrics": m, "delta": m, "error_hours": 0.5}
    return w


SUMMARY = {
    "post_id": POST_ID, "campaign_id": CAMPAIGN_ID, "platform": "tiktok",
    "url": "https://www.tiktok.com/@a/video/1", "status": "not_found", "uploaded_at": TS,
    "latest": snapshot(1200), "analytics_24h": window(24, 900), "analytics_48h": window(48),
}
CAMPAIGN = {"id": CAMPAIGN_ID, "name": "Launch", "description": None, "created_at": TS, "updated_at": TS}


def handler(request: httpx2.Request) -> httpx2.Response:
    path, method = request.url.path, request.method
    if path == "/api/v1/campaigns/" and method == "GET":
        page = int(request.url.params.get("page", 1))
        return httpx2.Response(200, json={"page": page, "size": 100, "data": [CAMPAIGN] if page == 1 else [],
                                          "has_next": page == 1})
    if path == f"/api/v1/campaigns/{CAMPAIGN_ID}":
        return httpx2.Response(200, json=CAMPAIGN)
    if path.startswith("/api/v1/campaigns/"):
        return httpx2.Response(404, json={"detail": "Campaign not found"})
    if path == "/api/v1/posts/analytics/dashboard":
        m = {"views": 1200, "likes": 120, "comments": 1, "shares": 2, "saves": 3}
        return httpx2.Response(200, json={"total_posts": 1, "posts_with_metrics": 1, "totals": m,
                                          "metrics_24h": m, "metrics_48h": m, "posts": [SUMMARY]})
    if path == f"/api/v1/posts/{POST_ID}/analytics":
        body = dict(SUMMARY, timeline=[snapshot(1200, "2026-12-01T13:00:00Z"), snapshot(500)])
        return httpx2.Response(200, json=body)
    if path == "/api/v1/posts/" and method == "POST":
        url = json.loads(request.content)["url"]
        if "example.com" in url:
            return httpx2.Response(422, json={"detail": [
                {"loc": ["body", "url"], "msg": "Value error, Unsupported platform", "type": "value_error"}]})
    return httpx2.Response(500, json={"detail": "boom"})


@pytest.fixture
def api():
    return ApiDataSource("http://api.test/", transport=httpx2.MockTransport(handler))


async def test_lists_campaigns_across_pages(api):
    campaigns = await api.campaigns()
    assert [c.name for c in campaigns] == ["Launch"]
    assert campaigns[0].description is None


async def test_missing_campaign_is_none(api):
    assert await api.campaign(str(uuid.uuid4())) is None


async def test_dashboard_maps_posts_windows_and_status(api):
    dash = await api.dashboard()
    (post,) = dash.posts
    assert post.platform is Platform.TIKTOK and post.status is PostStatus.NOT_FOUND
    assert post.latest.views == 1200
    assert post.window_24h.metrics.views == 900 and post.window_24h.error_hours == 0.5
    assert post.window_48h.metrics is None
    assert dash.status_counts[PostStatus.NOT_FOUND] == 1


async def test_post_detail_timeline_is_sorted_oldest_first(api):
    post = await api.post(POST_ID)
    assert [s.metrics.views for s in post.timeline] == [500, 1200]


async def test_posts_filters_client_side(api):
    assert len(await api.posts(platform=Platform.TIKTOK)) == 1
    assert await api.posts(status=PostStatus.ACTIVE) == []


async def test_validation_errors_are_readable(api):
    with pytest.raises(DataError, match="Unsupported platform"):
        await api.create_post(CAMPAIGN_ID, "https://example.com/x")


async def test_server_errors_carry_detail(api):
    with pytest.raises(DataError, match=r"boom \(500\)"):
        await api.delete_post(POST_ID)


async def test_unreachable_api_raises_api_unavailable():
    def refuse(request):
        raise httpx2.ConnectError("refused", request=request)

    api = ApiDataSource("http://nowhere.test", transport=httpx2.MockTransport(refuse))
    with pytest.raises(ApiUnavailable, match="Can't reach the API at http://nowhere.test"):
        await api.campaigns()


def test_validate_base_url():
    assert validate_base_url("http://localhost:8000") is None
    assert validate_base_url("https://api.example.com/v") is None
    assert validate_base_url("localhost:8000") is not None
    assert validate_base_url("ftp://x") is not None


async def test_malformed_responses_become_data_errors():
    api = ApiDataSource("http://api.test", transport=httpx2.MockTransport(
        lambda r: httpx2.Response(200, json={"unexpected": True})))
    with pytest.raises(DataError, match="Unexpected response"):
        await api.campaigns()


async def test_naive_timestamps_are_treated_as_utc():
    naive = dict(CAMPAIGN, created_at="2026-12-01T10:00:00", updated_at="2026-12-01T10:00:00")
    api = ApiDataSource("http://api.test", transport=httpx2.MockTransport(
        lambda r: httpx2.Response(200, json={"page": 1, "size": 100, "data": [naive], "has_next": False})))
    (campaign,) = await api.campaigns()
    assert campaign.created_at.utcoffset().total_seconds() == 0


async def test_posts_without_status_default_to_active():
    """Servers older than the post-status change omit the field entirely."""
    def legacy(request):
        response = handler(request)
        body = json.loads(response.content)
        for post in body.get("posts", [body]):
            post.pop("status", None)
        return httpx2.Response(response.status_code, json=body)

    api = ApiDataSource("http://api.test", transport=httpx2.MockTransport(legacy))
    dashboard = await api.dashboard()
    assert [p.status for p in dashboard.posts] == [PostStatus.ACTIVE]
    assert (await api.post(POST_ID)).status == PostStatus.ACTIVE


async def test_base_url_may_include_the_api_prefix():
    paths = []

    def record(request):
        paths.append(request.url.path)
        return handler(request)

    api = ApiDataSource("http://api.test/api/v1/", transport=httpx2.MockTransport(record))
    assert [c.name for c in await api.campaigns()] == ["Launch"]
    assert len((await api.dashboard()).posts) == 1
    assert paths and all(p.startswith("/api/v1/") and "/api/v1/api/" not in p for p in paths)
    assert normalize_base_url(" http://h:8888/api/v1/ ") == "http://h:8888"
    assert normalize_base_url("http://h:8888") == "http://h:8888"


async def test_wrong_base_path_is_an_error_not_an_empty_list():
    def fastapi(request):  # unknown routes 404, like the real server
        if request.url.path.startswith("/nope/"):
            return httpx2.Response(404, json={"detail": "Not Found"})
        return handler(request)

    api = ApiDataSource("http://api.test/nope", transport=httpx2.MockTransport(fastapi))
    with pytest.raises(DataError, match="404"):
        await api.campaigns()
    with pytest.raises(DataError, match="404"):
        await api.dashboard()
