from __future__ import annotations

from uuid import UUID

from post_tracer_api_client.models import CampaignResponse, DashboardResponse, PostMetrics
from post_tracer_api_client.types import UNSET, Unset
from rich.text import Text
from textual.app import ComposeResult
from textual.containers import Horizontal, VerticalScroll
from textual.widgets import Button, DataTable, Select, Static

from ..api import ApiError
from ..formatting import (
    METRIC_LABELS,
    format_compact,
    format_relative,
    platform_text,
    short_id,
    truncate,
)
from ..widgets import MetricsPanel, StatCard


def _metrics_from_unset(value: object) -> PostMetrics | None:
    if isinstance(value, Unset) or value is None:
        return None
    if isinstance(value, PostMetrics):
        return value
    if isinstance(value, dict):
        return PostMetrics.from_dict(value)
    return None


class DashboardView(VerticalScroll):
    """Overview of tracked posts and aggregate metrics."""

    def __init__(self, *, id: str | None = None) -> None:
        super().__init__(id=id)
        self._campaigns: list[CampaignResponse] = []
        self._dashboard: DashboardResponse | None = None
        self._request_id = 0
        self._updating_filter = False

    def compose(self) -> ComposeResult:
        with Horizontal(classes="view-header"):
            yield Static("Dashboard", classes="view-title")
            with Horizontal(classes="header-actions"):
                yield Select(
                    [("All campaigns", "all")],
                    value="all",
                    id="dash-campaign-filter",
                    allow_blank=False,
                )
                yield Button("Refresh", id="dash-refresh", classes="btn")

        with Horizontal(classes="summary-row"):
            yield Static("Loading…", id="dash-summary", classes="summary-text")
            yield Static("", id="dash-updated", classes="muted")

        with Horizontal(id="dash-metrics", classes="stats-grid"):
            for field in METRIC_LABELS:
                yield StatCard(
                    METRIC_LABELS[field],
                    id=f"dash-stat-{field}",
                    classes="stat-card-wide",
                )

        with Horizontal(classes="panels-row"):
            yield MetricsPanel("24h Window Totals", id="dash-panel-24h")
            yield MetricsPanel("48h Window Totals", id="dash-panel-48h")

        yield Static("Tracked Posts", classes="section-title")
        yield Static(
            "Select a post to inspect its timeline and window analytics.",
            id="dash-posts-hint",
            classes="muted",
        )
        yield DataTable(id="dash-posts-table", cursor_type="row", zebra_stripes=True)

    async def on_mount(self) -> None:
        table = self.query_one("#dash-posts-table", DataTable)
        table.add_columns(
            "Platform",
            "Views",
            "Likes",
            "Comments",
            "Shares",
            "Saves",
            "24h Views",
            "48h Views",
            "Uploaded",
            "Campaign",
            "URL",
        )

    async def activate(self) -> None:
        await self.refresh_data()
        if self.is_mounted:
            self.query_one("#dash-posts-table", DataTable).focus()

    def _selected_campaign_id(self) -> UUID | None:
        select = self.query_one("#dash-campaign-filter", Select)
        value = select.value
        if not value or value == "all":
            return None
        try:
            return UUID(str(value))
        except ValueError:
            return None

    async def refresh_data(self) -> None:
        self._request_id += 1
        request_id = self._request_id
        api = self.app.api  # type: ignore[attr-defined]
        campaign_id = self._selected_campaign_id()
        self.query_one("#dash-summary", Static).update("Loading…")

        try:
            campaigns = await api.list_campaigns()
            dashboard = await api.get_dashboard(campaign_id)
        except ApiError as exc:
            if request_id != self._request_id:
                return
            self.app.set_connected(False)
            self.query_one("#dash-summary", Static).update(
                Text(f"Could not load dashboard: {exc.message}", style="#f87171")
            )
            self.app.notify(exc.message, title="Dashboard Error", severity="error")
            return

        if request_id != self._request_id:
            return

        self.app.set_connected(True)
        self._campaigns = campaigns.data
        self._dashboard = dashboard
        self._update_campaign_filter(campaigns.data)
        self._render_dashboard(dashboard, campaigns.data)

    def _update_campaign_filter(self, campaigns: list[CampaignResponse]) -> None:
        select = self.query_one("#dash-campaign-filter", Select)
        current = select.value
        options = [("All campaigns", "all")] + [
            (campaign.name, str(campaign.id)) for campaign in campaigns
        ]
        valid_values = {value for _, value in options}
        new_value = current if current in valid_values else "all"
        self._updating_filter = True
        try:
            with select.prevent(Select.Changed):
                select.set_options(options)
                if select.value != new_value:
                    select.value = new_value
        finally:
            self._updating_filter = False

    def _render_dashboard(
        self,
        dashboard: DashboardResponse,
        campaigns: list[CampaignResponse],
    ) -> None:
        campaign_names = {campaign.id: campaign.name for campaign in campaigns}
        summary = self.query_one("#dash-summary", Static)
        summary.update(
            f"{dashboard.total_posts} tracked "
            f"{'post' if dashboard.total_posts == 1 else 'posts'}  ·  "
            f"{dashboard.posts_with_metrics} with captured metrics"
        )
        self.query_one("#dash-updated", Static).update("Updated just now")

        totals = dashboard.totals
        for field in METRIC_LABELS:
            card = self.query_one(f"#dash-stat-{field}", StatCard)
            raw_value = getattr(totals, field)
            card.set_value(format_compact(raw_value), f"{raw_value:,} total")

        panel_24h = self.query_one("#dash-panel-24h", MetricsPanel)
        panel_48h = self.query_one("#dash-panel-48h", MetricsPanel)
        panel_24h.set_subtitle("Latest snapshots closest to 24h after upload")
        panel_48h.set_subtitle("Latest snapshots closest to 48h after upload")
        panel_24h.set_metrics(_metrics_from_unset(dashboard.metrics_24h))
        panel_48h.set_metrics(_metrics_from_unset(dashboard.metrics_48h))

        table = self.query_one("#dash-posts-table", DataTable)
        table.clear()
        for post in dashboard.posts:
            latest = None if isinstance(post.latest, Unset) else post.latest
            window_24h = post.analytics_24h
            window_48h = post.analytics_48h
            metrics_24h = None
            metrics_48h = None
            if window_24h is not None and not isinstance(window_24h.metrics, Unset):
                metrics_24h = window_24h.metrics
            if window_48h is not None and not isinstance(window_48h.metrics, Unset):
                metrics_48h = window_48h.metrics

            campaign_name = campaign_names.get(post.campaign_id, short_id(post.campaign_id))
            table.add_row(
                platform_text(post.platform),
                format_compact(latest.views) if latest else "—",
                format_compact(latest.likes) if latest else "—",
                format_compact(latest.comments) if latest else "—",
                format_compact(latest.shares) if latest else "—",
                format_compact(latest.saves) if latest else "—",
                format_compact(metrics_24h.views) if metrics_24h else "—",
                format_compact(metrics_48h.views) if metrics_48h else "—",
                format_relative(post.uploaded_at),
                truncate(campaign_name, 18),
                truncate(post.url, 42),
                key=str(post.post_id),
            )

    async def on_select_changed(self, event: Select.Changed) -> None:
        if event.select.id != "dash-campaign-filter" or self._updating_filter:
            return
        await self.refresh_data()

    async def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "dash-refresh":
            await self.refresh_data()

    async def on_data_table_row_selected(
        self, event: DataTable.RowSelected
    ) -> None:
        if event.data_table.id != "dash-posts-table":
            return
        row_key = event.row_key.value
        if not row_key:
            return
        from ..screens.post_detail import PostDetailScreen

        await self.app.push_screen(PostDetailScreen(UUID(row_key)))
