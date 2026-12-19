"""Tiny fuzzy matcher used by the command palette."""

from __future__ import annotations


def score(query: str, text: str) -> float | None:
    """Score `text` against `query`; None if it is not a subsequence match."""
    if not query:
        return 0.0
    q, t = query.lower(), text.lower()
    if not t:
        return None
    if q in t:
        start = t.index(q)
        bonus = 12 if start == 0 or not t[start - 1].isalnum() else 6
        return 100 + bonus + len(q) * 4 - len(t) * 0.05
    total, ti, prev = 0.0, 0, -2
    for ch in q:
        found = t.find(ch, ti)
        if found < 0:
            return None
        total += 1
        if found == prev + 1:
            total += 3
        if found == 0 or not t[found - 1].isalnum():
            total += 4
        total -= min(found - ti, 5) * 0.3
        prev, ti = found, found + 1
    return total


def weighted(query: str, title: str, category: str = "", extra: str = "") -> float | None:
    """Title matches count double, as in opencode's palette."""
    parts = [(title, 2.0), (category, 1.0), (extra, 1.0)]
    scores = [(score(query, text), weight) for text, weight in parts if text]
    hits = [s * w for s, w in scores if s is not None]
    if not hits:
        # Allow a query to span title + category, e.g. "post open".
        combined = score(query, f"{category} {title} {extra}")
        return combined * 0.5 if combined is not None else None
    return sum(hits)
