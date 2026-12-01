#!/usr/bin/env python3
"""v64 · 전 진입점 오류 전수 탐침 (로컬 index.html).

실제 Chromium에서 pageerror·console.error를 모으며 화면을 실제로 눌러 본다.
Supabase(/auth/v1, /rest/v1)는 모두 가로채 mock으로 응답한다 → 실제 문자·데이터 없음.

실행: python3 tests/_probe_v64_sweep.py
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
OUT = "/workspace/scratch/probe_v64"
os.makedirs(OUT, exist_ok=True)
logs = []


def jwt(sub="u-1"):
    def b64(o):
        return base64.urlsafe_b64encode(json.dumps(o).encode()).decode().rstrip("=")
    return b64({"alg": "HS256"}) + "." + b64({"sub": sub, "phone": "+821099998888"}) + ".sig"


def attach(pg, tag):
    pg.on("pageerror", lambda e: logs.append((tag, "pageerror", str(e))))
    pg.on("console", lambda m: logs.append((tag, "console." + m.type, m.text)) if m.type == "error" else None)


def mock_api(pg, mode="ok"):
    def handler(route):
        u = route.request.url
        if mode == "fail" and "/auth/v1/otp" in u:
            return route.fulfill(status=500, body=json.dumps({"code": 500, "error_code": "unexpected_failure",
                                                              "msg": "Error sending SMS: hook failed"}),
                                 headers={"content-type": "application/json"})
        if mode == "abort" and "/auth/v1/" in u:
            return route.abort()
        if "/auth/v1/otp" in u:
            return route.fulfill(status=200, body="{}", headers={"content-type": "application/json"})
        if "/auth/v1/verify" in u:
            return route.fulfill(status=200, body=json.dumps({
                "access_token": jwt(), "refresh_token": "r", "expires_in": 3600,
                "user": {"id": "u-1", "phone": "+821099998888"}}), headers={"content-type": "application/json"})
        return route.fulfill(status=200, body="[]", headers={"content-type": "application/json"})
    pg.route("**/auth/v1/**", handler)
    pg.route("**/rest/v1/**", handler)


def shot(pg, name):
    try:
        pg.screenshot(path=os.path.join(OUT, name + ".png"))
    except Exception:
        pass


def sweep_real(b):
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    pg = ctx.new_page()
    attach(pg, "real")
    mock_api(pg, "ok")
    pg.goto(URL, wait_until="load")
    pg.wait_for_timeout(700)
    shot(pg, "r01_gate")

    # 첫 화면 링크들
    pg.click("#gateSignupLink"); pg.wait_for_timeout(400)
    shot(pg, "r02_login")
    pg.click("#suBack"); pg.wait_for_timeout(350)
    pg.click("#gateRegionBtn"); pg.wait_for_timeout(400)
    shot(pg, "r03_region")
    pg.select_option("#regionProvince", index=1); pg.wait_for_timeout(250)
    pg.keyboard.press("Escape"); pg.wait_for_timeout(350)
    # 전화로 도와드리기 — 게이트를 닫고 콜백 시트를 연다(닫으면 앱이 보인다) → 이어서 새로 열기
    pg.click("#gateCall"); pg.wait_for_timeout(500)
    shot(pg, "r04_call")
    pg.keyboard.press("Escape"); pg.wait_for_timeout(300)
    pg.goto(URL, wait_until="load"); pg.wait_for_timeout(600)

    # 가입 3단계 (mock)
    pg.click("#gateCta"); pg.wait_for_timeout(400)
    pg.fill("#suPhone", "010-9999-8888")
    pg.click("#suSend"); pg.wait_for_timeout(600)
    shot(pg, "r05_code")
    for i, d in enumerate("123456", 1):
        pg.fill('[data-su-digit="%d"]' % i, d)
    pg.click("#suVerify"); pg.wait_for_timeout(700)
    shot(pg, "r06_name")
    pg.fill("#suName", "김순자")
    pg.click("#suConsentToggle"); pg.wait_for_timeout(250)
    pg.click("#suOpt"); pg.wait_for_timeout(150)
    pg.click("#suStart"); pg.wait_for_timeout(900)
    shot(pg, "r07_home")

    # 탭 · 내 정보 메뉴 · 설정
    for tab in ["teachers", "booking", "journal", "mypage", "home"]:
        pg.click('.tabbtn[data-tab="%s"]' % tab); pg.wait_for_timeout(500)
        shot(pg, "r08_" + tab)
    pg.click('.tabbtn[data-tab="mypage"]'); pg.wait_for_timeout(400)
    # 설정(톱니바퀴) — 글자 크기·테마
    try:
        pg.click('.tabbar[data-mode="customer"] .tabbtn[data-tab="mypage"]'); pg.wait_for_timeout(400)
        pg.click("#mpSettings"); pg.wait_for_timeout(400)
        pg.eval_on_selector_all("#mpTextSize [data-textsize]", "e=>e[1] && e[1].click()"); pg.wait_for_timeout(350)
        pg.eval_on_selector_all("#mpTheme [data-theme-opt]", "e=>e[2] && e[2].click()"); pg.wait_for_timeout(350)
        shot(pg, "r09_dark")
        pg.eval_on_selector_all("#mpTextSize [data-textsize]", "e=>e[0] && e[0].click()"); pg.wait_for_timeout(300)
        pg.eval_on_selector_all("#mpTheme [data-theme-opt]", "e=>e[0] && e[0].click()"); pg.wait_for_timeout(300)
        pg.keyboard.press("Escape"); pg.wait_for_timeout(300)
    except Exception as e:
        print("settings fail", str(e)[:120])
    # 내 정보 목록 전부(마지막 줄은 지원서 화면으로 이동해 탭바가 사라진다 — 맨 끝에 둔다)
    pg.click('.tabbtn[data-tab="mypage"]'); pg.wait_for_timeout(400)
    n = pg.eval_on_selector_all(".mp-row", "e=>e.length")
    for i in range(n):
        if not pg.is_visible(".mp-row"):
            break
        pg.eval_on_selector_all(".mp-row", "e=>e[%d] && e[%d].click()" % (i, i)); pg.wait_for_timeout(420)
        pg.keyboard.press("Escape"); pg.wait_for_timeout(220)
    # 튜토리얼 다시 보기
    try:
        pg.evaluate("()=>{try{localStorage.removeItem('ttokttok_tutorial_v1');}catch(e){}}")
        pg.goto(URL + "&tutorial=1", wait_until="load"); pg.wait_for_timeout(1200)
        shot(pg, "r10_tutorial")
        for _ in range(4):
            pg.evaluate("()=>{const b=document.querySelector('#tutorialNext, #tutNext, [data-tut-next]'); if(b) b.click();}")
            pg.wait_for_timeout(300)
        shot(pg, "r11_tutorial_end")
    except Exception as e:
        print("tutorial fail", str(e)[:120])
    ctx.close()


def sweep_auth_errors(b):
    for mode in ("fail", "abort"):
        ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
        pg = ctx.new_page()
        attach(pg, "err-" + mode)
        mock_api(pg, mode)
        pg.goto(URL, wait_until="load"); pg.wait_for_timeout(600)
        pg.click("#gateSignupLink"); pg.wait_for_timeout(350)
        pg.fill("#suPhone", "010-9999-8888")
        pg.click("#suSend"); pg.wait_for_timeout(900)
        shot(pg, "e_%s_send" % mode)
        print(mode, "| err:", pg.inner_text("#suPhoneErr").strip(), "| help:", pg.is_visible("#suHelp"))
        if pg.is_visible("#suHelp"):
            pg.click("#suHelpCall"); pg.wait_for_timeout(500)
            print(mode, "| help call sheet:", pg.eval_on_selector_all(".sheet-backdrop.is-open", "e=>e.map(x=>x.id)"))
        ctx.close()


def sweep_demo(b):
    for role in ("customer", "therapist", "admin"):
        ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
        pg = ctx.new_page()
        attach(pg, "demo-" + role)
        pg.goto(URL + "&auth=demo", wait_until="load"); pg.wait_for_timeout(600)
        pg.click("#gateCta"); pg.wait_for_timeout(400)
        shot(pg, "d_%s_login" % role)
        print(role, "stepno visible:", pg.is_visible("#suStepNo"))
        pg.click('[data-login="%s"]' % role); pg.wait_for_timeout(900)
        tabs = pg.eval_on_selector_all(".tabbar[data-mode=\"%s\"] .tabbtn" % ("customer" if role == "customer" else role), "e=>e.map(x=>x.getAttribute('data-tab'))")
        if not tabs:
            tabs = pg.eval_on_selector_all(".tabbar .tabbtn", "e=>e.filter(x=>x.offsetParent).map(x=>x.getAttribute('data-tab'))")
        print(role, "tabs:", tabs)
        for tab in tabs:
            try:
                pg.evaluate("(t)=>{const b=[...document.querySelectorAll('.tabbar .tabbtn')].find(x=>x.getAttribute('data-tab')===t && x.offsetParent); if(b) b.click();}", tab); pg.wait_for_timeout(420)
                shot(pg, "d_%s_%s" % (role, tab))
            except Exception as e:
                print(role, tab, "fail", str(e)[:100])
        # 내 정보 목록 전부
        if pg.is_visible('.tabbtn[data-tab="mypage"]'):
            pg.evaluate("()=>{const b=[...document.querySelectorAll('.tabbtn')].find(x=>x.getAttribute('data-tab')==='mypage'&&x.offsetParent); if(b)b.click();}"); pg.wait_for_timeout(400)
            n = pg.eval_on_selector_all(".mp-row", "e=>e.length")
            for i in range(n):
                pg.eval_on_selector_all(".mp-row", "e=>e[%d] && e[%d].click()" % (i, i)); pg.wait_for_timeout(380)
                pg.keyboard.press("Escape"); pg.wait_for_timeout(200)
        ctx.close()


def main():
    with sync_playwright() as p:
        b = p.chromium.launch()
        sweep_real(b)
        sweep_auth_errors(b)
        sweep_demo(b)
        b.close()
    print("\n=== LOGS (%d) ===" % len(logs))
    seen = set()
    for tag, kind, text in logs:
        k = (kind, text[:180])
        if k in seen:
            continue
        seen.add(k)
        print(tag, "|", kind, "|", text[:300])


if __name__ == "__main__":
    main()
