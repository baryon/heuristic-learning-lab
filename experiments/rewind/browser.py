"""Optional offline browser check of every trial and every selectable action."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser=p.chromium.launch()
    for w in (1060,390):
        page=browser.new_page(viewport=dict(width=w,height=940))
        errors=[]
        page.on("pageerror",lambda e:errors.append(str(e)))
        page.route("http**://**",lambda route:route.abort())
        page.goto((Path(__file__).resolve().parents[2]/"docs/rewind.html").as_uri())
        assert not errors,errors
        n=page.evaluate("data.length")
        assert n>0
        buttons=0
        for i in range(n):
            page.select_option("#choose",str(i))
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            assert page.evaluate("document.querySelectorAll('article').length===2")
            clicks=page.evaluate("""()=>{
                const choices=document.querySelectorAll('#grid button');
                for (let btn of choices) {
                     btn.click();
                     if(!btn.classList.contains('active')||+bar.value!==trial.t
                        ||!document.getElementById('outcome').textContent.includes(trial.won?'成功':'失败')
                        ||trial.actions[trial.t]!==trial.u)throw new Error('incorrect selection');
                }
                if(entry.plan){
                    document.getElementById('plan').click();
                    if(!trial.full||!trial.won||+bar.value!==entry.loss)throw new Error('invalid plan');
                    choices[0].click();
                }
                bar.value=0;display();
                document.getElementById('next').click();
                if (+bar.value!==1)throw new Error('navigation failed');
                return choices.length;
            }""")
            assert clicks==page.evaluate("entry.branches.length")
            buttons+=clicks
            if i==0 and os.environ.get("SCREEN"):
                page.screenshot(path=os.environ["SCREEN"]+f"/t47-{w}.png",full_page=True)
        assert not errors,errors
        print(w,n,buttons,"OK")
        page.close()
    browser.close()
