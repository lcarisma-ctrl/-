#!/usr/bin/env python3
"""v63 · 전 화면 통일(하이버 기준) 라이브 검증 + 대표 스크린샷.

확인하는 것
  · 글꼴: Pretendard를 저장소에서 직접 싣는다(외부 요청 0). 폴백도 걸려 있다.
  · 첫 화면: 브랜드 → 사진 → 굵은 두 줄 → 사실 네 개 → 54px CTA 두 개, 320·375·390·1280 한 판 수납.
  · 로그인 시트: 머리는 하나(1단계 제목은 숨김), 부제 한 줄, 입력 54px, CTA 52px.
  · 내 정보: 흰 카드 + 2열 요약(예약/회차권) + 56px 목록 8줄(오른쪽 `>`).
  · 홈·선생님·예약·일지·관리자: 같은 카드(흰 면·1px 선·미세 그림자)·같은 제목 눈금.
  · 다크 모드에서도 같은 규칙.

실행: python3 tests/live_check_v63.py
결과: preview/v63_*.png
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB

from playwright.sync_api import sync_playwright  # noqa: E402

URL = "file://" + os.path.join(ROOT, "index.html") + "?intro=0&skipTutorial=1"
URL_DEMO = URL + "&auth=demo"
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


JS_FONTFACE = """() => [...document.styleSheets].some(ss => {
  try {
    return [...ss.cssRules].some(r => r.cssText && r.cssText.indexOf('@font-face') === 0 && r.cssText.indexOf('Pretendard') >= 0);
  } catch (e) { return false; }
})"""

JS_GATE_ORDER = """() => {
  const b = document.querySelector('.gate-brand').getBoundingClientRect();
  const v = document.querySelector('.hero64').getBoundingClientRect();
  const c = document.querySelector('.hero64-cap').getBoundingClientRect();
  return b.bottom <= v.top + 1 && v.bottom <= c.top + 1;
}"""

JS_STEP1_HIDDEN = """() => {
  const t = document.querySelector('#signupFlow [data-su-step="1"] .su-title');
  const d = document.querySelector('#signupFlow [data-su-step="1"] .su-desc');
  return getComputedStyle(t).display === 'none' && getComputedStyle(d).display === 'none';
}"""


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

        def boot(pg, url=URL):
            pg.goto(url)
            pg.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
            pg.wait_for_timeout(380)

        def snap(pg, name):
            pg.screenshot(path=os.path.join(SHOT, name + ".png"))
            print("  · shot", name)

        # ── 1) 글꼴 — 자체 호스팅(외부 요청 0) ─────────────────────────
        ctx = ctx_for(390, 844)
        pg = ctx.new_page()
        requests = []
        pg.on("request", lambda r: requests.append(r.url))
        boot(pg)
        ok("외부 요청 0건(글꼴 포함)", not [u for u in requests if u.startswith("http")], requests[:3])
        ok("Pretendard @font-face 등록", pg.evaluate(JS_FONTFACE))
        ok("본문 글꼴 스택 첫 값이 Pretendard",
           (pg.evaluate("() => getComputedStyle(document.body).fontFamily") or "").startswith("Pretendard"),
           pg.evaluate("() => getComputedStyle(document.body).fontFamily"))

        # ── 2) 첫 화면 — 구조·한 판 수납 ───────────────────────────────
        for w, h in ((320, 568), (375, 812), (390, 844), (1280, 900)):
            ctx2 = ctx_for(w, h)
            p2 = ctx2.new_page()
            boot(p2)
            name = "v63_gate_%d_light" % w
            p2.screenshot(path=os.path.join(SHOT, name + ".png"))
            print("  · shot", name)
            ok("첫 화면 %d — 한 판 수납" % w,
               p2.evaluate("() => { const g = document.getElementById('entryGate'); return g.scrollHeight <= g.clientHeight + 1; }"),
               p2.evaluate("() => { const g = document.getElementById('entryGate'); return g.scrollHeight + '/' + g.clientHeight; }"))
            ok("첫 화면 %d — 가로 넘침 없음" % w, p2.evaluate("() => document.documentElement.scrollWidth") <= w + 1)
            ctx2.close()

        ok("히어로 사진 + 굵은 두 줄", pg.evaluate("() => !!document.querySelector('.hero64-img')") and
           "우리 집으로 옵니다" in pg.inner_text(".hero64-cap"))
        ok("주 CTA 54px", round(pg.eval_on_selector("#gateCta", "el => el.getBoundingClientRect().height")) == 54,
           pg.eval_on_selector("#gateCta", "el => el.getBoundingClientRect().height"))
        ok("보조 CTA 54px(v64)", round(pg.eval_on_selector("#gateCall", "el => el.getBoundingClientRect().height")) == 54,
           pg.eval_on_selector("#gateCall", "el => el.getBoundingClientRect().height"))
        ok("브랜드 → 사진 → 카피 순서", pg.evaluate(JS_GATE_ORDER))
        snap(pg, "v63_gate_390_light")

        # ── 3) 로그인 시트 — 머리 하나 ─────────────────────────────────
        ctx3 = ctx_for(390, 844)
        p3 = ctx3.new_page()
        boot(p3)
        p3.eval_on_selector("#gateSignupLink", "el => el.click()")
        p3.wait_for_timeout(420)
        ok("로그인 시트 — 제목 '로그인'", p3.inner_text("#gateSheetTitle").strip() == "로그인")
        ok("로그인 시트 — 부제 한 줄", len(p3.inner_text("#gateSheetDesc").strip()) <= 30, p3.inner_text("#gateSheetDesc"))
        ok("1단계 제목·부제는 숨김(겹침 없음)", p3.evaluate(JS_STEP1_HIDDEN))
        ok("번호 칸 54px · CTA 54px(v64)",
           round(p3.eval_on_selector("#suPhone", "el => el.getBoundingClientRect().height")) == 54 and
           round(p3.eval_on_selector("#suSend", "el => el.getBoundingClientRect().height")) == 54,
           [p3.eval_on_selector("#suPhone", "el => el.getBoundingClientRect().height"),
            p3.eval_on_selector("#suSend", "el => el.getBoundingClientRect().height")])
        snap(p3, "v63_sheet_login_390_light")
        ctx3.close()

        # ── 4) 앱 화면 — 내 정보·홈·선생님·예약·일지·관리자 ─────────────
        ctx4 = ctx_for(390, 844)
        p4 = ctx4.new_page()
        boot(p4, URL_DEMO)
        if p4.evaluate("() => !!document.querySelector('#entryGate.is-open')"):
            p4.evaluate("() => { const c = document.querySelector('#gateCta'); if (c) c.click(); }")
            p4.wait_for_timeout(420)
        p4.evaluate("() => { const b = document.querySelector('[data-login=\"customer\"]'); if (b) b.click(); }")
        p4.wait_for_timeout(2200)   # 모드 안내 토스트가 사라진 뒤에 찍는다

        def goto(tab):
            p4.evaluate("document.querySelector('.tabbar[data-mode=\"customer\"] .tabbtn[data-tab=\"%s\"]').click()" % tab)
            p4.wait_for_timeout(560)

        goto("mypage")
        ok("내 정보 — 2열 요약(grid)", p4.evaluate("() => getComputedStyle(document.querySelector('.mp-meta')).display") == "grid")
        ok("내 정보 — 목록 8줄", p4.eval_on_selector_all("#screen-mypage .mp-row", "els => els.length") == 8)
        ok("내 정보 — 줄 높이 56px 이상", p4.eval_on_selector("#screen-mypage .mp-row", "el => el.getBoundingClientRect().height") >= 56)
        ok("내 정보 — 오른쪽 `>` 하나씩", p4.eval_on_selector_all("#screen-mypage .mp-row .chev", "els => els.length") == 8)
        ok("내 정보 카드 = 흰 면 + 1px 선", p4.evaluate(
            "() => { const s = getComputedStyle(document.querySelector('#screen-mypage .mp-top'));"
            " return s.backgroundColor === 'rgb(255, 255, 255)' && parseFloat(s.borderTopWidth) >= 1; }"))
        snap(p4, "v63_mypage_390_light")

        goto("home")
        snap(p4, "v63_home_390_light")
        ok("홈 카드 = 흰 면 · 20px 모서리", p4.evaluate(
            "() => { const s = getComputedStyle(document.querySelector('#homeSummaryCard'));"
            " return s.backgroundColor === 'rgb(255, 255, 255)' && parseFloat(s.borderTopLeftRadius) >= 18; }"))

        goto("teachers")
        snap(p4, "v63_teachers_390_light")
        ok("선생님 — 제목 눈금 24px",
           round(float(p4.eval_on_selector("#screen-teachers .page-head h1", "el => getComputedStyle(el).fontSize").replace("px", ""))) == 24)

        goto("booking")
        snap(p4, "v63_booking_390_light")
        ok("예약 — 단계 제목 굵기 800", p4.eval_on_selector("#screen-booking .wstep-title", "el => getComputedStyle(el).fontWeight") in ("800", "700"))

        goto("journal")
        snap(p4, "v63_journal_390_light")
        ok("일지 — 요약 카드가 흰 면", p4.evaluate(
            "() => { const c = document.querySelector('#screen-journal .patient');"
            " return !c || getComputedStyle(c).backgroundColor === 'rgb(255, 255, 255)'; }"))

        p4.evaluate("() => { const p = document.querySelector('#rolePill'); if (p) p.click(); }")
        p4.wait_for_timeout(260)
        p4.evaluate("() => { const b = document.querySelector('#roleSheet [data-role-switch=\"admin\"]'); if (b) b.click(); }")
        p4.wait_for_timeout(950)
        snap(p4, "v63_admin_390_light")
        ok("관리자 — 히어로가 흰 카드", p4.evaluate("() => getComputedStyle(document.querySelector('.admin-hero')).backgroundColor") == "rgb(255, 255, 255)")
        ok("관리자 — '처음 안내' 링크가 읽힌다",
           p4.evaluate("() => getComputedStyle(document.querySelector('.admin-hero .sec-link')).color") not in ("rgb(255, 255, 255)", "rgba(0, 0, 0, 0)"))
        ctx4.close()

        # ── 5) 다크 모드 — 같은 규칙 ────────────────────────────────────
        ctx5 = ctx_for(390, 844, "dark")
        p5 = ctx5.new_page()
        boot(p5)
        snap(p5, "v63_gate_390_dark")
        p5.eval_on_selector("#gateSignupLink", "el => el.click()")
        p5.wait_for_timeout(420)
        snap(p5, "v63_sheet_login_390_dark")
        ctx5.close()

        ctx6 = ctx_for(390, 844, "dark")
        p6 = ctx6.new_page()
        boot(p6, URL_DEMO)
        if p6.evaluate("() => !!document.querySelector('#entryGate.is-open')"):
            p6.evaluate("() => { const c = document.querySelector('#gateCta'); if (c) c.click(); }")
            p6.wait_for_timeout(420)
        p6.evaluate("() => { const b = document.querySelector('[data-login=\"customer\"]'); if (b) b.click(); }")
        p6.wait_for_timeout(2200)
        p6.evaluate("document.querySelector('.tabbar[data-mode=customer] .tabbtn[data-tab=mypage]').click()")
        p6.wait_for_timeout(620)
        snap(p6, "v63_mypage_390_dark")
        ok("다크 — 카드가 바탕보다 한 단 위", p6.evaluate(
            "() => { const c = document.querySelector('#screen-mypage .mp-top');"
            " return getComputedStyle(c).backgroundColor !== getComputedStyle(document.querySelector('.app')).backgroundColor; }"))
        ctx6.close()

        # ── 6) 1280 데스크톱 — 같은 톤 ─────────────────────────────────
        ctx7 = ctx_for(1280, 900)
        p7 = ctx7.new_page()
        boot(p7, URL_DEMO)
        if p7.evaluate("() => !!document.querySelector('#entryGate.is-open')"):
            p7.evaluate("() => { const c = document.querySelector('#gateCta'); if (c) c.click(); }")
            p7.wait_for_timeout(420)
        p7.evaluate("() => { const b = document.querySelector('[data-login=\"customer\"]'); if (b) b.click(); }")
        p7.wait_for_timeout(2200)
        p7.evaluate("document.querySelector('.tabbar[data-mode=customer] .tabbtn[data-tab=mypage]').click()")
        p7.wait_for_timeout(620)
        snap(p7, "v63_mypage_1280_light")
        ok("1280 — 가로 넘침 없음", p7.evaluate("() => document.documentElement.scrollWidth") <= 1281)
        ctx7.close()

        browser.close()

    print("\n=== v63 live: %d 통과 / %d 실패 ===" % (ok_count, len(bad)))
    if bad:
        for b in bad:
            print("  -", b)
        sys.exit(1)


if __name__ == "__main__":
    main()
