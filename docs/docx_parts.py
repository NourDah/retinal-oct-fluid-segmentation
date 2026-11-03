"""The parts of the .docx that are not body text: styles, images and fields.

Kept apart from `make_thesis_docx.py` so that the chapter renderer there stays
about chapters. Four things live here.

STYLES. Word's own cross-reference machinery works on paragraph styles, so the
lists of tables and figures are built by naming two styles rather than by
hand-maintaining two lists that go stale the moment a float moves. The shell
document this build borrows its theme from carries Heading 1 to 6 and little
else, so the caption and contents styles are injected.

IMAGES. A figure is an inline drawing with an explicit extent, sized to the
text column and keeping the figure's own aspect ratio.

FIELDS. The table of contents and the two lists are Word fields, not text. A
field is computed by Word from the document as it stands, so a page number in
them cannot disagree with where the thing actually is. They are emitted with
`dirty` set, which makes Word recompute them on open; the build also updates
them directly through Word so that the file ships with its page numbers
already in place.

PAGE NUMBERING. The faculty manual wants roman numerals through the front
matter and arabic from Chapter I, which means two sections with two footers.
"""
from __future__ import annotations

import re
from xml.sax.saxutils import escape

TWIP = 635                      # English Metric Units per twentieth of a point
TEXT_WIDTH_TWIPS = 9026         # A4 less two 2.54 cm margins

FONT = ('<w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" '
        'w:cs="Times New Roman"/>')


# ---------------------------------------------------------------------------
# Styles
# ---------------------------------------------------------------------------
def _style(style_id: str, name: str, body: str, based: str = "Normal") -> str:
    return (f'<w:style w:type="paragraph" w:styleId="{style_id}">'
            f'<w:name w:val="{name}"/><w:basedOn w:val="{based}"/>'
            f'<w:qFormat/>{body}</w:style>')


CAPTION_RUN = (f'<w:rPr>{FONT}<w:sz w:val="20"/><w:szCs w:val="20"/>'
               f'<w:i/></w:rPr>')

STYLES = "".join([
    # The two styles the lists of tables and figures are collected by. A
    # caption is 10 pt italic and centred, and keeps its float on the same
    # page as itself.
    _style("FigureCaption", "Figure Caption",
           '<w:pPr><w:keepNext/><w:jc w:val="center"/>'
           '<w:spacing w:before="80" w:after="240" w:line="240" '
           'w:lineRule="auto"/></w:pPr>' + CAPTION_RUN),
    _style("TableCaption", "Table Caption",
           '<w:pPr><w:keepNext/><w:jc w:val="left"/>'
           '<w:spacing w:before="200" w:after="80" w:line="240" '
           'w:lineRule="auto"/></w:pPr>' + CAPTION_RUN),
    # A figure's second sentence: the reading note, smaller than the body and
    # deliberately NOT a caption, so it stays out of the list of figures.
    _style("FigureNote", "Figure Note",
           '<w:pPr><w:jc w:val="center"/>'
           '<w:spacing w:before="0" w:after="240" w:line="240" '
           'w:lineRule="auto"/></w:pPr>'
           f'<w:rPr>{FONT}<w:sz w:val="18"/><w:szCs w:val="18"/></w:rPr>'),
    # A display equation sits on its own line, clear of the body spacing.
    _style("EquationLine", "Equation",
           '<w:pPr><w:spacing w:before="200" w:after="200" w:line="240" '
           'w:lineRule="auto"/></w:pPr>'
           f'<w:rPr>{FONT}<w:sz w:val="24"/></w:rPr>'),
    # Contents entries: one indent step per level, a dot leader to the number.
    _style("TOC1", "toc 1",
           '<w:pPr><w:spacing w:before="120" w:after="0"/></w:pPr>'
           f'<w:rPr>{FONT}<w:sz w:val="24"/><w:b/></w:rPr>'),
    _style("TOC2", "toc 2",
           '<w:pPr><w:spacing w:after="0"/><w:ind w:left="283"/></w:pPr>'
           f'<w:rPr>{FONT}<w:sz w:val="24"/></w:rPr>'),
    _style("TOC3", "toc 3",
           '<w:pPr><w:spacing w:after="0"/><w:ind w:left="567"/></w:pPr>'
           f'<w:rPr>{FONT}<w:sz w:val="22"/></w:rPr>'),
    _style("TOCHeading", "TOC Heading", '<w:pPr><w:spacing w:after="240"/></w:pPr>'
           f'<w:rPr>{FONT}<w:sz w:val="32"/><w:b/></w:rPr>', based="Heading1"),
])


DEFAULT_FONT = re.compile(
    r'(<w:docDefaults><w:rPrDefault><w:rPr><w:rFonts )[^/]*(/>)'
    r'<w:sz w:val="\d+"/><w:szCs w:val="\d+"/>')

DEFAULT_RUN = ('w:ascii="Times New Roman" w:eastAsia="Times New Roman" '
               'w:hAnsi="Times New Roman" w:cs="Times New Roman"')


def with_styles(styles_xml: str) -> str:
    """Add this build's styles to the shell's, and set the document's font.

    The faculty specification asks for Times New Roman as the document's
    font, not merely as a font applied run by run. The shell this build
    borrows from defaults to Calibri at 11 point, so every paragraph that
    did not carry an explicit font -- an empty spacing paragraph, anything
    added later by hand -- was Calibri. Setting the default means the
    document is Times New Roman and the explicit runs agree with it rather
    than compensating for it.
    """
    styles_xml = DEFAULT_FONT.sub(
        lambda m: (m.group(1) + DEFAULT_RUN + m.group(2)
                   + '<w:sz w:val="24"/><w:szCs w:val="24"/>'),
        styles_xml, count=1)
    if 'w:styleId="FigureCaption"' in styles_xml:
        return styles_xml
    return styles_xml.replace("</w:styles>", STYLES + "</w:styles>")


# ---------------------------------------------------------------------------
# Compatibility
# ---------------------------------------------------------------------------
COMPAT_MODE = re.compile(
    r'(<w:compatSetting w:name="compatibilityMode"[^>]*w:val=")(\d+)(")')

# Word records which layout engine a document expects. The shell this build
# borrows its theme from asks for 12 -- Word 2007 -- so every thesis built
# from it opened with "Compatibility Mode" in the title bar and the
# typographic refinements added since 2007 switched off. 15 is the current
# mode; nothing the document uses depends on the difference, but a thesis
# that announces itself as a 2007 file for no reason is a detail worth not
# having.
def modern_layout(settings_xml: str) -> str:
    """Ask Word for its current layout engine rather than the 2007 one."""
    return COMPAT_MODE.sub(lambda m: m.group(1) + "15" + m.group(3),
                           settings_xml)


# ---------------------------------------------------------------------------
# Images
# ---------------------------------------------------------------------------
def inline_image(rel_id: str, index: int, name: str,
                 px_width: int, px_height: int,
                 column_twips: int = TEXT_WIDTH_TWIPS,
                 paragraph: bool = True) -> str:
    """A figure, scaled to the given width and keeping its aspect ratio.

    `paragraph` is False for an image that belongs inside a paragraph the
    caller is building itself -- the cover-page crest, which wants its own
    centring and spacing rather than a figure's.
    """
    width = column_twips * TWIP
    height = round(width * px_height / px_width)
    safe = escape(name)
    opening = ('<w:p><w:pPr><w:keepNext/><w:jc w:val="center"/>'
               '<w:spacing w:before="240" w:after="80"/></w:pPr>'
               if paragraph else "")
    return (
        opening +
        '<w:r><w:drawing>'
        f'<wp:inline distT="0" distB="0" distL="0" distR="0">'
        f'<wp:extent cx="{width}" cy="{height}"/>'
        f'<wp:effectExtent l="0" t="0" r="0" b="0"/>'
        f'<wp:docPr id="{index}" name="{safe}" descr="{safe}"/>'
        '<wp:cNvGraphicFramePr><a:graphicFrameLocks '
        'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
        'noChangeAspect="1"/></wp:cNvGraphicFramePr>'
        '<a:graphic xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
        '<a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
        '<pic:pic xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture">'
        f'<pic:nvPicPr><pic:cNvPr id="{index}" name="{safe}"/>'
        '<pic:cNvPicPr/></pic:nvPicPr>'
        f'<pic:blipFill><a:blip r:embed="{rel_id}"/>'
        '<a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
        '<pic:spPr><a:xfrm><a:off x="0" y="0"/>'
        f'<a:ext cx="{width}" cy="{height}"/></a:xfrm>'
        '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr>'
        '</pic:pic></a:graphicData></a:graphic>'
        '</wp:inline></w:drawing></w:r>' + ("</w:p>" if paragraph else ""))


# ---------------------------------------------------------------------------
# Fields
# ---------------------------------------------------------------------------
def field_paragraph(instruction: str, placeholder: str, style: str = "") -> str:
    """A Word field, marked dirty so Word recomputes it when the file opens.

    The placeholder is what a reader sees if the field is never updated; it
    says so rather than appearing to be an empty list.
    """
    props = f'<w:pStyle w:val="{style}"/>' if style else ""
    run_props = f'<w:rPr>{FONT}<w:sz w:val="24"/></w:rPr>'
    return (f'<w:p><w:pPr>{props}<w:spacing w:after="120"/></w:pPr>'
            f'<w:r>{run_props}<w:fldChar w:fldCharType="begin" w:dirty="true"/></w:r>'
            f'<w:r>{run_props}<w:instrText xml:space="preserve"> {instruction} </w:instrText></w:r>'
            f'<w:r>{run_props}<w:fldChar w:fldCharType="separate"/></w:r>'
            f'<w:r>{run_props}<w:t xml:space="preserve">{escape(placeholder)}</w:t></w:r>'
            f'<w:r>{run_props}<w:fldChar w:fldCharType="end"/></w:r></w:p>')


UPDATE_NOTE = ("Right-click and choose Update Field if this list is not "
               "current.")

CONTENTS_FIELD = 'TOC \\o "1-3" \\h \\z \\u'
# The \t switch matches a style by the name Word DISPLAYS, not by its
# styleId. These styles display as "Table Caption" and "Figure Caption";
# naming the ids here instead gave two lists that matched nothing and printed
# a single "no entries found" line -- which reads exactly like a document
# that has no tables and no figures in it.
TABLES_FIELD = 'TOC \\h \\z \\t "Table Caption,1"'
FIGURES_FIELD = 'TOC \\h \\z \\t "Figure Caption,1"'


# ---------------------------------------------------------------------------
# Footers and sections
# ---------------------------------------------------------------------------
def footer_part(fmt: str, proof: str = "") -> str:
    """Page number, bottom-centre, in the given numbering format.

    `proof` adds a line above it. A build with fields still unfilled says so
    only on the console, which is lost the moment the file is e-mailed on;
    the warning has to travel with the file.
    """
    size = '<w:sz w:val="24"/><w:szCs w:val="24"/>'
    run = f'<w:rPr>{FONT}{size}</w:rPr>'
    small = '<w:sz w:val="18"/><w:szCs w:val="18"/>'
    mark = ""
    if proof:
        caps = f'<w:rPr>{FONT}{small}<w:b/><w:caps/></w:rPr>'
        mark = ('<w:p><w:pPr><w:jc w:val="center"/></w:pPr>'
                f'<w:r>{caps}<w:t xml:space="preserve">{proof}</w:t></w:r></w:p>')
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<w:ftr xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            f'{mark}'
            '<w:p><w:pPr><w:jc w:val="center"/></w:pPr>'
            f'<w:r>{run}<w:fldChar w:fldCharType="begin"/></w:r>'
            f'<w:r>{run}<w:instrText xml:space="preserve"> PAGE </w:instrText></w:r>'
            f'<w:r>{run}<w:fldChar w:fldCharType="end"/></w:r></w:p></w:ftr>')


def section_properties(page: str, footer_rel: str, fmt: str,
                       restart: bool = False) -> str:
    """A section's page set-up, its footer, and how its pages are numbered."""
    start = ' w:start="1"' if restart else ""
    return (f'<w:sectPr><w:footerReference w:type="default" r:id="{footer_rel}"/>'
            f'{page}<w:pgNumType w:fmt="{fmt}"{start}/>'
            f'<w:cols w:space="720"/></w:sectPr>')
