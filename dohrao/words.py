"""Step 1. Turn a sentence in English, Hindi or Hinglish into a list of tags.

"din mein do baar"  ->  DAY IN N(2) TIMES
"दिन में दो बार"      ->  DAY IN N(2) TIMES
"twice a day"       ->  N(2) TIMES A DAY

Three languages, one set of tags. Everything after this file is language free.
"""
import re
import unicodedata
from fractions import Fraction as F

SLOTS = ("morning", "noon", "evening", "night", "bed")


def clean(text):
    """Make spellings comparable: one digit set, no nukta, plain lower case."""
    text = unicodedata.normalize("NFD", text)
    text = text.replace("\u093c", "").replace("\u200d", "").replace("\u200c", "")
    text = unicodedata.normalize("NFC", text).replace("ँ", "ं")
    text = text.translate({0x0966 + d: str(d) for d in range(10)})
    text = text.replace("।", " . ").replace("’", "'").replace("–", "-").replace("—", "-").lower()
    for sign, value in (("½", " 1/2 "), ("¼", " 1/4 "), ("¾", " 3/4 ")):
        text = text.replace(sign, value)
    return text


def fold(word):
    """People spell Hinglish many ways. raat/rat, roz/roj, khaane/khane fold together."""
    for a, b in (("aa", "a"), ("ee", "i"), ("ii", "i"), ("oo", "u"), ("uu", "u"),
                 ("chh", "ch"), ("w", "v"), ("z", "j"), ("f", "ph")):
        word = word.replace(a, b)
    return re.sub(r"([b-df-hj-np-tv-z])\1", r"\1", word)


NUMBERS = {
    0: "zero शून्य", 1: "one single ek एक", 2: "two do दो", 3: "three teen तीन",
    4: "four char chaar चार", 5: "five paanch panch पांच", 6: "six chhe chhah chah chhai छह छे छः",
    7: "seven saat सात", 8: "eight aath आठ", 9: "nine nau नौ", 10: "ten das दस",
    11: "eleven gyarah gyara ग्यारह", 12: "twelve barah baarah bara बारह", 13: "thirteen terah तेरह",
    14: "fourteen chaudah chauda चौदह", 15: "fifteen pandrah pandra पंद्रह पन्द्रह",
    16: "sixteen solah सोलह", 17: "seventeen satrah सत्रह", 18: "eighteen atharah अठारह",
    19: "nineteen unnis उन्नीस", 20: "twenty bees बीस", 21: "ikkis इक्कीस", 25: "pachees pachis पच्चीस",
    28: "atthais अट्ठाईस", 30: "thirty tees tis तीस", 40: "forty chalis चालीस", 45: "paintalis पैंतालीस",
    50: "fifty pachas पचास", 60: "sixty साठ", 90: "ninety nabbe नब्बे",
}
FRACTIONS = {
    F(1, 2): "half aadha aadhi aadhe adha adhi आधा आधी आधे",
    F(3, 2): "dedh derh dedhh डेढ",
    F(5, 2): "dhai dhaai adhai ढाई अढाई",
    F(1, 4): "quarter chauthai चौथाई",
}
# Words that change the number after them: saadhe teen = 3.5, paune do = 1.75, sawa do = 2.25
SHIFTS = {F(1, 2): "saadhe sadhe साढे", F(-1, 4): "paune पौने", F(1, 4): "sawa sava सवा"}
ALONE = {F(3, 4): "paun pauna pauni पौन पौना पौनी"}

TAGS = {
    "DAY": "day days din dino dinon दिन दिनों",
    "WEEK": "week weeks hafte hafta hafton haphte saptah सप्ताह हफ्ते हफ्ता हफ्तों",
    "MONTH": "month months mahine mahina mahino mahinon माह महीने महीना महीनों",
    "HOUR": "hour hours hourly hrs hr ghante ghanta ghanton घंटे घंटा घंटों घण्टे",
    "MIN": "minute minutes min mins मिनट",
    "TIMES": "time times baar bar dafa dafaa martaba बार दफा",
    "IN": "in per mein me men main mai mei में",
    "EVERY": "every each har prati हर प्रति",
    "DAILY": "daily roz roj rozana rozaana रोज रोजाना प्रतिदिन nightly",
    "SKIP": "chhodkar chodkar chhodke chodke chhod chod छोडकर छोडके छोड",
    "BEFORE": "before pehle pahle pehele पहले",
    "AFTER": "after baad bad बाद",
    "WITH": "with saath sath साथ",
    "FOOD": "food meal meals eating eat khana khane khaana khaane bhojan खाना खाने भोजन",
    "TILL": "tak tk तक till until",
    "FOR": "for x",
    "NOT": "not no never don't dont nahi nahin nhi mat na नहीं मत न ना",
    "MORE": "zyada jyada zyaada ज्यादा अधिक",
    "MAX": "maximum max upto",
    "NEED": "sos prn zarurat zaroorat jarurat jrurat जरूरत needed necessary required",
    "ILL": "pain fever bukhar bukhaar dard ulti cough khansi headache breathless vomiting "
           "बुखार दर्द उल्टी खांसी",
    "IF": "if when jab tabhi agar जब तब तभी अगर",
    "MG": "mg mcg gm g iu एमजी मिलीग्राम",
    "WALI": "wali wala vali vala वाली वाला",
    "HEDGE": "maybe perhaps probably shayad शायद guess",
    "OR": "or ya या",
    "A": "a an",
    "WDAY": "sunday monday tuesday wednesday thursday friday saturday ravivaar itwaar itvaar somvaar "
            "mangalvaar budhvaar guruvaar shukravaar shanivaar रविवार इतवार सोमवार मंगलवार बुधवार "
            "गुरुवार शुक्रवार शनिवार",
    "ALT": "alternate qod eod",
    "ORD2": "other dusre doosre dusra दूसरे second",
    "ORD3": "third teesre tisre तीसरे",
    "TOTAL": "qty quantity",
}
UNITS = {
    "tablet": "tablet tablets tab tabs goli goliyan goliyaan गोली गोलियां टैबलेट",
    "capsule": "capsule capsules cap caps कैप्सूल",
    "ml": "ml एमएल मिली",
    "drop": "drop drops boond bund bunden boonden बूंद बूंदें",
    "puff": "puff puffs पफ",
    "spoon": "spoon spoons chammach chamach chamch चम्मच teaspoon tsp tablespoon tbsp",
}
SLOT_WORDS = {
    "morning": "morning subah subeh savere सुबह सवेरे",
    "noon": "noon afternoon dopahar dopaher दोपहर",
    "evening": "evening shaam sham शाम",
    "night": "night raat raath रात",
    "bed": "hs bedtime",
}
# Everything below is a phrase that means one thing. Longest phrase wins.
PHRASES = {
    "od": "N1 TIMES DAILY", "bd": "N2 TIMES DAILY", "bid": "N2 TIMES DAILY", "tds": "N3 TIMES DAILY",
    "tid": "N3 TIMES DAILY", "qid": "N4 TIMES DAILY", "ac": "BEFORE FOOD", "pc": "AFTER FOOD",
    "once": "N1 TIMES", "twice": "N2 TIMES", "thrice": "N3 TIMES", "weekly": "EVERY WEEK",
    "monthly": "EVERY MONTH", "both times": "BOTH", "dono time": "BOTH", "dono waqt": "BOTH",
    "dono samay": "BOTH", "दोनों समय": "BOTH", "दोनों वक्त": "BOTH", "दोनों टाइम": "BOTH",
    "teeno time": "ALL3", "teeno waqt": "ALL3", "तीनों समय": "ALL3", "तीनों वक्त": "ALL3", "तीनों टाइम": "ALL3",
    "khali pet": "EMPTY", "khaali pet": "EMPTY", "खाली पेट": "EMPTY", "empty stomach": "EMPTY",
    "nihar munh": "EMPTY",
    "before sleeping": "BED", "before sleep": "BED", "go to sleep": "BED", "before i go to sleep": "BED",
    "go to bed": "BED", "before bed": "BED", "bed time": "BED", "at bedtime": "BED",
    "sone se pehle": "BED", "sote samay": "BED", "sote waqt": "BED", "sote time": "BED",
    "sone ke time": "BED", "sone ke samay": "BED",
    "सोने से पहले": "BED", "सोने से ठीक पहले": "BED", "सोते समय": "BED", "सोते वक्त": "BED", "सोने के समय": "BED",
    "breakfast": "MORNING FOOD", "lunch": "NOON FOOD", "dinner": "NIGHT FOOD", "supper": "NIGHT FOOD",
    "nashta": "MORNING FOOD", "nashte": "MORNING FOOD", "नाश्ता": "MORNING FOOD", "नाश्ते": "MORNING FOOD",
    "khana kha ke": "AFTER FOOD", "khana kha kar": "AFTER FOOD", "kha ke": "AFTER FOOD",
    "kha kar": "AFTER FOOD", "khakar": "AFTER FOOD", "खाना खाकर": "AFTER FOOD", "खाकर": "AFTER FOOD",
    "खाना खा के": "AFTER FOOD", "having food": "AFTER FOOD",
    "nashte ya khane": "FOOD", "नाश्ते या खाने": "FOOD", "breakfast or food": "FOOD",
    "khana khane": "FOOD", "खाना खाने": "FOOD",
    "every other day": "ALT", "alternate day": "ALT", "alternate days": "ALT",
    "as needed": "NEED", "if needed": "NEED", "when needed": "NEED",
    "ho to": "IF", "ho tabhi": "IF", "ho tab": "IF", "hone par": "IF", "aane par": "IF", "aaye to": "IF",
    "hone pe": "IF", "aane pe": "IF", "ho toh": "IF",
    "हो तो": "IF", "होने पर": "IF", "आने पर": "IF", "आए तो": "IF", "हो तभी": "IF", "हो तब": "IF",
    "not every day": "NOTDAILY", "not daily": "NOTDAILY", "roz nahi": "NOTDAILY", "रोज नहीं": "NOTDAILY",
    "whether or not": "ALWAYS", "ho ya na ho": "ALWAYS", "हो या न हो": "ALWAYS", "हो या ना हो": "ALWAYS",
    "not more than": "MAX", "no more than": "MAX", "at most": "MAX", "up to": "MAX", "more than": "MORETHAN",
    "se zyada nahi": "ORLESS", "se jyada nahi": "ORLESS", "से ज्यादा नहीं": "ORLESS", "से अधिक नहीं": "ORLESS",
    "don't remember": "HEDGE", "not sure": "HEDGE", "i think": "HEDGE", "yaad nahi": "HEDGE",
    "pata nahi": "HEDGE", "याद नहीं": "HEDGE", "पता नहीं": "HEDGE", "pakka nahi": "HEDGE",
    "three quarters": "N3/4", "three quarter": "N3/4", "chautha hissa": "N1/4", "चौथा हिस्सा": "N1/4",
    "ek saath": "", "एक साथ": "", "at once": "", "each time": "", "every time": "",
    "when i wake up": "MORNING", "after waking up": "MORNING", "after i wake up": "MORNING", "wake up": "MORNING", "uthte hi": "MORNING", "uth ke": "MORNING", "uth kar": "MORNING", "uthkar": "MORNING",
    "उठते ही": "MORNING", "उठकर": "MORNING",
}


def _build():
    table = {}

    def put(words, tag):
        for w in words.split():
            key = fold(clean(w))
            assert table.get(key, tag) == tag, (w, key, table[key], tag)
            table[key] = tag

    for n, words in NUMBERS.items():
        put(words, ("N", F(n)))
    for n, words in FRACTIONS.items():
        put(words, ("N", n))
    for n, words in ALONE.items():
        put(words, ("N", n))
    for n, words in SHIFTS.items():
        put(words, ("SHIFT", n))
    put("sau सौ hundred", ("HUNDRED", None))
    for tag, words in TAGS.items():
        put(words, (tag, None))
    for unit, words in UNITS.items():
        put(words, ("U", unit))
    for slot, words in SLOT_WORDS.items():
        put(words, ("SLOT", slot))
    return table


TABLE = _build()
PHRASE_TABLE = {}                                  # first word -> phrases, longest first
for _k, _v in PHRASES.items():
    _words = tuple(fold(w) for w in clean(_k).split())
    PHRASE_TABLE.setdefault(_words[0], []).append((_words, _v))
for _list in PHRASE_TABLE.values():
    _list.sort(key=lambda kv: -len(kv[0]))
WEEKDAYS = {}
for i, group in enumerate(("sunday ravivaar itwaar itvaar रविवार इतवार", "monday somvaar सोमवार",
                           "tuesday mangalvaar मंगलवार", "wednesday budhvaar बुधवार",
                           "thursday guruvaar गुरुवार", "friday shukravaar शुक्रवार",
                           "saturday shanivaar शनिवार")):
    for w in group.split():
        WEEKDAYS[fold(clean(w))] = i

GRID = re.compile(r"(?<![\d/.-])(\d(?:/\d|\.5)?(?:\s*[-+]\s*\d(?:/\d|\.5)?){2,3})(?![\d/-])")
TOKEN = re.compile(r"\d+/\d+|\d+\.\d+|\d+|[\u0900-\u097f]+|[a-z]+(?:'[a-z]+)?|<grid[^>]*>")


def _near(a, b):
    """One letter apart: changed, added, lost, or two neighbours swapped."""
    if a == b or abs(len(a) - len(b)) > 1:
        return False
    i = next((k for k, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
    return a[i + 1:] == b[i + 1:] or a[i:] == b[i + 1:] or a[i + 1:] == b[i:] or \
        (a[i:i + 2] == b[i:i + 2][::-1] and a[i + 2:] == b[i + 2:])


DOSE_WORDS = [w for w, (t, _) in TABLE.items() if len(w) >= 4 and t in
              ("N", "SLOT", "U", "FOOD", "BEFORE", "AFTER", "DAY", "WEEK", "MONTH", "HOUR", "DAILY", "SKIP", "SHIFT", "WDAY")]


def sounds_like_dose(word):
    """An unknown word that is one letter away from a dose word, such as "dopahur"."""
    return next((w for w in DOSE_WORDS for x in (word, fold(word)) if len(x) >= 4 and _near(x, w)), None)


def _phrase_tag(name):
    if name in ("MORNING", "NOON", "NIGHT"):
        return ("SLOT", name.lower())
    if name == "BED":
        return ("SLOT", "bed")
    if re.match(r"N\d", name):
        return ("N", F(name[1:]))
    return (name, None)


def tag(text):
    """Return a list of (tag, value, original word). Unknown words get the tag X."""
    text = clean(text)
    text = GRID.sub(lambda m: " <grid" + re.sub(r"\s*[-+]\s*", ",", m.group(1)) + "> ", text)
    raw = TOKEN.findall(text)
    keys = [w if w.startswith("<") else fold(w) for w in raw]
    out, i = [], 0
    while i < len(keys):
        if keys[i].startswith("<grid"):
            out.append(("GRID", tuple(F(x) for x in raw[i][5:-1].split(",")), raw[i]))
            i += 1
            continue
        for words, meaning in PHRASE_TABLE.get(keys[i], ()):
            if tuple(keys[i:i + len(words)]) == words:
                said = " ".join(raw[i:i + len(words)])
                out += [(*_phrase_tag(m), said) for m in meaning.split()]
                i += len(words)
                break
        else:
            w = keys[i]
            if re.match(r"\d", w):
                out.append(("N", F(w), raw[i]))
            else:
                t, v = TABLE.get(w, ("X", None))
                out.append((t, WEEKDAYS[w] if t == "WDAY" else v, raw[i]))
            i += 1
    return _numbers(out)


def _numbers(tokens):
    """Join number words: paanch sau -> 500, one and a half -> 1.5, saadhe teen -> 3.5."""
    out, i = [], 0
    kinds = [t[0] for t in tokens]
    while i < len(tokens):
        t, v, w = tokens[i]
        nxt = tokens[i + 1] if i + 1 < len(tokens) else (None, None, "")
        if t == "SHIFT":
            if nxt[0] == "N" and nxt[1] >= 1 and nxt[1].denominator == 1:
                out.append(("N", nxt[1] + v, w + " " + nxt[2]))
                i += 2
                continue
            # "sawa goli" on its own is 1.25. "saadhe" or "paune" alone make no number.
            out.append(("N", F(5, 4), w) if v == F(1, 4) else ("STRAY", v, w))
            i += 1
            continue
        if t == "N" and nxt[0] == "HUNDRED":
            total, step = v * 100, 2
            if i + 2 < len(tokens) and kinds[i + 2] == "N" and tokens[i + 2][1] < 100:
                total, step = total + tokens[i + 2][1], 3
            out.append(("N", total, " ".join(x[2] for x in tokens[i:i + step])))
            i += step
            continue
        if t == "N" and v.denominator == 1:
            j = i + 1
            while j < len(tokens) and (kinds[j] == "A" or tokens[j][2] in ("and", "aur", "और")):
                j += 1
            if j > i + 1 and j < len(tokens) and tokens[j][2] in ("half", "quarter"):
                out.append(("N", v + tokens[j][1], " ".join(x[2] for x in tokens[i:j + 1])))
                i = j + 1
                continue
            if nxt[0] == "N" and re.match(r"\d+/\d+$", nxt[2]) and re.match(r"\d+$", w):
                out.append(("N", v + nxt[1], w + " " + nxt[2]))
                i += 2
                continue
        out.append((t, v, w))
        i += 1
    return out
