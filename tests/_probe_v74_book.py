#!/usr/bin/env python3
"""v74 · 예약 3단계 4장 목록(화면에 보이는 장수) · 4단계 배치 실측."""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB
from playwright.sync_api import sync_playwright  # noqa: E402

URL = "file://" + os.path.join(ROOT, "index.html") + "?auth=demo&intro=0&skipTutorial=1"

STEP3 = """() => {
  const cards = [...document.querySelectorAll('#passList .pass')];
  const bar = document.querySelector('#bookTotalBar');
  const br = bar && !bar.hidden ? bar.getBoundingClientRect() : null;
  const vh = innerHeight;
  const info = cards.map(c => { const r = c.getBoundingClientRect();
    return {id: c.getAttribute('data-pass'), top: Math.round(r.top), bottom: Math.round(r.bottom), h: Math.round(r.height)}; });
  const limit = br ? br.top : vh;
  const visible = info.filter(c => c.top >= 0 && c.bottom <= limit + 1).length;
  return {cards: info, barTop: br ? Math.round(br.top) : null, vh, visible,
          listH: Math.round((document.querySelector('#passList').getBoundingClientRect()).height),
          wizH: Math.round(document.querySelector('#bookingWizard').getBoundingClientRect().height)};
}"""

STEP4 = """() => {
  const q = s => document.querySelector(s);
  const box = el => { if (!el) return null; const r = el.getBoundingClientRect();
    return {l: Math.round(r.left), t: Math.round(r.top), w: Math.round(r.width), h: Math.round(r.height), b: Math.round(r.bottom)}; };
  const wiz = box(q('#bookingWizard'));
  const sum = box(q('#bookSummary'));
  const con = box(q('#bookConsentCard'));
  const form = box(q('#wstep-4 .form'));
  const pay = box(q('#payBtn'));
  const tot = box(q('#wstep-4 .total'));
  const act = [...document.querySelectorAll('.wstep')].filter(e => e.classList.contains('is-active')).map(e => e.id);
  return {act, wiz, sum, con, form, pay, tot, vh: innerHeight, docH: document.documentElement.scrollHeight,
          scrollH: document.scrollingElement.scrollHeight};
}"""

def main():
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
        combos = [(320,568,"md"),(320,568,"xl"),(390,844,"md"),(390,844,"xl"),(768,1024,"md"),(1024,900,"md"),(1280,900,"md"),(1280,900,"xl")]
        for w,h,ts in combos:
            ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=1,
                                is_mobile=w < 1000, has_touch=w < 1000, locale="ko-KR")
            ctx.add_init_script("try{localStorage.setItem('ttokttok_theme_v1','light');"
                                "localStorage.setItem('ttokttok_textsize_v1','%s');"
                                "localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}" % ts)
            page = ctx.new_page()
            page.goto(URL)
            page.wait_for_function("window.__ttokttokBooted === true", timeout=25000)
            page.wait_for_timeout(150)
            page.eval_on_selector('[data-login="customer"]', "el => el.click()")
            page.wait_for_timeout(600)
            page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="booking"]', "el => el.click()")
            page.wait_for_timeout(500)
            # step1 → fill minimal
            page.select_option("#bookProvince", "서울")
            page.wait_for_timeout(150)
            page.select_option("#bookDistrict", "강남구")
            page.fill("#bookAddress", "대치동 123-4, 101동 1203호")
            page.eval_on_selector('#bookSyms [data-val="뇌졸중·편마비"]', "el => el.click()")
            page.eval_on_selector('[data-next="1"]', "el => el.click()")
            page.wait_for_timeout(400)
            page.eval_on_selector("#bookDates .date-chip", "el => el.click()")
            page.evaluate("() => { const b = [...document.querySelectorAll('#bookSlots .slot')].find(x => !x.disabled); if (b) b.click(); }")
            page.eval_on_selector('[data-next="2"]', "el => el.click()")
            page.wait_for_timeout(450)
            page.eval_on_selector('#passList [data-pass="p8"]', "el => el.click()")
            page.wait_for_timeout(350)
            page.evaluate("document.querySelector('#passList').scrollIntoView({block:'start'})")
            page.wait_for_timeout(450)
            print("STEP3", w, ts, page.evaluate(STEP3), flush=True)
            page.eval_on_selector('[data-next="3"]', "el => el.click()")
            page.wait_for_timeout(600)
            page.evaluate("document.querySelector('#wstep-4 .wstep-title').scrollIntoView({block:'start'})")
            page.wait_for_timeout(250)
            print("STEP4", w, ts, page.evaluate(STEP4), flush=True)
            if "--shot" in sys.argv:
                os.makedirs(os.path.join(ROOT, "preview", "v74_probe"), exist_ok=True)
                page.screenshot(path=os.path.join(ROOT, "preview", "v74_probe", "book4_%d_%s.png" % (w, ts)), full_page=False)
            ctx.close()
        b.close()

main()
