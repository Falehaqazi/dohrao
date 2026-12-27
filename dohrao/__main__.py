"""python -m dohrao web/samples/cold.jpg 3 hi     (photo, how many medicines, language)"""
import json
import sys

from PIL import Image

from . import app
from .photo import looks

photo, count, lang = sys.argv[1], int(sys.argv[2]), (sys.argv[3:] or ["hi"])[0]
result = json.loads(app.read(json.dumps(looks(Image.open(photo).convert("RGB"))), count, lang))
for item in result["items"]:
    print(item["title"], "|", item["sentence"] or "HELD BACK: " + " ".join(item["held"]))
if result["notes"]:
    print("Warning: some medicines on the paper may be missing.")
