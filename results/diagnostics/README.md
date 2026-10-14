# Diagnostics — not results

Everything in this directory was produced under a superseded protocol. It is
kept because it is evidence about *the pipeline*, and discarding it would hide
the reason the protocol changed. None of it may be quoted as a measurement of
anything the thesis claims.

## `leakage_2D_40ep_diagnostic.*`

Ten-run slice-leakage experiment, 2D / ResNet-18, Duke, 12 October 2026.
Reclassified as a convergence diagnostic by **Amendment 1, 13 October 2026**
(`docs/protocol_amendments.md`), on the supervisor's instruction.

Run under: 40 epochs fixed, no model selection, unweighted loss, effective
batch 4, lr 1e-3.

**May be cited for:**

- Convergence. The runs had not converged at the 40-epoch cap. Macro Dice moved
  by up to 0.49 between the last two recorded epochs (Subject_07's clean score,
  0.717 → 0.223). This is the evidence the amended 100-epoch budget rests on.
- The background-collapse failure mode. Subject_05 reported exactly 0.0000 on
  both evaluation sets at epochs 30 and 40 — the signature of an unweighted
  cross-entropy minimising itself by predicting background everywhere on data
  that is above 99% background.
- Per-epoch wall-clock, for budgeting (~14.8 s/epoch on this host).

**May not be cited for:**

- The optimism of slice-level validation. That is what the experiment was for,
  and this run cannot answer it: the scored epoch was wherever the budget
  happened to end, mid-descent, so the gap between the two sets is partly a
  reading of that arbitrary stopping point. The reportable measurement is the
  rerun under the amended protocol (`results/leakage_2D.json`).
- Any Dice value as a segmentation accuracy. The configuration it ran under —
  unweighted loss, effective batch 4, no selection — is not the frozen
  configuration and appears nowhere in the thesis.

The files are preserved byte-for-byte as they were written. The `config` block
inside the JSON records the superseded parameters, so what produced them is
recoverable from the file itself.

## `crossval_armA_unseeded.*`

Arm A, 2D / ResNet-18, all 30 fits (3 seeds x 10 folds), Duke, 14 October 2026.
Discarded the same day, before Arm B started, because the fits were not
reproducible.

`scripts/crossval_cli.py` never seeded the torch RNG. The protocol declares
that the seed governs fold assignment, inner-patient choice, weight
initialisation and data order; only the first two were true in code, because
the split and the class weights take the seed explicitly while the decoder's
initial weights and the batch order came from whatever state each subprocess
started with. Every fit runs in its own process, so every fit drew a different
one.

Re-running four fits at an identical `(arm, seed, fold)` gave test Dice of
0.4159 against 0.4281, 0.5843 against 0.4671, 0.4014 against 0.3829 and 0.2400
against 0.1549 -- a spread of up to 0.117, which is larger than any difference
the arms are being compared for. After the fix the same fit repeated
bit-for-bit.

**May be cited for:**

- The magnitude of run-to-run variation under unseeded initialisation, if the
  thesis discusses reproducibility. It is a measurement of that, and the only
  one in the project.
- Per-epoch wall-clock on a quiet machine: 15.99 s/epoch over 26 fits, with a
  spread of 0.9 s. Timing does not depend on the seeding bug.
- The effect of concurrent load on wall-clock. The first four fits of the
  original run overlapped a running dev server and browser and averaged 22.78
  s/epoch against 15.99 for the 26 that did not, a 42% inflation, with the
  range widening from 0.9 to 9.8 s/epoch. Those four were re-run before the
  seeding bug was found, and that re-run is what exposed it.

**May not be cited for:**

- Any Dice value, per-patient or aggregate. The pairing H1 depends on assumes
  two arms at the same (seed, fold) differ only in architecture; these rows
  also carry a random initialisation and a random batch order.
- Peak memory. The figures are probably sound -- memory is measured per
  process and does not depend on the seed -- but they came from fits that
  cannot be reproduced, so the replacement run supplies them instead.
