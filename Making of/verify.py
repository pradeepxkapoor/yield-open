"""Verify a relocated making-of kit and optionally the editable slides and PDF."""

from pathlib import Path
from html.parser import HTMLParser
import hashlib, json, sys, zipfile, csv, re
from urllib.parse import unquote
from xml.etree import ElementTree as ET

root = Path(__file__).resolve().parent


class Links(HTMLParser):
    def __init__(self, page):
        super().__init__()
        self.page = page
        self.slides = 0

    def handle_starttag(self, tag, attrs):
        if tag == "section":
            self.slides += 1
        for attr, path in attrs:
            if attr in ["src", "href"] and path and not path.startswith("#"):
                f = (self.page.parent / unquote(path.split("#")[0])).resolve()
                assert f.is_file() and f.is_relative_to(root), path


for rel in ["prompts/index.html", "index.html"]:
    doc = Links(root / rel)
    doc.feed(doc.page.read_text(encoding="utf-8"))
    if rel == "index.html":
        assert doc.slides == 18
q = json.loads((root / "prompts/requests.json").read_text(encoding="utf-8"))
assert len(q) == 6
for prompt in q:
    for k in prompt["images"]:
        assert (root / "prompts/inputs" / k).is_file(), k
    assert (root / "images" / prompt["result"]).is_file()
with (root / "data/sounds.csv").open(encoding="utf-8-sig") as f:
    assert len(list(csv.DictReader(f))) == 404
assert (
    len(json.loads((root / "data/motion.json").read_text(encoding="utf-8"))["frames"])
    == 312
)
if (root / "SHA256SUMS").exists():
    for line in (root / "SHA256SUMS").read_text(encoding="utf-8").splitlines():
        h, name = line.split("  ", 1)
        assert hashlib.sha256((root / name).read_bytes()).hexdigest() == h, name
for arg in sys.argv[1:]:
    file = Path(arg)
    if file.suffix.lower() == ".pptx":
        with zipfile.ZipFile(file) as z:
            assert z.testzip() is None
            slides = [
                x for x in z.namelist() if re.match(r"ppt/slides/slide\d+\.xml$", x)
            ]
            assert len(slides) == 18
            notes = "\n".join(
                " ".join(ET.fromstring(z.read(x)).itertext())
                for x in z.namelist()
                if re.match(r"ppt/notesSlides/notesSlide\d+\.xml$", x)
            )
            normal = lambda s: " ".join(s.split())
            for item in q:
                assert normal(item["prompt"]) in normal(notes), item["name"]
            count = 0
            for x in slides:
                a = ET.fromstring(z.read(x))
                words = a.findall(
                    ".//{http://schemas.openxmlformats.org/drawingml/2006/main}t"
                )
                assert len(words) > 3, x
                count += len(words)
            print("Checked editable text runs", count, "and the six prompt records.")
    elif file.suffix.lower() == ".pdf":
        d = file.read_bytes()
        assert d.startswith(b"%PDF") and len(re.findall(rb"/Type\s*/Page\b", d)) == 18
        print("Checked PDF header and 18 page entries.")
print("Verified 18 pages, local media, all prompts and all 404 sound events.")
