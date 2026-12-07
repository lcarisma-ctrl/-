#!/usr/bin/env python3
"""v78 · 실브라우저 확인 — 768 1단계 두 열 · 회차권 5장 균형 · 2단계 비수도권 안내.

실행: python3 tests/_probe_v78.py [폴더경로]
  폴더를 주면 그 폴더의 index.html(예: v77)을 기준선으로 같이 잰다.
출력: preview/v78/ 스크린샷 + 콘솔 표
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB

from playwright.sync_api import sync_playwright  # noqa: E402

OUT = os.path.join(ROOT, "preview", "v78")
os.makedirs(OUT, exist_ok=True)
BASE = sys.argv[1] if len(sys.argv) > 1 else None


def url_of(folder):
    return "file://" + os.path.join(folder, "index.html") + "?auth=demo&intro=0&skipTutorial=1"


PROBE1 = """
() => {
  const f = document.querySelector('#wstep-1 .form');
  const prov = document.querySelector('#f-bookProvince').getBoundingClientRect();
  const dist = document.querySelector('#f-bookDistrict').getBoundingClientRect();
  const step = document.querySelector('#wstep-1').getBoundingClientRect();
  const gr = getComputedStyle(f);
  return { cols: gr.gridTemplateColumns, display: gr.display,
           provTop: Math.round(prov.top), distTop: Math.round(dist.top),
           sameRow: Math.abs(prov.top - dist.top) < 2,
           provW: Math.round(prov.width), distW: Math.round(dist.width),
           stepH: Math.round(step.height) };
}
"""

PROBE3 = """
() => {
  const list = document.querySelector('#passList');
  const cards = [...list.querySelectorAll('.pass')].map(el => {
    const r = el.getBoundingClientRect();
    return { id: el.getAttribute('data-pass'), left: Math.round(r.left), top: Math.round(r.top),
             w: Math.round(r.width), h: Math.round(r.height),
             bTop: Math.round(el.querySelector('.pass-price b').getBoundingClientRect().top),
             nameLeft: Math.round(el.querySelector('.pass-name').getBoundingClientRect().left),
             priceRight: Math.round(el.querySelector('.pass-price').getBoundingClientRect().right) };
  });
  const step = document.querySelector('#wstep-3').getBoundingClientRect();
  return { n: cards.length, cols: getComputedStyle(list).gridTemplateColumns, cards, stepH: Math.round(step.height) };
}
"""

PROBE2 = """
() => {
  const n = document.querySelector('#book2Scope');
  const t = document.querySelector('#book2ScopeTitle');
  const d = document.querySelector('#book2ScopeDesc');
  const r = n.getBoundingClientRect();
  return { hidden: n.hidden, title: t.textContent, desc: d.textContent,
           h: Math.round(r.height), w: Math.round(r.width), top: Math.round(r.top),
           active: document.querySelector('.wstep.is-active').id };
}
"""


def main():
    def login(pg, who="customer", wait=2300):
        pg.goto(url_of(ROOT if False else ROOT))
        pg.wait_for_function("window.__ttokttokBooted === true", timeout=25000)
        pg.wait_for_timeout(250)
        pg.eval_on_selector('[data-login="%s"]' % who, "el => el.click()")
        pg.wait_for_timeout(wait)

    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])

        def page_for(w, h, theme="light"):
            ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=1,
                                is_mobile=w < 1000, has_touch=w < 1000, locale="ko-KR")
            ctx.add_init_script("try{localStorage.setItem('ttokttok_theme_v1','%s');"
                                "localStorage.setItem('ttokttok_textsize_v1','md');"
                                "localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}" % theme)
            pg = ctx.new_page()
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            return ctx, pg, errs

        def boot(pg, folder=ROOT):
            pg.goto(url_of(folder))
            pg.wait_for_function("window.__ttokttokBooted === true", timeout=25000)
            pg.wait_for_timeout(250)
            pg.eval_on_selector('[data-login="customer"]', "el => el.click()")
            pg.wait_for_timeout(2300)

        def to_booking(pg):
            pg.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="booking"]', "el => el.click()")
            pg.wait_for_timeout(600)

        def fill_step1(pg, prov="서울", dist="강남구"):
            pg.eval_on_selector('#provinceQuick [data-prov="%s"]' % prov, "el => el.click()")
            pg.wait_for_timeout(200)
            pg.select_option("#bookDistrict", dist)
            pg.fill("#bookAddress", "대치동 123-4, 101동 1203호")
            pg.eval_on_selector('#bookSyms [data-val="뇌졸중·편마비"]', "el => el.click()")

        for folder, tag in [(ROOT, "v78")] + ([(BASE, "before")] if BASE else []):
            for w, h in [(768, 1024), (1280, 900), (390, 844), (320, 568)]:
                ctx, pg, errs = page_for(w, h)
                boot(pg, folder)
                pg.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="booking"]', "el => el.click()")
                pg.wait_for_timeout(600)
                m1 = pg.evaluate(PROBE1)
                print("[%s] %s %dx%d step1 %s" % (tag, "1단계", w, h, m1))
                pg.screenshot(path=os.path.join(OUT, "%s_book1_%d.png" % (tag, w)))
                fill_step1(pg)
                pg.eval_on_selector('[data-next="1"]', "el => el.click()")
                pg.wait_for_timeout(500)
                pg.screenshot(path=os.path.join(OUT, "%s_book2_%d.png" % (tag, w)))
                pg.eval_on_selector("#bookDates .date-chip", "el => el.click()")
                pg.wait_for_timeout(200)
                pg.eval_on_selector("#bookSlots .slot:not([disabled])", "el => el.click()")
                pg.eval_on_selector('[data-next="2"]', "el => el.click()")
                pg.wait_for_timeout(600)
                m3 = pg.evaluate(PROBE3)
                print("[%s] %s %dx%d n=%d cols=%s stepH=%s" % (tag, "3단계", w, h, m3["n"], m3["cols"], m3["stepH"]))
                for c in m3["cards"]:
                    print("      ", c)
                pg.screenshot(path=os.path.join(OUT, "%s_book3_%d.png" % (tag, w)))
                pg.screenshot(path=os.path.join(OUT, "%s_book3_%d_full.png" % (tag, w)), full_page=True)
                if errs:
                    print("   JSERR", errs[:3])
                ctx.close()

        # 2단계 비수도권 안내 (v78만)
        for w, h in [(390, 844), (768, 1024), (1280, 900)]:
            ctx, pg, errs = page_for(w, h)
            boot(pg)
            to_booking(pg)
            fill_step1(pg, "부산", "해운대구")
            pg.eval_on_selector('[data-next="1"]', "el => el.click()")
            pg.wait_for_timeout(600)
            m = pg.evaluate(PROBE2)
            print("[v78] 2단계 부산 %dx%d %s" % (w, h, m))
            pg.screenshot(path=os.path.join(OUT, "v78_book2_busan_%d.png" % w))
            pg.eval_on_selector("#bookDates .date-chip", "el => el.click()")
            pg.wait_for_timeout(200)
            pg.eval_on_selector("#bookSlots .slot:not([disabled])", "el => el.click()")
            pg.eval_on_selector('[data-next="2"]', "el => el.click()")
            pg.wait_for_timeout(400)
            print("   다음으로 넘어감:", pg.evaluate("() => document.querySelector('.wstep.is-active').id"))
            if errs:
                print("   JSERR", errs[:3])
            ctx.close()

        # 수도권이면 상자가 숨는지
        ctx, pg, errs = page_for(390, 844)
        boot(pg)
        to_booking(pg)
        fill_step1(pg, "서울", "강남구")
        pg.eval_on_selector('[data-next="1"]', "el => el.click()")
        pg.wait_for_timeout(500)
        print("[v78] 2단계 서울(수도권) 상자:", pg.evaluate(PROBE2))
        ctx.close()
        b.close()


main()
