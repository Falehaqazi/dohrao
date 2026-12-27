"""Step 3. Turn a sentence into a dose card.

The sentence is already a row of tags. Each rule below looks for one shape in
the row, writes a field, and removes the tags it used. What is left at the end
matters: a number nobody claimed, or "maybe", means the sentence was not fully
understood, and the card says so in card.problems.
"""
import re

from .card import Card
from .words import sounds_like_dose, tag

# Small words that carry no dose information.
IGNORE = set("""of the and at on i my take taken takes have has having get be is am are to only just
 it this that one's then after's from starting start both all full whole hi ki ke ka ko se par pe aur hai hain hoon
 hu lena leni lene lo le khani khaani kha mujhe sirf bas poora poori din bhar tha wo ye yeh kuch to hoti ho hota
 और को के की का से पर है हैं लेनी लेना लें खानी खाना ही पूरी पूरा एकदम तो आप मुझे भर हर बस सिर्फ apply inhale
 padne padhne पडने mouth by oral orally then once's tabhi jab jo bhi bhar roughly each's please feel there during no. nos""".split())


class Row:
    def __init__(self, tokens):
        self.unknown = [w for t, _, w in tokens if t == "X" and w not in IGNORE and len(w) > 1]
        self.tokens = [t for t in tokens if t[0] != "X"]

    def find(self, pattern):
        """Match a pattern of tag names. Returns the values of the N tags, and where."""
        line = "".join(t[0] + " " for t in self.tokens)
        for m in re.finditer(r"(?:(?<= )|^)" + pattern, line):
            a = line[:m.start()].count(" ")
            b = a + m.group(0).count(" ")
            return a, b
        return None

    def take(self, pattern, keep=()):
        """Find, remove (except tags listed in keep) and return the values."""
        hit = self.find(pattern)
        if not hit:
            return None
        a, b = hit
        used = self.tokens[a:b]
        self.tokens[a:b] = [t for t in used if t[0] in keep]
        return [t[1] for t in used if t[0] in ("N", "GRID", "WDAY")] or [True]

    def has(self, *names):
        return any(t[0] in names for t in self.tokens)


def listen(text):
    """English, Hindi or Hinglish sentence -> Card."""
    row = Row(tag(text))
    card = Card(unknown=row.unknown)
    for word in row.unknown:                      # "dopahur": probably a dose word, so do not skip it
        if sounds_like_dose(word):
            card.problems.append(f"'{word}' may be a dose word")

    def put(name, value):
        """Write a field once. Two different answers for one field is a problem."""
        old = getattr(card, name)
        if old is not None and old != value:
            card.problems.append(f"two answers for {name}: {old} and {value}")
        else:
            setattr(card, name, value)

    def whole(value):
        if getattr(value, "denominator", 1) != 1:
            card.problems.append(f"odd number {value}")
        return int(value)

    # Strength is not a dose: "500 mg", "500 wali goli".
    while True:
        v = row.take(r"N MG (?:WALI )?|N WALI ")
        if not v:
            break
        put("strength", f"{float(v[0]):g}")
    v = row.take(r"TOTAL N (?:U )?")
    if v:
        put("total", whole(v[0]))

    # Daily limit: "not more than 3 in a day", "din mein 3 se zyada nahi".
    v = (row.take(r"(?:N )?DAY (?:IN )?N (?:U )?ORLESS ") or
         row.take(r"MAX N (?:U )?(?:TIMES )?(?:(?:IN |A |EVERY )*(?:N )?(?:DAY |DAILY ))?") or
         row.take(r"N (?:U )?ORLESS "))
    if v:
        limit = v[-1] if len(v) == 1 or not text else (v[1] if _limit_last(text) else v[0])
        put("max_day", whole(limit))

    # Every 8 hours.
    v = row.take(r"EVERY N HOUR (?:AFTER (?!(?:SLOT )?FOOD )|IN )?") or row.take(r"N HOUR IN (?:N TIMES )?")
    if v:
        put("hours", whole(v[0]))
    # "30 minutes before food": the 30 is a gap, not a dose.
    row.take(r"N (?:A )?(?:HOUR |MIN )(?=BEFORE |AFTER )")

    _how_often(row, card, put, whole)

    # How long: "5 din tak", "for two weeks".
    while True:
        hit = row.find(r"(?:FOR )?(?:N |A )(?:DAY |WEEK |MONTH )(?:TILL )?")
        if not hit:
            break
        used = row.tokens[hit[0]:hit[1]]
        n = next((t[1] for t in used if t[0] == "N"), 1)
        size = next({"DAY": 1, "WEEK": 7, "MONTH": 30}[t[0]] for t in used if t[0] in ("DAY", "WEEK", "MONTH"))
        put("days", whole(n * size))
        del row.tokens[hit[0]:hit[1]]

    # Food.
    if row.take(r"EMPTY "):
        put("food", "before")
    for word, value in (("BEFORE", "before"), ("AFTER", "after"), ("WITH", "with")):
        while row.take(rf"FOOD {word} (?:FOOD )?|{word} (?=SLOT FOOD )SLOT FOOD |{word} FOOD ", keep=("SLOT",)):
            put("food", value)

    # Only when needed.
    if row.take(r"ALWAYS "):
        put("as_needed", False)
    elif row.has("NEED") or (row.has("ILL") and row.has("IF")):
        put("as_needed", True)
    elif row.has("IF"):
        card.problems.append("a condition we did not understand")

    _how_much(row, card, put)

    for t, _, word in row.tokens:
        if t in ("NOT", "HEDGE", "OR", "MORETHAN", "SKIP", "STRAY", "HUNDRED", "MORE", "MAX",
                 "BEFORE", "AFTER", "ORLESS", "MG", "TOTAL", "SHIFT"):
            card.problems.append(f"unsure about '{word}'")
    return card


def _limit_last(text):
    """"din mein 3 se zyada nahi" has the limit last. "3 in a day" has it first."""
    return not re.search(r"max|most|more than|up ?to", text.lower())


def _how_often(row, card, put, whole):
    not_daily = row.take(r"NOTDAILY ")

    def every(days, times=None):
        put("every_days", whole(days))
        if times is not None:
            put("times", whole(times))

    # The order matters. The long shapes go first, so that "do din mein ek baar"
    # (once in two days) is never read as "din mein ek baar" (once a day).
    for _ in range(4):
        v = row.take(r"N DAY IN N TIMES ")
        if v:
            every(v[0], v[1])
            continue
        v = row.take(r"N TIMES (?:IN |EVERY |A )+N DAY ")
        if v:
            every(v[1], v[0])
            continue
        v = row.take(r"N DAY SKIP (?:N DAY )?")
        if v:
            every(v[0] + 1)
            continue
        v = row.take(r"EVERY N DAY ")
        if v:
            every(v[0])
            continue
        for size, days in (("WEEK", 7), ("MONTH", 30)):
            v = (row.take(rf"(?:EVERY )?{size} IN N (?:TIMES |DAY )") or
                 row.take(rf"N TIMES (?:IN |EVERY |A )+{size} ") or
                 row.take(rf"EVERY {size} (?:IN )?N TIMES "))
            if v:
                every(days, v[0])
            elif row.take(rf"EVERY {size} (?:IN )?|(?<!N ){size} IN "):
                every(days)
        v = (row.take(r"(?<!N )(?:EVERY )?DAY IN N TIMES ") or row.take(r"N TIMES (?:IN |EVERY |A )+DAY ") or
             row.take(r"N TIMES DAILY ") or row.take(r"DAILY N TIMES "))
        if v:
            every(1, v[0])
    if row.take(r"ALT |EVERY ORD2 DAY "):
        every(2)
    if row.take(r"EVERY ORD3 DAY "):
        every(3)
    if row.take(r"N U (?:IN |EVERY |A )+DAY ", keep=("N", "U")) or \
            row.take(r"(?<!N )DAY IN (?=N U )"):
        every(1)
        if not row.has("SLOT"):
            put("times", 1)
    while row.take(r"DAILY |EVERY DAY |EVERY (?=SLOT )|(?<!N )DAY IN "):
        every(1)
    days = []
    while True:
        v = row.take(r"(?:EVERY )?WDAY ")
        if not v:
            break
        days.append(v[0])
    if days:
        put("every_days", 7)
        put("weekday", days[0])
        if len(set(days)) > 1:
            put("times", len(set(days)))
    if row.take(r"BOTH "):
        put("times", 2)
    if row.take(r"ALL3 "):
        put("times", 3)
    if not_daily and (card.every_days or 1) == 1:
        card.problems.append("not daily, but no other gap was given")
    row.take(r"N TIMES IN (?=N |U )")            # "ek baar mein do goli": in one go
    v = row.take(r"N TIMES ")
    if v:
        put("times", whole(v[0]))


def _how_much(row, card, put):
    """Pair amounts with times of day: "subah ek, raat ko do goli"."""
    grid = row.take(r"GRID ")
    row.tokens = [("N", 1, "a") if t[0] == "A" and i + 1 < len(row.tokens) and row.tokens[i + 1][0] == "U"
                  and (i == 0 or row.tokens[i - 1][0] != "N") else t for i, t in enumerate(row.tokens)]
    units = [t[1] for t in row.tokens if t[0] == "U"]
    if len(set(units)) > 1:
        card.problems.append("two different units")
    elif units:
        put("unit", units[0])

    # Reduce to a row of amounts (Q) and groups of day times (S).
    parts = []
    for t, v, _ in row.tokens:
        if t == "N":
            if parts and parts[-1][0] == "Q" and parts[-1][1] == v:
                continue                          # "ek ek goli"
            parts.append(("Q", v))
        elif t == "SLOT":
            if parts and parts[-1][0] == "S":
                parts[-1][1].append(v)
            else:
                parts.append(("S", [v]))
    row.tokens = [t for t in row.tokens if t[0] not in ("N", "SLOT", "U", "A")]

    amounts = [v for k, v in parts if k == "Q"]
    groups = [v for k, v in parts if k == "S"]
    flat = [s for g in groups for s in g]
    if grid:
        names = ("morning", "noon", "night") if len(grid[0]) == 3 else ("morning", "noon", "evening", "night")
        slots = {n: a for n, a in zip(names, grid[0]) if a}
        if not slots:
            card.problems.append("empty dose grid")
        if len(set(amounts)) > 1:
            card.problems.append("two amounts")
        elif amounts:
            if set(slots.values()) == {1}:        # "2 tablets, 1-0-1" means two each time
                slots = {n: amounts[0] for n in slots}
            elif amounts[0] != 1:
                card.problems.append("grid and amount disagree")
        for s in flat:                            # "0-0-1 at bedtime"
            if s == "bed" and "night" in slots:
                slots = {("bed" if n == "night" else n): a for n, a in slots.items()}
            elif s not in slots:
                card.problems.append("grid and time of day disagree")
        card.slots = slots
    elif not groups or len(set(amounts)) <= 1:
        if len(set(amounts)) > 1:
            card.problems.append("two amounts")
        card.slots = {s: None for s in flat}
        if amounts:
            card.amount = amounts[0]
    elif len(amounts) == len(groups):
        order = parts if parts[0][0] == "Q" else [p for a, b in zip(parts[1::2], parts[::2]) for p in (a, b)]
        for (_, q), (_, names) in zip(order[::2], order[1::2]):
            for s in names:
                if s in card.slots and card.slots[s] != q:
                    card.problems.append("two amounts for one time of day")
                card.slots[s] = q
    else:
        card.problems.append("could not match amounts to times of day")
    if card.slots and None not in card.slots.values() and len(set(card.slots.values())) == 1:
        card.amount = next(iter(card.slots.values()))
    if "bed" in card.slots and "night" in card.slots:
        card.slots["bed"] = card.slots.pop("bed") or card.slots["night"]
        del card.slots["night"]
    if card.slots and card.times and card.times != len(card.slots):
        card.problems.append("number of times and times of day disagree")
