#!/usr/bin/env python3
"""v67 · 둘러보기(.guest-bar) 찌그러짐 긴급 수정 라이브 검증 (로컬 빌드 index.html).

사용자 제보(2026-12-02 08:29, 아이폰 Safari · v66): 둘러보기로 들어가면 상단 띠의 안내문이
한 글자씩 세로로 찌그러지고 '가입하기' 버튼이 가로를 독점하며, 띠 높이가 529px까지 늘어나
본문을 밀어냈다. 원인은 기본 .btn{width:100%} 를 .guest-bar .btn 의 flex:0 0 auto 가
되돌리지 않은 것(flex-basis:auto → 컨테이너 폭 100%).

확인하는 것
  · 320·390·667(가로)·1280 × 라이트/다크 × 보통/아주 크게에서 띠가 한두 줄로 단정하다
    (안내문 칸 140px 이상 · 문구 3줄 이하 · 버튼 120px 이하 · 띠 높이 100px 이하 · 가로 넘침 0)
  · 둘러보기에서 홈·선생님은 열리고 예약·일지·내 정보는 가입 안내로 잠긴다
  · '가입하기'가 가입 흐름을 연다
  · 단가·수수료·정산·시드 예약은 그대로

실행: python3 tests/live_check_v67.py
결과: preview/v67_guest_*.png · 마지막 줄 "RESULT: N passed, 0 failed"
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB

from playwright.sync_api import sync_playwright  # noqa: E402

URL = "file://" + os.path.join(ROOT, "index.html") + "?intro=0&skipTutorial=1&auth=demo"
SHOT = os.path.join(ROOT, "preview")

ok_count = 0
bad = []


def ok(name, cond, detail=""):
    global ok_count
    if cond:
        ok_count += 1
        print("  ✓", name)
    else:
        bad.append(name + (" :: " + str(detail) if detail else ""))
        print("  ✗", name, detail)


GEOM = """() => {
  const bar = document.getElementById('guestBar');
  const txt = bar.querySelector('.gb-text');
  const btn = bar.querySelector('.btn');
  const bb = bar.getBoundingClientRect(), tb = txt.getBoundingClientRect(), nb = btn.getBoundingClientRect();
  const lh = parseFloat(getComputedStyle(txt).lineHeight) || 16;
  return {vw: window.innerWidth, vh: window.innerHeight, docW: document.documentElement.scrollWidth,
    shown: getComputedStyle(bar).display !== 'none' && bb.height > 1,
    barH: Math.round(bb.height), barT: Math.round(bb.top),
    txtW: Math.round(tb.width), txtR: Math.round(tb.right),
    lines: Math.max(1, Math.round(tb.height / lh)),
    btnW: Math.round(nb.width), btnL: Math.round(nb.left), btnR: Math.round(nb.right),
    btnCssW: getComputedStyle(btn).width, btnWrap: getComputedStyle(btn).whiteSpace,
    text: txt.textContent.replace(/\\s+/g, ' ').trim(), label: btn.textContent.trim(),
    active: (document.querySelector('.screen.is-active') || {}).id || '',
    mode: document.body.className};
}"""


def main():
    os.makedirs(SHOT, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])

        def ctx_for(w, h, theme="light", scale="md"):
            mob = w <= 500
            ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=2,
                                      is_mobile=mob, has_touch=mob, locale="ko-KR")
            ctx.add_init_script(
                "try{localStorage.setItem('ttokttok_theme_v1','%s');"
                "localStorage.setItem('ttokttok_textsize_v1','%s');"
                "localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}" % (theme, scale))
            return ctx

        def enter_guest(pg):
            pg.goto(URL)
            pg.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
            pg.wait_for_timeout(260)
            pg.eval_on_selector('[data-login="demo"]', "el => el.click()")
            pg.wait_for_timeout(620)

        def snap(pg, name):
            pg.screenshot(path=os.path.join(SHOT, name + ".png"))

        # ── 1) 뷰포트 × 테마 × 글자 크기 — 띠 계약 ─────────────────────────
        cases = [(320, 568, "light", "md"), (320, 568, "dark", "md"),
                 (390, 844, "light", "md"), (390, 844, "dark", "md"),
                 (1280, 900, "light", "md"), (1280, 900, "dark", "md"),
                 (320, 568, "light", "xl"), (390, 844, "dark", "xl"),
                 (667, 375, "light", "md"), (844, 390, "dark", "md")]
        for w, h, theme, scale in cases:
            c = ctx_for(w, h, theme, scale)
            pg = c.new_page()
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            enter_guest(pg)
            g = pg.evaluate(GEOM)
            nm = "%d%s·%s" % (w, ("아주크게" if scale == "xl" else ""), ("다크" if theme == "dark" else "라이트"))
            ok("%s — 둘러보기 띠가 보인다" % nm, g["shown"] is True, g)
            ok("%s — 안내문 칸 140px 이상(찌그러짐 없음)" % nm, g["txtW"] >= 140, g["txtW"])
            ok("%s — 안내문 3줄 이하" % nm, 1 <= g["lines"] <= 3, g["lines"])
            ok("%s — 띠 높이 100px 이하(본문을 밀지 않음)" % nm, 0 < g["barH"] <= 100, g["barH"])
            ok("%s — 가입하기 120px 이하(가로 독점 없음)" % nm, 40 <= g["btnW"] <= 120, g["btnW"])
            ok("%s — 버튼이 안내문 오른쪽·화면 안" % nm,
               g["btnL"] >= g["txtR"] - 1 and g["btnR"] <= w - 6, [g["btnL"], g["txtR"], g["btnR"]])
            ok("%s — 가로 넘침 0" % nm, g["docW"] <= w + 1, g["docW"])
            ok("%s — 문구·버튼 그대로" % nm,
               "미가입 둘러보기" in g["text"] and g["label"] == "가입하기", [g["text"][:20], g["label"]])
            ok("%s — JS 오류 0" % nm, not errs, errs[:2])
            snap(pg, "v67_guest_%d_%s%s" % (w, theme, "_xl" if scale == "xl" else ""))
            c.close()

        # ── 2) 390 — 홈 → 선생님 → 잠금(예약·일지·내 정보) → 가입하기 ─────────
        c = ctx_for(390, 844, "light", "md")
        pg = c.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        enter_guest(pg)
        g = pg.evaluate(GEOM)
        ok("390 — 둘러보기 홈 진입·mode-guest", g["active"] == "screen-home" and "mode-guest" in g["mode"], g)
        snap(pg, "v67_guest_home_390")
        pg.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]', "el => el.click()")
        pg.wait_for_timeout(650)
        g = pg.evaluate(GEOM)
        ok("390 선생님 — 열린다", g["active"] == "screen-teachers", g["active"])
        ok("390 선생님 — 띠 단정", g["txtW"] >= 140 and g["btnW"] <= 120 and g["lines"] <= 3, g)
        snap(pg, "v67_guest_teachers_390")
        for tab, ko in (("booking", "예약"), ("journal", "일지"), ("mypage", "내 정보")):
            pg.evaluate("() => { const t = document.querySelector('.tabbar[data-mode=\"customer\"] .tabbtn[data-tab=\"%s\"]'); if (t) t.click(); }" % tab)
            pg.wait_for_timeout(520)
            gd = pg.evaluate("""() => { const gs = document.getElementById('gateSheet');
              return {guard: window.__ttokttokRoleGuard || null,
                      sheetOpen: gs ? gs.getBoundingClientRect().height > 100 : false,
                      barH: Math.round(document.getElementById('guestBar').getBoundingClientRect().height)}; }""")
            ok("390 %s — 가입 안내로 잠긴다" % ko,
               bool(gd["guard"]) and gd["guard"].get("blocked") == tab and gd["sheetOpen"], gd)
            ok("390 %s — 잠긴 화면에서도 띠 높이 100px 이하" % ko, 0 < gd["barH"] <= 100, gd["barH"])
            snap(pg, "v67_guest_lock_390_%s" % tab)
            pg.evaluate("() => { const b = document.querySelector('#gateSheet [data-sheet-close]'); if (b) b.click(); }")
            pg.wait_for_timeout(280)
            pg.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="home"]', "el => el.click()")
            pg.wait_for_timeout(320)
        pg.eval_on_selector("[data-guest-signup]", "el => el.click()")
        pg.wait_for_timeout(560)
        su = pg.evaluate("""() => ({open: document.getElementById('gateSheet').getBoundingClientRect().height > 100,
          signup: !!document.querySelector('#signupFlow .su:not([hidden])')})""")
        ok("390 — '가입하기'가 가입 흐름을 연다", su["open"] and su["signup"], su)
        snap(pg, "v67_guest_signup_390")
        ok("390 — JS 오류 0", not errs, errs[:2])
        c.close()

        # ── 3) 1280 — 띠는 화면 폭을 다 쓰지 않는다(안내문 한 줄·버튼 오른쪽) ──
        c = ctx_for(1280, 900, "light", "md")
        pg = c.new_page()
        enter_guest(pg)
        g = pg.evaluate(GEOM)
        ok("1280 — 안내문 한 줄", g["lines"] == 1, g["lines"])
        ok("1280 — 버튼은 오른쪽 끝(안내문이 남는 폭을 쓴다)", g["btnR"] >= 1100 and g["btnW"] <= 120, g)
        c.close()

        # ── 4) 정책 숫자 ─────────────────────────────────────────────────
        html = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
        ok("meta app-version v67", '<meta name="app-version" content="v67">' in html)
        ok("단가 90,000원 표기", "90,000원" in html)
        ok("선생님 70,000원·수수료 22.2%", "70,000원" in html and "22.2%" in html)
        ok("시드 예약 TT-261021-7302", "TT-261021-7302" in html)

        browser.close()

    print("\nRESULT: %d passed, %d failed" % (ok_count, len(bad)))
    if bad:
        print("FAILURES:")
        for b in bad:
            print(" -", b)
        sys.exit(1)


if __name__ == "__main__":
    main()
