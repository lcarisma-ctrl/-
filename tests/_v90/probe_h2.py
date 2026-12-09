import os, json
from playwright.sync_api import sync_playwright
ROOT="/workspace/work/ttokttok-v80"
URL="file://"+ROOT+"/index.html?auth=demo&intro=0&skipTutorial=1"
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-sandbox","--allow-file-access-from-files","--font-render-hinting=none"])
    for w in (375, 320, 390):
        for sc in ("lg","xl"):
            ctx=b.new_context(viewport={"width":w,"height":900}, is_mobile=w<500, has_touch=w<500, locale="ko-KR")
            ctx.add_init_script("try{localStorage.setItem('ttokttok_textsize_v1', '%s')}catch(e){}" % sc)
            pg=ctx.new_page(); pg.goto(URL); pg.wait_for_function("window.__ttokttokBooted===true"); pg.wait_for_timeout(320)
            if pg.evaluate("() => { const g=document.getElementById('entryGate'); return !!g && g.classList.contains('is-open'); }"):
                pg.evaluate("""() => { const b=document.querySelector('#gateRoles [data-login="customer"]'); if(b) b.click(); }""")
                pg.wait_for_timeout(1400)
            pg.eval_on_selector('.tabbar[data-mode=customer] .tabbtn[data-tab="teachers"]', "el => el.click()")
            pg.wait_for_timeout(900)
            print(w, sc, pg.evaluate("""() => {
              const cs=[...document.querySelectorAll('#teacherList .teacher')].filter(c=>c.getBoundingClientRect().height>0);
              const hs=cs.map(c=>Math.round(c.getBoundingClientRect().height));
              return {n:hs.length, hs:hs, avg: hs.length? Math.round(hs.reduce((a,b)=>a+b,0)/hs.length):0,
                      est: window.__ttSkeleton ? window.__ttSkeleton.state().estimate : null,
                      ts: document.documentElement.getAttribute('data-textsize')};
            }"""))
            ctx.close()
    b.close()
