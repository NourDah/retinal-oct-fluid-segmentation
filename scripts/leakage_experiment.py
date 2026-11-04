"""Measure how optimistic a slice-level validation score is.

THE CORRECT COMPARISON
----------------------
An earlier version of this script trained two models -- one per split -- and
compared their validation scores. That is confounded: the two arms validate
on different slices, so any difference mixes the leakage effect with the
difficulty of whichever slices each arm happened to hold out.

This version trains ONE model and scores it on two evaluation sets:

  (a) leaky set  -- held-out slices from volumes the model DID train on
  (b) clean set  -- a volume the model never saw at all

The model, the weights and the epoch budget are identical for both. Only the
evaluation data differs, so the gap isolates what leakage buys: how much
better the model looks when graded on neighbours of its training slices than
on a genuinely unseen patient.

Gap > 0 means the slice-level number is optimistic. That gap is the amount by
which a leaky validation score would overstate real performance.

THE GAP IS A LOWER BOUND, NOT A POINT ESTIMATE
----------------------------------------------
A researcher who splits by slice would also early-stop and pick a checkpoint
on their slice-level validation set, because it is the only validation set
they have. This script does not: selection runs on a separate patient (below),
so the leaky score here is not additionally inflated by having been selected
on. Real practice is therefore at least this optimistic and probably more so,
and the number should be read as a floor.

WHY THERE IS AN INNER-VALIDATION PATIENT
----------------------------------------
Amendment 1, 13 October 2026. Until then this script trained for a fixed
budget and scored the final epoch, with no model selection at all -- the
argument being that the two scores must differ in nothing but their data.
They still do: both come from the same weights at the same epoch. What
changed is which epoch that is.

Three partitions, mirroring the arms' nested leave-one-patient-out:

  1 patient  clean set     -- scored exactly once, at the end
  1 patient  inner val     -- early stopping and checkpoint selection only
  8 patients training pool -- 20% of their slices become the leaky set

Neither scored set can supply the stopping signal. The leaky set is an
endpoint of this experiment; the clean set is the held-out patient and must
stay untouched until final scoring. A third patient is the only admissible
source, and it is the same arrangement the 90 arm fits use, so the optimism
measured here is the optimism of the training procedure actually in the
thesis rather than of a simplified stand-in.

For the same reason nothing is evaluated on the leaky or the clean set DURING
training. The convergence curve is the inner-validation Dice; the two
endpoints are read once, from the selected checkpoint.

NOTE ON SYNTHETIC DATA
----------------------
Run on the synthetic demo set, this is expected to show little or no gap:
every synthetic volume comes from the same generator, so a held-out volume
is not meaningfully different from a training one and there is no
inter-patient variation for the leak to exploit. Leakage inflates results
because real patients differ. Treat a near-zero gap here as a property of
the synthetic data, not as evidence that leakage is harmless -- rerun on
real data to get a meaningful number.

Usage:
    python scripts/leakage_experiment.py --all-volumes --out results/leakage_2D.json
    python scripts/leakage_experiment.py --all-volumes --mode 2.5D --out results/leakage_25D.json

Defaults match the frozen Phase 1 training configuration as amended: Duke,
2-class head, lr from app.config (1e-3), 256 px, ImageNet init, batch 4 with
2 accumulation steps, frequency-balanced weighted loss, 100-epoch cap with
patience 15 and a 20-epoch minimum. A bare invocation therefore measures the
optimism of the setup actually in use rather than of some other one.
"""
from __future__ import annotations

import argparse
import json
import random
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import torch  # noqa: E402
from torch.utils.data import Subset  # noqa: E402

from app import config as app_config  # noqa: E402
from training import protocol  # noqa: E402
from training.datasets import build_dataset  # noqa: E402
from training.losses import compute_class_weights  # noqa: E402
from training.splits import item_volume_ids  # noqa: E402
from training.train_loop import score_state, train_on_split  # noqa: E402


def choose_inner_volume(remaining: list[str], held_out: str, seed: int) -> str:
    """Pick the inner-validation volume for this held-out volume.

    Deterministic in (seed, held_out), so the whole three-way partition
    re-derives from the recorded seed and no patient is always the one
    withheld from training. Keyed on the held-out volume's name rather than
    on a fold index -- unlike grouped_nested_kfold, this script enumerates
    volumes by name, and keying on position would silently repartition
    everything if the volume set ever changed.
    """
    order = sorted(remaining)
    random.Random(f"{seed}:inner:{held_out}").shuffle(order)
    return order[0]


def run_one(dataset, volumes, unique, held_out: str, args, device) -> dict:
    """Train one model and score it on the leaky and the clean set.

    `held_out` is quarantined entirely: never trained on, never used for model
    selection, and never evaluated until the weights are final. Both endpoints
    are then scored from the SAME selected checkpoint, so nothing differs
    between the two numbers except the data they are computed on -- which is
    the whole point of the experiment.
    """
    inner = choose_inner_volume([v for v in unique if v != held_out],
                                held_out, args.seed)

    clean_idx = [i for i, v in enumerate(volumes) if v == held_out]
    inner_idx = [i for i, v in enumerate(volumes) if v == inner]
    pool_idx = [i for i, v in enumerate(volumes)
                if v != held_out and v != inner]

    # From the eight training volumes, hold out a random sample of SLICES.
    # These come from volumes the model trains on -- this is the leaky set.
    rng = torch.Generator().manual_seed(args.seed)
    perm = torch.randperm(len(pool_idx), generator=rng).tolist()
    n_leaky = max(1, int(len(pool_idx) * args.leaky_frac))
    leaky_idx = [pool_idx[i] for i in perm[:n_leaky]]
    train_idx = [pool_idx[i] for i in perm[n_leaky:]]

    train_ds = Subset(dataset, sorted(train_idx))
    inner_ds = Subset(dataset, sorted(inner_idx))
    leaky_ds = Subset(dataset, sorted(leaky_idx))
    clean_ds = Subset(dataset, sorted(clean_idx))

    # Measured on the training subset alone, which excludes the inner patient,
    # the held-out patient and the leaky slices. Unweighted cross-entropy is
    # minimised by predicting background everywhere on data that is >99%
    # background; this script ran unweighted until Amendment 1, and one of the
    # ten diagnostic runs duly collapsed to a macro Dice of exactly 0.0000 on
    # both evaluation sets at once, which is the signature of that collapse.
    weights = compute_class_weights(train_ds, args.num_classes, seed=args.seed)

    # Early stopping and checkpoint selection on the INNER patient's Dice, the
    # frozen rule: patience 15 epochs of no strict improvement at a 1e-6
    # tolerance, never before epoch 20, hard cap 100. Training loss is not
    # consulted. The rule lives in the caller and the loop obeys it, so the
    # protocol can declare it in one place.
    state = {"best": -1.0, "since": 0, "stop_at": None}

    def on_epoch(epoch, avg_loss, val_dice, val_per_class, mem):
        if val_dice is None:
            return
        improved = val_dice > state["best"] + 1e-6
        if improved:
            state["best"], state["since"] = val_dice, 0
        else:
            state["since"] += 1
        if (epoch >= args.min_epochs and state["since"] >= args.patience
                and state["stop_at"] is None):
            state["stop_at"] = epoch
        # The convergence curve, which is the reason this budget was raised in
        # the first place -- printed as it happens so a long run can be seen
        # to be converging rather than merely running. The inner-validation
        # Dice is the selection signal and admissible to watch; neither
        # endpoint is computed here, so nothing on this line can inform a
        # choice about the leaky or the clean set.
        if epoch % 10 == 0 or improved:
            mark = "  *" if improved else f"  ({state['since']} since best)"
            print(f"      epoch {epoch:>3}  loss {avg_loss:.4f}  "
                  f"inner-val {val_dice:.4f}{mark}", flush=True)

    torch.manual_seed(args.seed)
    started = time.time()
    result = train_on_split(
        train_ds, inner_ds, epochs=args.epochs, compute_mode=args.mode,
        encoder_name=args.encoder, k_slices=protocol.K_SLICES,
        img_size=args.img_size, batch_size=args.batch_size,
        accum_steps=args.accum_steps, learning_rate=args.lr,
        num_classes=args.num_classes, device=device,
        pretrained=args.pretrained, class_weights=weights,
        on_epoch=on_epoch, early_stop=lambda: state["stop_at"] is not None,
        keep_best_state=True,
    )

    # Both endpoints, once, from the selected weights.
    # Pooled aggregation on BOTH sides, which the experiment's own logic
    # requires: the two scores must differ in nothing but the data they are
    # computed on, so they cannot differ in their statistic either. The clean
    # set is one patient, so pooled is exactly the protocol's per-patient
    # endpoint; the leaky set is slices drawn from eight patients, where
    # pooling over its own slices is the matching construction rather than a
    # per-patient quantity. Stated here because it is a choice, not a
    # deduction. Until 15 October 2026 both sides used the mean of per-batch
    # macro Dice, which is neither declared statistic.
    # One path per scored set, or None. Named by seed, held-out patient and
    # which set, because a hierarchical bootstrap has to resample the clean
    # sets by patient and must never mix a leaky slice into one.
    def pred_path(which: str):
        if args.save_predictions is None:
            return None
        return (Path(args.save_predictions)
                / f"h4_s{args.seed}_{held_out}_{which}.npz")

    leaky_scored = score_state(
        result["best_state"], leaky_ds, compute_mode=args.mode,
        encoder_name=args.encoder, k_slices=protocol.K_SLICES,
        num_classes=args.num_classes, device=device, batch_size=args.batch_size,
        save_predictions=pred_path("leaky"))
    clean_scored = score_state(
        result["best_state"], clean_ds, compute_mode=args.mode,
        encoder_name=args.encoder, k_slices=protocol.K_SLICES,
        num_classes=args.num_classes, device=device, batch_size=args.batch_size,
        save_predictions=pred_path("clean"))
    leaky, clean = leaky_scored["pooled"], clean_scored["pooled"]
    leaky_per_class = leaky_scored["pooled_per_class"]
    clean_per_class = clean_scored["pooled_per_class"]

    # macro_dice returns None when neither the prediction nor the target holds
    # any foreground -- a correctly empty set, which says nothing about
    # segmentation quality. It cannot arise for a whole Duke patient (every
    # one of the ten carries fluid) but is handled rather than left to chance.
    gap = None if (leaky is None or clean is None) else leaky - clean
    return {
        "held_out_volume": held_out,
        "inner_val_volume": inner,
        "n_train_slices": len(train_ds),
        "n_inner_val_slices": len(inner_ds),
        "n_leaky_slices": len(leaky_ds),
        "n_clean_slices": len(clean_ds),
        "leaky_dice": None if leaky is None else round(leaky, 4),
        "clean_dice": None if clean is None else round(clean, 4),
        "leaky_dice_per_class": leaky_per_class,
        "clean_dice_per_class": clean_per_class,
        # The two secondary statistics, recorded so the superseded result
        # (which reported the batch mean) stays comparable with this one.
        "leaky_dice_slice_mean": leaky_scored["slice_mean"],
        "clean_dice_slice_mean": clean_scored["slice_mean"],
        "leaky_dice_batch_mean": leaky_scored["batch_mean"],
        "clean_dice_batch_mean": clean_scored["batch_mean"],
        "optimism_absolute": None if gap is None else round(gap, 4),
        "optimism_relative_pct": round(gap / clean * 100, 2)
        if gap is not None and clean else None,
        # The selection signal, recorded beside the endpoints so the three can
        # never be confused for one another.
        "inner_val_dice": None if result["best_dice"] is None
        else round(result["best_dice"], 4),
        "best_epoch": result["best_epoch"],
        "epochs_run": len(result["history"]),
        "stopped_early": state["stop_at"] is not None,
        "selection_degenerate": result.get("selection_degenerate", False),
        "seconds": round(time.time() - started, 1),
        "inner_val_history": [
            {"epoch": h["epoch"], "train_loss": h["train_loss"],
             "inner_val_dice": h["val_dice"]} for h in result["history"]
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    # Amendment 1, 13 October 2026: the budget was 40 epochs with no model
    # selection. The diagnostic run showed Dice still swinging by up to 0.49
    # between epochs 30 and 40, so 40 was stopping runs mid-descent and the
    # measured gap was partly a reading of where each run happened to be when
    # the budget ran out. docs/protocol_amendments.md.
    parser.add_argument("--epochs", type=int, default=protocol.EPOCHS_MAX,
                        help="Hard epoch cap.")
    parser.add_argument("--patience", type=int, default=protocol.PATIENCE,
                        help="Stop after this many epochs without improvement "
                             "in inner-validation Dice.")
    parser.add_argument("--min-epochs", type=int, default=protocol.MIN_EPOCHS,
                        help="Never stop before this epoch.")
    parser.add_argument("--mode", default="2D", choices=["2D", "2.5D"])
    parser.add_argument("--encoder", default="resnet18")
    # Defaults below match the frozen Phase 1 training configuration, so a bare
    # invocation measures the optimism of the setup actually in use. They used
    # to default to the synthetic demo set with a 4-class head, a 1e-4 learning
    # rate and randomly initialised weights -- none of which the experiments
    # use, which would have made the measured gap a property of a
    # configuration that appears nowhere in the thesis.
    parser.add_argument("--num-classes", type=int, default=protocol.NUM_CLASSES,
                        help="Duke is background + IRF")
    parser.add_argument("--batch-size", type=int, default=protocol.BATCH_SIZE)
    parser.add_argument("--accum-steps", type=int, default=protocol.ACCUM_STEPS,
                        help="Effective batch is batch-size x accum-steps.")
    # Read from training/protocol.py, so this script and the cross-validation
    # sweep cannot disagree about the learning rate again -- they did until
    # Amendment 1, this one at 1e-3 and the sweep at 1e-4.
    parser.add_argument("--lr", type=float, default=protocol.LEARNING_RATE)
    parser.add_argument("--img-size", type=int, default=protocol.IMG_SIZE)
    parser.add_argument("--pretrained", action=argparse.BooleanOptionalAction,
                        default=True, help="ImageNet init, as the frozen arms use")
    parser.add_argument("--leaky-frac", type=float, default=0.2,
                        help="Fraction of training-volume slices held out as the leaky set")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--data-root", type=Path, default=Path("data/duke_dme"))
    parser.add_argument("--all-volumes", action="store_true",
                        help="Repeat with every volume held out in turn (recommended)")
    parser.add_argument("--out", type=Path, default=None)
    # Added 4 November 2026 on the supervisor's instruction, to make the
    # patient-then-slice bootstrap of this experiment computable. It changes
    # no number: score_state writes these files AFTER every statistic it
    # returns has been computed, so the endpoints are bit-for-bit what they
    # would be without it. That is checked rather than asserted -- the
    # reproduction gate in docs/h4_rerun.md re-runs one fold at seed 42 and
    # compares against the recorded result before the full run is launched.
    parser.add_argument("--save-predictions", type=Path, default=None,
                        metavar="DIR",
                        help="Write per-slice predictions, targets, volume "
                             "ids and slice indices for both scored sets of "
                             "every fold into DIR.")
    parser.add_argument("--only", metavar="VOLUME", default=None,
                        help="Hold out exactly this volume. For the "
                             "reproduction gate; --all-volumes is the "
                             "reportable run.")
    args = parser.parse_args()

    off_protocol = protocol.check_run_parameters(
        img_size=args.img_size, num_classes=args.num_classes,
        batch_size=args.batch_size, accum_steps=args.accum_steps,
        learning_rate=args.lr, epochs_max=args.epochs,
        patience=args.patience, min_epochs=args.min_epochs,
        pretrained=args.pretrained)

    device = torch.device(app_config.DEVICE)
    dataset = build_dataset(args.mode, args.data_root, img_size=args.img_size,
                            k_slices=protocol.K_SLICES, num_classes=args.num_classes)
    volumes = item_volume_ids(dataset)
    unique = sorted(set(volumes))
    if len(unique) < 3:
        raise SystemExit(
            f"Need at least 3 volumes -- one held out, one inner validation, "
            f"and something left to train on; found {len(unique)}.")

    # Every volume held out in turn, not one drawn at random.
    #
    # A single draw gives a point estimate with no uncertainty attached, and on
    # this cohort that is not good enough: lesion burden varies twenty-fold
    # across the ten Duke patients, from 0.104% of annotated pixels to 2.123%.
    # Which patient happens to be quarantined therefore moves the measured gap
    # a great deal, and a single number would be reporting that draw as though
    # it were the effect. Holding each out in turn gives ten paired
    # observations -- the same unit of analysis the main experiment uses -- so
    # the gap can be reported with a spread rather than asserted.
    if args.only:
        if args.only not in unique:
            raise SystemExit(f"--only {args.only}: not one of {unique}")
        targets = [args.only]
    elif args.all_volumes:
        targets = unique
    else:
        targets = [
            unique[torch.randint(len(unique), (1,),
                                 generator=torch.Generator()
                                 .manual_seed(args.seed)).item()]
        ]

    print(f"Dataset   : {len(dataset)} items from {len(unique)} volumes, mode={args.mode}")
    print(f"Config    : <={args.epochs} epochs (patience {args.patience}, "
          f"min {args.min_epochs}), lr={args.lr}, img={args.img_size}, "
          f"batch {args.batch_size}x{args.accum_steps}, "
          f"classes={args.num_classes}, pretrained={args.pretrained}")
    print("Selection : inner-validation macro Dice only; endpoints read once, "
          "from the selected checkpoint")
    print(f"Protocol  : {protocol.summary()}")
    if off_protocol:
        print("*** OFF PROTOCOL -- this run is NOT reportable: "
              + "; ".join(off_protocol))
    print(f"Holding out: {len(targets)} volume(s)\n")

    runs = []
    for n, held_out in enumerate(targets, 1):
        print(f"[{n}/{len(targets)}] held out: {held_out}")
        runs.append(run_one(dataset, volumes, unique, held_out, args, device))
        r = runs[-1]
        print(f"    inner-val {r['inner_val_dice']} at epoch {r['best_epoch']}"
              f"/{r['epochs_run']}{' (early stop)' if r['stopped_early'] else ''}"
              f"  [inner patient: {r['inner_val_volume']}]")
        print(f"    -> leaky {r['leaky_dice']}  clean {r['clean_dice']}  "
              f"optimism {r['optimism_absolute']:+.4f}  ({r['seconds']:.0f}s)\n",
              flush=True)
        if args.out:                      # checkpoint after every run
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(json.dumps({"config": vars(args) | {
                "data_root": str(args.data_root), "out": str(args.out)},
                "runs": runs}, indent=2, default=str))

    scored = [r for r in runs if r["optimism_absolute"] is not None]
    if not scored:
        raise SystemExit("No run produced a defined score on both sets.")
    gaps = [r["optimism_absolute"] for r in scored]
    leaky = [r["leaky_dice"] for r in scored]
    clean = [r["clean_dice"] for r in scored]

    print("=" * 78)
    print(f"  SLICE-LEAKAGE OPTIMISM  --  mode={args.mode}, {len(scored)} held-out volume(s)")
    print("=" * 78)
    print(f"  {'held out':<14} {'inner':>8} {'leaky':>8} {'clean':>8} "
          f"{'optimism':>10} {'epochs':>8}")
    for r in scored:
        print(f"  {r['held_out_volume']:<14} {r['inner_val_dice']:>8.4f} "
              f"{r['leaky_dice']:>8.4f} {r['clean_dice']:>8.4f} "
              f"{r['optimism_absolute']:>+10.4f} {r['epochs_run']:>8}")
    print("-" * 78)
    if len(scored) > 1:
        print(f"  {'mean':<14} {'':>8} {statistics.mean(leaky):>8.4f} "
              f"{statistics.mean(clean):>8.4f} {statistics.mean(gaps):>+10.4f}")
        print(f"  {'median':<14} {'':>8} {statistics.median(leaky):>8.4f} "
              f"{statistics.median(clean):>8.4f} {statistics.median(gaps):>+10.4f}")
        print(f"  {'min / max':<14} {'':>8} {'':>8} {'':>8} "
              f"{min(gaps):>+.4f} / {max(gaps):>+.4f}")
        if len(scored) > 2:
            print(f"  {'sd':<14} {'':>8} {'':>8} {'':>8} "
                  f"{statistics.stdev(gaps):>10.4f}")
    print("=" * 78)

    mean_gap = statistics.mean(gaps)
    positive = sum(1 for g in gaps if g > 0)
    print(f"\n  The leaky score was optimistic in {positive} of {len(gaps)} cases.")
    print(f"  Mean optimism: {mean_gap:+.4f} Dice.")
    print("\n  This is the amount by which a slice-level validation score would")
    print("  overstate performance on a genuinely new patient. It is the reason")
    print("  the main experiment splits by patient and not by slice.")
    print("\n  Read it as a floor. A researcher who split by slice would also")
    print("  select their checkpoint on that slice-level set; this measurement")
    print("  selects on a separate patient, so it omits that second inflation.")
    if args.data_root.name not in ("duke_dme", "retouch"):
        print("\n  NOTE: not run on real patient data. On synthetic volumes every")
        print("  volume comes from one generator, so a held-out volume is not")
        print("  meaningfully different from a training one and the gap collapses.")
        print("  A small gap here is a property of the data, not evidence that")
        print("  leakage is harmless.")

    degenerate = [r["held_out_volume"] for r in runs if r["selection_degenerate"]]
    if degenerate:
        print(f"\n  WARNING: selection was degenerate for {len(degenerate)} run(s): "
              f"{', '.join(degenerate)}.")
        print("  No epoch produced a defined inner-validation Dice, so the final")
        print("  epoch was kept. Those runs are not reportable as selected fits.")

    if args.out:
        summary = {
            "n_runs": len(runs),
            "n_scored": len(scored),
            "mean_optimism": round(mean_gap, 4),
            "median_optimism": round(statistics.median(gaps), 4),
            "min_optimism": round(min(gaps), 4),
            "max_optimism": round(max(gaps), 4),
            "sd_optimism": round(statistics.stdev(gaps), 4) if len(gaps) > 2 else None,
            "mean_leaky_dice": round(statistics.mean(leaky), 4),
            "mean_clean_dice": round(statistics.mean(clean), 4),
            "n_positive_gaps": positive,
            "n_selection_degenerate": len(degenerate),
            "n_stopped_early": sum(1 for r in runs if r["stopped_early"]),
            "mean_epochs_run": round(statistics.mean(
                [r["epochs_run"] for r in runs]), 1),
            "protocol": protocol.as_dict(),
            "off_protocol": off_protocol,
            "selection": "inner-validation macro Dice only; leaky and clean "
                         "sets read once each, from the selected checkpoint",
        }
        args.out.write_text(json.dumps({
            "config": vars(args) | {"data_root": str(args.data_root),
                                    "out": str(args.out)},
            "summary": summary,
            "runs": runs,
        }, indent=2, default=str))
        print(f"\nWrote {args.out}")


if __name__ == "__main__":
    main()
