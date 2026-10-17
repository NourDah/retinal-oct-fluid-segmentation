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

PLAIN = r"[#>|*`\[\]-]"
from xml.sax.saxutils import escape

SOURCE_DIR = Path("docs/thesis")
OUT = Path(r"C:/Users/Lenovo/Desktop/M2 thesis/OCT Thesis - full draft.docx")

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


def render_doc_xml(xml: str) -> str:
    """Render a Claude Docs export, reusing the same formatting helpers.

    The chapters are authored in a doc so the supervisor can read and comment
    on them; this turns that doc into the .docx the faculty requires. Two
    conversions happen here and nowhere else: the doc's heading levels become
    the manual's heading hierarchy, and a chapter heading starts a new page.

    The doc's own h1 is its title, which the title page replaces, so it is
    skipped. h2 is a chapter, h3 a section (1-1-), h4 a subsection (1-1-1-).
    """
    import re as _re
    from xml.sax.saxutils import unescape as _unescape

    def text_of(chunk: str) -> str:
        """Inline content with the doc's own markup turned into ours."""
        out = []
        for m in _re.finditer(r"<text\b[^>]*>(.*?)</text>|<date\b[^>]*value='([^']*)'[^>]*/>"
                               r"|<mention\b[^>]*name='([^']*)'[^>]*/>", chunk, _re.S):
            body, date_value, mention = m.groups()
            if date_value:
                out.append(date_value)
                continue
            if mention:
                out.append(mention)
                continue
            inner = body
            # The doc nests formatting INSIDE the text element.
            for tag, mark in (("bold", "**"), ("italic", "*"), ("code", "`")):
                wrap = _re.match(rf"\s*<{tag}\b[^>]*>(.*)</{tag}>\s*$", inner, _re.S)
                if wrap:
                    inner = mark + _re.sub(r"<[^>]+>", "", wrap.group(1)) + mark
                    break
            else:
                inner = _re.sub(r"<[^>]+>", "", inner)
            out.append(_unescape(inner))
        return "".join(out)

    body_xml = _re.search(r"<doc\b[^>]*>(.*)</doc>", xml, _re.S).group(1)
    blocks, first_body = [], True
    chapters = 0
    for match in _re.finditer(
            r"<(paragraph|table|list|blockquote)\b[^>]*>.*?</\1>", body_xml, _re.S):
        chunk, tag = match.group(0), match.group(1)
        level = _re.search(r"heading='(\d)'", chunk)
        if tag == "paragraph" and level:
            depth = int(level.group(1))
            if depth == 1:
                continue                      # the doc's title; the title page replaces it
            label = text_of(chunk)
            is_chapter = depth == 2
            if is_chapter:
                chapters += 1
            blocks.append(heading(label, min(depth - 1, 2),
                                   page_break=is_chapter and chapters > 1))
            first_body = True
        elif tag == "paragraph":
            blocks.append(body(text_of(chunk), first=first_body))
            first_body = False
        elif tag == "blockquote":
            for para in _re.findall(r"<paragraph\b[^>]*>.*?</paragraph>", chunk, _re.S):
                blocks.append(quote(text_of(para)))
        elif tag == "list":
            numbered = "kind='ordered'" in chunk
            for item in _re.findall(r"<listItem\b[^>]*>.*?</listItem>", chunk, _re.S):
                blocks.append(bullet(text_of(item), numbered=numbered))
        elif tag == "table":
            rows = []
            for row in _re.findall(r"<row\b[^>]*>.*?</row>", chunk, _re.S):
                rows.append([text_of(cell) for cell in
                              _re.findall(r"<cell\b[^>]*>.*?</cell>", row, _re.S)])
            if rows:
                blocks.append(table(rows))
    return "".join(blocks)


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
    ap.add_argument("--doc", type=Path, default=None,
                    help="A saved Claude Docs read of the chapters, rendered "
                         "instead of the local markdown sources.")
    ap.add_argument("--export", type=Path, default=None,
                    help="A Markdown export of the Claude Doc, rendered whole. "
                         "Preferred over --doc: a plain read of the doc is "
                         "paginated and silently truncates a document this "
                         "long, which once produced a Word file missing the "
                         "end of Chapter IV and the whole of Chapter V.")
    ap.add_argument("--references", type=Path, default=None,
                    help="A generated reference list to append as a final "
                         "section. Produced by scripts/make_references.py from "
                         "the verification ledger, and appended here rather "
                         "than pasted into the chapter source so that it "
                         "cannot drift from the ledger it comes from.")
    ap.add_argument("--appendices", type=Path, default=None,
                    help="Generated appendices, rendered after the "
                         "references. Produced by "
                         "scripts/make_appendices.py from the protocol "
                         "module, the amendment log and the ledger, so "
                         "a concise appendix cannot drift from the "
                         "artefact it condenses.")
    ap.add_argument("--shell", type=Path,
                    default=Path(r"C:/Users/Lenovo/Desktop/M2 thesis/OCT Segmentation Thesis Protocol.docx"),
                    help="A valid .docx whose styles, numbering and theme are reused.")
    args = ap.parse_args()

    if args.export is not None:
        text = normalise_export(args.export.read_text(encoding="utf-8"))
        blocks = [render(text)]
        files = [args.export]
        words = len(re.sub(r"[#>|*`\[\]-]", " ", text).split())
        words += _append_references(args, blocks, files)
        words += _append_appendices(args, blocks, files)
        return finish(args, blocks, files, words)

    if args.doc is not None:
        import json as _json
        payload = _json.loads(args.doc.read_text(encoding="utf-8"))
        xml = payload["data"]["xml"] if "data" in payload else payload["xml"]
        blocks = [render_doc_xml(xml)]
        files = [args.doc]
        words = len(re.sub(r"<[^>]+>", " ", xml).split())
        words += _append_references(args, blocks, files)
        words += _append_appendices(args, blocks, files)
        return finish(args, blocks, files, words)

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

    words += _append_references(args, blocks, files)
    words += _append_appendices(args, blocks, files)
    return finish(args, blocks, files, words)


def normalise_export(text: str) -> str:
    """Docs-export Markdown into the dialect `render` reads.

    Three differences, all mechanical. The export nests every heading one
    level deeper than the chapter sources do, because the whole thesis sits
    beneath a single document title. It escapes brackets and a few other
    characters as HTML entities. And a figure is a plain sentence ending
    "-- insert figures/NAME.svg", which `render` would set as body text
    rather than as a bordered placeholder with its caption beneath.

    Why this path exists at all: reading the doc through the ordinary read is
    paginated, and a document this long comes back marked incomplete. Rendering
    from one of those reads produced a Word file that ended in the middle of
    Chapter IV, with Chapter V missing entirely and nothing in the output
    saying so.
    """
    text = (text.replace("&#91;", "[").replace("&#93;", "]")
            .replace("&amp;", "&")
            .replace(chr(92) + "[", "[").replace(chr(92) + "]", "]"))

    heading = re.compile(r"^(#{2,6}) ")
    byline = re.compile(r"^\w{3} \d{1,2}, \d{4} . @")
    figure = re.compile(r"^(Figure [\d-]+\.\s*.+?)\s*[\u2014\u2013-]+\s*"
                        r"insert (?:figures/)?(\S+\.svg)\s*$")

    out: list[str] = []
    seen_title = False
    for line in text.split(chr(10)):
        # The document title and the Docs byline are chrome, not thesis text:
        # the title page itself is the first thing in the front matter.
        if not seen_title and line.startswith("# "):
            seen_title = True
            continue
        if byline.match(line.strip()):
            continue
        if heading.match(line):
            line = line[1:]                      # one level shallower
        found = figure.match(line)
        if found:
            line = f"[FIG {found.group(2)} | {found.group(1).strip()}]"
        out.append(line)
    return chr(10).join(out)


def _append_appendices(args, blocks, files) -> int:
    """Append the generated appendices, after the references.

    After, because the citation style this thesis follows places the
    reference list before any appendix, and because an appendix condensing
    the protocol is read by someone who has already met the citations.
    """
    if args.appendices is None:
        return 0
    if not args.appendices.exists():
        raise SystemExit(
            f"{args.appendices} does not exist. Generate it first with "
            f"python scripts/make_appendices.py")
    text = args.appendices.read_text(encoding="utf-8")
    blocks.append(render(text))
    files.append(args.appendices)
    return len(re.sub(PLAIN, " ", text).split())


def _append_references(args, blocks, files) -> int:
    """Append the generated reference list, if one was given. Returns words."""
    if args.references is None:
        return 0
    if not args.references.exists():
        raise SystemExit(
            f"{args.references} does not exist. Generate it first with "
            f"python scripts/make_references.py")
    text = args.references.read_text(encoding="utf-8")
    blocks.append(render(text))
    files.append(args.references)
    return len(re.sub(r"[#>|*`\[\]-]", " ", text).split())


def finish(args, blocks, files, words) -> int:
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
