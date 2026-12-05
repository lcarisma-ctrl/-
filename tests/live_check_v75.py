#!/usr/bin/env python3
"""v75 · 배포본(또는 로컬 빌드) 실브라우저 확인 — 마감 7차.

  · 예약 4단계 — 1024px 이상에서 예약자 이름·연락처가 한 줄(0.8 : 1.2), 연락처 안내 문구가
    잘리지 않고, 오른쪽 열이 900px(뷰포트) 이하다 — 1280·아주 크게 886 → 791, 1280·보통 781 → 692.
  · 390·320(한 열)은 예전처럼 이름·연락처가 위아래로 쌓인다(폭은 폼 전체).
  · CSS 370,033자 — 죽은 규칙 22,537자를 지운 뒤(맨 바깥 .hero·.hero62·.pay-method·.cmp 등).
  · 회귀 — 3단계 목록(320 네 장·320 아주 크게 세 장) · 선생님 카드(320 아주 크게) · 단가·시드.

실행:
  python3 tests/live_check_v75.py                       # 로컬 index.html
  python3 tests/live_check_v75.py https://…/?v=75      # 라이브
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
SHOT = os.path.join("/workspace/downloads", "ttokttok-v75")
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
          selBottom: on ? Math.round(on.getBoundingClientRect().bottom) : null};
}"""

STEP4 = """() => {
  const q = s => document.querySelector(s);
  const box = el => { const r = el.getBoundingClientRect();
    return {l: Math.round(r.left), t: Math.round(r.top), w: Math.round(r.width), b: Math.round(r.bottom), h: Math.round(r.height)}; };
  const right = q('.wiz4-right'), name = q('#f-bookName'), phone = q('#f-bookPhone');
  const inp = q('#bookPhone'), cs = getComputedStyle(inp);
  const c = document.createElement('canvas').getContext('2d');
  c.font = cs.fontStyle + ' ' + cs.fontWeight + ' ' + cs.fontSize + ' ' + cs.fontFamily;
  const contentW = inp.getBoundingClientRect().width - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight);
  return {sum: box(q('#bookSummary')), con: box(q('#bookConsentCard')), form: box(q('#wstep-4 .form')),
          wstep4: box(q('#wstep-4')),
          wiz: box(q('#bookingWizard')), right: box(right), rightH: Math.round(right.getBoundingClientRect().height),
          name: box(name), phone: box(phone), contentW: Math.round(contentW),
          phW: Math.round(c.measureText('010-0000-0000').width),
          cols: getComputedStyle(q('.wiz4-cols')).display,
          formGrid: getComputedStyle(q('.wiz4-right .form')).display,
          sameRow: Math.abs(name.getBoundingClientRect().top - phone.getBoundingClientRect().top) <= 1,
          formRight: right.getBoundingClientRect().left >= q('#bookSummary').getBoundingClientRect().right - 2,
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
          footWrap: getComputedStyle(f).flexWrap};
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

        # ── 1) 앱 버전·CSS 예산·죽은 규칙 ────────────────────────────────
        ctx, page, errs = make(390, 844)
        ver = page.evaluate("() => document.querySelector('meta[name=app-version]').content")
        ok("[%s] app-version v75" % TAG, ver == "v75", ver)
        ok("[%s] 부팅 오류 0" % TAG, not errs, errs[:2])
        budget = page.evaluate("""() => {
          const s = document.querySelector('style').textContent;
          const dead = ['.pay-method', '.cmp', '.hero', '.hero62', '.price-list', '.symptom-strip']
            .filter((x) => new RegExp('(^|\\\\n)' + x.replace('.', '\\\\.') + '\\\\{').test(s));
          return {css: s.length, dead};
        }""")
        ok("[%s] CSS 370,033자" % TAG, budget["css"] == 370033, budget["css"])
        ok("[%s] 죽은 규칙 맨 바깥에서 사라짐" % TAG, budget["dead"] == [], budget["dead"])
        ctx.close()

        # ── 2) 예약 3단계 — 회귀(320 네 장·320 아주 크게 세 장) ─────────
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
            page.screenshot(path=os.path.join(SHOT, "v75_pass3_%d_%s.png" % (w, scale)))
            ctx.close()

        # ── 3) 예약 4단계 — 오른쪽 열 높이·이름/연락처 한 줄 ────────────
        for (w, h, mob, scale) in ((1280, 900, False, "md"), (1280, 900, False, "xl"),
                                   (1024, 800, False, "xl"), (390, 844, True, "xl")):
            ctx, page, errs = make(w, h, scale, "light", mobile=mob)
            to_step3(page)
            page.eval_on_selector('[data-next="3"]', "el => el.click()")
            page.wait_for_timeout(620)
            g = page.evaluate(STEP4)
            nm = "[%s] 4단계 %d %s" % (TAG, w, scale)
            ok(nm + " 4단계가 열렸다", g["active"], g)
            if w >= 1024:
                ok(nm + " 두 열(grid)", g["cols"] == "grid" and g["formGrid"] == "grid", [g["cols"], g["formGrid"]])
                ok(nm + " 요약·폼 같은 줄", g["formRight"], g)
                ok(nm + " 이름·연락처 같은 줄", g["sameRow"], [g["name"], g["phone"]])
                ok(nm + " 연락처가 더 넓다", g["phone"]["w"] > g["name"]["w"] + 20, [g["name"]["w"], g["phone"]["w"]])
                ok(nm + " 안내 문구가 잘리지 않는다", g["contentW"] >= g["phW"], [g["contentW"], g["phW"]])
                ok(nm + " 오른쪽 열 900px 이하", g["rightH"] <= 900, g["rightH"])
                ok(nm + " 4단계 본문(#wstep-4) 900px 이하", g["wstep4"]["h"] <= 900, g["wstep4"])
                ok(nm + " 마법사 폭 760", abs(g["wiz"]["w"] - 760) <= 2, g["wiz"])
            else:
                ok(nm + " 한 열로 쌓인다", g["cols"] == "block" and not g["sameRow"] and g["stacked"], g)
                ok(nm + " 두 칸 폭이 같다(폼 전체)", abs(g["name"]["w"] - g["phone"]["w"]) <= 1, [g["name"]["w"], g["phone"]["w"]])
            ok(nm + " 가로 넘침 0", over(page) <= 0, over(page))
            ok(nm + " JS 오류 0", not errs, errs[:2])
            page.screenshot(path=os.path.join(SHOT, "v75_book4_%d_%s.png" % (w, scale)), full_page=(w >= 1024))
            ctx.close()

        # ── 4) 선생님 카드 — 320·아주 크게 회귀 ──────────────────────────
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
            ok(nm + " JS 오류 0", not errs, errs[:2])
            el = page.query_selector("#teacherList .teacher")
            if el:
                el.screenshot(path=os.path.join(SHOT, "v75_card_%d_%s.png" % (w, scale)))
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

        # ── 6) 대표 스크린샷 — 홈(1280 라이트 · 390 라이트/다크) ──────────
        for (w, h, scale, theme) in ((1280, 900, "md", "light"), (390, 844, "md", "light"), (390, 844, "md", "dark")):
            ctx, page, errs = make(w, h, scale, theme)
            page.eval_on_selector('[data-login="customer"]', "el => el.click()")
            page.wait_for_timeout(1300)
            page.screenshot(path=os.path.join(SHOT, "v75_home_%d_%s.png" % (w, theme)))
            ctx.close()

        b.close()

    print("\nRESULT[%s]: %d passed, %d failed" % (TAG, passed, failed))
    if failures:
        print("FAILURES:")
        for f in failures:
            print(" - " + f)
        sys.exit(1)


main()
