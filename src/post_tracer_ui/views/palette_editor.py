from __future__ import annotations

from rich.table import Table as RichTable
from rich.text import Text
from textual import on
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.widgets import Input, OptionList, Static
from textual.widgets.option_list import Option

from ..commands import Command
from ..models import Platform, PostStatus
from ..palette import TOKENS, is_color
from ..widgets.chips import ICONS
from ..widgets.common import SectionTitle
from .base import View


class PaletteEditorView(View):
    """Pick a token on the left, type a colour on the right; the UI updates live."""

    title = "Palette"

    DEFAULT_CSS = """
    PaletteEditorView #editor { height: auto; margin-top: 1; }
    PaletteEditorView #tokens {
        width: 46;
        height: auto;
        border: none;
        padding: 0;
        background: $background;
    }
    PaletteEditorView #tokens:focus { border: none; }
    PaletteEditorView #tokens > .option-list--option-highlighted { background: $primary 22%; color: $foreground; text-style: none; }
    PaletteEditorView #tokens > .option-list--option-disabled { color: $pt-accent; text-style: bold; }
    PaletteEditorView #side { width: 1fr; height: auto; padding: 0 0 0 2; }
    PaletteEditorView #token-title { text-style: bold; height: 1; }
    PaletteEditorView #token-help { color: $pt-muted; height: 1; }
    PaletteEditorView #value {
        margin-top: 1;
        border: none;
        height: 1;
        padding: 0 1;
        background: $surface;
        width: 30;
    }
    PaletteEditorView #value:focus { background: $primary 12%; }
    PaletteEditorView #value.-invalid { background: $error 25%; }
    PaletteEditorView #swatch { height: 3; margin-top: 1; width: 30; }
    PaletteEditorView #preview { height: auto; margin-top: 1; padding: 1; background: $surface; }
    """

    BINDINGS = [
        Binding("enter", "edit", "Edit colour", show=False),
        Binding("r", "reset_token", "Reset", show=False),
        Binding("R", "reset_all", "Reset all", show=False),
        Binding("x", "export", "Export", show=False),
    ]

    def __init__(self, token: str = "primary") -> None:
        super().__init__()
        self.token = token if token in TOKENS else "primary"

    def crumbs(self) -> list[str]:
        return ["Settings", "Palette", self.app.palette.name]

    def compose(self) -> ComposeResult:
        pal = self.app.palette
        yield SectionTitle("Palette", self.chips.pill(pal.name, "primary", icon=ICONS["half"]))
        yield Static(Text(f"source: {pal.source}", style=self.app.palette.hex("muted")))
        with Horizontal(id="editor"):
            olist = OptionList(id="tokens")
            group = None
            for token, (grp, _) in TOKENS.items():
                if grp != group:
                    if group is not None:
                        olist.add_option(Option("", disabled=True))
                    olist.add_option(Option(grp, disabled=True))
                    group = grp
                olist.add_option(Option(self._token_row(token), id=token))
            yield olist
            with Vertical(id="side"):
                yield Static(id="token-title")
                yield Static(id="token-help")
                yield Input(id="value", placeholder="#rrggbb or a colour name")
                yield Static(id="swatch")
                yield SectionTitle("Preview")
                yield Static(id="preview")

    def on_mount(self) -> None:
        super().on_mount()
        olist = self.query_one("#tokens", OptionList)
        olist.highlighted = olist.get_option_index(self.token)
        self._show_token()

    def focus_default(self) -> None:
        self.query_one("#tokens").focus(scroll_visible=False)

    def select_token(self, token: str) -> None:
        olist = self.query_one("#tokens", OptionList)
        olist.highlighted = olist.get_option_index(token)
        olist.focus()

    def _token_row(self, token: str) -> RichTable:
        pal = self.app.palette
        grid = RichTable.grid(expand=True, padding=(0, 1))
        grid.add_column(width=4)
        grid.add_column(ratio=1)
        grid.add_column(justify="right")
        muted = pal.hex("muted")
        if pal.is_overridden(token):
            mark = Text(" •", style=f"bold {pal.hex('warning')}")
        elif source := pal.derived_from(token):
            mark = Text(f" → {source}", style=muted)
        else:
            mark = Text("")
        grid.add_row(Text("    ", style=f"on {pal.hex(token)}"), Text(token) + mark, Text(pal.hex(token), style=muted))
        return grid

    def _refresh_rows(self) -> None:
        olist = self.query_one("#tokens", OptionList)
        for token in TOKENS:
            olist.replace_option_prompt(token, self._token_row(token))

    def _show_token(self) -> None:
        pal, chips = self.app.palette, self.chips
        group, help_text = TOKENS[self.token]
        title = Text(self.token, style="bold")
        if pal.is_overridden(self.token):
            title.append(" ")
            title.append_text(chips.badge("modified", "warning"))
        elif source := pal.derived_from(self.token):
            title.append(" ")
            title.append_text(chips.pill(f"follows {source}", "muted"))
        self.query_one("#token-title", Static).update(title)
        self.query_one("#token-help", Static).update(f"{group} · {help_text}")
        value = self.query_one("#value", Input)
        with value.prevent(Input.Changed):
            value.value = pal.hex(self.token)
        value.remove_class("-invalid")
        self.query_one("#swatch", Static).styles.background = pal.hex(self.token)
        self._render_preview()

    def _render_preview(self) -> None:
        c = self.chips
        lines = [
            c.join(*(c.status(s) for s in PostStatus)),
            c.join(*(c.platform(p) for p in Platform)),
            c.join(c.badge("24h", "primary"), c.badge("info", "info"), c.delta(1520, str),
                   c.delta(-12, str), c.keycap("ctrl+p")),
            Text.assemble(("Body text ", self.app.palette.hex("foreground")),
                          ("muted hint ", self.app.palette.hex("muted")),
                          ("accent heading", f"bold {self.app.palette.hex('accent')}")),
        ]
        self.query_one("#preview", Static).update(Text("\n").join(lines))

    @on(OptionList.OptionHighlighted, "#tokens")
    def _highlighted(self, event: OptionList.OptionHighlighted) -> None:
        if event.option.id:
            self.token = event.option.id
            self._show_token()

    @on(OptionList.OptionSelected, "#tokens")
    def action_edit(self) -> None:
        value = self.query_one("#value", Input)
        value.focus()
        value.select_all()

    @on(Input.Changed, "#value")
    def _typed(self, event: Input.Changed) -> None:
        ok = is_color(event.value.strip())
        event.input.set_class(not ok and bool(event.value), "-invalid")
        if ok:
            self.query_one("#swatch", Static).styles.background = event.value.strip()

    @on(Input.Submitted, "#value")
    def _apply(self, event: Input.Submitted) -> None:
        value = event.value.strip()
        if not is_color(value):
            self.app.notify(f"'{value}' isn't a colour", severity="error")
            return
        self.app.set_palette_color(self.token, value)
        self.query_one("#tokens").focus()

    def on_palette_changed(self) -> None:
        """Called by the app after any palette change: update in place, keep focus."""
        self._refresh_rows()
        self._show_token()
        self.query_one(SectionTitle).update(
            Text("Palette ") + self.chips.pill(self.app.palette.name, "primary", icon=ICONS["half"])
        )

    def hints(self):
        return [("enter", "edit"), ("r", "reset"), ("R", "reset all"), ("x", "export"), ("esc", "back")]

    def commands(self) -> list[Command]:
        return [
            Command("palette.reset_token", f"Reset '{self.token}'", "Palette", self.action_reset_token, "r"),
            Command("palette.reset_all", "Reset all colour overrides", "Palette", self.action_reset_all, "R"),
            Command("palette.export", "Export palette to JSON file", "Palette", self.action_export, "x"),
        ]

    def action_reset_token(self) -> None:
        self.app.set_palette_color(self.token, None)

    def action_reset_all(self) -> None:
        self.app.reset_palette()

    def action_export(self) -> None:
        self.app.export_palette()
