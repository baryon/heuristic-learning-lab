"""Optional local browser checks for the standalone timeline."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

page_file = Path(__file__).resolve().parents[2]/"docs/webots-z00.html"
with sync_playwright() as p:
    browser = p.chromium.launch()
    for width,height in ((1080,990),(390,844)):
        page = browser.new_page(viewport=dict(width=width,height=height))
        errors=[]
        page.on("pageerror",lambda err: errors.append(str(err)))
        page.route("http**://**", lambda route:route.abort())
        page.goto(page_file.as_uri())
        page.wait_for_function("Array.from(document.images).every(img=>img.complete&&img.naturalWidth===160)")
        if os.environ.get("SCREEN"):
            page.screenshot(path=f"{os.environ['SCREEN']}/{width}.png",full_page=True)
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        assert page.evaluate("runs[1].filter((r,i)=>r[0]!==runs[0][i][0]).length")==175
        for n,expected in [(1,"画面相同"),(172,"指令相同"),(190,"指令不同"),(192,"20 ms"),(234,"结束")]:
            page.locator(f"button[data-i='{n}']").click()
            assert expected in page.locator("#note").inner_text()
        page.locator("#play").click()
        page.wait_for_function("Number(document.querySelector('#frame').value)<10")
        page.locator("#play").click()
        assert not errors,errors
        page.close()
        print(width,"OK")
    browser.close()
