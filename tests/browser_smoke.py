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
    page.locator(".js-plotly-plot .scatterlayer .trace").first.wait_for()
    page.evaluate("document.fonts.ready")
    page.wait_for_function("document.querySelector('.building')?.naturalWidth > 0")
    assert page.evaluate("document.fonts.check('16px DM')")
    page.wait_for_timeout(550)
    page.screenshot(path="assets/overview.png")
    print("desktop", page.title())
    page.get_by_role("slider", name="Hour · IST").press("End")
    page.get_by_text("06:00 IST", exact=True).wait_for()
    page.get_by_role("radio", name="Baseline").click()
    page.wait_for_function(
        "document.querySelector('.overlay')?.alt.includes('Walls 99.1 watts')"
    )
    page.get_by_role("radio", name="Optimized").click()
    page.wait_for_function(
        "document.querySelector('.overlay')?.alt.includes('Walls 119.0 watts')"
    )
    page.get_by_text("Start Assessment", exact=True).click()
    page.get_by_text("Next · Building fabric", exact=True).click()
    page.get_by_text("Next · Night settings", exact=True).click()
    page.get_by_text("Run assessment", exact=True).click()
    page.get_by_text("Heat loss by component", exact=True).wait_for()
    page.get_by_text("Load Demo Scenario", exact=True).click()
    page.get_by_text("Overnight temperatures", exact=True).wait_for()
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
    page.wait_for_function("document.querySelector('.building')?.naturalWidth > 0")
    page.locator(".js-plotly-plot .scatterlayer .trace").first.wait_for()
    page.get_by_role("radio", name="Baseline").click()
    page.wait_for_timeout(600)
    page.get_by_role("radio", name="Optimized").click()
    page.wait_for_timeout(600)
    page.screenshot(path="mobile.local", type="png")
    page.get_by_text("Overnight temperatures", exact=True).scroll_into_view_if_needed()
    page.wait_for_timeout(600)
    page.screenshot(path="chart.local", type="png")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    browser.close()
