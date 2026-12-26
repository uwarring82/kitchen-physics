"""Read only the legacy probe's temperature characteristic. See docs/meater.md."""

import asyncio
import math
import struct
import time
from datetime import datetime, timezone

SERVICE = "a75cc7fc-c956-488f-ac2a-2dbc08b63a04"
TEMPERATURE = "7edda774-045e-4bbf-909b-45d1991a2876"


class ProbeError(Exception):
    """Stop acquisition rather than combining data from different connections."""


def decode(frame: bytes) -> tuple[float, float]:
    if len(frame) not in (6, 8):
        raise ProbeError(f"Unexpected frame length {len(frame)}. Expected 6 or 8.")
    tip, ambient, offset = struct.unpack_from("<3H", frame)
    tip_c = tip / 16 + 0.5
    corrected = max(0, ambient - min(offset, 48))
    estimate_c = tip_c + corrected * (589 / 1487)
    if tip_c > 100 or estimate_c > 275:
        raise ProbeError("Outside supported temperature range. Check frame and device.")
    return tip_c, estimate_c


async def find_probe(scanner):
    # CoreBluetooth identifies a device by a local UUID. Keep it in memory only.
    hits = await scanner.discover(timeout=10, service_uuids=[SERVICE], return_adv=True)
    matches = [
        device
        for device, ad in hits.values()
        if SERVICE in (s.lower() for s in ad.service_uuids)
    ]
    if not matches:
        raise ProbeError(
            "No legacy probe. Charge it, remove it from its dock, close the app and turn off the repeater."
        )
    if len(matches) > 1:
        raise ProbeError("Multiple matching probes. Isolate your own probe and retry.")
    return matches[0]


def temperature_channel(client):
    service = client.services.get_service(SERVICE)
    char = service.get_characteristic(TEMPERATURE) if service else None
    if not char or "read" not in char.properties:
        raise ProbeError("Missing legacy temperature service or read capability.")
    return char


def utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


async def collect(client, seconds, period, log):
    """Use a monotonic schedule. Skip missed slots and retain all actual reads."""
    char = temperature_channel(client)
    start = time.monotonic()
    slot = 0
    while slot * period < seconds:
        due = start + slot * period
        await asyncio.sleep(max(0, due - time.monotonic()))
        before = time.monotonic()
        if before - start >= seconds:
            break
        if not client.is_connected:
            raise ProbeError("Probe disconnected. Partial run kept.")
        frame = bytes(await asyncio.wait_for(client.read_gatt_char(char), timeout=5))
        after = time.monotonic()
        log(slot, utc_now(), after - start, after - before, frame)
        slot = max(slot + 1, math.ceil((time.monotonic() - start) / period))


async def record(seconds, period, log):
    from bleak import BleakClient, BleakScanner

    print("Looking for a single legacy MEATER probe (10 s)…", flush=True)
    device = await find_probe(BleakScanner)
    if input(
        "Eine passende Sonde gefunden. Ist nur deine aktiv? [j/N] "
    ).strip().lower() not in ("j", "ja", "y", "yes"):
        raise ProbeError("Cancelled before connection.")
    async with BleakClient(device, services=[SERVICE], timeout=20) as client:
        await collect(client, seconds, period, log)
