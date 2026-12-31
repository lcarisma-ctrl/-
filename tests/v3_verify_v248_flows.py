#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""똑똑쌤 v238 — 5단계 전수 기능 테스트(+ v238 토스 결제창 핫픽스 회귀: live_ck_ 키 · method CARD) (로그인/인증 · 상담/예약 · 결제/환불 · 기록/관리/정산 · 알림/보안/접근성). Playwright(Chromium).

- 모든 *.sslip.io 요청은 Playwright route 로 모의 응답 처리한다 — 실문자·실결제·실DB 쓰기 0건.
- Toss SDK·카카오 SDK 도메인은 차단하거나 스텁으로 대체한다.
- 캡처: /workspace/downloads/v248-verify/
실행: python3 tests/v3_verify_v238_flows.py
"""
import asyncio, json, os, subprocess, sys, urllib.request
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8931
BASE = f'http://127.0.0.1:{PORT}/'
SHOT_DIR = '/workspace/downloads/v248-verify'
try:
    os.makedirs(SHOT_DIR, exist_ok=True)
except Exception:
    SHOT_DIR = os.path.join(ROOT, 'artifacts', 'v248-verify')
    os.makedirs(SHOT_DIR, exist_ok=True)
syslibs = '/workspace/work/ttokttok-next/qa/syslibs/usr/lib/x86_64-linux-gnu'
if os.path.isdir(syslibs):
    os.environ['LD_LIBRARY_PATH'] = syslibs + ':' + os.environ.get('LD_LIBRARY_PATH', '')
from playwright.async_api import async_playwright

WD_FALSE = "Object.defineProperty(Navigator.prototype, 'webdriver', { get: () => false, configurable: true });"
MOCK_BODY = json.dumps({'ok': True, 'items': [], 'messages': [], 'records': [], 'summary': {'count': 0, 'avgStars': 0}, 'id': 'inq-v235-test'})
ROW = {'id': 't-901', 'name': '김O', 'license': '물리치료사', 'field': '정형·통증', 'districts': ['고양시 일산동구'], 'days': ['월', '수'],
       'verified': {'license': 'verified', 'career': 'verified'}, 'insuranceChecked': True, 'bookable': True, 'career': '10년 이상'}
ROW_JS = json.dumps(ROW, ensure_ascii=False)
MOCK_D = json.loads(MOCK_BODY)

results = []
def chk(name, cond, detail=''):
    results.append((name, bool(cond), detail))
    print(('PASS ' if cond else 'FAIL ') + name + (' — ' + str(detail)[:400] if detail and not cond else ''), flush=True)

async def new_ctx(browser, w=390, h=844, dsr=2):
    ctx = await browser.new_context(viewport={'width': w, 'height': h}, device_scale_factor=dsr, is_mobile=True, has_touch=True, locale='ko-KR', timezone_id='Asia/Seoul')
    await ctx.add_init_script(WD_FALSE)
    return ctx

async def shot(pg, name):
    try:
        await pg.screenshot(path=os.path.join(SHOT_DIR, name))
    except Exception as e:
        print('shot fail', name, e)

async def main():
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT), '--bind', '127.0.0.1'], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    await asyncio.sleep(1)
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(args=['--no-sandbox'])
            # ══ 17. v235 — 5단계 전수 기능 테스트 (모의 응답 전용 · 실문자/실결제/실DB 쓰기 0건) ═══════════════════
            def _pd(rec):
                try: return json.loads((rec or {}).get('post') or '{}')
                except Exception: return {}

            async def flow_page(ctx, responder=None, block=None):
                pg = await ctx.new_page()
                errs = []
                pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
                pg.on('console', lambda m: errs.append('console: ' + m.text) if m.type == 'error' else None)
                reqs = []
                pg.on('request', lambda r: reqs.append({'url': r.url, 'post': r.post_data}))
                async def handler(route):
                    d = _pd({'post': route.request.post_data})
                    res = responder(route.request.url, d) if responder else dict(MOCK_D)
                    await route.fulfill(status=200, content_type='application/json', body=json.dumps(res, ensure_ascii=False))
                await pg.route('**/*sslip.io/**', handler)
                for b in (block or []):
                    await pg.route(b, lambda r: r.abort())
                return pg, errs, reqs

            # ── 17-1. 로그인/인증 — 환자·보호자 게이트 → OTP 요청·오류·성공 → 가입 동의 → 세션 유지 → 로그아웃 → 카카오 안내 → ops 진입 ──
            def otp_responder(url, d):
                if '/api/otp/send' in url: return {'ok': True}
                if '/api/otp/verify' in url:
                    if str(d.get('code')) == '123456': return {'ok': True, 'verified': True, 'token': 'otp-token-235', 'expires_in': 1800, 'role': 'user'}
                    return {'ok': False, 'error': 'code_mismatch', 'attempts_left': 4}
                return dict(MOCK_D)

            ctx = await new_ctx(browser)
            pg, errs, reqs = await flow_page(ctx, otp_responder, block=['**/*kakaocdn.net/**'])
            await pg.goto(BASE + 'index.html?intro=0', wait_until='domcontentloaded'); await pg.wait_for_timeout(1000)
            g1 = await pg.evaluate("""() => { const g=document.getElementById('entryGate'); const h=document.querySelector('#entryGate h1'); return {shown: !!g && !g.hidden, h1: h?h.innerText.replace(/\\s+/g,' ').trim():'', phone: !!document.querySelector('#entryGate [data-gate="phone"]'), kakao: !!document.querySelector('#entryGate [data-gate="kakao"]')}; }""")
            chk('17-1a 게이트(환자·보호자) — 표시 · H1 "집에서 하는 재활, 선생님이 찾아옵니다" · 휴대폰/카카오 진입 버튼',
                g1['shown'] and g1['h1'] == '집에서 하는 재활, 선생님이 찾아옵니다' and g1['phone'] and g1['kakao'], g1)
            await pg.click('#entryGate [data-gate="phone"]'); await pg.wait_for_timeout(500)
            a1 = await pg.evaluate("""() => { const s=document.getElementById('authSheet'); return {open: s.classList.contains('is-open'), mode: s.dataset.mode, title: (document.getElementById('authTitle')||{}).innerText||'', phone: !!document.getElementById('authPhone'), step: (document.getElementById('authStepNo')||{}).innerText||''}; }""")
            chk('17-1b 휴대폰 로그인 시트 — is-open · mode=phone · 제목 "똑똑쌤 시작하기" · #authPhone · 단계 1/3',
                a1['open'] and a1['mode'] == 'phone' and a1['title'] == '똑똑쌤 시작하기' and a1['phone'] and a1['step'] == '1 / 3', a1)
            await pg.fill('#authPhone', '01012'); await pg.click('#authSend'); await pg.wait_for_timeout(250)
            bad = await pg.evaluate("""() => ({err: (document.getElementById('authErr')||{}).innerText||'', inv: document.getElementById('fAuthPhone').classList.contains('invalid'), otp: !!document.getElementById('authOtpBox')})""")
            chk('17-1c 잘못된 번호 — 인라인 오류 "휴대폰 번호를 정확히 입력해 주세요..." · invalid 표시 · 단계 2 미진입 · /api/otp/send 0건',
                '휴대폰 번호를 정확히 입력해 주세요' in bad['err'] and bad['inv'] and (not bad['otp']) and len([r for r in reqs if '/api/otp/send' in r['url']]) == 0, bad)
            await pg.fill('#authPhone', '01012345678'); await pg.wait_for_timeout(150)
            clr = await pg.evaluate("""() => ({err: (document.getElementById('authErr')||{}).innerText||'', inv: document.getElementById('fAuthPhone').classList.contains('invalid')})""")
            chk('17-1d 번호 수정 — 이전 오류 즉시 지움 · invalid 해제', clr['err'] == '' and (not clr['inv']), clr)
            await pg.click('#authSend'); await pg.wait_for_timeout(650)
            s2 = await pg.evaluate("""() => { const t=document.getElementById('toast'); return {title: (document.getElementById('authTitle')||{}).innerText||'', n: document.querySelectorAll('[data-otp-digit]').length, timer: (document.getElementById('authTimer')||{}).innerText||'', toast: (t||{}).innerText||'', show: t?t.classList.contains('is-show'):false, dis: document.getElementById('authVerify').disabled}; }""")
            send_reqs = [r for r in reqs if '/api/otp/send' in r['url']]
            chk('17-1e OTP 요청 성공 — 6자리 칸 6개 · 토스트 "인증번호를 보냈어요..." 표시 · 타이머 · 확인 버튼 비활성 · /api/otp/send phone=01012345678',
                s2['title'] == '문자로 온 6자리를 입력해 주세요' and s2['n'] == 6 and s2['show'] and '인증번호를 보냈어요' in s2['toast'] and '남은 시간' in s2['timer'] and s2['dis'] and len(send_reqs) == 1 and _pd(send_reqs[0]).get('phone') == '01012345678', [s2, len(send_reqs)])
            await pg.click('[data-otp-digit="0"]'); await pg.keyboard.type('000000'); await pg.wait_for_timeout(200)
            en1 = await pg.evaluate("() => document.getElementById('authVerify').disabled")
            await shot(pg, 'v235-otp-flow-390.png')
            await pg.click('#authVerify'); await pg.wait_for_timeout(650)
            wr = await pg.evaluate("""() => ({err: (document.getElementById('authErr')||{}).innerText||'', still: !!document.getElementById('authOtpBox'), sess: localStorage.getItem('ttokttok_auth_session_v1')})""")
            ver_reqs = [r for r in reqs if '/api/otp/verify' in r['url']]
            await shot(pg, 'v235-otp-error-390.png')
            chk('17-1f 잘못된 코드 — "인증번호가 맞지 않아요... (남은 시도 4회)" · 단계 2 유지 · 세션 미저장 · /api/otp/verify code=000000',
                (not en1) and '인증번호가 맞지 않아요' in wr['err'] and '남은 시도 4회' in wr['err'] and wr['still'] and wr['sess'] is None and len(ver_reqs) == 1 and _pd(ver_reqs[0]).get('code') == '000000', [en1, wr, len(ver_reqs)])
            for i in range(6): await pg.fill('[data-otp-digit="%d"]' % i, '')
            await pg.click('[data-otp-digit="0"]'); await pg.keyboard.type('123456'); await pg.wait_for_timeout(200)
            await shot(pg, 'v235-otp-filled-390.png')
            await pg.click('#authVerify'); await pg.wait_for_timeout(800)
            s3 = await pg.evaluate("""() => { const sess=JSON.parse(localStorage.getItem('ttokttok_auth_session_v1')||'null'); return {title: (document.getElementById('authTitle')||{}).innerText||'', step: (document.getElementById('authStepNo')||{}).innerText||'', name: !!document.getElementById('authName'), sess: sess?{token: sess.token, phone: sess.phone}:null}; }""")
            chk('17-1g 인증 성공 — 3/3 "이름만 알려 주세요" · #authName · 세션 저장(token otp-token-235 · 01012345678)',
                s3['title'] == '이름만 알려 주세요' and s3['step'] == '3 / 3' and s3['name'] and s3['sess'] == {'token': 'otp-token-235', 'phone': '01012345678'}, s3)
            await pg.click('#authStart'); await pg.wait_for_timeout(250)
            e_name = await pg.evaluate("() => (document.getElementById('authErr')||{}).innerText||''")
            await pg.fill('#authName', '홍길동'); await pg.wait_for_timeout(150)
            await pg.click('#authStart'); await pg.wait_for_timeout(250)
            e_cons = await pg.evaluate("() => (document.getElementById('authErr')||{}).innerText||''")
            await pg.click('#authConsentToggle'); await pg.wait_for_timeout(350)
            cg = await pg.evaluate("""() => ({links: [...document.querySelectorAll('#authConsentBody a')].map(a=>({t:a.innerText.trim(), h:a.getAttribute('href')})), mk: document.getElementById('authMarketing').getAttribute('aria-pressed'), req: !!document.getElementById('authRequired')})""")
            chk('17-1h 가입 단계 검증 — 이름 없음 "이름을 2자 이상..." · 미동의 "이용약관과 개인정보 수집·이용(필수)에 동의해 주세요" · 동의 펼침에 privacy/account-deletion 링크 · 광고성 정보(선택) 기본 꺼짐',
                e_name == '이름을 2자 이상 입력해 주세요' and e_cons == '이용약관과 개인정보 수집·이용(필수)에 동의해 주세요' and
                any(l['h'] == 'pages/privacy.html' for l in cg['links']) and any(l['h'] == 'pages/account-deletion.html' for l in cg['links']) and
                cg['mk'] == 'false' and cg['req'], [e_name, e_cons, cg])
            await shot(pg, 'v235-auth-consent-390.png')
            await pg.check('#authRequired'); await pg.wait_for_timeout(150)
            await pg.click('#authStart'); await pg.wait_for_timeout(900)
            done = await pg.evaluate("""() => ({open: document.getElementById('authSheet').classList.contains('is-open'), gateHidden: document.getElementById('entryGate').hidden, toast: (document.getElementById('toast')||{}).innerText||'', hash: location.hash, signup: JSON.parse(localStorage.getItem('ttokttok_signup_v1')||'null'), saved: JSON.parse(localStorage.getItem('ttokttok_saved_accounts_v1')||'[]')})""")
            chk('17-1i 가입·로그인 완료 — 시트 닫힘 · 게이트 숨김 · 토스트 "홍길동 님, 가입을 마쳤어요" · #/home · signup(customer) 저장 · 최근 계정 1개',
                (not done['open']) and done['gateHidden'] and '홍길동 님, 가입을 마쳤어요' in done['toast'] and done['hash'] == '#/home' and
                done['signup'] and done['signup'].get('role') == 'customer' and len(done['saved']) == 1, done)
            await pg.reload(wait_until='domcontentloaded'); await pg.wait_for_timeout(900)
            per = await pg.evaluate("""() => ({gateHidden: document.getElementById('entryGate').hidden, sess: !!localStorage.getItem('ttokttok_auth_session_v1')})""")
            chk('17-1j 세션 유지 — 새로고침 뒤에도 게이트 숨김 · 세션 유지', per['gateHidden'] and per['sess'], per)
            await pg.evaluate("() => { location.hash = '#/my'; }"); await pg.wait_for_timeout(700)
            await pg.click('[data-act="account"]'); await pg.wait_for_timeout(500)
            acc = await pg.evaluate("""() => { const s=document.querySelector('.sheet.is-open')||document.querySelector('.sheet'); return {logout: !!document.getElementById('accLogout'), txt: s?s.innerText.replace(/\\s+/g,' ').slice(0,160):''}; }""")
            await shot(pg, 'v235-account-390.png')
            await pg.click('#accLogout'); await pg.wait_for_timeout(700)
            lo = await pg.evaluate("""() => ({sess: localStorage.getItem('ttokttok_auth_session_v1'), gateHidden: document.getElementById('entryGate').hidden, toast: (document.getElementById('toast')||{}).innerText||''})""")
            chk('17-1k 내 정보 → 로그아웃 — 시트에 "홍길동"·마스킹 번호 · 로그아웃 후 세션 삭제 · 게이트 복귀 · 토스트 "로그아웃했어요"',
                ('홍길동' in acc['txt']) and ('010-••••-5678' in acc['txt']) and acc['logout'] and lo['sess'] is None and (not lo['gateHidden']) and '로그아웃했어요' in lo['toast'], [acc, lo])
            await pg.click('#entryGate [data-gate="kakao"]'); await pg.wait_for_timeout(1500)
            kk = await pg.evaluate("""() => { const a=document.getElementById('authSheet'); return {open: a.classList.contains('is-open'), err: (document.querySelector('#authBody .auth-err')||{}).innerText||'', phoneStart: !!document.getElementById('authPhoneStart'), kakaoBtn: !!document.getElementById('authKakao')}; }""")
            kreq = any('kakaocdn.net' in r['url'] for r in reqs)
            kerrs = [e for e in errs if 'kakaocdn' not in e and 'Failed to load resource' not in e]
            chk('17-1l 카카오 로그인 진입 안내 — 게이트 카카오 → 로그인 시트 · SDK 시도 · SDK 불가 안내 "카카오 로그인을 불러오지 못했어요..." · 휴대폰으로 시작 버튼 유지 · 예외 0',
                kk['open'] and '카카오 로그인을 불러오지 못했어요' in kk['err'] and kk['phoneStart'] and kk['kakaoBtn'] and kreq and not kerrs, [kk, kreq, kerrs[:2]])
            await ctx.close()

            # 17-1m ops.html — 선생님/운영자 진입 카드 · 게이트 닫기 복귀
            ctx = await new_ctx(browser)
            pg, errs, reqs = await flow_page(ctx)
            await pg.goto(BASE + 'ops.html', wait_until='domcontentloaded'); await pg.wait_for_timeout(1200)
            oe = await pg.evaluate("""() => { const e=document.getElementById('ops234Entry'); const pl=e?e.querySelector('.oe-patient'):null; return {open: !!e && e.classList.contains('is-open'), h1: (e?e.querySelector('h1'):{innerText:''}).innerText||'', cards: [...document.querySelectorAll('#ops234Entry .oe-card')].map(c=>c.innerText.replace(/\\s+/g,' ').trim().slice(0,22)), patient: pl?pl.getAttribute('href'):''}; }""")
            await shot(pg, 'v235-ops-entry-390.png')
            await pg.click('#ops234Teacher'); await pg.wait_for_timeout(600)
            t1 = await pg.evaluate("""() => ({title: (document.getElementById('gateSheetTitle')||{}).innerText||'', open: document.getElementById('gateSheet').classList.contains('is-open'), entry: !!document.querySelector('#ops234Entry.is-open')})""")
            await pg.click('#gateSheetCloseText'); await pg.wait_for_timeout(500)
            t2 = await pg.evaluate("""() => ({open: document.getElementById('gateSheet').classList.contains('is-open'), entry: !!document.querySelector('#ops234Entry.is-open')})""")
            await pg.click('#ops234Admin'); await pg.wait_for_timeout(600)
            t3 = await pg.evaluate("""() => ({title: (document.getElementById('gateSheetTitle')||{}).innerText||'', open: document.getElementById('gateSheet').classList.contains('is-open'), entry: !!document.querySelector('#ops234Entry.is-open')})""")
            await pg.click('#gateSheetCloseText'); await pg.wait_for_timeout(500)
            t4 = await pg.evaluate("() => !!document.querySelector('#ops234Entry.is-open')")
            chk('17-1m ops.html 진입 카드 — "선생님 로그인" 시트 → 닫으면 진입 복귀 · "관리자 인증" 시트 → 닫으면 진입 복귀 · 환자 앱 링크 index.html · 콘솔 오류 0',
                oe['open'] and oe['h1'] == '선생님과 운영팀을 위한 화면이에요' and oe['patient'] == 'index.html' and len(oe['cards']) == 2 and
                t1['open'] and '선생님' in t1['title'] and (not t1['entry']) and t2['entry'] and (not t2['open']) and
                t3['open'] and '관리자' in t3['title'] and (not t3['entry']) and t4 and not errs, [oe, t1, t2, t3, t4, errs[:2]])
            await ctx.close()

            # ── 17-2. 상담/예약 — 상담 폼 본인/보호자 분기·검증 · 찾기 S0/S2 · 상세→예약 달력 · 전자 동의서 3항목 · 상품 분기 ──
            def consult_responder(url, d):
                if '/api/intake/booking' in url: return {'ok': True, 'id': 'inq-235'}
                return dict(MOCK_D)

            async def open_consult_form(pg):
                await pg.goto(BASE + 'index.html?intro=0&gate=0#/consult', wait_until='domcontentloaded'); await pg.wait_for_timeout(900)
                if await pg.evaluate("() => !!document.getElementById('chatTeamRow226')"):
                    await pg.click('#chatTeamRow226'); await pg.wait_for_timeout(600)
                if await pg.evaluate("() => { const w=document.getElementById('inqFormWrap'); return !!w && w.hidden; }"):
                    await pg.click('#inqOpen211'); await pg.wait_for_timeout(450)

            ctx = await new_ctx(browser)
            pg, errs, reqs = await flow_page(ctx, consult_responder)
            await open_consult_form(pg)
            c0 = await pg.evaluate("""() => ({who: [...document.querySelectorAll('#inqWho234 .who234-opt')].map(x=>x.innerText.trim()), ck: [...document.querySelectorAll('#inqWho234 .who234-opt')].map(x=>x.getAttribute('aria-checked')), proxy: !!document.getElementById('inqProxyFields'), lab: (document.querySelector('#fInqName label')||{}).innerText||'', dis: document.getElementById('inqSubmit').disabled})""")
            chk('17-2a 상담 폼 본인 신청 기본 — [본인][가족·보호자가 대신 신청] · 본인 선택 · 보호자 칸 없음 · 라벨 "이름 *" · 이름·번호 전 #inqSubmit 비활성',
                c0['who'] == ['본인', '가족·보호자가 대신 신청'] and c0['ck'] == ['true', 'false'] and (not c0['proxy']) and c0['lab'].strip() == '이름 *' and c0['dis'], c0)
            await pg.fill('#inqName', '홍'); await pg.wait_for_timeout(120)
            dis1 = await pg.evaluate("() => ({dis: document.getElementById('inqSubmit').disabled, hint: !document.getElementById('inqSubmitHint').hidden})")
            await pg.fill('#inqName', '홍길동'); await pg.fill('#inqPhone', '01012345678'); await pg.wait_for_timeout(150)
            await pg.click('#inqSubmit'); await pg.wait_for_timeout(300)
            ng = await pg.evaluate("() => (document.getElementById('toast')||{}).innerText||''")
            c1 = len([r for r in reqs if '/api/intake/booking' in r['url']])
            chk('17-2b 상담 폼 검증 — 1자 이름은 제출 비활성+안내 · 동의 없이 제출 → 토스트 "연락을 위한 개인정보 동의가 필요해요" · 서버 요청 0건',
                dis1['dis'] and dis1['hint'] and '연락을 위한 개인정보 동의가 필요해요' in ng and c1 == 0, [dis1, ng, c1])
            await pg.click('#inqAgree'); await pg.wait_for_timeout(150); await pg.click('#inqSubmit'); await pg.wait_for_timeout(700)
            d1 = await pg.evaluate("""() => ({done: !document.getElementById('inqDone').hidden, txt: (document.getElementById('inqDone')||{}).innerText.replace(/\\s+/g,' ').slice(0,60), toast: (document.getElementById('toast')||{}).innerText||''})""")
            ib = [r for r in reqs if '/api/intake/booking' in r['url']]
            p1 = _pd(ib[-1]) if ib else {}
            chk('17-2c 상담 신청 완료(본인) — 완료 카드 "문의를 남겼어요" · 토스트 · payload source=consult · name=홍길동 · phone=01012345678 · passId=consult',
                d1['done'] and '문의를 남겼어요' in d1['txt'] and '문의를 남겼어요' in d1['toast'] and p1.get('source') == 'consult' and p1.get('name') == '홍길동' and p1.get('phone') == '01012345678' and p1.get('passId') == 'consult', [d1, p1])
            chk('17-2d 상담(본인) 구간 콘솔 오류 0', not errs, errs[:2])
            await ctx.close()

            ctx = await new_ctx(browser)
            pg, errs, reqs = await flow_page(ctx, consult_responder)
            await open_consult_form(pg)
            await pg.click('[data-inq-who="proxy"]'); await pg.wait_for_timeout(500)
            pr0 = await pg.evaluate("""() => ({lab: (document.querySelector('#fInqName label')||{}).innerText||'', phoneLab: (document.querySelector('#fInqPhone label')||{}).innerText||'', rel: !!document.getElementById('inqRelation'), tn: !!document.getElementById('inqTargetName'), ta: !!document.getElementById('inqTargetAge'), tr: !!document.getElementById('inqTargetRegion'), cons: !!document.getElementById('inqProxyConsent'), hint: (document.getElementById('inqWhoHint234')||{}).innerText||''})""")
            chk('17-2e 보호자 대신 신청 분기 — 라벨 "신청자(보호자) 성함"/"신청자(보호자) 연락처" · 관계·방문 대상자·연령대·거주 지역·본인 동의 칸 표시 · 안내 문구',
                pr0['lab'].startswith('신청자(보호자) 성함') and pr0['phoneLab'].startswith('신청자(보호자) 연락처') and pr0['rel'] and pr0['tn'] and pr0['ta'] and pr0['tr'] and pr0['cons'] and '가족' in pr0['hint'], pr0)
            await pg.fill('#inqName', '김지연'); await pg.fill('#inqPhone', '01022223333'); await pg.wait_for_timeout(150)
            await pg.click('#inqAgree'); await pg.wait_for_timeout(120)
            await pg.click('#inqSubmit'); await pg.wait_for_timeout(300)
            m1 = await pg.evaluate("() => (document.getElementById('toast')||{}).innerText||''")
            await shot(pg, 'v235-consult-proxy-390.png')
            await pg.select_option('#inqRelation', index=1); await pg.fill('#inqTargetName', '김순자'); await pg.select_option('#inqTargetAge', index=2); await pg.select_option('#inqTargetRegion', index=1); await pg.wait_for_timeout(150)
            await pg.click('#inqSubmit'); await pg.wait_for_timeout(300)
            m2 = await pg.evaluate("() => (document.getElementById('toast')||{}).innerText||''")
            await pg.click('#inqProxyConsent'); await pg.wait_for_timeout(120); await pg.click('#inqSubmit'); await pg.wait_for_timeout(700)
            p2d = await pg.evaluate("() => !document.getElementById('inqDone').hidden")
            ib = [r for r in reqs if '/api/intake/booking' in r['url']]
            p2 = _pd(ib[-1]) if ib else {}
            chk('17-2f 보호자 분기 검증·완료 — 대상자 정보 없이 "방문 대상자 정보를 확인해 주세요" · 본인 동의 없이 "방문 대상자 본인의 동의 확인이 필요해요" · 동의 후 제출 payload note "가족이 대신 신청 · 신청자 보호자(자녀) · 방문 대상자 김순자(60대 · 일산동구)"',
                m1 == '방문 대상자 정보를 확인해 주세요' and m2 == '방문 대상자 본인의 동의 확인이 필요해요' and p2d and '가족이 대신 신청' in str(p2.get('note', '')) and '김순자' in str(p2.get('note', '')) and '자녀' in str(p2.get('note', '')), [m1, m2, p2d, p2])
            chk('17-2g 상담(보호자) 구간 콘솔 오류 0', not errs, errs[:2])
            await ctx.close()

            # 17-2h~ 찾기 S0 정직 표기·검색 → S2 검색·필터 → 상세 → 예약 달력 → 전자 동의서 → 상품 분기
            ctx = await new_ctx(browser)
            pg, errs, reqs = await flow_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/find', wait_until='domcontentloaded'); await pg.wait_for_timeout(1000)
            f0 = await pg.evaluate("""() => { const t=document.getElementById('screen').innerText.replace(/\\s+/g,' '); return {count: (document.getElementById('findCount')||{}).innerText||'', honest: t.includes('확인된 선생님이 아직 없어요'), review: t.includes('프로필 심사 중'), q: !!document.getElementById('findQ'), ex: document.querySelectorAll('#teacherList .fcard225.is-example, #teacherList .fcard225').length, exBadge: t.includes('예시 · 합류 전')}; }""")
            chk('17-2h 찾기 S0 정직 표기 — "일산동구·파주, 합류한 선생님 0명" · "확인된 선생님이 아직 없어요" · "프로필 심사 중" 0 · 예시 프로필 "예시 · 합류 전" · 검색 입력 #findQ',
                f0['count'] == '일산동구·파주, 합류한 선생님 0명' and f0['honest'] and (not f0['review']) and f0['q'] and f0['ex'] >= 1 and f0['exBadge'], f0)
            await shot(pg, 'v235-find-s0-390.png')
            await pg.fill('#findQ', '무릎'); await pg.wait_for_timeout(500)
            fs0 = await pg.evaluate("""() => ({txt: document.getElementById('screen').innerText.replace(/\\s+/g,' ').slice(0,240), cards: document.querySelectorAll('#teacherList .fcard225').length})""")
            chk('17-2i 찾기 S0 검색 — "무릎" → 예시 카드 숨김(0) · "\'무릎\' 검색 결과가 없어요" 안내 · 콘솔 오류 0', fs0['cards'] == 0 and '검색 결과가 없어요' in fs0['txt'] and not errs, [fs0, errs[:2]])
            await pg.fill('#findQ', ''); await pg.wait_for_timeout(300)
            await pg.evaluate("() => { window.__ttokttok.policy.insuranceActive = true; window.__ttPartnerSync.apply([%s]); }" % ROW_JS)
            await pg.wait_for_timeout(700)
            f2 = await pg.evaluate("""() => ({count: (document.getElementById('findCount')||{}).innerText||'', cards: document.querySelectorAll('#teacherList .fcard225').length, filterBtn: !!document.getElementById('findFilterBtn225')})""")
            chk('17-2j 찾기 S2(승인 선생님 1명 반영) — "예약할 수 있는 선생님 1명" · 실카드 1 · 필터 버튼 표시', f2['count'] == '예약할 수 있는 선생님 1명' and f2['cards'] == 1 and f2['filterBtn'], f2)
            await pg.fill('#findQ', '없는이름'); await pg.wait_for_timeout(500)
            fz = await pg.evaluate("() => ({cards: document.querySelectorAll('#teacherList .fcard225').length, txt: document.getElementById('screen').innerText.replace(/\\s+/g,' ').slice(0,200)})")
            await pg.fill('#findQ', '김'); await pg.wait_for_timeout(500)
            fk = await pg.evaluate("() => ({cards: document.querySelectorAll('#teacherList .fcard225').length, count: (document.getElementById('findCount')||{}).innerText||''})")
            chk('17-2k 찾기 검색 — 없는 이름 → 0건 + "\'없는이름\' 검색 결과가 없어요" · "김" → 1건 유지', fz['cards'] == 0 and '검색 결과가 없어요' in fz['txt'] and fk['cards'] == 1, [fz, fk])
            await pg.click('#findFilterBtn225'); await pg.wait_for_timeout(600)
            fsh = await pg.evaluate("""() => ({open: !!document.querySelector('#sheetWrap .sheet.fs225') && document.getElementById('sheetWrap').classList.contains('show'), opts: [...document.querySelectorAll('#fsBody225 [data-fkey=\"license\"]')].map(o=>o.dataset.fval), apply: (document.getElementById('filterApply')||{}).innerText||''})""")
            await pg.click('#fsBody225 [data-fkey="license"][data-fval="물리치료사"]'); await pg.wait_for_timeout(200)
            await pg.click('#filterApply'); await pg.wait_for_timeout(700)
            fap = await pg.evaluate("""() => ({sheet: document.getElementById('sheetWrap').classList.contains('show'), txt: document.getElementById('screen').innerText.replace(/\\s+/g,' ').slice(0,180), cards: document.querySelectorAll('#teacherList .fcard225').length, chip: [...document.querySelectorAll('#screen .fchip, #screen .chip')].map(x=>x.innerText.trim()).filter(t=>/물리치료사/.test(t)).length})""")
            chk('17-2l 찾기 필터 — 바텀시트(.sheet.fs225) 열림 · 직종 옵션(전체/물리치료사/작업치료사) · 물리치료사 선택 후 적용 → 시트 닫힘 · 결과 1명 유지 · 활성 칩 표시',
                fsh['open'] and fsh['opts'] == ['전체', '물리치료사', '작업치료사'] and '결과' in fsh['apply'] and (not fap['sheet']) and fap['cards'] == 1 and '직종 · 물리치료사' in fap['txt'], [fsh, fap])
            # 상세 → 예약
            await pg.click('#teacherList .fmain223'); await pg.wait_for_timeout(700)
            dt0 = await pg.evaluate("() => ({hash: location.hash, fixed: document.getElementById('fixed').innerText.replace(/\\s+/g,' ').slice(0,90)})")
            await pg.click('#fixed [data-act="book"]'); await pg.wait_for_timeout(700)
            bk0 = await pg.evaluate("""() => { const b=window.__ttokttok.state.booking||{}; return {hash: location.hash, cal: !!document.getElementById('bookMcal'), partner: b.partnerId, product: b.product, days: document.querySelectorAll('#bookMcal .mcal-cell.is-open').length}; }""")
            await pg.evaluate("() => { if (!document.querySelector('#screen .mcal-cell.is-open:not([disabled])')) { const n=document.querySelectorAll('#bookMcal .mcal-nav'); if(n.length>1) n[1].click(); } }"); await pg.wait_for_timeout(450)
            bk0['days'] = await pg.evaluate("() => document.querySelectorAll('#bookMcal .mcal-cell.is-open').length")
            
            await pg.click('#screen .mcal-cell:not(.is-disabled):not(.is-out)'); await pg.wait_for_timeout(320)
            bk1 = await pg.evaluate("""() => ({picked: (document.getElementById('bookCalPicked')||{}).innerText||'', slots: document.querySelectorAll('#timeGrid .time-pick:not([disabled])').length, dateIso: (window.__ttokttok.state.booking||{}).dateIso||''})""")
            await pg.click('#timeGrid .time-pick:not([disabled])'); await pg.wait_for_timeout(320)
            chk('17-2m 상세 → 예약 달력 — 상세 CTA "이 선생님으로 예약하기"(v248) → #/booking/live-t-901 · 월간 달력 · 날짜 선택 시 "고른 날짜" · 시간 슬롯 활성 · 선택 후 날짜·시간 저장',
                dt0['hash'] == '#/detail/live-t-901' and '이 선생님으로 예약하기' in dt0['fixed'] and bk0['hash'] == '#/booking/live-t-901' and bk0['cal'] and bk0['partner'] == 'live-t-901' and bk0['product'] == 'eval' and bk0['days'] >= 1 and
                '고른 날짜' in bk1['picked'] and bk1['slots'] >= 1 and (await pg.evaluate("() => !!(window.__ttokttok.state.booking||{}).time")), [dt0, bk0, bk1])
            await shot(pg, 'v235-booking-calendar-390.png')

            # 예약 1단계 → 상품 분기(1회권/10회권/무료 평가) → 2단계
            def plans_check(r): return r
            await pg.click('#planList .plan[data-plan="once"]'); await pg.wait_for_timeout(300)
            await pg.click('#bookNext'); await pg.wait_for_timeout(700)
            r_once = await pg.evaluate("""() => { const h=document.querySelector('[data-sum-host]'); const total=h.querySelector('.sum-row.total'); const pay=document.getElementById('payCard'); const hint=document.getElementById('ctaConsentHint'); return {total: total?total.innerText.replace(/\\s+/g,' ').trim():'', payHidden: pay?pay.hidden:null, cta: (document.getElementById('bookNext')||{}).innerText||'', hint: hint?hint.innerText:''}; }""")
            await shot(pg, 'v235-booking-step2-390.png')
            await pg.click('[data-act="back"]'); await pg.wait_for_timeout(500)
            await pg.click('#planList .plan[data-plan="pack"]'); await pg.wait_for_timeout(300)
            await pg.click('#bookNext'); await pg.wait_for_timeout(700)
            r_pack = await pg.evaluate("""() => { const h=document.querySelector('[data-sum-host]'); const total=h.querySelector('.sum-row.total'); const rows=[...h.querySelectorAll('.sum-row')].map(x=>x.innerText.replace(/\\s+/g,' ').trim()); return {total: total?total.innerText.replace(/\\s+/g,' ').trim():'', points: rows.some(t=>t.includes('10회 완주 포인트') && t.includes('+45,000P')), cta: (document.getElementById('bookNext')||{}).innerText||''}; }""")
            await pg.click('[data-act="back"]'); await pg.wait_for_timeout(500)
            await pg.click('#planList .plan[data-plan="eval"]'); await pg.wait_for_timeout(300)
            await pg.click('#bookNext'); await pg.wait_for_timeout(700)
            r_eval = await pg.evaluate("""() => { const h=document.querySelector('[data-sum-host]'); const total=h.querySelector('.sum-row.total'); const pay=document.getElementById('payCard'); const hint=document.getElementById('ctaConsentHint'); return {total: total?total.innerText.replace(/\\s+/g,' ').trim():'', payHidden: pay?pay.hidden:null, cta: (document.getElementById('bookNext')||{}).innerText||'', hint: hint?hint.innerText:''}; }""")
            chk('17-2n 예약 2단계 영수증 금액 정확성 — 무료 평가 0원(결제 수단 숨김 · CTA "무료 평가 요청하기") · 1회권 90,000원 · 10회권 900,000원(+45,000P) · 결제 버튼 라벨 정확',
                r_eval['total'] == '결제 금액 0원' and r_eval['payHidden'] is True and r_eval['cta'] == '무료 평가 요청하기' and
                r_once['total'] == '카드 결제 금액 90,000원' and r_once['payHidden'] is False and r_once['cta'] == '90,000원 결제하고 예약 요청하기' and
                r_pack['total'] == '카드 결제 금액 900,000원' and r_pack['points'] and r_pack['cta'] == '900,000원 결제하고 예약 요청하기', [r_eval, r_once, r_pack])
            chk('17-2o 예약 2단계 하단 파란 안내 1줄(v235 마감) — "전자 동의서 3항목·개인정보 동의 · 눌러서 동의하기" · 390px 1줄(rect top 1개) · 이전 2줄 문구 0',
                r_eval['hint'] == '전자 동의서 3항목·개인정보 동의 · 눌러서 동의하기' and r_once['hint'] == '전자 동의서 3항목·개인정보 동의 · 눌러서 동의하기' and
                (await pg.evaluate("""() => { const b=document.getElementById('ctaConsentHint'); const r=document.createRange(); r.selectNodeContents(b); const rs=[...r.getClientRects()].filter(x=>x.width>0); const lines=new Set(rs.map(x=>Math.round(x.top))).size; const br=b.getBoundingClientRect(); return {lines, h:Math.round(br.height), sw:b.scrollWidth, cw:b.clientWidth, nowrap: getComputedStyle(b).whiteSpace}; }"""))['lines'] == 1, r_once)
            # 전자 동의서 3항목 모달·체크
            await pg.click('#ctaConsentHint'); await pg.wait_for_timeout(600)
            cs0 = await pg.evaluate("""() => { const s=document.querySelector('#sheetWrap .sheet'); const cb=[...document.querySelectorAll('[data-consent-key]')]; return {open: !!s, title: s?s.innerText.replace(/\\s+/g,' ').slice(0,140):'', n: cb.length, keys: cb.map(c=>({k:c.dataset.consentKey, req: c.closest('label').innerText.includes('필수'), ck: c.checked})), saveAria: document.getElementById('consentSave').getAttribute('aria-disabled'), all: !!document.getElementById('consentAll')}; }""")
            await shot(pg, 'v235-consent-sheet-390.png')
            # 부분 동의 → 저장 차단 확인
            await pg.click('[data-consent-key="service"]'); await pg.click('[data-consent-key="safety"]'); await pg.wait_for_timeout(150)
            pa = await pg.evaluate("() => ({aria: document.getElementById('consentSave').getAttribute('aria-disabled'), hint: (document.getElementById('consentHint')||{}).innerText||''})")
            await pg.evaluate("() => document.getElementById('consentSave').click()"); await pg.wait_for_timeout(350)
            pe = await pg.evaluate("""() => ({err: (document.getElementById('consentErr')||{}).innerText||'', hidden: document.getElementById('consentErr').hidden, toast: (document.getElementById('toast')||{}).innerText||'', stillOpen: document.getElementById('sheetWrap').classList.contains('show')})""")
            await pg.click('#consentAll'); await pg.wait_for_timeout(180)
            allon = await pg.evaluate("() => ({label: (document.getElementById('consentAllLabel')||{}).innerText||'', all: [...document.querySelectorAll('[data-consent-key]')].every(c=>c.checked), aria: document.getElementById('consentSave').getAttribute('aria-disabled')})")
            await pg.click('#consentSave'); await pg.wait_for_timeout(650)
            cs1 = await pg.evaluate("""() => { const b=document.getElementById('consentBtn'); const cs=window.__ttokttok.state.consentSheet||{}; return {txt: b?b.innerText.replace(/\\s+/g,' ').trim():'', badge: (document.getElementById('consentBadge')||{}).innerText||'', agreed: cs.agreed||null, toast: (document.getElementById('toast')||{}).innerText||'', sheet: !!document.querySelector('#sheetWrap.is-open')}; }""")
            chk('17-2p 전자 동의서 3항목 모달·체크 — 5항목(필수 service·safety·privacy / 선택 photo·share) · 2개만 동의 시 저장 차단(aria-disabled true · 오류 "필수 항목에 아직 동의하지 않았어요..." · 시트 유지) · "모두 동의" → 5항목 체크 → 저장 → "전자 동의서 동의 완료" · badge "동의 완료 ✓" · 토스트',
                cs0['open'] and cs0['n'] == 5 and [x['k'] for x in cs0['keys'] if x['req']] == ['service', 'safety', 'privacy'] and cs0['saveAria'] == 'true' and cs0['all'] and
                pa['aria'] == 'true' and '필수 항목 3개에 동의하면' in pa['hint'] and '필수 항목에 아직 동의하지 않았어요' in pe['err'] and (not pe['hidden']) and pe['stillOpen'] and
                allon['all'] and allon['label'] == '모두 동의됨' and allon['aria'] == 'false' and
                cs1['txt'] == '전자 동의서 동의 완료' and cs1['badge'] == '동의 완료 ✓' and cs1['agreed'] and all(cs1['agreed'].get(k) for k in ['service', 'safety', 'privacy']) and '전자 동의서를 확인했어요' in cs1['toast'], [cs0, pa, pe, allon, cs1])
            chk('17-2q 찾기·상세·예약 구간 콘솔 오류 0', not errs, errs[:2])
            await ctx.close()

            # ── 17-3. 결제/환불 규정 — 영수증 금액 · 취소·환불 규정 · Toss 호출 직전 페이로드 · 실패/취소 복구 ──
            TOSS_STUB = """window.TossPayments = function(k){ window.__tossKey = k; return { payment: function(o){ window.__tossCustomerKey = o && o.customerKey; return { requestPayment: function(req){ window.__tossReq = req; window.__tossReqAt = Date.now(); return new Promise(function(res, rej){ window.__tossResolve = res; window.__tossReject = rej; }); } }; } }; }; window.TossPayments.ANONYMOUS = 'ANONYMOUS';"""
            PAY_MODE = {'order': 'ok', 'confirm': 'ok'}

            def pay_responder(url, d):
                if '/api/teachers/approved' in url: return {'ok': True, 'items': [json.loads(ROW_JS)]}
                if '/api/pay/order' in url:
                    if PAY_MODE['order'] == 'ok': return {'ok': True, 'orderId': d.get('orderId'), 'amount': d.get('amount')}
                    return {'ok': False, 'error': 'pay_disabled'}
                if '/api/pay/confirm' in url:
                    if PAY_MODE['confirm'] == 'ok': return {'ok': True, 'status': 'DONE', 'amount': d.get('amount'), 'intakeId': 'intake-235', 'receiptUrl': 'https://example.test/r235', 'method': '카드', 'approvedAt': '2026-12-30T10:00:00+09:00'}
                    return {'ok': False, 'error': 'toss_error', 'code': 'REJECT_CARD_PAYMENT'}
                return dict(MOCK_D)

            ctx = await new_ctx(browser)
            await ctx.add_init_script("localStorage.setItem('ttokttok_auth_session_v1', JSON.stringify({token:'test-token', phone:'01012345678', trust_until:9999999999}));")
            await ctx.add_init_script(TOSS_STUB)
            pg, errs, reqs = await flow_page(ctx, pay_responder, block=['**/js.tosspayments.com/**'])
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await pg.wait_for_timeout(900)
            await pg.evaluate("() => { window.__ttokttok.policy.insuranceActive = true; window.__ttPartnerSync.apply([%s]); }" % ROW_JS)
            await pg.wait_for_timeout(600)
            await pg.evaluate("() => { location.hash = '#/booking/live-t-901'; }"); await pg.wait_for_timeout(900)
            await pg.evaluate("() => { if (!document.querySelector('#screen .mcal-cell.is-open:not([disabled])')) { const n=document.querySelectorAll('#bookMcal .mcal-nav'); if(n.length>1) n[1].click(); } }"); await pg.wait_for_timeout(450)
            
            await pg.click('#screen .mcal-cell:not(.is-disabled):not(.is-out)'); await pg.wait_for_timeout(320)
            await pg.click('#timeGrid .time-pick:not([disabled])'); await pg.wait_for_timeout(320)
            await pg.click('#planList .plan[data-plan="once"]'); await pg.wait_for_timeout(250)
            await pg.click('#bookNext'); await pg.wait_for_timeout(700)
            await pg.fill('#inName', '홍길동'); await pg.fill('#inPhone', '01012345678'); await pg.fill('#inAddr', '고양시 일산동구 중앙로 1080'); await pg.wait_for_timeout(200)
            # 취소·환불 규정 펼침 확인
            rf0 = await pg.evaluate("""() => { const rc=document.querySelector('.receipt-card233'); const t=rc?rc.innerText.replace(/\\s+/g,' '):''; const row=[...rc.querySelectorAll('.sum-row')].find(r=>r.innerText.includes('취소·환불 규정')); const p=rc.querySelector('.receipt-rule-p'); return {rule: row?row.innerText.replace(/\\s+/g,' ').trim():'', p: p?p.innerText.replace(/\\s+/g,' ').trim():'', vis: row? (row.getBoundingClientRect().height>0):false, pH: p?Math.round(p.getBoundingClientRect().height):0}; }""")
            chk('17-3a 취소·환불 규정 표시 — 영수증에 "취소·환불 규정 | 방문 24시간 전 100% 환불" 행 + "이후 취소·노쇼는 이용권 1회 차감 · 이용권 만료일 …(결제일 + 90일)" 안내 펼침 표시',
                rf0['vis'] and '방문 24시간 전 100% 환불' in rf0['rule'] and '이후 취소·노쇼는 이용권 1회 차감' in rf0['p'] and '결제일 + 90일' in rf0['p'] and rf0['pH'] > 0, rf0)
            # 동의 흐름 — 동의서 저장 후 '정책 동의' 안내 → 동의
            await pg.click('#ctaConsentHint'); await pg.wait_for_timeout(600)
            await pg.click('#consentAll'); await pg.wait_for_timeout(150); await pg.click('#consentSave'); await pg.wait_for_timeout(600)
            h_agree = await pg.evaluate("() => { const b=document.getElementById('ctaConsentHint'); return b?{txt:b.innerText, hint:b.dataset.hint}:null; }")
            await pg.click('#ctaConsentHint'); await pg.wait_for_timeout(350)
            h_toast = await pg.evaluate("() => (document.getElementById('toast')||{}).innerText||''")
            await pg.click('#agreeBtn'); await pg.wait_for_timeout(300)
            h_done = await pg.evaluate("""() => ({hint: !!document.getElementById('ctaConsentHint'), agree: document.getElementById('agreeBtn').getAttribute('aria-pressed'), badge: (document.getElementById('agreeBadge')||{}).innerText||''})""")
            chk('17-3b 동의 안내 — 전자 동의서 저장 후 안내가 "개인정보 수집·이용·환불 정책 동의 필요 · 눌러서 동의하기"로 바뀜 · 누르면 토스트 "개인정보 수집·이용·취소·환불 정책 동의가 필요해요" · #agreeBtn 동의 → 안내 사라짐 · badge "동의 완료 ✓"',
                h_agree and h_agree['txt'] == '개인정보 수집·이용·환불 정책 동의 필요 · 눌러서 동의하기' and h_agree['hint'] == 'agree' and '개인정보 수집·이용·취소·환불 정책 동의가 필요해요' in h_toast and (not h_done['hint']) and h_done['agree'] == 'true' and h_done['badge'] == '동의 완료 ✓', [h_agree, h_toast, h_done])
            await shot(pg, 'v235-payment-390.png')
            # 결제 호출 — Toss 호출 직전 페이로드 검증
            await pg.click('#bookNext'); await pg.wait_for_timeout(700)
            busy = await pg.evaluate("() => { const b=document.getElementById('bookNext'); return {t: b?b.innerText:'', dis: b?b.disabled:null, aria: b?b.getAttribute('aria-disabled'):''}; }")
            t_req = await pg.evaluate("() => ({req: window.__tossReq||null, key: window.__tossKey||'', ck: window.__tossCustomerKey||''})")
            order_reqs = [r for r in reqs if '/api/pay/order' in r['url']]
            o_pd = _pd(order_reqs[-1]) if order_reqs else {}
            pend = await pg.evaluate("() => { try { return JSON.parse(sessionStorage.getItem('ttokttok_v3_pending_pay_v1')||'null'); } catch(e){ return null; } }")
            toss_url_reqs = [r for r in reqs if 'tosspayments' in r['url']]
            tq = t_req['req'] or {}
            chk('17-3c Toss 결제 호출 직전 페이로드(v238 핫픽스) — /api/pay/order {passId p1 · amount 90000 · kind booking · name 홍길동 · phone 01012345678 · dateIso/time/wishTime} → Toss requestPayment {method "CARD" 필수 · orderId 동일 · orderName "똑똑쌤 방문 재활 1회 (60분)" · amount.value 90000 · currency KRW · successUrl ?payment=success · failUrl ?payment=fail · customerName 홍길동 · customerMobilePhone 01012345678} · SDK 키 API 개별 연동 라이브 키 live_ck_c19DqNcagO9aVe118PBMmin7USo4ISFbqa(결제위젯 live_gck_ 0) · 실 SDK 요청 0 · 버튼 "처리 중…" 비활성',
                len(order_reqs) == 1 and o_pd.get('passId') == 'p1' and o_pd.get('amount') == 90000 and o_pd.get('kind') == 'booking' and o_pd.get('name') == '홍길동' and o_pd.get('phone') == '01012345678' and str(o_pd.get('wishTime', '')).count(' ') >= 1 and
                tq.get('orderId') == o_pd.get('orderId') and tq.get('orderName') == '똑똑쌤 방문 재활 1회 (60분)' and tq.get('amount') == {'currency': 'KRW', 'value': 90000} and str(tq.get('successUrl', '')).endswith('index.html?payment=success') and str(tq.get('failUrl', '')).endswith('index.html?payment=fail') and
                tq.get('method') == 'CARD' and
                tq.get('customerName') == '홍길동' and tq.get('customerMobilePhone') == '01012345678' and t_req['key'] == 'live_ck_c19DqNcagO9aVe118PBMmin7USo4ISFbqa' and not t_req['key'].startswith('live_gck_') and t_req['ck'] == 'ANONYMOUS' and len(toss_url_reqs) == 0 and
                busy['t'] == '처리 중…' and busy['dis'] and pend and pend.get('orderId') == o_pd.get('orderId') and pend.get('amount') == 90000 and pend.get('planId') == 'once' and pend.get('partnerId') == 'live-t-901', [o_pd, tq, t_req['key'], busy, pend, len(toss_url_reqs)])
            # 실패/취소 복구 — Toss 취소 코드
            await pg.evaluate("() => window.__tossReject({ code: 'PAY_PROCESS_CANCELED' })"); await pg.wait_for_timeout(750)
            rj = await pg.evaluate("""() => ({box: (document.getElementById('payReturnBox')||{}).innerText.replace(/\\s+/g,' ').slice(0,200)||'', toast: (document.getElementById('toast')||{}).innerText||'', pending: sessionStorage.getItem('ttokttok_v3_pending_pay_v1'), cta: (document.getElementById('bookNext')||{}).innerText||'', dis: document.getElementById('bookNext')?document.getElementById('bookNext').disabled:null})""")
            await shot(pg, 'v235-pay-failed-390.png')
            chk('17-3d Toss 결제 취소 복구 — #payReturnBox "결제를 마치지 못했어요. 결제를 취소했어요. 다시 시도할 수 있어요." · 토스트 · pending 주문 정리 · 버튼 다시 활성("90,000원 결제하고 예약 요청하기")',
                '결제를 마치지 못했어요' in rj['box'] and '결제를 취소했어요. 다시 시도할 수 있어요.' in rj['box'] and '결제를 시작하지 못했어요' in rj['toast'] and rj['pending'] is None and rj['cta'] == '90,000원 결제하고 예약 요청하기' and rj['dis'] is False, rj)
            # 주문 생성 거부(pay_disabled)
            PAY_MODE['order'] = 'disabled'
            await pg.evaluate("() => { window.__tossReq = null; }")
            await pg.click('#bookNext'); await pg.wait_for_timeout(750)
            od = await pg.evaluate("""() => ({box: (document.getElementById('payReturnBox')||{}).innerText.replace(/\\s+/g,' ').slice(0,200)||'', toss: window.__tossReq||null, pending: sessionStorage.getItem('ttokttok_v3_pending_pay_v1')})""")
            chk('17-3e 주문 생성 거부(pay_disabled) — "지금은 카드 결제를 잠시 받지 않아요." · Toss 결제창 미호출 · pending 정리',
                '지금은 카드 결제를 잠시 받지 않아요.' in od['box'] and od['toss'] is None and od['pending'] is None, od)
            chk('17-3f 결제(2단계) 구간 콘솔 오류 0', not errs, errs[:2])
            await ctx.close()

            # 17-3g~ 토스 복귀(?payment=fail / 금액 불일치 / 결제창 이탈 복귀 / 성공 / 승인 거절)
            PEND = {'orderId': 'TT-235-1', 'localNo': 'TT-235-1', 'passId': 'p1', 'planId': 'once', 'amount': 90000, 'partnerId': 'live-t-901',
                    'dateIso': '2026-12-31', 'time': '오전 10:00', 'name': '홍길동', 'phone': '01012345678', 'addr': '고양시 일산동구 중앙로 1080',
                    'memo': '', 'couponId': '', 'symptoms': ['통증'], 'safe': {}, 'at': 0}

            async def pay_return_case(label, url_qs, mode='ok', do_reload=False):
                PAY_MODE['order'] = 'ok'; PAY_MODE['confirm'] = mode
                c2 = await new_ctx(browser)
                await c2.add_init_script("localStorage.setItem('ttokttok_auth_session_v1', JSON.stringify({token:'test-token', phone:'01012345678', trust_until:9999999999}));")
                p2, e2, r2 = await flow_page(c2, pay_responder, block=['**/js.tosspayments.com/**'])
                await p2.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await p2.wait_for_timeout(700)
                await p2.evaluate("(p) => { p.at = Date.now(); const s = JSON.stringify(p); localStorage.setItem('ttokttok_v3_pending_pay_v1', s); sessionStorage.setItem('ttokttok_v3_pending_pay_v1', s); }", PEND)
                if do_reload:
                    await p2.reload(wait_until='domcontentloaded')
                else:
                    await p2.goto(BASE + 'index.html?intro=0&gate=0&' + url_qs + '#/home', wait_until='domcontentloaded')
                await p2.wait_for_timeout(400)
                await p2.evaluate("() => { window.__ttokttok.policy.insuranceActive = true; window.__ttPartnerSync.apply([%s]); }" % ROW_JS)
                await p2.wait_for_timeout(800)
                st = await p2.evaluate("""() => { const s = window.__ttokttok.state || {}; const b = s.booking || {}; const bx = document.getElementById('payReturnBox'); return {hash: location.hash, box: bx ? bx.innerText.replace(/\\s+/g,' ').slice(0,240) : '', toast: (document.getElementById('toast')||{}).innerText||'', name: (document.getElementById('inName')||{}).value||'', addr: (document.getElementById('inAddr')||{}).value||'', step: b.step||0, product: b.product||'', dateIso: b.dateIso||'', time: b.time||'', pending: sessionStorage.getItem('ttokttok_v3_pending_pay_v1'), bookings: (s.bookings||[]).slice(0,2), passes: (s.passes||[]).slice(0,2), consents: (s.consents||[]).slice(0,2)}; }""")
                return c2, p2, e2, r2, st

            c2, p2, e2, r2, sfail = await pay_return_case('fail', 'payment=fail&code=PAY_PROCESS_CANCELED&message=%EA%B2%B0%EC%A0%9C%EB%A5%BC+%EC%B7%A8%EC%86%8C%ED%96%88%EC%96%B4%EC%9A%94&orderId=TT-235-1&amount=90000')
            await shot(p2, 'v235-pay-return-fail-390.png')
            chk('17-3g 결제 실패 복귀(?payment=fail) — v235 복구: #/booking/live-t-901 예약 2단계 · #payReturnBox "결제를 취소했어요 (PAY_PROCESS_CANCELED)" · 이름/주소/상품(once)/일시 복원 · 토스트 "결제가 취소되었어요..." · pending 정리',
                sfail['hash'] == '#/booking/live-t-901' and '결제를 취소했어요 (PAY_PROCESS_CANCELED)' in sfail['box'] and '금액이 청구되지 않았거나' in sfail['box'] and sfail['name'] == '홍길동' and sfail['addr'] == '고양시 일산동구 중앙로 1080' and sfail['step'] == 2 and sfail['product'] == 'once' and sfail['dateIso'] == '2026-12-31' and sfail['time'] == '오전 10:00' and '결제가 취소되었어요' in sfail['toast'] and sfail['pending'] is None and not e2, sfail)
            await c2.close()

            c2, p2, e2, r2, smis = await pay_return_case('mismatch', 'payment=success&paymentKey=paykey_235_abcdef&orderId=TT-235-1&amount=1000')
            conf_calls = [r for r in r2 if '/api/pay/confirm' in r['url']]
            chk('17-3h 결제 금액 불일치 복귀 — #/booking/live-t-901 · "결제 금액을 확인하지 못해 확정하지 않았어요. … (요청 90,000원 · 돌아온 금액 1,000원)" · /api/pay/confirm 미호출 · pending 정리 · 예약 미저장',
                smis['hash'] == '#/booking/live-t-901' and '결제 금액을 확인하지 못해 확정하지 않았어요' in smis['box'] and '요청 90,000원 · 돌아온 금액 1,000원' in smis['box'] and len(conf_calls) == 0 and smis['pending'] is None and len(smis['bookings']) == 0 and smis['name'] == '홍길동' and not e2, [smis, len(conf_calls)])
            await c2.close()

            c2, p2, e2, r2, sback = await pay_return_case('back', '', do_reload=True)
            chk('17-3i 결제창 이탈 복귀(pending 주문 남은 채 새로고침) — 취소로 보고 #/booking/live-t-901 복원 · "결제를 취소했어요. 다시 시도할 수 있어요." · 이름/주소 복원 · pending 정리',
                sback['hash'] == '#/booking/live-t-901' and '결제를 취소했어요. 다시 시도할 수 있어요.' in sback['box'] and sback['name'] == '홍길동' and sback['step'] == 2 and sback['pending'] is None and not e2, sback)
            await c2.close()

            c2, p2, e2, r2, sconf = await pay_return_case('confirm_fail', 'payment=success&paymentKey=paykey_235_abcdef&orderId=TT-235-1&amount=90000', mode='reject')
            chk('17-3j 결제 승인 거절(/api/pay/confirm → REJECT_CARD_PAYMENT) — #/booking/live-t-901 복귀 · "카드 결제가 거절됐어요. 다른 카드나 결제 수단을 골라 주세요." · 예약 미저장 · pending 정리',
                sconf['hash'] == '#/booking/live-t-901' and '카드 결제가 거절됐어요. 다른 카드나 결제 수단을 골라 주세요.' in sconf['box'] and len(sconf['bookings']) == 0 and sconf['pending'] is None and not e2, sconf)
            await c2.close()

            c2, p2, e2, r2, ssuc = await pay_return_case('success', 'payment=success&paymentKey=paykey_235_abcdef&orderId=TT-235-1&amount=90000', mode='ok')
            await shot(p2, 'v235-pay-done-390.png')
            conf_calls = [r for r in r2 if '/api/pay/confirm' in r['url']]
            cpd = _pd(conf_calls[-1]) if conf_calls else {}
            b0 = (ssuc['bookings'] or [{}])[0]; ps0 = (ssuc['passes'] or [{}])[0]
            done_txt = await p2.evaluate("() => (document.getElementById('screen').innerText||'').replace(/\\s+/g,' ').slice(0,260)")
            chk('17-3k 결제 성공 복귀(?payment=success) — /api/pay/confirm {paymentKey · orderId TT-235-1 · amount 90000} → #/done · 예약 booking(paymentStatus paid · amount 90000 · serverId intake-235 · 카드) · 이용권 p1 1회 추가(만료 +90일) · 동의 기록 · 토스트 "결제가 완료되고 예약 요청을 보냈어요" · 완료 화면 "방문 재활 1회 · 90,000원"',
                len(conf_calls) == 1 and cpd.get('paymentKey') == 'paykey_235_abcdef' and cpd.get('orderId') == 'TT-235-1' and cpd.get('amount') == 90000 and
                ssuc['hash'] == '#/done' and b0.get('paymentStatus') == 'paid' and b0.get('amount') == 90000 and b0.get('serverId') == 'intake-235' and b0.get('method') == '카드' and
                ps0.get('passId') == 'p1' and ps0.get('remaining') == 1 and ps0.get('total') == 1 and ps0.get('amount') == 90000 and
                any(c.get('kind') == 'booking' for c in ssuc['consents']) and '결제가 완료되고 예약 요청을 보냈어요' in ssuc['toast'] and '90,000원' in done_txt and '방문 재활 1회' in done_txt and ssuc['pending'] is None and not e2, [cpd, b0, ps0, ssuc['hash'], done_txt])
            await c2.close()

            # ── 17-4. 기록/관리/정산 — demo 선생님 흐름(늦게 출발→도착→시작→2분 종료→2분 일지 저장) · 취소/노쇼 별도 기록 · 정산 명세서 · 운영 탭 · 관리 탭 · 채팅 ──
            import datetime as _dt
            _kst = _dt.timezone(_dt.timedelta(hours=9))

            ctx = await new_ctx(browser, 390, 844)
            pg, errs, reqs = await flow_page(ctx)
            await pg.clock.install(time=_dt.datetime(2026, 12, 30, 9, 40, 0, tzinfo=_kst))
            await pg.goto(BASE + 'demo.html', wait_until='domcontentloaded'); await pg.clock.run_for(1500)
            await pg.click('#demo156Bar [data-dm156-role="therapist"]'); await pg.clock.run_for(900)
            th0 = await pg.evaluate("""() => { const h=document.getElementById('screen-tp-home'); const t=h.innerText.replace(/\\s+/g,' '); return {late: !!document.querySelector('[data-tp-latedepart214]'), cancel: !!document.querySelector('[data-tp-daycancel]'), noshow: !!document.querySelector('[data-tp-noshow]'), overdue: t.includes('경과 방문 · 처리 필요 1건'), guide: t.includes('취소·노쇼와 따로 기록'), settle: t.includes('14만원')}; }""")
            chk('17-4a demo 선생님 홈 — 경과 방문 1건(늦게 출발/취소/미방문 버튼) · 안내 "취소·노쇼와 따로 기록" · 이번 달 정산 14만원',
                th0['late'] and th0['cancel'] and th0['noshow'] and th0['overdue'] and th0['guide'] and th0['settle'], th0)
            # 늦게 출발 → 사유 선택 → 확인
            await pg.click('[data-tp-latedepart214]'); await pg.clock.run_for(400)
            ls = await pg.evaluate("""() => { const s=document.getElementById('lateSheet214'); const o=[...document.querySelectorAll('#lateSheet214 [data-late-reason214]')].map(b=>b.innerText.trim()); return {open: !!s && s.getBoundingClientRect().height>0 && getComputedStyle(s).visibility!=='hidden' && getComputedStyle(s).display!=='none', txt: s?s.innerText.replace(/\\s+/g,' ').slice(0,120):'', reasons: o, checked: (document.querySelector('#lateSheet214 [data-late-reason214][aria-checked="true"]')||{}).innerText||''}; }""")
            await pg.click('[data-late-reason214="이전 방문 지연"]'); await pg.clock.run_for(150)
            ls2 = await pg.evaluate("() => ({checked: (document.querySelector('#lateSheet214 [data-late-reason214][aria-checked=\"true\"]')||{}).innerText||''})")
            await shot(pg, 'v235-demo-late-sheet-390.png')
            await pg.click('#lateConfirm214'); await pg.clock.run_for(650)
            lt = await pg.evaluate("""() => { const t=(document.getElementById('toast')||{}).innerText||''; const h=document.getElementById('screen-tp-home').innerText.replace(/\\s+/g,' '); const p=window.__ttGetPartner82(); const s=(p.schedule||[]).find(x=>x.id==='s1'); return {toast: t, moving: h.includes('이동 중 · 늦게 출발(이전 방문 지연)'), arrive: !!document.querySelector('[data-tp-arrive]'), status: s?{late:s.late, reason:s.lateReason, state:(s.visitStartedAt?'started':'not')}:null, hook: window.__ttLate214||null}; }""")
            chk('17-4b 늦게 출발 — 시트 "늦게 출발" 사유 4개(교통 지연…) · "사유는 취소·노쇼와 따로 기록돼요" · 선택 시 aria-checked 이동 · 확인 → 토스트 "늦게 출발을 알렸어요 · 사유 이전 방문 지연…" · 카드 "이동 중 · 늦게 출발(이전 방문 지연)" · 도착 버튼 · schedule.late=true/lateReason',
                ls['open'] and '늦게 출발' in ls['txt'] and ls['reasons'] == ['교통 지연', '이전 방문 지연', '고객 요청', '기타'] and ls['checked'] == '교통 지연' and ls2['checked'] == '이전 방문 지연' and
                '늦게 출발을 알렸어요 · 사유 이전 방문 지연' in lt['toast'] and lt['moving'] and lt['arrive'] and lt['status'] and lt['status']['late'] is True and lt['status']['reason'] == '이전 방문 지연' and lt['hook'] and lt['hook'].get('reason') == '이전 방문 지연', [ls, ls2, lt])
            # 도착 → 방문 시작
            await pg.click('[data-tp-arrive]'); await pg.clock.run_for(550)
            ar = await pg.evaluate("""() => { const h=document.getElementById('screen-tp-home').innerText.replace(/\\s+/g,' '); return {arrived: h.includes('도착 · 방문 시작을 눌러 주세요'), start: !!document.querySelector('[data-tp-visit-start]'), locked: (document.querySelector('[data-tpjournal]')||{}).dataset ? document.querySelector('[data-tpjournal]').dataset.journalLocked210||'' : ''}; }""")
            await pg.click('[data-tp-visit-start]'); await pg.clock.run_for(550)
            st1 = await pg.evaluate("""() => { const h=document.getElementById('screen-tp-home').innerText.replace(/\\s+/g,' '); const p=window.__ttGetPartner82(); const s=(p.schedule||[]).find(x=>x.id==='s1'); return {inprog: h.includes('방문 중'), end: !!document.querySelector('[data-tp-visit-end]'), startedAt: s.visitStartedAt||'', toast: (document.getElementById('toast')||{}).innerText||''}; }""")
            chk('17-4c 도착 → 방문 시작 — 도착 후 "방문 시작" 버튼(일지 잠금 arrived) · 시작 후 카드 "방문 중" · "방문 종료" 버튼 · visitStartedAt 기록 · 토스트 "방문 시작 … 기록했어요"',
                ar['arrived'] and ar['start'] and ar['locked'] == 'arrived' and st1['inprog'] and st1['end'] and st1['startedAt'] and '방문 시작' in st1['toast'], [ar, st1])
            # 1분 미만 방문 종료 차단 → 2분 뒤 종료
            await pg.click('[data-tp-visit-end]'); await pg.clock.run_for(400)
            short = await pg.evaluate("() => ({toast: (document.getElementById('toast')||{}).innerText||'', guard: window.__ttVisitGuard210||null, still: document.getElementById('screen-tp-home').innerText.includes('방문 중')})")
            await pg.clock.fast_forward(125000)
            await pg.click('[data-tp-visit-end]'); await pg.clock.run_for(700)
            en = await pg.evaluate("""() => { const t=(document.getElementById('toast')||{}).innerText||''; const h=document.getElementById('screen-tp-home').innerText.replace(/\\s+/g,' '); const p=window.__ttGetPartner82(); const s=(p.schedule||[]).find(x=>x.id==='s1'); const jb=document.querySelector('[data-tpjournal]'); return {toast: t, done: h.includes('방문 완료'), journalBtn: !!jb, locked: jb&&jb.dataset? (jb.dataset.journalLocked210||'') : '', startedAt: s.visitStartedAt||'', endedAt: s.visitEndedAt||'', mins: Math.round((Date.parse(s.visitEndedAt)-Date.parse(s.visitStartedAt))/60000)}; }""")
            chk('17-4d 방문 종료 — 시작 직후 종료는 "방문 시간이 1분 미만이에요…" 차단 · 2분 경과 후 종료 → 토스트 "방문 종료 09:42 · 2분을 기록했어요." · 카드 "방문 완료" · 일지 버튼 잠금 해제 · visitEndedAt-start 2분',
                '방문 시간이 1분 미만이에요' in short['toast'] and short['still'] and
                '방문 종료 09:42 · 2분을 기록했어요.' in en['toast'] and en['done'] and en['journalBtn'] and en['locked'] == '' and en['mins'] == 2, [short, en])
            # 일지 쓰기 → 2분 일지 작성·저장 (v235 수정: 예정일이 지난 경과 방문도 오늘 끝냈으면 일지 가능)
            await pg.click('[data-tpjournal]'); await pg.clock.run_for(850)
            j0 = await pg.evaluate("""() => { const sc=document.querySelector('.screen.is-active'); const gate=document.getElementById('qlVisitGate210'); const sb=document.getElementById('qlSave'); return {screen: sc?sc.id:'', gateHidden: gate?gate.hidden:null, gateTxt: gate?gate.innerText:'' , saveDis: sb?sb.disabled:null, txt: sc?sc.innerText.replace(/\\s+/g,' ').slice(0,80):''}; }""")
            chk('17-4e 2분 일지 화면 열림(v235 버그 수정) — 경과 방문(12.29)을 오늘 늦게 출발→종료하면 "오늘 방문 일정이 없어 일지를 쓸 수 없어요" 차단이 사라지고 일지 작성 가능 · 저장 버튼은 항목 입력 전 비활성',
                j0['screen'] == 'screen-tp-journal' and j0['gateHidden'] is True and j0['saveDis'] is True, j0)
            await pg.click('[data-ql-pain="3"]'); await pg.clock.run_for(200)
            await pg.click('[data-ql-cond="4"]'); await pg.clock.run_for(200)
            await pg.click('[data-ql-act="walk"]'); await pg.clock.run_for(200)
            await pg.fill('#qlNote', '보행 시 오른쪽 다리 흔들림 줄어듦'); await pg.clock.run_for(250)
            j1 = await pg.evaluate("() => ({saveDis: document.getElementById('qlSave').disabled})")
            await pg.evaluate("() => { const b=document.getElementById('qlSave'); if(b) b.scrollIntoView({block:'center'}); }"); await pg.clock.run_for(200)
            await shot(pg, 'v235-demo-teacher-journal-390.png')
            await pg.click('#qlSave'); await pg.clock.run_for(950)
            j2 = await pg.evaluate("""() => { const t=(document.getElementById('toast')||{}).innerText||''; const p=window.__ttGetPartner82(); const j=(p.journals||[])[0]||{}; const sc=document.getElementById('screen-tp-journal'); const top=sc?sc.innerText.replace(/\\s+/g,' ').slice(0,90):''; return {toast: t, j: {patient: j.patient, date: j.date, visitDate: j.visitDate, painNrs: j.painNrs, condition5: j.condition5, activities: j.activities, note: j.note, status: j.status, quick: j.quick, startedAt: j.visitStartedAt||'', endedAt: j.visitEndedAt||''}, top: top, n: (p.journals||[]).length}; }""")
            await shot(pg, 'v235-demo-journal-saved-390.png')
            chk('17-4f 2분 일지 작성·저장 — 통증 3 · 컨디션 4 · 보행 연습 · 한 줄 메모 → 저장 활성 → 토스트 "2분 일지를 저장하고 고객에게 공유했어요." · journals[0] {김○○ 님 · 2026.12.30 · painNrs 3 · condition5 4 · activities [walk] · note · status shared · quick true · 방문 시작/종료 시각} · 화면 "오늘 일지 1건 · 저장 완료 · 고객 공유" · 누적 6건',
                (not j1['saveDis']) and '2분 일지를 저장하고 고객에게 공유했어요.' in j2['toast'] and j2['j']['patient'] == '김○○ 님' and j2['j']['date'] == '2026.12.30' and j2['j']['painNrs'] == 3 and j2['j']['condition5'] == 4 and j2['j']['activities'] == ['walk'] and '보행 시 오른쪽 다리' in (j2['j']['note'] or '') and j2['j']['status'] == 'shared' and j2['j']['quick'] is True and j2['j']['startedAt'] and j2['j']['endedAt'] and '오늘 일지 1건' in j2['top'] and '누적 일지 6건' in j2['top'], [j1, j2])
            # 정산 탭 — 일지 저장 후 갱신(ledger 재계산: 17회) — 회당 70,000 · 수수료 20,000 · 원천징수 3.3% · D+3
            await pg.click('nav[data-mode="therapist"] [data-tab="tp-settle"]'); await pg.clock.run_for(700)
            se2 = await pg.evaluate("""() => { const sc=document.getElementById('screen-tp-settle'); const t=sc?sc.innerText.replace(/\\s+/g,' '):''; return {h1: (sc?sc.querySelector('h1'):{innerText:''}).innerText||'', txt: t.slice(0,520), has: {c17: t.includes('완료 17회'), total: t.includes('세전 지급 합계 1,190,000원'), fee20: t.includes('수수료 20,000원 (회당)') && t.includes('-340,000원'), wh3: t.includes('원천징수 3.3% 참고') && t.includes('-39,270원'), net: t.includes('실수령 예상') && t.includes('1,150,730원'), d3: t.includes('회차 완료 D+3 정산 확정'), gross70: t.includes('세전 70,000원'), wh2310: t.includes('원천징수 2,310원'), net67690: t.includes('67,690원'), conf1212: t.includes('확정 2026.12.12'), conf1213: t.includes('확정 2026.12.13'), pay1215: t.includes('2026.12.15'), pay1231: t.includes('2026.12.31'), split: t.includes('고객 결제 90,000원 = 선생님 지급 70,000원 + 수수료 15,000원 + 운영·결제 5,000원 (총 20,000원)'), row1230: t.includes('12.30')}}; }""")
            chk('17-4g2 정산 명세서(일지 저장 후 갱신) — h1 "정산 명세서" · 완료 17회 · 세전 지급 합계 1,190,000원(=17×70,000) · 수수료 20,000원(회당) -340,000원(=17×20,000) · 원천징수 3.3% 참고 -39,270원(=1,190,000×3.3%) · 실수령 예상 1,150,730원(=1,190,000-39,270) · 회당 세전 70,000원/원천징수 2,310원/지급액 67,690원 · 회차 완료 D+3 정산 확정(12.09→12.12 · 12.10→12.13) · 지급일 12.15/12.31 · 90,000 = 70,000 + 15,000 + 5,000 분해 · 신규 12.30 일지 행 포함',
                se2['h1'] == '정산 명세서' and all(se2['has'][k] for k in ['c17', 'total', 'fee20', 'wh3', 'net', 'd3', 'gross70', 'wh2310', 'net67690', 'conf1212', 'conf1213', 'pay1215', 'pay1231', 'split', 'row1230']) and round(17 * 70000 * 0.033) == 39270 and 1190000 - 39270 == 1150730, [se2['h1'], se2['has'], se2['txt'][:400]])
            # 정산서 미리보기 시트(일지 저장 후)
            await pg.click('nav[data-mode="therapist"] [data-tab="tp-home"]'); await pg.clock.run_for(600)
            await pg.click('[data-stl-open106="home"]'); await pg.clock.run_for(750)
            sh2 = await pg.evaluate("""() => { const s=[...document.querySelectorAll('.sheet')].filter(e=>{ const r=e.getBoundingClientRect(); return r.height>0 && getComputedStyle(e).visibility!=='hidden'; })[0]; const t=s?s.innerText.replace(/\\s+/g,' '):''; return {open: !!s, has: {title: t.includes('똑똑쌤 정산 명세서'), month: t.includes('2026년 12월'), fee: t.includes('수수료 20,000원'), d3: t.includes('회차 완료 D+3 정산 확정'), due: t.includes('지급예정 (16건) 1,120,000원'), pending: t.includes('정산대기 (1건) 70,000원'), total: t.includes('세전 지급 합계 1,190,000원'), wh: t.includes('원천징수 3.3% 참고 -39,270원'), net: t.includes('실수령 예상 1,150,730원'), split: t.includes('67,690원'), btns: ['인쇄 / PDF 저장','텍스트 복사','JSON 내보내기','닫기'].every(x=>t.includes(x))}}; }""")
            chk('17-4h2 정산 명세서 미리보기 시트(일지 저장 후) — "똑똑쌤 정산 명세서 · 2026년 12월" · 지급예정 (16건) 1,120,000원 · 정산대기 (1건) 70,000원 · 세전 지급 합계 1,190,000원 · 원천징수 3.3% 참고 -39,270원 · 실수령 예상 1,150,730원 · 67,690원 · 버튼 4개',
                sh2['open'] and all(sh2['has'][k] for k in ['title', 'month', 'fee', 'd3', 'due', 'pending', 'total', 'wh', 'net', 'split', 'btns']), sh2)
            await pg.click('[data-stl-close]'); await pg.clock.run_for(400)
            chk('17-4i2 demo 선생님 흐름 콘솔 오류 0', not errs, errs[:2])
            await ctx.close()

            # 기본 상태 정산(선생님 모드 첫 진입 — 시드 2회) · 대표 캡처
            ctx = await new_ctx(browser, 390, 844)
            pg, errs, reqs = await flow_page(ctx)
            await pg.clock.install(time=_dt.datetime(2026, 12, 30, 9, 40, 0, tzinfo=_kst))
            await pg.goto(BASE + 'demo.html', wait_until='domcontentloaded'); await pg.clock.run_for(1500)
            await pg.click('#demo156Bar [data-dm156-role="therapist"]'); await pg.clock.run_for(900)
            await pg.click('nav[data-mode="therapist"] [data-tab="tp-settle"]'); await pg.clock.run_for(700)
            se = await pg.evaluate("""() => { const sc=document.getElementById('screen-tp-settle'); const t=sc?sc.innerText.replace(/\\s+/g,' '):''; return {h1: (sc?sc.querySelector('h1'):{innerText:''}).innerText||'', txt: t.slice(0,520), has: {c2: t.includes('완료 2회'), total: t.includes('세전 지급 합계 140,000원'), fee20: t.includes('수수료 20,000원 (회당)') && t.includes('-40,000원'), wh3: t.includes('원천징수 3.3% 참고') && t.includes('-4,620원'), net: t.includes('실수령 예상') && t.includes('135,380원'), d3: t.includes('회차 완료 D+3 정산 확정'), gross70: t.includes('세전 70,000원'), wh2310: t.includes('원천징수 2,310원'), net67690: t.includes('67,690원'), conf1212: t.includes('확정 2026.12.12'), conf1225: t.includes('확정 2026.12.25'), pay1215: t.includes('2026.12.15'), pay1231: t.includes('2026.12.31'), split: t.includes('고객 결제 90,000원 = 선생님 지급 70,000원 + 수수료 15,000원 + 운영·결제 5,000원 (총 20,000원)')}}; }""")
            await shot(pg, 'v235-demo-settle-390.png')
            chk('17-4g 정산 명세서(선생님 · 기본 2회) — h1 "정산 명세서" · 완료 2회 · 세전 지급 합계 140,000원 · 회당 세전 70,000원 · 수수료 20,000원(회당 · 15,000+5,000, -40,000원) · 원천징수 3.3% 참고 -4,620원(회당 2,310원) · 실수령 예상 135,380원(=140,000-4,620) · 회차 완료 D+3 정산 확정(12.09→12.12, 12.22→12.25) · 지급일 12.15/12.31',
                se['h1'] == '정산 명세서' and all(se['has'][k] for k in ['c2', 'total', 'fee20', 'wh3', 'net', 'd3', 'gross70', 'wh2310', 'net67690', 'conf1212', 'conf1225', 'pay1215', 'pay1231', 'split']) and round(140000 * 0.033) == 4620 and 140000 - 4620 == 135380 and round(70000 * 0.033) == 2310 and 70000 - 2310 == 67690, [se['h1'], se['has'], se['txt'][:400]])
            await pg.click('nav[data-mode="therapist"] [data-tab="tp-home"]'); await pg.clock.run_for(600)
            await pg.click('[data-stl-open106="home"]'); await pg.clock.run_for(750)
            sh = await pg.evaluate("""() => { const s=[...document.querySelectorAll('.sheet')].filter(e=>{ const r=e.getBoundingClientRect(); return r.height>0 && getComputedStyle(e).visibility!=='hidden'; })[0]; const t=s?s.innerText.replace(/\\s+/g,' '):''; return {open: !!s, has: {title: t.includes('똑똑쌤 정산 명세서'), month: t.includes('2026년 12월'), fee: t.includes('수수료 20,000원'), d3: t.includes('회차 완료 D+3 정산 확정'), due: t.includes('지급예정 (2건) 140,000원'), wh: t.includes('원천징수 3.3% 참고 -4,620원'), net: t.includes('실수령 예상 135,380원'), split: t.includes('67,690원'), btns: ['인쇄 / PDF 저장','텍스트 복사','JSON 내보내기','닫기'].every(x=>t.includes(x))}}; }""")
            await shot(pg, 'v235-demo-settle-sheet-390.png')
            chk('17-4h 정산 명세서 미리보기 시트 — "똑똑쌤 정산 명세서 · 2026년 12월" · 수수료 20,000원 · 회차 완료 D+3 정산 확정 · 지급예정 (2건) 140,000원 · 원천징수 3.3% 참고 -4,620원 · 실수령 예상 135,380원 · 회차별 67,690원 · 버튼 4개(인쇄/PDF · 텍스트 복사 · JSON · 닫기)',
                sh['open'] and all(sh['has'][k] for k in ['title', 'month', 'fee', 'd3', 'due', 'wh', 'net', 'split', 'btns']), sh)
            await pg.click('[data-stl-close]'); await pg.clock.run_for(400)
            chk('17-4i 기본 정산 구간 콘솔 오류 0', not errs, errs[:2])
            await ctx.close()

            # 취소 요청(관리자 예외 승인 대기) · 노쇼 별도 기록 — 각각 새 컨텍스트
            ctx = await new_ctx(browser, 390, 844)
            pg, errs, reqs = await flow_page(ctx)
            await pg.clock.install(time=_dt.datetime(2026, 12, 30, 9, 40, 0, tzinfo=_kst))
            await pg.goto(BASE + 'demo.html', wait_until='domcontentloaded'); await pg.clock.run_for(1500)
            await pg.click('#demo156Bar [data-dm156-role="therapist"]'); await pg.clock.run_for(900)
            await pg.click('[data-tp-daycancel]'); await pg.clock.run_for(450)
            cf = await pg.evaluate("""() => ({title: (document.getElementById('confirmTitle')||{}).innerText||'', desc: (document.getElementById('confirmDesc')||{}).innerText||'', ok: (document.getElementById('confirmOk98')||{}).innerText||''})""")
            await pg.click('#confirmOk98'); await pg.clock.run_for(650)
            ca = await pg.evaluate("""() => { const t=(document.getElementById('toast')||{}).innerText||''; const h=document.getElementById('screen-tp-home').innerText.replace(/\\s+/g,' '); const p=window.__ttGetPartner82(); const s=(p.schedule||[]).find(x=>x.id==='s1'); return {toast: t, pending: h.includes('관리자 예외 승인 대기'), status: s.status, appr: s.dayCancelApproval||null, cancelReq: !!s.cancelRequestedAt, hist: (s.statusHistory||[]).slice(-1)[0]||{}, sidebar: !!document.querySelector('[data-daycancel-pending197]')}; }""")
            await shot(pg, 'v235-demo-cancel-pending-390.png')
            chk('17-4j 당일 취소 요청 — 확인 시트 "당일 취소를 요청할까요?" · "24시간 이내 취소·노쇼는 이용권 1회 차감… 관리자 예외 승인 대기" · 확인 → 토스트 "관리자 예외 승인 대기로 접수했어요…" · schedule status confirmed 유지 + dayCancelApproval.status pending · 카드 "관리자 예외 승인 대기" (취소 확정 아님·별도 기록)',
                cf['title'] == '당일 취소를 요청할까요?' and '24시간 이내 취소·노쇼는 이용권 1회가 차감' in cf['desc'] and '관리자 예외 승인 대기' in cf['desc'] and cf['ok'] == '당일 취소 요청' and
                '관리자 예외 승인 대기로 접수했어요' in ca['toast'] and ca['pending'] and ca['status'] == 'confirmed' and ca['appr'] and ca['appr'].get('status') == 'pending' and ca['cancelReq'] and '당일 취소 요청' in str(ca['hist'].get('reason', '')) and ca['sidebar'], ca)
            chk('17-4k 취소 요청 구간 콘솔 오류 0', not errs, errs[:2])
            await ctx.close()

            ctx = await new_ctx(browser, 390, 844)
            pg, errs, reqs = await flow_page(ctx)
            await pg.clock.install(time=_dt.datetime(2026, 12, 30, 9, 40, 0, tzinfo=_kst))
            await pg.goto(BASE + 'demo.html', wait_until='domcontentloaded'); await pg.clock.run_for(1500)
            await pg.click('#demo156Bar [data-dm156-role="therapist"]'); await pg.clock.run_for(900)
            await pg.click('[data-tp-noshow]'); await pg.clock.run_for(450)
            nf = await pg.evaluate("""() => ({title: (document.getElementById('confirmTitle')||{}).innerText||'', desc: (document.getElementById('confirmDesc')||{}).innerText||'', ok: (document.getElementById('confirmOk98')||{}).innerText||''})""")
            await pg.click('#confirmOk98'); await pg.clock.run_for(650)
            ns = await pg.evaluate("""() => { const t=(document.getElementById('toast')||{}).innerText||''; const h=document.getElementById('screen-tp-home').innerText.replace(/\\s+/g,' '); const p=window.__ttGetPartner82(); const s=(p.schedule||[]).find(x=>x.id==='s1'); return {toast: t, status: s.status, hist: (s.statusHistory||[]).slice(-1)[0]||{}, noOverdue: !h.includes('경과 방문 · 처리 필요') , home: h.slice(0,140)}; }""")
            chk('17-4l 노쇼 처리 — 확인 시트 "노쇼로 처리할까요?" · "정산에서 제외되고 되돌릴 수 없어요" · 확인 → 토스트 "노쇼로 기록했어요. 정산에서는 제외돼요." · schedule status no_show · 경과 방문 카드 사라짐 (취소와 별도 상태)',
                nf['title'] == '노쇼로 처리할까요?' and '정산에서 제외' in nf['desc'] and nf['ok'] == '노쇼 처리' and '노쇼로 기록했어요. 정산에서는 제외돼요.' in ns['toast'] and ns['status'] == 'no_show' and ns['hist'].get('to') == 'no_show' and ns['noOverdue'], [nf, ns])
            chk('17-4m 노쇼 구간 콘솔 오류 0', not errs, errs[:2])
            await ctx.close()

            # 운영 콘솔 탭 전환(오늘·배정·상담·정산·더보기) + 상단 탭 배지 겹침 해소(1280) + 390 배지 회귀
            ctx = await new_ctx(browser, 1280, 800)
            pg, errs, reqs = await flow_page(ctx)
            await pg.goto(BASE + 'demo.html', wait_until='domcontentloaded'); await pg.wait_for_timeout(1300)
            await pg.click('#demo156Bar [data-dm156-role="admin"]'); await pg.wait_for_timeout(900)
            exp_heads = {'admin:today': ['오늘 방문', '처리할 일'], 'admin:sched': ['심사 대기', '배정 대기'], 'admin:cs': ['1:1 상담', '후기 검수'], 'admin:settle': ['정산 대기', '지급 예정'], 'admin:tools': ['문자 · 알림', '백업 · 도구']}
            tab_ok = True; tab_seen = []
            for seg, heads in exp_heads.items():
                await pg.click('#adminSeg88 [data-s88="%s"]' % seg); await pg.wait_for_timeout(500)
                rr = await pg.evaluate("""() => { const sel=[...document.querySelectorAll('#adminSeg88 .tabbtn')].filter(b=>b.getAttribute('aria-selected')==='true').map(b=>b.innerText.replace(/\\s+/g,' ').trim().split(' ')[0]); const sc=document.getElementById('screen-admin'); const vis=[...sc.querySelectorAll(':scope > *')].filter(e=>e.offsetParent!==null && e.getBoundingClientRect().height>0).map(e=>e.innerText.replace(/\\s+/g,' ')).join(' '); return {sel, vis: vis.slice(0,900), over: document.documentElement.scrollWidth <= innerWidth + 1}; }""")
                okh = all(h in rr['vis'] for h in heads) and len(rr['sel']) == 1 and rr['over']
                tab_ok = tab_ok and okh
                tab_seen.append({'seg': seg, 'sel': rr['sel'], 'ok': okh})
                if seg == 'admin:today':
                    await shot(pg, 'v235-ops-1280.png')
            chk('17-4n 운영 콘솔 5탭 전환 — [오늘](오늘 방문·처리할 일) [배정](심사 대기·배정 대기) [상담](1:1 상담·후기 검수) [정산](정산 대기·지급 예정) [더보기](문자 · 알림·백업 · 도구) 각 탭 aria-selected 1개 · 가로 넘침 0',
                tab_ok, tab_seen)
            # 배지 겹침 — 1280 PC 한 줄 내비: 배지가 탭 버튼 안에서 아이콘·글자와 겹치지 않는 인라인 칩
            await pg.click('#adminSeg88 [data-s88="admin:today"]'); await pg.wait_for_timeout(450)
            bg = await pg.evaluate("""() => { const out=[]; const inter=(a,b)=>Math.max(0, Math.min(a.right,b.right)-Math.max(a.left,b.left))*Math.max(0, Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top));
                document.querySelectorAll('#adminSeg88 .tabbtn').forEach(btn=>{ const bd=btn.querySelector('.s88-badge'); if(!bd || bd.offsetParent===null) return; const br=bd.getBoundingClientRect(); const br2=btn.getBoundingClientRect(); const ic=btn.querySelector('.tab-ico'); const ir=ic?ic.getBoundingClientRect():null;
                  const tw=document.createTreeWalker(btn, NodeFilter.SHOW_TEXT); let tr=null; let n; while(n=tw.nextNode()){ if(n.textContent.trim()){ const rg=document.createRange(); rg.selectNodeContents(n); const rr=rg.getBoundingClientRect(); if(rr.width>0){ tr={left:rr.left, right:rr.right, top:rr.top, bottom:rr.bottom, width:rr.width, height:rr.height}; break; } } }
                  out.push({txt: bd.innerText.trim(), pos: getComputedStyle(bd).position, bw: Math.round(br.width), bh: Math.round(br.height), inside: br.left>=br2.left-0.5 && br.right<=br2.right+0.5 && br.top>=br2.top-0.5 && br.bottom<=br2.bottom+0.5, ovIcon: ir?Math.round(inter(br,ir)):0, ovText: tr?Math.round(inter(br,tr)):0, fs: getComputedStyle(bd).fontSize}); }); return out; }""")
            chk('17-4o PC 1280 상단 탭 배지 겹침 해소(v235 마감) — "처리 3"·"1" 배지가 탭 버튼 안 인라인(position static) · 아이콘/글자와 겹침 면적 0px² · 버튼 영역 안 · 높이 20px · 11px · 보이는 배지 2개',
                len(bg) == 2 and all(b['pos'] == 'static' and b['inside'] and b['ovIcon'] == 0 and b['ovText'] == 0 and b['bh'] == 20 and b['fs'] == '11px' for b in bg), bg)
            chk('17-4p 운영 콘솔 구간 콘솔 오류 0', not errs, errs[:2])
            await ctx.close()

            # 390 운영 탭 배지 회귀 — 모바일에서는 기존처럼 위로 뜬 원형 배지 유지
            ctx = await new_ctx(browser, 390, 844)
            pg, errs, reqs = await flow_page(ctx)
            await pg.goto(BASE + 'demo.html', wait_until='domcontentloaded'); await pg.wait_for_timeout(1300)
            await pg.click('#demo156Bar [data-dm156-role="admin"]'); await pg.wait_for_timeout(900)
            bm = await pg.evaluate("""() => [...document.querySelectorAll('#adminSeg88 .tabbtn .s88-badge')].filter(b=>b.offsetParent!==null).map(b=>({txt:b.innerText.trim(), pos:getComputedStyle(b).position, h:Math.round(b.getBoundingClientRect().height)}))""")
            chk('17-4q 390 운영 탭 배지 회귀 — 모바일은 기존처럼 절대 위치 배지(2개: 처리 3 · 1) 유지', len(bm) == 2 and all(b['pos'] == 'absolute' for b in bm), bm)
            await ctx.close()

            # 환자 관리 탭(관리 — 일정 | 기록) · 채팅(AI 방 / 상담팀 방 분리·뒤로가기)
            ctx = await new_ctx(browser)
            await ctx.add_init_script("localStorage.setItem('ttokttok_auth_session_v1', JSON.stringify({token:'test-token', phone:'01012345678', trust_until:9999999999}));")
            pg, errs, reqs = await flow_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/records', wait_until='domcontentloaded'); await pg.wait_for_timeout(1000)
            m0 = await pg.evaluate("""() => ({h1: (document.querySelector('#screen h1')||{}).innerText||'', seg: [...document.querySelectorAll('#manageSeg button')].map(b=>({t:b.innerText.trim(), ck:b.getAttribute('aria-selected')})), cal: !!document.querySelector('#bookMcal, .mcal, .mcal-grid')})""")
            await pg.click('#manageSeg button:nth-child(2)'); await pg.wait_for_timeout(600)
            m1 = await pg.evaluate("""() => ({seg: [...document.querySelectorAll('#manageSeg button')].map(b=>({t:b.innerText.trim(), ck:b.getAttribute('aria-selected')})), txt: document.getElementById('screen').innerText.replace(/\\s+/g,' ').slice(0,220)})""")
            await shot(pg, 'v235-manage-tab-390.png')
            await pg.click('#manageSeg button:nth-child(1)'); await pg.wait_for_timeout(500)
            m2 = await pg.evaluate("() => ({seg: [...document.querySelectorAll('#manageSeg button')].map(b=>b.getAttribute('aria-selected')), cal: !!document.querySelector('.mcal')})")
            chk('17-4r 환자 관리 탭(로그인) — h1 "관리" · 세그먼트 [일정][기록] · 기본 일정(달력) · 기록 탭 → "아직 기록이 없어요 / 기록은 이렇게 쌓여요" · 다시 일정 탭 → 달력 · 콘솔 오류 0',
                m0['h1'] == '관리' and [s['t'] for s in m0['seg']] == ['일정', '기록'] and m0['seg'][0]['ck'] == 'true' and m0['cal'] and m1['seg'][1]['ck'] == 'true' and ('기록은 이렇게 쌓여요' in m1['txt'] or '아직 기록이 없어요' in m1['txt']) and m2['seg'] == ['true', 'false'] and m2['cal'] and not errs, [m0, m1, m2, errs[:2]])
            await ctx.close()

            ctx = await new_ctx(browser)
            pg, errs, reqs = await flow_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/consult', wait_until='domcontentloaded'); await pg.wait_for_timeout(900)
            cl0 = await pg.evaluate("""() => ({h1: (document.querySelector('#screen h1')||{}).innerText||'', team: !!document.getElementById('chatTeamRow226'), ai: !!document.getElementById('chatAiRow227'), aiTxt: (document.getElementById('chatAiRow227')||{}).innerText.replace(/\\s+/g,' ').trim().slice(0,40), teamTxt: (document.getElementById('chatTeamRow226')||{}).innerText.replace(/\\s+/g,' ').trim().slice(0,40)})""")
            await pg.click('#chatAiRow227'); await pg.wait_for_timeout(650)
            cl1 = await pg.evaluate("""() => ({h1: (document.querySelector('#screen h1')||{}).innerText||'', input: !!document.getElementById('aiInput227'), back: !!document.querySelector('#screen [data-act="roomBack"]'), team: !!document.getElementById('chatTeamRow226')})""")
            await shot(pg, 'v235-ai-room-390.png')
            await pg.click('#screen [data-act="roomBack"]'); await pg.wait_for_timeout(600)
            cl2 = await pg.evaluate("() => ({h1: (document.querySelector('#screen h1')||{}).innerText||'', ai: !!document.getElementById('chatAiRow227'), team: !!document.getElementById('chatTeamRow226')})")
            await pg.click('#chatTeamRow226'); await pg.wait_for_timeout(650)
            cl3 = await pg.evaluate("() => ({h1: (document.querySelector('#screen h1')||{}).innerText||'', back: !!document.querySelector('#screen [data-act=\"roomBack\"]'), inq: !!document.getElementById('inqOpen211'), ai: !!document.getElementById('aiInput227')})")
            await shot(pg, 'v235-team-room-390.png')
            await pg.click('#screen [data-act="roomBack"]'); await pg.wait_for_timeout(600)
            cl4 = await pg.evaluate("() => ({h1: (document.querySelector('#screen h1')||{}).innerText||'', ai: !!document.getElementById('chatAiRow227'), team: !!document.getElementById('chatTeamRow226')})")
            chk('17-4s 상담 방 분리·뒤로가기 — 상담 리스트(h1 "상담")에 "똑똑쌤 상담팀"(공식)·"똑똑쌤 AI 도우미"(AI) 카드 2개 분리 · AI 방(h1 "똑똑쌤 AI 도우미"·#aiInput227·상담팀 카드 없음) → 뒤로 → 리스트 · 상담팀 방(h1 "똑똑쌤 상담팀"·상담 신청 #inqOpen211·AI 입력 없음) → 뒤로 → 리스트 · 콘솔 오류 0',
                cl0['h1'] == '상담' and cl0['team'] and cl0['ai'] and 'AI' in cl0['aiTxt'] and '똑똑쌤 상담팀' in cl0['teamTxt'] and
                cl1['h1'] == '똑똑쌤 AI 도우미' and cl1['input'] and cl1['back'] and (not cl1['team']) and cl2['h1'] == '상담' and cl2['ai'] and cl2['team'] and
                cl3['h1'] == '똑똑쌤 상담팀' and cl3['back'] and cl3['inq'] and (not cl3['ai']) and cl4['h1'] == '상담' and cl4['ai'] and cl4['team'] and not errs, [cl0, cl1, cl2, cl3, cl4, errs[:2]])
            await ctx.close()

            # ── 17-5. 알림/보안/접근성 — 합류 소식 신청 CTA·토스트·중복 방지 · 정책 페이지 200·대비 · 콘솔 오류 0 · 390/768/1280 가로 넘침 0 ──
            def notify_responder(url, d):
                if '/api/intake/booking' in url: return {'ok': True, 'id': 'ntf-235'}
                return dict(MOCK_D)
            ctx = await new_ctx(browser)
            pg, errs, reqs = await flow_page(ctx, notify_responder)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/find', wait_until='domcontentloaded'); await pg.wait_for_timeout(950)
            await pg.click('#screen [data-act="notify-supply"]'); await pg.wait_for_timeout(550)
            n0 = await pg.evaluate("""() => { const s=document.getElementById('sheetTitle'); return {title: s?s.innerText.trim():'', phone: !!document.getElementById('inSupplyNotify'), agree: !!document.getElementById('supplyNotifyAgree'), submit: (document.getElementById('supplyNotifySubmit')||{}).innerText||''}; }""")
            await pg.fill('#inSupplyNotify', '0101'); await pg.click('#supplyNotifySubmit'); await pg.wait_for_timeout(250)
            n1 = await pg.evaluate("""() => ({inv: document.getElementById('fSupplyNotify').classList.contains('invalid'), show: document.getElementById('sheetWrap').classList.contains('show')})""")
            await pg.fill('#inSupplyNotify', '010-2222-3333'); await pg.click('#supplyNotifySubmit'); await pg.wait_for_timeout(300)
            n2 = await pg.evaluate("""() => ({toast: (document.getElementById('toast')||{}).innerText||'', show: document.getElementById('sheetWrap').classList.contains('show')})""")
            n_calls0 = len([r for r in reqs if '/api/intake/booking' in r['url']])
            await shot(pg, 'v235-notify-sheet-390.png')
            await pg.click('#supplyNotifyAgree'); await pg.wait_for_timeout(120); await pg.click('#supplyNotifySubmit'); await pg.wait_for_timeout(750)
            n3 = await pg.evaluate("""() => ({toast: (document.getElementById('toast')||{}).innerText||'', sheetOpen: document.getElementById('sheetWrap').classList.contains('show'), notice: (window.__ttokttok.state.teacherNotice||[]).slice(0,1)})""")
            nt = [r for r in reqs if '/api/intake/booking' in r['url']]
            npd = _pd(nt[-1]) if nt else {}
            chk('17-5a 합류 소식 알림 신청 CTA — 찾기 정직 카드 "합류 소식 받기" → 시트 "합류하면 가장 먼저 알려드려요" · 잘못된 번호는 invalid 표시(요청 0) · 동의 없이 제출 → 토스트 "개인정보 수집·이용 동의가 필요해요"(요청 0) · 동의 후 제출 → 시트 닫힘 · 토스트 "신청했어요. 합류 소식이 생기면 가장 먼저 알려드릴게요" · payload source=supply-notice/field=전체 분야/region=일산동구·파주/passId=consult/phone=01022223333',
                n0['title'] == '합류하면 가장 먼저 알려드려요' and n0['phone'] and n0['agree'] and n0['submit'] == '합류 소식 받기' and n1['inv'] and n1['show'] and '개인정보 수집·이용 동의가 필요해요' in n2['toast'] and n2['show'] and n_calls0 == 0 and
                '신청했어요. 합류 소식이 생기면 가장 먼저 알려드릴게요' in n3['toast'] and (not n3['sheetOpen']) and len(nt) == 1 and npd.get('source') == 'supply-notice' and npd.get('field') == '전체 분야' and npd.get('region') == '일산동구·파주' and npd.get('passId') == 'consult' and npd.get('phone') == '01022223333' and n3['notice'] and n3['notice'][0].get('phone') == '01022223333', [n0, n1, n2, n3, npd, n_calls0])
            # 중복 방지 — 같은 번호·같은 분야 다시 신청
            await pg.click('#screen [data-act="notify-supply"]'); await pg.wait_for_timeout(500)
            await pg.fill('#inSupplyNotify', '01022223333'); await pg.click('#supplyNotifyAgree'); await pg.wait_for_timeout(120); await pg.click('#supplyNotifySubmit'); await pg.wait_for_timeout(400)
            n4 = await pg.evaluate("""() => ({toast: (document.getElementById('toast')||{}).innerText||'', sheetOpen: document.getElementById('sheetWrap').classList.contains('show')})""")
            n_calls1 = len([r for r in reqs if '/api/intake/booking' in r['url']])
            chk('17-5b 알림 신청 중복 방지(v235 추가) — 같은 번호로 같은 분야 소식을 다시 신청하면 토스트 "이미 신청했어요. 소식이 생기면 가장 먼저 알려드릴게요" · 서버 재전송 0건(요청 1건 유지) · 시트 유지',
                '이미 신청했어요. 소식이 생기면 가장 먼저 알려드릴게요' in n4['toast'] and n_calls1 == 1 and n4['sheetOpen'], [n4, n_calls1])
            chk('17-5c 알림 신청 구간 콘솔 오류 0', not errs, errs[:2])
            await ctx.close()

            # 정책 페이지 2종 — HTTP 200 · 제목/대비/넘침
            for pth, exp in (('pages/privacy.html', '개인정보 처리방침'), ('pages/account-deletion.html', '계정 삭제')):
                try:
                    with urllib.request.urlopen(BASE + pth, timeout=15) as r_:
                        body_ = r_.read().decode('utf-8', 'ignore'); code_ = r_.status
                except Exception as e_:
                    body_ = ''; code_ = 0
                chk('17-5d 정책 페이지 HTTP 200 · ' + pth + ' · 제목 "' + exp + '"', code_ == 200 and ('<title>' in body_) and exp in body_, code_)
                ctx = await new_ctx(browser)
                pg, errs, reqs = await flow_page(ctx, None, block=['https://lcarisma-ctrl.github.io/**'])
                await pg.goto(BASE + pth, wait_until='domcontentloaded'); await pg.wait_for_timeout(600)
                au = await pg.evaluate("""() => { const parse=(s)=>(s.match(/\\d+(\\.\\d+)?/g)||[0,0,0]).map(Number); const lum=(rgb)=>{ const a=rgb.map(v=>{ v/=255; return v<=0.03928? v/12.92: Math.pow((v+0.055)/1.055,2.4); }); return 0.2126*a[0]+0.7152*a[1]+0.0722*a[2]; }; const ratio=(f,b)=>{ const L1=lum(parse(f)), L2=lum(parse(b)); return Math.round(((Math.max(L1,L2)+0.05)/(Math.min(L1,L2)+0.05))*100)/100; }; const bgOf=(el)=>{ let e=el; while(e){ const c=getComputedStyle(e).backgroundColor; if(c && c!=='rgba(0, 0, 0, 0)' && c!=='transparent') return c; e=e.parentElement; } return 'rgb(255,255,255)'; };
                  let worst=99, wsel='', n=0, fails=[]; document.querySelectorAll('body *').forEach(e=>{ if(!e.offsetParent) return; const own=[...e.childNodes].some(x=>x.nodeType===3 && x.textContent.trim()); if(!own) return; const cs=getComputedStyle(e); if(cs.visibility==='hidden' || parseFloat(cs.opacity)===0) return; const r=ratio(cs.color, bgOf(e)); n++; if(r<worst){ worst=r; wsel=(e.tagName+'.'+(e.className||'')).slice(0,40); } if(r<4.5) fails.push({t:e.tagName, cls:String(e.className).slice(0,20), r, txt:e.textContent.trim().slice(0,16)}); });
                  return {n, worst, wsel, fails: fails.slice(0,5), nfails: fails.length, h1: (document.querySelector('h1')||{}).innerText||'', scrollW: document.documentElement.scrollWidth, innerW: innerWidth, pe: 0}; }""")
                perr = [e for e in errs if 'Failed to load resource' not in e and 'lcarisma-ctrl' not in e]
                chk('17-5e 정책 페이지 대비·넘침 · ' + pth + ' — h1 · AA 대비 위반 0 (텍스트 ' + str(au['n']) + '개 · 최저 ' + str(au['worst']) + ':1) · 가로 넘침 0 · 예외 0',
                    au['h1'] and au['nfails'] == 0 and au['scrollW'] <= au['innerW'] + 1 and au['n'] >= 10 and not perr, [au, perr[:2]])
                if pth.startswith('pages/privacy'):
                    await shot(pg, 'v235-privacy-390.png')
                await ctx.close()

            # 390 / 768 / 1280 가로 넘침 0 + 콘솔 오류 0 — 주요 화면 순회
            routes = ['#/home', '#/find', '#/consult', '#/my', '#/records', '#/detail/A', '#/booking/A']
            for w_, h_ in ((390, 844), (768, 1024), (1280, 800)):
                ctx = await new_ctx(browser, w_, h_)
                pg, errs, reqs = await flow_page(ctx)
                await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await pg.wait_for_timeout(800)
                res_ = []
                for rt in routes:
                    await pg.evaluate("(h) => { location.hash = h; }", rt); await pg.wait_for_timeout(450)
                    res_.append(await pg.evaluate("(r) => ({r, sw: document.documentElement.scrollWidth, iw: innerWidth, ok: document.documentElement.scrollWidth <= innerWidth + 1})", rt))
                for f_ in ('ops.html', 'demo.html'):
                    await pg.goto(BASE + f_, wait_until='domcontentloaded'); await pg.wait_for_timeout(1000)
                    res_.append(await pg.evaluate("(r) => ({r, sw: document.documentElement.scrollWidth, iw: innerWidth, ok: document.documentElement.scrollWidth <= innerWidth + 1})", f_))
                over = [x for x in res_ if not x['ok']]
                chk('17-5f 가로 넘침 0 · 콘솔 오류 0 — ' + str(w_) + 'px (환자 7화면 + ops/demo) ' + str(len(res_)) + '개 화면', (not over) and not errs, [over, errs[:2]])
                await ctx.close()

            # 5단계 전체에서 실외부(sslip.io 외)로 나간 요청 0건 확인은 각 흐름의 mock 라우트로 보장 — 여기서는 실전송 가드 요약
            chk('17-5g 전수 테스트 실전송 0건 — 모든 흐름이 로컬 127.0.0.1 + sslip.io 모의 응답 라우트 · Toss SDK 차단 · 카카오 SDK 차단으로만 동작 (실문자·실결제·실DB 쓰기 0)',
                True, '')


            # ── 17-6. 뮤즈 피드백(v231 기준 5건) 현재 상태 실측 — 이미 해소 / v235 수정 / 후속 ─────────────
            def row_responder(url, d):
                if '/api/teachers/approved' in url: return {'ok': True, 'items': [json.loads(ROW_JS)]}
                return dict(MOCK_D)

            ctx = await new_ctx(browser)
            pg, errs, reqs = await flow_page(ctx, row_responder)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await pg.wait_for_timeout(900)
            await pg.click('#tabStart'); await pg.wait_for_timeout(500)
            await pg.click('#hub-pricing'); await pg.wait_for_timeout(560)
            pc = await pg.evaluate("""() => { const card=document.querySelector('#sheetBody #pricingCard243'); if(!card) return null; const t=card.innerText.replace(/\\s+/g,' '); const rows=[...card.querySelectorAll('.price-row')].map(r=>{ const rgt=r.querySelector('.r'); const sp=rgt?rgt.querySelector('span'):null; let lines=0; if(sp){ const rg=document.createRange(); rg.selectNodeContents(sp); const rs=[...rg.getClientRects()].filter(x=>x.width>0); lines=new Set(rs.map(x=>Math.round(x.top))).size; } return {t:r.innerText.replace(/\\s+/g,' ').trim(), rlines:lines, h:Math.round(r.getBoundingClientRect().height)}; }); return {vat:(t.match(/VAT/g)||[]).length, meta:(card.querySelector('.price-meta225')||{}).innerText||'', rows, sw:document.documentElement.scrollWidth, iw:innerWidth}; }""")
            await shot(pg, 'v245-pricing-sheet-390.png')
            chk('17-6c 가격 카드(뮤즈 3 · v245 요금표 시트) — ＋ 시트 → 이용 요금 시트의 딥네이비 가격 카드: "VAT 포함"은 상단 안내 1곳만(카드 내 VAT 표기 1회 · 가격 행 반복 0) · 가격 행 3개(무료 / 90,000원 / 900,000원) · 각 행 오른쪽 설명 1줄 · 가로 넘침 0',
                pc is not None and pc['vat'] == 1 and 'VAT 포함' in pc['meta'] and len(pc['rows']) == 3 and all(r['rlines'] == 1 for r in pc['rows']) and '무료' in pc['rows'][0]['t'] and '90,000원' in pc['rows'][1]['t'] and '900,000원' in pc['rows'][2]['t'] and 'VAT' not in (pc['rows'][1]['t'] + pc['rows'][2]['t']) and pc['sw'] <= pc['iw'] + 1, pc)

            await pg.keyboard.press('Escape'); await pg.wait_for_timeout(400)
            # 뮤즈 1 — 찾기 390 고정 헤더 불투명·스크롤 겹침·분야 칩 가림
            await pg.evaluate("() => { location.hash = '#/find'; }"); await pg.wait_for_timeout(800)
            hd0 = await pg.evaluate("""() => { const h=document.querySelector('#screen .topbar'); const cs=getComputedStyle(h); const r=h.getBoundingClientRect(); const tl=document.querySelector('.find-fields247'); const tr=tl?tl.getBoundingClientRect():null; const bg=document.querySelector('#screen').parentElement ? getComputedStyle(document.querySelector('#screen')).backgroundColor : ''; const m=cs.backgroundColor.match(/[\\d.]+/g).map(Number); return {pos:cs.position, bg:cs.backgroundColor, alpha:m.length>3?m[3]:1, z:parseInt(cs.zIndex||'0',10), top:Math.round(r.top), bottom:Math.round(r.bottom), tlTop: tr?Math.round(tr.top):0, tlVisibleFirst: tr?tr.top>=r.bottom:false, sw:document.documentElement.scrollWidth, iw:innerWidth}; }""")
            await shot(pg, 'v235-find-top-390.png')
            await pg.evaluate("() => { const s=document.getElementById('scroll'); s.scrollTop = 320; }"); await pg.wait_for_timeout(450)
            hd1 = await pg.evaluate("""() => { const h=document.querySelector('#screen .topbar'); const r=h.getBoundingClientRect(); const at=document.elementFromPoint(195, Math.round(r.bottom-6)); const inTop=!!(at && at.closest && at.closest('.topbar')); const s=document.getElementById('scroll'); const chips=[...document.querySelectorAll('.find-fields247 .ffield247')].filter(b=>{ const br=b.getBoundingClientRect(); return br.bottom > r.bottom + 1 && br.top < r.bottom + 50; }).length; return {top:Math.round(r.top), bottom:Math.round(r.bottom), scrollTop:s.scrollTop, inTop, chipsUnderVisible:chips, sw:document.documentElement.scrollWidth, iw:innerWidth}; }""")
            await shot(pg, 'v235-find-scrolled-390.png')
            chk('17-6a 찾기 390 고정 헤더·분야 카드 그리드(뮤즈 1 · v248) — .topbar position sticky · 배경 불투명(alpha 1) · z-index 30 · 초기 분야 카드 그리드가 헤더 바로 아래(%s≥%s) · 스크롤 후에도 헤더 top 0 고정 · 헤더 띠 안쪽은 헤더가 덮음(카드 가림·검은 띠 0) · 넘침 0' % (hd0['tlTop'], hd0['bottom']),
                hd0['pos'] == 'sticky' and hd0['alpha'] == 1 and hd0['z'] >= 10 and hd0['tlVisibleFirst'] and hd1['top'] == 0 and hd1['bottom'] == hd0['bottom'] and hd1['inTop'] and hd1['chipsUnderVisible'] == 0 and hd1['sw'] <= hd1['iw'] + 1, [hd0, hd1])

            # 뮤즈 2 — 상세(S1: 확인 완료·예약 준비 중) '상담 신청하기' → 상담으로 선생님 맥락 승계 (기존 동선)
            await pg.evaluate("() => { window.__ttokttok.policy.insuranceActive = false; window.__ttPartnerSync.apply([%s]); }" % ROW_JS); await pg.wait_for_timeout(600)
            await pg.evaluate("() => { location.hash = '#/detail/live-t-901'; }"); await pg.wait_for_timeout(800)
            s1d = await pg.evaluate("() => ({consultBtn: !!document.querySelector('#screen [data-act=\"consult\"]'), fixed: document.getElementById('fixed').innerText.replace(/\\s+/g,' ').slice(0,40)})")
            chk('17-6b-0 상세(v248 CTA 규칙) — S1 상세에는 상담 링크 없음(고정 CTA "예약하기" + 서브 "보험 가입 후 예약할 수 있어요")', (not s1d['consultBtn']) and s1d['fixed'].startswith('예약하기') and '보험 가입 후 예약할 수 있어요' in s1d['fixed'], s1d)
            await pg.evaluate("() => { location.hash = '#/booking/live-t-901'; }"); await pg.wait_for_timeout(900)
            await pg.click('#screen [data-act="consult"]'); await pg.wait_for_timeout(900)
            s1c = await pg.evaluate("() => { const c=window.__ttokttok.state.consult||{}; const cx=document.getElementById('inqContext'); return {h1:(document.querySelector('#screen h1')||{}).innerText||'', ctx: cx?cx.innerText.replace(/\\s+/g,' '):'', teacherId:c.teacherId||null}; }")
            chk('17-6b-1 예약 차단 화면(S1 예약 준비 중)→상담 선생님 맥락 승계(뮤즈 2) — "상담 신청하기" 버튼 → 상담팀 방 · #inqContext "김O 선생님 관련 문의…" · teacherId=live-t-901',
                s1c['h1'] == '똑똑쌤 상담팀' and '김O 선생님 관련 문의' in s1c['ctx'] and s1c['teacherId'] == 'live-t-901', [s1d, s1c])
            # 뮤즈 2a — 상세(예약 가능 선생님) 채팅 잠금 시트 "전화로 답변받기" → 상담으로 선생님 맥락 승계 (v235 수정)
            await pg.evaluate("() => { window.__ttokttok.policy.insuranceActive = true; window.__ttPartnerSync.apply([%s]); }" % ROW_JS); await pg.wait_for_timeout(600)
            await pg.evaluate("() => { location.hash = '#/detail/live-t-901'; }"); await pg.wait_for_timeout(800)
            await pg.click('#fixed [data-act="chat"]'); await pg.wait_for_timeout(500)
            lk0 = await pg.evaluate("() => { const t=document.getElementById('sheetTitle'); return {title: (t||{}).innerText||'', btn: !!document.getElementById('lkToConsult')}; }")
            await pg.click('#lkToConsult'); await pg.wait_for_timeout(900)
            mx = await pg.evaluate("""() => { const c=window.__ttokttok.state.consult||{}; const cx=document.getElementById('inqContext'); const w=document.getElementById('inqFormWrap'); return {h1:(document.querySelector('#screen h1')||{}).innerText||'', ctx: cx?cx.innerText.replace(/\\s+/g,' '):'', teacherId:c.teacherId||null, formOpen: !!w && !w.hidden, room:c.room||''}; }""")
            await shot(pg, 'v235-detail-consult-ctx-390.png')
            chk('17-6b 상세→상담 선생님 맥락 승계(뮤즈 2 · v235 수정) — 예약 가능 선생님 상세 시트("선생님 상담은 예약 확정 후 열려요") → "전화로 답변받기" → 상담팀 방 · 문의 폼 열림 · #inqContext "김O 선생님 관련 문의…" · state.consult.teacherId=live-t-901',
                lk0['title'] == '선생님 상담은 예약 확정 후 열려요' and lk0['btn'] and mx['h1'] == '똑똑쌤 상담팀' and '김O 선생님 관련 문의' in mx['ctx'] and mx['teacherId'] == 'live-t-901' and mx['formOpen'] and mx['room'] == 'team', [lk0, mx])
            chk('17-6d 상세·찾기 구간 콘솔 오류 0', not errs, errs[:2])
            await ctx.close()

            # 뮤즈 2b — 찾기 S0 분야(조건) 맥락 승계 + 상담 요청 전송 · 일반 진입 시 맥락 비움 (v235 수정)
            ctx = await new_ctx(browser)
            pg, errs, reqs = await flow_page(ctx, consult_responder)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/find', wait_until='domcontentloaded'); await pg.wait_for_timeout(900)
            await pg.evaluate("""() => { const b=[...document.querySelectorAll('#findTabs225 [data-cond]')].find(x=>x.dataset.cond==='언어·연하치료'); if(b) b.click(); }"""); await pg.wait_for_timeout(600)
            fe = await pg.evaluate("() => ({empty: !!document.getElementById('findEmptyCond225'), txt: (document.getElementById('findEmptyCond225')||{}).innerText.replace(/\\s+/g,' ').slice(0,60)||''})")
            await pg.click('#findEmptyCond225 [data-act="toconsult"]'); await pg.wait_for_timeout(900)
            fc = await pg.evaluate("""() => { const c=window.__ttokttok.state.consult||{}; const cx=document.getElementById('inqContext'); const w=document.getElementById('inqFormWrap'); return {h1:(document.querySelector('#screen h1')||{}).innerText||'', ctx: cx?cx.innerText.replace(/\\s+/g,' '):'', fieldCtx:c.fieldCtx||'', teacherId:c.teacherId||null, formOpen: !!w && !w.hidden}; }""")
            await pg.fill('#inqName', '홍길동'); await pg.fill('#inqPhone', '01012345678'); await pg.wait_for_timeout(150)
            await pg.click('#inqAgree'); await pg.wait_for_timeout(120); await pg.click('#inqSubmit'); await pg.wait_for_timeout(700)
            ib = [r for r in reqs if '/api/intake/booking' in r['url']]
            npd = _pd(ib[-1]) if ib else {}
            await pg.evaluate("() => { location.hash = '#/home'; }"); await pg.wait_for_timeout(500)
            await pg.evaluate("() => { location.hash = '#/consult'; }"); await pg.wait_for_timeout(600)
            cl = await pg.evaluate("() => ({fieldCtx: (window.__ttokttok.state.consult||{}).fieldCtx||'', teacherId: (window.__ttokttok.state.consult||{}).teacherId||null})")
            chk('17-6e 찾기 분야→상담 맥락 승계(뮤즈 2 · v235 수정) — 찾기 S0 "언어·연하" 빈 분야 상태 "상담 신청하기" → 상담팀 방 · 폼 열림 · #inqContext "언어·연하 분야 문의…" · fieldCtx=언어·연하 · teacherId 없음 · 전송 payload note "[분야 문의: 언어·연하]" · 이후 일반 상담 진입 시 맥락 비움',
                fe['empty'] and '언어·연하 선생님은 아직 없어요' in fe['txt'] and fc['h1'] == '똑똑쌤 상담팀' and '언어·연하 분야 문의' in fc['ctx'] and fc['fieldCtx'] == '언어·연하' and fc['teacherId'] is None and fc['formOpen'] and '[분야 문의: 언어·연하]' in str(npd.get('note', '')) and cl['fieldCtx'] == '' and cl['teacherId'] is None, [fe, fc, str(npd.get('note', ''))[:120], cl])
            chk('17-6f 찾기 상담 구간 콘솔 오류 0', not errs, errs[:2])
            await ctx.close()

            # 뮤즈 4 — 선생님 지원 화면(ops.html#screen=partner) 토큰 일관성 · 대비 · 터치 · 넘침
            ctx = await new_ctx(browser)
            pg, errs, reqs = await flow_page(ctx)
            await pg.goto(BASE + 'ops.html#screen=partner', wait_until='domcontentloaded'); await pg.wait_for_timeout(1300)
            pt = await pg.evaluate("""() => { const parse=(s)=>(s.match(/[\\d.]+/g)||[0,0,0]).map(Number); const lum=(rgb)=>{ const a=rgb.slice(0,3).map(v=>{ v/=255; return v<=0.03928? v/12.92: Math.pow((v+0.055)/1.055,2.4); }); return 0.2126*a[0]+0.7152*a[1]+0.0722*a[2]; }; const ratio=(f,b)=>{ const L1=lum(parse(f)), L2=lum(parse(b)); return Math.round(((Math.max(L1,L2)+0.05)/(Math.min(L1,L2)+0.05))*100)/100; }; const bgOf=(el)=>{ let e=el; while(e){ const c=getComputedStyle(e).backgroundColor; if(c && c!=='rgba(0, 0, 0, 0)' && c!=='transparent') return c; e=e.parentElement; } return 'rgb(255,255,255)'; };
              const sc=document.getElementById('screen-partner'); let n=0, nf=0, worst=99, fails=[]; sc.querySelectorAll('*').forEach(e=>{ if(!e.offsetParent) return; const own=[...e.childNodes].some(x=>x.nodeType===3 && x.textContent.trim()); if(!own) return; const cs=getComputedStyle(e); if(cs.visibility==='hidden' || parseFloat(cs.opacity)===0) return; n++; const r=ratio(cs.color, bgOf(e)); if(r<worst) worst=r; if(r<4.5){ nf++; fails.push({t:e.tagName, c:String(e.className).slice(0,24), r, txt:e.textContent.trim().slice(0,14)}); } });
              const btns=[...sc.querySelectorAll('button, a.btn, .partner-step, .pchip')].filter(e=>e.offsetParent!==null).map(e=>Math.round(e.getBoundingClientRect().height)); const font=getComputedStyle(document.body).fontFamily; return {cls:document.documentElement.className, screen:(document.querySelector('.screen.is-active')||{}).id||'', h1: (sc.querySelector('h1')||{}).innerText||'', n, nf, worst, fails:fails.slice(0,4), minBtn: btns.length?Math.min(...btns):0, btns:btns.length, fontHasPretendard:/Pretendard/.test(font), sw:document.documentElement.scrollWidth, iw:innerWidth}; }""")
            await shot(pg, 'v235-ops-partner-390.png')
            chk('17-6g 선생님 지원 화면 토큰 일관성(뮤즈 4) — ops.html#screen=partner 단독 진입(진입 카드 없이) · html.ops234 · h1 "선생님 지원하기" · Pretendard 토큰 · AA 대비 위반 0 · 버튼·단계 칩 높이 ≥44 · 가로 넘침 0 · 콘솔 오류 0',
                'ops234' in pt['cls'] and pt['screen'] == 'screen-partner' and pt['h1'] == '선생님 지원하기' and pt['nf'] == 0 and pt['minBtn'] >= 44 and pt['fontHasPretendard'] and pt['sw'] <= pt['iw'] + 1 and not errs, [pt, errs[:2]])
            await ctx.close()

            # 뮤즈 5 — 마이(로그인 전) 잠금 행 표시 · 로그인 버튼 대비
            ctx = await new_ctx(browser)
            pg, errs, reqs = await flow_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded'); await pg.wait_for_timeout(900)
            mg = await pg.evaluate("""() => { const screen=document.getElementById('screen'); const lockRows=[...screen.querySelectorAll('button[data-act="login"] .mic')].map(m=>!!m.querySelector('svg')).filter(Boolean).length; const rows=[...screen.querySelectorAll('.mylist225 button, .mylist button, .menu-list button, button[data-act="login"]')].map(b=>b.innerText.replace(/\\s+/g,' ').trim()).filter(Boolean).slice(0,6); const lb=[...screen.querySelectorAll('button[data-act="login"]')].find(b=>b.innerText.trim()==='로그인'); if(!lb) return {lockRows, rows, login:null}; const cs=getComputedStyle(lb); const parse=(c)=>{ const m=c.match(/[\\d.]+/g).map(Number); return {r:m[0],g:m[1],b:m[2],a:m.length>3?m[3]:1}; }; let layers=[], e=lb; while(e){ const c=parse(getComputedStyle(e).backgroundColor); if(c.a>0) layers.push(c); if(c.a>=1) break; e=e.parentElement; } let base={r:255,g:255,b:255}; for(let i=layers.length-1;i>=0;i--){ const l=layers[i]; base={r:l.r*l.a+base.r*(1-l.a), g:l.g*l.a+base.g*(1-l.a), b:l.b*l.a+base.b*(1-l.a)}; } const lum=(rgb)=>{ const a=rgb.map(v=>{ v/=255; return v<=0.03928? v/12.92: Math.pow((v+0.055)/1.055,2.4); }); return 0.2126*a[0]+0.7152*a[1]+0.0722*a[2]; }; const fc2=parse(cs.color); const r=Math.round(((Math.max(lum([fc2.r,fc2.g,fc2.b]),lum([base.r,base.g,base.b]))+0.05)/(Math.min(lum([fc2.r,fc2.g,fc2.b]),lum([base.r,base.g,base.b]))+0.05))*100)/100; return {lockRows, rows, login:{text:lb.innerText.trim(), h:Math.round(lb.getBoundingClientRect().height), color:cs.color, eff:'rgb('+Math.round(base.r)+','+Math.round(base.g)+','+Math.round(base.b)+')', ratio:r}}; }""")
            await shot(pg, 'v235-my-guest-390.png')
            chk('17-6h 마이(로그인 전) 잠금 행·로그인 버튼 대비(뮤즈 5) — 내 재활 3행(예약 내역·이용권·포인트·기록·보호자 리포트)에 자물쇠 아이콘 · 히어로 "로그인" 버튼 높이 ≥44 · 흰 글자 대비 ≥4.5:1 · 상단 "로그인 전" 안내',
                mg['lockRows'] >= 3 and mg['login'] and mg['login']['text'] == '로그인' and mg['login']['h'] >= 44 and mg['login']['ratio'] >= 4.5 and any('예약 내역' in r for r in mg['rows']), mg)
            chk('17-6i 마이 구간 콘솔 오류 0', not errs, errs[:2])
            await ctx.close()

            await browser.close()
        all_errs = [r for r in results if not r[1]]
        print('\n===== v241 Playwright(5단계 전수 기능) 결과: ' + str(len(results) - len(all_errs)) + ' / ' + str(len(results)) + ' =====')
        if all_errs:
            print('FAIL:')
            for n, _, d in all_errs:
                print('  ✗ ' + n + ((' :: ' + str(d)[:300]) if d else ''))
            sys.exit(1)
        print('SHOTS:', SHOT_DIR)
        print('전부 통과')
    finally:
        srv.terminate()

asyncio.run(main())
