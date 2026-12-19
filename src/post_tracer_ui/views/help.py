from __future__ import annotations

from rich.table import Table as RichTable
from rich.text import Text
from textual.app import ComposeResult
from textual.widgets import Static

from ..widgets.common import SectionTitle
from .base import View

GLOBAL_KEYS = [
    ("ctrl+p", "Command palette"),
    ("ctrl+q", "Quit"),
    ("pgup / pgdn", "Scroll the current view"),
    ("1 2 3", "Campaigns, Posts, Settings"),
    ("ctrl+r", "Reload the current view from the API"),
    ("esc", "Back / close dialog"),
    ("?", "This screen"),
    ("tab / shift+tab", "Move focus"),
]

PALETTE_KEYS = [
    ("type", "Fuzzy filter; title matches rank highest"),
    ("↑ ↓  ctrl+k ctrl+j", "Move selection (skips category headers)"),
    ("pgup / pgdn", "Page through results"),
    ("enter", "Run command"),
    ("esc", "Close"),
]


class HelpView(View):
    title = "Keybindings"

    def _table(self, rows) -> RichTable:
        grid = RichTable.grid(padding=(0, 2))
        grid.add_column(width=22, justify="right")
        grid.add_column()
        for key, label in rows:
            grid.add_row(self.chips.keycap(key), Text(label))
        return grid

    def compose(self) -> ComposeResult:
        yield SectionTitle("Global")
        yield Static(self._table(GLOBAL_KEYS), classes="lead")
        yield SectionTitle("Command palette")
        yield Static(self._table(PALETTE_KEYS), classes="lead")
        yield SectionTitle("In this view")
        yield Static(Text("Each view shows its own keys in the status bar, and lists them in the palette.",
                          style=self.app.palette.hex("muted")), classes="lead")
