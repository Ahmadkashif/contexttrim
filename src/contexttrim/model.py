"""Score sentences with small decision trees stored as plain numbers. No machine learning library is needed to run them."""
from __future__ import annotations

import json
from functools import lru_cache
from importlib.resources import files

from .clues import length, raw_words, rows, words
from .pick import choose, size
from .simple import search_both


@lru_cache(1)
def trees() -> list:
    return json.loads(files("contexttrim").joinpath("data/model.json").read_text())["trees"]


def value(row: list[float], forest=None) -> float:
    """Each node is [clue, limit, go here if at or under it, else here], or a single number at the end."""
    total = 0.0
    for tree in forest or trees():
        node = tree[0]
        while isinstance(node, list):
            node = tree[node[2] if row[node[0]] <= node[1] else node[3]]
        total += node
    return total


def learned(question: str, pages: list[dict]) -> list[float]:
    return [value(r) for r in rows(question, pages)[1]]


METHODS = {"learned": learned, "search": search_both}


def trim(question: str, pages: list[dict], max_words: int | None = None, keep: float | None = None, method: str = "learned") -> dict:
    """Shorten the pages to at most max_words, or to a share of them. Order and wording never change."""
    full = size(pages)
    if (max_words is None) == (keep is None):
        raise ValueError("give either max_words or keep")
    if keep is not None and not 0 < keep <= 1:
        raise ValueError("keep must be above 0 and at most 1")
    if max_words is not None and max_words < 1:
        raise ValueError("max_words must be at least 1")
    budget = max_words if max_words is not None else int(keep * full + 1e-9)
    places = [(p, s) for p, page in enumerate(pages) for s in range(len(page["sentences"]))]
    scores = METHODS[method](question, pages)
    kept = choose(pages, places, scores, budget)
    out = [{"title": page["title"], "sentences": [x for s, x in enumerate(page["sentences"]) if (p, s) in kept]} for p, page in enumerate(pages)]
    out = [p for p in out if p["sentences"]]
    asked = set(words(question))
    there = {w for page in pages for t in [page["title"], *page["sentences"]] for w in words(t)}
    held = {w for page in out for t in [page["title"], *page["sentences"]] for w in words(t)}
    warnings = []
    if places and not asked & there:
        warnings.append("No word of the question is on any page, so this choice is close to a guess.")
    if places and not kept:
        warnings.append("Nothing fits in this length.")
    lost = sorted((asked & there) - held)
    if kept and lost:
        warnings.append("Question words that were on the pages and are now gone: " + ", ".join(dict.fromkeys(raw for raw, w in raw_words(question) if w in lost)) + ".")
    return {"pages": out, "kept": sorted(kept), "words_before": full, "words_after": size(out), "warnings": warnings, "scores": dict(zip(places, scores))}


def as_text(pages: list[dict]) -> str:
    return "\n\n".join((p["title"] + "\n" if p["title"] else "") + " ".join(p["sentences"]) for p in pages)
