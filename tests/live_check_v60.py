#!/usr/bin/env python3
"""v60 라이브 확인 — 재활 목표 그래프 · '왜 이 선생님인지' 근거 · 전화 예약 콜백.
실행: python3 tests/live_check_v60.py
"""
import os
os.environ["LD_LIBRARY_PATH"] = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
from playwright.sync_api import sync_playwright

URL = "https://lcarisma-ctrl.github.io/-/?v=60&skipTutorial=1&intro=0"
okc = 0
bad = []


def ok(name, cond, extra=""):
    global okc
    if cond:
        okc += 1
        print("  ✓", name)
    else:
        bad.append(name + (" :: " + str(extra) if extra else ""))
        print("  ✗", name, extra)


with sync_playwright() as p:
    br = p.chromium.launch(args=["--no-sandbox", "--font-render-hinting=none"])
    ctx = br.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ko-KR")
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL)
    pg.wait_for_function("window.__ttokttokBooted === true", timeout=30000)
    pg.wait_for_timeout(500)

    ok("v60 라이브 HTTP·부팅", True)
    ok("app-version v60", pg.evaluate("() => document.querySelector('meta[name=app-version]').content") == "v60",
       pg.evaluate("() => document.querySelector('meta[name=app-version]').content"))
    ok("v60 훅", pg.evaluate("() => !!(window.__ttokttokV60 && window.__ttokttokV60.version === 'v60')"))

    # 보호자 — 목표 카드
    pg.evaluate("() => document.querySelector('#gateCta').click()")
    pg.wait_for_timeout(260)
    pg.evaluate("() => document.querySelector('#gateSheet [data-login=\"customer\"]').click()")
    pg.wait_for_timeout(650)
    pg.evaluate("() => document.querySelector('.tabbtn[data-tab=\"journal\"]').click()")
    pg.wait_for_timeout(400)
    ok("목표 카드 3개", pg.eval_on_selector_all("#goalCardBody .goal-row", "els => els.length") == 3)
    ok("목표 선그래프 3장", pg.eval_on_selector_all("#goalCardBody svg.goal-spark", "els => els.length") == 3)
    ok("기록 기준 문구", "기록 기준 75%" in pg.inner_text("#goalCardBody"))
    ok("치료 효과 아님 고지", "치료 효과를 보장하거나 진단·처방을 뜻하지 않아요" in pg.inner_text("#goalCardBody"))
    pg.eval_on_selector("#goalOpen", "el => el.click()")
    pg.wait_for_timeout(360)
    ok("목표 시트 3칸·프리셋 6", pg.eval_on_selector_all("#goalSlots .goal-edit", "els => els.length") == 3 and
       pg.eval_on_selector_all("#goalPresets [data-goal-preset]", "els => els.length") == 6)
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(240)

    # 선생님 — 목표 점수 칩
    pg.evaluate("() => { const p=document.querySelector('#rolePill'); if(p) p.click(); }")
    pg.wait_for_timeout(260)
    pg.evaluate("() => { const b=document.querySelector('#roleSheet [data-role-switch=\"therapist\"]'); if(b) b.click(); }")
    pg.wait_for_timeout(600)
    pg.evaluate("() => document.querySelector('.tabbtn[data-tab=\"tp-journal\"]').click()")
    pg.wait_for_timeout(400)
    ok("선생님 목표 카드·점수 칩 15", pg.is_visible("#tpGoalCard") and
       pg.eval_on_selector_all("#qlGoals [data-qgoal]", "els => els.length") == 15)

    # 보호자 — 근거 카드
    pg.evaluate("() => { const p=document.querySelector('#rolePill'); if(p) p.click(); }")
    pg.wait_for_timeout(260)
    pg.evaluate("() => { const b=document.querySelector('#roleSheet [data-role-switch=\"customer\"]'); if(b) b.click(); }")
    pg.wait_for_timeout(600)
    pg.evaluate("() => document.querySelector('.tabbtn[data-tab=\"teachers\"]').click()")
    pg.wait_for_timeout(500)
    ok("근거 카드 3명", pg.eval_on_selector_all("#whyPickCard .why-row", "els => els.length") == 3)
    ok("1순위 우리 동네", pg.eval_on_selector("#whyPickCard .why-row", "el => el.getAttribute('data-why')") == "park")
    pg.eval_on_selector("#whyToggle", "el => el.click()")
    pg.wait_for_timeout(280)
    ok("펼치면 후기 3줄·프로필 3", pg.eval_on_selector_all("#whyPickCard .why-review", "els => els.length") == 3 and
       pg.eval_on_selector_all("#whyPickCard [data-teacher-open]", "els => els.length") == 3)

    # 보호자 — 전화 예약
    pg.evaluate("() => document.querySelector('.tabbtn[data-tab=\"booking\"]').click()")
    pg.wait_for_timeout(320)
    ok("전화 예약 카드", pg.is_visible("#callBookingCard"))
    pg.eval_on_selector("#callBookingOpen", "el => el.click()")
    pg.wait_for_timeout(320)
    ok("전화 예약 시트(시간대 4)", pg.eval_on_selector_all("#callTimes [data-call-time]", "els => els.length") == 4)
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(200)

    # 관리자 — 콜백 큐
    pg.evaluate("() => { const p=document.querySelector('#rolePill'); if(p) p.click(); }")
    pg.wait_for_timeout(260)
    pg.evaluate("() => { const b=document.querySelector('#roleSheet [data-role-switch=\"admin\"]'); if(b) b.click(); }")
    pg.wait_for_timeout(700)
    ok("관리자 콜백 큐", pg.is_visible("#adminCallbackSec") and
       pg.eval_on_selector_all("#adminCallbackQueue [data-cb]", "els => els.length") >= 1)
    ok("번호 가림 표시", "010-****" in pg.inner_text("#adminCallbackQueue"))
    ok("JS 오류 0", not errs, errs[:2])
    pg.screenshot(path=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "preview", "v60_live_admin_callback.png"))
    ctx.close()
    br.close()

print("\nLIVE v60: %d passed, %d failed" % (okc, len(bad)))
if bad:
    for b in bad:
        print(" -", b)
    raise SystemExit(1)
