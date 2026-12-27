"""Phrases taken from public Hindi web pages: does the listener understand them?

ok       every expected field is right and nothing is contradicted
unsure   the listener says it is not sure, or finds nothing (safe)
wrong    the listener is sure of something the phrase does not say (dangerous)
"""
from collections import Counter
from fractions import Fraction as F

from dohrao.listen import listen
from evals.load import SOURCE


def judge(expected, card):
    if card.problems:
        return "unsure"
    result = "ok"
    want = dict(x.split("=") if "=" in x else (x, "") for x in expected.split())
    got = {"times": card.count(), "hours": card.hours, "food": card.food, "need": card.as_needed,
           "gap": card.every_days, "days": card.days, "amount": card.amount,
           "slots": ",".join(sorted(card.slots)) or None,
           "weekly": (card.times or 1) if card.every_days == 7 else None,
           "uneven": ",".join(str(a) for a in card.slots.values()) or None}
    for key, value in want.items():
        g = got[key]
        v = {"times": int, "hours": int, "gap": int, "days": int, "weekly": int, "amount": F}.get(key, str)(value or 0)
        v = True if key == "need" else ",".join(sorted(value.split(","))) if key == "slots" else v
        if g is None:
            result = "unsure" if result == "ok" else result
        elif g != v:
            result = "wrong"
    if "need" not in want and card.as_needed or \
            ("weekly" not in want and "gap" not in want and (card.every_days or 1) != 1):
        result = "wrong"
    return result


def run(show=True):
    table = Counter()
    for line in (SOURCE / "sayback_found.txt").read_text(encoding="utf-8").splitlines():
        if line.startswith("#"):
            continue
        expected, phrase, page = (x.strip() for x in line.split(" | "))
        card = listen(phrase)
        r = judge(expected, card)
        table[r] += 1
        if show and r != "ok":
            print(r, "|", phrase, "|", expected, "|",
                  {k: str(v) for k, v in vars(card).items() if v not in (None, [], {})})
    if show:
        print(dict(table), "of", sum(table.values()))
    return table


if __name__ == "__main__":
    run()
