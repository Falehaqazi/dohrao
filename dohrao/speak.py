"""Step 4. Say the card aloud, and check the sentence before anyone hears it.

say() builds the sentence, then listens to it with the same code that listens
to the patient. If the sentence does not come back as the same card, the tool
stays silent and sends the person to the chemist.
"""
from fractions import Fraction as F

from .card import verdict
from .listen import listen
from .medicines import MEDICINES

HI_NUM = dict(enumerate("शून्य एक दो तीन चार पाँच छह सात आठ नौ दस ग्यारह बारह तेरह चौदह पंद्रह".split()))
HG_NUM = dict(enumerate("zero ek do teen chaar paanch chhe saat aath nau das gyarah barah terah chaudah pandrah".split()))
EN_NUM = dict(enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen".split()))
HI_FRAC = {F(1, 2): "आधी", F(1, 4): "चौथाई", F(3, 4): "पौन", F(5, 4): "सवा", F(3, 2): "डेढ़", F(5, 2): "ढाई"}
HG_FRAC = {F(1, 2): "aadhi", F(1, 4): "chauthai", F(3, 4): "paun", F(5, 4): "sawa", F(3, 2): "dedh", F(5, 2): "dhai"}
EN_FRAC = {F(1, 2): "half a", F(1, 4): "a quarter of a", F(3, 4): "three quarters of a", F(5, 4): "one and a quarter",
           F(3, 2): "one and a half", F(5, 2): "two and a half"}

W = {
    "hi": dict(tablet="गोली", capsule="कैप्सूल", ml="एमएल", drop="बूँद", puff="पफ", morning="सुबह", noon="दोपहर",
               evening="शाम", night="रात को", bed="रात को सोते समय", and_="और", before="खाना खाने से पहले",
               after="खाना खाने के बाद", with_="खाने के साथ", each="एक बार में",
               days="{} दिन तक", every_day="रोज़", alt="एक दिन छोड़कर", gap="हर {} दिन में एक बार",
               week="हफ्ते में {} बार, रोज़ नहीं", month="महीने में {} बार, रोज़ नहीं", times="दिन में {} बार",
               hours="हर {} घंटे में", need="सिर्फ ज़रूरत होने पर", limit="दिन में {} से ज़्यादा नहीं"),
    "hg": dict(tablet="goli", capsule="capsule", ml="ml", drop="boond", puff="puff", morning="subah", noon="dopahar",
               evening="shaam", night="raat ko", bed="raat ko sote samay", and_="aur", before="khana khane se pehle",
               after="khana khane ke baad", with_="khane ke saath", each="ek baar mein",
               days="{} din tak", every_day="roz", alt="ek din chhodkar", gap="har {} din mein ek baar",
               week="hafte mein {} baar, roz nahi", month="mahine mein {} baar, roz nahi", times="din mein {} baar",
               hours="har {} ghante mein", need="sirf zarurat hone par", limit="din mein {} se zyada nahi"),
    "en": dict(tablet="tablet", capsule="capsule", ml="ml", drop="drop", puff="puff", morning="in the morning",
               noon="in the afternoon", evening="in the evening", night="at night", bed="at bedtime", and_="and",
               before="before food", after="after food", with_="with food", each="each time",
               days="for {} days", every_day="every day", alt="on alternate days", gap="once every {} days",
               week="{} a week, not every day", month="{} a month, not every day", times="{} a day",
               hours="every {} hours", need="only when needed", limit="not more than {} in a day"),
}
WEEKDAY = {"hi": "रविवार सोमवार मंगलवार बुधवार गुरुवार शुक्रवार शनिवार".split(),
           "hg": "ravivaar somvaar mangalvaar budhvaar guruvaar shukravaar shanivaar".split(),
           "en": "Sunday Monday Tuesday Wednesday Thursday Friday Saturday".split()}


def number(n, lang):
    n = F(n)
    if n.denominator == 1:
        return {"hi": HI_NUM, "hg": HG_NUM, "en": EN_NUM}[lang].get(int(n), str(int(n)))
    table = {"hi": HI_FRAC, "hg": HG_FRAC, "en": EN_FRAC}[lang]
    if n in table:
        return table[n]
    if n.denominator == 2 and lang != "en":
        return ("साढ़े " if lang == "hi" else "saadhe ") + number(int(n), lang)
    return f"{float(n):g}"


def quantity(n, unit, lang):
    word = W[lang][unit]
    text = number(n, lang)
    if lang == "en":
        if F(n) in EN_FRAC and unit == "ml":
            text = f"{float(n):g}"
        if F(n) > 1 and unit != "ml":
            word += "s"
    elif unit in ("ml", "capsule", "puff"):      # aadhi goli, but aadha capsule
        text = {"आधी": "आधा", "aadhi": "aadha"}.get(text, text)
    return f"{text} {word}"


def _times(n, lang):
    if lang == "en":
        return {1: "once", 2: "twice"}.get(n, f"{number(n, 'en')} times")
    return number(n, lang)


def sentence(card, lang):
    """The words only, with no safety check. Use say() instead."""
    w, bits = W[lang], []
    unit = card.unit or "tablet"
    amounts = card.amounts()
    uneven = len(set(amounts.values())) > 1

    if card.as_needed:
        bits.append(w["need"])
    if card.weekday is not None:
        bits.append({"hi": "हर {} को", "hg": "har {} ko", "en": "every {}"}[lang].format(WEEKDAY[lang][card.weekday]))
    gap = card.every_days or 1
    if gap == 2:
        bits.append(w["alt"])
    elif gap in (7, 30):
        bits.append(w["week" if gap == 7 else "month"].format(_times(card.times or 1, lang)))
    elif gap > 2:
        bits.append(w["gap"].format(number(gap, lang)))

    if uneven:
        order = [s for s in ("morning", "noon", "evening", "night", "bed") if s in amounts]
        if lang == "en":
            parts = [f"{quantity(amounts[s], unit, lang)} {w[s]}" for s in order]
        else:
            parts = [f"{w[s]} {quantity(amounts[s], unit, lang)}" for s in order]
        bits.append(", ".join(parts[:-1]) + f" {w['and_']} " + parts[-1])
    else:
        bits.append(quantity(next(iter(amounts.values())), unit, lang) +
                    (" each time" if lang == "en" and (card.count() or 1) > 1 else ""))
        if card.hours:
            bits.append(w["hours"].format(number(card.hours, lang)))
        elif gap == 1 and not card.as_needed:
            n = card.count() or 1
            bits.append(w["times"].format(_times(n, lang)) if n > 1 or not card.slots else w["every_day"])
        if card.slots:
            order = [w[s] for s in ("morning", "noon", "evening", "night", "bed") if s in card.slots]
            bits.append(order[0] if len(order) == 1 else ", ".join(order[:-1]) + f" {w['and_']} " + order[-1])
    if card.food:
        bits.append(w[card.food if card.food != "with" else "with_"])
    if card.days:
        days = w["days"].format(number(card.days, lang))
        bits.append("for one day" if days == "for one days" else days)
    if card.max_day:
        bits.append(w["limit"].format(number(card.max_day, lang)))
    text = ", ".join(bits)
    return text[0].upper() + text[1:] + ("।" if lang == "hi" else ".")


def say(card, lang):
    """Sentence that has been read back and matched, or None."""
    if card.problems or not card.unit or not card.how_often_known() or None in card.amounts().values():
        return None
    text = sentence(card, lang)
    result, _ = verdict(card, listen(text))
    return text if result == "right" else None


def title(card, lang):
    """Medicine name and strength, spoken before the sentence."""
    name = card.name or ""
    if lang == "hi" and name.lower() in MEDICINES:
        name = MEDICINES[name.lower()][0]
    else:
        name = name.capitalize()
    return f"{name} {card.strength}".strip() if card.strength else name
