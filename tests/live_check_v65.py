#!/usr/bin/env python3
"""v65 · 스켈레톤 높이 계약 복구 · 로그인 토스트 자리 · 좁은 화면 디테일 라이브 검증.

확인하는 것
  · 첫 화면: 브랜드 → 사진 → 굵은 두 줄 → 사실 한 줄 → 여백 → 54px 버튼 둘 → 조용한 링크,
    320·360·375·390·414·768·1280 한 판 수납(라이트·다크).
  · 로그인·가입: 좁은 시트가 아니라 100dvh 전체 화면, 뒤로가기(‹) + 제목 하나,
    번호 54px → 6자리 → 이름+동의, 단계마다 머리 하나.
  · 오류: 문자 발송 실패(500·네트워크 끊김)에 한국어 안내 + '전화로 도와드릴까요?'가 뜨고,
    그 버튼이 콜백 시트를 연다. 실제 문자는 한 건도 보내지 않는다(응답은 전부 mock).
  · 데모 경로(역할 카드)와 앱 화면(홈·내 정보)이 그대로인지.

실행: python3 tests/live_check_v65.py
결과: preview/v65_*.png · 마지막 줄 "RESULT: N passed, 0 failed"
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


def mock(pg, mode="ok"):
    def handler(route):
        u = route.request.url
        if mode == "abort":
            return route.abort()
        if mode == "fail" and "/auth/v1/otp" in u:
            return route.fulfill(status=500, headers={"content-type": "application/json"},
                                 body=json.dumps({"code": 500, "error_code": "unexpected_failure",
                                                  "msg": "Error sending SMS: hook failed"}))
        if "/auth/v1/otp" in u:
            return route.fulfill(status=200, body="{}", headers={"content-type": "application/json"})
        if "/auth/v1/verify" in u:
            return route.fulfill(status=200, headers={"content-type": "application/json"},
                                 body=json.dumps({"access_token": TOKEN, "refresh_token": "r", "expires_in": 3600,
                                                  "user": {"id": "u-1", "phone": "+821099998888"}}))
        return route.fulfill(status=200, body="[]", headers={"content-type": "application/json"})
    pg.route("**/auth/v1/**", handler)
    pg.route("**/rest/v1/**", handler)


JS_ORDER = """() => {
  const b = document.querySelector('.gate-brand').getBoundingClientRect();
  const v = document.querySelector('.hero64').getBoundingClientRect();
  const c = document.querySelector('.hero64-cap').getBoundingClientRect();
  const cta = document.querySelector('#gateCta').getBoundingClientRect();
  return b.bottom <= v.top + 1 && v.bottom <= c.top + 1 && c.bottom <= cta.top + 1;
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
            pg.wait_for_timeout(320)

        def snap(pg, name):
            pg.screenshot(path=os.path.join(SHOT, name + ".png"))

        # ── 1) 외부 요청 0 · 글꼴 ──────────────────────────────────────
        ctx = ctx_for(390, 844)
        pg = ctx.new_page()
        reqs = []
        errs = []
        pg.on("request", lambda r: reqs.append(r.url))
        pg.on("pageerror", lambda e: errs.append("pageerror:" + str(e)))
        pg.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
        boot(pg)
        ok("외부 요청 0건", not [u for u in reqs if u.startswith("http")], reqs[:3])
        ok("부팅 오류 0", not errs, errs[:2])

        # ── 2) 첫 화면 구조 ───────────────────────────────────────────
        ok("브랜드 → 사진 → 두 줄 → 버튼 순서", pg.evaluate(JS_ORDER))
        ok("브랜드는 똑똑쌤", "똑똑쌤" in pg.inner_text(".gate-brand"))
        ok("사진 히어로(선생님·어르신)", pg.evaluate("() => !!document.querySelector('.hero64-img')"))
        ok("굵은 두 줄 카피", "면허를 확인한 선생님이" in pg.inner_text(".hero64-cap") and
           "우리 집으로 옵니다" in pg.inner_text(".hero64-cap"))
        ok("사실 한 줄(이동 없이 1:1 · 방문 60분)", "방문 60분" in pg.inner_text(".hero64-cap"))
        ok("시작 안내 한 줄(무료 평가 또는 다음 예약)", ("무료" in pg.inner_text("#gateTip")) or ("예약" in pg.inner_text("#gateTip")),
           pg.inner_text("#gateTip"))
        ok("자잘한 네 칩은 없다", pg.eval_on_selector_all(".gate-points .gate-point", "e=>e.length") == 0)
        h_primary = pg.eval_on_selector("#gateCta", "el => el.getBoundingClientRect().height")
        h_second = pg.eval_on_selector("#gateCall", "el => el.getBoundingClientRect().height")
        r_primary = pg.eval_on_selector("#gateCta", "el => parseFloat(getComputedStyle(el).borderTopLeftRadius)")
        ok("주 CTA 54px · 14px 모서리", round(h_primary) == 54 and round(r_primary) == 14, (h_primary, r_primary))
        ok("보조 CTA 54px", round(h_second) == 54, h_second)
        ok("보조 CTA는 흰 면 + 얇은 테두리", pg.evaluate(
            "() => { const s = getComputedStyle(document.querySelector('#gateCall'));"
            " return s.backgroundColor === 'rgb(255, 255, 255)' && parseFloat(s.borderTopWidth) >= 1; }"))
        ok("로그인 링크 문구", "이미 계정이 있나요" in pg.inner_text("#gateSignupLink") and
           "로그인" in pg.inner_text("#gateSignupLink"))
        quiet = pg.inner_text(".gate-quiet")
        ok("조용한 링크: 둘러보기 · 선생님 지원 · 지역", all(t in quiet for t in ("둘러보기", "선생님 지원", "17개 시·도")), quiet)
        ok("법적 고지 한 줄", "의료기관이 아니며" in pg.inner_text(".gate-legal"))
        snap(pg, "v65_gate_390_light")

        # ── 3) 첫 화면 한 판 수납(라이트·다크) ─────────────────────────
        for theme in ("light", "dark"):
            for w, h in ((320, 568), (360, 640), (375, 812), (390, 844), (414, 896), (768, 1024), (1280, 900)):
                c2 = ctx_for(w, h, theme)
                p2 = c2.new_page()
                boot(p2)
                ok("첫 화면 %dx%d %s — 한 판 수납" % (w, h, theme),
                   p2.evaluate("() => { const g = document.getElementById('entryGate'); return g.scrollHeight <= g.clientHeight + 1; }"),
                   p2.evaluate("() => { const g = document.getElementById('entryGate'); return g.scrollHeight + '/' + g.clientHeight; }"))
                ok("첫 화면 %dx%d — 가로 넘침 없음" % (w, h),
                   p2.evaluate("() => document.documentElement.scrollWidth") <= w + 1)
                if (w, h, theme) in ((320, 568, "light"), (390, 844, "dark"), (1280, 900, "light")):
                    snap(p2, "v65_gate_%d_%s" % (w, theme))
                c2.close()

        # ── 4) 로그인·가입 — 전체 화면 · 3단계 ─────────────────────────
        c3 = ctx_for(390, 844)
        p3 = c3.new_page()
        e3 = []
        p3.on("pageerror", lambda e: e3.append(str(e)))
        p3.on("console", lambda m: e3.append(m.text) if m.type == "error" else None)
        mock(p3, "ok")
        boot(p3)
        p3.eval_on_selector("#gateSignupLink", "el => el.click()")
        p3.wait_for_timeout(420)
        ok("로그인은 전체 화면(100dvh)", p3.evaluate(
            "() => { const s = document.querySelector('#gateSheet .auth64-panel').getBoundingClientRect();"
            " return Math.round(s.height) >= window.innerHeight - 1 && Math.round(s.width) === window.innerWidth; }"))
        ok("겹친 제목 없음 — 제목 하나", p3.evaluate(
            "() => [...document.querySelectorAll('#gateSheet h2, #gateSheet h3')].filter(h => h.getBoundingClientRect().height > 4).length === 1"))
        ok("제목 '로그인'", p3.inner_text("#gateSheetTitle").strip() == "로그인")
        ok("뒤로가기(‹) 있음", p3.is_visible("#suBack"))
        ok("시트 핸들·닫기 X 없음", p3.eval_on_selector_all("#gateSheet .sheet-handle", "e=>e.length") == 0 and
           p3.eval_on_selector_all("#gateSheet .sheet-close", "e=>e.length") == 0)
        ok("번호 칸 54px · CTA 54px",
           round(p3.eval_on_selector("#suPhone", "el => el.getBoundingClientRect().height")) == 54 and
           round(p3.eval_on_selector("#suSend", "el => el.getBoundingClientRect().height")) == 54,
           [p3.eval_on_selector("#suPhone", "el => el.getBoundingClientRect().height"),
            p3.eval_on_selector("#suSend", "el => el.getBoundingClientRect().height")])
        ok("시연용 카드(저장 계정·번호·역할)는 숨김", p3.evaluate(
            "() => { const d = document.getElementById('demoLoginBlock');"
            " return !d || d.hidden || getComputedStyle(d).display === 'none'; }"))
        snap(p3, "v65_login_1_390_light")

        # 자동 초점이 빈 칸에서 빠져나가도 오류가 생기지 않는다(닫기 버튼이 밀리던 원인)
        p3.eval_on_selector("#suPhone", "el => el.focus()")
        p3.eval_on_selector("#suBack", "el => el.focus()")
        p3.wait_for_timeout(160)
        ok("빈 번호 칸에서 초점이 빠져도 오류 줄 없음", p3.inner_text("#suPhoneErr").strip() == "" and
           p3.eval_on_selector("#suPhoneField", "el => !el.classList.contains('is-error')"))
        ok("뒤로가기 → 시작 화면", (p3.eval_on_selector("#suBack", "el => el.click()") or True) and
           p3.wait_for_timeout(320) is None and
           p3.eval_on_selector("#gateSheet", "el => !el.classList.contains('is-open')"))

        # 3단계
        p3.eval_on_selector("#gateCta", "el => el.click()")
        p3.wait_for_timeout(360)
        p3.fill("#suPhone", "010-9999-8888")
        p3.eval_on_selector("#suSend", "el => el.click()")
        p3.wait_for_timeout(700)
        ok("1→2단계: 6자리 화면", p3.is_visible("#suVerify") and p3.is_visible('[data-su-digit="1"]'))
        ok("2단계 머리 하나 — 단계 제목이 머리", p3.evaluate(
            "() => { const lead = document.querySelector('.auth64-lead');"
            " const h = document.querySelector('#suT2');"
            " return lead.getBoundingClientRect().height === 0 && h.getBoundingClientRect().height > 4"
            " && h.textContent.indexOf('문자로 온 6자리') >= 0; }"))
        ok("2단계 부제에 가린 번호", "8888" in p3.inner_text("#suCodeLead"), p3.inner_text("#suCodeLead"))
        snap(p3, "v65_login_2_390_light")
        # v65 · 인증번호를 보낸 토스트가 고정 머리말(‹ · 2 / 3)을 덮지 않는다
        tg = p3.evaluate("""() => {
          const r = (s) => { const el = document.querySelector(s); if (!el) return null;
            const b = el.getBoundingClientRect(); if (getComputedStyle(el).display === 'none' || b.height < 1) return null;
            return {t: Math.round(b.top), b: Math.round(b.bottom), h: Math.round(b.height)}; };
          const toast = document.getElementById('toast');
          const back = document.getElementById('suBack');
          const bb = back.getBoundingClientRect();
          const hit = document.elementFromPoint(bb.left + bb.width / 2, bb.top + bb.height / 2);
          return {vh: window.innerHeight, head: r('#gateSheet .auth64-head'), toast: r('#toast'),
            on: toast.classList.contains('is-on'), auth64: document.body.classList.contains('auth64-open'),
            backHit: !!(hit && (hit === back || back.contains(hit))),
            cta: r('#signupFlow .su:not([hidden]) .su-cta')};
        }""")
        ok("토스트가 떠 있다(인증번호를 보냈어요)", tg["on"] and tg["toast"] is not None, tg["toast"])
        ok("토스트가 머리말(‹·단계)을 덮지 않는다", tg["toast"] and tg["head"] and tg["toast"]["t"] >= tg["head"]["b"],
           [tg["head"], tg["toast"]])
        ok("뒤로가기(‹)가 눌리는 자리에 있다", tg["backHit"] is True, tg["backHit"])
        ok("토스트가 주 버튼을 덮지 않는다", tg["toast"] and tg["cta"] and tg["toast"]["t"] >= tg["cta"]["b"],
           [tg["cta"], tg["toast"]])
        ok("로그인 전체 화면이 body.auth64-open", tg["auth64"] is True)
        ok("뒤로가기 라벨 '이전 단계로'", p3.get_attribute("#suBack", "aria-label") == "이전 단계로")
        p3.eval_on_selector("#suBack", "el => el.click()")
        p3.wait_for_timeout(300)
        ok("2단계에서 뒤로 → 1단계", p3.is_visible("#suSend") and p3.is_visible("#suPhone"))
        p3.eval_on_selector("#suSend", "el => el.click()")
        p3.wait_for_timeout(600)
        for i, d in enumerate("123456", 1):
            p3.fill('[data-su-digit="%d"]' % i, d)
        p3.eval_on_selector("#suVerify", "el => el.click()")
        p3.wait_for_timeout(700)
        ok("2→3단계: 이름+동의", p3.is_visible("#suStart") and p3.is_visible("#suName"))
        ok("동의 문구 필수 2개", "이용약관" in p3.inner_text(".su-consent") and "개인정보" in p3.inner_text(".su-consent"))
        snap(p3, "v65_login_3_390_light")
        p3.fill("#suName", "김순자")
        p3.eval_on_selector("#suStart", "el => el.click()")
        p3.wait_for_timeout(900)
        ok("가입 완료 → 보호자 홈", p3.eval_on_selector(".screen.is-active", "el => el.id") == "screen-home")
        ok("로그인 흐름 JS 오류 0", not e3, e3[:3])
        snap(p3, "v65_home_390_light")
        c3.close()

        # ── 5) 오류 안내 — 500 · 네트워크 끊김 ─────────────────────────
        for mode, want in (("fail", "문자를 보내지 못했어요"), ("abort", "인터넷 연결이 잠시 끊겼어요")):
            c4 = ctx_for(390, 844)
            p4 = c4.new_page()
            e4 = []
            p4.on("pageerror", lambda e: e4.append(str(e)))
            mock(p4, mode)
            boot(p4)
            p4.eval_on_selector("#gateSignupLink", "el => el.click()")
            p4.wait_for_timeout(360)
            p4.fill("#suPhone", "010-9999-8888")
            p4.eval_on_selector("#suSend", "el => el.click()")
            p4.wait_for_timeout(900)
            msg = p4.inner_text("#suPhoneErr").strip()
            ok("%s — 친절한 한국어 안내" % mode, want in msg, msg)
            ok("%s — 번호 칸이 오류 표시" % mode, p4.eval_on_selector("#suPhoneField", "el => el.classList.contains('is-error')"))
            ok("%s — '전화로 도와드릴까요?' 노출" % mode, p4.is_visible("#suHelp"))
            ok("%s — JS 오류 0" % mode, not e4, e4[:2])
            if mode == "fail":
                snap(p4, "v65_login_error_390_light")
            p4.eval_on_selector("#suHelpCall", "el => el.click()")
            p4.wait_for_timeout(500)
            ok("%s — 도움 버튼 → 콜백 시트" % mode,
               p4.eval_on_selector_all(".sheet-backdrop.is-open", "e=>e.map(x=>x.id)") == ["callSheet"],
               p4.eval_on_selector_all(".sheet-backdrop.is-open", "e=>e.map(x=>x.id)"))
            c4.close()

        # ── 6) 데모 경로 · 앱 화면 유지 ────────────────────────────────
        c5 = ctx_for(390, 844)
        p5 = c5.new_page()
        e5 = []
        p5.on("pageerror", lambda e: e5.append(str(e)))
        boot(p5, URL_DEMO)
        p5.eval_on_selector("#gateCta", "el => el.click()")
        p5.wait_for_timeout(400)
        ok("데모 — 역할 카드 3종", p5.eval_on_selector_all("#gateRoles [data-login]", "e=>e.length") == 3)
        ok("데모 — 단계 표시(1/3)는 숨김", not p5.is_visible("#suStepNo"))
        ok("데모 — 번호 칸", p5.is_visible("#gatePhone"))
        snap(p5, "v65_login_demo_390_light")
        p5.eval_on_selector('[data-login="customer"]', "el => el.click()")
        p5.wait_for_timeout(900)
        p5.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="mypage"]', "el => el.click()")
        p5.wait_for_timeout(500)
        ok("내 정보 — 목록 8줄(그대로)", p5.eval_on_selector_all("#screen-mypage .mp-row", "e=>e.length") == 8)
        ok("내 정보 카드 = 흰 면 + 1px 선", p5.evaluate(
            "() => { const s = getComputedStyle(document.querySelector('#screen-mypage .mp-top'));"
            " return s.backgroundColor === 'rgb(255, 255, 255)' && parseFloat(s.borderTopWidth) >= 1; }"))
        snap(p5, "v65_mypage_390_light")
        ok("앱 화면 JS 오류 0", not e5, e5[:2])
        c5.close()

        # ── 6-2) v65 · 스켈레톤 높이 · 근거 카드 표기 · 일지 카드 ─────────
        for w, h in ((375, 812), (320, 568), (1280, 900)):
            c7 = ctx_for(w, h)
            p7 = c7.new_page()
            e7 = []
            p7.on("pageerror", lambda e: e7.append(str(e)))
            boot(p7, URL_DEMO + "&skel=1&skelms=2000")
            p7.eval_on_selector('[data-login="customer"]', "el => el.click()")
            p7.wait_for_timeout(400)
            p7.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]', "el => el.click()")
            p7.wait_for_timeout(180)
            sk = p7.evaluate("""() => { const l = document.getElementById('teacherList');
              return {n: document.querySelectorAll('#teacherList .teacher.is-skel').length,
                h: Math.round(l.getBoundingClientRect().height),
                card: (document.querySelector('#teacherList .teacher.is-skel') || {}).getBoundingClientRect
                  ? Math.round(document.querySelector('#teacherList .teacher.is-skel').getBoundingClientRect().height) : null,
                var: l.style.getPropertyValue('--tt-skel-h')}; }""")
            p7.wait_for_timeout(2200)
            real = p7.evaluate("() => Math.round(document.getElementById('teacherList').getBoundingClientRect().height)")
            ok("%d — 스켈레톤이 결과 수만큼(8장)" % w, sk["n"] == 8, sk)
            ok("%d — 스켈레톤 목록 높이가 실제와 6px 이내" % w, abs(real - sk["h"]) <= 6, [sk["h"], real])
            ok("%d — 예약 높이를 목록에 건다" % w, (sk["var"] or "").endswith("px"), sk["var"])
            if w == 375:
                snap(p7, "v65_skel_375")
            ok("%d — 근거 카드가 후기 수와 평점을 구분" % w,
               "평점" in p7.inner_text("#whyPickCard") and "후기 128개" in p7.inner_text("#whyPickCard"))
            p7.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="journal"]', "el => el.click()")
            p7.wait_for_timeout(400)
            dm = p7.eval_on_selector("#journalDday .dday-meta", "el => el.innerHTML") if p7.query_selector("#journalDday .dday-meta") else ""
            ok("%d — 일지 메타의 점은 줄을 열지 않는다" % w,
               ("\u00a0· " in dm or "&nbsp;· " in dm) and "·\u00a0" not in dm and "·&nbsp;" not in dm, dm)
            ok("%d — 가로 넘침 0" % w, p7.evaluate("() => document.documentElement.scrollWidth") <= w + 1)
            ok("%d — JS 오류 0" % w, not e7, e7[:2])
            c7.close()

        # 320 + 아주 크게: 예정된 방문 카드의 배지가 글자 칸을 짓누르지 않는다
        c7b = ctx_for(320, 568)
        p7b = c7b.new_page()
        boot(p7b, URL_DEMO)
        p7b.evaluate("() => { document.documentElement.setAttribute('data-textsize', 'xl'); }")
        p7b.eval_on_selector('[data-login="customer"]', "el => el.click()")
        p7b.wait_for_timeout(400)
        p7b.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="journal"]', "el => el.click()")
        p7b.wait_for_timeout(450)
        dd = p7b.evaluate("""() => { const c = document.querySelector('#journalDday .dday-card'); if (!c) return null;
          const r = (s) => { const el = c.querySelector(s); if (!el) return null; const b = el.getBoundingClientRect();
            return {t: Math.round(b.top), b: Math.round(b.bottom), w: Math.round(b.width)}; };
          return {badge: r('.dday-badge'), main: r('.dday-main'), tip: r('.dday-tip')}; }""")
        ok("320 아주 크게 — 배지가 윗줄·본문이 카드 폭", dd and dd["badge"]["b"] <= dd["main"]["t"] + 1 and dd["main"]["w"] >= 200, dd)
        ok("320 아주 크게 — 준비물 안내 200px 이상", dd and dd["tip"]["w"] >= 200, dd)
        snap(p7b, "v65_320xl_journal")
        c7b.close()

        # ── 7) 다크 로그인 ─────────────────────────────────────────────
        c6 = ctx_for(390, 844, "dark")
        p6 = c6.new_page()
        boot(p6)
        p6.eval_on_selector("#gateSignupLink", "el => el.click()")
        p6.wait_for_timeout(420)
        ok("다크 로그인 — 바탕이 어둡다", p6.evaluate(
            "() => { const c = getComputedStyle(document.querySelector('#gateSheet .auth64-panel')).backgroundColor;"
            " const m = /rgb\\((\\d+), (\\d+), (\\d+)\\)/.exec(c);"
            " return !!m && (Number(m[1]) + Number(m[2]) + Number(m[3])) / 3 < 70; }"),
           p6.eval_on_selector("#gateSheet .auth64-panel", "el => getComputedStyle(el).backgroundColor"))
        snap(p6, "v65_login_1_390_dark")
        c6.close()

        browser.close()

    print("\nRESULT: %d passed, %d failed" % (ok_count, len(bad)))
    if bad:
        print("FAILURES:")
        for b in bad:
            print(" -", b)
        sys.exit(1)


if __name__ == "__main__":
    main()
