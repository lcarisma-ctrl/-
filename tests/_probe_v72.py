#!/usr/bin/env python3
"""v72 · 세 결함 실측 — ① 선생님 시트 머리 줄 수 ② 예약 3단계 합계 바 겹침 ③ 1280 왼쪽 레일 묶음 머리글.

실행: python3 tests/_probe_v72.py [--shot]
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
SHOT = os.path.join(ROOT, "preview", "v72_probe")
DO_SHOT = "--shot" in sys.argv
if DO_SHOT:
    os.makedirs(SHOT, exist_ok=True)

RATING = r"""
() => {
  const box = document.querySelector('#teacherSheetBody .sheet-rating, #teacherPane .sheet-rating');
  if (!box) return null;
  const r = box.getBoundingClientRect();
  const cs = getComputedStyle(box);
  const spans = [...box.children].map(el => {
    const b = el.getBoundingClientRect();
    return { t: (el.textContent||'').trim(), x: Math.round(b.left), y: Math.round(b.top), w: Math.round(b.width), h: Math.round(b.height) };
  });
  const lines = new Set(spans.map(s => s.y)).size;
  const head = box.closest('.sheet-head');
  const hr = head ? head.getBoundingClientRect() : null;
  return { w: Math.round(r.width), h: Math.round(r.height), fs: cs.fontSize, lines,
           top: Math.round(r.top), headH: hr ? Math.round(hr.height) : null, spans };
}
"""

BOOK3 = r"""
() => {
  const out = {};
  const active = document.querySelector('.screen.is-active');
  out.screen = active ? active.id : null;
  const tb = document.getElementById('bookTotalBar');
  out.barHidden = tb ? tb.hidden : null;
  if (tb && !tb.hidden) {
    const br = tb.getBoundingClientRect();
    out.bar = { top: Math.round(br.top), bottom: Math.round(br.bottom), h: Math.round(br.height), bottomCss: getComputedStyle(tb).bottom };
  }
  const cands = [];
  out.bars = cands;
  const passes = [...document.querySelectorAll('#passList .pass, #passList [data-pass]')].map(el => {
    const r = el.getBoundingClientRect();
    return { id: el.getAttribute('data-pass'), top: Math.round(r.top), bottom: Math.round(r.bottom), h: Math.round(r.height) };
  });
  out.passes = passes;
  const last = passes[passes.length - 1];
  out.overlap = (last && out.bar) ? Math.round(last.bottom - out.bar.top) : null;
  out.lastVisible = last ? (last.bottom <= innerHeight && last.top >= 0) : null;
  const sc = document.querySelector('#screen-booking .book-scroll, #screen-booking');
  out.scroll = sc ? { pb: getComputedStyle(sc).paddingBottom, sh: sc.scrollHeight, ch: sc.clientHeight, top: Math.round(sc.getBoundingClientRect().top), bottom: Math.round(sc.getBoundingClientRect().bottom) } : null;
  return out;
}
"""

RAIL = r"""
() => {
  const col = document.querySelector('#teacherSideCol');
  if (!col) return null;
  const r = col.getBoundingClientRect();
  const labels = [...col.querySelectorAll('.sheet-label, .rail-label, .filter-label, h2, h3')].map(e => (e.textContent||'').trim());
  const filters = document.querySelector('#teacherFilters');
  const regions = document.querySelector('#regionFilters');
  const fr = filters ? filters.getBoundingClientRect() : null;
  const rr = regions ? regions.getBoundingClientRect() : null;
  return { w: Math.round(r.width), railText: (col.textContent||'').replace(/\s+/g,' ').trim().slice(0,220),
           labels, fTop: fr?Math.round(fr.top):null, fH: fr?Math.round(fr.height):null,
           rTop: rr?Math.round(rr.top):null, rH: rr?Math.round(rr.height):null,
           gap: (fr && rr) ? Math.round(rr.top - fr.bottom) : null };
}
"""


def boot(page):
    page.goto(URL)
    page.wait_for_function("window.__ttokttokBooted === true", timeout=25000)
    page.wait_for_timeout(250)


def login(page, who="customer", wait=2300):
    boot(page)
    page.eval_on_selector('[data-login="%s"]' % who, "el => el.click()")
    page.wait_for_timeout(wait)


def tab(page, mode, t, wait=700):
    page.eval_on_selector('.tabbar[data-mode="%s"] .tabbtn[data-tab="%s"]' % (mode, t), "el => el.click()")
    page.wait_for_timeout(wait)


def main():
    res = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
        for w, h in ((320, 568), (390, 844), (1280, 900)):
            for ts in ("md", "xl"):
                ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2 if w < 1000 else 1,
                                    is_mobile=w < 1000, has_touch=w < 1000, locale="ko-KR")
                ctx.add_init_script("try{localStorage.setItem('ttokttok_theme_v1','light');"
                                    "localStorage.setItem('ttokttok_textsize_v1','%s');"
                                    "localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}" % ts)
                page = ctx.new_page()
                tag = "%d_%s" % (w, ts)
                login(page)
                tab(page, "customer", "teachers", 900)
                if w >= 1280:
                    res.append({"k": "rail|" + tag, "v": page.evaluate(RAIL)})
                    if DO_SHOT:
                        page.screenshot(path=os.path.join(SHOT, tag + "_rail.png"))
                    page.eval_on_selector("#teacherList .teacher [data-teacher-open]", "el => el.click()")
                    page.wait_for_timeout(800)
                    res.append({"k": "rating_pane|" + tag, "v": page.evaluate(RATING)})
                    if DO_SHOT:
                        page.screenshot(path=os.path.join(SHOT, tag + "_pane.png"))
                else:
                    page.eval_on_selector("#teacherList .teacher [data-teacher-open]", "el => el.click()")
                    page.wait_for_timeout(800)
                    res.append({"k": "rating_sheet|" + tag, "v": page.evaluate(RATING)})
                    if DO_SHOT:
                        page.screenshot(path=os.path.join(SHOT, tag + "_sheet.png"))
                    page.keyboard.press("Escape")
                    page.wait_for_timeout(300)

                tab(page, "customer", "booking", 700)
                page.eval_on_selector('#provinceQuick [data-prov="서울"]', "el => el.click()")
                page.wait_for_timeout(200)
                page.select_option("#bookDistrict", "강남구")
                page.fill("#bookAddress", "대치동 123-4, 101동 1203호")
                page.eval_on_selector('#bookSyms [data-val="뇌졸중·편마비"]', "el => el.click()")
                page.eval_on_selector('[data-next="1"]', "el => el.click()")
                page.wait_for_timeout(500)
                page.eval_on_selector("#bookDates .date-chip", "el => el.click()")
                page.wait_for_timeout(200)
                page.eval_on_selector("#bookSlots .slot:not([disabled])", "el => el.click()")
                page.eval_on_selector('[data-next="2"]', "el => el.click()")
                page.wait_for_timeout(600)
                res.append({"k": "book3_top|" + tag, "v": page.evaluate(BOOK3)})
                if DO_SHOT:
                    page.screenshot(path=os.path.join(SHOT, tag + "_book3.png"))
                page.eval_on_selector('#passList [data-pass="p8"]', "el => el.click()")
                page.wait_for_timeout(700)
                res.append({"k": "book3_pick8|" + tag, "v": page.evaluate(BOOK3)})
                if DO_SHOT:
                    page.screenshot(path=os.path.join(SHOT, tag + "_book3_pick8.png"))
                page.eval_on_selector('#passList [data-pass="p12"]', "el => el.click()")
                page.wait_for_timeout(700)
                res.append({"k": "book3_pick12|" + tag, "v": page.evaluate(BOOK3)})
                if DO_SHOT:
                    page.screenshot(path=os.path.join(SHOT, tag + "_book3_pick12.png"))
                # 아래로 끝까지 스크롤한 상태도
                page.evaluate("() => { const sc = document.querySelector('#screen-booking .book-scroll') || document.querySelector('#screen-booking'); if (sc) sc.scrollTop = sc.scrollHeight; window.scrollTo(0, document.body.scrollHeight); }")
                page.wait_for_timeout(400)
                res.append({"k": "book3_end|" + tag, "v": page.evaluate(BOOK3)})
                if DO_SHOT:
                    page.screenshot(path=os.path.join(SHOT, tag + "_book3_end.png"))
                ctx.close()
        b.close()
    for r in res:
        print(r["k"], json.dumps(r["v"], ensure_ascii=False))


if __name__ == "__main__":
    main()
