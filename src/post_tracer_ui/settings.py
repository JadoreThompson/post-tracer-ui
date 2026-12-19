"""User settings, persisted as JSON in the user config directory."""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path

from platformdirs import user_config_dir

PILL_CAPS = ("none", "round")
BADGE_VARIANTS = ("soft", "solid")


def config_dir() -> Path:
    override = os.environ.get("POST_TRACER_UI_HOME")
    return Path(override) if override else Path(user_config_dir("post-tracer-ui", appauthor=False))


@dataclass
class Settings:
    palette: str = "midnight"
    # Empty means "use the default" (shown as the input's placeholder).
    api_base_url: str = ""
    show_scrollbars: bool = False
    pill_caps: str = "none"
    badge_variant: str = "soft"
    show_chart_legend: bool = True
    # Per-palette colour overrides: {palette_name: {token: "#rrggbb"}}
    overrides: dict[str, dict[str, str]] = field(default_factory=dict)

    @property
    def path(self) -> Path:
        return config_dir() / "settings.json"

    @classmethod
    def load(cls) -> Settings:
        settings = cls()
        try:
            raw = json.loads(settings.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return settings
        known = {f.name for f in fields(cls)}
        for key, value in raw.items() if isinstance(raw, dict) else ():
            if key in known:
                setattr(settings, key, value)
        if settings.pill_caps not in PILL_CAPS:
            settings.pill_caps = "none"
        if settings.badge_variant not in BADGE_VARIANTS:
            settings.badge_variant = "soft"
        return settings

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(asdict(self), indent=2), encoding="utf-8")
