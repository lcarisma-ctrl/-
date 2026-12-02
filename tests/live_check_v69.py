#!/usr/bin/env python3
"""v69 · 배포본(또는 로컬 빌드) 실브라우저 확인 — 마감 패스 계약.

  python3 tests/live_check_v69.py                       # 로컬 index.html
  python3 tests/live_check_v69.py https://lcarisma-ctrl.github.io/-/?v=69   # 라이브

확인하는 것
  · meta app-version v69
  · 위아래 바가 뒤 내용을 비치지 않는다(배경 알파 0.98 이상, blur 20px 유지)
  · 둘러보기 첫 화면이 게이트 헤드라인을 반복하지 않는다 · 띠는 한 줄 · 알림 숫자 없음
  · 선생님 찾기: 보기 전환·정렬이 한 줄, 전문분야는 칩 줄, 선택 알약이 버튼을 덮는다
  · 예약 1단계 진행 바: 네 칸 중 한 칸만 찬다
  · 내 정보: 이용 가이드는 인사 카드 안, 목록은 8줄
  · 320·390·1280 × 라이트/다크 가로 넘침 0 · JS 오류 0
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


GEOM = """() => {
  const cs = (el) => getComputedStyle(el);
  const alpha = (c) => { const m = /rgba?\\(([^)]+)\\)/.exec(c || ''); if (!m) return 1;
    const p = m[1].split(',').map(x => x.trim()); return p.length >= 4 ? parseFloat(p[3]) : 1; };
  const bar = [...document.querySelectorAll('.tabbar')].find(e => cs(e).display !== 'none' && e.getBoundingClientRect().height > 0);
  const head = document.querySelector('.app-header');
  const pill = document.querySelector('#rolePill');
  const dot = document.querySelector('#notifDot');
  return {
    vw: innerWidth, docW: document.documentElement.scrollWidth,
    win: document.documentElement.scrollWidth - innerWidth,
    barBg: bar ? cs(bar).backgroundColor : '', barAlpha: bar ? alpha(cs(bar).backgroundColor) : null,
    barBlur: bar ? (cs(bar).backdropFilter || cs(bar).webkitBackdropFilter || '') : '',
    headAlpha: head ? alpha(cs(head).backgroundColor) : null,
    pillR: pill ? Math.round(pill.getBoundingClientRect().right) : null,
    guest: document.body.classList.contains('mode-guest'),
    dotShown: dot ? (cs(dot).display !== 'none' && (dot.offsetWidth > 0)) : false,
    gateTitle: (document.querySelector('#gateTitle') || {}).textContent || '',
    guestTitle: (document.querySelector('#guestHome .g68-hero h1') || {}).textContent || '',
    barText: ((document.querySelector('#guestBar .gb-text') || {}).textContent || '').trim(),
    barH: (document.querySelector('#guestBar') || {getBoundingClientRect: () => ({height: 0})}).getBoundingClientRect().height,
    active: (document.querySelector('.screen.is-active') || {}).id || ''
  };
}"""

TOOLS = """() => {
  const tv = document.querySelector('#teacherViewTabs');
  const ts = document.querySelector('#teacherSort');
  const tf = document.querySelector('#teacherFilters');
  const thumb = tv ? tv.querySelector('.seg-thumb') : null;
  const on = tv ? tv.querySelector('button.is-on') : null;
  const r = (e) => e ? e.getBoundingClientRect() : null;
  return {
    sameRow: !!(tv && ts && Math.abs(r(tv).top + r(tv).height / 2 - (r(ts).top + r(ts).height / 2)) < 10),
    tvW: tv ? Math.round(r(tv).width) : 0, tsR: ts ? Math.round(r(ts).right) : 0,
    thumbW: thumb ? Math.round(r(thumb).width) : 0, onW: on ? Math.round(r(on).width) : 0,
    thumbVis: !!(thumb && getComputedStyle(thumb).display !== 'none' && r(thumb).width > 4),
    chipRadius: tf ? getComputedStyle(tf.querySelector('button')).borderRadius : '',
    chipBg: tf ? getComputedStyle(tf.querySelector('button')).backgroundColor : '',
    filtersTop: tf ? Math.round(r(tf).top) : 0,
    tvTop: tv ? Math.round(r(tv).top) : 0
  };
}"""

PROG = """() => {
  const bar = document.querySelector('#bkProgBar');
  const span = document.querySelector('#bookingProgress');
  const r = (e) => e.getBoundingClientRect();
  return { trackW: bar ? Math.round(r(bar).width) : 0, fillW: span ? Math.round(r(span).width) : 0,
           count: (document.querySelector('#bookStepCount') || {}).textContent || '',
           masked: bar ? /gradient/.test(getComputedStyle(bar).maskImage || getComputedStyle(bar).webkitMaskImage || '') : false,
           spanMask: span ? /gradient/.test(getComputedStyle(span).maskImage || 'none') : null };
}"""

MYPAGE = """() => ({
  inTop: !!document.querySelector('#screen-mypage .mp-top #mpGuideLink'),
  rows: document.querySelectorAll('#screen-mypage .mp-list > .mp-row').length,
  guideH: Math.round((document.querySelector('#mpGuideLink') || {getBoundingClientRect: () => ({height: 0})}).getBoundingClientRect().height),
  guideChev: !!document.querySelector('#mpGuideLink .chev .ic')
})"""


def main():
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
        for (w, h, mob, theme, scale) in ((320, 568, True, "light", "md"), (390, 844, True, "light", "md"),
                                          (390, 844, True, "dark", "md"), (1280, 900, False, "light", "md"),
                                          (320, 568, True, "light", "xl")):
            ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2,
                                is_mobile=mob, has_touch=mob, locale="ko-KR")
            ctx.add_init_script(
                "try{localStorage.setItem('ttokttok_theme_v1','%s');"
                "localStorage.setItem('ttokttok_textsize_v1','%s');"
                "localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}" % (theme, scale))
            page = ctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            nm = "%d%s·%s" % (w, "아주크게" if scale == "xl" else "", "다크" if theme == "dark" else "라이트")
            page.goto(URL)
            page.wait_for_function("window.__ttokttokBooted === true", timeout=25000)
            page.wait_for_timeout(400)

            ok(nm + " — 빌드 표기 v69", page.evaluate("() => document.querySelector('meta[name=app-version]').content") == "v69",
               page.evaluate("() => document.querySelector('meta[name=app-version]').content"))

            # 둘러보기
            page.eval_on_selector('[data-login="demo"]', "el => el.click()")
            page.wait_for_timeout(2400)
            g = page.evaluate(GEOM)
            ok(nm + " — 둘러보기 띠는 한 줄(미가입 둘러보기)", g["barText"] == "미가입 둘러보기", g["barText"])
            ok(nm + " — 띠 높이 100px 이하", 0 < g["barH"] <= 100, round(g["barH"]))
            ok(nm + " — 둘러보기 헤드라인이 게이트와 다르다",
               g["guestTitle"].replace("\n", " ").split() [0:2] != g["gateTitle"].replace("\n", " ").split()[0:2] and
               "가입 없이 둘러보기" in page.inner_text("#guestHome .g68-eyebrow"))
            ok(nm + " — 둘러보기에는 알림 숫자가 없다", g["dotShown"] is False, g["dotShown"])
            ok(nm + " — 둘러보기에서 알림을 누르면 가입 시트",
               (page.eval_on_selector("#btnNotif", "el => el.click()"), page.wait_for_timeout(600),
                page.eval_on_selector("#gateSheet", "el => el.classList.contains('is-open')"))[2])
            page.eval_on_selector("#suBack", "el => el.click()")
            page.wait_for_timeout(400)
            page.screenshot(path=os.path.join(SHOT, "v69_guest_%s_%d_%s.png" % (TAG, w, theme)))

            # 보호자
            page.goto(URL)
            page.wait_for_function("window.__ttokttokBooted === true", timeout=25000)
            page.wait_for_timeout(300)
            page.eval_on_selector('[data-login="customer"]', "el => el.click()")
            page.wait_for_timeout(2400)
            g2 = page.evaluate(GEOM)
            ok(nm + " — 탭바는 뒤 내용이 비치지 않는다(알파 ≥ .98)", (g2["barAlpha"] or 0) >= 0.98, g2["barBg"])
            ok(nm + " — 머리말도 같은 유리", (g2["headAlpha"] or 0) >= 0.98, g2["headAlpha"])
            ok(nm + " — 흐림은 유지(blur 20px)", "blur(20px)" in (g2["barBlur"] or ""), g2["barBlur"])
            ok(nm + " — 가로 넘침 0", g2["win"] <= 1, g2["win"])
            if g2.get("pillR"):
                ok(nm + " — 모드 알약이 화면 안", g2["pillR"] <= w - 4, g2["pillR"])
            page.screenshot(path=os.path.join(SHOT, "v69_home_%s_%d_%s.png" % (TAG, w, theme)))

            # 선생님 찾기
            page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]', "el => el.click()")
            page.wait_for_timeout(900)
            t = page.evaluate(TOOLS)
            ok(nm + " — 보기 전환·정렬이 한 줄", t["sameRow"] is True, [t["tvTop"], t["filtersTop"]])
            ok(nm + " — 선택 알약이 고른 칸을 덮는다(±2px)", abs(t["thumbW"] - t["onW"]) <= 2, [t["thumbW"], t["onW"]])
            ok(nm + " — 정렬 오른쪽 끝이 화면 안", t["tsR"] <= w - 4, t["tsR"])
            ok(nm + " — 전문분야는 알약 칩", t["chipRadius"] in ("999px", "18px", "16px") and "rgb" in t["chipBg"],
               [t["chipRadius"], t["chipBg"]])
            page.screenshot(path=os.path.join(SHOT, "v69_teachers_%s_%d_%s.png" % (TAG, w, theme)))

            # 예약 진행 바
            page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="booking"]', "el => el.click()")
            page.wait_for_timeout(800)
            p2 = page.evaluate(PROG)
            ok(nm + " — 진행 표시 1/4", (p2["count"] or "").strip() == "1/4", p2["count"])
            ok(nm + " — 네 칸 중 한 칸만 찬다(약 25%)", p2["trackW"] and 0.18 <= (p2["fillW"] / p2["trackW"]) <= 0.30,
               [p2["trackW"], p2["fillW"]])
            ok(nm + " — 칸 나눔은 트랙에만", p2["masked"] is True and p2["spanMask"] is False, [p2["masked"], p2["spanMask"]])
            page.screenshot(path=os.path.join(SHOT, "v69_booking_%s_%d_%s.png" % (TAG, w, theme)))

            # 내 정보
            page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="mypage"]', "el => el.click()")
            page.wait_for_timeout(800)
            m = page.evaluate(MYPAGE)
            ok(nm + " — 이용 가이드는 인사 카드 안", m["inTop"] is True)
            ok(nm + " — 목록은 8줄", m["rows"] == 8, m["rows"])
            ok(nm + " — 이용 가이드 44px 이상·셰브론", m["guideH"] >= 44 and m["guideChev"] is True, [m["guideH"], m["guideChev"]])
            page.screenshot(path=os.path.join(SHOT, "v69_mypage_%s_%d_%s.png" % (TAG, w, theme)))

            ok(nm + " — JS 오류 0", not errs, errs[:2])
            ctx.close()
        b.close()
    print("\nRESULT: %d passed, %d failed" % (passed, failed))
    if failures:
        print("FAILURES:")
        for f in failures:
            print(" - " + f)
        sys.exit(1)


main()
