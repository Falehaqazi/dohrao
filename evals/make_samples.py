"""Draw the sample papers that the page offers. All names are made up."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from evals.make_photos import FONTS, spoil

OUT = Path(__file__).resolve().parent.parent / "web" / "samples"
PAPERS = {
    "cold": (0, ["1. Tab. Paracetamol 650 mg", "    1 tab SOS (max 3 in a day)",
                 "2. Tab. Cetirizine 10 mg", "    1 tab 0-0-1 after food x 5 days  Qty 5",
                 "3. Tab. Pantoprazole 40 mg", "    1 tab 1-0-0 before food x 5 days  Qty 5"]),
    "weekly": (0, ["1. Tab. Methotrexate 7.5 mg", "    1 tab OD x 28 days",
                   "2. Tab. Folic Acid 5 mg", "    1 tab once a week x 28 days",
                   "3. Tab. Amlodipine 5 mg", "    1/2 tab OD x 30 days  Qty 15"]),
    "syrup": (1, ["1. Syp. Paracetamol 250 mg/5 ml", "    2.5 ml TDS after food x 3 days",
                  "2. Syp. Amoxicillin 125 mg/5 ml", "    5 ml every 8 hours x 5 days"]),
}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    f = lambda n, s: ImageFont.truetype(FONTS + n, s)
    for name, (level, lines) in PAPERS.items():
        img = Image.new("RGB", (1300, 1150), "white")
        d = ImageDraw.Draw(img)
        d.text((80, 60), "SAMPLE CLINIC", font=f("NotoSans-Bold.ttf", 44), fill="#123")
        d.text((80, 125), "Dr. A. Sample     Patient: Demo Person", font=f("NotoSans-Regular.ttf", 28), fill="#123")
        d.line((80, 185, 1220, 185), fill="#123", width=3)
        d.text((80, 205), "Rx", font=f("NotoSans-Bold.ttf", 44), fill="#123")
        y = 300
        for line in lines:
            d.text((80 + (60 if line.startswith(" ") else 0), y), line.strip(), font=f("NotoSans-Regular.ttf", 34), fill="black")
            y += 95 if line.startswith(" ") else 58
        d.text((80, 1070), "SAMPLE ONLY. NOT A REAL PRESCRIPTION.", font=f("NotoSans-Regular.ttf", 26), fill="#123")
        spoil(img, level, 3).save(OUT / f"{name}.jpg", quality=88)
    strip = Image.new("RGB", (1100, 420), "#d5dade")
    d = ImageDraw.Draw(strip)
    d.text((60, 50), "Cetirizine Tablets IP 10 mg", font=f("NotoSans-Bold.ttf", 52), fill="#0b3a6b")
    d.text((60, 150), "Each tablet contains Cetirizine 10 mg", font=f("NotoSans-Regular.ttf", 30), fill="#222")
    d.text((60, 230), "B.No. SAMPLE1   MFG 09/2026   EXP 08/2028", font=f("NotoSans-Regular.ttf", 34), fill="#222")
    d.text((60, 330), "SAMPLE ONLY. NOT A REAL STRIP.", font=f("NotoSans-Regular.ttf", 28), fill="#222")
    strip.save(OUT / "strip.jpg", quality=90)


if __name__ == "__main__":
    main()
