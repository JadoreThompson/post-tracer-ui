"""An opencode-style select dialog: search box over a categorised list.

Used for the command palette and for every picker (palettes, filters, ...).

    ┌──────────────────────────────────────────────┐
    │ Commands                                 esc │
    │ > search                                     │
    │                                              │
    │ Campaign                                     │
    │ ▌ New campaign                             n │
    │   Edit campaign                            e │
    │                                              │
    │ Navigate                                     │
    │   Dashboard                                1 │
    │ ...                                          │
    │ ↑↓ move  enter select  pgup/pgdn page        │
    └──────────────────────────────────────────────┘
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any, Generic, TypeVar

from rich.table import Table
from rich.text import Text
from textual import on
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.screen import ModalScreen
from textual.widgets import Input, Label, OptionList, Static
from textual.widgets.option_list import Option

from .. import fuzzy
from ..commands import category_rank

T = TypeVar("T")


@dataclass
class SelectOption(Generic[T]):
    title: str
    value: T
    description: str = ""
    category: str = ""
    footer: str = ""
    search: str = ""
    current: bool = False


class SelectDialog(ModalScreen[T | None], Generic[T]):
    DEFAULT_CSS = """
    SelectDialog {
        align: center top;
        background: $background 60%;
    }
    SelectDialog > #dialog {
        width: 72;
        max-width: 90%;
        height: auto;
        max-height: 80%;
        margin-top: 3;
        padding: 1 2;
        background: $surface;
        border: none;
    }
    SelectDialog #header { height: 1; }
    SelectDialog #title { width: 1fr; text-style: bold; color: $foreground; }
    SelectDialog #esc { width: auto; color: $pt-muted; }
    SelectDialog Input {
        margin: 1 0;
        border: none;
        height: 1;
        padding: 0 1;
        background: $panel;
    }
    SelectDialog Input:focus { border: none; background: $panel; }
    SelectDialog OptionList {
        height: auto;
        max-height: 60vh;
        border: none;
        padding: 0;
        background: $surface;
    }
    SelectDialog OptionList:focus { border: none; }
    SelectDialog OptionList > .option-list--option-highlighted {
        background: $primary 25%;
        color: $foreground;
        text-style: none;
    }
    SelectDialog OptionList:focus > .option-list--option-highlighted {
        background: $primary 25%;
    }
    SelectDialog OptionList > .option-list--option-disabled {
        color: $pt-accent;
        text-style: bold;
    }
    SelectDialog #empty { color: $pt-muted; padding: 0 1; display: none; }
    SelectDialog #empty.-visible { display: block; }
    SelectDialog #hints { color: $pt-muted; margin-top: 1; height: 1; }
    """

    BINDINGS = [
        Binding("escape", "cancel", "Close", show=False),
        Binding("up,ctrl+k", "move(-1)", show=False, priority=True),
        Binding("down,ctrl+j", "move(1)", show=False, priority=True),
        Binding("pageup", "page(-1)", show=False, priority=True),
        Binding("pagedown", "page(1)", show=False, priority=True),
    ]

    def __init__(
        self,
        title: str,
        options: Sequence[SelectOption[T]],
        *,
        placeholder: str = "Search",
        on_move: Callable[[T], Any] | None = None,
        hints: Sequence[tuple[str, str]] = (("↑↓", "move"), ("enter", "select"), ("pgup/pgdn", "page")),
    ) -> None:
        super().__init__()
        self.dialog_title = title
        self.options = list(options)
        self.placeholder = placeholder
        self.on_move = on_move
        self.hints = hints
        self._visible: list[SelectOption[T]] = []

    def compose(self) -> ComposeResult:
        with Vertical(id="dialog"):
            with Horizontal(id="header"):
                yield Label(self.dialog_title, id="title")
                yield Label("esc", id="esc")
            yield Input(placeholder=self.placeholder, id="search")
            yield OptionList(id="list")
            yield Static("No matches", id="empty")
            yield Static(self._hint_text(), id="hints")

    def _hint_text(self) -> Text:
        text = Text()
        for key, label in self.hints:
            text.append(key, style="bold")
            text.append(f" {label}   ")
        return text

    def on_mount(self) -> None:
        self.query_one("#list", OptionList).can_focus = False
        self._populate("")
        current = next((i for i, o in enumerate(self._visible) if o.current), None)
        if current is not None:
            self._highlight_value_index(current)

    # -- filtering -----------------------------------------------------------
    def _filtered(self, query: str) -> list[tuple[str, list[SelectOption[T]]]]:
        groups: dict[str, list[tuple[float, int, SelectOption[T]]]] = {}
        for index, option in enumerate(self.options):
            s = fuzzy.weighted(query, option.title, option.category, f"{option.description} {option.search}")
            if s is None:
                continue
            groups.setdefault(option.category, []).append((s, index, option))
        ordered: list[tuple[str, list[SelectOption[T]]]] = []
        for category, items in groups.items():
            if query:
                items.sort(key=lambda x: (-x[0], x[1]))
            ordered.append((category, [o for _, _, o in items]))
        if query:
            best = {c: max(fuzzy.weighted(query, o.title, o.category) or 0 for o in opts) for c, opts in ordered}
            ordered.sort(key=lambda g: (-best[g[0]], category_rank(g[0])))
        return ordered

    def _row(self, option: SelectOption[T]) -> Table:
        grid = Table.grid(expand=True, padding=(0, 1))
        grid.add_column(width=1)
        grid.add_column(ratio=1, no_wrap=True, overflow="ellipsis")
        grid.add_column(justify="right", no_wrap=True)
        title = Text(option.title)
        if option.description:
            title.append(f"  {option.description}", style="dim")
        marker = Text("●", style=f"bold {self.app.palette.hex('primary')}") if option.current else ""
        grid.add_row(marker, title, Text(option.footer, style="dim"))
        return grid

    def _populate(self, query: str) -> None:
        olist = self.query_one("#list", OptionList)
        olist.clear_options()
        self._visible = []
        rows: list[Option] = []
        for gi, (category, options) in enumerate(self._filtered(query)):
            if category:
                if gi:
                    rows.append(Option("", disabled=True))
                rows.append(Option(Text(category), disabled=True))
            for option in options:
                rows.append(Option(self._row(option), id=str(len(self._visible))))
                self._visible.append(option)
        olist.add_options(rows)
        self.query_one("#empty").set_class(not self._visible, "-visible")
        if self._visible:
            self._highlight_value_index(0)

    def _highlight_value_index(self, value_index: int) -> None:
        olist = self.query_one("#list", OptionList)
        olist.highlighted = olist.get_option_index(str(value_index))

    @property
    def selected(self) -> SelectOption[T] | None:
        olist = self.query_one("#list", OptionList)
        if olist.highlighted is None:
            return None
        option_id = olist.get_option_at_index(olist.highlighted).id
        return self._visible[int(option_id)] if option_id is not None else None

    # -- events --------------------------------------------------------------
    @on(Input.Changed, "#search")
    def _search_changed(self, event: Input.Changed) -> None:
        self._populate(event.value)

    @on(Input.Submitted, "#search")
    def _submit(self) -> None:
        if (option := self.selected) is not None:
            self.dismiss(option.value)

    @on(OptionList.OptionSelected)
    def _clicked(self, event: OptionList.OptionSelected) -> None:
        if event.option.id is not None:
            self.dismiss(self._visible[int(event.option.id)].value)

    @on(OptionList.OptionHighlighted)
    def _moved(self, event: OptionList.OptionHighlighted) -> None:
        if self.on_move and event.option.id is not None:
            self.on_move(self._visible[int(event.option.id)].value)

    def action_move(self, delta: int) -> None:
        olist = self.query_one("#list", OptionList)
        (olist.action_cursor_down if delta > 0 else olist.action_cursor_up)()

    def action_page(self, delta: int) -> None:
        olist = self.query_one("#list", OptionList)
        (olist.action_page_down if delta > 0 else olist.action_page_up)()

    def action_cancel(self) -> None:
        self.dismiss(None)
