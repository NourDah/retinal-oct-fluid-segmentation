# The work, the code, and why this track

Defence preparation. Four questions a jury asks that the thesis answers in
scattered places: what tools, what code, why this subject, and how the
platform was built. Everything below is read out of the repository or named
to a thesis section, not written from memory.

---

## 1 · Libraries, by work stage

Every one of these is cited in the thesis as software, not asserted. The
environment is pinned in `requirements-freeze.txt` (60 packages) and recorded
in every results row; the declared stack is `requirements.txt`.

| Stage | Library | Version | What it did here |
| --- | --- | --- | --- |
| **Data conversion** | pydicom | ≥2.4 | Reading DICOM series and multi-frame files from the two source archives |
| | Pillow | 12.3.0 | Reading and writing the B-scan and mask images |
| | NumPy | 2.5.1 | Every array operation: masks, overlays, pixel counts |
| **Models and training** | PyTorch | 2.13.0+cpu | The network, the loss, the optimiser, the training loop |
| | torchvision | ≥0.16 | The ResNet-18 and ResNet-50 encoders, with ImageNet weights |
| **Measurement** | psutil | ≥5.9 | Peak and delta resident memory per fit — the resource axis of H2 |
| | NumPy | 2.5.1 | Dice, pixel counts, areas, volumes |
| **Statistics** | SciPy | 1.18.1 | The bootstrap and the exact Clopper–Pearson intervals |
| | NumPy | 2.5.1 | The two-level resampling for H4 |
| **The application** | FastAPI | 0.141.1 | The HTTP layer, routing, request validation |
| | Uvicorn | ≥0.27 | The server that runs it |
| | Jinja | 3.1.6 | Server-side templating — the pages are rendered, not a JavaScript app |
| | Bootstrap | 5.3.3 | Layout and components |
| | Pydantic | ≥2.6 | Request and response schemas |
| | itsdangerous | ≥2.1 | Signed session cookies for the role check |
| | reportlab | ≥4.0 | The PDF report, in pure Python so it needs no system install |
| **Figures** | Pillow + NumPy | — | The clinical B-scan figure (`scripts/fig_dme.py`) |
| | SciPy | 1.18.1 | Connected-component labelling, to count fluid pockets |

**The six with formal citations** in Chapter II's ledger, because they are
infrastructure rather than literature: PyTorch (Paszke et al., 2019), NumPy
(Harris et al., 2020), SciPy (Virtanen et al., 2020), FastAPI (Ramírez, 2026),
Jinja (Ronacher, 2025), Bootstrap (Bootstrap Authors, 2024). They are in the
reference ledger on the same terms as every other source, with versions taken
from the lock file.

**Two one-line answers worth having ready.**

- *"Why no segmentation framework — MONAI, nnU-Net?"* Because the comparison
  required exactly one variable to change between arms, and a self-configuring
  framework changes several.
- *"Why CPU-only PyTorch?"* Because the host has no CUDA device, and that
  constraint is the thesis's own subject rather than an embarrassment —
  §3-10 states it and H3 measures its consequence.

---

## 2 · The code

**20,025 lines of Python** across four packages. The split matters, because it
shows the work is not one notebook.

| Package | Lines | What lives there |
| --- | --- | --- |
| `scripts/` | 13,084 | 42 scripts: the experiments, the audits, the analyses, the verifiers |
| `training/` | 3,365 | The models, loss, datasets, splits, training loop, inference |
| `app/` | 2,085 | The web application — routes, auth, registry, storage, config |
| `utils/` | 1,491 | Metrics, volumetry, DICOM reading, memory measurement, the PDF report |

### The parts to be able to name

**`training/` — the science.**
`unet2d.py` (75 lines, the network) · `unet25d.py` (30 lines, the same network
with a 7-channel input) · `unet3d.py` (present, never run at full resolution —
the infeasibility is a reported finding) · `encoders.py` (the ResNet encoders
and the stem adaptation that carries the confound you volunteer) ·
`losses.py` (`MulticlassDiceCELoss`) · `datasets.py` (`Oct25DDataset` and its
centre-slice supervision) · `splits.py` (patient-level disjointness, asserted
in code — a violation raises rather than warns) · `train_loop.py` ·
`inference.py` (`logits.argmax(dim=1)`, the whole decision rule) ·
`assessment.py` (prediction → area → volume → peak B-scan area) ·
`protocol.py` · `calibration.py`.

**`scripts/` — the experiments, in the order they ran.**
`audit_duke.py`, `audit_noor.py` (Stage 1, the data audit) ·
`convert_duke_dme.py`, `convert_noor.py`, `verify_conversion.py` ·
`test_metrics.py`, `test_volumetry.py` (Stage 2, unit tests on the metric
itself) · `preflight.py` (28 assertions, one fold per arm) ·
`crossval_cli.py`, `train_cli.py` (the 90 fits) ·
`leakage_experiment.py`, `leakage_aggregation_sensitivity.py` (H4) ·
`instrument_repeat.py` (the five interleaved repeats behind the memory and
time figures) · `h5_calibrate.py`, `freeze_noor_split.py`, `h5_evaluate.py`
(calibrate, freeze, then read once) ·
`analysis_arms.py`, `analysis_h4_hierarchical.py` (the two-level bootstrap) ·
`reference_ledger.py`, `audit_publication.py` ·
`verify_thesis.py`, `verify_paper.py`, `verify_deck.py`.

**The three verifiers are worth mentioning unprompted.** 547 checks between
them, re-checking every figure in the thesis, the manuscript and the deck
against the per-fit result files. They exist because a number that is right
when written drifts when a sentence around it is edited.

**`results/`** holds one row per fit — accuracy and cost side by side, the
inner-validation selection signal beside the endpoint so the two cannot be
confused, and the outer and inner patient identifiers. Held-out predictions,
targets and identifiers are saved for every fit, so any future metric can be
recomputed without retraining. That provision exists *because* its absence
once forced a re-run of all ninety fits.

### If they ask to see code

`training/unet2d.py` is 75 lines. `training/unet25d.py` is 30, twenty of them
docstring. `training/inference.py:105` is the one line that decides what is
fluid.

---

## 3 · How this track was taken, and why

Say it as four decisions, each forced by the one before it.

**1 — Why fluid, and not a diagnosis.**
Diabetic macular oedema is the leading cause of vision loss in working-age
adults with diabetes — 6.81% of people with diabetes in a pooled analysis of
thirty-five population studies, about twenty-one million people. It is
*treatable*, and anti-VEGF decisions are made repeatedly on repeated imaging.
What clinics measure is central subfield thickness, which is a proxy: it says
how thick the retina is, not how much fluid there is or where. A retina can be
thick from fluid, from fibrosis, or from traction, and one number cannot tell
them apart. So the quantity worth automating is the fluid itself (§2-2-3).

**2 — Why segmentation, and not classification.**
Classification is saturated. Models report accuracies above 99% on the Kermany
benchmark, reproduced often enough that further gains are not informative —
and a four-class label does not support anti-VEGF management, because knowing
an eye has oedema does not say whether the fluid is responding. Segmentation
addresses the right quantity, but most of it stops at Dice: it shows fluid can
be delineated and does not publish the calibration from a measured quantity to
a decision (§1-2).

**3 — Why the resource axis — and this is the MIS thesis's own claim.**
Architectural choices in medical image segmentation are justified by accuracy
alone; the cost of obtaining that accuracy is reported incidentally or not at
all. Memory in particular appears as graphics memory in passing, without the
batch size it was measured at, which makes it incomparable between papers. For
the actual deployment decision — *which configuration can this installation
afford on the hardware it has* — that is the missing half of the evidence.
This is where a management information systems thesis is placed to contribute,
and it is why the thesis measures cost as carefully as accuracy.

**4 — Why this narrow question.**
*What does inter-slice context cost, what does it buy, and does a finding
derived from the segmentation separate disease from health on a cohort the
model has never seen?* Narrower than the literature usually asks, and answered
more completely (§1-2).

### The constraints that shaped it, stated as constraints

- **Ten patients**, because Duke's is the only public cohort with pixel-level
  intraretinal fluid masks that could be obtained. RETOUCH was unobtainable;
  Kermany has labels, not masks.
- **Two cohorts, two roles.** Duke trains and scores the segmentation. Noor
  carries one diagnosis per volume and no masks, so it validates the derived
  finding and trains nothing.
- **No GPU, 5.86 GiB usable.** The 3D arm cannot run at full resolution, and a
  reduced-resolution version would not be a fair comparator — so its
  infeasibility is reported as a finding, because it demonstrates the thesis's
  own argument directly.
- **A methodology chapter with no survey and no company case.** The faculty
  manual is written for those. §3-1 translates it: the *population* is OCT
  B-scans of eyes with DME, the *sample* is the two cohorts, the *sampling
  method* is not a sample at all but the complete public dataset under
  leave-one-patient-out. The precedent is a prior thesis in the same faculty
  that replaced the case study with a system-oriented methodology.

---

## 4 · How the analysis platform was built

**What it is.** A server-rendered web application — FastAPI for HTTP, Jinja
for templating, Bootstrap for layout, PyTorch behind it. Not a JavaScript app:
the pages are rendered on the server, which keeps the governance in the route
rather than in the browser.

**Why it exists at all** — and this is the sentence to lead with: *it is the
instrument, not the contribution.* It is what makes a run reproducible,
records which split a volume came from, and holds the wording to what was
actually measured.

### The route map

`app/routes/` — `auth_routes.py`, `dashboard.py`, `upload.py`, `train.py`,
`predict.py`, `model.py`, `health.py`. Supporting modules: `auth.py` (signed
cookies, role checks), `registry.py` (models and their versions),
`storage.py`, `config.py`, `gpu.py` (detects the host's compute and reports
it), `schemas.py`.

### The three controls that make it an instrument

1. **Governance is in the route, not the view.** Every endpoint that reads a
   volume, runs a model, uploads, trains or promotes carries a server-side
   dependency of its own. Hiding a button is presentation; a role check on the
   server is protection. What is reachable without signing in is the sign-in
   page, static assets, a liveness probe, the detected-compute endpoint and
   the generated API schema — none of which expose a volume or a measurement.
   Accounts are created from the command line (`scripts/manage_users.py`), not
   by self-registration, which is why the page offers no way to make one.
2. **The exposure line.** Every report states, from the checkpoint's own
   recorded split, whether the volume being shown was in that model's training
   set, its validation set, or unseen. A segmentation shown on a volume the
   model memorised looks far better than the model is, and no reader can tell
   by eye.
3. **The wording follows the calibration.** The finding reports a measurement
   against a stated threshold and names the condition only in order to say
   that it is not being inferred. H5 locked a cut of 1908 px² with its
   provenance and the system *can* read that record — and still declines to
   act on it, printing why: the cut is calibrated on peak single-B-scan area
   while the default finding keys on volume, and at 0.44 sensitivity it is
   below the 0.80 the application requires before it will name a condition.

### What building it produced, as a finding

Three implementation defects in the training pipeline were found by the gates
(§3-2-4). **Two more were in the interface, and neither could have been found
by reading the code** — both appeared only when the application was driven
against a real result:

- Two result tiles were coloured amber and red in the markup, fixed and driven
  by no threshold, so every result displayed a permanently red volume directly
  above a panel reading *measurement only, no DME finding inferred*. The colour
  contradicted the text, and the colour is what a reader takes in first.
- The inference form advertised an alternative input path that the browser
  refused before the handler ever ran, because a select element was marked
  required. It failed silently, and had gone unnoticed because the only
  multi-slice volumes available were reachable solely by the blocked path.

That is the line worth saying: **an instrument's defects are not all visible
in its source.**

### If they ask for a demonstration

It runs. The deck's instrument slide and its figure show a real run, not a
mock-up, and the speaker note already offers a live demonstration.
