"""The page in a real browser: python tests/browser.py http://localhost:8000"""

import sys
import tempfile
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from tests.made_up_files import write

URL = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000"
CHROME = sys.argv[2] if len(sys.argv) > 2 else None
ORIGIN = "/".join(URL.split("/")[:3])
expect.set_options(timeout=15_000)


def coins(page) -> None:
    rate, story = page.locator(".rate"), page.locator(".story")
    expect(rate).to_have_text("100%")
    expect(story).to_contain_text("38 of 38 right")
    page.get_by_text("only the ones it isn’t tested on").click()
    expect(rate).to_have_text("50%")
    expect(story).to_contain_text("19 of 38 right")
    page.get_by_role("button", name="4", exact=True).click()
    expect(page.get_by_role("button", name="4", exact=True)).to_have_attribute("aria-pressed", "true")
    page.get_by_text("all 38 patients").click()
    for _ in range(5):
        page.get_by_role("button", name="Flip the coins again").click()
        page.wait_for_timeout(750)
        assert int(rate.inner_text().rstrip("%")) >= 85, rate.inner_text()
    box = page.locator("canvas").bounding_box()
    page.locator("canvas").scroll_into_view_if_needed()
    box = page.locator("canvas").bounding_box()
    page.mouse.move(box["x"] + box["width"] / 3, box["y"] + 80)
    expect(page.locator(".tip")).to_contain_text("The coin says")


def charts(page) -> None:
    results = page.evaluate("fetch('results.json').then((a) => a.json())")
    assert page.locator(".strip").count() == 2
    assert page.locator("tbody tr").count() == len(results["classifiers"]["planted"])
    page.get_by_text("150", exact=True).click()
    row = results["curves"]["150"][3]
    expect(page.locator(".reading")).to_contain_text(f"{round(row['truth'] * 100)}% of the time")
    page.locator(".plot svg").focus()
    page.keyboard.press("ArrowLeft")
    expect(page.locator(".reading")).to_contain_text("0.5 standard deviations")


def files(page) -> None:
    page.locator("#real").scroll_into_view_if_needed()
    met, note = page.locator(".met"), page.locator(".note")
    expect(met).to_contain_text("An example with made-up patients")
    expect(met).to_contain_text("29 of 34 new patients right")
    with tempfile.TemporaryDirectory() as folder:
        write(Path(folder), genes=200, seed=7)
        names = [str(Path(folder) / name) for name in ("actual.csv", "data_set_ALL_AML_independent.csv", "data_set_ALL_AML_train.csv")]
        page.locator("input[type=file]").set_input_files(names[:2])
        expect(note).to_contain_text("Still missing: data_set_ALL_AML_train.csv")
        page.locator("input[type=file]").set_input_files(names)
        expect(note).to_contain_text("Read 200 genes")
        expect(met).to_contain_text("Your files")


with sync_playwright() as play:
    browser = play.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])
    for name, size in (("desktop", (1360, 800)), ("phone", (390, 844))):
        for journey in (coins, charts, files):
            page = browser.new_page(viewport={"width": size[0], "height": size[1]})
            problems = []
            page.on("console", lambda message, into=problems: into.append(message.text) if message.type == "error" else None)
            page.on("pageerror", lambda error, into=problems: into.append(str(error)))
            page.on("request", lambda request, into=problems: into.append(f"went to {request.url}") if not request.url.startswith((ORIGIN, "blob:", "data:")) else None)
            page.goto(URL)
            page.wait_for_selector("html[data-ready]", state="attached")
            journey(page)
            wide = page.evaluate("document.documentElement.scrollWidth - innerWidth")
            assert wide <= 0, f"{wide} pixels too wide"
            assert not problems, problems
            print(f"ok  {name}: {journey.__name__}")
            page.close()
    browser.close()
