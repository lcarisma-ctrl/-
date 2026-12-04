#!/usr/bin/env python3
"""v72 · 배포본(또는 로컬 빌드) 실브라우저 확인 — 마감 4차(시트 머리·합계 바·찾기 레일).

  python3 tests/live_check_v72.py                       # 로컬 index.html
  python3 tests/live_check_v72.py https://lcarisma-ctrl.github.io/-/?v=72   # 라이브

확인하는 것
  · meta app-version v72
  · 선생님 시트 머리: '★4.9 / 후기 / 재방문'이 한 줄 (320·390·1280 × 보통/아주 크게)
  · 예약 3단계: 마지막 회차권(12회권)을 골라도 합계 바가 덮지 않는다 (스크롤 대상이 #appRoot)
  · 예약 4단계 동의 라벨 누름 영역 44px
  · 1280 레일에 '전문분야'/'권역' 묶음 머리글 — 휴대폰에서는 숨김
  · 단가·시드 예약 그대로 · 가로 넘침 0 · JS 오류 0
결과: 마지막 줄 "RESULT: N passed, M failed"
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB

from playwright.sync_api import sync_playwright  # noqa: E402

ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
BASE = ARGS[0] if ARGS else ("file://" + os.path.join(ROOT, "index.html"))
URL = BASE + ("&" if "?" in BASE else "?") + "auth=demo&intro=0&skipTutorial=1"
SHOT = os.path.join(ROOT, "preview")
LIVE = not BASE.startswith("file://")
TAG = "live" if LIVE else "local"

passed, failed, failures = 0, 0, []


def ok(name, cond, extra=""):
    global passed, failed
    if cond:
        passed += 1
        print("  ✓ " + name)
    else:
        failed += 1
        failures.append(name + (" :: " + str(extra) if extra else ""))
        print("  ✗ " + name + (" :: " + str(extra) if extra else ""))


RATE = """() => {
  const box = document.querySelector('#teacherSheetBody .sheet-rating, #teacherPane .sheet-rating');
  if (!box) return {missing: true};
  const head = box.closest('.sheet-head');
  const parts = [...box.children].filter(e => e.getBoundingClientRect().width > 6);
  const tops = new Set(parts.map(e => Math.round(e.getBoundingClientRect().top / 8)));
  return {rows: tops.size, text: box.innerText.replace(/\\s+/g, ' ').trim(),
          headH: Math.round(head.getBoundingClientRect().height),
          hasRate: head.classList.contains('has-rate')};
}"""

BOOK = """() => {
  const bar = document.getElementById('bookTotalBar');
  const br = (bar && !bar.hidden) ? bar.getBoundingClientRect() : null;
  const last = document.querySelector('#passList [data-pass="p12"]');
  const lr = last ? last.getBoundingClientRect() : null;
  return {barShown: !!br, clear: (br && lr) ? Math.round(br.top - lr.bottom) : null,
          sel: !!document.querySelector('#passList .pass.is-on'),
          nudge: window.__ttokttokPassNudge || null};
}"""


def main():
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])

        def make(w, h, scale="md", theme="light"):
            ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=1,
                                is_mobile=w < 1000, has_touch=w < 1000, locale="ko-KR")
            ctx.add_init_script(
                "try{localStorage.setItem('ttokttok_theme_v1','%s');"
                "localStorage.setItem('ttokttok_textsize_v1','%s');"
                "localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}" % (theme, scale))
            page = ctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            return ctx, page, errs

        def login(page, who="customer", wait=2200):
            page.goto(URL)
            page.wait_for_function("window.__ttokttokBooted === true", timeout=25000)
            page.wait_for_timeout(240)
            page.eval_on_selector('[data-login="%s"]' % who, "el => el.click()")
            page.wait_for_timeout(wait)

        def tab(page, mode, t, wait=750):
            page.eval_on_selector('.tabbar[data-mode="%s"] .tabbtn[data-tab="%s"]' % (mode, t), "el => el.click()")
            page.wait_for_timeout(wait)

        def over(page):
            return page.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")

        # ── 0) 버전 ────────────────────────────────────────────────
        ctx, page, errs = make(390, 844)
        page.goto(URL)
        page.wait_for_function("window.__ttokttokBooted === true", timeout=25000)
        ver = page.evaluate("() => (document.querySelector('meta[name=app-version]') || {}).content")
        ok("[%s] app-version v72" % TAG, ver == "v72", ver)
        ctx.close()

        # ── 1) 선생님 시트 머리 한 줄 ───────────────────────────────
        for (w, h, scale, theme) in ((320, 568, "md", "light"), (320, 568, "xl", "light"),
                                     (390, 844, "md", "dark"), (390, 844, "xl", "light"),
                                     (1280, 900, "md", "light"), (1280, 900, "xl", "dark")):
            ctx, page, errs = make(w, h, scale, theme)
            login(page)
            tab(page, "customer", "teachers", 900)
            page.eval_on_selector("#teacherList .teacher [data-teacher-open]", "el => el.click()")
            page.wait_for_timeout(700)
            r = page.evaluate(RATE)
            nm = "[%s] %d %s %s" % (TAG, w, scale, theme)
            ok(nm + " — 시트 머리 has-rate", r.get("hasRate") is True, r)
            ok(nm + " — 별점·후기·재방문 한 줄", r.get("rows") == 1, r)
            ok(nm + " — 세 항목 모두", all(x in (r.get("text") or "") for x in ("4.9", "후기", "재방문")), r.get("text"))
            ok(nm + " — 머리 300px 이하", (r.get("headH") or 999) <= 300, r.get("headH"))
            ok(nm + " — 가로 넘침 0", over(page) <= 0, over(page))
            ok(nm + " — JS 오류 0", not errs, errs[:2])
            if theme == "light" and not LIVE or (LIVE and scale == "md" and theme == "light"):
                page.screenshot(path=os.path.join(SHOT, "v72_%s_rating_%d_%s.png" % (TAG, w, scale)))
            ctx.close()

        # ── 2) 예약 3단계 합계 바 · 4단계 동의 라벨 ────────────────────
        for (w, h, scale) in ((320, 568, "md"), (320, 568, "xl"), (390, 844, "md"),
                              (1280, 900, "md"), (1280, 900, "xl")):
            ctx, page, errs = make(w, h, scale, "light")
            login(page)
            tab(page, "customer", "booking", 700)
            page.eval_on_selector('#provinceQuick [data-prov="서울"]', "el => el.click()")
            page.wait_for_timeout(160)
            page.select_option("#bookDistrict", "강남구")
            page.fill("#bookAddress", "대치동 123-4, 101동 1203호")
            page.eval_on_selector('#bookSyms [data-val="뇌졸중·편마비"]', "el => el.click()")
            page.eval_on_selector('[data-next="1"]', "el => el.click()")
            page.wait_for_timeout(520)
            page.eval_on_selector("#bookDates .date-chip", "el => el.click()")
            page.wait_for_timeout(170)
            page.eval_on_selector("#bookSlots .slot:not([disabled])", "el => el.click()")
            page.eval_on_selector('[data-next="2"]', "el => el.click()")
            page.wait_for_timeout(620)
            page.evaluate("""() => { const el = document.querySelector('#passList [data-pass="p12"]');
                                     if (el) el.scrollIntoView({block: 'nearest'}); }""")
            page.wait_for_timeout(300)
            page.eval_on_selector('#passList [data-pass="p12"]', "el => el.click()")
            page.wait_for_timeout(1000)
            bk = page.evaluate(BOOK)
            nm = "[%s] %d %s" % (TAG, w, scale)
            ok(nm + " — 12회권 선택", bk.get("sel") is True, bk)
            ok(nm + " — 합계 바 표시", bk.get("barShown") is True, bk)
            ok(nm + " — 합계 바가 카드를 덮지 않음(6px 이상)", (bk.get("clear") or -1) >= 6, bk)
            ok(nm + " — 보정 스크롤 대상", (bk.get("nudge") or {}).get("host") in ("appRoot", "window"), bk.get("nudge"))
            ok(nm + " — 가로 넘침 0", over(page) <= 0, over(page))
            ok(nm + " — JS 오류 0", not errs, errs[:2])
            if not LIVE:
                page.screenshot(path=os.path.join(SHOT, "v72_%s_book3_%d_%s.png" % (TAG, w, scale)))
            # 4단계 — 동의 라벨
            page.eval_on_selector('[data-next="3"]', "el => el.click()")
            page.wait_for_timeout(650)
            g = page.evaluate("""() => { const l = document.querySelector('label.consent');
              return l ? {h: Math.round(l.getBoundingClientRect().height)} : {missing: true}; }""")
            ok(nm + " — 동의 라벨 44px 이상", (g.get("h") or 0) >= 43.5, g)
            ctx.close()

        # ── 3) 1280 레일 머리글 ─────────────────────────────────────
        for (w, h, show) in ((1280, 900, True), (1024, 800, True), (390, 844, False)):
            ctx, page, errs = make(w, h)
            login(page)
            tab(page, "customer", "teachers", 900)
            g = page.evaluate("""() => {
              const col = document.getElementById('teacherSideCol');
              const ls = [...col.querySelectorAll('.rail-label')];
              const f = document.getElementById('teacherFilters').getBoundingClientRect();
              const r = document.getElementById('regionFilters').getBoundingClientRect();
              return {n: ls.length, texts: ls.map(e => e.innerText.trim()),
                      vis: ls.map(e => e.getBoundingClientRect().height > 4),
                      belowF: ls[0] ? Math.round(f.top - ls[0].getBoundingClientRect().bottom) : null,
                      belowR: ls[1] ? Math.round(r.top - ls[1].getBoundingClientRect().bottom) : null};
            }""")
            nm = "[%s] %d" % (TAG, w)
            if show:
                ok(nm + " — 레일 머리글 2개 보임", g["n"] == 2 and all(g["vis"]), g)
                ok(nm + " — '전문분야'·'권역'", g["texts"] == ["전문분야", "권역"], g["texts"])
                ok(nm + " — 머리글은 칩 줄 바로 위", (g["belowF"] is not None and 0 <= g["belowF"] <= 14) and
                   (g["belowR"] is not None and 0 <= g["belowR"] <= 14), g)
            else:
                ok(nm + " — 휴대폰에서는 숨김", not any(g["vis"]), g)
            ok(nm + " — 가로 넘침 0", over(page) <= 0, over(page))
            ok(nm + " — JS 오류 0", not errs, errs[:2])
            ctx.close()

        # ── 4) 계약 그대로 — 단가·시드 ───────────────────────────────
        ctx, page, errs = make(390, 844)
        login(page)
        tab(page, "customer", "booking", 700)
        prices = page.evaluate("""() => [...document.querySelectorAll('#passList [data-pass]')]
          .map(e => e.getAttribute('data-pass') + ':' + ((e.querySelector('.pass-price b') || {}).innerText || ''))""")
        ok("[%s] 회차권 단가 그대로" % TAG,
           prices[:4] == ["p1:90,000원", "p4:320,000원", "p8:592,000원", "p12:840,000원"], prices)
        ok("[%s] 시드 예약 번호" % TAG, page.evaluate("() => document.documentElement.innerHTML.indexOf('TT-261021-7302') !== -1"))
        ctx.close()
        b.close()

    print("\nRESULT: %d passed, %d failed" % (passed, failed))
    if failures:
        print("FAILURES:")
        for f in failures:
            print(" - " + f)
        sys.exit(1)


main()
