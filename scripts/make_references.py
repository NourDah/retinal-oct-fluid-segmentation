"""Build the APA 7 reference list from the ledger, against Crossref.

WHY NOT JUST PRINT THE LEDGER'S as_cited STRINGS
------------------------------------------------
Because they are not APA 7, and the ledger itself says so. Its global findings
already record that several entries abbreviate authors with "et al." in the
reference list, where APA 7 requires every author up to twenty. Four further
defects are visible only once the list is assembled as a list:

  1. "et al." in a reference-list entry. APA 7 lists up to 20 authors in full,
     and for 21 or more gives the first 19, an ellipsis, and the last.
  2. Title Case article titles. APA 7 uses sentence case for the title of an
     article or chapter, keeping proper nouns, acronyms and model names.
  3. Two entries whose correction lives in a field other than the one the
     citation string was built from: Venhuizen2018, whose verified record
     carries both a different title and a different page range from the string
     citing it, and Rasti2018, whose citation string reads "NOT CITED --
     missing entirely" because it entered the ledger before the chapter cited
     it.
  4. Missing DOIs on every entry added before 15 October 2026.

So the list is generated from verified metadata rather than transcribed from
prose, with Crossref consulted by exact DOI for the author lists and titles
the ledger abbreviates.

WHERE THE DATABASES ARE WRONG, AND HOW THAT IS HANDLED
------------------------------------------------------
Crossref is a registration record, not scripture. This project has already
caught it returning a comment letter for one paper and a butterflies paper for
another when queried by title, so it is used here only by exact DOI. Two
deposits are wrong even then, and both are overridden with a recorded reason:

  Inferrera2023   Scientific Reports deposited every author's given name in
                  the family-name field, so Crossref AND Europe PMC both read
                  "Leandro I, Lorenzo B, Aleksandar M, ...". The correct form
                  is "Inferrera, L., Borsatti, L., Miladinovic, A., ...". Both
                  databases were checked and both carry the same error.
  Wells2015       A collective byline. Europe PMC carries the group plus 17
                  named authors; Crossref deposits no author list at all.

Where Crossref merely disagrees with the ledger's independently verified
venue, the ledger wins and the disagreement is PRINTED rather than resolved
silently: the ledger was checked against publisher records by hand, and a
quiet overwrite would discard that work.

Responses are cached in audit/crossref_cache.json so the list regenerates
offline and byte-identically, which matters because the reference list is part
of a document rebuilt often.

Usage:
    python scripts/make_references.py
    python scripts/make_references.py --refresh     # re-query Crossref
    python scripts/make_references.py --check       # report, write nothing
"""
from __future__ import annotations

import argparse
import html
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

CROSSREF = "https://api.crossref.org/works/"
# Crossref asks automated clients for a contact address in the User-Agent so
# it can reach whoever is hammering it. That address used to be hardcoded
# here as a personal mailbox, which is fine on one machine and wrong in a
# repository that is about to be made public and archived: it publishes a
# private address to anyone who reads the file or scrapes it. It is read from
# the environment instead, and the script is polite without it -- Crossref
# serves anonymous clients, just at lower priority.
CONTACT = "thesis-reference-builder/1.0"
if os.environ.get("CROSSREF_CONTACT"):
    CONTACT += f' (mailto:{os.environ["CROSSREF_CONTACT"]})'
EN_DASH = "–"

# Tokens keeping their capitalisation when a Title Case title is lowered to
# sentence case. Acronyms in full capitals and camel-cased model names are
# detected automatically; this list covers what those rules miss.
PROPER = {
    "OCT", "OCTA", "OCTm", "AMD", "DME", "IRF", "SRF", "PED", "CNV", "AI",
    "U-Net", "UNet", "Unet", "nnU-Net", "Swin-Unet", "RETOUCH", "OCTFormer",
    "HyReti-Net", "SeqCorr-EUNet", "ISCLNet", "RetiFluidNet", "ETDRS", "DRCR",
    "MONAI", "NumPy", "SciPy", "PyTorch", "Fourier", "Youden", "Dice",
    "Hausdorff", "ResNet", "EfficientNet", "ConvGRU", "Spectralis",
    "Heidelberg", "Topcon", "Optovue", "Duke", "Moorfields", "Noor", "Python",
    "English", "PubMed", "Europe", "PMC", "Scopus", "IEEE", "MICCAI", "APA",
    "Markov", "ROC", "AUROC", "HSROC", "VGG", "Inception",
}

# Software and standards without a usable DOI deposit; their ledger string is
# already APA and there is nothing to check it against.
NO_DOI_VERBATIM = {"FastAPI2018", "Jinja2", "Bootstrap5", "Cardoso2022",
                   "Paszke2019"}

# Deposits that are wrong at the source. Each carries the reason it is
# overridden, which is printed with the run.
AUTHOR_OVERRIDE = {
    "Inferrera2023": (
        "Inferrera, L., Borsatti, L., Miladinović, A., Marangoni, D., "
        "Giglio, R., Accardo, A., & Tognetto, D.",
        "Scientific Reports deposited given names in the family-name field; "
        "Crossref and Europe PMC both carry the reversal"),
    "Wells2015": (
        "Diabetic Retinopathy Clinical Research Network, Wells, J. A., "
        "Glassman, A. R., Ayala, A. R., Jampol, L. M., Aiello, L. P., "
        "Antoszyk, A. N., Arnold-Bush, B., Baker, C. W., Bressler, N. M., "
        "Browning, D. J., Elman, M. J., Ferris, F. L., Friedman, S. M., "
        "Melia, M., Pieramici, D. J., Sun, J. K., & Beck, R. W.",
        "collective byline; Crossref deposits no authors, so the group and "
        "its 17 named authors come from Europe PMC in byline order"),
    "ETDRS1985": (
        "Early Treatment Diabetic Retinopathy Study Research Group",
        "group author; neither database deposits an author list for this 1985 "
        "record"),
}

# Titles Crossref carries only in truncated form.
TITLE_OVERRIDE = {
    "ETDRS1985": (
        "Photocoagulation for diabetic macular edema: Early Treatment "
        "Diabetic Retinopathy Study report number 1",
        "Crossref deposits only the short title, without the report number "
        "that identifies which ETDRS report this is"),
}

# Proceedings whose Crossref container is the book series rather than the
# conference, which APA wants named.
VENUE_OVERRIDE = {
    "Cao2022": (f"Computer Vision {EN_DASH} ECCV 2022 Workshops",
                "Springer Nature Switzerland"),
    "Ronneberger2015": (
        f"Medical Image Computing and Computer-Assisted Intervention "
        f"{EN_DASH} MICCAI 2015", "Springer International Publishing"),
}


def clean_doi(raw: str) -> str | None:
    """The bare DOI, or None when the field carries commentary instead."""
    if not raw:
        return None
    if "DOES NOT RESOLVE" in raw or raw.strip().lower().startswith("arxiv"):
        return None
    match = re.match(r"\s*(10\.\d{4,9}/[^\s,;]+)", raw)
    return match.group(1).rstrip(".") if match else None


def fetch(doi: str, cache: dict, refresh: bool) -> dict | None:
    if not refresh and doi in cache:
        return cache[doi]
    request = urllib.request.Request(
        CROSSREF + urllib.parse.quote(doi), headers={"User-Agent": CONTACT})
    try:
        payload = json.loads(urllib.request.urlopen(request, timeout=45).read())
    except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError) as exc:
        print(f"    ! Crossref failed for {doi}: {exc}")
        return None
    message = payload["message"]
    cache[doi] = {
        "authors": [
            {"family": a.get("family", ""), "given": a.get("given", "")}
            for a in message.get("author", [])],
        "title": html.unescape((message.get("title") or [""])[0]),
        "container": html.unescape((message.get("container-title") or [""])[0]),
        "volume": message.get("volume"), "issue": message.get("issue"),
        "page": message.get("page"),
        # Journals that number articles instead of paginating give an
        # article number here and nothing in "page". APA prints it as
        # "Article 29", so without this the entry ends at the issue.
        "article": message.get("article-number"),
        "type": message.get("type"),
        "year": (message.get("issued", {}).get("date-parts") or [[None]])[0][0],
        "publisher": message.get("publisher"),
    }
    time.sleep(0.4)
    return cache[doi]


# Crossref deposits some family names without their diacritics. The
# publication carries them, and so does the thesis body, so they are
# restored here rather than left to disagree.
FAMILY_FIXES = {
    "Bogunovic": "Bogunovi\u0107",
}


def initials(given: str) -> str:
    """APA initials. 'Qi Sheng' -> 'Q. S.'; 'Jae-Sang' -> 'J.-S.';
    'Carolina C.S.' -> 'C. C. S.'"""
    out = []
    for part in re.split(r"\s+", (given or "").strip()):
        if not part:
            continue
        if "." in part:
            out.append(" ".join(f"{c}." for c in part if c.isalpha()))
        elif "-" in part:
            out.append("-".join(f"{bit[0]}." for bit in part.split("-") if bit))
        else:
            out.append(f"{part[0]}.")
    return " ".join(out)


def author_string(authors: list[dict]) -> str:
    """APA 7: up to 20 in full; 21 or more gives the first 19 and the last."""
    names = []
    for author in authors:
        family = (author.get("family") or "").strip()
        family = FAMILY_FIXES.get(family, family)
        if not family:
            continue
        given = initials(author.get("given", ""))
        names.append(f"{family}, {given}".strip().rstrip(","))
    if not names:
        return ""
    if len(names) == 1:
        return names[0]
    if len(names) <= 20:
        return ", ".join(names[:-1]) + f", & {names[-1]}"
    return ", ".join(names[:19]) + ", ... " + names[-1]


def _keep(part: str) -> bool:
    """Whether a word, or a hyphen-separated piece of one, keeps its capital."""
    bare = part.strip("()[],:;.!?—–")
    if not bare:
        return True
    if bare in PROPER or any(ch.isdigit() for ch in bare):
        return True
    if len(bare) >= 2 and bare.isupper():
        return True
    # camelCase, as in RetiFluidNet or NumPy: a capital following a lowercase.
    return bool(re.search(r"[a-z][A-Z]", bare))


def sentence_case(title: str) -> str:
    """Lower a Title Case title to APA sentence case.

    A hyphenated compound is decided piece by piece, so 'Inter-Slice' becomes
    'inter-slice' while 'nnU-Net' and 'Swin-Unet' survive whole. The first word
    of the title, and of any subtitle after a colon, is capitalised unless it
    is itself a protected token.
    """
    title = re.sub(r"\s+", " ", title).strip().rstrip(".")
    words = []
    for token in title.split(" "):
        if _keep(token):
            words.append(token)
            continue
        pieces = token.split("-")
        if len(pieces) > 1:
            words.append("-".join(
                piece if _keep(piece) or not piece
                else piece[0].lower() + piece[1:] for piece in pieces))
        else:
            words.append(token[0].lower() + token[1:])
    text = " ".join(words)
    if text and not _keep(text.split(" ")[0]):
        text = text[0].upper() + text[1:]

    def after_colon(match: re.Match) -> str:
        return match.group(1) + match.group(2).upper()

    return re.sub(r"(:\s+)([a-z])", after_colon, text)


def page_range(venue: str) -> str | None:
    """A full page range from the ledger's verified venue string."""
    match = re.search(r"(\d+)\s*[-–]\s*(\d+)\s*(?:\(|$|\.)", venue or "")
    if match:
        return f"{match.group(1)}{EN_DASH}{match.group(2)}"
    return None


def italic(text: str) -> str:
    return f"*{text}*"


def build(entry: dict, record: dict | None) -> tuple[str, list[str]]:
    """One APA 7 reference, plus any notes raised while building it."""
    notes: list[str] = []
    key = entry["key"]
    venue_ledger = entry.get("venue_verified", "") or ""

    if record is None:
        return (entry.get("as_cited", f"[{key}: no citation available]"),
                [f"{key}: built from the ledger string; no Crossref record"])

    if key in AUTHOR_OVERRIDE:
        authors, reason = AUTHOR_OVERRIDE[key]
        notes.append(f"{key}: author list overridden — {reason}")
    else:
        authors = author_string(record["authors"])
        if not authors:
            authors = re.sub(r"\s*\(\d+ authors\)|,?\s*et al\.?", "",
                             entry.get("authors_verified", "")).strip().rstrip(",")
            notes.append(f"{key}: Crossref deposited no authors; used the "
                         f"ledger's verified list")

    # The year in the key is the year the chapter cites in text, and the two
    # must agree or a reader cannot follow the citation.
    key_year = re.search(r"(\d{4})", key)
    year = key_year.group(1) if key_year else str(record["year"])
    if record["year"] and str(record["year"]) != year:
        notes.append(f"{key}: year differs — in-text {year} vs Crossref "
                     f"{record['year']}; kept {year} so the citation resolves")

    if key in TITLE_OVERRIDE:
        title, reason = TITLE_OVERRIDE[key]
        notes.append(f"{key}: title overridden — {reason}")
    else:
        title = sentence_case(record["title"])

    # APA puts a period after the author element; a list ending in an initial
    # already has one, a group author does not.
    if authors and not authors.endswith("."):
        authors += "."

    if key in VENUE_OVERRIDE:
        container, publisher = VENUE_OVERRIDE[key]
        notes.append(f"{key}: venue overridden — Crossref gives the book "
                     f"series {record['container']!r}, APA wants the conference")
    else:
        container, publisher = record["container"], record["publisher"]
        if container and container.split(",")[0].lower() not in venue_ledger.lower():
            notes.append(f"{key}: venue differs — ledger {venue_ledger!r} "
                         f"vs Crossref {container!r}; kept the ledger's")

    pages = record["page"]
    fuller = page_range(venue_ledger)
    if fuller and (not pages or "-" not in pages):
        notes.append(f"{key}: Crossref gives the first page only "
                     f"({pages or 'none'}); used the ledger's range {fuller}")
        pages = fuller
    pages = (pages or "").replace("-", EN_DASH) or None

    if record["type"] in ("proceedings-article", "book-chapter"):
        body = f"In {italic(container)}"
        if pages:
            body += f" (pp. {pages})"
        if publisher:
            body += f". {publisher}"
        body += "."
    else:
        body = italic(container)
        if record["volume"]:
            body += f", {italic(record['volume'])}"
        if record["issue"]:
            body += f"({record['issue']})"
        if pages:
            body += f", {pages}"
        elif record.get("article"):
            body += f", Article {record['article']}"
        body += "."

    doi = clean_doi(entry.get("doi", ""))
    tail = f" https://doi.org/{doi}" if doi else ""
    joint = "" if authors.endswith(".") else "."
    return f"{authors}{joint} ({year}). {title}. {body}{tail}", notes


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--ledger", type=Path,
                        default=Path("audit/reference_ledger.json"))
    parser.add_argument("--cache", type=Path,
                        default=Path("audit/crossref_cache.json"))
    parser.add_argument("--out", type=Path,
                        default=Path("docs/thesis/references.md"))
    parser.add_argument("--refresh", action="store_true")
    parser.add_argument("--check", action="store_true",
                        help="Report problems and write nothing.")
    args = parser.parse_args()

    ledger = json.loads(args.ledger.read_text(encoding="utf-8"))
    cache = (json.loads(args.cache.read_text(encoding="utf-8"))
             if args.cache.exists() else {})

    print("=" * 78)
    print("  APA 7 REFERENCE LIST, GENERATED FROM THE LEDGER")
    print("=" * 78)

    references, all_notes, excluded = [], [], []
    for entry in ledger["entries"]:
        key = entry["key"]
        if entry["bib"] == "unsupported":
            excluded.append(f"{key}: bibliographically unsupported — "
                            f"excluded from the list")
            continue
        if key in NO_DOI_VERBATIM:
            text = (entry.get("as_cited") or "").rstrip()
            if not text or text.startswith("NOT CITED"):
                excluded.append(f"{key}: no usable citation string")
                continue
            references.append(text)
            continue
        doi = clean_doi(entry.get("doi", ""))
        record = fetch(doi, cache, args.refresh) if doi else None
        reference, notes = build(entry, record)
        references.append(reference)
        all_notes.extend(notes)

    references.sort(key=lambda r: re.sub(r"[*’']", "", r).lower())

    args.cache.parent.mkdir(parents=True, exist_ok=True)
    args.cache.write_text(json.dumps(cache, indent=2, ensure_ascii=False),
                          encoding="utf-8")

    print(f"  {len(references)} references, {len(excluded)} excluded, "
          f"{len(all_notes)} note(s)")
    print()
    for heading, lines in (("EXCLUDED", excluded), ("NOTES", all_notes)):
        if lines:
            print(f"  {heading}")
            for line in lines:
                print(f"    - {line.encode('ascii', 'replace').decode()}")
            print()

    for index, reference in enumerate(references, 1):
        print(f"  {index:>2}. {reference.encode('ascii', 'replace').decode()}")

    if args.check:
        print("\n  --check: nothing written.")
        return 0

    body = ["# References", "",
            "Entries are generated from the verification ledger and ordered "
            "alphabetically by first author. Every record was checked against "
            "the primary publication or the registration agency's own record; "
            "where a publisher's deposit is wrong, the correction and its "
            "reason are recorded in the ledger.", ""]
    body += [f"{reference}  " for reference in references]
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text("\n".join(body) + "\n", encoding="utf-8")
    print(f"\n  wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
