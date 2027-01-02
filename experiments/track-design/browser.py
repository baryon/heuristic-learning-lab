"""Optional browser test. No external requests."""
from playwright.sync_api import sync_playwright
from pathlib import Path
import os

with sync_playwright() as pw:
    browser=pw.chromium.launch()
    for w in (1100,390):
        page=browser.new_page(viewport={"width":w,"height":920})
        errors=[]
        page.on("pageerror",lambda e:errors.append(str(e)))
        page.route("http**://**",lambda route:route.abort())
        page.goto((Path(__file__).resolve().parents[2]/"docs/webots-tracks.html").as_uri())
        page.wait_for_function("image.complete && image.naturalWidth===1600")
        page.locator("#peak").click()
        assert page.locator("#frame").input_value()=="144"
        if os.environ.get("SCREEN"):
            page.screenshot(path=os.environ["SCREEN"]+f"/tracks-{w}.png",full_page=True)
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        for k in page.evaluate("Object.keys(scenes)"):
            page.select_option("#route",k)
            for button in ("#w","#c"):
                page.locator(button).click()
                page.wait_for_function("image.complete && image.naturalWidth===1600")
                page.locator("#peak").click()
                assert page.evaluate("image.naturalHeight>=120*r.frames.length/10")
                assert page.evaluate("el('cam').getContext('2d').getImageData(80,60,1,1).data[3]===255")
        page.locator("#play").click()
        page.wait_for_timeout(230)
        page.locator("#play").click()
        assert not errors,errors
        page.close()
        print(w,"OK")
    browser.close()
