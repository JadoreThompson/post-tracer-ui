from __future__ import annotations

from uuid import UUID

from post_tracer_api_client.models import (
    CampaignResponse,
    DashboardResponse,
    Platform,
    PostResponse,
)
from post_tracer_api_client.types import Unset
from rich.text import Text
from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.widgets import Button, DataTable, Select, Static

from ..api import ApiError
from ..formatting import (
    PLATFORM_LABELS,
    format_compact,
    format_relative,
    platform_text,
    short_id,
    truncate,
)
from ..screens.modals import (
    ConfirmModal,
    PostFormModal,
    UrlInspectModal,
)

PLATFORM_OPTIONS = [("All platforms", "all")] + [
    (PLATFORM_LABELS.get(platform, platform.value.title()), platform.value)
    for platform in Platform
]


class PostsView(Vertical):
    """Browse, filter, and manage tracked posts."""

    def __init__(self, *, id: str | None = None) -> None:
        super().__init__(id=id)
        self._campaigns: list[CampaignResponse] = []
        self._posts: list[PostResponse] = []
        self._dashboard: DashboardResponse | None = None
        self._request_id = 0
        self._updating_filters = False
        self._pending_campaign_id: UUID | None = None

    def compose(self) -> ComposeResult:
        with Horizontal(classes="view-header"):
            yield Static("Posts", classes="view-title")
            with Horizontal(classes="header-actions"):
                yield Select(
                    [("All campaigns", "all")],
                    value="all",
                    id="posts-campaign-filter",
                    allow_blank=False,
                )
                yield Select(
                    PLATFORM_OPTIONS,
                    value="all",
                    id="posts-platform-filter",
                    allow_blank=False,
                )
                yield Button("Inspect URL", id="posts-inspect", classes="btn")
                yield Button("New", id="posts-new", classes="btn btn-primary")
                yield Button("Refresh", id="posts-refresh", classes="btn")

        yield Static("Loading…", id="posts-status", classes="status-line muted")

        yield DataTable(id="posts-table", cursor_type="row", zebra_stripes=True)

        with Horizontal(classes="action-bar"):
            yield Button("Analytics", id="posts-analytics", classes="btn")
            yield Button("Edit", id="posts-edit", classes="btn")
            yield Button("Delete", id="posts-delete", classes="btn btn-danger")
            yield Static(
                "Select a post and press Enter to view analytics.",
                classes="action-hint muted",
            )

    async def on_mount(self) -> None:
        table = self.query_one("#posts-table", DataTable)
        table.add_columns(
            "Platform",
            "Campaign",
            "Views",
            "Likes",
            "Comments",
            "Shares",
            "Saves",
            "Uploaded",
            "URL",
        )

    async def activate(self, campaign_id: UUID | None = None) -> None:
        if campaign_id is not None:
            self._pending_campaign_id = campaign_id
        await self.refresh_data()
        if self.is_mounted:
            self.query_one("#posts-table", DataTable).focus()

    def _selected_campaign_id(self) -> UUID | None:
        if self._pending_campaign_id is not None:
            return self._pending_campaign_id
        select = self.query_one("#posts-campaign-filter", Select)
        value = select.value
        if not value or value == "all":
            return None
        try:
            return UUID(str(value))
        except ValueError:
            return None

    def _selected_platform(self) -> Platform | None:
        select = self.query_one("#posts-platform-filter", Select)
        value = select.value
        if not value or value == "all":
            return None
        try:
            return Platform(str(value))
        except ValueError:
            return None

    async def refresh_data(self) -> None:
        self._request_id += 1
        request_id = self._request_id
        api = self.app.api  # type: ignore[attr-defined]
        status = self.query_one("#posts-status", Static)
        status.update("Loading posts…")

        campaign_id = self._selected_campaign_id()
        platform = self._selected_platform()

        try:
            campaigns_response = await api.list_campaigns()
            dashboard = await api.get_dashboard(campaign_id)
            posts_response = await api.list_posts(
                campaign_id=campaign_id,
                platform=platform,
            )
        except ApiError as exc:
            if request_id != self._request_id:
                return
            self._pending_campaign_id = None
            self.app.set_connected(False)
            status.update(Text(f"Could not load posts: {exc.message}", style="#f87171"))
            self.app.notify(exc.message, title="Posts Error", severity="error")
            return

        if request_id != self._request_id:
            return

        self.app.set_connected(True)
        self._campaigns = campaigns_response.data
        self._dashboard = dashboard
        self._posts = posts_response.data
        self._update_campaign_filter(campaign_id)
        self._pending_campaign_id = None
        self._render_table()

        count = len(self._posts)
        summary = f"{count} {'post' if count == 1 else 'posts'}"
        if posts_response.has_next:
            summary += "  ·  more results available"
        if campaign_id is not None:
            campaign = next(
                (c for c in self._campaigns if c.id == campaign_id),
                None,
            )
            summary += (
                f"  ·  campaign: {campaign.name}"
                if campaign is not None
                else f"  ·  campaign: {short_id(campaign_id)}"
            )
        if platform is not None:
            summary += (
                f"  ·  platform: {PLATFORM_LABELS.get(platform, platform.value.title())}"
            )
        if count == 0:
            if campaign_id is not None or platform is not None:
                summary = "No posts match the current filters."
            else:
                summary = "No posts tracked yet. Use New to add a post."
        status.update(summary)

    def _update_campaign_filter(self, selected: UUID | None) -> None:
        select = self.query_one("#posts-campaign-filter", Select)
        current = select.value
        options = [("All campaigns", "all")] + [
            (campaign.name, str(campaign.id)) for campaign in self._campaigns
        ]
        valid_values = {value for _, value in options}
        desired = str(selected) if selected is not None else current
        if desired not in valid_values:
            desired = "all"
        self._updating_filters = True
        try:
            with select.prevent(Select.Changed):
                select.set_options(options)
                if select.value != desired:
                    select.value = desired
        finally:
            self._updating_filters = False

    def _latest_metrics_by_post(self) -> dict[UUID, object]:
        latest_by_post: dict[UUID, object] = {}
        if self._dashboard is None:
            return latest_by_post
        for summary in self._dashboard.posts:
            if not isinstance(summary.latest, Unset) and summary.latest is not None:
                latest_by_post[summary.post_id] = summary.latest
        return latest_by_post

    def _render_table(self) -> None:
        table = self.query_one("#posts-table", DataTable)
        table.clear()
        campaign_names = {campaign.id: campaign.name for campaign in self._campaigns}
        latest_by_post = self._latest_metrics_by_post()

        for post in self._posts:
            latest = latest_by_post.get(post.id)
            campaign_name = campaign_names.get(
                post.campaign_id, short_id(post.campaign_id)
            )
            table.add_row(
                platform_text(post.platform),
                truncate(campaign_name, 20),
                format_compact(latest.views) if latest else "—",
                format_compact(latest.likes) if latest else "—",
                format_compact(latest.comments) if latest else "—",
                format_compact(latest.shares) if latest else "—",
                format_compact(latest.saves) if latest else "—",
                format_relative(post.uploaded_at),
                truncate(post.url, 48),
                key=str(post.id),
            )

    def _selected_post(self) -> PostResponse | None:
        table = self.query_one("#posts-table", DataTable)
        row = table.cursor_row
        if row < 0 or row >= len(self._posts):
            return None
        return self._posts[row]

    def _require_selection(self) -> PostResponse | None:
        post = self._selected_post()
        if post is None:
            self.app.notify(
                "No post selected.",
                title="Posts",
                severity="warning",
            )
        return post

    def _open_form(
        self,
        post: PostResponse | None = None,
        *,
        initial_url: str | None = None,
    ) -> None:
        if not self._campaigns:
            self.app.notify(
                "Create a campaign before adding posts.",
                title="No Campaigns",
                severity="warning",
            )
            return
        campaign_filter = self._selected_campaign_id()
        modal = PostFormModal(
            self.app.api,  # type: ignore[attr-defined]
            self._campaigns,
            post=post,
            initial_url=initial_url,
            initial_campaign_id=campaign_filter,
        )
        self.app.push_screen(modal, callback=self._after_form_closed)

    def _after_form_closed(self, result: PostResponse | None) -> None:
        if result is None:
            return
        self.app.notify(
            "Post saved.",
            title="Post Saved",
            severity="information",
        )
        self.run_worker(self.refresh_data(), group="post-action")

    def _confirm_delete(self, post: PostResponse) -> None:
        modal = ConfirmModal(
            title="Delete Post",
            message=(
                "Delete this post and all of its analytics snapshots?\n\n"
                f"{post.url}\n\nThis cannot be undone."
            ),
            confirm_label="Delete",
        )
        self.app.push_screen(
            modal,
            callback=lambda confirmed: self._after_delete_confirmed(post, confirmed),
        )

    def _after_delete_confirmed(
        self,
        post: PostResponse,
        confirmed: bool | None,
    ) -> None:
        if confirmed:
            self.run_worker(self._delete_post(post), group="post-action")

    async def _delete_post(self, post: PostResponse) -> None:
        try:
            await self.app.api.delete_post(post.id)  # type: ignore[attr-defined]
        except ApiError as exc:
            self.app.notify(exc.message, title="Delete Failed", severity="error")
            return
        self.app.notify(
            "Post deleted.",
            title="Post Deleted",
            severity="information",
        )
        await self.refresh_data()

    def _open_analytics(self, post: PostResponse) -> None:
        from ..screens.post_detail import PostDetailScreen

        self.app.push_screen(PostDetailScreen(post.id))

    def _open_inspect(self) -> None:
        modal = UrlInspectModal(self.app.api)  # type: ignore[attr-defined]
        self.app.push_screen(modal, callback=self._after_inspect_closed)

    def _after_inspect_closed(self, url: str | None) -> None:
        if url:
            self._open_form(initial_url=url)

    async def on_select_changed(self, event: Select.Changed) -> None:
        if self._updating_filters:
            return
        if event.select.id in (
            "posts-campaign-filter",
            "posts-platform-filter",
        ):
            await self.refresh_data()

    async def on_button_pressed(self, event: Button.Pressed) -> None:
        button_id = event.button.id
        if button_id == "posts-new":
            self._open_form()
        elif button_id == "posts-refresh":
            await self.refresh_data()
        elif button_id == "posts-inspect":
            self._open_inspect()
        elif button_id == "posts-edit":
            post = self._require_selection()
            if post is not None:
                self._open_form(post)
        elif button_id == "posts-delete":
            post = self._require_selection()
            if post is not None:
                self._confirm_delete(post)
        elif button_id == "posts-analytics":
            post = self._require_selection()
            if post is not None:
                self._open_analytics(post)

    async def on_data_table_row_selected(
        self, event: DataTable.RowSelected
    ) -> None:
        if event.data_table.id != "posts-table":
            return
        row_key = event.row_key.value
        if not row_key:
            return
        post = next((p for p in self._posts if str(p.id) == row_key), None)
        if post is not None:
            self._open_analytics(post)
