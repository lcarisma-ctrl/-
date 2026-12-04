#!/usr/bin/env python3
"""v71 · 글자 마감 감사 — 잘림·넘침·외톨이 줄바꿈을 숫자로 찾는다.

모바일 320·390, 데스크톱 1280 × 라이트/다크로 주요 화면을 열어
  A) nowrap 인데 상자보다 넓은 글자(잘리거나 겹침)
  B) 글자 범위(range)가 자기 상자(content box)를 넘는 곳(겹침)
  C) 두 줄 이상인데 마지막 줄이 1~2글자만 남은 곳(외톨이 줄)
을 모아 JSON 으로 남긴다.

실행: python3 tests/_text_audit_v71.py [--vp=320,390,1280]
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
VPS = [(320, 568), (390, 844), (1280, 900)]
for a in sys.argv[1:]:
    if a.startswith("--vp="):
        VPS = [(int(x), {"320": 568, "390": 844, "1280": 900}[x]) for x in a.split("=", 1)[1].split(",")]

SCAN = r"""
() => {
  const out = [];
  const de = document.documentElement;
  const vis = (el) => { const cs = getComputedStyle(el); return cs.display !== 'none' && cs.visibility !== 'hidden' && el.getBoundingClientRect().width > 0; };
  const skipTag = {SCRIPT:1,STYLE:1,SVG:1,PATH:1,USE:1,BR:1,IMG:1};
  for (const el of document.querySelectorAll('body *')) {
    if (skipTag[el.tagName]) continue;
    if (el.closest('.sr-only') || el.classList.contains('sr-only')) continue;
    if (!vis(el)) continue;
    const cs = getComputedStyle(el);
    const own = [...el.childNodes].filter(n => n.nodeType === 3 && n.textContent.trim()).map(n => n.textContent.trim()).join(' ');
    if (!own) continue;
    const r = el.getBoundingClientRect();
    if (r.width < 2 || r.height < 2) continue;
    const cw = el.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight);
    const label = (el.className || '').toString().split(' ')[0] + '|' + own.slice(0, 40);
    if (cs.whiteSpace === 'nowrap' && el.scrollWidth > el.clientWidth + 2) out.push({k:'nowrap', el:label, sw:el.scrollWidth, cw:el.clientWidth});
    // 글자 범위가 상자를 넘는가
    try {
      const rg = document.createRange(); rg.selectNodeContents(el);
      const rects = [...rg.getClientRects()].filter(x => x.width > 1);
      if (rects.length) {
        const maxR = Math.max(...rects.map(x => x.right));
        const minL = Math.min(...rects.map(x => x.left));
        const padR = r.right - parseFloat(cs.paddingRight), padL = r.left + parseFloat(cs.paddingLeft);
        if (maxR > padR + 1.5 && cs.overflowX === 'visible' && cs.position !== 'fixed') out.push({k:'bleed', el:label, over:Math.round(maxR - padR), lines:rects.length});
        if (rects.length >= 2) {
          const tops = [...new Set(rects.map(x => Math.round(x.top)))].sort((a,b)=>a-b);
          if (tops.length >= 2) {
            const lastTop = tops[tops.length-1];
            const lastW = Math.max(...rects.filter(x => Math.round(x.top) === lastTop).map(x => x.width));
            const firstW = Math.max(...rects.filter(x => Math.round(x.top) === tops[0]).map(x => x.width));
            if (lastW <= 22 && firstW > 90) out.push({k:'orphan', el:label, lastW:Math.round(lastW), firstW:Math.round(firstW), lines:tops.length});
          }
        }
      }
    } catch (e) {}
  }
  return {out: out, ofx: de.scrollWidth - innerWidth};
}
"""


def boot(page):
    page.goto(URL)
    page.wait_for_function("window.__ttokttokBooted === true", timeout=25000)
    page.wait_for_timeout(250)


def login(page, who="customer", wait=2200):
    boot(page)
    page.eval_on_selector('[data-login="%s"]' % who, "el => el.click()")
    page.wait_for_timeout(wait)


def tab(page, mode, t, wait=650):
    page.eval_on_selector('.tabbar[data-mode="%s"] .tabbtn[data-tab="%s"]' % (mode, t), "el => el.click()")
    page.wait_for_timeout(wait)


def main():
    rows = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
        for (w, h) in VPS:
            for theme in ("light", "dark"):
                pre = "%d_%s" % (w, theme)
                ctx = b.new_context(viewport={"width": w, "height": h}, is_mobile=w < 1000, has_touch=w < 1000, locale="ko-KR")
                ctx.add_init_script("try{localStorage.setItem('ttokttok_theme_v1','%s');localStorage.setItem('ttokttok_textsize_v1','md');localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}" % theme)
                page = ctx.new_page()

                def scan(tag):
                    r = page.evaluate(SCAN)
                    rows.append(dict(view=tag + "|" + pre, ofx=r["ofx"], hits=r["out"][:12], n=len(r["out"])))

                login(page, "customer")
                scan("home")
                tab(page, "customer", "teachers", 800); scan("teachers")
                tab(page, "customer", "booking", 500); scan("book1")
                page.eval_on_selector('#provinceQuick [data-prov="서울"]', "el => el.click()")
                page.select_option("#bookDistrict", "강남구")
                page.fill("#bookAddress", "대치동 123-4, 101동 1203호")
                page.eval_on_selector('#bookSyms [data-val="뇌졸중·편마비"]', "el => el.click()")
                page.eval_on_selector('[data-next="1"]', "el => el.click()"); page.wait_for_timeout(400)
                scan("book2")
                page.eval_on_selector("#bookDates .date-chip", "el => el.click()")
                page.eval_on_selector("#bookSlots .slot:not([disabled])", "el => el.click()")
                page.eval_on_selector('[data-next="2"]', "el => el.click()"); page.wait_for_timeout(400)
                scan("book3")
                page.eval_on_selector('#passList [data-pass="p8"]', "el => el.click()"); page.wait_for_timeout(250)
                page.eval_on_selector('[data-next="3"]', "el => el.click()"); page.wait_for_timeout(500)
                scan("book4")
                tab(page, "customer", "journal", 700); scan("journal")
                tab(page, "customer", "mypage", 600); scan("mypage")
                tab(page, "customer", "home", 400)
                page.eval_on_selector("#homeTicketBtn", "el => el.click()"); page.wait_for_timeout(600); scan("account_sheet")
                page.keyboard.press("Escape"); page.wait_for_timeout(250)
                login(page, "therapist")
                scan("tp_home")
                for t in ("tp-schedule", "tp-journal", "tp-settle", "tp-mypage"):
                    tab(page, "therapist", t, 650); scan("tp_" + t)
                login(page, "admin"); page.wait_for_timeout(500); scan("admin")
                ctx.close()
        b.close()
    out = os.path.join(ROOT, "tests", "_logs", "text_audit_v71.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=1)
    for r in rows:
        print("%-28s ofx=%d hits=%d" % (r["view"], r["ofx"], r["n"]))
        for h in r["hits"]:
            print("     %-7s %s %s" % (h["k"], h["el"], {k: v for k, v in h.items() if k not in ("k", "el")}))
    print("saved", out)


main()
