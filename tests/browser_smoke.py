"""Optional browser QA against a local instance on port 8501."""

from pathlib import Path
from tempfile import TemporaryDirectory

from playwright.sync_api import sync_playwright

with sync_playwright() as p, TemporaryDirectory() as tmp:
    browser = p.chromium.launch(channel="msedge", headless=True)
    page = browser.new_page(viewport={"width": 1440, "height": 1000})
    page.set_default_timeout(15000)
    page.goto("http://127.0.0.1:8501")
    page.get_by_text("Overnight temperatures", exact=True).wait_for()
    page.wait_for_timeout(1500)
    page.screenshot(path="assets/overview.png")
    print("desktop", page.title())
    page.get_by_text("Reports", exact=True).click()
    for ext in ["CSV", "HTML"]:
        with page.expect_download() as dl:
            page.get_by_text("Download " + ext, exact=False).first.click()
        path = Path(tmp) / dl.value.suggested_filename
        dl.value.save_as(path)
        assert "Thermal curtains" in path.read_text(encoding="utf-8-sig")
        print(ext, path.stat().st_size)
    page = browser.new_page(viewport={"width": 390, "height": 844}, is_mobile=True)
    page.goto("http://127.0.0.1:8501")
    page.get_by_text("Overnight temperatures", exact=True).wait_for()
    page.set_viewport_size({"width": 390, "height": 844})
    page.wait_for_timeout(1200)
    page.screenshot(path="mobile.local", type="png")
    page.get_by_text("Overnight temperatures", exact=True).scroll_into_view_if_needed()
    page.wait_for_timeout(600)
    page.screenshot(path="chart.local", type="png")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    browser.close()
