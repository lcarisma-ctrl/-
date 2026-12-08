import os, json, sys
from playwright.sync_api import sync_playwright
ROOT = "/workspace/work/ttokttok-v80"
URL = "file://" + os.path.join(ROOT, "index.html") + "?auth=demo"

JS = """() => {
  const out = [];
  document.querySelectorAll('.screen').forEach(s => {
    if (!s.classList.contains('is-active')) return;
    out.push({id: s.id, h: s.scrollHeight, vh: window.innerHeight, w: s.scrollWidth});
  });
  return {screens: out, doc: document.documentElement.scrollHeight};
}"""

with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox","--allow-file-access-from-files"])
    for vw, vh in ((390,844),(1280,900)):
        ctx = b.new_context(viewport={"width":vw,"height":vh}, device_scale_factor=1, is_mobile=(vw<500), has_touch=(vw<500), locale="ko-KR")
        pg = ctx.new_page()
        pg.goto(URL); pg.wait_for_function("window.__ttokttokBooted === true", timeout=8000)
        pg.evaluate("""() => { const g=document.getElementById('entryGate'); g.classList.add('is-open');
          const b=document.querySelector('#gateRoles [data-login=\\"customer\\"]'); if(b) b.click(); }""")
        pg.wait_for_timeout(700)
        print(vw, "customer", pg.evaluate(JS))
        for tab in ("teachers","booking","journal","mypage"):
            pg.evaluate("(t)=>{const b=document.querySelector('.tabbar[data-mode=customer] .tabbtn[data-tab='+'\"'+t+'\"'+']'); if(b) b.click();}", tab)
            pg.wait_for_timeout(500)
            print(vw, tab, pg.evaluate(JS))
        # therapist
        pg.evaluate("() => { const p=document.querySelector('#rolePill'); if(p) p.click(); }"); pg.wait_for_timeout(300)
        pg.evaluate("() => { const b=document.querySelector('#roleSheet [data-role-switch=\\'therapist\\']'); if(b) b.click(); }"); pg.wait_for_timeout(700)
        for tab in ("tp-home","tp-schedule","tp-journal","tp-settle","tp-mypage"):
            pg.evaluate("(t)=>{const b=document.querySelector('.tabbtn[data-tab='+'\"'+t+'\"'+']'); if(b) b.click();}", tab)
            pg.wait_for_timeout(500)
            print(vw, tab, pg.evaluate(JS))
        # admin
        pg.evaluate("() => { const p=document.querySelector('#rolePill'); if(p) p.click(); }"); pg.wait_for_timeout(300)
        pg.evaluate("() => { const b=document.querySelector('#roleSheet [data-role-switch=\\'admin\\']'); if(b) b.click(); }"); pg.wait_for_timeout(900)
        print(vw, "admin", pg.evaluate(JS))
        ctx.close()
    b.close()
