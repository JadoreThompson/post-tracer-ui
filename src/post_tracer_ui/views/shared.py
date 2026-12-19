"""Building blocks shared by the campaign and post views."""

from __future__ import annotations

from rich.text import Text

from ..format import ago, compact, short_url
from ..models import Dashboard, Metrics
from ..widgets.common import StatCard, Table, numeric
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


def posts_table(view: View, table: Table, posts, *, names: dict[str, str] | None = None) -> None:
    """Fill a posts table. Pass campaign `names` (id -> name) to show a Campaign column."""
    show_campaign = names is not None
    names = names or {}
    chips = view.chips
    cols: list = ["Platform", "Post"] + (["Campaign"] if show_campaign else []) + [
        "Status", numeric("Views"), numeric("Likes"), numeric("24h views"), numeric("48h views"), "Uploaded",
    ]
    table.add_columns(*cols)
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
