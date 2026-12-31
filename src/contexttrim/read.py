"""Read pages in the shapes people have, and cut text into sentences."""
from __future__ import annotations

import json
import re

SPLIT = re.compile(r"(?<=[.?!])\s+(?=[A-Z0-9(\[\"'])|\s*\n\s*")
SHORT = re.compile(r"(?:\b(?:Mr|Mrs|Ms|Dr|Prof|St|No|vs|Inc|Ltd|Co|Fig|Eq|Sec|al|e\.g|i\.e|approx)|\b[A-Z])\.$")


def split(text: str) -> list[str]:
    """Sentences, or lines where the text has line breaks. A full stop after a short form or an initial does not end one."""
    out: list[str] = []
    start = 0
    for m in SPLIT.finditer(text):
        piece = text[start : m.start()].strip()
        if "\n" not in m.group() and SHORT.search(piece):
            continue
        if piece:
            out.append(piece)
        start = m.end()
    if text[start:].strip():
        out.append(text[start:].strip())
    return out


def page(raw) -> dict:
    if isinstance(raw, str):
        raw = {"text": raw}
    if not isinstance(raw, dict):
        raise ValueError("each page must be text, or an object with 'text' or 'sentences'")
    title = raw.get("title") or ""
    sentences = raw.get("sentences")
    if sentences is None:
        text = raw.get("text")
        if not isinstance(text, str):
            raise ValueError("a page has neither 'text' nor 'sentences'")
        sentences = split(text)
    if not isinstance(title, str) or not isinstance(sentences, list) or not all(isinstance(s, str) for s in sentences):
        raise ValueError("a page's 'title' must be text and its 'sentences' a list of texts")
    return {"title": title, "sentences": [s for s in sentences if s.strip()]}


def pages(raw) -> list[dict]:
    if isinstance(raw, dict) and "pages" in raw:
        raw = raw["pages"]
    if not isinstance(raw, list):
        raise ValueError("expected a list of pages")
    return [page(p) for p in raw]


def _squash(s: str) -> str:
    return re.sub(r"\s+", "", s).lower()


def find(quote: str, ps: list[dict]) -> set[tuple[int, int]]:
    """The sentences a quote touches. A quote may be part of a sentence or run over several."""
    want = _squash(quote)
    if not want:
        return set()
    for p, pg in enumerate(ps):
        at, spans = 0, []
        for s, text in enumerate(pg["sentences"]):
            n = len(_squash(text))
            spans.append((at, at + n, s))
            at += n
        i = "".join(map(_squash, pg["sentences"])).find(want)
        if i >= 0:
            return {(p, s) for a, b, s in spans if a < i + len(want) and b > i}
    return set()


def cases(lines) -> list[dict]:
    """One JSON object per line: question, pages, and the quotes that must survive."""
    out = []
    for n, line in enumerate(lines, 1):
        if not line.strip():
            continue
        try:
            raw = json.loads(line)
            ps = pages(raw["pages"])
            need: set = set()
            quotes = raw["needed"]
            if isinstance(quotes, str) or not quotes:
                raise ValueError("'needed' must be a list with at least one quote")
            for q in quotes:
                hit = find(q, ps)
                if not hit:
                    raise ValueError(f"this quote is on none of the pages: {q[:60]!r}")
                need |= hit
            out.append({"question": str(raw["question"]), "pages": ps, "needed": [sorted(need)]})
        except KeyError as e:
            raise ValueError(f"line {n}: missing {e}") from None
        except (ValueError, TypeError, AttributeError) as e:
            raise ValueError(f"line {n}: {e}") from None
    return out
