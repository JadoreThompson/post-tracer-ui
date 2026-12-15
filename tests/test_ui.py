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
        await self.settle()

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
        await self.settle()
        self.assertIn(
            "Offline",
            plain(self.top_screen().query_one("#connection-status", Static)),
        )
        self.assertIn(
            "API down",
            plain(self.top_screen().query_one("#dash-summary", Static)),
        )

        self.api.fail_with = None
        await self.pilot.press("r")
        await self.settle()
        self.assertIn(
            "Connected",
            plain(self.top_screen().query_one("#connection-status", Static)),
        )
        self.assertIn(
            "2 tracked posts",
            plain(self.top_screen().query_one("#dash-summary", Static)),
        )

    async def test_campaigns_crud_and_search(self) -> None:
        await self.pilot.press("c")
        await self.settle()
        screen = self.top_screen()
        table = screen.query_one("#campaigns-table", DataTable)
        self.assertEqual(table.row_count, 2)
        self.assertIn("2 campaigns", plain(screen.query_one("#campaign-status", Static)))

        await self.pilot.click("#campaign-new")
        await self.settle()
        modal = self.top_screen()
        self.assertIsInstance(modal, CampaignFormModal)
        await self.pilot.click("#campaign-save")
        await self.settle(2)
        self.assertIn(
            "Campaign name is required.",
            plain(modal.query_one("#campaign-form-error", Static)),
        )
        modal.query_one("#campaign-name-input", Input).value = "Spring Push"
        modal.query_one("#campaign-description-input", Input).value = "New season"
        await self.pilot.click("#campaign-save")
        await self.settle(3)
        self.assertNotIsInstance(self.top_screen(), CampaignFormModal)
        self.assertEqual(table.row_count, 3)
        self.assertTrue(any(c.name == "Spring Push" for c in self.api.campaigns))

        search = self.top_screen().query_one("#campaign-search", Input)
        search.value = "Launch"
        await asyncio.sleep(0.45)
        await self.settle()
        self.assertEqual(self.api.list_campaign_names[-1], "Launch")
        self.assertEqual(table.row_count, 1)
        self.assertIn("filtered by", plain(self.top_screen().query_one("#campaign-status", Static)))

        await self.pilot.click("#campaign-edit")
        await self.settle()
        edit_modal = self.top_screen()
        self.assertIsInstance(edit_modal, CampaignFormModal)
        edit_modal.query_one("#campaign-name-input", Input).value = "Launch Updated"
        await self.pilot.click("#campaign-save")
        await self.settle(3)
        self.assertEqual(self.api.campaigns[0].name, "Launch Updated")
        self.assertIn(
            "Launch Updated",
            str(self.top_screen().query_one("#campaigns-table", DataTable).get_row_at(0)),
        )

        await self.pilot.click("#campaign-delete")
        await self.settle()
        confirm = self.top_screen()
        self.assertIsInstance(confirm, ConfirmModal)
        await self.pilot.click("#confirm-no")
        await self.settle()
        self.assertEqual(table.row_count, 1)
        self.assertEqual(self.api.deleted_campaigns, [])

        await self.pilot.click("#campaign-delete")
        await self.settle()
        await self.pilot.click("#confirm-yes")
        await self.settle(3)
        self.assertEqual(table.row_count, 0)
        self.assertEqual(self.api.deleted_campaigns, [self.api.campaign_a.id])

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
        await self.settle()
        inspect = self.top_screen()
        self.assertIsInstance(inspect, UrlInspectModal)
        inspect.query_one("#inspect-url-input", Input).value = "https://example.com/x"
        await self.pilot.click("#inspect-fetch")
        await self.settle()
        self.assertIn(
            "Unsupported platform URL",
            plain(inspect.query_one("#inspect-error", Static)),
        )
        self.assertTrue(inspect.query_one("#inspect-add", Button).disabled)

        valid_url = "https://www.tiktok.com/@demo/video/2002"
        inspect.query_one("#inspect-url-input", Input).value = valid_url
        await self.pilot.click("#inspect-fetch")
        await self.settle()
        self.assertFalse(inspect.query_one("#inspect-add", Button).disabled)
        await self.pilot.click("#inspect-add")
        await self.settle(3)
        form = self.top_screen()
        self.assertIsInstance(form, PostFormModal)
        self.assertEqual(form.query_one("#post-url-input", Input).value, valid_url)
        await self.pilot.press("escape")
        await self.settle()

        # Create post: validation errors keep the modal open, then success.
        await self.pilot.click("#posts-new")
        await self.settle()
        form = self.top_screen()
        self.assertIsInstance(form, PostFormModal)
        await self.pilot.click("#post-save")
        await self.settle(2)
        self.assertIn(
            "Post URL is required.",
            plain(form.query_one("#post-form-error", Static)),
        )
        form.query_one("#post-url-input", Input).value = (
            "https://www.tiktok.com/@demo/video/fail"
        )
        await self.pilot.click("#post-save")
        await self.settle()
        self.assertIn(
            "Social media provider unavailable",
            plain(form.query_one("#post-form-error", Static)),
        )
        form.query_one("#post-url-input", Input).value = (
            "https://www.tiktok.com/@demo/video/3003"
        )
        await self.pilot.click("#post-save")
        await self.settle(3)
        self.assertNotIsInstance(self.top_screen(), PostFormModal)
        self.assertEqual(self.api.created_posts, 1)
        self.assertEqual(
            self.top_screen().query_one("#posts-table", DataTable).row_count,
            3,
        )

        # Edit the YouTube post and change its uploaded_at timestamp.
        platform_filter = self.top_screen().query_one("#posts-platform-filter", Select)
        platform_filter.value = Platform.YOUTUBE.value
        await self.settle()
        await self.pilot.click("#posts-edit")
        await self.settle()
        edit_form = self.top_screen()
        self.assertIsInstance(edit_form, PostFormModal)
        edit_form.query_one("#post-uploaded-input", Input).value = "2026-12-01T12:00:00"
        await self.pilot.click("#post-save")
        await self.settle(3)
        self.assertNotIsInstance(self.top_screen(), PostFormModal)
        self.assertIn(self.api.post_b.id, self.api.uploaded_overrides)
        self.assertEqual(
            self.api.uploaded_overrides[self.api.post_b.id].isoformat(),
            "2026-12-01T12:00:00+00:00",
        )

        await self.pilot.click("#posts-delete")
        await self.settle()
        self.assertIsInstance(self.top_screen(), ConfirmModal)
        await self.pilot.click("#confirm-yes")
        await self.settle(3)
        self.assertEqual(
            self.top_screen().query_one("#posts-table", DataTable).row_count,
            0,
        )
        self.assertIn(self.api.post_b.id, self.api.deleted_posts)

    async def test_post_detail_and_filtered_navigation(self) -> None:
        await self.pilot.press("p")
        await self.settle()
        await self.pilot.press("enter")
        await self.settle(3)
        detail = self.top_screen()
        self.assertIsInstance(detail, PostDetailScreen)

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
        await self.settle()
        self.assertNotIsInstance(self.top_screen(), PostDetailScreen)

        await self.pilot.press("c")
        await self.settle()
        await self.pilot.click("#campaign-posts")
        await self.settle(3)
        self.assertIn(
            "campaign: Launch",
            plain(self.top_screen().query_one("#posts-status", Static)),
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
        await self.settle(3)
        await self.pilot.press("enter")
        await self.settle(3)
        single = self.top_screen()
        self.assertIsInstance(single, PostDetailScreen)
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

