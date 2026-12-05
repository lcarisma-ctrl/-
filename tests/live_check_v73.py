#!/usr/bin/env python3
"""v73 · 배포본(또는 로컬 빌드) 실브라우저 확인 — 마감 5차(시트 부제·합계 바·데스크톱 칸·내 정보 카드).

  python3 tests/live_check_v73.py                       # 로컬 index.html
  python3 tests/live_check_v73.py https://lcarisma-ctrl.github.io/-/?v=73   # 라이브

확인하는 것
  · meta app-version v73
  · 선생님 시트 부제가 두 덩어리로만 끊긴다(≤2줄) · 부제와 별점 줄이 같은 x에서 시작
  · 예약 3단계: 8회권을 골라도 아래 12회권 카드가 합계 바에 가려지지 않는다(6px 이상)
  · 1024px 이상: 예약 마법사(760px)가 하단 합계 바와 같은 축(가운데)에 있다
  · 선생님 내 정보: 아바타 글자 가운데 · 320px에서 이름·부제가 한 줄
  · 단가·시드 예약 그대로 · 가로 넘침 0 · JS 오류 0
결과: 마지막 줄 "RESULT: N passed, M failed"
"""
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


HEAD = """() => {
  const root = document.querySelector('.sheet-backdrop.is-open') || document.querySelector('#teacherPane');
  if (!root) return {missing: true};
  const head = root.querySelector('.sheet-head');
  const sub = root.querySelector('.sheet-head .sheet-sub');
  const rate = root.querySelector('.sheet-head .sheet-rating');
  if (!head || !sub || !rate) return {missing: true};
  const lines = (el) => { const r = document.createRange(); r.selectNodeContents(el);
    const ys = [...r.getClientRects()].filter(x => x.width > 0.5 && x.height > 0.5).map(x => Math.round(x.top));
    return [...new Set(ys)].length; };
  const parts = [...rate.children].filter(e => e.getBoundingClientRect().width > 6);
  const rows = new Set(parts.map(e => Math.round(e.getBoundingClientRect().top / 8))).size;
  const hr = head.getBoundingClientRect(), sr = sub.getBoundingClientRect(), rr = rate.getBoundingClientRect();
  return {subLines: lines(sub), rows, headH: Math.round(hr.height),
          subX: Math.round(sr.left), rateX: Math.round(rr.left), subW: Math.round(sr.width),
          rateBelowSub: rr.top >= sr.bottom - 1,
          text: rate.innerText.replace(/\\s+/g, ' ').trim(),
          hasRate: head.classList.contains('has-rate')};
}"""

BOOK = """() => {
  const bar = document.getElementById('bookTotalBar');
  const br = (bar && !bar.hidden) ? bar.getBoundingClientRect() : null;
  const sel = document.querySelector('#passList .pass.is-on');
  const cards = [...document.querySelectorAll('#passList .pass')];
  const last = cards[cards.length - 1];
  const sr = sel ? sel.getBoundingClientRect() : null;
  const lr = last ? last.getBoundingClientRect() : null;
  return {barShown: !!br, barTop: br ? Math.round(br.top) : null,
          clear: (br && lr) ? Math.round(br.top - lr.bottom) : null,
          sel: !!sel, selId: sel ? sel.getAttribute('data-pass') : null,
          selInView: sr ? (sr.top >= -1 && sr.bottom <= innerHeight + 1) : null,
          lastId: last ? last.getAttribute('data-pass') : null,
          nudge: window.__ttokttokPassNudge || null};
}"""

PROFILE = """() => {
  const av = document.querySelector('#tpProfile .avatar');
  const n = document.querySelector('#tpProfile .pf-name');
  const ph = document.querySelector('#tpProfile .pf-phone');
  if (!av || !n || !ph) return {missing: true};
  const ar = av.getBoundingClientRect();
  const rng = document.createRange(); rng.selectNodeContents(av); const tr = rng.getBoundingClientRect();
  const lines = (el) => { const r = document.createRange(); r.selectNodeContents(el);
    const ys = [...r.getClientRects()].filter(x => x.width > 0.5).map(x => Math.round(x.top));
    return [...new Set(ys)].length; };
  return {centreOff: Math.round((tr.left + tr.right) / 2 - (ar.left + ar.right) / 2),
          nameLines: lines(n), phoneLines: lines(ph),
          cardH: Math.round(document.querySelector('#tpProfile .profile').getBoundingClientRect().height)};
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
        ok("[%s] app-version v73" % TAG, ver == "v73", ver)
        ctx.close()

        # ── 1) 선생님 시트 머리 — 부제 두 줄 이하 · 부제/별점 같은 x ──────
        for (w, h, scale, theme) in ((320, 568, "md", "light"), (320, 568, "xl", "light"),
                                     (390, 844, "md", "dark"), (390, 844, "xl", "light"),
                                     (1280, 900, "md", "light"), (1280, 900, "xl", "dark")):
            ctx, page, errs = make(w, h, scale, theme)
            login(page)
            tab(page, "customer", "teachers", 900)
            page.eval_on_selector("#teacherList .teacher [data-teacher-open]", "el => el.click()")
            page.wait_for_timeout(700)
            r = page.evaluate(HEAD)
            nm = "[%s] %d %s %s" % (TAG, w, scale, theme)
            ok(nm + " — 시트 머리 has-rate", r.get("hasRate") is True, r)
            ok(nm + " — 부제 두 줄 이하", r.get("subLines", 9) <= 2, r)
            ok(nm + " — 별점·후기·재방문 한 줄", r.get("rows") == 1, r)
            ok(nm + " — 부제와 별점 줄이 같은 x", abs((r.get("subX") or 0) - (r.get("rateX") or 0)) <= 1, r)
            ok(nm + " — 별점 줄은 부제 아래", r.get("rateBelowSub") is True, r)
            ok(nm + " — 머리 높이 240px 이하", (r.get("headH") or 999) <= 240, r.get("headH"))
            ok(nm + " — 가로 넘침 0", over(page) <= 0, over(page))
            ok(nm + " — JS 오류 0", not errs, errs[:2])
            if not LIVE and theme == "light":
                page.screenshot(path=os.path.join(SHOT, "v73_%s_rating_%d_%s.png" % (TAG, w, scale)))
            ctx.close()

        # ── 2) 예약 3단계 — 8회권을 골라도 12회권 카드가 바 위 ───────────
        def to_step3(page):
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

        for (w, h, scale) in ((320, 568, "md"), (320, 568, "xl"), (390, 844, "md"),
                              (1280, 900, "md"), (1280, 900, "xl")):
            ctx, page, errs = make(w, h, scale, "light")
            login(page)
            to_step3(page)
            page.evaluate("""() => { const el = document.querySelector('#passList [data-pass="p8"]');
                                     if (el) el.scrollIntoView({block: 'nearest'}); }""")
            page.wait_for_timeout(280)
            page.eval_on_selector('#passList [data-pass="p8"]', "el => el.click()")
            page.wait_for_timeout(1000)
            bk = page.evaluate(BOOK)
            nm = "[%s] %d %s" % (TAG, w, scale)
            ok(nm + " — 8회권 선택", bk.get("selId") == "p8", bk)
            ok(nm + " — 합계 바 표시", bk.get("barShown") is True, bk)
            ok(nm + " — 아래 12회권 카드가 바에 가려지지 않음(6px 이상)", (bk.get("clear") or -1) >= 6, bk)
            ok(nm + " — 고른 카드도 화면 안", bk.get("selInView") is True, bk)
            ok(nm + " — 보정이 실제 스크롤 대상", (bk.get("nudge") or {}).get("host") in ("appRoot", "window"), bk.get("nudge"))
            ok(nm + " — 보정이 마지막 카드를 기준", (bk.get("nudge") or {}).get("last") == "p12", bk.get("nudge"))
            ok(nm + " — 가로 넘침 0", over(page) <= 0, over(page))
            ok(nm + " — JS 오류 0", not errs, errs[:2])
            if not LIVE:
                page.screenshot(path=os.path.join(SHOT, "v73_%s_book3_pick8_%d_%s.png" % (TAG, w, scale)))
            # 12회권도 같은 계약
            page.eval_on_selector('#passList [data-pass="p12"]', "el => el.click()")
            page.wait_for_timeout(900)
            bk2 = page.evaluate(BOOK)
            ok(nm + " — 12회권도 바에 가려지지 않음", (bk2.get("clear") or -1) >= 6, bk2)
            ctx.close()

        # ── 3) 1024px 이상 — 마법사가 합계 바와 같은 축 ──────────────────
        for (w, h) in ((1280, 900), (1024, 800)):
            ctx, page, errs = make(w, h, "md", "light")
            login(page)
            to_step3(page)
            page.eval_on_selector('#passList [data-pass="p8"]', "el => el.click()")
            page.wait_for_timeout(900)
            g = page.evaluate("""() => {
              const wiz = document.getElementById('bookingWizard').getBoundingClientRect();
              const bar = document.getElementById('bookTotalBar').getBoundingClientRect();
              const head = document.querySelector('#screen-booking .page-head').getBoundingClientRect();
              return {wizL: Math.round(wiz.left), wizR: Math.round(wiz.right),
                      barL: Math.round(bar.left), barR: Math.round(bar.right),
                      headL: Math.round(head.left), headR: Math.round(head.right),
                      over: document.documentElement.scrollWidth - document.documentElement.clientWidth};
            }""")
            nm = "[%s] %d" % (TAG, w)
            ok(nm + " — 마법사와 합계 바가 같은 축", abs(g["wizL"] - g["barL"]) <= 2 and abs(g["wizR"] - g["barR"]) <= 2, g)
            ok(nm + " — 머리도 같은 축", abs(g["headL"] - g["barL"]) <= 2 and abs(g["headR"] - g["barR"]) <= 2, g)
            ok(nm + " — 가로 넘침 0", g["over"] <= 0, g["over"])
            ok(nm + " — JS 오류 0", not errs, errs[:2])
            ctx.close()

        # ── 4) 선생님 내 정보 카드 ─────────────────────────────────────
        for (w, h, scale) in ((320, 568, "md"), (320, 568, "xl"), (390, 844, "md"), (1280, 900, "md")):
            ctx, page, errs = make(w, h, scale, "light")
            login(page, "therapist")
            tab(page, "therapist", "tp-mypage", 800)
            r = page.evaluate(PROFILE)
            nm = "[%s] %d %s" % (TAG, w, scale)
            ok(nm + " — 아바타 글자 가운데", r.get("missing") is not True and abs(r.get("centreOff", 99)) <= 2, r)
            ok(nm + " — 이름 한 줄", r.get("nameLines") == 1, r)
            ok(nm + " — 부제 한 줄", r.get("phoneLines") == 1, r)
            ok(nm + " — 가로 넘침 0", over(page) <= 0, over(page))
            ok(nm + " — JS 오류 0", not errs, errs[:2])
            ctx.close()

        # ── 5) 계약 그대로 — 단가·시드 ───────────────────────────────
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
