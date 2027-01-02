"""Optional offline interaction checks for the complete T48 trajectory map."""
from pathlib import Path
import os
from playwright.sync_api import sync_playwright


with sync_playwright() as p:
    browser=p.chromium.launch()
    for w in (1060,390):
        page=browser.new_page(viewport=dict(width=w,height=940))
        errors=[]
        page.on("pageerror",lambda e:errors.append(str(e)))
        page.route("http**://**",lambda route:route.abort())
        page.goto((Path(__file__).resolve().parents[2]/"docs/oneshot.html").as_uri())
        assert not errors,errors
        n=page.evaluate("data.length")
        assert n==80
        if os.environ.get("SCREEN"):
            page.screenshot(path=os.environ["SCREEN"]+f"/t48-{w}.png",full_page=True)
        checks=page.evaluate("""()=>{
            let visits=0,plans=0,cards=0;
            for(let i=0;i<data.length;i++){
                choose.selectedIndex=i;choose.dispatchEvent(new Event("change"));
                const fits=()=>document.documentElement.scrollWidth<=innerWidth;
                if(!fits())throw new Error('overflow '+entry.id);
                if(el("tracks").children.length!==(entry.neighbor?3:2))throw new Error('tracks');
                for(const b of document.querySelectorAll('#grid button')){
                    b.click();
                    if(!b.classList.contains('active')||+bar.value!==trial.t
                       ||!el('outcome').textContent.includes(trial.won?'成功':'失败')
                       ||trial.actions[trial.t]!==trial.u)throw new Error('branch');
                    visits++;
                }
                for(const b of document.querySelectorAll('#cards button:not(:disabled)')){
                    b.click();
                    const v=entry.picks[b.dataset.arm];
                    if(v.t!==trial.t||v.u!==trial.u||v.won!==trial.won)throw new Error('pick');
                    cards++;
                }
                if(entry.plan){
                    el('plan').click();
                    if(trial!==entry.plan||!trial.won||+bar.value!==entry.edits[0][0]||!fits())
                       throw new Error('plan '+entry.id);
                    plans++;
                }
                bar.value=0;display();el("ahead").click();
                if(+bar.value!==1)throw new Error('steps');
                bar.value=bar.max;bar.dispatchEvent(new Event('input'));
                if(!el('ahead').disabled)throw new Error('final');
            }
            const groups=[];
            for(const o of el("filter").options){
                el("filter").value=o.value;options();
                groups.push(choose.length);
                if(choose.length>1){
                    el("next").click();el("prev").click();
                    if(choose.selectedIndex!==0)throw new Error("navigation");
                }
            }
            return [visits,plans,cards,groups];
        }""")
        assert checks[:2]==[994,40] and checks[3][:4]==[80,34,6,40]
        assert checks[3][-1]==23 and min(checks[3])>0
        assert not errors,errors
        print(w,n,checks,"OK")
        page.close()
    browser.close()
