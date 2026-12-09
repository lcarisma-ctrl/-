import os, sys
from playwright.sync_api import sync_playwright
ROOT = "/workspace/work/ttokttok-v80"
URL = "file://" + ROOT + "/index.html?auth=demo&intro=0&skipTutorial=1"
OUT = os.path.join(ROOT, "downloads/ttokttok-v91")
TAG = sys.argv[1] if len(sys.argv) > 1 else "v91"
os.makedirs(OUT, exist_ok=True)

def login(pg, role):
    pg.goto(URL)
    pg.wait_for_function("window.__ttokttokBooted===true")
    pg.wait_for_timeout(500)
    if pg.evaluate("() => { const g=document.getElementById('entryGate'); return !!g && g.classList.contains('is-open'); }"):
        pg.evaluate("(r) => { const b=document.querySelector('#gateRoles [data-login=\"'+r+'\"]'); if(b) b.click(); }", role)
        pg.wait_for_timeout(1600)

with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    for vw, vh in ((390, 844), (1280, 900)):
        t = "390" if vw < 500 else "1280"
        def ctxnew():
            return b.new_context(viewport={"width": vw, "height": vh}, is_mobile=vw < 500, has_touch=vw < 500,
                                 locale="ko-KR", device_scale_factor=2 if vw < 500 else 1)
        # teacher
        ctx = ctxnew(); pg = ctx.new_page(); login(pg, "therapist")
        pg.screenshot(path=f"{OUT}/{TAG}-teacher-{t}-home.png")
        print(t, "tp home H", pg.evaluate("() => document.getElementById('screen-tp-home').scrollHeight"))
        pg.evaluate("() => { const b=document.querySelector('[data-tab=\"tp-schedule\"]'); if(b) b.click(); }")
        pg.wait_for_timeout(600)
        pg.screenshot(path=f"{OUT}/{TAG}-teacher-{t}-schedule.png")
        print(t, "tp schedH", pg.evaluate("() => document.getElementById('screen-tp-schedule').scrollHeight"))
        pg.evaluate("() => { const b=document.querySelector('.tabbar[data-mode=therapist] [data-tab=\"tp-journal\"]'); if(b) b.click(); }")
        pg.wait_for_timeout(600)
        pg.evaluate("() => { const c=document.getElementById('tpQuickCard'); if(c) c.scrollIntoView({block:'start'}); }")
        pg.wait_for_timeout(300)
        pg.screenshot(path=f"{OUT}/{TAG}-teacher-{t}-journal.png")
        pg.evaluate("() => { const b=document.querySelector('#qlPainChips [data-ql-pain=\"3\"]'); if(b) b.click(); }")
        pg.wait_for_timeout(400)
        pg.screenshot(path=f"{OUT}/{TAG}-teacher-{t}-journal-picked.png")
        pg.evaluate("() => { const b=document.querySelector('.tabbar[data-mode=therapist] [data-tab=\"tp-mypage\"]'); if(b) b.click(); }")
        pg.wait_for_timeout(500)
        pg.evaluate("() => { const b=document.querySelector('[data-s88=\"tpmypage:schedule\"]'); if(b) b.click(); }")
        pg.wait_for_timeout(400)
        pg.evaluate("() => { const el=document.getElementById('tpRegularSec'); if(el) el.scrollIntoView({block:'start'}); }")
        pg.wait_for_timeout(300)
        pg.screenshot(path=f"{OUT}/{TAG}-teacher-{t}-regular.png")
        pg.evaluate("""() => { const el=document.getElementById('schExcDate'); if(!el) return;
            const b=el.getBoundingClientRect(); window.__excBox={w:Math.round(b.width),h:Math.round(b.height)};
            const btn=document.querySelector('[data-sch-exc-add]'); const rb=btn?btn.getBoundingClientRect():null;
            window.__excBtn={w:rb?Math.round(rb.width):0,h:rb?Math.round(rb.height):0}; }""")
        print(t, "exc input", pg.evaluate("() => [window.__excBox, window.__excBtn]"))
        ctx.close()
        # admin
        ctx = ctxnew(); pg = ctx.new_page(); login(pg, "admin")
        pg.screenshot(path=f"{OUT}/{TAG}-admin-{t}-today.png")
        print(t, "admin H", pg.evaluate("() => document.getElementById('screen-admin').scrollHeight"),
              "grid", pg.evaluate("() => { const g=document.querySelector('#screen-admin .tt46-cols'); return g?getComputedStyle(g).gridTemplateColumns:'-'; }"))
        for tab in ("cs","sched","settle"):
            pg.evaluate("(tab) => { const b=document.querySelector('#adminSeg88 [data-s88=\"admin:'+tab+'\"]'); if(b) b.click(); }", tab)
            pg.wait_for_timeout(450)
            pg.screenshot(path=f"{OUT}/{TAG}-admin-{t}-{tab}.png")
        ctx.close()
        # customer (biz footer check)
        ctx = ctxnew(); pg = ctx.new_page()
        pg.goto(URL); pg.wait_for_function("window.__ttokttokBooted===true"); pg.wait_for_timeout(700)
        pg.screenshot(path=f"{OUT}/{TAG}-gate-{t}.png")
        try:
            pg.evaluate("() => { const el=document.getElementById('gateBizInfo'); if(el) el.scrollIntoView({block:'center'}); }")
            pg.wait_for_timeout(200)
            pg.query_selector('#gateBizInfo').screenshot(path=f"{OUT}/{TAG}-gate-{t}-biz.png")
        except Exception as e: print("biz shot", e)
        ctx.close()
    b.close()
print("saved", OUT)
