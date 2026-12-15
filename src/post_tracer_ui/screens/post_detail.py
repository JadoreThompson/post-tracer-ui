from __future__ import annotations

from uuid import UUID

from post_tracer_api_client.models import PostAnalyticsResponse
from post_tracer_api_client.types import Unset
from rich.text import Text
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.screen import Screen
from textual.widgets import Button, DataTable, Footer, Header, Sparkline, Static

from ..api import ApiError
from ..formatting import (
    METRIC_FIELDS,
    METRIC_LABELS,
    format_compact,
    format_datetime,
    format_delta,
    format_number,
    platform_text,
    short_id,
)
from ..widgets import StatCard, WindowPanel


class PostDetailScreen(Screen):
    """Analytics detail view for a single post."""

    TITLE = "Post Analytics"

    BINDINGS = [
        Binding("escape", "go_back", "Back"),
        Binding("r", "refresh_data", "Refresh"),
    ]

    def __init__(self, post_id: UUID) -> None:
        super().__init__()
        self.post_id = post_id
        self._request_id = 0
        self._analytics: PostAnalyticsResponse | None = None

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        with VerticalScroll(id="detail-scroll"):
            with Horizontal(classes="view-header"):
                yield Button("← Back", id="detail-back", classes="btn")
                yield Static("Post Analytics", classes="view-title")
                with Horizontal(classes="header-actions"):
                    yield Button("Refresh", id="detail-refresh", classes="btn")

            yield Static("Loading post analytics…", id="detail-meta", classes="detail-meta muted")
            yield Static("", id="detail-error", classes="detail-error")

            with Horizontal(id="detail-stats", classes="stats-grid"):
                for field in METRIC_FIELDS:
                    yield StatCard(
                        METRIC_LABELS[field],
                        id=f"detail-stat-{field}",
                    )

            with Horizontal(classes="panels-row"):
                yield WindowPanel("24h Window", id="detail-window-24h")
                yield WindowPanel("48h Window", id="detail-window-48h")

            with Vertical(classes="panel spark-panel"):
                with Horizontal(classes="panel-header"):
                    yield Static("Views Over Time", classes="panel-title")
                    yield Static("", id="detail-spark-summary", classes="muted spark-summary")
                yield Static(
                    "No snapshots captured yet.",
                    id="detail-spark-empty",
                    classes="muted",
                )
                yield Sparkline(
                    [],
                    id="detail-sparkline",
                    min_color="#0ea5e9",
                    max_color="#7dd3fc",
                )

            yield Static("Snapshot Timeline", classes="section-title")
            yield DataTable(
                id="detail-timeline-table",
                cursor_type="row",
                zebra_stripes=True,
            )
        yield Footer()

    def on_mount(self) -> None:
        table = self.query_one("#detail-timeline-table", DataTable)
        table.add_columns(
            "Captured",
            "Views",
            "Likes",
            "Comments",
            "Shares",
            "Saves",
            "Δ Views",
        )
        self.run_worker(self.refresh_data(), group="detail-load", exclusive=True)

    def action_go_back(self) -> None:
        self.app.pop_screen()

    def action_refresh_data(self) -> None:
        self.run_worker(self.refresh_data(), group="detail-load", exclusive=True)

    async def refresh_data(self) -> None:
        self._request_id += 1
        request_id = self._request_id
        api = self.app.api  # type: ignore[attr-defined]
        meta = self.query_one("#detail-meta", Static)
        error_widget = self.query_one("#detail-error", Static)
        meta.update("Loading post analytics…")
        error_widget.update("")

        try:
            analytics = await api.get_post_analytics(self.post_id)
        except ApiError as exc:
            if request_id != self._request_id:
                return
            self.app.set_connected(False)  # type: ignore[attr-defined]
            meta.update(Text("Could not load post analytics.", style="#f87171"))
            error_widget.update(Text(exc.message, style="#f87171"))
            self.app.notify(exc.message, title="Analytics Error", severity="error")
            return

        campaign_name: str | None = None
        try:
            campaign = await api.get_campaign(analytics.campaign_id)
            campaign_name = campaign.name
        except ApiError:
            campaign_name = None

        if request_id != self._request_id:
            return

        self.app.set_connected(True)  # type: ignore[attr-defined]
        self._analytics = analytics
        self._render_analytics(analytics, campaign_name)

    def _render_analytics(
        self,
        analytics: PostAnalyticsResponse,
        campaign_name: str | None,
    ) -> None:
        meta = Text()
        meta.append_text(platform_text(analytics.platform))
        meta.append("  ")
        meta.append(analytics.url, style="bold #e2e8f0")
        meta.append("\n")
        meta.append("Campaign: ", style="#94a3b8")
        meta.append(
            campaign_name
            if campaign_name is not None
            else short_id(analytics.campaign_id),
            style="#e2e8f0",
        )
        meta.append("   ·   Uploaded: ", style="#94a3b8")
        meta.append(format_datetime(analytics.uploaded_at), style="#e2e8f0")
        meta.append("   ·   Post ID: ", style="#94a3b8")
        meta.append(short_id(analytics.post_id), style="#e2e8f0")
        self.query_one("#detail-meta", Static).update(meta)

        timeline = list(analytics.timeline)
        latest = None if isinstance(analytics.latest, Unset) else analytics.latest
        if latest is None and timeline:
            latest = timeline[-1]
        previous = timeline[-2] if len(timeline) >= 2 else None

        for field in METRIC_FIELDS:
            card = self.query_one(f"#detail-stat-{field}", StatCard)
            if latest is None:
                card.set_value("—", "no snapshot")
                continue
            value = getattr(latest, field)
            if previous is not None:
                delta = value - getattr(previous, field)
                if delta >= 0:
                    sub = Text.assemble(
                        "Δ ",
                        format_delta(delta),
                    )
                else:
                    sub = Text.assemble("Δ ", format_delta(delta))
            else:
                sub = Text("no prior snapshot", style="dim")
            card.set_value(format_compact(value), sub)

        self.query_one("#detail-window-24h", WindowPanel).set_window(
            analytics.analytics_24h
        )
        self.query_one("#detail-window-48h", WindowPanel).set_window(
            analytics.analytics_48h
        )

        sparkline = self.query_one("#detail-sparkline", Sparkline)
        spark_empty = self.query_one("#detail-spark-empty", Static)
        spark_summary = self.query_one("#detail-spark-summary", Static)
        if len(timeline) >= 2:
            views = [float(snapshot.views) for snapshot in timeline]
            sparkline.display = True
            sparkline.data = views
            spark_empty.display = False
            spark_summary.update(
                f"{len(timeline)} snapshots  ·  "
                f"{format_number(int(min(views)))} → "
                f"{format_number(int(max(views)))} views"
            )
        else:
            sparkline.display = False
            spark_empty.display = True
            spark_empty.update(
                "Capture at least two snapshots to see a trend."
                if timeline
                else "No snapshots captured yet."
            )
            spark_summary.update(
                f"{len(timeline)} snapshot{'s' if len(timeline) != 1 else ''}"
            )

        table = self.query_one("#detail-timeline-table", DataTable)
        table.clear()
        for index in range(len(timeline) - 1, -1, -1):
            snapshot = timeline[index]
            delta = (
                snapshot.views - timeline[index - 1].views
                if index > 0
                else None
            )
            table.add_row(
                format_datetime(snapshot.captured_at),
                format_number(snapshot.views),
                format_number(snapshot.likes),
                format_number(snapshot.comments),
                format_number(snapshot.shares),
                format_number(snapshot.saves),
                format_delta(delta),
                key=str(snapshot.id),
            )

    async def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "detail-back":
            self.action_go_back()
        elif event.button.id == "detail-refresh":
            self.action_refresh_data()
