#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v251 홈 상단바·타이틀 대비 실측 — 텍스트 숨긴 배경 픽셀 vs 흰 텍스트."""
import asyncio, json, os, sys, functools, threading, http.server
from PIL import Image
_sl = '/workspace/work/ttokttok-next/qa/syslibs/usr/lib/x86_64-linux-gnu'
if os.path.isdir(_sl): os.environ['LD_LIBRARY_PATH'] = _sl + ':' + os.environ.get('LD_LIBRARY_PATH', '')
from playwright.async_api import async_playwright

WD_FALSE = "Object.defineProperty(Navigator.prototype, 'webdriver', { get: () => false, configurable: true });"
MOCK_BODY = json.dumps({'ok': True, 'items': [], 'messages': [], 'records': [], 'summary': {'count': 0, 'avgStars': 0}, 'id': 'v251-test'})
TMP = '/workspace/scratch/v251/'

def lin(v):
    v = v/255.0
    return v/12.92 if v <= 0.03928 else ((v+0.055)/1.055)**2.4
def lum(rgb):
    r,g,b = rgb[:3]
    return 0.2126*lin(r)+0.7152*lin(g)+0.0722*lin(b)
def ratio(l1,l2):
    return round((max(l1,l2)+0.05)/(min(l1,l2)+0.05),2)

def serve(root, port):
    h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=root)
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', port), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv

async def run(root, port, h, tag):
    srv = serve(root, port)
    url = f'http://127.0.0.1:{port}/index.html?intro=0&gate=0#/home'
    async with async_playwright() as pw:
        br = await pw.chromium.launch()
        ctx = await br.new_context(viewport={'width':390,'height':h}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR', timezone_id='Asia/Seoul')
        await ctx.add_init_script(WD_FALSE)
        pg = await ctx.new_page()
        await pg.route('**/*sslip.io/**', lambda r: r.fulfill(status=200, content_type='application/json', body=MOCK_BODY))
        await pg.goto(url, wait_until='domcontentloaded'); await pg.wait_for_timeout(1500)
        boxes = await pg.evaluate("""() => {
          const r = (e) => { if (!e) return null; const b = e.getBoundingClientRect(); return {x:b.x,y:b.y,w:b.width,h:b.height}; };
          const lw = document.querySelector('.hero244-logo span');
          const ic = [...document.querySelectorAll('.hero244-ic')].map(e => ({t:e.getAttribute('aria-label'), b:r(e)}));
          return {logo: r(lw), icons: ic, h1: r(document.querySelector('.hero244-h1')), coupon: r(document.querySelector('.hero244-coupon')), loc: r(document.querySelector('#locPill')), hero: r(document.querySelector('#homeHero244'))};
        }""")
        await pg.evaluate("""() => {
          const h = document.querySelector('.hero244-head'); if (h) h.style.visibility='hidden';
          const c = document.querySelector('.hero244-copy'); if (c) c.style.visibility='hidden';
        }""")
        await pg.wait_for_timeout(250)
        await pg.screenshot(path=TMP + f'bg_{tag}.png')
        await ctx.close(); await br.close()
    srv.shutdown()
    im = Image.open(TMP + f'bg_{tag}.png').convert('RGB')
    def region_stats(b):
        x0,y0,x1,y1 = int(b['x']*2), int(b['y']*2), int((b['x']+b['w'])*2), int((b['y']+b['h'])*2)
        px = im.crop((x0,y0,x1,y1)).getdata()
        ls = [lum(p) for p in px]
        return min(ls), max(ls), sum(ls)/len(ls)
    print('===', tag, 'height', h)
    items = [('logo', boxes['logo'])] + [(i['t'], i['b']) for i in boxes['icons']] + [('loc', boxes['loc']), ('h1', boxes['h1']), ('coupon', boxes['coupon'])]
    for name, b in items:
        if not b: continue
        mn, mx, av = region_stats(b)
        print(f"{name}: box={b} bgLum avg={av:.3f} | white contrast avg={ratio(1.0,av)} worst={ratio(1.0,mx)} best={ratio(1.0,mn)}")

async def main():
    # argv: root port tag
    root = sys.argv[1]; port = int(sys.argv[2]); tag = sys.argv[3]
    for h in (844, 667):
        await run(root, port, h, f'{tag}-{h}')

asyncio.run(main())
