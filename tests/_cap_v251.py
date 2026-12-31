#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v251 before/after screenshots + spec measurements.
Usage: python3 shots.py <root> <port> <prefix>   (prefix: 'before' or 'v251')
"""
import asyncio, json, os, sys, functools, threading, http.server
syslibs = '/workspace/work/ttokttok-next/qa/syslibs/usr/lib/x86_64-linux-gnu'
if os.path.isdir(syslibs): os.environ['LD_LIBRARY_PATH'] = syslibs + ':' + os.environ.get('LD_LIBRARY_PATH', '')
from playwright.async_api import async_playwright

ROOT = sys.argv[1]; PORT = int(sys.argv[2]); PFX = sys.argv[3]
OUT = '/workspace/downloads/v251-verify'
os.makedirs(OUT, exist_ok=True)
BASE = f'http://127.0.0.1:{PORT}/index.html?intro=0&gate=0'
WD = "Object.defineProperty(Navigator.prototype, 'webdriver', { get: () => false, configurable: true });"
MOCK = json.dumps({'ok': True, 'items': [], 'messages': [], 'records': [], 'summary': {'count': 0, 'avgStars': 0}, 'id': 'v251'})
ROW = {'id': 't-901', 'name': '김O', 'license': '물리치료사', 'field': '정형·통증', 'districts': ['고양시 일산동구'], 'days': ['월', '수'],
       'verified': {'license': 'verified', 'career': 'verified'}, 'insuranceChecked': True, 'bookable': True, 'career': '10년 이상'}
ROW_JS = json.dumps(ROW, ensure_ascii=False)
AUTH = "localStorage.setItem('ttokttok_auth_session_v1', JSON.stringify({token:'test-token', phone:'01012345678', trust_until:9999999999}));"

def serve():
    h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT)
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', PORT), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv

async def page(br, w=390, h=844, auth=False):
    ctx = await br.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR', timezone_id='Asia/Seoul')
    await ctx.add_init_script(WD)
    if auth: await ctx.add_init_script(AUTH)
    pg = await ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
    pg.on('console', lambda m: errs.append('console: ' + m.text) if m.type == 'error' else None)
    await pg.route('**/*sslip.io/**', lambda r: r.fulfill(status=200, content_type='application/json', body=MOCK))
    return ctx, pg, errs

async def shot(pg, name, full=False):
    await pg.screenshot(path=f'{OUT}/{name}.png', full_page=full)

async def main():
    srv = serve()
    out = {}
    async with async_playwright() as pw:
        br = await pw.chromium.launch()

        # A. home guest 844
        ctx, pg, errs = await page(br)
        await pg.goto(BASE + '#/home', wait_until='domcontentloaded'); await pg.wait_for_timeout(1500)
        await shot(pg, f'{PFX}-home-s0-390' if PFX == 'before' else 'v251-home-s0-390')
        out['home844'] = await pg.evaluate("""() => { const q=(s)=>document.querySelector(s); const r=(s)=>{const e=q(s); if(!e) return null; const b=e.getBoundingClientRect(); return [Math.round(b.left),Math.round(b.top),Math.round(b.width),Math.round(b.height)];};
          return { hero: r('.hero244'), sheet: r('#homeSheet244'), tab: r('.tabbar'), strip: !!q('#homeLoginBanner'), loginLine: !!q('#homeLoginLine251'), loginBtn: r('#homeLoginLine251 button'), coupon: r('#homeCouponChip224'), couponTxt: q('#homeCouponChip224')?q('#homeCouponChip224').innerText.trim():'', h1: r('.hero244-h1'), over: document.documentElement.scrollWidth>innerWidth+0.5 }; }""")
        await ctx.close()

        # B. home guest 667
        ctx, pg, errs = await page(br, 390, 667)
        await pg.goto(BASE + '#/home', wait_until='domcontentloaded'); await pg.wait_for_timeout(1500)
        await shot(pg, f'{PFX}-home-s0-390x667' if PFX == 'before' else 'v251-home-s0-390x667')
        out['home667'] = await pg.evaluate("""() => { const img=document.querySelector('.hero244-img'); const hero=document.getElementById('homeHero244').getBoundingClientRect(); const cs=getComputedStyle(img); const py=parseFloat(cs.objectPosition.split(' ')[1])/100; const nh=img.naturalHeight||1040, nw=img.naturalWidth||780; const s=Math.max(hero.width/nw, hero.height/nh); const oy=(hero.height-nh*s)*py; const mapY=(sy)=>Math.round(oy+sy*s); const h1=document.querySelector('.hero244-h1').getBoundingClientRect(); const hands=[mapY(560),mapY(640)]; const ov=Math.max(0,Math.min(hands[1],h1.bottom)-Math.max(hands[0],h1.top)); return { heroH: Math.round(hero.height), hands, h1:[Math.round(h1.top),Math.round(h1.bottom)], overlap: Math.round(ov), coupon:[Math.round(document.querySelector('#homeCouponChip224').getBoundingClientRect().top),Math.round(document.querySelector('#homeCouponChip224').getBoundingClientRect().bottom)] }; }""")
        await ctx.close()

        # C. home auth S0
        ctx, pg, errs = await page(br, 390, 844, auth=True)
        await pg.goto(BASE + '#/home', wait_until='domcontentloaded'); await pg.wait_for_timeout(1400)
        await shot(pg, f'{PFX}-home-auth-s0-390' if PFX == 'before' else 'v251-home-auth-s0-390')
        await ctx.close()

        # D. home S2 + detail S2 + find S2
        ctx, pg, errs = await page(br)
        await pg.goto(BASE + '#/home', wait_until='domcontentloaded'); await pg.wait_for_timeout(1000)
        await pg.evaluate(f"() => {{ window.__ttokttok.policy.insuranceActive = true; window.__ttPartnerSync.apply([{ROW_JS}]); }}")
        await pg.wait_for_timeout(600)
        await shot(pg, f'{PFX}-home-s2-390' if PFX == 'before' else 'v251-home-s2-390')
        await pg.evaluate("() => { location.hash = '#/detail/live-t-901'; }"); await pg.wait_for_timeout(800)
        await shot(pg, f'{PFX}-detail-s2-390' if PFX == 'before' else 'v251-detail-s2-390')
        out['detailS2'] = await pg.evaluate("""() => { const q=(s)=>document.querySelector(s); const t=q('.topbar h1.ttl'); const c=getComputedStyle(t); const ch=q('#fixed [data-act="chat"]'); const svg=ch?ch.querySelector('svg'):null; const cb=ch?ch.getBoundingClientRect():null; const sm=q('#fixed .start-btn222 small'); return { ttlFs:c.fontSize, ttlH:Math.round(t.getBoundingClientRect().height), chatIcon: svg?svg.innerHTML.slice(0,120):'', chatSize: cb?[Math.round(cb.width),Math.round(cb.height)]:null, subFs: sm?getComputedStyle(sm).fontSize:'' }; }""")
        await ctx.close()

        # E. find S0
        ctx, pg, errs = await page(br)
        await pg.goto(BASE + '#/find', wait_until='domcontentloaded'); await pg.wait_for_timeout(1200)
        await shot(pg, f'{PFX}-find-390' if PFX == 'before' else 'v251-find-390')
        out['find'] = await pg.evaluate("""() => { const q=(s)=>document.querySelector(s); const a=q('.ff-all247'); const ab=a.getBoundingClientRect(); const ac=getComputedStyle(a); const b=q('.fbadge223'); return { allBox:[Math.round(ab.width),Math.round(ab.height)], allFs:ac.fontSize, badge: b?b.innerText.trim():null, badgeFs: b?getComputedStyle(b).fontSize:null, over: document.documentElement.scrollWidth>innerWidth+0.5 }; }""")
        await ctx.close()

        # F. detail S0
        ctx, pg, errs = await page(br)
        await pg.goto(BASE + '#/detail/A', wait_until='domcontentloaded'); await pg.wait_for_timeout(1100)
        await shot(pg, f'{PFX}-detail-s0-390' if PFX == 'before' else 'v251-detail-s0-390')
        out['detailS0'] = await pg.evaluate("""() => { const q=(s)=>document.querySelector(s); const t=q('.topbar h1.ttl'); const sm=q('#fixed .start-btn222 small'); const b=q('.fbadge223'); return { ttlFs: t?getComputedStyle(t).fontSize:null, subFs: sm?getComputedStyle(sm).fontSize:null, badgeFs: b?getComputedStyle(b).fontSize:null, fixedTxt: q('#fixed').innerText.replace(/\\s+/g,' ').trim() }; }""")
        await ctx.close()

        # G. records guest
        ctx, pg, errs = await page(br)
        await pg.goto(BASE + '#/records', wait_until='domcontentloaded'); await pg.wait_for_timeout(1100)
        await shot(pg, f'{PFX}-records-390' if PFX == 'before' else 'v251-records-390')
        out['records'] = await pg.evaluate("""() => { const e=document.getElementById('manageEvalCard242'); if(!e) return null; const c=getComputedStyle(e); const h=e.querySelector('h3'); const b=e.getBoundingClientRect(); return { radius:c.borderRadius, pad:c.padding, h3Fs:getComputedStyle(h).fontSize, h3Fw:getComputedStyle(h).fontWeight, box:[Math.round(b.width),Math.round(b.height)] }; }""")
        await ctx.close()

        # H. settings (auth)
        ctx, pg, errs = await page(br, auth=True)
        await pg.goto(BASE + '#/settings', wait_until='domcontentloaded'); await pg.wait_for_timeout(1100)
        await shot(pg, f'{PFX}-settings-390' if PFX == 'before' else 'v251-settings-390')
        out['settings'] = await pg.evaluate("""() => { const q=(s)=>document.querySelector(s); const l=q('.set-label'); const v=q('.set-val'); const r=q('.set-row'); return { labelFs:l?getComputedStyle(l).fontSize:null, labelFw:l?getComputedStyle(l).fontWeight:null, labelColor:l?getComputedStyle(l).color:null, valFs:v?getComputedStyle(v).fontSize:null, rowH:r?Math.round(r.getBoundingClientRect().height):null }; }""")
        await ctx.close()

        # I. consult team room (click find honest -> consult)
        ctx, pg, errs = await page(br)
        await pg.goto(BASE + '#/find', wait_until='domcontentloaded'); await pg.wait_for_timeout(900)
        await pg.click('#findHonest225 [data-act="toconsult"]'); await pg.wait_for_timeout(800)
        await pg.evaluate("() => { const s=document.getElementById('scroll'); if (s) s.scrollTop=0; window.scrollTo(0,0); }"); await pg.wait_for_timeout(300)
        await shot(pg, f'{PFX}-consult-room-390' if PFX == 'before' else 'v251-consult-room-390')
        out['consultRoom'] = await pg.evaluate("""() => { const k=document.getElementById('consultKakao211'); if(!k) return null; const c=getComputedStyle(k); const b=k.getBoundingClientRect(); return { bg:c.backgroundColor, border:c.borderTopColor, color:c.color, h:Math.round(b.height), w:Math.round(b.width) }; }""")
        await ctx.close()

        # J. login sheet (chat tab empty state login → openAuth only, no kakao redirect)
        ctx, pg, errs = await page(br)
        await pg.goto(BASE + '#/consult', wait_until='domcontentloaded'); await pg.wait_for_timeout(1200)
        await pg.click('#consultEmptyLogin250'); await pg.wait_for_timeout(800)
        await shot(pg, f'{PFX}-login-sheet-390' if PFX == 'before' else 'v251-login-sheet-390')
        out['loginSheet'] = await pg.evaluate("""() => { const a=document.querySelector('.auth'); if(!a) return null; const c=getComputedStyle(a,'::before'); return { dim:c.backgroundColor, open:a.classList.contains('is-open') }; }""")
        await ctx.close()

        await br.close()
    srv.shutdown()
    print('RESULT ' + PFX + ' ' + json.dumps(out, ensure_ascii=False))

asyncio.run(main())
