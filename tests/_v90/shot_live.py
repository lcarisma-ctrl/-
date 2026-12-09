import os
from playwright.sync_api import sync_playwright
OUT = "/workspace/work/ttokttok-v80/downloads/ttokttok-v90"
with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox"])
    for w,h,tag in ((390,844,"390"),(1280,900,"1280")):
        ctx = b.new_context(viewport={"width": w, "height": h}, is_mobile=w<500, has_touch=w<500, locale="ko-KR", device_scale_factor=2 if w<500 else 1)
        pg = ctx.new_page()
        errs=[]
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto("https://lcarisma-ctrl.github.io/-/?v=90", wait_until="domcontentloaded", timeout=60000)
        pg.wait_for_function("window.__ttokttokBooted===true", timeout=60000)
        pg.wait_for_timeout(600)
        if pg.evaluate("() => { const g=document.getElementById('entryGate'); return !!g && g.classList.contains('is-open'); }"):
            pg.evaluate("""() => { const b=document.querySelector('#gateRoles [data-login="customer"]'); if(b) b.click(); }""")
            pg.wait_for_timeout(1600)
        pg.eval_on_selector('.tabbar[data-mode=customer] .tabbtn[data-tab="teachers"]', "el => el.click()")
        pg.wait_for_timeout(1200)
        pg.screenshot(path=os.path.join(OUT, "live-%s-teachers.png" % tag))
        pg.eval_on_selector('#teacherList [data-teacher-open]', "el => el.click()")
        pg.wait_for_timeout(900)
        pg.screenshot(path=os.path.join(OUT, "live-%s-teacher-sheet.png" % tag))
        print(tag, pg.evaluate("""() => ({ver: document.querySelector('meta[name=app-version]').content,
          trust: document.querySelectorAll('#teacherList .t-trust90').length,
          chips: document.querySelectorAll('#teacherTrust90 .t90-chip').length,
          how: (document.getElementById('teacherTrustHow90')||{}).innerText ? document.getElementById('teacherTrustHow90').innerText.length : 0})"""), "errs", errs[:2])
        ctx.close()
    b.close()
