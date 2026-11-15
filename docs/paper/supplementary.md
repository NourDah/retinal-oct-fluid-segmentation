# Supplementary material

*Patient Independence, Metric Aggregation, and Architecture Effects in
Retinal OCT Fluid Segmentation.* Nour Mostapha Daher and Ali El Moussaoui.

This file holds material moved out of the main manuscript on review: the
operational detail behind Recommendation 4, the full account of generative-AI
use, and the pointer to the protocol-deviation audit trail. Nothing here is
required to follow the argument of the paper, and no result depends on it.

---

## S1 Storage and run-time figures behind Recommendation 4

Recommendation 4 asks that held-out predictions, targets and identifiers be
retained whenever data-governance constraints permit, and states that the cost
of doing so was negligible while the cost of not doing so was two complete
reruns. The figures are these.

**What retention costs.** The retained per-slice predictions, targets and
identifiers of the 90 architectural fits occupy 478,557 bytes as compressed
NumPy archives. Those of the 30 evaluation-design fits occupy 376,348 bytes.
The two sets are counted separately because they come from different
experiments.

**What the first omission cost.** The architectural sweep originally saved no
prediction arrays. When the declared pooled endpoint was found to have been
computed as a mean of per-batch scores (Sec. 2.7.1), the correct statistic
could not be recomputed from what had been kept, so all 90 fits were refitted.

**What the second omission cost.** The ten evaluation-design fits of Sec. 2.4
saved no per-slice output either. Answering the objection to their dependence
structure therefore required fitting them again. That rerun reproduced the ten
seed-42 fits exactly and extended the experiment to seeds 43 and 44, for 30
fits and roughly four hours of CPU time on the host described in Sec. 2.8, to
produce the 376,348 bytes the first run could have written for nothing.

The cost of saving is known in advance and trivial. The cost of not saving is
discovered later and is a rerun.

---

## S2 Generative AI use: the categories of prompt

Sec. 2.8 states that Claude (Anthropic) was used to assist with manuscript
drafting, language editing, and generation of analysis and figure-production
scripts under author direction, and sets out the limits of that use. The
prompts fell into four categories:

1. Requests to draft or revise a named section of the manuscript.
2. Requests to write or to run a named analysis or verification script.
3. Requests to check stated figures against the per-fit result files and to
   report any mismatch.
4. Requests to reduce repetition in the prose.

The scripts written under category 2 include the aggregation sensitivity
analysis of Sec. 2.5, the two-level bootstrap of Sec. 2.6.1, and the
verification scripts that re-check every figure in the manuscript against the
per-fit result files. The authors reviewed each script, executed it themselves
and read its output. No AI tool generated, selected, altered or filtered any
research datum, and none set a hypothesis, an endpoint, an aggregation rule, a
threshold or a model-selection criterion.

---

## S3 Protocol-deviation audit trail

Sec. 2.7.1 summarizes three implementation defects found during the study:
the checkpoint-selection leak, incomplete random-number control, and the
batch-dependent endpoint. The full audit trail for each — the diagnostic
output that established it, the commit that corrected it, the runs that were
discarded, and the determinism checks that followed — is in the released
repository under `audit/`, together with the frozen design document and its
amendment record.
