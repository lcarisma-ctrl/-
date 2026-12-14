#!/usr/bin/env python3
"""v111 · 라이브 상품 페이지(취소·환불) 넓은 화면 계측 + 캡처."""
import os, sys, json
LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB + (":" + os.environ["LD_LIBRARY_PATH"] if os.environ.get("LD_LIBRARY_PATH") else "")
from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else "https://lcarisma-ctrl.github.io/-/?v=110&auth=demo&intro=0&skipTutorial=1"
OUT = sys.argv[2] if len(sys.argv) > 2 else "/workspace/work/ttokttok-v80/preview/v111_live"
os.makedirs(OUT, exist_ok=True)


def main():
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox", "--font-render-hinting=none"])
        for w, h in [(390, 844), (1024, 768), (1280, 900), (1440, 900)]:
            ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=1, locale="ko-KR")
            pg = ctx.new_page()
            pg.goto(BASE)
            pg.wait_for_function("window.__ttokttokBooted === true", timeout=25000)
            pg.wait_for_timeout(600)
            # 둘러보기(비회원)
            try:
                pg.evaluate("""() => {
                    const btn = [...document.querySelectorAll('button,a')].find(e => /둘러보기/.test(e.innerText) && e.getClientRects().length);
                    if (btn) btn.click();
                }""")
            except Exception:
                pass
            pg.wait_for_timeout(900)
            # 상품 페이지로
            pg.evaluate("""() => {
                const b = document.querySelector('[data-go="product"]') || [...document.querySelectorAll('button,a')].find(e => /상품 안내|가격 보기|10회권 구매|상품/.test(e.textContent));
                if (b) b.click();
            }""")
            pg.wait_for_timeout(700)
            pg.evaluate("() => { document.querySelectorAll('#screen-product details.p101-acc').forEach(d => d.open = true); }")
            pg.wait_for_timeout(300)
            info = pg.evaluate("""() => {
                const scr = document.querySelector('#screen-product');
                if (!scr) return {noScreen: true, active: document.querySelector('.screen.is-active') && document.querySelector('.screen.is-active').id};
                const rows = [...scr.querySelectorAll('.p101-acc .p94-r')].map((row) => {
                    const sp = row.querySelector('span'), bb = row.querySelector('b');
                    const rb = row.getBoundingClientRect(), bbr = bb.getBoundingClientRect();
                    const par = row.closest('.p101-acc').getBoundingClientRect();
                    return {k: sp.innerText.trim(), v: bb.innerText.trim(),
                            rowL: Math.round(rb.left), rowR: Math.round(rb.right),
                            bR: Math.round(bbr.right), cardR: Math.round(par.right),
                            clip: Math.round(bbr.right - (par.right - 2)), padRight: Math.round(par.right - rb.right)};
                });
                const cards = [...scr.querySelectorAll('.p101-acc')].map((d) => { const r = d.getBoundingClientRect(); return {w: Math.round(r.width), l: Math.round(r.left), r: Math.round(r.right)}; });
                return {w: innerWidth, screen: scr.getBoundingClientRect().width, cards, rows,
                        over: document.documentElement.scrollWidth - document.documentElement.clientWidth};
            }""")
            print('===', w, h, json.dumps(info, ensure_ascii=False)[:2200])
            pg.screenshot(path=os.path.join(OUT, "prod-%dx%d.png" % (w, h)))
            # 접힌 상태 캡처
            pg.evaluate("() => { document.querySelectorAll('#screen-product details.p101-acc').forEach(d => { if (d.querySelector('summary').innerText.includes('환불')) d.open = false; }); }")
            pg.wait_for_timeout(200)
            el = pg.query_selector('#screen-product')
            if el:
                try:
                    el.screenshot(path=os.path.join(OUT, "prod-folded-%dx%d.png" % (w, h)))
                except Exception as e:
                    print('shot fail', e)
            ctx.close()
        b.close()


main()
