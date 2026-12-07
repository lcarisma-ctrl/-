#!/usr/bin/env python3
"""v79 · 대표 스크린샷 + 넘침 점검 — /workspace/downloads/ttokttok-v79/.

찍는 것: 테스트 배지(390) · 콘솔 · 콘솔 시딩 뒤 · 관리자 입금 배지 ·
결제 4단계 시뮬 · 320/768 콘솔 · 다크모드.
넘침 점검: 320·390·768에서 문서 가로 스크롤 0, 콘솔 시트 넘침 0, 터치 44px.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB
from playwright.sync_api import sync_playwright  # noqa: E402

OUT = "/workspace/downloads/ttokttok-v79"
os.makedirs(OUT, exist_ok=True)
BASE = "file://" + os.path.join(ROOT, "index.html") + "?test=1&intro=0&skipTutorial=1"


def main():
    report = {"overflow": [], "touch": [], "shots": []}
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])

        def ctx_for(w, h, theme="light"):
            c = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2 if w < 700 else 1,
                              is_mobile=w < 1000, has_touch=w < 1000, locale="ko-KR",
                              color_scheme=theme)
            pg = c.new_page()
            pg.goto(BASE)
            pg.wait_for_timeout(900)
            return c, pg

        def shot(pg, name):
            path = os.path.join(OUT, name + ".png")
            pg.screenshot(path=path, full_page=False)
            report["shots"].append(path)

        def overflow(pg):
            return pg.evaluate("""() => ({
              doc: document.documentElement.scrollWidth - window.innerWidth,
              sheet: (() => { const s=document.querySelector('#testConsole .sheet'); if(!s) return 0;
                return Math.max(0, s.scrollWidth - s.clientWidth); })()
            })""")

        # 390 — 배지 · 콘솔 · 시딩
        c, pg = ctx_for(390, 844)
        shot(pg, "v79_390_home_badge")
        report["overflow"].append(["390 home", overflow(pg)])
        pg.click("#testConsoleOpen")
        pg.wait_for_timeout(320)
        shot(pg, "v79_390_console")
        report["overflow"].append(["390 console", overflow(pg)])
        pg.click("#testSeed")
        pg.wait_for_timeout(400)
        pg.evaluate("document.querySelector('#testConsole .sheet-scroll').scrollTop = 420")
        pg.wait_for_timeout(200)
        shot(pg, "v79_390_console_seeded")
        # 관리자 역할 — 입금 배지
        pg.evaluate("document.querySelector('#testConsole .sheet-scroll').scrollTop = 0")
        pg.click('#testConsole [data-test-role="admin"]')
        pg.wait_for_timeout(700)
        shot(pg, "v79_390_admin_pay_badges")
        try:
            pg.evaluate("document.querySelector('#adminResvQueue').scrollIntoView({block:'start'})")
            pg.wait_for_timeout(300)
            pg.screenshot(path=os.path.join(OUT, "v79_390_admin_queue_pay.png"))
            report["shots"].append(os.path.join(OUT, "v79_390_admin_queue_pay.png"))
        except Exception as e:
            report["shots"].append("admin queue shot failed: " + str(e))
        # 결제 4단계(테스트 패널)
        pg.click("#testConsoleOpen")
        pg.wait_for_timeout(250)
        pg.click('#testConsole [data-test-role="customer"]')
        pg.wait_for_timeout(400)
        pg.click("#testConsoleOpen")
        pg.wait_for_timeout(250)
        pg.click('#testConsole [data-test-pay="success"]')
        pg.click("#testGoPay")
        pg.wait_for_timeout(700)
        pg.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        pg.wait_for_timeout(250)
        shot(pg, "v79_390_pay_step4_sim")
        rep = pg.evaluate("""() => {
          const btns = [...document.querySelectorAll('#testConsole button, .test-bar button, #testPayPanel button')];
          const small = btns.filter(b => { const r=b.getBoundingClientRect(); return r.width>0 && r.height>0 && r.height < 44; })
                            .map(b => (b.textContent||'').trim().slice(0,20) + ':' + Math.round(b.getBoundingClientRect().height));
          return small;
        }""")
        report["touch"].append(["390 console buttons <44px", rep])
        c.close()

        # 일반 모드(테스트 흔적 없음)
        c0 = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ko-KR")
        pg0 = c0.new_page()
        pg0.goto("file://" + os.path.join(ROOT, "index.html") + "?auth=demo&intro=0&skipTutorial=1")
        pg0.wait_for_timeout(800)
        pg0.screenshot(path=os.path.join(OUT, "v79_390_normal_no_badge.png"))
        report["shots"].append(os.path.join(OUT, "v79_390_normal_no_badge.png"))
        c0.close()

        # 320
        c, pg = ctx_for(320, 740)
        pg.click("#testConsoleOpen")
        pg.wait_for_timeout(350)
        shot(pg, "v79_320_console")
        report["overflow"].append(["320 console", overflow(pg)])
        pg.click("#testSeed")
        pg.wait_for_timeout(350)
        pg.evaluate("document.querySelector('#testConsole .sheet-scroll').scrollTop = 520")
        pg.wait_for_timeout(200)
        shot(pg, "v79_320_console_seeded")
        report["overflow"].append(["320 console seeded", overflow(pg)])
        c.close()

        # 768
        c, pg = ctx_for(768, 1024)
        pg.click("#testConsoleOpen")
        pg.wait_for_timeout(350)
        shot(pg, "v79_768_console")
        report["overflow"].append(["768 console", overflow(pg)])
        c.close()

        # 다크
        c, pg = ctx_for(390, 844, theme="dark")
        pg.click("#testConsoleOpen")
        pg.wait_for_timeout(350)
        pg.click("#testSeed")
        pg.wait_for_timeout(350)
        shot(pg, "v79_390_console_dark")
        report["overflow"].append(["390 dark console", overflow(pg)])
        c.close()

        b.close()
    print(json.dumps(report, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
