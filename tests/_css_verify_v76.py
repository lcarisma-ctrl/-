#!/usr/bin/env python3
"""v76 · CSS 후보 선택자가 '실제 화면 어딘가'에 걸리는지 실브라우저로 센다.

v75의 _css_match_v75.py 와 같은 화면 순회지만, 후보 목록을 밖에서 받는다.
  python3 _css_verify_v76.py css_parts_v76      # 기본: _logs/css_parts_v76.json
  python3 _css_verify_v76.py css_parts_v76 --print-media

화면: 게이트·게이트시트·둘러보기·보호자 5탭·예약 1~4단계·시트 4종·예약내역/확인서·선생님 5탭·관리자
조합: 320·390·768·1024·1280 × 라이트/다크 (일부 아주 크게) — 기본 8조합

출력: tests/_logs/<name>_verify.json {"combos":n,"seen":[...],"sel_hits":{sel:max},"bad":[...]}
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB

from playwright.sync_api import sync_playwright  # noqa: E402

NAME = sys.argv[1] if len(sys.argv) > 1 else "css_parts_v76"
PRINT_MEDIA = "--print-media" in sys.argv
URL = "file://" + os.path.join(ROOT, "index.html") + "?auth=demo&intro=0&skipTutorial=1"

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


def load_sels():
    p = os.path.join(ROOT, "tests", "_logs", NAME + ".json")
    d = json.load(open(p))
    sels = []
    for r in d.get("parts", []):
        for part in r["dead_parts"]:
            if part not in sels:
                sels.append(part)
    return sels


SELS = load_sels()
seen = set()
best = {s: 0 for s in SELS}
bad = []
states = 0


def collect(page, tag):
    global states
    try:
        r = page.evaluate(COLLECT, SELS)
    except Exception as e:
        bad.append(tag + ":" + str(e)[:60])
        return
    states += 1
    for c in r["classes"]:
        seen.add(c)
    for s, c in r["hits"].items():
        if c > best.get(s, 0):
            best[s] = c


def boot(page):
    page.goto(URL)
    page.wait_for_function("window.__ttokttokBooted === true", timeout=25000)
    page.wait_for_timeout(200)


def login(page, who, wait=1400):
    boot(page)
    page.eval_on_selector('[data-login="%s"]' % who, "el => el.click()")
    page.wait_for_timeout(wait)


def tab(page, mode, t, wait=500):
    page.eval_on_selector('.tabbar[data-mode="%s"] .tabbtn[data-tab="%s"]' % (mode, t), "el => el.click()")
    page.wait_for_timeout(wait)


def sweep(page, tag):
    boot(page)
    collect(page, tag + "/gate")
    try:
        page.eval_on_selector("#gateCta", "el => el.click()")
        page.wait_for_timeout(500)
        collect(page, tag + "/gate_sheet")
        page.keyboard.press("Escape")
        page.wait_for_timeout(200)
    except Exception as e:
        bad.append(tag + "/gate:" + str(e)[:50])
    login(page, "demo")
    collect(page, tag + "/guest_home")
    login(page, "customer")
    collect(page, tag + "/home")
    tab(page, "customer", "teachers", 700)
    collect(page, tag + "/teachers")
    try:
        page.eval_on_selector("#teacherList .teacher", "el => el.click()")
        page.wait_for_timeout(500)
        collect(page, tag + "/teacher_sheet")
        page.keyboard.press("Escape")
        page.wait_for_timeout(200)
    except Exception as e:
        bad.append(tag + "/tsheet:" + str(e)[:50])
    tab(page, "customer", "booking", 500)
    collect(page, tag + "/book1")
    try:
        page.eval_on_selector('#provinceQuick [data-prov="서울"]', "el => el.click()")
        page.wait_for_timeout(150)
        page.select_option("#bookDistrict", "강남구")
        page.fill("#bookAddress", "대치동 123-4, 101동 1203호")
        page.eval_on_selector('#bookSyms [data-val="뇌졸중·편마비"]', "el => el.click()")
        page.eval_on_selector('[data-next="1"]', "el => el.click()")
        page.wait_for_timeout(350)
        collect(page, tag + "/book2")
        page.eval_on_selector("#bookDates .date-chip", "el => el.click()")
        page.wait_for_timeout(150)
        page.eval_on_selector("#bookSlots .slot:not([disabled])", "el => el.click()")
        page.eval_on_selector('[data-next="2"]', "el => el.click()")
        page.wait_for_timeout(350)
        collect(page, tag + "/book3")
        page.eval_on_selector('#passList [data-pass="p8"]', "el => el.click()")
        page.wait_for_timeout(200)
        collect(page, tag + "/book3_pick")
        page.eval_on_selector('[data-next="3"]', "el => el.click()")
        page.wait_for_timeout(350)
        collect(page, tag + "/book4")
    except Exception as e:
        bad.append(tag + "/book:" + str(e)[:60])
    tab(page, "customer", "journal", 600)
    collect(page, tag + "/journal")
    try:
        page.eval_on_selector("#goalOpen", "el => el.click()")
        page.wait_for_timeout(450)
        collect(page, tag + "/goal_sheet")
        page.keyboard.press("Escape")
        page.wait_for_timeout(200)
    except Exception as e:
        bad.append(tag + "/goal:" + str(e)[:50])
    tab(page, "customer", "mypage", 500)
    collect(page, tag + "/mypage")
    try:
        page.eval_on_selector("#mpSettings", "el => el.click()")
        page.wait_for_timeout(450)
        collect(page, tag + "/settings_sheet")
        page.keyboard.press("Escape")
        page.wait_for_timeout(200)
    except Exception as e:
        bad.append(tag + "/set:" + str(e)[:50])
    tab(page, "customer", "home", 400)
    try:
        page.eval_on_selector("#homeTicketBtn", "el => el.click()")
        page.wait_for_timeout(550)
        collect(page, tag + "/bookings_sheet")
        page.eval_on_selector('[data-manage="TT-261015-7742"]', "el => el.click()")
        page.wait_for_timeout(450)
        collect(page, tag + "/manage_sheet")
        page.eval_on_selector('[data-visit-doc="TT-261015-7742"]', "el => el.click()")
        page.wait_for_timeout(500)
        collect(page, tag + "/visit_doc")
        page.keyboard.press("Escape")
        page.wait_for_timeout(150)
        page.keyboard.press("Escape")
        page.wait_for_timeout(150)
    except Exception as e:
        bad.append(tag + "/docs:" + str(e)[:60])
    login(page, "therapist")
    collect(page, tag + "/tp_home")
    for t in ("tp-schedule", "tp-journal", "tp-settle", "tp-mypage"):
        tab(page, "therapist", t, 550)
        collect(page, tag + "/tp_" + t)
    login(page, "admin")
    page.wait_for_timeout(400)
    collect(page, tag + "/admin")


COMBOS = [(320, 568, "light", "md"), (320, 568, "light", "xl"),
          (390, 844, "light", "md"), (390, 844, "dark", "md"),
          (768, 1024, "light", "md"), (768, 1024, "dark", "md"),
          (1024, 800, "light", "md"), (1280, 900, "light", "md"),
          (1280, 900, "dark", "xl")]


def main():
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files"])
        for (w, h, theme, textsize) in COMBOS:
            ctx = b.new_context(viewport={"width": w, "height": h}, locale="ko-KR",
                                is_mobile=w < 1000, has_touch=w < 1000)
            ctx.add_init_script(
                "try{localStorage.setItem('ttoktok_theme_v1','%s');localStorage.setItem('ttokttok_theme_v1','%s');"
                "localStorage.setItem('ttokttok_textsize_v1','%s');localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}"
                % (theme, theme, textsize))
            page = ctx.new_page()
            tag = "%d/%s/%s" % (w, theme, textsize)
            try:
                sweep(page, tag)
                if PRINT_MEDIA:
                    page.emulate_media(media="print")
                    page.goto(URL)
                    page.wait_for_function("window.__ttokttokBooted === true", timeout=25000)
                    page.wait_for_timeout(300)
                    collect(page, tag + "/print")
                    page.emulate_media(media="screen")
            except Exception as e:
                bad.append(tag + ":fatal:" + str(e)[:80])
            ctx.close()
        b.close()
    hits = {s: best[s] for s in SELS}
    live = {s: c for s, c in hits.items() if c != 0}
    out = {"combos": len(COMBOS), "states": states, "print_media": PRINT_MEDIA,
           "seen_classes": sorted(seen), "sel_hits": hits, "live": live, "bad": bad}
    json.dump(out, open(os.path.join(ROOT, "tests", "_logs", NAME + "_verify.json"), "w"),
              ensure_ascii=False, indent=1)
    print("상태 %d · 조합 %d · 후보 선택자 %d개" % (states, len(COMBOS), len(SELS)))
    print("  한 번이라도 걸린 선택자: %d" % len(live))
    for s, c in sorted(live.items(), key=lambda x: -x[1]):
        print("   %4d  %s" % (c, s[:110]))
    print("  오류 %d" % len(bad))
    for x in bad[:10]:
        print("   " + x)


if __name__ == "__main__":
    main()
