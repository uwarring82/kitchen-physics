"""Cookidoo-only tests. Simulated responses, no login, no network."""

import asyncio
import io
import logging
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import aiohttp
import cookidoo_api as sdk

from kitchen_physics import cookidoo_trial as t


def fake():
    client = AsyncMock(spec=sdk.Cookidoo)
    client.get_active_subscription.return_value = SimpleNamespace(active=True)
    client.get_devices.return_value = [sdk.CookidooDevice(sdk.ThermomixMachineType.TM7)]
    demo = t.MemoryDemo()
    client.create_custom_recipe.side_effect = demo.create_custom_recipe
    client.get_custom_recipe.side_effect = demo.get_custom_recipe
    return client


class SessionTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.marker = Path(tmp.name) / "runs" / "cookidoo-attempt.txt"
        self.client = fake()
        self.output = io.StringIO()
        self.enterContext(redirect_stdout(self.output))
        self.enterContext(redirect_stderr(self.output))
        self.enterContext(patch.object(t, "MARKER", self.marker))
        self.enterContext(
            patch(
                "aiohttp.ClientSession._request", side_effect=AssertionError("network")
            )
        )
        self.enterContext(patch("sys.stdin.isatty", return_value=True))
        self.enterContext(patch("sys.stderr.isatty", return_value=True))
        self.enterContext(patch("secrets.token_hex", return_value="d71342"))
        self.prompt = self.enterContext(
            patch("builtins.input", return_value="ANLEGEN D71342")
        )
        self.credentials = self.enterContext(
            patch(
                "getpass.getpass", side_effect=["dummy@example.invalid", "test-secret"]
            )
        )

    def test_demo_never_constructs_cloud_client(self):
        with patch.object(t.sdk, "Cookidoo") as sdk_client:
            self.assertEqual(t.main([]), 0)
            sdk_client.assert_not_called()
        self.credentials.assert_not_called()
        self.assertFalse(self.marker.exists())

    def test_no_unknown_commands_or_argument_values_printed(self):
        for args in (["delete"], ["create", "test-secret"]):
            self.assertEqual(t.main(args), 2)
        self.assertNotIn("test-secret", self.output.getvalue())
        self.credentials.assert_not_called()

    def test_read_only(self):
        with patch.object(t.sdk, "Cookidoo", return_value=self.client) as ctor:
            self.assertEqual(t.main(["check"]), 0)
        self.assertEqual(ctor.call_args.args[1].localization.country_code, "de")
        self.assertEqual(
            [c[0] for c in self.client.method_calls],
            ["login", "get_active_subscription", "get_devices"],
        )
        self.assertFalse(self.marker.exists())
        self.prompt.assert_not_called()

    def test_no_tty_no_login(self):
        with patch("sys.stdin.isatty", return_value=False):
            self.assertEqual(t.main(["create"]), 1)
        self.credentials.assert_not_called()

    def test_no_echo_fallback(self):
        self.credentials.side_effect = t.getpass.GetPassWarning()
        self.assertEqual(t.main(["check"]), 1)

    def test_missing_subscription(self):
        self.client.get_active_subscription.return_value = None
        with patch.object(t.sdk, "Cookidoo", return_value=self.client):
            self.assertEqual(t.main(["create"]), 1)
        self.prompt.assert_not_called()
        self.client.create_custom_recipe.assert_not_called()

    def test_wrong_device(self):
        self.client.get_devices.return_value = [
            sdk.CookidooDevice(sdk.ThermomixMachineType.TM6)
        ]
        with patch.object(t.sdk, "Cookidoo", return_value=self.client):
            self.assertEqual(t.main(["create"]), 1)
        self.prompt.assert_not_called()
        self.client.create_custom_recipe.assert_not_called()

    def test_wrong_confirm(self):
        self.prompt.return_value = "ja"
        with patch.object(t.sdk, "Cookidoo", return_value=self.client):
            self.assertEqual(t.main(["create"]), 1)
        self.client.create_custom_recipe.assert_not_called()
        self.assertFalse(self.marker.exists())

    def test_create_once(self):
        with patch.object(t.sdk, "Cookidoo", return_value=self.client):
            self.assertEqual(t.main(["create"]), 0)
            self.assertEqual(t.main(["create"]), 1)
        self.assertEqual(
            [c[0] for c in self.client.method_calls],
            [
                "login",
                "get_active_subscription",
                "get_devices",
                "create_custom_recipe",
                "get_custom_recipe",
            ],
        )
        self.client.get_custom_recipe.assert_awaited_once_with("synthetic")
        self.assertIn("Kitchen Physics Test D71342", self.marker.read_text())
        self.assertNotIn(
            "test-secret", self.marker.read_text() + self.output.getvalue()
        )
        self.assertNotIn(
            "dummy@example.invalid", self.marker.read_text() + self.output.getvalue()
        )

    def test_exclusive_marker(self):
        t.reserve(self.marker, "first")
        with self.assertRaises(t.Stop):
            t.reserve(self.marker, "second")
        self.assertIn("first", self.marker.read_text())

    def test_partial_write_stops_and_redacts(self):
        async def fail(recipe):
            self.assertTrue(self.marker.exists())
            logging.warning("test-secret")
            exc = sdk.CookidooRequestException("test-secret")
            exc.add_note("private-recipe-id")
            raise exc

        self.client.create_custom_recipe.side_effect = fail
        with patch.object(t.sdk, "Cookidoo", return_value=self.client):
            self.assertEqual(t.main(["create"]), 1)
            self.assertEqual(t.main(["create"]), 1)
        self.client.create_custom_recipe.assert_awaited_once()
        self.assertNotIn("test-secret", self.output.getvalue())
        self.assertNotIn("private-recipe-id", self.output.getvalue())
        self.assertIn("Nicht wiederholen", self.output.getvalue())

    def test_conflicting_readback(self):
        got = SimpleNamespace(id="wrong")
        self.client.get_custom_recipe.side_effect = None
        self.client.get_custom_recipe.return_value = got
        with patch.object(t.sdk, "Cookidoo", return_value=self.client):
            self.assertEqual(t.main(["create"]), 1)
        self.assertTrue(self.marker.exists())
        self.assertIn("stimmt nicht", self.output.getvalue())

    def test_changed_ingredient(self):
        recipe = t.example("DEMO")
        got = asyncio.run(t.MemoryDemo().create_custom_recipe(recipe))
        got.ingredients = ["50 g Wasser"]
        self.assertFalse(t.matches(got, recipe))


class PinnedLibrary(unittest.IsolatedAsyncioTestCase):
    async def test_real_recipe_serialization_and_parse(self):
        # Exercise the actual SDK between its public methods and the I/O boundary.
        # This client has no usable HTTP session or authentication.
        (locale,) = await sdk.get_localization_options(country="de", language="de-DE")
        client = sdk.Cookidoo(
            MagicMock(spec=aiohttp.ClientSession),
            sdk.CookidooConfig(localization=locale),
        )
        client._ensure_endpoints = AsyncMock()
        client._path = MagicMock(return_value="fixture/{language}")
        events = []
        store = {}

        async def transport(method, url, operation, **kwargs):
            events.append(method)
            if method == "post":
                store["title"] = kwargs["json"]["recipeName"]
                return {"recipeId": "only-this-entry"}
            if method == "patch":
                store["content"] = kwargs["json"]
                return None
            self.assertEqual(method, "get")
            return {
                "recipeId": "only-this-entry",
                "workStatus": "PRIVATE",
                "recipeContent": store["content"],
            }

        client._request_json = transport
        recipe = t.example("000000")
        await t.round_trip(client, recipe)
        self.assertEqual(events, ["post", "patch", "get", "get"])
        data = store["content"]
        self.assertEqual(data["workStatus"], "PRIVATE")
        self.assertEqual(store["title"], data["name"])
        self.assertEqual(data["tools"], ["TM7"])
        self.assertEqual(
            data["instructions"], [{"type": "STEP", "text": recipe.instructions[0]}]
        )
