from __future__ import annotations

import argparse
import json
import sys
from importlib.resources import files
from pathlib import Path

from . import measure, read
from .clues import words
from .model import METHODS, as_text, trim


def _load(path: str) -> str:
    return sys.stdin.read() if path == "-" else Path(path).read_text(encoding="utf-8")


def _trim(a) -> int:
    pages = read.pages(json.loads(_load(a.pages)))
    r = trim(a.question, pages, a.words, a.keep, a.method)
    if a.json:
        print(json.dumps({k: r[k] for k in ("pages", "words_before", "words_after", "warnings")}, ensure_ascii=False, indent=1))
    elif a.why:
        asked, kept = set(words(a.question)), set(r["kept"])
        for p, page in enumerate(pages):
            print(f"\n{page['title'] or 'page ' + str(p + 1)}")
            for s, text in enumerate(page["sentences"]):
                hits = sorted(asked & set(words(text)))
                print(f"  {'keep' if (p, s) in kept else ' cut'} {r['scores'][p, s]:6.2f}  {text}" + (f"  <{', '.join(hits)}>" if hits else ""))
    else:
        print(as_text(r["pages"]))
    print(f"{r['words_after']} of {r['words_before']} words kept", file=sys.stderr)
    for w in r["warnings"]:
        print("note: " + w, file=sys.stderr)
    return 0


def _measure(a) -> int:
    cases = read.cases(_load(a.cases).splitlines())
    if not cases:
        raise ValueError("no cases in the file")
    t = measure.table(cases, a.target)
    print(f"{t['cases']} questions. Share of them where everything needed survives:\n")
    print("words kept   " + "".join(f"{s:>6.0%}" for s in t["shares"]))
    for m, label in (("learned", "learned"), ("search", "word search"), ("first", "first words")):
        print(f"{label:13}" + "".join(f"{x:>6.0%}" for x in t["kept"][m]))
    print()
    for m, label in (("learned", "learned"), ("search", "word search")):
        s = t["advice"][m]
        print(f"{label}: " + (f"keep {s:.0%} to be fairly sure of {a.target:.0%}" if s else f"no length here is surely safe at {a.target:.0%}"))
    if t["cases"] < 100:
        print(f"\nnote: {t['cases']} questions is few. Use 100 or more before you trust a safe length.")
    return 0


def _demo(a) -> int:
    from .page import build

    ex = json.loads(files("contexttrim").joinpath("data/example.json").read_text())
    pages = read.pages(ex)
    r = trim(ex["question"], pages, keep=0.3)
    print("Question:", ex["question"], "\n\n" + as_text(r["pages"]) + "\n")
    print(f"{r['words_after']} of {r['words_before']} words kept. These pages are made up.\n")
    res = json.loads(files("contexttrim").joinpath("data/results.json").read_text())
    i = res["shares"].index(0.3)
    print("Real test, 30% of the words kept. Everything needed survived for:")
    for key, name in (("hotpot", "Wikipedia questions that need several sentences"), ("qasper", "questions about research papers"), ("squad", "Wikipedia questions that need one sentence")):
        k = res[key]["kept"]
        print(f"  {k['learned'][i]:6.1%} contexttrim  {k['search'][i]:6.1%} word search   {name}, {res[key]['questions']:,}")
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(build(ex, pages, res), encoding="utf-8")
    print("\nPage written to", a.out)
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="contexttrim", description="Shorten the pages you send to an AI and keep the sentences that hold the answer.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("trim", help="shorten pages for one question")
    t.add_argument("pages", help="JSON list of pages with 'title' and 'text', or - for standard input")
    t.add_argument("-q", "--question", required=True)
    g = t.add_mutually_exclusive_group(required=True)
    g.add_argument("--words", type=int, help="most words to keep, headings included")
    g.add_argument("--keep", type=float, help="share of the words to keep, such as 0.3")
    t.add_argument("--method", choices=METHODS, default="learned")
    o = t.add_mutually_exclusive_group()
    o.add_argument("--why", action="store_true", help="show every sentence, kept or cut, with its score and matching question words")
    o.add_argument("--json", action="store_true")
    t.set_defaults(run=_trim)
    m = sub.add_parser("measure", help="find a safe length on your own questions")
    m.add_argument("cases", help="one JSON object per line: question, pages, and needed (quotes that must survive)")
    m.add_argument("--target", type=float, default=0.95)
    m.set_defaults(run=_measure)
    d = sub.add_parser("demo", help="offline example, writes one web page")
    d.add_argument("--out", default="demo/index.html")
    d.set_defaults(run=_demo)
    a = ap.parse_args(argv)
    try:
        return a.run(a)
    except (OSError, ValueError) as e:
        print(f"contexttrim: {e}", file=sys.stderr)
        return 2
