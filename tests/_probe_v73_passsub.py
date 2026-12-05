import os
LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB
from playwright.sync_api import sync_playwright
ROOT="/workspace/work/ttokttok-v73"
URL="file://"+ROOT+"/index.html?auth=demo&intro=0&skipTutorial=1"
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-sandbox","--allow-file-access-from-files","--font-render-hinting=none"])
    for w,h in ((320,568),(390,844),(1280,900)):
        for ts in ("md","xl"):
            ctx=b.new_context(viewport={"width":w,"height":h},device_scale_factor=2 if w<1000 else 1,is_mobile=w<1000,has_touch=w<1000,locale="ko-KR")
            ctx.add_init_script("try{localStorage.setItem('ttokttok_theme_v1','light');localStorage.setItem('ttokttok_textsize_v1','%s');localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}"%ts)
            pg=ctx.new_page(); pg.goto(URL); pg.wait_for_function("window.__ttokttokBooted === true",timeout=25000); pg.wait_for_timeout(200)
            pg.eval_on_selector('[data-login="customer"]',"el=>el.click()"); pg.wait_for_timeout(2000)
            pg.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="booking"]',"el=>el.click()"); pg.wait_for_timeout(600)
            pg.eval_on_selector('#provinceQuick [data-prov="서울"]',"el=>el.click()"); pg.wait_for_timeout(150)
            pg.select_option("#bookDistrict","강남구"); pg.fill("#bookAddress","대치동 123-4, 101동 1203호")
            pg.eval_on_selector('#bookSyms [data-val="뇌졸중·편마비"]',"el=>el.click()")
            pg.eval_on_selector('[data-next="1"]',"el=>el.click()"); pg.wait_for_timeout(500)
            pg.eval_on_selector("#bookDates .date-chip","el=>el.click()"); pg.wait_for_timeout(150)
            pg.eval_on_selector("#bookSlots .slot:not([disabled])","el=>el.click()")
            pg.eval_on_selector('[data-next="2"]',"el=>el.click()"); pg.wait_for_timeout(600)
            print(w,ts,pg.evaluate("""()=>[...document.querySelectorAll('#passList .pass')].map(el=>{
              const sub=el.querySelector('.pass-sub');
              const r=document.createRange(); r.selectNodeContents(sub);
              const rs=[...r.getClientRects()].filter(x=>x.width>0.5);
              const lines=[...new Set(rs.map(x=>Math.round(x.top)))].length;
              const firsts=rs.map(x=>Math.round(x.left));
              return {id:el.getAttribute('data-pass'), lines, lefts:firsts.slice(0,6), h: Math.round(sub.getBoundingClientRect().height)};
            })"""))
            ctx.close()
    b.close()
