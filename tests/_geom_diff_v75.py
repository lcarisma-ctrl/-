#!/usr/bin/env python3
"""두 빌드의 같은 화면 요소 좌표를 비교한다(픽셀 비교가 흔들릴 때 원인 판별용).

사용: python3 tests/_geom_diff_v75.py /workspace/work/ttokttok-v74
"""
import json
import os
import sys

LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB
from playwright.sync_api import sync_playwright  # noqa: E402

JS = r"""() => {
 const out={};
 const add=(k,el)=>{ if(!el) {out[k]=null; return;} const r=el.getBoundingClientRect(); out[k]=[Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)]; };
 add('passList',document.querySelector('#passList'));
 add('note',document.querySelector('.pass-note'));
 document.querySelectorAll('#passList .pass').forEach((e,i)=>add('pass'+i,e));
 add('bar',document.querySelector('#passTotal')||document.querySelector('.book-total'));
 add('screen',document.querySelector('.screen.is-active'));
 const root=document.querySelector('#appRoot');
 out.scroll=[Math.round((root||document).scrollTop||0), Math.round(window.scrollY)];
 out.docH=Math.round(document.documentElement.scrollHeight);
 return out;
}"""


def grab(root):
    url = "file://" + os.path.abspath(os.path.join(root, "index.html")) + "?auth=demo&intro=0&skipTutorial=1"
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files"])
        ctx = b.new_context(viewport={"width": 320, "height": 568}, device_scale_factor=2,
                            is_mobile=True, has_touch=True, locale="ko-KR")
        ctx.add_init_script("try{localStorage.setItem('ttoktok_theme_v1','light');localStorage.setItem('ttokttok_textsize_v1','md');localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}")
        pg = ctx.new_page()
        pg.goto(url)
        pg.wait_for_function("window.__ttokttokBooted === true", timeout=25000)
        pg.eval_on_selector('[data-login="customer"]', "e=>e.click()")
        pg.wait_for_timeout(2300)
        pg.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="booking"]', "e=>e.click()")
        pg.wait_for_timeout(700)
        pg.eval_on_selector('#provinceQuick [data-prov="서울"]', "e=>e.click()")
        pg.wait_for_timeout(200)
        pg.select_option("#bookDistrict", "강남구")
        pg.fill("#bookAddress", "대치동 123-4, 101동 1203호")
        pg.eval_on_selector('#bookSyms [data-val="뇌졸중·편마비"]', "e=>e.click()")
        pg.eval_on_selector('[data-next="1"]', "e=>e.click()")
        pg.wait_for_timeout(500)
        pg.eval_on_selector("#bookDates .date-chip", "e=>e.click()")
        pg.wait_for_timeout(200)
        pg.eval_on_selector("#bookSlots .slot:not([disabled])", "e=>e.click()")
        pg.eval_on_selector('[data-next="2"]', "e=>e.click()")
        pg.wait_for_timeout(500)
        pg.eval_on_selector('#passList [data-pass="p8"]', "e=>e.click()")
        pg.wait_for_timeout(300)
        r = pg.evaluate(JS)
        b.close()
        return r


if __name__ == "__main__":
    a = grab(sys.argv[1])
    b = grab(sys.argv[2])
    print(json.dumps(a, ensure_ascii=False))
    print(json.dumps(b, ensure_ascii=False))
    for k in a:
        if a[k] != b[k]:
            print("DIFF", k, a[k], b[k])
