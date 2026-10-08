"""Peak-memory measurement -- the resource axis of the accuracy-memory frontier.

A frontier needs two numbers per run: how accurate the model got, and what it
cost to get there. `val_dice` covers the first. This module covers the second.

WHAT IS MEASURED, AND WHY IT IS NOT "VRAM"
------------------------------------------
On a CPU-only host the meaningful cost is **peak resident set size** -- the
high-water mark of host RAM held by the process. That is the number that
decides whether a configuration runs at all on a given machine, and it is what
this module reports as ``host_peak_mb``. It is *not* VRAM, and results derived
from it must not be reported under a VRAM heading. When CUDA is present,
``cuda_peak_mb`` is recorded alongside it from torch's own allocator stats.

TWO MECHANISMS, DELIBERATELY BOTH
---------------------------------
1. A polling sampler (default 50 ms) tracks the peak *for this run only*. The
   FastAPI server executes several training jobs in one long-lived process, so
   a per-run figure is the only one that can be attributed to a configuration.
   Its weakness is that a spike shorter than the poll interval can be missed.

2. The OS's own peak counter (``peak_wset`` on Windows, ``ru_maxrss`` on
   POSIX) is exact and free, but monotonic since *process start* -- so in the
   server it carries over from earlier jobs.

Neither is right alone, so both are recorded. In a single-job CLI run they
should agree closely; a large gap means either a sub-interval spike (2 > 1) or
contamination from earlier work in the same process (2 >> 1). Reporting both
makes that diagnosable instead of silent.
"""
from __future__ import annotations

import sys
import threading
import time
from typing import Optional

try:  # psutil is declared in requirements.txt; degrade rather than crash.
    import psutil
except ImportError:  # pragma: no cover
    psutil = None

_BYTES_PER_MB = 1024 ** 2


def _current_rss_bytes() -> Optional[int]:
    """Resident set size right now, or None if psutil is unavailable."""
    if psutil is None:
        return None
    try:
        return int(psutil.Process().memory_info().rss)
    except Exception:
        return None


def _os_peak_bytes() -> Optional[int]:
    """OS-tracked peak RSS since process start. Exact, but not per-run.

    Windows exposes ``peak_wset`` through psutil; POSIX exposes ``ru_maxrss``,
    which Linux reports in KiB and macOS in bytes.
    """
    if psutil is not None:
        try:
            info = psutil.Process().memory_info()
            if hasattr(info, "peak_wset"):
                return int(info.peak_wset)
        except Exception:
            pass
    try:
        import resource  # POSIX only
        peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        return int(peak) if sys.platform == "darwin" else int(peak) * 1024
    except Exception:
        return None


def _mb(value: Optional[int]) -> Optional[float]:
    return round(value / _BYTES_PER_MB, 1) if value is not None else None


class MemoryTracker:
    """Track peak memory across a training run.

    Usage::

        tracker = MemoryTracker(device_type="cpu")
        tracker.start()
        ...                      # train
        tracker.snapshot()       # dict, safe to call repeatedly
        tracker.stop()

    ``snapshot()`` is cumulative within the run, so calling it per epoch shows
    whether the footprint is still growing -- a flat curve after epoch 1 is the
    expected shape, and a rising one points at a leak.
    """

    def __init__(self, device_type: str = "cpu", poll_interval: float = 0.05):
        self.device_type = device_type
        self.poll_interval = poll_interval
        self._baseline: Optional[int] = None
        self._peak: Optional[int] = None
        self._thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()

    def start(self) -> None:
        self._baseline = _current_rss_bytes()
        self._peak = self._baseline

        if self.device_type == "cuda":
            try:
                import torch
                torch.cuda.reset_peak_memory_stats()
            except Exception:
                pass

        if self._baseline is None:  # nothing to sample without psutil
            return
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._poll, daemon=True,
                                        name="memory-tracker")
        self._thread.start()

    def _poll(self) -> None:
        while not self._stop_event.is_set():
            rss = _current_rss_bytes()
            if rss is not None and (self._peak is None or rss > self._peak):
                self._peak = rss
            time.sleep(self.poll_interval)

    def stop(self) -> None:
        self._stop_event.set()
        if self._thread is not None:
            self._thread.join(timeout=2.0)
            self._thread = None

    def _cuda_peak_bytes(self) -> Optional[int]:
        if self.device_type != "cuda":
            return None
        try:
            import torch
            return int(torch.cuda.max_memory_allocated())
        except Exception:
            return None

    def snapshot(self) -> dict:
        """Current cumulative measurements, as a JSON-serialisable dict."""
        # Fold in a direct reading so a sample is never missed entirely, even
        # if the poll thread never ran (very short runs).
        rss = _current_rss_bytes()
        if rss is not None and (self._peak is None or rss > self._peak):
            self._peak = rss

        peak = _mb(self._peak)
        baseline = _mb(self._baseline)
        delta = round(peak - baseline, 1) if peak is not None and baseline is not None else None

        return {
            "host_baseline_mb": baseline,
            "host_peak_mb": peak,
            "host_delta_mb": delta,
            "host_peak_os_mb": _mb(_os_peak_bytes()),
            "cuda_peak_mb": _mb(self._cuda_peak_bytes()),
            "measured": peak is not None,
        }

    def __enter__(self) -> "MemoryTracker":
        self.start()
        return self

    def __exit__(self, *exc) -> None:
        self.stop()
