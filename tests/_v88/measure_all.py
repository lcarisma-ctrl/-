import os, sys, json
from playwright.sync_api import sync_playwright

ROOT = sys.argv[1]
URL = "file://" + ROOT + "/index.html?auth=demo"
OUT = sys.argv[2]
JS = "() => { const s=document.querySelector('.screen.is-active'); return s? [s.id, s.scrollHeight, s.scrollWidth]:null; }"

def snap(pg, label, out, vw):
    out.append((vw, label, pg.evaluate(JS)))

with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files"])
    res = []
    for vw, vh in ((390, 844), (1280, 900)):
        ctx = b.new_context(viewport={"width": vw, "height": vh}, is_mobile=vw < 500, has_touch=vw < 500, locale="ko-KR")
        pg = ctx.new_page()
        pg.goto(URL); pg.wait_for_function("window.__ttokttokBooted===true")
        pg.evaluate("""() => { const g=document.getElementById('entryGate'); g.classList.add('is-open');
          document.querySelector('#gateRoles [data-login="customer"]')?.click(); }""")
        pg.wait_for_timeout(1200)
        for tab in ("home", "teachers", "booking", "journal", "mypage"):
            pg.evaluate("(t)=>{const b=document.querySelector('.tabbar[data-mode=customer] .tabbtn[data-tab=\"'+t+'\"]'); if(b) b.click();}", tab)
            pg.wait_for_timeout(700)
            snap(pg, tab, res, vw)
        pg.evaluate("() => document.querySelector('#rolePill')?.click()"); pg.wait_for_timeout(300)
        pg.evaluate("() => document.querySelector('#roleSheet [data-role-switch=\"therapist\"]')?.click()"); pg.wait_for_timeout(1000)
        for tab in ("tp-home", "tp-schedule", "tp-journal", "tp-settle", "tp-mypage"):
            pg.evaluate("(t)=>{const b=document.querySelector('.tabbtn[data-tab=\"'+t+'\"]'); if(b) b.click();}", tab)
            pg.wait_for_timeout(700)
            snap(pg, tab, res, vw)
        pg.evaluate("() => document.querySelector('#rolePill')?.click()"); pg.wait_for_timeout(300)
        pg.evaluate("() => document.querySelector('#roleSheet [data-role-switch=\"admin\"]')?.click()"); pg.wait_for_timeout(1500)
        snap(pg, "admin", res, vw)
        ctx.close()
    b.close()
json.dump(res, open(OUT, "w"), ensure_ascii=False, indent=0)
for r in res:
    print(r)
