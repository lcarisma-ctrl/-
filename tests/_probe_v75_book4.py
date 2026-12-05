#!/usr/bin/env python3
"""v75 · 예약 4단계 오른쪽 열 높이 계측 — 1280/1024/390 × 보통/아주 크게.

요약(.wiz4-cols 왼쪽) / 예약자 정보·결제(오른쪽) / 동의서 / 마법사 전체의 높이와,
오른쪽 열 안 카드별 높이를 잰다. 목표: 1280·아주 크게에서 오른쪽 열 ≤ 900px(뷰포트).
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB

from playwright.sync_api import sync_playwright  # noqa: E402

URL = "file://" + os.path.join(ROOT, "index.html") + "?auth=demo&intro=0&skipTutorial=1"

PROBE = r"""
() => {
  const q = (s) => document.querySelector(s);
  const box = (el) => { if (!el) return null; const r = el.getBoundingClientRect(); return {x:Math.round(r.x), y:Math.round(r.y), w:Math.round(r.width), h:Math.round(r.height)}; };
  const wiz = q('#bookWizard') || q('.wiz4-cols') || q('.wizard');
  const cols = q('.wiz4-cols');
  const kids = cols ? [...cols.children].map(c => ({ cls: c.className, ...box(c) })) : [];
  const right = cols ? cols.children[1] : null;
  const inner = right ? [...right.children].map(c => ({ cls: (c.className||'').toString().slice(0,40), ...box(c) })) : [];
  const scroller = (() => { let e = cols; while (e && e !== document.body) { const cs = getComputedStyle(e); if (['auto','scroll'].includes(cs.overflowY)) return e; e = e.parentElement; } return null; })();
  return {
    vp: {w: innerWidth, h: innerHeight},
    root: box(document.querySelector('#appRoot') || document.body),
    wizard: box(wiz),
    cols: box(cols),
    colKids: kids,
    right: box(right),
    rightKids: inner,
    screen: box(document.querySelector('.screen.is-active')),
    scrollY: Math.round((document.querySelector('#appRoot')||window).scrollTop || 0),
    bodyScroll: Math.round(document.documentElement.scrollTop||0),
  };
}
"""


def main():
    vps = [(1280, 900, "md"), (1280, 900, "xl"), (1024, 800, "md"), (1024, 800, "xl"), (390, 844, "xl")]
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files"])
        for (w, h, ts) in vps:
            ctx = b.new_context(viewport={"width": w, "height": h}, locale="ko-KR")
            ctx.add_init_script("try{localStorage.setItem('ttokttok_textsize_v1','%s');localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}" % ts)
            page = ctx.new_page()
            page.goto(URL)
            page.wait_for_function("window.__ttokttokBooted === true", timeout=25000)
            page.eval_on_selector('[data-login="customer"]', "el => el.click()")
            page.wait_for_timeout(1800)
            page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="booking"]', "el => el.click()")
            page.wait_for_timeout(700)
            page.eval_on_selector('#provinceQuick [data-prov="서울"]', "el => el.click()")
            page.wait_for_timeout(150)
            page.select_option("#bookDistrict", "강남구")
            page.fill("#bookAddress", "대치동 123-4, 101동 1203호")
            page.eval_on_selector('#bookSyms [data-val="뇌졸중·편마비"]', "el => el.click()")
            page.eval_on_selector('[data-next="1"]', "el => el.click()")
            page.wait_for_timeout(500)
            page.eval_on_selector("#bookDates .date-chip", "el => el.click()")
            page.wait_for_timeout(200)
            page.eval_on_selector("#bookSlots .slot:not([disabled])", "el => el.click()")
            page.eval_on_selector('[data-next="2"]', "el => el.click()")
            page.wait_for_timeout(500)
            page.eval_on_selector('#passList [data-pass="p8"]', "el => el.click()")
            page.wait_for_timeout(300)
            page.eval_on_selector('[data-next="3"]', "el => el.click()")
            page.wait_for_timeout(700)
            r = page.evaluate(PROBE)
            print("\n===== %d×%d · %s =====" % (w, h, ts))
            print(" viewport", r["vp"], "wizard", r["wizard"], "cols", r["cols"])
            print(" 왼쪽/오른쪽:", r["colKids"])
            print(" 오른쪽 안:", r["rightKids"])
            page.screenshot(path=os.path.join(ROOT, "preview", "v75_book4_%d_%s.png" % (w, ts)), full_page=True)
            ctx.close()
        b.close()


if __name__ == "__main__":
    main()
