import os, sys
from playwright.sync_api import sync_playwright
ROOT = "/workspace/work/ttokttok-v80"
URL = "file://" + ROOT + "/index.html?auth=demo&intro=0&skipTutorial=1"
OUT = os.path.join(ROOT, "downloads/ttokttok-v91")
TAG = sys.argv[1] if len(sys.argv) > 1 else "before"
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
        ctx = b.new_context(viewport={"width": vw, "height": vh}, is_mobile=vw < 500, has_touch=vw < 500,
                            locale="ko-KR", device_scale_factor=2 if vw < 500 else 1)
        pg = ctx.new_page()
        # admin
        login(pg, "admin")
        pg.screenshot(path=f"{OUT}/{TAG}-admin-{t}-today.png", full_page=True)
        for tab in ("cs", "sched"):
            try:
                pg.eval_on_selector(f'[data-s88="admin:{tab}"]', "el=>el.click()")
                pg.wait_for_timeout(400)
                pg.screenshot(path=f"{OUT}/{TAG}-admin-{t}-{tab}.png", full_page=True)
            except Exception as e:
                print("tab", tab, e)
        print(t, "admin scrollH", pg.evaluate("() => { const s=document.getElementById('screen-admin'); return [s.scrollHeight, s.clientHeight, s.scrollWidth, s.clientWidth]; }"))
        ctx.close()
        ctx = b.new_context(viewport={"width": vw, "height": vh}, is_mobile=vw < 500, has_touch=vw < 500,
                            locale="ko-KR", device_scale_factor=2 if vw < 500 else 1)
        pg = ctx.new_page()
        login(pg, "therapist")
        pg.screenshot(path=f"{OUT}/{TAG}-teacher-{t}-home.png", full_page=True)
        print(t, "tp home scrollH", pg.evaluate("() => { const s=document.getElementById('screen-tp-home'); return [s.scrollHeight, s.clientHeight]; }"))
        try:
            pg.eval_on_selector('.tabbar[data-mode=therapist] .tabbtn[data-tab="tp-schedule"]', "el=>el.click()")
        except Exception as e:
            print("tabbar", e)
            pg.evaluate("() => { const b=document.querySelector('[data-tab=\"tp-schedule\"]'); if (b) b.click(); }")
        pg.wait_for_timeout(600)
        pg.screenshot(path=f"{OUT}/{TAG}-teacher-{t}-schedule.png", full_page=True)
        print(t, "tp sched scrollH", pg.evaluate("() => { const s=document.getElementById('screen-tp-schedule'); return [s.scrollHeight, s.clientHeight]; }"))
        ctx.close()
    b.close()
print("saved", OUT)
