"""Optional offline UI check with Playwright and its installed Chromium."""

import json
import os
from pathlib import Path

from playwright.sync_api import sync_playwright

url = (Path(__file__).resolve().parents[1] / "tm7.html").as_uri()
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.environ.get("CHROMIUM_BIN"))
    for size in (390, 1280):
        page = browser.new_page(viewport={"width": size, "height": 860}, offline=True)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.clock.install()
        page.goto(url)
        assert page.evaluate("document.documentElement.scrollWidth") <= size
        page.click('text="C"')
        assert "Internet aus" in page.inner_text("#condition")
        page.check("#verified")
        page.click("#start")
        assert page.is_disabled("#save")
        assert page.is_disabled("#event")
        page.click("#seen")
        page.click("#save")
        page.click('text="D"')
        assert not page.is_checked("#verified")
        page.click("#start")
        page.clock.fast_forward(61000)
        page.click("#save", timeout=2000)
        page.click("#start")
        page.clock.fast_forward(61000)
        page.click("#seen")
        page.click("#save")
        page.click("#missing")
        page.click("#uncertain")
        with page.expect_download() as download:
            page.click("#download")
        data = json.loads(Path(download.value.path()).read_text())
        rows = data["rows"]
        assert [r["outcome"] for r in rows] == [
            "observed",
            "absent within 60 s",
            "late",
            "unavailable",
            "uncertain",
        ]
        assert rows[0]["run"] == "C" and rows[0]["condition_verified"]
        assert rows[1]["run"] == "D" and not rows[1]["condition_verified"]
        assert rows[2]["delay_s"] > 60 and rows[3]["source_utc"] is None
        assert not errors, errors
        print(size, "ok")
        page.close()
    browser.close()
