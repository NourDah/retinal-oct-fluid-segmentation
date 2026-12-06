"""Grouped cross-validation sweep -- the experiment that produces the frontier.

WHY CROSS-VALIDATION AND NOT A SINGLE SPLIT
-------------------------------------------
Duke DME has ten patients. A single 80/20 grouped split validates on two of
them, and a Dice averaged over two patients is too unstable to tell one
architecture from another -- the difference between arms is smaller than the
swing between draws. Leave-one-patient-out uses every patient as validation
exactly once and returns one observation per patient per arm.

That matters for the statistics as much as the stability: paired per-patient
observations are exactly the input the analysis plan calls for, and pairing
removes between-patient variance, which is the largest term when patients
differ more than architectures do.

WHY EACH FIT RUNS IN A FRESH PROCESS
------------------------------------
Peak resident memory is the resource axis of the whole study, so it has to be
attributable to one configuration. It is not, if several fits share a process.
Measured on Duke with three arms run sequentially in one process, the 2.5D arm
reported a LOWER peak (670 MB) than the 2D arm (757 MB) despite taking seven
input channels instead of one -- an allocator artifact of running second,
since the first fit absorbs one-time initialisation into its high-water mark
and later fits reuse memory already returned to the allocator.

So the parent process enumerates the (arm, seed, fold) grid and spawns one
subprocess per fit, each reporting its own peak. `--in-process` disables that
for debugging only; figures produced that way must not be quoted.

RESUME
------
At the amended 100-epoch cap the 90 fits project to roughly 78 hours on this
host, against the 31 hours the superseded 40-epoch cap projected; patience 15
means a run that plateaus costs well under the cap. Results are appended to
the CSV after every fit, and a restart skips (arm, seed, fold) combinations
already present, so a crash costs at most one fit.

WHAT IT WRITES
--------------
One CSV row per (arm, seed, fold), holding the accuracy and the cost side by
side: macro Dice, per-class Dice, peak resident memory, the batch size that
memory was measured at, epochs run, and the validation patient. A memory
figure without its batch size is not comparable across runs -- that is one of
the gaps this thesis is about, so the sweep records the denominator.

No checkpoints are written. This measures configurations; it does not produce
models for the clinic. Use scripts/train_cli.py for that.

USAGE
-----
    python scripts/crossval_cli.py --data-root data/duke_dme --arms 2D,2.5D
    python scripts/crossval_cli.py --data-root data/duke_dme --arms 2D:resnet50 --seeds 3
    python scripts/crossval_cli.py --data-root data/duke_dme --epochs 100 --patience 15
"""
from __future__ import annotations

import argparse
import csv
import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import torch  # noqa: E402

from app import config as app_config  # noqa: E402
from training import protocol  # noqa: E402
from training.datasets import build_dataset  # noqa: E402
from training.splits import (describe_split, grouped_kfold,  # noqa: E402
                              grouped_nested_kfold)
from training.losses import compute_class_weights  # noqa: E402
from training.train_loop import score_state, train_on_split  # noqa: E402
from utils.memory import MemoryTracker  # noqa: E402

RESULT_SENTINEL = "__FIT_RESULT__"

CSV_COLUMNS = [
    "arm", "compute_mode", "encoder_name", "seed", "fold", "n_folds",
    "val_groups", "n_items_train", "n_items_val",
    "best_epoch", "epochs_run", "stopped_early",
    # test_dice_pooled is THE endpoint: the protocol's pooled (volumetric)
    # per-patient Dice. The other two are recorded beside it because the
    # superseded sweep reported the batch mean, and a reader comparing the
    # archives must be able to see the difference rather than trust a claim
    # about it. They are named explicitly so no column called simply
    # "test_dice" can be ambiguous about which statistic it holds again.
    "test_dice_pooled", "test_dice_slice_mean", "test_dice_batch_mean",
    "n_test_slices", "n_test_slices_scored",
    "inner_val_dice", "inner_val_groups", "n_items_inner_val",
    "selection_degenerate",
    "host_peak_mb", "host_delta_mb", "host_peak_os_mb", "cuda_peak_mb",
    "batch_size", "accum_steps", "effective_batch_size",
    "img_size", "k_slices", "num_classes", "pretrained", "divide_stem",
    "isolated",
    "seconds", "finished_utc",
]


def parse_arm(spec: str) -> tuple[str, str | None]:
    """``"2.5D"`` or ``"2D:resnet50"`` -> ``(mode, encoder or None)``."""
    mode, _, encoder = spec.partition(":")
    mode = mode.strip()
    if mode not in {"2D", "2.5D", "3D"}:
        raise argparse.ArgumentTypeError(
            f"Unknown compute mode {mode!r} in arm {spec!r}; expected 2D, 2.5D or 3D."
        )
    return mode, (encoder.strip() or None)


def _score_held_out(best_state, test_ds, *, mode: str, encoder_name: str,
                     k_slices: int, num_classes: int, device, batch_size: int,
                     save_predictions=None):
    """Evaluate the SELECTED checkpoint on the outer held-out patient.

    This is the experiment's endpoint and the only moment the test patient is
    read. The weights passed in are already fixed: they were chosen by the
    inner validation patient, and nothing about this call can change them.
    Keeping the scoring in its own named function is deliberate -- it makes
    the one-way flow visible, and makes it obvious in review if anything ever
    tries to feed a test score back into selection.

    The body is training.train_loop.score_state, shared with the slice-leakage
    experiment so the two cannot disagree about how a fixed checkpoint is
    scored. The name is kept because the protocol names it.

    Returns the dict score_state builds: the pooled endpoint, the two
    secondary statistics, and the per-class breakdown of each.
    """
    return score_state(best_state, test_ds, compute_mode=mode,
                        encoder_name=encoder_name, k_slices=k_slices,
                        num_classes=num_classes, device=device,
                        batch_size=batch_size,
                        save_predictions=save_predictions)


def run_one_fit(*, mode: str, encoder_name: str, seed: int, fold: int,
                 data_root: Path, img_size: int, batch_size: int, accum_steps: int,
                 num_classes: int, k_slices: int, epochs: int, patience: int,
                 min_epochs: int, pretrained: bool, n_folds: int | None,
                 isolated: bool, divide_stem: bool = False,
                 predictions_dir: Path | None = None) -> dict:
    """Train one (arm, seed, fold) and return its row. Writes no checkpoint."""
    device = torch.device(app_config.DEVICE)
    dataset = build_dataset(mode, data_root, img_size=img_size,
                             k_slices=k_slices, num_classes=num_classes)
    if len(dataset) == 0:
        raise SystemExit(f"No training data found under {data_root}.")

    # NESTED leave-one-patient-out. The outer held-out patient is scored and
    # does nothing else; a separate inner patient drives early stopping and
    # checkpoint selection, and class weights come from the training subset
    # alone. Before this the held-out patient did all three jobs, so the
    # reported Dice was a maximum over epochs taken on the test data itself --
    # see training/splits.py::grouped_nested_kfold for why that biases the
    # arm comparison and not merely the absolute number.
    folds = list(grouped_nested_kfold(dataset, n_folds=n_folds, seed=seed,
                                       root=data_root))
    if not 0 <= fold < len(folds):
        raise SystemExit(f"fold {fold} out of range (0..{len(folds)-1})")
    train_ds, inner_val_ds, test_ds, report = folds[fold]

    # Training subset only: both the inner and the outer patient are excluded
    # from the subset this is measured on.
    weights = compute_class_weights(train_ds, num_classes, seed=seed)

    # Early stopping, declared in the protocol: patience on INNER validation
    # Dice with a minimum epoch count, so a slow starter is not cut off.
    state = {"best": -1.0, "since": 0, "stop_at": None}

    def on_epoch(epoch, avg_loss, val_dice, val_per_class, mem):
        if val_dice is None:
            return
        if val_dice > state["best"] + 1e-6:
            state["best"], state["since"] = val_dice, 0
        else:
            state["since"] += 1
        if epoch >= min_epochs and state["since"] >= patience and state["stop_at"] is None:
            state["stop_at"] = epoch

    started = time.time()
    memory = MemoryTracker(device_type=device.type)
    memory.start()
    try:
        result = train_on_split(
            train_ds, inner_val_ds, epochs=epochs, compute_mode=mode,
            encoder_name=encoder_name, k_slices=k_slices, img_size=img_size,
            batch_size=batch_size, accum_steps=accum_steps,
            learning_rate=protocol.LEARNING_RATE, num_classes=num_classes,
            device=device, pretrained=pretrained, divide_stem=divide_stem,
            seed=seed, memory=memory,
            on_epoch=on_epoch, early_stop=lambda: state["stop_at"] is not None,
            keep_best_state=True,
        )

        # Score the SELECTED checkpoint on the outer held-out patient. This is
        # the only time the test patient is touched, and the weights are fixed
        # before it happens.
        scored = _score_held_out(
            result["best_state"], test_ds, mode=mode, encoder_name=encoder_name,
            k_slices=k_slices, num_classes=num_classes, device=device,
            batch_size=batch_size,
            save_predictions=(predictions_dir /
                               f"{mode}_{encoder_name}_s{seed}_f{fold}.npz")
            if predictions_dir is not None else None)
    finally:
        memory.stop()

    seconds = time.time() - started
    mem = result["memory"]
    row = {
        "arm": f"{mode}:{encoder_name}",
        "compute_mode": mode,
        "encoder_name": encoder_name,
        "seed": seed,
        "fold": report.fold,
        "n_folds": report.n_folds,
        "val_groups": "|".join(report.val_groups),
        "n_items_train": report.n_items_train,
        "n_items_val": report.n_items_val,
        "best_epoch": result["best_epoch"],
        "epochs_run": len(result["history"]),
        "stopped_early": state["stop_at"] is not None,
        # The endpoint: the selected checkpoint's Dice on the outer held-out
        # patient. `inner_val_dice` is the selection signal, recorded beside
        # it so the two can never be confused in the results CSV -- the gap
        # between them is itself informative about how far selection was
        # overfitting the inner patient.
        "test_dice_pooled": scored["pooled"],
        "test_dice_slice_mean": scored["slice_mean"],
        "test_dice_batch_mean": scored["batch_mean"],
        "n_test_slices": scored["n_slices"],
        "n_test_slices_scored": scored["n_slices_scored"],
        "inner_val_dice": result["best_dice"],
        "inner_val_groups": "|".join(report.inner_val_groups),
        "n_items_inner_val": report.n_items_inner_val,
        "selection_degenerate": result.get("selection_degenerate", False),
        "host_peak_mb": mem.get("host_peak_mb"),
        "host_delta_mb": mem.get("host_delta_mb"),
        "host_peak_os_mb": mem.get("host_peak_os_mb"),
        "cuda_peak_mb": mem.get("cuda_peak_mb"),
        "batch_size": batch_size,
        "accum_steps": accum_steps,
        "effective_batch_size": batch_size * accum_steps,
        "img_size": img_size,
        "k_slices": k_slices,
        "num_classes": num_classes,
        "pretrained": pretrained,
        "divide_stem": divide_stem,
        "isolated": isolated,
        "seconds": round(seconds, 1),
        "finished_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    for name, value in (scored["pooled_per_class"] or {}).items():
        row[f"dice_{name}"] = value
    for name, value in (result["best_per_class"] or {}).items():
        row[f"inner_dice_{name}"] = value
    row["_split"] = describe_split(report)
    return row


def load_done(path: Path) -> set[tuple[str, str, str]]:
    """(arm, seed, fold) combinations already in the CSV, for resume."""
    if not path.is_file():
        return set()
    with path.open(newline="", encoding="utf-8") as handle:
        return {(r["arm"], r["seed"], r["fold"]) for r in csv.DictReader(handle)}


def append_row(path: Path, row: dict, columns: list[str]) -> None:
    """Append one row, writing the header if the file is new."""
    new = not path.is_file()
    with path.open("a", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, extrasaction="ignore")
        if new:
            writer.writeheader()
        writer.writerow(row)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__,
                                      formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--data-root", type=Path, default=Path("data/duke_dme"))
    parser.add_argument("--arms", default=protocol.ARMS_SPEC,
                        help="Comma-separated arms, each MODE or MODE:ENCODER. "
                             "Default: the protocol's three arms.")
    parser.add_argument("--folds", type=int, default=None,
                        help="Number of folds; default leave-one-group-out.")
    parser.add_argument("--seeds", type=int, default=len(protocol.SEEDS))
    parser.add_argument("--base-seed", type=int, default=protocol.SEEDS[0])
    # Amendment 1, 13 October 2026: 40 / 8 / 15 raised to 100 / 15 / 20. The
    # convergence diagnostic showed macro Dice still swinging by up to 0.49
    # between epochs 30 and 40, so the old cap was stopping runs mid-descent
    # and the arm comparison would have measured where each arm happened to
    # be when the budget ran out. docs/protocol_amendments.md.
    parser.add_argument("--epochs", type=int, default=protocol.EPOCHS_MAX,
                        help="Hard epoch cap.")
    parser.add_argument("--patience", type=int, default=protocol.PATIENCE,
                        help="Stop after this many epochs without improvement "
                             "in inner-validation Dice.")
    parser.add_argument("--min-epochs", type=int, default=protocol.MIN_EPOCHS,
                        help="Never stop before this epoch.")
    parser.add_argument("--batch-size", type=int, default=None)
    parser.add_argument("--img-size", type=int, default=None)
    parser.add_argument("--num-classes", type=int, default=None)
    parser.add_argument("--no-pretrained", action="store_true")
    parser.add_argument("--out", type=Path, default=Path("results/crossval.csv"))
    # Deliberately a string, not a Path. Path("") is Path("."), whose str()
    # is "." and therefore truthy, so an empty value passed as a Path would
    # have quietly enabled saving INTO THE REPOSITORY ROOT rather than
    # disabling it -- which is what scripts/instrument_repeat.py asks for when
    # it re-runs fits whose predictions are already archived.
    parser.add_argument("--predictions-dir", default="results/predictions",
                        help="Where to save each fit's held-out predictions, so "
                             "any statistic can be recomputed without retraining. "
                             "Pass an empty string to disable saving.")
    # ABLATION ONLY. training/encoders.py tiles the averaged ImageNet stem
    # kernel across the input channels WITHOUT dividing by their count, so the
    # 7-channel 2.5D stem starts at roughly seven times the pre-activation
    # scale of the 1-channel 2D stem. That is a second difference between the
    # two arms besides the one under test. This flag runs the divided variant
    # so the difference can be measured instead of disclosed. It must not be
    # used for a reported arm: every figure in the thesis and the manuscript
    # comes from fits with this off.
    parser.add_argument("--divide-stem", action="store_true",
                        help="ABLATION. Divide the tiled first-conv kernel by "
                             "its input channel count. Requires --out to be a "
                             "file other than the protocol sweep's.")
    parser.add_argument("--in-process", action="store_true",
                        help="DEBUG ONLY. Runs every fit in this process, which makes "
                             "peak-memory figures incomparable across arms.")
    # Worker mode: run exactly one fit and print its JSON row.
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--arm", default=None, help=argparse.SUPPRESS)
    parser.add_argument("--seed", type=int, default=None, help=argparse.SUPPRESS)
    parser.add_argument("--fold", type=int, default=None, help=argparse.SUPPRESS)
    args = parser.parse_args()

    # From training/protocol.py, NOT from app/config.py. The application
    # config adapts to the host -- on this machine it yields 128 px and a
    # 4-class head -- and an experiment whose parameters depend on the machine
    # is not frozen. See the module docstring in training/protocol.py.
    img_size = args.img_size or protocol.IMG_SIZE
    batch_size = args.batch_size or protocol.BATCH_SIZE
    num_classes = args.num_classes or protocol.NUM_CLASSES
    accum_steps = protocol.ACCUM_STEPS
    pretrained = not args.no_pretrained

    off_protocol = protocol.check_run_parameters(
        img_size=img_size, batch_size=batch_size, num_classes=num_classes,
        accum_steps=accum_steps, epochs_max=args.epochs,
        patience=args.patience, min_epochs=args.min_epochs,
        pretrained=pretrained)

    predictions_dir = (Path(args.predictions_dir)
                        if args.predictions_dir.strip() else None)

    common = dict(data_root=args.data_root, img_size=img_size, batch_size=batch_size,
                   accum_steps=accum_steps, num_classes=num_classes,
                   k_slices=protocol.K_SLICES, epochs=args.epochs,
                   patience=args.patience, min_epochs=args.min_epochs,
                   pretrained=pretrained, n_folds=args.folds,
                   divide_stem=args.divide_stem,
                   predictions_dir=predictions_dir)

    # ---- worker: one fit, JSON to stdout -------------------------------
    if args.worker:
        mode, encoder_override = parse_arm(args.arm)
        row = run_one_fit(mode=mode,
                           encoder_name=encoder_override or app_config.ENCODER_NAME,
                           seed=args.seed, fold=args.fold, isolated=True, **common)
        print(RESULT_SENTINEL + json.dumps(row))
        return

    # ---- parent: enumerate the grid and spawn one process per fit ------
    # A reported arm and an ablation arm carry the same (arm, seed, fold) key,
    # so if the ablation were appended to the protocol sweep's CSV the resume
    # logic would read the two as one another and every downstream mean would
    # silently mix them. The flag and that file are made mutually exclusive
    # here rather than left to the caller to remember. It sits after the
    # worker branch on purpose: the worker writes no CSV and is spawned
    # without --out, so guarding earlier would have failed every spawned fit.
    if args.divide_stem and args.out == Path("results/crossval.csv"):
        raise SystemExit(
            "--divide-stem refuses to write to results/crossval.csv: that file "
            "holds the reported protocol sweep, whose fits all ran with the "
            "undivided stem. Pass --out results/ablation_stem.csv.")

    arms = [parse_arm(spec) for spec in args.arms.split(",") if spec.strip()]
    args.out.parent.mkdir(parents=True, exist_ok=True)
    done = load_done(args.out)

    # Fold count comes from the data, so ask the dataset once.
    probe = build_dataset(arms[0][0], args.data_root, img_size=img_size,
                           k_slices=protocol.K_SLICES, num_classes=num_classes)
    n_folds = len(list(grouped_nested_kfold(probe, n_folds=args.folds,
                                      seed=args.base_seed, root=args.data_root)))
    del probe

    grid = [(f"{m}:{e or app_config.ENCODER_NAME}", m, e, args.base_seed + s, f)
            for (m, e) in arms
            for s in range(args.seeds)
            for f in range(n_folds)]

    print(f"Sweep: {len(arms)} arm(s) x {args.seeds} seed(s) x {n_folds} fold(s) "
          f"= {len(grid)} fits")
    print(f"  {protocol.summary()}")
    if off_protocol:
        # Deliberate off-protocol runs are legitimate for debugging. What is
        # not legitimate is letting one be mistaken later for a result, so it
        # is announced here and stamped into the sidecar.
        print("  *** OFF PROTOCOL -- these fits are NOT reportable: "
              + "; ".join(off_protocol))
    print(f"  epochs<= {args.epochs}, patience {args.patience}, min {args.min_epochs}")
    print(f"  img {img_size}, batch {batch_size}x{accum_steps}, classes {num_classes}, "
          f"device {app_config.DEVICE}")
    print(f"  isolation: {'ONE PROCESS (DEBUG -- memory not comparable)' if args.in_process else 'one process per fit'}")
    if done:
        print(f"  resuming: {len(done)} fit(s) already in {args.out}")
    print()

    columns = list(CSV_COLUMNS)
    completed = failed = 0
    sweep_start = time.time()

    for arm_label, mode, encoder_override, seed, fold in grid:
        key = (arm_label, str(seed), str(fold))
        if key in done:
            print(f"[{arm_label}] seed={seed} fold={fold+1}/{n_folds} -- skipped (done)")
            continue

        print(f"[{arm_label}] seed={seed} fold={fold+1}/{n_folds} ...", flush=True)

        if args.in_process:
            row = run_one_fit(mode=mode,
                               encoder_name=encoder_override or app_config.ENCODER_NAME,
                               seed=seed, fold=fold, isolated=False, **common)
        else:
            cmd = [sys.executable, str(Path(__file__).resolve()), "--worker",
                   "--arm", arm_label, "--seed", str(seed), "--fold", str(fold),
                   "--data-root", str(args.data_root), "--img-size", str(img_size),
                   "--batch-size", str(batch_size), "--num-classes", str(num_classes),
                   "--epochs", str(args.epochs), "--patience", str(args.patience),
                   "--min-epochs", str(args.min_epochs),
                   "--predictions-dir", str(args.predictions_dir or "")]
            if args.folds is not None:
                cmd += ["--folds", str(args.folds)]
            if args.no_pretrained:
                cmd.append("--no-pretrained")
            if args.divide_stem:
                cmd.append("--divide-stem")
            proc = subprocess.run(cmd, capture_output=True, text=True)
            line = next((l for l in proc.stdout.splitlines()
                          if l.startswith(RESULT_SENTINEL)), None)
            if proc.returncode != 0 or line is None:
                failed += 1
                print(f"    FAILED (exit {proc.returncode}). Last stderr:")
                for l in (proc.stderr or "").strip().splitlines()[-6:]:
                    print(f"      {l}")
                continue
            row = json.loads(line[len(RESULT_SENTINEL):])

        for key_name in row:
            if key_name.startswith("dice_") and key_name not in columns:
                columns.append(key_name)
        append_row(args.out, row, columns)
        completed += 1

        print(f"    {row.pop('_split', '')}")
        # test_dice is the endpoint, inner_val_dice the selection signal.
        # Both are printed because the gap between them is the live check that
        # selection is not drifting away from the held-out patient; this line
        # read row['val_dice'], a key no row has carried since the split
        # became nested, so the sweep died with a KeyError on its first
        # completed fit.
        print(f"    pooled={row['test_dice_pooled']} "
              f"(inner_val={row['inner_val_dice']}) "
              f"peak={row['host_peak_mb']} MB epochs={row['epochs_run']}"
              f"{' (early stop)' if row['stopped_early'] else ''} "
              f"({row['seconds']:.0f}s)", flush=True)

    elapsed = time.time() - sweep_start
    sidecar = args.out.with_suffix(".json")
    sidecar.write_text(json.dumps({
        "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "data_root": str(args.data_root),
        "arms": [f"{m}:{e}" if e else m for m, e in arms],
        "folds": n_folds, "seeds": args.seeds, "base_seed": args.base_seed,
        "protocol": protocol.as_dict(),
        "off_protocol": off_protocol,
        "epochs_cap": args.epochs, "patience": args.patience,
        "min_epochs": args.min_epochs, "img_size": img_size,
        "batch_size": batch_size, "accum_steps": accum_steps,
        "num_classes": num_classes, "device": app_config.DEVICE,
        "pretrained": pretrained,
        "divide_stem": args.divide_stem,
        "isolated_per_fit": not args.in_process,
        "fits_completed_this_run": completed, "fits_failed": failed,
        "wall_clock_seconds": round(elapsed, 1),
    }, indent=2), encoding="utf-8")

    print()
    print(f"Completed {completed} fit(s), {failed} failed, in {elapsed/3600:.2f} h")
    print(f"Rows appended to {args.out}")
    print(f"Run parameters in {sidecar}")
    if args.in_process:
        print()
        print("WARNING: --in-process was used. Peak-memory figures in this CSV are")
        print("not comparable across arms and must not be quoted for H2.")
    print()
    print("Pair rows across arms by (seed, fold) and aggregate to per-patient")
    print("Dice before testing; folds share training subjects, so fold-level")
    print("observations are not independent.")


if __name__ == "__main__":
    main()
