from __future__ import annotations

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import Button, Static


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
