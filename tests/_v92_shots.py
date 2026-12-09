#!/usr/bin/env python3
"""v92 변경 화면 캡처 + 390px 실측 스크롤 길이.

  · 게이트(전국·신뢰 한 줄) / 둘러보기 홈(예시 배지) / 둘러보기 선생님 찾기·상세
  · 보호자 예약 상세 4단계 진행표 / 홈 요약 미니 막대 / 관리자 4단계 필터
  · 이용안내(운영 주체 3문장) / FAQ 지역 답변
실행: cd tests && python3 _v92_shots.py
"""
import json
import os

LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB
from playwright.sync_api import sync_playwright  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = "/workspace/downloads/ttokttok-v92"
os.makedirs(OUT, exist_ok=True)
URL = "file://" + os.path.join(ROOT, "index.html") + "?auth=demo&intro=0&skipTutorial=1"

measured = {}


def shot(page, name):
    p = os.path.join(OUT, name + ".png")
    page.screenshot(path=p)
    return p


def measure(page, sel):
    return page.evaluate(
        "s => { const el = document.querySelector(s); if (!el) return null; "
        "return { h: Math.round(el.getBoundingClientRect().height), scroll: el.scrollHeight }; }", sel)


with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])

    # ── 390 · 보호자 ─────────────────────────────────────────────
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True,
                        has_touch=True, locale="ko-KR")
    pg = ctx.new_page()
    pg.goto(URL)
    pg.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
    pg.wait_for_timeout(600)
    shot(pg, "92-390-01-gate-region-trust")
    measured["gate_region"] = pg.inner_text("#gateRegionText")
    measured["gate_trust"] = pg.inner_text("#gateTrust92")

    pg.eval_on_selector('[data-login="customer"]', "el => el.click()")
    pg.wait_for_timeout(700)
    pg.eval_on_selector("#h81More", "el => el.click()")
    pg.wait_for_timeout(400)
    shot(pg, "92-390-02-home-summary-mini")
    measured["home_summary"] = measure(pg, "#homeSummaryCard")
    measured["home_next_mini"] = pg.inner_text("#homeSummaryNext .rst92-mini") if pg.query_selector("#homeSummaryNext .rst92-mini") else None

    # 예약 상세(내 정보 → 방문 일정 → 내역)
    pg.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="mypage"]', "el => el.click()")
    pg.wait_for_timeout(400)
    pg.eval_on_selector("#mpBookLink", "el => el.click()")
    pg.wait_for_timeout(400)
    pg.eval_on_selector("#bookingList [data-manage]", "el => el.click()")
    pg.wait_for_timeout(400)
    shot(pg, "92-390-03-manage-stages")
    measured["manage_sheet_body"] = measure(pg, "#manageSheetBody")
    measured["stages"] = pg.evaluate(
        "() => [...document.querySelectorAll('#manageSheetBody .rst92 li')].map(li => ({"
        "label: li.querySelector('.rst92-b b').textContent.trim(),"
        "state: li.className, cur: li.getAttribute('aria-current'),"
        "meta: [...li.querySelectorAll('.rst92-b span')].map(s => s.textContent.trim()).join(' '),"
        "note: (li.querySelector('.rst92-note')||{}).textContent || ''}))")
    measured["stage_eta"] = pg.inner_text("#manageSheetBody .rst92-eta")
    pg.eval_on_selector("#manageSheet [data-manage-close]", "el => el.click()")
    pg.wait_for_timeout(250)

    # 이용안내 — 운영 주체
    pg.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="home"]', "el => el.click()")
    pg.wait_for_timeout(300)
    pg.eval_on_selector("#h81More", "el => el.click()")
    pg.wait_for_timeout(300)
    pg.eval_on_selector("#homeFirstVisitGuide", "el => el.click()")
    pg.wait_for_timeout(400)
    pg.eval_on_selector("#guideOwner92", "el => el.scrollIntoView({block:'center'})")
    pg.wait_for_timeout(250)
    shot(pg, "92-390-04-guide-owner")
    measured["guide_owner"] = pg.inner_text("#guideOwner92")
    pg.eval_on_selector("[data-guide-close]", "el => el.click()")
    pg.wait_for_timeout(250)

    # 선생님 찾기(회원) — 신뢰 줄 그대로
    pg.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]', "el => el.click()")
    pg.wait_for_timeout(800)
    shot(pg, "92-390-05-teachers-customer")
    ctx.close()

    # ── 390 · 둘러보기 ───────────────────────────────────────────
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True,
                        has_touch=True, locale="ko-KR")
    pg = ctx.new_page()
    pg.goto(URL)
    pg.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
    pg.wait_for_timeout(500)
    pg.eval_on_selector('[data-login="demo"]', "el => el.click()")
    pg.wait_for_timeout(500)
    shot(pg, "92-390-06-guest-example")
    measured["guest_title"] = pg.inner_text("#guestNearbyTitle")
    measured["guest_note"] = pg.inner_text(".g68-demo92")
    measured["guest_rows"] = pg.evaluate("() => [...document.querySelectorAll('#guestTeacherList .g68-row')].map(r => r.innerText.replace(/\\s+/g,' ').trim())")
    pg.eval_on_selector('.tabbar[data-mode="customer"] [data-tab="teachers"]', "el => el.click()")
    pg.wait_for_timeout(600)
    shot(pg, "92-390-07-guest-teachers-note")
    measured["teacher_note"] = pg.inner_text("#teacherDemo92")
    pg.eval_on_selector("#teacherPick88Track [data-teacher], #teacherList [data-teacher]", "el => el.click()")
    pg.wait_for_timeout(500)
    shot(pg, "92-390-08-guest-teacher-sheet")
    measured["teacher_sheet_demo"] = pg.inner_text("#teacherSheet .g92-demo")
    ctx.close()

    # ── 390 · 관리자 ─────────────────────────────────────────────
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True,
                        has_touch=True, locale="ko-KR")
    pg = ctx.new_page()
    pg.goto(URL)
    pg.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
    pg.wait_for_timeout(500)
    pg.eval_on_selector('[data-login="admin"]', "el => el.click()")
    pg.wait_for_timeout(700)
    pg.eval_on_selector("#adminResvFilters", "el => el.scrollIntoView({block:'center'})")
    pg.wait_for_timeout(600)
    shot(pg, "92-390-09-admin-stage-filter")
    measured["admin_chips"] = pg.evaluate("() => [...document.querySelectorAll('#adminResvFilters .chip')].map(c => c.textContent.trim())")
    measured["admin_card_mini"] = pg.inner_text("#adminResvQueue .rst92-mini") if pg.query_selector("#adminResvQueue .rst92-mini") else None
    ctx.close()

    # ── 1280 · 예약 상세·관리자 ───────────────────────────────────
    ctx = b.new_context(viewport={"width": 1280, "height": 900}, locale="ko-KR")
    pg = ctx.new_page()
    pg.goto(URL)
    pg.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
    pg.wait_for_timeout(600)
    pg.eval_on_selector('[data-login="customer"]', "el => el.click()")
    pg.wait_for_timeout(600)
    pg.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="mypage"]', "el => el.click()")
    pg.wait_for_timeout(400)
    pg.eval_on_selector("#mpBookLink", "el => el.click()")
    pg.wait_for_timeout(400)
    pg.eval_on_selector("#bookingList [data-manage]", "el => el.click()")
    pg.wait_for_timeout(400)
    shot(pg, "92-1280-10-manage-stages")
    ctx.close()
    b.close()

print(json.dumps(measured, ensure_ascii=False, indent=1))
