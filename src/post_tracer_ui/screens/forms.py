"""Modal forms and confirmations."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

from rich.text import Text
from textual import on
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.screen import ModalScreen
from textual.widgets import Input, Label, Select, Static

from ..data import detect_platform
from ..models import Campaign

FORM_CSS = """
{name} {
    align: center top;
    background: $background 60%;
}
{name} > #dialog {
    width: 64;
    max-width: 90%;
    height: auto;
    margin-top: 3;
    padding: 1 2;
    background: $surface;
}
{name} #header { height: 1; margin-bottom: 1; }
{name} #title { width: 1fr; text-style: bold; }
{name} #esc { width: auto; color: $pt-muted; }
{name} .field-label { color: $pt-muted; margin-top: 1; }
{name} Input, {name} Select > SelectCurrent {
    border: none;
    height: 1;
    padding: 0 1;
    background: $panel;
}
{name} Input:focus, {name} Select:focus > SelectCurrent { border: none; background: $primary 15%; }
{name} Select { height: auto; }
{name} .error { color: $error; height: auto; display: none; }
{name} .error.-visible { display: block; }
{name} #detected { height: 1; margin-top: 1; }
{name} #hints { color: $pt-muted; margin-top: 1; }
"""


class _Hints(Static):
    """Key hints styled like the status bar."""

    def __init__(self, *pairs: tuple[str, str], **kwargs) -> None:
        super().__init__(**kwargs)
        self.pairs = pairs

    def on_mount(self) -> None:
        from ..widgets.common import hints_text

        self.update(hints_text(self.app.chips, self.pairs))


def _hints(*pairs: tuple[str, str]) -> tuple[tuple[str, str], ...]:
    return pairs


Submitter = Callable[[Any], Awaitable[str | None]]


class _Form(ModalScreen):
    """Base for forms. If a `submit` coroutine is given, the form stays open while
    it runs and shows any error it returns inline, so input is never lost."""

    BINDINGS = [
        Binding("escape", "cancel", show=False),
        Binding("ctrl+s", "submit", show=False, priority=True),
    ]

    def __init__(self, submit: Submitter | None = None) -> None:
        super().__init__()
        self.submit = submit
        self.busy = False

    def action_cancel(self) -> None:
        if not self.busy:
            self.dismiss(None)

    def finish(self, value: Any) -> None:
        if self.submit is None:
            self.dismiss(value)
        elif not self.busy:
            self.busy = True
            self.show_error(None)
            self.run_worker(self._send(value), exclusive=True)

    async def _send(self, value: Any) -> None:
        try:
            error = await self.submit(value)
        finally:
            self.busy = False
        if error:
            self.show_error(error)
        else:
            self.dismiss(value)

    def show_error(self, message: str | None) -> None:
        error = self.query_one(".error", Static)
        error.update(message or "")
        error.set_class(bool(message), "-visible")


@dataclass
class CampaignInput:
    name: str
    description: str | None


class CampaignForm(_Form):
    DEFAULT_CSS = FORM_CSS.replace("{name}", "CampaignForm")

    def __init__(self, campaign: Campaign | None = None, submit: Submitter | None = None) -> None:
        super().__init__(submit)
        self.campaign = campaign

    def compose(self) -> ComposeResult:
        with Vertical(id="dialog"):
            with Horizontal(id="header"):
                yield Label("Edit campaign" if self.campaign else "New campaign", id="title")
                yield Label("esc", id="esc")
            yield Label("Name", classes="field-label")
            yield Input(self.campaign.name if self.campaign else "", placeholder="Summer launch", id="name")
            yield Label("Description", classes="field-label")
            yield Input(
                (self.campaign.description or "") if self.campaign else "",
                placeholder="Optional",
                id="description",
            )
            yield Static(classes="error")
            yield _Hints(*_hints(("enter", "next / save"), ("ctrl+s", "save"), ("esc", "cancel")), id="hints")

    @on(Input.Submitted, "#name")
    def _next(self) -> None:
        self.query_one("#description").focus()

    @on(Input.Submitted, "#description")
    def action_submit(self) -> None:
        name = self.query_one("#name", Input).value.strip()
        if not name:
            self.show_error("Name is required.")
            self.query_one("#name").focus()
            return
        description = self.query_one("#description", Input).value.strip() or None
        self.finish(CampaignInput(name, description))


@dataclass
class PostInput:
    campaign_id: str
    url: str


class PostForm(_Form):
    DEFAULT_CSS = FORM_CSS.replace("{name}", "PostForm")

    def __init__(self, campaigns: list[Campaign], campaign_id: str | None = None,
                 submit: Submitter | None = None) -> None:
        super().__init__(submit)
        self.campaigns = campaigns
        self.campaign_id = campaign_id

    def compose(self) -> ComposeResult:
        with Vertical(id="dialog"):
            with Horizontal(id="header"):
                yield Label("Add post", id="title")
                yield Label("esc", id="esc")
            yield Label("Campaign", classes="field-label")
            yield Select(
                [(c.name, c.id) for c in self.campaigns],
                value=self.campaign_id if self.campaign_id else Select.NULL,
                prompt="Choose a campaign",
                id="campaign",
            )
            yield Label("Post URL", classes="field-label")
            yield Input(placeholder="https://www.tiktok.com/@handle/video/…", id="url")
            yield Static(id="detected")
            yield Static(classes="error")
            yield _Hints(*_hints(("enter", "save"), ("ctrl+s", "save"), ("esc", "cancel")), id="hints")

    def on_mount(self) -> None:
        self.query_one("#url" if self.campaign_id else "#campaign").focus()
        self._detect("")

    @on(Input.Changed, "#url")
    def _url_changed(self, event: Input.Changed) -> None:
        self._detect(event.value)

    def _detect(self, url: str) -> None:
        chips = self.app.chips
        platform = detect_platform(url) if url.strip() else None
        if platform:
            text = Text("Detected ", style=self.app.palette.hex("muted")) + chips.platform(platform)
        elif url.strip():
            text = Text("Detected ", style=self.app.palette.hex("muted")) + chips.pill("Unsupported", "warning")
        else:
            text = Text("Paste a link from TikTok, Instagram, YouTube, Facebook, X or Threads", style=self.app.palette.hex("muted"))
        self.query_one("#detected", Static).update(text)

    @on(Input.Submitted, "#url")
    def action_submit(self) -> None:
        campaign = self.query_one("#campaign", Select).value
        url = self.query_one("#url", Input).value.strip()
        if campaign is Select.NULL:
            return self.show_error("Choose a campaign.")
        if not url.startswith(("http://", "https://")):
            return self.show_error("URL must be an absolute http(s) link.")
        if detect_platform(url) is None:
            return self.show_error("That platform isn't supported.")
        self.finish(PostInput(str(campaign), url))


class ConfirmDialog(ModalScreen[bool]):
    DEFAULT_CSS = FORM_CSS.replace("{name}", "ConfirmDialog") + """
    ConfirmDialog #message { margin-top: 1; }
    """
    BINDINGS = [
        Binding("escape,n", "dismiss(False)", show=False),
        Binding("enter,y", "dismiss(True)", show=False),
    ]

    def __init__(self, title: str, message: str, confirm: str = "Delete") -> None:
        super().__init__()
        self.dialog_title = title
        self.message = message
        self.confirm = confirm

    def compose(self) -> ComposeResult:
        with Vertical(id="dialog"):
            with Horizontal(id="header"):
                yield Label(self.dialog_title, id="title")
                yield Label("esc", id="esc")
            yield Static(self.message, id="message")
            hints = Text()
            hints.append_text(self.app.chips.badge(f"enter {self.confirm}", "error", "solid"))
            hints.append("   ")
            hints.append_text(self.app.chips.badge("esc cancel", "muted"))
            yield Static(hints, id="hints")
