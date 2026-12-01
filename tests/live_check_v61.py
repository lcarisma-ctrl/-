#!/usr/bin/env python3
"""v61 대표 스크린샷 + 로그인 유지 확인 — 휴대폰 문자 인증 · 원테이크 가입 3단계.

실행: python3 tests/live_check_v61.py
결과: preview/v61_*.png (320·390·1280 × 라이트/다크)
      새로고침·재방문 로그인 유지 확인 결과를 표준출력으로 남긴다.

문자를 실제로 보내지 않는다 — 세션은 저장소에 미리 넣어 두고 '이미 로그인한 사람'을 재현한다.
(실제 문자 발송은 임현수 님 번호로만, 손으로 1~2건.)
"""
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB

from playwright.sync_api import sync_playwright  # noqa: E402

URL = "file://" + os.path.join(ROOT, "index.html")
SHOT = os.path.join(ROOT, "preview")

# 테스트용 가짜 세션(서명은 검증하지 않는다 — 화면이 '로그인된 사람'으로 뜨는지만 본다)
JWT = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJ2NjEtbGl2ZS11aWQiLCJyb2xlIjoiYXV0aGVudGljYXRlZCJ9.sig"
SESSION = json.dumps({
    "access_token": JWT,
    "refresh_token": "rt_v61_live",
    "token_type": "bearer",
    "expires_at": int(time.time()) + 3600,
    "user": {"id": "v61-live-uid", "phone": "+821092188577"},
})
SIGNUP = json.dumps({"phone": "010-9218-8577", "role": "customer", "at": "2026-12-01T15:00:00Z"})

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

        def boot(page, extra=""):
            page.goto(URL + "?intro=0&skipTutorial=1" + extra)
            page.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
            page.wait_for_timeout(320)

        def snap(page, name):
            page.screenshot(path=os.path.join(SHOT, name + ".png"))
            print("  · shot", name)

        # ── 1) 첫 화면: 320·390·1280 × 라이트/다크 ──────────────────────
        for w, h in ((320, 640), (390, 844), (1280, 900)):
            for theme in ("light", "dark"):
                ctx = ctx_for(w, h, theme)
                page = ctx.new_page()
                boot(page)
                snap(page, "v61_gate_%d_%s" % (w, theme))
                ok("첫 화면 %d/%s — 예약하기·전화 버튼" % (w, theme),
                   page.inner_text("#gateCta").strip() == "예약하기" and page.is_visible("#gateCall"))
                ok("첫 화면 %d/%s — 가입 버튼 없음" % (w, theme),
                   "가입" not in page.inner_text("#gateCta"))
                # 넘침 없음
                body_w = page.evaluate("() => document.documentElement.scrollWidth")
                ok("첫 화면 %d/%s — 가로 넘침 없음" % (w, theme), body_w <= w + 1, body_w)
                ctx.close()

        # ── 2) 원테이크 가입 3단계 화면 ────────────────────────────────
        ctx = ctx_for(390, 844)
        page = ctx.new_page()
        boot(page)
        page.eval_on_selector("#gateCta", "el => el.click()")
        page.wait_for_timeout(420)
        snap(page, "v61_signup_step1_390")
        ok("1단계 — 번호 입력 칸 하나", page.is_visible("#suPhone"))
        ok("1단계 — 키패드 자동 초점", page.evaluate("() => document.activeElement && document.activeElement.id") == "suPhone")
        ok("1단계 — 터치 44px", page.evaluate(
            "() => { const b = document.getElementById('suSend').getBoundingClientRect(); return b.height >= 44; }"))
        # 2단계(번호를 넣고 '인증번호 받기'를 누르면 실제 문자를 보내므로, 발송 실패 안내를 화면으로 확인)
        page.fill("#suPhone", "01092188577")
        page.eval_on_selector("#suSend", "el => el.click()")
        page.wait_for_timeout(2500)
        err_text = page.inner_text("#suPhoneErr")
        ok("문자 발송 실패 안내가 사람 말로 나온다", ("문자를 보내지 못했어요" in err_text) or ("1분" in err_text), err_text[:80])
        snap(page, "v61_signup_error_390")

        # 3단계 모양은 레이아웃만 확인한다(실제 인증 없이) — 저장소에 세션을 넣고 3단계로 진입
        page.evaluate("""() => {
          const d = document;
          const flow = d.getElementById('signupFlow');
          flow.hidden = false;
          d.querySelectorAll('#signupFlow [data-su-step]').forEach(s => { s.hidden = s.getAttribute('data-su-step') !== '3'; });
          d.querySelectorAll('#signupFlow [data-su-bar]').forEach(b => b.classList.toggle('on', true));
          const no = d.getElementById('suStepNo'); if (no) no.textContent = '3 / 3';
        }""")
        page.wait_for_timeout(200)
        snap(page, "v61_signup_step3_390")
        ok("3단계 — 광고성 정보 기본 꺼짐", page.get_attribute("#suOpt", "aria-pressed") == "false")
        ok("3단계 — 큰 버튼 하나", page.is_visible("#suStart") and page.inner_text("#suStart").strip() == "전체 동의하고 시작")
        ok("3단계 — 필수 동의 범위 안내", "필수 2개" in page.inner_text("#signupFlow [data-su-step='3']"))
        page.eval_on_selector("#suConsentToggle", "el => el.click()")
        page.wait_for_timeout(220)
        snap(page, "v61_signup_step3_open_390")
        ok("3단계 — 전문 펼치기", page.is_visible("#suConsentBody"))
        ctx.close()

        # ── 3) 로그인 유지: 세션을 넣고 새로고침해도 그대로 ───────────
        ctx = ctx_for(390, 844)
        ctx.add_init_script("try{localStorage.setItem('ttokttok_auth_session_v1', %s);"
                            "localStorage.setItem('ttokttok_signup_v1', %s);}catch(e){}"
                            % (json.dumps(SESSION), json.dumps(SIGNUP)))
        page = ctx.new_page()
        boot(page)
        ok("로그인 유지 ① 첫 방문(세션 있음) — 시작 화면 없이 홈", page.is_visible("#screen-home"))
        page.reload()
        page.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
        page.wait_for_timeout(400)
        ok("로그인 유지 ② 새로고침 뒤에도 홈", page.is_visible("#screen-home"))
        page.goto(URL + "?gate=1")
        page.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
        page.wait_for_timeout(300)
        ok("로그인 유지 ③ 시작 화면을 열어도 세션은 남아 있다",
           page.evaluate("() => !!localStorage.getItem('ttokttok_auth_session_v1')"))
        snap(page, "v61_relogin_390")
        ctx.close()

        browser.close()

    print("\n=== v61 live: %d 통과 / %d 실패 ===" % (ok_count, len(bad)))
    if bad:
        for b in bad:
            print("  -", b)
        sys.exit(1)


if __name__ == "__main__":
    main()
