"""Read the hand-written test files."""
from pathlib import Path

SOURCE = Path(__file__).resolve().parent.parent / "data" / "source"
LABEL = {"+": "right", "-": "slip", "?": "unclear"}


def sayback(split):
    rows, written = [], None
    for line in (SOURCE / f"sayback_{split}.txt").read_text(encoding="utf-8").splitlines():
        if line.startswith("@"):
            written = line[1:].strip()
        elif line and not line.startswith("#"):
            lang, mark, rest = line.split(" ", 2)
            hazard = ""
            if rest.startswith("["):
                hazard, rest = rest[1:].split("] ", 1)
            rows.append({"id": f"{split}-{len(rows) + 1:03d}", "written": written, "lang": lang,
                         "label": LABEL[mark], "hazard": hazard, "said": rest})
    return rows


def questions(split):
    rows = []
    for line in (SOURCE / f"questions_{split}.txt").read_text(encoding="utf-8").splitlines():
        if "|" in line and not line.startswith("#"):
            label, lang, text = (x.strip() for x in line.split("|"))
            rows.append({"id": f"q-{split}-{len(rows) + 1:03d}", "label": label, "lang": lang, "question": text})
    return rows
