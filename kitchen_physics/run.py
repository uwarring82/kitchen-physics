"""Durable per-run records. The deterministic demo never touches Bluetooth."""

import csv
import itertools
import json
import platform
import struct
from math import ceil
from pathlib import Path
from statistics import median

from . import __version__
from .meater import ProbeError, decode, utc_now


class Run:
    def __init__(self, path, source, seconds, period):
        self.path = Path(path)
        self.meta = {
            "schema": 1,
            "software": __version__,
            "source": source,
            "created_utc": utc_now(),
            "python": platform.python_version(),
            "system": platform.system(),
            "requested_seconds": seconds,
            "requested_interval_s": period,
            "status": "started",
        }
        self.count = 0

    def save(self):
        tmp = self.path / "run.tmp"
        tmp.write_text(json.dumps(self.meta, indent=2) + "\n", encoding="utf-8")
        tmp.replace(self.path / "run.json")

    def __enter__(self):
        self.path.mkdir(mode=0o700, parents=True, exist_ok=False)
        self.save()
        self.stream = (self.path / "samples.csv").open(
            "x", newline="", encoding="utf-8"
        )
        self.writer = csv.writer(self.stream)
        self.writer.writerow(
            (
                "source",
                "slot",
                "utc",
                "elapsed_s",
                "read_s",
                "raw_hex",
                "tip_c",
                "ambient_est_c",
                "quality",
            )
        )
        self.stream.flush()
        return self

    def log(self, slot, utc, elapsed, latency, frame):
        prefix = (
            self.meta["source"],
            slot,
            utc,
            f"{elapsed:.6f}",
            f"{latency:.6f}",
            frame.hex(),
        )
        try:
            tip, ambient = decode(frame)
        except ProbeError:
            self.writer.writerow((*prefix, "", "", "invalid"))
            self.stream.flush()
            raise
        self.writer.writerow((*prefix, f"{tip:.4f}", f"{ambient:.4f}", "ok"))
        self.stream.flush()
        self.count += 1
        print(
            f"{elapsed:8.2f} s   tip {tip:7.4f} °C   ambient estimate {ambient:6.2f} °C",
            flush=True,
        )

    def __exit__(self, kind, error, trace):
        self.stream.close()
        self.meta.update(
            ended_utc=utc_now(),
            valid_reads=self.count,
            status="complete" if kind is None and self.count else "incomplete",
        )
        if kind:
            self.meta["failure_type"] = kind.__name__
        self.save()


def demo(log):
    for i, count in enumerate([392, 392, 393, 394, 395, 395, 394, 393, 392, 392]):
        log(
            i,
            f"2000-01-01T00:00:{i:02}.020+00:00",
            i + 0.02,
            0.02,
            struct.pack("<3H", count, 19, 19),
        )


def summary(path):
    path = Path(path)
    meta = json.loads((path / "run.json").read_text(encoding="utf-8"))
    with (path / "samples.csv").open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    valid = [r for r in rows if r["quality"] == "ok"]
    info = {
        "source": meta["source"],
        "status": meta["status"],
        "valid_reads": len(valid),
        "invalid_reads": len(rows) - len(valid),
    }
    if len(valid) < 2:
        return info
    times = [float(r["elapsed_s"]) for r in valid]
    dt = sorted(b - a for a, b in itertools.pairwise(times))
    if dt[0] <= 0:
        raise ValueError("Non-increasing elapsed time")
    tips = [float(r["tip_c"]) for r in valid]
    steps = [abs(b - a) for a, b in itertools.pairwise(tips) if b != a]
    repeats = sum(a["raw_hex"] == b["raw_hex"] for a, b in itertools.pairwise(valid))
    info.update(
        span_s=round(times[-1] - times[0], 6),
        median_interval_s=round(median(dt), 6),
        p95_interval_s=round(dt[ceil(0.95 * len(dt)) - 1], 6),
        max_interval_s=round(dt[-1], 6),
        identical_frame_fraction=round(repeats / len(dt), 4),
        skipped_slots=int(valid[-1]["slot"]) + 1 - len(valid),
        min_tip_c=min(tips),
        max_tip_c=max(tips),
        smallest_observed_change_K=min(steps, default=None),
    )
    return info
