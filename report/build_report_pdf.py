"""Build the OS Workbench project report PDF with ReportLab.

Two-pass build: the first pass records the physical page of every heading; the
TOC flowables are then rebuilt with real page numbers (main matter restarts at
Page 1 after the Roman-numbered front matter). Figures, tables and code blocks
come from the shared content blocks in report_content.py.
"""
from pathlib import Path
import re
import sys

from reportlab.lib import colors
from reportlab.lib.colors import HexColor
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer, Table, TableStyle,
    Image, PageBreak, NextPageTemplate, KeepTogether, Flowable, HRFlowable,
)

import meta
from report_content import build_content, PROJECT, HERE

FONTS = PROJECT / "public" / "fonts"
OUT = HERE / "OS_Workbench_Project_Report.pdf"

# ----------------------------------------------------------------------------
# Palette and fonts
# ----------------------------------------------------------------------------
INK = HexColor("#17232C")
INK_SOFT = HexColor("#34434D")
MUTED = HexColor("#5E6B71")
TEAL = HexColor("#0E5D57")
RULE = HexColor("#CFC9BC")
GRID = HexColor("#D9D4C8")
ROW_ALT = HexColor("#F6F4EF")
CODE_BG = HexColor("#F6F4EE")
CODE_BORDER = HexColor("#DAD4C7")
PAGE_W, PAGE_H = A4
LEFT, RIGHT, TOP, BOTTOM = 66, 64, 64, 56
FRAME_W = PAGE_W - LEFT - RIGHT
FRONT_FRAME_TOP = PAGE_H - 58

for name, fn in [
    ("Plex", "IBMPlexSans-400.ttf"),
    ("PlexMedium", "IBMPlexSans-500.ttf"),
    ("PlexSemiBold", "IBMPlexSans-600.ttf"),
    ("PlexBold", "IBMPlexSans-700.ttf"),
    ("PlexMono", "IBMPlexMono-400.ttf"),
    ("PlexMonoMedium", "IBMPlexMono-500.ttf"),
    ("SerifMedium", "Newsreader-500.ttf"),
    ("SerifSemiBold", "Newsreader-600.ttf"),
]:
    pdfmetrics.registerFont(TTFont(name, str(FONTS / fn)))
pdfmetrics.registerFontFamily("Plex", normal="Plex", bold="PlexSemiBold",
                              italic="SerifMedium", boldItalic="SerifSemiBold")
pdfmetrics.registerFontFamily("PlexSemiBold", normal="PlexSemiBold", bold="PlexSemiBold",
                              italic="SerifSemiBold", boldItalic="SerifSemiBold")
pdfmetrics.registerFontFamily("SerifSemiBold", normal="SerifSemiBold", bold="SerifSemiBold",
                              italic="SerifSemiBold", boldItalic="SerifSemiBold")


def style(name, **kw):
    base = dict(fontName="Plex", fontSize=9.75, leading=14.5, textColor=INK,
                alignment=TA_JUSTIFY, spaceBefore=0, spaceAfter=5.8)
    base.update(kw)
    return ParagraphStyle(name, **base)


S = {
    "body": style("Body"),
    "bullet": style("Bullet", leftIndent=15, bulletIndent=2, spaceAfter=3.8),
    "h2": style("H2", fontName="PlexSemiBold", fontSize=12.2, leading=16.5,
                alignment=TA_LEFT, textColor=INK, spaceBefore=15, spaceAfter=4.6,
                keepWithNext=1),
    "h1_label": style("H1Label", fontName="PlexSemiBold", fontSize=8.7, leading=11,
                      alignment=TA_LEFT, textColor=TEAL, spaceAfter=5, keepWithNext=1),
    "h1_title": style("H1Title", fontName="SerifSemiBold", fontSize=23, leading=27.5,
                      alignment=TA_LEFT, textColor=INK, spaceAfter=8, keepWithNext=1),
    "h1_lede": style("H1Lede", fontName="Plex", fontSize=10.4, leading=15.8,
                     alignment=TA_LEFT, textColor=INK_SOFT, spaceAfter=11),
    "ref": style("Ref", fontSize=9.2, leading=13.8, leftIndent=20, firstLineIndent=-20,
                 alignment=TA_LEFT, spaceAfter=5.4),
    "tabcap": style("TabCap", fontName="PlexMedium", fontSize=8.6, leading=11.6,
                    alignment=TA_LEFT, textColor=INK_SOFT, spaceBefore=9, spaceAfter=4.2,
                    keepWithNext=1),
    "codecap": style("CodeCap", fontName="PlexMedium", fontSize=8.5, leading=11.3,
                     alignment=TA_LEFT, textColor=INK_SOFT, spaceBefore=9, spaceAfter=3.6),
    "figcap": style("FigCap", fontSize=8.4, leading=11.6, alignment=TA_CENTER,
                    textColor=INK_SOFT, spaceBefore=6, spaceAfter=12),
    "cell": style("Cell", fontSize=7.95, leading=10.8, alignment=TA_LEFT, spaceAfter=0),
    "cell_big": style("CellBig", fontSize=8.7, leading=11.9, alignment=TA_LEFT, spaceAfter=0),
    "th": style("TH", fontName="PlexSemiBold", fontSize=7.95, leading=10.5,
                alignment=TA_LEFT, textColor=colors.white, spaceAfter=0),
    "th_big": style("THBig", fontName="PlexSemiBold", fontSize=8.7, leading=11.4,
                    alignment=TA_LEFT, textColor=colors.white, spaceAfter=0),
    "toc_h": style("TocH", fontName="SerifSemiBold", fontSize=18, leading=22,
                   alignment=TA_CENTER, textColor=INK, spaceAfter=0),
    "front_h": style("FrontH", fontName="SerifSemiBold", fontSize=19, leading=23,
                     alignment=TA_CENTER, textColor=INK, spaceAfter=0),
    "front_p": style("FrontP", fontSize=10.1, leading=16.4, alignment=TA_JUSTIFY, spaceAfter=7),
    "cover_college": style("CoverCollege", fontName="SerifSemiBold", fontSize=17, leading=21,
                           alignment=TA_CENTER, textColor=INK, spaceAfter=2),
    "cover_small": style("CoverSmall", fontSize=8.3, leading=11.2, alignment=TA_CENTER,
                         textColor=MUTED, spaceAfter=0),
    "cover_univ": style("CoverUniv", fontName="PlexSemiBold", fontSize=8.6, leading=11.5,
                        alignment=TA_CENTER, textColor=INK_SOFT, spaceAfter=0),
    "cover_dept": style("CoverDept", fontName="PlexMedium", fontSize=9.5, leading=12.5,
                        alignment=TA_CENTER, textColor=TEAL, spaceAfter=0),
    "cover_kicker": style("CoverKicker", fontName="PlexMedium", fontSize=8.8, leading=11.5,
                          alignment=TA_CENTER, textColor=INK_SOFT, spaceAfter=0),
    "cover_title": style("CoverTitle", fontName="SerifSemiBold", fontSize=20.5, leading=26,
                         alignment=TA_CENTER, textColor=INK, spaceAfter=0),
    "cover_label": style("CoverLabel", fontSize=8.7, leading=11.4, alignment=TA_CENTER,
                         textColor=MUTED, spaceAfter=0),
    "cover_name": style("CoverName", fontName="PlexSemiBold", fontSize=10.2, leading=13,
                        alignment=TA_CENTER, textColor=INK, spaceAfter=0),
    "cover_usn": style("CoverUsn", fontName="PlexMono", fontSize=9.0, leading=13,
                       alignment=TA_CENTER, textColor=TEAL, spaceAfter=0),
}


def P(text, st="body", **kw):
    stl = S[st] if isinstance(st, str) else st
    return Paragraph(text, stl, **kw)


def strip_tags(s):
    return re.sub(r"<[^>]+>", "", s)


def caption_html(caption):
    """Bold the leading Table/Figure/Listing number."""
    m = re.match(r"^((?:Table|Figure|Fig\.?|Listing)\s+[A-Z]?\.?\d+(?:\.\d+)?)\s+(.*)$", caption)
    if not m:
        return caption
    return f"<b>{m.group(1)}</b>&nbsp;&nbsp;{m.group(2)}"


def inline(text, code_size=8.6):
    """Convert <code> tags to a monospaced font run for ReportLab."""
    t = text.replace("<code>", f'<font name="PlexMono" size="{code_size}">').replace("</code>", "</font>")
    return t


# ----------------------------------------------------------------------------
# Custom flowables
# ----------------------------------------------------------------------------
class CodeBox(Flowable):
    """Shaded monospaced code block that can split between pages."""

    def __init__(self, text, width, font="PlexMono", size=7.5, leading=10.55, padx=9, pady=7):
        Flowable.__init__(self)
        self.lines = text.split("\n")
        self.fw = width
        self.font = font
        self.size = size
        self.leading = leading
        self.padx = padx
        self.pady = pady
        self.width = width
        self.height = max(1, len(self.lines)) * leading + 2 * pady
        maxw = max((pdfmetrics.stringWidth(l, font, size) for l in self.lines), default=0)
        if maxw > width - 2 * padx + 0.5:
            raise ValueError(f"Code line too wide for the frame: {maxw:.1f} > {width - 2 * padx:.1f}")

    def wrap(self, aw, ah):
        return (self.width, self.height)

    def split(self, availWidth, availHeight):
        if self.height <= availHeight:
            return [self]
        n = int((availHeight - 2 * self.pady) // self.leading)
        if n < 2:
            return []
        first = CodeBox("\n".join(self.lines[:n]), self.fw, self.font, self.size, self.leading, self.padx, self.pady)
        rest = CodeBox("\n".join(self.lines[n:]), self.fw, self.font, self.size, self.leading, self.padx, self.pady)
        return [first, rest]

    def draw(self):
        c = self.canv
        c.saveState()
        c.setFillColor(CODE_BG)
        c.setStrokeColor(CODE_BORDER)
        c.setLineWidth(0.6)
        c.roundRect(0, 0, self.width, self.height, 2.5, stroke=1, fill=1)
        c.setFillColor(HexColor("#1E2A33"))
        c.setFont(self.font, self.size)
        y = self.height - self.pady - self.size * 0.82
        for line in self.lines:
            c.drawString(self.padx, y, line)
            y -= self.leading
        c.restoreState()


class TOCRow(Flowable):
    """One table-of-contents row with dot leader and right-aligned page number."""

    H1_H, H2_H, FRONT_H = 19.5, 13.4, 13.4

    def __init__(self, kind, label, title, page, width):
        Flowable.__init__(self)
        self.kind = kind
        self.label = label or ""
        self.title = title or ""
        self.page = page
        self.fw = width
        if kind == "h1":
            self.height = self.H1_H
        elif kind == "front":
            self.height = self.FRONT_H
        else:
            self.height = self.H2_H

    def wrap(self, aw, ah):
        return (self.fw, self.height)

    def draw(self):
        c = self.canv
        base = 7.2 if self.kind == "h1" else 3.8
        x = 0.0
        if self.kind == "h1":
            if self.label:
                c.setFont("PlexSemiBold", 8.6)
                c.setFillColor(TEAL)
                c.drawString(x, base, self.label.upper())
                x += pdfmetrics.stringWidth(self.label.upper(), "PlexSemiBold", 8.6) + 9
                txt = self.title.upper()
                font, size = "PlexSemiBold", 9.5
            else:
                txt = self.title
                font, size = "PlexSemiBold", 10.4
            c.setFont(font, size)
            c.setFillColor(INK)
            c.drawString(x, base, txt)
            end = x + pdfmetrics.stringWidth(txt, font, size)
        elif self.kind == "front":
            txt = self.label.upper()
            font, size = "PlexMedium", 9.1
            c.setFont(font, size)
            c.setFillColor(INK_SOFT)
            c.drawString(x, base, txt)
            end = x + pdfmetrics.stringWidth(txt, font, size)
        else:
            x = 20.0
            font, size = "Plex", 9.1
            txt = self.title
            c.setFont(font, size)
            c.setFillColor(INK)
            c.drawString(x, base, txt)
            end = x + pdfmetrics.stringWidth(txt, font, size)

        pf, ps = "PlexMedium", 9.1
        pw = pdfmetrics.stringWidth(self.page, pf, ps)
        px = self.fw - pw
        c.setFillColor(INK)
        c.setFont(pf, ps)
        c.drawString(px, base, self.page)
        if px - end > 14:
            c.saveState()
            c.setStrokeColor(HexColor("#A6A092"))
            c.setLineWidth(0.6)
            c.setDash(0.6, 2.3)
            c.line(end + 5, base + 1.6, px - 6, base + 1.6)
            c.restoreState()


# ----------------------------------------------------------------------------
# Page decorations
# ----------------------------------------------------------------------------
def roman_lower(n):
    vals = [(10, "x"), (9, "ix"), (5, "v"), (4, "iv"), (1, "i")]
    out = ""
    for v, s in vals:
        while n >= v:
            out += s
            n -= v
    return out


def on_front(canv, doc):
    if doc.page == 1:
        return
    canv.saveState()
    canv.setFont("PlexMedium", 8.6)
    canv.setFillColor(MUTED)
    canv.drawCentredString(PAGE_W / 2, 30, roman_lower(doc.page))
    canv.restoreState()


def make_on_main(front_pages):
    def on_main(canv, doc):
        canv.saveState()
        canv.setStrokeColor(RULE)
        canv.setLineWidth(0.6)
        canv.line(LEFT, PAGE_H - 46, PAGE_W - RIGHT, PAGE_H - 46)
        canv.setFont("Plex", 7.6)
        canv.setFillColor(MUTED)
        canv.drawString(LEFT, PAGE_H - 39, meta.RUNNING_TITLE)
        canv.drawRightString(PAGE_W - RIGHT, PAGE_H - 39,
                             f"Dept. of CSE, CMRIT  ·  Academic Year {meta.YEAR}")
        canv.line(LEFT, 42, PAGE_W - RIGHT, 42)
        canv.setFont("PlexMedium", 8.3)
        canv.setFillColor(MUTED)
        canv.drawCentredString(PAGE_W / 2, 29, f"Page {doc.page - front_pages}")
        canv.restoreState()
    return on_main


# ----------------------------------------------------------------------------
# Document template
# ----------------------------------------------------------------------------
class ReportDoc(BaseDocTemplate):
    def __init__(self, filename, front_pages, **kw):
        BaseDocTemplate.__init__(
            self, str(filename), pagesize=A4,
            leftMargin=LEFT, rightMargin=RIGHT, topMargin=TOP, bottomMargin=BOTTOM,
            title=meta.TITLE, author=", ".join(n for n, _ in meta.TEAM),
            subject="Mini-project report, Department of Computer Science and Engineering, CMR Institute of Technology",
            creator="OS Workbench report builder (ReportLab)",
            **kw,
        )
        self.front_pages = front_pages
        self.page_of = {}
        front_frame = Frame(LEFT, BOTTOM, FRAME_W, FRONT_FRAME_TOP - BOTTOM, id="front",
                            leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
        main_frame = Frame(LEFT, BOTTOM, FRAME_W, PAGE_H - 66 - BOTTOM, id="main",
                           leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
        self.addPageTemplates([
            PageTemplate(id="Front", frames=[front_frame], onPage=on_front),
            PageTemplate(id="Main", frames=[main_frame], onPage=make_on_main(front_pages)),
        ])

    def afterFlowable(self, flowable):
        key = getattr(flowable, "_toc_key", None)
        if not key:
            return
        self.page_of[key] = self.page
        level = getattr(flowable, "_outline_level", 0)
        title = getattr(flowable, "_outline_title", key)
        tag = f"bm_{key}"
        self.canv.bookmarkPage(tag)
        self.canv.addOutlineEntry(title, tag, level=level, closed=False)


# ----------------------------------------------------------------------------
# Front matter
# ----------------------------------------------------------------------------
def front_heading(title):
    return [
        Spacer(1, 4),
        P(title.upper(), "front_h"),
        HRFlowable(width=56, thickness=1.5, color=TEAL, hAlign="CENTER", spaceBefore=6, spaceAfter=18),
    ]


def team_table(usn_style="cover_usn", name_style="cover_name", width=370):
    rows = [[P(usn, usn_style), P(name, name_style)] for name, usn in meta.TEAM]
    t = Table(rows, colWidths=[92, width - 92], hAlign="CENTER")
    t.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 2.4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2.4),
    ]))
    return t


def cover_story():
    s = []
    s.append(Spacer(1, 2))
    s.append(P("VISVESVARAYA TECHNOLOGICAL UNIVERSITY", "cover_univ"))
    s.append(P("Jnana Sangama, Belgaum – 590018", "cover_small"))
    s.append(Spacer(1, 16))
    s.append(P(meta.COLLEGE.upper(), "cover_college"))
    s.append(P(meta.COLLEGE_LINE, "cover_small"))
    s.append(Spacer(1, 4))
    s.append(P(meta.DEPARTMENT, "cover_dept"))
    s.append(Spacer(1, 10))
    s.append(HRFlowable(width=150, thickness=1.2, color=TEAL, hAlign="CENTER"))
    s.append(Spacer(1, 34))
    s.append(P("A MINI-PROJECT REPORT ON", "cover_kicker"))
    s.append(Spacer(1, 12))
    for line in meta.TITLE_LINES:
        s.append(P(line, "cover_title"))
    s.append(Spacer(1, 28))
    s.append(P("Submitted by", "cover_label"))
    s.append(Spacer(1, 8))
    s.append(team_table())
    s.append(Spacer(1, 24))
    s.append(P("Under the guidance of", "cover_label"))
    s.append(Spacer(1, 4))
    s.append(P(meta.GUIDE, "cover_name"))
    s.append(P(meta.GUIDE_DESIG, "cover_small"))
    s.append(Spacer(1, 22))
    s.append(P(meta.DEGREE_LINE_1, "cover_label"))
    s.append(Spacer(1, 3))
    s.append(P(meta.DEGREE_LINE_2, "cover_name"))
    s.append(Spacer(1, 20))
    s.append(P(f"ACADEMIC YEAR {meta.YEAR}", "cover_kicker"))
    s.append(Spacer(1, 6))
    s.append(P("DEPARTMENT OF COMPUTER SCIENCE AND ENGINEERING", "cover_small"))
    return s


def signature_table():
    style_name = style("SigName", fontName="PlexSemiBold", fontSize=9.2, leading=12,
                       alignment=TA_CENTER, textColor=INK, spaceAfter=0)
    style_des = style("SigDes", fontSize=8.0, leading=10.6, alignment=TA_CENTER,
                      textColor=MUTED, spaceAfter=0)
    data = [
        ["", "", ""],
        [Paragraph(meta.GUIDE, style_name), Paragraph(meta.HOD, style_name), Paragraph(meta.PRINCIPAL, style_name)],
        [Paragraph("Guide, " + meta.GUIDE_DESIG, style_des),
         Paragraph(meta.HOD_DESIG, style_des),
         Paragraph("Principal, CMRIT", style_des)],
    ]
    t = Table(data, colWidths=[FRAME_W / 3] * 3, rowHeights=[34, None, None])
    t.setStyle(TableStyle([
        ("LINEBELOW", (0, 0), (0, 0), 0.7, INK_SOFT),
        ("LINEBELOW", (1, 0), (1, 0), 0.7, INK_SOFT),
        ("LINEBELOW", (2, 0), (2, 0), 0.7, INK_SOFT),
        ("VALIGN", (0, 0), (-1, -1), "BOTTOM"),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("LEFTPADDING", (0, 0), (-1, -1), 3),
        ("RIGHTPADDING", (0, 0), (-1, -1), 3),
    ]))
    return t


def certificate_story():
    s = front_heading("Certificate")
    s.append(P(meta.COLLEGE.upper(), "cover_dept"))
    s.append(P("(Affiliated to Visvesvaraya Technological University, Belgaum)", "cover_small"))
    s.append(Spacer(1, 20))
    s.append(P("This is to certify that the mini-project work entitled "
               f"<b>“{meta.TITLE_MIXED}”</b> is a bonafide record of the project work carried out by the "
               "following students of the third semester, Bachelor of Engineering in Computer Science and "
               "Engineering, under the guidance of "
               f"<b>{meta.GUIDE}</b>, {meta.GUIDE_DESIG}, CMR Institute of Technology, Bengaluru, during "
               f"the academic year <b>{meta.YEAR}</b>.", "front_p"))
    s.append(Spacer(1, 12))
    s.append(team_table())
    s.append(Spacer(1, 14))
    s.append(P("This report is submitted in partial fulfilment of the requirements for the award of the degree of "
               "Bachelor of Engineering in Computer Science and Engineering of Visvesvaraya Technological "
               "University, Belgaum. The work reported herein was carried out by the candidates under our "
               "supervision and is approved.", "front_p"))
    s.append(Spacer(1, 42))
    s.append(signature_table())
    s.append(Spacer(1, 40))
    ex = Table([["", ""], ["Internal Examiner", "External Examiner"]],
               colWidths=[FRAME_W / 2] * 2, rowHeights=[40, None])
    ex.setStyle(TableStyle([
        ("LINEBELOW", (0, 0), (0, 0), 0.7, INK_SOFT),
        ("LINEBELOW", (1, 0), (1, 0), 0.7, INK_SOFT),
        ("FONTNAME", (0, 1), (-1, 1), "PlexMedium"),
        ("FONTSIZE", (0, 1), (-1, 1), 8.8),
        ("TEXTCOLOR", (0, 1), (-1, 1), INK_SOFT),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
    ]))
    s.append(ex)
    return s


def declaration_story():
    s = front_heading("Declaration")
    for para in meta.DECLARATION:
        s.append(P(para, "front_p"))
    s.append(Spacer(1, 26))
    data = [[
        P("Place: Bengaluru<br/>Date: ____________________", "front_p"),
        P("Signature of the candidates", "cover_label"),
    ]]
    t = Table(data, colWidths=[FRAME_W * 0.45, FRAME_W * 0.55])
    t.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("ALIGN", (1, 0), (1, 0), "RIGHT"),
    ]))
    s.append(t)
    s.append(Spacer(1, 10))
    names = [P(name, "cover_name") for name, _ in meta.TEAM]
    for n in names:
        s.append(n)
    return s


def acknowledgement_story():
    s = front_heading("Acknowledgement")
    for para in meta.ACKNOWLEDGEMENT:
        s.append(P(para, "front_p"))
    s.append(Spacer(1, 24))
    s.append(P("Members of the Project Team", style("AckSign", fontName="PlexMedium", fontSize=9.4,
                                                     leading=13, alignment=TA_CENTER, textColor=INK_SOFT,
                                                     spaceAfter=2)))
    s.append(P(", ".join(n for n, _ in meta.TEAM), style("AckNames", fontSize=8.5, leading=12.5,
                                                          alignment=TA_CENTER, textColor=MUTED, spaceAfter=0)))
    return s


def abstract_story():
    s = front_heading("Abstract")
    for para in meta.ABSTRACT:
        s.append(P(inline(para, 8.7), "front_p"))
    s.append(Spacer(1, 14))
    s.append(P(f"<b>Keywords:</b> {meta.KEYWORDS}",
               style("Keywords", fontSize=9.2, leading=13.6, alignment=TA_LEFT, textColor=INK_SOFT, spaceAfter=0)))
    return s


# ----------------------------------------------------------------------------
# TOC
# ----------------------------------------------------------------------------
def build_toc_entries(items):
    entries = [
        {"kind": "front", "label": "Certificate", "title": "", "page": "ii", "h": TOCRow.FRONT_H},
        {"kind": "front", "label": "Declaration", "title": "", "page": "iii", "h": TOCRow.FRONT_H},
        {"kind": "front", "label": "Abstract", "title": "", "page": "iv", "h": TOCRow.FRONT_H},
        {"kind": "front", "label": "Acknowledgement", "title": "", "page": "v", "h": TOCRow.FRONT_H},
    ]
    for it in items:
        if it["type"] == "h1":
            entries.append({"kind": "h1", "label": it["label"], "title": it["title"],
                            "key": it["key"], "h": TOCRow.H1_H})
        elif it["type"] == "h2":
            entries.append({"kind": "h2", "label": "", "title": it["title"],
                            "key": it["key"], "h": TOCRow.H2_H})
    return entries


def toc_split(entries, budget=666.0):
    pages, cur, used = [], [], 0.0
    for e in entries:
        if cur and used + e["h"] > budget:
            pages.append(cur)
            cur, used = [], 0.0
        cur.append(e)
        used += e["h"]
    if cur:
        pages.append(cur)
    return pages


def toc_page(title, entries, page_map):
    story = front_heading(title)
    story.append(Spacer(1, 6))
    for e in entries:
        page = e.get("page") or str(page_map.get(e.get("key"), "—"))
        story.append(TOCRow(e["kind"], e["label"], e["title"], page, FRAME_W))
    return story


# ----------------------------------------------------------------------------
# Main content story
# ----------------------------------------------------------------------------
def figure_flowable(item):
    path = (HERE / item["path"]).resolve()
    if not path.exists():
        raise FileNotFoundError(path)
    iw, ih = Image(str(path)).imageWidth, Image(str(path)).imageHeight
    w = float(item.get("width") or 452)
    h = w * ih / iw
    max_h = float(item.get("max_h") or 560)
    if h > max_h:
        w = w * max_h / h
        h = max_h
    img = Image(str(path), width=w, height=h)
    img.hAlign = "CENTER"
    cap = P(caption_html(item["caption"]), "figcap")
    return KeepTogether([Spacer(1, 2), img, cap])


def table_flowable(item):
    small = item.get("small", False)
    usable = FRAME_W
    widths = item.get("widths") or [1.0 / len(item["headers"])] * len(item["headers"])
    total = sum(widths)
    col_widths = [usable * w / total for w in widths]
    left_cols = set(item.get("left_cols") or [])
    cell_style = "cell" if small else "cell_big"
    th_style = "th" if small else "th_big"
    code_size = 7.2 if small else 7.8

    def cell(text, header, idx):
        align = "left" if idx in left_cols else "center"
        st = S[th_style if header else cell_style]
        cst = ParagraphStyle(f"{st.name}_{idx}_{header}", parent=st, alignment=TA_LEFT if align == "left" else TA_CENTER)
        return Paragraph(inline(str(text), code_size), cst)

    data = [[cell(h, True, i) for i, h in enumerate(item["headers"])]]
    for row in item["rows"]:
        data.append([cell(c, False, i) for i, c in enumerate(row)])
    t = Table(data, colWidths=col_widths, repeatRows=1, hAlign="LEFT")
    cmds = [
        ("BACKGROUND", (0, 0), (-1, 0), INK),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 3.6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4.0),
        ("LINEBELOW", (0, 0), (-1, 0), 0.7, INK),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, ROW_ALT]),
        ("LINEBELOW", (0, 1), (-1, -1), 0.35, GRID),
        ("BOX", (0, 0), (-1, -1), 0.5, GRID),
    ]
    t.setStyle(TableStyle(cmds))
    cap = P(caption_html(item["caption"]), "tabcap")
    return [cap, t, Spacer(1, 9)]


def story_for_block(item):
    t = item["type"]
    if t == "h1":
        out = []
        if item.get("label"):
            out.append(P(item["label"], "h1_label"))
        title = P(item["title"], "h1_title")
        title._toc_key = item["key"]
        title._outline_level = 0
        title._outline_title = (item["label"] + "  " if item.get("label") else "") + item["title"]
        out.append(title)
        if item.get("lede"):
            out.append(P(inline(item["lede"], 8.9), "h1_lede"))
        return out
    if t == "h2":
        p = P(item["title"], "h2")
        p._toc_key = item["key"]
        p._outline_level = 1
        p._outline_title = item["title"]
        return [p]
    if t == "p":
        return [P(inline(item["text"]), "ref" if item.get("cls") == "ref" else "body")]
    if t == "bullets":
        return [P(inline(x), "bullet", bulletText="•") for x in item["items"]]
    if t == "numbered":
        return [P(inline(x), "bullet", bulletText=f"{i + 1}.") for i, x in enumerate(item["items"])]
    if t == "table":
        return table_flowable(item)
    if t == "figure":
        return [figure_flowable(item)]
    if t == "code":
        out = []
        cap = item.get("caption")
        first_line = item["text"].split("\n", 1)[0]
        if cap and not first_line.startswith("Algorithm "):
            out.append(P(caption_html(cap), "codecap"))
        out.append(CodeBox(item["text"], FRAME_W))
        out.append(Spacer(1, 9))
        nlines = len(item["text"].split("\n"))
        if nlines <= 24:
            # Keep short listings and algorithms whole; long sources may split.
            return [KeepTogether(out)]
        return out
    if t == "callout":
        inner = [P(f"<b>{item['title']}</b>", style("CallT", fontName="PlexSemiBold", fontSize=9.4, leading=13,
                                                    alignment=TA_LEFT, textColor=TEAL, spaceAfter=2)),
                 P(inline(item["text"]), style("CallB", fontSize=9.0, leading=13.2, alignment=TA_LEFT, spaceAfter=0))]
        tt = Table([[inner]], colWidths=[FRAME_W])
        tt.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), HexColor("#EEF4F2")),
            ("LINEBEFORE", (0, 0), (0, -1), 2.4, TEAL),
            ("BOX", (0, 0), (-1, -1), 0.5, HexColor("#C9DAD5")),
            ("LEFTPADDING", (0, 0), (-1, -1), 10), ("RIGHTPADDING", (0, 0), (-1, -1), 10),
            ("TOPPADDING", (0, 0), (-1, -1), 8), ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ]))
        return [tt, Spacer(1, 9)]
    if t == "pagebreak":
        return [PageBreak()]
    raise ValueError(f"Unknown block type {t}")


def build_story(items, entries, page_map):
    story = []
    story += cover_story()
    story.append(PageBreak())
    story += certificate_story()
    story.append(PageBreak())
    story += declaration_story()
    story.append(PageBreak())
    story += acknowledgement_story()
    story.append(PageBreak())
    story += abstract_story()
    story.append(PageBreak())

    parts = toc_split(entries)
    for idx, part in enumerate(parts):
        title = "Table of Contents" if idx == 0 else "Table of Contents (continued)"
        story += toc_page(title, part, page_map)
        if idx < len(parts) - 1:
            story.append(PageBreak())

    story.append(NextPageTemplate("Main"))
    story.append(PageBreak())

    first = True
    for item in items:
        if item["type"] == "h1" and not first:
            story.append(PageBreak())
        if item["type"] == "h1":
            first = False
        story += story_for_block(item)
    return story


def run_pass(out_path, items, entries, page_map, front_pages):
    doc = ReportDoc(out_path, front_pages)
    doc.build(build_story(items, entries, page_map))
    return doc.page_of


def main():
    items = build_content()
    entries = build_toc_entries(items)
    parts = toc_split(entries)
    print(f"TOC entries: {len(entries)} in {len(parts)} pages; block count {len(items)}")

    pass1 = HERE / "_pass1.pdf"
    pages1 = run_pass(pass1, items, entries, {}, 7)
    first_main = pages1.get("ch1")
    if not first_main:
        raise RuntimeError("First chapter not found in the first pass")
    front_pages = first_main - 1
    print(f"First main page is physical {first_main}; front pages = {front_pages}")
    page_map = {k: v - front_pages for k, v in pages1.items()}

    pages2 = run_pass(OUT, items, entries, page_map, front_pages)
    if pages2 != pages1:
        print("Page map changed between passes; rebuilding with the corrected map.")
        front_pages = min(pages2.values()) - 1
        page_map = {k: v - front_pages for k, v in pages2.items()}
        pages2 = run_pass(OUT, items, entries, page_map, front_pages)
    pass1.unlink(missing_ok=True)
    print(f"Wrote {OUT.name}: front pages {front_pages}, last main page {max(pages2.values()) - front_pages}")


if __name__ == "__main__":
    main()
