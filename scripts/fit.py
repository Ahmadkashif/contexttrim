"""Fit the small trees on the fitting parts and write model.json. Under two minutes. usage: fit.py [--only hotpot]"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier

from contexttrim.clues import NAMES, rows

ROOT = Path(__file__).parent.parent


def one(line):
    r = json.loads(line)
    places, x = rows(r["question"], r["pages"])
    need = {tuple(p) for n in r["needed"] for p in n}
    return np.array(x, np.float32), np.array([p in need for p in places])


def plain(m) -> list:
    """The fitted trees as nested lists. The starting value is a tree with one leaf."""
    out = [[round(float(m._baseline_prediction.ravel()[0]), 5)]]
    for (t,) in m._predictors:
        out.append([round(float(n["value"]), 5) if n["is_leaf"] else [int(n["feature_idx"]), float(n['num_threshold']), int(n["left"]), int(n["right"])] for n in t.nodes])
    return out


def main():
    only = sys.argv[2] if "--only" in sys.argv else None
    xs, ys, ws = [], [], []
    with ProcessPoolExecutor(4) as ex:
        for name in ("hotpot", "qasper"):
            if only and name != only:
                continue
            got = list(ex.map(one, open(ROOT / f"data/{name}-fit.jsonl"), chunksize=40))
            xs += [x for x, _ in got]
            ys += [y for _, y in got]
            # every question counts the same inside its dataset, and both datasets count the same
            ws += [np.full(len(y), 1 / len(y) / len(got)) for _, y in got]
    x, y, w = np.concatenate(xs), np.concatenate(ys), np.concatenate(ws)
    m = HistGradientBoostingClassifier(max_iter=100, max_leaf_nodes=15, learning_rate=0.08, min_samples_leaf=400, l2_regularization=1, early_stopping=False)
    m.fit(x, y, sample_weight=w / w.mean())
    path = ROOT / ("data/model-%s.json" % only if only else "src/contexttrim/data/model.json")
    path.write_text(json.dumps({"clues": NAMES, "trees": plain(m)}, separators=(",", ":")) + "\n")
    from contexttrim.model import value
    f = json.loads(path.read_text())["trees"]
    gap = max(abs(value([float(v) for v in r], f) - d) for r, d in zip(x[:3000], m.decision_function(x[:3000])))
    print("rows", len(y), "size", path.stat().st_size, "largest gap to the library's own answer", round(gap, 6))


if __name__ == "__main__":
    main()
