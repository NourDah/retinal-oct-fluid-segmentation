"""Render the live protocol doc to the .docx the supervisor reads.

The protocol itself lives in Claude Docs, which is the authoritative copy; this
script converts it. Exporting the doc as base64 means carrying ~50k characters
of encoded binary through a conversation, which is how one export of this
document got silently truncated. So the doc's own XML is read to a file and
rendered here instead: no transcription, and the conversion is inspectable.

The .docx shell -- styles, numbering, theme, content types -- is reused from a
known-good export of the same document, which guarantees Title, Heading1-2,
TableGrid and the list numbering all resolve.

This lives in the repository rather than in a scratch directory because the
protocol document is the contract with the supervisor: every revision of it has
to be reproducible, and a generator that exists only in a temp folder is not.
The revision log is docs/protocol_amendments.md.

Usage:
    python docs/make_protocol_docx.py <doc-read.json> [out.docx]

<doc-read.json> is the saved result of reading the doc's prose node through the
Claude Docs connector -- the whole tool result, with its data.xml. The
conversion asserts on bold and code-span counts before it writes, because a bad
inline parse loses only the emphasis: every word survives, so a flattened
document still reads as correct.
"""
from __future__ import annotations

import json
import re
import sys
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

SOURCE = Path(sys.argv[1]) if len(sys.argv) > 1 else None
# A known-good export of this same document, reused for its styles only.
SHELL = Path(r"C:\Users\Lenovo\Desktop\M2 thesis\OCT Segmentation Thesis Protocol.docx")
OUT = (Path(sys.argv[2]) if len(sys.argv) > 2 else
       Path(r"C:\Users\Lenovo\Desktop\M2 thesis\Phase 1 Protocol - FROZEN for sign-off.docx"))

# A4 minus 1 inch each side, in twentieths of a point.
USABLE_DXA = 9026

SECTPR = ('<w:sectPr><w:pgSz w:w="11906" w:h="16838"/>'
          '<w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440"'
          ' w:header="720" w:footer="720" w:gutter="0"/>'
          '<w:cols w:space="720"/></w:sectPr>')

# The doc's heading levels: 1 is the document title, 2 and 3 are its sections.
HEADING_STYLE = {"1": "Title", "2": "Heading1", "3": "Heading2"}

MARK_PROPS = {"bold": "<w:b/>", "italic": "<w:i/>",
              "code": '<w:rStyle w:val="CodeChar"/>'}

RE_INLINE = re.compile(
    r"<text\b[^>]*>(.*?)</text>"
    r"|<date\b[^>]*value='([^']*)'[^>]*/>"
    r"|<mention\b[^>]*name='([^']*)'[^>]*/>",
    re.S)
RE_WRAP = re.compile(r"\s*<(bold|italic|code)\b[^>]*>(.*)</\1>\s*$", re.S)
RE_TEXT_BOLD = re.compile(r"<text\b[^>]*><bold\b")
RE_CODE = re.compile(r"<code\b")


def clean(text: str) -> str:
    """Strip residual markup, unescape the doc's entities, re-escape for Word."""
    text = re.sub(r"<[^>]+>", "", text)
    for a, b in (("&lt;", "<"), ("&gt;", ">"), ("&quot;", '"'),
                 ("&apos;", "'"), ("&amp;", "&")):
        text = text.replace(a, b)
    return escape(text)


def inline(node_xml: str) -> str:
    """Convert one block's inline content into Word runs.

    The doc nests formatting INSIDE the text element -- <text><bold>..</bold>
    </text>, and <text><bold><italic>..</italic></bold></text> where both
    apply -- not the other way round. A first version of this function assumed
    the opposite, matched the <text> wrapper first, and so stripped every bold
    and code span in the document while leaving the words intact: 243 formatted
    spans flattened, with nothing in the output to show it had happened. That
    is why main() asserts on the counts rather than trusting the parse.
    """
    runs: list[str] = []
    for m in RE_INLINE.finditer(node_xml):
        body, date_value, mention_name = m.groups()
        if body is not None:
            # Peel every formatting tag wrapping this run, outermost first,
            # until plain text remains.
            marks: list[str] = []
            inner = body
            while True:
                wrap = RE_WRAP.match(inner)
                if not wrap:
                    break
                marks.append(wrap.group(1))
                inner = wrap.group(2)
            props = "".join(MARK_PROPS[k] for k in dict.fromkeys(marks))
            rpr = f"<w:rPr>{props}</w:rPr>" if props else ""
            runs.append(f'<w:r>{rpr}<w:t xml:space="preserve">{clean(inner)}</w:t></w:r>')
        elif date_value:
            runs.append(f'<w:r><w:t xml:space="preserve">{escape(date_value)}</w:t></w:r>')
        elif mention_name:
            runs.append(f'<w:r><w:t xml:space="preserve">{escape(mention_name)}</w:t></w:r>')
    return "".join(runs)


def paragraph(block: str) -> str:
    level = re.search(r"heading='(\d)'", block)
    style = HEADING_STYLE.get(level.group(1)) if level else None
    ppr = f'<w:pPr><w:pStyle w:val="{style}"/></w:pPr>' if style else ""
    return f"<w:p>{ppr}{inline(block)}</w:p>"


def list_block(block: str) -> str:
    """A bullet or numbered list. numId 1 is bullets in the shell, 2 is numbers."""
    num_id = 2 if "kind='ordered'" in block else 1
    out = []
    for item in re.findall(r"<listItem\b[^>]*>(.*?)</listItem>", block, re.S):
        out.append('<w:p><w:pPr><w:pStyle w:val="ListParagraph"/>'
                   f'<w:numPr><w:ilvl w:val="0"/><w:numId w:val="{num_id}"/></w:numPr>'
                   f"</w:pPr>{inline(item)}</w:p>")
    return "".join(out)


def table_block(block: str) -> str:
    rows = re.findall(r"<row\b[^>]*>(.*?)</row>", block, re.S)
    if not rows:
        return ""
    n_cols = max(len(re.findall(r"<cell\b[^>]*>", r)) for r in rows)
    width = USABLE_DXA // max(n_cols, 1)
    grid = "".join(f'<w:gridCol w:w="{width}"/>' for _ in range(n_cols))

    body = []
    for row_xml in rows:
        cells = re.findall(r"<cell\b([^>]*)>(.*?)</cell>", row_xml, re.S)
        is_header = any("header='true'" in attrs for attrs, _ in cells)
        rendered = []
        for attrs, cell_xml in cells:
            paras = re.findall(r"<paragraph\b[^>]*>(.*?)</paragraph>", cell_xml, re.S)
            inner = "".join(f"<w:p>{inline(p)}</w:p>" for p in paras) or "<w:p/>"
            shade = ('<w:shd w:val="clear" w:color="auto" w:fill="F2F2F2"/>'
                     if "header='true'" in attrs else "")
            rendered.append(f'<w:tc><w:tcPr><w:tcW w:w="{width}" w:type="dxa"/>'
                            f"{shade}</w:tcPr>{inner}</w:tc>")
        # Pad short rows so Word does not render a ragged table.
        while len(rendered) < n_cols:
            rendered.append(f'<w:tc><w:tcPr><w:tcW w:w="{width}" w:type="dxa"/>'
                            "</w:tcPr><w:p/></w:tc>")
        hdr = "<w:trPr><w:tblHeader/></w:trPr>" if is_header else ""
        body.append(f"<w:tr>{hdr}{''.join(rendered)}</w:tr>")

    return ('<w:tbl><w:tblPr><w:tblStyle w:val="TableGrid"/>'
            '<w:tblW w:w="0" w:type="auto"/><w:tblLayout w:type="fixed"/></w:tblPr>'
            f"<w:tblGrid>{grid}</w:tblGrid>{''.join(body)}</w:tbl><w:p/>")


def top_level_blocks(body_xml: str):
    """Yield (tag, chunk) for each top-level block, matching nesting depth.

    Depth matters: a paragraph inside a table cell must be rendered by
    table_block and must not also be emitted on its own.
    """
    opener = re.compile(r"<(paragraph|table|list)\b")
    i = 0
    while True:
        m = opener.search(body_xml, i)
        if not m:
            return
        tag = m.group(1)
        close = f"</{tag}>"
        same = re.compile(rf"<{tag}\b")
        depth, j = 1, m.end()
        while depth and j < len(body_xml):
            nxt_open = same.search(body_xml, j)
            nxt_close = body_xml.find(close, j)
            if nxt_close == -1:
                break
            if nxt_open and nxt_open.start() < nxt_close:
                depth += 1
                j = nxt_open.end()
            else:
                depth -= 1
                j = nxt_close + len(close)
        yield tag, body_xml[m.start():j]
        i = j


def main() -> None:
    if SOURCE is None:
        raise SystemExit("usage: make_protocol_docx.py <doc-read.json> [out.docx]")
    data = json.loads(SOURCE.read_text(encoding="utf8"))
    xml = data["data"]["xml"]
    rev = data["rev"]
    body_xml = re.search(r"<doc\b[^>]*>(.*)</doc>", xml, re.S).group(1)

    render = {"paragraph": paragraph, "table": table_block, "list": list_block}
    blocks = [render[tag](chunk) for tag, chunk in top_level_blocks(body_xml)]

    doc = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
           '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
           f"<w:body>{''.join(blocks)}{SECTPR}</w:body></w:document>")

    # These guard a silent failure: the words all survive a bad inline parse,
    # only the emphasis disappears, so a flattened document still reads as
    # correct. Check the counts rather than trusting the parse.
    want_bold = len(RE_TEXT_BOLD.findall(xml))
    want_code = len(RE_CODE.findall(xml))
    got_bold = doc.count("<w:b/>")
    got_code = doc.count('w:val="CodeChar"')
    words = len(re.sub(r"<[^>]+>", " ", doc).split())
    assert words > 5000, f"document is near-empty: {words} words"
    assert got_bold >= want_bold * 0.9, f"bold lost: {got_bold} of ~{want_bold}"
    assert got_code >= want_code * 0.9, f"code lost: {got_code} of ~{want_code}"

    src = zipfile.ZipFile(SHELL)
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as out:
        for name in src.namelist():
            out.writestr(name, doc.encode("utf-8") if name == "word/document.xml"
                         else src.read(name))

    # The connector's own revision counter, not the protocol revision
    # number -- that one is declared in the document and in
    # training/protocol.py, and the two must not be confused.
    print(f"Claude Docs rev {rev} -> {OUT.name}")
    print(f"  {len(blocks)} top-level blocks, ~{words} words, "
          f"{got_bold}/{want_bold} bold, {got_code}/{want_code} code, "
          f"{OUT.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
