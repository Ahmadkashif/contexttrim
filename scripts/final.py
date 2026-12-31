"""Score the parts set aside. usage: final.py design | final"""
import json
import random
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from contexttrim import model, simple
from contexttrim.measure import SHARES
from contexttrim.pick import choose, size
from contexttrim.read import find, split

ROOT = Path(__file__).parent.parent
OTHER = json.loads((ROOT / "data/model-hotpot.json").read_text())["trees"]


def squad():
    """Never used for fitting: 20 neighbouring paragraphs of one article, the marked answer's sentence is needed."""
    out, rng = [], random.Random(7)
    for a in json.loads((ROOT / "data/squad-dev.json").read_text())["data"]:
        paras = a["paragraphs"]
        for i, p in enumerate(paras):
            for q in p["qas"]:
                if rng.random() > 0.15:
                    continue
                lo = max(0, min(i - rng.randrange(20), len(paras) - 20))
                pages = [{"title": "", "sentences": split(x["context"])} for x in paras[lo : lo + 20]]
                needed = []
                for ans in q["answers"]:
                    before = len("".join(p["context"][: ans["answer_start"]].split()))
                    at = 0
                    for s, text in enumerate(pages[i - lo]["sentences"]):
                        at += len("".join(text.split()))
                        if before < at:
                            needed.append([(i - lo, s)])
                            break
                out.append({"group": a["title"], "question": q["question"], "pages": pages, "needed": needed})
    return out


def one(case):
    pages, q = case["pages"], case["question"]
    from contexttrim.clues import rows
    places, x = rows(q, pages)
    scores = {"learned": [model.value(r) for r in x], "fitted on HotpotQA only": [model.value(r, OTHER) for r in x],
              "search": simple.search_both(q, pages), "sentence search": simple.search(q, pages), "first": simple.first(q, pages)}
    full, out = size(pages), {}
    for m, s in scores.items():
        kept = [choose(pages, places, s, int(k * full + 1e-9)) for k in SHARES]
        out[m] = [any(all(tuple(p) in c for p in n) for n in case["needed"]) for c in kept]
    return case["group"], full, len(places), out


def main(part):
    result = {}
    sets = {n: [json.loads(line) for line in open(ROOT / f"data/{n}-{part}.jsonl")] for n in ("hotpot", "qasper")}
    if part == "final":
        sets["squad"] = squad()
    for name, cases in sets.items():
        with ProcessPoolExecutor(6) as ex:
            got = list(ex.map(one, cases, chunksize=10))
        n = len(got)
        r = {"questions": n, "groups": len({g for g, *_ in got}), "words": round(sum(g[1] for g in got) / n), "sentences": round(sum(g[2] for g in got) / n, 1),
             "kept": {m: [round(sum(g[3][m][i] for g in got) / n, 4) for i in range(len(SHARES))] for m in got[0][3]}}
        # paired range: whole papers or articles are drawn again together
        groups = {}
        for g, _, _, o in got:
            groups.setdefault(g, []).append(o)
        keys, rng, draws = sorted(groups), random.Random(1), []
        tot = {k: (len(v), [sum(o["learned"][i] - o["search"][i] for o in v) for i in range(len(SHARES))]) for k, v in groups.items()}
        for _ in range(1000):
            pick = [tot[k] for k in rng.choices(keys, k=len(keys))]
            m = sum(a for a, _ in pick)
            draws.append([sum(b[i] for _, b in pick) / m for i in range(len(SHARES))])
        r["lead over search, 95% range"] = [[round(sorted(d[i] for d in draws)[j], 4) for j in (24, 974)] for i in range(len(SHARES))]
        result[name] = r
        print(name, n, r["groups"], r["words"])
        for m, v in r["kept"].items():
            print(f"  {m:26}", *(f"{100 * x:5.1f}" for x in v))
        print("  range", r["lead over search, 95% range"])
    out = ROOT / (f"src/contexttrim/data/results.json" if part == "final" else "data/design.json")
    out.write_text(json.dumps({"shares": SHARES, **result}, indent=1) + "\n")


if __name__ == "__main__":
    main(sys.argv[1])
