"""Draw made-up prescriptions and spoil them the way phone photos are spoiled.

No real patient, doctor or clinic. The medicines are common generics and the
dose lines are drawn at random from ordinary patterns.
"""
import io
import random
from fractions import Fraction as F

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from dohrao.card import Card
from dohrao.medicines import MEDICINES, WEEKLY
from dohrao.speak import sentence

FONTS = "/usr/share/fonts/truetype/noto/"
# The locked photos (seed 5000 and up) use typefaces the practice photos never had.
LOCKED_LATIN = ["../dejavu/DejaVuSans.ttf", "../liberation/LiberationSans-Regular.ttf", "../liberation/LiberationSerif-Regular.ttf"]
LATIN = ["NotoSans-Regular.ttf", "NotoSerif-Regular.ttf", "NotoSansMono-Regular.ttf"]
SYRUPS = {"paracetamol": "250 mg/5 ml", "amoxicillin": "125 mg/5 ml", "ondansetron": "2 mg/5 ml", "ibuprofen": "100 mg/5 ml"}
CAPSULES = {"amoxicillin", "omeprazole", "doxycycline"}
GRIDS = ["1-0-1", "1-1-1", "0-0-1", "1-0-0", "1-1-1-1", "0-1-0"]
CODES = [("OD", 1), ("BD", 2), ("TDS", 3), ("QID", 4)]


def line_for(rng, name):
    """One medicine: (heading, dose text, gold Card, Hindi or None)."""
    strength = rng.choice(sorted(MEDICINES[name][1]))
    unit_word = "mcg" if name == "levothyroxine" else "mg"
    form, unit, amount = "Tab.", "tablet", rng.choice([1] * 6 + [F(1, 2), F(1, 2), 2, F(3, 2)])
    if name in CAPSULES:
        form, unit, amount = "Cap.", "capsule", 1
    label = f"{strength:g} {unit_word}"
    if name in SYRUPS and rng.random() < 0.35:
        form, unit, amount, label = "Syp.", "ml", rng.choice([F(5, 2), 5, F(15, 2), 10]), SYRUPS[name]
    card = Card(name=name, strength=label.split("/")[0], unit=unit)
    days = rng.choice([3, 5, 7, 10, 14, 15, 30])
    shown = {F(1, 2): "1/2", F(3, 2): "1.5", F(5, 2): "2.5", F(15, 2): "7.5"}.get(F(amount), str(amount))
    per = 0
    if name in WEEKLY:
        text, card.every_days, card.times = f"{shown} {_word(unit, amount)} once a week", 7, 1
        days = rng.choice([28, 56])
        per = F(amount) / 7
    elif rng.random() < 0.12:
        text, card.as_needed = f"{shown} {_word(unit, amount)} SOS", True
        card.max_day = rng.choice([2, 3, 4])
        text += f" (max {card.max_day} in a day)"
        days = None
    elif rng.random() < 0.55:
        grid = rng.choice(GRIDS)
        names = ("morning", "noon", "night") if grid.count("-") == 2 else ("morning", "noon", "evening", "night")
        card.slots = {n: F(amount) for n, g in zip(names, grid.split("-")) if g == "1"}
        text = f"{shown} {_word(unit, amount)} {grid}"
        per = F(amount) * len(card.slots)
    elif rng.random() < 0.15:
        text, card.every_days, card.times = f"{shown} {_word(unit, amount)} alternate days", 2, None
        per = F(amount) / 2
    else:
        code, n = rng.choice(CODES)
        text, card.times, card.every_days = f"{shown} {_word(unit, amount)} {code}", n, 1
        per = F(amount) * n
    card.amount = F(amount)
    if rng.random() < 0.7 and not card.as_needed:
        card.food = rng.choice(["before", "after", "after"])
        text += f" {card.food} food"
    if days:
        card.days = days
        text += f" x {days} days"
        if unit != "ml" and rng.random() < 0.6:
            rounds = -(-days // (card.every_days or 1))
            each = sum(card.slots.values()) if card.slots else card.amount * (card.times or 1)
            card.total = int(-(-(each * rounds) // 1))
            text += f"  Qty {card.total}"
    return f"{form} {name.title()} {label}", text, card


def _word(unit, amount):
    return {"tablet": "tab", "capsule": "cap", "ml": "ml"}[unit]


def page(seed):
    """Returns (image, list of gold cards, layout)."""
    rng = random.Random(seed)
    layout = ["one_line", "two_lines", "with_hindi"][seed % 3]
    latin = ImageFont.truetype(FONTS + rng.choice(LOCKED_LATIN if seed >= 5000 else LATIN), 32)
    deva = ImageFont.truetype(FONTS + ("NotoSerif" if seed >= 5000 else "NotoSans") + "Devanagari-Regular.ttf", 33)
    bold = ImageFont.truetype(FONTS + "NotoSans-Bold.ttf", 42)
    small = ImageFont.truetype(FONTS + "NotoSans-Regular.ttf", 26)
    img = Image.new("RGB", (1650, 1500), "white")
    d = ImageDraw.Draw(img)
    d.text((90, 60), "SAMPLE CLINIC", font=bold, fill="black")
    d.text((90, 123), "Dr. A. Sample (made-up name)", font=small, fill="black")
    d.text((90, 177), f"Patient: Demo Person {seed % 97}", font=small, fill="black")
    d.line((90, 232, 1560, 232), fill="black", width=3)
    d.text((90, 255), "Rx", font=bold, fill="black")
    y, cards = 338, []
    for i, name in enumerate(rng.sample(sorted(MEDICINES), rng.choice([2, 3, 3, 4])), 1):
        head, dose, card = line_for(rng, name)
        cards.append(card)
        if layout == "one_line":
            d.text((90, y), f"{i}. {head}  {dose}", font=latin, fill="black")
            y += 93
        else:
            d.text((90, y), f"{i}. {head}", font=latin, fill="black")
            d.text((142, y + 57), dose, font=latin, fill="black")
            y += 114
            if layout == "with_hindi":
                d.text((142, y), sentence(card, "hi"), font=deva, fill="black")
                y += 63
            y += 39
    d.text((90, 1380), "SAMPLE ONLY. NOT A REAL PRESCRIPTION.", font=small, fill="black")
    return img, cards, layout


def spoil(img, level, seed):
    """level 0 is a clean scan, 3 is a poor phone photo."""
    if level == 0:
        return img
    rng = np.random.default_rng(seed * 10 + level)
    img = img.rotate(rng.uniform(-0.35, 0.35) * level, fillcolor="white", resample=Image.BICUBIC)
    scale = {1: 0.8, 2: 0.6, 3: 0.48}[level]
    img = img.resize((int(img.width * scale), int(img.height * scale)), Image.BILINEAR)
    img = img.filter(ImageFilter.GaussianBlur({1: 0.4, 2: 0.65, 3: 0.85}[level] * rng.uniform(0.8, 1.2)))
    a = np.asarray(img, dtype=float)
    h, w = a.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    angle = rng.uniform(0, 2 * np.pi)
    ramp = ((xx / w - .5) * np.cos(angle) + (yy / h - .5) * np.sin(angle))
    a *= (1 - 0.16 * level * (ramp + 0.5))[..., None]
    if level > 1:                                          # a fold across the paper
        fold = rng.uniform(0.25, 0.8) * h
        a *= (1 - 0.25 * np.exp(-((yy - fold) / 5) ** 2))[..., None]
    a += rng.normal(0, 1.8 * level, a.shape)
    img = Image.fromarray(a.clip(0, 255).astype("uint8"))
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality={1: 70, 2: 45, 3: 30}[level])
    out = Image.open(io.BytesIO(buf.getvalue())).convert("RGB")
    return out.resize((int(w / scale), int(h / scale)), Image.BICUBIC)
