"""Badges and pills, rendered as Rich text so they work in any widget or table cell.

Like their HTML counterparts:
  * a **badge** is a compact rectangular label (`ACTIVE`, `24H`, counts).
  * a **pill** is a rounded label (`● Active`, `TikTok`).

Both come in two variants, picked in settings:
  * ``soft``  – tinted background, coloured text (default).
  * ``solid`` – filled background, contrasting text.

Every chip has the same geometry: one cell of padding either side of the
label on a full-cell background, so badges, pills and keycaps line up with
each other and with text. Pills may optionally use rounded powerline caps
(``round``, Nerd Font required); the default ``none`` works in any font.

Icons are drawn from one glyph family (geometric shapes) and always sit
before the label, separated by a single space.
"""

from __future__ import annotations

from rich.style import Style
from rich.text import Text
from textual.color import Color

from ..models import Platform, PostStatus
from ..palette import Palette

CAPS = {
    "none": ("", ""),
    "round": ("\ue0b6", "\ue0b4"),
}

ICONS = {
    "dot": "●",
    "ring": "○",
    "up": "▲",
    "down": "▼",
    "flat": "■",
    "diamond": "◆",
    "half": "◐",
    "check": "✓",
}

STATUS_TONE = {
    PostStatus.ACTIVE: "success",
    PostStatus.NOT_FOUND: "warning",
    PostStatus.ERROR: "error",
}


class Chips:
    def __init__(self, palette: Palette, caps: str = "none", variant: str = "soft") -> None:
        self.palette = palette
        self.caps = caps if caps in CAPS else "none"
        self.variant = variant

    # -- colour maths ------------------------------------------------------
    def _colors(self, tone: str, variant: str | None = None) -> tuple[Color, Color]:
        """Return (background, foreground) for a tone."""
        color = self.palette.color(tone)
        base = self.palette.color("background")
        if (variant or self.variant) == "solid":
            return color, color.get_contrast_text(1.0)
        return base.blend(color, 0.22), color

    def _style(self, tone: str, variant: str | None = None, bold: bool = False) -> Style:
        bg, fg = self._colors(tone, variant)
        return Style(color=fg.rich_color, bgcolor=bg.rich_color, bold=bold)

    # -- primitives --------------------------------------------------------
    def badge(self, label: str, tone: str = "info", variant: str | None = None) -> Text:
        return Text(f" {label.upper()} ", style=self._style(tone, variant, bold=True), end="")

    def pill(self, label: str, tone: str = "info", icon: str | None = None, variant: str | None = None) -> Text:
        style = self._style(tone, variant)
        bg, _ = self._colors(tone, variant)
        left, right = CAPS[self.caps]
        cap = Style(color=bg.rich_color)
        body = f"{icon} {label}" if icon else label
        text = Text(end="")
        if left:
            text.append(left, cap)
            text.append(body, style)
            text.append(right, cap)
        else:
            text.append(f" {body} ", style)
        return text

    def keycap(self, key: str) -> Text:
        """A keyboard key, e.g. `ctrl+p`."""
        return Text(f" {key} ", style=self._style("muted", "soft", bold=True), end="")

    # -- domain helpers ----------------------------------------------------
    def status(self, status: PostStatus) -> Text:
        return self.pill(status.label, STATUS_TONE[status], icon=ICONS["dot"])

    def platform(self, platform: Platform) -> Text:
        return self.pill(platform.label, platform.value)

    def delta(self, value: int | None, fmt) -> Text:
        if value is None:
            return self.badge("—", "muted")
        tone = "success" if value > 0 else "error" if value < 0 else "muted"
        arrow = ICONS["up"] if value > 0 else ICONS["down"] if value < 0 else ICONS["flat"]
        return self.pill(fmt(abs(value)), tone, icon=arrow)

    def count(self, n: int, tone: str = "info") -> Text:
        return self.badge(str(n), tone)

    @staticmethod
    def join(*parts: Text | None, sep: str = " ") -> Text:
        """Chips separated by exactly one space (the house spacing)."""
        return Text(sep, end="").join(p for p in parts if p is not None)
