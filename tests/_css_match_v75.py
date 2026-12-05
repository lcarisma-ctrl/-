#!/usr/bin/env python3
"""v75 · 죽은 CSS 후보가 '실제 화면 어딘가'에 걸리는지 확인한다.

화면 상태를 최대한 많이 열어(게이트·둘러보기·보호자 5탭·예약 1~4단계·시트 4종·선생님 5탭·관리자,
320·390·768·1024·1280 × 라이트/다크 × 보통/아주 크게) 두 가지를 모은다.
  1) DOM에 실제로 등장한 클래스 토큰 전체(동적 클래스 포함)
  2) 후보 선택자마다 querySelectorAll().length 최댓값

출력: tests/_logs/css_match_v75.json {"seen_classes": [...], "sel_hits": {sel: max}}
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB

from playwright.sync_api import sync_playwright  # noqa: E402

URL = "file://" + os.path.join(ROOT, "index.html") + "?auth=demo&intro=0&skipTutorial=1"
CAND = json.load(open(os.path.join(ROOT, "tests", "_logs", "css_deadlist_v75.json")))
SELS = [r["sel"] for r in CAND["rules"]]

COLLECT = r"""
(sels) => {
  const classes = new Set();
  for (const el of document.querySelectorAll('body *')) {
    const cn = el.getAttribute('class');
    if (cn) cn.split(/\s+/).forEach(t => t && classes.add(t));
  }
  const hits = {};
  for (const s of sels) {
    let c = 0;
    try { c = document.querySelectorAll(s).length; } catch (e) { c = -1; }
    hits[s] = c;
  }
  return { classes: [...classes], hits };
}
"""

seen = set()
best = {s: 0 for s in SELS}
bad = []


def collect(page, tag):
    try:
        r = page.evaluate(COLLECT, SELS)
    except Exception as e:
        bad.append(tag + ":" + str(e)[:60])
        return
    for c in r["classes"]:
        seen.add(c)
    for s, c in r["hits"].items():
        if c > best.get(s, 0):
            best[s] = c


def boot(page):
    page.goto(URL)
    page.wait_for_function("window.__ttokttokBooted === true", timeout=25000)
    page.wait_for_timeout(200)


def login(page, who, wait=1600):
    boot(page)
    page.eval_on_selector('[data-login="%s"]' % who, "el => el.click()")
    page.wait_for_timeout(wait)


def tab(page, mode, t, wait=600):
    page.eval_on_selector('.tabbar[data-mode="%s"] .tabbtn[data-tab="%s"]' % (mode, t), "el => el.click()")
    page.wait_for_timeout(wait)


def run(b, w, h, theme, textsize):
    ctx = b.new_context(viewport={"width": w, "height": h}, locale="ko-KR",
                        is_mobile=w < 1000, has_touch=w < 1000)
    ctx.add_init_script("try{localStorage.setItem('ttoktok_theme_v1','%s');localStorage.setItem('ttokttok_theme_v1','%s');"
                        "localStorage.setItem('ttokttok_textsize_v1','%s');localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}"
                        % (theme, theme, textsize))
    page = ctx.new_page()
    tag = "%d/%s/%s" % (w, theme, textsize)
    # 게이트
    boot(page)
    collect(page, tag + "/gate")
    try:
        page.eval_on_selector("#gateCta", "el => el.click()")
        page.wait_for_timeout(500)
        collect(page, tag + "/gate_sheet")
        page.keyboard.press("Escape")
        page.wait_for_timeout(250)
    except Exception as e:
        bad.append(tag + "/gate:" + str(e)[:50])
    # 둘러보기
    login(page, "demo")
    collect(page, tag + "/guest_home")
    # 보호자 홈
    login(page, "customer")
    collect(page, tag + "/home")
    # 선생님 찾기 + 상세
    tab(page, "customer", "teachers", 800)
    collect(page, tag + "/teachers")
    try:
        page.eval_on_selector("#teacherList .teacher [data-teacher-open], #teacherList .teacher", "el => el.click()")
        page.wait_for_timeout(600)
        collect(page, tag + "/teacher_sheet")
        page.keyboard.press("Escape")
        page.wait_for_timeout(250)
    except Exception as e:
        bad.append(tag + "/tsheet:" + str(e)[:50])
    # 예약 1~4
    tab(page, "customer", "booking", 600)
    collect(page, tag + "/book1")
    try:
        page.eval_on_selector('#provinceQuick [data-prov="서울"]', "el => el.click()")
        page.wait_for_timeout(150)
        page.select_option("#bookDistrict", "강남구")
        page.fill("#bookAddress", "대치동 123-4, 101동 1203호")
        page.eval_on_selector('#bookSyms [data-val="뇌졸중·편마비"]', "el => el.click()")
        page.eval_on_selector('[data-next="1"]', "el => el.click()")
        page.wait_for_timeout(400)
        collect(page, tag + "/book2")
        page.eval_on_selector("#bookDates .date-chip", "el => el.click()")
        page.wait_for_timeout(150)
        page.eval_on_selector("#bookSlots .slot:not([disabled])", "el => el.click()")
        page.eval_on_selector('[data-next="2"]', "el => el.click()")
        page.wait_for_timeout(400)
        collect(page, tag + "/book3")
        page.eval_on_selector('#passList [data-pass="p8"]', "el => el.click()")
        page.wait_for_timeout(250)
        collect(page, tag + "/book3_pick")
        page.eval_on_selector('[data-next="3"]', "el => el.click()")
        page.wait_for_timeout(400)
        collect(page, tag + "/book4")
    except Exception as e:
        bad.append(tag + "/book:" + str(e)[:60])
    # 일지·목표
    tab(page, "customer", "journal", 700)
    collect(page, tag + "/journal")
    try:
        page.eval_on_selector("#goalOpen", "el => el.click()")
        page.wait_for_timeout(500)
        collect(page, tag + "/goal_sheet")
        page.keyboard.press("Escape")
        page.wait_for_timeout(250)
    except Exception as e:
        bad.append(tag + "/goal:" + str(e)[:50])
    # 내 정보·설정
    tab(page, "customer", "mypage", 600)
    collect(page, tag + "/mypage")
    try:
        page.eval_on_selector("#mpSettings", "el => el.click()")
        page.wait_for_timeout(500)
        collect(page, tag + "/settings_sheet")
        page.keyboard.press("Escape")
        page.wait_for_timeout(250)
    except Exception as e:
        bad.append(tag + "/set:" + str(e)[:50])
    # 예약 내역·확인서
    tab(page, "customer", "home", 400)
    try:
        page.eval_on_selector("#homeTicketBtn", "el => el.click()")
        page.wait_for_timeout(600)
        collect(page, tag + "/bookings_sheet")
        page.eval_on_selector('[data-manage="TT-261015-7742"]', "el => el.click()")
        page.wait_for_timeout(500)
        collect(page, tag + "/manage_sheet")
        page.eval_on_selector('[data-visit-doc="TT-261015-7742"]', "el => el.click()")
        page.wait_for_timeout(600)
        collect(page, tag + "/visit_doc")
        page.keyboard.press("Escape")
        page.wait_for_timeout(200)
        page.keyboard.press("Escape")
        page.wait_for_timeout(200)
    except Exception as e:
        bad.append(tag + "/docs:" + str(e)[:60])
    # 선생님
    login(page, "therapist")
    collect(page, tag + "/tp_home")
    for t in ("tp-schedule", "tp-journal", "tp-settle", "tp-mypage"):
        tab(page, "therapist", t, 600)
        collect(page, tag + "/tp_" + t)
    # 관리자
    login(page, "admin")
    page.wait_for_timeout(500)
    collect(page, tag + "/admin")
    ctx.close()


def main():
    combos = []
    for (w, h) in ((320, 568), (390, 844), (768, 1024), (1024, 800), (1280, 900)):
        for theme in ("light", "dark"):
            combos.append((w, h, theme, "md"))
    combos += [(320, 568, "light", "xl"), (1280, 900, "light", "xl"), (1280, 900, "dark", "xl")]
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files"])
        for (w, h, theme, ts) in combos:
            print("·", w, theme, ts, flush=True)
            run(b, w, h, theme, ts)
        b.close()
    zero = [s for s in SELS if best.get(s, 0) == 0]
    print("\n선택자 %d개 · 한 번도 안 걸린 선택자 %d개" % (len(SELS), len(zero)))
    for s in zero:
        print("   0  " + s[:100])
    json.dump({"seen_classes": sorted(seen), "sel_hits": best, "errors": bad},
              open(os.path.join(ROOT, "tests", "_logs", "css_match_v75.json"), "w"), ensure_ascii=False, indent=1)
    print("DOM에서 본 클래스 %d개 · 오류 %d건" % (len(seen), len(bad)))
    for e in bad[:8]:
        print("   !", e)


if __name__ == "__main__":
    main()
