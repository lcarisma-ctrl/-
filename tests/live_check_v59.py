#!/usr/bin/env python3
"""v59 라이브 확인 — 첫 방문 전 전자 동의서 · 방문 확인서 · 말로 쓰기 · 관리자 배너 대비."""
import os
os.environ["LD_LIBRARY_PATH"] = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
from playwright.sync_api import sync_playwright

URL = "https://lcarisma-ctrl.github.io/-/?v=59&skipTutorial=1&intro=0"
okc = 0
bad = []


def ok(name, cond, extra=""):
    global okc
    if cond:
        okc += 1
        print("  ✓", name)
    else:
        bad.append(name + (" :: " + str(extra) if extra else ""))
        print("  ✗", name, extra)


with sync_playwright() as p:
    br = p.chromium.launch(args=["--no-sandbox", "--font-render-hinting=none"])
    ctx = br.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ko-KR")
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL)
    pg.wait_for_function("window.__ttokttokBooted === true", timeout=30000)
    pg.wait_for_timeout(400)
    ok("v59 라이브 HTTP·부팅", True)
    ok("app-version v59", pg.evaluate("() => document.querySelector('meta[name=app-version]').content") == "v59",
       pg.evaluate("() => document.querySelector('meta[name=app-version]').content"))

    # 보호자 → 예약 4단계 → 동의서
    pg.evaluate("() => document.querySelector('#gateCta').click()")
    pg.wait_for_timeout(260)
    pg.evaluate("() => document.querySelector('#gateSheet [data-login=\"customer\"]').click()")
    pg.wait_for_timeout(600)
    ok("보호자 홈 착지", pg.is_visible("#screen-home"))
    pg.evaluate("() => document.querySelector('.tabbtn[data-tab=\"booking\"]').click()")
    pg.wait_for_timeout(300)
    pg.select_option("#bookProvince", "서울")
    pg.wait_for_timeout(120)
    pg.evaluate("() => { const d=document.querySelector('#bookDistrict'); d.value=d.options[1].value; d.dispatchEvent(new Event('change',{bubbles:true})); }")
    pg.fill("#bookAddress", "대치동 123-4, 101동 1203호")
    pg.evaluate("() => document.querySelector('#bookSyms .pick').click()")
    pg.evaluate("() => document.querySelector('[data-next=\"1\"]').click()")
    pg.wait_for_timeout(240)
    pg.evaluate("() => document.querySelector('#bookDates .date-chip').click()")
    pg.wait_for_timeout(180)
    pg.evaluate("() => { const b=[...document.querySelectorAll('#bookSlots button:not([disabled])')][0]; if(b) b.click(); }")
    pg.wait_for_timeout(180)
    pg.evaluate("() => document.querySelector('[data-next=\"2\"]').click()")
    pg.wait_for_timeout(280)
    pg.evaluate("() => document.querySelector('#passList [data-pass=\"p1\"]').click()")
    pg.wait_for_timeout(150)
    pg.evaluate("() => document.querySelector('[data-next=\"3\"]').click()")
    pg.wait_for_timeout(400)
    ok("예약 4단계 동의서 카드(시드 계정 = 동의 완료)", pg.inner_text("#bookConsentChip") == "동의 완료", pg.inner_text("#bookConsentChip"))
    ok("동의 시각·버전 표기", "consent.v1" in pg.inner_text("#bookConsentLine"), pg.inner_text("#bookConsentLine"))
    pg.evaluate("() => document.querySelector('#bookConsentOpen').click()")
    pg.wait_for_timeout(320)
    ok("동의서 시트 항목 5(필수 3·선택 2)", pg.eval_on_selector_all("#consentList .consent-item", "els => els.length") == 5)
    ok("민감정보 기본 꺼짐", pg.evaluate("() => document.querySelector('#consentChk-sensitive').checked === false"))
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(220)

    # 확인서
    pg.evaluate("() => document.querySelector('.tabbtn[data-tab=\"mypage\"]').click()")
    pg.wait_for_timeout(320)
    pg.evaluate("() => document.querySelector('[data-booking=\"TT-261021-7302\"] [data-manage]').click()")
    pg.wait_for_timeout(300)
    pg.evaluate("() => document.querySelector('#manageSheetBody [data-visit-doc]').click()")
    pg.wait_for_timeout(400)
    body = pg.inner_text("#visitDocBody")
    ok("확인서 시트·문서번호", pg.evaluate("() => (window.__ttokttokVisitDoc||{}).docNo") == "VC-261021-7302")
    ok("확인서 필수 항목·사업자 표기", all(k in body for k in ("예약번호", "방문 일정", "박서준 선생님", "회차", "결제 수단", "상호 똑똑쌤")))
    ok("세금계산서 아님 고지", "세금계산서·현금영수증이 아닙니다" in body)
    pg.screenshot(path="/workspace/work/ttokttok-ci-push/preview/live_v59_visit_doc.png")
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(200)

    # 말로 쓰기 (라이브 브라우저에서 버튼·훅)
    pg.evaluate("() => document.querySelector('#rolePill').click()")
    pg.wait_for_timeout(220)
    pg.evaluate("() => document.querySelector('#roleSheet [data-role-switch=\"therapist\"]').click()")
    pg.wait_for_timeout(560)
    pg.evaluate("() => document.querySelector('.tabbtn[data-tab=\"tp-journal\"]').click()")
    pg.wait_for_timeout(420)
    st = pg.evaluate("() => window.__ttokttokVoice.state()")
    ok("말로 쓰기 훅·버튼(지원 여부는 브라우저에 따름)", pg.is_visible("#qlVoiceBlock") and "limitSec" in st, st)
    ok("음성 원본 없음(hasAudio false)", pg.evaluate("() => window.__ttokttokVoice.hasAudio() === false"))

    # 관리자 배너 대비
    pg.evaluate("() => document.querySelector('#rolePill').click()")
    pg.wait_for_timeout(220)
    pg.evaluate("() => document.querySelector('#roleSheet [data-role-switch=\"admin\"]').click()")
    pg.wait_for_timeout(600)
    c = pg.evaluate("""() => {
      const parse = (s) => { const m = String(s).match(/rgba?\\(([^)]+)\\)/); if (!m) return null;
        const p = m[1].split(/[\\s,\\/]+/).map(Number); return {r:p[0],g:p[1],b:p[2],a:p.length>3?p[3]:1}; };
      const lum = (c) => { const f=(v)=>{v/=255;return v<=0.03928?v/12.92:Math.pow((v+0.055)/1.055,2.4);};
        return 0.2126*f(c.r)+0.7152*f(c.g)+0.0722*f(c.b); };
      const over = (t,b) => { const a=t.a+b.a*(1-t.a); if(!a) return {r:0,g:0,b:0,a:0};
        return {r:(t.r*t.a+b.r*b.a*(1-t.a))/a,g:(t.g*t.a+b.g*b.a*(1-t.a))/a,b:(t.b*t.a+b.b*b.a*(1-t.a))/a,a}; };
      const el = document.querySelector('.admin-hero [data-tut-open]');
      const cs = getComputedStyle(el);
      let fg = parse(cs.color), own = parse(cs.backgroundColor), bg = {r:8,g:20,b:39,a:1};
      if (own && own.a > 0.01) bg = over(own, bg);
      if (fg.a < 1) fg = over(fg, bg);
      const l1 = lum(fg), l2 = lum(bg);
      return Math.round(((Math.max(l1,l2)+0.05)/(Math.min(l1,l2)+0.05))*100)/100;
    }""")
    ok("관리자 배너 안내 링크 대비 ≥ 4.5:1", c >= 4.5, c)
    ok("JS 오류 0", not errs, errs[:2])
    pg.screenshot(path="/workspace/work/ttokttok-ci-push/preview/live_v59_admin.png")
    ctx.close()
    br.close()

print("\nRESULT: %d passed, %d failed" % (okc, len(bad)))
if bad:
    for b in bad:
        print("  -", b)
    raise SystemExit(1)
