#!/usr/bin/env python3
"""v111 · 상품 페이지 취소·환불 접힘/펼침 캡처(요소 단위)."""
import os, sys, json
LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB + (":" + os.environ["LD_LIBRARY_PATH"] if os.environ.get("LD_LIBRARY_PATH") else "")
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = "file://" + os.path.join(ROOT, "index.html") + "?auth=demo&intro=0&skipTutorial=1"
OUT = "/workspace/work/ttokttok-v80/preview/v111_probe"
os.makedirs(OUT, exist_ok=True)


def main():
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox", "--font-render-hinting=none"])
        for w, h in [(390, 844), (1024, 768), (1280, 900)]:
            ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2, locale="ko-KR")
            pg = ctx.new_page()
            pg.goto(BASE)
            pg.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
            pg.wait_for_timeout(500)
            try:
                pg.eval_on_selector('[data-login="customer"]', "el => el.click()")
                pg.wait_for_timeout(800)
            except Exception:
                pass
            pg.evaluate("""() => {
                const b = document.querySelector('[data-go="product"]');
                if (b) b.click();
            }""")
            pg.wait_for_timeout(700)
            # 접힌 상태
            pg.evaluate("() => { const d=[...document.querySelectorAll('#screen-product details.p101-acc')].find(x=>/환불/.test(x.innerText)); if(d){d.open=false; d.scrollIntoView({block:'center'});} }")
            pg.wait_for_timeout(400)
            el = pg.query_selector('#screen-product details.p101-acc:nth-of-type(2)')
            if el:
                el.screenshot(path=os.path.join(OUT, "refund-folded-%dx%d.png" % (w, h)))
            # 펼친 상태
            pg.evaluate("() => { const d=[...document.querySelectorAll('#screen-product details.p101-acc')].find(x=>/환불/.test(x.innerText)); if(d) d.open=true; }")
            pg.wait_for_timeout(400)
            if el:
                el.screenshot(path=os.path.join(OUT, "refund-open-%dx%d.png" % (w, h)))
            ctx.close()
        b.close()


main()
