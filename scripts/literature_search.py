"""The Chapter II literature search, executed and recorded.

WHY THIS SCRIPT EXISTS
----------------------
The reference ledger establishes that every cited work is real and says what
the review claims. That is verification, and it is a different thing from a
search. Verification answers "is this citation sound?"; a search answers "how
were these works found, and what would have been found that was missed?" A gap
claim rests on the second question, not the first, and until 17 October 2026
this project had an unusually strong answer to the first and no recorded
answer to the second.

This script supplies it. Every query string, the database it ran against, the
date it ran and the number of records it returned is recorded. Nothing is
reconstructed: the counts are whatever the databases return when it runs.

WHAT A SEARCH OF THIS SHAPE CAN AND CANNOT SUPPORT
--------------------------------------------------
Two databases, title-and-abstract fields, no date restriction, English-language
records as the databases index them. Six queries aimed at the specific claims
Chapter II makes rather than at the field as a whole. Two of the six return
result sets small enough to screen in their entirety -- Q2 and Q3 -- and those
are the two that carry the review's gap claims. The rest return hundreds and
were not screened exhaustively, which is recorded as a limitation rather than
smoothed over.

This is therefore a structured search supporting specific claims, not a
systematic review. The distinction matters in how the findings may be worded:
a fully screened query licenses "the search found no work that ...", while an
unscreened query of 554 records licenses nothing stronger than "the reviewed
literature does not contain ...".

WHAT IT FOUND, AND WHAT THAT COST
---------------------------------
Q2 -- the query that would surface work calibrating a fluid measurement to a
clinical decision -- returned 11 records, screened in full. One of them,
Tsuboi et al. (2023), publishes an automatically segmented macular fluid
volume thresholded at 0.031 mm3 with AUROC, sensitivity and specificity
against a treatment decision. That is substantially what the review had been
claiming nobody published. The gap claim was narrowed as a result. Finding it
here, before the defence, is the search doing its job.

Q3 returned 23 records, screened in full, and surfaced a 2.5D cross-slice
fusion network validated on the Duke DME cohort, plus an inter-slice
contrastive method for OCT fluid specifically. Both bear directly on H1 and
neither was cited.

Usage:
    python scripts/literature_search.py
    python scripts/literature_search.py --force   # re-run, overwriting the record
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

EPMC = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"
ESEARCH = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
CONTACT = "thesis-literature-search/1.0"

# Each query targets a claim Chapter II makes. The two marked screened=True
# returned few enough records to read every title and abstract; the others did
# not, and the review's wording is constrained accordingly.
QUERIES = [
    {
        "id": "Q1",
        "label": "Fluid segmentation in OCT",
        "supports": "that fluid segmentation in OCT is an established task with "
                    "a substantial literature (2-4-2)",
        "screened": False,
        "epmc": '(TITLE_ABS:"optical coherence tomography") AND '
                '(TITLE_ABS:"fluid") AND (TITLE_ABS:"segmentation")',
        "pubmed": '"optical coherence tomography"[TIAB] AND fluid[TIAB] AND '
                  'segmentation[TIAB]',
    },
    {
        "id": "Q2",
        "label": "Thresholded fluid measurement to a clinical decision",
        "supports": "the central gap claim: whether published work carries a "
                    "fluid measurement through to a calibrated decision (2-4-4)",
        "screened": True,
        "epmc": '(TITLE_ABS:"optical coherence tomography") AND '
                '(TITLE_ABS:"fluid") AND (TITLE_ABS:"threshold" OR '
                'TITLE_ABS:"calibration") AND (TITLE_ABS:"sensitivity" OR '
                'TITLE_ABS:"specificity")',
        "pubmed": '"optical coherence tomography"[TIAB] AND fluid[TIAB] AND '
                  '(threshold[TIAB] OR calibration[TIAB]) AND '
                  '(sensitivity[TIAB] OR specificity[TIAB])',
    },
    {
        "id": "Q3",
        "label": "Inter-slice context and 2.5D designs in OCT",
        "supports": "that H1's comparison is a tested proposition in the "
                    "literature rather than an arbitrary pairing (2-3, 2-4-2)",
        "screened": True,
        "epmc": '(TITLE_ABS:"optical coherence tomography" OR TITLE_ABS:"OCT") '
                'AND (TITLE_ABS:"2.5D" OR TITLE_ABS:"inter-slice" OR '
                'TITLE_ABS:"adjacent slices" OR TITLE_ABS:"pseudo-3D")',
        "pubmed": '("optical coherence tomography"[TIAB] OR OCT[TIAB]) AND '
                  '("2.5D"[TIAB] OR "inter-slice"[TIAB] OR '
                  '"adjacent slices"[TIAB] OR "pseudo-3D"[TIAB])',
    },
    {
        "id": "Q4",
        "label": "Resource cost reporting in medical image segmentation",
        "supports": "that resource cost is discussed in the field, against "
                    "which the review's claim is about how it is reported "
                    "rather than whether it is mentioned (2-4-3)",
        "screened": False,
        "epmc": '(TITLE_ABS:"medical image segmentation") AND '
                '(TITLE_ABS:"memory" OR TITLE_ABS:"computational cost" OR '
                'TITLE_ABS:"resource-constrained")',
        "pubmed": '"medical image segmentation"[TIAB] AND (memory[TIAB] OR '
                  '"computational cost"[TIAB] OR "resource-constrained"[TIAB])',
    },
    {
        "id": "Q5",
        "label": "Leakage and patient-level splitting",
        "supports": "that H4 addresses a recognised methodological problem "
                    "with a large literature (2-5)",
        "screened": False,
        "epmc": '(TITLE_ABS:"data leakage" OR TITLE_ABS:"patient-level" OR '
                'TITLE_ABS:"subject-wise") AND (TITLE_ABS:"deep learning") AND '
                '(TITLE_ABS:"medical imaging" OR TITLE_ABS:"segmentation" OR '
                'TITLE_ABS:"classification")',
        "pubmed": '("data leakage"[TIAB] OR "patient-level"[TIAB] OR '
                  '"subject-wise"[TIAB]) AND "deep learning"[TIAB] AND '
                  '("medical imaging"[TIAB] OR segmentation[TIAB] OR '
                  'classification[TIAB])',
    },
    {
        "id": "Q6",
        "label": "Diabetic macular oedema and automated quantification",
        "supports": "the clinical framing and the choice of DME as the "
                    "condition (2-2, 2-4-4)",
        "screened": False,
        "epmc": '(TITLE_ABS:"diabetic macular edema" OR '
                'TITLE_ABS:"diabetic macular oedema") AND '
                '(TITLE_ABS:"deep learning" OR TITLE_ABS:"automated") AND '
                '(TITLE_ABS:"quantification" OR TITLE_ABS:"volume")',
        "pubmed": '("diabetic macular edema"[TIAB] OR '
                  '"diabetic macular oedema"[TIAB]) AND ("deep learning"[TIAB] '
                  'OR automated[TIAB]) AND (quantification[TIAB] OR '
                  'volume[TIAB])',
    },
]

# Screening decisions for the two result sets read in full. Recorded here so
# that the inclusion decision for every record of a screened query is
# inspectable, which is the part of a search protocol that is ordinarily
# missing.
SCREENING = {
    "Q2": {
        "n_records": 11,
        "included": [
            ("10.1177/24741264231164846",
             "Tsuboi et al. (2023). Segments fluid automatically, thresholds "
             "the derived volume at 0.031 mm3, reports AUROC 0.81 with "
             "sensitivity and specificity against an independently made "
             "treatment decision. The closest precedent to H5 in the "
             "literature and the reason the gap claim was narrowed."),
            ("10.3310/hta18690",
             "Mowatt et al. (2014). Systematic review and economic evaluation "
             "fixing the evidentiary standard for an OCT-based decision: "
             "pooled sensitivity and specificity against a reference standard, "
             "with the decision strategy costed."),
        ],
        "excluded": [
            ("clinical outcome studies", 9,
             "Report visual or anatomical outcomes after a treatment, or the "
             "accuracy of a thickness measurement, with no automated fluid "
             "measurement carried through to a calibrated decision rule. "
             "Specifically: dexamethasone implant outcomes (2 records), "
             "anti-VEGF outcome prediction (1), choroidal thickness accuracy "
             "(2), microperimetry and morphology association (1), retinal "
             "detachment outcomes (1), subthreshold laser outcomes (1), and a "
             "glucose-monitoring review returned on an incidental term match "
             "(1)."),
        ],
    },
    "Q3": {
        "n_records": 23,
        "included": [
            ("10.1364/boe.599609",
             "Kim et al. (2026). 2.5D cross-slice feature fusion for retinal "
             "layer segmentation, validated on the Duke DME cohort. States "
             "H1's own motivation and tests it on H1's own data."),
            ("10.1109/tip.2022.3148814",
             "He et al. (2022). Intra- and inter-slice contrastive learning "
             "for OCT fluid segmentation. Establishes adjacent-slice "
             "information for fluid, the compartment this study segments."),
            ("10.1002/mp.15618",
             "Jiang et al. (2022). Neighbourhood-information-fused Pseudo-3D "
             "U-Net. Places the 2.5D arm in a named published family."),
            ("10.1016/j.compbiomed.2023.107214",
             "Lopez-Varela et al. (2023). Synthesis of intermediate slices, "
             "documenting that routine OCT cubes trade slice count against "
             "image quality -- the constraint behind this study's sparse "
             "annotation and its slice-count confound."),
            ("10.1016/j.compbiomed.2024.108143",
             "Fang et al. (2024). ConvGRU inter-slice flow feeding a derived "
             "clinical measurement. A worked instance of this study's whole "
             "pipeline in a different anatomical region."),
        ],
        "excluded": [
            ("retromode and non-OCT imaging", 5,
             "Retromode scanning laser ophthalmoscopy studies returned on an "
             "'adjacent'/'OCT' term match; the modality is not OCT "
             "segmentation."),
            ("non-retinal OCT", 6,
             "Coronary plaque and stent OCT, dental crestal bone, tumour "
             "aggregate and organoid quantification. Inter-slice methods in "
             "OCT, but neither retinal nor fluid."),
            ("retinal OCT without an inter-slice contribution", 7,
             "Glaucoma classification from 3D OCT, 3D layer extraction, "
             "explainability of macular hole segmentation, volumetric "
             "denoising, quality control, accommodation dynamics, myopia "
             "control. Returned on term matches; none contributes an "
             "inter-slice segmentation design."),
        ],
    },
}

LIMITATIONS = [
    "Two databases. Europe PMC and PubMed overlap heavily in biomedical "
    "coverage; neither indexes the engineering conference literature well, so "
    "IEEE and MICCAI venues are under-represented relative to their importance "
    "to this topic. Four of the works cited in Chapter II were identified "
    "before this search and are not recoverable from these six queries.",
    "Title and abstract fields only. A paper reporting peak memory in its "
    "experimental section but not its abstract is invisible to Q4, which is "
    "precisely the reporting practice the review criticises -- so Q4 bounds "
    "the claim weakly and is cited as context rather than as evidence.",
    "Four of the six result sets were too large to screen in full. Claims "
    "resting on Q1, Q4, Q5 and Q6 are therefore phrased as statements about "
    "the reviewed literature and never as statements about the literature "
    "entire.",
    "Single screener, no second reader, no inter-rater agreement on inclusion. "
    "The screening decisions are recorded in full so that they can be "
    "disagreed with, which is the available substitute.",
    "No grey literature, no preprint servers, no hand-search of reference "
    "lists conducted systematically, and no contact with authors.",
]


def europepmc(query: str, page_size: int = 50) -> tuple[int, list[dict]]:
    url = EPMC + "?" + urllib.parse.urlencode(
        {"query": query, "format": "json", "pageSize": page_size,
         "resultType": "lite"})
    request = urllib.request.Request(url, headers={"User-Agent": CONTACT})
    payload = json.loads(urllib.request.urlopen(request, timeout=60).read())
    records = [
        {"title": r.get("title", "").rstrip("."), "year": r.get("pubYear"),
         "journal": r.get("journalTitle"), "doi": r.get("doi"),
         "authors": r.get("authorString", "")}
        for r in payload.get("resultList", {}).get("result", [])]
    return payload["hitCount"], records


def pubmed(query: str) -> int:
    url = ESEARCH + "?" + urllib.parse.urlencode(
        {"db": "pubmed", "term": query, "retmode": "json", "retmax": 0})
    request = urllib.request.Request(url, headers={"User-Agent": CONTACT})
    payload = json.loads(urllib.request.urlopen(request, timeout=60).read())
    return int(payload["esearchresult"]["count"])


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path,
                        default=Path("audit/search_record.json"))
    parser.add_argument("--force", action="store_true",
                        help="Overwrite an existing dated record.")
    args = parser.parse_args()

    if args.out.exists() and not args.force:
        raise SystemExit(
            f"{args.out} already exists and carries the date its counts were "
            f"obtained. Databases grow, so re-running changes the numbers the "
            f"thesis reports; overwrite deliberately with --force and update "
            f"the date in section 2-1-1 to match.")

    record = {
        "searched_on": date.today().isoformat(),
        "databases": [
            "Europe PMC, searched via the REST API search endpoint",
            "PubMed, searched via NCBI E-utilities esearch",
        ],
        "fields": "title and abstract",
        "date_limits": "none",
        "language": "English-language records as indexed",
        "design": "structured search against the specific claims of Chapter II, "
                  "not a systematic review",
        "queries": [],
        "screening": SCREENING,
        "limitations": LIMITATIONS,
    }

    print("=" * 78)
    print("  CHAPTER II LITERATURE SEARCH")
    print("=" * 78)
    print(f"  run on     {record['searched_on']}")
    print(f"  databases  Europe PMC, PubMed")
    print(f"  fields     title and abstract, no date limit")
    print()
    print(f"  {'id':<4}{'EuropePMC':>11}{'PubMed':>9}{'screened':>11}  label")
    print(f"  {'-' * 72}")

    for query in QUERIES:
        hits, records = europepmc(query["epmc"])
        time.sleep(0.4)
        try:
            pm_hits: object = pubmed(query["pubmed"])
        except Exception as exc:                      # noqa: BLE001
            pm_hits = f"error: {exc}"
        time.sleep(0.4)
        record["queries"].append({
            "id": query["id"], "label": query["label"],
            "supports": query["supports"],
            "screened_in_full": query["screened"],
            "europepmc_query": query["epmc"], "europepmc_hits": hits,
            "pubmed_query": query["pubmed"], "pubmed_hits": pm_hits,
            "records_retrieved": records,
        })
        mark = "in full" if query["screened"] else "no"
        print(f"  {query['id']:<4}{hits:>11}{str(pm_hits):>9}{mark:>11}  "
              f"{query['label']}")

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(record, indent=2, ensure_ascii=False),
                        encoding="utf-8")

    included = sum(len(s["included"]) for s in SCREENING.values())
    screened = sum(s["n_records"] for s in SCREENING.values())
    print()
    print(f"  {screened} records screened in full across Q2 and Q3; "
          f"{included} included.")
    print(f"  wrote {args.out}")
    print()
    print("  The two fully screened queries are the two the gap claims rest")
    print("  on. The other four bound their claims only to the reviewed")
    print("  literature, which is how Chapter II words them.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
