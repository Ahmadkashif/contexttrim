"""Turn the two public datasets into one plain shape. Reads data/, writes data/*.jsonl. usage: prepare.py"""
import hashlib
import json
import re
import tarfile
from pathlib import Path

import pyarrow.parquet as pq

from contexttrim.read import split

DATA = Path(__file__).parent.parent / "data"
SIZES = {"fit": 5000, "design": 1500, "final": 4000}


def hotpot():
    """Only the hard questions of the second training file. A hash of the question id decides its part."""
    keep = []
    for batch in pq.ParquetFile(DATA / "hotpot/train1.parquet").iter_batches(2000):
        for r in batch.to_pylist():
            if r["level"] != "hard":
                continue
            titles = r["context"]["title"]
            place = {t: i for i, t in enumerate(titles)}
            pages = [{"title": t, "sentences": [s.strip() for s in ss]} for t, ss in zip(titles, r["context"]["sentences"])]
            need = sorted({(place[t], s) for t, s in zip(r["supporting_facts"]["title"], r["supporting_facts"]["sent_id"]) if t in place and s < len(pages[place[t]]["sentences"])})
            if need and len(need) == len(set(zip(r["supporting_facts"]["title"], r["supporting_facts"]["sent_id"]))):
                keep.append((hashlib.sha256(r["id"].encode()).hexdigest(), {"id": r["id"], "group": r["id"], "question": r["question"], "pages": pages, "needed": [need]}))
    keep.sort(key=lambda x: x[0])
    start = 0
    for part, n in SIZES.items():
        write(f"hotpot-{part}", [r for _, r in keep[start:start + n]])
        start += n





def qasper():
    """Each section of a paper is a page. Its own authors split it into train, dev and test papers, and so do we."""
    names = {"fit": ("dev.tgz", "qasper-train-v0.3.json"), "design": ("dev.tgz", "qasper-dev-v0.3.json"), "final": ("test.tgz", "qasper-test-v0.3.json")}
    squash = lambda s: re.sub(r"\s+", "", s)
    for part, (tar, name) in names.items():
        with tarfile.open(DATA / "qasper" / tar) as t:
            papers = json.load(t.extractfile(name))
        out, skipped = [], 0
        for pid, paper in papers.items():
            sections = [("Abstract", [paper["abstract"]])] + [(s["section_name"] or "", s["paragraphs"]) for s in paper["full_text"]]
            pages = [{"title": h.split(" ::: ")[-1], "sentences": [x for para in ps for x in split(para) if x.strip()]} for h, ps in sections]
            pages = [p for p in pages if p["sentences"]]
            flat = [((i, j), squash(s)) for i, p in enumerate(pages) for j, s in enumerate(p["sentences"])]
            for q in paper["qas"]:
                sets = []
                for a in q["answers"]:
                    marks = [m for m in a["answer"]["highlighted_evidence"] if m.strip()]
                    if a["answer"]["unanswerable"] or not marks or any("FLOAT SELECTED" in m for m in marks):
                        continue
                    need, ok = set(), True
                    for m in marks:
                        m = squash(m)
                        hit = [w for w, s in flat if len(s) > 15 and (s in m or m in s)]
                        ok &= bool(hit)
                        need |= set(hit)
                    if ok:
                        sets.append(sorted(need))
                    else:
                        skipped += 1
                if sets:
                    out.append({"id": q["question_id"], "group": pid, "question": q["question"], "pages": pages, "needed": sets})
        print(part, "papers", len(papers), "marked answers not found in the text", skipped)
        write(f"qasper-{part}", out)


def write(name, items):
    with open(DATA / f"{name}.jsonl", "w") as f:
        for r in items:
            f.write(json.dumps(r) + "\n")
    print(name, len(items))


if __name__ == "__main__":
    hotpot()
    qasper()
