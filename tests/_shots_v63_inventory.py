#!/usr/bin/env python3
"""v63 작업 전 화면 인벤토리 — 앱 전체 화면을 한 번에 찍어 본다(수정 전/후 비교용).

실행: python3 tests/_shots_v63_inventory.py [prefix]
결과: preview/<prefix>_<screen>.png
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB

from playwright.sync_api import sync_playwright  # noqa: E402

URL = "file://" + os.path.join(ROOT, "index.html") + "?auth=demo&intro=0&skipTutorial=1"
URL_LIVE = "file://" + os.path.join(ROOT, "index.html") + "?intro=0&skipTutorial=1"
SHOT = os.path.join(ROOT, "preview")
P = sys.argv[1] if len(sys.argv) > 1 else "inv63"


def main():
    os.makedirs(SHOT, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                  is_mobile=True, has_touch=True, locale="ko-KR")
        ctx.add_init_script("try{localStorage.setItem('ttokttok_theme_v1','light');"
                            "localStorage.setItem('ttokttok_textsize_v1','md');"
                            "localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}")
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))

        def snap(name, full=False):
            pg.screenshot(path=os.path.join(SHOT, "%s_%s.png" % (P, name)), full_page=full)
            print("  ·", name)

        # 시작 화면·로그인/가입 시트 — 문자 인증 경로(데모 아님)
        pg.goto(URL_LIVE)
        pg.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
        pg.wait_for_timeout(400)
        snap("gate")
        print("  gate fit:", pg.evaluate("() => { const g = document.getElementById('entryGate'); return g.scrollHeight + '/' + g.clientHeight; }"))
        pg.evaluate("document.querySelector('#gateCta').click()")
        pg.wait_for_timeout(450)
        snap("sheet_signup")
        pg.evaluate("document.querySelector('#gateSheet [data-gate-close]').click()")
        pg.wait_for_timeout(350)
        pg.evaluate("document.querySelector('#gateSignupLink').click()")
        pg.wait_for_timeout(420)
        snap("sheet_login")
        pg.evaluate("document.querySelector('#gateSheet [data-gate-close]').click()")
        pg.wait_for_timeout(320)

        # 앱 화면 — 시연(데모) 로그인
        pg.goto(URL)
        pg.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
        pg.wait_for_timeout(400)
        pg.evaluate("document.querySelector('#gateCta').click()")
        pg.wait_for_timeout(400)
        pg.evaluate("document.querySelector('[data-login=\"customer\"]').click()")
        pg.wait_for_timeout(900)

        for tab in ("home", "teachers", "booking", "journal", "mypage"):
            pg.evaluate("document.querySelector('.tabbar[data-mode=\"customer\"] .tabbtn[data-tab=\"%s\"]').click()" % tab)
            pg.wait_for_timeout(520)
            snap(tab)
            snap(tab + "_full", full=True)

        # 선생님 상세 시트
        pg.evaluate("document.querySelector('.tabbar[data-mode=\"customer\"] .tabbtn[data-tab=\"teachers\"]').click()")
        pg.wait_for_timeout(450)
        if pg.evaluate("!!document.querySelector('#teacherList .teacher')"):
            pg.evaluate("document.querySelector('#teacherList .teacher').click()")
            pg.wait_for_timeout(650)
            snap("teacher_sheet")
            pg.evaluate("()=>{const b=document.querySelector('#teacherSheet [data-t-sheet-close],#teacherSheet [data-close],#teacherSheet .sheet-close');if(b)b.click();}")
            pg.wait_for_timeout(350)

        # 설정 시트
        pg.evaluate("document.querySelector('.tabbar[data-mode=\"customer\"] .tabbtn[data-tab=\"mypage\"]').click()")
        pg.wait_for_timeout(450)
        if pg.evaluate("!!document.querySelector('#mpSettings')"):
            pg.evaluate("document.querySelector('#mpSettings').click()")
            pg.wait_for_timeout(500)
            snap("settings")
            pg.evaluate("()=>{const b=document.querySelector('#settingsSheet [data-settings-close],#settingsSheet .sheet-close');if(b)b.click();}")
            pg.wait_for_timeout(300)

        # 선생님 역할
        pg.evaluate("()=>{const p=document.querySelector('#rolePill');if(p)p.click();}")
        pg.wait_for_timeout(250)
        pg.evaluate("()=>{const b=document.querySelector('#roleSheet [data-role-switch=\"therapist\"]');if(b)b.click();}")
        pg.wait_for_timeout(800)
        for tab in ("tp-home", "tp-schedule", "tp-journal", "tp-settle", "tp-mypage"):
            pg.evaluate("document.querySelector('.tabbar[data-mode=\"therapist\"] .tabbtn[data-tab=\"%s\"]').click()" % tab)
            pg.wait_for_timeout(520)
            snap(tab)
            snap(tab + "_full", full=True)

        # 관리자 역할
        pg.evaluate("()=>{const p=document.querySelector('#rolePill');if(p)p.click();}")
        pg.wait_for_timeout(250)
        pg.evaluate("()=>{const b=document.querySelector('#roleSheet [data-role-switch=\"admin\"]');if(b)b.click();}")
        pg.wait_for_timeout(900)
        snap("admin")
        snap("admin_full", full=True)

        if errs:
            print("JS 오류:", errs[:5])
        browser.close()


if __name__ == "__main__":
    main()
