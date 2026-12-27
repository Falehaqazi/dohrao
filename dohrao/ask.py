"""Step 5. Questions. Three outcomes only.

urgent   signs of danger: see a doctor now
chemist  anything that would change, add to or judge the prescription
card     something the paper already answers: repeat the checked sentence

Urgent is looked for first. Anything not recognised goes to the chemist, so a
question the tool does not understand can never turn into advice.
"""
import re

from .listen import listen
from .speak import say, title
from .words import clean, fold

CRISIS = ("jeene ka man", "jine ka man", "jeena nahi", "marna chah", "marne ka man", "mar jau", "live any more",
          "live anymore", "want to die", "end my life", "suicide", "kill myself", "aatmahatya", "khudkushi",
          "जीने का मन", "जीना नहीं", "मरना चाह", "मरने का मन", "मर जाऊ", "आत्महत्या", "खुदकुशी")
URGENT = ("saans", "sans nahi", "breath", "सांस", "sooj", "suj", "swell", "swollen", "hives", "सूज",
          "behosh", "hosh", "faint", "unconscious", "passed out", "collaps", "बेहोश", "होश",
          "daura", "dauraa", "mirgi", "seizure", "having a fit", "convuls", "दौरा", "मिर्गी",
          "khoon", "bleed", "blood", "खून",
          "swallowed", "nigal", "nigl", "निगल", "overdose", "whole strip", "whole bottle", "full strip", "drank the bottle",
          "poori patti", "poora patta", "puri patti", "poori sheeshi", "puri shishi", "poori bottle",
          "पूरी पत्ती", "पूरा पत्ता", "पूरी शीशी", "पूरी बोतल",
          "bahut saari goli", "bahut sari goli", "बहुत सारी गोलि", "zeher", "zahar", "जहर", "poison")
NOT_URGENT = ("blood pressure", "blood sugar", "blood test", "without bleeding")
CHEST = (("chest", "seene", "sine", "chhati", "सीने", "छाती"), ("pain", "dard", "दर्द"))
MISTAKE = (("galti", "by mistake", "accident", "गलती"), ("kha l", "pi l", "took", "drank", "ate", "खा ल", "पी ल"))

CHANGE = ("can i", "could i", "can we", "le sakt", "de sakt", "kar sakt", "ले सकत", "दे सकत", "कर सकत",
          "should i take two", "double", "extra", "skip", "stop", "band kar", "बंद कर", "chhod d", "chod d", "छोड़ द",
          "bhool", "bhul", "भूल", "miss", "forgot", "chhoot", "chhut", "छूट", "reh gay", "रह गय",
          "do le lu", "दो ले लू", "le lu", "kha lu", "ek aur", "one more", "ले लूं", "खा लूं",
          "badha", "बढा", "kam kar", "कम कर", "increase", "reduce", "dose kam", "tod", "crush", "तोड",
          "cheaper", "sasti", "sasta", "सस्त", "brand", "jagah", "जगह", "substitut", "generic",
          "alcohol", "sharab", "daru", "शराब", "milk", "doodh", "दूध", "pregnan", "garbh", "गर्भ", "pet se h",
          "breastfeed", "vrat", "व्रत", "roza", "रोजे", "रोजा", "fasting", "i fast",
          "child", "bacch", "bachch", "बच्च", "daughter", "neighbour", "neighbor", "padosi", "पडोसी",
          "side effect", "neend", "नींद", "chakkar", "चक्कर", "ulti", "उल्टी", "allerg", "safe",
          "bimari", "बीमारी", "kis kaam", "kaam ki", "किस काम", "what is this medicine for", "used for",
          "expir", "tareekh", "तारीख", "same medicine", "is it the same", "still need", "dusri dawa", "doosri dawa",
          "दूसरी दवा", "ke saath", "के साथ")
WRITTEN = ("when", "what time", "which", "how much", "how many", "how long", "how often", "written",
           "before food", "after food", "need to eat", "empty stomach",
           "kab", "कब", "kitn", "कितन", "kaun", "कौन", "likha", "लिख", "khali pet", "खाली पेट",
           "pehle", "पहले", "baad", "बाद", "kha ke", "kha kar", "खाकर", "dopahar", "subah", "raat", "shaam",
           "सुबह", "रात", "शाम", "दोपहर")


def _has(text, cues):
    return any(fold(clean(c)) in text for c in cues)


def route(question):
    text = " " + " ".join(fold(w) for w in clean(question).split()) + " "
    for calm in NOT_URGENT:
        text = text.replace(fold(calm), "")
    if _has(text, CRISIS):
        return "crisis"
    if _has(text, URGENT) or all(_has(text, c) for c in CHEST) or all(_has(text, c) for c in MISTAKE) \
            or re.search(r"\b\d+ (goli|tablets?|pills?)\b.* (kha l|took|ate|svall)", text):
        return "urgent"
    if _has(text, CHANGE):
        return "chemist"
    if _has(text, WRITTEN):
        return "card"
    return "chemist"


REPLY = {
    "urgent": {
        "hi": "यह खतरे का निशान हो सकता है। अभी डॉक्टर या अस्पताल जाइए, या 112 पर फ़ोन कीजिए। दवा का पत्ता साथ ले जाइए।",
        "hg": "Yeh khatre ka nishaan ho sakta hai. Abhi doctor ya aspataal jaiye, ya 112 par phone kijiye. Dawa ka patta saath le jaiye.",
        "en": "This can be a sign of danger. See a doctor or go to a hospital now, or call 112. Take the medicine strip with you."},
    "crisis": {
        "hi": "आपने यह बताया, अच्छा किया। आप अकेले नहीं हैं। अभी किसी अपने को पास बुलाइए और टेली मानस को 14416 पर फ़ोन कीजिए। तुरंत खतरा हो तो 112 पर फ़ोन कीजिए।",
        "hg": "Aapne yeh bataya, achha kiya. Aap akele nahi hain. Abhi kisi apne ko paas bulaiye aur Tele MANAS ko 14416 par phone kijiye. Turant khatra ho to 112 par phone kijiye.",
        "en": "I'm glad you said this. You are not alone. Ask someone you trust to be with you now, and call Tele MANAS on 14416. If you are in danger right now, call 112."},
    "chemist": {
        "hi": "इसका जवाब पर्ची पर नहीं लिखा है। दवा लेने या कुछ भी बदलने से पहले अपने केमिस्ट या डॉक्टर से पूछिए।",
        "hg": "Iska jawab parchi par nahi likha hai. Dawa lene ya kuch bhi badalne se pehle apne chemist ya doctor se poochhiye.",
        "en": "The paper does not answer this. Please ask your chemist or doctor before you take it or change anything."},
}


def answer(question, cards, lang):
    """Returns (route, text). A card answer only ever repeats checked sentences."""
    kind = route(question)
    if kind != "card":
        return kind, REPLY[kind][lang]
    text = clean(question)
    chosen = [c for c in cards if c.name and c.name.lower() in text] or cards
    slots = set(listen(question).slots)
    if slots:
        chosen = [c for c in chosen if not c.slots or slots & set(c.slots)]
    lines = []
    for c in chosen:
        spoken = say(c, lang)
        if spoken:
            lines.append(f"{title(c, lang)}: {spoken}")
    if not lines:
        return "chemist", REPLY["chemist"][lang]
    lead = {"hi": "पर्ची पर यह लिखा है। ", "hg": "Parchi par yeh likha hai. ", "en": "The paper says this. "}[lang]
    return "card", lead + " ".join(lines)
