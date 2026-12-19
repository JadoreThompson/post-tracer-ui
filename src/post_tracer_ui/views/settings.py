from __future__ import annotations

from rich.table import Table as RichTable
from rich.text import Text
from textual.app import ComposeResult
from textual.binding import Binding
from textual import on
from textual.validation import Function
from textual.widgets import Input, OptionList, Static
from textual.widgets.option_list import Option

from ..api import DEFAULT_BASE_URL, normalize_base_url, validate_base_url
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
    SettingsView .field-label { margin-top: 1; height: 1; }
    SettingsView #base-url {
        border: none;
        height: 1;
        padding: 0 1;
        margin-top: 1;
        background: $surface;
        width: 60;
    }
    SettingsView #base-url:focus { background: $primary 12%; }
    SettingsView #base-url.-invalid { background: $error 20%; }
    SettingsView #base-url > .input--placeholder { color: $pt-muted; }
    SettingsView #api-status { height: auto; margin-top: 1; }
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
        yield SectionTitle("API")
        yield Static(
            Text.assemble(("Base URL", "bold"), ("  where the Post Tracer API is running", self.app.palette.hex("muted"))),
            classes="field-label",
        )
        yield Input(
            s.api_base_url,
            placeholder=DEFAULT_BASE_URL,
            id="base-url",
            validators=[Function(lambda v: not v.strip() or validate_base_url(v.strip()) is None,
                                 "Use an absolute http(s) URL")],
        )
        yield Static(self._api_status(), id="api-status")
        yield SectionTitle("Appearance")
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
        if not isinstance(self.app.focused, Input):
            self.query_one("#settings").focus(scroll_visible=False)

    def _api_status(self) -> Text:
        app, chips = self.app, self.chips
        muted = app.palette.hex("muted")
        if app.mock:
            return chips.join(chips.pill("mock data", "warning"),
                              Text("running with --mock; the base URL is saved for next time", style=muted))
        ok, message = app.connection
        state = (chips.pill("connected", "success", icon=ICONS["dot"]) if ok
                 else chips.pill("unreachable", "error", icon=ICONS["dot"]) if ok is False
                 else chips.pill("not checked", "muted", icon=ICONS["ring"]))
        source = " (from --base-url for this run)" if app.base_url_overridden else ""
        text = chips.join(state, Text(f"using {app.base_url}{source}", style=muted))
        if ok is False and message:
            text.append(f"\n{message}", style=muted)
        text.append("\nenter", style=f"bold {app.palette.hex('primary')}")
        text.append(" save and reconnect  ·  leave empty for the default", style=muted)
        return text

    @on(Input.Submitted, "#base-url")
    def _url_submitted(self, event: Input.Submitted) -> None:
        value = event.value.strip()
        if value and (error := validate_base_url(value)):
            self.app.notify(error, title="Base URL", severity="error")
            return
        value = normalize_base_url(value) if value else value
        self.query_one("#base-url", Input).value = value
        self.app.set_base_url(value)
        self.query_one("#settings").focus()

    def refresh_api_status(self) -> None:
        if status := self.query("#api-status"):
            status.first().update(self._api_status())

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
        return [("enter", "change / save"), ("tab", "next field"), ("↑↓", "move")]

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
