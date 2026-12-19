from __future__ import annotations

from collections import Counter

from rich.text import Text
from textual import on
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal
from textual.widgets import Input, Static

from ..commands import Command
from ..format import ago, compact
from ..models import PostStatus
from ..widgets.chips import ICONS, STATUS_TONE
from ..widgets.common import SectionTitle, Table, numeric
from .base import View
from .shared import metric_cards, posts_table


class CampaignsView(View):
    title = "Campaigns"

    DEFAULT_CSS = """
    CampaignsView #search {
        margin-top: 1;
        border: none;
        height: 1;
        padding: 0 1;
        background: $surface;
    }
    CampaignsView #search:focus { background: $primary 12%; }
    """

    BINDINGS = [
        Binding("n", "new", "New campaign", show=False),
        Binding("e", "edit", "Edit", show=False),
        Binding("d", "delete", "Delete", show=False),
        Binding("slash", "search", "Search", show=False),
    ]

    def __init__(self, query: str = "") -> None:
        super().__init__()
        self.query_text = query
        self.all_campaigns = []
        self.posts_by_campaign: dict[str, list] = {}

    async def fetch(self) -> None:
        self.all_campaigns = await self.data.campaigns()
        grouped: dict[str, list] = {}
        for post in (await self.data.dashboard()).posts:
            grouped.setdefault(post.campaign_id, []).append(post)
        self.posts_by_campaign = grouped

    def compose_view(self) -> ComposeResult:
        q = self.query_text.lower()
        campaigns = [c for c in self.all_campaigns if q in c.name.lower()]
        yield SectionTitle("Campaigns", self.chips.count(len(campaigns), "muted"))
        yield Input(self.query_text, placeholder="/  filter by name", id="search")
        table = Table(id="campaigns")
        table.add_columns("Name", numeric("Posts"), "Health", numeric("Views"), numeric("24h views"), "Created")
        muted = self.app.palette.hex("muted")
        for c in campaigns:
            posts = self.posts_by_campaign.get(c.id, [])
            counts = Counter(p.status for p in posts)
            health = self.chips.join(
                *(self.chips.pill(str(counts[s]), STATUS_TONE[s], icon=ICONS["dot"]) for s in PostStatus if counts[s])
            ) or Text("—", style=muted)
            views = sum(p.latest.views for p in posts if p.latest)
            v24 = sum(p.window_24h.metrics.views for p in posts if p.window_24h and p.window_24h.metrics)
            table.add_row(
                Text(c.name, style="bold"),
                Text(str(len(posts)), justify="right"),
                health,
                Text(compact(views), justify="right"),
                Text(compact(v24), justify="right"),
                Text(ago(c.created_at), style=muted),
                key=c.id,
            )
        if not campaigns:
            yield Static("No campaigns match. Press n to create one.", classes="empty")
        yield table

    def hints(self):
        return [("enter", "open"), ("n", "new"), ("e", "edit"), ("d", "delete"), ("/", "filter")]

    def selected_id(self) -> str | None:
        tables = self.query("#campaigns")
        if not tables or not tables.first().row_count:
            return None
        table = tables.first()
        if not table.row_count:
            return None
        return table.coordinate_to_cell_key(table.cursor_coordinate).row_key.value

    def commands(self) -> list[Command]:
        cmds = [Command("campaign.new", "New campaign", "Campaign", self.action_new, "n")]
        if self.selected_id():
            cmds += [
                Command("campaign.open", "Open campaign", "Campaign", lambda: self.app.open_campaign(self.selected_id()), "enter"),
                Command("campaign.edit", "Edit campaign", "Campaign", self.action_edit, "e"),
                Command("campaign.delete", "Delete campaign", "Campaign", self.action_delete, "d"),
            ]
        cmds.append(Command("campaign.search", "Filter campaigns by name", "Filter", self.action_search, "/"))
        return cmds

    @on(Input.Changed, "#search")
    async def _search(self, event: Input.Changed) -> None:
        if event.value != self.query_text:
            self.query_text = event.value
            await self.recompose()
            search = self.query_one("#search", Input)
            search.focus()
            search.cursor_position = len(self.query_text)

    @on(Input.Submitted, "#search")
    def _search_done(self) -> None:
        self.query_one("#campaigns").focus()

    def action_search(self) -> None:
        if search := self.query("#search"):
            search.first().focus()

    def on_data_table_row_selected(self, event: Table.RowSelected) -> None:
        self.app.open_campaign(event.row_key.value)

    def action_new(self) -> None:
        self.app.new_campaign()

    def action_edit(self) -> None:
        if cid := self.selected_id():
            self.app.edit_campaign(cid)

    def action_delete(self) -> None:
        if cid := self.selected_id():
            self.app.delete_campaign(cid)


class CampaignDetailView(View):
    title = "Campaign"

    DEFAULT_CSS = """
    CampaignDetailView .cards { height: auto; margin-top: 1; }
    CampaignDetailView #heading { height: 1; margin-top: 1; }
    CampaignDetailView #name { width: 1fr; text-style: bold; color: $foreground; }
    CampaignDetailView #meta { width: auto; }
    CampaignDetailView #description { color: $pt-muted; height: auto; }
    """

    BINDINGS = [
        Binding("a", "add_post", "Add post", show=False),
        Binding("e", "edit", "Edit", show=False),
        Binding("d", "delete", "Delete", show=False),
    ]

    def __init__(self, campaign_id: str) -> None:
        super().__init__()
        self.campaign_id = campaign_id
        self.campaign = None
        self.dash = None

    async def fetch(self) -> None:
        self.campaign = await self.data.campaign(self.campaign_id)
        self.dash = await self.data.dashboard(self.campaign_id) if self.campaign else None

    def crumbs(self) -> list[str]:
        return ["Campaigns", self.campaign.name if self.campaign else "…"]

    def compose_view(self) -> ComposeResult:
        c, dash = self.campaign, self.dash
        if c is None:
            yield Static("Campaign no longer exists.", classes="empty")
            return
        with Horizontal(id="heading"):
            yield Static(c.name, id="name")
            yield Static(
                self.chips.join(
                    self.chips.pill(f"{dash.total_posts} posts", "info"),
                    self.chips.pill(f"created {ago(c.created_at)}", "muted"),
                ),
                id="meta",
            )
        yield Static(c.description or "No description.", id="description")
        with Horizontal(classes="cards"):
            yield from metric_cards(self.chips, dash)
        yield SectionTitle("Posts", self.chips.count(dash.total_posts, "muted"))
        table = Table(id="posts")
        posts_table(self, table, sorted(dash.posts, key=lambda p: p.uploaded_at, reverse=True))
        yield table
        if not dash.total_posts:
            yield Static("No posts yet. Press a to add one.", classes="empty")

    def hints(self):
        return [("enter", "open post"), ("a", "add post"), ("e", "edit"), ("d", "delete"), ("esc", "back")]

    def commands(self) -> list[Command]:
        return [
            Command("post.add", "Add post to campaign", "Campaign", self.action_add_post, "a"),
            Command("campaign.edit", "Edit campaign", "Campaign", self.action_edit, "e"),
            Command("campaign.delete", "Delete campaign", "Campaign", self.action_delete, "d"),
            Command("campaign.posts", "Show in posts list", "Campaign",
                    lambda: self.app.show_posts(campaign_id=self.campaign_id)),
        ]

    def on_data_table_row_selected(self, event: Table.RowSelected) -> None:
        self.app.open_post(event.row_key.value)

    def action_add_post(self) -> None:
        self.app.add_post(self.campaign_id)

    def action_edit(self) -> None:
        self.app.edit_campaign(self.campaign_id)

    def action_delete(self) -> None:
        self.app.delete_campaign(self.campaign_id)

