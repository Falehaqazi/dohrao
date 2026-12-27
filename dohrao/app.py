"""Step 7. What the page calls. Plain data in, plain data out.

The page keeps no rules of its own. It sends words found on the photo, or what
the person said, and shows what comes back.
"""
import json
from datetime import date

from .ask import answer
from .card import verdict
from .listen import listen
from .read import agree, find_items, match_strip, page_notes
from .speak import W, WEEKDAY, _times, number, quantity, say, title

state = {"items": [], "said": {}}
PICK = {"hi": 0, "hg": 1, "en": 2}

# Why a medicine is held back, in words for the person holding the paper.
HOLD = {
    "name": ("दवा का नाम पक्का नहीं है।", "Dawa ka naam pakka nahi hai.", "The medicine's name is not certain."),
    "strength": ("दवा की ताकत (mg) पक्की नहीं है।", "Dawa ki taakat (mg) pakki nahi hai.", "The strength is not certain."),
    "missing": ("खुराक साफ नहीं पढ़ी गई।", "Khuraak saaf nahi padhi gayi.", "The full dose could not be read."),
    "leftover": ("इस लाइन के कुछ शब्द समझ नहीं आए।", "Is line ke kuch shabd samajh nahi aaye.",
                 "Some words on this line were not clear."),
    "grammar": ("इस लाइन की दो बातें आपस में नहीं मिलतीं।", "Is line ki do baatein aapas mein nahi miltin.",
                "Two things on this line do not fit together."),
    "range": ("यह मात्रा आम तौर से ज़्यादा लगती है।", "Yeh maatra aam taur se zyada lagti hai.",
              "This amount looks higher than usual."),
    "sum": ("खुराक और गोलियों की गिनती मेल नहीं खाती।", "Khuraak aur goliyon ki ginti mel nahi khaati.",
            "The dose and the number of tablets do not add up."),
    "weekly": ("यह दवा अक्सर हफ्ते में एक बार ली जाती है, पर यहाँ ऐसा नहीं लिखा।",
               "Yeh dawa aksar hafte mein ek baar li jaati hai, par yahan aisa nahi likha.",
               "This medicine is often taken once a week, but the paper does not say so."),
    "two_lines": ("हिंदी और अंग्रेज़ी की लाइनें अलग बात कहती हैं।", "Hindi aur English ki lines alag baat kehti hain.",
                  "The Hindi and English lines say different things."),
    "two_looks": ("फोटो दो बार पढ़ी, दोनों बार अलग निकला।", "Photo do baar padhi, dono baar alag nikla.",
                  "Two readings of the photo gave two different answers."),
    "readback": ("सुनाया जाने वाला वाक्य पर्ची से नहीं मिला।", "Sunaya jaane wala vaakya parchi se nahi mila.", "The spoken sentence did not match the paper."),
}
ASK_MORE = {
    "amount": ("एक बार में कितनी लेनी है?", "Ek baar mein kitni leni hai?", "How much each time?"),
    "how_often": ("दिन में कितनी बार, या कब लेनी है?", "Din mein kitni baar, ya kab leni hai?", "How often, or when?"),
    "gap": ("रोज़ लेनी है या बीच में दिन छोड़कर?", "Roz leni hai ya beech mein din chhodkar?", "Every day, or with a gap of days?"),
    "slots": ("किस समय लेनी है?", "Kis samay leni hai?", "At what time of day?"),
    "hours": ("कितने घंटे के अंतर पर?", "Kitne ghante ke antar par?", "How many hours apart?"),
    "food": ("खाने से पहले या बाद में?", "Khane se pehle ya baad mein?", "Before food or after food?"),
    "days": ("कितने दिन तक?", "Kitne din tak?", "For how many days?"),
    "max_day": ("एक दिन में ज़्यादा से ज़्यादा कितनी?", "Ek din mein zyada se zyada kitni?", "At most how many in one day?"),
    "as_needed": ("रोज़ लेनी है या सिर्फ ज़रूरत पर?", "Roz leni hai ya sirf zarurat par?", "Every day, or only when needed?"),
    "unit": ("चम्मच से नहीं, दवा के साथ मिले नाप से नापिए। कितने एमएल?",
             "Chammach se nahi, dawa ke saath mile naap se naapiye. Kitne ml?",
             "Not a kitchen spoon. Use the marked cup. How many ml?"),
}
SLIP = ("पर्ची पर है: {w}। आपने कहा: {s}।", "Parchi par hai: {w}. Aapne kaha: {s}.", "The paper says: {w}. You said: {s}.")
EXTRA = ("आपने कहा: {s}। यह पर्ची पर नहीं लिखा।", "Aapne kaha: {s}. Yeh parchi par nahi likha.",
         "You said: {s}. The paper does not say that.")
RIGHT = ("बिल्कुल सही।", "Bilkul sahi.", "That's right.")
AGAIN = ("पक्का समझ नहीं आया। एक बार फिर, धीरे से बताइए।", "Pakka samajh nahi aaya. Ek baar phir, dheere se bataiye.",
         "That was not clear. Please say it once more, slowly.")
CHEMIST = ("कोई बात नहीं। यह पर्ची केमिस्ट को दिखाकर एक बार पूछ लीजिए।",
           "Koi baat nahi. Yeh parchi chemist ko dikhakar ek baar poochh lijiye.",
           "No problem. Please show this paper to the chemist and ask once.")


def _value(name, value, card, lang):
    """One field, in words."""
    w = W[lang]
    if name == "amount":
        values = list(value.items())
        if len({v for _, v in values}) == 1:
            return quantity(values[0][1], card.unit or "tablet", lang)
        return ", ".join(f"{w[s]} {quantity(v, card.unit or 'tablet', lang)}" for s, v in values)
    if name == "times":
        return w["times"].format(_times(value, lang))
    if name == "gap":
        if value == 1:
            return w["every_day"]
        if value == 2:
            return w["alt"]
        if value in (7, 30):
            return w["week" if value == 7 else "month"].format(_times(card.times or 1, lang))
        return w["gap"].format(number(value, lang))
    if name == "slots":
        return ", ".join(w[s] for s in value)
    if name == "hours":
        return w["hours"].format(number(value, lang))
    if name == "food":
        return w["with_" if value == "with" else value]
    if name == "days":
        return w["days"].format(number(value, lang))
    if name == "max_day":
        return w["limit"].format(number(value, lang))
    if name == "as_needed":
        return w["need"] if value else w["every_day"]
    if name == "weekday":
        return WEEKDAY[lang][value]
    if name == "unit":
        return w.get(value, value)
    return str(value)


def _show(index, item, lang):
    c = item.card
    codes = list(dict.fromkeys(code for code, _ in item.holds))
    spoken = None if codes else say(c, lang)
    return {"index": index, "title": title(c, lang), "sentence": spoken, "box": item.box,
            "held": [HOLD[k][PICK[lang]] for k in codes],
            "for_chemist": None if spoken else
            "Please check this line with the patient: " + " / ".join(item.lines) + ". " +
            "; ".join(dict.fromkeys(note for _, note in item.holds)) + ".",
            "slots": {s: float(a) for s, a in c.amounts().items() if a} if c.slots else None,
            "unit": c.unit, "gap": c.every_days or 1, "per_gap": c.count() if c.every_days == 7 else None, "as_needed": bool(c.as_needed)}


def read(looks_json, count, lang):
    """Words from two or three readings of one photo -> medicines to show."""
    readings = [find_items(lines) for lines in json.loads(looks_json)]
    state["items"], state["said"] = agree(readings), {}
    notes = [code for code, _ in page_notes(state["items"], count)]
    return json.dumps({"items": show(lang), "notes": notes}, ensure_ascii=False)


def show(lang):
    return [_show(n, i, lang) for n, i in enumerate(state["items"])]


def show_json(lang):
    return json.dumps(show(lang), ensure_ascii=False)


def say_back(index, text, lang):
    """The person repeats the instruction. Say what is right, wrong or left out."""
    k, card = PICK[lang], state["items"][index].card
    before = state["said"].get(index, "")
    said_text = f"{before} . {text}" if before else text
    said = listen(said_text)
    result, found = verdict(card, said)
    if before and result == "slip":                 # an answer to our question, judged on its own too
        alone, _ = verdict(card, listen(text))
        if alone == "right":
            result, found = "right", []
    lines, tries = [], state["said"].get(("tries", index), 0) + 1
    if result == "right":
        lines = [RIGHT[k]]
        state["said"].pop(index, None)
    else:
        different = [f for f in found if f.kind == "different"]
        extra = [f for f in found if f.kind == "extra"]
        missing = [f for f in found if f.kind in ("missing", "unsure")]
        if said.problems:
            lines, result = [AGAIN[k]], "unclear"
            state["said"].pop(index, None)
        elif different:
            lines = [SLIP[k].format(w=_value(f.field, f.written, card, lang).rstrip("।."),
                                    s=_value(f.field, f.said, said, lang).rstrip("।.")) for f in different[:2]]
            state["said"].pop(index, None)
        elif extra:
            lines = [EXTRA[k].format(s=_value(f.field, f.said, said, lang)) for f in extra[:1]]
            state["said"].pop(index, None)
        elif missing:
            lines = [ASK_MORE[missing[0].field][k]]
            if missing[0].field != "unit":
                state["said"][index] = said_text    # keep it, so they only add what is missing
        if tries >= 4:
            lines.append(CHEMIST[k])
    state["said"]["tries", index] = 0 if result == "right" else tries
    return json.dumps({"result": result, "lines": lines, "tries": tries}, ensure_ascii=False)


def question(text, lang):
    cards = [i.card for i in state["items"] if not i.holds]
    kind, reply = answer(text, cards, lang)
    return json.dumps({"kind": kind, "text": reply}, ensure_ascii=False)


STRIP = {
    "match": ("हाँ, यह पत्ता पर्ची वाली दवा का है: {}।", "Haan, yeh patta parchi wali dawa ka hai: {}.",
              "Yes, this strip is on the paper: {}."),
    "strength": ("रुकिए। नाम वही है, पर ताकत (mg) अलग है। केमिस्ट से पूछिए।",
                 "Rukiye. Naam wahi hai, par taakat (mg) alag hai. Chemist se poochhiye.",
                 "Stop. The name is the same but the strength is different. Ask the chemist."),
    "not_on_paper": ("रुकिए। यह दवा पर्ची पर नहीं मिली। केमिस्ट से पूछिए।",
                     "Rukiye. Yeh dawa parchi par nahi mili. Chemist se poochhiye.",
                     "Stop. This medicine was not found on the paper. Ask the chemist."),
    "unreadable": ("पत्ते पर नाम और mg साफ नहीं दिखे। पास से दूसरी फोटो लीजिए।",
                   "Patte par naam aur mg saaf nahi dikhe. Paas se doosri photo lijiye.",
                   "The name and mg on the strip were not clear. Take a closer photo."),
    "expired": ("यह दवा पुरानी हो चुकी है ({:02d}/{})। मत लीजिए। केमिस्ट को दिखाइए।",
                "Yeh dawa purani ho chuki hai ({:02d}/{}). Mat lijiye. Chemist ko dikhaiye.",
                "This strip has expired ({:02d}/{}). Do not take it. Show it to the chemist."),
}


def strip(lines_json, lang, today=None):
    today = today or date.today()
    cards = [i.card for i in state["items"] if not i.holds]
    card, note, until = match_strip(json.loads(lines_json), cards)
    k = PICK[lang]
    if until and until < (today.year, today.month):
        return json.dumps({"ok": False, "text": STRIP["expired"][k].format(until[1], until[0])}, ensure_ascii=False)
    text = STRIP[note][k].format(title(card, lang)) if note == "match" else STRIP[note][k]
    return json.dumps({"ok": note == "match", "text": text}, ensure_ascii=False)
