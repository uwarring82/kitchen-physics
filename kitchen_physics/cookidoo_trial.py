"""A single, opt-in Cookidoo round trip. Run with bash cookidoo.sh."""

import asyncio
import getpass
import logging
import secrets
import sys
import warnings
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace

import aiohttp
import cookidoo_api as sdk

MARKER = Path(__file__).resolve().parents[1] / "runs" / "cookidoo-attempt.txt"


class Stop(Exception):
    """Fixed operator-facing message, never raw service or account details."""


def example(code):
    return sdk.CookidooCreateCustomRecipe(
        name=f"Kitchen Physics Test {code}",
        ingredients=["100 g Wasser"],
        instructions=[
            "Wasser in ein Glas geben. Nur Synchronisation prüfen. Keine Geräteaktion erforderlich."
        ],
        serving_size=1,
        active_time=60,
        total_time=60,
        tools=[sdk.ThermomixMachineType.TM7],
        work_status="PRIVATE",
    )


def matches(recipe, expected):
    texts = [s if isinstance(s, str) else s.text for s in recipe.instructions]
    return (
        recipe.name == expected.name
        and recipe.ingredients == expected.ingredients
        and texts == expected.instructions
        and recipe.serving_size == expected.serving_size
        and recipe.work_status == "PRIVATE"
    )


async def round_trip(client, expected):
    # The SDK creates a stub, fills it and reloads it. Never select an existing
    # recipe by title. An additional read is limited to the just-returned ID.
    result = await client.create_custom_recipe(expected)
    if (
        not isinstance(result.id, str)
        or not result.id.strip()
        or not matches(result, expected)
    ):
        raise Stop("Die Antwort beim Anlegen weicht vom Testrezept ab.")
    reread = await client.get_custom_recipe(result.id)
    if reread.id != result.id or not matches(reread, expected):
        raise Stop("Der zweite Abruf stimmt nicht mit dem Testrezept überein.")


class MemoryDemo:
    """No network client, login or account data in this path."""

    async def create_custom_recipe(self, recipe):
        self.saved = SimpleNamespace(
            id="synthetic",
            name=recipe.name,
            ingredients=list(recipe.ingredients),
            instructions=[sdk.CookidooInstruction(text=s) for s in recipe.instructions],
            serving_size=recipe.serving_size,
            work_status=recipe.work_status,
        )
        return self.saved

    async def get_custom_recipe(self, recipe_id):
        if recipe_id != self.saved.id:
            raise Stop("Unbekannte Demo-ID.")
        return self.saved


def show(recipe):
    print(f"Vorschau · {recipe.name}")
    print(recipe.ingredients[0], "·", recipe.instructions[0])
    print("Sichtbarkeit angefordert: PRIVATE. Keine Gerätesteuerung.")


async def demo():
    print("SIMULATION · keine Anmeldung, keine Verbindung zu Cookidoo")
    recipe = example("DEMO")
    show(recipe)
    await round_trip(MemoryDemo(), recipe)
    print("SIMULATION bestanden. Lesetest mit Konto: bash cookidoo.sh check")


async def check(client):
    await client.login()
    print("Anmeldung erfolgreich.")
    subscription = await client.get_active_subscription()
    active = subscription is not None and subscription.active is True
    print("Aktives Abo gemeldet:", "ja" if active else "nein")
    devices = await client.get_devices()
    paired = any(d.type == sdk.ThermomixMachineType.TM7 for d in devices)
    print("TM7 im Konto aufgeführt:", "ja" if paired else "nein")
    return active and paired


def reserve(marker, title):
    # Exclusive creation blocks a second process and survives interrupted writes.
    marker.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    try:
        with marker.open("x", encoding="utf-8") as f:
            f.write(f"{datetime.now(UTC).isoformat()}\n{title}\n")
    except FileExistsError:
        raise Stop(
            "Ein Schreibversuch ist bereits vermerkt. In der App prüfen."
        ) from None


async def trial(client, mode, marker):
    if mode not in ("check", "create"):
        raise Stop("Ungültiger Modus.")
    ready = await check(client)
    if mode == "check":
        print("Lesetest beendet. Keine Rezepte, Listen oder Abos geändert.")
        return
    if not ready:
        raise Stop("Für diesen Test müssen Abo und TM7 im Konto erkennbar sein.")
    code = secrets.token_hex(3).upper()
    recipe = example(code)
    show(recipe)
    print(
        "Prüfe zuerst in der App, ob „Meine Kreationen“ verfügbar ist. Der Test bleibt im Konto."
    )
    answer = input(
        f"Genau dieses neue Testrezept anlegen? ANLEGEN {code} eingeben, sonst Abbruch: "
    )
    if answer != f"ANLEGEN {code}":
        raise Stop("Abgebrochen. Kein Schreibversuch.")
    reserve(marker, recipe.name)
    try:
        await round_trip(client, recipe)
    except (Exception, KeyboardInterrupt, asyncio.CancelledError):
        print(
            "Eintrag eventuell unvollständig. Nicht wiederholen. In „Meine Kreationen“ prüfen.",
            file=sys.stderr,
        )
        raise
    print(
        "Angelegt und erneut gelesen. ID, Titel, Zutat, Schritt und Portion stimmen überein."
    )
    print("Sichtbarkeit und Synchronisation auf iPhone und TM7 separat prüfen.")


async def live(mode, marker):
    if mode == "create" and marker.exists():
        raise Stop(
            "Schreibversuch bereits vermerkt. Siehe runs/cookidoo-attempt.txt und App."
        )
    if not sys.stdin.isatty() or not sys.stderr.isatty():
        raise Stop("Online-Test nur im lokalen interaktiven Terminal starten.")
    print(
        "Cookidoo Deutschland · inoffizieller Client · nur das eigene, berechtigte Konto verwenden."
    )
    print("Die Anmeldung erfolgt bei Cookidoo. Abbruch mit Strg+C.")
    with warnings.catch_warnings():
        warnings.simplefilter("error", getpass.GetPassWarning)
        email = getpass.getpass("E-Mail (verdeckt): ").strip()
        password = getpass.getpass("Passwort (verdeckt): ")
    if not email or not password:
        raise Stop("Anmeldedaten fehlen.")
    (locale,) = await sdk.get_localization_options(country="de", language="de-DE")
    if locale.url != "https://cookidoo.de/foundation/de-DE":
        raise Stop("Unerwarteter Markt. Abbruch vor der Anmeldung.")
    cfg = sdk.CookidooConfig(localization=locale, email=email, password=password)
    timeout = aiohttp.ClientTimeout(total=30)
    async with aiohttp.ClientSession(timeout=timeout) as session:
        client = sdk.Cookidoo(session, cfg)
        await trial(client, mode, marker)


def main(args):
    if not args:
        args = ["demo"]
    if len(args) != 1 or args[0] not in ("demo", "check", "create"):
        print("Aufruf: bash cookidoo.sh [demo|check|create]", file=sys.stderr)
        return 2
    # Dependency logs and exception notes can include private IDs, URLs or content.
    previous = logging.root.manager.disable
    logging.disable(logging.CRITICAL)
    try:
        if sdk.__version__ != "0.19.0":
            raise Stop(
                "Ungeprüfte Bibliotheksversion. Bitte bash cookidoo.sh verwenden."
            )
        if args[0] == "demo":
            asyncio.run(demo())
        else:
            asyncio.run(live(args[0], MARKER))
        return 0
    except Stop as exc:
        print(str(exc), file=sys.stderr)
    except (EOFError, KeyboardInterrupt, getpass.GetPassWarning):
        print("Eingabe abgebrochen oder nicht sicher verdeckbar.", file=sys.stderr)
    except sdk.CookidooAuthException:
        print(
            "Anmeldung oder Berechtigung abgelehnt. Offizielle App prüfen.",
            file=sys.stderr,
        )
    except sdk.CookidooParseException:
        print(
            "Antwortformat unbekannt. Version und Anmeldung in der App prüfen.",
            file=sys.stderr,
        )
    except (TimeoutError, aiohttp.ClientError, sdk.CookidooRequestException):
        print(
            "Anfrage fehlgeschlagen. Keine automatische Wiederholung des Tests.",
            file=sys.stderr,
        )
    except Exception:
        print(
            "Test fehlgeschlagen. Details zum Schutz des Kontos ausgeblendet. Siehe docs/cookidoo.md.",
            file=sys.stderr,
        )
    finally:
        logging.disable(previous)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
