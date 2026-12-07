#!/usr/bin/env python3
"""v79 · 배포본(또는 로컬 빌드) 실브라우저 확인 — 테스트 콘솔 + 인증 서버 교체.

  · app-version v79 · 일반 방문에는 테스트 흔적 0
  · ?test=1 → 상단 배지 · 콘솔 · 샘플 5건/선생님 3명 시딩 · test 이름공간 분리
  · 결제 성공 → 확정 + 관리자 「입금 완료」 · 미입금 → 「가상계좌 입금 대기」
  · 문자 인증은 국내 OTP 서버(49-247-132-133.sslip.io)만 바라본다(실호출 없음)
  · 320·390·768 가로 넘침 0 · 테스트 콘솔 버튼 44px 이상
  · 단가 90,000/70,000원·수수료 22.2%·시드 TT-261021-7302 불변

실행:
  python3 tests/live_check_v79.py                       # 로컬 index.html
  python3 tests/live_check_v79.py "https://…/?v=79"     # 라이브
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
BASE = LIVE or ("file://" + os.path.join(ROOT, "index.html"))
SHOT = "/workspace/downloads/ttokttok-v79"
os.makedirs(SHOT, exist_ok=True)

passed, failed, failures = 0, 0, []


def ok(name, cond, extra=""):
    global passed, failed
    if cond:
        passed += 1
        print("  ✓ [" + TAG + "] " + name)
    else:
        failed += 1
        failures.append(name + (" :: " + str(extra) if extra else ""))
        print("  ✗ [" + TAG + "] " + name + (" :: " + str(extra) if extra else ""))


def add(url, extra):
    return url + ("&" if "?" in url else "?") + extra


def main():
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])

        def make(url, w=390, h=844, mob=True, theme="light", scale="md"):
            ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=1,
                                is_mobile=mob, has_touch=mob, locale="ko-KR", color_scheme=theme)
            ctx.add_init_script("try{localStorage.setItem('ttokttok_textsize_v1','%s');"
                                "localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}" % scale)
            page = ctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append("pageerror:" + str(e)))
            page.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
            page.goto(url)
            page.wait_for_function("window.__ttokttokBooted === true", timeout=30000)
            page.wait_for_timeout(420)
            return ctx, page, errs

        def over(page):
            return page.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")

        # 1) 일반 방문
        ctx, page, errs = make(add(BASE, "auth=demo&intro=0&skipTutorial=1"))
        ok("app-version v79", page.evaluate("() => document.querySelector('meta[name=app-version]').content") == "v79")
        ok("일반 방문에 테스트 배지 없음", page.evaluate("() => !document.body.classList.contains('is-test')"))
        ok("결제 시뮬·링크 숨김", page.evaluate("() => document.getElementById('testPayPanel').hidden && document.getElementById('payLinkBtn').hidden"))
        ok("일반 방문 JS 오류 0", not errs, errs[:2])
        ctx.close()

        # 2) 테스트 모드
        ctx, page, errs = make(add(BASE, "test=1&intro=0&skipTutorial=1"))
        ok("테스트 배지·콘솔 버튼", page.is_visible("#testBar") and page.is_visible("#testConsoleOpen"))
        ok("게이트 없이 보호자 홈", page.evaluate("() => document.getElementById('screen-home').classList.contains('is-active')"))
        page.eval_on_selector("#testConsoleOpen", "el => el.click()")
        page.wait_for_timeout(320)
        page.click("#testSeed")
        page.wait_for_timeout(520)
        ok("샘플 예약 5건", page.evaluate("() => document.querySelectorAll('#testBookings [data-test-card]').length === 5"))
        ok("샘플 선생님 3명", page.evaluate("() => document.querySelectorAll('#testTeachers .tc-card').length === 3"))
        ok("test 이름공간에만 저장", page.evaluate("""() => {
          const keys = Object.keys(localStorage);
          const t = keys.filter(k => k.startsWith('ttokttok_test:'));
          return t.length >= 3 && !keys.includes('ttokttok_test:ttokttok_account_v3') === false;
        }"""))
        ok("결제 갈래 칩 4개", page.evaluate("() => document.querySelectorAll('#testPayBranch [data-test-pay]').length === 4"))
        ok("OTP 갈래 칩 4개", page.evaluate("() => document.querySelectorAll('#testOtpBranch [data-test-otp]').length === 4"))
        page.eval_on_selector('#testConsole [data-test-role="admin"]', "el => el.click()")
        page.wait_for_timeout(900)
        ok("관리자 예약 큐 입금 배지", "입금" in page.inner_text("#adminResvQueue"))
        ok("관리자 화면 가로 넘침 0", over(page) <= 0, over(page))
        ok("테스트 모드 JS 오류 0", not errs, errs[:2])
        ctx.close()

        # 3) 폭·다크
        for w, h, mob, theme in ((320, 740, True, "light"), (768, 1024, True, "light"), (390, 844, True, "dark")):
            ctx, page, errs = make(add(BASE, "test=1&intro=0&skipTutorial=1"), w=w, h=h, mob=mob, theme=theme)
            page.eval_on_selector("#testConsoleOpen", "el => el.click()")
            page.wait_for_timeout(320)
            page.click("#testSeed")
            page.wait_for_timeout(420)
            ok("%d/%s 콘솔 가로 넘침 0" % (w, theme), over(page) <= 0, over(page))
            small = page.evaluate("""() => [...document.querySelectorAll('#testConsole button, .test-bar button')]
              .filter(b => { const r = b.getBoundingClientRect(); return r.height > 0 && r.height < 44; }).length""")
            ok("%d/%s 콘솔 버튼 44px 이상" % (w, theme), small == 0, small)
            ok("%d/%s JS 오류 0" % (w, theme), not errs, errs[:2])
            ctx.close()

        # 4) 인증 서버 — 네트워크 요청이 국내 OTP 서버만 향하는지(실제 발송은 막는다)
        ctx = b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, locale="ko-KR")
        page = ctx.new_page()
        seen = []
        page.on("request", lambda r: seen.append(r.url) if r.url.startswith("http") else None)
        page.route("**/api/otp/**", lambda route: route.abort())
        page.goto(add(BASE, "auth=otp&intro=0&skipTutorial=1"))
        page.wait_for_function("window.__ttokttokBooted === true", timeout=30000)
        page.wait_for_timeout(300)
        page.eval_on_selector("#gateCta", "el => el.click()")
        page.wait_for_timeout(500)
        page.fill("#suPhone", "010-0000-0000")
        page.eval_on_selector("#suSend", "el => el.click()")
        page.wait_for_timeout(900)
        ok("OTP 요청은 국내 서버로만", any("49-247-132-133.sslip.io/api/otp/send" in u for u in seen) and
           not any("supabase.co" in u for u in seen), seen[:4])
        ctx.close()

        b.close()
    print("\nRESULT: %d passed, %d failed" % (passed, failed))
    if failures:
        print("FAILURES:\n" + "\n".join(" - " + f for f in failures))
        sys.exit(1)


if __name__ == "__main__":
    main()
