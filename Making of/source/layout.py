"""One set of editable boxes and pictures for PowerPoint and the browser edition."""

from pathlib import Path
from html import escape
from collections import OrderedDict
from functools import lru_cache
import math, json, os, shutil, sys
from PIL import Image, ImageFont
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.dml.color import RGBColor
from pptx.util import Pt
from pptx.oxml.xmlchemy import OxmlElement

ROOT = Path(__file__).resolve().parents[1]
W, H = 1600, 900
INK = "0B211F"
DEEP = "071716"
GREEN = "0B443A"
LIGHT = "A9C5B8"
GREY = "38584E"
GOLD = "F1B964"
BRASS = "A9441D"
PAPER = "F5F0E4"
WHITE = "FFFBF2"
RULE = "42645C"
MUTE = "C8C9B7"
FACES = ["Barlow Condensed SemiBold", "Old Standard TT"]
FILES = ["BarlowCondensed-SemiBold.ttf", "OldStandard-Regular.ttf"]
UNIT = 7620  # 1600 design units at 120 per inch


def u(n):
    return round(n * UNIT)


def col(s):
    return RGBColor.from_string(s)


def label(s):
    return escape(str(s), quote=True)


@lru_cache(maxsize=512)
def font(i, size):
    return ImageFont.truetype(str(ROOT / "fonts" / FILES[i]), round(size * 2))


def wid(st, i, size):
    return font(i, size).getlength(st) / 2


def im_path(name):
    if "/" in name:
        return ROOT / name
    return ROOT / "images" / (name if "." in name else name + ".jpg")


class Book:
    def __init__(self):
        self.slides = []
        self.files = set()
        self.pres = Presentation()
        self.pres.slide_width = u(W)
        self.pres.slide_height = u(H)
        cp = self.pres.core_properties
        cp.title = "Yield | Under Load"
        cp.subject = "How a flywheel came apart"
        cp.author = "Yield contributors"
        cp.last_modified_by = "Yield contributors"
        cp.keywords = "Animation, miniature photography, Blender, film craft"
        cp.comments = ""
        self.warnings = []

    def page(self, title, bg=INK, notes=""):
        slide = Page(self, title, bg, notes)
        self.slides.append(slide)
        return slide

    def publish(self, out, htmlpath, pdf=False, chrome=None, shots=None):
        out.mkdir(parents=True, exist_ok=True)
        h = htmlpath
        h.parent.mkdir(parents=True, exist_ok=True)
        prefix = os.path.relpath(ROOT, h.parent).replace(os.sep, "/")
        for s in self.slides:
            s.slide.notes_slide.notes_text_frame.text = s.notes
        self.pres.save(str(out / "Making Yield.pptx"))
        css = "".join(
            '@font-face{font-family:f%d;src:url("%s/fonts/%s") format("truetype");font-display:block}'
            % (i, prefix, f)
            for i, f in enumerate(FILES)
        )
        html = (
            """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Making Yield | Under Load</title><style>"""
            + css
            + """
:root{background:#040c0c}*{box-sizing:border-box}html,body,main{margin:0;padding:0}section{position:relative;width:1600px;height:900px;overflow:hidden;isolation:isolate;break-after:page;page-break-after:always;print-color-adjust:exact;-webkit-print-color-adjust:exact}
section:last-child{break-after:auto;page-break-after:auto}section>*{position:absolute;display:block}section img{object-fit:cover}
p{white-space:pre;margin:0;padding:0;font-weight:normal;font-synthesis:none;font-kerning:normal}
@media screen {body{height:100vh;overflow:hidden;display:grid;place-items:center}main{position:absolute;width:1600px;height:900px;transform-origin:center}section{display:none}section.active{display:block}}
@page{size:1600px 900px;margin:0}
</style><body><main>"""
        )
        for i, s in enumerate(self.slides, 1):
            html += (
                f'<section id="p{i}" aria-label="{label(s.title)}" style="background:#{s.bg}"'
                + (' class="active"' if i == 1 else "")
                + ">"
                + "".join(s.dom).replace("%%root%%", label(prefix))
                + "</section>\n"
            )
        html += """</main><script>
const pages=[...document.querySelectorAll('section')];
const main=document.querySelector('main');
function scale(){main.style.transform='scale('+Math.min(innerWidth/1600,innerHeight/900)+')'}
let no=0;
function change(k){no=Math.min(Math.max(k,0),pages.length-1);pages.forEach((s,i)=>s.classList.toggle('active',i===no));document.title=(no+1)+' / '+pages.length+'    '+pages[no].ariaLabel;history.replaceState({},'','#p'+(no+1))}
addEventListener('resize',scale);scale();change((parseInt(location.hash.substring(2))||1)-1);
addEventListener('keydown',e=>{if(['ArrowRight','PageDown',' '].includes(e.key)) change(no+1);if(['ArrowLeft','PageUp'].includes(e.key)) change(no-1);if(e.key==='Home')change(0);if(e.key==='End')change(pages.length-1)});
document.addEventListener('click',e=>change(no+(e.clientX>innerWidth*.33?1:-1)))
</script></body></html>"""
        h.write_text(html, encoding="utf-8")
        if self.warnings:
            print("Layout notes:", *self.warnings, sep="\n")
        print(len(self.slides), "slides from", len(self.files), "images")
        if not pdf and not shots:
            return
        from playwright.sync_api import sync_playwright

        with sync_playwright() as p:
            browser = p.chromium.launch(
                executable_path=chrome or None,
                headless=True,
                args=["--disable-gpu", "--disable-background-networking"],
            )
            page = browser.new_page(viewport={"width": W, "height": H})
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.on("requestfailed", lambda r: errors.append(str(r.url)))
            page.emulate_media(media="print")
            page.goto(h.resolve().as_uri(), wait_until="load")
            checks = page.evaluate(
                """async()=>{await document.fonts.ready;const a=[...document.images];await Promise.all(a.map(x=>x.decode()));return [...document.querySelectorAll('section')].flatMap((s,i)=>[...s.querySelectorAll('p')].filter(p=>p.scrollWidth>p.clientWidth+2||p.scrollHeight>p.clientHeight+7).map(p=>[i+1,p.textContent.slice(0,28),p.scrollWidth-p.clientWidth,p.scrollHeight-p.clientHeight]))}"""
            )
            if errors:
                raise RuntimeError(errors)
            if checks:
                print("Browser text checks", checks)
            if pdf:
                page.pdf(
                    path=str(out / "Making Yield.pdf"),
                    print_background=True,
                    prefer_css_page_size=True,
                    tagged=True,
                )
            if shots:
                shots.mkdir(parents=True, exist_ok=True)
                page.emulate_media(media="screen")
                for i, s in enumerate(self.slides):
                    page.evaluate("(idx)=>change(idx)", i)
                    page.screenshot(
                        path=str(shots / f"{i + 1:02d}.jpg"), type="jpeg", quality=92
                    )
            browser.close()


class Page:
    def __init__(self, b, title, bg, notes):
        self.index = len(b.slides) + 1
        self.book = b
        self.title = title
        self.notes = notes or title
        self.bg = bg
        self.light = bg in (PAPER, WHITE)
        self.fg = INK if self.light else PAPER
        self.acc = BRASS if self.light else GOLD
        self.muted = GREY if self.light else LIGHT
        self.line = MUTE if self.light else RULE
        self.dom = []
        self.slide = b.pres.slides.add_slide(b.pres.slide_layouts[6])
        fill = self.slide.background.fill
        fill.solid()
        fill.fore_color.rgb = col(bg)

    def bb(self, x, y, w, h, tag="shape"):
        if min(w, h) < 0 or min(x, y) < -0.05 or x + w > W + 0.1 or y + h > H + 0.1:
            raise ValueError((self.index, tag, x, y, w, h))
        return f"left:{x}px;top:{y}px;width:{w}px;height:{h}px;"

    def box(self, x, y, w, h, c, name="Rule"):
        style = self.bb(x, y, w, h)
        self.dom.append(f'<i aria-hidden="true" style="{style}background:#{c}"></i>')
        sh = self.slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, u(x), u(y), u(w), u(h))
        sh.name = name
        sh.fill.solid()
        sh.fill.fore_color.rgb = col(c)
        sh.line.fill.background()
        sh.shadow.inherit = False
        return sh

    def im(self, key, x, y, w, h, alt="", fx=0.5, fy=0.5):
        fp = im_path(key)
        style = self.bb(x, y, w, h, key)
        href = fp.relative_to(ROOT).as_posix()
        self.book.files.add(href)
        with Image.open(fp) as im:
            iw, ih = im.size
        desc = alt or key
        self.dom.append(
            f'<img style="{style}object-position:{100 * fx}% {100 * fy}%" src="%%root%%/{label(href)}" alt="{label(desc)}">'
        )
        sh = self.slide.shapes.add_picture(str(fp), u(x), u(y), u(w), u(h))
        sh.name = desc
        sh._element.nvPicPr.cNvPr.set("descr", desc)
        if iw / ih > w / h:
            excess = 1 - w * ih / (h * iw)
            sh.crop_left = excess * fx
            sh.crop_right = excess * (1 - fx)
        else:
            excess = 1 - h * iw / (w * ih)
            sh.crop_top = excess * fy
            sh.crop_bottom = excess * (1 - fy)
        return sh

    def txt(self, x, y, w, st, size=32, c=None, i=0, lead=None, align="left", role=""):
        color = c or self.fg
        lead = lead or round(size * (1.1 if i == 0 else 1.23), 2)
        lines = st.split("\n")
        longest = max(wid(t, i, size) for t in lines)
        if longest > w - 1:
            self.book.warnings.append(
                f"{self.index}  {st[:30]}   {round(longest)} / {w}"
            )
        height = lead * len(lines) + max(4, 0.19 * size)
        style = self.bb(x, y, w, height, st[:25])
        self.dom.append(
            f'<p style="{style}font-family:f{i};font-size:{size}px;line-height:{lead}px;text-align:{align};color:#{color}">{label(st)}</p>'
        )
        # One paragraph per intentional line. Preserve live text in every edition.
        sh = self.slide.shapes.add_textbox(u(x), u(y), u(w), u(height))
        sh.name = role or " ".join(st.split())[:65]
        tf = sh.text_frame
        tf.clear()
        tf.margin_top = tf.margin_bottom = tf.margin_left = tf.margin_right = 0
        tf.vertical_anchor = MSO_ANCHOR.TOP
        tf.auto_size = MSO_AUTO_SIZE.NONE
        tf.word_wrap = False
        for j, line in enumerate(lines):
            p = tf.add_paragraph() if j else tf.paragraphs[0]
            p.alignment = {
                "left": PP_ALIGN.LEFT,
                "right": PP_ALIGN.RIGHT,
                "center": PP_ALIGN.CENTER,
            }[align]
            p.line_spacing = Pt(0.6 * lead)
            p.space_before = p.space_after = 0
            run = p.add_run()
            run.text = line
            run.font.name = FACES[i]
            run.font.size = Pt(0.6 * size)
            run.font.bold = False
            run.font.color.rgb = col(color)
        return sh

    def body(self, x, y, w, text, size=33, c=None, lead=None):
        paragraphs = []
        for source in text.split("\n"):
            line = []
            for word in source.split():
                test = " ".join(line + [word])
                if line and wid(test, 1, size) > w * 0.972:
                    paragraphs.append(" ".join(line))
                    line = [word]
                else:
                    line.append(word)
            paragraphs.append(" ".join(line))
        self.txt(x, y, w, "\n".join(paragraphs), size, c, 1, lead)
        return y + (lead or round(size * 1.23, 2)) * len(paragraphs)

    def cap(self, x, y, w, text, c=None, size=23, align="left"):
        return self.txt(x, y, w, text.upper(), size, c or self.acc, align=align)

    def top(self, section, right="YIELD   /   UNDER LOAD", x=68, end=1532):
        self.cap(x, 41, 580, f"{self.index:02d}      {section}", size=22)
        if end - x > 890:
            self.cap(end - 475, 41, 475, right, c=self.muted, size=22, align="right")
        self.box(x, 85, end - x, 1.5, self.line)
