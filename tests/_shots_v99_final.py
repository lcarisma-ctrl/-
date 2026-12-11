#!/usr/bin/env python3
"""v99 배포용 캡처 — 홈(320·390·1280)·자세히 보기·찾기(390·1280)·마이페이지·설정."""
import os
ROOT = "/workspace/work/ttokttok-v80"
OUT = "/workspace/downloads/ttokttok-v99"
os.makedirs(OUT, exist_ok=True)
LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB
from playwright.sync_api import sync_playwright

URL = "file://" + ROOT + "/index.html?auth=demo&intro=0&skipTutorial=1"

with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files"])
    for w, h, tag, mobile in ((320, 568, "320", True), (390, 844, "390", True), (1280, 900, "1280", False)):
        ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2,
                            is_mobile=mobile, has_touch=mobile, locale="ko-KR")
        pg = ctx.new_page()
        pg.goto(URL)
        pg.wait_for_function("window.__ttokttokBooted === true")
        pg.wait_for_timeout(600)
        pg.click("#gateSignupLink"); pg.wait_for_timeout(400)
        pg.click('[data-login="customer"]'); pg.wait_for_timeout(1400)
        pg.screenshot(path=f"{OUT}/99-01-홈-{tag}.png")
        if w == 390:
            pg.click("#h81More"); pg.wait_for_timeout(500)
            pg.screenshot(path=f"{OUT}/99-02-홈-자세히보기-390.png")
            pg.click("#h81More"); pg.wait_for_timeout(300)
        pg.click('#homeSimple81 [data-go="teachers"]'); pg.wait_for_timeout(900)
        pg.screenshot(path=f"{OUT}/99-03-선생님찾기-{tag}.png")
        pg.click('.tabbar[data-mode="customer"] .tabbtn[data-tab="mypage"]'); pg.wait_for_timeout(600)
        pg.screenshot(path=f"{OUT}/99-04-마이페이지-{tag}.png")
        if w == 390:
            pg.click("#mpSettings"); pg.wait_for_timeout(700)
            pg.screenshot(path=f"{OUT}/99-05-설정-390.png")
        ctx.close()
    b.close()
print("saved", OUT)
