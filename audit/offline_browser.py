"""Exercise the local application in Chrome with isolated state and no live feeds."""
import os
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
from threading import Thread

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def check(server, exercise):
    origin = f"http://127.0.0.1:{server.server_port}"
    Thread(target=server.serve_forever, daemon=True).start()
    try:
        with sync_playwright() as pw:
            chrome = os.environ.get("CHROMIUM") or shutil.which("google-chrome")
            browser = pw.chromium.launch(executable_path=chrome)
            page = browser.new_page(viewport={"width": 1366, "height": 900})
            page.set_default_timeout(10000)
            errors = []
            page.on("pageerror", lambda err: errors.append(str(err)))
            page.route("**/*", lambda route: route.continue_()
                       if route.request.url.startswith(origin + "/") else route.abort())
            page.goto(origin)
            exercise(page)
            assert not errors, errors
            print("Browser checks passed", browser.version)
            browser.close()
    finally:
        server.shutdown()
        server.server_close()


def exercise(page):
    def view(name):
        page.get_by_role("button", name=name, exact=True).click()
        page.get_by_role("heading", name=name, exact=True).wait_for()

    page.get_by_role("heading", name="Overview", exact=True).wait_for()
    for name in ("Instrument inspector", "Curve explorer", "Portfolio comparison",
                 "Validation", "Scenario laboratory"):
        view(name)
    page.locator("#inputs summary").click()
    page.locator("#scenario").select_option("parallel")
    page.locator("#bp").fill("0")
    page.get_by_role("button", name="Apply inputs").click()
    page.get_by_text("Frozen-date curve shock · parallel", exact=False).wait_for()
    assert page.get_by_text("£0.00", exact=True).count() >= 3
    page.locator("#csv").fill("invalid")
    page.get_by_role("button", name="Apply inputs").click()
    page.locator("#error:not(:empty)").wait_for()
    page.locator("#csv").fill((ROOT / "data/intermediate.csv").read_text())
    page.get_by_role("button", name="Apply inputs").click()
    page.get_by_text("Frozen-date curve shock · parallel", exact=False).wait_for()
    with page.expect_download() as download:
        page.locator("#export").click()
    assert "Intermediate,GB00BM8Z2T38" in download.value.path().read_text()
    page.set_viewport_size({"width": 390, "height": 844})
    view("Overview")
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")


def fixture(path):
    from gilt.persistence import atomic, digest, encode
    day = "2022-09-22"
    curve = encode(dict(observation=day, source="#", member="synthetic", sheet="test",
                        parser="fixture", nodes=[[i/2, 3.0] for i in range(1, 81)]))
    key = digest(curve)
    atomic(path / "snapshots" / (key + ".json"), curve)
    atomic(path / "index.json", encode({day: key}))


if __name__ == "__main__":
    from http.server import ThreadingHTTPServer
    from gilt.ui import Handler
    with TemporaryDirectory() as state:
        os.environ["GILT_STATE"] = state
        fixture(Path(state))
        check(ThreadingHTTPServer(("127.0.0.1", 0), Handler), exercise)
