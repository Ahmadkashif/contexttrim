import json
import random
import re
from importlib.resources import files
from pathlib import Path

import pytest

from contexttrim import measure, read, trim
from contexttrim.cli import main
from contexttrim.clues import NAMES, length, rows, stem
from contexttrim.model import as_text, trees, value
from contexttrim.pick import size
from contexttrim.simple import search_both

ROOT = Path(__file__).parent.parent
DATA = files("contexttrim").joinpath("data")
EX = json.loads(DATA.joinpath("example.json").read_text())
PAGES = read.pages(EX)
RES = json.loads(DATA.joinpath("results.json").read_text())


@pytest.mark.parametrize("n", [1, 5, 17, 60, 150, 10_000])
def test_never_longer_than_asked(n):
    r = trim(EX["question"], PAGES, max_words=n)
    assert length(as_text(r["pages"])) == r["words_after"] <= n


def test_wording_and_order_never_change():
    r = trim(EX["question"], PAGES, keep=0.5)
    assert [p["title"] for p in r["pages"]] == [p["title"] for p in PAGES if p["title"] in {q["title"] for q in r["pages"]}]
    full = {p["title"]: p["sentences"] for p in PAGES}
    for p in r["pages"]:
        assert p["sentences"] == [s for s in full[p["title"]] if s in p["sentences"]]
    assert trim(EX["question"], PAGES, keep=1.0)["pages"] == PAGES


def test_keeps_a_fact_that_shares_almost_no_words_with_the_question():
    q = "In which country was the author of The Quiet Orchard born?"
    pages = read.pages([
        {"title": "Orchard care", "text": "An orchard needs water in spring. Prune the trees in winter. Pick the fruit when it is dry."},
        {"title": "The Quiet Orchard", "text": "The Quiet Orchard is a novel by Mira Tolland. It sold well. Critics liked the ending."},
        {"title": "Tolland (surname)", "text": "Tolland is a surname. It is found in many places."},
        {"title": "Mira Tolland", "text": "Mira Tolland (12 May 1951) is a novelist from Iceland. She keeps bees. Her brother is a dentist."},
        {"title": "Iceland", "text": "Iceland is an island. Its summers are short."},
    ])
    r = trim(q, pages, keep=0.45)
    assert "is a novel by Mira Tolland" in as_text(r["pages"]) and "from Iceland" in as_text(r["pages"])


def test_warns_when_the_question_matches_nothing_or_nothing_fits():
    assert "guess" in " ".join(trim("zebra quantum?", PAGES, keep=0.3)["warnings"])
    r = trim(EX["question"], PAGES, max_words=1)
    assert r["pages"] == [] and "Nothing fits" in " ".join(r["warnings"])


def test_names_question_words_that_were_cut():
    pages = read.pages([{"title": "", "text": "Alpha beta gamma delta. " * 3 + "One lonely walrus sat by the big blue sea all day long."}])
    r = trim("alpha beta gamma walrus", pages, max_words=5)
    assert "gone: walrus." in " ".join(r["warnings"])


@pytest.mark.parametrize("pages", [[], [{"title": "", "text": ""}], [{"title": "x", "text": "  \n "}]])
def test_empty_pages(pages):
    r = trim("anything?", read.pages(pages), max_words=10)
    assert r["pages"] == [] and r["words_before"] == 0


def test_odd_input_does_not_break():
    pages = read.pages(["日本語の文章です。", {"title": "(((", "text": "a+b*(c"}, {"text": "Café Zoë é. Ünal went home."}])
    for q in ("", "???", "Zoë (((", "日本語"):
        assert length(as_text(trim(q, pages, max_words=4)["pages"])) <= 4


@pytest.mark.parametrize("kw", [{}, {"max_words": 5, "keep": 0.2}, {"keep": 0}, {"keep": 1.2}, {"max_words": 0}])
def test_bad_lengths_are_refused(kw):
    with pytest.raises(ValueError):
        trim("q", PAGES, **kw)


def test_sentence_split():
    t = "Dr. Ada K. Holm met Mr. Bell at 5.30 p.m. today. It rained! See Fig. 3 for more.\nA new line\n\nEnd"
    assert read.split(t) == ["Dr. Ada K. Holm met Mr. Bell at 5.30 p.m. today.", "It rained!", "See Fig. 3 for more.", "A new line", "End"]


def test_split_loses_no_text():
    rng = random.Random(3)
    for _ in range(300):
        t = "".join(rng.choice(["Mr. ", "A. ", "word ", "End. ", "\n", "Go! ", "3.5 ", "No. ", "(x) "]) for _ in range(20))
        assert "".join("".join(read.split(t)).split()) == "".join(t.split())


def test_quotes_are_found_inside_and_across_sentences():
    ps = read.pages([{"text": "One two three. Four five six. Seven."}])
    assert read.find("two  THREE.", ps) == {(0, 0)}
    assert read.find("three. Four five", ps) == {(0, 0), (0, 1)}
    assert read.find("eight", ps) == set()


def _case(q, pages, needed):
    return json.dumps({"question": q, "pages": pages, "needed": needed})


def test_a_missing_quote_is_an_error_and_not_a_miss():
    with pytest.raises(ValueError, match="line 1.*none of the pages"):
        read.cases([_case("q", [{"text": "Hello there."}], ["not here"])])
    with pytest.raises(ValueError, match="line 2.*missing"):
        read.cases(["", '{"question": "x"}'])


def test_measure_counts_a_case_only_when_every_needed_sentence_survives():
    pages = [{"title": "", "sentences": ["apple pie recipe here now", "x1 x2 x3 x4 x5", "y1 y2 y3 y4 y5", "z1 z2 z3 z4 z5"]}]
    case = lambda need: {"question": "apple pie", "pages": pages, "needed": need}
    i = measure.SHARES.index(0.3)
    assert measure.survived(case([[(0, 0)]]))["search"][i]
    assert not measure.survived(case([[(0, 0), (0, 3)]]))["search"][i]
    assert measure.survived(case([[(0, 3)], [(0, 0)]]))["search"][i]


def test_few_cases_never_earn_a_safe_length():
    c = {"question": "apple pie", "pages": [{"title": "", "sentences": ["apple pie", "other thing"]}], "needed": [[(0, 0)]]}
    assert measure.table([c] * 5)["advice"]["learned"] is None
    assert measure.table([c] * 200)["advice"]["learned"] == 0.5


def test_trees_match_the_clues_and_end():
    raw = json.loads(DATA.joinpath("model.json").read_text())
    assert raw["clues"] == NAMES and len(rows(EX["question"], PAGES)[1][0]) == len(NAMES)
    for tree in trees():
        for i, node in enumerate(tree):
            if isinstance(node, list):
                assert 0 <= node[0] < len(NAMES) and i < node[2] < len(tree) and i < node[3] < len(tree)
    toy = [[1.0], [[0, 5, 1, 2], 10.0, 20.0]]
    assert (value([5.0], toy), value([5.1], toy)) == (11.0, 21.0)


def test_page_order_changes_little():
    """Place on the page is a clue. The order of the pages is not."""
    base = trim(EX["question"], PAGES, keep=0.3)
    turned = trim(EX["question"], PAGES[::-1], keep=0.3)
    text = lambda r: {s for p in r["pages"] for s in p["sentences"]}
    assert text(base) == text(turned)


def test_stem():
    assert [stem(w) for w in ("returns", "returned", "returning", "glass", "cities", "bus")] == ["return", "return", "return", "glass", "city", "bus"]


def test_example_keeps_what_is_needed():
    r = trim(EX["question"], PAGES, keep=0.3)
    kept = set(r["kept"])
    assert all(read.find(q, PAGES) <= kept for q in EX["needed"])


def test_commands(tmp_path, capsys, monkeypatch):
    f = tmp_path / "p.json"
    f.write_text(json.dumps(EX["pages"]))
    assert main(["trim", str(f), "-q", EX["question"], "--words", "60", "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["words_after"] <= 60
    assert main(["trim", str(f), "-q", EX["question"], "--keep", "0.3", "--why"]) == 0
    out = capsys.readouterr().out
    assert "keep" in out and " cut" in out and "<" in out
    c = tmp_path / "c.jsonl"
    c.write_text(_case(EX["question"], EX["pages"], EX["needed"]))
    assert main(["measure", str(c)]) == 0 and "few" in capsys.readouterr().out
    c.write_text("not json")
    assert main(["measure", str(c)]) == 2 and "line 1" in capsys.readouterr().err
    assert main(["trim", str(tmp_path / "none"), "-q", "x", "--words", "5"]) == 2


def test_demo_page_is_self_contained(tmp_path, capsys):
    assert main(["demo", "--out", str(tmp_path / "d/i.html")]) == 0
    html = (tmp_path / "d/i.html").read_text()
    assert not re.search(r"""(src|href)=["']?(https?:)?//[^"' >]+\.(js|css|woff2?|png)|@import|fetch\(""", html)
    assert "made up" in html.lower() and "viewport" in html


def test_claims_match_the_results():
    text = (ROOT / "README.md").read_text()
    i = RES["shares"].index(0.3)
    for key in ("hotpot", "qasper", "squad"):
        for m in ("learned", "search", "first"):
            assert f"{100 * RES[key]['kept'][m][i]:.1f}%" in text, (key, m)
        assert f"{RES[key]['questions']:,}" in text


def test_no_dataset_text_is_shipped():
    raw = DATA.joinpath("results.json").read_text() + DATA.joinpath("model.json").read_text()
    assert max(map(len, re.findall(r'"([^"]*)"', raw))) < 70


@pytest.mark.skipif(not (ROOT / "data/hotpot-design.jsonl").exists(), reason="needs scripts/prepare.py and the public data")
def test_beats_word_search_on_real_questions_from_the_design_part():
    cases = [json.loads(line) for line in open(ROOT / "data/hotpot-design.jsonl")][:150]
    got = [measure.survived(c, (0.3,)) for c in cases]
    hit = lambda m: sum(g[m][0] for g in got)
    assert hit("learned") > hit("search") + 15
