#!/usr/bin/env python3
"""v73 · 보호자 홈 '다음 방문' 카드의 빈 줄(예약번호 행) 실측."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB

from playwright.sync_api import sync_playwright  # noqa: E402

URL = "file://" + os.path.join(ROOT, "index.html") + "?auth=demo&intro=0&skipTutorial=1"

P = r"""
() => {
  const card = document.querySelector('#homeSummaryCard');
  if (!card) return {missing: true};
  const rows = [...card.querySelectorAll('*')].filter(e => {
    const r = e.getBoundingClientRect();
    return r.height >= 8 && r.width > 40;
  }).map(e => ({ tag: e.tagName.toLowerCase(), cls: (e.className || '').toString().slice(0, 34),
                 y: Math.round(e.getBoundingClientRect().top - card.getBoundingClientRect().top),
                 h: Math.round(e.getBoundingClientRect().height),
                 txt: (e.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 30),
                 disp: getComputedStyle(e).display, vis: getComputedStyle(e).visibility,
                 kids: e.children.length }));
  return { cardH: Math.round(card.getBoundingClientRect().height), rows: rows.slice(0, 40) };
}
"""


def main():
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files"])
        for w, h in ((320, 568), (390, 844)):
            ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2, is_mobile=True,
                                has_touch=True, locale="ko-KR")
            ctx.add_init_script("try{localStorage.setItem('ttokttok_theme_v1','light');"
                                "localStorage.setItem('ttokttok_textsize_v1','md');"
                                "localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}")
            page = ctx.new_page()
            page.goto(URL)
            page.wait_for_function("window.__ttokttokBooted === true", timeout=25000)
            page.wait_for_timeout(200)
            page.eval_on_selector('[data-login="customer"]', "el => el.click()")
            page.wait_for_timeout(2000)
            r = page.evaluate(P)
            print(w, "cardH", r["cardH"])
            for row in r["rows"]:
                print("   ", row)
            ctx.close()
        b.close()


main()
