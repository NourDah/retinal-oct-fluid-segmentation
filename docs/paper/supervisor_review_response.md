# Assessment of the supervisor's review of 4 November 2026

Checked against the manuscript, the analysis scripts and the result files.
The review itself is transcribed in `supervisor_review_2026-11-04.md`.

**Summary.** The review is substantively right. Every phrase it quotes is
genuinely in the manuscript, and its two scientific objections both hold
when checked against the code rather than the prose. One of its requests
is already satisfied. One is a matter of taste that belongs to the
authors. Two require computation, and both are feasible from the retained
per-slice predictions without refitting anything.

The largest consequence is not in the paper. The objection about fold
independence applies with equal force to the thesis's H4 and to the
defence deck, where the interval that "excludes zero" is given weight it
cannot carry.

---

## A. Verified against the code, and he is right

**The ten fold differences are bootstrapped as if independent.**
`scripts/analysis_leakage.py` resamples the ten paired fold differences as
whole units, `n_units = 10` in `results/leakage_2D_analysis.json`. Each of
the ten models trains on nine of the same ten patients, so the ten
differences share training data almost completely, and the slice-level
evaluation sets are drawn from those same overlapping training patients.
The point estimate is unaffected. The interval is anti-conservative, and
"excludes zero" cannot be read as confirmatory. He is right, and the
manuscript does not currently say any of this.

**Figure 4 carries point estimates only.**
`results/leakage_aggregation_sensitivity.json` holds no intervals at all
for the three aggregation differences. A reader cannot tell whether the
sign reversal at −0.0271 is stable or the product of two or three folds.
He is right, and this is the figure the paper turns on.

**The causal language overreaches.** All four phrases he quotes are in the
manuscript: "pooling lifts the slice-level side", "favors the slice-level
side", "is what pooling does", "the aggregation rule alone moved it". The
+0.1369 is an algebraic difference between two contrasts whose evaluation
sets differ in patient composition, patient count, slice count and lesion
burden as well as in aggregation rule. Describing it as what pooling
*does* asserts a decomposition the design cannot support. He is right.

**"Reference standard" overstates what Grader 1 is.** It appears twice.
With inter-grader Dice at 0.4939 the annotation is one of two defensible
readings, not a standard. "Reference annotation" is the honest word.

**"Both are often unstated" is an unsupported universal.** It is in the
abstract. Nothing in this study surveys reporting practice in retinal OCT
segmentation, and the 400-paper study cited elsewhere is not specific to
it. The same applies to "Neither choice is commonly reported" in the
introduction, and to "what has not been measured, to our knowledge".

**"Nearly nine times" compares two different experiments.** 0.1098/0.0125
= 8.78 is arithmetically right, but the numerator comes from ten fits at
one seed and the denominator from ninety fits at three seeds. Descriptive,
not an effect-size ratio. *This wording is also in the thesis and on slide
24 of the defence deck.*

**"Pooled volumetric Dice" implies dense annotation.** Eleven of
sixty-one B-scans per patient carry masks. "Pooled patient-level Dice over
annotated B-scans" says what was computed.

**"Image tissue" reads badly**, and "near-duplicates" is stronger than
correlation warrants.

## B. Already done

He asks that the B-scan spacing be given as "approximately 118 to 128 μm
intervals in the cohort used here". The manuscript already says "118 to
128 micrometers in the cohort used here", with the citation. Only the
clause before it needs the grammatical repair.

## C. Needs computation

1. **Intervals for the three aggregation differences.** *Done, 4 Nov.*
   The ten fold-level differences each run recorded were bootstrapped the
   same way the existing figures are, and added to Table 4, Fig. 4 and
   the thesis's Table 4-10, with a leave-one-fold-out pass beside them
   that assumes no independence. Two of the three intervals contain zero.
2. **A hierarchical bootstrap** resampling patients first and slices
   within them. **This is not computable from what was retained, and the
   claim above that it was is withdrawn.** `results/predictions/` holds
   the architectural experiment only — three arms by three seeds by ten
   folds, eleven held-out slices each. `scripts/leakage_experiment.py`
   contains no prediction-saving of any kind, so the ten evaluation fits
   left nothing per-slice behind: `results/leakage_2D.json` records four
   aggregate Dice figures per run and no slice-level array. A hierarchical
   bootstrap of H4 therefore needs those ten fits run again, about
   ninety-five minutes of CPU at the 565 s mean per run the record shows
   (450 s is Subject_01 alone, the fastest of the ten).

   This is the second instance of a failure the thesis already records in
   §5-4: correcting the endpoint cost a re-run of ninety fits purely
   because nothing had been saved from which the correct statistic could
   be recomputed. The same omission now blocks the referee's request.

   What *is* computable today is the hierarchical interval for the
   architectural comparison, where the per-slice predictions were kept.
   It cannot stand in for H4's — a factor measured on one experiment
   does not transfer to another, which is the referee's own objection to
   the "nine times" ratio — but it establishes the direction and the
   rough scale of what the fold-level intervals understate.

**Before the H4 re-run is authorised**, note what it can do. The frozen
interval is anti-conservative; a correct one is wider. If it widens
through zero, H4's rejection becomes inconclusive and the thesis's
headline result changes shape. That is a reason to run it and report
whatever it shows, not a reason to avoid it — but it has to be agreed
in advance that the result is reported either way, and that the frozen
pre-specified analysis stays in the thesis beside it rather than being
replaced by a post hoc one.

## D. The authors' call

**The title.** He proposes two replacements and prefers the more cautious.
His objections are fair: the present title is long, "move accuracy" is
awkward, and "controlled measurement" does overstate the separation. But
his preferred alternative, "Sensitivity of Retinal OCT Segmentation
Results to Patient Independence and Metric Aggregation", drops the
comparison with architecture, which is the paper's actual contribution.
A title that keeps the comparison and loses the overclaim would serve
better than either.

## E. The loss function — done, 4 Nov

He asks for the clamp bounds, the Dice smoothing constant, whether logits
or probabilities were used, and how empty slices were treated. He is right
that the manuscript omitted all four, and nothing needed to be asked: the
thesis already states every one of them in §3-5, with the clamp inside the
weight formula, s = 1 inside the Dice formula, softmax probabilities as
the Dice term's argument, and the skip rule in the sentence above. Only
the paper's compressed version had dropped them.

§2.4 now gives: an equal split between cross-entropy and Dice; the
cross-entropy on raw logits, weighted by the inverse square root of pixel
frequency, normalised to mean 1.0 and clamped to 1/50 to 50, measured on
each fold's training subset from at most 200 sampled items; the Dice term
on softmax probabilities rather than thresholded labels, smoothing 1.0 in
both numerator and denominator; and the empty-slice rule — a class absent
from the annotation with summed predicted probability at most 0.5
contributes no term, so an empty slice is not scored 1.0, while a class
predicted above that mass is retained so hallucination is penalised.

Fifteen checks in `verify_paper.py` now read those six constants out of
`training/losses.py` and compare them with the sentences, so the paper and
the code cannot drift apart on this again.

## Status, 4 November

| Item | State |
| --- | --- |
| A. Wording corrections | Done |
| B. B-scan spacing | Was already there; clause repaired |
| C.1 Intervals on the three differences | Done, with a deletion check beside them |
| C.2 Hierarchical bootstrap | Done for the architectural comparison; H4's needs its ten fits re-run |
| D. The title | Open — the authors' |
| E. Loss function | Done |

## Order of work

1. The wording corrections in A. Cheap, and none of them weakens the paper.
2. The independence disclosure, in the paper, **and in the thesis and the
   deck**, where the same interval is currently load-bearing.
3. Intervals for the three aggregation differences; update Fig. 4 and
   Table 4.
4. The title, once the authors have chosen.
5. The hierarchical bootstrap, if it is to be done at all, with its
   purpose fixed in writing first.
