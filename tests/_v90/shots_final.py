import os
from playwright.sync_api import sync_playwright
ROOT = "/workspace/work/ttokttok-v80"
URL = "file://" + ROOT + "/index.html?auth=demo&intro=0&skipTutorial=1"
OUT = os.path.join(ROOT, "downloads/ttokttok-v90")
os.makedirs(OUT, exist_ok=True)

with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    for vw, vh in ((390, 844), (1280, 900)):
        tag = "390" if vw < 500 else "1280"
        ctx = b.new_context(viewport={"width": vw, "height": vh}, is_mobile=vw < 500, has_touch=vw < 500,
                            locale="ko-KR", device_scale_factor=2 if vw < 500 else 1)
        pg = ctx.new_page()
        pg.goto(URL)
        pg.wait_for_function("window.__ttokttokBooted===true")
        pg.wait_for_timeout(400)
        if pg.evaluate("() => { const g=document.getElementById('entryGate'); return !!g && g.classList.contains('is-open'); }"):
            pg.evaluate("""() => { const b=document.querySelector('#gateRoles [data-login="customer"]'); if(b) b.click(); }""")
            pg.wait_for_timeout(1500)
        pg.eval_on_selector('.tabbar[data-mode=customer] .tabbtn[data-tab="teachers"]', "el => el.click()")
        pg.wait_for_timeout(900)
        pg.screenshot(path=os.path.join(OUT, "v90-%s-teachers-top.png" % tag))
        pg.query_selector("#teacherPick88").screenshot(path=os.path.join(OUT, "v90-%s-pick-rail.png" % tag))
        pg.query_selector("#teacherList").screenshot(path=os.path.join(OUT, "v90-%s-teacher-list.png" % tag))
        pg.eval_on_selector('#teacherList [data-teacher-open]', "el => el.click()")
        pg.wait_for_timeout(800)
        pg.screenshot(path=os.path.join(OUT, "v90-%s-teacher-sheet.png" % tag))
        pg.evaluate("() => { const b=document.querySelector('#teacherSheetBody #teacherTrust90'); if (b) b.scrollIntoView({block:'center'}); }")
        pg.wait_for_timeout(300)
        pg.screenshot(path=os.path.join(OUT, "v90-%s-trust-block.png" % tag))
        pg.evaluate("() => { const b = document.querySelector('#teacherSheet [data-sheet-close]'); if (b) b.click(); }")
        pg.wait_for_timeout(300)
        # 목록 더 보기 (8명) — 신뢰 줄이 모두 붙은 모습
        pg.eval_on_selector("#teacherMore88", "el => el.click()")
        pg.wait_for_timeout(400)
        pg.query_selector("#teacherList").screenshot(path=os.path.join(OUT, "v90-%s-teacher-list-all.png" % tag))
        print(tag, "captured", pg.evaluate("() => document.querySelectorAll('#teacherList .t-trust90').length"))
        ctx.close()
    b.close()
print("saved to", OUT)
