from __future__ import annotations

import json
import unittest
from types import SimpleNamespace
from uuid import UUID

import httpx2
from post_tracer_api_client.models import Platform

from post_tracer_ui.api import ApiError, PostTracerAPI, _extract_error
from post_tracer_ui.config import DEFAULT_API_URL, resolve_api_url


class ConfigTests(unittest.TestCase):
    def test_resolve_api_url(self) -> None:
        import os

        previous = os.environ.pop("POST_TRACER_API_URL", None)
        try:
            self.assertEqual(resolve_api_url(), DEFAULT_API_URL)
            self.assertEqual(
                resolve_api_url("http://example.test:9000/"),
                "http://example.test:9000",
            )
            os.environ["POST_TRACER_API_URL"] = "http://env.test:8000/"
            self.assertEqual(resolve_api_url(), "http://env.test:8000")
            self.assertEqual(
                resolve_api_url("http://cli.test:7000"),
                "http://cli.test:7000",
            )
        finally:
            os.environ.pop("POST_TRACER_API_URL", None)
            if previous is not None:
                os.environ["POST_TRACER_API_URL"] = previous


class ErrorExtractionTests(unittest.TestCase):
    def test_detail_string(self) -> None:
        response = SimpleNamespace(
            status_code=404,
            content=json.dumps({"detail": "Campaign not found"}).encode(),
        )
        self.assertEqual(_extract_error(response), "Campaign not found")

    def test_validation_errors(self) -> None:
        payload = {
            "detail": [
                {
                    "type": "value_error",
                    "loc": ["body", "url"],
                    "msg": "Value error, Unsupported platform URL.",
                }
            ]
        }
        response = SimpleNamespace(
            status_code=422,
            content=json.dumps(payload).encode(),
        )
        self.assertEqual(
            _extract_error(response),
            "url: Value error, Unsupported platform URL.",
        )

    def test_fallback_text(self) -> None:
        response = SimpleNamespace(status_code=500, content=b"boom")
        self.assertEqual(_extract_error(response), "boom")
        empty = SimpleNamespace(status_code=500, content=b"")
        self.assertEqual(_extract_error(empty), "Request failed with status 500")


class ApiWrapperTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self) -> None:
        self.requests: list[tuple[str, str, dict[str, str]]] = []

        def handler(request: httpx2.Request) -> httpx2.Response:
            self.requests.append(
                (
                    request.method,
                    request.url.path,
                    dict(request.url.params),
                )
            )
            if request.method == "GET" and request.url.path == "/api/v1/campaigns/":
                return httpx2.Response(
                    200,
                    json={
                        "page": 1,
                        "size": 100,
                        "data": [],
                        "has_next": False,
                    },
                )
            if (
                request.method == "GET"
                and request.url.path == "/api/v1/posts/analytics/dashboard"
            ):
                return httpx2.Response(
                    200,
                    json={
                        "total_posts": 0,
                        "posts_with_metrics": 0,
                        "totals": {},
                        "metrics_24h": {},
                        "metrics_48h": {},
                        "posts": [],
                    },
                )
            if request.method == "DELETE":
                return httpx2.Response(204)
            if request.method == "POST":
                return httpx2.Response(
                    422,
                    json={
                        "detail": [
                            {
                                "type": "string_too_short",
                                "loc": ["body", "name"],
                                "msg": "String should have at least 1 character",
                            }
                        ]
                    },
                )
            if request.method == "GET" and request.url.path.endswith("/posts/"):
                return httpx2.Response(
                    200,
                    json={"page": 1, "size": 100, "data": [], "has_next": False},
                )
            return httpx2.Response(404, json={"detail": "Not found"})

        async_client = httpx2.AsyncClient(
            base_url="http://test.local",
            transport=httpx2.MockTransport(handler),
        )
        self.api = PostTracerAPI("http://test.local")
        self.api._client.set_async_httpx_client(async_client)
        self.campaign_id = UUID("11111111-1111-1111-1111-111111111111")

    async def asyncTearDown(self) -> None:
        await self.api.close()

    async def test_list_campaigns(self) -> None:
        response = await self.api.list_campaigns(name="Launch")
        self.assertEqual(response.data, [])
        method, path, params = self.requests[-1]
        self.assertEqual((method, path), ("GET", "/api/v1/campaigns/"))
        self.assertEqual(params.get("name"), "Launch")

    async def test_dashboard_campaign_filter(self) -> None:
        await self.api.get_dashboard()
        await self.api.get_dashboard(self.campaign_id)
        self.assertNotIn("campaign_id", self.requests[-2][2])
        self.assertEqual(self.requests[-1][2].get("campaign_id"), str(self.campaign_id))

    async def test_list_posts_filters(self) -> None:
        await self.api.list_posts(campaign_id=self.campaign_id, platform=Platform.TIKTOK)
        params = self.requests[-1][2]
        self.assertEqual(params.get("campaign_id"), str(self.campaign_id))
        self.assertEqual(params.get("platform"), "tiktok")

    async def test_delete_returns_none_for_204(self) -> None:
        result = await self.api.delete_campaign(self.campaign_id)
        self.assertIsNone(result)
        self.assertEqual(self.requests[-1][0], "DELETE")

    async def test_validation_error_raises_api_error(self) -> None:
        with self.assertRaises(ApiError) as context:
            await self.api.create_campaign("")
        self.assertEqual(context.exception.status_code, 422)
        self.assertIn("name:", context.exception.message)


if __name__ == "__main__":
    unittest.main()
