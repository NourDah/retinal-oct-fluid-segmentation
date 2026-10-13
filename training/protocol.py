"""The frozen Phase 1 experimental constants, in one place.

WHY THIS FILE EXISTS
--------------------
`app/config.py` holds the APPLICATION's defaults, and they are deliberately
hardware-adaptive: it inspects the host and picks an image size and batch size
the machine can carry, so the platform runs on a laptop or a GPU box without
being reconfigured. That is right for a product and wrong for an experiment.
A frozen protocol must produce the same numbers on any host, and a value that
changes with the machine is not frozen.

Until 13 October 2026 the experiment scripts read their defaults from the
application config, and they had drifted from the protocol in four places at
once. On this host `scripts/crossval_cli.py` would have run the 90 arm fits at
128 x 256 px against a protocol that freezes 256, with a 4-class head against
a protocol that freezes 2 (which trains output channels on empty masks and
makes macro Dice no longer IRF Dice), and at a learning rate of 1e-4 against a
protocol that freezes 1e-3 -- while `scripts/leakage_experiment.py` ran the
same study at 1e-3 with an unweighted loss and half the effective batch. None
of it would have raised an error. Every run would have recorded its own
parameters faithfully and been internally consistent; only a reader comparing
the CSV against the protocol document would have noticed, and by then the
compute would have been spent.

So the protocol's values live here, named after the protocol and not after any
host, and the experiment scripts take their defaults from this module. A
change here is a protocol amendment and must be recorded in
`docs/protocol_amendments.md`.

Nothing in this module may be made to depend on the hardware, and it imports
nothing from the application so that it cannot acquire such a dependency by
accident.
"""
from __future__ import annotations

# --- Revision -----------------------------------------------------------
# Bumped with every amendment, and recorded in each results sidecar so a
# stored result states which revision produced it.
REVISION = 37
REVISION_DATE = "2026-10-13"

# --- Data and model -----------------------------------------------------
IMG_SIZE = 256
# Background + IRF. Duke contains no SRF or PED, so a wider head would train
# channels on empty masks and the reported macro Dice would stop being IRF
# Dice -- in a constructed test, a model segmenting IRF perfectly but painting
# nine stray PED pixels scored 0.50 instead of 1.0.
NUM_CLASSES = 2
K_SLICES = 3          # 2.5D window is 2K+1 = 7 B-scans
PRETRAINED = True     # torchvision ImageNet weights, identical source per arm

# --- Optimisation -------------------------------------------------------
LEARNING_RATE = 1e-3  # Adam, no scheduler
BATCH_SIZE = 4
ACCUM_STEPS = 2       # effective batch 8, identical across arms

# --- Epoch budget (Amendment 1, 13 October 2026) ------------------------
# Was 40 / 15 / 8. Raised because the convergence diagnostic showed macro Dice
# still moving by up to 0.49 between epochs 30 and 40, so the old cap stopped
# runs mid-descent and an arm comparison under it would have partly measured
# where each arm happened to be when the budget ran out.
EPOCHS_MAX = 100
MIN_EPOCHS = 20
PATIENCE = 15
# Strict-improvement tolerance, shared by the stopping rule and the selection
# rule so the two cannot disagree about what counts as an improvement.
SELECTION_TOLERANCE = 1e-6

# --- Design -------------------------------------------------------------
SEEDS = (42, 43, 44)
# Arm label -> (compute mode, encoder). Arm A is the baseline, B tests H1
# (inter-slice context), C tests H2 (the alternative memory spend).
ARMS = (("A", "2D", "resnet18"),
        ("B", "2.5D", "resnet18"),
        ("C", "2D", "resnet50"))
ARMS_SPEC = ",".join(f"{mode}:{encoder}" for _, mode, encoder in ARMS)
N_OUTER_FOLDS = None  # None = leave-one-patient-out, i.e. one fold per patient


def summary() -> str:
    """One line for a log header, so a run states the protocol it ran under."""
    return (f"protocol rev {REVISION} ({REVISION_DATE}): "
            f"{IMG_SIZE}px, {NUM_CLASSES}-class, lr {LEARNING_RATE}, "
            f"batch {BATCH_SIZE}x{ACCUM_STEPS}, <={EPOCHS_MAX} epochs "
            f"(patience {PATIENCE}, min {MIN_EPOCHS}), seeds {list(SEEDS)}")


def as_dict() -> dict:
    """The frozen values, for recording in a results sidecar."""
    return {
        "protocol_revision": REVISION,
        "protocol_revision_date": REVISION_DATE,
        "img_size": IMG_SIZE,
        "num_classes": NUM_CLASSES,
        "k_slices": K_SLICES,
        "pretrained": PRETRAINED,
        "learning_rate": LEARNING_RATE,
        "batch_size": BATCH_SIZE,
        "accum_steps": ACCUM_STEPS,
        "effective_batch_size": BATCH_SIZE * ACCUM_STEPS,
        "epochs_max": EPOCHS_MAX,
        "min_epochs": MIN_EPOCHS,
        "patience": PATIENCE,
        "selection_tolerance": SELECTION_TOLERANCE,
        "seeds": list(SEEDS),
        "arms": [f"{mode}:{encoder}" for _, mode, encoder in ARMS],
    }


def check_run_parameters(**actual) -> list[str]:
    """Report any run parameter that departs from the frozen value.

    Returns a list of human-readable differences, empty when the run matches.
    Callers decide what to do about it -- the sweep prints them loudly and
    stamps the sidecar, rather than refusing, because a deliberate off-protocol
    run is legitimate for debugging and must simply never be mistaken for a
    result.
    """
    frozen = as_dict()
    differences = []
    for key, value in actual.items():
        if key in frozen and value is not None and value != frozen[key]:
            differences.append(f"{key}={value!r} (protocol: {frozen[key]!r})")
    return differences
