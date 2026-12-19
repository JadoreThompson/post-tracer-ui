from __future__ import annotations

from rich.text import Text
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.widgets import Sparkline, Static

from ..commands import Command
from ..format import ago, compact, signed, stamp
from ..models import Metrics, Platform, PostStatus, Window
from ..screens.select import SelectOption, SelectDialog
from ..widgets.common import SectionTitle, StatCard, Table
from .base import View
from .dashboard import posts_table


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

    def compose(self) -> ComposeResult:
        posts = self.data.posts(self.campaign_id, self.platform, self.status)
        yield SectionTitle("Posts", self.chips.count(len(posts), "muted"))
        yield Static(self._filters_text(), id="filters")
        table = Table(id="posts")
        posts_table(self, table, posts)
        yield table
        if not posts:
            yield Static("No posts match these filters. Press x to clear them.", classes="empty")

    def _filters_text(self) -> Text:
        chips = self.chips
        parts: list[Text] = []
        if self.campaign_id and (c := self.data.campaign(self.campaign_id)):
            parts.append(chips.pill(f"Campaign: {c.name}", "primary", icon="◆"))
        if self.platform:
            parts.append(chips.pill(f"Platform: {self.platform.label}", self.platform.value))
        if self.status:
            parts.append(chips.pill(f"Status: {self.status.label}", "success" if self.status is PostStatus.ACTIVE else "warning" if self.status is PostStatus.NOT_FOUND else "error"))
        text = Text("Filters  ", style="dim")
        if not parts:
            return text + Text("none — press p, s or c to filter", style="dim italic")
        return text + Text(" ").join(parts) + Text("   x clear", style="dim")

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

    async def _set(self, **changes) -> None:
        for key, value in changes.items():
            setattr(self, key, value)
        await self.reload()

    def _pick(self, title: str, options, attr: str) -> None:
        async def done(value) -> None:
            if value is not None:
                await self._set(**{attr: None if value == "*" else value})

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
            for c in self.data.campaigns()
        ]
        self._pick("Filter by campaign", opts, "campaign_id")

    async def action_clear(self) -> None:
        await self._set(campaign_id=None, platform=None, status=None)

    def action_add(self) -> None:
        self.app.add_post(self.campaign_id)

    def on_data_table_row_selected(self, event: Table.RowSelected) -> None:
        self.app.open_post(event.row_key.value)


class WindowCard(Vertical):
    DEFAULT_CSS = """
    WindowCard { width: 1fr; height: auto; background: $surface; padding: 0 1 1 1; margin-right: 1; }
    WindowCard:last-of-type { margin-right: 0; }
    WindowCard .head { height: 1; margin-top: 1; }
    WindowCard .line { height: 1; }
    """

    def __init__(self, window: Window | None, hours: int) -> None:
        super().__init__()
        self.window, self.hours = window, hours

    def compose(self) -> ComposeResult:
        chips, w = self.app.chips, self.window
        sampled = w is not None and w.metrics is not None
        head = chips.join(
            chips.badge(f"{self.hours}h window", "primary"),
            chips.pill("sampled", "success", icon="✓") if sampled else chips.pill("pending", "warning", icon="…"),
        )
        if sampled and w.error_hours is not None:
            tone = "success" if abs(w.error_hours) <= 1 else "warning" if abs(w.error_hours) <= 3 else "error"
            head = chips.join(head, chips.pill(f"±{abs(w.error_hours):g}h", tone))
        yield Static(head, classes="head")
        yield Static(Text(f"target   {stamp(w.target_at) if w else '—'}", style="dim"), classes="line")
        yield Static(Text(f"sampled  {stamp(w.sampled_at) if w else '—'}", style="dim"), classes="line")
        for field in Metrics.FIELDS:
            value = getattr(w.metrics, field) if sampled else None
            delta = getattr(w.delta, field) if sampled and w.delta else None
            line = Text(f"{field:<9}", style="dim") + Text(f"{compact(value):>8}  ")
            yield Static(line + chips.delta(delta, compact), classes="line")


class PostDetailView(View):
    title = "Post"

    DEFAULT_CSS = """
    PostDetailView #meta { height: 1; margin-top: 1; }
    PostDetailView #url { height: 1; color: $pt-muted; }
    PostDetailView .cards { height: 5; margin-top: 1; }
    PostDetailView .windows { height: auto; margin-top: 1; }
    PostDetailView Sparkline { height: 4; margin-top: 1; }
    PostDetailView Sparkline > .sparkline--max-color { color: $primary; }
    PostDetailView Sparkline > .sparkline--min-color { color: $primary 30%; }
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

    @property
    def post(self):
        return self.data.post(self.post_id)

    def crumbs(self) -> list[str]:
        p = self.post
        c = self.data.campaign(p.campaign_id) if p else None
        return ["Posts", c.name if c else "?", p.platform.label + " post" if p else "?"]

    def compose(self) -> ComposeResult:
        p, chips = self.post, self.chips
        if p is None:
            yield Static("Post no longer exists.", classes="empty")
            return
        campaign = self.data.campaign(p.campaign_id)
        yield Static(
            chips.join(
                chips.platform(p.platform),
                chips.status(p.status),
                chips.pill(campaign.name if campaign else "—", "primary", icon="◆"),
                Text(f"  uploaded {ago(p.uploaded_at)} · {stamp(p.uploaded_at)}", style="dim"),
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
                sub = chips.delta(change, compact) + Text(" last poll", style="dim") if change is not None else Text("no samples", style="dim")
                yield StatCard(field, compact(value), sub)
        with Horizontal(classes="windows"):
            yield WindowCard(p.window_24h, 24)
            yield WindowCard(p.window_48h, 48)
        yield SectionTitle("Views over time", chips.count(len(timeline), "muted"))
        if timeline:
            yield Sparkline([s.metrics.views for s in timeline], summary_function=max)
        else:
            yield Static("No snapshots captured yet.", classes="empty")
        yield SectionTitle("Snapshots")
        table = Table(id="timeline")
        table.add_columns("Captured", "Views", "Δ views", "Likes", "Comments", "Shares", "Saves")
        rows = list(reversed(timeline))
        success = self.app.palette.hex("success")
        for i, snap in enumerate(rows):
            m = snap.metrics
            older = rows[i + 1].metrics.views if i + 1 < len(rows) else None
            d = m.views - older if older is not None else None
            table.add_row(
                Text(stamp(snap.captured_at), style="dim"),
                Text(compact(m.views), justify="right"),
                Text(signed(d), style=success if d else "dim", justify="right"),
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
