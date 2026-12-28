# OCT Segmentation Platform

A FastAPI web application for OCT (optical coherence tomography) volume ingestion,
segmentation model training/inference, and clinical reporting — with **automatic
encoder and compute-mode selection based on available GPU VRAM**.

Segmentation is **multiclass** by default, following the RETOUCH taxonomy:
background, IRF (intraretinal fluid), SRF (subretinal fluid), and PED (pigment
epithelial detachment). See [Label scheme](#label-scheme).

Runs natively; no Docker required.

> Research / demonstration software. Not a diagnostic device.

---

## Authorship and citation

**Nour Moustapha Daher** and **Ali El Moussaoui**
Lebanese University, Faculty of Economics and Business Administration, Beirut, Lebanon

This repository holds the analysis code, the frozen experimental design with
its amendment log, and the per-fit result files behind a study of how far two
evaluation decisions — whether a cross-validation split keeps patients whole,
and whether the Dice coefficient is pooled over voxels or averaged over slices
— move reported segmentation accuracy, measured against an architectural
comparison on the same cohort and pipeline.

If you use this software or its results, please cite both the software and the
paper. `CITATION.cff` carries the machine-readable metadata.

**The retinal imaging data are not in this repository** and cannot be
redistributed from it. The Duke diabetic macular edema cohort and the Noor Eye
Hospital cohort are obtained from their own publishers under their own terms;
`data/README.md` records where, and the conversion scripts regenerate every
derived file this repository does contain. See `LICENSE` for what the MIT
licence here does and does not cover, and [docs/publication.md](docs/publication.md)
for the full list of what is deliberately excluded and why.

---

## Contents

- [Reproducing the paper](#reproducing-the-paper)
- [Quick start](#quick-start)
- [Users and roles](#users-and-roles)
- [Label scheme](#label-scheme)
- [Splitting and leakage](#splitting-and-leakage)
- [Volume-level assessment (DME)](#volume-level-assessment-dme)
- [How VRAM detection drives configuration](#how-vram-detection-drives-configuration)
- [Environment variable overrides](#environment-variable-overrides)
- [Training](#training)
- [Inference and reports](#inference-and-reports)
- [API endpoints](#api-endpoints)
- [Project layout](#project-layout)
- [Data formats](#data-formats)
- [Optional: Celery](#optional-celery)
- [Notes and limitations](#notes-and-limitations)

---

## Reproducing the paper

Everything in this section runs from the files in this repository alone. No
imaging data is needed, nothing is downloaded, and no model is retrained.

```powershell
python -m venv .venv; .venv\Scripts\pip install -r requirements-freeze.txt
```

`requirements-freeze.txt` pins the exact versions the published results were
produced with. `requirements.txt` is the looser set for running the web
application.

### Check every number in the manuscript

```powershell
.venv\Scripts\python.exe scripts/verify_paper.py
```

This re-reads every figure, interval, count and ratio in
`docs/paper/jmi_evaluation_design.md` and compares it against the result
files it came from. It reports four checks as **skipped**: they measure the
size on disk of `results/predictions/`, which is not in this release (see
*Withheld* below). Nothing else is skipped, and the run should end `0
failed`.

A companion checker holds the manuscript, the supplement and the submission
letter to each other — that every cross-reference lands, every figure quoted
in one appears unchanged in the others, and no date has gone stale:

```powershell
.venv\Scripts\python.exe scripts/final_consistency_audit.py
```

(`scripts/check_release_ready.py` is an authors' pre-release tool, not a
reproduction step: it checks the repository is safe and complete to publish.
It reports the absence of a configured git remote, which is expected in a
downloaded copy.)

### Regenerate the four figures

```powershell
.venv\Scripts\python.exe scripts/fig_journal.py
.venv\Scripts\python.exe scripts/fig_aggregation.py
```

| Paper | File written | Script |
| --- | --- | --- |
| Fig. 1 | `figures/fig-nested-cv-journal.svg` | `fig_journal.py` |
| Fig. 2 | `figures/fig-paired-h1-journal.svg` | `fig_journal.py` |
| Fig. 3 | `figures/fig-leakage-journal.svg` | `fig_journal.py` |
| Fig. 4 | `figures/fig-aggregation-journal.svg` | `fig_aggregation.py` |

Both are deterministic: on an unmodified release they rewrite the four SVGs
byte for byte.

### Regenerate the statistics behind the tables

| Paper | Statistic | Command |
| --- | --- | --- |
| Table 2 | Paired architectural comparisons | `scripts/analysis_arms.py` |
| Table 3, 4 | Evaluation design and the three aggregations | `scripts/leakage_aggregation_sensitivity.py` |
| Sec. 3.1 | The stem-initialisation ablation | `scripts/analysis_stem_ablation.py` |

Each reads the per-fit result files in `results/` and rewrites its own
`results/*.json`. The bootstraps are seeded, so the numbers reproduce
exactly.

### Rebuild the manuscript

```powershell
.venv\Scripts\python.exe docs/make_paper_docx.py
```

Add `--submission` for the single-spaced submission layout; it refuses to
build while any bracketed field is still unfilled.

### Withheld, and why

`results/predictions/` — the per-slice prediction arrays of the 90
architectural fits, the 30 evaluation-design fits and the 10
stem-initialisation fits — is **not** in this release. Each array is paired
with the reference mask it was scored against, so releasing the pair would
redistribute the Duke grader annotations, which the dataset's terms do not
permit. They are retained in full and available from the corresponding
author.

Two scripts need them and will say so rather than crash:

```
scripts/analysis_hierarchical.py
scripts/analysis_h4_hierarchical.py
```

The result files they produce are in the release, so every statistic that
depends on them is still checkable — `verify_paper.py` reads those files,
not the predictions.

The imaging data itself is not here either. The Duke diabetic macular oedema
cohort must be obtained from the Vision and Image Processing Laboratory at
Duke University under their terms; `data/README.md` records where, and the
conversion scripts rebuild the arrays used here from that download.

---

## Quick start

Requires Python 3.10+ (developed and tested on 3.13).

```bash
python -m venv .venv
```

Activate it — Windows PowerShell:

```bash
.venv\Scripts\Activate.ps1
```

macOS / Linux:

```bash
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Generate the synthetic demo dataset (4 volumes × 16 slices, ~1 second):

```bash
python scripts/generate_demo_data.py --num-volumes 4 --depth 16 --size 128
```

Create a stub checkpoint so inference and the UI work before you train anything:

```bash
python scripts/make_stub_checkpoint.py --promote
```

Start the server:

```bash
uvicorn app.main:app --reload --port 8000
```

Open <http://127.0.0.1:8000>. Interactive API docs are at
<http://127.0.0.1:8000/docs>.

On startup the app prints its detected configuration:

```
====================================================================
 OCT Segmentation Platform -- startup configuration
--------------------------------------------------------------------
  GPU_VRAM_GB   : None (source: none)
  COMPUTE_MODE  : 2D
  ENCODER_NAME  : resnet18
  DEVICE        : cpu
  IMG_SIZE      : 128   CHANNELS: 1
  BATCH_SIZE    : 4   ACCUM_STEPS: 2
====================================================================
```

### CUDA builds of PyTorch

`pip install -r requirements.txt` pulls the default (CPU-only) PyTorch wheel from
PyPI, which is enough to run everything — the app detects the absence of CUDA and
falls back to CPU-safe 2D settings. For GPU acceleration install a CUDA build
instead:

```bash
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu121
```

---

## Users and roles

Every page and every data endpoint requires sign-in. Two roles
([`app/auth.py`](app/auth.py)):

| Capability | Administrator | Clinician |
| --- | :---: | :---: |
| Upload a volume | ✅ | ✅ |
| Run inference, view overlays, download reports | ✅ | ✅ |
| View models and jobs | ✅ | models only |
| **Start a training job** | ✅ | ❌ |
| **Promote a model version** | ✅ | ❌ |
| **Change compute mode / encoder** | ✅ | ❌ |

Training and promotion decide *which model treats patients*. That is a
governance action, not a clinical one, so a clinician sees the promoted
model and cannot silently switch to an experimental checkpoint or change the
compute mode mid-session.

### Hiding the UI is not access control

Template conditionals only stop an honest user clicking a button; the
endpoints stay reachable with `curl`. Every restricted route is therefore
guarded server-side with `require_role`, and that is what enforces the
table above. Verified — signed in as a clinician:

```
POST /train                 -> 403  This action requires the admin role
POST /model/promote         -> 403  This action requires the admin role
POST /api/gpu-info/override -> 403  This action requires the admin role
```

### Managing users

```bash
python scripts/manage_users.py add admin --role admin
python scripts/manage_users.py add nour --role clinician --display-name "Nour"
python scripts/manage_users.py list
python scripts/manage_users.py passwd nour
```

The password is prompted for and never echoed. `--password` exists for
scripted setup but is discouraged — it lands in shell history and the
process list.

Accounts live in `users.json` (gitignored — it holds password hashes).
Passwords are PBKDF2-HMAC-SHA256, per-user random salt, 240k iterations,
compared with `hmac.compare_digest`. Sign-in failures never reveal whether
the username existed, and a missing user still runs a dummy verification so
response time does not leak it either.

Set `SESSION_SECRET` to keep sessions alive across restarts; without it a
random per-process secret is generated (safe, but everyone is signed out on
restart). There is deliberately no hardcoded default — a fixed secret in a
repository lets anyone forge a session cookie. Behind TLS, also set
`SESSION_HTTPS_ONLY=1`.

### Limitations

This is a small locally-administered user list, not a clinical identity
system. No account lockout, no password rotation policy, no MFA, no audit
log of clinical actions, and sessions are signed cookies rather than
revocable server-side records. Do not put real patient data behind it
without a proper security review.

---

## Label scheme

Defined once in [`training/labels.py`](training/labels.py) and read by the model
head, the loss, the metrics, the overlays, and the PDF report.

| Index | Name | Meaning | Overlay colour |
| --- | --- | --- | --- |
| 0 | `background` | Everything that is not fluid | — |
| 1 | `IRF` | Intraretinal fluid | red |
| 2 | `SRF` | Subretinal fluid | blue |
| 3 | `PED` | Pigment epithelial detachment | amber |

Mask PNGs store **raw class indices** (pixel value 0–3), not values scaled to
0–255. Mask files therefore look almost black in an image viewer; that is
expected, and it is what makes the encoding unambiguous. `load_label_slice`
also accepts binary 0/255 masks and evenly-scaled masks, and raises rather than
guessing on anything else.

Set `NUM_CLASSES=1` for the legacy single-channel binary head. It cannot
distinguish the three fluid compartments and exists only so that checkpoints
trained before the multiclass migration still load — the head width always comes
from the checkpoint's `metadata.json`, never from the current config.

### Metrics

The primary accuracy endpoint is **lesion-wise macro Dice**: the mean Dice over
IRF, SRF and PED, with background excluded. Background is excluded because OCT
volumes are overwhelmingly background, so a background-inclusive average stays
high even for a model that never predicts fluid at all.

A compartment absent from both the prediction and the ground truth is **skipped**
rather than scored 1.0 — most RETOUCH volumes contain only one or two of the
three fluid types, and counting the absent ones as perfect would inflate the
average. Per-class Dice is recorded alongside the macro figure in each
checkpoint's `metadata.json` and in the job record.

---

## Volume-level assessment (DME)

Segmentation answers *where the fluid is*. Clinicians also want *is this
normal or not*. Rather than training a second, separate disease classifier,
the finding is **derived from the segmentation** by
[`training/assessment.py`](training/assessment.py).

DME is characterised by fluid within the retina, so the rule keys on **IRF**
volume by default and returns one of three findings:

| Finding | Meaning |
| --- | --- |
| `negative` | IRF at or below the rule-out threshold |
| `borderline` | between the thresholds, or too few slices — referred for human review |
| `positive` | IRF above the rule-in threshold on at least `min_slices` slices |

The borderline band is deliberate. Forcing every volume into a binary call
hides exactly the cases a clinician most needs to see, so the rule abstains
instead of guessing.

### This is not a diagnosis

There is no disease label anywhere in the training data. The finding is a
thresholded measurement of segmented fluid, and it is reported that way —
"IRF present, consistent with DME", never "DME". IRF is not exclusive to
DME; other conditions produce it, and aetiology remains a clinical
judgement. Every result carries the measurement, the exact thresholds that
produced it, and a disclaimer, in the API response, the PDF report, and the
web UI alike.

### Thresholds must be calibrated

The defaults are placeholders flagged `calibrated=False`, and every output
that uses them is stamped **UNCALIBRATED THRESHOLD — not a clinical
result**. They exist so the pipeline runs before calibration; they carry no
clinical meaning.

Derive real ones from a labelled development set:

```bash
python -c "from training.assessment import calibrate_thresholds; print(calibrate_thresholds([12,80,340,410,22], [0,0,1,1,0], provenance='dev split, 2026-09-15'))"
```

`calibrate_thresholds` sets the rule-out boundary at the largest volume that
still holds a target sensitivity (default 0.95), because in screening a
missed lesion costs more than an over-referral, and sets the rule-in
boundary at the best precision that still holds that sensitivity. It returns
a report with the achieved sensitivity/specificity and the full candidate
sweep, so the choice can be audited rather than trusted. Run it on
development data only — never on the test set.

Measurements are in cubic **pixels** unless you pass `voxel_volume`, which
converts to physical units. Cubic pixels are not comparable across vendors,
whose voxel spacings differ, so calibrate in the units you will report in —
the code raises if threshold units and measurement units disagree.

---

## Splitting and leakage

Training uses **grouped** splitting ([`training/splits.py`](training/splits.py)):
every slice from one patient goes wholly into train or wholly into
validation, never both.

This is not a stylistic preference. An OCT dataset is a list of *slices*, and
adjacent B-scans are near-duplicates — microns apart, with the same fluid
pocket on both. Splitting individual slices puts a training slice's neighbour
in validation, so the score measures memorisation rather than
generalisation.

The distortion is worse for 2.5D than 2D, which is what makes it dangerous
for a dimensional comparison: a 2.5D model takes 2K+1 neighbouring slices as
*input*, so validating it on slice N feeds it slices N-K..N+K — mostly
training slices. Slice-level splitting therefore flatters 2.5D more than 2D,
manufacturing exactly the effect a 2D-vs-2.5D hypothesis sets out to measure.

`grouped_split` asserts as a hard postcondition that no group crosses the
boundary, and raises `LeakageError` if one ever does. The resulting split —
groups on each side, seed, strata — is recorded in every checkpoint's
`metadata.json`, so any reported metric can be traced to the partition that
produced it.

### groups.json

By default each volume is its own group, which is safe only when one patient
contributes one volume. If a patient has both eyes or repeat visits in the
dataset, supply `<data_root>/groups.json`:

```json
{
  "volume_0001": {"patient_id": "p003", "vendor": "Cirrus"},
  "volume_0002": {"patient_id": "p003", "vendor": "Cirrus"},
  "volume_0003": {"patient_id": "p004", "vendor": "Topcon"}
}
```

`patient_id` sets the grouping unit; `vendor` sets a stratum so device
balance survives the split. Partial `patient_id` coverage is rejected rather
than silently mixing units, and a group spanning two vendors is an error.

### Measuring the effect

[`scripts/leakage_experiment.py`](scripts/leakage_experiment.py) trains one
model and scores it twice — on held-out slices from volumes it trained on,
and on a volume it never saw — so the gap isolates how optimistic a
slice-level score is.

On the synthetic demo set this is **inconclusive**: all volumes come from
one generator, so a held-out volume is not meaningfully different from a
training one, and with a single held-out volume the measured gap swings
between +0.15 and -0.14 across epochs. Run it on real data, where patients
genuinely differ, to get a number worth reporting.

---

## How VRAM detection drives configuration

At startup, [`app/gpu.py`](app/gpu.py) determines available VRAM in this order:

1. the `GPU_VRAM_GB` environment variable (manual override),
2. `torch.cuda.get_device_properties(0).total_memory`,
3. `nvidia-smi --query-gpu=memory.total` (works even when the installed torch
   build has no CUDA support),
4. otherwise `None` → treated as CPU-only.

The detected value selects a **compute mode** and an **encoder**:

| Detected VRAM      | `COMPUTE_MODE` | Model            | Input channels |
| ------------------ | -------------- | ---------------- | -------------- |
| none, or `< 3 GB`  | `2D`           | `UNet2D`         | 1              |
| `3 GB` – `< 11 GB` | `2.5D`         | `UNet25D`        | `2K+1` (7)     |
| `>= 11 GB`         | `3D`           | `UNet3D` (stub)  | 1 (volumetric) |

| Detected VRAM | `ENCODER_NAME` |
| ------------- | -------------- |
| `>= 6 GB`     | `resnet50`     |
| `< 6 GB`      | `resnet18`     |

The 6 GB encoder threshold is configurable via `RESNET50_MIN_VRAM_GB`. The
compute-mode boundaries (3 GB / 11 GB) live in `COMPUTE_MODE_2D_MAX_GB` and
`COMPUTE_MODE_25D_MAX_GB` at the top of [`app/gpu.py`](app/gpu.py).

Derived training settings come from [`app/config.py`](app/config.py):

| `COMPUTE_MODE` | `IMG_SIZE` | `CHANNELS` | `BATCH_SIZE` | `ACCUM_STEPS` |
| -------------- | ---------- | ---------- | ------------ | ------------- |
| `2D`           | 256 (128 on CPU) | 1    | 8 (4 on CPU) | 2             |
| `2.5D`         | 320        | 7          | 6 (10 at ≥8 GB) | 2          |
| `3D`           | 128        | 1          | 2 (4 at ≥16 GB) | 4          |

### Overriding at runtime from the UI

The dashboard's **Compute Configuration** panel has buttons to switch encoder
(ResNet18/ResNet50) and compute mode (2D/2.5D/3D) so you can exercise all three
pipelines on one machine. These overrides are **process-local** — they are lost on
restart. Use the environment variables below for a permanent change.

If you pick an encoder that likely exceeds available VRAM, the panel shows a
warning. It's a heuristic for guidance only; training is not blocked.

---

## Environment variable overrides

Set these before starting the server or a CLI script.

| Variable | Effect |
| --- | --- |
| `GPU_VRAM_GB` | Force a VRAM value in GB; skips detection entirely. Use it to test the selection logic on any machine. |
| `ENCODER_OVERRIDE` | `resnet18` or `resnet50`. Wins over the VRAM threshold. |
| `RESNET50_MIN_VRAM_GB` | VRAM threshold (GB) at which resnet50 is chosen. Default `6.0`. |
| `K_SLICES` | Half-window for 2.5D stacking; input channels = `2K+1`. Default `3`. |
| `NUM_CLASSES` | Segmentation head width. Default `4` (background/IRF/SRF/PED); `1` selects the legacy binary head. |
| `IMG_SIZE_OVERRIDE` | Force a square image size in pixels. |
| `BATCH_SIZE_OVERRIDE` | Force a batch size. |
| `ACCUM_STEPS_OVERRIDE` | Force gradient-accumulation steps. |
| `LEARNING_RATE` | Adam learning rate. Default `1e-4`. |
| `SESSION_SECRET` | Secret for signing session cookies. Unset = random per-process (sessions lost on restart). |
| `SESSION_HTTPS_ONLY` | Set to `1` behind TLS so the session cookie is HTTPS-only. |
| `CELERY_BROKER_URL` | Broker URL if you want Celery-backed jobs. |
| `DISABLE_CELERY` | Set to `1` to always use FastAPI BackgroundTasks. |

Note that `GPU_VRAM_GB` changes *which model and settings are selected*, but not
where the work runs — on a CPU-only machine, `GPU_VRAM_GB=12` selects the 3D
pipeline and still executes it on CPU.

Simulating a 12 GB GPU (PowerShell):

```bash
$env:GPU_VRAM_GB=12; uvicorn app.main:app --port 8000
```

macOS / Linux:

```bash
GPU_VRAM_GB=12 uvicorn app.main:app --port 8000
```

Forcing ResNet50 on a 4 GB card by lowering the threshold:

```bash
RESNET50_MIN_VRAM_GB=4 uvicorn app.main:app --port 8000
```

---

## Training

From the CLI:

```bash
python scripts/train_cli.py --epochs 20
```

Overriding mode, encoder, and batch size for a single run:

```bash
python scripts/train_cli.py --epochs 20 --mode 2.5D --encoder resnet50 --batch-size 4
```

Skipping the ImageNet weight download (random init — much faster for smoke tests):

```bash
python scripts/train_cli.py --epochs 2 --no-pretrained
```

From the web UI: **Dashboard → Start Training Job**. Jobs run in the background
and the job table polls for live epoch/loss/Dice progress.

The loop uses CUDA mixed precision (disabled automatically on CPU), gradient
accumulation, and a combined cross-entropy + macro soft-Dice loss for the
multiclass head (BCE + soft Dice for the legacy binary head). Background is
excluded from the Dice term, and compartments absent from both the prediction
and the target are skipped rather than scored as perfect — otherwise a
compartment that never occurs in the data pads the average.

Cross-entropy is class-weighted by measured pixel frequency (`balance_classes`,
on by default). Background is over 99% of pixels, so an unweighted loss is
minimised by predicting background everywhere.

Checkpoints are written to `models/{model_name}/{version}/`, where `version`
auto-increments (`v1`, `v2`, …), alongside a `metadata.json` recording the
compute mode, encoder, `k_slices`, `img_size`, best epoch, validation Dice, the
full per-epoch history, peak resident memory with the batch size it was
measured at, the class weights used, and the split report — inference reads the
architecture fields back so it always rebuilds the matching model.

A validation split (20%) is held out automatically when the dataset has at least
5 items; the best-Dice checkpoint is kept.

---

## Inference and reports

```bash
python scripts/predict_cli.py --volume volume_000
```

Against a specific version:

```bash
python scripts/predict_cli.py --volume volume_001 --model-name oct_unet --version v2
```

`--volume` accepts either an upload id (a UUID from `POST /upload`) or a
`sample_data/` volume name such as `volume_000`.

From the web UI: **Inference & Reports** → pick a volume and model → **Run
Inference**. You get per-slice mask overlays in a slider-driven side-by-side
viewer, aggregated lesion statistics, and a downloadable PDF report.

Outputs land in `uploads/_reports/{volume}/`:

```
uploads/_reports/{volume}/overlays/slice_XXXX.png   mask overlays
uploads/_reports/{volume}/summary.json              aggregated statistics
uploads/_reports/{volume}/report.pdf                clinical report
```

Aggregated per volume: number of slices, count of slices containing lesion,
total lesion volume (px³), mean lesion area per slice, and max lesion area.

### Model promotion

Training produces versions; **promoting** one marks it as the version served to
clinicians, so callers can request `version: "promoted"` without tracking version
numbers. Promote from the dashboard's model table, or:

```bash
curl -X POST http://127.0.0.1:8000/model/promote -H "Content-Type: application/json" -d "{\"model_name\":\"oct_unet\",\"version\":\"v2\"}"
```

If nothing has been promoted yet, `"promoted"` falls back to the latest version.

---

## API endpoints

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` / `POST` | `/login` | Sign in |
| `POST` | `/logout` | Sign out |
| `GET` | `/api/me` | Current user and permissions |
| `GET` | `/health` | Liveness + active compute configuration |
| `GET` | `/api/gpu-info` | Full detected/derived configuration |
| `POST` | `/api/gpu-info/override` | Override compute mode / encoder at runtime |
| `POST` | `/upload` | Ingest a volume (multipart) |
| `GET` | `/api/uploads` | List ingested volumes |
| `DELETE` | `/api/uploads/{volume_id}` | Delete a volume |
| `POST` | `/train` | Start a background training job |
| `GET` | `/api/jobs` | List training jobs |
| `GET` | `/api/jobs/{job_id}` | Poll one job's progress |
| `POST` | `/predict` | Run inference over a volume; returns per-compartment stats and the derived finding |
| `GET` | `/model/status` | All models, versions, promoted version |
| `POST` | `/model/promote` | Promote a version |
| `GET` | `/api/overlays/{volume}/{slice}` | Fetch a mask overlay PNG |
| `GET` | `/api/slices/{volume}/{slice}` | Fetch an original slice PNG |
| `GET` | `/api/reports/{volume}` | Download the PDF report |

Example — upload a DICOM series:

```bash
curl -X POST http://127.0.0.1:8000/upload -F "files=@scan/001.dcm" -F "files=@scan/002.dcm" -F "display_name=Patient 001 OD"
```

Example — start training:

```bash
curl -X POST http://127.0.0.1:8000/train -H "Content-Type: application/json" -d "{\"model_name\":\"oct_unet\",\"epochs\":10}"
```

Example — run inference:

```bash
curl -X POST http://127.0.0.1:8000/predict -H "Content-Type: application/json" -d "{\"volume_id\":\"volume_000\",\"model_name\":\"oct_unet\",\"version\":\"promoted\"}"
```

---

## Project layout

```
app/                     FastAPI application
  main.py                Entry point, lifespan startup banner, router wiring
  config.py              IMG_SIZE / CHANNELS / BATCH_SIZE / ACCUM_STEPS + env overrides
  gpu.py                 VRAM detection, compute-mode and encoder selection rules
  storage.py             Secure upload handling, format normalization
  registry.py            Model version listing and promotion
  schemas.py             Pydantic request/response models
  celery_app.py          Optional Celery integration
  routes/                health, upload, train, predict, model, dashboard

training/
  encoders.py            ResNet18/50 factory + first-conv channel adaptation
  unet2d.py              UNet with ResNet encoder (2D)
  unet25d.py             2.5D variant (2K+1 input channels)
  unet3d.py              Minimal volumetric UNet stub
  model_factory.py       Mode -> model dispatch
  datasets.py            2D / 2.5D / 3D datasets
  losses.py              CE+Dice, BCE+Dice, measured class weights
  splits.py              Grouped split + leave-one-group-out CV, LeakageError
  assessment.py          Volume-level finding derived from segmentation
  train_loop.py          AMP + gradient accumulation + checkpointing
  inference.py           Slice/volume prediction, overlays, aggregation
  amp_compat.py          torch.amp / torch.cuda.amp compatibility shim
  jobs.py                In-memory job registry

utils/
  dicom_reader.py        DICOM series and multi-frame reading
  stack_builder.py       Image-stack / .npy loading, format auto-dispatch
  synthetic_data.py      Synthetic OCT volume + lesion mask generator
  metrics.py             Dice and IoU
  memory.py              Peak resident memory tracking (the resource axis)
  gradcam.py             Grad-CAM hook -- library only, NOT exposed in the UI
  report_pdf.py          PDF report generation (reportlab)

templates/               Jinja2 + Bootstrap 5
static/                  CSS and JS
models/                  Checkpoints: {name}/{version}/
uploads/                 Ingested volumes and generated reports
sample_data/             Synthetic demo dataset
scripts/                 generate_demo_data, make_stub_checkpoint, train_cli, predict_cli
```

---

## Data formats

`POST /upload` accepts:

- a **DICOM series** — select every file in the series; slices are sorted by
  `InstanceNumber`, falling back to `ImagePositionPatient[2]`
- a **single multi-frame DICOM** file
- an **image stack** — PNG / JPG / TIFF B-scans, sorted naturally by filename
- a **`.npy`** volume, shaped `(D, H, W)` or `(H, W)`
- a **`.zip`** containing any of the above

Everything is normalized on ingest to a `(D, H, W)` float array scaled to `[0,1]`
and written as a PNG slice stack, so training and inference have one input format:

```
uploads/{volume_id}/raw/          original uploaded files
uploads/{volume_id}/images/       normalized slice_XXXX.png
uploads/{volume_id}/metadata.json
```

Volume ids are server-generated UUIDs, never derived from uploaded filenames.
Filenames are sanitized, archive members are checked for path traversal before
extraction, and uploads are capped at 2 GB (`MAX_UPLOAD_SIZE_BYTES` in
`app/config.py`).

### Hardware limits observed on the development machine

Measured, not assumed — and directly relevant to which experiments are runnable:

| Configuration | Result on a 6.3 GB-RAM, CPU-only machine |
| --- | --- |
| 2D, 128², batch 4 | runs |
| 2.5D, 128², batch 4 | runs |
| 3D, 32×64×64, batch 1 | runs |
| 3D, 32×128×128, batch 1 | **segfaults — out of memory** |

The 3D crash is host-RAM exhaustion, not a code defect: the same model, loss and
backward pass complete normally at the smaller volume size, and the failure is
identical with a binary or a 4-class head. Reproduce with
`IMG_SIZE_OVERRIDE=64 python scripts/train_cli.py --mode 3D --batch-size 1`.

Note that `GPU_VRAM_GB` simulates a VRAM tier for *selection* purposes but does
not provide the memory: forcing the 3D tier on this machine still executes on
CPU and still runs out of host RAM.

---

### Training data layout

Datasets need paired images and masks:

```
<data_root>/images/<volume_id>/slice_XXXX.png
<data_root>/masks/<volume_id>/slice_XXXX.png
```

Masks hold raw class indices (0=background, 1=IRF, 2=SRF, 3=PED) — see
[Label scheme](#label-scheme). This is exactly what
`scripts/generate_demo_data.py` produces; each synthetic volume gets a random
subset of the three compartments, so the absent-class handling in the metrics
is actually exercised. Uploaded volumes have no masks and
so cannot be trained on directly — supply your own annotations in this layout.

---

## Optional: Celery

Training jobs run through FastAPI `BackgroundTasks` by default, which needs no
broker. For multi-worker or distributed jobs:

```bash
pip install celery redis
```

Then, with `CELERY_BROKER_URL` set:

```bash
celery -A app.celery_app.celery worker --loglevel=info
```

The app checks whether a broker is actually reachable and silently falls back to
`BackgroundTasks` if it isn't, so a stale `CELERY_BROKER_URL` can't strand jobs
in a queue nothing is consuming. Note that the job registry is in-memory and
process-local: under Celery, job progress lives in the worker process, so the web
UI's job table won't reflect it. Point both at a shared store (Redis or a
database) if you need cross-process progress.

---

## Notes and limitations

- **The synthetic dataset is not clinical data.** It generates layered gradients
  with a blob "lesion" — enough to exercise the pipeline, nothing more. Dice
  scores on it say nothing about real-world performance.
- **The stub checkpoint is randomly initialized.** `make_stub_checkpoint.py`
  exists to verify the load → predict → overlay → PDF path. Its predictions are
  meaningless until you actually train.
- **The 3D UNet is deliberately minimal** — a small from-scratch volumetric net
  with no pretrained backbone. Swap in a 3D ResNet or MONAI's UNet for real
  volumetric work; the training and inference code only depend on its
  `(B, 1, D, H, W) -> (B, C, D, H, W)` shape contract.
- **Batch-size defaults are conservative starting points**, not the result of
  exhaustive tuning. If you hit CUDA OOM, lower `BATCH_SIZE_OVERRIDE` and raise
  `ACCUM_STEPS_OVERRIDE` to keep the effective batch size constant.
- **The VRAM warning is a heuristic** based on rough per-encoder minimums, not a
  measured memory model.
- **Grad-CAM is not wired into the application.** `utils/gradcam.py` defines a
  working hook, but no route, template or script calls it — there is no
  explainability view in the UI. It is also written for the legacy binary head:
  it scores `sigmoid(logits).mean()` over every channel, which for a multiclass
  head averages in background and would mostly explain "where is background".
  Using it needs a class-targeted score and a finer target layer than
  `encoder.layer4` (stride 32 — a 4x4 grid at `IMG_SIZE=128`). It can also
  legitimately return an all-zero heatmap when every gradient-weighted
  activation is negative and the ReLU suppresses it, which undertrained
  checkpoints do routinely.
- **Authentication exists but is not a clinical identity system.** Every page
  and data endpoint requires sign-in, and restricted routes are guarded
  server-side by `require_role` (see [Users and roles](#users-and-roles)).
  What is missing is everything around it: no account lockout, no password
  rotation, no MFA, no audit log of clinical actions, and sessions are signed
  cookies rather than revocable server-side records. Bind to localhost or put
  it behind an authenticating reverse proxy before exposing it anywhere, and
  do not put real patient data behind it without a security review.
