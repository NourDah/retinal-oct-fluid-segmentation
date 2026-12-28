"""Render the journal manuscript to a .docx for review and submission.

WHY A SECOND BUILDER
--------------------
`make_thesis_docx.py` is formatted to the faculty manual: 1.5 spacing,
justified text, a first-line indent, roman front matter and arabic body. A
manuscript under review wants none of that. It wants double spacing so a
reviewer can write between the lines, left-aligned text so the word spacing
does not lie about where a line breaks, and one continuous page numbering.
Line numbers are available behind ``--line-numbers`` and are off by default:
SPIE does not ask for them, and they clutter a copy meant to be read. Overriding six globals in the
thesis builder would have produced a file whose format depended on which
build ran last, so the manuscript gets its own renderer and the two share
only the parts that are genuinely shared: the OOXML helpers in `docx_parts`
and the figure rasteriser in `figures_png`.

MARKUP, WHICH IS THE PAPER'S OWN MARKDOWN
-----------------------------------------
    # Title                              title block, centred
    **Author**^a^ and **Author**^a,\\*^   authors, centred
    ## 1 Introduction                     Heading 1
    ### 2.1 Data                          Heading 2
    | a | b |                             pipe table, first row the header
    **Table 1** caption                   table caption
    **Fig. 1** `figures/x.svg` - caption  the figure, rasterised, and caption
    ^1^  ^2,3^                            superscript citation markers
    1. item     - item                    numbered and bulleted lists
    ---                                   section rule, dropped
    **bold**  *italic*  `code`            inline

The references are a numbered list in the source and are rendered as hanging
paragraphs rather than as an auto-numbered list, so that the numbers stay the
ones the superscripts in the text point at.

Usage:
    .venv/Scripts/python.exe docs/make_paper_docx.py
"""
from __future__ import annotations

import argparse
import datetime
import re
import sys
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

sys.path.insert(0, str(Path(__file__).resolve().parent))
import docx_parts as parts                                  # noqa: E402
import figures_png                                          # noqa: E402

SOURCE = Path("docs/paper/jmi_evaluation_design.md")
OUT = Path("docs/paper/JMI manuscript - draft 3.docx")
SHELL = Path(r"C:/Users/Lenovo/Desktop/M2 thesis/"
             r"OCT Segmentation Thesis Protocol.docx")
PNG_DIR = Path("figures/png")

FONT = parts.FONT
SIZE = '<w:sz w:val="24"/><w:szCs w:val="24"/>'           # 12 pt
SMALL = '<w:sz w:val="20"/><w:szCs w:val="20"/>'          # 10 pt, tables
DOUBLE = '<w:spacing w:line="480" w:lineRule="auto" w:after="0"/>'
SINGLE = '<w:spacing w:line="240" w:lineRule="auto" w:after="60"/>'
LETTER = '<w:spacing w:line="276" w:lineRule="auto" w:after="160"/>'
LEFT = '<w:jc w:val="left"/>'
CENTRE = '<w:jc w:val="center"/>'

# A4, 2.54 cm margins. The manuscript numbers its lines so a reviewer can say
# which one; a letter does not, and a letter that is going to be signed is not
# double-spaced either.
PAGE_BASE = ('<w:pgSz w:w="11906" w:h="16838"/>'
             '<w:pgMar w:top="1440" w:right="1440" w:bottom="1440" '
             'w:left="1440" w:header="720" w:footer="720" w:gutter="0"/>')
LINE_NUMBERS = ('<w:lnNumType w:countBy="1" w:restart="continuous" '
                'w:distance="360"/>')

# Set by main() from --style; the renderer reads them.
PAGE = PAGE_BASE + LINE_NUMBERS
PARA = DOUBLE

RE_INLINE = re.compile(r"(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`|\^[^\^]+\^)")

# A bracketed field the authors still have to fill: an e-mail address, the
# repository URL, the institutional determination. Matched on the opening
# capital and a reasonable length so that an ordinary bracketed aside is not
# mistaken for one. A reference's trailing "[doi: ...]" looks exactly like
# one and is not, so it is excluded by name -- as is ref 21's "[preprint doi:
# ...]", which the reference audit of 16 November 2026 introduced and which
# the narrower pattern counted as an unfilled field.
OPEN_FIELD = re.compile(r"\*?\[(?!(?:preprint )?doi: )[A-Za-z][^\]]{4,}\]\*?")

# A working note addressed to ourselves, which must not reach the journal.
#
# This used to match one exact sentence in the manuscript's title block,
# "*Target: ... removed before submission.*". That sentence was edited away
# months ago, so the pattern had quietly become dead code -- and meanwhile
# the cover letter grew a note of its own ("Draft for the supervisor's
# approval ... Not to be sent until ...") that the narrow pattern did not
# match. The letter is the first thing the editor-in-chief reads, and
# --submission was rendering that note straight into it.
#
# So the pattern is now structural rather than literal: a leading italic
# paragraph, possibly wrapped over several lines, that says of itself that
# it is internal. Any document in the bundle can carry one.
WORKING_NOTE = re.compile(
    r"(?ms)^\*(?=[^*]*?(?:before submission|not to be sent"
    r"|for the supervisor's approval|internal))[^*]+?\*\s*")

IMAGES: list = []            # (relationship id, png path)


def doc_properties(part: str, title: str, authors: str =
                   "Nour Moustapha Daher; Ali El Moussaoui") -> bytes:
    """A fresh docProps part, so the shell's identity does not travel.

    `title` is read from the manuscript's own H1 rather than restated, so
    the two cannot drift apart. app.xml is written minimal: Word recomputes
    the page and word counts on open, and a stale count is worse than none.
    """
    t, a = escape(title), escape(authors)
    if part == "docProps/core.xml":
        now = datetime.date.today().isoformat() + "T00:00:00Z"
        return (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/'
            'package/2006/metadata/core-properties" '
            'xmlns:dc="http://purl.org/dc/elements/1.1/" '
            'xmlns:dcterms="http://purl.org/dc/terms/" '
            'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'
            f"<dc:title>{t}</dc:title>"
            f"<dc:creator>{a}</dc:creator>"
            f"<cp:lastModifiedBy>{a}</cp:lastModifiedBy>"
            "<cp:revision>1</cp:revision>"
            f'<dcterms:created xsi:type="dcterms:W3CDTF">{now}'
            "</dcterms:created>"
            f'<dcterms:modified xsi:type="dcterms:W3CDTF">{now}'
            "</dcterms:modified>"
            "</cp:coreProperties>").encode("utf-8")
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Properties xmlns="http://schemas.openxmlformats.org/'
        'officeDocument/2006/extended-properties" '
        'xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/'
        'docPropsVTypes">'
        "<Template>Normal</Template>"
        "<Application>Microsoft Office Word</Application>"
        "<DocSecurity>0</DocSecurity>"
        "<ScaleCrop>false</ScaleCrop>"
        '<TitlesOfParts><vt:vector size="1" baseType="lpstr">'
        f"<vt:lpstr>{t}</vt:lpstr></vt:vector></TitlesOfParts>"
        "<Company></Company>"
        "<LinksUpToDate>false</LinksUpToDate>"
        "<SharedDoc>false</SharedDoc>"
        "<HyperlinksChanged>false</HyperlinksChanged>"
        "<AppVersion>16.0000</AppVersion>"
        "</Properties>").encode("utf-8")


# ---------------------------------------------------------------------------
# Runs and paragraphs
# ---------------------------------------------------------------------------
def runs(text: str, *, bold=False, italic=False, size=None) -> str:
    """Inline markup to Word runs, each carrying its own font and size.

    Emphasis recurses into its own content, because the manuscript nests it:
    the figure-files note is one italic sentence with two code spans inside
    it, and a single pass over that line emitted the backticks as text.
    """
    out = []
    for part in RE_INLINE.split(text):
        if not part:
            continue
        if part.startswith("**") and part.endswith("**"):
            out.append(runs(part[2:-2], bold=True, italic=italic, size=size))
            continue
        if part.startswith("*") and part.endswith("*") and not part.startswith("^"):
            out.append(runs(part[1:-1], bold=bold, italic=True, size=size))
            continue
        props, content = [FONT, size or SIZE], part
        if part.startswith("^") and part.endswith("^"):
            # A citation marker, an affiliation letter, or the correspondence
            # asterisk. The backslash that escapes it in Markdown is not
            # wanted in Word.
            props.append('<w:vertAlign w:val="superscript"/>')
            content = part[1:-1].replace("\\", "")
        elif part.startswith("`") and part.endswith("`"):
            props = ['<w:rFonts w:ascii="Consolas" w:hAnsi="Consolas"/>',
                     '<w:sz w:val="20"/><w:szCs w:val="20"/>']
            content = part[1:-1]
        if bold and "<w:b/>" not in props:
            props.append("<w:b/>")
        if italic and "<w:i/>" not in props:
            props.append("<w:i/>")
        out.append(f'<w:r><w:rPr>{"".join(props)}</w:rPr>'
                   f'<w:t xml:space="preserve">{escape(content)}</w:t></w:r>')
    return "".join(out)


def body(text: str) -> str:
    return f"<w:p><w:pPr>{PARA}{LEFT}</w:pPr>{runs(text)}</w:p>"


def centred(text: str, *, bold=False, italic=False, size=None,
            after: int = 120) -> str:
    spacing = f'<w:spacing w:line="276" w:lineRule="auto" w:after="{after}"/>'
    return (f"<w:p><w:pPr>{spacing}{CENTRE}</w:pPr>"
            f"{runs(text, bold=bold, italic=italic, size=size)}</w:p>")


def heading(text: str, level: int) -> str:
    size = {1: '<w:sz w:val="26"/><w:szCs w:val="26"/>',       # 13 pt
            2: '<w:sz w:val="24"/><w:szCs w:val="24"/>'}[level]
    return (f'<w:p><w:pPr><w:pStyle w:val="Heading{level}"/><w:keepNext/>'
            f'<w:spacing w:before="280" w:after="120" w:line="276" '
            f'w:lineRule="auto"/><w:outlineLvl w:val="{level - 1}"/>'
            f"{LEFT}</w:pPr>{runs(text, bold=True, size=size)}</w:p>")


def listed(text: str, numbered: bool) -> str:
    num = 2 if numbered else 1
    return (f'<w:p><w:pPr><w:numPr><w:ilvl w:val="0"/>'
            f'<w:numId w:val="{num}"/></w:numPr>{PARA}{LEFT}'
            f"</w:pPr>{runs(text)}</w:p>")


def hanging(text: str) -> str:
    """A reference: its number kept, the wrap indented under it."""
    return (f'<w:p><w:pPr><w:ind w:left="454" w:hanging="454"/>'
            f'<w:spacing w:line="360" w:lineRule="auto" w:after="80"/>'
            f"{LEFT}</w:pPr>{runs(text)}</w:p>")


def quote(text: str) -> str:
    """An indented quotation, no quotation marks added."""
    return (f'<w:p><w:pPr><w:ind w:left="567" w:right="567"/>'
            f'<w:spacing w:line="276" w:lineRule="auto" w:after="120"/>'
            f"{LEFT}</w:pPr>{runs(text, italic=True)}</w:p>")


def caption(text: str, style: str) -> str:
    """A table or figure caption, in the style its list is collected by."""
    return (f'<w:p><w:pPr><w:pStyle w:val="{style}"/><w:keepNext/>'
            f'<w:spacing w:before="160" w:after="80" w:line="276" '
            f'w:lineRule="auto"/>{LEFT}</w:pPr>'
            f"{runs(text, size=SMALL)}</w:p>")


def table(rows: list[list[str]]) -> str:
    width = 9026 // max(len(rows[0]), 1)
    grid = "".join(f'<w:gridCol w:w="{width}"/>' for _ in rows[0])
    out = []
    for index, row in enumerate(rows):
        cells = []
        for cell in row:
            # The header row was shaded. JMI does not allow it: "Do not use
            # shading in tables." Bold alone marks the header, which is also
            # what the journal asks for, colour being dropped in typesetting.
            para = (f'<w:p><w:pPr>{SINGLE}{LEFT}</w:pPr>'
                    f"{runs(cell, bold=(index == 0), size=SMALL)}</w:p>")
            cells.append(f'<w:tc><w:tcPr><w:tcW w:w="{width}" w:type="dxa"/>'
                         f"</w:tcPr>{para}</w:tc>")
        header = "<w:trPr><w:tblHeader/></w:trPr>" if index == 0 else ""
        out.append(f"<w:tr>{header}{''.join(cells)}</w:tr>")
    return ('<w:tbl><w:tblPr><w:tblStyle w:val="TableGrid"/>'
            '<w:tblW w:w="0" w:type="auto"/>'
            '<w:tblLayout w:type="fixed"/></w:tblPr>'
            f"<w:tblGrid>{grid}</w:tblGrid>{''.join(out)}</w:tbl>"
            f'<w:p><w:pPr><w:spacing w:after="120"/></w:pPr></w:p>')


def figure(svg: Path) -> str:
    """The figure itself, rasterised and sized to the text column."""
    if not svg.exists():
        return caption(f"[missing figure file: {svg}]", "FigureCaption")
    png, width, height = figures_png.render(svg, PNG_DIR)
    rel = f"rIdPaperImg{len(IMAGES) + 1}"
    IMAGES.append((rel, png))
    return parts.inline_image(rel, len(IMAGES) + 100, svg.stem, width, height)


# ---------------------------------------------------------------------------
# The document
# ---------------------------------------------------------------------------
RE_FIG = re.compile(r"^\*\*(Fig\. \d+)\*\* `([^`]+)`\s*(?:\u2014|-)\s*(.*)$")
RE_TABLE_CAP = re.compile(r"^\*\*(Table \d+)\*\*\s+(.*)$")
RE_REF = re.compile(r"^(\d+)\. (.+)$")


def fold(text: str) -> str:
    """Join hard-wrapped lines so that one paragraph is one line.

    The manuscript is written one paragraph to a line. The letters beside it
    are hard wrapped at 78 columns, which is pleasant to edit and which this
    renderer would otherwise turn into a column of one-line paragraphs -- and
    worse, would split a **bold** span across two of them, leaving the
    asterisks visible in the Word file. Six of them, the first time.

    Structural lines never join: headings, table rows, list items, captions,
    figure lines and rules. A quotation joins to the quotation above it, and a
    bare ">" opens a new paragraph inside it.
    """
    out: list[str] = []
    for raw in text.split("\n"):
        line = raw.rstrip()
        if not line:
            out.append("")
            continue
        s = line.lstrip()

        if s.startswith(">"):
            content = s[1:].lstrip()
            if out and out[-1].startswith("> ") and content:
                out[-1] = out[-1] + " " + content
            else:
                out.append("> " + content)
            continue

        structural = (s.startswith(("#", "|", "- ", "**Table ", "**Fig. "))
                      or s == "---"
                      or re.match(r"^\d+\. ", s) is not None)
        joinable = (out and out[-1]
                    and not structural
                    and not out[-1].startswith(("#", "|", "> "))
                    and out[-1] != "---")
        if joinable:
            out[-1] = out[-1] + " " + s
        else:
            out.append(s)
    return "\n".join(out)


def render(text: str, *, title_block: bool = True) -> list[str]:
    blocks: list[str] = []
    lines = text.split("\n")
    i, n = 0, len(lines)
    in_title = title_block
    in_references = False

    while i < n:
        line = lines[i].rstrip()
        i += 1

        if not line or line == "---":
            continue

        # ------------------------------------------------ the title block
        if line.startswith("# "):
            blocks.append(centred(line[2:], bold=True,
                                  size='<w:sz w:val="30"/><w:szCs w:val="30"/>',
                                  after=240))
            continue
        if in_title and not line.startswith("## "):
            italic = line.startswith("*") and line.endswith("*")
            blocks.append(centred(line.strip("*") if italic else line,
                                  italic=italic))
            continue

        # ----------------------------------------------------- headings
        if line.startswith("### "):
            in_title = False
            blocks.append(heading(line[4:], 2))
            continue
        if line.startswith("## "):
            in_title = False
            title = line[3:]
            in_references = title == "References"
            blocks.append(heading(title, 1))
            continue

        if line.startswith("> "):
            blocks.append(quote(line[2:]))
            continue

        # ------------------------------------------- tables and figures
        m = RE_FIG.match(line)
        if m:
            blocks.append(figure(Path(m.group(2))))
            blocks.append(caption(f"**{m.group(1)}** {m.group(3)}",
                                  "FigureCaption"))
            continue

        m = RE_TABLE_CAP.match(line)
        if m:
            blocks.append(caption(f"**{m.group(1)}** {m.group(2)}",
                                  "TableCaption"))
            continue

        if line.startswith("|"):
            rows = []
            i -= 1
            while i < n and lines[i].startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(set(c) <= set("-: ") for c in cells):
                    rows.append(cells)
                i += 1
            blocks.append(table(rows))
            continue

        # ------------------------------------------------------- lists
        if in_references:
            m = RE_REF.match(line)
            if m:
                blocks.append(hanging(line))
                continue
        if re.match(r"^\d+\. ", line):
            blocks.append(listed(re.sub(r"^\d+\. ", "", line), True))
            continue
        if line.startswith("- "):
            blocks.append(listed(line[2:], False))
            continue

        blocks.append(body(line))

    return blocks


DOCUMENT_NS = (
    '<w:document '
    'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
    'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
    'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" '
    'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
    'xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture">')


def main() -> int:
    ap = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src", type=Path, default=SOURCE)
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--shell", type=Path, default=SHELL,
                    help="A valid .docx whose styles and theme are reused.")
    ap.add_argument("--style", choices=("manuscript", "letter"),
                    default="manuscript",
                    help="manuscript: double-spaced with numbered lines, "
                         "for review. letter: single-spaced, unnumbered, "
                         "for a document that will be printed and signed.")
    ap.add_argument("--submission", action="store_true",
                    help="Build the copy that goes to the journal: drop "
                         "the working note in the title block, and refuse to "
                         "build at all while any bracketed field is still "
                         "unfilled. Without it the build is a reading copy "
                         "and merely counts them.")
    ap.add_argument("--allow-open-fields", action="store_true",
                    help="Build the submission layout while bracketed "
                         "fields are still unfilled, leaving them visible. "
                         "For showing a co-author what the submitted PDF "
                         "will look like; never for the file that is "
                         "actually uploaded.")
    ap.add_argument("--line-numbers", action="store_true",
                    help="Number every line down the margin. Useful when a "
                         "reader is going to cite line numbers back at you; "
                         "off by default, because SPIE does not ask for it "
                         "and it is noise on a reading copy.")
    args = ap.parse_args()

    global PAGE, PARA
    if args.style == "letter":
        PAGE, PARA = PAGE_BASE, LETTER
    elif args.submission:
        # What JMI actually asks for, which is not what a reading copy wants:
        # "Type manuscript single-spaced in a single column" and "Page numbers
        # and line numbers must be included". The review copy stays
        # double-spaced and unnumbered because a supervisor marks it up.
        PAGE, PARA = PAGE_BASE + LINE_NUMBERS, SINGLE
    elif not args.line_numbers:
        PAGE = PAGE_BASE

    if not args.src.exists():
        raise SystemExit(f"no manuscript at {args.src}")

    manuscript = args.src.read_text(encoding="utf-8")
    open_fields = len(OPEN_FIELD.findall(manuscript))
    proof_mark = ""
    if args.submission and open_fields:
        proof_mark = (f"proof only -- {open_fields} field"
                      f"{'s' if open_fields != 1 else ''} unfilled -- do not submit")
    if args.submission:
        # A placeholder reaching the journal is the one failure this script
        # can prevent outright, so it does, rather than printing a count
        # that a tired author scrolls past at one in the morning.
        left = OPEN_FIELD.findall(manuscript)
        if left and args.allow_open_fields:
            print(f"PROOF ONLY -- {len(left)} field(s) still unfilled, "
                  "left visible in the build:")
            for f in left:
                print("  " + " ".join(f.split())[:96] + " ...")
            left = []
        if left:
            raise SystemExit(
                "refusing to build a submission copy: "
                f"{len(left)} field(s) are still unfilled.\n  "
                + "\n  ".join(" ".join(f.split())[:96] + " ..."
                              for f in left))
        manuscript = WORKING_NOTE.sub("", manuscript)
    if not args.shell.exists():
        raise SystemExit(f"no shell document at {args.shell}")

    blocks = render(fold(manuscript),
                    title_block=(args.style == "manuscript"))
    document = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                + DOCUMENT_NS + "<w:body>" + "".join(blocks)
                + parts.section_properties(PAGE, "rIdFooterArabic", "decimal",
                                           restart=True)
                + "</w:body></w:document>")

    # The manuscript's own H1, so docProps cannot drift from the title.
    TITLE_TEXT = next(ln[2:].strip() for ln in manuscript.splitlines()
                      if ln.startswith("# "))

    source = zipfile.ZipFile(args.shell)
    media = [(f"word/media/paper-{png.name}", rel, png) for rel, png in IMAGES]

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(args.out, "w", zipfile.ZIP_DEFLATED) as out:
        for name in source.namelist():
            if name == "word/document.xml":
                out.writestr(name, document.encode("utf-8"))
            elif name in ("docProps/core.xml", "docProps/app.xml"):
                # The style shell is a thesis-protocol document, and its
                # document properties travel with it: Word and most PDF
                # readers show dc:title in the window bar and in the file's
                # Properties pane, so an uncorrected build announces itself
                # as "OCT Segmentation Thesis Protocol" above the real title.
                # The review of 15 November 2026 listed that as a submission
                # blocker. Its stale page, word and revision counts and its
                # 22 September creation date ride along in app.xml.
                out.writestr(name, doc_properties(name, TITLE_TEXT))
            elif name == "word/styles.xml":
                out.writestr(name, parts.with_styles(
                    source.read(name).decode("utf-8")).encode("utf-8"))
            elif name == "word/settings.xml":
                out.writestr(name, parts.modern_layout(
                    source.read(name).decode("utf-8")).encode("utf-8"))
            elif name == "[Content_Types].xml":
                types = source.read(name).decode("utf-8")
                add = []
                if "footer+xml" not in types:
                    add.append('<Override PartName="/word/footer1.xml" '
                               'ContentType="application/vnd.openxmlformats-'
                               'officedocument.wordprocessingml.footer+xml"/>')
                if media and 'Extension="png"' not in types:
                    add.append('<Default Extension="png" '
                               'ContentType="image/png"/>')
                out.writestr(name, types.replace("</Types>",
                                                 "".join(add) + "</Types>"))
            elif name == "word/_rels/document.xml.rels":
                rels = source.read(name).decode("utf-8")
                base = ("http://schemas.openxmlformats.org/officeDocument/"
                        "2006/relationships")
                added = [f'<Relationship Id="rIdFooterArabic" '
                         f'Type="{base}/footer" Target="footer1.xml"/>']
                for target, rel, _ in media:
                    added.append(f'<Relationship Id="{rel}" '
                                 f'Type="{base}/image" '
                                 f'Target="media/{Path(target).name}"/>')
                out.writestr(name, rels.replace(
                    "</Relationships>", "".join(added) + "</Relationships>"))
            else:
                out.writestr(name, source.read(name))
        out.writestr("word/footer1.xml",
                     parts.footer_part("decimal", proof_mark).encode("utf-8"))
        for target, _, png in media:
            out.writestr(target, png.read_bytes())

    words = len(re.sub(r"<[^>]+>", " ", document).split())
    print(f"Wrote {args.out}")
    print(f"  ~{words} words, {document.count('<w:tbl>')} table(s), "
          f"{len(IMAGES)} embedded figure(s), "
          f"{args.out.stat().st_size:,} bytes")
    print(f"  {args.style}: "
          + ("double-spaced" if PARA is DOUBLE else "single-spaced")
          + (", line-numbered" if LINE_NUMBERS in PAGE
             else ", no line numbers")
          + ", A4 with 2.54 cm margins")
    remaining = open_fields
    if args.submission:
        print("  submission layout: single-spaced and line-numbered to "
              "JMI's requirement, working note dropped")
        print("  " + (f"PROOF ONLY: {remaining} open field(s) left "
                      "visible -- do not upload this file"
                      if remaining else "no open fields: uploadable"))
    else:
        print(f"  {remaining} bracketed open item(s) still in the text")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
