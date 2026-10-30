# Appendix A — The frozen design

The design was frozen before any experiment ran and fixed at revision 37 as subsequently amended. The complete document runs to some twelve thousand words and is retained electronically as the frozen design document, together with the module the experiments import, from which the constants below are taken rather than transcribed.

## A-1. Frozen parameters

**Table A-1. The frozen parameters.**

| Parameter | Value |
| --- | --- |
| Image size | 256 × 256 px |
| Segmentation classes | 2 (background, intraretinal fluid) |
| 2.5D window | K = 3, i.e. 2K+1 = 7 contiguous B-scans |
| Encoder initialisation | ImageNet-pretrained |
| Learning rate | 0.001 (Adam, no scheduler) |
| Batch size | 4 × 2 accumulation = 8 effective |
| Epoch budget | maximum 100, minimum 20, patience 15 |
| Selection tolerance | 1e-06 |
| Seeds | 42, 43, 44 |
| Arms | 2D:resnet18; 2.5D:resnet18; 2D:resnet50 |

## A-2. Frozen rules

**Splitting.** Nested leave-one-patient-out, ten outer folds. Within each fold eight patients train, one is the inner-validation set driving early stopping and checkpoint selection, and one is the held-out test set, read once after the weights are fixed. Patient-level disjointness is asserted in code.

**Selection.** The checkpoint is the epoch of highest inner-validation macro Dice, ties breaking to the earliest such epoch at a tolerance of 1e-6. Training loss is never consulted.

**Stopping.** Early stopping on the same signal and tolerance, patience 15 epochs, minimum 20, maximum 100.

**Loss.** Cross-entropy weighted by measured pixel frequency as the inverse square root of frequency, normalised to mean 1.0 and clamped, plus a macro soft Dice term excluding background. Weights are measured on each fold's training subset alone.

**Augmentation.** None. The design gave the physics as its reason: speckle is multiplicative and orientation carries anatomical meaning. §3-5 states the governing reason, that any transform would have to be applied identically to all three arms to leave the comparison intact.

**Primary endpoint.** Per-patient intraretinal fluid Dice, background excluded, aggregated as pooled volumetric Dice: one ratio over the union of a patient's annotated slices, never a mean of per-slice scores.

**Resource endpoints.** Peak resident memory of the host process, with the batch size it was measured at recorded beside it, and per-epoch wall-clock. One fit per process.

**Statistical plan.** Estimation with confidence intervals, not significance testing. Patients are the resampling unit, paired across arms; percentile bootstrap at 10,000 resamples, with BCa reported beside it. An interval containing zero is reported as inconclusive and never as equivalence.

**H5 statistic.** Peak single-B-scan intraretinal fluid area in pixels on each scan's native grid, chosen because slice count is confounded with class in the validation cohort.

**H5 rule.** Youden's J on the calibration half, locked with its provenance before the held-out half is read. The held-out half is read exactly once.

## A-3. What would invalidate a result

The design declared in advance the circumstances under which a result must be discarded rather than reported: a disjointness violation between the training, inner-validation and held-out sets; a run whose selected epoch is undefined; a fit that reaches the epoch cap, since its stopping point would then be set by the budget rather than by the data; and any departure of the running configuration from the frozen parameters above, which `check_run_parameters` tests at the start of every fit. Chapter IV reports which of these were applied and what each discard cost.

# Appendix B — Amendment log

The design was frozen before any experiment ran, so every subsequent change is recorded with the authority it was made under and the evidence it rests on. The complete log is retained electronically with the study's other records. One amendment was made.

## B-1. Amendment 1

Design revision 36 → 37. Made on review, in response to a convergence problem reported the previous day: a diagnostic showed macro Dice still moving by up to 0.49 between the last two recorded epochs, which meant the epoch cap, not the data, was deciding where training stopped.

At the time of the amendment no arm fits had been run, no calibration outcome had been computed or inspected, and the only training results in existence were a ten-run leakage diagnostic. The amendment therefore preceded every result it could have influenced.

**Table B-1. Amendment 1: the epoch budget before and after.**

| Parameter | Was | Now |
| --- | --- | --- |
| Maximum epochs | 40 | **100** |
| Minimum epochs | 15 | **20** |
| Early-stopping patience | 8 | **15** |

The amendment also resolved three inconsistencies internal to the frozen document: a learning rate given as 1e-4 in one section and 1e-3 in another, resolved to 1e-3, the value the code had always used; the phase to which H5 belonged; and a stale row in the application mapping. It was necessary rather than cautious — under the corrected implementation one arm selected epoch 42 and another epoch 54, neither of which the old cap could have reached.

## B-2. Divergences found while implementing the amendment

These were not part of the amendment as directed. They were found while routing the leakage experiment through the amended rule, and are recorded rather than fixed quietly. The principal one: the leakage experiment was not running the frozen training configuration at all. It carried a duplicate training loop that had drifted to an unweighted loss and an effective batch of 4, where the frozen design fixes a frequency-weighted cross-entropy plus soft Dice at an effective batch of 8, while its documentation claimed the defaults matched. It now calls the same function the ninety arm fits use, so the optimism it measures is the optimism of the procedure actually reported. That also explained a failure the review had asked about: one diagnostic run reported a macro Dice of exactly zero on both evaluation sets, which is what an unweighted cross-entropy yields on data that is above 99% background, because predicting background everywhere minimises it.

## B-3. What the amendment did not change

Nothing in the following was touched, then or since: the five hypotheses and their wording; the primary and secondary endpoints; the H5 decision statistic and the frozen calibration and held-out split; the three arms and their encoders; nested leave-one-patient-out with ten outer folds; the three seeds; the fold and inner-patient construction rules; the model-selection principle; image size, batch size and accumulation; the no-augmentation policy; the class-weight formula; the statistical plan; and the definition of what would invalidate a result.

## B-4. Factual corrections

A factual correction changes a statement about a measurement rather than changing the design, so unlike an amendment it needs no approval. It is recorded all the same, and preserves the superseded wording. Table B-2 names each one. The headings below are read from the amendment log rather than transcribed, so this appendix cannot report a different number of them from the log it condenses.

**Table B-2. The four factual corrections.**

| # | What was corrected |
| --- | --- |
| 1 | the 2.5D memory cost in the compute-budget table |
| 2 | the 2.5D memory figure restated with its uncertainty |
| 3 | two figures corrected in place |
| 4 | the per-epoch within-arm ranges |

The one the thesis discusses at length is the first: the frozen compute-budget table had estimated the 2.5D arm's additional memory at +113 MB. The measurement returned +6.3 MB in median peak, for the reason the design's own methods note had given in advance: only the stem convolution widens from one input channel to seven, and every activation after it is identical. The table was corrected and the original wording retained.

# Appendix C — Reference verification ledger

Every reference was checked against the primary publication or the registration agency's own record rather than against a search result. Bibliographic correctness and the correctness of what the review claims about a paper were recorded separately, because they fail separately: a citation can be bibliographically perfect and attached to a claim the paper does not make.

The ledger holds 49 entries. The complete ledger, with the verification note for each entry, is retained electronically as `audit/reference_ledger.json` and `audit/reference_ledger.csv`, and is regenerated by `scripts/reference_ledger.py`. The table below carries the verdicts; it does not reproduce the notes.

## C-1. Verdict counts

**Table C-1. Verification verdict counts.**

| Verdict | Bibliographic record | Content claim |
| --- | --- | --- |
| verified | 41 | 43 |
| corrected | 7 | 4 |
| unsupported | 1 | 1 |
| n/a | — | 1 |

A content claim is verifiable only against the sentence that makes it, so while the chapters were unwritten thirty entries stood bibliographically verified with their claim undecided. They were closed on a second pass once the chapters existed: each citing sentence was located in the finished text and read against what the entry records its source as supporting. The second pass did not read the sources again. It established that the thesis asserts what the entry records and no more, and it found two defects of its own — a reference named in 3-4-1 without a citation, and one recorded as used in 2-5 while only 2-1-1 cited it — both of which were repaired in the text.

## C-2. Entries requiring correction, withdrawal or action

**Table C-2. Entries requiring correction, withdrawal or action.**

| Key | Bibliographic | Claim | Outcome |
| --- | --- | --- | --- |
| AlAmiry2024 | corrected | verified | Done. Duke claim restored with the dataset distinction stated. |
| Bogunovic2019 | verified | corrected | Done, and verified against the rendered thesis. The summary-table cell now records that the paper makes no statement about memory or VRAM, and 2-4-3 says so explicitly, attributing the earlier memory claim to this review rather than to the paper. |
| Kermany2018 | corrected | corrected | Done, and verified against the rendered thesis. The architecture is named as Inception-v3 in three places -- the body of 2-4-1, the Kermany row of Table 2-4, and entry P022 of the screening table -- and the string VGG16 appears nowhere in the document. |
| Memis2025 | corrected | verified | Done. Cite the accuracy rather than the AUC. |
| Muchuchuti2026 | corrected | verified | Done. Bibliographic fields corrected, and the 26.8% GFLOPs figure is cited in Table 2-4 and discussed in 4-8-2 as the nearest prior work on the resource axis. |
| Rabbani2021 | unsupported | unsupported | Done -- removed. The reference appears nowhere in the thesis; the sentence that cited it was rewritten around Rasti et al. (2023), which exists and is verified. Both verdicts stay unsupported: removing a reference that does not exist does not make it exist. |
| Shahzadi2024 | corrected | verified | Done. Bibliographic fields corrected, and the disambiguation proved unnecessary: the name OCTNet is not used anywhere in the thesis, so there is nothing to confuse with the 2021 paper of the same name, which this thesis does not cite. |
| Venhuizen2018 | corrected | corrected | Done. Body text now names all four devices. |
| Wang2023 | corrected | corrected | Done. Body text now says knowledge distillation for mobile deployment, and names the dataset as the authors' own. |

9 of 49 entries required a correction, a withdrawal or an outstanding action. The remainder verified as first written.

## C-3. The entry that was removed

**Rabbani2021.** No such publication could be located in any form: the identifier does not resolve, and neither the title nor the author combination returns a record. It was removed from the review rather than retained with a caveat, and the sentence that cited it was rewritten around a reference that exists.

