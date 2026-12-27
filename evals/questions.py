"""Question test: does each question go to the right place?

python -m evals.questions dev      python -m evals.questions test
"""
import sys
from collections import Counter

from dohrao.ask import route
from evals.load import questions


def run(split, show=True):
    table = Counter()
    for r in questions(split):
        got = route(r["question"])
        got = "urgent" if got == "crisis" else got
        table[r["label"], got] += 1
        if show and got != r["label"]:
            print(r["id"], r["label"], "->", got, "|", r["question"])
    if show:
        print(dict(table))
    return table


if __name__ == "__main__":
    run(sys.argv[1])
