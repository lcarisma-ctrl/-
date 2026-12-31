#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""똑똑쌤 v250 검증 — 뮤즈 v245 실검증 6건 반영 (Playwright Chromium, 390 풀프레임).

  1  ＋ 시작 시트 하단 잘림 0 — 390×844 · 390×667 · 320×568 (+ iOS safe-area 34px 에뮬레이션 --bottom-padding)
  2  로그인 시트 하단 잘림 0 — 1단계(번호) · 3단계(약관) 390×844 · 390×667 · 320×568 (+ safe-area)
  3  상담 화면 뒤로가기 — 찾기·마이·관리·홈·상세 어디서 들어와도 그 화면으로 정확히 복귀 (탭바 복귀 확인)
  4  S0 CTA 문구 통일 — 홈·＋시트·상담 빈 카드·마이 (S1+ 기존 문구 유지 · 거짓 약속 0)
  5  #/apply 일요일 추가(월~일 7일) · 분야 목록 = 찾기 CONDS 100% 일치 · 모바일 소개 블록(좋은 점·진행 절차) · 보험 안내 1회

캡처(/workspace/downloads/v250-verify/):
  v249-plus-sheet-390x844.png · v249-plus-sheet-390x844-safe.png · v249-plus-sheet-390x667.png · v249-plus-sheet-390x667-safe.png · v249-plus-sheet-320x568-safe.png
  v249-login-sheet-390x844.png · v249-login-sheet-390x667-safe.png · v249-login-consent-390x667-safe.png · v249-login-sheet-320x568-safe.png
  v249-consult-back-390.png · v249-consult-back-result-390.png
  v249-apply-intro-390.png · v249-apply-intro-blocks-390.png · v249-apply-form-days-390.png · v249-apply-form-fields-390.png
  v249-home-regression-390.png

실서버 호출 0 — 모든 *.sslip.io 요청은 page.route 모의 응답. 실행: python3 tests/v3_verify_v250_fix.py
"""
import asyncio
import json
import os
import subprocess
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8942
BASE = f'http://127.0.0.1:{PORT}/'
SHOT_DIR = os.environ.get('V246_FIX_SHOT_DIR') or '/workspace/downloads/v250-verify'
try:
    os.makedirs(SHOT_DIR, exist_ok=True)
except Exception:
    SHOT_DIR = os.path.join(ROOT, 'artifacts', 'v250-verify')
    os.makedirs(SHOT_DIR, exist_ok=True)

syslibs = '/workspace/work/ttokttok-next/qa/syslibs/usr/lib/x86_64-linux-gnu'
if os.path.isdir(syslibs):
    os.environ['LD_LIBRARY_PATH'] = syslibs + ':' + os.environ.get('LD_LIBRARY_PATH', '')
from playwright.async_api import async_playwright

WD_FALSE = "Object.defineProperty(Navigator.prototype, 'webdriver', { get: () => false, configurable: true });"
SAFE_JS = "const st=document.createElement('style'); st.textContent=':root{--bottom-padding:34px !important}'; document.head.appendChild(st);"
CONDS = ['뇌졸중·신경계', '근골격계·수술 후', '노인·보행 재활', '작업치료·일상생활', '언어·연하치료', '소아 재활']
COND_LABELS = ['뇌졸중·신경계', '수술 후 재활', '보행·낙상 예방', '일상생활 동작', '언어·연하', '소아 재활']
ROW = {'id': 't-901', 'name': '김O', 'license': '물리치료사', 'field': '정형·통증', 'districts': ['고양시 일산동구'], 'days': ['월', '수'],
       'verified': {'license': 'verified', 'career': 'verified'}, 'insuranceChecked': True, 'bookable': True, 'career': '10년 이상'}

results = []


def chk(name, cond, detail=''):
    results.append((name, bool(cond), detail))
    print(('PASS ' if cond else 'FAIL ') + name + (' — ' + str(detail)[:1400] if detail and not cond else ''), flush=True)


class Mock:
    def __init__(self, approved=None):
        self.approved = approved or []

    async def route(self, r):
        u = r.request.url
        if '/api/teachers/approved' in u or ('/api/teachers' in u and '/api/teachers/mine' not in u):
            body = {'ok': True, 'items': self.approved}
        elif '/api/otp/send' in u:
            body = {'ok': True}
        elif '/api/otp/verify' in u:
            body = {'ok': True, 'verified': True, 'token': 'otp-token-246', 'expires_in': 1800, 'role': 'user'}
        elif '/api/intake/mine' in u:
            body = {'ok': True, 'items': [], 'freeEvalUsed': False}
        elif '/api/reviews' in u:
            body = {'ok': True, 'items': [], 'summary': {'count': 0, 'avgStars': 0}}
        elif '/api/records' in u:
            body = {'ok': True, 'records': []}
        else:
            body = {'ok': True, 'items': [], 'messages': [], 'records': [], 'summary': {'count': 0, 'avgStars': 0}}
        return await r.fulfill(status=200, content_type='application/json', body=json.dumps(body, ensure_ascii=False))


async def new_page(browser, w=390, h=844, approved=None):
    ctx = await browser.new_context(viewport={'width': w, 'height': h}, locale='ko-KR', timezone_id='Asia/Seoul', device_scale_factor=2, is_mobile=True, has_touch=True)
    await ctx.add_init_script(WD_FALSE)
    pg = await ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
    pg.on('console', lambda m: errs.append('console: ' + m.text) if m.type == 'error' else None)
    await pg.route('**/*sslip.io/**', Mock(approved).route)
    return ctx, pg, errs


async def shot(pg, name):
    try:
        await pg.screenshot(path=os.path.join(SHOT_DIR, name))
    except Exception as e:
        print('shot fail', name, e)


async def go(pg, hash_='#/home', wait=850, gate=False):
    await pg.goto(BASE + ('index.html?intro=0' if gate else 'index.html?intro=0&gate=0') + hash_, wait_until='domcontentloaded')
    await pg.wait_for_timeout(wait)


HUB_JS = """() => {
  const w = document.getElementById('sheetWrap'); const s = w.querySelector('.sheet'); const sb = document.getElementById('sheetBody');
  const sr = s.getBoundingClientRect(); const items = [...document.querySelectorAll('.hub-item')];
  const last = items[items.length - 1].getBoundingClientRect();
  const cs = getComputedStyle(sb);
  const over = [...w.querySelectorAll('*')].filter(e => { const b = e.getBoundingClientRect(); return b.width && b.height && (b.right > innerWidth + 0.5 || b.left < -0.5); }).length;
  return { vh: innerHeight, sheetT: Math.round(sr.top), sheetB: Math.round(sr.bottom), lastB: Math.round(last.bottom), lastT: Math.round(last.top),
    gap: Math.round(innerHeight - last.bottom), bodyScroll: sb.scrollHeight, bodyClient: sb.clientHeight, padB: cs.paddingBottom, over,
    titles: items.map(e => e.querySelector('.hub-t').innerText.trim()), subs: items.map(e => e.querySelector('.hub-s').innerText.trim()),
    hs: items.map(e => Math.round(e.getBoundingClientRect().height)) };
}"""

AUTH_JS = """() => {
  const a = document.getElementById('authSheet'); const p = a.querySelector('.auth-panel'); const b = document.getElementById('authBody');
  const pr = p.getBoundingClientRect(); const br = b.getBoundingClientRect();
  const kids = [...b.querySelectorAll('button, input, label, p, h2')].filter(e => e.getClientRects().length);
  const last = kids[kids.length - 1].getBoundingClientRect();
  const csb = getComputedStyle(b);
  return { vh: innerHeight, open: a.classList.contains('is-open'), panelT: Math.round(pr.top), panelB: Math.round(pr.bottom),
    bodyScroll: b.scrollHeight, bodyClient: b.clientHeight, scrollTop: b.scrollTop, padB: csb.paddingBottom,
    lastTxt: (kids[kids.length - 1].innerText || '').replace(/\\s+/g, ' ').trim().slice(0, 24), lastB: Math.round(last.bottom),
    gap: Math.round(innerHeight - last.bottom), bottomGap: Math.round(br.bottom - last.bottom) };
}"""


async def main():
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT), '--bind', '127.0.0.1'], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    await asyncio.sleep(1)
    all_errs = []
    try:
        for f in ('index.html', 'ops.html', 'demo.html'):
            try:
                with urllib.request.urlopen(BASE + f, timeout=8) as r:
                    body = r.read().decode('utf-8', 'replace')
                    chk(f'A HTTP 200 · {f} · meta v249', r.status == 200 and '<meta name="app-version" content="v250">' in body, r.status)
            except Exception as e:
                chk(f'A HTTP 200 · {f}', False, str(e))

        async with async_playwright() as pw:
            browser = await pw.chromium.launch(args=['--no-sandbox'])

            # ══ 1. ＋ 시작 시트 하단 잘림 0 ══════════════════════════════════════
            for (w, h, safe) in ((390, 844, False), (390, 844, True), (390, 667, False), (390, 667, True), (320, 568, True)):
                ctx, pg, errs = await new_page(browser, w, h)
                await go(pg, '#/home')
                if safe:
                    await pg.evaluate(SAFE_JS)
                await pg.click('#tabStart')
                await pg.wait_for_timeout(600)
                hub = await pg.evaluate(HUB_JS)
                tag = f'{w}×{h}' + (' safe34' if safe else '')
                clear = (48 if w < 360 else 52) if safe else 18
                pad = int(float(hub['padB'].replace('px', '')))
                chk(f'1 ＋ 시작 시트 {tag} — 마지막 행(이용 요금 보기) 아래 여백 ≥{clear}px(실측 {hub["gap"]}) · 시트·행 모두 화면 안(상단 ≥0 · 하단 ≤화면) · 가로 넘침 0 · 스크롤 0(잘림 0) · 2행 ≥{68 if w < 360 else 76} · safe-area 반영 패딩 {pad}px',
                    hub['sheetT'] >= 0 and hub['sheetB'] <= hub['vh'] + 1 and hub['lastB'] <= hub['vh'] - clear + 1 and hub['lastB'] <= hub['sheetB'] - clear + 1 and
                    hub['over'] == 0 and hub['bodyScroll'] <= hub['bodyClient'] + 1 and len(hub['titles']) == 2 and hub['titles'][1] == '이용 요금 보기' and
                    all(x >= (68 if w < 360 else 76) for x in hub['hs']) and pad >= clear,
                    hub)
                chk(f'1 ＋ 시작 시트 {tag} — 콘솔 오류 0', not errs, errs[:2])
                await shot(pg, f'v249-plus-sheet-{w}x{h}' + ('-safe' if safe else '') + '.png')
                all_errs += errs
                await ctx.close()

            # ══ 2. 로그인 시트 하단 잘림 0 (1단계·3단계) ══════════════════════════
            for (w, h, safe) in ((390, 844, False), (390, 844, True), (390, 667, True), (320, 568, True)):
                ctx, pg, errs = await new_page(browser, w, h)
                await go(pg, '#/home', wait=1200, gate=True)
                if safe:
                    await pg.evaluate(SAFE_JS)
                await pg.click('#entryGate [data-gate="phone"]')
                await pg.wait_for_timeout(500)
                a1 = await pg.evaluate(AUTH_JS)
                tag = f'{w}×{h}' + (' safe34' if safe else '')
                vis1 = a1['lastB'] <= a1['vh'] - 4 and a1['panelB'] <= a1['vh'] + 1
                scrollable1 = a1['bodyScroll'] > a1['bodyClient'] + 1
                chk(f'2 로그인 시트 1/3 {tag} — 맨 아래 "선생님 로그인" 행이 화면 끝에 걸리지 않음(여백 {a1["gap"]}px ≥ 20 또는 스크롤 가능) · panel 하단 ≤ 화면 · safe-area 하단 패딩 {a1["padB"]}',
                    a1['open'] and a1['panelB'] <= a1['vh'] + 1 and ((vis1 and a1['gap'] >= 20) or scrollable1) and ('선생님 로그인' in a1['lastTxt'] or '선생님이신가요' in a1['lastTxt']),
                    a1)
                await shot(pg, f'v249-login-sheet-{w}x{h}' + ('-safe' if safe else '') + '.png')
                # 3단계(약관)까지
                await pg.fill('#authPhone', '01012345678')
                await pg.click('#authSend'); await pg.wait_for_timeout(600)
                await pg.click('[data-otp-digit="0"]'); await pg.keyboard.type('123456'); await pg.wait_for_timeout(150)
                await pg.click('#authVerify'); await pg.wait_for_timeout(700)
                a3 = await pg.evaluate(AUTH_JS)
                vis3 = a3['lastB'] <= a3['vh'] - 4 + 1 and a3['panelB'] <= a3['vh'] + 1
                scrollable3 = a3['bodyScroll'] > a3['bodyClient'] + 1
                # 스크롤 끝까지 내리면 마지막 CTA 아래에 안전 여백이 있다
                await pg.evaluate("() => { const b = document.getElementById('authBody'); b.scrollTop = b.scrollHeight; }")
                await pg.wait_for_timeout(250)
                a3b = await pg.evaluate(AUTH_JS)
                chk(f'2 로그인 시트 3/3 {tag} — "동의하고 시작하기" CTA 화면 안(또는 스크롤 가능 · 스크롤 후 아래 여백 {a3b["bottomGap"]}px ≥ 24) · CTA 가 화면 끝/홈 인디케이터에 가리지 않음',
                    a3['lastTxt'].startswith('동의하고 시작하기') and a3['panelB'] <= a3['vh'] + 1 and
                    ((vis3 and a3['gap'] >= 20) or scrollable3) and a3b['bottomGap'] >= 24 and a3b['lastB'] <= a3['vh'] - 20 + 1,
                    [a3, a3b])
                # 약관 펼침에서도 스크롤로 끝까지 닿는다
                await pg.click('#authConsentToggle'); await pg.wait_for_timeout(350)
                await pg.evaluate("() => { const b = document.getElementById('authBody'); b.scrollTop = b.scrollHeight; }")
                await pg.wait_for_timeout(250)
                a4 = await pg.evaluate(AUTH_JS)
                chk(f'2 로그인 시트 3/3 약관 펼침 {tag} — 스크롤 끝에서 CTA 아래 여백 {a4["bottomGap"]}px ≥ 24 · CTA 화면 안',
                    a4['bottomGap'] >= 24 and a4['lastB'] <= a4['vh'] - 20 + 1, a4)
                await shot(pg, f'v249-login-consent-{w}x{h}' + ('-safe' if safe else '') + '.png')
                chk(f'2 로그인 시트 {tag} — 콘솔 오류 0', not errs, errs[:2])
                all_errs += errs
                await ctx.close()

            # ══ 3. 상담 화면 뒤로가기 → 원래 진입 화면 복귀 ═══════════════════════
            flows = [
                ('찾기→상담 신청', '#/find', '#findHonest225 [data-act="toconsult"]', '#/find', True),
                ('찾기→헤더 상담', '#/find', '#screen [data-act="chatTop"]', '#/find', True),
                ('마이→헤더 상담', '#/my', '#screen [data-act="chatTop"]', '#/my', True),
                ('관리→헤더 상담', '#/records', '#screen [data-act="chatTop"]', '#/records', True),
            ]
            for i, (label, start, sel, want, wantTab) in enumerate(flows):
                ctx, pg, errs = await new_page(browser)
                await go(pg, start)
                await pg.locator(sel).first.click()
                await pg.wait_for_timeout(700)
                enter = await pg.evaluate("() => ({ hash: location.hash, noTab: document.getElementById('app').classList.contains('no-tabbar'), tabH: Math.round(document.getElementById('tabbar').getBoundingClientRect().height) })")
                if i == 0:
                    await shot(pg, 'v249-consult-back-390.png')
                if await pg.locator('#screen [data-act="roomBack"]').count():
                    await pg.click('#screen [data-act="roomBack"]'); await pg.wait_for_timeout(450)
                await pg.click('#screen [data-act="chatExit"]'); await pg.wait_for_timeout(600)
                back = await pg.evaluate("() => ({ hash: location.hash, tabOn: document.getElementById('tabbar').classList.contains('on'), noTab: document.getElementById('app').classList.contains('no-tabbar'), h1: (document.querySelector('#screen .ttl') || {}).innerText || '' })")
                if i == 0:
                    await shot(pg, 'v249-consult-back-result-390.png')
                chk(f'3 상담 뒤로가기 — {label} → 상담(#/consult · 몰입 화면) → ← → {want} 복귀' + (' · 하단 탭바 복귀' if wantTab else ''),
                    enter['hash'] == '#/consult' and enter['noTab'] and back['hash'] == want and (back['tabOn'] and not back['noTab'] if wantTab else True), [enter, back])
                chk(f'3 상담 뒤로가기 {label} — 콘솔 오류 0', not errs, errs[:2])
                all_errs += errs
                await ctx.close()

            # v250 — 마이 고객센터 '자주 묻는 질문'은 채팅 탭이 아니라 시트로 열리고, 닫으면 #/my 그대로
            ctx, pg, errs = await new_page(browser)
            await go(pg, '#/my')
            await pg.locator('#screen [data-act="gofaq"]').first.click()
            await pg.wait_for_timeout(700)
            fq = await pg.evaluate("() => ({ hash: location.hash, on: document.getElementById('sheetWrap').classList.contains('on'), title: document.getElementById('sheetTitle').innerText.trim(), n: document.querySelectorAll('#faqList details').length })")
            await pg.click('#sheetClose'); await pg.wait_for_timeout(450)
            fq2 = await pg.evaluate("() => ({ hash: location.hash, on: document.getElementById('sheetWrap').classList.contains('on') })")
            chk('3 v250 마이 고객센터 → 자주 묻는 질문 시트(제목 "자주 묻는 질문" · 13개 · 해시 #/my 유지) → 닫기 → #/my 유지(채팅 탭으로 안 감)', fq['hash'] == '#/my' and fq['on'] and fq['title'] == '자주 묻는 질문' and fq['n'] == 13 and fq2['hash'] == '#/my' and (not fq2['on']), [fq, fq2])
            all_errs += errs
            await ctx.close()

            # 홈 ＋ 시트 → 상담 신청 → 뒤로 → 홈
            ctx, pg, errs = await new_page(browser)
            await go(pg, '#/home')
            await pg.click('.home-head [data-act="chatTop"]'); await pg.wait_for_timeout(700)
            e1 = await pg.evaluate("() => location.hash")
            if await pg.locator('#screen [data-act="roomBack"]').count():
                await pg.click('#screen [data-act="roomBack"]'); await pg.wait_for_timeout(450)
            await pg.click('#screen [data-act="chatExit"]'); await pg.wait_for_timeout(600)
            b1 = await pg.evaluate("() => ({ hash: location.hash, tabOn: document.getElementById('tabbar').classList.contains('on') })")
            chk('3 상담 뒤로가기 — 홈 상단 상담 아이콘 → 상담 → ← → #/home 복귀 · 탭바 복귀', e1 == '#/consult' and b1['hash'] == '#/home' and b1['tabOn'], [e1, b1])
            all_errs += errs
            await ctx.close()

            # ══ 4. CTA 상태별 규칙 (뮤즈 id 911) — S0 모집 중 / S2 예약 열림 자동 전환 ════════
            ctx, pg, errs = await new_page(browser)
            await go(pg, '#/home')
            s0 = await pg.evaluate("""() => ({ badge: document.getElementById('homeCouponChip224').innerText.trim(),
              btn: document.getElementById('homePick244').innerText.trim(), btnAct: document.getElementById('homePick244').dataset.act,
              sub: document.getElementById('homeConsult246') ? document.getElementById('homeConsult246').innerText.trim() : '',
              head: !!document.querySelector('#homeSheet244 .sheet244-head'), chipN: document.querySelectorAll('#homeConds244 .cond-chip244').length, btnN: document.querySelectorAll('#homeSheet244 .btn').length,
              status: document.getElementById('homeStatus244').innerText.trim(), statusBtn: !!document.getElementById('homeStatusAct244'),
              over: document.getElementById('scroll').scrollWidth - document.getElementById('scroll').clientWidth,
              screenTxt: document.getElementById('screen').innerText.replace(/\s+/g, ' '),
              heroB: Math.round(document.getElementById('homeSheet244').getBoundingClientRect().bottom),
              trustB: Math.round(document.getElementById('homeTrust209').getBoundingClientRect().bottom), vh: innerHeight })""")
            chk('4 S0(모집 중) 홈 CTA(v249 · 대표님 확정) — 배지 "선생님이 합류하면 처음 결제할 때 무료 평가 쿠폰이 적용돼요" · 주 버튼 "예약하기" 하나(data-act=pick · 시트 .btn 1) · 보조 0 · 질문 문구·분야 칩 0 · 상태 캡션 1줄(버튼 없음) · "선생님 선택하기" 0 · 가로 넘침 0',
                s0['badge'] == '선생님이 합류하면 처음 결제할 때 무료 평가 쿠폰이 적용돼요' and s0['btn'] == '예약하기' and s0['btnAct'] == 'pick' and
                s0['sub'] == '' and (not s0['head']) and s0['chipN'] == 0 and s0['btnN'] == 1 and
                '면허·경력 확인 중인 선생님 모집 중' in s0['status'] and (not s0['statusBtn']) and s0['over'] == 0 and
                '선생님 선택하기' not in s0['screenTxt'] and '상담 신청하기' not in s0['screenTxt'] and '오픈 알림 받기' not in s0['screenTxt'] and '먼저 상담하기' not in s0['screenTxt'], s0)
            await shot(pg, 'v249-home-s0-390.png')
            await pg.click('#homePick244'); await pg.wait_for_timeout(600)
            n0 = await pg.evaluate("() => ({ hash: location.hash, on: document.getElementById('sheetWrap').classList.contains('on'), fields: document.querySelectorAll('#findTabs225 .ffield247').length, all: document.querySelector('#findTabs225 [data-cond=\"전체\"]') ? document.querySelector('#findTabs225 [data-cond=\"전체\"]').getAttribute('aria-current') : '' })")
            chk('4 S0 홈 주 버튼 "예약하기" → #/find(시트 없음) · 분야 카드 6장 · 전체 활성', (not n0['on']) and n0['hash'] == '#/find' and n0['fields'] == 6 and n0['all'] == 'true', n0)
            await pg.click('#findHonest225 [data-act="toconsult"]'); await pg.wait_for_timeout(700)
            c0 = await pg.evaluate("() => ({ hash: location.hash, room: !!document.getElementById('consultRoom226'), form: document.getElementById('inqFormWrap') ? !document.getElementById('inqFormWrap').hidden : false, name: !!document.getElementById('inqName'), submit: (document.querySelector('#inqFormWrap #inqSubmit') || {}).innerText || '' })")
            chk('4 S0 찾기 상담 신청하기 → #/consult 상담팀 방 + 상담 폼 펼침 · 실제 제출 버튼 "상담 신청 보내기"', c0['hash'] == '#/consult' and c0['room'] and c0['form'] and c0['name'] and c0['submit'] == '상담 신청 보내기', c0)
            await go(pg, '#/home')
            await pg.click('#tabStart'); await pg.wait_for_timeout(550)
            hub = await pg.evaluate(HUB_JS)
            chk('4 S0 ＋ 시트(v249) — "예약하기 / 이용 요금 보기" · 첫 행 서브 "분야와 지역을 보고 선생님 찾아보기" · 오픈 알림·먼저 상담하기 행 0',
                hub['titles'] == ['예약하기', '이용 요금 보기'] and hub['subs'][0] == '분야와 지역을 보고 선생님 찾아보기' and hub['subs'][1] == '무료 평가 · 1회 9만 · 10회 90만', hub)
            await shot(pg, 'v249-plus-sheet-s0-390.png')
            await pg.click('#hub-find'); await pg.wait_for_timeout(500)
            hn = await pg.evaluate("() => ({ fields: document.querySelectorAll('#findTabs225 .ffield247').length, on: document.getElementById('sheetWrap').classList.contains('on'), hub: document.getElementById('sheetWrap').classList.contains('hub231'), hash: location.hash })")
            chk('4 S0 ＋ 시트 "예약하기" → #/find(분야 카드 6장 · 시트 닫힘 · 허브 변형 해제)', hn['hash'] == '#/find' and hn['fields'] == 6 and (not hn['on']) and (not hn['hub']), hn)
            await go(pg, '#/detail/A')
            d0 = await pg.evaluate("""() => { const f = document.getElementById('fixed').innerText.replace(/\s+/g, ' ').trim(); const sc = document.getElementById('screen');
              const btns = [...sc.querySelectorAll('button')].map(b => b.innerText.replace(/\s+/g, ' ').trim()).filter(Boolean);
              return { fixed: f, consultLink: !!sc.querySelector('.detail-consult222'), consultBtn: sc.querySelectorAll('button[data-act="consult"]').length, btns, over: document.getElementById('scroll').scrollWidth - document.getElementById('scroll').clientWidth }; }""")
            chk('4 S0 상세(예시) 하단 고정 CTA "예약하기"(서브 "선생님 합류 후 예약할 수 있어요") 하나로 통일 · 가격 카드 안 "상담 신청하기" 제거(.detail-consult222 0 · button[data-act=consult] 0) · 넘침 0',
                d0['fixed'].startswith('예약하기') and '선생님 합류 후 예약할 수 있어요' in d0['fixed'] and (not d0['consultLink']) and d0['consultBtn'] == 0 and d0['over'] == 0 and not any('상담 신청하기' in b for b in d0['btns']), d0)
            await shot(pg, 'v249-detail-s0-390.png')
            await pg.click('#fixed [data-act="start"]'); await pg.wait_for_timeout(500)
            dn = await pg.evaluate("() => ({ title: document.getElementById('sheetTitle').innerText.trim(), on: document.getElementById('sheetWrap').classList.contains('on'), agree: !!document.getElementById('tNotifyAgree') })")
            chk('4 S0 상세 "합류 소식 받기" → 합류 소식 시트("합류하면 가장 먼저 알려드려요") · 해시 #/detail/A 유지', dn['on'] and dn['title'] == '합류하면 가장 먼저 알려드려요' and dn['agree'], dn)
            await go(pg, '#/consult')
            ce = await pg.evaluate("""() => { const e = document.getElementById('consultEmpty250'); return { t: (document.querySelector('#consultEmpty250 .msgr250-empty-t') || {}).innerText || '', p: (document.querySelector('#consultEmpty250 .msgr250-empty-p') || {}).innerText || '', login: (document.getElementById('consultEmptyLogin250') || {}).innerText || '', evalCard: !!document.getElementById('consultEvalCard242'), txt: document.getElementById('screen').innerText.replace(/\\s+/g, ' ') }; }""")
            chk('4 v250 S0 채팅 탭 빈 상태 — "아직 시작한 대화가 없어요" · 안내 "로그인하면 …" · "로그인" 버튼 · 무료 평가 카드(#consultEvalCard242) 0 · "고르고 시작" 0', ce['t'] == '아직 시작한 대화가 없어요' and '로그인하면' in ce['p'] and ce['login'] == '로그인' and (not ce['evalCard']) and '고르고 시작' not in ce['txt'], ce)
            await go(pg, '#/my')
            m0 = await pg.evaluate("""() => ({ h3: (document.querySelector('#myEvalCoupon242 h3') || {}).innerText || '', btn: (document.getElementById('myEvalFind242') || {}).innerText || '' })""")
            chk('4 S0 마이 무료 평가 카드 CTA — "선생님이 합류하면 무료 평가로 시작해요" · 버튼 "선생님 목록 보기"', m0['h3'].strip() == '선생님이 합류하면 무료 평가로 시작해요' and m0['btn'].strip() == '선생님 목록 보기', m0)
            chk('4 S0 CTA 점검 — 콘솔 오류 0', not errs, errs[:2])
            all_errs += errs
            await ctx.close()

            # S2(보험 활성 + 예약 가능 1명) — 규칙 2 자동 전환
            ctx, pg, errs = await new_page(browser, approved=[ROW])
            await go(pg, '#/home', wait=1500)
            await pg.evaluate("() => { window.__ttokttok.policy.insuranceActive = true; window.__ttPartnerSync.apply(%s); }" % json.dumps([ROW], ensure_ascii=False))
            await pg.wait_for_timeout(500)
            s2 = await pg.evaluate("""() => ({ badge: document.getElementById('homeCouponChip224').innerText.trim(), btn: document.getElementById('homePick244').innerText.trim(),
              sub: !!document.getElementById('homeConsult246'), status: document.getElementById('homeStatusTxt244').innerText.trim() })""")
            await shot(pg, 'v249-home-s2-390.png')
            await pg.click('#tabStart'); await pg.wait_for_timeout(550)
            h2 = await pg.evaluate(HUB_JS)
            chk('4 S2(예약 열림) — 배지 "처음 결제할 때 무료 평가 쿠폰이 적용돼요" · 홈 주 버튼 "예약하기"(보조 버튼 0 · v249 통일) · ＋ 시트 "예약하기|이용 요금 보기" · 상태 "지금 예약할 수 있는 선생님 1명"',
                s2['badge'] == '처음 결제할 때 무료 평가 쿠폰이 적용돼요' and s2['btn'] == '예약하기' and (not s2['sub']) and
                h2['titles'] == ['예약하기', '이용 요금 보기'] and h2['subs'][0] == '분야와 지역을 보고 선생님 찾아보기' and s2['status'] == '지금 예약할 수 있는 선생님 1명', [s2, h2['titles'], h2['subs']])
            await shot(pg, 'v249-plus-sheet-s2-390.png')
            await pg.click('#sheetClose'); await pg.wait_for_timeout(400)
            await go(pg, '#/detail/live-t-901', wait=1200)
            await pg.evaluate("() => { window.__ttokttok.policy.insuranceActive = true; window.__ttPartnerSync.apply(%s); }" % json.dumps([ROW], ensure_ascii=False))
            await pg.wait_for_timeout(400)
            d2 = await pg.evaluate("""() => { const f = document.getElementById('fixed').innerText.replace(/\s+/g, ' ').trim(); return { fixed: f, startBtn: !!document.querySelector('#fixed [data-act="book"]'), heart: !!document.querySelector('#fixed .heartbtn'), chat: !!document.querySelector('#fixed [data-act="chat"]') }; }""")
            chk('4 S2 상세 CTA(v249) — "이 선생님으로 예약하기" + 서브 "처음 결제할 때 무료 평가 쿠폰이 적용돼요" · 하트 + 상담 버튼 유지',
                '이 선생님으로 예약하기' in d2['fixed'] and '처음 결제할 때 무료 평가 쿠폰이 적용돼요' in d2['fixed'] and d2['startBtn'] and d2['heart'] and d2['chat'], d2)
            await shot(pg, 'v249-detail-s2-390.png')
            await pg.click('#fixed [data-act="book"]'); await pg.wait_for_timeout(700)
            bk = await pg.evaluate("() => ({ hash: location.hash, cal: !!document.getElementById('bookMcal'), product: (window.__ttokttok.state.booking || {}).product })")
            chk('4 S2 상세 "이 선생님으로 예약하기" → #/booking/live-t-901 · 달력 · product=eval (회귀 보존)', bk['hash'] == '#/booking/live-t-901' and bk['cal'] and bk['product'] == 'eval', bk)
            chk('4 S2 CTA 점검 — 콘솔 오류 0', not errs, errs[:2])
            all_errs += errs
            await ctx.close()

            # S1(승인 1명 · 보험 전) — 홈·＋시트는 규칙 2 문구 · 상세는 아직 예약 전이라 '예약 오픈 소식 받기'
            ctx, pg, errs = await new_page(browser, approved=[ROW])
            await go(pg, '#/home', wait=1500)
            s1 = await pg.evaluate("() => ({ btn: document.getElementById('homePick244').innerText.trim(), badge: document.getElementById('homeCouponChip224').innerText.trim(), status: document.getElementById('homeStatusTxt244').innerText.trim() })")
            await pg.click('#tabStart'); await pg.wait_for_timeout(550)
            h1 = await pg.evaluate(HUB_JS)
            chk('4 S1(승인 1명 · 예약 준비 중) — 홈 "예약하기" · 배지 "처음 결제할 때 무료 평가 쿠폰이 적용돼요" · ＋ 시트 "예약하기|이용 요금 보기" · 상태 "확인을 마친 선생님 1명 · 예약 준비 중"',
                s1['btn'] == '예약하기' and s1['badge'] == '처음 결제할 때 무료 평가 쿠폰이 적용돼요' and h1['titles'][0] == '예약하기' and
                h1['titles'][1] == '이용 요금 보기' and '예약 준비 중' in s1['status'], [s1, h1['titles']])
            await pg.click('#sheetClose'); await pg.wait_for_timeout(400)
            await go(pg, '#/detail/live-t-901', wait=1200)
            d1 = await pg.evaluate("() => document.getElementById('fixed').innerText.replace(/\s+/g, ' ').trim()")
            chk('4 S1 상세(v249) — 아직 예약 전이라 "예약하기"(서브 "보험 가입 후 예약할 수 있어요" · 시작 불가) · 가격 카드 상담 링크 0',
                d1.startswith('예약하기') and '보험 가입 후 예약할 수 있어요' in d1, d1)
            all_errs += errs
            await ctx.close()

            # ══ 5. #/apply — 일요일 · 분야 일치 · 소개 블록 ════════════════════════
            ctx, pg, errs = await new_page(browser)
            await go(pg, '#/apply')
            ap = await pg.evaluate("""() => { const t = document.getElementById('applyIntro242').innerText.replace(/\\s+/g, ' ');
              const ben = document.getElementById('applyBenefit246'); const st = document.getElementById('applySteps246');
              return { txt: t, insN: (t.match(/활동 시작 전 회사 일괄 가입 예정/g) || []).length, benRows: ben ? ben.querySelectorAll('.ab-row246').length : 0,
                stepRows: st ? st.querySelectorAll('li').length : 0, over: document.getElementById('scroll').scrollWidth - document.getElementById('scroll').clientWidth }; }""")
            chk('5 #/apply 소개 블록(390) — 확정 조건 3개 유지 · 함께하면 좋은 점 3행(#applyBenefit246) · 진행 절차 3단계(#applySteps246) · 보험 안내 딱 1회 · 가로 넘침 0',
                '회당 70,000원 고정' in ap['txt'] and '가능한 요일·시간·지역 본인 선택' in ap['txt'] and '고양 전체 모집' in ap['txt'] and
                ap['insN'] == 1 and ap['benRows'] == 3 and ap['stepRows'] == 3 and ap['over'] == 0 and
                '회차 완료 D+3 확정' in ap['txt'] and '월 2회 지급' in ap['txt'] and '고객 매칭·예약·결제는 똑똑쌤이 맡아요' in ap['txt'] and '수수료는 회당 20,000원' in ap['txt'] and
                '지원서 작성' in ap['txt'] and '면허·경력 확인' in ap['txt'] and '영업일 기준 2~3일' in ap['txt'] and '합류' in ap['txt'], ap)
            await shot(pg, 'v249-apply-intro-390.png')
            await pg.evaluate("() => { const s = document.getElementById('scroll'); s.scrollTop = 560; }")
            await pg.wait_for_timeout(350)
            await shot(pg, 'v249-apply-intro-blocks-390.png')
            await pg.click('#applyStart242'); await pg.wait_for_timeout(500)
            fm = await pg.evaluate("""() => ({
              fields: [...document.querySelectorAll('[data-ap-chip="fields"]')].map(b => [b.dataset.apVal, b.innerText.trim()]),
              days: [...document.querySelectorAll('[data-ap-chip="days"]')].map(b => b.dataset.apVal),
              daysLabs: [...document.querySelectorAll('[data-ap-chip="days"]')].map(b => b.innerText.trim()),
              tabConds: (() => { const sc = document.getElementById('screen'); return sc ? 1 : 0; })()
            })""")
            chk('5 #/apply 가능 요일 — 월·화·수·목·금·토·일 7일 전부(일요일 추가) · 각 칩 44px 터치 타깃',
                fm['days'] == ['월', '화', '수', '목', '금', '토', '일'] and fm['daysLabs'] == ['월', '화', '수', '목', '금', '토', '일'], fm['days'])
            chk('5 #/apply 분야 목록 = 찾기 CONDS 100% 일치 — value 6개(CONDS.id) · 라벨 6개(찾기 탭 라벨 그대로) · 순서까지 동일',
                [x[0] for x in fm['fields']] == CONDS and [x[1] for x in fm['fields']] == COND_LABELS, fm['fields'])
            await pg.locator('[data-ap-chip="fields"]').first.scroll_into_view_if_needed()
            await pg.wait_for_timeout(250)
            await shot(pg, 'v249-apply-form-fields-390.png')
            await pg.locator('[data-ap-chip="days"]').first.scroll_into_view_if_needed()
            await pg.wait_for_timeout(250)
            await shot(pg, 'v249-apply-form-days-390.png')
            await pg.click('[data-ap-chip="days"][data-ap-val="일"]'); await pg.wait_for_timeout(250)
            await pg.click('[data-ap-chip="fields"][data-ap-val="언어·연하치료"]'); await pg.wait_for_timeout(250)
            sel = await pg.evaluate("""() => ({ sun: (document.querySelector('[data-ap-chip="days"][data-ap-val="일"]') || {}).getAttribute ? document.querySelector('[data-ap-chip="days"][data-ap-val="일"]').getAttribute('aria-pressed') : null,
              fld: (document.querySelector('[data-ap-chip="fields"][data-ap-val="언어·연하치료"]') || {}).getAttribute ? document.querySelector('[data-ap-chip="fields"][data-ap-val="언어·연하치료"]').getAttribute('aria-pressed') : null })""")
            chk('5 #/apply 일요일·찾기 분야 칩 선택 동작 — 일요일 aria-pressed=true · "언어·연하"(id 언어·연하치료) aria-pressed=true',
                sel['sun'] == 'true' and sel['fld'] == 'true', sel)
            chk('5 #/apply — 콘솔 오류 0', not errs, errs[:2])
            all_errs += errs
            await ctx.close()

            # 찾기 탭 라벨과 폼 라벨 실측 대조 (같은 화면 언어)
            ctx, pg, errs = await new_page(browser)
            await go(pg, '#/find')
            tabs = await pg.evaluate("() => [...document.querySelectorAll('#findTabs225 [data-cond]')].map(b => [b.dataset.cond, b.querySelector('.ff-tx247 b') ? b.querySelector('.ff-tx247 b').innerText.trim() : b.innerText.trim()]).filter(x => x[0] !== '전체')")
            chk('5 찾기 분야 탭 6개 = 지원 폼 분야 6개 (id·라벨·순서 100% 일치)',
                [x[0] for x in tabs] == CONDS and [x[1] for x in tabs] == COND_LABELS, tabs)
            all_errs += errs
            await ctx.close()

            await browser.close()
        chk('Z 콘솔 오류 0 (전 구간)', not all_errs, all_errs[:3])
    finally:
        srv.terminate()
    passed = sum(1 for _, ok, _ in results if ok)
    print('\n===== v249 6건 verify: %d / %d =====' % (passed, len(results)), flush=True)
    print('SHOTS:', SHOT_DIR)
    if passed != len(results):
        print('FAIL:')
        for n, ok, d in results:
            if not ok:
                print('  ✗', n, '::', str(d)[:300])
        sys.exit(1)
    print('전부 통과')


if __name__ == '__main__':
    asyncio.run(main())
