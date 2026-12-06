"""
Regenerates the README screenshots in docs/screenshots/ (dev tool, not needed to run the app).

    pip install playwright            # uses your installed Google Chrome, no browser download
    streamlit run app.py              # in another terminal
    python scripts/take_screenshots.py http://localhost:8501 docs/screenshots

Saves PNGs; the README uses JPEG copies (macOS: sips -s format jpeg in.png --out out.jpg).
"""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

URL = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8501"
OUT = Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)


def fresh(page):
    page.goto(URL)
    page.get_by_text("Pick a style. See every dollar.").wait_for(timeout=30000)
    page.wait_for_timeout(800)


def fill(page, amount, styles):
    box = page.get_by_test_id("stNumberInputField")
    box.fill(str(amount))
    box.press("Tab")
    for s in styles:
        page.locator('[data-testid="stButtonGroup"] button', has_text=s).click()
    page.get_by_role("button", name="Generate Portfolio").click()


def generated(page):
    page.get_by_text("Current value").first.wait_for(timeout=60000)
    page.wait_for_timeout(2500)
    page.mouse.move(5, 5)
    page.evaluate("document.activeElement && document.activeElement.blur()")
    page.wait_for_timeout(400)


def scroll_to(page, locator, offset=-24):
    locator.evaluate(f"(el) => {{ const sc = el.closest('[data-testid=\"stMain\"]') || document.scrollingElement;"
                     f" const y = el.getBoundingClientRect().top + sc.scrollTop + ({offset}); sc.scrollTo(0, y); }}")
    page.wait_for_timeout(700)


with sync_playwright() as p:
    browser = p.chromium.launch(channel="chrome", headless=True)
    page = browser.new_page(viewport={"width": 1440, "height": 960}, device_scale_factor=1.5)

    fresh(page)
    page.screenshot(path=OUT / "01-home.png")

    fill(page, 4999.99, ["Index"])
    page.get_by_text("Minimum investment is $5,000 USD.").wait_for()
    page.wait_for_timeout(500)
    page.screenshot(path=OUT / "02-validation.png", clip={"x": 0, "y": 0, "width": 1440, "height": 420})

    fresh(page)
    fill(page, 10000, ["Ethical", "Quality"])
    generated(page)
    page.screenshot(path=OUT / "03-portfolio.png")

    tabs = page.get_by_role("tab")
    scroll_to(page, tabs.first, offset=-16)
    page.screenshot(path=OUT / "04-picks.png")

    tabs.nth(1).click()
    page.wait_for_timeout(1500)
    scroll_to(page, tabs.first, offset=-16)
    page.screenshot(path=OUT / "05-split.png")

    tabs.nth(2).click()
    page.wait_for_timeout(1500)
    scroll_to(page, tabs.first, offset=-16)
    page.screenshot(path=OUT / "06-history.png")

    mobile = browser.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True)
    fresh(mobile)
    fill(mobile, 10000, ["Growth", "Value"])
    generated(mobile)
    scroll_to(mobile, mobile.get_by_text("Current value").first, offset=-80)
    mobile.screenshot(path=OUT / "07-mobile.png")

    browser.close()
print("saved", sorted(x.name for x in OUT.iterdir()))
