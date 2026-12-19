from __future__ import annotations

from rich.table import Table as RichTable
from rich.text import Text
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.widgets import Static

from ..commands import Command
from ..format import ago, compact, signed, stamp
from ..models import Metrics, Platform, PostStatus, Window
from ..screens.select import SelectOption, SelectDialog
from ..widgets.charts import ViewsChart
from ..widgets.chips import ICONS, STATUS_TONE
from ..widgets.common import SectionTitle, StatCard, Table, numeric
from .base import View
from .shared import posts_table


class PostsView(View):
    title = "Posts"

    DEFAULT_CSS = """
    PostsView #filters { height: 1; margin-top: 1; }
    """

    BINDINGS = [
        Binding("a", "add", "Add post", show=False),
        Binding("p", "filter_platform", "Platform", show=False),
        Binding("s", "filter_status", "Status", show=False),
        Binding("c", "filter_campaign", "Campaign", show=False),
        Binding("x", "clear", "Clear filters", show=False),
    ]

    def __init__(self, campaign_id: str | None = None, platform: Platform | None = None,
                 status: PostStatus | None = None) -> None:
        super().__init__()
        self.campaign_id, self.platform, self.status = campaign_id, platform, status
        self.items = []
        self.campaigns = []

    async def fetch(self) -> None:
        self.campaigns = await self.data.campaigns()
        self.items = await self.data.posts(self.campaign_id, self.platform, self.status)

    def compose_view(self) -> ComposeResult:
        posts = self.items
        yield SectionTitle("Posts", self.chips.count(len(posts), "muted"))
        yield Static(self._filters_text(), id="filters")
        table = Table(id="posts")
        posts_table(self, table, posts, names={c.id: c.name for c in self.campaigns})
        yield table
        if not posts:
            yield Static("No posts match these filters. Press x to clear them.", classes="empty")

    def _filters_text(self) -> Text:
        chips = self.chips
        parts: list[Text] = []
        if self.campaign_id and (c := next((c for c in self.campaigns if c.id == self.campaign_id), None)):
            parts.append(chips.pill(f"Campaign: {c.name}", "primary", icon=ICONS["diamond"]))
        if self.platform:
            parts.append(chips.pill(f"Platform: {self.platform.label}", self.platform.value))
        if self.status:
            parts.append(chips.pill(f"Status: {self.status.label}", STATUS_TONE[self.status], icon=ICONS["dot"]))
        muted = self.app.palette.hex("muted")
        text = Text("Filters ", style=muted)
        if not parts:
            return text + Text("none · press p, s or c to filter", style=muted)
        return text + chips.join(*parts) + Text(" · x to clear", style=muted)

    def hints(self):
        return [("enter", "open"), ("a", "add"), ("p", "platform"), ("s", "status"), ("c", "campaign"), ("x", "clear")]

    def commands(self) -> list[Command]:
        cmds = [
            Command("post.add", "Add post", "Post", self.action_add, "a"),
            Command("filter.platform", "Filter by platform…", "Filter", self.action_filter_platform, "p"),
            Command("filter.status", "Filter by status…", "Filter", self.action_filter_status, "s"),
            Command("filter.campaign", "Filter by campaign…", "Filter", self.action_filter_campaign, "c"),
        ]
        if self.campaign_id or self.platform or self.status:
            cmds.append(Command("filter.clear", "Clear filters", "Filter", self.action_clear, "x"))
        return cmds

    def _set(self, **changes) -> None:
        for key, value in changes.items():
            setattr(self, key, value)
        self.refetch()

    def _pick(self, title: str, options, attr: str) -> None:
        def done(value) -> None:
            if value is not None:
                self._set(**{attr: None if value == "*" else value})

        self.app.push_screen(SelectDialog(title, options), done)

    def action_filter_platform(self) -> None:
        opts = [SelectOption("Any platform", "*", current=self.platform is None)] + [
            SelectOption(p.label, p, current=p == self.platform) for p in Platform
        ]
        self._pick("Filter by platform", opts, "platform")

    def action_filter_status(self) -> None:
        opts = [SelectOption("Any status", "*", current=self.status is None)] + [
            SelectOption(s.label, s, current=s == self.status) for s in PostStatus
        ]
        self._pick("Filter by status", opts, "status")

    def action_filter_campaign(self) -> None:
        opts = [SelectOption("Any campaign", "*", current=self.campaign_id is None)] + [
            SelectOption(c.name, c.id, description=c.description or "", current=c.id == self.campaign_id)
            for c in self.campaigns
        ]
        self._pick("Filter by campaign", opts, "campaign_id")

    def action_clear(self) -> None:
        self._set(campaign_id=None, platform=None, status=None)

    def action_add(self) -> None:
        self.app.add_post(self.campaign_id)

    def on_data_table_row_selected(self, event: Table.RowSelected) -> None:
        self.app.open_post(event.row_key.value)


class WindowCard(Vertical):
    """24h / 48h analytics window: status chips, timing, then aligned metrics."""

    DEFAULT_CSS = """
    WindowCard { width: 1fr; height: auto; background: $surface; padding: 1 2; margin-right: 1; }
    WindowCard:last-of-type { margin-right: 0; }
    WindowCard .head { height: 1; }
    WindowCard .body { height: auto; margin-top: 1; }
    """

    def __init__(self, window: Window | None, hours: int) -> None:
        super().__init__()
        self.window, self.hours = window, hours

    def compose(self) -> ComposeResult:
        chips, w = self.app.chips, self.window
        sampled = w is not None and w.metrics is not None
        parts = [
            chips.badge(f"{self.hours}h window", "primary"),
            chips.pill("sampled", "success", icon=ICONS["check"]) if sampled
            else chips.pill("pending", "warning", icon=ICONS["ring"]),
        ]
        if sampled and w.error_hours is not None:
            err = abs(w.error_hours)
            tone = "success" if err <= 1 else "warning" if err <= 3 else "error"
            parts.append(chips.pill(f"±{err:g}h", tone))
        yield Static(chips.join(*parts), classes="head")
        yield Static(self._body(), classes="body")

    def _body(self) -> RichTable:
        chips, w = self.app.chips, self.window
        sampled = w is not None and w.metrics is not None
        muted = chips.palette.hex("muted")
        grid = RichTable.grid(padding=(0, 2))
        grid.add_column(width=9, no_wrap=True)          # label
        grid.add_column(justify="right", no_wrap=True)  # value
        grid.add_column(no_wrap=True)                   # delta chip
        grid.add_row(Text("target", style=muted), Text(stamp(w.target_at) if w else "—"), "")
        grid.add_row(Text("sampled", style=muted), Text(stamp(w.sampled_at) if w else "—"), "")
        grid.add_row("", "", "")
        for field in Metrics.FIELDS:
            value = getattr(w.metrics, field) if sampled else None
            delta = getattr(w.delta, field) if sampled and w.delta else None
            grid.add_row(Text(field, style=muted), Text(compact(value), style="bold"), chips.delta(delta, compact))
        return grid


class PostDetailView(View):
    title = "Post"

    DEFAULT_CSS = """
    PostDetailView #meta { height: 1; margin-top: 1; }
    PostDetailView #url { height: 1; color: $pt-muted; }
    PostDetailView .cards { height: auto; margin-top: 1; }
    PostDetailView .windows { height: auto; margin-top: 1; }
    """

    BINDINGS = [
        Binding("o", "open_url", "Open in browser", show=False),
        Binding("y", "copy_url", "Copy URL", show=False),
        Binding("c", "campaign", "Campaign", show=False),
        Binding("d", "delete", "Delete", show=False),
    ]

    def __init__(self, post_id: str) -> None:
        super().__init__()
        self.post_id = post_id
        self.post = None
        self.campaign = None

    async def fetch(self) -> None:
        self.post = await self.data.post(self.post_id)
        self.campaign = await self.data.campaign(self.post.campaign_id) if self.post else None

    def crumbs(self) -> list[str]:
        p, c = self.post, self.campaign
        return ["Posts", c.name if c else "…", p.platform.label + " post" if p else "…"]

    def compose_view(self) -> ComposeResult:
        p, chips = self.post, self.chips
        if p is None:
            yield Static("Post no longer exists.", classes="empty")
            return
        campaign = self.campaign
        yield Static(
            chips.join(
                chips.platform(p.platform),
                chips.status(p.status),
                chips.pill(campaign.name if campaign else "—", "primary", icon=ICONS["diamond"]),
                Text(f" uploaded {ago(p.uploaded_at)} · {stamp(p.uploaded_at)}", style=chips.palette.hex("muted")),
            ),
            id="meta",
        )
        yield Static(p.url, id="url")
        latest, timeline = p.latest, p.timeline
        prev = timeline[-2].metrics if len(timeline) > 1 else None
        with Horizontal(classes="cards"):
            for field in Metrics.FIELDS:
                value = getattr(latest, field) if latest else None
                change = getattr(latest, field) - getattr(prev, field) if latest and prev else None
                rows = [("last poll", chips.delta(change, compact))] if change is not None else [("last poll", "—")]
                yield StatCard(field, compact(value), rows)
        with Horizontal(classes="windows"):
            yield WindowCard(p.window_24h, 24)
            yield WindowCard(p.window_48h, 48)
        yield SectionTitle("Views over time", chips.count(len(timeline), "muted"))
        if timeline:
            yield ViewsChart(p, id="views-chart")
        else:
            yield Static("No snapshots captured yet.", classes="empty")
        yield SectionTitle("Snapshots")
        table = Table(id="timeline")
        table.add_columns(
            "Captured", numeric("Views"), numeric("Δ views"), numeric("Likes"),
            numeric("Comments"), numeric("Shares"), numeric("Saves"),
        )
        muted = self.app.palette.hex("muted")
        rows = list(reversed(timeline))
        success = self.app.palette.hex("success")
        for i, snap in enumerate(rows):
            m = snap.metrics
            older = rows[i + 1].metrics.views if i + 1 < len(rows) else None
            d = m.views - older if older is not None else None
            table.add_row(
                Text(stamp(snap.captured_at), style=muted),
                Text(compact(m.views), justify="right"),
                Text(signed(d), style=success if d else muted, justify="right"),
                *(Text(compact(getattr(m, f)), justify="right") for f in Metrics.FIELDS[1:]),
            )
        yield table

    def hints(self):
        return [("o", "open"), ("y", "copy url"), ("c", "campaign"), ("d", "delete"), ("esc", "back")]

    def commands(self) -> list[Command]:
        return [
            Command("post.open_url", "Open post in browser", "Post", self.action_open_url, "o"),
            Command("post.copy_url", "Copy post URL", "Post", self.action_copy_url, "y"),
            Command("post.campaign", "Go to campaign", "Post", self.action_campaign, "c"),
            Command("post.delete", "Delete post", "Post", self.action_delete, "d"),
        ]

    def action_open_url(self) -> None:
        if p := self.post:
            self.app.open_url(p.url)

    def action_copy_url(self) -> None:
        if p := self.post:
            self.app.copy_to_clipboard(p.url)
            self.app.notify("URL copied to clipboard")

    def action_campaign(self) -> None:
        if p := self.post:
            self.app.open_campaign(p.campaign_id)

    def action_delete(self) -> None:
        self.app.delete_post(self.post_id)
