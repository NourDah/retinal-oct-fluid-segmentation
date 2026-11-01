# Frozen design — Phase 1

This is the design that fixed the hypotheses, endpoints, splitting scheme,
loss, model-selection rule, statistical plan and invalidation conditions
before any experiment ran. It is the document referred to in the
manuscript's reproducibility section and in its data-availability
statement.

**What this file contains, and what it does not.** It carries the design
itself and the substance of every amendment to it. Omitted is the
administrative record that surrounded the original — the review and
scheduling material belonging to the degree programme, and the calendar
dates attached to it — which bears on how the work was managed rather
than on what it measured. Nothing about what the study would do, measure
or report has been removed. The amendments appear in sequence and are
numbered; `protocol_amendments.md` is the running log of them.

Where an entry records that an earlier wording was wrong, the wording and
the reason are kept, because a design document whose corrections are
invisible is worth less than one that shows them.

---

## 1 Scope

Phase 1 is a measurement study on one task: intraretinal fluid
segmentation in retinal OCT, comparing two-dimensional against
two-and-a-half-dimensional input at matched encoder and matched effective
batch size, with the resource cost of each measured alongside its
accuracy.

The contribution is the measured accuracy–resource frontier, not a
framework. The application is the instrument that produces it.

There is no three-dimensional arm. A reduced-resolution 3D run was
rejected because a degraded arm is not a fair comparator, and the Duke
cohort's sparse annotation cannot supply dense volumetric supervision in
any case. The infeasibility is reported as a finding rather than left as
an omission.

---

## 2 Research questions and hypotheses

Four research questions frame the empirical chapters. Each carries one or
more hypotheses, stated so that they can come back false, with the
consequence of a negative result named. All of them are fixed before the
runs begin: a hypothesis written after seeing results is HARKing, and with
ten subjects a reader will be alert to it.

### RQ1 — Does inter-slice context improve fluid segmentation enough to justify its cost?

**H1 (core) — estimation, not a superiority test.** At matched encoder,
image size and effective batch size, 2.5D at K = 3 changes per-patient IRF
Dice relative to 2D by an amount to be estimated with a confidence
interval.

An earlier wording predicted a gain smaller than seed variability and then
proposed a superiority test, which cannot be powered at this sample size.
That contradiction is resolved by reporting H1 as estimation.

**H2 (core) — Pareto dominance, not a ratio.** Across the three arms, one
configuration dominates another when it is at least as accurate at no
greater peak resident memory. Where neither dominates, incremental
cost-effectiveness is reported with bootstrap uncertainty.

An earlier ΔDice-per-megabyte formulation is unstable when the memory
difference is small, and a smoke run suggested it would be: 2D to 2.5D
cost about 9.5 MB at 128², so a ratio would be dominated by the noise in
its denominator. Pareto dominance plus a bootstrapped incremental cost
needs no such division.

### RQ2 — What memory budget justifies which architecture?

**H3 (secondary, host-specific) — an empirical crossover under tested
conditions.** If a memory budget exists at which the Pareto-optimal arm
changes, it is reported as a crossover observed on one host with three
arms, never as a generalisable threshold.

With a single CPU-only machine and three configurations, any such value
may be an artifact of the hardware rather than a property of the
architectures. The selection rule in `app/gpu.py` is therefore a
host-specific policy prototype whose thresholds stay explicitly
uncalibrated.

### RQ3 — How much does splitting protocol inflate reported performance, and does it do so asymmetrically across dimensionality?

**H4 (core, cheapest, strongest).** Slice-level splitting inflates
apparent macro Dice for both arms, and more for 2.5D, because validating
slice *N* feeds the model training slices *N*−K to *N*+K as input. Null:
the inflation attributable to slice-level splitting is equal for 2D and
2.5D.

If true, a portion of the published 2.5D literature is optimistic, which
is a methodological finding in its own right.

### RQ4 — Can a clinically useful volume-level finding be derived from segmentation alone?

**H5.** A volume-level DME finding thresholded on peak single-B-scan IRF
area separates DME eyes from controls on an independent cohort, at a
sensitivity and specificity to be estimated with confidence intervals on a
held-out half.

The statistic was summed IRF volume before the Noor cohort was examined
and was changed to peak single-B-scan area on the finding that slice count
is confounded with class in that cohort: controls average 31.7 B-scans
against 22.1 for cases, so any statistic summed over slices partly
measures the scan protocol rather than the eye. The change was made before
any Noor outcome was computed or inspected.

H5 had been withdrawn earlier because Duke has no negative volumes — all
ten subjects are DME cases, so no rule-out threshold could be calibrated.
The Noor Eye Hospital cohort supplies the negatives, and the hypothesis
returns with a data source and a protocol.

**What H5 does not claim.** The finding is a thresholded measurement of
segmented fluid, reported as "IRF present, consistent with DME", never as
a diagnosis. An earlier 0.95 sensitivity target is dropped: it was set
without clinical rationale, prevalence or a confidence bound, so the
sensitivity achieved is estimated and reported, not asserted in advance.

**What H5 validates, stated precisely.** H5 is not segmentation validation
and must not be described as such anywhere. The Noor cohort carries one
diagnosis label per volume and no pixel masks, so no Dice, no boundary
error and no segmentation accuracy of any kind can be computed on it. What
H5 evaluates is narrower: whether a decision rule applied to predicted IRF
separates the selected DME volumes from the selected control volumes in
this cohort.

It is also not diagnostic-device validation. The cohort was assembled for
a classification study, not sampled to represent a screening population;
prevalence here is 50% by construction and nothing like a clinic's.

**Reporting, fixed in advance.** Sensitivity and specificity, each with an
exact (Clopper–Pearson) two-sided 95% confidence interval, and the full
2 × 2 confusion matrix given as four counts, not as percentages alone.
With 25 cases and 25 controls in the held-out half the intervals will be
wide — roughly ±0.2 around a point estimate near 0.9 — and that width is
part of the result, not a defect to be narrowed by pooling the two halves.

**Three limitations are reported with the result**, not in a separate
caveats list. Some clinically diagnosed DME eyes may carry no intraretinal
fluid detectable on these B-scans, so a miss is not necessarily a
segmentation failure. Excluding dry AMD narrows the negative spectrum to
healthy eyes only, and a specificity measured against healthy controls is
optimistic relative to one measured against the eyes a clinic actually
sends for OCT. And the cohort is single-centre and single-vendor, as is
Duke, so nothing here speaks to cross-vendor behaviour.

Neither the model nor the threshold may be adjusted after the held-out
results are seen. **The held-out half is evaluated once.**

---

## 3 The frozen experiment table

Everything in this section is fixed before the first run. Nothing here may
change after results are seen; a change afterwards is HARKing and
invalidates the inference.

### 3.1 Data

| Item | Frozen value |
| --- | --- |
| Source | Chiu et al. 2015, *Biomed. Opt. Express* **6**(4), 1172–1194 (Duke DME) |
| Subjects | 10, all DME |
| B-scans | 610 total, 61 per subject, 496 × 768 uint8 |
| Annotated | 110 total, 11 per subject; 32 contain no fluid (genuine negatives) |
| Reference standard | Grader 1 (`manualFluid1`). Grader 2 reported as the agreement ceiling, never merged in |
| Fidelity | All 610 image and 110 mask PNGs verified pixel-identical to source; fluid hypo-reflective on 96% of slices |
| Converted root | `data/duke_dme`, grouping unit = patient (`groups.json`) |

Union and intersection of the two graders were rejected: union inflates
lesion volume, intersection shrinks it, and both bias the quantity the
endpoint measures. A single consistent annotator is not more accurate but
is interpretable.

### 3.2 Scope and model

| Item | Frozen value |
| --- | --- |
| Compartment | IRF only — Duke contains no SRF or PED |
| Head width | 2 classes (background, IRF), so macro Dice is IRF Dice |
| Image size | 256 × 256 (square resize; distortion recorded as a validity threat) |
| Batch size / accumulation | 4 / 2 — effective batch 8, identical across arms |
| Optimiser | Adam, lr 1 × 10⁻³ |
| Encoder init | ImageNet-pretrained |

### 3.3 Arms

| Arm | Mode | Encoder | Tests |
| --- | --- | --- | --- |
| A | 2D | ResNet-18 | baseline |
| B | 2.5D, K = 3 | ResNet-18 | H1 — inter-slice context |
| C | 2D | ResNet-50 | H2 — the alternative memory spend |

No 3D arm. No K sweep in Phase 1.

### 3.4 Validation and endpoints

| Item | Frozen value |
| --- | --- |
| Scheme | Leave-one-patient-out, 10 folds, patient-level separation asserted by `LeakageError` |
| Seeds | 3 (42, 43, 44) |
| Total fits | 3 arms × 10 folds × 3 seeds = 90 |
| Primary endpoint | Per-patient IRF Dice, background excluded |
| Secondary | IoU, lesion-detection sensitivity, boundary distance, peak resident memory, inference latency, epochs to plateau |
| Empty slices | Excluded from the Dice average, never scored 1.0 — scoring them would hand a background-only model a free 0.291 |

### 3.5 Loss, predeclared

Cross-entropy weighted by measured pixel frequency, (1/freq)^0.5
normalised to mean 1.0, measured on the training fold only; plus macro
soft Dice excluding background, with absent compartments skipped.
Identical across all arms and folds. No alternative loss will be
substituted after seeing results; if focal-Tversky is compared, it is run
across every arm and decided on validation folds alone.

### 3.6 Statistical plan

The analysis unit is the patient. Each patient is validation in exactly
one fold per seed; that patient's predictions are aggregated to one
per-patient Dice, averaged across the three seeds, and arms are compared
as paired per-patient differences — ten pairs. The paired difference is
reported with a bootstrap confidence interval over patients.

Wilcoxon over (seed, fold) pairs is **not** used: folds share training
subjects, so those observations are not independent. An earlier draft
specified it; that was invalid.

Per-fold distributions are reported in full, not only the mean. Lesion
burden varies twenty-fold across these patients (0.104% to 2.123% of
annotated pixels), so fold heterogeneity is expected and must be visible.

Every choice below is fixed before any fit is run, because each could
otherwise be made after the fact in a way that favours a result.

**Aggregation from slices to one patient.** Pooled (volumetric) Dice, not
the mean of per-slice Dice. All of a patient's annotated slices are
concatenated and one Dice is computed over the union:
2·|A∩B| / (|A|+|B|) summed across slices. This is the quantity the
clinical measurement corresponds to; it weights a slice by its lesion size
rather than giving a slice with four fluid pixels the same vote as one
with four thousand; and it has no undefined-slice problem, since an empty
slice contributes zero to both numerator and denominator instead of
needing a skip rule. The mean of per-slice Dice is recorded as a declared
secondary.

**Patients with no positive annotated slices.** Does not arise: all ten
Duke patients carry fluid in their annotated slices, the smallest being
Subject_09 at 4,352 fluid pixels, 0.104% of annotated pixels. The rule is
fixed anyway. A patient with no true fluid and no predicted fluid gives
0/0; that patient is excluded from the mean and the exclusion reported as
a count, never scored as 1.0. A patient with no true fluid but some
predicted fluid scores 0 and is retained — a false positive must cost
something.

**Averaging across seeds.** Each patient yields one pooled Dice per seed.
The three seed values are averaged arithmetically to give one value per
patient per arm, so the paired comparison runs over exactly ten pairs. The
per-seed spread per patient is reported alongside, because a patient whose
three seeds disagree widely is telling us something the mean hides.

**Bootstrap.** 10,000 resamples. The resampling unit is the patient, drawn
with replacement from the ten. Patients are resampled as paired units —
when a patient is drawn, both arms' values for that patient come with it —
so the resampling distribution is of the paired difference and the pairing
is preserved. Resampling the arms independently would discard the pairing
that makes the comparison workable at this sample size.

**Confidence interval.** Percentile bootstrap, two-sided 95%, as the
primary interval, with BCa reported beside it. Percentile is primary
because with ten units the jackknife acceleration term BCa depends on is
itself estimated from ten points and is not reliable; reporting both and
preferring the simpler one is more honest than choosing the narrower after
seeing them. At *n* = 10 the bootstrap resolution is coarse regardless,
and the interval is to be read as indicative rather than exact.

**Reporting.** All ten patient-level values are tabulated for each arm,
with their paired differences, not only the mean. The seed-level values
behind them are archived in the results CSV.

**Interpretation.** Estimation only. Ten patients cannot support a claim
of equivalence, so an interval containing zero is reported as an
inconclusive difference at this sample size and is never written as
evidence that the arms perform alike.

### 3.7 Minimum effect of practical interest

Inter-grader Dice on this dataset is 0.4939, ranging from 0.3427 to 0.6390
across the ten patients (measured by `scripts/audit_duke.py`). It is not a
performance ceiling and not a minimum effect size, and an earlier version
of this section wrongly treated it as both.

**It is not a ceiling.** A model scored against Grader 1 can agree with
Grader 1 more closely than Grader 2 does, because it is fitted to that
grader's conventions and Grader 2 is not. Nothing forbids a Dice above
0.4939.

**It is not a minimum effect of practical interest either.** 0.4939 is an
agreement level between two annotators; a difference between two arms is a
different quantity that merely shares the scale, and the two are not
comparable. The earlier claim — that any arm difference smaller than
0.4939 is practically unimportant — would have ruled out every realistic
result in advance, since no plausible 2D-versus-2.5D gap approaches half a
Dice point. That sentence is withdrawn.

**What the figure is used for instead:** evidence that the reference
standard itself is uncertain; context for how much agreement is achievable
on this task at all; the reason every endpoint is reported with a
confidence interval and with all ten patient-level values rather than a
mean alone; and a standing reason not to overclaim a small apparent
difference between arms. The per-patient spread matters as much as the
mean — the graders agree roughly twice as well on some patients as on
others, so patient-level variability in the model's scores is expected and
is not by itself evidence of instability.

H1 therefore stays an estimation question over paired patient-level
differences. Practical importance is judged after the fact from the
estimated improvement, the width of its interval, inspection of the visual
failure cases, and the measured resource cost of obtaining it — not
against a threshold fixed here.

### 3.8 Compute budget

Measured on the real data, one fit per process, one leave-one-patient-out
fold (99 train / 11 validation slices), 256 × 256, effective batch 8, CPU:

| Arm | s/epoch | Peak resident | Delta over baseline |
| --- | --- | --- | --- |
| A — 2D ResNet-18 | 21.2 | 813 MB | 532 MB |
| B — 2.5D ResNet-18 | 25.2 | 928 MB | 645 MB |
| C — 2D ResNet-50 | 45.3 | 1529 MB | 1248 MB |

These figures come from two-epoch runs on a single fold, so per-epoch cost
still carries amortised setup and the steady state is likely lower. They
are adequate for budgeting and are **not** reported as results. See the
factual correction in §5.1, which supersedes the 2.5D memory delta.

Both peak memory and wall-clock for the reported frontier are measured one
fit per process, enforced by `scripts/crossval_cli.py`; its
`--in-process` flag exists for debugging only and stamps every row it
writes, so contaminated figures cannot later be mistaken for clean ones.

An earlier version of this table was wrong in both columns, and the reason
matters. Measurements taken with the three arms running sequentially in
one process reported arm B at a lower peak than arm A (670 against 757 MB)
despite seven input channels, and arm C at 254 s/epoch rather than 45.3.
The memory inversion is an allocator artifact: the first fit absorbs
one-time initialisation into its high-water mark and later fits reuse
memory already returned to the allocator. The timing inflation has the
same root cause — with two arms' allocations still resident on a 6.3 GB
host, the 1529 MB arm was paging to disk. Timing is therefore not immune
to the contamination, contrary to an earlier claim here, and the corrected
budget is roughly a third of what had been projected: ResNet-50 accounts
for 49% of the sweep, not 83%.

### 3.9 Frozen training implementation

Nothing below may change once the 90 fits begin.

**Fold construction.** Nested leave-one-patient-out, ten outer folds.
Within each fold: 8 patients train, 1 patient is the inner validation set,
1 patient is the held-out test. `training/splits.py::grouped_nested_kfold`.

This replaces a plain leave-one-patient-out, and the change fixes a leak.
Previously the held-out patient supplied the early-stopping signal, the
checkpoint-selection signal and the reported score. Early stopping picks
the epoch that scores best on the signal it watches, so the reported
number was a maximum over epochs taken on the very data meant to estimate
generalisation. It is biased upward by an amount that grows with the epoch
budget and that is larger for whichever arm has the noisier validation
curve — which is precisely the comparison H1 makes. No patient-level
disjointness check catches it, because no patient crosses a boundary; the
leak runs through the stopping rule. A two-epoch preflight fit showed
inner-validation Dice at 0.090 against a held-out 0.034 on the same fold,
so the magnitude is not hypothetical.

The cost is one patient's worth of training data per fold. The run count
is unchanged at one fit per (arm, seed, fold).

**Augmentation policy.** None. No flips, rotations, intensity jitter,
elastic deformation or synthetic noise, in any arm. Stated explicitly
because "no augmentation" is a policy, not an omission: a horizontal flip
would be defensible on a B-scan, and adding it to one arm and not another
would confound the comparison entirely.

**Model-selection checkpoint rule.** Highest inner-validation macro Dice.
Ties break to the earliest such epoch, with a 1 × 10⁻⁶ tolerance. An epoch
whose Dice is undefined is never selectable; if no epoch yields a defined
Dice the final epoch is kept and the run is flagged `selection_degenerate`
in the results CSV. Earliest-on-ties also fixes a second inconsistency:
selection used to count a tie as an improvement while early stopping did
not, so a converged run reported its best epoch at the very end of its
plateau.

**Early-stopping metric.** Inner-validation lesion-wise macro Dice,
background excluded, absent compartments skipped. Patience 15 epochs of no
strict improvement, minimum 20 epochs, maximum 100 (see Amendment 1).
Training loss is never consulted, for stopping or for selection.

**Class-weight calculation.** (1/frequency)^0.5, normalised to mean 1.0,
clamped to [1/50, 50], measured on the training subset of that fold only —
which excludes both the inner and the outer patient, since
`grouped_nested_kfold` returns a training subset with both already
removed.

**Seed handling.** Three seeds: 42, 43, 44. The seed governs fold
assignment, inner-patient choice, weight initialisation and data order.
Each (arm, seed, fold) runs in its own subprocess, so no run can inherit
another's random state.

**Pretrained weights.** torchvision ImageNet weights for both ResNet-18
and ResNet-50, with the first convolution adapted to the input channel
count (1 for 2D, 7 for 2.5D at K = 3). Identical source for every arm.

**Optimiser and schedule.** Adam, learning rate 1 × 10⁻³, no scheduler.
Batch size 4 with 2 gradient-accumulation steps, effective batch 8. Image
size 256. Loss: weighted cross-entropy plus soft Dice, absent compartments
skipped and hallucinated ones penalised.

**Software and environment.** Python 3.13.3, PyTorch 2.13.0+cpu, NumPy
2.5.1, Pillow 12.3.0, on Windows 11 (26200), AMD 8-core / 16-thread,
6.3 GB RAM, no CUDA. Recorded in every results row.

**Logging schema.** One CSV row per (arm, seed, fold). `test_dice` is the
endpoint; `inner_val_dice` is the selection signal, recorded beside it so
the two can never be confused — the gap between them measures how far
selection overfitted the inner patient. Also recorded: outer and inner
group ids, item counts, best epoch, epochs run, whether stopping was
early, `selection_degenerate`, peak and delta resident memory, batch and
accumulation sizes, image size, K, class count, pretrained flag, isolation
flag, wall seconds, and per-class Dice for both the test and the inner
set.

**The held-out patient influences nothing.** Not the class weights, not
early stopping, not the checkpoint choice, not any hyperparameter. It is
read exactly once per fit, by `_score_held_out`, after the weights are
fixed.

### 3.10 Preflight

`python scripts/preflight.py` runs one full fold per arm through the
frozen pipeline and asserts eleven engineering properties: patient
disjointness across train / inner / test with each patient tested exactly
once; 2D single-channel and 2.5D 2K+1-channel construction, with the 2.5D
centre channel identical to the 2D input for the same slice; window
clamping at volume boundaries and no window index escaping its own volume;
mask–image alignment via the conversion manifest; background exclusion
from macro Dice; empty-slice handling returning `None` rather than 1.0;
checkpoint restoration producing a finite score from reloaded weights;
subprocess isolation; non-zero peak resident memory above baseline;
deterministic split re-derivation; and every declared CSV column present
and populated.

First full run: 28 of 28 passed across all three arms
(`audit/preflight.json`).

The preflight is **not** a result. Its fold scores are deliberately not
printed beside the arm names — they go to per-fit JSON for debugging and
nowhere else — because a preflight whose output is compared across arms is
an unblinded pilot, and no endpoint, threshold or hypothesis may be
revised on the strength of it.

### 3.11 What would invalidate a result

Any of the following requires discarding the affected runs rather than
reporting them:

- a `LeakageError` raised during splitting;
- a fold whose validation patient also appears in training;
- a loss or endpoint changed mid-sweep;
- a seed added after seeing results;
- memory figures reported without the batch size at which they were
  measured.

---

## 4 Amendments

An amendment changes what the study will do. Each is recorded with the
evidence that prompted it.

### Amendment 1 — epoch budget raised

The budget became 100 epochs maximum, early stopping with patience 15 on
inner-validation Dice, minimum 20 epochs. At the cap the 90 fits project
to roughly 78 hours — 17.7 h for arm A, 21.0 h for B, 37.8 h for C. Arm A
runs first, so its convergence curve sets the realistic epoch count before
the more expensive arms start, and the patience means a sweep that
plateaus early costs considerably less than the cap.

The amendment was made in response to a convergence problem. When it was
made, no arm fit had been run and no Noor calibration outcome had been
computed.

Three inconsistencies were resolved in the same revision: the
tie-breaking mismatch between selection and early stopping (§3.9), the
undefined-Dice selection rule, and the class-weight clamp.

**What this amendment does not change:** no hypothesis, endpoint,
aggregation rule, threshold or splitting scheme.

### Amendment 2 — the H5 statistic

Summed IRF volume was replaced by peak single-B-scan IRF area, because
slice count is confounded with class in the Noor cohort — controls average
31.7 B-scans against 22.1 for cases, so any statistic summed over slices
partly measures the scan protocol rather than the eye. Made before any
Noor outcome was computed or inspected. See §2, RQ4.

### Amendment 3 — the leakage experiment rerun

The leakage experiment was not running the frozen training configuration.
It carried its own training loop, which used an unweighted loss where this
document freezes a frequency-balanced weighted one, and an effective batch
of 4 where this document freezes 8. All affected runs were discarded and
rerun under the frozen configuration.

A second defect in the same area: the endpoint computed was a mean of
per-batch scores rather than the declared pooled ratio. On a constructed
test case the same predictions scored 0.158 at batch size one and 0.900 at
batch size eleven, while the pooled figure was 0.900 at every batch size.
All 90 fits were rerun once this was found.

### Amendment 4 — seeding

The design states that the seed governs fold assignment, inner-patient
choice, weight initialisation and data order. Only the first two were
true: nothing in the sweep path seeded the framework's random number
generator, and every fit runs in its own process. Two fits of an identical
configuration differed by up to 0.117 Dice — larger than any difference
the arms are compared for, and worse than a reproducibility problem,
because the paired analysis assumes paired fits differ only in
architecture.

After the fix an identical fit repeated bit-for-bit, verified at three
scales up to a 34-epoch fit returning identical test Dice to sixteen
decimal places along with an identical selected epoch.

---

## 5 Factual corrections

Corrections of fact to text that was already frozen, as distinct from
amendments to the design. A factual correction changes a statement about
the world, not what the study will do.

### 5.1 The 2.5D memory cost

The original text read: *"2.5D costs +113 MB over 2D for seven input
channels; resnet50 costs +716 MB. Both differences are in the physically
expected direction and large enough to read."*

The +113 MB figure is wrong and the sentence that followed it was wrong in
consequence. Measured across the completed arms at protocol resolution,
2.5D costs **+8.9 MB** over 2D in delta over baseline and **+10.4 MB** in
mean peak — not large enough to read, since the two arms' within-arm
standard deviations are 8.6 and 4.9 MB. The +113 MB came from the same
two-epoch runs that under-measured the peaks.

The corrected figure agrees with this document's own methods note, which
predicted about 9.5 MB from a synthetic run and declared in advance that
if it held, memory is not the binding constraint on dimensionality and H2
turns on compute and leakage risk instead.

ResNet-50's +716 MB is unaffected: measured, it is +722.7 MB.

### 5.2 The 2.5D memory figure restated with its uncertainty

A later restatement gave the 2.5D delta without its uncertainty. Peak
memory for the largest arm varies by 142.5 MB between repeats of a fit
identical in seed, fold and selected epoch, so any memory difference
smaller than that is not resolvable by a single measurement, and the
instrument variability is reported alongside the figure.

### 5.3 The per-epoch within-arm ranges

Per-epoch cost is bimodal because the host throttles under sustained load.
The within-arm range is reported rather than the mean alone, and per-epoch
cost varied by 25% with the host's thermal state.
