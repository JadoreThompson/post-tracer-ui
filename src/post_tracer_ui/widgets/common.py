"""Shared building blocks for views."""

from __future__ import annotations

from collections.abc import Iterable

from rich.text import Text
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Vertical
from textual.geometry import Region, Spacing
from textual.widgets import DataTable, Static


class SectionTitle(Static):
    """A heading with an optional trailing badge/count."""

    DEFAULT_CSS = """
    SectionTitle {
        height: 1;
        margin: 1 0 0 0;
        color: $pt-accent;
        text-style: bold;
    }
    """

    def __init__(self, title: str, extra: Text | None = None, **kwargs) -> None:
        text = Text(title)
        if extra is not None:
            text.append("  ")
            text.append_text(extra)
        super().__init__(text, **kwargs)


class StatCard(Vertical):
    """A KPI tile: label, big value, and a row of pills underneath."""

    DEFAULT_CSS = """
    StatCard {
        width: 1fr;
        height: 5;
        padding: 0 1;
        margin: 0 1 0 0;
        background: $surface;
    }
    StatCard:last-of-type { margin-right: 0; }
    StatCard .label { color: $pt-muted; }
    StatCard .value { text-style: bold; color: $foreground; padding-top: 1; }
    StatCard .sub { height: 1; }
    """

    def __init__(self, label: str, value: str, sub: Text | None = None, **kwargs) -> None:
        super().__init__(**kwargs)
        self.label, self.value, self.sub = label, value, sub

    def compose(self) -> ComposeResult:
        yield Static(self.label.upper(), classes="label")
        yield Static(self.value, classes="value")
        yield Static(self.sub or "", classes="sub")


class Table(DataTable):
    """A DataTable that grows to fit its rows and lets the parent view scroll.

    Page up / page down scroll the whole view (the app-wide scrolling keys) and
    drag the cursor along, so the table never fights the page for scrolling.
    """

    DEFAULT_CSS = """
    Table {
        height: auto;
        background: $background;
        margin-top: 1;
    }
    Table > .datatable--header { background: $panel; color: $pt-muted; text-style: bold; }
    Table > .datatable--cursor { background: $primary 22%; color: $foreground; text-style: none; }
    Table:focus > .datatable--cursor { background: $primary 30%; }
    Table > .datatable--hover { background: $primary 10%; }
    """

    BINDINGS = [
        Binding("pageup", "page(-1)", show=False),
        Binding("pagedown", "page(1)", show=False),
    ]

    def __init__(self, **kwargs) -> None:
        super().__init__(
            cursor_type="row",
            cell_padding=1,
            cursor_foreground_priority="renderable",
            cursor_background_priority="renderable",
            **kwargs,
        )

    def _scroller(self):
        for node in self.ancestors:
            if getattr(node, "is_view", False):
                return node
        return None

    def _top_in(self, view) -> int:
        """The table's top edge in the view's virtual (scrolled) coordinates."""
        return self.region.y - view.content_region.y + int(view.scroll_y)

    def action_page(self, direction: int) -> None:
        view = self._scroller()
        if view is None:
            return (self.action_page_down if direction > 0 else self.action_page_up)()
        page = view.scrollable_content_region.height
        new_y = max(0, min(view.max_scroll_y, int(view.scroll_y) + direction * page))
        first_row = new_y - self._top_in(view) - self.header_height
        view.scroll_to(y=new_y, animate=False, immediate=True)
        if not self.row_count:
            return
        # Keep the cursor inside the newly visible slice of rows.
        first = max(0, first_row)
        last = min(self.row_count - 1, first_row + page - 1)
        if first > last:
            return
        row = min(max(self.cursor_row, first), last)
        if row != self.cursor_row:
            self._paging = True
            self.move_cursor(row=row, scroll=False)

    def watch_cursor_coordinate(self, old, new) -> None:
        super().watch_cursor_coordinate(old, new)
        self.call_after_refresh(self._reveal_cursor)

    def _reveal_cursor(self) -> None:
        view = self._scroller()
        if getattr(self, "_paging", False):
            self._paging = False
            return
        if view is None or not self.row_count or not self.has_focus:
            return
        top = self._top_in(view)
        y = top + self.header_height + self.cursor_row
        view.scroll_to_region(
            Region(0, y, 1, 1), spacing=Spacing(3, 0, 3, 0), animate=False, immediate=True
        )


def hints_text(chips, pairs: Iterable[tuple[str, str]]) -> Text:
    text = Text()
    for key, label in pairs:
        text.append(key, style=f"bold {chips.palette.hex('primary')}")
        text.append(f" {label}  ", style=chips.palette.hex("muted"))
    return text
