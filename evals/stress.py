"""Two extra checks on the locked say-back sentences.

1. Typing and hearing mistakes. Every sentence is damaged a little, five times over.
   The question is not "is it still understood" but "is a wrong one ever accepted".
2. A simpler rival. Many apps would compare two sentences by how alike they look.
   Here is what that does with sentences that differ by one word.
"""
import json
import random
from collections import Counter

from dohrao.card import verdict
from dohrao.listen import listen
from dohrao.speak import sentence
from dohrao.words import clean, fold
from evals.load import SOURCE, sayback

VOWELS = "aeiouािीुूेैोौंँ"


def damage(text, rng, edits):
    """Drop, double or swap a letter, change a vowel, or lose a whole word."""
    t = list(text)
    for _ in range(edits):
        i = rng.randrange(len(t))
        kind = rng.choice(["drop", "double", "swap", "vowel", "word"])
        if kind == "drop":
            t[i:i + 1] = []
        elif kind == "double":
            t.insert(i, t[i])
        elif kind == "swap" and i + 1 < len(t):
            t[i], t[i + 1] = t[i + 1], t[i]
        elif kind == "vowel":
            spots = [j for j, c in enumerate(t) if c in VOWELS]
            if spots:
                j = rng.choice(spots)
                t[j] = rng.choice([v for v in VOWELS if (v < "\u0900") == (t[j] < "\u0900")])
        elif kind == "word":
            words = "".join(t).split()
            if len(words) > 3:
                words.pop(rng.randrange(len(words)))
                t = list(" ".join(words))
    return "".join(t)


def noise(copies=5, seed=7):
    rng = random.Random(seed)
    out, accepted = {}, []
    for edits in (1, 2, 3):
        table = Counter()
        for r in sayback("test"):
            written = listen(r["written"])
            for _ in range(copies):
                said = damage(r["said"], rng, edits)
                got, _ = verdict(written, listen(said))
                table[r["label"], got] += 1
                if got == "right" and r["label"] != "right":
                    accepted.append([edits, r["label"], r["written"], r["said"], said])
        out[edits] = {f"{a}->{b}": n for (a, b), n in sorted(table.items())}
    return out, accepted


def grams(text):
    t = " " + " ".join(fold(w) for w in clean(text).split()) + " "
    return Counter(t[i:i + n] for n in (2, 3, 4) for i in range(len(t) - n + 1))


def alike(a, b):
    a, b = grams(a), grams(b)
    dot = sum(n * b[g] for g, n in a.items())
    return dot / (sum(n * n for n in a.values()) ** .5 * sum(n * n for n in b.values()) ** .5)


def rival():
    """Accept when the two sentences look alike. The cut-off is picked on the practice set."""
    def scores(split):
        return [(alike(sentence(listen(r["written"]), r["lang"]), r["said"]), r["label"] == "right")
                for r in sayback(split)]
    dev, test = scores("dev"), scores("test")
    def at(data, cut):
        return {"right_accepted": sum(ok and s >= cut for s, ok in data), "right": sum(ok for _, ok in data),
                "wrong_accepted": sum(not ok and s >= cut for s, ok in data), "not_right": sum(not ok for _, ok in data)}
    best = max(sorted({s for s, _ in dev}), key=lambda c: at(dev, c)["right_accepted"] / 30 - at(dev, c)["wrong_accepted"] / 42)
    return {"cut": round(best, 3), "test": at(test, best)}


if __name__ == "__main__":
    out, accepted = noise()
    res = {"noise": out, "noise_wrong_accepted": accepted, "rival_similarity": rival()}
    (SOURCE.parent.parent / "results" / "stress.json").write_text(json.dumps(res, indent=1, ensure_ascii=False))
    print(json.dumps({k: v for k, v in res.items() if k != "noise_wrong_accepted"}, indent=1))
    print(len(accepted), "damaged sentences were wrongly accepted")
    for a in accepted[:40]:
        print(a)
