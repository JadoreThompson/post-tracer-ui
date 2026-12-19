from __future__ import annotations

from rich.text import Text
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal
from textual.widgets import Static

from ..format import ago, compact, short_url
from ..models import Dashboard, Metrics, Platform, PostStatus
from ..widgets.common import SectionTitle, StatCard, Table
from .base import View


def metric_cards(chips, dash: Dashboard) -> list[StatCard]:
    muted = chips.palette.hex("muted")

    def sub(field: str) -> Text:
        return Text.assemble(
            ("24h ", muted), compact(getattr(dash.metrics_24h, field)),
            ("  48h ", muted), compact(getattr(dash.metrics_48h, field)),
        )

    posts_sub = chips.join(chips.pill(f"{dash.posts_with_metrics} with metrics", "info"))
    cards = [StatCard("Posts", str(dash.total_posts), posts_sub)]
    for field in Metrics.FIELDS:
        cards.append(StatCard(field, compact(getattr(dash.totals, field)), sub(field)))
    return cards


def status_strip(chips, dash: Dashboard) -> Text:
    parts = [chips.status(s) + Text(f" {dash.status_counts.get(s, 0)}") for s in PostStatus]
    return Text("   ").join(parts)


def platform_strip(chips, dash: Dashboard) -> Text:
    parts = [chips.platform(p) + Text(f" {n}") for p, n in dash.platform_counts.most_common()]
    return Text("   ").join(parts) if parts else Text("—")


def posts_table(view: View, table: Table, posts, *, show_campaign: bool = True) -> None:
    chips = view.chips
    cols = ["Platform", "Post"] + (["Campaign"] if show_campaign else []) + [
        "Status", "Views", "Likes", "24h views", "48h views", "Uploaded",
    ]
    table.add_columns(*cols)
    names = {c.id: c.name for c in view.data.campaigns()}
    for p in posts:
        latest = p.latest or Metrics()
        w24 = p.window_24h.metrics.views if p.window_24h and p.window_24h.metrics else None
        w48 = p.window_48h.metrics.views if p.window_48h and p.window_48h.metrics else None
        row = [chips.platform(p.platform), short_url(p.url, 34)]
        if show_campaign:
            row.append(names.get(p.campaign_id, "—"))
        row += [
            chips.status(p.status),
            Text(compact(latest.views) if p.latest else "—", justify="right"),
            Text(compact(latest.likes) if p.latest else "—", justify="right"),
            Text(compact(w24), justify="right"),
            Text(compact(w48), justify="right"),
            Text(ago(p.uploaded_at), style="dim"),
        ]
        table.add_row(*row, key=p.id)


class DashboardView(View):
    title = "Dashboard"

    DEFAULT_CSS = """
    DashboardView .cards { height: 5; margin-top: 1; }
    DashboardView .strip { height: 1; margin-top: 1; }
    """

    BINDINGS = [Binding("enter", "open", "Open post", show=False)]

    def compose(self) -> ComposeResult:
        dash = self.data.dashboard()
        yield SectionTitle("Overview", self.chips.badge("all campaigns", "muted"))
        with Horizontal(classes="cards"):
            yield from metric_cards(self.chips, dash)
        yield SectionTitle("Health")
        yield _Strip(Text("Status    ", style="dim") + status_strip(self.chips, dash), classes="strip")
        yield _Strip(Text("Platforms ", style="dim") + platform_strip(self.chips, dash), classes="strip")
        yield SectionTitle("Top posts", self.chips.count(len(dash.posts), "muted"))
        table = Table(id="posts")
        posts_table(self, table, dash.posts)
        yield table

    def hints(self):
        return [("enter", "open post"), ("1-4", "switch view")]

    def action_open(self) -> None:
        table = self.query_one("#posts", Table)
        if table.row_count:
            self.app.open_post(table.coordinate_to_cell_key(table.cursor_coordinate).row_key.value)

    def on_data_table_row_selected(self, event: Table.RowSelected) -> None:
        self.app.open_post(event.row_key.value)


class _Strip(Static):
    pass
