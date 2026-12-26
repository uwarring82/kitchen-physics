"""Command line interface for local temperature runs."""

import argparse
import asyncio
import json
import math
import sys
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path

from .meater import ProbeError, record
from .run import Run, demo, summary


def main(args=None):
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="mode", required=True)
    live = commands.add_parser("record", help="read one original MEATER / MEATER+")
    live.add_argument("--seconds", type=int, default=60)
    live.add_argument(
        "--interval", type=float, default=1.0, help="seconds between scheduled reads"
    )
    fake = commands.add_parser("demo", help="offline synthetic frames, no Bluetooth")
    for cmd in (live, fake):
        cmd.add_argument(
            "--out", type=Path, help="new directory, default runs/<mode>-<UTC>"
        )
    report = commands.add_parser("summary", help="summarise a saved run")
    report.add_argument("directory", type=Path)
    opt = cli.parse_args(args)
    if opt.mode == "summary":
        print(json.dumps(summary(opt.directory), indent=2))
        return
    simulated = opt.mode == "demo"
    seconds, interval = (10, 1) if simulated else (opt.seconds, opt.interval)
    if not math.isfinite(interval) or not 0.5 <= interval <= seconds:
        cli.error("Require 0.5 <= interval <= seconds")
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")
    path = opt.out or Path("runs") / f"{opt.mode}-{stamp}"
    source = "synthetic" if simulated else "legacy-meater-ble"
    with Run(path, source, seconds, interval) as run:
        print(f"{source} → {path}", flush=True)
        if simulated:
            demo(run.log)
        else:
            run.meta["bleak"] = version("bleak")
            run.save()
            asyncio.run(record(seconds, interval, run.log))
        if not run.count:
            raise ProbeError("No valid readings.")
    print(json.dumps(summary(path), indent=2))


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit("Interrupted. Existing rows retained.")
    except FileExistsError:
        sys.exit("Output already exists. Choose a new directory.")
    except TimeoutError:
        sys.exit("Bluetooth timeout. Close competing apps, check probe and retry.")
    except ModuleNotFoundError as e:
        sys.exit(
            f"Missing dependency {e.name}. Run bash mac.sh from the project directory."
        )
    except Exception as e:
        sys.exit(
            f"{type(e).__name__}: {e}\nSee docs/meater.md. Keep device identifiers private."
        )
