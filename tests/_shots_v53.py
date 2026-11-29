#!/usr/bin/env python3
"""v53 대표 스크린샷 — 실제 CSS 픽셀 그대로(뷰포트 × DSF)로 찍는다.

is_mobile=True 는 모바일 에뮬레이션의 '화면 크기'가 따로 잡혀 캡처가 375로 늘어난다.
대표 이미지는 레이아웃 그대로 보여야 하므로 is_mobile=False 로 같은 폭을 쓴다.
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB + (":" + os.environ["LD_LIBRARY_PATH"] if os.environ.get("LD_LIBRARY_PATH") else "")
from playwright.sync_api import sync_playwright

URL = "file://" + os.path.join(ROOT, "index.html") + "?intro=0"
SHOT = os.path.join(ROOT, "preview")


def shot(page, name):
    page.screenshot(path=os.path.join(SHOT, name + ".png"))


def ctx_for(p, w, h, textsize="xl", theme="light"):
    ctx = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"]).new_context(
        viewport={"width": w, "height": h}, device_scale_factor=2, is_mobile=False, has_touch=True, locale="ko-KR")
    ctx.add_init_script("try{localStorage.setItem('ttokttok_textsize_v1','%s')}catch(e){}" % textsize)
    ctx.add_init_script("try{localStorage.setItem('ttokttok_theme_v1','%s')}catch(e){}" % theme)
    return ctx


def main():
    with sync_playwright() as p:
        # 1) 320 '아주 크게' — 선생님 카드
        br = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
        ctx = br.new_context(viewport={"width": 320, "height": 568}, device_scale_factor=2, is_mobile=False, has_touch=True, locale="ko-KR")
        ctx.add_init_script("try{localStorage.setItem('ttokttok_textsize_v1','xl')}catch(e){}")
        page = ctx.new_page()
        page.goto(URL)
        page.wait_for_function("window.__ttokttokBooted === true", timeout=15000)
        page.wait_for_timeout(260)
        page.eval_on_selector('[data-login="demo"]', "el => el.click()")
        page.wait_for_timeout(360)
        page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]', "el => el.click()")
        page.wait_for_timeout(520)
        page.evaluate("() => document.querySelector('#teacherList .teacher').scrollIntoView({block:'center'})")
        page.wait_for_timeout(3000)
        print("card shot innerWidth", page.evaluate("() => window.innerWidth"))
        shot(page, "v53_320_xl_teacher_card")
        # 2) 같은 폭 — 여러 칸 안내 상자(빈 1단계)
        page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="booking"]', "el => el.click()")
        page.wait_for_timeout(420)
        page.eval_on_selector('[data-next="1"]', "el => el.click()")
        page.wait_for_timeout(3200)
        print("alert shot innerWidth", page.evaluate("() => window.innerWidth"),
              page.evaluate("() => window.__ttokttokFormAlert53.state()"))
        shot(page, "v53_320_xl_form_alert")
        # 3) 알림함 머리말(선생님)
        page.evaluate("() => { document.getElementById('tpNotiSheet').classList.add('is-open'); }")
        page.wait_for_timeout(420)
        shot(page, "v53_320_xl_notif_head")
        page.keyboard.press("Escape")
        page.wait_for_timeout(240)
        ctx.close()
        # 4) 375 다크 — 같은 안내 상자
        ctx = br.new_context(viewport={"width": 375, "height": 812}, device_scale_factor=2, is_mobile=False, has_touch=True, locale="ko-KR")
        ctx.add_init_script("try{localStorage.setItem('ttokttok_textsize_v1','xl')}catch(e){}")
        ctx.add_init_script("try{localStorage.setItem('ttokttok_theme_v1','dark')}catch(e){}")
        page = ctx.new_page()
        page.goto(URL)
        page.wait_for_function("window.__ttokttokBooted === true", timeout=15000)
        page.wait_for_timeout(260)
        page.eval_on_selector('[data-login="demo"]', "el => el.click()")
        page.wait_for_timeout(360)
        page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="booking"]', "el => el.click()")
        page.wait_for_timeout(420)
        page.eval_on_selector('[data-next="1"]', "el => el.click()")
        page.wait_for_timeout(3200)
        print("dark shot innerWidth", page.evaluate("() => window.innerWidth"))
        shot(page, "v53_375_dark_form_alert")
        ctx.close()
        br.close()


if __name__ == "__main__":
    main()
