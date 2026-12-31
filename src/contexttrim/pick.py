"""Choose sentences, best first, until the budget is full."""
from __future__ import annotations

from .clues import length


def size(pages: list[dict]) -> int:
    """All the words sent today, headings included."""
    return sum(length(p.get("title", "")) + sum(map(length, p["sentences"])) for p in pages if p["sentences"])


def choose(pages: list[dict], places: list[tuple[int, int]], scores: list[float], budget: int) -> set[tuple[int, int]]:
    """A page's heading is paid for when its first sentence is taken. A sentence that does not fit is skipped."""
    left, kept, opened = budget, set(), set()
    for i in sorted(range(len(places)), key=lambda i: (-scores[i], i)):
        p, s = places[i]
        cost = length(pages[p]["sentences"][s]) + (0 if p in opened else length(pages[p].get("title", "")))
        if cost <= left:
            kept.add((p, s))
            opened.add(p)
            left -= cost
    return kept
