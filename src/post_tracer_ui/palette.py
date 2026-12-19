"""Colour palettes.

A palette is a flat mapping of *tokens* to colours. Everything the UI draws —
Textual's theme, badges, pills, platform colours — is derived from it, so a
palette can be swapped or edited at runtime and the whole UI follows.

Palettes come from three places, later ones winning:
  1. Built-ins below.
  2. JSON files in `<config dir>/palettes/*.json`
     (`{"name": "...", "dark": true, "colors": {"primary": "#..."}}`).
  3. Per-token overrides stored in settings (edited in-app).
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from textual.color import Color
from textual.theme import Theme

from .settings import config_dir

# token -> (group, description)
TOKENS: dict[str, tuple[str, str]] = {
    "primary": ("Interface", "Focus, selection and headings"),
    "secondary": ("Interface", "Secondary highlights"),
    "accent": ("Interface", "Category headers and links"),
    "background": ("Interface", "App background"),
    "surface": ("Interface", "Cards and dialogs"),
    "panel": ("Interface", "Header, footer and table headers"),
    "foreground": ("Interface", "Body text"),
    "muted": ("Interface", "Secondary text and hints"),
    "border": ("Interface", "Borders and dividers"),
    "success": ("Status", "Active posts, positive deltas"),
    "warning": ("Status", "Not found, stale samples"),
    "error": ("Status", "Errors, destructive actions"),
    "info": ("Status", "Neutral badges"),
    "tiktok": ("Platforms", "TikTok pill"),
    "instagram": ("Platforms", "Instagram pill"),
    "youtube": ("Platforms", "YouTube pill"),
    "facebook": ("Platforms", "Facebook pill"),
    "x": ("Platforms", "X pill"),
    "threads": ("Platforms", "Threads pill"),
    "chart-background": ("Chart", "Plot area background"),
    "chart-line": ("Chart", "Views line"),
    "chart-marker": ("Chart", "24h / 48h window markers"),
    "chart-axis": ("Chart", "Axis lines"),
    "chart-axis-focus": ("Chart", "Axis lines while the chart is focused"),
    "chart-ticks": ("Chart", "Tick labels"),
    "chart-labels": ("Chart", "Axis titles"),
    "legend-text": ("Chart", "Legend text"),
    "legend-border": ("Chart", "Legend border"),
    "legend-background": ("Chart", "Legend background"),
}

# Tokens that follow another token unless a palette or override sets them, so
# existing palettes keep working and a chart can still be themed on its own.
DERIVED: dict[str, str] = {
    "chart-background": "surface",
    "chart-line": "primary",
    "chart-marker": "accent",
    "chart-axis": "border",
    "chart-axis-focus": "primary",
    "chart-ticks": "muted",
    "chart-labels": "muted",
    "legend-text": "foreground",
    "legend-border": "border",
    "legend-background": "surface",
}

_PLATFORMS_DARK = {
    "tiktok": "#25f4ee",
    "instagram": "#e1306c",
    "youtube": "#ff4e45",
    "facebook": "#4c8bf5",
    "x": "#d0d4dc",
    "threads": "#b78cff",
}

BUILTINS: dict[str, dict] = {
    "midnight": {
        "dark": True,
        "colors": {
            "primary": "#7aa2ff",
            "secondary": "#9d7cd8",
            "accent": "#f5a97f",
            "background": "#0e1117",
            "surface": "#161b24",
            "panel": "#1c2230",
            "foreground": "#dfe3ec",
            "muted": "#7c8597",
            "border": "#2a3242",
            "success": "#7fd88f",
            "warning": "#f2c46d",
            "error": "#f07178",
            "info": "#6cc4e8",
            **_PLATFORMS_DARK,
        },
    },
    "ember": {
        "dark": True,
        "colors": {
            "primary": "#ff9e64",
            "secondary": "#e0af68",
            "accent": "#f7768e",
            "background": "#16110f",
            "surface": "#1f1815",
            "panel": "#29201c",
            "foreground": "#eee2d8",
            "muted": "#9a8a7e",
            "border": "#3a2e28",
            "success": "#a6d189",
            "warning": "#e5c890",
            "error": "#e78284",
            "info": "#8caaee",
            **_PLATFORMS_DARK,
        },
    },
    "paper": {
        "dark": False,
        "colors": {
            "primary": "#3b5bdb",
            "secondary": "#7048e8",
            "accent": "#d9480f",
            "background": "#fafaf8",
            "surface": "#f1f1ee",
            "panel": "#e7e7e2",
            "foreground": "#1f2328",
            "muted": "#6e7681",
            "border": "#d0d0c8",
            "success": "#2b8a3e",
            "warning": "#b8860b",
            "error": "#c92a2a",
            "info": "#1c7ed6",
            "tiktok": "#0aa6a1",
            "instagram": "#c2185b",
            "youtube": "#d32f2f",
            "facebook": "#1877f2",
            "x": "#14171a",
            "threads": "#7b3fe4",
        },
    },
}

DEFAULT = "midnight"


def is_color(value: str) -> bool:
    try:
        Color.parse(value)
    except Exception:
        return False
    return True


@dataclass
class Palette:
    name: str
    dark: bool
    base: dict[str, str]
    overrides: dict[str, str] = field(default_factory=dict)
    source: str = "built-in"

    @property
    def colors(self) -> dict[str, str]:
        overrides = {k: v for k, v in self.overrides.items() if k in TOKENS and is_color(v)}
        merged = {**BUILTINS[DEFAULT]["colors"], **self.base, **overrides}
        for token, source in DERIVED.items():
            if token not in self.base and token not in overrides:
                merged[token] = merged[source]
        return merged

    def derived_from(self, token: str) -> str | None:
        """The token this one currently follows, if it isn't set explicitly."""
        if token in DERIVED and token not in self.base and token not in self.overrides:
            return DERIVED[token]
        return None

    def hex(self, token: str) -> str:
        return Color.parse(self.colors[token]).hex

    def color(self, token: str) -> Color:
        return Color.parse(self.colors[token])

    def is_overridden(self, token: str) -> bool:
        return token in self.overrides

    def to_theme(self) -> Theme:
        c = self.colors
        return Theme(
            name=f"pt-{self.name}",
            dark=self.dark,
            primary=c["primary"],
            secondary=c["secondary"],
            accent=c["accent"],
            background=c["background"],
            surface=c["surface"],
            panel=c["panel"],
            foreground=c["foreground"],
            success=c["success"],
            warning=c["warning"],
            error=c["error"],
            boost=None,
            variables=css_variables(c),
        )


def css_variables(colors: dict[str, str]) -> dict[str, str]:
    """Extra `$pt-*` variables usable from TCSS."""
    return {f"pt-{token}": colors[token] for token in TOKENS} | {
        "border": colors["border"],
        "footer-key-foreground": colors["primary"],
        "input-selection-background": colors["primary"] + " 35%",
    }


def default_css_variables() -> dict[str, str]:
    spec = BUILTINS[DEFAULT]
    return css_variables(Palette(DEFAULT, spec["dark"], dict(spec["colors"])).colors)


def palette_dir() -> Path:
    return config_dir() / "palettes"


def load_palettes(overrides: dict[str, dict[str, str]] | None = None) -> dict[str, Palette]:
    overrides = overrides or {}
    palettes = {
        name: Palette(name, spec["dark"], dict(spec["colors"]), dict(overrides.get(name, {})))
        for name, spec in BUILTINS.items()
    }
    directory = palette_dir()
    if directory.is_dir():
        for path in sorted(directory.glob("*.json")):
            try:
                spec = json.loads(path.read_text(encoding="utf-8"))
                name = str(spec.get("name") or path.stem)
                colors = {k: v for k, v in dict(spec.get("colors", {})).items() if k in TOKENS and is_color(v)}
            except (OSError, ValueError, AttributeError):
                continue
            palettes[name] = Palette(
                name, bool(spec.get("dark", True)), colors, dict(overrides.get(name, {})), source=str(path)
            )
    return palettes


def export_palette(palette: Palette) -> Path:
    """Write the effective palette to the palettes dir so it can be hand-edited."""
    directory = palette_dir()
    directory.mkdir(parents=True, exist_ok=True)
    name = palette.name if palette.source != "built-in" else f"{palette.name}-custom"
    path = directory / f"{name}.json"
    # Tokens still following another token stay linked in the exported file.
    colors = {k: v for k, v in palette.colors.items() if palette.derived_from(k) is None}
    path.write_text(
        json.dumps({"name": name, "dark": palette.dark, "colors": colors}, indent=2), encoding="utf-8"
    )
    return path
