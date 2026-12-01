#!/usr/bin/env python3
"""v62 대표 스크린샷 — 첫 화면(히어로)·로그인/예약 시트 분기·처음 안내(미리보기 카드).

실행: python3 tests/live_check_v62.py
결과: preview/v62_*.png (320·390·1280 × 라이트/다크)
문자를 보내지 않는다(번호 입력까지만).
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB

from playwright.sync_api import sync_playwright  # noqa: E402

URL = "file://" + os.path.join(ROOT, "index.html")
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


def main():
    os.makedirs(SHOT, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])

        def ctx_for(w, h, theme="light"):
            mob = w <= 500
            ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=2,
                                      is_mobile=mob, has_touch=mob, locale="ko-KR")
            ctx.add_init_script(
                "try{localStorage.setItem('ttokttok_theme_v1','%s');"
                "localStorage.setItem('ttokttok_textsize_v1','md');"
                "localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}" % theme)
            return ctx

        def boot(pg, extra=""):
            pg.goto(URL + "?intro=0&skipTutorial=1" + extra)
            pg.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
            pg.wait_for_timeout(360)

        def snap(pg, name):
            pg.screenshot(path=os.path.join(SHOT, name + ".png"))
            print("  · shot", name)

        # ── 1) 첫 화면 320·390·1280 × 라이트/다크 ─────────────────────
        for w, h in ((320, 640), (390, 844), (1280, 900)):
            for theme in ("light", "dark"):
                ctx = ctx_for(w, h, theme)
                pg = ctx.new_page()
                boot(pg)
                snap(pg, "v62_gate_%d_%s" % (w, theme))
                ok("첫 화면 %d/%s — 히어로 문구" % (w, theme),
                   "면허를 확인한 선생님" in pg.inner_text(".hero64-cap"))
                ok("첫 화면 %d/%s — 주/보조 CTA" % (w, theme),
                   pg.inner_text("#gateCta").strip() == "예약하기" and pg.is_visible("#gateCall"))
                ok("첫 화면 %d/%s — 한 판에 들어옴" % (w, theme),
                   pg.evaluate("() => { const g = document.getElementById('entryGate'); return g.scrollHeight <= g.clientHeight + 1; }"))
                ok("첫 화면 %d/%s — 가로 넘침 없음" % (w, theme),
                   pg.evaluate("() => document.documentElement.scrollWidth") <= w + 1)
                ctx.close()

        # ── 2) 예약 시작 시트 vs 로그인 시트 ────────────────────────
        ctx = ctx_for(390, 844)
        pg = ctx.new_page()
        boot(pg)
        pg.eval_on_selector("#gateCta", "el => el.click()")
        pg.wait_for_timeout(420)
        snap(pg, "v62_sheet_signup_390")
        ok("예약하기 → 「예약 시작하기」", pg.inner_text("#gateSheetTitle").strip() == "예약 시작하기")
        ok("예약 시트 부제", "세 화면" in pg.inner_text("#gateSheetDesc"))
        pg.eval_on_selector("#gateSheet [data-gate-close]", "el => el.click()")
        pg.wait_for_timeout(350)
        pg.eval_on_selector("#gateSignupLink", "el => el.click()")
        pg.wait_for_timeout(420)
        snap(pg, "v62_sheet_login_390")
        ok("로그인 링크 → 「로그인」", pg.inner_text("#gateSheetTitle").strip() == "로그인")
        ok("로그인 시트 부제", "10초" in pg.inner_text("#gateSheetDesc"))
        ok("로그인 시트 — 번호 칸 자동 초점",
           pg.evaluate("() => document.activeElement && document.activeElement.id") == "suPhone")
        # 숫자 입력 → 포맷
        pg.fill("#suPhone", "01092188577")
        pg.wait_for_timeout(160)
        ok("번호 자동 하이픈", pg.input_value("#suPhone") == "010-9218-8577", pg.input_value("#suPhone"))
        ctx.close()

        # ── 3) 처음 안내(튜토리얼) 3단계 ────────────────────────────
        ctx = ctx_for(390, 844)
        pg = ctx.new_page()
        pg.goto(URL + "?intro=0&tutorial=1")
        pg.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
        pg.wait_for_timeout(420)
        pg.eval_on_selector("#gateCta", "el => el.click()")
        pg.wait_for_timeout(260)
        pg.eval_on_selector('[data-login="customer"]', "el => el.click()")
        pg.wait_for_timeout(1500)
        ok("처음 안내가 열린다", pg.eval_on_selector("#tutorial", "el => el.classList.contains('is-open')"))
        snap(pg, "v62_tut_step1_390")
        ok("1단계 — 미리보기 카드 3장", pg.eval_on_selector_all("#tutTrack [data-tut-step='1'] .tut-pv .pv", "els => els.length") == 3)
        ok("1단계 — 선생님 카드 미리보기", "박서연 선생님" in pg.inner_text(".pv-card"))
        pg.eval_on_selector("[data-tut-next]", "el => el.click()")
        pg.wait_for_timeout(520)
        snap(pg, "v62_tut_step2_390")
        ok("2단계 — 글자 크기 미리보기 카드", pg.is_visible(".tut-pvcard #tutPreview"))
        pg.eval_on_selector("[data-tut-next]", "el => el.click()")
        pg.wait_for_timeout(520)
        snap(pg, "v62_tut_step3_390")
        ok("3단계 — 테마 미리보기", pg.is_visible(".tut-themepv .tp-dark"))
        ctx.close()

        # ── 4) 다크 모드 시트 ───────────────────────────────────────
        ctx = ctx_for(390, 844, "dark")
        pg = ctx.new_page()
        boot(pg)
        pg.eval_on_selector("#gateSignupLink", "el => el.click()")
        pg.wait_for_timeout(420)
        snap(pg, "v62_sheet_login_390_dark")
        ctx.close()

        browser.close()

    print("\n=== v62 live: %d 통과 / %d 실패 ===" % (ok_count, len(bad)))
    if bad:
        for b in bad:
            print("  -", b)
        sys.exit(1)


if __name__ == "__main__":
    main()
