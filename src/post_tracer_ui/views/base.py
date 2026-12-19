"""Base class for the routed views shown in the app body."""

from __future__ import annotations

from typing import TYPE_CHECKING

from textual.containers import VerticalScroll

from ..commands import Command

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
    """

    @property
    def app(self) -> PostTracerApp:  # type: ignore[override]
        return super().app  # type: ignore[return-value]

    @property
    def data(self):
        return self.app.data

    @property
    def chips(self):
        return self.app.chips

    def crumbs(self) -> list[str]:
        return [self.title]

    def commands(self) -> list[Command]:
        """Context commands contributed to the palette while this view is active."""
        return []

    def hints(self) -> list[tuple[str, str]]:
        """Key hints shown in the status bar."""
        return []

    def on_mount(self) -> None:
        self.call_after_refresh(self.focus_default)

    def focus_default(self) -> None:
        from ..widgets.common import Table

        tables = self.query(Table)
        (tables.first() if tables else self).focus(scroll_visible=False)

    async def reload(self) -> None:
        await self.recompose()
        self.focus_default()
        self.app.refresh_chrome()
