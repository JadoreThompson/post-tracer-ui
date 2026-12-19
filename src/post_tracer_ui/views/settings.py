from __future__ import annotations

from rich.table import Table as RichTable
from rich.text import Text
from textual.app import ComposeResult
from textual.binding import Binding
from textual.widgets import OptionList, Static
from textual.widgets.option_list import Option

from ..commands import Command
from ..widgets.chips import ICONS
from ..widgets.common import SectionTitle
from .base import View


class SettingsView(View):
    """Settings as a navigable list; enter toggles or opens a picker."""

    title = "Settings"

    DEFAULT_CSS = """
    SettingsView OptionList {
        height: auto;
        margin-top: 1;
        border: none;
        padding: 0;
        background: $background;
    }
    SettingsView OptionList:focus { border: none; }
    SettingsView OptionList > .option-list--option { padding: 0 1; }
    SettingsView OptionList > .option-list--option-highlighted { background: $primary 22%; color: $foreground; text-style: none; }
    SettingsView .path { color: $pt-muted; margin-top: 1; height: auto; }
    """

    BINDINGS = [Binding("space", "activate", show=False)]

    ROWS = [
        ("palette", "Colour palette", "Base palette for the whole UI"),
        ("edit_palette", "Edit palette colours", "Adjust any colour token live"),
        ("show_scrollbars", "Show scrollbars", "Scrolling always works with pgup/pgdn"),
        ("pill_caps", "Pill end caps", "none works everywhere, round needs a Nerd Font"),
        ("badge_variant", "Badge style", "soft tinted or solid filled badges and pills"),
        ("show_chart_legend", "Chart legend", "Legend on post charts; colours live in the palette"),
    ]

    def compose(self) -> ComposeResult:
        s = self.app.settings
        yield SectionTitle("Settings")
        olist = OptionList(id="settings")
        for key, label, help_text in self.ROWS:
            olist.add_option(Option(self._row(key, label, help_text), id=key))
        yield olist
        yield SectionTitle("Preview")
        yield Static(self._preview(), id="preview")
        muted = self.app.palette.hex("muted")
        paths = RichTable.grid(padding=(0, 2))
        paths.add_column(width=14, no_wrap=True)
        paths.add_column()
        paths.add_row(Text("Settings file", style=muted), str(s.path))
        paths.add_row(Text("Palettes dir", style=muted), str(self.app.palette_dir))
        yield Static(paths, classes="path")

    def focus_default(self) -> None:
        self.query_one("#settings").focus(scroll_visible=False)

    def _value(self, key: str) -> Text:
        s, chips = self.app.settings, self.chips
        if key == "palette":
            return chips.pill(s.palette, "primary", icon=ICONS["half"])
        if key == "edit_palette":
            n = len(s.overrides.get(s.palette, {}))
            return chips.pill(f"{n} override{'s' * (n != 1)}", "info") if n else chips.pill("none", "muted")
        if key in ("show_scrollbars", "show_chart_legend"):
            on = getattr(s, key)
            return chips.pill("On", "success", icon=ICONS["dot"]) if on else chips.pill("Off", "muted", icon=ICONS["ring"])
        return chips.pill(getattr(s, key), "info")

    def _row(self, key: str, label: str, help_text: str) -> RichTable:
        grid = RichTable.grid(expand=True, padding=(0, 2))
        grid.add_column(width=24, no_wrap=True)
        grid.add_column(ratio=1, no_wrap=True, overflow="ellipsis")
        grid.add_column(justify="right", no_wrap=True)
        grid.add_row(Text(label, style="bold"), Text(help_text, style=self.app.palette.hex("muted")), self._value(key))
        return grid

    def _preview(self) -> Text:
        from ..models import Platform, PostStatus

        c = self.chips
        line1 = c.join(*(c.status(s) for s in PostStatus))
        line2 = c.join(*(c.platform(p) for p in Platform))
        line3 = c.join(c.badge("24h", "primary"), c.badge("new", "info"), c.badge("3", "muted"),
                       c.delta(1200, str), c.delta(-40, str), c.keycap("ctrl+p"))
        return Text("\n").join([line1, line2, line3])

    def hints(self):
        return [("enter", "change"), ("↑↓", "move")]

    def commands(self) -> list[Command]:
        return []

    def on_option_list_option_selected(self, event: OptionList.OptionSelected) -> None:
        self._activate(event.option.id)

    def action_activate(self) -> None:
        olist = self.query_one("#settings", OptionList)
        if olist.highlighted is not None:
            self._activate(olist.get_option_at_index(olist.highlighted).id)

    def _activate(self, key: str | None) -> None:
        app = self.app
        if key == "palette":
            app.action_pick_palette()
        elif key == "edit_palette":
            app.action_edit_palette()
        elif key == "show_scrollbars":
            app.action_toggle_scrollbars()
        elif key == "show_chart_legend":
            app.action_toggle_chart_legend()
        elif key == "pill_caps":
            app.cycle_setting("pill_caps")
        elif key == "badge_variant":
            app.cycle_setting("badge_variant")

    async def reload(self) -> None:
        olist = self.query_one("#settings", OptionList)
        highlighted = olist.highlighted
        await super().reload()
        olist = self.query_one("#settings", OptionList)
        olist.highlighted = highlighted
