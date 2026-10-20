# Protocol amendments

The Phase 1 protocol was frozen on 8 October 2026 and signed off on 12 October
2026. From that point nothing in it changes silently. Every change is recorded
here, dated, with the authority it was made under and the evidence it rests on,
and the protocol document's revision number is incremented to match.

This file is the authoritative log. The protocol document
(`Phase 1 Protocol - FROZEN for sign-off.docx`) carries the same amendments in
its own Amendments section, so a reader who has only the document is not
missing anything; if the two ever disagree, this file is older than the
document only by the time it takes to regenerate it, and the code is what
actually ran.

---

## Amendment 1 — 13 October 2026

**Protocol document revision: 36 → 37.**
**Authority:** supervisor's instruction of 13 October 2026, in response to the
convergence problem reported on 12 October 2026.
**Status at the time of amendment:** no arm fits had been run. No Noor
calibration outcome had been computed or inspected. The only training results
in existence were the ten-run leakage diagnostic described below.

### 1. Epoch budget raised (supervisor-directed)

| Parameter | Was | Now |
|---|---|---|
| Maximum epochs | 40 | **100** |
| Minimum epochs | 15 | **20** |
| Early-stopping patience | 8 | **15** |
| Early-stopping / selection signal | inner-validation macro Dice | **unchanged** |

Checkpoint selection remains the highest inner-validation macro Dice, ties to
the earliest such epoch at a 1e-6 tolerance. Training loss is not consulted for
stopping or for selection, in either experiment. The held-out patient continues
to influence nothing and is read exactly once, after the weights are fixed.

**Why.** The ten-run slice-leakage experiment of 12 October 2026 showed the
runs had not converged at 40 epochs. Macro Dice moved by large amounts between
the last two recorded epochs — Subject_03's leaky score from 0.281 to 0.600, Subject_09's
clean score from 0.031 to 0.040 after a 0.367 reading at epoch 20, Subject_07's
clean score from 0.717 down to 0.223. A comparison of three architectures run
under that cap would partly have measured where each arm happened to be in its
descent when the budget ran out, which is not a property of the architecture.
Since H1 compares arms, the error would have landed on the primary hypothesis.

**Consequence for the completed run.** The 40-epoch leakage run is reclassified
as a **convergence diagnostic** and is not a reportable result. Its outputs are
preserved unaltered under `results/diagnostics/` with a README stating what
they may and may not be used for. They may be cited as evidence about
convergence and about the background-collapse failure mode; they may not be
cited as a measurement of slice-leakage optimism.

**Cost.** At the 100-epoch cap the 90 arm fits project to roughly 78 hours on
this host, against 31 hours under the superseded cap. Patience 15 means a run
that plateaus costs well under the cap, so this is a ceiling rather than an
estimate.

### 2. Learning rate: 1e-3 (inconsistency resolved)

The protocol carried both values. Its scope-and-model table said `Adam, lr
1e-4`; its later frozen-training-implementation section said `Adam, learning
rate 1e-3`. The code was split the same way: `scripts/crossval_cli.py` read
`app.config.LEARNING_RATE`, which was 1e-4, while
`scripts/leakage_experiment.py` hard-defaulted to 1e-3. The two Phase 1
experiments would therefore have run at different learning rates.

**Resolved to 1e-3**, on three grounds. It is the value in the dated
frozen-implementation section, which is the later and more specific
declaration. It is the value the convergence diagnostic ran at, so the amended
epoch budget rests on evidence gathered at the rate now in force — adopting
1e-4 would have left a budget justified by a run at ten times the step size.
And it is the value the one completed run used, so nothing already measured has
to be reinterpreted.

`app.config.LEARNING_RATE` is now the single source of truth;
`leakage_experiment.py` reads it rather than carrying its own default, so the
two cannot drift apart again.

### 3. H5 is in Phase 1 (inconsistency resolved)

The protocol's scope paragraph listed "clinical threshold calibration" among
the items deferred to Phase 3, and its decision log still carried the line "H5
withdrawn from Phase 1". Both predate the reinstatement of 7 October 2026 and
contradict the rest of the document, which specifies the Noor calibration /
held-out split, the peak-single-B-scan-area statistic, and the position of H5
calibration in the execution order.

**H5 is in Phase 1.** It is calibrated on the Noor calibration half, the
threshold is frozen, and the held-out half is scored exactly once. What remains
deferred to Phase 3 is narrower and is now stated as such: calibration in mm³
(blocked by the missing voxel spacing, Gate 2), calibration across devices and
acquisition settings, and any clinical-grade threshold intended for use outside
this study. The Phase 1 H5 result is labelled exploratory and reported in pixel
units, with acquisition heterogeneity stated as a limitation — the fallback the
protocol declared in advance.

### 4. H5 row in the application mapping corrected

The mapping table read:

> H5 — `training/assessment.py` — *Withdrawn to Phase 3 — Duke has no negatives*

This was true on 6 October and false from 7 October. It now reads:

> H5 — `training/assessment.py` — *Phase 1, Noor cohort. Rule implemented and
> wired to the report; threshold not yet calibrated, so the application states
> the finding as a measurement and marks it uncalibrated.*

The reason for the original withdrawal is retained in the decision log, because
why a hypothesis left and returned is part of the record.

### 5. Divergences found while implementing the above (reported, not directed)

These were not in the supervisor's instruction. They were found while routing
the leakage experiment through the amended rule, and they are recorded here
rather than fixed quietly.

**(a) The leakage experiment was not running the frozen training
configuration.** It carried its own training loop, and that loop had drifted:
it used an unweighted loss where the protocol freezes a frequency-balanced
weighted cross-entropy plus soft Dice, and an effective batch of 4 where the
protocol freezes 4 × 2 accumulation steps = 8. Its docstring nevertheless
claimed its defaults matched the frozen configuration.

It now calls `training.train_loop.train_on_split`, the same function the 90 arm
fits use, so the optimism it measures is the optimism of the procedure actually
in the thesis. The duplicate loop is gone.

This also diagnoses a failure the supervisor asked about. One diagnostic run,
Subject_05, reported a macro Dice of exactly 0.0000 on both evaluation sets at
epochs 30 and 40. An unweighted cross-entropy on data that is above 99%
background is minimised by predicting background everywhere, which yields
exactly that signature — and `compute_class_weights` exists in this codebase
because of precisely that collapse in an earlier checkpoint. So Subject_05 is
most likely the background collapse the weighted loss prevents, not a
divergence the longer budget alone would have fixed. The rerun tests this: if
the diagnosis is right, no run collapses to 0.0000 under the amended protocol.

**(b) The leakage experiment had no admissible early-stopping signal, so a
third partition was added.** The supervisor's instruction applies patience and
inner-validation selection to the rerun, but the experiment as designed had
only two sets, both of them endpoints: the leaky set is what the experiment
measures, and the clean set is the held-out patient, which must stay untouched
until final scoring. Stopping on either would have contaminated the
measurement.

The rerun therefore partitions ten patients as **8 training / 1 inner
validation / 1 clean held-out**, mirroring the arms' nested leave-one-patient-
out, with 20% of the eight training patients' slices held out as the leaky set.
The inner patient is chosen deterministically from the seed and the held-out
patient's identifier. Nothing is evaluated on the leaky or the clean set during
training; both are read once, from the selected checkpoint.

One consequence must be stated when the result is reported: **the measured gap
is now a lower bound.** A researcher who split by slice would also select their
checkpoint on that slice-level set, because it is the only validation set they
would have. This design selects on a separate patient, so it omits that second
source of inflation. Real practice is at least this optimistic.

**(c) A crash in the sweep driver.** `scripts/crossval_cli.py` printed
`row['val_dice']` after each completed fit. No row has carried that key since
the split became nested — the columns are `test_dice` and `inner_val_dice` — so
the sweep would have raised `KeyError` after its first successful fit, in the
parent process, after the result had been written to the CSV. Arm A would have
stopped after one fold. Both values are now printed, which is also the live
check that selection is not drifting away from the held-out patient.

**(d) The sweep driver was going to run the arms off protocol in three
respects, and nothing would have complained.** `scripts/crossval_cli.py` took
its defaults from `app/config.py`, which is deliberately hardware-adaptive: it
inspects the host and picks parameters the machine can carry. On this host it
yields 128 px and a 4-class head, and its learning rate was the 1e-4 of item 2.
So the 90 fits would have run at **128 px** against a protocol that freezes
256, with a **4-class head** against a protocol that freezes 2, at **1e-4**
against a protocol that freezes 1e-3.

None of it would have raised an error. Every row would have recorded its own
parameters faithfully and been internally consistent; only a reader comparing
the CSV against the protocol document would have noticed, after about three
days of compute. The 4-class head is the worse of the three: Duke has no SRF or
PED, so two output channels would have trained on empty masks and the reported
macro Dice would have stopped being IRF Dice — the primary endpoint would have
been a different quantity from the one the protocol defines.

The frozen values now live in **`training/protocol.py`**, which imports nothing
from the application and cannot acquire a dependency on the hardware. Both
experiment scripts take their defaults from it, it carries the protocol
revision number, and `check_run_parameters()` compares a run against it. A run
that departs from the frozen values — a deliberate debugging run, for instance —
prints `*** OFF PROTOCOL -- NOT reportable` with the specific differences and
stamps them into its results sidecar, so such a run can never later be mistaken
for a result. Every sidecar now also records the protocol revision it ran under.

The compute budget is unaffected: the protocol's s/epoch and peak-memory table
was measured at 256 px with effective batch 8, which is what will now actually
run. The projection in item 1 is that table rescaled to the 100-epoch cap.

### 6. What this amendment does not change

Nothing below was touched, and nothing below may be touched now that the rerun
has begun: the five hypotheses and their wording; the primary and secondary
endpoints; the H5 decision statistic (peak single-B-scan IRF area in px²) and
the frozen Noor calibration / held-out split; the three arms and their encoders;
nested leave-one-patient-out with ten outer folds; the three seeds (42, 43, 44);
the fold and inner-patient construction rules; the model-selection principle;
image size, batch size and accumulation; the no-augmentation policy; the
class-weight formula; the statistical plan; or the definition of what would
invalidate a result.

### 7. Order of work under this amendment

1. This amendment recorded and the protocol document reissued at revision 37.
   *(Done, 13 October 2026.)*
2. Slice-leakage experiment rerun completely under the amended protocol.
3. Arm A, then Arm B, then Arm C — engineering completion checked only, no
   comparative reading.
4. Patient-level paired analysis and confidence intervals.
5. H5 calibration on the Noor calibration half; threshold frozen; held-out half
   scored once.

---

## Factual corrections

A factual correction changes a statement about what was *measured* and leaves
the design untouched, so unlike an amendment it carries no supervisory
authority. It is dated all the same, and the superseded wording is kept beside
it, so that a reader holding an earlier copy can see exactly what changed.

Corrections 1 to 3 were recorded in the protocol document when they were made
and are transcribed here on 20 October 2026. The protocol document is the copy
the supervisor reads; this file is the authoritative log and the thesis points
a reader at it, so a correction living in one and not the other is the drift
the log exists to prevent.

### Correction 1 — 15 October 2026 — the 2.5D memory cost in the compute-budget table

**Superseded text, as frozen on 8 October 2026:**

> 2.5D costs +113 MB over 2D for seven input channels; resnet50 costs +716 MB.
> Both differences are in the physically expected direction and large enough to
> read.

**Correction.** The 2.5D figure is wrong by an order of magnitude, and the
claim that both differences are large enough to read is wrong for 2.5D in
consequence. Measured across the completed arms at protocol resolution, one fit
per process: 2.5D costs +8.9 MB over 2D in delta over baseline and +10.4 MB in
mean peak resident memory, with the two arms' within-arm standard deviations at
8.6 and 4.9 MB. The difference is therefore not separable from measurement
noise. ResNet-50 stands: measured, +722.7 MB against the +716 MB stated.

**Why the original was wrong.** The table was built from two-epoch runs on a
single fold, which under-measure a full fit's high-water mark — the same runs
that put Arm A at 813 MB where the completed arm measures 992.

**Why the correction was predicted.** The protocol's own methods note recorded
a synthetic observation of about 9.5 MB at 128², and said that if it held at
protocol resolution then memory is not the binding constraint on
dimensionality, because only the first convolutional layer widens while
activations dominate. The measurement confirms the note and contradicts the
table. The note was the text to rely on; the table was the estimate.

**Status.** Factual correction, not an amendment. No hypothesis, endpoint,
threshold, splitting rule or selection procedure is changed by it.

### Correction 2 — 17 October 2026 — the 2.5D memory figure restated with its uncertainty

**Superseded text:** the point figures entered on 15 October, above.

**Correction.** Giving the cost as a point figure was the wrong form, and the
next measurement did not reproduce it: the corrected sweep put Arm B's mean
peak at 993.5 MB against 1002.3 in the sweep before it, moving the difference
to +2.5 MB while Arm A's and Arm C's medians stayed put. A quantity that moves
by eight megabytes between sweeps cannot honestly be reported to a tenth of a
megabyte.

Peak memory is therefore measured as an instrument: five repeats of one
identical fit per arm, interleaved A–B–C rather than arm by arm, 15 fits in
4.19 hours (`scripts/instrument_repeat.py`, `results/instrument_repeat.csv`).

| Arm | Peak resident, median | Range over 5 repeats | Per-epoch, median | Range |
|---|---|---|---|---|
| A — 2D resnet18 | 997.7 MB | 995.7 – 1001.4 | 15.52 s | 15.39 – 16.92 |
| B — 2.5D resnet18 | 1004.0 MB | 1003.4 – 1007.1 | 19.31 s | 19.16 – 19.65 |
| C — 2D resnet50 | 1728.4 MB | 1585.9 – 1729.9 | 34.38 s | 34.33 – 34.45 |

All three arms returned an identical pooled Dice and an identical selected
epoch across all five repeats, so the spread is the host's and not the
pipeline's.

**How the figures are to be reported.** Peak memory as the median with the
range, never as a mean and never with a repeat excluded. 2.5D costs +6.3 MB
over 2D in median peak against within-arm ranges of 5.7 and 3.7 MB — barely
outside what the instrument can resolve, and not to be presented as an
established quantity. ResNet-50 costs +730.7 MB, two orders of magnitude
outside the noise.

**Status.** Factual correction, not an amendment, superseding the memory
figures of 15 October. The superseded wording stands above it, unaltered.

### Correction 3 — 17 October 2026, same day as Correction 2 — two figures corrected in place

**Superseded text:** the departure of the low Arm C repeat was first given as
144 MB from a median of 1729.9 MB.

**Correction.** Those are the arm's *maximum* and the departure from it. The
five peaks are 1585.9, 1728.3, 1728.4, 1728.7 and 1729.9 MB; the median is
1728.4 and the departure from it is 142.5 MB. The table in Correction 2 was
correct throughout.

**Status.** Factual correction. The instability is intermittent, roughly one
repeat in five, and the low repeat stays in.

### Correction 4 — 20 October 2026 — the per-epoch within-arm ranges

**Superseded text, from Correction 2 as entered on 17 October 2026:**

> Per-epoch compute separates where memory does not: 2.5D costs +24.4%, against
> within-arm ranges of 2.5% and 1.5%, and this is now the fourth independent
> measurement of that quantity after +20.3%, +22.5% and +23.0%.

**Correction.** The +24.4% stands, and so does its agreement with the three
earlier measurements. The two range figures do not. Measured on the same five
repeats per arm, the per-epoch range is 1.53 s for Arm A and 0.48 s for Arm B,
which is 9.8% and 2.5% of their medians. The 2.5% quoted is Arm B's, given
first; the 1.5% corresponds to no computed statistic of either arm, under
range, standard deviation or interquartile spread.

**Why it does not weaken the claim.** The two arms' per-epoch ranges do not
overlap at all: Arm A's slowest repeat, at 16.92 s, is still faster than Arm
B's fastest at 19.16 s. The separation holds without either percentage.

**Why Arm A's range is the wider one.** Its 16.92 s repeat is the first fit of
the interleaved sequence and carries one-time process and library start-up that
later fits do not. It is not excluded: the reporting rule entered in Correction
2 forbids dropping a repeat, and a rule that may be set aside when its result
is inconvenient is not a rule.

**How it was found.** Tracing the figure in §4-4-3 of the thesis back to the
measurement it rests on, during the consistency pass of 20 October 2026. The
thesis had inherited the wording from this document.

**Status.** Factual correction, not an amendment. No hypothesis, endpoint,
threshold, splitting rule or selection procedure is changed by it.

### Where these are reported in the thesis

| Correction | Reported in |
|---|---|
| 1 — the +113 MB table entry | §4-4-2, and Appendix B-4 |
| 2 — the instrument repeat | §3-7-2, §4-4-1, Table 4-6 |
| 3 — median against maximum | §4-4-1 |
| 4 — the per-epoch ranges | §4-4-3 |
