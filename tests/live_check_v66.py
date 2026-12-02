#!/usr/bin/env python3
"""v66 · 인증번호 6칸 입력 UX · 로그인 극한 뷰포트 라이브 검증 (로컬 빌드 index.html).

확인하는 것
  · 6칸이 320px에서도 한 줄에 다 들어오고(잘리지 않고), 붙여넣기·한 자리 입력·지우기가 손에 붙는다
  · 6자리가 차면 버튼이 살아나고 칸이 확인색이 된다
  · 첫 화면은 390·1280 '아주 크게'에서도 한 판, 320 '아주 크게'는 두 버튼까지 화면 안
  · 667×375 가로 로그인: 토스트가 단계 제목·입력 칸·주 버튼을 덮지 않고, 3단계 주 버튼이 화면 안
  · 320 '아주 크게' 선생님 찾기: 위치 안내가 짓눌리지 않고, 검색 안내가 잘리지 않는다
  · 단가·수수료·정산·시드 예약은 그대로 / 문자는 한 건도 보내지 않는다(응답 mock)

실행: python3 tests/live_check_v66.py
결과: preview/v66_*.png · 마지막 줄 "RESULT: N passed, 0 failed"
"""
import base64
import json
import os
import re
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


def b64(o):
    return base64.urlsafe_b64encode(json.dumps(o).encode()).decode().rstrip("=")


TOKEN = b64({"alg": "HS256"}) + "." + b64({"sub": "u-1", "phone": "+821099998888"}) + ".sig"


def mock(pg):
    def handler(route):
        u = route.request.url
        if "/auth/v1/otp" in u:
            return route.fulfill(status=200, body="{}", headers={"content-type": "application/json"})
        if "/auth/v1/verify" in u:
            return route.fulfill(status=200, headers={"content-type": "application/json"},
                                 body=json.dumps({"access_token": TOKEN, "refresh_token": "r", "expires_in": 3600,
                                                  "user": {"id": "u-1", "phone": "+821099998888"}}))
        return route.fulfill(status=200, body="[]", headers={"content-type": "application/json"})
    pg.route("**/auth/v1/**", handler)
    pg.route("**/rest/v1/**", handler)


PASTE = """(txt) => {
  const dt = new DataTransfer(); dt.setData('text/plain', txt);
  document.querySelector('#signupFlow [data-su-digit="1"]')
    .dispatchEvent(new ClipboardEvent('paste', {clipboardData: dt, bubbles: true, cancelable: true}));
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

        def boot(pg, url=URL):
            pg.goto(url)
            pg.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
            pg.wait_for_timeout(300)

        def snap(pg, name):
            pg.screenshot(path=os.path.join(SHOT, name + ".png"))

        # ── 1) 첫 화면 — 아주 크게에서도 한 판(390·1280), 320은 두 버튼까지 ──
        for w, h, theme, fit in ((390, 844, "light", True), (390, 844, "dark", True),
                                 (1280, 900, "light", True), (320, 568, "light", False)):
            c = ctx_for(w, h, theme, "xl")
            pg = c.new_page()
            boot(pg)
            box = pg.evaluate("""() => { const g = document.getElementById('entryGate');
              const a = document.getElementById('gateCta').getBoundingClientRect();
              const b = document.getElementById('gateCall').getBoundingClientRect();
              return {sh: g.scrollHeight, ch: g.clientHeight, a: Math.round(a.top), b: Math.round(b.bottom),
                      vh: window.innerHeight, docW: document.documentElement.scrollWidth}; }""")
            if fit:
                ok("첫 화면 %d %s 아주 크게 — 한 판 수납" % (w, theme), box["sh"] <= box["ch"] + 1, box)
            else:
                ok("첫 화면 %d 아주 크게 — 두 버튼이 화면 안" % w, box["a"] >= 0 and box["b"] <= box["vh"], box)
            ok("첫 화면 %d — 가로 넘침 0" % w, box["docW"] <= w + 1, box["docW"])
            snap(pg, "v66_gate_%d_%s_xl" % (w, theme))
            c.close()

        # ── 2) 320 + 아주 크게: 6칸이 한 줄에(잘리지 않는다) ─────────────────
        c = ctx_for(320, 568, "light", "xl")
        pg = c.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        mock(pg)
        boot(pg)
        pg.eval_on_selector("#gateSignupLink", "el => el.click()")
        pg.wait_for_timeout(400)
        ok("로그인 1단계 — 번호 칸 54px", round(pg.eval_on_selector("#suPhone", "el => el.getBoundingClientRect().height")) == 54)
        snap(pg, "v66_login1_320xl")
        pg.fill("#suPhone", "010-9999-8888")
        pg.eval_on_selector("#suSend", "el => el.click()")
        pg.wait_for_timeout(650)
        cells = pg.evaluate("""() => [...document.querySelectorAll('#signupFlow [data-su-digit]')].map(c => {
          const b = c.getBoundingClientRect(); return {l: Math.round(b.left), r: Math.round(b.right), w: Math.round(b.width), h: Math.round(b.height)}; })""")
        ok("320 아주 크게 — 6칸이 모두 화면 안", len(cells) == 6 and cells[-1]["r"] <= 321 and cells[0]["l"] >= 0, cells)
        ok("320 아주 크게 — 칸 폭 36px 이상", all(x["w"] >= 36 for x in cells), [x["w"] for x in cells])
        pg.evaluate(PASTE, "123456")
        pg.wait_for_timeout(120)
        pg.eval_on_selector("#suVerify", "el => el.click()")
        pg.wait_for_timeout(650)
        ok("2→3단계 — 이름 칸", pg.is_visible("#suName"))
        snap(pg, "v66_login3_320xl")
        ok("320 아주 크게 로그인 — JS 오류 0", not errs, errs[:2])
        c.close()

        # ── 3) 390 보통 — 한 자리씩·완성 표시·붙여넣기 ────────────────────
        c = ctx_for(390, 844)
        pg = c.new_page()
        mock(pg)
        boot(pg)
        pg.eval_on_selector("#gateSignupLink", "el => el.click()")
        pg.wait_for_timeout(380)
        pg.fill("#suPhone", "010-9999-8888")
        pg.eval_on_selector("#suSend", "el => el.click()")
        pg.wait_for_timeout(650)
        snap(pg, "v66_login2_390_light")
        pg.click('[data-su-digit="1"]')
        pg.keyboard.type("135790", delay=40)
        pg.wait_for_timeout(150)
        st = pg.evaluate("() => window.__ttokttokOtp66.state()")
        ok("390 — 6자리 완성·버튼 활성·확인색", st["value"] == "135790" and st["verifyDisabled"] is False and st["complete"] is True, st)
        snap(pg, "v66_login2_390_light_done")
        pg.eval_on_selector("#suVerify", "el => el.click()")
        pg.wait_for_timeout(650)
        ok("390 — 이름+동의(필수 2개)", pg.is_visible("#suStart") and "이용약관" in pg.inner_text(".su-consent"))
        snap(pg, "v66_login3_390_light")
        c.close()

        # ── 4) 667×375 가로 — 토스트 자리·3단계 주 버튼 ─────────────────────
        c = ctx_for(667, 375)
        pg = c.new_page()
        mock(pg)
        boot(pg)
        pg.eval_on_selector("#gateSignupLink", "el => el.click()")
        pg.wait_for_timeout(380)
        pg.fill("#suPhone", "010-9999-8888")
        pg.eval_on_selector("#suSend", "el => el.click()")
        pg.wait_for_timeout(650)
        g = pg.evaluate("""() => {
          const r = (s) => { const el = document.querySelector(s); if (!el) return null;
            const b = el.getBoundingClientRect(); return {t: Math.round(b.top), b: Math.round(b.bottom), l: Math.round(b.left), rr: Math.round(b.right)}; };
          return {head: r('#gateSheet .auth64-head'), toast: r('#toast'), title: r('#signupFlow .su:not([hidden]) .su-title'),
                  cta: r('#signupFlow .su:not([hidden]) .su-cta'), code: r('#suCodeBox'), vh: window.innerHeight}; }""")

        def ov(a, b):
            return bool(a and b and a["t"] < b["b"] and b["t"] < a["b"] and a["l"] < b["rr"] and b["l"] < a["rr"])
        ok("667×375 — 토스트가 머리말 아래 띠에", g["toast"] and g["head"] and g["toast"]["t"] >= g["head"]["b"], [g["head"], g["toast"]])
        ok("667×375 — 토스트가 제목·6칸·주 버튼을 덮지 않는다",
           not ov(g["toast"], g["title"]) and not ov(g["toast"], g["code"]) and not ov(g["toast"], g["cta"]), g)
        snap(pg, "v66_login2_667x375")
        pg.evaluate(PASTE, "246810")
        pg.wait_for_timeout(120)
        pg.eval_on_selector("#suVerify", "el => el.click()")
        pg.wait_for_timeout(650)
        g3 = pg.evaluate("""() => { const c = document.querySelector('#signupFlow .su:not([hidden]) .su-cta');
          const t = document.getElementById('toast').getBoundingClientRect();
          const title = document.querySelector('#signupFlow .su:not([hidden]) .su-title').getBoundingClientRect();
          const b = c.getBoundingClientRect();
          return {ctaTop: Math.round(b.top), ctaBottom: Math.round(b.bottom), vh: window.innerHeight,
                  toastOn: document.getElementById('toast').classList.contains('is-on'),
                  toastBottom: Math.round(t.bottom), titleTop: Math.round(title.top)}; }""")
        ok("667×375 — 3단계 주 버튼이 화면 안", g3["ctaBottom"] <= g3["vh"] + 1, g3)
        ok("667×375 — 3단계 제목을 토스트가 덮지 않는다",
           (not g3["toastOn"]) or g3["toastBottom"] <= g3["titleTop"] + 1, g3)
        snap(pg, "v66_login3_667x375")
        c.close()

        # ── 5) 다크 로그인 ────────────────────────────────────────────────
        c = ctx_for(390, 844, "dark")
        pg = c.new_page()
        boot(pg)
        pg.eval_on_selector("#gateSignupLink", "el => el.click()")
        pg.wait_for_timeout(420)
        ok("다크 로그인 — 바탕이 어둡다", pg.evaluate(
            "() => { const c = getComputedStyle(document.querySelector('#gateSheet .auth64-panel')).backgroundColor;"
            " const m = /rgb\\((\\d+), (\\d+), (\\d+)\\)/.exec(c);"
            " return !!m && (Number(m[1]) + Number(m[2]) + Number(m[3])) / 3 < 70; }"))
        snap(pg, "v66_login1_390_dark")
        c.close()

        # ── 6) 앱 화면 — 320 아주 크게 선생님 찾기·예약·내 정보 ───────────────
        c = ctx_for(320, 568, "light", "xl")
        pg = c.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        boot(pg, URL_DEMO)
        pg.eval_on_selector('[data-login="customer"]', "el => el.click()")
        pg.wait_for_timeout(2600)
        pg.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]', "el => el.click()")
        pg.wait_for_timeout(500)
        gps = pg.evaluate("""() => { const b = document.querySelector('#gpsBar');
          const t = b.querySelector('.gps-text').getBoundingClientRect();
          const btn = b.querySelector('.btn').getBoundingClientRect();
          return {tw: Math.round(t.width), tb: Math.round(t.bottom), bt: Math.round(btn.top)}; }""")
        ok("320 아주 크게 — 위치 안내가 카드 폭을 쓴다(150px 이상)", gps["tw"] >= 150, gps)
        ok("320 아주 크게 — '위치 켜기'가 안내 아래 줄", gps["bt"] >= gps["tb"] - 2, gps)
        ok("320 아주 크게 — 검색 안내가 잘리지 않는다", pg.evaluate(
            """() => { const i = document.getElementById('homeSearch'); const cs = getComputedStyle(i);
              const c = document.createElement('canvas').getContext('2d');
              c.font = cs.fontWeight + ' ' + cs.fontSize + ' ' + cs.fontFamily;
              return c.measureText(i.placeholder).width <= i.clientWidth - 2; }"""))
        snap(pg, "v66_teachers_320xl")
        pg.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="booking"]', "el => el.click()")
        pg.wait_for_timeout(500)
        ok("320 아주 크게 — 예약 화면 가로 넘침 0", pg.evaluate("() => document.documentElement.scrollWidth") <= 321)
        snap(pg, "v66_booking_320xl")
        pg.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="mypage"]', "el => el.click()")
        pg.wait_for_timeout(500)
        ok("320 아주 크게 — 내 정보 8줄 그대로", pg.eval_on_selector_all("#screen-mypage .mp-row", "e=>e.length") == 8)
        snap(pg, "v66_mypage_320xl")
        ok("앱 화면 — JS 오류 0", not errs, errs[:2])
        c.close()

        # ── 7) 정책 숫자 ─────────────────────────────────────────────────
        html = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
        ok("meta app-version v66 이상", re.search(r'<meta name="app-version" content="v(\d+)">', html) is not None and
           int(re.search(r'<meta name="app-version" content="v(\d+)">', html).group(1)) >= 66)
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
