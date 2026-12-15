from __future__ import annotations

from post_tracer_api_client.models import CampaignResponse
from rich.text import Text
from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.timer import Timer
from textual.widgets import Button, DataTable, Input, Static

from ..api import ApiError
from ..formatting import format_datetime, short_id, truncate
from ..screens.modals import CampaignFormModal, ConfirmModal


class CampaignsView(Vertical):
    """List, create, edit, and delete campaigns."""

    def __init__(self, *, id: str | None = None) -> None:
        super().__init__(id=id)
        self._campaigns: list[CampaignResponse] = []
        self._request_id = 0
        self._search_timer: Timer | None = None

    def compose(self) -> ComposeResult:
        with Horizontal(classes="view-header"):
            yield Static("Campaigns", classes="view-title")
            with Horizontal(classes="header-actions"):
                yield Input(
                    placeholder="Search campaigns…",
                    id="campaign-search",
                    classes="search-input",
                )
                yield Button("New", id="campaign-new", classes="btn btn-primary")
                yield Button("Refresh", id="campaign-refresh", classes="btn")

        yield Static("Loading…", id="campaign-status", classes="status-line muted")

        yield DataTable(id="campaigns-table", cursor_type="row", zebra_stripes=True)

        with Horizontal(classes="action-bar"):
            yield Button("View Posts", id="campaign-posts", classes="btn")
            yield Button("Edit", id="campaign-edit", classes="btn")
            yield Button("Delete", id="campaign-delete", classes="btn btn-danger")
            yield Static(
                "Select a campaign and press Enter to view its posts.",
                classes="action-hint muted",
            )

    async def on_mount(self) -> None:
        table = self.query_one("#campaigns-table", DataTable)
        table.add_columns("Name", "Description", "Created", "Updated", "ID")

    async def activate(self) -> None:
        await self.refresh_data()
        if self.is_mounted:
            self.query_one("#campaigns-table", DataTable).focus()

    def _search_name(self) -> str | None:
        value = self.query_one("#campaign-search", Input).value.strip()
        return value or None

    async def refresh_data(self) -> None:
        self._request_id += 1
        request_id = self._request_id
        api = self.app.api  # type: ignore[attr-defined]
        status = self.query_one("#campaign-status", Static)
        status.update("Loading campaigns…")

        try:
            response = await api.list_campaigns(name=self._search_name())
        except ApiError as exc:
            if request_id != self._request_id:
                return
            self.app.set_connected(False)
            status.update(Text(f"Could not load campaigns: {exc.message}", style="#f87171"))
            self.app.notify(exc.message, title="Campaigns Error", severity="error")
            return

        if request_id != self._request_id:
            return

        self.app.set_connected(True)
        self._campaigns = response.data
        self._render_table()

        count = len(self._campaigns)
        summary = f"{count} {'campaign' if count == 1 else 'campaigns'}"
        if response.has_next:
            summary += "  ·  more results available"
        if self._search_name():
            summary += f"  ·  filtered by “{self._search_name()}”"
        if count == 0:
            summary = (
                "No campaigns match your search."
                if self._search_name()
                else "No campaigns yet. Use New to create your first campaign."
            )
        status.update(summary)

    def _render_table(self) -> None:
        table = self.query_one("#campaigns-table", DataTable)
        table.clear()
        for campaign in self._campaigns:
            table.add_row(
                campaign.name,
                truncate(campaign.description or "—", 40),
                format_datetime(campaign.created_at, include_time=False),
                format_datetime(campaign.updated_at, include_time=False),
                short_id(campaign.id),
                key=str(campaign.id),
            )

    def _selected_campaign(self) -> CampaignResponse | None:
        table = self.query_one("#campaigns-table", DataTable)
        row = table.cursor_row
        if row < 0 or row >= len(self._campaigns):
            return None
        return self._campaigns[row]

    def _require_selection(self) -> CampaignResponse | None:
        campaign = self._selected_campaign()
        if campaign is None:
            self.app.notify(
                "No campaign selected.",
                title="Campaigns",
                severity="warning",
            )
        return campaign

    def _open_form(self, campaign: CampaignResponse | None) -> None:
        modal = CampaignFormModal(self.app.api, campaign)  # type: ignore[attr-defined]
        self.app.push_screen(modal, callback=self._after_form_closed)

    def _after_form_closed(self, result: CampaignResponse | None) -> None:
        if result is None:
            return
        self.app.notify(
            f"Saved campaign '{result.name}'.",
            title="Campaign Saved",
            severity="information",
        )
        self.run_worker(self.refresh_data(), group="campaign-action")

    def _confirm_delete(self, campaign: CampaignResponse) -> None:
        modal = ConfirmModal(
            title="Delete Campaign",
            message=(
                f"Delete '{campaign.name}'?\n\n"
                "All posts in this campaign will also be removed. This cannot be undone."
            ),
            confirm_label="Delete",
        )
        self.app.push_screen(
            modal,
            callback=lambda confirmed: self._after_delete_confirmed(campaign, confirmed),
        )

    def _after_delete_confirmed(
        self,
        campaign: CampaignResponse,
        confirmed: bool | None,
    ) -> None:
        if confirmed:
            self.run_worker(
                self._delete_campaign(campaign),
                group="campaign-action",
            )

    async def _delete_campaign(self, campaign: CampaignResponse) -> None:
        try:
            await self.app.api.delete_campaign(campaign.id)  # type: ignore[attr-defined]
        except ApiError as exc:
            self.app.notify(exc.message, title="Delete Failed", severity="error")
            return
        self.app.notify(
            f"Deleted campaign '{campaign.name}'.",
            title="Campaign Deleted",
            severity="information",
        )
        await self.refresh_data()

    def _open_posts(self, campaign: CampaignResponse) -> None:
        self.app.show_view("posts", campaign_id=campaign.id)  # type: ignore[attr-defined]

    async def on_button_pressed(self, event: Button.Pressed) -> None:
        button_id = event.button.id
        if button_id == "campaign-new":
            self._open_form(None)
        elif button_id == "campaign-refresh":
            await self.refresh_data()
        elif button_id == "campaign-edit":
            campaign = self._require_selection()
            if campaign is not None:
                self._open_form(campaign)
        elif button_id == "campaign-delete":
            campaign = self._require_selection()
            if campaign is not None:
                self._confirm_delete(campaign)
        elif button_id == "campaign-posts":
            campaign = self._require_selection()
            if campaign is not None:
                self._open_posts(campaign)

    async def on_data_table_row_selected(
        self, event: DataTable.RowSelected
    ) -> None:
        if event.data_table.id != "campaigns-table":
            return
        campaign = self._selected_campaign()
        if campaign is not None:
            self._open_posts(campaign)

    def on_input_changed(self, event: Input.Changed) -> None:
        if event.input.id != "campaign-search":
            return
        if self._search_timer is not None:
            self._search_timer.stop()
        self._search_timer = self.set_timer(0.35, self._run_search)

    def _run_search(self) -> None:
        self._search_timer = None
        self.run_worker(self.refresh_data(), group="campaign-search")

    async def on_input_submitted(self, event: Input.Submitted) -> None:
        if event.input.id == "campaign-search":
            if self._search_timer is not None:
                self._search_timer.stop()
                self._search_timer = None
            await self.refresh_data()
