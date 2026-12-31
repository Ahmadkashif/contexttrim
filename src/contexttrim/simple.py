"""The simple methods to beat."""
from __future__ import annotations

import math
from collections import Counter

from .clues import words


def first(question: str, pages: list[dict]) -> list[float]:
    return [-float(i) for i in range(sum(len(p["sentences"]) for p in pages))]


def _bm25(asked: set, docs: list[list[str]], b: float = 0.75, k: float = 1.2) -> list[float]:
    n = len(docs)
    seen = Counter(w for d in docs for w in set(d))
    mean = sum(map(len, docs)) / n or 1.0
    out = []
    for d in docs:
        c = Counter(d)
        out.append(sum(math.log(1 + (n - seen[w] + 0.5) / (seen[w] + 0.5)) * c[w] * (k + 1) / (c[w] + k * (1 - b + b * len(d) / mean)) for w in sorted(asked) if w in c))
    return out


def searches(question: str, pages: list[dict]) -> tuple[list[float], list[float]]:
    """Word search (BM25) over sentences with their headings, and over whole pages. Each is scaled so the best scores 1."""
    asked = set(words(question))
    heads = [words(p.get("title", "")) for p in pages]
    lines = [[words(s) for s in p["sentences"]] for p in pages]
    one = _bm25(asked, [h + w for h, ws in zip(heads, lines) for w in ws]) if any(lines) else []
    page = _bm25(asked, [h + [x for w in ws for x in w] for h, ws in zip(heads, lines)]) if pages else []
    top, high = max(one, default=0) or 1, max(page, default=0) or 1
    return [a / top for a in one], [a / high for a in page]


def search(question: str, pages: list[dict]) -> list[float]:
    """Plain word search over sentences."""
    return searches(question, pages)[0]


def search_both(question: str, pages: list[dict], page_weight: float = 0.3) -> list[float]:
    """The strongest simple method found: the sentence's own score mixed with its page's score."""
    one, page = searches(question, pages)
    where = [i for i, p in enumerate(pages) for _ in p["sentences"]]
    return [(1 - page_weight) * a + page_weight * page[i] for a, i in zip(one, where)]
