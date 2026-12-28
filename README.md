# Kitchen Physics

Can we tell two thermal histories apart when the kitchen appliance shows the same temperature? This project starts with a local thermometer, a phone and a Thermomix TM7. Its first application is a [Kovacs-inspired chocolate experiment](docs/experiments.md#3-does-chocolate-retain-a-measurable-thermal-history).

**Status · 27 December 2026** — A Mac reached a TM7 by ping on the home network. HTTP and HTTPS connection attempts timed out. A Bluetooth signal varied with distance to the TM7, but its source remains unconfirmed. The [LAN and Bluetooth field notes (German)](docs/tm7-lan-2026-12-27.md) record the checks and their limits. The first sensor readings from the physical MEATER+ and TM7 are still pending.

[Research handoff · 27 December 2026](docs/handoff-2026-12-27.md) covers access to TM7 data, the accessory field test, Cookidoo events and the next offline trials.

## Cookidoo trial on a Mac · 28 December 2026

Run `bash cookidoo.sh` for a **simulation**. The first run installs the optional Python 3.12+ client in a separate environment. [German instructions for the account test](docs/cookidoo.md) cover the read-only check, the optional single private test creation and the independent iPhone and TM7 observations. This experiment uses the Cookidoo cloud. Live account verification is pending.

## Start the MEATER+ logger on a Mac

Use Python 3.10 or later. For the first command sequence the probe can stay in its dock.

```bash
git clone https://github.com/uwarring82/kitchen-physics.git
cd kitchen-physics
python3 -m kitchen_physics demo
```

The demo writes ten clearly labelled synthetic readings. For a live run, close the MEATER app, take the charged **original MEATER+** probe out of the dock and keep it dry on the bench, outside the TM7. Temporarily remove the repeater battery if it holds the connection.

```bash
bash mac.sh
```

This creates a private virtual environment, installs Bleak and offers a 60-second local recording. Confirm only your own probe. The [German quick start and measurement notes](docs/meater.md) cover Bluetooth permissions, output files, repeat runs and uncertainty.

## What to try next

For the TM7, open the downloaded [offline worksheet](tm7.html) on the Mac with `open tm7.html`. It times manual observations and exports JSON. Read the [trial controls](docs/tm7.md) first.

| Question | Instrument or procedure | Evidence so far |
| --- | --- | --- |
| Can the Mac log the probe without the cloud? | [MEATER+ reader](kitchen_physics/meater.py) | Community frame format implemented. A local connection still needs verification. |
| Does the TM7 send fresh events offline? | [Evidence and controlled trials](docs/tm7.md) | Bluetooth proximity and accessory links documented. No direct Mac interface to the bowl sensors or controls verified. |
| Can the phone recognise a mixing setting? | [Water, vibration and sound](docs/experiments.md) | Proposed blind test with a held-out run. |
| Does a common melt retain a measurable history? | [Chocolate protocol](protocols/chocolate-pilot.json) | Proposed comparison with independent thermal control. An excursion alone cannot establish a Kovacs effect. |

Protocol files describe experiments. A null value means undecided. They never issue commands to an appliance. Keep recipes and protocols versioned independently of Cookidoo. Longer-term options include optical logging of displayed values, independent electrical power and mass measurements, and comparisons with a thermal model.

## Reproducibility and privacy

Keep source data and setup notes under `runs/`, which Git ignores. Record the commit, conditions, uncertainty and failed trials. Share only reviewed, de-identified extracts. No photos, household identifiers, credentials or experimental recordings are required to run the tests.

Run `.venv/bin/python -m unittest discover -s tests -v` after setup. GitHub Actions exercises the software on Linux and macOS without radio access. This project is independent of the device manufacturers.
