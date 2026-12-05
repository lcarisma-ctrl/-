#!/usr/bin/env python3
"""v74 · 배포본(또는 로컬 빌드) 실브라우저 확인 — 마감 6차.

  · 예약 3단계 — 320·보통은 회차권 네 장이 합계 바 위에 다 앉고, 320·아주 크게는
    세 장(두 장 → 세 장). 목록 높이 593 → 537px.
  · 예약 4단계 — 1024px 이상은 요약·동의(왼쪽) / 예약자 정보·결제(오른쪽) 두 열,
    390px은 예전 한 열. 4단계 높이 1,295 → 948px(1280 보통).
  · 선생님 카드 — 320·아주 크게: 평점이 카드 안에 오른쪽 정렬(회색 상자 없음),
    '프로필 · 후기 보기' 한 줄, 안내 다음 줄.
  · 그 밖의 계약 — 가로 넘침 0 · JS 오류 0 · 단가·시드 그대로.

실행:
  python3 tests/live_check_v74.py                       # 로컬 index.html
  python3 tests/live_check_v74.py https://…/?v=74      # 라이브
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB

from playwright.sync_api import sync_playwright  # noqa: E402

LIVE = sys.argv[1] if len(sys.argv) > 1 else None
TAG = "live" if LIVE else "local"
URL = LIVE or ("file://" + os.path.join(ROOT, "index.html") + "?intro=0&skipTutorial=1&auth=demo")
SHOT = os.path.join("/workspace/downloads", "ttokttok-v74")
os.makedirs(SHOT, exist_ok=True)

passed, failed, failures = 0, 0, []


def ok(name, cond, extra=""):
    global passed, failed
    if cond:
        passed += 1
    else:
        failed += 1
        failures.append(name + (" :: %s" % (extra,) if extra != "" else ""))


STEP3 = """() => {
  const cards = [...document.querySelectorAll('#passList .pass')].map(c => {
    const r = c.getBoundingClientRect();
    return {id: c.getAttribute('data-pass'), top: r.top, bottom: r.bottom, h: r.height};
  });
  const bar = document.querySelector('#bookTotalBar');
  const barTop = bar && !bar.hidden ? bar.getBoundingClientRect().top : innerHeight;
  const top0 = cards.length ? cards[0].top : 0;
  const room = barTop - top0;
  let full = 0;
  for (const c of cards) { if (c.bottom - top0 <= room + 1) full++; else break; }
  const on = document.querySelector('#passList .pass.is-on');
  return {n: cards.length, room: Math.round(room), full: full,
          listH: Math.round(document.querySelector('#passList').getBoundingClientRect().height),
          barTop: Math.round(barTop), selId: on ? on.getAttribute('data-pass') : null,
          selBottom: on ? Math.round(on.getBoundingClientRect().bottom) : null,
          heights: cards.map(c => Math.round(c.h))};
}"""

STEP4 = """() => {
  const q = s => document.querySelector(s);
  const box = el => { const r = el.getBoundingClientRect();
    return {l: Math.round(r.left), t: Math.round(r.top), w: Math.round(r.width), b: Math.round(r.bottom)}; };
  return {sum: box(q('#bookSummary')), con: box(q('#bookConsentCard')), form: box(q('#wstep-4 .form')),
          wiz: box(q('#bookingWizard')), cols: getComputedStyle(q('.wiz4-cols')).display,
          sameRow: Math.abs(q('#bookSummary').getBoundingClientRect().top - q('#wstep-4 .form').getBoundingClientRect().top) <= 4,
          formRight: q('#wstep-4 .form').getBoundingClientRect().left >= q('#bookSummary').getBoundingClientRect().right - 2,
          stacked: q('#wstep-4 .form').getBoundingClientRect().top >= q('#bookConsentCard').getBoundingClientRect().bottom - 2,
          active: q('#wstep-4').classList.contains('is-active')};
}"""

CARD = """() => {
  const c = document.querySelector('#teacherList .teacher');
  const r = c.querySelector('.rating'), f = c.querySelector('.t-foot'), m = c.querySelector('.t-more');
  const cr = c.getBoundingClientRect(), rr = r.getBoundingClientRect();
  const tn = [...m.childNodes].find(n => n.nodeType === 3 && n.nodeValue.trim());
  const rg = document.createRange(); rg.selectNodeContents(tn || m);
  const ys = [...rg.getClientRects()].filter(x => x.width > 0.5).map(x => Math.round(x.top));
  return {bg: getComputedStyle(r).backgroundColor, border: getComputedStyle(r).borderTopWidth,
          over: Math.round(rr.right - cr.right), moreLines: [...new Set(ys)].length,
          footWrap: getComputedStyle(f).flexWrap,
          availTop: Math.round(f.querySelector('.t-avail').getBoundingClientRect().top),
          moreTop: Math.round(m.getBoundingClientRect().top)};
}"""


def main():
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])

        def make(w, h, scale="md", theme="light", mobile=None):
            mob = w < 1000 if mobile is None else mobile
            ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=1,
                                is_mobile=mob, has_touch=mob, locale="ko-KR")
            ctx.add_init_script(
                "try{localStorage.setItem('ttokttok_theme_v1','%s');"
                "localStorage.setItem('ttokttok_textsize_v1','%s');"
                "localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}" % (theme, scale))
            page = ctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append("pageerror:" + str(e)))
            page.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
            page.goto(URL)
            page.wait_for_function("window.__ttokttokBooted === true", timeout=30000)
            page.wait_for_timeout(220)
            return ctx, page, errs

        def over(page):
            return page.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")

        def to_step3(page):
            page.eval_on_selector('[data-login="customer"]', "el => el.click()")
            page.wait_for_timeout(1900)
            page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="booking"]', "el => el.click()")
            page.wait_for_timeout(400)
            page.select_option("#bookProvince", "서울")
            page.wait_for_timeout(120)
            page.select_option("#bookDistrict", "강남구")
            page.fill("#bookAddress", "대치동 123-4, 101동 1203호")
            page.eval_on_selector('#bookSyms [data-val="뇌졸중·편마비"]', "el => el.click()")
            page.eval_on_selector('[data-next="1"]', "el => el.click()")
            page.wait_for_timeout(420)
            page.eval_on_selector("#bookDates .date-chip", "el => el.click()")
            page.evaluate("() => { const b = [...document.querySelectorAll('#bookSlots .slot')].find(x => !x.disabled); if (b) b.click(); }")
            page.eval_on_selector('[data-next="2"]', "el => el.click()")
            page.wait_for_timeout(460)
            page.eval_on_selector('#passList [data-pass="p8"]', "el => el.click()")
            page.wait_for_timeout(260)

        # ── 1) 앱 버전 ────────────────────────────────────────────────
        ctx, page, errs = make(390, 844)
        ver = page.evaluate("() => document.querySelector('meta[name=app-version]').content")
        ok("[%s] app-version v74" % TAG, ver == "v74", ver)
        ok("[%s] 부팅 오류 0" % TAG, not errs, errs[:2])
        ctx.close()

        # ── 2) 예약 3단계 — 목록 밀도 ───────────────────────────────────
        for (w, h, scale, want, maxH) in ((320, 568, "md", 4, 415), (320, 568, "xl", 3, 540)):
            ctx, page, errs = make(w, h, scale, "light")
            to_step3(page)
            page.eval_on_selector('#passList [data-pass="p8"]', "el => el.click()")
            page.wait_for_timeout(360)
            page.evaluate("document.querySelector('#passList').scrollIntoView({block:'start'})")
            page.wait_for_timeout(480)
            g = page.evaluate(STEP3)
            nm = "[%s] 3단계 %d %s" % (TAG, w, scale)
            ok(nm + " 회차권 네 장", g["n"] == 4, g)
            ok(nm + " 바 위 온전한 카드 %d장 이상" % want, g["full"] >= want, g)
            ok(nm + " 목록 높이 %dpx 이하" % maxH, g["listH"] <= maxH, g["listH"])
            ok(nm + " 고른 카드가 바 위", g["selId"] == "p8" and g["selBottom"] is not None and g["selBottom"] <= g["barTop"] + 1, g)
            ok(nm + " 가로 넘침 0", over(page) <= 0, over(page))
            ok(nm + " JS 오류 0", not errs, errs[:2])
            page.screenshot(path=os.path.join(SHOT, "v74_pass3_%d_%s.png" % (w, scale)))
            ctx.close()

        # ── 3) 예약 4단계 — 두 열 ───────────────────────────────────────
        for (w, h, mob) in ((1280, 900, False), (1024, 900, False), (390, 844, True)):
            ctx, page, errs = make(w, h, "md", "light", mobile=mob)
            to_step3(page)
            page.eval_on_selector('[data-next="3"]', "el => el.click()")
            page.wait_for_timeout(620)
            g = page.evaluate(STEP4)
            nm = "[%s] 4단계 %d" % (TAG, w)
            ok(nm + " 4단계가 열렸다", g["active"], g)
            if w >= 1024:
                ok(nm + " 두 열(grid)", g["cols"] == "grid", g["cols"])
                ok(nm + " 요약·폼 같은 줄", g["sameRow"], g)
                ok(nm + " 폼이 오른쪽 열", g["formRight"], g)
                ok(nm + " 4단계 높이 1,060px 이하", g["wiz"]["b"] - g["wiz"]["t"] <= 1060, g["wiz"])
                ok(nm + " 마법사 폭 760", abs(g["wiz"]["w"] - 760) <= 2, g["wiz"])
            else:
                ok(nm + " 한 열로 쌓인다", g["cols"] == "block" and g["stacked"], g)
            ok(nm + " 가로 넘침 0", over(page) <= 0, over(page))
            ok(nm + " JS 오류 0", not errs, errs[:2])
            page.screenshot(path=os.path.join(SHOT, "v74_book4_%d.png" % w))
            ctx.close()

        # ── 4) 선생님 카드 — 320·아주 크게 평점·꼬리 ─────────────────────
        for (w, h, scale) in ((320, 568, "xl"), (390, 844, "xl")):
            ctx, page, errs = make(w, h, scale, "light")
            page.eval_on_selector('[data-login="customer"]', "el => el.click()")
            page.wait_for_timeout(1700)
            page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]', "el => el.click()")
            page.wait_for_timeout(650)
            g = page.evaluate(CARD)
            nm = "[%s] 카드 %d %s" % (TAG, w, scale)
            ok(nm + " 평점이 카드 안", g["over"] <= 0, g)
            ok(nm + " '프로필 · 후기 보기' 한 줄", g["moreLines"] == 1, g)
            if scale == "xl" and w == 320:
                ok(nm + " 평점 회색 상자 없음", g["bg"] in ("rgba(0, 0, 0, 0)", "transparent") and g["border"] == "0px", g)
                ok(nm + " 꼬리가 줄을 바꾼다", g["footWrap"] == "wrap" and g["availTop"] >= g["moreTop"] + 10, g)
            ok(nm + " JS 오류 0", not errs, errs[:2])
            el = page.query_selector("#teacherList .teacher")
            if el:
                el.screenshot(path=os.path.join(SHOT, "v74_card_%d_%s.png" % (w, scale)))
            ctx.close()

        # ── 5) 단가·시드 ────────────────────────────────────────────────
        ctx, page, errs = make(390, 844)
        to_step3(page)
        prices = page.evaluate("""() => [...document.querySelectorAll('#passList [data-pass]')]
          .map(e => e.getAttribute('data-pass') + ':' + ((e.querySelector('.pass-price b') || {}).innerText || ''))""")
        ok("[%s] 회차권 단가 그대로" % TAG,
           prices[:4] == ["p1:90,000원", "p4:320,000원", "p8:592,000원", "p12:840,000원"], prices)
        ok("[%s] 시드 예약 번호" % TAG, page.evaluate("() => document.documentElement.innerHTML.indexOf('TT-261021-7302') !== -1"))
        ctx.close()

        # ── 6) 대표 스크린샷 — 1280 첫 화면·390 홈 (라이트/다크) ──────────
        for (w, h, scale, theme) in ((1280, 900, "md", "light"), (390, 844, "md", "light"), (390, 844, "md", "dark")):
            ctx, page, errs = make(w, h, scale, theme)
            page.eval_on_selector('[data-login="customer"]', "el => el.click()")
            page.wait_for_timeout(1300)
            page.screenshot(path=os.path.join(SHOT, "v74_home_%d_%s.png" % (w, theme)))
            ctx.close()

        b.close()

    print("\nRESULT[%s]: %d passed, %d failed" % (TAG, passed, failed))
    if failures:
        print("FAILURES:")
        for f in failures:
            print(" - " + f)
        sys.exit(1)


main()
