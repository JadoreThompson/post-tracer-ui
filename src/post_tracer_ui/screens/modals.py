from __future__ import annotations

from typing import Any

from post_tracer_api_client.models import CampaignResponse
from rich.text import Text
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import Button, Input, Static

from ..api import ApiError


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
