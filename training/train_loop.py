"""Training loop: CUDA mixed precision, gradient accumulation, BCE+Dice loss,
and checkpointing to models/{name}/{version}/.

AMP goes through training/amp_compat.py, which selects the non-deprecated
torch.amp API when available and falls back to torch.cuda.amp otherwise.
Autocast/scaling are disabled automatically on CPU-only runs.

Designed to be called from a FastAPI BackgroundTask (see app/routes/train.py)
or directly from scripts/train_cli.py.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

import torch
from torch.utils.data import DataLoader

from app import config as app_config
from training.amp_compat import autocast, make_grad_scaler
from training.datasets import build_dataset
from training.jobs import job_registry
from training.labels import class_names
from training.losses import build_loss, compute_class_weights, describe_class_weights
from training.model_factory import build_model
from training.splits import describe_split, grouped_split
from utils.memory import MemoryTracker
from utils.metrics import dice_coefficient, logits_to_labels, macro_dice, per_class_dice


def _next_version(model_dir: Path) -> str:
    model_dir.mkdir(parents=True, exist_ok=True)
    existing = [p.name for p in model_dir.iterdir() if p.is_dir() and p.name.startswith("v")]
    nums = []
    for name in existing:
        try:
            nums.append(int(name[1:]))
        except ValueError:
            continue
    return f"v{max(nums, default=0) + 1}"


def train_on_split(
    train_ds,
    val_ds,
    *,
    epochs: int,
    compute_mode: str,
    encoder_name: str,
    k_slices: int,
    img_size: int,
    batch_size: int,
    accum_steps: int,
    learning_rate: float,
    num_classes: int,
    device: torch.device,
    pretrained: bool = True,
    # Off for every reported fit. True only in the stem-initialisation
    # ablation -- see training/encoders.py::_adapt_first_conv.
    divide_stem: bool = False,
    seed: Optional[int] = None,
    memory: Optional[MemoryTracker] = None,
    on_epoch=None,
    on_best=None,
    keep_best_state: bool = False,
    class_weights: Optional[torch.Tensor] = None,
    early_stop=None,
) -> dict:
    """Train one model on one already-made split, and report what happened.

    The loop lives here so that the web app's single-split job and the
    cross-validation sweep cannot drift apart: an arm measured by
    `scripts/crossval_cli.py` is trained by exactly the code that trains a
    model the clinic would use.

    Splitting is the caller's job -- this function never splits, so it cannot
    leak. Callers pass subsets from `grouped_split` or `grouped_kfold`.

    Args:
        on_epoch: called as ``(epoch, avg_loss, val_dice, val_per_class,
            mem_snapshot)`` after every epoch, for logging and job progress.
        on_best: called as ``(epoch, model, val_dice, val_per_class, history,
            mem_snapshot)`` whenever validation improves, so a caller can
            checkpoint mid-run rather than risk losing a long run to a crash.
        keep_best_state: keep a CPU copy of the best weights in the result.
            Off by default -- a cross-validation sweep wants metrics, not ten
            sets of weights held in memory at once.
        early_stop: zero-argument predicate consulted after every epoch; the
            loop ends when it returns True. The stopping RULE lives in the
            caller, so the protocol can declare it (patience, minimum epochs)
            without this function knowing anything about it.
        seed: makes the fit reproducible -- weight initialisation and data
            order both become functions of it. Omitted, the run draws on
            whatever the process RNG happens to hold, which is not the same
            twice. See the seeding note in the body.

    Returns:
        ``{"history", "best_epoch", "best_dice", "best_per_class",
        "best_state", "memory"}``.
    """
    # REPRODUCIBILITY. The protocol declares that the seed governs fold
    # assignment, inner-patient choice, weight initialisation AND data order.
    # Until 14 October 2026 only the first two were true: nothing in the sweep
    # path ever seeded the torch RNG, so the decoder's initial weights and the
    # order the batches arrived in came from whatever state the interpreter
    # started with -- different in every subprocess, and every fit runs in its
    # own. Two fits at the same (arm, seed, fold) differed by up to 0.117 Dice,
    # which is larger than any difference the arms are being compared for.
    if seed is not None:
        torch.manual_seed(seed)
    # The training loader gets its OWN generator rather than drawing on the
    # global RNG. Otherwise the data order would depend on how many draws model
    # construction happened to consume first, and resnet18 and resnet50 do not
    # consume the same number -- so two arms at the same (arm, seed, fold)
    # would see their batches in different orders, confounding the architecture
    # difference the pairing exists to isolate.
    shuffle_generator = (torch.Generator().manual_seed(seed)
                          if seed is not None else None)
    train_loader = DataLoader(train_ds, batch_size=batch_size, shuffle=True,
                               num_workers=0, drop_last=False,
                               generator=shuffle_generator)
    val_loader = DataLoader(val_ds, batch_size=batch_size, shuffle=False,
                             num_workers=0) if val_ds is not None else None

    model = build_model(compute_mode, encoder_name, k_slices=k_slices,
                         num_classes=num_classes, pretrained=pretrained,
                         divide_stem=divide_stem)
    model.to(device)

    loss_kwargs = {}
    if class_weights is not None and num_classes > 1:
        loss_kwargs["class_weights"] = class_weights
    criterion = build_loss(num_classes, **loss_kwargs).to(device)
    optimizer = torch.optim.Adam(model.parameters(), lr=learning_rate)
    scaler = make_grad_scaler(device.type, enabled=(device.type == "cuda"))

    best_dice = -1.0
    best_epoch = None
    # True only if no epoch produced a defined validation Dice and the final
    # epoch was kept as a fallback -- see the selection rule in the loop.
    selection_degenerate = False
    best_per_class = None
    best_state = None
    # Per-epoch curve. Recording only the best epoch would truncate the curve
    # there, and it is precisely the epochs *after* the best one that show
    # whether the run plateaued or was still improving when the epoch budget
    # ran out -- the difference between "converged" and merely "stopped".
    history: list[dict] = []

    for epoch in range(1, epochs + 1):
        model.train()
        running_loss = 0.0
        optimizer.zero_grad(set_to_none=True)

        for step, (images, masks) in enumerate(train_loader):
            images = images.to(device, non_blocking=True)
            masks = masks.to(device, non_blocking=True)

            with autocast(device.type, enabled=(device.type == "cuda")):
                logits = model(images)
                loss = criterion(logits, masks) / accum_steps

            scaler.scale(loss).backward()

            if (step + 1) % accum_steps == 0 or (step + 1) == len(train_loader):
                scaler.step(optimizer)
                scaler.update()
                optimizer.zero_grad(set_to_none=True)

            running_loss += loss.item() * accum_steps

        avg_loss = running_loss / max(len(train_loader), 1)

        val_dice = None
        val_per_class = None
        if val_loader is not None:
            val_dice, val_per_class = _evaluate(model, val_loader, device, num_classes)

        # Cumulative within the run, so a flat curve after the first epoch is
        # the expected shape and a rising one points at a leak.
        mem_snapshot = memory.snapshot() if memory is not None else {}
        history.append({
            "epoch": epoch,
            "train_loss": round(avg_loss, 4),
            "val_dice": round(val_dice, 4) if val_dice is not None else None,
            "val_dice_per_class": val_per_class,
            "host_peak_mb": mem_snapshot.get("host_peak_mb"),
        })

        if on_epoch is not None:
            on_epoch(epoch, avg_loss, val_dice, val_per_class, mem_snapshot)

        # MODEL SELECTION RULE, frozen for the experiment:
        #
        #   select the epoch with the highest validation macro Dice;
        #   ties go to the EARLIEST such epoch;
        #   an epoch whose Dice is undefined is never selectable.
        #
        # Ties break to the earliest epoch, with the same 1e-6 tolerance the
        # early-stopping rule uses, so that the two rules agree on what counts
        # as an improvement. They previously disagreed: selection accepted a
        # tie ("improved") while early stopping did not ("plateau"), so a run
        # that levelled off reported a best epoch at the very end of the run
        # while patience had been counting from the start of the plateau. The
        # logs then showed best_epoch == epochs_run for exactly the runs that
        # had converged earliest, which reads as a run that never settled. On
        # equal validation Dice the earlier epoch is also the better choice on
        # its own merits: same score, less fitting, less chance of riding a
        # fluctuation.
        #
        # An undefined Dice (macro_dice returns None when neither prediction
        # nor target holds any foreground) says nothing about segmentation
        # quality, so such an epoch cannot win selection. It does not arise on
        # Duke -- every one of the ten patients carries fluid in its annotated
        # slices, so a held-out fold always has a foreground target -- but the
        # rule is stated rather than left to chance. The fallback below covers
        # the case where no epoch ever produced a defined Dice.
        if val_dice is not None and val_dice > best_dice + 1e-6:
            best_dice = val_dice
            best_epoch = epoch
            best_per_class = val_per_class
            if keep_best_state:
                best_state = {k: v.detach().cpu().clone()
                              for k, v in model.state_dict().items()}
            if on_best is not None:
                on_best(epoch, model, val_dice, val_per_class, history, mem_snapshot)
        elif best_epoch is None and epoch == epochs:
            # No epoch ever scored a defined Dice. Keep the final epoch so the
            # run still yields a checkpoint, and mark it: a selection that was
            # never actually a selection must not be reported as one.
            best_epoch = epoch
            best_per_class = val_per_class
            selection_degenerate = True
            if keep_best_state:
                best_state = {k: v.detach().cpu().clone()
                              for k, v in model.state_dict().items()}
            if on_best is not None:
                on_best(epoch, model, val_dice, val_per_class, history, mem_snapshot)

        # Checked after the best-checkpoint bookkeeping, so a run that stops
        # on the improving epoch still records it.
        if early_stop is not None and early_stop():
            break

    return {
        "history": history,
        "best_epoch": best_epoch,
        "best_dice": best_dice if best_dice >= 0 else None,
        "best_per_class": best_per_class,
        "best_state": best_state,
        "selection_degenerate": selection_degenerate,
        "memory": memory.snapshot() if memory is not None else {},
    }


def train_model(
    job_id: str,
    model_name: str,
    data_root: Path,
    epochs: int = 5,
    compute_mode: Optional[str] = None,
    encoder_name: Optional[str] = None,
    k_slices: Optional[int] = None,
    img_size: Optional[int] = None,
    batch_size: Optional[int] = None,
    accum_steps: Optional[int] = None,
    learning_rate: Optional[float] = None,
    num_classes: Optional[int] = None,
    seed: int = 42,
    pretrained: bool = True,
    balance_classes: bool = True,
) -> None:
    """Run a full training job, updating `job_registry` as it progresses.

    All the *_None params default to the auto-detected app_config values,
    but can be overridden per-job (e.g. from the UI's manual encoder/mode
    switch, used for testing different configurations).
    """
    compute_mode = compute_mode or app_config.COMPUTE_MODE
    encoder_name = encoder_name or app_config.ENCODER_NAME
    k_slices = k_slices if k_slices is not None else app_config.K_SLICES
    img_size = img_size or app_config.IMG_SIZE
    batch_size = batch_size or app_config.BATCH_SIZE
    accum_steps = accum_steps or app_config.ACCUM_STEPS
    learning_rate = learning_rate or app_config.LEARNING_RATE
    num_classes = num_classes or app_config.NUM_CLASSES
    device = torch.device(app_config.DEVICE)

    job_registry.update(job_id, status="running", compute_mode=compute_mode,
                         encoder_name=encoder_name, total_epochs=epochs,
                         message="Preparing dataset")

    # Peak-memory tracking deliberately spans dataset construction and model
    # build as well as the loop: the figure that decides whether a
    # configuration is runnable on a given machine is the whole run's high
    # water mark, not the training loop's alone.
    memory = MemoryTracker(device_type=device.type)
    memory.start()

    try:
        dataset = build_dataset(compute_mode, data_root, img_size=img_size,
                                 k_slices=k_slices, num_classes=num_classes)
        if len(dataset) == 0:
            raise RuntimeError(f"No training data found under {data_root}. "
                                f"Run scripts/generate_demo_data.py or upload a volume first.")

        # Grouped split: every slice from one patient goes wholly into train
        # or wholly into validation. Splitting individual slices would put
        # near-duplicate neighbouring B-scans on both sides, and validation
        # would measure memorisation rather than generalisation. See
        # training/splits.py for why this matters more for 2.5D than 2D.
        val_frac = 0.2 if len(dataset) >= 5 else 0.0
        train_ds, val_ds, split_report = grouped_split(
            dataset, val_frac=val_frac, seed=seed, root=data_root,
        )
        print(f"[train] split: {describe_split(split_report)}")
        job_registry.update(job_id, message=f"Split: {describe_split(split_report)}")

        # Measured on the TRAINING subset only -- taking frequencies from the
        # whole dataset would leak validation label statistics across the split.
        class_weights = None
        if balance_classes and num_classes > 1:
            class_weights = compute_class_weights(train_ds, num_classes, seed=seed)
            summary = describe_class_weights(class_weights, class_names(num_classes))
            print(f"[train] class weights: {summary}")
            job_registry.update(job_id, message=f"Class weights: {summary}")

        model_dir = app_config.MODELS_DIR / model_name
        version = _next_version(model_dir)
        version_dir = model_dir / version
        version_dir.mkdir(parents=True, exist_ok=True)
        job_registry.update(job_id, model_name=model_name, version=version)

        def report_epoch(epoch, avg_loss, val_dice, val_per_class, mem_snapshot):
            job_registry.update(
                job_id, epoch=epoch, loss=round(avg_loss, 4),
                dice=round(val_dice, 4) if val_dice is not None else None,
                dice_per_class=val_per_class,
                message=f"Epoch {epoch}/{epochs} complete",
            )
            print(f"[train] job={job_id} epoch={epoch}/{epochs} loss={avg_loss:.4f} "
                  f"val_macro_dice={val_dice if val_dice is None else round(val_dice, 4)} "
                  f"per_class={val_per_class}")

        def save_best(epoch, model, val_dice, val_per_class, history, mem_snapshot):
            # Written on every improvement rather than once at the end, so a
            # long run that dies mid-way still leaves its best checkpoint.
            _save_checkpoint(version_dir, model, {
                "model_name": model_name,
                "version": version,
                "compute_mode": compute_mode,
                "encoder_name": encoder_name,
                "k_slices": k_slices,
                "img_size": img_size,
                "num_classes": num_classes,
                "split": split_report.as_dict(),
                "seed": seed,
                "class_names": class_names(num_classes),
                "epoch": epoch,
                "best_epoch": epoch,
                "val_dice": val_dice,
                "val_dice_per_class": val_per_class,
                "epochs_requested": epochs,
                "epochs_run": len(history),
                "history": list(history),
                "memory": mem_snapshot,
                "batch_size": batch_size,
                "accum_steps": accum_steps,
                "effective_batch_size": batch_size * accum_steps,
                "class_weights": (class_weights.tolist() if class_weights is not None else None),
                "promoted": False,
            })

        result = train_on_split(
            train_ds, val_ds, epochs=epochs, compute_mode=compute_mode,
            encoder_name=encoder_name, k_slices=k_slices, img_size=img_size,
            batch_size=batch_size, accum_steps=accum_steps,
            learning_rate=learning_rate, num_classes=num_classes,
            device=device, pretrained=pretrained, memory=memory,
            on_epoch=report_epoch, on_best=save_best,
            class_weights=class_weights,
        )

        # The checkpoint on disk is the best epoch's, which may be well before
        # the last. Rewrite only the run-level keys, so the metadata carries the
        # whole curve while epoch/val_dice keep describing the saved weights.
        final_memory = result["memory"]
        _update_metadata(version_dir, history=result["history"],
                          epochs_run=len(result["history"]),
                          epochs_requested=epochs, memory=final_memory)

        print(f"[train] peak host memory: {final_memory['host_peak_mb']} MB "
              f"(baseline {final_memory['host_baseline_mb']} MB, "
              f"delta {final_memory['host_delta_mb']} MB)")

        job_registry.update(job_id, status="completed", message="Training complete")

    except Exception as exc:  # surfaced to the UI via job status polling
        job_registry.update(job_id, status="failed", message=f"Training failed: {exc}")
        raise
    finally:
        memory.stop()


def _evaluate(model, loader, device, num_classes: int):
    """Validation pass. Returns ``(primary_dice, per_class_dice_by_name)``.

    For a multiclass head the primary figure is lesion-wise macro Dice --
    the mean over IRF/SRF/PED, excluding background. Reporting a
    background-inclusive average would be dominated by the ~99% of voxels
    that are background and would stay high even for a model that never
    predicts fluid at all.

    Per-class scores are averaged only over the batches in which that class
    was present (in the prediction or the target), so a compartment absent
    from most validation volumes is not diluted towards 1.0 by the volumes
    that never contained it.
    """
    model.eval()

    if num_classes == 1:
        dices = []
        with torch.no_grad():
            for images, masks in loader:
                images = images.to(device)
                masks = masks.to(device)
                with autocast(device.type, enabled=(device.type == "cuda")):
                    logits = model(images)
                    probs = torch.sigmoid(logits)
                dices.append(dice_coefficient(probs, masks))
        mean = sum(dices) / max(len(dices), 1)
        return mean, {"lesion": round(mean, 4)}

    names = class_names(num_classes)
    macro_scores = []
    class_sums = {c: 0.0 for c in range(num_classes)}
    class_counts = {c: 0 for c in range(num_classes)}

    with torch.no_grad():
        for images, targets in loader:
            images = images.to(device)
            targets = targets.to(device)
            with autocast(device.type, enabled=(device.type == "cuda")):
                logits = model(images)

            pred_labels = logits_to_labels(logits)
            true_labels = targets.detach().cpu().numpy()

            # None = no foreground in prediction or target: a correctly empty
            # slice, which carries no information about segmentation quality.
            # Counting it would hand the model a free perfect score -- 32 of
            # Duke's 110 annotated B-scans are empty.
            batch_macro = macro_dice(pred_labels, true_labels, num_classes)
            if batch_macro is not None:
                macro_scores.append(batch_macro)
            for c, value in per_class_dice(pred_labels, true_labels, num_classes).items():
                if value is not None:
                    class_sums[c] += value
                    class_counts[c] += 1

    primary = sum(macro_scores) / max(len(macro_scores), 1)
    per_class = {
        names[c]: (round(class_sums[c] / class_counts[c], 4) if class_counts[c] else None)
        for c in range(num_classes)
    }
    return primary, per_class


def _save_checkpoint(version_dir: Path, model, metadata: dict) -> None:
    torch.save(model.state_dict(), version_dir / "checkpoint.pt")
    with open(version_dir / "metadata.json", "w") as f:
        json.dump(metadata, f, indent=2)


def _update_metadata(version_dir: Path, **fields) -> None:
    """Merge `fields` into an existing metadata.json, leaving other keys intact.

    Used to write the full training history once the loop ends. The weights on
    disk are the best epoch's, so `epoch` / `val_dice` / `val_dice_per_class`
    must keep describing *those* weights -- only run-level keys are updated
    here. Does nothing if no checkpoint was ever written (e.g. epochs=0).
    """
    meta_path = version_dir / "metadata.json"
    if not meta_path.exists():
        return
    metadata = json.loads(meta_path.read_text())
    metadata.update(fields)
    with open(meta_path, "w") as f:
        json.dump(metadata, f, indent=2)


def score_state(state, dataset, *, compute_mode: str, encoder_name: str,
                 k_slices: int, num_classes: int, device: torch.device,
                 batch_size: int, save_predictions=None) -> dict:
    """Score a FIXED set of weights on a dataset, and nothing else.

    Both experiments end by scoring a selected checkpoint on data that took no
    part in selecting it -- the outer held-out patient in the cross-validation
    sweep, the leaky and clean sets in the slice-leakage experiment. They used
    to do it through separate code, which is a poor arrangement for the one
    measurement the thesis reports: two scoring paths can disagree about batch
    handling or eval mode and the difference would look like a result.

    The weights are already fixed when they arrive here. Nothing in this
    function can change them, which is the property that makes the data flow
    one-way and makes it obvious in review if anything ever tries to feed a
    score back into selection.

    THREE STATISTICS, AND WHY ALL THREE ARE RECORDED
    ------------------------------------------------
    ``pooled`` is the protocol's primary endpoint: one Dice over the union of
    all the patient's slices (utils.metrics.pooled_dice). ``slice_mean`` is
    the declared secondary. ``batch_mean`` is the mean of per-batch macro Dice
    -- what the first ninety fits recorded by mistake, kept because the
    superseded results have to remain comparable with the corrected ones, and
    because a reader comparing the two archives should be able to see the
    difference rather than take it on trust.

    The predictions themselves are saved when ``save_predictions`` is given,
    together with the targets and the identifiers -- the volume and slice
    index of every scored item. Correcting this endpoint cost a full re-run of
    all ninety fits precisely because the sweep wrote no predictions and no
    checkpoints, so recomputing a statistic meant retraining. Roughly 65 MB
    for the whole sweep buys the ability to compute any future statistic
    without a single further fit. The identifiers are what make that true: a
    stack of masks with no record of which patient and which B-scan each came
    from cannot be re-aggregated per patient or traced to a failure case.
    """
    import numpy as np

    from training.datasets import item_identifiers
    from utils.metrics import pooled_dice

    model = build_model(compute_mode, encoder_name, k_slices=k_slices,
                         num_classes=num_classes, pretrained=False)
    model.load_state_dict(state)
    model.to(device)
    model.eval()
    loader = DataLoader(dataset, batch_size=batch_size, shuffle=False)

    names = class_names(num_classes)
    pairs = []
    batch_scores = []
    class_sums = {c: 0.0 for c in range(num_classes)}
    class_counts = {c: 0 for c in range(num_classes)}

    with torch.no_grad():
        for images, targets in loader:
            with autocast(device.type, enabled=(device.type == "cuda")):
                logits = model(images.to(device))
            pred = logits_to_labels(logits)
            true = targets.detach().cpu().numpy()
            pairs.append((pred, true))

            batch = macro_dice(pred, true, num_classes)
            if batch is not None:
                batch_scores.append(batch)
            for c, value in per_class_dice(pred, true, num_classes).items():
                if value is not None:
                    class_sums[c] += value
                    class_counts[c] += 1

    pooled, pooled_per_class = pooled_dice(pairs, num_classes)

    slice_scores = []
    for pred, true in pairs:
        for i in range(pred.shape[0]):
            value = macro_dice(pred[i:i + 1], true[i:i + 1], num_classes)
            if value is not None:
                slice_scores.append(value)

    if save_predictions is not None:
        identifiers = item_identifiers(dataset)
        pred_stack = np.concatenate([p.astype(np.uint8) for p, _ in pairs])
        if len(identifiers) != len(pred_stack):
            raise RuntimeError(
                f"{len(identifiers)} identifier(s) for {len(pred_stack)} scored "
                f"item(s): the predictions could not be attributed to patients, "
                f"so they are not saved rather than saved unattributable.")
        save_predictions = Path(save_predictions)
        save_predictions.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(
            save_predictions,
            pred=pred_stack,
            target=np.concatenate([t.astype(np.uint8) for _, t in pairs]),
            volume_id=np.array([v for v, _ in identifiers]),
            slice_index=np.array([i for _, i in identifiers], dtype=np.int32),
            num_classes=np.array(num_classes),
            compute_mode=np.array(compute_mode),
            encoder_name=np.array(encoder_name))

    return {
        "pooled": pooled,
        "pooled_per_class": {names[c]: (round(v, 6) if v is not None else None)
                              for c, v in pooled_per_class.items()},
        "slice_mean": (float(sum(slice_scores) / len(slice_scores))
                        if slice_scores else None),
        "batch_mean": (float(sum(batch_scores) / len(batch_scores))
                        if batch_scores else None),
        "batch_per_class": {
            names[c]: (round(class_sums[c] / class_counts[c], 4)
                        if class_counts[c] else None)
            for c in range(num_classes)},
        "n_slices": int(sum(p.shape[0] for p, _ in pairs)),
        "n_slices_scored": len(slice_scores),
    }
