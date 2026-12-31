#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v250 — 변경 전(v249) 채팅(상담) 탭 · 대화방 실화면 캡처 (390×844)"""
import asyncio, json, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8953
BASE = f'http://127.0.0.1:{PORT}/'
SHOT_DIR = '/workspace/downloads/v250-verify'
os.makedirs(SHOT_DIR, exist_ok=True)
syslibs = '/workspace/work/ttokttok-next/qa/syslibs/usr/lib/x86_64-linux-gnu'
if os.path.isdir(syslibs):
    os.environ['LD_LIBRARY_PATH'] = syslibs + ':' + os.environ.get('LD_LIBRARY_PATH', '')
from playwright.async_api import async_playwright

WD_FALSE = "Object.defineProperty(Navigator.prototype, 'webdriver', { get: () => false, configurable: true });"
USER_AUTH = "localStorage.setItem('ttokttok_auth_session_v1', JSON.stringify({token:'t-250', phone:'01012345678', trust_until:9999999999, admin:false, role:'user'}));"
RESV = {
    'id': 'bk-250', 'serverId': 'srv-bk-250', 'status': 'confirmed', 'partnerId': 'A', 'planId': 'eval',
    'dateIso': '2027-01-02', 'time': '오전 10:00', 'name': '임현수', 'phone': '01012345678',
    'addr': '경기도 파주시 야당동', 'memo': '', 'pay': '',
}
STATE_CONFIRMED = "localStorage.setItem('ttokttok_v3_state_v1', JSON.stringify(%s));" % json.dumps({
    'v': 1,
    'reservation': RESV,
    'bookings': [RESV],
    'chat': {'messages': []},
}, ensure_ascii=False)
CHAT_MSGS = {'ok': True, 'messages': [
    {'from': 'teacher', 'at': '2026-12-31T09:12:00+09:00', 'text': '안녕하세요, 담당 물리치료사입니다. 방문 전에 궁금한 점 있으시면 편하게 남겨 주세요.'},
    {'from': 'patient', 'at': '2026-12-31T09:18:00+09:00', 'text': '네 감사합니다. 계단 오르는 연습도 같이 할 수 있을까요?'},
    {'from': 'teacher', 'at': '2026-12-31T09:21:00+09:00', 'text': '네, 계단 훈련도 함께 진행할게요. 미끄럼 방지 매트만 준비해 주세요.'},
    {'from': 'teacher', 'at': '2026-12-31T14:20:00+09:00', 'text': '내일 오전 10시에 방문하겠습니다.'},
]}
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
        req = route.request
        if '/api/chat/messages' in req.url and req.method == 'GET':
            await route.fulfill(status=200, content_type='application/json', body=json.dumps(CHAT_MSGS, ensure_ascii=False))
        else:
            await route.fulfill(status=200, content_type='application/json', body=MOCK_BODY)
    await pg.route('**/*sslip.io/**', handler)
    return pg


async def main():
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT), '--bind', '127.0.0.1'], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    await asyncio.sleep(1)
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(args=['--no-sandbox'])

            # 1) guest consult
            ctx = await new_ctx(browser)
            pg = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/consult', wait_until='domcontentloaded'); await pg.wait_for_timeout(1100)
            await pg.screenshot(path=os.path.join(SHOT_DIR, 'v249-before-consult-390.png'))
            await pg.evaluate("() => { const s=document.getElementById('scroll'); s.scrollTop=s.scrollHeight; }"); await pg.wait_for_timeout(350)
            await pg.screenshot(path=os.path.join(SHOT_DIR, 'v249-before-consult-bottom-390.png'))
            await ctx.close()

            # 2) auth, no reservation
            ctx = await new_ctx(browser, USER_AUTH)
            pg = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/consult', wait_until='domcontentloaded'); await pg.wait_for_timeout(1100)
            await pg.screenshot(path=os.path.join(SHOT_DIR, 'v249-before-consult-auth-390.png'))
            await ctx.close()

            # 3) auth + confirmed reservation (chatOpen) + teacher messages
            ctx = await new_ctx(browser, USER_AUTH + STATE_CONFIRMED)
            pg = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/consult', wait_until='domcontentloaded'); await pg.wait_for_timeout(1400)
            await pg.screenshot(path=os.path.join(SHOT_DIR, 'v249-before-consult-list-390.png'))
            await pg.evaluate("() => { const s=document.getElementById('scroll'); s.scrollTop=s.scrollHeight; }"); await pg.wait_for_timeout(350)
            await pg.screenshot(path=os.path.join(SHOT_DIR, 'v249-before-consult-list-bottom-390.png'))
            await pg.evaluate("() => { const s=document.getElementById('scroll'); s.scrollTop=0; }"); await pg.wait_for_timeout(200)
            # enter the teacher chat room
            has = await pg.evaluate("() => !!document.querySelector('[data-act=\"openchat\"]')")
            if has:
                await pg.click('[data-act="openchat"]'); await pg.wait_for_timeout(1400)
                await pg.screenshot(path=os.path.join(SHOT_DIR, 'v249-before-room-390.png'))
                await pg.evaluate("() => { const s=document.getElementById('scroll'); s.scrollTop=s.scrollHeight; }"); await pg.wait_for_timeout(350)
                await pg.screenshot(path=os.path.join(SHOT_DIR, 'v249-before-room-bottom-390.png'))
            else:
                print('no openchat in list')
            await ctx.close()

            # 4) team room (상담 신청) — guest consult → 상담팀 row
            ctx = await new_ctx(browser)
            pg = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/consult', wait_until='domcontentloaded'); await pg.wait_for_timeout(1100)
            if await pg.evaluate("() => !!document.getElementById('chatTeamRow226')"):
                await pg.click('#chatTeamRow226'); await pg.wait_for_timeout(700)
                await pg.screenshot(path=os.path.join(SHOT_DIR, 'v249-before-team-room-390.png'))
            await ctx.close()

            await browser.close()
    finally:
        srv.terminate()


asyncio.run(main())
print('done')
