"""Optional offline Chromium check on all 192 scenes at two display widths."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright


with sync_playwright() as p:
    browser=p.chromium.launch()
    for width in (1080,390):
        page=browser.new_page(viewport=dict(width=width,height=1020))
        errors=[]
        page.on("pageerror",lambda e:errors.append(str(e)))
        page.route("http**://**",lambda route:route.abort())
        page.goto((Path(__file__).resolve().parents[2]/"docs/refit.html").as_uri())
        assert not errors,errors
        if os.environ.get("SCREEN"):
            page.screenshot(path=os.environ["SCREEN"]+f"/t49-{width}.png",full_page=True)
        results=page.evaluate("""()=>{
            if(data.length!==192)throw new Error('size');
            let steps=0,clicks=0;
            for(let i=0;i<data.length;i++){
                choose.selectedIndex=i;
                choose.dispatchEvent(new Event('change'));
                if(entry!==data[i]||document.querySelectorAll('article').length!==6)
                    throw new Error('pairing');
                if(document.documentElement.scrollWidth>innerWidth)throw new Error(entry.p);
                for(let t=0;t<=entry.limit;t++){
                    bar.value=t;bar.dispatchEvent(new Event('input'));
                    const cards=document.querySelectorAll('article');
                    cards.forEach((card,n)=>{
                        const r=entry.units[arms[n%3]].pair[Math.floor(n/3)];
                        const btn=card.querySelector('button.now');
                        if(t<r.actions.length){
                            if(!btn||+btn.textContent!==r.actions[t]||
                               !card.textContent.includes(r.reasons[t]))throw new Error('action');
                        }else if(btn||!card.textContent.includes('已结束'))throw new Error('end');
                        if(!card.textContent.includes(r.states[Math.min(t,r.actions.length)]))
                            throw new Error('state');
                    });
                    steps++;
                }
                document.querySelector("article button").click();clicks++;
                if(+bar.value!==0||!el('back').disabled)throw new Error('rewind');
                el("ahead").click();if(+bar.value!==1)throw new Error('nav');
            }
            let sizes=[];
            for(const opt of el("filter").options){
                el("filter").value=opt.value;filter();sizes.push(choose.length);
                if(!choose.length)throw new Error('empty');
                if(choose.length>1){
                    el("next").click();el("prev").click();
                    if(choose.selectedIndex!==0)throw new Error('next');
                }
            }
            return [steps,clicks,sizes];
        }""")
        assert not errors and results[:2]==[1600,192],(errors,results)
        print(width,"OK",results)
        page.close()
    browser.close()
