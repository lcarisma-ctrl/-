#!/usr/bin/env python3
"""v64 · 진입점 전수 오류 탐침 — 라이브 v63 화면을 실제로 눌러 pageerror·console.error를 모은다.

- Supabase(/auth/v1/otp) 요청은 **가로채서 끊는다**(route abort) → 실제 문자가 한 건도 나가지 않는다.
- 데모 모드(?auth=demo)에서도 같은 탐침을 돌린다(역할·탭·내 정보·설정·튜토리얼).

실행: python3 tests/_probe_v64_errors.py [url]
결과: /workspace/scratch/probe_v64/*.png + 표준출력
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB

from playwright.sync_api import sync_playwright  # noqa: E402

URL = sys.argv[1] if len(sys.argv) > 1 else "https://lcarisma-ctrl.github.io/-/?v=63"
OUT = "/workspace/scratch/probe_v64"
os.makedirs(OUT, exist_ok=True)

logs = []


def attach(pg, tag):
    def on_err(e):
        logs.append((tag, "pageerror", str(e)))

    def on_console(m):
        if m.type in ("error",):
            logs.append((tag, "console.error", m.text))
        elif m.type == "warning":
            logs.append((tag, "console.warn", m.text))
    pg.on("pageerror", on_err)
    pg.on("console", on_console)


def step(pg, tag, desc):
    try:
        pg.screenshot(path=os.path.join(OUT, f"{tag}_{desc}.png"))
    except Exception:
        pass


def run(pg, tag):
    attach(pg, tag)
    pg.goto(URL, wait_until="networkidle", timeout=60000)
    pg.wait_for_timeout(1800)  # 인트로
    step(pg, tag, "01_gate")
    print(tag, "gate cta:", pg.is_visible("#gateCta"), "points:", pg.eval_on_selector_all(".gate-point", "e=>e.length"))

    # 예약하기
    pg.click("#gateCta")
    pg.wait_for_timeout(700)
    step(pg, tag, "02_cta")
    print(tag, "after cta sheet visible:", pg.is_visible("#gateSheet"))
    # 닫기
    try:
        pg.click("#gateSheet [data-gate-close]", timeout=3000)
        pg.wait_for_timeout(400)
    except Exception as e:
        print(tag, "close fail", e)

    # 로그인
    try:
        pg.click("#gateSignupLink")
        pg.wait_for_timeout(700)
        step(pg, tag, "03_login")
        pg.fill("#suPhone", "010-9999-8888") if pg.is_visible("#suPhone") else None
        pg.route("**/auth/v1/**", lambda route: route.abort())
        pg.click("#suSend")
        pg.wait_for_timeout(1500)
        step(pg, tag, "04_send_fail")
        print(tag, "send err:", pg.inner_text("#suPhoneErr") if pg.is_visible("#suPhoneErr") else "(none)")
        pg.unroute("**/auth/v1/**")
        pg.click("#gateSheet [data-gate-close]")
        pg.wait_for_timeout(400)
    except Exception as e:
        print(tag, "login flow fail:", e)

    # 전화로 도와드리기
    try:
        pg.click("#gateCall")
        pg.wait_for_timeout(700)
        step(pg, tag, "05_call")
        print(tag, "call sheet:", pg.eval_on_selector_all(".sheet-backdrop.is-open", "e=>e.map(x=>x.id)"))
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(400)
    except Exception as e:
        print(tag, "call fail:", e)

    # 서비스 지역
    try:
        pg.click("#gateRegionLink")
        pg.wait_for_timeout(600)
        step(pg, tag, "06_region")
        pg.select_option("#regionProvince", index=1)
        pg.wait_for_timeout(400)
        step(pg, tag, "07_region_sel")
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(300)
    except Exception as e:
        print(tag, "region fail:", e)

    # 선생님 지원
    try:
        pg.click("#gateTeacherLink")
        pg.wait_for_timeout(900)
        step(pg, tag, "08_teacher_apply")
        print(tag, "apply visible:", pg.eval_on_selector_all("[id*=pp],[id*=partner]", "e=>e.filter(x=>x.offsetParent).map(x=>x.id).slice(0,8)"))
    except Exception as e:
        print(tag, "teacher fail:", e)


def run_demo(pg, tag):
    attach(pg, tag)
    pg.goto(URL + "&auth=demo", wait_until="networkidle", timeout=60000)
    pg.wait_for_timeout(1800)
    step(pg, tag, "10_gate")
    pg.click('[data-login="customer"]', timeout=8000) if pg.is_visible('[data-login="customer"]') else None
    pg.wait_for_timeout(900)
    step(pg, tag, "11_home")
    for tab in ["home", "teachers", "booking", "journal", "mypage"]:
        try:
            pg.click(f'.tabbtn[data-tab="{tab}"]', timeout=4000)
            pg.wait_for_timeout(700)
            step(pg, tag, f"12_tab_{tab}")
        except Exception as e:
            print(tag, "tab fail", tab, e)
    # 내 정보 메뉴
    try:
        rows = pg.eval_on_selector_all("#mypage .mp-row", "e=>e.map(x=>x.textContent.trim().slice(0,14))")
        print(tag, "mp rows:", rows)
    except Exception as e:
        print(tag, "mp rows fail", e)


def main():
    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
        pg = ctx.new_page()
        run(pg, "live")
        ctx2 = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
        pg2 = ctx2.new_page()
        run_demo(pg2, "demo")
        b.close()
    print("\n=== LOGS ===")
    seen = set()
    for row in logs:
        k = (row[1], row[2][:160])
        if k in seen:
            continue
        seen.add(k)
        print(" | ".join(row)[:400])


if __name__ == "__main__":
    main()
