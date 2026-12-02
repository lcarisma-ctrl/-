#!/usr/bin/env python3
"""v68 · 배포본(또는 로컬 빌드) 실브라우저 확인 — 애플·토스 리디자인 계약.

  python3 tests/live_check_v68.py                       # 로컬 index.html
  python3 tests/live_check_v68.py https://lcarisma-ctrl.github.io/-/?v=68   # 라이브

확인하는 것
  · ?v=68 · meta app-version v68
  · 첫 화면: 브랜드 심볼 + 두 줄 헤드라인 + 버튼 하나(시작하기) + 조용한 링크, 전화 버튼 없음
  · 둘러보기: 띠 한 줄, 가짜 예약·회차권 없음, 평가 안내 + 선생님 3행
  · 내 정보 > 고객센터: 전화 상담·전화 예약·1:1 문의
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


def main():
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
        for (w, h, mob, theme, scale) in ((320, 568, True, "light", "md"), (320, 568, True, "light", "xl"),
                                          (390, 844, True, "light", "md"), (390, 844, True, "dark", "md"),
                                          (1280, 900, False, "light", "md")):
            ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2,
                                is_mobile=mob, has_touch=mob, locale="ko-KR")
            ctx.add_init_script(
                "try{localStorage.setItem('ttokttok_theme_v1','%s');"
                "localStorage.setItem('ttokttok_textsize_v1','%s');"
                "localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}" % (theme, scale))
            page = ctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
            page.goto(URL)
            page.wait_for_function("window.__ttokttokBooted === true", timeout=25000)
            page.wait_for_timeout(350)
            manual = "%d %s %s" % (w, scale, theme)

            meta = page.evaluate("() => (document.querySelector('meta[name=app-version]') || {}).content || ''")
            ok(TAG + " " + manual + " meta v68", meta == "v68", meta)
            g = page.evaluate("""() => {
              const gate = document.getElementById('entryGate'), cta = document.getElementById('gateCta');
              const cr = cta.getBoundingClientRect();
              const rg = document.createRange(); rg.selectNodeContents(document.getElementById('gateTitle'));
              return {open: gate.classList.contains('is-open'), v68: gate.classList.contains('gate68'),
                      text: document.getElementById('gateTitle').innerText, lines: new Set([...rg.getClientRects()].map(r => Math.round(r.top))).size,
                      cta: cta.innerText.trim(), inView: cr.bottom <= window.innerHeight + 1,
                      phone: !!document.querySelector('#entryGate #gateCall'),
                      quiet: (document.querySelector('.g68-quiet') || {}).innerText || '',
                      overflow: document.documentElement.scrollWidth - document.documentElement.clientWidth};
            }""")
            ok(TAG + " " + manual + " 게이트 열림·v68", g["open"] and g["v68"])
            ok(TAG + " " + manual + " 두 줄 헤드라인", "집으로 찾아오는" in g["text"] and "나만의 재활 선생님" in g["text"] and g["lines"] == 2, g["lines"])
            ok(TAG + " " + manual + " 시작하기 버튼이 화면 안", g["cta"] == "시작하기" and g["inView"], g["cta"])
            ok(TAG + " " + manual + " 게이트에 전화 버튼 없음", not g["phone"])
            ok(TAG + " " + manual + " 조용한 링크 3종", all(x in g["quiet"] for x in ("로그인", "둘러보기", "선생님 지원")), g["quiet"])
            ok(TAG + " " + manual + " 게이트 가로 넘침 0", g["overflow"] <= 0, g["overflow"])
            if not LIVE:
                page.screenshot(path=os.path.join(SHOT, "v68_live_gate_%d_%s.png" % (w, theme)))

            # 둘러보기
            page.eval_on_selector('[data-login="demo"]', "el => el.click()")
            page.wait_for_timeout(900)
            gs = page.evaluate("""() => {
              const box = document.getElementById('guestHome'), bar = document.getElementById('guestBar');
              const rows = [...document.querySelectorAll('#guestTeacherList .g68-row')];
              return {guest: !!box && !box.hidden, bodyHidden: document.querySelector('#screen-home .home-body').hidden,
                      barH: Math.round(bar.getBoundingClientRect().height),
                      notice: !!document.getElementById('homeNotice').offsetParent,
                      text: (box ? box.innerText : '').replace(/\\s+/g, ' '),
                      rows: rows.length,
                      overflow: document.documentElement.scrollWidth - document.documentElement.clientWidth};
            }""")
            ok(TAG + " " + manual + " 둘러보기 홈·회원 홈 접힘", gs["guest"] and gs["bodyHidden"])
            ok(TAG + " " + manual + " 띠 한 줄(공지 겹침 없음)", gs["barH"] <= 100 and not gs["notice"], [gs["barH"], gs["notice"]])
            ok(TAG + " " + manual + " 가짜 예약·회차권 없음",
               not any(x in gs["text"] for x in ("TT-2610", "8회권", "예약 확정", "12.04")), gs["text"][:100])
            ok(TAG + " " + manual + " 평가 안내 + 선생님 3행", "1:1 방문 평가" in gs["text"] and gs["rows"] == 3, gs["rows"])
            ok(TAG + " " + manual + " 둘러보기 가로 넘침 0", gs["overflow"] <= 0, gs["overflow"])
            if not LIVE and w == 390 and theme == "light":
                page.screenshot(path=os.path.join(SHOT, "v68_live_guest_%d.png" % w))
            ok(TAG + " " + manual + " JS 오류 0", not errs, errs[:2])
            ctx.close()

        # 고객센터
        ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                            is_mobile=True, has_touch=True, locale="ko-KR")
        ctx.add_init_script("try{localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}")
        page = ctx.new_page()
        page.goto(URL)
        page.wait_for_function("window.__ttokttokBooted === true", timeout=25000)
        page.wait_for_timeout(250)
        page.eval_on_selector('[data-login="customer"]', "el => el.click()")
        page.wait_for_timeout(700)
        page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="mypage"]', "el => el.click()")
        page.wait_for_timeout(450)
        cs = page.evaluate("""() => {
          const row = document.getElementById('gateCall'), list = document.querySelector('#screen-mypage .cs-center');
          const card = document.getElementById('callBookingCard');
          return {inList: !!row && !!list && list.contains(row), cardIn: !!card && !!card.closest('#screen-mypage'),
                  booking: !!document.querySelector('#screen-booking #callBookingCard'),
                  text: row ? row.innerText.replace(/\\s+/g, ' ') : ''};
        }""")
        ok(TAG + " 고객센터에 전화 상담", cs["inList"] and "031-919-8577" in cs["text"], cs)
        ok(TAG + " 전화 예약 카드도 고객센터", cs["cardIn"] and not cs["booking"])
        page.eval_on_selector("#gateCall", "el => el.click()")
        page.wait_for_timeout(400)
        ok(TAG + " 전화 상담 → 콜백 시트", page.evaluate("() => document.getElementById('callSheet').classList.contains('is-open')"))
        if not LIVE:
            page.screenshot(path=os.path.join(SHOT, "v68_live_mypage_cs.png"))
        ctx.close()
        b.close()

    print("\nRESULT: %d passed, %d failed" % (passed, failed))
    if failures:
        print("FAILURES:")
        for f in failures:
            print(" -", f)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
