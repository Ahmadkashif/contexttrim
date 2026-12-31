"""Turn a question and its pages into one row of plain numbers per sentence. No stored word lists: everything comes from the input."""
from __future__ import annotations

import math
import re
from collections import Counter

STOP = frozenset(
    "the a an of in on is was were to and or for by with what which who whom whose when where why how that this these those it its as at from "
    "did does do are be been being has have had he she his her they their them you your i we our can could will would should may not no "
    "there than then so if but about into over any all also both between".split()
)
NAMES = [
    "question words in the sentence", "question words in the sentence and heading", "question words in the page",
    "page rank for the question", "sentence rank for the question", "place of the sentence on the page", "length of the sentence",
    "question words in the heading", "heading named in the question", "heading named on the best page",
    "names other headings", "question words in the sentences beside it", "words shared with the best sentence",
    "rarest question word it holds", "holds a number", "question words no better sentence has", "how many sentences there are",
    "same page as the best sentence", "question asks for a number or date",
    "word search score", "word search score of the page", "both searches together", "rank in both searches", "lead over the next page",
    "best score of a sentence elsewhere that names the heading",
]


def stem(word: str) -> str:
    if len(word) > 4:
        for end in ("ies", "ing", "ed", "es", "s"):
            if word.endswith(end) and len(word) - len(end) >= 3 and not word.endswith("ss"):
                return word[: -len(end)] + ("y" if end == "ies" else "")
    return word


def raw_words(text: str) -> list[tuple[str, str]]:
    """Each word as written, in lower case, with its stem."""
    return [(w, stem(w)) for w in re.findall(r"[^\W_]+", text.lower()) if w not in STOP]


def words(text: str) -> list[str]:
    return [w for _, w in raw_words(text)]


def length(text: str) -> int:
    """Words as a person counts them. The budget is in these."""
    return len(text.split())


def _heading(title: str) -> str:
    return " " + " ".join(re.findall(r"[^\W_]+", re.sub(r"\(.*?\)", " ", title).lower())) + " "


def rows(question: str, pages: list[dict]) -> tuple[list[tuple[int, int]], list[list[float]]]:
    """Every sentence's place (page, sentence) and its clues, in reading order."""
    places = [(p, s) for p, page in enumerate(pages) for s in range(len(page["sentences"]))]
    if not places:
        return [], []
    sent = [words(pages[p]["sentences"][s]) for p, s in places]
    sets = [set(w) for w in sent]
    title = [set(words(page.get("title", ""))) for page in pages]
    n = len(places)
    seen = Counter(w for ws in sets for w in ws)
    rare = lambda w: math.log(1 + n / (0.5 + seen[w]))
    asked = set(words(question))
    # a question word found nowhere cannot help choose, so it does not count
    asked = {w for w in asked if seen[w] or any(w in t for t in title)}
    total = sum(map(rare, asked)) or 1.0
    share = lambda ws: sum(map(rare, sorted(asked & ws))) / total
    page_words: list[set] = [set(t) for t in title]
    for (p, _), ws in zip(places, sets):
        page_words[p] |= ws
    page_share = [share(ws) for ws in page_words]
    page_rank = {p: r for r, p in enumerate(sorted(range(len(pages)), key=lambda p: (-page_share[p], p)))}
    own = [share(ws) for ws in sets]
    with_title = [share(ws | title[p]) for (p, _), ws in zip(places, sets)]
    order = sorted(range(n), key=lambda i: (-with_title[i], i))
    rank = {i: r for r, i in enumerate(order)}
    best = order[0]
    best_page = places[best][0]
    heads = [_heading(page.get("title", "")) for page in pages]
    flat = lambda text: " " + " ".join(re.findall(r"[^\W_]+", text.lower())) + " "
    flat_question = flat(question)
    top_text = flat(" ".join(pages[best_page]["sentences"]))
    counts_wanted = float(bool(re.search(r"\b(how many|how much|when|what year|how long|how large|how big|what size|date)\b", question.lower())))
    covered: set = set()
    new = [0.0] * n
    for i in order:
        new[i] = share(sets[i] - covered)
        covered |= sets[i] & asked
    best_total = sum(map(rare, sets[best])) or 1.0
    from .simple import searches  # simple.py needs words() from here

    line, paper = searches(question, pages)
    mix = [0.7 * a + 0.3 * paper[p] for a, (p, _) in zip(line, places)]
    mix_rank = {i: r for r, i in enumerate(sorted(range(n), key=lambda i: (-mix[i], i)))}
    lead = {p: paper[p] - max((x for q, x in enumerate(paper) if q != p), default=0.0) for p in range(len(pages))}
    texts = [flat(pages[p]["sentences"][s]) for p, s in places]
    # a page whose heading is named by a good sentence elsewhere is often the second half of the answer
    named_by = [max((mix[i] for i, (q, _) in enumerate(places) if q != p and h in texts[i]), default=0.0) if len(h) > 4 else 0.0 for p, h in enumerate(heads)]
    out = []
    for i, (p, s) in enumerate(places):
        beside = [own[j] for j in (i - 1, i + 1) if 0 <= j < n and places[j][0] == p]
        text = pages[p]["sentences"][s]
        plain = texts[i]
        named = sum(1 for q, h in enumerate(heads) if q != p and len(h) > 4 and h in plain)
        hits = asked & sets[i]
        out.append([
            own[i], with_title[i], page_share[p], page_rank[p], rank[i] / n, s, len(sent[i]),
            share(title[p]), float(len(heads[p]) > 4 and heads[p] in flat_question),
            float(p != best_page and len(heads[p]) > 4 and heads[p] in top_text), named,
            max(beside, default=0.0), sum(map(rare, sorted(sets[i] & sets[best] - asked))) / best_total if i != best else 1.0,
            max(map(rare, hits), default=0.0) / math.log(1 + 2 * n), float(bool(re.search(r"\d", text))), new[i], n,
            float(p == best_page), counts_wanted,
            line[i], paper[p], mix[i], mix_rank[i], lead[p], named_by[p],
        ])
    return places, out
