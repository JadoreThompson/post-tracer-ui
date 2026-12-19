from __future__ import annotations

from rich.table import Table as RichTable
from rich.text import Text
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal
from textual.widgets import Static

from ..format import ago, compact, short_url
from ..models import Dashboard, Metrics, PostStatus
from ..widgets.chips import ICONS, STATUS_TONE
from ..widgets.common import SectionTitle, StatCard, Table, numeric
from .base import View


def metric_cards(chips, dash: Dashboard) -> list[StatCard]:
    cards = [
        StatCard(
            "Posts",
            str(dash.total_posts),
            [("with metrics", str(dash.posts_with_metrics)),
             ("no metrics", str(dash.total_posts - dash.posts_with_metrics))],
        )
    ]
    for field in Metrics.FIELDS:
        cards.append(
            StatCard(
                field,
                compact(getattr(dash.totals, field)),
                [("24h", compact(getattr(dash.metrics_24h, field))),
                 ("48h", compact(getattr(dash.metrics_48h, field)))],
            )
        )
    return cards


def legend_grid(chips, rows: list[tuple[str, list[Text]]]) -> RichTable:
    """Label column + chip row, so every strip starts at the same column."""
    grid = RichTable.grid(padding=(0, 2))
    grid.add_column(width=10, no_wrap=True)
    grid.add_column()
    for label, items in rows:
        grid.add_row(Text(label, style=chips.palette.hex("muted")), chips.join(*items) if items else Text("—"))
    return grid


def status_chips(chips, dash: Dashboard) -> list[Text]:
    return [
        chips.pill(f"{s.label} {dash.status_counts.get(s, 0)}", STATUS_TONE[s], icon=ICONS["dot"])
        for s in PostStatus
    ]


def platform_chips(chips, dash: Dashboard) -> list[Text]:
    return [chips.pill(f"{p.label} {n}", p.value) for p, n in dash.platform_counts.most_common()]


def posts_table(view: View, table: Table, posts, *, show_campaign: bool = True) -> None:
    chips = view.chips
    cols: list = ["Platform", "Post"] + (["Campaign"] if show_campaign else []) + [
        "Status", numeric("Views"), numeric("Likes"), numeric("24h views"), numeric("48h views"), "Uploaded",
    ]
    table.add_columns(*cols)
    names = {c.id: c.name for c in view.data.campaigns()}
    muted = chips.palette.hex("muted")
    for p in posts:
        latest = p.latest
        w24 = p.window_24h.metrics.views if p.window_24h and p.window_24h.metrics else None
        w48 = p.window_48h.metrics.views if p.window_48h and p.window_48h.metrics else None
        row = [chips.platform(p.platform), short_url(p.url, 30)]
        if show_campaign:
            row.append(names.get(p.campaign_id, "—"))
        row += [
            chips.status(p.status),
            Text(compact(latest.views if latest else None), justify="right"),
            Text(compact(latest.likes if latest else None), justify="right"),
            Text(compact(w24), justify="right"),
            Text(compact(w48), justify="right"),
            Text(ago(p.uploaded_at), style=muted),
        ]
        table.add_row(*row, key=p.id)


class DashboardView(View):
    title = "Dashboard"

    DEFAULT_CSS = """
    DashboardView .cards { height: auto; margin-top: 1; }
    """

    BINDINGS = [Binding("enter", "open", "Open post", show=False)]

    def compose(self) -> ComposeResult:
        dash = self.data.dashboard()
        yield SectionTitle("Overview", self.chips.badge("all campaigns", "muted"))
        with Horizontal(classes="cards"):
            yield from metric_cards(self.chips, dash)
        yield SectionTitle("Health")
        yield Static(
            legend_grid(self.chips, [("Status", status_chips(self.chips, dash)),
                                     ("Platforms", platform_chips(self.chips, dash))]),
            classes="lead",
        )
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
