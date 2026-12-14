#!/usr/bin/env python3
"""v111 · 상품 페이지 취소·환불 정책 — 넓은 화면 우측 잘림 계측."""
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
            ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=1, locale="ko-KR")
            pg = ctx.new_page()
            pg.goto(BASE)
            pg.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
            pg.wait_for_timeout(400)
            try:
                pg.eval_on_selector('[data-login="customer"]', "el => el.click()")
                pg.wait_for_timeout(800)
            except Exception:
                pass
            # 상품 페이지 열기
            pg.evaluate("""() => {
                const cands = [...document.querySelectorAll('button,a')].filter(e => /상품|가격|10회권|구매/.test(e.textContent));
                const b = document.querySelector('[data-go="product"]') || document.querySelector('#productOpen') || cands[0];
                if (b) b.click();
            }""")
            pg.wait_for_timeout(600)
            pg.evaluate("() => { document.querySelectorAll('#screen-product details.p101-acc').forEach(d => d.open = true); }")
            pg.wait_for_timeout(400)
            info = pg.evaluate("""() => {
                const r = (e) => { if (!e) return null; const b = e.getBoundingClientRect();
                    return {x: Math.round(b.x), y: Math.round(b.y), w: Math.round(b.width), h: Math.round(b.height), r: Math.round(b.right), b: Math.round(b.bottom)}; };
                const scr = document.querySelector('#screen-product');
                const out = {active: scr ? scr.className : '', over: document.documentElement.scrollWidth - document.documentElement.clientWidth, screen: r(scr)};
                if (!scr) return out;
                // 넘치는 요소 찾기
                const bad = [];
                scr.querySelectorAll('*').forEach((e) => {
                    if (e.scrollWidth > e.clientWidth + 1 && e.clientWidth > 0) {
                        bad.push({cls: e.className && e.className.toString ? e.className.toString().slice(0,60) : e.tagName,
                                  w: e.clientWidth, sw: e.scrollWidth, text: (e.innerText||'').replace(/\\s+/g,' ').slice(0,60)});
                    }
                });
                out.overflowEls = bad.slice(0, 20);
                // 오른쪽으로 화면 밖/카드 밖으로 나간 요소
                const screenRight = scr.getBoundingClientRect().right;
                const outside = [];
                scr.querySelectorAll('*').forEach((e) => {
                    const b = e.getBoundingClientRect();
                    if (b.width > 1 && b.right > screenRight + 1 && getComputedStyle(e).visibility !== 'hidden') {
                        outside.push({tag: e.tagName, cls: (e.className||'').toString().slice(0,50), right: Math.round(b.right), text: (e.innerText||'').replace(/\\s+/g,' ').slice(0,40)});
                    }
                });
                out.outside = outside.slice(0, 20);
                const rows = [...scr.querySelectorAll('.p101-acc .p94-r')].map((row) => {
                    const sp = row.querySelector('span'), bb = row.querySelector('b');
                    const rb = row.getBoundingClientRect(), sb = sp.getBoundingClientRect(), bbr = bb.getBoundingClientRect();
                    return {k: sp.innerText.trim(), v: bb.innerText.trim(),
                            row: [Math.round(rb.left), Math.round(rb.right), Math.round(rb.width)],
                            spanRight: Math.round(sb.right), bLeft: Math.round(bbr.left), bRight: Math.round(bbr.right),
                            bW: Math.round(bbr.width), bScroll: bb.scrollWidth, bClient: bb.clientWidth,
                            clip: Math.round(bbr.right - rb.right)};
                });
                out.rows = rows;
                const acc = [...scr.querySelectorAll('.p101-acc')].map((d) => {
                    const r = d.getBoundingClientRect();
                    return {sum: d.querySelector('summary').innerText.trim(), rect: [Math.round(r.left), Math.round(r.right), Math.round(r.width)], open: d.open,
                            clipRight: Math.round(r.right)};
                });
                out.accs = acc;
                const rf = document.querySelector('#productRefund') || document.querySelector('[data-product-refund]') || document.querySelector('.prod-refund');
                out.refund = r(rf);
                out.refundHTML = rf ? rf.innerText.replace(/\\s+/g,' ').slice(0, 300) : null;
                return out;
            }""")
            print('===', w, h, json.dumps(info, ensure_ascii=False, indent=1)[:3500])
            pg.screenshot(path=os.path.join(OUT, "product-%dx%d.png" % (w, h)), full_page=False)
            ctx.close()
        b.close()


main()
