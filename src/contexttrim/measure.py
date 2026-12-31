"""How often does everything needed survive, at each length?"""
from __future__ import annotations

from .model import METHODS
from .pick import choose, size
from .simple import first

SHARES = (0.05, 0.1, 0.15, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8)
ALL = {**METHODS, "first": first}


def survived(case: dict, shares=SHARES, methods=("learned", "search", "first")) -> dict[str, list[bool]]:
    pages = case["pages"]
    places = [(p, s) for p, page in enumerate(pages) for s in range(len(page["sentences"]))]
    full = size(pages)
    out = {}
    for m in methods:
        scores = ALL[m](case["question"], pages)
        row = []
        for share in shares:
            kept = choose(pages, places, scores, int(share * full + 1e-9))
            row.append(any(all(tuple(x) in kept for x in need) for need in case["needed"]))
        out[m] = row
    return out


def low_end(hits: int, n: int, z: float = 1.96) -> float:
    """The low end of the 95% range for a share (Wilson)."""
    if not n:
        return 0.0
    p = hits / n
    return max(0.0, (p + z * z / (2 * n) - z * (p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / (1 + z * z / n))


def table(cases: list[dict], target: float = 0.95) -> dict:
    """Survival by method and length, and the shortest length that is safe even at the low end of its range."""
    got = [survived(c) for c in cases]
    n = len(cases)
    hits = {m: [sum(g[m][i] for g in got) for i in range(len(SHARES))] for m in ("learned", "search", "first")}
    advice = {}
    for m in ("learned", "search"):
        # every longer cut must pass too, so one lucky row cannot win
        ok = [low_end(h, n) >= target for h in hits[m]]
        advice[m] = next((SHARES[i] for i in range(len(SHARES)) if all(ok[i:])), None)
    return {"cases": n, "shares": list(SHARES), "kept": {m: [h / n for h in hs] for m, hs in hits.items()} if n else {}, "target": target, "advice": advice}
