import csv
import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

from kitchen_physics.__main__ import main
from kitchen_physics.meater import (
    SERVICE,
    TEMPERATURE,
    ProbeError,
    collect,
    decode,
    find_probe,
    record,
)
from kitchen_physics.run import Run, summary

FRAME = bytes.fromhex("880113001300")


class Decode(unittest.TestCase):
    def test_synthetic(self):
        self.assertEqual(decode(FRAME), (25, 25))
        self.assertEqual(decode(bytes.fromhex("e801130013000900")), (31, 31))

    def test_published_sample(self):
        # nathanfaber/meaterble README, handle 31. See docs/meater.md.
        tip, ambient = decode(bytes.fromhex("cc03de0013000900"))
        self.assertEqual(tip, 61.25)
        self.assertAlmostEqual(ambient, 141.658204, places=4)

    def test_clamp(self):
        self.assertEqual(decode(bytes.fromhex("880100001300")), (25, 25))
        self.assertAlmostEqual(
            decode(bytes.fromhex("880131003600"))[1], 25 + 589 / 1487
        )

    def test_bad_frames(self):
        for frame in [
            b"",
            FRAME[:5],
            FRAME + b"0",
            FRAME * 2,
            b"\xff" * 8,
            bytes.fromhex("8801ffff1300"),
        ]:
            with self.subTest(frame=frame), self.assertRaises(ProbeError):
                decode(frame)


def fake_client():
    client = MagicMock()
    client.is_connected = True
    client.services.get_service.return_value.get_characteristic.return_value = (
        SimpleNamespace(properties=["read"])
    )
    client.read_gatt_char = AsyncMock(return_value=FRAME)
    return client


def adverts(n):
    hits = {
        i: (f"probe{i}", SimpleNamespace(service_uuids=[SERVICE.upper()]))
        for i in range(n)
    }
    hits["other"] = ("ignore", SimpleNamespace(service_uuids=["unrelated"]))
    return hits


class Bluetooth(unittest.IsolatedAsyncioTestCase):
    async def test_no_guessing(self):
        for n in (0, 2):
            scanner = SimpleNamespace(discover=AsyncMock(return_value=adverts(n)))
            with self.assertRaises(ProbeError):
                await find_probe(scanner)

    async def test_declined(self):
        with (
            patch(
                "bleak.BleakScanner.discover", new=AsyncMock(return_value=adverts(1))
            ),
            patch("bleak.BleakClient") as ctor,
            patch("builtins.input", return_value="n"),
            self.assertRaises(ProbeError),
        ):
            await record(1, 1, None)
        ctor.assert_not_called()

    async def test_full_mock_session(self):
        client = fake_client()
        rows = []
        with (
            patch(
                "bleak.BleakScanner.discover", new=AsyncMock(return_value=adverts(1))
            ) as discover,
            patch("bleak.BleakClient") as ctor,
            patch("builtins.input", return_value="j"),
        ):
            ctor.return_value.__aenter__.return_value = client
            await record(1, 1, lambda *row: rows.append(row))
            ctor.return_value.__aexit__.assert_awaited_once()
        discover.assert_awaited_once_with(
            timeout=10, service_uuids=[SERVICE], return_adv=True
        )
        ctor.assert_called_once_with("probe0", services=[SERVICE], timeout=20)
        client.services.get_service.assert_called_once_with(SERVICE)
        client.services.get_service.return_value.get_characteristic.assert_called_once_with(
            TEMPERATURE
        )
        client.read_gatt_char.assert_awaited_once()
        client.write_gatt_char.assert_not_called()
        self.assertEqual(rows[0][-1], FRAME)

    async def test_disconnect(self):
        client = fake_client()
        client.is_connected = False
        with self.assertRaises(ProbeError):
            await collect(client, 1, 1, None)
        client.read_gatt_char.assert_not_called()

    async def test_unreadable(self):
        client = fake_client()
        client.services.get_service.return_value.get_characteristic.return_value.properties = [
            "notify"
        ]
        with self.assertRaises(ProbeError):
            await collect(client, 1, 1, None)

    async def test_read_timeout(self):
        client = fake_client()
        client.read_gatt_char.side_effect = TimeoutError()
        with self.assertRaises(TimeoutError):
            await collect(client, 1, 1, None)

    async def test_overrun(self):
        rows = []
        with (
            patch(
                "kitchen_physics.meater.time",
                monotonic=MagicMock(side_effect=[0, 0, 0, 1.3, 1.3, 1.3, 2, 2.1, 2.1]),
            ),
            patch("kitchen_physics.meater.asyncio.sleep", new=AsyncMock()),
        ):
            await collect(fake_client(), 3, 1, lambda *row: rows.append(row))
        self.assertEqual([r[0] for r in rows], [0, 2])


class Files(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "test"

    def test_offline_demo(self):
        with redirect_stdout(io.StringIO()):
            main(["demo", "--out", str(self.path)])
        s = summary(self.path)
        self.assertEqual(s["valid_reads"], 10)
        self.assertEqual(s["identical_frame_fraction"], 0.3333)
        self.assertEqual(s["smallest_observed_change_K"], 0.0625)
        self.assertEqual(s["max_interval_s"], 1)
        self.assertEqual(s["source"], "synthetic")
        with (self.path / "samples.csv").open() as f:
            self.assertTrue(all(r["source"] == "synthetic" for r in csv.DictReader(f)))
        with self.assertRaises(FileExistsError):
            main(["demo", "--out", str(self.path)])
        with redirect_stdout(io.StringIO()) as buf:
            main(["summary", str(self.path)])
        self.assertEqual(json.loads(buf.getvalue()), s)

    def test_incomplete(self):
        with self.assertRaises(ProbeError), Run(self.path, "synthetic", 3, 1) as run:
            run.log(0, "t", 0, 0, FRAME)
            run.log(1, "t", 1, 0, b"\xbe\xef")
        s = summary(self.path)
        self.assertEqual(s["status"], "incomplete")
        self.assertEqual(s["invalid_reads"], 1)
        self.assertIn("beef,,,invalid", (self.path / "samples.csv").read_text())

    def test_flat_trace_with_gap(self):
        with Run(self.path, "synthetic", 3, 1) as run:
            run.log(0, "t", 0, 0, FRAME)
            run.log(2, "t", 2, 0, FRAME)
        s = summary(self.path)
        self.assertEqual(s["skipped_slots"], 1)
        self.assertIsNone(s["smallest_observed_change_K"])

    def test_cli_invalid(self):
        for arg in ("nan", "0", "-1", "inf", "70"):
            with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                main(["record", "--interval", arg])
