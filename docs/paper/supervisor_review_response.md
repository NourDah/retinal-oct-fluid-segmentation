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

## C. Needs computation — feasible, nothing refitted

1. **Intervals for the three aggregation differences.** Per-slice
   predictions are retained in `results/predictions/` (664 KB, one `.npz`
   per arm, seed and fold). The three differences can be bootstrapped the
   same way the existing figures are, and added to Fig. 4 and Table 4.
2. **A hierarchical bootstrap** resampling patients first and slices
   within them. Also computable from the retained predictions. This is the
   answer to his statistical objection rather than a disclosure of it.

Doing (1) is clearly worth it. Doing (2) converts an admitted weakness
into a result, but it is a new analysis on a frozen design, so what it
may and may not be used for needs settling before it is run, not after.

## D. The authors' call

**The title.** He proposes two replacements and prefers the more cautious.
His objections are fair: the present title is long, "move accuracy" is
awkward, and "controlled measurement" does overstate the separation. But
his preferred alternative, "Sensitivity of Retinal OCT Segmentation
Results to Patient Independence and Metric Aggregation", drops the
comparison with architecture, which is the paper's actual contribution.
A title that keeps the comparison and loses the overclaim would serve
better than either.

## E. One thing to put back to him

He asks for the loss function's clamp bounds, the Dice smoothing constant,
whether logits or probabilities were used, and how empty slices were
treated. These are in the frozen design document and in the code, and they
belong in the manuscript. That is a straightforward addition, not a
disagreement — but it will cost words, and the manuscript is already at
6,837. Which section he wants them in is worth asking.

## Order of work

1. The wording corrections in A. Cheap, and none of them weakens the paper.
2. The independence disclosure, in the paper, **and in the thesis and the
   deck**, where the same interval is currently load-bearing.
3. Intervals for the three aggregation differences; update Fig. 4 and
   Table 4.
4. The title, once the authors have chosen.
5. The hierarchical bootstrap, if it is to be done at all, with its
   purpose fixed in writing first.
