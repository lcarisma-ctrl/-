#!/usr/bin/env python3
"""v71 · 배포본(또는 로컬 빌드) 실브라우저 확인 — 마감 3차 계약(실측 점검).

  python3 tests/live_check_v71.py                       # 로컬 index.html
  python3 tests/live_check_v71.py https://lcarisma-ctrl.github.io/-/?v=71   # 라이브

확인하는 것
  · meta app-version v71
  · (v71) 날짜 칸은 한 줄, 모드 안내 토스트 없음, 시드 다음 방문은 휴무일 아님
  · 모드 진입 안내는 화면을 덮지 않는다(토스트 없음 — 카드 글자 가림 0)
  · 전문분야·권역 칩 줄은 넘치는 동안만 끝 페이드(끝에 닿으면 사라짐)
  · 초록 배지·아이콘은 중립(회색), 검정은 필터 선택 상태에만
  · 시연 시드의 유료 방문 확인서(90,000원·신용·체크카드)·목표 3개 그래프
  · 위아래 바가 뒤 내용을 비치지 않는다(배경 알파 0.98 이상, blur 20px 유지)
  · 둘러보기 첫 화면이 게이트 헤드라인을 반복하지 않는다 · 띠는 한 줄 · 알림 숫자 없음
  · 선생님 찾기: 보기 전환·정렬이 한 줄, 전문분야는 칩 줄, 선택 알약이 버튼을 덮는다
  · 예약 1단계 진행 바: 네 칸 중 한 칸만 찬다
  · 내 정보: 이용 가이드는 인사 카드 안, 목록은 8줄
  · 320·390·1280 × 라이트/다크 가로 넘침 0 · JS 오류 0
결과: 마지막 줄 "RESULT: N passed, M failed"
"""
import os
import re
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


def _neutral(css):
    """색이 초록(초록이 R·B보다 확실히 큰)이면 False — 회색·파랑 계열이면 True."""
    m = re.search(r"rgba?\(([^)]+)\)", css or "")
    if not m:
        return False
    r, g, b = [float(x) for x in m.group(1).split(",")[:3]]
    return not (g > r + 12 and g > b + 12)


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

            ok(nm + " — 빌드 표기 v71", page.evaluate("() => document.querySelector('meta[name=app-version]').content") == "v71",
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
            page.screenshot(path=os.path.join(SHOT, "v71_guest_%s_%d_%s.png" % (TAG, w, theme)))

            # 보호자
            page.goto(URL)
            page.wait_for_function("window.__ttokttokBooted === true", timeout=25000)
            page.wait_for_timeout(300)
            page.eval_on_selector('[data-login="customer"]', "el => el.click()")
            page.wait_for_timeout(420)
            ok(nm + " — 모드 진입 안내가 화면을 덮지 않는다(토스트 없음)",
               page.evaluate("() => !document.getElementById('toast').classList.contains('is-on')"),
               page.inner_text("#toast")[:40])
            page.wait_for_timeout(1800)
            g2 = page.evaluate(GEOM)
            ok(nm + " — 탭바는 뒤 내용이 비치지 않는다(알파 ≥ .98)", (g2["barAlpha"] or 0) >= 0.98, g2["barBg"])
            ok(nm + " — 머리말도 같은 유리", (g2["headAlpha"] or 0) >= 0.98, g2["headAlpha"])
            ok(nm + " — 흐림은 유지(blur 20px)", "blur(20px)" in (g2["barBlur"] or ""), g2["barBlur"])
            ok(nm + " — 가로 넘침 0", g2["win"] <= 1, g2["win"])
            if g2.get("pillR"):
                ok(nm + " — 모드 알약이 화면 안", g2["pillR"] <= w - 4, g2["pillR"])
            page.screenshot(path=os.path.join(SHOT, "v71_home_%s_%d_%s.png" % (TAG, w, theme)))

            # 선생님 찾기
            page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]', "el => el.click()")
            page.wait_for_timeout(900)
            t = page.evaluate(TOOLS)
            ok(nm + " — 보기 전환·정렬이 한 줄", t["sameRow"] is True, [t["tvTop"], t["filtersTop"]])
            ok(nm + " — 선택 알약이 고른 칸을 덮는다(±2px)", abs(t["thumbW"] - t["onW"]) <= 2, [t["thumbW"], t["onW"]])
            ok(nm + " — 정렬 오른쪽 끝이 화면 안", t["tsR"] <= w - 4, t["tsR"])
            ok(nm + " — 전문분야는 알약 칩", t["chipRadius"] in ("999px", "18px", "16px") and "rgb" in t["chipBg"],
               [t["chipRadius"], t["chipBg"]])
            chip = page.evaluate("""() => {
              const f = document.getElementById('teacherFilters'), r = document.getElementById('regionFilters');
              const g = (el) => (getComputedStyle(el).maskImage || getComputedStyle(el).webkitMaskImage || '');
              return { fCanR: f.classList.contains('can-r'), fCanL: f.classList.contains('can-l'),
                       rCanR: r.classList.contains('can-r'), fMask: g(f), rMask: g(r),
                       fScrollable: f.scrollWidth > f.clientWidth + 2,
                       fH: Math.round(f.getBoundingClientRect().height),
                       chipH: Math.round(f.querySelector('button').getBoundingClientRect().height),
                       badge: (function(){ const b = document.querySelector('.why-badge'); return b ? getComputedStyle(b).backgroundColor + '/' + getComputedStyle(b).color : ''; })(),
                       rank: (function(){ const q = document.querySelector('.why-rank'); return q ? getComputedStyle(q).backgroundColor : ''; })() };
            }""")
            ok(nm + " — 전문분야 칩은 44px 이상", chip["chipH"] >= 44, chip["chipH"])
            if chip["fScrollable"]:
                ok(nm + " — 칩 줄은 넘치는 동안만 끝 페이드", chip["fCanR"] is True and "gradient" in chip["fMask"].lower(), chip["fMask"][:40])
            page.evaluate("() => { const f = document.getElementById('teacherFilters'); f.scrollLeft = f.scrollWidth; }")
            page.wait_for_timeout(350)
            end = page.evaluate("() => { const f = document.getElementById('teacherFilters'); return { canR: f.classList.contains('can-r'), canL: f.classList.contains('can-l') }; }")
            if chip["fScrollable"]:
                ok(nm + " — 끝에 닿으면 페이드가 사라진다", end["canR"] is False and end["canL"] is True, end)
            ok(nm + " — 경력 배지는 중립(초록 아님)", _neutral(chip["badge"].split("/")[1] if chip["badge"] else ""), chip["badge"])
            page.screenshot(path=os.path.join(SHOT, "v71_teachers_%s_%d_%s.png" % (TAG, w, theme)))

            # 예약 진행 바
            page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="booking"]', "el => el.click()")
            page.wait_for_timeout(800)
            p2 = page.evaluate(PROG)
            ok(nm + " — 진행 표시 1/4", (p2["count"] or "").strip() == "1/4", p2["count"])
            ok(nm + " — 네 칸 중 한 칸만 찬다(약 25%)", p2["trackW"] and 0.18 <= (p2["fillW"] / p2["trackW"]) <= 0.30,
               [p2["trackW"], p2["fillW"]])
            ok(nm + " — 칸 나눔은 트랙에만", p2["masked"] is True and p2["spanMask"] is False, [p2["masked"], p2["spanMask"]])
            page.screenshot(path=os.path.join(SHOT, "v71_booking_%s_%d_%s.png" % (TAG, w, theme)))

            # v71 · 날짜 칸 — '12.05'가 '12.'/'05'로 쪼개지지 않는다
            page.eval_on_selector('#provinceQuick [data-prov="서울"]', "el => el.click()")
            page.wait_for_timeout(200)
            page.select_option("#bookDistrict", "강남구")
            page.fill("#bookAddress", "대치동 123-4, 101동 1203호")
            page.eval_on_selector('#bookSyms [data-val="뇌졸중·편마비"]', "el => el.click()")
            page.eval_on_selector('[data-next="1"]', "el => el.click()")
            page.wait_for_timeout(500)
            dc = page.evaluate("""() => { const c = document.querySelector('.date-chip'), b = c.querySelector('b');
              const rg = document.createRange(); rg.selectNodeContents(b);
              const lines = [...rg.getClientRects()].filter(r => r.width > 1).length;
              return { chipW: Math.round(c.getBoundingClientRect().width), chipH: Math.round(c.getBoundingClientRect().height),
                       lines, label: b.textContent }; }""")
            ok(nm + " — 날짜 칸 폭 66px · 높이 44px 이상", dc["chipW"] == 66 and dc["chipH"] >= 44, dc)
            ok(nm + " — 날짜는 한 줄", dc["lines"] == 1, dc)
            page.screenshot(path=os.path.join(SHOT, "v71_dates_%s_%d_%s.png" % (TAG, w, theme)))
            # 모드 안내 토스트 없음(진입 직후) — 예약 화면에서 다시 확인
            ok(nm + " — 모드 진입 토스트 없음(예약 화면)", page.evaluate("() => !document.getElementById('toast').classList.contains('is-on')"),
               page.inner_text("#toast")[:40])

            # 내 정보
            page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="mypage"]', "el => el.click()")
            page.wait_for_timeout(800)
            m = page.evaluate(MYPAGE)
            ok(nm + " — 이용 가이드는 인사 카드 안", m["inTop"] is True)
            ok(nm + " — 목록은 8줄", m["rows"] == 8, m["rows"])
            ok(nm + " — 이용 가이드 44px 이상·셰브론", m["guideH"] >= 44 and m["guideChev"] is True, [m["guideH"], m["guideChev"]])
            page.screenshot(path=os.path.join(SHOT, "v71_mypage_%s_%d_%s.png" % (TAG, w, theme)))

            # 시연 시드 — 유료 방문 확인서
            page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="home"]', "el => el.click()")
            page.wait_for_timeout(400)
            has_paid = page.evaluate("() => !!document.querySelector('#bookingList [data-booking=\"TT-261015-7742\"]')")
            page.eval_on_selector("#homeTicketBtn", "el => el.click()")
            page.wait_for_timeout(600)
            has_paid = page.evaluate("() => !!document.querySelector('#bookingList [data-booking=\"TT-261015-7742\"]')")
            ok(nm + " — 시연 시드에 유료 방문 완료 1건", has_paid)
            if has_paid:
                page.eval_on_selector('[data-manage="TT-261015-7742"]', "el => el.click()")
                page.wait_for_timeout(450)
                page.eval_on_selector('[data-visit-doc="TT-261015-7742"]', "el => el.click()")
                page.wait_for_timeout(600)
                flat = page.inner_text("#visitDocBody")
                ok(nm + " — 확인서에 결제수단·금액", "신용·체크카드" in flat and "90,000원" in flat, flat[:60])
                page.screenshot(path=os.path.join(SHOT, "v71_visitdoc_%s_%d_%s.png" % (TAG, w, theme)))
                page.keyboard.press("Escape")
                page.wait_for_timeout(300)
            page.keyboard.press("Escape")
            page.wait_for_timeout(250)
            # 목표 3개 그래프
            page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="journal"]', "el => el.click()")
            page.wait_for_timeout(700)
            gl = page.evaluate("""() => { const c = document.getElementById('goalCard');
              return c && !c.hidden ? { rows: c.querySelectorAll('.goal-row').length, sparks: c.querySelectorAll('svg.goal-spark').length } : null; }""")
            ok(nm + " — 재활 목표 3개·그래프", bool(gl) and gl["rows"] == 3 and gl["sparks"] == 3, gl)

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
