"""Base class for the routed views shown in the app body.

Views load their data asynchronously:

    on mount -> worker runs `fetch()` -> `compose_view()` renders the result

While `fetch()` runs the view shows a loading line; if it raises `DataError`
the view shows an error state with a retry hint. `reload()` re-renders from
data already fetched (palette and setting changes); `refetch()` loads again.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from rich.text import Text
from textual.app import ComposeResult
from textual.containers import VerticalScroll
from textual.widgets import Static

from ..commands import Command
from ..data import ApiUnavailable, DataError

if TYPE_CHECKING:
    from ..app import PostTracerApp


class View(VerticalScroll):
    """A full-body page. Views are rebuilt (recomposed) when data or palette changes."""

    is_view = True
    title = "View"

    DEFAULT_CSS = """
    View {
        padding: 0 2 1 2;
        background: $background;
    }
    View:focus { background-tint: transparent; }
    View .muted { color: $pt-muted; }
    View .row { height: auto; }
    View .lead { margin-top: 1; height: auto; }
    View .empty { color: $pt-muted; padding: 1 0; }
    View .state { margin-top: 1; height: auto; }
    """

    def __init__(self) -> None:
        super().__init__()
        self.loaded = not self.needs_data
        self.error: str | None = None

    # -- override points -----------------------------------------------------
    @property
    def needs_data(self) -> bool:
        """Views that only show local state skip the loading phase."""
        return type(self).fetch is not View.fetch

    async def fetch(self) -> None:
        """Load whatever `compose_view` needs onto `self`. Raise DataError on failure."""

    def compose_view(self) -> ComposeResult:
        yield from ()

    def crumbs(self) -> list[str]:
        return [self.title]

    def commands(self) -> list[Command]:
        """Context commands contributed to the palette while this view is active."""
        return []

    def hints(self) -> list[tuple[str, str]]:
        """Key hints shown in the status bar."""
        return []

    # -- plumbing --------------------------------------------------------------
    @property
    def app(self) -> PostTracerApp:  # type: ignore[override]
        return super().app  # type: ignore[return-value]

    @property
    def data(self):
        return self.app.data

    @property
    def chips(self):
        return self.app.chips

    def compose(self) -> ComposeResult:
        if self.error is not None:
            yield Static(self._error_state(), classes="state")
        elif not self.loaded:
            yield Static(Text("Loading…", style=self.app.palette.hex("muted")), classes="state")
        else:
            yield from self.compose_view()

    def _error_state(self) -> Text:
        muted = self.app.palette.hex("muted")
        text = self.chips.join(self.chips.pill("Couldn't load", "error", icon="●"), Text(self.error or ""))
        text.append("\n\n")
        text.append("ctrl+r", style=f"bold {self.app.palette.hex('primary')}")
        text.append(" retry  ·  check the API base URL in ", style=muted)
        text.append("Settings", style=f"bold {self.app.palette.hex('primary')}")
        text.append(" (3)", style=muted)
        return text

    def on_mount(self) -> None:
        if self.needs_data:
            self.refetch()
        else:
            self.call_after_refresh(self.focus_default)

    def refetch(self) -> None:
        self.run_worker(self._load(), exclusive=True, group="view-load")

    async def _load(self) -> None:
        try:
            await self.fetch()
        except DataError as exc:
            self.error = str(exc)
            # A server-side error still means we reached the API.
            self.app.set_connection(ok=not isinstance(exc, ApiUnavailable), message=self.error)
        else:
            self.error = None
            self.loaded = True
            self.app.set_connection(ok=True)
        await self.reload()

    def focus_default(self) -> None:
        from ..widgets.common import Table

        tables = self.query(Table)
        (tables.first() if tables else self).focus(scroll_visible=False)

    async def reload(self) -> None:
        await self.recompose()
        self.focus_default()
        self.app.refresh_chrome()
