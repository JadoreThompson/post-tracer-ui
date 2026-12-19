"""Commands surfaced in the command palette."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

# Contextual categories come first so the relevant actions sit at the top.
CATEGORY_ORDER = [
    "Campaign",
    "Post",
    "Filter",
    "Palette",
    "Navigate",
    "Appearance",
    "System",
]


@dataclass
class Command:
    id: str
    title: str
    category: str
    run: Callable[[], Any]
    key: str = ""
    description: str = ""
    search: str = ""


def category_rank(category: str) -> int:
    try:
        return CATEGORY_ORDER.index(category)
    except ValueError:
        return len(CATEGORY_ORDER)
