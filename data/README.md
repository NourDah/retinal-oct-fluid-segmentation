# Training data

Real datasets go here. **This directory is gitignored** — it holds patient
data, and RETOUCH is licence-restricted and cannot be redistributed.

Two rules are enforced by the code, not just convention:

1. The data root must live **inside the project directory**. `POST /train`
   rejects anything outside it ([`app/routes/train.py`](../app/routes/train.py)),
   so a path like `D:\datasets\retouch` will not be accepted.
2. It must contain an `images/` subdirectory, or the route rejects it.

## Layout

```
data/retouch/
  images/<volume_id>/slice_0000.png    B-scans, 8-bit grayscale
  masks/<volume_id>/slice_0000.png     label maps, pixel value = class index
  raw/                                 original downloads (optional, gitignored)
```

Image and mask filenames must **match exactly** within a volume — the
datasets pair them by name, not by position.

## Mask encoding

Mask pixel values are raw class indices, **not** scaled to 0–255:

| Value | Class |
| --- | --- |
| 0 | background |
| 1 | IRF — intraretinal fluid |
| 2 | SRF — subretinal fluid |
| 3 | PED — pigment epithelial detachment |

Mask PNGs therefore look almost black in an image viewer. That is expected;
it is what makes the encoding unambiguous. See
[`training/labels.py`](../training/labels.py).

`load_label_slice` also accepts binary 0/255 masks and evenly-scaled masks
(0/85/170/255), and raises rather than guessing on anything else — a silently
mis-decoded mask produces plausible-looking but meaningless training targets.

## Running a training job

```bash
python scripts/train_cli.py --data-root data/retouch --epochs 50
```

Or from the dashboard, by setting **Dataset root** to `data/retouch`.

## Before you train on real data

- **RETOUCH does not ship as PNG stacks.** You will need a conversion step
  from its native format into the layout above. Write it as a script under
  `scripts/` so the conversion is reproducible and auditable, and keep the
  originals in `raw/`.
- **Preserve voxel spacing during conversion.** Vendors differ, and cubic
  pixels are not comparable across devices. Record per-volume spacing — the
  assessment rule needs it to report physical fluid volumes.
- **Splitting is grouped, and asserted to be.** `train_loop.py` uses
  `grouped_split` from [`training/splits.py`](../training/splits.py), so every
  B-scan from one patient lands wholly in train or wholly in validation, and a
  group crossing the boundary raises `LeakageError`. Supply a `groups.json` if
  one patient contributes more than one volume — without it the grouping unit
  falls back to the volume, which is only safe when that assumption holds.
- **Cross-validation is available for small datasets.** `grouped_kfold` yields
  leave-one-patient-out folds; see [`scripts/crossval_cli.py`](../scripts/crossval_cli.py).
  With ten patients a single 80/20 split validates on two of them, which is too
  unstable to compare configurations.
