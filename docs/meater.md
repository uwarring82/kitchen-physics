# A first MEATER+ trace on macOS

**Scope.** Original MEATER or MEATER+ probe, read only. The Mac talks to the charged probe directly. The bamboo dock is a Bluetooth repeater and can occupy the connection. The logger does not use a cloud account or control any appliance. No successful hardware run has been recorded by this project yet.

## First minute · Kurzanleitung

1. Verwende Python ab 3.10, bei Bedarf von [python.org](https://www.python.org/downloads/macos/). Öffne das Terminal im entpackten Projektordner. Für die einmalige Installation wird Internet benötigt. Das Skript richtet eine eigene Umgebung in `.venv` ein.
2. Lade die Sonde auf. Beende die MEATER-App auf allen Geräten. Nimm die Sonde aus dem Holzblock und entferne bei Bedarf vorübergehend die AAA-Batterie des Repeaters. Lege die Sonde trocken neben den Mac. Nutze sie **außerhalb des TM7**.
3. Starte `bash mac.sh`. Erlaube dem Terminal Bluetooth-Zugriff. Nach der Suche nur mit `j` bestätigen, wenn die aktive Sonde deine ist. Das Programm wählt bei mehreren Treffern keine Sonde aus.
4. Lass die Sonde 20 s ruhen. Erwärme dann den Metallschaft nahe der Spitze vorsichtig für 15 s mit den Fingern. Meide die scharfe Spitze. Lass sie wieder abkühlen. Dieser Funktionstest liefert keine Kalibrierung.
5. Prüfe `runs/record-…/samples.csv` und `run.json`. Setze die Batterie anschließend wieder ein. Wenn die Messung abbricht, bleiben bereits geschriebene Zeilen erhalten.

Success means a complete run with plausible readings and a repeatable increase during warming. If nothing is found, check charge, range, other clients and **System Settings → Privacy & Security → Bluetooth** for the terminal or IDE. Restart that application after changing permissions. Repeat after returning the probe to the dock briefly. A device name alone cannot identify the hardware revision. A timeout or absence of advertisements is inconclusive.

## Commands

From the repository root, `python3 -m kitchen_physics demo` runs offline with the standard library. The following commands use the virtual environment and install Bleak on first use.

```bash
bash mac.sh demo
bash mac.sh record --seconds 600 --interval 1 --out runs/baseline-01
bash mac.sh summary runs/baseline-01
.venv/bin/python -m unittest discover -s tests -v
```

Choose a new directory each time. Ctrl-C ends a run. Reconnect in a separate run so gaps cannot silently turn into one continuous series. Terminal errors may contain local details. Keep raw logs private.

## What the log means

- `run.json` records software versions, requested schedule, source and status. A hard interruption can leave `started` in the file. Treat it as incomplete. A complete run can have skipped slots.
- `samples.csv` contains scheduled slot (zero based), UTC **receipt** time, monotonic seconds from acquisition start, read duration, exact payload hex, decoded tip and estimated ambient temperatures in °C, and quality. Keep the two clocks distinct. The timestamp is assigned by the host. Read duration alone does not bound sensor latency.
- `summary` gives the interval distribution including gaps, consecutive byte repeats and smallest observed nonzero temperature change. Skipped slots count holes up to the last valid read. The requested polling rate is independent of the probe's internal update rate.
- `demo` is a synthetic ten-frame replay with a fixed sample epoch. Only the run metadata uses the actual host clock. A real record never falls back to demo data.

## Interoperability assumptions

The service filter is `a75cc7fc-c956-488f-ac2a-2dbc08b63a04`. Read `7edda774-045e-4bbf-909b-45d1991a2876` only within that service. The [macOS backend](https://bleak.readthedocs.io/en/latest/backends/macos.html) uses CoreBluetooth. The logger passes the discovered device object to Bleak without saving an address.

The first three unsigned little-endian 16-bit words are $T,R,O$. A six-byte frame or an eight-byte frame with two uninterpreted trailing bytes is accepted. Other lengths, including the later twelve-byte layout, stop the run. The two community implementations below differ slightly in rounding the ambient correction. We use floating point throughout.

- Tip in °C is $(T+8)/16$. One count is 0.0625 K. [MEATER's stated tip accuracy](https://support.meater.com/hc/en-us/articles/36498541512475-MEATER-Plus-Support-Guide) is ±0.5 °C. Reproducibility remains to be measured.
- Ambient estimate in °C is the tip plus $589/1487$ times $\max(0,R-\min(48,O))$. The estimate cannot fall below the tip. **Do not use it as an independent room reference** during cooling.
- This decoder targets positive kitchen temperatures. The range checks catch gross errors only. Each reading needs a plausibility check against a reference before quantitative use. Keep the probe dry in the initial tests.

Sources for the independent implementation and test vector

- [nathanfaber, example frame at handle 31](https://github.com/nathanfaber/meaterble/blob/c0a895bed0dcc5fe9f374fc19125f98833a01203/README.md#L61) and [conversion](https://github.com/nathanfaber/meaterble/blob/c0a895bed0dcc5fe9f374fc19125f98833a01203/meater.py#L16-L24).
- [Emkraan, service and revisions](https://github.com/Emkraan/homeassistant-meater/blob/1c9c75a2c187b3f6656dcfd5f0a07b98f7345fa1/custom_components/meater_ble/const.py#L31-L75) and [conversion](https://github.com/Emkraan/homeassistant-meater/blob/1c9c75a2c187b3f6656dcfd5f0a07b98f7345fa1/custom_components/meater_ble/coordinator.py#L198-L222).

See [the experimental plan](experiments.md) for replicate measurements and temperature controls.
