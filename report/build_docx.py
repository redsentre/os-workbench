"""Build the editable DOCX companion of the OS Workbench report.

Uses the same shared content blocks as the PDF builder. The layout is tuned for
Word (Calibri body, Georgia headings, Consolas code) and uses a Word TOC field
that can be refreshed with a right-click. Page geometry matches the PDF: A4,
Roman-numbered front matter and Arabic page numbers restarting at 1 in the main
matter, with a running header on main pages.
"""
from pathlib import Path
import html
import re

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

import meta
from report_content import build_content, PROJECT, HERE

OUT = HERE / "OS_Workbench_Project_Report.docx"

INK = RGBColor(0x17, 0x23, 0x2C)
INK_SOFT = RGBColor(0x34, 0x43, 0x4D)
MUTED = RGBColor(0x5E, 0x6B, 0x71)
TEAL = RGBColor(0x0E, 0x5D, 0x57)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
CODE_INK = RGBColor(0x1E, 0x2A, 0x33)
HEX_INK, HEX_ROW, HEX_GRID, HEX_CODE, HEX_CODE_BORDER = "17232C", "F6F4EF", "D9D4C8", "F6F4EE", "DAD4C7"

BODY_FONT, HEAD_FONT, MONO_FONT = "Calibri", "Georgia", "Consolas"
CONTENT_WIDTH_CM = 21.0 - 2.3 - 2.2   # 16.5 cm between margins

TOKEN_RE = re.compile(r"(</?b>|</?i>|</?code>)")


def caption_html(caption):
    """Bold the leading Table/Figure/Listing number."""
    m = re.match(r"^((?:Table|Figure|Fig\.?|Listing)\s+[A-Z]?\.?\d+(?:\.\d+)?)\s+(.*)$", caption)
    if not m:
        return caption
    return f"<b>{m.group(1)}</b>&nbsp;&nbsp;{m.group(2)}"


# ----------------------------------------------------------------------------
# Low-level helpers
# ----------------------------------------------------------------------------
def force_font(style, name):
    style.font.name = name
    rpr = style.element.get_or_add_rPr()
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts")
        rpr.append(rf)
    for attr in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
        if rf.get(qn(attr)) is not None:
            del rf.attrib[qn(attr)]
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rf.set(qn(attr), name)


def set_run_font(run, name):
    run.font.name = name
    rpr = run._element.get_or_add_rPr()
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts")
        rpr.append(rf)
    rf.set(qn("w:eastAsia"), name)
    rf.set(qn("w:cs"), name)


def add_runs(p, text, size=None, color=None, code_size=None, bold=False, italic=False):
    """Add text with <b>, <i> and <code> markup as Word runs."""
    b, i, c = bold, italic, False
    for tok in TOKEN_RE.split(text):
        if not tok:
            continue
        if tok == "<b>":
            b = True
        elif tok == "</b>":
            b = bold
        elif tok == "<i>":
            i = True
        elif tok == "</i>":
            i = italic
        elif tok == "<code>":
            c = True
        elif tok == "</code>":
            c = False
        else:
            t = html.unescape(tok)
            if not t:
                continue
            r = p.add_run(t)
            r.bold = b
            r.italic = i
            if c:
                set_run_font(r, MONO_FONT)
                r.font.size = Pt(code_size if code_size else (size - 1.2 if size else 9.3))
                r.font.color.rgb = CODE_INK
            else:
                if size:
                    r.font.size = Pt(size)
                if color is not None:
                    r.font.color.rgb = color
    return p


def shade_paragraph(p, fill=HEX_CODE, border=HEX_CODE_BORDER, left_twips=170, right_twips=170):
    pPr = p._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    pPr.append(shd)
    bdr = OxmlElement("w:pBdr")
    for edge in ("top", "left", "bottom", "right"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "4")
        el.set(qn("w:space"), "6")
        el.set(qn("w:color"), border)
        bdr.append(el)
    pPr.append(bdr)
    ind = OxmlElement("w:ind")
    ind.set(qn("w:left"), str(left_twips))
    ind.set(qn("w:right"), str(right_twips))
    pPr.append(ind)


def shade_cell(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tcPr.append(shd)


def cell_border(cell, edge, color="34434D", sz=6):
    tcPr = cell._tc.get_or_add_tcPr()
    borders = tcPr.find(qn("w:tcBorders"))
    if borders is None:
        borders = OxmlElement("w:tcBorders")
        tcPr.append(borders)
    el = OxmlElement(f"w:{edge}")
    el.set(qn("w:val"), "single")
    el.set(qn("w:sz"), str(sz))
    el.set(qn("w:space"), "0")
    el.set(qn("w:color"), color)
    borders.append(el)


def table_borders(table, color=HEX_GRID, sz=4, inside=True, top=True, bottom=True):
    tblPr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    spec = {
        "top": top, "left": False, "bottom": bottom, "right": False,
        "insideH": inside, "insideV": False,
    }
    for edge, on in spec.items():
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single" if on else "nil")
        el.set(qn("w:sz"), str(sz))
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), color)
        borders.append(el)
    tblPr.append(borders)


def table_cell_margins(table, top=42, bottom=52, left=85, right=85):
    tblPr = table._tbl.tblPr
    mar = OxmlElement("w:tblCellMar")
    for edge, val in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:w"), str(val))
        el.set(qn("w:type"), "dxa")
        mar.append(el)
    tblPr.append(mar)


def fix_table_layout(table, widths_cm):
    table.autofit = False
    table.alignment = WD_TABLE_ALIGNMENT.LEFT
    tblPr = table._tbl.tblPr
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tblPr.append(layout)
    tw = OxmlElement("w:tblW")
    tw.set(qn("w:w"), str(int(sum(widths_cm) * 567)))
    tw.set(qn("w:type"), "dxa")
    tblPr.append(tw)
    for row in table.rows:
        for idx, cell in enumerate(row.cells):
            cell.width = Cm(widths_cm[idx])


def mark_header_row(row):
    trPr = row._tr.get_or_add_trPr()
    el = OxmlElement("w:tblHeader")
    el.set(qn("w:val"), "true")
    trPr.append(el)
    cs = OxmlElement("w:cantSplit")
    trPr.append(cs)


def cant_split(row):
    trPr = row._tr.get_or_add_trPr()
    el = OxmlElement("w:cantSplit")
    trPr.append(el)


def add_field(paragraph, instr, placeholder="1", size=None, color=None, bold=False):
    run = paragraph.add_run()
    if size:
        run.font.size = Pt(size)
    if color is not None:
        run.font.color.rgb = color
    run.bold = bold
    b = OxmlElement("w:fldChar")
    b.set(qn("w:fldCharType"), "begin")
    it = OxmlElement("w:instrText")
    it.set(qn("xml:space"), "preserve")
    it.text = instr
    sep = OxmlElement("w:fldChar")
    sep.set(qn("w:fldCharType"), "separate")
    t = OxmlElement("w:t")
    t.text = placeholder
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    for el in (b, it, sep, t, end):
        run._r.append(el)


def set_page_numbering(section, fmt="decimal", start=1):
    sectPr = section._sectPr
    old = sectPr.find(qn("w:pgNumType"))
    if old is not None:
        sectPr.remove(old)
    el = OxmlElement("w:pgNumType")
    el.set(qn("w:fmt"), fmt)
    el.set(qn("w:start"), str(start))
    cols = sectPr.find(qn("w:cols"))
    if cols is not None:
        cols.addprevious(el)
    else:
        sectPr.append(el)



# ----------------------------------------------------------------------------
# OOXML child-order normalisation (keeps Word strict about schema order)
# ----------------------------------------------------------------------------
_ORDERS = {
    "pPr": ["pStyle", "keepNext", "keepLines", "pageBreakBefore", "framePr", "widowControl",
            "numPr", "suppressLineNumbers", "pBdr", "shd", "tabs", "suppressAutoHyphens",
            "kinsoku", "wordWrap", "overflowPunct", "topLinePunct", "autoSpaceDE",
            "autoSpaceDN", "bidi", "adjustRightInd", "snapToGrid", "spacing", "ind",
            "contextualSpacing", "mirrorIndents", "suppressOverlap", "jc", "textDirection",
            "textAlignment", "textboxTightWrap", "outlineLvl", "divId", "cnfStyle", "rPr",
            "sectPr", "pPrChange"],
    "rPr": ["rStyle", "rFonts", "b", "bCs", "i", "iCs", "caps", "smallCaps", "strike",
            "dstrike", "outline", "shadow", "emboss", "imprint", "noProof", "snapToGrid",
            "vanish", "webHidden", "color", "spacing", "w", "kern", "position", "sz",
            "szCs", "highlight", "u", "effect", "bdr", "shd", "fitText", "vertAlign",
            "rtl", "cs", "em", "lang", "eastAsianLayout", "specVanish", "oMath", "rPrChange"],
    "tcPr": ["cnfStyle", "tcW", "gridSpan", "hMerge", "vMerge", "tcBorders", "shd",
             "noWrap", "tcMar", "textDirection", "tcFitText", "vAlign", "hideMark",
             "headers", "cellIns", "cellDel", "cellMerge", "tcPrChange"],
    "tblPr": ["tblStyle", "tblpPr", "tblOverlap", "bidiVisual", "tblStyleRowBandSize",
              "tblStyleColBandSize", "tblW", "jc", "tblCellSpacing", "tblInd", "tblBorders",
              "shd", "tblLayout", "tblCellMar", "tblLook", "tblCaption", "tblDescription",
              "tblPrChange"],
    "trPr": ["cnfStyle", "divId", "gridBefore", "gridAfter", "wBefore", "wAfter",
             "cantSplit", "trHeight", "tblHeader", "tblCellSpacing", "jc", "hidden",
             "ins", "del", "trPrChange"],
}


def normalize_xml_order(root):
    for el in root.iter():
        tag = el.tag
        if not isinstance(tag, str) or not tag.startswith("{"):
            continue
        local = tag.split("}", 1)[1]
        order = _ORDERS.get(local)
        if not order:
            continue
        children = list(el)
        if len(children) < 2:
            continue
        def key(child):
            t = child.tag.split("}", 1)[1] if isinstance(child.tag, str) else ""
            return order.index(t) if t in order else len(order)
        # stable sort keeps unknown/duplicate relative order
        ordered = sorted(children, key=key)
        if ordered == children:
            continue
        for ch in children:
            el.remove(ch)
        for ch in ordered:
            el.append(ch)


def normalize_document(doc):
    normalize_xml_order(doc.element.body)
    for sec in doc.sections:
        parts = [sec.header, sec.footer]
        if sec.different_first_page_header_footer:
            parts += [sec.first_page_header, sec.first_page_footer]
        for part in parts:
            try:
                normalize_xml_order(part._element)
            except Exception:
                pass
    for style in doc.styles:
        el = style.element
        if el is not None:
            normalize_xml_order(el)


# ----------------------------------------------------------------------------
# Paragraph helpers
# ----------------------------------------------------------------------------
class Builder:
    def __init__(self):
        self.doc = Document()
        self._setup_page(self.doc.sections[0])
        self._setup_styles()
        self.first_main = True

    # ---- setup -------------------------------------------------------------
    def _setup_page(self, sec):
        sec.page_width = Cm(21.0)
        sec.page_height = Cm(29.7)
        sec.left_margin = Cm(2.3)
        sec.right_margin = Cm(2.2)
        sec.top_margin = Cm(2.2)
        sec.bottom_margin = Cm(2.0)
        sec.header_distance = Cm(1.15)
        sec.footer_distance = Cm(1.05)

    def _setup_styles(self):
        st = self.doc.styles
        normal = st["Normal"]
        force_font(normal, BODY_FONT)
        normal.font.size = Pt(10.5)
        normal.font.color.rgb = INK
        normal.paragraph_format.space_after = Pt(5)
        normal.paragraph_format.line_spacing = 1.15

        def add(name, base="Normal"):
            s = st.add_style(name, 1)  # WD_STYLE_TYPE.PARAGRAPH
            if base != "Normal":
                s.base_style = st[base]
            return s

        s = add("WB Body")
        s.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        s.paragraph_format.space_after = Pt(5.5)
        s.paragraph_format.line_spacing = 1.15

        s = add("WB Lede")
        s.font.size = Pt(11)
        s.font.color.rgb = INK_SOFT
        s.paragraph_format.space_after = Pt(9)
        s.paragraph_format.line_spacing = 1.18

        s = add("WB Bullet")
        s.paragraph_format.left_indent = Cm(0.6)
        s.paragraph_format.first_line_indent = Cm(-0.3)
        s.paragraph_format.space_after = Pt(3.5)
        s.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

        s = add("WB Ref")
        s.font.size = Pt(9.5)
        s.paragraph_format.left_indent = Cm(0.7)
        s.paragraph_format.first_line_indent = Cm(-0.7)
        s.paragraph_format.space_after = Pt(4.5)
        s.paragraph_format.line_spacing = 1.12

        s = add("WB Chapter Label")
        force_font(s, BODY_FONT)
        s.font.size = Pt(9)
        s.font.bold = True
        s.font.color.rgb = TEAL
        s.paragraph_format.space_before = Pt(0)
        s.paragraph_format.space_after = Pt(3)
        s.paragraph_format.keep_with_next = True

        h1 = st["Heading 1"]
        force_font(h1, HEAD_FONT)
        h1.font.size = Pt(22)
        h1.font.bold = True
        h1.font.color.rgb = INK
        h1.paragraph_format.space_before = Pt(0)
        h1.paragraph_format.space_after = Pt(7)
        h1.paragraph_format.keep_with_next = True
        h1.paragraph_format.line_spacing = 1.0

        h2 = st["Heading 2"]
        force_font(h2, BODY_FONT)
        h2.font.size = Pt(12.5)
        h2.font.bold = True
        h2.font.color.rgb = INK
        h2.paragraph_format.space_before = Pt(13)
        h2.paragraph_format.space_after = Pt(4)
        h2.paragraph_format.keep_with_next = True
        h2.paragraph_format.line_spacing = 1.05

        s = add("WB Front Heading")
        force_font(s, HEAD_FONT)
        s.font.size = Pt(19)
        s.font.bold = True
        s.font.color.rgb = INK
        s.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
        s.paragraph_format.space_before = Pt(0)
        s.paragraph_format.space_after = Pt(0)
        s.paragraph_format.keep_with_next = True

        s = add("WB Front Body")
        s.font.size = Pt(10.5)
        s.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        s.paragraph_format.line_spacing = 1.28
        s.paragraph_format.space_after = Pt(7)

        s = add("WB Table Caption")
        s.font.size = Pt(8.7)
        s.font.color.rgb = INK_SOFT
        s.paragraph_format.space_before = Pt(8)
        s.paragraph_format.space_after = Pt(4)
        s.paragraph_format.keep_with_next = True
        s.paragraph_format.line_spacing = 1.05

        s = add("WB Code Caption")
        s.font.size = Pt(8.6)
        s.font.color.rgb = INK_SOFT
        s.paragraph_format.space_before = Pt(7)
        s.paragraph_format.space_after = Pt(3)
        s.paragraph_format.keep_with_next = True
        s.paragraph_format.line_spacing = 1.05

        s = add("WB Figure Caption")
        s.font.size = Pt(8.5)
        s.font.color.rgb = INK_SOFT
        s.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
        s.paragraph_format.space_before = Pt(4)
        s.paragraph_format.space_after = Pt(10)
        s.paragraph_format.line_spacing = 1.08

        s = add("WB Code")
        force_font(s, MONO_FONT)
        s.font.size = Pt(7.5)
        s.font.color.rgb = CODE_INK
        s.paragraph_format.space_before = Pt(2)
        s.paragraph_format.space_after = Pt(8)
        s.paragraph_format.line_spacing = 1.0
        s.paragraph_format.left_indent = Cm(0.1)
        s.paragraph_format.right_indent = Cm(0.1)

    # ---- primitive paragraphs ---------------------------------------------
    def para(self, text="", style="WB Body", align=None, space_before=None, space_after=None,
             keep_with_next=False, size=None, color=None, bold=False, code_size=None):
        p = self.doc.add_paragraph(style=style)
        if align is not None:
            p.alignment = align
        pf = p.paragraph_format
        if space_before is not None:
            pf.space_before = Pt(space_before)
        if space_after is not None:
            pf.space_after = Pt(space_after)
        if keep_with_next:
            pf.keep_with_next = True
        if text:
            add_runs(p, text, size=size, color=color, code_size=code_size, bold=bold)
        return p

    def page_break(self):
        self.doc.add_page_break()

    def front_heading(self, title):
        p = self.para(title.upper(), style="WB Front Heading")
        line = self.doc.add_paragraph()
        line.alignment = WD_ALIGN_PARAGRAPH.CENTER
        line.paragraph_format.space_before = Pt(2)
        line.paragraph_format.space_after = Pt(14)
        r = line.add_run("——————")
        r.font.color.rgb = TEAL
        r.font.size = Pt(10)
        return p

    # ---- cover -------------------------------------------------------------
    def cover_centered(self, text, font=BODY_FONT, size=9, bold=False, color=INK,
                       before=0, after=0, line_spacing=1.0):
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pf = p.paragraph_format
        pf.space_before = Pt(before)
        pf.space_after = Pt(after)
        pf.line_spacing = line_spacing
        r = p.add_run(text)
        set_run_font(r, font)
        r.font.size = Pt(size)
        r.bold = bold
        r.font.color.rgb = color
        return p

    def team_table(self, size_usn=9.0, size_name=10.0, after_pt=14):
        rows = len(meta.TEAM)
        t = self.doc.add_table(rows=rows, cols=2)
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        widths = [3.4, 8.4]
        fix_table_layout(t, widths)
        for i, (name, usn) in enumerate(meta.TEAM):
            row = t.rows[i]
            cant_split(row)
            for idx, (txt, font, sz, bold, color) in enumerate([
                (usn, MONO_FONT, size_usn, False, TEAL),
                (name, BODY_FONT, size_name, True, INK),
            ]):
                cell = row.cells[idx]
                cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
                cp = cell.paragraphs[0]
                cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
                cp.paragraph_format.space_before = Pt(1.5)
                cp.paragraph_format.space_after = Pt(1.5)
                cp.paragraph_format.line_spacing = 1.0
                r = cp.add_run(txt)
                set_run_font(r, font)
                r.font.size = Pt(sz)
                r.bold = bold
                r.font.color.rgb = color
        self.spacer(after_pt)
        return t

    def spacer(self, pts):
        p = self.doc.add_paragraph()
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        r = p.add_run("")
        r.font.size = Pt(max(1, pts))
        return p

    def cover(self):
        self.cover_centered("VISVESVARAYA TECHNOLOGICAL UNIVERSITY", BODY_FONT, 8.6, True, INK_SOFT, 0, 1)
        self.cover_centered("Jnana Sangama, Belgaum – 590018", BODY_FONT, 8.0, False, MUTED, 0, 16)
        self.cover_centered(meta.COLLEGE.upper(), HEAD_FONT, 17, True, INK, 0, 2)
        self.cover_centered(meta.COLLEGE_LINE, BODY_FONT, 8.2, False, MUTED, 0, 4)
        self.cover_centered(meta.DEPARTMENT, BODY_FONT, 9.6, True, TEAL, 0, 10)
        self.cover_centered("——————", BODY_FONT, 10, False, TEAL, 0, 26)
        self.cover_centered("A MINI-PROJECT REPORT ON", BODY_FONT, 8.8, True, INK_SOFT, 0, 10)
        for idx, line in enumerate(meta.TITLE_LINES):
            self.cover_centered(line, HEAD_FONT, 20, True, INK, 0, 24 if idx == 3 else 0, 1.14)
        self.cover_centered("Submitted by", BODY_FONT, 8.8, False, MUTED, 0, 7)
        self.team_table(9.0, 10.0, 20)
        self.cover_centered("Under the guidance of", BODY_FONT, 8.8, False, MUTED, 0, 3)
        self.cover_centered(meta.GUIDE, BODY_FONT, 10.5, True, INK, 0, 1)
        self.cover_centered(meta.GUIDE_DESIG, BODY_FONT, 8.2, False, MUTED, 0, 18)
        self.cover_centered(meta.DEGREE_LINE_1, BODY_FONT, 8.6, False, MUTED, 0, 2)
        self.cover_centered(meta.DEGREE_LINE_2, BODY_FONT, 10, True, INK, 0, 16)
        self.cover_centered(f"ACADEMIC YEAR {meta.YEAR}", BODY_FONT, 9.2, True, INK_SOFT, 0, 5)
        self.cover_centered("DEPARTMENT OF COMPUTER SCIENCE AND ENGINEERING", BODY_FONT, 8.2, False, MUTED, 0, 0)

    # ---- certificate -------------------------------------------------------
    def signature_tables(self):
        # Guide / HOD / Principal
        t = self.doc.add_table(rows=2, cols=3)
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        fix_table_layout(t, [CONTENT_WIDTH_CM / 3] * 3)
        cols = [
            (meta.GUIDE, "Guide, " + meta.GUIDE_DESIG),
            (meta.HOD, meta.HOD_DESIG),
            (meta.PRINCIPAL, "Principal, CMRIT"),
        ]
        for j, (name, desig) in enumerate(cols):
            for i, (txt, bold, sz, color) in enumerate([
                (name, True, 9.4, INK), (desig, False, 8.0, MUTED)
            ]):
                cell = t.rows[i].cells[j]
                p = cell.paragraphs[0]
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p.paragraph_format.space_before = Pt(3 if i == 0 else 2)
                p.paragraph_format.space_after = Pt(2)
                p.paragraph_format.line_spacing = 1.05
                r = p.add_run(txt)
                r.bold = bold
                r.font.size = Pt(sz)
                r.font.color.rgb = color
                if i == 0:
                    cell_border(cell, "top", color="34434D", sz=6)
        self.spacer(26)
        # Examiners
        t2 = self.doc.add_table(rows=1, cols=2)
        t2.alignment = WD_TABLE_ALIGNMENT.CENTER
        fix_table_layout(t2, [CONTENT_WIDTH_CM / 2] * 2)
        for j, label in enumerate(["Internal Examiner", "External Examiner"]):
            cell = t2.rows[0].cells[j]
            cell_border(cell, "top", color="34434D", sz=6)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(5)
            p.paragraph_format.space_after = Pt(2)
            r = p.add_run(label)
            r.font.size = Pt(8.8)
            r.bold = True
            r.font.color.rgb = INK_SOFT

    def certificate(self):
        self.front_heading("Certificate")
        self.cover_centered(meta.COLLEGE.upper(), BODY_FONT, 9.6, True, TEAL, 0, 1)
        self.cover_centered("(Affiliated to Visvesvaraya Technological University, Belgaum)", BODY_FONT, 8.2, False, MUTED, 0, 16)
        self.para("This is to certify that the mini-project work entitled "
                  f"<b>“{meta.TITLE_MIXED}”</b> is a bonafide record of the project work carried out by the "
                  "following students of the third semester, Bachelor of Engineering in Computer Science and "
                  f"Engineering, under the guidance of <b>{meta.GUIDE}</b>, {meta.GUIDE_DESIG}, CMR Institute of "
                  f"Technology, Bengaluru, during the academic year <b>{meta.YEAR}</b>.", style="WB Front Body")
        self.spacer(8)
        self.team_table(9.0, 10.0, 14)
        self.para("This report is submitted in partial fulfilment of the requirements for the award of the degree of "
                  "Bachelor of Engineering in Computer Science and Engineering of Visvesvaraya Technological "
                  "University, Belgaum. The work reported herein was carried out by the candidates under our "
                  "supervision and is approved.", style="WB Front Body")
        self.spacer(40)
        self.signature_tables()

    def declaration(self):
        self.front_heading("Declaration")
        for para in meta.DECLARATION:
            self.para(para, style="WB Front Body")
        self.spacer(22)
        t = self.doc.add_table(rows=1, cols=2)
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        fix_table_layout(t, [CONTENT_WIDTH_CM * 0.45, CONTENT_WIDTH_CM * 0.55])
        left, right = t.rows[0].cells
        p = left.paragraphs[0]
        p.paragraph_format.line_spacing = 1.4
        r = p.add_run("Place: Bengaluru\nDate: ____________________")
        r.font.size = Pt(10.3)
        p0 = right.paragraphs[0]
        p0.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p0.paragraph_format.space_after = Pt(2)
        r = p0.add_run("Signature of the candidates")
        r.font.size = Pt(8.8)
        r.font.color.rgb = MUTED
        for name, _ in meta.TEAM:
            pn = right.add_paragraph()
            pn.alignment = WD_ALIGN_PARAGRAPH.CENTER
            pn.paragraph_format.space_after = Pt(1.5)
            pn.paragraph_format.line_spacing = 1.0
            r = pn.add_run(name)
            r.bold = True
            r.font.size = Pt(9.8)
            r.font.color.rgb = INK

    def acknowledgement(self):
        self.front_heading("Acknowledgement")
        for para in meta.ACKNOWLEDGEMENT:
            self.para(para, style="WB Front Body")
        self.spacer(18)
        self.cover_centered("Members of the Project Team", BODY_FONT, 9.4, True, INK_SOFT, 0, 2)
        self.cover_centered(", ".join(n for n, _ in meta.TEAM), BODY_FONT, 8.5, False, MUTED, 0, 0)

    def abstract(self):
        self.front_heading("Abstract")
        for para in meta.ABSTRACT:
            self.para(para, style="WB Front Body", code_size=9.2)
        self.spacer(8)
        self.para(f"<b>Keywords:</b> {meta.KEYWORDS}", style="WB Body", align=WD_ALIGN_PARAGRAPH.LEFT,
                  size=9.6, color=INK_SOFT)

    def toc(self):
        self.front_heading("Table of Contents")
        p = self.doc.add_paragraph()
        p.paragraph_format.space_before = Pt(6)
        p.paragraph_format.space_after = Pt(8)
        p.paragraph_format.line_spacing = 1.25
        run = p.add_run()
        b = OxmlElement("w:fldChar")
        b.set(qn("w:fldCharType"), "begin")
        b.set(qn("w:dirty"), "true")
        it = OxmlElement("w:instrText")
        it.set(qn("xml:space"), "preserve")
        it.text = 'TOC \\o "1-2" \\h \\z \\u'
        sep = OxmlElement("w:fldChar")
        sep.set(qn("w:fldCharType"), "separate")
        run._r.append(b)
        run._r.append(it)
        run._r.append(sep)
        r2 = p.add_run("Right-click here and choose Update Field to build the table of contents with page numbers.")
        r2.font.size = Pt(9.5)
        r2.font.color.rgb = MUTED
        r2.italic = True
        r3 = p.add_run()
        e = OxmlElement("w:fldChar")
        e.set(qn("w:fldCharType"), "end")
        r3._r.append(e)
        self.para("The chapter and section headings below use Word’s Heading 1 and Heading 2 styles, so the field "
                  "above lists every chapter and section automatically. The PDF version of this report contains a "
                  "static table of contents with page numbers as printed.", style="WB Body", size=9.4, color=MUTED)

    # ---- main matter -------------------------------------------------------
    def configure_front_section(self):
        sec = self.doc.sections[0]
        set_page_numbering(sec, "lowerRoman", 1)
        sec.different_first_page_header_footer = True
        footer = sec.footer
        footer.is_linked_to_previous = False
        p = footer.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        add_field(p, " PAGE ", "ii", size=8.6, color=MUTED)
        for r in p.runs:
            r.font.size = Pt(8.6)
            r.font.color.rgb = MUTED

    def configure_main_section(self, sec):
        self._setup_page(sec)
        set_page_numbering(sec, "decimal", 1)
        sec.different_first_page_header_footer = False
        sec.header.is_linked_to_previous = False
        sec.footer.is_linked_to_previous = False
        hp = sec.header.paragraphs[0]
        hp.paragraph_format.tab_stops.clear_all()
        hp.paragraph_format.tab_stops.add_tab_stop(Cm(CONTENT_WIDTH_CM), WD_TAB_ALIGNMENT.RIGHT)
        hp.paragraph_format.space_after = Pt(0)
        hp.paragraph_format.line_spacing = 1.0
        r = hp.add_run(f"{meta.RUNNING_TITLE}\tDept. of CSE, CMRIT  ·  Academic Year {meta.YEAR}")
        r.font.size = Pt(7.8)
        r.font.color.rgb = MUTED
        pPr = hp._p.get_or_add_pPr()
        bdr = OxmlElement("w:pBdr")
        bottom = OxmlElement("w:bottom")
        bottom.set(qn("w:val"), "single")
        bottom.set(qn("w:sz"), "4")
        bottom.set(qn("w:space"), "4")
        bottom.set(qn("w:color"), "CFC9BC")
        bdr.append(bottom)
        pPr.append(bdr)
        fp = sec.footer.paragraphs[0]
        fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = fp.add_run("Page ")
        r.font.size = Pt(8.3)
        r.font.color.rgb = MUTED
        add_field(fp, " PAGE ", "1", size=8.3, color=MUTED)
        for r in fp.runs:
            r.font.size = Pt(8.3)
            r.font.color.rgb = MUTED

    def caption(self, caption, style="WB Table Caption"):
        p = self.para(style=style)
        add_runs(p, caption_html(caption), size=8.7 if style == "WB Table Caption" else 8.6,
                 color=INK_SOFT, code_size=7.7)
        return p

    def table(self, item):
        self.caption(item["caption"], "WB Table Caption")
        small = item.get("small", False)
        size = 8.0 if small else 8.7
        widths = item.get("widths") or [1.0 / len(item["headers"])] * len(item["headers"])
        total = sum(widths)
        wcm = [CONTENT_WIDTH_CM * w / total for w in widths]
        left_cols = set(item.get("left_cols") or [])
        headers = item["headers"]
        t = self.doc.add_table(rows=1, cols=len(headers))
        fix_table_layout(t, wcm)
        table_cell_margins(t, 38, 46, 78, 78)
        table_borders(t, color=HEX_GRID, sz=4, inside=True, top=True, bottom=True)
        hdr = t.rows[0]
        mark_header_row(hdr)
        for j, h in enumerate(headers):
            cell = hdr.cells[j]
            shade_cell(cell, HEX_INK)
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if j in left_cols else WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.line_spacing = 1.02
            add_runs(p, h, size=size, color=WHITE, bold=True, code_size=size - 1.0)
            for r in p.runs:
                r.bold = True
                r.font.color.rgb = WHITE
        for i, row in enumerate(item["rows"]):
            cells = t.add_row().cells
            cant_split(t.rows[-1])
            for j, val in enumerate(row):
                cell = cells[j]
                if i % 2 == 1:
                    shade_cell(cell, HEX_ROW)
                cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
                p = cell.paragraphs[0]
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT if j in left_cols else WD_ALIGN_PARAGRAPH.CENTER
                p.paragraph_format.space_after = Pt(0)
                p.paragraph_format.space_before = Pt(0)
                p.paragraph_format.line_spacing = 1.05
                add_runs(p, str(val), size=size, color=INK, code_size=size - 1.0)
        self.spacer(8)
        return t

    def figure(self, item):
        path = (HERE / item["path"]).resolve()
        if not path.exists():
            raise FileNotFoundError(path)
        from PIL import Image as PILImage
        with PILImage.open(path) as im:
            iw, ih = im.size
        width_cm = 15.95
        max_h_cm = 19.8
        height_cm = width_cm * ih / iw
        if height_cm > max_h_cm:
            width_cm = width_cm * max_h_cm / height_cm
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.keep_with_next = True
        run = p.add_run()
        run.add_picture(str(path), width=Cm(width_cm))
        cap = self.para(style="WB Figure Caption")
        add_runs(cap, caption_html(item["caption"]), size=8.5, color=INK_SOFT, code_size=7.6)

    def code_block(self, item):
        cap = item.get("caption")
        first_line = item["text"].split("\n", 1)[0]
        nlines = len(item["text"].split("\n"))
        if cap and not first_line.startswith("Algorithm "):
            p = self.para(style="WB Code Caption")
            if nlines > 24:
                p.paragraph_format.keep_with_next = False
            add_runs(p, caption_html(cap), size=8.6, color=INK_SOFT, code_size=7.7)
        p = self.doc.add_paragraph(style="WB Code")
        if nlines <= 24:
            p.paragraph_format.keep_together = True
        shade_paragraph(p)
        lines = item["text"].split("\n")
        run = p.add_run()
        for idx, line in enumerate(lines):
            if idx:
                run.add_break()
            run.add_text(line)
        set_run_font(run, MONO_FONT)
        run.font.size = Pt(7.5)
        run.font.color.rgb = CODE_INK
        self.spacer(6)

    def h1(self, item):
        key, label, title, lede = item["key"], item.get("label"), item["title"], item.get("lede")
        pbreak = not self.first_main
        if label:
            lp = self.para(label, style="WB Chapter Label")
            if pbreak:
                lp.paragraph_format.page_break_before = True
            hp = self.doc.add_paragraph(title, style="Heading 1")
        else:
            hp = self.doc.add_paragraph(title, style="Heading 1")
            if pbreak:
                hp.paragraph_format.page_break_before = True
        if lede:
            lp = self.para(style="WB Lede")
            add_runs(lp, lede, size=11, color=INK_SOFT, code_size=9.6)
        self.first_main = False

    def block(self, item):
        t = item["type"]
        if t == "h1":
            self.h1(item)
        elif t == "h2":
            self.doc.add_paragraph(item["title"], style="Heading 2")
        elif t == "p":
            style = "WB Ref" if item.get("cls") == "ref" else "WB Body"
            p = self.para(style=style)
            add_runs(p, item["text"], code_size=9.0 if style == "WB Body" else 8.9)
        elif t == "bullets":
            for x in item["items"]:
                p = self.para(style="WB Bullet")
                p.add_run("•  ")
                add_runs(p, x, code_size=9.0)
        elif t == "numbered":
            for idx, x in enumerate(item["items"]):
                p = self.para(style="WB Bullet")
                p.add_run(f"{idx + 1}.  ")
                add_runs(p, x, code_size=9.0)
        elif t == "table":
            self.table(item)
        elif t == "figure":
            self.figure(item)
        elif t == "code":
            self.code_block(item)
        elif t == "callout":
            p = self.para(style="WB Body")
            shade_paragraph(p, fill="EEF4F2", border="C9DAD5", left_twips=140, right_twips=140)
            r = p.add_run(item["title"] + "  ")
            r.bold = True
            r.font.color.rgb = TEAL
            add_runs(p, item["text"], size=9.4, code_size=8.6)
            self.spacer(6)
        elif t == "pagebreak":
            self.page_break()
        else:
            raise ValueError(t)

    # ---- assemble ----------------------------------------------------------
    def build(self, items):
        self.configure_front_section()
        self.cover()
        self.page_break()
        self.certificate()
        self.page_break()
        self.declaration()
        self.page_break()
        self.acknowledgement()
        self.page_break()
        self.abstract()
        self.page_break()
        self.toc()

        sec2 = self.doc.add_section(WD_SECTION.NEW_PAGE)
        self.configure_main_section(sec2)
        for item in items:
            self.block(item)

        normalize_document(self.doc)
        self.doc.save(str(OUT))
        return OUT


def main():
    items = build_content()
    b = Builder()
    out = b.build(items)
    print(f"Wrote {out.name}: {len(b.doc.paragraphs)} paragraphs, {len(b.doc.tables)} tables, "
          f"{len(b.doc.inline_shapes)} images, {len(b.doc.sections)} sections")


if __name__ == "__main__":
    main()
