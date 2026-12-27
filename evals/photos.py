"""Photo test: which errors get spoken, and what stops them?

python -m evals.photos read dev 0 24    reads the photos (slow), saves readings
python -m evals.photos score dev        scores three ways to decide when to stay silent
"""
import json
import pickle
import sys
from multiprocessing import Pool
from pathlib import Path

from dohrao.photo import looks
from dohrao.read import agree, find_items, page_notes, same
from evals.make_photos import page, spoil

OUT = Path(__file__).resolve().parent.parent / "results"
FIRST = {"dev": 0, "test": 5000, "fresh": 6000}


def one(job):
    seed, level = job
    img, gold, layout = page(seed)
    readings = [find_items(l) for l in looks(spoil(img, level, seed))]
    single = {i.number: (i, sorted({c for c, _ in i.holds})) for i in readings[0]}
    final = {i.number: i for i in agree(readings)}
    notes = page_notes(list(final.values()), count=len(gold))
    rows = []
    for n, g in enumerate(gold, 1):
        one_look, one_holds = single.get(n, (None, []))
        hit = final.get(n)
        rows.append({"seed": seed, "level": level, "layout": layout, "n": n, "gold": g,
                     "single": _result(one_look, one_holds, g),
                     "final": _result(hit, sorted({c for c, _ in hit.holds}) if hit else [], g),
                     "notes": [c for c, _ in notes]})
    return rows


def _result(item, holds, gold):
    if item is None:
        return None
    return {"lines": item.lines, "name": item.card.name, "conf": item.conf, "holds": holds,
            "correct": same(gold, item.card)}


def read(split, start, pages):
    jobs = [(FIRST[split] + s, level) for s in range(start, start + pages) for level in range(4)]
    with Pool(4) as pool:
        rows = [r for part in pool.imap_unordered(one, jobs, chunksize=4) for r in part]
    OUT.mkdir(exist_ok=True)
    pickle.dump(rows, open(OUT / f"photos_{split}_{start}.pkl", "wb"))
    print(len(jobs), "photos", len(rows), "medicines")


def rate(rows, which, keep):
    """Of all medicines on paper: how many are spoken, and how many of those are wrong.

    Every method needs a name, an amount and how often. Without those there is no sentence.
    """
    able = [r[which] for r in rows if r[which] and r[which]["name"] and "missing" not in r[which]["holds"]]
    spoken = [x for x in able if keep(x)]
    return {"spoken": len(spoken), "wrong": sum(not x["correct"] for x in spoken), "of": len(rows)}


def score(split):
    rows = [r for f in sorted(OUT.glob(f"photos_{split}_*.pkl")) for r in pickle.load(open(f, "rb"))]
    everything, rules = (lambda x: True), (lambda x: not x["holds"])
    res = {"photos": len({(r["seed"], r["level"]) for r in rows}), "medicines": len(rows),
           "not_found": sum(r["final"] is None for r in rows),
           "not_found_but_flagged_by_count": sum(r["final"] is None and bool(r["notes"]) for r in rows),
           "one_look_no_check": rate(rows, "single", everything),
           "one_look_confidence": {t: rate(rows, "single", lambda x: x["conf"] >= t)
                                   for t in (30, 50, 60, 70, 80, 85, 90, 95)},
           "one_look_rules": rate(rows, "single", rules),
           "looks_agree_only": rate(rows, "final", lambda x: "two_looks" not in x["holds"]),
           "looks_agree_and_rules": rate(rows, "final", rules)}
    ranked = sorted((r["single"]["conf"], r["single"]["correct"]) for r in rows
                    if r["single"] and r["single"]["name"] and "missing" not in r["single"]["holds"])[::-1]
    for name in ("one_look_rules", "looks_agree_and_rules"):
        top = ranked[:res[name]["spoken"]]
        res[f"confidence_at_coverage_of_{name}"] = {"spoken": len(top), "wrong": sum(not c for _, c in top),
                                                    "threshold": top[-1][0]}
    res["by_level"] = {lv: {k: rate([r for r in rows if r["level"] == lv], w, f) for k, w, f in
                            (("no_check", "single", everything), ("full", "final", rules))} for lv in range(4)}
    errors = [r["single"] for r in rows if r["single"] and r["single"]["name"] and not r["single"]["correct"]
              and "missing" not in r["single"]["holds"]]
    res["one_look_errors"] = len(errors)
    res["caught_by"] = {c: sum(c in e["holds"] for e in errors) for c in sorted({c for e in errors for c in e["holds"]})}
    res["slipped_past_rules"] = [e["lines"] for e in errors if not e["holds"]]
    res["spoken_wrong_final"] = [(r["final"]["lines"], r["level"]) for r in rows
                                 if r["final"] and not r["final"]["correct"] and not r["final"]["holds"]]
    (OUT / f"photos_{split}.json").write_text(json.dumps(res, indent=1, ensure_ascii=False))
    print(json.dumps(res, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    if sys.argv[1] == "read":
        read(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]))
    else:
        score(sys.argv[2])
