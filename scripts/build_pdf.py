"""Build the ebook PDF from ebooks/<slug>/content.json using ReportLab.

Usage: python scripts/build_pdf.py --slug pip-and-the-map
"""
import argparse
import re
import sys
from pathlib import Path
from xml.sax.saxutils import escape

import json

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    Image,
    CondPageBreak,
    KeepTogether,
    NextPageTemplate,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)
from reportlab.pdfbase.pdfmetrics import stringWidth

import pip_art
from reportlab.platypus import Flowable
from common import EBOOKS_DIR, ROOT, load_json, pdf_filename, validate_content, write_json

BRAND = "Curiosity Trail Kids"
TAGLINE = "Little Minds. Big Discoveries."

# Brand colours (see brand.html). Use: navy = text and covers, sky = activities,
# fox = stories, sunshine = highlights, leaf = nature and success, plum = puzzles,
# cream = page background.
NAVY = colors.HexColor("#14285a")
SKY = colors.HexColor("#1e6fd9")
FOX = colors.HexColor("#e8452c")
YELLOW = colors.HexColor("#ffd91a")
LEAF = colors.HexColor("#1f7a4d")
PLUM = colors.HexColor("#7b5ea7")
CREAM = colors.HexColor("#fff8e8")
INK = NAVY
# Contrast rules: white on fox red only for big text (3.95:1). Never yellow text on cream.

SECTION_COLOURS = {
    "Stories": FOX,
    "Science Explained": LEAF,
    "Activities": SKY,
    "Puzzles": PLUM,
    "Parent Answer Guide": NAVY,
}

PAGE_W, PAGE_H = A4
MARGIN = 20 * mm
LOGO_PATH = ROOT / "assets" / "logo" / "logo.png"  # optional: overrides the drawn mark
BRAND_CFG = json.loads((ROOT / "brand.json").read_text(encoding="utf-8"))
WEBSITE = BRAND_CFG.get("website", "")
MASCOT = BRAND_CFG.get("mascot", "Pip the Fox")
MASCOT_NAME = BRAND_CFG.get("mascot_name", "Pip")
YOUTUBE = BRAND_CFG.get("youtube", "")
FOOTER_TEXT = "  |  ".join(x for x in [BRAND, WEBSITE, ("YouTube: " + YOUTUBE) if YOUTUBE else ""] if x)

# Optional brand fonts: drop the .ttf files in assets/fonts/ and they are used automatically.
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

FONTS = ROOT / "assets" / "fonts"
HEAD_FONT, BODY_FONT, BODY_BOLD = "Helvetica-Bold", "Helvetica", "Helvetica-Bold"
try:
    if (FONTS / "LilitaOne-Regular.ttf").exists():
        pdfmetrics.registerFont(TTFont("LilitaOne", str(FONTS / "LilitaOne-Regular.ttf")))
        HEAD_FONT = "LilitaOne"
    if (FONTS / "Nunito-SemiBold.ttf").exists() and (FONTS / "Nunito-ExtraBold.ttf").exists():
        pdfmetrics.registerFont(TTFont("Nunito", str(FONTS / "Nunito-SemiBold.ttf")))
        pdfmetrics.registerFont(TTFont("Nunito-Bold", str(FONTS / "Nunito-ExtraBold.ttf")))
        BODY_FONT, BODY_BOLD = "Nunito", "Nunito-Bold"
except Exception as exc:  # fall back to Helvetica if a font file is bad
    print(f"Font problem, using Helvetica: {exc}", file=sys.stderr)
    HEAD_FONT, BODY_FONT, BODY_BOLD = "Helvetica-Bold", "Helvetica", "Helvetica-Bold"

body = ParagraphStyle("body", fontName=BODY_FONT, fontSize=13, leading=20, textColor=INK, spaceAfter=8)
small = ParagraphStyle("small", parent=body, fontSize=11, leading=16)
h1 = ParagraphStyle("h1", fontName=HEAD_FONT, fontSize=24, leading=28, textColor=INK, spaceAfter=10)
h2 = ParagraphStyle("h2", fontName=HEAD_FONT, fontSize=17, leading=21, textColor=INK, spaceBefore=6, spaceAfter=6)
label = ParagraphStyle("label", fontName=HEAD_FONT, fontSize=12, leading=16, textColor=INK, spaceBefore=6, spaceAfter=3)
divider_title = ParagraphStyle("divider", fontName=HEAD_FONT, fontSize=34, leading=40, alignment=TA_CENTER, textColor=colors.white)
# Certificate title is leaf green (success), 30pt: large text on cream (5.0:1).
cert_title = ParagraphStyle("cert", fontName=HEAD_FONT, fontSize=30, leading=36, alignment=TA_CENTER, textColor=LEAF, spaceAfter=18)
cert_text = ParagraphStyle("certtext", parent=body, fontSize=15, leading=24, alignment=TA_CENTER)
safety = ParagraphStyle("safety", parent=small, textColor=colors.HexColor("#9a3412"), backColor=colors.HexColor("#fff1e6"), borderPadding=6, spaceBefore=6, spaceAfter=10)


read = ParagraphStyle("read", fontName=BODY_BOLD, fontSize=24, leading=40, textColor=INK, spaceAfter=18)
# Reading print by age band: 3 = very big, 4-6 = big (as before), 7-9 and 10-13 = book-sized text.
read_big = ParagraphStyle("read_big", parent=read, fontSize=27, leading=40, spaceAfter=14)
read_mid = ParagraphStyle("read_mid", fontName=BODY_FONT, fontSize=14, leading=22, textColor=INK, spaceAfter=9)
read_old = ParagraphStyle("read_old", parent=read_mid, fontSize=12.5, leading=19.5, spaceAfter=8)


def age_band(age_range) -> str:
    m = re.match(r"\d+", str(age_range))
    n = int(m.group()) if m else 5
    return "3" if n <= 3 else "4-6" if n <= 6 else "7-9" if n <= 9 else "10-13"


READ_STYLES = {"3": read_big, "4-6": read, "7-9": read_mid, "10-13": read_old}
# Tag text is 14pt bold white so it counts as large text, which is needed on fox red (3.95:1).
TAG_SIZE = 14
tagtext = ParagraphStyle("tagtext", fontName=HEAD_FONT, fontSize=TAG_SIZE, leading=TAG_SIZE + 2, textColor=colors.white)
word = ParagraphStyle("word", fontName=HEAD_FONT, fontSize=22, leading=26, alignment=TA_CENTER, textColor=INK)
sight = ParagraphStyle("sight", parent=word, fontSize=16, leading=20)


speech = ParagraphStyle("speech", fontName=BODY_BOLD, fontSize=14, leading=19, textColor=INK)


class PipSays(Flowable):
    """Pip's head with a speech bubble."""

    def __init__(self, text):
        super().__init__()
        self.text = text
        self.height = 34 * mm

    def wrap(self, aw, ah):
        self.width = aw
        return aw, self.height

    def draw(self):
        c = self.canv
        pip_art.draw_shapes(c, pip_art.HEAD, pip_art.HEAD_VB, 0, 0, 30 * mm)
        bx, by, bh = 36 * mm, 5 * mm, 24 * mm
        bw = self.width - bx
        c.setFillColor(colors.white)
        c.setStrokeColor(INK)
        c.setLineWidth(1.5)
        tri = c.beginPath()
        tri.moveTo(bx - 4 * mm, by + 14 * mm)
        tri.lineTo(bx + 1 * mm, by + 20 * mm)
        tri.lineTo(bx + 1 * mm, by + 8 * mm)
        tri.close()
        c.drawPath(tri, stroke=1, fill=1)
        c.roundRect(bx, by, bw, bh, 5 * mm, stroke=1, fill=1)
        c.setStrokeColor(colors.white)
        c.setLineWidth(3)
        c.line(bx, by + 9 * mm, bx, by + 19 * mm)
        p = Paragraph(escape(self.text), speech)
        w, h = p.wrap(bw - 10 * mm, bh)
        p.drawOn(c, bx + 5 * mm, by + (bh - h) / 2)


class PipFigure(Flowable):
    """Full-body Pip, centred."""

    def __init__(self, width=42 * mm):
        super().__init__()
        self.w = width
        self.height = width * pip_art.FULL_VB[3] / pip_art.FULL_VB[2]

    def wrap(self, aw, ah):
        self.width = aw
        return aw, self.height

    def draw(self):
        pip_art.draw_shapes(self.canv, pip_art.FULL, pip_art.FULL_VB, (self.width - self.w) / 2, 0, self.w)


def tag(name, colour):
    w = stringWidth(name.upper(), HEAD_FONT, TAG_SIZE) + 30
    t = Table([[Paragraph(escape(name.upper()), tagtext)]], colWidths=[w], hAlign="LEFT")
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colour), ("ROUNDEDCORNERS", [6, 6, 6, 6]), ("LEFTPADDING", (0, 0), (-1, -1), 11), ("RIGHTPADDING", (0, 0), (-1, -1), 11), ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 5)]))
    return [t, Spacer(1, 4 * mm)]


def word_grid(words, style, cols=4):
    rows = [words[i : i + cols] for i in range(0, len(words), cols)]
    rows = [[Paragraph(escape(w), style) for w in r] + [""] * (cols - len(r)) for r in rows]
    t = Table(rows, colWidths=[(PAGE_W - 2 * MARGIN) / cols] * cols, rowHeights=None)
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), CREAM), ("BOX", (0, 0), (-1, -1), 1.5, INK), ("INNERGRID", (0, 0), (-1, -1), 0.6, colors.HexColor("#c9c2ad")), ("TOPPADDING", (0, 0), (-1, -1), 9), ("BOTTOMPADDING", (0, 0), (-1, -1), 11)]))
    return t


word_small = ParagraphStyle("word_small", parent=word, fontSize=17, leading=21)


def word_args(words):
    """Long words (older readers) get a smaller style and 3 columns so they never break."""
    if max(len(w) for w in words) > 8:
        return word_small, 3
    return word, 4


def para(text: str, style=body) -> Paragraph:
    return Paragraph(escape(str(text)).replace("\n", "<br/>"), style)


def paragraphs(text: str, style=body) -> list:
    chunks = [c.strip() for c in str(text).split("\n\n") if c.strip()]
    out = []
    for c in chunks:
        if c.startswith("## "):
            out.append(Paragraph(escape(c[3:]), h2))
        else:
            out.append(para(c, style))
    return out


class Ebook(BaseDocTemplate):
    def __init__(self, filename, meta, **kw):
        super().__init__(
            filename,
            pagesize=A4,
            leftMargin=MARGIN,
            rightMargin=MARGIN,
            topMargin=MARGIN + 6 * mm,
            bottomMargin=MARGIN,
            title=meta["title"],
            author=BRAND,
            subject=meta["topic"],
            **kw,
        )
        self.meta = meta
        self.last_page = 0
        frame = Frame(MARGIN, MARGIN, PAGE_W - 2 * MARGIN, PAGE_H - 2 * MARGIN - 6 * mm, id="body")
        full = Frame(MARGIN, MARGIN, PAGE_W - 2 * MARGIN, PAGE_H - 2 * MARGIN, id="full")
        self.addPageTemplates(
            [
                PageTemplate(id="cover", frames=[full], onPage=self.draw_cover),
                PageTemplate(id="body", frames=[frame], onPage=self.draw_body_page),
                PageTemplate(id="certificate", frames=[full], onPage=self.draw_certificate),
            ]
        )

    def draw_mark(self, c, x, y, size):
        """Vector version of assets/logo/mark.svg. (x, y) is the bottom-left corner."""
        k = size / 64.0

        def P(px, py):
            return x + px * k, y + (64 - py) * k

        c.saveState()
        c.setLineWidth(3 * k)
        c.setStrokeColor(INK)
        c.setFillColor(YELLOW)
        cx, cy = P(32, 32)
        c.circle(cx, cy, 30 * k, stroke=1, fill=1)
        path = c.beginPath()
        path.moveTo(*P(14, 44))
        path.curveTo(*P(22, 30), *P(30, 46), *P(36, 34))
        path.curveTo(*P(42, 22), *P(46, 22), *P(48, 18))
        c.setLineWidth(3.5 * k)
        c.setLineCap(1)
        c.setDash(0.1, 6 * k)
        c.drawPath(path, stroke=1, fill=0)
        c.setDash()
        c.setFillColor(INK)
        sx, sy = P(14, 44)
        c.circle(sx, sy, 3.5 * k, stroke=0, fill=1)
        pts = [(48, 9), (50.4, 14.6), (56.4, 15), (51.8, 18.9), (53.3, 24.8), (48, 21.6), (42.7, 24.8), (44.2, 18.9), (39.6, 15), (45.6, 14.6)]
        star = c.beginPath()
        star.moveTo(*P(*pts[0]))
        for q in pts[1:]:
            star.lineTo(*P(*q))
        star.close()
        c.setFillColor(FOX)
        c.setLineWidth(1.6 * k)
        c.setStrokeColor(INK)
        c.drawPath(star, stroke=1, fill=1)
        c.restoreState()

    def draw_logo(self, c, x, y, height=14 * mm):
        if LOGO_PATH.exists():
            c.drawImage(str(LOGO_PATH), x, y, height=height, preserveAspectRatio=True, mask="auto")
        else:
            self.draw_mark(c, x, y, 9 * mm)
            c.setFillColor(INK)
            c.setFont(HEAD_FONT, 11)
            c.drawString(x + 11.5 * mm, y + 3 * mm, BRAND.upper())

    def draw_cover(self, c, doc):
        self.last_page = max(self.last_page, doc.page)
        c.saveState()
        # Covers are trail navy. The title band is sky blue with a dashed sunshine edge.
        c.setFillColor(NAVY)
        c.rect(0, 0, PAGE_W, PAGE_H, stroke=0, fill=1)
        c.setFillColor(SKY)
        c.roundRect(MARGIN - 4 * mm, PAGE_H - 62 * mm, PAGE_W - 2 * MARGIN + 8 * mm, 40 * mm, 6 * mm, stroke=0, fill=1)
        c.setStrokeColor(YELLOW)
        c.setDash(4, 3)
        c.setLineWidth(1.5)
        c.roundRect(MARGIN, PAGE_H - 58 * mm, PAGE_W - 2 * MARGIN, 32 * mm, 4 * mm, stroke=1, fill=0)
        c.setDash()
        c.setFillColor(YELLOW)
        c.setFont(HEAD_FONT, 22)
        c.drawCentredString(PAGE_W / 2, PAGE_H - 40 * mm, BRAND.upper())
        c.setFillColor(colors.white)
        c.setFont(BODY_BOLD, 13)
        c.drawCentredString(PAGE_W / 2, PAGE_H - 50 * mm, TAGLINE)
        c.setFillColor(YELLOW)
        c.circle(PAGE_W / 2, 76 * mm, 52 * mm, stroke=0, fill=1)
        pip_art.draw_shapes(c, pip_art.FULL, pip_art.FULL_VB, PAGE_W / 2 - 45 * mm, 26 * mm, 90 * mm)
        c.setFillColor(colors.white)
        c.setFont(BODY_BOLD, 14)
        c.drawCentredString(PAGE_W / 2, 14 * mm, FOOTER_TEXT)
        c.restoreState()

    def draw_body_page(self, c, doc):
        self.last_page = max(self.last_page, doc.page)
        c.saveState()
        self.draw_logo(c, MARGIN, PAGE_H - MARGIN - 4 * mm)
        c.setFillColor(colors.HexColor("#4a5b78"))
        c.setFont(BODY_FONT, 9)
        c.drawRightString(PAGE_W - MARGIN - 16 * mm, PAGE_H - MARGIN, self.meta["title"])
        pip_art.draw_shapes(c, pip_art.HEAD, pip_art.HEAD_VB, PAGE_W - MARGIN - 13 * mm, PAGE_H - 19 * mm, 13 * mm)
        c.setStrokeColor(colors.HexColor("#d9d9d9"))
        c.line(MARGIN, MARGIN - 4 * mm, PAGE_W - MARGIN, MARGIN - 4 * mm)
        c.setFillColor(INK)
        c.setFont(BODY_BOLD, 9.5)
        c.drawString(MARGIN, MARGIN - 9 * mm, FOOTER_TEXT)
        c.drawRightString(PAGE_W - MARGIN, MARGIN - 9 * mm, f"Page {doc.page}")
        c.restoreState()

    def draw_certificate(self, c, doc):
        self.last_page = max(self.last_page, doc.page)
        c.saveState()
        c.setFillColor(CREAM)
        c.rect(0, 0, PAGE_W, PAGE_H, stroke=0, fill=1)
        c.setStrokeColor(LEAF)
        c.setLineWidth(6)
        c.rect(12 * mm, 12 * mm, PAGE_W - 24 * mm, PAGE_H - 24 * mm)
        c.setStrokeColor(SKY)
        c.setLineWidth(2)
        c.rect(18 * mm, 18 * mm, PAGE_W - 36 * mm, PAGE_H - 36 * mm)
        self.draw_logo(c, PAGE_W / 2 - 25 * mm, 34 * mm)
        pip_art.draw_shapes(c, pip_art.FULL, pip_art.FULL_VB, PAGE_W / 2 - 17 * mm, PAGE_H - 24 * mm - 41 * mm, 34 * mm)
        c.setFillColor(colors.HexColor("#6b7780"))
        c.setFont("Helvetica", 9)
        c.drawRightString(PAGE_W - MARGIN, 22 * mm, f"Page {doc.page}")
        c.setFillColor(INK)
        c.setFont(BODY_BOLD, 10)
        c.drawCentredString(PAGE_W / 2, 24 * mm, FOOTER_TEXT)
        c.restoreState()


def build_story(doc, data):
    story = []
    ph = data["phonics"]
    pip = data.get("pip") or {}

    # Cover
    story += [Spacer(1, 75 * mm), Paragraph(escape(data["title"]), ParagraphStyle("ct", parent=h1, fontSize=40, leading=46, alignment=TA_CENTER, textColor=colors.white))]
    story += [Spacer(1, 6 * mm), Paragraph(escape(f"{'Ages' if re.search(r'[-\u2013]', str(data['age_range'])) else 'Age'} {data['age_range']}  |  {data['category']}"), ParagraphStyle("cs", parent=body, alignment=TA_CENTER, fontSize=15, textColor=YELLOW))]
    story += [Spacer(1, 4 * mm), Paragraph(escape(f"Join {MASCOT}!"), ParagraphStyle("cj", parent=body, alignment=TA_CENTER, fontName=HEAD_FONT, fontSize=18, textColor=colors.white))]
    story += [NextPageTemplate("body"), PageBreak()]

    # Welcome
    story += tag("Welcome", NAVY) + [Paragraph("Hello, explorer!", h1), para(data["summary"])]
    story += [Paragraph("What we will learn", h2)]
    story += [para(f"\u2022  {o}") for o in data["learning_objectives"]]
    story += [Spacer(1, 4 * mm), para(data.get("grown_up_tip") or "Tip for grown-ups: read each story together first, then let your child read it alone. Answers to the puzzles are at the back.", small)]
    story += [Spacer(1, 8 * mm), PipSays(pip.get("welcome") or f"Hi! I'm {MASCOT}. Let's learn together!")]

    # Sound practice
    story += [PageBreak()] + tag(ph.get("section_title") or "Sound practice", SKY)
    story += [Paragraph(escape(ph["focus"]), h1), Paragraph(ph.get("words_title") or "Words to read", h2), word_grid(ph["target_words"], *(word_args(ph["target_words"])))]
    if ph.get("sight_words"):
        story += [Spacer(1, 6 * mm), Paragraph("Tricky words (we just remember these)", h2), word_grid(ph["sight_words"], sight, cols=5)]
    story += [Spacer(1, 8 * mm), PipSays(pip.get("sound") or "Say each word out loud with me!")]

    # Stories: one per page, big print
    band = age_band(data["age_range"])
    read_style = READ_STYLES[band]
    for s_ in data["stories"]:
        story += [PageBreak()] + tag("Story", FOX) + [Paragraph(escape(s_["title"]), h1), Spacer(1, 4 * mm)] + paragraphs(s_["text"], read_style)
        if band == "4-6":
            story += [Spacer(1, 6 * mm), PipFigure()]

    # Did you know (optional)
    facts = data.get("science_explanations") or []
    if facts:
        story += [PageBreak()] + tag("Did you know?", LEAF)
        for i, f in enumerate(facts):
            if i:
                story.append(CondPageBreak(80 * mm))
            story += [Paragraph(escape(f["title"]), h2)] + paragraphs(f["text"])

    # Activities
    story.append(PageBreak())
    story += tag("Try it", SKY)
    for i, a in enumerate(data["activities"]):
        if i:
            story.append(CondPageBreak(120 * mm))
        block = [Paragraph(escape(a["title"]), h1)]
        if a.get("safety_note"):
            block.append(Paragraph("<b>Safety:</b> " + escape(a["safety_note"]), safety))
        if a.get("materials"):
            block.append(Paragraph("You will need", label))
            block += [para(f"\u2022  {m}") for m in a["materials"]]
        block.append(Paragraph("What to do", label))
        block += [para(f"{n}.  {step}") for n, step in enumerate(a["steps"], 1)]
        story += block
        story.append(Spacer(1, 6 * mm))

    # Puzzles
    story += [PageBreak()] + tag("Puzzles", PLUM) + [PipSays(pip.get("puzzle") or "Can you help me solve these?"), Spacer(1, 4 * mm)]
    for i, p in enumerate(data["puzzles"]):
        if i:
            story.append(CondPageBreak(90 * mm))
        block = [Paragraph(escape(p["title"]), h1)]
        if p.get("instructions"):
            block.append(para(p["instructions"]))
        block.append(Spacer(1, 3 * mm))
        story += block
        for n, q in enumerate(p["questions"], 1):
            story.append(KeepTogether([para(f"{n}.  {q}"), Spacer(1, 4 * mm)]))
        story.append(Spacer(1, 6 * mm))

    # Parent answer guide
    story += [PageBreak()] + tag("For grown-ups", NAVY) + [Paragraph("Parent guide", h1)]
    if ph.get("tip"):
        story += [Paragraph("How to help with reading", h2), para(ph["tip"], small)]
    story.append(Paragraph("Puzzle answers", h2))
    for p in data["puzzles"]:
        block = [Paragraph(escape(p["title"]), label)]
        block += [para(f"{n}.  {a}", small) for n, a in enumerate(p["answers"], 1)]
        story.append(KeepTogether(block))
    story += [Paragraph("Checking understanding", h2), para(data.get("check_understanding") or "Ask your child to tell you one thing they liked in each story. There are no wrong answers.", small)]

    # Certificate
    cert = data["certificate"]
    story += [NextPageTemplate("certificate"), PageBreak(), Spacer(1, 68 * mm)]
    story += [Paragraph(escape(cert["heading"]), cert_title), Paragraph(escape(cert["text"]), cert_text)]
    story += [Spacer(1, 20 * mm), Paragraph("Name: ______________________________", cert_text), Spacer(1, 8 * mm), Paragraph("Date: ______________________________", cert_text)]
    return story


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--slug", required=True)
    args = parser.parse_args()

    folder = EBOOKS_DIR / args.slug
    content_path = folder / "content.json"
    if not content_path.exists():
        raise SystemExit(f"Not found: {content_path}")
    data = load_json(content_path)
    problems = validate_content(data)
    if problems:
        raise SystemExit("content.json is invalid:\n- " + "\n- ".join(problems))

    for old in folder.glob("*.pdf"):
        old.unlink()
    out = folder / pdf_filename(data["title"])

    doc = Ebook(str(out), data)
    doc.build(build_story(doc, data))

    if not out.exists() or out.stat().st_size < 2000:
        raise SystemExit("PDF was not created properly")

    from common import MAX_PAGES, MIN_PAGES

    if not MIN_PAGES <= doc.last_page <= MAX_PAGES:
        print(f"::warning::{doc.last_page} pages is outside the {MIN_PAGES}-{MAX_PAGES} page target. Edit content.json and rebuild.")
    data["page_count"] = doc.last_page
    write_json(content_path, data)
    print(f"Built {out.relative_to(ROOT)} ({doc.last_page} pages, {out.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    sys.exit(main())
