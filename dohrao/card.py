"""Step 2. The dose card: one medicine, as a small set of plain fields.

The photo becomes a card. The spoken sentence becomes a card. What the person
says back becomes a card. Safety is then a comparison of two cards.
"""
from dataclasses import dataclass, field
from fractions import Fraction
from typing import Dict, List, Optional


@dataclass
class Card:
    name: Optional[str] = None
    form: Optional[str] = None
    strength: Optional[str] = None
    amount: Optional[Fraction] = None            # how much each time
    unit: Optional[str] = None                   # tablet, ml, drop ...
    slots: Dict[str, Optional[Fraction]] = field(default_factory=dict)   # morning: 1, night: 1/2
    times: Optional[int] = None                  # how many times in one period
    every_days: Optional[int] = None             # 1 daily, 2 alternate days, 7 weekly, 30 monthly
    hours: Optional[int] = None                  # every 8 hours
    weekday: Optional[int] = None
    food: Optional[str] = None                   # before or after or with
    as_needed: Optional[bool] = None
    max_day: Optional[int] = None
    days: Optional[int] = None                   # how long
    total: Optional[int] = None                  # quantity printed on the paper
    problems: List[str] = field(default_factory=list)    # hedge, two answers, stray number
    unknown: List[str] = field(default_factory=list)     # words we could not place

    def count(self):
        """Doses in one period, whichever way it was written."""
        if self.slots:
            return len(self.slots)
        if self.hours:
            return Fraction(24, self.hours)
        return self.times

    def how_often_known(self):
        return bool(self.slots or self.hours or self.times or self.as_needed or self.weekday is not None
                    or (self.every_days and self.every_days > 1))

    def amounts(self):
        if self.slots:
            return {s: (a if a is not None else self.amount) for s, a in self.slots.items()}
        return {"each": self.amount}


@dataclass
class Finding:
    field: str
    kind: str          # different, missing or extra
    written: object
    said: object


NIGHTISH = {"evening", "night", "bed"}


def _same_slots(a, b):
    """1-0-1 is said as "subah shaam" as often as "subah raat". Accept that, and
    nothing looser. A pharmacist still has to confirm this rule."""
    a, b = set(a), set(b)
    if a == b:
        return True
    if len(a & NIGHTISH) == 1 and len(b & NIGHTISH) == 1 and a - NIGHTISH == b - NIGHTISH:
        only_one = len(a) == 1
        return not only_one or "evening" not in (a | b)
    return False


SPREAD = {2: [{"morning", "evening"}, {"morning", "night"}, {"morning", "bed"}],
          3: [{"morning", "noon", "evening"}, {"morning", "noon", "night"}, {"morning", "noon", "bed"}]}


def compare(written, said):
    """Every way in which two cards disagree."""
    out = []

    def add(name, kind, w, s):
        out.append(Finding(name, kind, w, s))

    # How often. The gap between doses comes first because it is the deadliest slip.
    if bool(written.as_needed) != bool(said.as_needed):
        known = said.how_often_known()
        add("as_needed", "different" if known else "missing", written.as_needed, said.as_needed)
    elif not written.as_needed or written.count():
        w_gap, s_gap = written.every_days or 1, said.every_days
        if not said.how_often_known() and not s_gap:
            add("how_often", "missing", written.count(), None)
        elif w_gap != (s_gap or 1):
            add("gap", "different" if s_gap else "missing", w_gap, s_gap)
        else:
            w_n, s_n = written.count() or 1, said.count() or 1
            if w_n != s_n:
                add("times", "different", w_n, s_n)
            elif written.hours and written.hours != said.hours:
                add("hours", "missing", written.hours, said.hours)
            elif written.slots and said.slots and not _same_slots(written.slots, said.slots):
                add("slots", "different", list(written.slots), list(said.slots))
            elif written.slots and not said.slots:
                if len(written.slots) == 1 or not said.count():
                    add("slots", "missing", list(written.slots), None)
            elif not written.slots and said.slots and w_n in SPREAD and set(said.slots) not in SPREAD[w_n]:
                add("slots", "extra", None, list(said.slots))
    if written.weekday is not None and said.weekday not in (None, written.weekday):
        add("weekday", "different", written.weekday, said.weekday)

    # How much.
    w_amounts, s_amounts = written.amounts(), said.amounts()
    if written.unit and said.unit and written.unit != said.unit:
        add("unit", "unsure" if "spoon" in (written.unit, said.unit) else "different", written.unit, said.unit)
    elif None in s_amounts.values() and None not in w_amounts.values():
        add("amount", "missing", w_amounts, None)
    elif not _same_amounts(w_amounts, s_amounts):
        add("amount", "different", w_amounts, s_amounts)

    # Food, days, daily limit.
    for name in ("food", "days", "max_day"):
        w, s = getattr(written, name), getattr(said, name)
        if w is not None and s is None:
            add(name, "missing", w, None)
        elif w is None and s is not None:
            add(name, "extra", None, s)
        elif w != s:
            add(name, "different", w, s)
    return out


def _same_amounts(w, s):
    """Times of day are compared elsewhere. This looks only at how much."""
    if len(set(w.values()) | set(s.values())) == 1:
        return True
    late = lambda d: {("late" if k in NIGHTISH else k): v for k, v in d.items()}
    return w == s or (len(w) == len(s) and late(w) == late(s))


def verdict(written, said):
    """right, slip (something contradicts the paper) or unclear (cannot tell)."""
    if said.problems:
        return "unclear", compare(written, said)
    found = compare(written, said)
    if any(f.kind == "different" for f in found):
        return "slip", found
    return ("unclear" if found else "right"), found
