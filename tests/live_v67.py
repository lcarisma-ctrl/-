#!/usr/bin/env python3
"""v67 · 라이브(https://lcarisma-ctrl.github.io/-/?v=67) 실브라우저 확인 — 둘러보기 띠.

배포된 주소에서 게이트 「둘러보기」로 들어가 상단 띠가 찌그러지지 않는지 잰다.
실제 문자·결제는 일으키지 않는다(auth 호출은 mock).

실행: python3 tests/live_v67.py
결과: preview/live_v67_guest_*.png · 마지막 줄 "RESULT: N passed, 0 failed"
"""
import base64
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB

from playwright.sync_api import sync_playwright  # noqa: E402

URL = "https://lcarisma-ctrl.github.io/-/?v=67&intro=0&skipTutorial=1&auth=demo"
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
    def h(route):
        u = route.request.url
        if "/auth/v1/otp" in u:
            return route.fulfill(status=200, body="{}", headers={"content-type": "application/json"})
        if "/auth/v1/verify" in u:
            return route.fulfill(status=200, headers={"content-type": "application/json"},
                                 body=json.dumps({"access_token": TOKEN, "refresh_token": "r", "expires_in": 3600,
                                                  "user": {"id": "u-1", "phone": "+821099998888"}}))
        return route.fulfill(status=200, body="[]", headers={"content-type": "application/json"})
    pg.route("**/auth/v1/**", h)
    pg.route("**/rest/v1/**", h)


GEOM = """() => {
  const bar = document.getElementById('guestBar');
  const txt = bar.querySelector('.gb-text');
  const btn = bar.querySelector('.btn');
  const bb = bar.getBoundingClientRect(), tb = txt.getBoundingClientRect(), nb = btn.getBoundingClientRect();
  const lh = parseFloat(getComputedStyle(txt).lineHeight) || 16;
  return {vw: window.innerWidth, docW: document.documentElement.scrollWidth,
    shown: getComputedStyle(bar).display !== 'none' && bb.height > 1,
    barH: Math.round(bb.height), txtW: Math.round(tb.width), txtR: Math.round(tb.right),
    lines: Math.max(1, Math.round(tb.height / lh)),
    btnW: Math.round(nb.width), btnL: Math.round(nb.left), btnR: Math.round(nb.right),
    btnCssW: getComputedStyle(btn).width,
    text: txt.textContent.replace(/\\s+/g, ' ').trim(), label: btn.textContent.trim(),
    active: (document.querySelector('.screen.is-active') || {}).id || ''};
}"""


def main():
    with sync_playwright() as p:
        br = p.chromium.launch(args=["--no-sandbox", "--font-render-hinting=none"])

        def ctx_for(w, h, theme="light", scale="md"):
            mob = w <= 500
            c = br.new_context(viewport={"width": w, "height": h}, device_scale_factor=2,
                               is_mobile=mob, has_touch=mob, locale="ko-KR")
            c.add_init_script("try{localStorage.setItem('ttokttok_theme_v1','%s');"
                              "localStorage.setItem('ttokttok_textsize_v1','%s');"
                              "localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}" % (theme, scale))
            return c

        def enter(pg):
            pg.goto(URL, wait_until="domcontentloaded")
            pg.wait_for_function("window.__ttokttokBooted === true", timeout=30000)
            pg.wait_for_timeout(300)
            ok("라이브 v67 — app-version",
               pg.evaluate("() => document.querySelector('meta[name=app-version]').content") == "v67",
               pg.evaluate("() => document.querySelector('meta[name=app-version]').content"))
            pg.eval_on_selector('[data-login="demo"]', "el => el.click()")
            pg.wait_for_timeout(700)

        # 390 라이트 — 둘러보기 띠 계약 + 홈/선생님
        c = ctx_for(390, 844)
        pg = c.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        mock(pg)
        enter(pg)
        g = pg.evaluate(GEOM)
        ok("라이브 390 — 둘러보기 띠 표시", g["shown"] is True, g)
        ok("라이브 390 — 안내문 140px 이상(찌그러짐 없음)", g["txtW"] >= 140, g["txtW"])
        ok("라이브 390 — 안내문 3줄 이하", 1 <= g["lines"] <= 3, g["lines"])
        ok("라이브 390 — 띠 100px 이하", 0 < g["barH"] <= 100, g["barH"])
        ok("라이브 390 — 가입하기 120px 이하", 40 <= g["btnW"] <= 120, g["btnW"])
        ok("라이브 390 — 버튼이 문구 오른쪽·화면 안", g["btnL"] >= g["txtR"] - 1 and g["btnR"] <= 384, g)
        ok("라이브 390 — 가로 넘침 0", g["docW"] <= 391, g["docW"])
        ok("라이브 390 — 홈 진입", g["active"] == "screen-home", g["active"])
        pg.screenshot(path=os.path.join(SHOT, "live_v67_guest_home_390.png"))
        pg.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]', "el => el.click()")
        pg.wait_for_timeout(700)
        g2 = pg.evaluate(GEOM)
        ok("라이브 390 선생님 — 열리고 띠 그대로",
           g2["active"] == "screen-teachers" and g2["txtW"] >= 140 and g2["btnW"] <= 120 and g2["docW"] <= 391, g2)
        pg.screenshot(path=os.path.join(SHOT, "live_v67_guest_teachers_390.png"))
        pg.evaluate("() => { const t = document.querySelector('.tabbar[data-mode=\"customer\"] .tabbtn[data-tab=\"booking\"]'); if (t) t.click(); }")
        pg.wait_for_timeout(600)
        gd = pg.evaluate("""() => ({guard: window.__ttokttokRoleGuard || null,
          sheet: document.getElementById('gateSheet').getBoundingClientRect().height > 100})""")
        ok("라이브 390 — 잠금 탭이 가입 안내로 막힌다", bool(gd["guard"]) and gd["guard"].get("blocked") == "booking" and gd["sheet"], gd)
        pg.screenshot(path=os.path.join(SHOT, "live_v67_guest_lock_390.png"))
        ok("라이브 390 — JS 오류 0", not errs, errs[:2])
        c.close()

        # 320 라이트 / 320 다크·아주 크게 / 1280 라이트
        for w, h, theme, scale in ((320, 568, "light", "md"), (320, 568, "dark", "xl"), (1280, 900, "light", "md")):
            c = ctx_for(w, h, theme, scale)
            pg = c.new_page()
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            mock(pg)
            enter(pg)
            g = pg.evaluate(GEOM)
            nm = "라이브 %d%s·%s" % (w, ("아주크게" if scale == "xl" else ""), ("다크" if theme == "dark" else "라이트"))
            ok(nm + " — 띠 표시·문구 130px 이상", g["shown"] and g["txtW"] >= 130, g)
            ok(nm + " — 문구 3줄 이하·띠 100px 이하", 1 <= g["lines"] <= 3 and 0 < g["barH"] <= 100, [g["lines"], g["barH"]])
            ok(nm + " — 버튼 120px 이하·화면 안", 40 <= g["btnW"] <= 120 and g["btnR"] <= w - 6, g)
            ok(nm + " — 가로 넘침 0", g["docW"] <= w + 1, g["docW"])
            ok(nm + " — JS 오류 0", not errs, errs[:2])
            pg.screenshot(path=os.path.join(SHOT, "live_v67_guest_%d_%s%s.png" % (w, theme, "_xl" if scale == "xl" else "")))
            c.close()

        br.close()

    print("\nRESULT: %d passed, %d failed" % (ok_count, len(bad)))
    if bad:
        print("FAILURES:")
        for b in bad:
            print(" -", b)
        sys.exit(1)


if __name__ == "__main__":
    main()
