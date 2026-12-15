from __future__ import annotations

from post_tracer_api_client.models import PostMetrics, WindowAnalytics
from post_tracer_api_client.types import Unset
from rich.console import RenderableType
from rich.table import Table
from rich.text import Text
from textual.app import ComposeResult
from textual.containers import Vertical
from textual.widgets import Static

from .formatting import (
    METRIC_FIELDS,
    METRIC_LABELS,
    format_datetime,
    format_delta,
    format_number,
)


class StatCard(Vertical):
    """A compact metric card showing a value and an optional sub-line."""

    def __init__(
        self,
        label: str,
        *,
        id: str | None = None,
        classes: str = "",
    ) -> None:
        combined_classes = f"stat-card {classes}".strip()
        super().__init__(id=id, classes=combined_classes)
        self._label = label

    def compose(self) -> ComposeResult:
        yield Static(self._label, classes="stat-label")
        yield Static("—", classes="stat-value")
        yield Static("", classes="stat-sub")

    def set_value(
        self,
        value: RenderableType,
        sub: RenderableType | None = None,
    ) -> None:
        self.query_one(".stat-value", Static).update(value)
        sub_widget = self.query_one(".stat-sub", Static)
        if sub is None:
            sub_widget.display = False
        else:
            sub_widget.display = True
            sub_widget.update(sub)


def render_metrics_table(
    metrics: PostMetrics | None,
    delta: PostMetrics | None = None,
) -> RenderableType:
    if metrics is None:
        return Text("No snapshot captured near this window", style="dim italic")

    table = Table.grid(padding=(0, 2))
    table.add_column(style="#94a3b8")
    table.add_column(justify="right", style="bold #e2e8f0")
    if delta is not None:
        table.add_column(justify="right")

    for field in METRIC_FIELDS:
        row = [
            METRIC_LABELS[field],
            format_number(getattr(metrics, field)),
        ]
        if delta is not None:
            row.append(format_delta(getattr(delta, field)))
        table.add_row(*row)
    return table


class MetricsPanel(Vertical):
    """Panel showing a summary of metrics for a dashboard window."""

    def __init__(
        self,
        title: str,
        *,
        id: str | None = None,
    ) -> None:
        super().__init__(id=id, classes="panel window-panel")
        self._title = title

    def compose(self) -> ComposeResult:
        yield Static(self._title, classes="panel-title")
        yield Static("", classes="panel-subtitle muted")
        yield Static("Waiting for data…", classes="window-content")

    def set_subtitle(self, subtitle: RenderableType) -> None:
        self.query_one(".panel-subtitle", Static).update(subtitle)

    def set_metrics(self, metrics: PostMetrics | None) -> None:
        content = self.query_one(".window-content", Static)
        content.update(render_metrics_table(metrics))
        content.set_class(metrics is None, "muted")


class WindowPanel(Vertical):
    """Panel showing a 24h/48h analytics window for a post."""

    def __init__(
        self,
        title: str,
        *,
        id: str | None = None,
    ) -> None:
        super().__init__(id=id, classes="panel window-panel")
        self._title = title

    def compose(self) -> ComposeResult:
        yield Static(self._title, classes="panel-title")
        yield Static("", classes="panel-subtitle muted")
        yield Static("Waiting for data…", classes="window-content")

    def set_window(self, window: WindowAnalytics | None) -> None:
        subtitle = self.query_one(".panel-subtitle", Static)
        content = self.query_one(".window-content", Static)

        if window is None:
            subtitle.update("")
            content.update(render_metrics_table(None))
            content.set_class(True, "muted")
            return

        metrics = None if isinstance(window.metrics, Unset) else window.metrics
        delta = None if isinstance(window.delta, Unset) else window.delta

        parts: list[str] = []
        if window.sampled_at is not None and not isinstance(window.sampled_at, Unset):
            parts.append(f"Sampled {format_datetime(window.sampled_at)}")
            if window.error_hours is not None and not isinstance(
                window.error_hours, Unset
            ):
                parts.append(f"±{window.error_hours:.1f}h from target")
        subtitle.update("  ·  ".join(parts) if parts else "No sample recorded")
        content.update(render_metrics_table(metrics, delta))
        content.set_class(metrics is None, "muted")

    def set_error(self, message: str) -> None:
        self.query_one(".panel-subtitle", Static).update("")
        content = self.query_one(".window-content", Static)
        content.update(Text(message, style="#f87171"))
        content.set_class(False, "muted")
