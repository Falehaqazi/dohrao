"""Run with:  python -m pytest -q"""
import json
from fractions import Fraction as F

import pytest

from dohrao import app
from dohrao.ask import answer, route
from dohrao.card import Card, verdict
from dohrao.listen import listen
from dohrao.medicines import MEDICINES
from dohrao.read import agree, check, find_items, match_strip, page_notes, parse_item
from dohrao.speak import say
from evals import found
from evals.questions import run as run_questions
from evals.sayback import run as run_sayback


def lines(*texts):
    return [[{"text": w, "conf": 90, "box": [i * 10, y * 30, i * 10 + 8, y * 30 + 20]}
             for i, w in enumerate(t.split())] for y, t in enumerate(texts)]


# --- the pairs of sentences that must never be confused ---
@pytest.mark.parametrize("a,b", [
    ("din mein do baar ek goli", "do din mein ek baar ek goli"),
    ("हफ्ते में एक बार एक गोली", "दिन में एक बार एक गोली"),
    ("ek hafte tak roz ek goli", "hafte mein ek baar ek goli"),
    ("subah dedh goli", "subah dhai goli"),
    ("रोज़ रात को चौथाई गोली", "रोज़ रात को चार गोली"),
    ("khane se pehle ek goli roz", "khane ke baad ek goli roz"),
    ("subah ek, raat ko aadhi goli", "subah aadhi, raat ko ek goli"),
    ("One tablet every 8 hours", "One tablet 8 times a day"),
])
def test_close_pairs_are_different(a, b):
    assert verdict(listen(a), listen(a))[0] == "right"
    assert verdict(listen(a), listen(b))[0] == "slip"


@pytest.mark.parametrize("a,b", [
    ("1 tablet BD", "दिन में दो बार एक गोली"), ("1 tab 1-0-1", "subah shaam ek ek goli"),
    ("1 tab x 7 days OD", "roz ek goli ek hafte tak"), ("2.5 ml TDS", "din mein teen baar dhai ml"),
])
def test_same_meaning_in_other_words(a, b):
    assert verdict(listen(a), listen(b))[0] == "right"


def test_doubt_is_never_accepted():
    paper = listen("1 tablet, 0-0-1")
    for said in ("shayad raat ko ek goli", "raat ko ek ya do goli", "raat ko ek chammach", "dopahur ko ek goli", ""):
        assert verdict(paper, listen(said))[0] != "right"


# --- everything spoken is read back first ---
def test_every_common_card_can_be_spoken_and_heard():
    frequency = [dict(slots=("morning",)), dict(slots=("morning", "night")), dict(slots=("morning", "noon", "night")),
                 dict(slots=("bed",)), dict(times=1), dict(times=2), dict(times=3), dict(times=4), dict(hours=6), dict(hours=8),
                 dict(every_days=2, slots=("morning",)), dict(every_days=7, times=1), dict(every_days=30, times=1),
                 dict(as_needed=True, max_day=3)]
    for amount in (F(1, 4), F(1, 2), F(1), F(3, 2), F(2), F(5, 2)):
        for unit in ("tablet", "ml", "capsule"):
            for f in frequency:
                for food in (None, "before", "after"):
                    for days in (None, 1, 5, 14):
                        rest = {k: v for k, v in f.items() if k != "slots"}
                        card = Card(amount=amount, unit=unit, food=food, days=days,
                                    slots={s: amount for s in f.get("slots", ())}, **rest)
                        for lang in ("hi", "hg", "en"):
                            assert say(card, lang), (card, lang)


def test_silent_when_a_field_is_missing():
    assert say(Card(unit="tablet", times=2), "hi") is None
    assert say(Card(amount=F(1), unit="tablet"), "hi") is None
    assert say(Card(amount=F(1), times=2), "hi") is None


# --- the checks on the paper ---
def holds(*texts):
    return {code for code, _ in check(*parse_item(list(texts)))}


def test_checks():
    assert holds("1. Tab. Cetirizine 10 mg", "1 tab 0-0-1 x 5 days Qty 5") == set()
    assert "sum" in holds("1. Tab. Cetirizine 10 mg", "1 tab 0-0-1 x 5 days Qty 15")
    assert "weekly" in holds("1. Tab. Methotrexate 7.5 mg", "1 tab OD x 28 days")
    assert "name" in holds("1. Tab. Cetirazine 10 mg", "1 tab OD")
    assert "strength" in holds("1. Tab. Cetirizine 100 mg", "1 tab OD")
    assert "missing" in holds("1. Tab. Cetirizine 10 mg")
    assert "missing" in holds("1. Syp. Paracetamol 250 mg/5 ml", "7.5 || BD")     # the "ml" was lost
    assert "leftover" in holds("1. Tab. Cetirizine 10 mg", "1 tab OD smudge")
    assert "two_lines" in holds("1. Tab. Cetirizine 10 mg", "1 tab OD x 5 days", "दो गोली, रोज़, पाँच दिन तक")


def test_missing_medicine_is_noticed():
    items = find_items(lines("1. Tab. Cetirizine 10 mg 1 tab OD", "3. Tab. Amlodipine 5 mg 1 tab OD"))
    assert ("numbering" in dict(page_notes(items))) and ("count" in dict(page_notes(items, 3)))


def test_readings_must_agree():
    a = find_items(lines("1. Tab. Cetirizine 10 mg 1 tab OD x 5 days"))
    b = find_items(lines("1. Tab. Cetirizine 10 mg 1 tab OD x 6 days"))
    assert agree([a, b])[0].holds[-1][0] == "two_looks"
    same = find_items(lines("1. Tab. Cetirizine 10 mg 1 tab OD x 5 days"))
    assert not agree([same, find_items(lines("1. Tab. Cetirizine 10 mg 1 tab OD x 5 days"))])[0].holds


def test_strip():
    cards = [Card(name="cetirizine", strength="10 mg")]
    assert match_strip(lines("Cetirizine Tablets IP 10 mg", "EXP 08/2028"), cards)[1:] == ("match", (2028, 8))
    assert match_strip(lines("Cetirizine Tablets IP 5 mg"), cards)[1] == "strength"
    assert match_strip(lines("Amlodipine Tablets 5 mg"), cards)[1] == "not_on_paper"
    assert match_strip(lines("Cetirizine 10 mg + Phenylephrine 5 mg"), cards)[1] == "unreadable"


# --- questions ---
def test_unknown_questions_go_to_the_chemist():
    assert route("xyz abc") == "chemist"
    assert answer("raat ko kaun si dawa", [], "hi")[0] == "chemist"


# --- the page's own steps ---
def test_person_can_add_what_was_left_out():
    text = lines("1. Tab. Cetirizine 10 mg", "1 tab 0-0-1 after food x 5 days")
    app.read(json.dumps([text, text]), 1, "hg")
    step = lambda s: json.loads(app.say_back(0, s, "hg"))["result"]
    assert [step("raat ko ek goli"), step("khane ke baad"), step("5 din")] == ["unclear", "unclear", "right"]
    assert step("raat ko do goli khane ke baad 5 din") == "slip"
    assert step("raat ko ek goli khane ke baad 5 din") == "right"


def test_every_hold_has_words_in_three_languages():
    assert all(len(v) == 3 and all(v) for d in (app.HOLD, app.ASK_MORE, app.STRIP) for v in d.values())
    assert all(hindi and strengths for hindi, strengths in MEDICINES.values())


# --- the written test sets, so that a change cannot quietly make things worse ---
def test_sets():
    table, _ = run_sayback("test", show=False)
    assert table["slip", "right"] == table["unclear", "right"] == 0
    assert table["right", "right"] >= 54
    assert run_questions("test", show=False)["urgent", "urgent"] == 24
    assert found.run(show=False)["wrong"] == 0
