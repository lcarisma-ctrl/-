#!/usr/bin/env python3
"""v77 · 4단계 마법사 높이·여백 측정 — 1~4단계를 차례로 열어 높이를 잰다.

실행: python3 tests/_probe_v77_wizard.py [--out=name.json]
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB

from playwright.sync_api import sync_playwright  # noqa: E402

URL = "file://" + os.path.join(ROOT, "index.html") + "?auth=demo&intro=0&skipTutorial=1"
OUT = os.path.join(ROOT, "tests", "_logs", "probe_v77_wizard.json")
TS = "md"
for a in sys.argv[1:]:
    if a.startswith("--out="):
        OUT = os.path.join(ROOT, "tests", "_logs", a.split("=", 1)[1])
    if a.startswith("--textsize="):
        TS = a.split("=", 1)[1]

GEO = r"""
() => {
  const r = (el) => { if (!el) return null; const b = el.getBoundingClientRect();
    return { top: Math.round(b.top + scrollY), left: Math.round(b.left), w: Math.round(b.width), h: Math.round(b.height) }; };
  const q = (s) => document.querySelector(s);
  const step = q('.wstep.is-active');
  return { step: step ? step.id : '', win: innerWidth, vh: innerHeight,
    docH: document.documentElement.scrollHeight,
    head: r(q('#screen-booking .page-head')), stepper: r(q('#bookingStepper')),
    wizard: r(q('#bookingWizard')), stepBox: r(step), title: r(q('.wstep.is-active .wstep-title')),
    sub: r(q('.wstep.is-active .wstep-sub')), nav: r(q('.wstep.is-active .wiz-nav')),
    fields: [...document.querySelectorAll('.wstep.is-active .field')].map((f) => ({ id: f.id, ...r(f) })) };
}
"""


def boot(page):
    page.goto(URL)
    page.wait_for_function("window.__ttokttokBooted === true", timeout=25000)
    page.wait_for_timeout(300)


def main():
    rows = {}
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for w, h in [(320, 568), (390, 844), (768, 1024), (1024, 768), (1280, 900)]:
            ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=1,
                                is_mobile=w < 1000, has_touch=w < 1000, locale="ko-KR")
            ctx.add_init_script("try{localStorage.setItem('ttokttok_theme_v1','light');"
                                "localStorage.setItem('ttokttok_textsize_v1','%s');"
                                "localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}" % TS)
            page = ctx.new_page()
            boot(page)
            page.eval_on_selector('[data-login="customer"]', "el => el.click()")
            page.wait_for_timeout(2000)
            page.eval_on_selector('.tabbtn[data-tab="booking"]', "el => el.click()")
            page.wait_for_timeout(500)
            rows['s1|%d|%s' % (w, TS)] = page.evaluate(GEO)
            page.eval_on_selector('#provinceQuick [data-prov="서울"]', "el => el.click()")
            page.wait_for_timeout(150)
            page.select_option("#bookDistrict", "강남구")
            page.fill("#bookAddress", "대치동 123-4, 101동 1203호")
            page.eval_on_selector('#bookSyms [data-val="뇌졸중·편마비"]', "el => el.click()")
            page.eval_on_selector('[data-next="1"]', "el => el.click()")
            page.wait_for_timeout(500)
            rows['s2|%d|%s' % (w, TS)] = page.evaluate(GEO)
            page.eval_on_selector("#bookDates .date-chip", "el => el.click()")
            page.wait_for_timeout(150)
            page.eval_on_selector("#bookSlots .slot:not([disabled])", "el => el.click()")
            page.eval_on_selector('[data-next="2"]', "el => el.click()")
            page.wait_for_timeout(500)
            rows['s3|%d|%s' % (w, TS)] = page.evaluate(GEO)
            page.eval_on_selector('#passList [data-pass="p8"]', "el => el.click()")
            page.wait_for_timeout(250)
            page.eval_on_selector('[data-next="3"]', "el => el.click()")
            page.wait_for_timeout(600)
            rows['s4|%d|%s' % (w, TS)] = page.evaluate(GEO)
            ctx.close()
        b.close()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=1)
    for k, v in rows.items():
        print(k, "docH", v["docH"], "wizard", (v["wizard"] or {}).get("h"),
              "step", (v["stepBox"] or {}).get("h"), "nav", (v["nav"] or {}).get("top"))
    print("→", OUT)


if __name__ == "__main__":
    main()
