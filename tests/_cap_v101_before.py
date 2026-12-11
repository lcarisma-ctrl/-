#!/usr/bin/env python3
"""v101 · 변경 전 기준 캡처 — 예약 1~4단계 · 상품 · 내 예약 시트 (390/1280).

실행: python3 tests/_cap_v101_before.py
결과: /workspace/downloads/ttokttok-v101/before-*.png
"""
import os
import sys

os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu")
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = "/workspace/downloads/ttokttok-v101/"
os.makedirs(OUT, exist_ok=True)
URL = "file://" + os.path.join(ROOT, "index.html") + "?v=101&auth=demo&intro=0&skipTutorial=1"

MEASURE = """() => {
  const h = (s) => { const e = document.querySelector(s); if (!e) return null;
    const b = e.getBoundingClientRect(); return {t: Math.round(b.top + window.scrollY), h: Math.round(b.height)}; };
  return { vw: window.innerWidth, vh: window.innerHeight,
    scrollH: Math.round(document.body.scrollHeight),
    screen: h('.screen.is-active'),
    step1: h('#wstep-1'), step2: h('#wstep-2'), step3: h('#wstep-3'), step4: h('#wstep-4'),
    product: h('#screen-product'),
    count: (document.querySelector('#bookStepCount') || {}).textContent };
}"""


def shot(page, name, full=False):
    page.screenshot(path=OUT + "before-" + name + ".png", full_page=full)


with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox"])
    for w, h in ((390, 844), (1280, 900)):
        ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2 if w == 390 else 1,
                            is_mobile=(w == 390), has_touch=(w == 390), locale="ko-KR")
        page = ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        page.goto(URL)
        page.wait_for_function("window.__tokttokBooted === true || window.__ttokttokBooted === true", timeout=8000)
        page.wait_for_timeout(300)
        page.click("#gateCta"); page.wait_for_timeout(400)
        page.click('[data-login="customer"]'); page.wait_for_timeout(600)
        tag = str(w)
        # 예약 탭
        page.evaluate("() => { const b=document.querySelector('[data-tab=\"booking\"]'); if(b) b.click(); }")
        page.wait_for_timeout(500)
        print(tag, "step1", page.evaluate(MEASURE))
        shot(page, tag + "-book1")
        page.select_option("#bookProvince", "서울")
        page.select_option("#bookDistrict", "강남구")
        page.fill("#bookAddress", "대치동 123-4, 101동 1203호")
        page.click('#bookSyms [data-val="뇌졸중·신경계 재활"]')
        page.wait_for_timeout(200)
        shot(page, tag + "-book1-filled")
        page.click('[data-next="1"]')
        page.wait_for_timeout(400)
        print(tag, "step2", page.evaluate(MEASURE))
        shot(page, tag + "-book2")
        page.click("#bookDates .date-chip")
        page.wait_for_timeout(150)
        page.click("#bookSlots .slot:not([disabled])")
        page.click('[data-next="2"]')
        page.wait_for_timeout(400)
        print(tag, "step3", page.evaluate(MEASURE))
        shot(page, tag + "-book3")
        page.click('[data-next="3"]')
        page.wait_for_timeout(400)
        print(tag, "step4", page.evaluate(MEASURE))
        shot(page, tag + "-book4")
        # 상품
        page.evaluate("() => { const b=document.querySelector('[data-go=\"product\"], #homeProductLink94, [data-open-product]'); if(b) b.click(); }")
        page.wait_for_timeout(500)
        print(tag, "product", page.evaluate(MEASURE))
        shot(page, tag + "-product")
        shot(page, tag + "-product-full", full=True)
        # 내 예약 시트
        page.evaluate("() => { const b=document.querySelector('#homeTicketBtn'); if(b) b.click(); }")
        page.wait_for_timeout(500)
        print(tag, "sheet", page.evaluate(MEASURE))
        shot(page, tag + "-account-sheet")
        shot(page, tag + "-account-full", full=True)
        print(tag, "errors", errs)
        ctx.close()
    b.close()
