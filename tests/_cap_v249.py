#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v249 — 마이 · 설정 실화면 캡처 (390×844)"""
import asyncio, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8951
BASE = f'http://127.0.0.1:{PORT}/'
SHOT_DIR = '/workspace/downloads/v249-verify'
os.makedirs(SHOT_DIR, exist_ok=True)
syslibs = '/workspace/work/ttokttok-next/qa/syslibs/usr/lib/x86_64-linux-gnu'
if os.path.isdir(syslibs):
    os.environ['LD_LIBRARY_PATH'] = syslibs + ':' + os.environ.get('LD_LIBRARY_PATH', '')
from playwright.async_api import async_playwright

WD_FALSE = "Object.defineProperty(Navigator.prototype, 'webdriver', { get: () => false, configurable: true });"
USER_AUTH = "localStorage.setItem('ttokttok_auth_session_v1', JSON.stringify({token:'t-249', phone:'01012345678', trust_until:9999999999, admin:false, role:'user'}));"
TEACHER_AUTH = "localStorage.setItem('ttokttok_auth_session_v1', JSON.stringify({token:'t-249', phone:'01012345678', trust_until:9999999999, admin:false, role:'teacher'}));"
ADMIN_AUTH = ("localStorage.setItem('ttokttok_auth_session_v1', JSON.stringify({token:'t-249', phone:'01092188577', trust_until:9999999999, admin:true, role:'admin', admin_token:'adm-249'}));"
              "localStorage.setItem('ttokttok_admin_session_v1', JSON.stringify({token:'adm-249', phone:'01092188577', trust_until:9999999999}));")
MOCK_BODY = '{"ok":true,"items":[],"messages":[],"records":[],"summary":{"count":0,"avgStars":0}}'


async def new_ctx(browser, init=None):
    ctx = await browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR', timezone_id='Asia/Seoul')
    await ctx.add_init_script(WD_FALSE)
    if init:
        await ctx.add_init_script(init)
    return ctx


async def new_page(ctx):
    pg = await ctx.new_page()
    async def handler(route):
        await route.fulfill(status=200, content_type='application/json', body=MOCK_BODY)
    await pg.route('**/*sslip.io/**', handler)
    return pg


async def main():
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT), '--bind', '127.0.0.1'], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    await asyncio.sleep(1)
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(args=['--no-sandbox'])
            errs = []

            # guest my
            ctx = await new_ctx(browser)
            pg = await new_page(ctx)
            pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded'); await pg.wait_for_timeout(1000)
            await pg.screenshot(path=os.path.join(SHOT_DIR, 'v249-my-guest-390.png'))
            await pg.evaluate("() => { const s=document.getElementById('scroll'); s.scrollTop=s.scrollHeight; }"); await pg.wait_for_timeout(350)
            await pg.screenshot(path=os.path.join(SHOT_DIR, 'v249-my-guest-footer-390.png'))
            await ctx.close()

            # auth my
            ctx = await new_ctx(browser, USER_AUTH)
            pg = await new_page(ctx)
            pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded'); await pg.wait_for_timeout(1000)
            await pg.screenshot(path=os.path.join(SHOT_DIR, 'v249-my-auth-390.png'))
            for i, frac in enumerate([0.33, 0.66, 1.0], start=2):
                await pg.evaluate("(f) => { const s=document.getElementById('scroll'); s.scrollTop = (s.scrollHeight - s.clientHeight) * f; }", frac); await pg.wait_for_timeout(300)
                await pg.screenshot(path=os.path.join(SHOT_DIR, f'v249-my-auth-scroll{i}-390.png'))
            await pg.screenshot(path=os.path.join(SHOT_DIR, 'v249-my-footer-390.png'))
            await ctx.close()

            # teacher
            ctx = await new_ctx(browser, TEACHER_AUTH)
            pg = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded'); await pg.wait_for_timeout(1000)
            await pg.screenshot(path=os.path.join(SHOT_DIR, 'v249-my-teacher-390.png'))
            await pg.evaluate("() => { const s=document.getElementById('scroll'); s.scrollTop=s.scrollHeight; }"); await pg.wait_for_timeout(350)
            await pg.screenshot(path=os.path.join(SHOT_DIR, 'v249-my-teacher-footer-390.png'))
            await ctx.close()

            # admin my + admin settings
            ctx = await new_ctx(browser, ADMIN_AUTH)
            pg = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded'); await pg.wait_for_timeout(1100)
            await pg.screenshot(path=os.path.join(SHOT_DIR, 'v249-my-admin-390.png'))
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/settings', wait_until='domcontentloaded'); await pg.wait_for_timeout(1000)
            await pg.screenshot(path=os.path.join(SHOT_DIR, 'v249-settings-admin-390.png'))
            await ctx.close()

            # settings (auth)
            ctx = await new_ctx(browser, USER_AUTH)
            pg = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/settings', wait_until='domcontentloaded'); await pg.wait_for_timeout(1000)
            await pg.screenshot(path=os.path.join(SHOT_DIR, 'v249-settings-390.png'))
            await pg.evaluate("() => { const s=document.getElementById('scroll'); s.scrollTop=s.scrollHeight; }"); await pg.wait_for_timeout(350)
            await pg.screenshot(path=os.path.join(SHOT_DIR, 'v249-settings-bottom-390.png'))
            await ctx.close()

            print('errs', errs[:5])
            await browser.close()
    finally:
        srv.terminate()


asyncio.run(main())
print('done')
