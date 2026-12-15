from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from post_tracer_api_client.models import CampaignResponse, PostResponse
from post_tracer_api_client.types import Unset
from rich.table import Table
from rich.text import Text
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import Button, Input, Select, Static

from ..api import ApiError
from ..formatting import format_datetime, format_number, platform_text


class HelpModal(ModalScreen[None]):
    """Keyboard shortcut and usage reference."""

    BINDINGS = [
        Binding("escape", "close", "Close"),
        Binding("question_mark", "close", "Close"),
    ]

    def __init__(self, api_url: str) -> None:
        super().__init__()
        self.api_url = api_url

    def compose(self) -> ComposeResult:
        with Vertical(classes="modal-container modal-help"):
            yield Static("Keyboard Shortcuts", classes="modal-title")
            with VerticalScroll(classes="modal-body"):
                yield Static(
                    "[bold #38bdf8]Navigation[/]\n"
                    "  [bold]d[/]  Dashboard\n"
                    "  [bold]c[/]  Campaigns\n"
                    "  [bold]p[/]  Posts\n\n"
                    "[bold #38bdf8]Actions[/]\n"
                    "  [bold]r[/]  Refresh the current view\n"
                    "  [bold]Enter[/]  Open selected item / submit form\n"
                    "  [bold]Esc[/]  Close modal or go back\n"
                    "  [bold]q[/]  Quit\n\n"
                    "[bold #38bdf8]API[/]\n"
                    f"  {self.api_url}",
                    classes="help-content",
                )
            with Horizontal(classes="modal-actions"):
                yield Button("Close", id="help-close", classes="btn btn-primary")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "help-close":
            self.dismiss(None)

    def action_close(self) -> None:
        self.dismiss(None)


class ConfirmModal(ModalScreen[bool]):
    """A simple yes/no confirmation dialog."""

    BINDINGS = [Binding("escape", "cancel", "Cancel")]

    def __init__(
        self,
        *,
        title: str,
        message: str,
        confirm_label: str = "Delete",
        danger: bool = True,
    ) -> None:
        super().__init__()
        self.title_text = title
        self.message = message
        self.confirm_label = confirm_label
        self.danger = danger

    def compose(self) -> ComposeResult:
        with Vertical(classes="modal-container modal-confirm"):
            yield Static(self.title_text, classes="modal-title")
            yield Static(self.message, classes="modal-message")
            with Horizontal(classes="modal-actions"):
                yield Button("Cancel", id="confirm-no", classes="btn")
                yield Button(
                    self.confirm_label,
                    id="confirm-yes",
                    classes="btn btn-danger" if self.danger else "btn btn-primary",
                )

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "confirm-yes":
            self.dismiss(True)
        elif event.button.id == "confirm-no":
            self.dismiss(False)

    def action_cancel(self) -> None:
        self.dismiss(False)


class CampaignFormModal(ModalScreen[CampaignResponse | None]):
    """Create or edit a campaign."""

    BINDINGS = [Binding("escape", "cancel", "Cancel")]

    def __init__(
        self,
        api: Any,
        campaign: CampaignResponse | None = None,
    ) -> None:
        super().__init__()
        self.api = api
        self.campaign = campaign
        self._saving = False

    def compose(self) -> ComposeResult:
        is_edit = self.campaign is not None
        with Vertical(classes="modal-container"):
            yield Static(
                "Edit Campaign" if is_edit else "New Campaign",
                classes="modal-title",
            )
            with Vertical(classes="form-field"):
                yield Static("Name *", classes="field-label")
                yield Input(
                    value=self.campaign.name if self.campaign else "",
                    placeholder="e.g. Summer Launch",
                    id="campaign-name-input",
                )
            with Vertical(classes="form-field"):
                yield Static("Description", classes="field-label")
                yield Input(
                    value=(self.campaign.description or "") if self.campaign else "",
                    placeholder="Optional description",
                    id="campaign-description-input",
                )
            yield Static("", id="campaign-form-error", classes="modal-error")
            with Horizontal(classes="modal-actions"):
                yield Button("Cancel", id="campaign-cancel", classes="btn")
                yield Button("Save", id="campaign-save", classes="btn btn-primary")

    def on_mount(self) -> None:
        self.query_one("#campaign-name-input", Input).focus()

    def _show_error(self, message: str) -> None:
        self.query_one("#campaign-form-error", Static).update(
            Text(message, style="#f87171")
        )

    def _set_saving(self, saving: bool) -> None:
        self._saving = saving
        save_button = self.query_one("#campaign-save", Button)
        save_button.disabled = saving
        save_button.label = "Saving…" if saving else "Save"

    async def _save(self) -> None:
        if self._saving:
            return
        name_input = self.query_one("#campaign-name-input", Input)
        description_input = self.query_one("#campaign-description-input", Input)
        name = name_input.value.strip()
        description = description_input.value.strip() or None

        if not name:
            self._show_error("Campaign name is required.")
            name_input.focus()
            return

        self._show_error("")
        self._set_saving(True)
        try:
            if self.campaign is None:
                result = await self.api.create_campaign(name, description)
            else:
                result = await self.api.update_campaign(
                    self.campaign.id,
                    name=name,
                    description=description,
                    update_description=True,
                )
        except ApiError as exc:
            self._set_saving(False)
            self._show_error(exc.message)
            return

        self.dismiss(result)

    async def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "campaign-cancel":
            self.dismiss(None)
        elif event.button.id == "campaign-save":
            await self._save()

    async def on_input_submitted(self, event: Input.Submitted) -> None:
        if event.input.id in ("campaign-name-input", "campaign-description-input"):
            await self._save()

    def action_cancel(self) -> None:
        if not self._saving:
            self.dismiss(None)

class PostFormModal(ModalScreen[PostResponse | None]):
    """Create or edit a post."""

    BINDINGS = [Binding("escape", "cancel", "Cancel")]

    def __init__(
        self,
        api: Any,
        campaigns: list[CampaignResponse],
        *,
        post: PostResponse | None = None,
        initial_url: str | None = None,
        initial_campaign_id: UUID | None = None,
    ) -> None:
        super().__init__()
        self.api = api
        self.campaigns = campaigns
        self.post = post
        self.initial_url = initial_url
        self.initial_campaign_id = initial_campaign_id
        self._saving = False
        self._original_uploaded_at = (
            post.uploaded_at.isoformat(timespec="seconds") if post else ""
        )

    def _campaign_options(self) -> list[tuple[str, str]]:
        return [(campaign.name, str(campaign.id)) for campaign in self.campaigns]

    def _initial_campaign_value(self) -> str:
        desired = self.post.campaign_id if self.post else self.initial_campaign_id
        if desired is not None and any(
            campaign.id == desired for campaign in self.campaigns
        ):
            return str(desired)
        return str(self.campaigns[0].id) if self.campaigns else ""

    def compose(self) -> ComposeResult:
        is_edit = self.post is not None
        with Vertical(classes="modal-container modal-post-form"):
            yield Static("Edit Post" if is_edit else "New Post", classes="modal-title")
            with Vertical(classes="form-field"):
                yield Static("Campaign *", classes="field-label")
                yield Select(
                    self._campaign_options(),
                    value=self._initial_campaign_value() or Select.BLANK,
                    allow_blank=not self.campaigns,
                    id="post-campaign-select",
                )
            with Vertical(classes="form-field"):
                yield Static("Post URL *", classes="field-label")
                yield Input(
                    value=(
                        self.post.url
                        if self.post is not None
                        else (self.initial_url or "")
                    ),
                    placeholder="https://www.tiktok.com/@user/video/…",
                    id="post-url-input",
                )
            if is_edit:
                with Vertical(classes="form-field"):
                    yield Static(
                        "Uploaded at (ISO 8601, optional)",
                        classes="field-label",
                    )
                    yield Input(
                        value=self._original_uploaded_at,
                        placeholder="2026-01-31T12:00:00",
                        id="post-uploaded-input",
                    )
            else:
                yield Static(
                    "Post metadata and an initial analytics snapshot are fetched "
                    "from the platform when the post is added.",
                    classes="modal-info",
                )
            yield Static("", id="post-form-error", classes="modal-error")
            with Horizontal(classes="modal-actions"):
                yield Button("Cancel", id="post-cancel", classes="btn")
                yield Button(
                    "Add Post" if not is_edit else "Save",
                    id="post-save",
                    classes="btn btn-primary",
                )

    def on_mount(self) -> None:
        self.query_one("#post-url-input", Input).focus()

    def _show_error(self, message: str) -> None:
        self.query_one("#post-form-error", Static).update(
            Text(message, style="#f87171")
        )

    def _set_saving(self, saving: bool) -> None:
        self._saving = saving
        save_button = self.query_one("#post-save", Button)
        save_button.disabled = saving
        if saving:
            save_button.label = "Saving…" if self.post else "Fetching post…"

    async def _save(self) -> None:
        if self._saving:
            return
        if not self.campaigns:
            self._show_error("No campaigns available. Create a campaign first.")
            return

        select = self.query_one("#post-campaign-select", Select)
        url_input = self.query_one("#post-url-input", Input)
        selected_value = select.value
        url = url_input.value.strip()

        if not selected_value or selected_value is Select.BLANK:
            self._show_error("Please select a campaign.")
            return
        try:
            campaign_id = UUID(str(selected_value))
        except ValueError:
            self._show_error("Please select a valid campaign.")
            return
        if not url:
            self._show_error("Post URL is required.")
            url_input.focus()
            return
        if not (url.startswith("http://") or url.startswith("https://")):
            self._show_error("Post URL must start with http:// or https://.")
            url_input.focus()
            return

        uploaded_at: Any = None
        if self.post is not None:
            uploaded_input = self.query_one("#post-uploaded-input", Input)
            uploaded_raw = uploaded_input.value.strip()
            if uploaded_raw and uploaded_raw != self._original_uploaded_at:
                try:
                    uploaded_at = datetime.fromisoformat(uploaded_raw)
                except ValueError:
                    self._show_error(
                        "Uploaded at must be a valid ISO 8601 datetime "
                        "(e.g. 2026-01-31T12:00:00)."
                    )
                    uploaded_input.focus()
                    return

        self._show_error("")
        self._set_saving(True)
        try:
            if self.post is None:
                result = await self.api.create_post(campaign_id, url)
            else:
                kwargs: dict[str, Any] = {
                    "campaign_id": campaign_id,
                    "url": url,
                }
                if uploaded_at is not None:
                    kwargs["uploaded_at"] = uploaded_at
                result = await self.api.update_post(self.post.id, **kwargs)
        except ApiError as exc:
            self._set_saving(False)
            self._show_error(exc.message)
            return

        self.dismiss(result)

    async def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "post-cancel":
            if not self._saving:
                self.dismiss(None)
        elif event.button.id == "post-save":
            await self._save()

    async def on_input_submitted(self, event: Input.Submitted) -> None:
        if event.input.id in ("post-url-input", "post-uploaded-input"):
            await self._save()

    def action_cancel(self) -> None:
        if not self._saving:
            self.dismiss(None)


class UrlInspectModal(ModalScreen[str | None]):
    """Fetch current metrics for a post URL without persisting anything."""

    BINDINGS = [Binding("escape", "cancel", "Cancel")]

    def __init__(self, api: Any) -> None:
        super().__init__()
        self.api = api
        self._fetching = False
        self._fetched_url: str | None = None

    def compose(self) -> ComposeResult:
        with Vertical(classes="modal-container modal-inspect"):
            yield Static("Inspect Post URL", classes="modal-title")
            yield Static(
                "Fetch live metrics for a post URL without saving it. "
                "You can add the post afterwards.",
                classes="modal-message",
            )
            with Vertical(classes="form-field"):
                yield Static("Post URL", classes="field-label")
                yield Input(
                    placeholder="https://www.tiktok.com/@user/video/…",
                    id="inspect-url-input",
                )
            yield Static("", id="inspect-error", classes="modal-error")
            yield Static("", id="inspect-result", classes="inspect-result")
            with Horizontal(classes="modal-actions"):
                yield Button("Cancel", id="inspect-cancel", classes="btn")
                yield Button(
                    "Fetch Metrics",
                    id="inspect-fetch",
                    classes="btn btn-primary",
                )
                yield Button(
                    "Add as Post",
                    id="inspect-add",
                    classes="btn btn-primary",
                    disabled=True,
                )

    def on_mount(self) -> None:
        self.query_one("#inspect-url-input", Input).focus()

    def _show_error(self, message: str) -> None:
        self.query_one("#inspect-error", Static).update(
            Text(message, style="#f87171")
        )

    def _set_result(self, renderable: Any) -> None:
        self.query_one("#inspect-result", Static).update(renderable)

    def _set_buttons(self) -> None:
        fetch_button = self.query_one("#inspect-fetch", Button)
        fetch_button.disabled = self._fetching
        fetch_button.label = "Fetching…" if self._fetching else "Fetch Metrics"
        add_button = self.query_one("#inspect-add", Button)
        add_button.disabled = self._fetching or self._fetched_url is None

    async def _fetch(self) -> None:
        if self._fetching:
            return
        url_input = self.query_one("#inspect-url-input", Input)
        url = url_input.value.strip()
        if not url:
            self._show_error("Post URL is required.")
            url_input.focus()
            return
        if not (url.startswith("http://") or url.startswith("https://")):
            self._show_error("Post URL must start with http:// or https://.")
            url_input.focus()
            return

        self._show_error("")
        self._fetched_url = None
        self._fetching = True
        self._set_buttons()
        self._set_result(Text("Fetching live metrics…", style="italic #94a3b8"))

        try:
            result = await self.api.fetch_url_analytics(url)
        except ApiError as exc:
            self._fetching = False
            self._set_result("")
            self._show_error(exc.message)
            self._set_buttons()
            return

        self._fetching = False
        self._fetched_url = url
        self._set_buttons()

        table = Table.grid(padding=(0, 2))
        table.add_column(style="#94a3b8")
        table.add_column(style="bold #e2e8f0")
        table.add_row("Platform", platform_text(result.platform))
        uploaded_at = (
            None if isinstance(result.uploaded_at, Unset) else result.uploaded_at
        )
        table.add_row(
            "Uploaded",
            format_datetime(uploaded_at) if uploaded_at else "Unknown",
        )
        for field in ("views", "likes", "comments", "shares", "saves"):
            table.add_row(
                field.title(),
                format_number(getattr(result.metrics, field)),
            )
        self._set_result(table)

    async def on_button_pressed(self, event: Button.Pressed) -> None:
        button_id = event.button.id
        if button_id == "inspect-cancel":
            if not self._fetching:
                self.dismiss(None)
        elif button_id == "inspect-fetch":
            await self._fetch()
        elif button_id == "inspect-add":
            if self._fetched_url:
                self.dismiss(self._fetched_url)

    async def on_input_submitted(self, event: Input.Submitted) -> None:
        if event.input.id == "inspect-url-input":
            await self._fetch()

    def action_cancel(self) -> None:
        if not self._fetching:
            self.dismiss(None)
