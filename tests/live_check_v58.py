#!/usr/bin/env python3
"""v58 라이브 확인 — 역할 랜딩·저장 계정·GPS·도착 안내·관리자 화면."""
import os
os.environ["LD_LIBRARY_PATH"] = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
from playwright.sync_api import sync_playwright
URL = "https://lcarisma-ctrl.github.io/-/?v=58&skipTutorial=1&intro=0"
okc = 0; bad = []
def ok(name, cond, extra=""):
    global okc
    if cond: okc += 1; print("  ✓", name)
    else: bad.append(name + (" :: " + str(extra) if extra else "")); print("  ✗", name, extra)
with sync_playwright() as p:
    br = p.chromium.launch(args=["--no-sandbox", "--font-render-hinting=none"])
    ctx = br.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, has_touch=True, locale="ko-KR")
    ctx.grant_permissions(["geolocation"]); ctx.set_geolocation({"latitude": 37.7231, "longitude": 126.7646})
    pg = ctx.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL); pg.wait_for_function("window.__ttokttokBooted === true", timeout=30000); pg.wait_for_timeout(400)
    ok("v58 라이브 HTTP·부팅", True)
    pg.eval_on_selector("#gateCta", "el=>el.click()"); pg.wait_for_timeout(150)
    pg.eval_on_selector('[data-login="customer"]', "el=>el.click()"); pg.wait_for_timeout(600)
    ok("보호자 홈 랜딩", pg.evaluate("()=>window.__ttokttokRole.role") == "customer" and pg.is_visible("#screen-home"))
    pg.eval_on_selector('.tabbtn[data-tab="teachers"]', "el=>el.click()"); pg.wait_for_timeout(300)
    pg.eval_on_selector("#gpsRetry", "el=>el.click()"); pg.wait_for_timeout(1500)
    ok("GPS 거리순", pg.evaluate("()=>window.__ttokttokGps.status") == "ok")
    pg.eval_on_selector("#rolePill", "el=>el.click()"); pg.wait_for_timeout(150)
    pg.eval_on_selector('#roleSheet [data-role-switch="therapist"]', "el=>el.click()"); pg.wait_for_timeout(500)
    ok("선생님 오늘 방문", pg.is_visible("#screen-tp-home") and "오늘 방문" in pg.inner_text("#tpToday"))
    pg.eval_on_selector('[data-tp-depart="s1"]', "el=>el.click()"); pg.wait_for_timeout(300)
    pg.eval_on_selector("#rolePill", "el=>el.click()"); pg.wait_for_timeout(100)
    pg.eval_on_selector('#roleSheet [data-role-switch="customer"]', "el=>el.click()"); pg.wait_for_timeout(400)
    ok("보호자 도착 안내", "이동 중" in pg.inner_text("#homeArrival"))
    pg.eval_on_selector("#rolePill", "el=>el.click()"); pg.wait_for_timeout(100)
    pg.eval_on_selector('#roleSheet [data-role-switch="admin"]', "el=>el.click()"); pg.wait_for_timeout(500)
    ok("관리자 대시보드", pg.is_visible("#screen-admin") and pg.is_visible("#adminSettleSummary"))
    ok("JS 오류 0", not errs, errs[:2])
    pg.screenshot(path="/workspace/work/ttokttok-ci-push/preview/live_v58_admin.png")
    br.close()
print("\nRESULT: %d passed, %d failed" % (okc, len(bad)))
if bad:
    print("FAILURES:"); [print(" -", x) for x in bad]
    raise SystemExit(1)
