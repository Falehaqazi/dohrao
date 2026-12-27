"""Find words on a photo with the Tesseract program (used by the tests and the command line)."""
import csv
import io
import subprocess

from PIL import Image, ImageChops, ImageFilter, ImageOps


def tesseract(image, langs="eng+hin", psm=6):
    buf = io.BytesIO()
    image.save(buf, "PNG")
    out = subprocess.run(["tesseract", "stdin", "stdout", "-l", langs, "--psm", str(psm), "--dpi", "150", "tsv"],
                         input=buf.getvalue(), capture_output=True, check=True,
                         env={"OMP_THREAD_LIMIT": "1", "PATH": "/usr/bin:/usr/local/bin:/opt/homebrew/bin"}).stdout
    lines = {}
    for r in csv.DictReader(io.StringIO(out.decode("utf-8")), delimiter="\t", quoting=csv.QUOTE_NONE):
        if r["level"] == "5" and r["text"].strip():
            x, y, w, h = (int(r[k]) for k in ("left", "top", "width", "height"))
            lines.setdefault((r["block_num"], r["par_num"], r["line_num"]), []).append(
                {"text": r["text"], "conf": float(r["conf"]), "box": [x, y, x + w, y + h]})
    return sorted(lines.values(), key=lambda l: min(w["box"][1] for w in l))


def even_light(image):
    """The same photo with even lighting and slightly larger letters."""
    grey = ImageOps.grayscale(image)
    paper = grey.resize((grey.width // 10, grey.height // 10)).filter(ImageFilter.MaxFilter(5))
    paper = paper.filter(ImageFilter.GaussianBlur(4)).resize(grey.size)
    flat = ImageChops.subtract(grey, paper, scale=1.0, offset=245)
    return flat.resize((int(grey.width * 1.3), int(grey.height * 1.3)), Image.BICUBIC)


def looks(image):
    """Three readings of one photo, the most reliable first."""
    flat = even_light(image)
    return [tesseract(flat, psm=6), tesseract(flat, psm=4), tesseract(image, psm=6)]
