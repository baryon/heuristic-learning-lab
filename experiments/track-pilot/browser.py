"""Exercise every local paired camera timeline offline at two widths."""
from playwright.sync_api import sync_playwright
from pathlib import Path
import os

with sync_playwright() as p:
    browser=p.chromium.launch()
    for w in (1060,390):
        page=browser.new_page(viewport=dict(width=w,height=940))
        errors=[]
        page.on("pageerror",lambda e:errors.append(str(e)))
        page.route("http**://**",lambda route:route.abort())
        page.goto((Path(__file__).resolve().parents[2]/"docs/webots-pilot.html").as_uri())
        for i in range(page.evaluate("pairs.length")):
            page.select_option("#choose",str(i))
            page.wait_for_function("imgs.every(im=>im.complete&&im.naturalWidth===1600)")
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            for btn in page.locator("#jump button").all():
                btn.click()
                assert page.evaluate("el('im1').getContext('2d').getImageData(12,12,1,1).data[3]===255")
            assert page.evaluate("+bar.value===p.b.rows.length-1")
            if os.environ.get("SCREEN"):
                page.screenshot(path=os.environ["SCREEN"]+f"/pilot-{w}.png",full_page=True)
            page.locator("#jump button").first.click()
            page.locator("#play").click()
            page.wait_for_function("+bar.value>=1")
            page.locator("#play").click()
        assert not errors,errors
        page.close()
        print(w,"OK")
    browser.close()
