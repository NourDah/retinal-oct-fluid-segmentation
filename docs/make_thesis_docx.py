"""Render the thesis chapters to a .docx formatted to the FEBA manual.

WHY A GENERATOR RATHER THAN A HAND-FORMATTED FILE
-------------------------------------------------
Two reasons, both learned on this project. The protocol document is generated,
and that is the only reason its five revisions and three factual corrections
could be made without the Word file drifting from the live text. And the
results in Chapter IV are not final until H5 lands, so a thesis that has to be
re-typed each time a figure changes will eventually disagree with the results
files it reports. The chapters are written as plain text; this builds the
document.

FORMATTING, FROM THE MANUAL
---------------------------
Lebanese University, Faculty of Economics and Business Administration thesis
manual (Chidiac El Hajj, 2020): Times New Roman 12, line spacing 1.5, A4 with
2.54 cm margins, justified body text, a new page per chapter, page numbers
bottom-centre, footnotes at 10, and international decimal numbering for
headings (1-, 1-1-, 1-1-1-).

Rather than trust a style sheet inherited from another document, every
paragraph carries its own font, size, spacing and justification. It is verbose
in the XML and it means the output looks the same wherever it is opened, which
matters when the file is going to a jury rather than back to me.

MARKUP THE CHAPTERS ARE WRITTEN IN
----------------------------------
    # Chapter I -- Introduction      chapter title, starts a new page
    ## 1-1- Section                  Heading 1
    ### 1-1-1- Subsection            Heading 2
    plain lines                      justified body paragraph
    - item                           bullet
    1. item                          numbered
    | a | b |                        pipe table, first row is the header
    [FIG fig-data-lineage.svg | Caption text]   figure placeholder + caption
    > quoted line                    indented quotation, no quotation marks
    **bold**  *italic*  `code`       inline

Usage:
    python docs/make_thesis_docx.py                      # all chapters
    python docs/make_thesis_docx.py --chapters 1 2       # a subset
"""
from __future__ import annotations

import argparse
import re
import sys
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

SOURCE_DIR = Path("docs/thesis")
OUT = Path(r"C:/Users/Lenovo/Desktop/M2 thesis/OCT Thesis - chapters I-III.docx")

# A4 = 11906 x 16838 twentieths of a point; 2.54 cm = 1440.
PAGE = ('<w:pgSz w:w="11906" w:h="16838"/>'
        '<w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440"'
        ' w:header="720" w:footer="720" w:gutter="0"/>')
FONT = '<w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/>'
SIZE = '<w:sz w:val="24"/><w:szCs w:val="24"/>'          # half-points: 24 = 12 pt
LINE = '<w:spacing w:line="360" w:lineRule="auto" w:after="120"/>'   # 360 = 1.5
JUSTIFY = '<w:jc w:val="both"/>'

RE_INLINE = re.compile(r"(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`)")


def runs(text: str, *, bold=False, italic=False, size=None) -> str:
    """Inline markup to Word runs, carrying the manual's font explicitly."""
    out = []
    for part in RE_INLINE.split(text):
        if not part:
            continue
        props, body = [FONT, size or SIZE], part
        if part.startswith("**") and part.endswith("**"):
            props.append("<w:b/>")
            body = part[2:-2]
        elif part.startswith("*") and part.endswith("*"):
            props.append("<w:i/>")
            body = part[1:-1]
        elif part.startswith("`") and part.endswith("`"):
            props = [
                '<w:rFonts w:ascii="Consolas" w:hAnsi="Consolas"/>',
                '<w:sz w:val="22"/><w:szCs w:val="22"/>']
            body = part[1:-1]
        if bold and "<w:b/>" not in props:
            props.append("<w:b/>")
        if italic:
            props.append("<w:i/>")
        out.append(f'<w:r><w:rPr>{"".join(props)}</w:rPr>'
                   f'<w:t xml:space="preserve">{escape(body)}</w:t></w:r>')
    return "".join(out)


def body(text: str, *, first=False) -> str:
    """A justified body paragraph at 1.5 spacing."""
    indent = "" if first else '<w:ind w:firstLine="454"/>'   # 0.8 cm
    return (f"<w:p><w:pPr>{LINE}{JUSTIFY}{indent}</w:pPr>{runs(text)}</w:p>")


def heading(text: str, level: int, *, page_break=False) -> str:
    sizes = {0: '<w:sz w:val="32"/><w:szCs w:val="32"/>',      # 16 pt, chapter
             1: '<w:sz w:val="28"/><w:szCs w:val="28"/>',      # 14 pt
             2: '<w:sz w:val="26"/><w:szCs w:val="26"/>'}      # 13 pt
    before = '<w:pageBreakBefore/>' if page_break else ""
    keep = '<w:keepNext/><w:spacing w:before="240" w:after="160" w:line="360" w:lineRule="auto"/>'
    outline = f'<w:outlineLvl w:val="{level}"/>'
    return (f"<w:p><w:pPr>{before}{keep}{outline}</w:pPr>"
            f"{runs(text, bold=True, size=sizes[level])}</w:p>")


def bullet(text: str, numbered=False) -> str:
    num = 2 if numbered else 1
    return (f'<w:p><w:pPr><w:numPr><w:ilvl w:val="0"/><w:numId w:val="{num}"/></w:numPr>'
            f"{LINE}{JUSTIFY}</w:pPr>{runs(text)}</w:p>")


def quote(text: str) -> str:
    return (f'<w:p><w:pPr><w:ind w:left="720" w:right="720"/>'
            f'<w:spacing w:line="360" w:lineRule="auto" w:after="160"/>'
            f"</w:pPr>{runs(text, italic=True)}</w:p>")


def table(rows: list[list[str]]) -> str:
    width = 9026 // max(len(rows[0]), 1)
    grid = "".join(f'<w:gridCol w:w="{width}"/>' for _ in rows[0])
    out = []
    for index, row in enumerate(rows):
        cells = []
        for cell in row:
            shade = ('<w:shd w:val="clear" w:color="auto" w:fill="F2F2F2"/>'
                     if index == 0 else "")
            para = (f'<w:p><w:pPr><w:spacing w:line="276" w:lineRule="auto"/></w:pPr>'
                    f"{runs(cell, bold=(index == 0))}</w:p>")
            cells.append(f'<w:tc><w:tcPr><w:tcW w:w="{width}" w:type="dxa"/>'
                         f"{shade}</w:tcPr>{para}</w:tc>")
        header = "<w:trPr><w:tblHeader/></w:trPr>" if index == 0 else ""
        out.append(f"<w:tr>{header}{''.join(cells)}</w:tr>")
    return ('<w:tbl><w:tblPr><w:tblStyle w:val="TableGrid"/>'
            '<w:tblW w:w="0" w:type="auto"/><w:tblLayout w:type="fixed"/></w:tblPr>'
            f"<w:tblGrid>{grid}</w:tblGrid>{''.join(out)}</w:tbl>"
            '<w:p><w:pPr><w:spacing w:after="120"/></w:pPr></w:p>')


def figure(name: str, caption: str) -> str:
    """A placeholder plus its caption.

    The SVGs are inserted in Word with Insert > Pictures, which keeps them as
    vectors. Embedding them here would mean converting to a raster and losing
    that, so the document marks the position and names the file instead.
    """
    marker = (f'<w:p><w:pPr><w:jc w:val="center"/><w:pBdr>'
              f'<w:top w:val="single" w:sz="6" w:space="4" w:color="BFBFBF"/>'
              f'<w:bottom w:val="single" w:sz="6" w:space="4" w:color="BFBFBF"/>'
              f'</w:pBdr><w:spacing w:before="200" w:after="80"/></w:pPr>'
              f'{runs(f"[ insert figures/{name} here -- Insert > Pictures ]", italic=True)}</w:p>')
    label = (f'<w:p><w:pPr><w:jc w:val="center"/><w:spacing w:after="240"/></w:pPr>'
             f'<w:r><w:rPr>{FONT}<w:sz w:val="20"/><w:szCs w:val="20"/><w:i/></w:rPr>'
             f'<w:t xml:space="preserve">{escape(caption)}</w:t></w:r></w:p>')
    return marker + label


def render(text: str) -> str:
    """One chapter source file to Word XML."""
    out, rows, paragraph_open = [], [], False

    def flush_table():
        nonlocal rows
        if rows:
            out.append(table(rows))
            rows = []

    first_after_heading = True
    for raw in text.splitlines():
        line = raw.rstrip()
        if line.startswith("|"):
            cells = [c.strip() for c in line.strip("|").split("|")]
            if all(set(c) <= set("-: ") for c in cells):      # separator row
                continue
            rows.append(cells)
            continue
        flush_table()
        if not line:
            continue
        if line.startswith("# "):
            out.append(heading(line[2:], 0, page_break=bool(out)))
            first_after_heading = True
        elif line.startswith("### "):
            out.append(heading(line[4:], 2))
            first_after_heading = True
        elif line.startswith("## "):
            out.append(heading(line[3:], 1))
            first_after_heading = True
        elif line.startswith("[FIG "):
            name, _, caption = line[5:].rstrip("]").partition("|")
            out.append(figure(name.strip(), caption.strip()))
        elif line.startswith("> "):
            out.append(quote(line[2:]))
        elif line.startswith("- "):
            out.append(bullet(line[2:]))
        elif re.match(r"^\d+\. ", line):
            out.append(bullet(line.split(". ", 1)[1], numbered=True))
        else:
            out.append(body(line, first=first_after_heading))
            first_after_heading = False
    flush_table()
    return "".join(out)


def footer_part() -> str:
    """Page number, bottom-centre, as the manual requires."""
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<w:ftr xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            '<w:p><w:pPr><w:jc w:val="center"/></w:pPr>'
            f'<w:r><w:rPr>{FONT}{SIZE}</w:rPr>'
            '<w:fldChar w:fldCharType="begin"/></w:r>'
            f'<w:r><w:rPr>{FONT}{SIZE}</w:rPr>'
            '<w:instrText xml:space="preserve"> PAGE </w:instrText></w:r>'
            f'<w:r><w:rPr>{FONT}{SIZE}</w:rPr>'
            '<w:fldChar w:fldCharType="end"/></w:r></w:p></w:ftr>')


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                  formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src", type=Path, default=SOURCE_DIR)
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--chapters", nargs="*", default=None,
                    help="Chapter numbers to include; default all found.")
    ap.add_argument("--shell", type=Path,
                    default=Path(r"C:/Users/Lenovo/Desktop/M2 thesis/OCT Segmentation Thesis Protocol.docx"),
                    help="A valid .docx whose styles, numbering and theme are reused.")
    args = ap.parse_args()

    files = sorted(args.src.glob("ch*.md"))
    if args.chapters:
        wanted = {f"ch{n}.md" for n in args.chapters}
        files = [f for f in files if f.name in wanted]
    if not files:
        raise SystemExit(f"No chapter sources in {args.src}.")

    blocks, words = [], 0
    for f in files:
        text = f.read_text(encoding="utf-8")
        words += len(re.sub(r"[#>|*`\[\]-]", " ", text).split())
        blocks.append(render(text))

    document = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
                'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
                f'<w:body>{"".join(blocks)}'
                f'<w:sectPr><w:footerReference w:type="default" r:id="rIdFooter"/>'
                f'{PAGE}<w:cols w:space="720"/></w:sectPr>'
                "</w:body></w:document>")

    source = zipfile.ZipFile(args.shell)
    names = source.namelist()
    with zipfile.ZipFile(args.out, "w", zipfile.ZIP_DEFLATED) as out:
        for name in names:
            if name == "word/document.xml":
                out.writestr(name, document.encode("utf-8"))
            elif name == "[Content_Types].xml":
                types = source.read(name).decode("utf-8")
                if "footer+xml" not in types:
                    types = types.replace(
                        "</Types>",
                        '<Override PartName="/word/footer1.xml" ContentType='
                        '"application/vnd.openxmlformats-officedocument'
                        '.wordprocessingml.footer+xml"/></Types>')
                out.writestr(name, types)
            elif name == "word/_rels/document.xml.rels":
                rels = source.read(name).decode("utf-8")
                rels = rels.replace(
                    "</Relationships>",
                    '<Relationship Id="rIdFooter" Type="http://schemas.openxmlformats'
                    '.org/officeDocument/2006/relationships/footer" '
                    'Target="footer1.xml"/></Relationships>')
                out.writestr(name, rels)
            else:
                out.writestr(name, source.read(name))
        out.writestr("word/footer1.xml", footer_part().encode("utf-8"))

    rendered = len(re.sub(r"<[^>]+>", " ", document).split())
    # A page of Times New Roman 12 at 1.5 spacing in these margins holds
    # roughly 350 words, which is the figure the manual's 75-100 pages implies.
    print(f"Wrote {args.out.name}")
    print(f"  {len(files)} chapter(s), ~{rendered} words, "
          f"~{rendered / 350:.0f} pages at 350 words/page")
    print(f"  {document.count('<w:tbl>')} table(s), "
          f"{document.count('insert figures/')} figure placeholder(s), "
          f"{args.out.stat().st_size:,} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
