"""PyTorch Datasets for 2D, 2.5D, and 3D training, reading from a directory
laid out as produced by `utils.synthetic_data.generate_demo_dataset`:

    root/images/<volume_id>/slice_0000.png ...
    root/masks/<volume_id>/slice_0000.png ...

Real uploaded volumes are converted into this same layout on ingest (see
app/storage.py) so a single dataset implementation serves both demo and
real data.
"""
from __future__ import annotations

from pathlib import Path
from typing import List, Tuple

import numpy as np
import torch
from PIL import Image
from torch.utils.data import Dataset


def _list_volumes(root: Path) -> List[str]:
    images_dir = Path(root) / "images"
    return sorted(p.name for p in images_dir.iterdir() if p.is_dir())


def _list_slices(volume_dir: Path) -> List[Path]:
    return sorted(volume_dir.glob("slice_*.png"))


def _annotated_positions(slice_paths: List[Path], mask_dir: Path) -> List[int]:
    """Positions within ``slice_paths`` that have a matching mask file.

    Real datasets are often annotated sparsely: the Duke DME volumes carry
    61 B-scans but only 11 reference masks. Indexing by mask presence keeps
    the unannotated B-scans available as 2.5D *input* context while never
    training or validating on a slice that has no ground truth.

    Masks are paired by filename, not by position, so a missing or extra
    mask shifts nothing.
    """
    return [i for i, p in enumerate(slice_paths) if (mask_dir / p.name).is_file()]


def load_gray_slice(path: Path, size: int) -> np.ndarray:
    img = Image.open(path).convert("L").resize((size, size), Image.BILINEAR)
    return np.asarray(img, dtype=np.float32) / 255.0


def load_mask_slice(path: Path, size: int) -> np.ndarray:
    """Legacy binary mask loader: returns a float {0.0, 1.0} map."""
    img = Image.open(path).convert("L").resize((size, size), Image.NEAREST)
    arr = np.asarray(img, dtype=np.float32) / 255.0
    return (arr >= 0.5).astype(np.float32)


def load_label_slice(path: Path, size: int, num_classes: int) -> np.ndarray:
    """Load a segmentation mask as an integer label map of class indices.

    Always resized with NEAREST -- any interpolation would invent class
    indices that do not exist (e.g. averaging IRF=1 and PED=3 into SRF=2).

    Three on-disk encodings are accepted, because annotation exports vary:

    1. raw class indices (0, 1, 2, 3)  -- the canonical form
    2. binary 0/255                    -- mapped to 0/1
    3. evenly scaled for viewing       -- e.g. 0/85/170/255 for 4 classes,
                                          divided back down to indices

    Anything else raises rather than guessing, since a silently mis-decoded
    mask produces plausible-looking but meaningless training targets.
    """
    if num_classes == 1:
        return load_mask_slice(path, size)

    img = Image.open(path).convert("L").resize((size, size), Image.NEAREST)
    arr = np.asarray(img, dtype=np.int64)
    values = np.unique(arr)

    if values.max() < num_classes:
        return arr

    if set(values.tolist()) <= {0, 255}:
        return (arr == 255).astype(np.int64)

    step = 255 // (num_classes - 1)
    if step > 0 and np.all(values % step == 0) and values.max() // step < num_classes:
        return arr // step

    raise ValueError(
        f"Cannot decode {path} as a {num_classes}-class label map. Found pixel "
        f"values {values.tolist()[:10]}; expected class indices 0..{num_classes - 1}, "
        f"binary 0/255, or values evenly scaled by {step}."
    )


def _target_tensor(label_map: np.ndarray, num_classes: int) -> torch.Tensor:
    """Shape the target the way its loss expects.

    Binary head: float (1, ...) to match a single sigmoid logit channel.
    Multiclass head: int64 class indices with no channel axis, which is what
    ``F.cross_entropy`` and ``MulticlassDiceCELoss`` consume.
    """
    if num_classes == 1:
        return torch.from_numpy(label_map[np.newaxis, ...].astype(np.float32))
    return torch.from_numpy(label_map.astype(np.int64))


class Oct2DDataset(Dataset):
    """Single-slice dataset for COMPUTE_MODE="2D"."""

    def __init__(self, root: Path, img_size: int = 256, num_classes: int = 4):
        self.root = Path(root)
        self.img_size = img_size
        self.num_classes = num_classes
        # Slice paths are resolved once here rather than re-globbed per item;
        # a real volume has tens of B-scans and globbing in __getitem__ makes
        # every epoch pay for a directory listing per sample.
        self.slices: dict = {}
        self.index: List[Tuple[str, int]] = []
        for vol in _list_volumes(self.root):
            paths = _list_slices(self.root / "images" / vol)
            self.slices[vol] = paths
            positions = _annotated_positions(paths, self.root / "masks" / vol)
            self.index.extend((vol, i) for i in positions)

    def __len__(self) -> int:
        return len(self.index)

    def __getitem__(self, idx: int):
        vol, slice_idx = self.index[idx]
        img_path = self.slices[vol][slice_idx]
        mask_path = self.root / "masks" / vol / img_path.name

        image = load_gray_slice(img_path, self.img_size)[np.newaxis, ...]  # (1, H, W)
        target = load_label_slice(mask_path, self.img_size, self.num_classes)
        return torch.from_numpy(image), _target_tensor(target, self.num_classes)


class Oct25DDataset(Dataset):
    """Slice-stack dataset for COMPUTE_MODE="2.5D": center slice +/- K neighbors as channels.

    Edge slices are handled by clamping the neighbor index to the volume
    bounds (repeating the edge slice) rather than zero-padding, so the
    network always sees plausible tissue context.
    """

    def __init__(self, root: Path, k_slices: int = 3, img_size: int = 320, num_classes: int = 4):
        self.root = Path(root)
        self.k = k_slices
        self.img_size = img_size
        self.num_classes = num_classes
        self.slices: dict = {}
        self.index: List[Tuple[str, int, int]] = []  # (volume, center_idx, num_slices)
        for vol in _list_volumes(self.root):
            paths = _list_slices(self.root / "images" / vol)
            self.slices[vol] = paths
            # Centres must be annotated; neighbours need not be. This is what
            # lets a sparsely annotated volume still supply real 2.5D context.
            positions = _annotated_positions(paths, self.root / "masks" / vol)
            self.index.extend((vol, i, len(paths)) for i in positions)

    def __len__(self) -> int:
        return len(self.index)

    def __getitem__(self, idx: int):
        vol, center, n = self.index[idx]
        slice_paths = self.slices[vol]

        channels = []
        for offset in range(-self.k, self.k + 1):
            neighbor_idx = min(max(center + offset, 0), n - 1)
            channels.append(load_gray_slice(slice_paths[neighbor_idx], self.img_size))
        image = np.stack(channels, axis=0)  # (2K+1, H, W)

        mask_path = self.root / "masks" / vol / slice_paths[center].name
        target = load_label_slice(mask_path, self.img_size, self.num_classes)
        return torch.from_numpy(image), _target_tensor(target, self.num_classes)


class Oct3DDataset(Dataset):
    """Whole-volume dataset for COMPUTE_MODE="3D". Volumes are resized to a
    fixed (D, H, W) cube for batching -- keep img_size modest (see
    app/config.py) since 3D tensors are memory-hungry.
    """

    def __init__(self, root: Path, img_size: int = 128, depth: int = 32, num_classes: int = 4):
        self.root = Path(root)
        self.img_size = img_size
        self.depth = depth
        self.num_classes = num_classes
        self.volumes = _list_volumes(self.root)

        # A volumetric model needs dense supervision: it resamples the image
        # and mask stacks independently onto `depth` slices, so if a volume
        # has 61 B-scans but only 11 masks the two stacks describe different
        # anatomy and every target is silently misaligned. Sparsely annotated
        # datasets (e.g. Duke DME) need masked/partial supervision, which this
        # dataset does not implement -- so refuse rather than train on noise.
        for vol in self.volumes:
            n_img = len(_list_slices(self.root / "images" / vol))
            n_mask = len(_list_slices(self.root / "masks" / vol))
            if n_img != n_mask:
                raise ValueError(
                    f"Volume {vol!r} has {n_img} B-scans but {n_mask} masks. The 3D "
                    f"pipeline requires a mask for every slice; this dataset is "
                    f"annotated sparsely. Use 2D or 2.5D, which supervise only on "
                    f"annotated slices, or implement partial supervision for 3D."
                )

    def __len__(self) -> int:
        return len(self.volumes)

    def _load_volume_stack(self, vol_dir: Path, loader) -> np.ndarray:
        paths = sorted(vol_dir.glob("slice_*.png"))
        idxs = np.linspace(0, len(paths) - 1, self.depth).round().astype(int)
        slices = [loader(paths[i], self.img_size) for i in idxs]
        return np.stack(slices, axis=0)

    def __getitem__(self, idx: int):
        vol = self.volumes[idx]
        image = self._load_volume_stack(self.root / "images" / vol, load_gray_slice)[np.newaxis, ...]  # (1,D,H,W)
        label_loader = lambda path, size: load_label_slice(path, size, self.num_classes)
        target = self._load_volume_stack(self.root / "masks" / vol, label_loader)  # (D,H,W)
        return torch.from_numpy(image), _target_tensor(target, self.num_classes)


def build_dataset(compute_mode: str, root: Path, img_size: int, k_slices: int = 3,
                   depth: int = 32, num_classes: int = 4) -> Dataset:
    if compute_mode == "2D":
        return Oct2DDataset(root, img_size=img_size, num_classes=num_classes)
    if compute_mode == "2.5D":
        return Oct25DDataset(root, k_slices=k_slices, img_size=img_size, num_classes=num_classes)
    if compute_mode == "3D":
        return Oct3DDataset(root, img_size=img_size, depth=depth, num_classes=num_classes)
    raise ValueError(f"Unknown compute_mode: {compute_mode!r}")


def observed_label_set(root: Path, max_masks: int = 400) -> dict:
    """Which class indices actually occur in a dataset's masks.

    The dashboard lets an operator pick a segmentation head width, and the
    default came from the app config rather than from the data. On Duke --
    which carries background and IRF only -- that silently produced a 4-class
    head whose SRF and PED channels were trained on nothing but zeros, and
    which did not match the head width the protocol freezes. Nothing failed;
    the run simply answered a different question from the one intended.

    This reports what the masks contain so the choice can be checked against
    the data instead of assumed. It reads at most `max_masks` files, which is
    enough to see every class that occurs with any regularity and keeps the
    call fast enough to run on a form submission.

    Returns ``{"labels": [...], "max_label": int, "min_num_classes": int,
    "masks_read": int, "complete": bool}``. ``complete`` is False when the
    sample was truncated, in which case a class occurring in only a handful
    of unread masks could still have been missed -- so the result is used to
    REJECT a head that is provably too small, never to silently shrink one.
    """
    mask_root = Path(root) / "masks"
    if not mask_root.is_dir():
        return {"labels": [], "max_label": 0, "min_num_classes": 1,
                "masks_read": 0, "complete": False}

    paths: List[Path] = []
    for volume in sorted(p for p in mask_root.iterdir() if p.is_dir()):
        paths.extend(sorted(volume.glob("slice_*.png")))
    total = len(paths)
    sample = paths[:max_masks]

    labels: set[int] = set()
    for p in sample:
        with Image.open(p) as im:
            labels.update(np.unique(np.asarray(im.convert("L"))).tolist())

    # A legacy binary mask stores foreground as 255 rather than as class 1.
    if labels and max(labels) == 255:
        labels = {0, 1} if labels <= {0, 255} else labels

    ordered = sorted(labels)
    max_label = max(ordered) if ordered else 0
    return {
        "labels": ordered,
        "max_label": int(max_label),
        "min_num_classes": int(max_label) + 1,
        "masks_read": len(sample),
        "complete": len(sample) == total,
    }


def item_identifiers(dataset) -> list:
    """``(volume_id, slice_index)`` per item, following Subsets to their base.

    The held-out predictions are saved alongside these, on the supervisor's
    instruction of 15 October 2026, so that any present or future metric can
    be recomputed without retraining. Saving the arrays alone would not
    achieve that: a stack of eleven masks with no record of which patient or
    which B-scan each came from cannot be re-aggregated per patient, matched
    against a different annotator, or inspected for a named failure case.

    ``item_volume_ids`` in training/splits.py answers a narrower question --
    the volume of every item in a whole dataset, for splitting -- and does not
    follow Subsets. The fold's test set IS a Subset, so it needs this.
    """
    from torch.utils.data import Subset

    base = dataset
    mapping = None
    while isinstance(base, Subset):
        mapping = (list(base.indices) if mapping is None
                    else [base.indices[i] for i in mapping])
        base = base.dataset

    # 2D index entries are (volume, slice_idx); 2.5D are
    # (volume, centre_idx, n_slices) -- the centre slice is the one scored.
    index = getattr(base, "index", None)
    if index is not None:
        entries = index if mapping is None else [index[i] for i in mapping]
        return [(str(e[0]), int(e[1])) for e in entries]

    # 3D: one item per volume, so there is no slice index to record.
    volumes = getattr(base, "volumes", None)
    if volumes is not None:
        chosen = volumes if mapping is None else [volumes[i] for i in mapping]
        return [(str(v), -1) for v in chosen]

    raise TypeError(
        f"{type(base).__name__} exposes neither .index nor .volumes, so its "
        f"items cannot be identified and predictions saved from it could not "
        f"be traced back to a patient."
    )
