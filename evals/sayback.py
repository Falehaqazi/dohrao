"""Say-back test: does the checker catch a person's slip?

python -m evals.sayback dev      python -m evals.sayback test
"""
import sys
from collections import Counter

from dohrao.card import verdict
from dohrao.listen import listen
from evals.load import sayback


def run(split, show=True):
    table, wrong = Counter(), []
    for r in sayback(split):
        got, found = verdict(listen(r["written"]), listen(r["said"]))
        table[r["label"], got] += 1
        if got != r["label"]:
            wrong.append((r, got, found))
    if show:
        for r, got, found in wrong:
            print(r["id"], r["label"], "->", got, "|", r["written"], "|", r["said"])
            print("     ", [(f.field, f.kind, str(f.written), str(f.said)) for f in found],
                  listen(r["said"]).problems)
        print(dict(table))
    return table, wrong


if __name__ == "__main__":
    run(sys.argv[1])
