"""Display formatting helpers."""

from __future__ import annotations

from datetime import UTC, datetime


def compact(n: int | None) -> str:
    if n is None:
        return "—"
    sign = "-" if n < 0 else ""
    n = abs(n)
    for div, suffix in ((1_000_000_000, "B"), (1_000_000, "M"), (1_000, "k")):
        if n >= div:
            value = f"{n / div:.1f}".rstrip("0").rstrip(".")
            return f"{sign}{value}{suffix}"
    return f"{sign}{n}"


def signed(n: int | None) -> str:
    if n is None:
        return "—"
    return ("+" if n > 0 else "") + compact(n)


def ago(when: datetime | None, now: datetime | None = None) -> str:
    if when is None:
        return "—"
    now = now or datetime.now(UTC)
    seconds = int((now - when).total_seconds())
    future = seconds < 0
    seconds = abs(seconds)
    for unit, size in (("d", 86400), ("h", 3600), ("m", 60)):
        if seconds >= size:
            text = f"{seconds // size}{unit}"
            break
    else:
        text = "now"
        return text
    return f"in {text}" if future else f"{text} ago"


def stamp(when: datetime | None) -> str:
    return when.astimezone().strftime("%Y-%m-%d %H:%M") if when else "—"


def short_url(url: str, width: int = 48) -> str:
    text = url.split("://", 1)[-1].removeprefix("www.")
    return text if len(text) <= width else text[: width - 1] + "…"
