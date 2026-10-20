"""A small LaTeX-to-OMML translator, for the thesis's display equations.

WHY THIS EXISTS
---------------
The rules this study runs on -- the Dice aggregation, the loss, the selection
and stopping rules, the bootstrap, Youden's J -- are stated in the chapters in
words. A jury reading a measurement study is entitled to see them written as
mathematics, set large enough to read from the page rather than buried in a
sentence. Word renders mathematics natively through Office Math Markup
Language, so an equation written here is a real Word equation: it scales, it
copies, and it prints as vector.

The equations are authored in the thesis document as ```latex code blocks, so
the supervisor sees them rendered while reading the draft, and this module
converts that LaTeX to OMML when the .docx is built. Nothing in the thesis is
typed twice.

WHAT IT SUPPORTS, AND WHY ONLY THAT
-----------------------------------
A general LaTeX parser is a large piece of software and most of it would be
dead code here. This handles exactly the constructs the thesis's twenty
equations use:

    \\frac{a}{b}          fraction
    \\overline{a}         bar accent
    \\sqrt{a}             radical
    x^{a} x_{a} x^a x_a   super/subscript, and both together
    \\sum_{a}^{b}         n-ary sum, limits above and below
    \\max_{a} \\min_{a}    function with a lower limit
    \\arg\\max_{a}
    \\left( ... \\right)   delimiters: ( ) [ ] { } | and \\{ \\}
    \\mathrm{a} \\text{a}  upright text
    \\log \\exp           upright function names
    \\, \\; \\  \\quad      spacing
    \\qquad
    \\# \\{ \\} \\cap       literal characters

Everything else -- Greek letters, the set and relation symbols, the arrows --
is written as the character itself in the source, which keeps the translator
small and the LaTeX readable. An unrecognised control sequence raises rather
than being dropped silently: an equation that renders with a piece missing is
worse than a build that stops.
"""
from __future__ import annotations

from xml.sax.saxutils import escape

# Office Math Markup Language. The prefix is bound on the document element.
M = "m"

# Display equations are set larger than the 12 pt body so that the rules are
# legible from the page rather than scanned past. Half-points, so 32 = 16 pt.
MATH_SIZE = 32

# Control sequences that stand for a single character.
SYMBOLS = {
    r"\cap": "∩", r"\cup": "∪", r"\#": "#", r"\{": "{", r"\}": "}",
    r"\%": "%", r"\&": "&", r"\_": "_", r"\$": "$",
    r"\cdot": "·", r"\times": "×", r"\pm": "±",
    r"\le": "≤", r"\ge": "≥", r"\neq": "≠", r"\approx": "≈",
    r"\in": "∈", r"\succ": "≻", r"\to": "→",
    r"\dots": "…", r"\ldots": "…", r"\cdots": "⋯",
    r"\infty": "∞", r"\partial": "∂",
}

# Upright function names, set as text rather than as a product of variables.
FUNCTIONS = {r"\log", r"\ln", r"\exp", r"\sin", r"\cos", r"\tan", r"\det",
             r"\min", r"\max", r"\sup", r"\inf", r"\lim", r"\clamp"}

# Spacing. OMML has no rigid space, so these become ordinary spaces in an
# upright run -- which is what they look like anyway at this size.
SPACES = {r"\,": " ", r"\;": " ", r"\ ": " ",
          r"\quad": " ", r"\qquad": "  ", r"\!": ""}

DELIMS = {"(": "(", ")": ")", "[": "[", "]": "]", "|": "|",
          r"\{": "{", r"\}": "}", ".": ""}


# ---------------------------------------------------------------------------
# Tokeniser
# ---------------------------------------------------------------------------
def tokenise(src: str) -> list[str]:
    """LaTeX source to a flat token list, longest control sequence first."""
    out: list[str] = []
    i, n = 0, len(src)
    while i < n:
        ch = src[i]
        if ch == "\\":
            j = i + 1
            if j < n and src[j].isalpha():
                while j < n and src[j].isalpha():
                    j += 1
            else:
                j = i + 2                      # \, \; \{ \# \! and friends
            out.append(src[i:j])
            i = j
            # "\ " is a control space: the backslash plus one literal space.
            if out[-1] == "\\" and i <= n:
                out[-1] = "\\ "
        elif ch.isspace():
            i += 1                              # layout whitespace is not content
            continue
        else:
            out.append(ch)
            i += 1
    return out


# ---------------------------------------------------------------------------
# Emitters
# ---------------------------------------------------------------------------
def _rpr(upright: bool) -> str:
    """Run properties: the size bump, and uprightness for text and functions.

    `m:nor` means "normal text": it turns off the italic that OMML gives a
    variable by default, which is what a function name or a unit needs.
    """
    style = f"<{M}:rPr><{M}:nor/></{M}:rPr>" if upright else ""
    return (f"{style}<w:rPr><w:rFonts w:ascii=\"Cambria Math\" "
            f"w:hAnsi=\"Cambria Math\"/><w:sz w:val=\"{MATH_SIZE}\"/>"
            f"<w:szCs w:val=\"{MATH_SIZE}\"/></w:rPr>")


def run(text: str, upright: bool = False) -> str:
    if text == "":
        return ""
    return (f"<{M}:r>{_rpr(upright)}"
            f"<{M}:t xml:space=\"preserve\">{escape(text)}</{M}:t></{M}:r>")


def _wrap(tag: str, body: str) -> str:
    return f"<{M}:{tag}>{body}</{M}:{tag}>"


# ---------------------------------------------------------------------------
# Parser: tokens to OMML
# ---------------------------------------------------------------------------
class Parser:
    def __init__(self, tokens: list[str], source: str):
        self.t = tokens
        self.i = 0
        self.source = source

    # -- helpers ----------------------------------------------------------
    def peek(self) -> str | None:
        return self.t[self.i] if self.i < len(self.t) else None

    def take(self) -> str:
        tok = self.t[self.i]
        self.i += 1
        return tok

    def fail(self, message: str):
        raise ValueError(f"{message}\n  in: {self.source}")

    def group(self) -> str:
        """One argument: a braced group, or the single token after it."""
        tok = self.peek()
        if tok is None:
            self.fail("expected an argument, found end of equation")
        if tok == "{":
            self.take()
            return self.until("}")
        return self.atom()

    def until(self, closer: str) -> str:
        out = []
        while True:
            tok = self.peek()
            if tok is None:
                self.fail(f"expected {closer!r}, found end of equation")
            if tok == closer:
                self.take()
                return "".join(out)
            out.append(self.atom())

    def text_group(self) -> str:
        """The literal characters of a braced group, for \\mathrm and \\text."""
        if self.peek() != "{":
            return self.take()
        self.take()
        out = []
        depth = 1
        while True:
            tok = self.peek()
            if tok is None:
                self.fail("unclosed text group")
            self.take()
            if tok == "{":
                depth += 1
            elif tok == "}":
                depth -= 1
                if depth == 0:
                    return "".join(out)
            out.append(SPACES.get(tok, SYMBOLS.get(tok, tok)))

    # -- the one-token dispatch -------------------------------------------
    def atom(self) -> str:
        tok = self.take()

        if tok == "{":
            return self.until("}")
        if tok == "}":
            self.fail("unmatched '}'")

        if tok in SPACES:
            return run(SPACES[tok], upright=True)
        if tok in SYMBOLS:
            return run(SYMBOLS[tok])

        if tok in (r"\mathrm", r"\text", r"\mathit", r"\mathbf", r"\operatorname"):
            return self.scripts(run(self.text_group(), upright=True))

        # Each of these can carry a script of its own -- an overlined mean
        # takes subscripts, a bracketed sum is raised to a power -- so the
        # result goes back through `scripts` rather than being returned bare.
        if tok == r"\frac" or tok == r"\tfrac" or tok == r"\dfrac":
            num, den = self.group(), self.group()
            return self.scripts(_wrap("f", _wrap("num", num) + _wrap("den", den)))

        if tok == r"\overline" or tok == r"\bar":
            return self.scripts(
                _wrap("bar", f"<{M}:barPr><{M}:pos {M}:val=\"top\"/></{M}:barPr>"
                             + _wrap("e", self.group())))

        if tok == r"\sqrt":
            return self.scripts(
                _wrap("rad", f"<{M}:radPr><{M}:degHide {M}:val=\"1\"/></{M}:radPr>"
                             + _wrap("deg", "") + _wrap("e", self.group())))

        if tok in (r"\sum", r"\prod", r"\int"):
            return self.nary({r"\sum": "∑", r"\prod": "∏",
                              r"\int": "∫"}[tok])

        if tok == r"\arg":
            nxt = self.peek()
            if nxt in (r"\max", r"\min"):
                self.take()
                return self.lower_limit("arg " + nxt[1:])
            return run("arg", upright=True)

        if tok in FUNCTIONS:
            name = tok[1:]
            if self.peek() == "_":
                return self.lower_limit(name)
            return self.scripts(run(name, upright=True))

        if tok == r"\left":
            return self.delimited()
        if tok == r"\right":
            self.fail(r"\right without \left")

        if tok.startswith("\\"):
            self.fail(f"unsupported control sequence {tok!r}")

        if tok in ("^", "_"):
            self.fail(f"{tok!r} with nothing to attach to")

        return self.scripts(run(tok))

    # -- constructs --------------------------------------------------------
    def scripts(self, base: str) -> str:
        """Attach any ^ and _ that follow, in either order."""
        sup = sub = None
        while self.peek() in ("^", "_"):
            which = self.take()
            arg = self.group()
            if which == "^":
                sup = arg
            else:
                sub = arg
        if sup is not None and sub is not None:
            return _wrap("sSubSup", _wrap("e", base) + _wrap("sub", sub)
                         + _wrap("sup", sup))
        if sup is not None:
            return _wrap("sSup", _wrap("e", base) + _wrap("sup", sup))
        if sub is not None:
            return _wrap("sSub", _wrap("e", base) + _wrap("sub", sub))
        return base

    def nary(self, char: str) -> str:
        """A sum or product with its limits set above and below the sign."""
        sub = sup = ""
        while self.peek() in ("^", "_"):
            which = self.take()
            arg = self.group()
            if which == "^":
                sup = arg
            else:
                sub = arg
        props = (f"<{M}:naryPr><{M}:chr {M}:val=\"{char}\"/>"
                 f"<{M}:limLoc {M}:val=\"undOvr\"/>"
                 f"<{M}:subHide {M}:val=\"{'1' if not sub else '0'}\"/>"
                 f"<{M}:supHide {M}:val=\"{'1' if not sup else '0'}\"/>"
                 f"</{M}:naryPr>")
        body = self.operand()
        return _wrap("nary", props + _wrap("sub", sub) + _wrap("sup", sup)
                     + _wrap("e", body))

    def operand(self) -> str:
        """What a sum applies to: the next atom, or a braced group."""
        if self.peek() == "{":
            self.take()
            return self.until("}")
        return self.atom()

    def lower_limit(self, name: str) -> str:
        """max / min / arg max with the limit set beneath the name."""
        if self.peek() != "_":
            return run(name, upright=True)
        self.take()
        limit = self.group()
        return _wrap("limLow", _wrap("e", run(name, upright=True))
                     + _wrap("lim", limit))

    def delimited(self) -> str:
        opener = self.take()
        if opener == "\\":                       # tokeniser gave back "\\{"
            self.fail("malformed delimiter")
        beg = DELIMS.get(opener)
        if beg is None:
            self.fail(f"unsupported opening delimiter {opener!r}")
        body = []
        while True:
            tok = self.peek()
            if tok is None:
                self.fail(r"\left without \right")
            if tok == r"\right":
                self.take()
                closer = self.take()
                end = DELIMS.get(closer)
                if end is None:
                    self.fail(f"unsupported closing delimiter {closer!r}")
                props = (f"<{M}:dPr><{M}:begChr {M}:val=\"{escape(beg)}\"/>"
                         f"<{M}:endChr {M}:val=\"{escape(end)}\"/>"
                         f"<{M}:ctrlPr/></{M}:dPr>")
                return self.scripts(_wrap("d", props + _wrap("e", "".join(body))))
            body.append(self.atom())

    def parse(self) -> str:
        out = []
        while self.peek() is not None:
            out.append(self.atom())
        return "".join(out)


def latex_to_omml(src: str) -> str:
    """One line of LaTeX to the contents of an `m:oMath` element."""
    return Parser(tokenise(src), src).parse()


def equation_paragraph(latex: str, number: str, line: str, text_width: int = 9026) -> str:
    """A centred display equation with its number against the right margin.

    Laid out with tab stops rather than a table: a centre tab at the middle of
    the text column and a right tab at its edge, which is how Word's own
    equation style does it and what a reader's eye expects.
    """
    math = latex_to_omml(latex)
    tabs = (f'<w:tabs><w:tab w:val="center" w:pos="{text_width // 2}"/>'
            f'<w:tab w:val="right" w:pos="{text_width}"/></w:tabs>')
    number_run = (f'<w:r><w:rPr><w:rFonts w:ascii="Times New Roman" '
                  f'w:hAnsi="Times New Roman"/><w:sz w:val="24"/></w:rPr>'
                  f'<w:t xml:space="preserve">({escape(number)})</w:t></w:r>')
    tab = ('<w:r><w:rPr><w:rFonts w:ascii="Times New Roman" '
           'w:hAnsi="Times New Roman"/></w:rPr><w:tab/></w:r>')
    return (f'<w:p><w:pPr><w:pStyle w:val="EquationLine"/>{tabs}{line}</w:pPr>'
            f'{tab}<{M}:oMath>{math}</{M}:oMath>{tab}{number_run}</w:p>')
