"""Step 6. From words found on a photo to dose cards, with the checks that stop it.

Input is a list of lines. Each line is a list of words:
    {"text": "1-0-1", "conf": 91, "box": [x0, y0, x1, y1]}
It does not matter which text reader found them. The page uses tesseract.js,
the tests use the Tesseract program.

Printed prescriptions only. Handwriting is out of reach for this reader.
"""
import re
from dataclasses import dataclass, field
from typing import List, Optional

from .card import Card, verdict
from .listen import listen
from .medicines import MEDICINES, WEEKLY
from .speak import say
from .words import TABLE, clean, fold

FORMS = {"tab": "tablet", "tablet": "tablet", "cap": "capsule", "capsule": "capsule", "syp": "ml", "syr": "ml",
         "syrup": "ml", "susp": "ml", "suspension": "ml", "drops": "drop", "inhaler": "puff", "inh": "puff"}
START = re.compile(r"^\W*(?:(\d{1,2})\s*[.):]\s*)?(" + "|".join(sorted(FORMS, key=len, reverse=True)) + r")\b[.\s]*", re.I)
NUMBERED = re.compile(r"^\W*(\d{1,2})\s*[.)]\s*(?![\d\s])")    # "2. Tab" yes, "2.5 ml" no
STRENGTH = re.compile(r"(\d+(?:\.\d+)?)\s*(mg|mcg)\b(?:\s*/\s*(?:5\s*)?ml)?", re.I)
END = re.compile(r"advice|review|follow|signature|total medicines|sample only|next visit", re.I)


@dataclass
class Item:
    number: Optional[int]
    card: Card
    lines: List[str]
    box: List[int]
    conf: float                                       # lowest word confidence in the item
    holds: List[tuple] = field(default_factory=list)  # reasons not to speak: (code, English note)


def _text(line):
    return " ".join(w["text"] for w in line)


def _box(words):
    return [min(w["box"][0] for w in words), min(w["box"][1] for w in words),
            max(w["box"][2] for w in words), max(w["box"][3] for w in words)]


def starts_item(line):
    """"1. Tab. Cetirizine" starts a medicine. "1 tab once a week" does not."""
    m = START.match(line)
    word = re.match(r"[A-Za-z]{4,}", line[m.end():]) if m else None
    return bool(word) and TABLE.get(fold(word.group(0).lower())) is None


def is_hindi(line):
    return len(re.findall(r"[\u0900-\u097f]", line)) > len(re.findall(r"[A-Za-z]", line))


def parse_item(lines):
    """Lines of one medicine -> (card, second card from the Hindi line if there is one)."""
    text = " ".join(l for l in lines if not is_hindi(l))
    hindi = " ".join(l for l in lines if is_hindi(l))
    m = START.match(text)
    unit = FORMS[m.group(2).lower()] if m else None
    rest = text[m.end():] if m else re.sub(r"^\W*\d{1,2}\s*[.)]\s*", "", text)
    s = STRENGTH.search(rest)
    if s:
        name, strength = rest[:s.start()], f"{float(s.group(1)):g} {s.group(2).lower()}"
        rest = rest[s.end():]
    else:
        parts = re.match(r"\s*([A-Za-z]+)(.*)", rest)
        name, rest, strength = (parts.group(1), parts.group(2), None) if parts else ("", rest, None)
    card = listen(rest)
    card.name, card.form, card.strength = clean(name).strip(" .,:;-"), unit, strength
    if card.unit is None and unit != "ml":
        card.unit = unit
    twin = listen(hindi) if hindi else None
    if twin and twin.unit is None:
        twin.unit = card.unit
    return card, twin


def check(card, twin=None):
    """Every reason to hold a medicine back. An empty list means it may be spoken.

    None of these looks at how sure the text reader says it is.
    """
    holds = []
    add = lambda code, note: holds.append((code, note))
    if card.name not in MEDICINES:
        add("name", f"the medicine name '{card.name}' is not one this tool knows")
    elif card.strength:
        value, unit = card.strength.split()
        value = float(value) / (1000 if unit == "mcg" else 1)
        allowed = MEDICINES[card.name][1]
        if card.name == "levothyroxine":
            allowed = {x / 1000 for x in allowed}
        if value not in allowed:
            add("strength", f"{card.strength} is not a usual strength for {card.name}")
    if not card.strength:
        add("strength", "the strength could not be read")
    if card.unknown:
        add("leftover", "some words were not understood: " + ", ".join(card.unknown[:4]))
    for p in card.problems:
        add("grammar", p)
    if card.form and card.unit and card.unit != card.form:
        add("grammar", f"a {card.form} is written with a dose in {card.unit}")
    if None in card.amounts().values():
        add("missing", "how much to take could not be read")
    if not card.unit:
        add("missing", "tablet, ml or drops could not be read")
    if not card.how_often_known():
        add("missing", "how often to take it could not be read")
    amounts = [a for a in card.amounts().values() if a]
    if card.unit in ("tablet", "capsule") and amounts and max(amounts) > 4:
        add("range", "more than 4 at one time needs a second look")
    if card.unit == "ml" and amounts and max(amounts) > 20:
        add("range", "more than 20 ml at one time needs a second look")
    if (card.count() or 0) > 6 or (card.days or 0) > 365:
        add("range", "the numbers are outside the usual range")
    if card.total and card.days and amounts and card.unit in ("tablet", "capsule") and not card.as_needed:
        each_round = sum(amounts) if card.slots else amounts[0] * (card.count() or 1)
        need = each_round * -(-card.days // (card.every_days or 1))
        if not need <= card.total < need + 1:
            add("sum", f"the dose needs {float(need):g} but the paper says {card.total}")
    if card.name in WEEKLY and (card.every_days or 1) < 7:
        add("weekly", f"{card.name} is usually taken once a week, and this does not say weekly")
    if twin and verdict(card, twin)[0] != "right":
        add("two_lines", "the Hindi line and the English line do not agree")
    if not holds and any(say(card, lang) is None for lang in ("hi", "hg", "en")):
        add("readback", "the spoken sentence did not match the paper")
    return holds


def find_items(lines):
    """Lines of a prescription -> one Item per medicine."""
    groups, open_group = [], False
    for line in lines:
        text = _text(line)
        if not text.strip():
            continue
        if starts_item(text) or (open_group and NUMBERED.match(text)):
            groups.append([line])
            open_group = True
        elif END.search(text):
            open_group = False
        elif open_group:
            groups[-1].append(line)
    items = []
    for g in groups:
        texts = [_text(l) for l in g]
        words = [w for l in g for w in l]
        card, twin = parse_item(texts)
        m = NUMBERED.match(texts[0])
        items.append(Item(int(m.group(1)) if m else None, card, texts, _box(words),
                          min((w["conf"] for w in words if re.search(r"\w", w["text"])), default=0),
                          check(card, twin)))
    return items


def page_notes(items, count=None):
    """What may be missing from the page as a whole.

    count is how many medicines a person can see on the paper. The page asks for
    it, because a photo reader cannot know what it failed to see.
    """
    notes = []
    numbers = [i.number for i in items if i.number]
    if numbers and numbers != list(range(1, len(numbers) + 1)):
        notes.append(("numbering", "a number is missing in the list of medicines"))
    if count is not None and count != len(items):
        notes.append(("count", f"you see {count} medicines but {len(items)} could be read"))
    return notes


def same(a, b):
    """Do two readings of one medicine agree on everything that matters?"""
    keys = ("name", "strength", "unit", "slots", "times", "every_days", "hours", "weekday", "food",
            "as_needed", "max_day", "days", "total")
    return all(getattr(a, k) == getattr(b, k) for k in keys) and a.amounts() == b.amounts()


def agree(looks):
    """Read the photo more than once. Speak a medicine only if two readings match.

    looks is a list of item lists, best photo treatment first. The reading that two
    looks share is kept. With no match, the first reading is kept and held back.
    """
    out = []
    keys = sorted({(i.number or 0) for items in looks for i in items})
    for number in keys:
        seen = [i for items in looks for i in items if (i.number or 0) == number]
        for a, item in enumerate(seen):
            if any(same(item.card, other.card) for other in seen[a + 1:]):
                out.append(item)
                break
        else:
            seen[0].holds.append(("two_looks", "two readings of the photo did not agree"))
            out.append(seen[0])
    return out


def match_strip(lines, cards):
    """Is this strip one of the medicines on the paper? Returns (card or None, note, expiry)."""
    text = clean(" ".join(_text(l) for l in lines))
    names = [n for n in MEDICINES if re.search(rf"\b{n}\b", text)]
    s = STRENGTH.search(text)
    expiry = re.search(r"exp\w*\W*(?:date)?\W*(\d{2})\s*[/-]\s*(\d{4}|\d{2})", text)
    until = (int(expiry.group(2)) % 100 + 2000, int(expiry.group(1))) if expiry else None
    strengths = {float(m.group(1)) for m in STRENGTH.finditer(text)}
    if len(names) != 1 or len(strengths) != 1 or "+" in text:      # a mix of two medicines is not a match
        return None, "unreadable", until
    strength = f"{float(s.group(1)):g} {s.group(2)}"
    for c in cards:
        if c.name == names[0]:
            return (c, "match", until) if c.strength == strength else (None, "strength", until)
    return None, "not_on_paper", until
