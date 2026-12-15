from __future__ import annotations

import asyncio
import unittest

from post_tracer_api_client.models import Platform
from rich.text import Text
from textual.widgets import Button, DataTable, Input, Select, Static

from post_tracer_ui.api import ApiError
from post_tracer_ui.app import PostTracerApp
from post_tracer_ui.screens.modals import (
    CampaignFormModal,
    ConfirmModal,
    HelpModal,
    PostFormModal,
    UrlInspectModal,
)
from post_tracer_ui.screens.post_detail import PostDetailScreen

from tests.fake_api import FakeAPI


def plain(widget: Static) -> str:
    content = widget.content
    if isinstance(content, Text):
        return content.plain
    return str(content)


class UIScreenTests(unittest.IsolatedAsyncioTestCase):
    size = (150, 45)

    async def asyncSetUp(self) -> None:
        asyncio.get_running_loop().set_debug(False)
        self.api = FakeAPI()
        self.app = PostTracerApp(api=self.api, api_url="http://fake.local")
        self.pilot_cm = self.app.run_test(size=self.size)
        self.pilot = await self.pilot_cm.__aenter__()
        await self.settle()

    async def asyncTearDown(self) -> None:
        await self.pilot_cm.__aexit__(None, None, None)

    async def settle(self, rounds: int = 2) -> None:
        for _ in range(rounds):
            await self.pilot.pause()

    async def wait_for(self, predicate, *, timeout: float = 4.0, label: str = "condition") -> None:
        loop = asyncio.get_running_loop()
        deadline = loop.time() + timeout
        while not predicate():
            if loop.time() > deadline:
                screen = self.top_screen()
                detail = f"screen={type(screen).__name__}"
                for selector in ("#campaign-form-error", "#post-form-error"):
                    try:
                        detail += f" {selector}={plain(screen.query_one(selector, Static))!r}"
                    except Exception:
                        pass
                self.fail(f"Timed out waiting for {label} ({detail})")
            await self.pilot.pause()
            await asyncio.sleep(0.01)
        await self.pilot.pause()

    def top_screen(self):
        return self.app.screen

    async def test_dashboard_populates_and_filters(self) -> None:
        screen = self.top_screen()
        summary = plain(screen.query_one("#dash-summary", Static))
        self.assertIn("2 tracked posts", summary)
        self.assertIn("2 with captured metrics", summary)
        table = screen.query_one("#dash-posts-table", DataTable)
        self.assertEqual(table.row_count, 2)
        self.assertEqual(
            str(screen.query_one("#dash-stat-views .stat-value", Static).content),
            "7,900",
        )
        self.assertIn(
            "Connected",
            plain(screen.query_one("#connection-status", Static)),
        )

        campaign_filter = screen.query_one("#dash-campaign-filter", Select)
        options = [value for _, value in campaign_filter._options]
        self.assertIn(str(self.api.campaign_a.id), options)
        campaign_filter.value = str(self.api.campaign_a.id)
        await self.wait_for(
            lambda: self.api.dashboard_campaign_ids[-1] == self.api.campaign_a.id
            and table.row_count == 1,
            label="dashboard campaign filter",
        )

        self.assertEqual(
            self.api.dashboard_campaign_ids[-1],
            self.api.campaign_a.id,
        )
        summary = plain(self.top_screen().query_one("#dash-summary", Static))
        self.assertIn("1 tracked post", summary)
        self.assertEqual(table.row_count, 1)
        self.assertEqual(
            str(
                self.top_screen()
                .query_one("#dash-stat-views .stat-value", Static)
                .content
            ),
            "7,500",
        )

    async def test_help_and_offline_state(self) -> None:
        await self.pilot.press("question_mark")
        await self.settle()
        self.assertIsInstance(self.top_screen(), HelpModal)
        self.assertIn(
            "Refresh the current view",
            self.top_screen().query_one(".help-content", Static).content,
        )
        await self.pilot.press("escape")
        await self.settle()
        self.assertNotIsInstance(self.top_screen(), HelpModal)

        self.api.fail_with = ApiError("API down", status_code=503)
        await self.pilot.press("r")
        await self.wait_for(
            lambda: "Offline"
            in plain(self.top_screen().query_one("#connection-status", Static)),
            label="offline status",
        )
        self.assertIn(
            "API down",
            plain(self.top_screen().query_one("#dash-summary", Static)),
        )

        self.api.fail_with = None
        await self.pilot.press("r")
        await self.wait_for(
            lambda: "Connected"
            in plain(self.top_screen().query_one("#connection-status", Static))
            and "2 tracked posts"
            in plain(self.top_screen().query_one("#dash-summary", Static)),
            label="reconnected status",
        )

    async def test_campaigns_crud_and_search(self) -> None:
        await self.pilot.press("c")
        await self.settle()
        screen = self.top_screen()
        table = screen.query_one("#campaigns-table", DataTable)
        self.assertEqual(table.row_count, 2)
        self.assertIn("2 campaigns", plain(screen.query_one("#campaign-status", Static)))

        await self.pilot.click("#campaign-new")
        await self.wait_for(lambda: isinstance(self.top_screen(), CampaignFormModal), label="new campaign modal")
        modal = self.top_screen()
        await self.pilot.click("#campaign-save")
        await self.wait_for(
            lambda: "Campaign name is required."
            in plain(modal.query_one("#campaign-form-error", Static)),
            label="campaign name error",
        )
        modal.query_one("#campaign-name-input", Input).value = "Spring Push"
        modal.query_one("#campaign-description-input", Input).value = "New season"
        await self.settle()
        await self.pilot.click("#campaign-save")
        await self.wait_for(
            lambda: not isinstance(self.top_screen(), CampaignFormModal)
            and table.row_count == 3,
            label="campaign created",
        )
        self.assertTrue(any(c.name == "Spring Push" for c in self.api.campaigns))

        search = self.top_screen().query_one("#campaign-search", Input)
        search.value = "Launch"
        await asyncio.sleep(0.45)
        await self.wait_for(
            lambda: self.api.list_campaign_names[-1] == "Launch"
            and table.row_count == 1,
            label="campaign search",
        )
        self.assertIn("filtered by", plain(self.top_screen().query_one("#campaign-status", Static)))

        await self.pilot.click("#campaign-edit")
        await self.wait_for(lambda: isinstance(self.top_screen(), CampaignFormModal), label="edit campaign modal")
        edit_modal = self.top_screen()
        edit_modal.query_one("#campaign-name-input", Input).value = "Launch Updated"
        await self.settle()
        await self.pilot.click("#campaign-save")
        await self.wait_for(
            lambda: self.api.campaigns[0].name == "Launch Updated"
            and not isinstance(self.top_screen(), CampaignFormModal),
            label="campaign updated",
        )
        self.assertIn(
            "Launch Updated",
            str(self.top_screen().query_one("#campaigns-table", DataTable).get_row_at(0)),
        )

        await self.pilot.click("#campaign-delete")
        await self.wait_for(lambda: isinstance(self.top_screen(), ConfirmModal), label="delete campaign confirm")
        await self.pilot.click("#confirm-no")
        await self.wait_for(lambda: not isinstance(self.top_screen(), ConfirmModal), label="cancel delete")
        self.assertEqual(table.row_count, 1)
        self.assertEqual(self.api.deleted_campaigns, [])

        await self.pilot.click("#campaign-delete")
        await self.wait_for(lambda: isinstance(self.top_screen(), ConfirmModal), label="delete campaign confirm again")
        await self.pilot.click("#confirm-yes")
        await self.wait_for(
            lambda: table.row_count == 0
            and self.api.deleted_campaigns == [self.api.campaign_a.id],
            label="campaign deleted",
        )

    async def test_posts_filters_inspect_forms_and_delete(self) -> None:
        await self.pilot.press("p")
        await self.settle()
        screen = self.top_screen()
        table = screen.query_one("#posts-table", DataTable)
        self.assertEqual(table.row_count, 2)
        self.assertIn("2 posts", plain(screen.query_one("#posts-status", Static)))

        platform_filter = screen.query_one("#posts-platform-filter", Select)
        platform_filter.value = Platform.YOUTUBE.value
        await self.settle()
        self.assertEqual(table.row_count, 1)
        self.assertIn(
            "platform: YouTube",
            plain(self.top_screen().query_one("#posts-status", Static)),
        )
        platform_filter = self.top_screen().query_one("#posts-platform-filter", Select)
        platform_filter.value = "all"
        await self.settle()
        self.assertEqual(table.row_count, 2)

        campaign_filter = self.top_screen().query_one("#posts-campaign-filter", Select)
        campaign_filter.value = str(self.api.campaign_a.id)
        await self.settle()
        self.assertEqual(table.row_count, 1)
        self.assertIn(
            "campaign: Launch",
            plain(self.top_screen().query_one("#posts-status", Static)),
        )
        campaign_filter = self.top_screen().query_one("#posts-campaign-filter", Select)
        campaign_filter.value = "all"
        await self.settle()
        self.assertEqual(table.row_count, 2)

        # Inspect URL: error path, then success and hand-off to the post form.
        await self.pilot.click("#posts-inspect")
        await self.wait_for(lambda: isinstance(self.top_screen(), UrlInspectModal), label="inspect modal")
        inspect = self.top_screen()
        inspect.query_one("#inspect-url-input", Input).value = "https://example.com/x"
        await self.settle()
        await self.pilot.click("#inspect-fetch")
        await self.wait_for(
            lambda: "Unsupported platform URL"
            in plain(inspect.query_one("#inspect-error", Static)),
            label="inspect error",
        )
        self.assertTrue(inspect.query_one("#inspect-add", Button).disabled)

        valid_url = "https://www.tiktok.com/@demo/video/2002"
        inspect.query_one("#inspect-url-input", Input).value = valid_url
        await self.settle()
        await self.pilot.click("#inspect-fetch")
        await self.wait_for(
            lambda: not inspect.query_one("#inspect-add", Button).disabled,
            label="inspect result",
        )
        await self.pilot.click("#inspect-add")
        await self.wait_for(lambda: isinstance(self.top_screen(), PostFormModal), label="post form from inspect")
        form = self.top_screen()
        self.assertEqual(form.query_one("#post-url-input", Input).value, valid_url)
        await self.pilot.press("escape")
        await self.wait_for(lambda: not isinstance(self.top_screen(), PostFormModal), label="post form close")

        # Create post: validation errors keep the modal open, then success.
        await self.pilot.click("#posts-new")
        await self.wait_for(lambda: isinstance(self.top_screen(), PostFormModal), label="post form open")
        form = self.top_screen()
        await self.pilot.click("#post-save")
        await self.wait_for(
            lambda: "Post URL is required."
            in plain(form.query_one("#post-form-error", Static)),
            label="required URL error",
        )
        form.query_one("#post-url-input", Input).value = (
            "https://www.tiktok.com/@demo/video/fail"
        )
        await self.settle()
        await self.pilot.click("#post-save")
        await self.wait_for(
            lambda: "Social media provider unavailable"
            in plain(form.query_one("#post-form-error", Static)),
            label="provider error",
        )
        form.query_one("#post-url-input", Input).value = (
            "https://www.tiktok.com/@demo/video/3003"
        )
        await self.settle()
        await self.pilot.click("#post-save")
        await self.wait_for(
            lambda: not isinstance(self.top_screen(), PostFormModal)
            and self.api.created_posts == 1,
            label="post created",
        )
        await self.wait_for(
            lambda: self.top_screen().query_one("#posts-table", DataTable).row_count == 3,
            label="posts table refresh",
        )

        # Edit the YouTube post and change its uploaded_at timestamp.
        platform_filter = self.top_screen().query_one("#posts-platform-filter", Select)
        platform_filter.value = Platform.YOUTUBE.value
        await self.wait_for(
            lambda: self.top_screen().query_one("#posts-table", DataTable).row_count == 1,
            label="youtube filter",
        )
        await self.pilot.click("#posts-edit")
        await self.wait_for(lambda: isinstance(self.top_screen(), PostFormModal), label="edit form open")
        edit_form = self.top_screen()
        edit_form.query_one("#post-uploaded-input", Input).value = "2026-12-01T12:00:00"
        await self.settle()
        await self.pilot.click("#post-save")
        await self.wait_for(
            lambda: not isinstance(self.top_screen(), PostFormModal)
            and self.api.post_b.id in self.api.uploaded_overrides,
            label="post updated",
        )
        self.assertEqual(
            self.api.uploaded_overrides[self.api.post_b.id].isoformat(),
            "2026-12-01T12:00:00+00:00",
        )

        await self.wait_for(
            lambda: self.top_screen().query_one("#posts-table", DataTable).row_count == 1,
            label="edited post still listed",
        )
        await self.pilot.click("#posts-delete")
        await self.wait_for(lambda: isinstance(self.top_screen(), ConfirmModal), label="delete confirm")
        await self.pilot.click("#confirm-yes")
        await self.wait_for(
            lambda: self.api.post_b.id in self.api.deleted_posts
            and self.top_screen().query_one("#posts-table", DataTable).row_count == 0,
            label="post deleted",
        )

    async def test_post_detail_and_filtered_navigation(self) -> None:
        await self.pilot.press("p")
        await self.settle()
        await self.pilot.press("enter")
        await self.wait_for(lambda: isinstance(self.top_screen(), PostDetailScreen), label="detail screen open")
        detail = self.top_screen()

        meta = plain(detail.query_one("#detail-meta", Static))
        self.assertIn("TikTok", meta)
        self.assertIn(self.api.post_a.url, meta)
        self.assertIn("Campaign: Launch", meta)
        self.assertEqual(
            str(detail.query_one("#detail-stat-views .stat-value", Static).content),
            "7,500",
        )
        self.assertEqual(
            plain(detail.query_one("#detail-stat-views .stat-sub", Static)),
            "Δ +2,500",
        )
        self.assertIn(
            "Sampled",
            plain(detail.query_one("#detail-window-24h .panel-subtitle", Static)),
        )
        self.assertIn(
            "±",
            plain(detail.query_one("#detail-window-48h .panel-subtitle", Static)),
        )
        sparkline = detail.query_one("#detail-sparkline")
        self.assertTrue(sparkline.display)
        self.assertEqual(sparkline.data, [100.0, 1200.0, 5000.0, 7500.0])
        timeline = detail.query_one("#detail-timeline-table", DataTable)
        self.assertEqual(timeline.row_count, 4)
        self.assertIn("7,500", str(timeline.get_row_at(0)))
        self.assertIn("1,200", str(timeline.get_row_at(2)))

        await self.pilot.press("r")
        await self.settle()
        self.assertIsInstance(self.top_screen(), PostDetailScreen)

        await self.pilot.press("escape")
        await self.wait_for(lambda: not isinstance(self.top_screen(), PostDetailScreen), label="detail closed")

        await self.pilot.press("c")
        await self.wait_for(
            lambda: self.app.query_one("#main-switcher").current == "view-campaigns",
            label="campaigns view",
        )
        await self.pilot.click("#campaign-posts")
        await self.wait_for(
            lambda: self.app.query_one("#main-switcher").current == "view-posts"
            and "campaign: Launch"
            in plain(self.top_screen().query_one("#posts-status", Static)),
            label="filtered posts view",
        )
        self.assertEqual(
            self.top_screen().query_one("#posts-table", DataTable).row_count,
            1,
        )
        self.assertEqual(
            self.top_screen().query_one("#posts-campaign-filter", Select).value,
            str(self.api.campaign_a.id),
        )

        # Single-snapshot post renders a placeholder instead of a sparkline.
        self.app.show_view("posts", campaign_id=self.api.campaign_b.id)
        await self.wait_for(
            lambda: self.top_screen().query_one("#posts-table", DataTable).row_count == 1
            and self.top_screen().query_one("#posts-campaign-filter", Select).value
            == str(self.api.campaign_b.id),
            label="posts filtered to second campaign",
        )
        await self.pilot.press("enter")
        await self.wait_for(lambda: isinstance(self.top_screen(), PostDetailScreen), label="single snapshot detail")
        await self.wait_for(
            lambda: not self.top_screen().query_one("#detail-sparkline").display,
            label="single snapshot rendered",
        )
        single = self.top_screen()
        self.assertFalse(single.query_one("#detail-sparkline").display)
        self.assertIn(
            "Capture at least two snapshots",
            plain(single.query_one("#detail-spark-empty", Static)),
        )
        self.assertIn(
            "No snapshot captured near this window",
            plain(single.query_one("#detail-window-48h .window-content", Static)),
        )


if __name__ == "__main__":
    unittest.main()

