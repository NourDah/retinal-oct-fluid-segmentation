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
