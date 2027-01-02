"""Optional offline browser smoke test. Install Playwright and Chromium separately."""
from pathlib import Path
import os
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch()
    for width in (1060, 390):
        page = browser.new_page(viewport=dict(width=width, height=940))
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.route("http**://**", lambda route: route.abort())
        page.goto((Path(__file__).resolve().parents[2]/"docs/divergence.html").as_uri())
        total = page.evaluate("data.length")
        assert total > 0
        for i in range(total):
            page.select_option("#choose", str(i))
            assert page.evaluate("+bar.value===r.loss && document.querySelectorAll('article').length===3")
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            page.evaluate("document.getElementById('toFirst').click()")
            assert page.evaluate("+bar.value===(r.first??r.loss)")
            page.evaluate("document.querySelector('.cell').click()")
            assert page.evaluate("+bar.value===0")
            page.evaluate("document.getElementById('next').click()")
            assert page.evaluate("+bar.value===1")
            page.evaluate("document.getElementById('toLoss').click()")
            assert page.evaluate("+bar.value===r.loss")
            if os.environ.get("SCREEN") and i == 0:
                page.screenshot(path=os.environ["SCREEN"]+f"/t46-{width}.png", full_page=True)
        assert not errors, errors
        print(width, total, "OK")
        page.close()
    browser.close()
