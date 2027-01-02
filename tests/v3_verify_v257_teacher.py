#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""똑똑쌤 v257 — 선생님 페이지(#screen=tp-home) 5탭 v3 전면 재구축 전용 Playwright 검증 + 쿠폰 문구 통일 캡처.

검증 축 (390×844 · 390×667 · 320×568):
  0  산출물 — ops.html·demo.html·index.html meta v257 · 경량 번들(≤420KB) · 선생님 스텁 문구 0
  A  선생님 OTP 게이트(비인증 #screen=tp-home) — "선생님으로 로그인해요" · 인증번호 받기 비활성 → 발송 → 6칸 → 틀림 → 통과
     · ttokttok_auth_session_v1 저장 · GET /api/bookings(X-User-Token · X-User-Phone) · 5탭 캡슐 바
  B  오늘 — 1줄 KPI(오늘 방문 2 · 대기 요청 1 · 작성할 일지 1 · 이번 달 정산 7만원) · 오늘 방문 카드 · 대기 요청 카드(수락·거절)
     · 수락 → 이 기기 저장 · 방문 시작 → "방문 중" · 바로 가기(환자 앱 ?v=257 · 운영 콘솔)
  C  일정 — 월간 달력(이전/다음 달 · 오늘) · 예약·요청 점 · 날짜 탭 → 달력 아래 상세 카드 · 날짜 마감/예외일(이 기기 저장)
     · 정기 스케줄(요일·시간대 블록) 편집 시트 → 저장
  D  환자 — 담당 환자 목록 → 환자 상세 시트(2단계 허브: 환자 정보 · 일지 보기 · 2분 일지 작성 · 평가 눈금 · 고정 스케줄 · 1:1 메시지)
     · 2분 일지 → POST /api/records{kind:journal} · 평가 눈금 슬라이더 0~10 → POST /api/records{kind:assessment}
     · 1:1 메시지 GET/POST /api/chat/messages · 고정 스케줄 저장
  E  정산 — 이번 달 요약(D+3 · 15일·말일 · 회당 70,000원) · "서버 정산 원장 연동 준비 중" 정직 표시 · 가짜 정산금 0 · 완료 내역
  F  내 정보 — 프로필(승인 상태·면허·경력·활동 지역·검증 배지) · 지원서(index.html?v=257#/apply) · 공지·이용안내 · 설정
     · 역할 전환(환자·선생님·운영) · 로그아웃 → 게이트 · "똑똑쌤 선생님 v257"
  G  선생님 계정 아님(403 teacher_required) → 정직 안내 · 네트워크 미연결 → "불러오지 못했어요" · 401 → 게이트 만료 안내
  H  390×667 · 320×568 — 5탭 가로 넘침 0 · 겹침 0 · 대비 AA ≥4.5 · 콘솔 오류 0
  I  demo.html#screen=tp-home — 시연 가드 · 게이트 없이 예시 데이터 · 실제 서버 호출 0
  J  쿠폰 문구 통일 — index.html?v=257 홈 쿠폰 캡슐 "신규 가입 무료 평가 쿠폰" · 찾기 카드 "신규 가입 시 무료 평가 쿠폰 포함"
     · 캡처 → /workspace/downloads/v257-verify/v257-tp-*.png · v257-home-coupon-390.png · v257-find-coupon-390.png
"""
import asyncio
import json
import os
import subprocess
import sys
import urllib.request
from datetime import datetime, timedelta, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8932
BASE = f'http://127.0.0.1:{PORT}/'
SHOT_DIR = '/workspace/downloads/v257-verify'
try:
    os.makedirs(SHOT_DIR, exist_ok=True)
except Exception:
    SHOT_DIR = os.path.join(ROOT, 'artifacts', 'v257-verify')
    os.makedirs(SHOT_DIR, exist_ok=True)

syslibs = '/workspace/work/ttokttok-next/qa/syslibs/usr/lib/x86_64-linux-gnu'
if os.path.isdir(syslibs):
    os.environ['LD_LIBRARY_PATH'] = syslibs + ':' + os.environ.get('LD_LIBRARY_PATH', '')
from playwright.async_api import async_playwright

KST = timezone(timedelta(hours=9))
TODAY = datetime.now(KST).strftime('%Y-%m-%d')
YDAY = (datetime.now(KST) - timedelta(days=1)).strftime('%Y-%m-%d')

results = []


def chk(name, cond, detail=''):
    results.append((name, bool(cond), detail))
    print(('PASS ' if cond else 'FAIL ') + name + (' — ' + str(detail)[:400] if detail and not cond else ''), flush=True)


CONTRAST_FN = """
const parse = (s) => (s.match(/\\d+(\\.\\d+)?/g) || [0,0,0]).map(Number);
const lum = (rgb) => { const a = rgb.map(v => { v/=255; return v<=0.03928 ? v/12.92 : Math.pow((v+0.055)/1.055, 2.4); }); return 0.2126*a[0]+0.7152*a[1]+0.0722*a[2]; };
const ratio = (fg, bg) => { const L1 = lum(parse(fg)), L2 = lum(parse(bg)); return Math.round(((Math.max(L1,L2)+0.05)/(Math.min(L1,L2)+0.05))*100)/100; };
const bgOf = (el) => { let e = el; while (e) { const c = getComputedStyle(e).backgroundColor; if (c && c !== 'rgba(0, 0, 0, 0)' && c !== 'transparent') return c; e = e.parentElement; } return 'rgb(255,255,255)'; };
"""
WD_FALSE = "Object.defineProperty(Navigator.prototype, 'webdriver', { get: () => false, configurable: true });"


def base_db():
    return {
        'bookings': [
            {'id': 'TB1', 'kind': 'booking', 'status': 'confirmed', 'name': '박지호', 'phoneMasked': '010-****-4444', 'region': '파주시 야당동', 'symptoms': '허리 디스크 · 오래 앉으면 통증', 'wishTime': '오늘 오후', 'passName': '4회권', 'passId': 'p4', 'dateIso': TODAY, 'time': '14:00', 'teacher': '김하늘', 'receivedAt': TODAY + 'T08:40:00+09:00'},
            {'id': 'TB2', 'kind': 'booking', 'status': 'received', 'name': '김민은', 'phoneMasked': '010-****-2222', 'region': '경기 고양시 일산동구', 'symptoms': '무릎 수술 후 보행·계단 불편', 'wishTime': '평일 오전', 'passName': '신규 가입 무료 평가', 'passId': 'eval', 'dateIso': TODAY, 'time': '10:00', 'receivedAt': TODAY + 'T09:12:00+09:00'},
            {'id': 'TB3', 'kind': 'booking', 'status': 'completed', 'name': '이숙자', 'phoneMasked': '010-****-9999', 'region': '일산동구 백석동', 'symptoms': '뇌졸중 후 보행 재활', 'wishTime': '오전', 'passName': '10회권', 'passId': 'p10', 'dateIso': TODAY, 'time': '09:00', 'teacher': '김하늘', 'receivedAt': TODAY + 'T07:00:00+09:00'},
            {'id': 'TB4', 'kind': 'booking', 'status': 'confirmed', 'name': '박지호', 'phoneMasked': '010-****-4444', 'region': '파주시 야당동', 'symptoms': '허리 디스크 · 오래 앉으면 통증', 'wishTime': '내일 오후', 'passName': '4회권', 'passId': 'p4', 'dateIso': (datetime.now(KST) + timedelta(days=2)).strftime('%Y-%m-%d'), 'time': '14:00', 'teacher': '김하늘', 'receivedAt': TODAY + 'T08:40:00+09:00'}
        ],
        'mine': {'ok': True, 'count': 1, 'items': [
            {'id': 'TC9', 'kind': 'teacher', 'status': 'approved', 'name': '김하늘', 'license': '작업치료사', 'career': '4~6년', 'careerYears': 10, 'field': '뇌졸중·신경계', 'districts': ['파주시'], 'region': '파주시', 'days': ['화', '목'], 'times': ['오전'], 'intro': '뇌졸중 후 일상동작 회복을 돕습니다.', 'receivedAt': TODAY + 'T09:00:00+09:00'}
        ]},
        'teachers': {'ok': True, 'count': 1, 'items': [
            {'id': 'TC9', 'name': '김하늘', 'license': '작업치료사', 'field': '뇌졸중·신경계', 'career': '10년', 'districts': ['파주시'], 'days': ['화', '목'], 'times': ['오전'], 'intro': '뇌졸중 후 일상동작 회복을 돕습니다.', 'verified': {'identity': True, 'license': True, 'career': True}, 'insuranceChecked': False, 'approvedAt': TODAY + 'T10:00:00+09:00'}
        ]},
        'records': [
            {'id': 'RC1', 'bookingId': 'TB3', 'kind': 'journal', 'date': TODAY, 'visitDate': TODAY, 'at': TODAY + 'T09:50:00+09:00', 'pain': 2, 'condition': 4, 'activities': ['걷기', '계단'], 'note': '계단 오를 때 무릎 흔들림이 줄었어요.', 'nextFocus': '균형'}
        ],
        'chat': {'TB1': [{'id': 'CM1', 'from': 'patient', 'text': '오늘 14시 방문 때 준비할 게 있을까요?', 'at': TODAY + 'T09:30:00+09:00'}], 'TB4': []},
        'calls': []
    }


class Mock:
    def __init__(self, db):
        self.db = db
        self.teacher_required = False
        self.verify_ok = True
        self.unauth = False

    async def handle(self, route):
        req = route.request
        url = req.url
        method = req.method
        path = url.split('sslip.io', 1)[1].split('?', 1)[0]
        qs = url.split('?', 1)[1] if '?' in url else ''
        body = None
        try:
            body = json.loads(req.post_data) if req.post_data else None
        except Exception:
            body = req.post_data
        headers = req.headers
        self.db['calls'].append({'method': method, 'path': path, 'qs': qs, 'body': body, 'headers': headers})
        status, out = self.route(method, path, qs, body, headers)
        await route.fulfill(status=status, content_type='application/json', body=json.dumps(out, ensure_ascii=False))

    def route(self, method, path, qs, body, headers):
        db = self.db
        if path == '/health':
            return 200, {'ok': True, 'service': 'ttokttok-sms-relay', 'version': '2.14', 'time': TODAY + 'T19:30:00+09:00', 'today_sent': 0, 'daily_cap': 45, 'pay': {'enabled': True, 'key_configured': True}}
        if path == '/api/otp/send' and method == 'POST':
            return 200, {'ok': True, 'sent': True}
        if path == '/api/otp/verify' and method == 'POST':
            if not self.verify_ok:
                return 200, {'ok': True, 'verified': False, 'error': 'code_mismatch', 'attempts_left': 3}
            return 200, {'ok': True, 'verified': True, 'token': 'utok-teacher', 'admin': False, 'role': 'user', 'expires_in': 1800}
        tok = headers.get('x-user-token') or ''
        phone = (headers.get('x-user-phone') or '').replace('-', '')
        if path == '/api/bookings':
            if self.unauth or not tok:
                return 401, {'ok': False, 'error': 'auth_required'}
            if self.teacher_required or phone == '01099998888':
                return 403, {'ok': False, 'error': 'teacher_required'}
            return 200, {'ok': True, 'count': len(db['bookings']), 'items': db['bookings']}
        if path == '/api/intake/mine' and method == 'POST':
            if not tok or not body or body.get('token') != tok:
                return 401, {'ok': False, 'error': 'auth_required'}
            return 200, db['mine']
        if path == '/api/teachers/approved':
            return 200, db['teachers']
        if path == '/api/records':
            if method == 'GET':
                bid = ''
                for part in qs.split('&'):
                    if part.startswith('bookingId='):
                        bid = part.split('=', 1)[1]
                recs = [r for r in db['records'] if not bid or r.get('bookingId') == bid]
                return 200, {'ok': True, 'count': len(recs), 'records': recs}
            if method == 'POST':
                if self.teacher_required:
                    return 403, {'ok': False, 'error': 'teacher_required'}
                bid = body.get('bookingId')
                bk = next((b for b in db['bookings'] if b['id'] == bid), None)
                if not bk:
                    return 404, {'ok': False, 'error': 'not_found'}
                rec = dict(body)
                rec.update({'id': 'RC' + str(len(db['records']) + 10), 'at': TODAY + 'T19:40:00+09:00', 'author': 'teacher'})
                db['records'].append(rec)
                completed = False
                if rec.get('kind') == 'journal' and bk['status'] == 'confirmed':
                    bk['status'] = 'completed'
                    completed = True
                return 200, {'ok': True, 'id': rec['id'], 'kind': rec.get('kind'), 'record': rec, 'booking': {'id': bid, 'status': 'completed' if (completed or bk['status'] in ('completed', 'done')) else bk['status']}}
        if path == '/api/chat/messages':
            if method == 'GET':
                bid = ''
                for part in qs.split('&'):
                    if part.startswith('bookingId='):
                        bid = part.split('=', 1)[1]
                msgs = db['chat'].get(bid, [])
                return 200, {'ok': True, 'bookingId': bid, 'count': len(msgs), 'messages': msgs}
            if method == 'POST':
                bid = body.get('bookingId')
                text = (body.get('text') or '').strip()
                if not text:
                    return 400, {'ok': False, 'error': 'text_required'}
                msg = {'id': 'CM' + str(len(db['chat'].get(bid, [])) + 1), 'from': 'teacher', 'text': text, 'at': TODAY + 'T19:44:00+09:00'}
                db['chat'].setdefault(bid, []).append(msg)
                return 200, {'ok': True, 'message': msg}
        if path == '/api/intake/list':
            return 401, {'ok': False, 'error': 'admin_required'}
        return 200, {'ok': True, 'items': [], 'count': 0}


def calls(db, path, method=None):
    return [c for c in db['calls'] if c['path'] == path and (method is None or c['method'] == method)]


async def new_ctx(browser, w=390, h=844, init_script=None):
    ctx = await browser.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR', timezone_id='Asia/Seoul')
    await ctx.add_init_script(WD_FALSE)
    if init_script:
        await ctx.add_init_script(init_script)
    return ctx


async def new_page(ctx, mock, errs_out=None):
    pg = await ctx.new_page()
    errs = errs_out if errs_out is not None else []
    pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
    pg.on('console', lambda m: errs.append('console: ' + m.text) if m.type == 'error' else None)
    await pg.route('**/*sslip.io/**', mock.handle)
    pg._errs = errs
    return pg


async def shot(pg, name):
    try:
        await pg.screenshot(path=os.path.join(SHOT_DIR, name))
    except Exception as e:
        print('shot fail', name, e)


async def overflow(pg):
    return await pg.evaluate("""() => {
      const de = document.documentElement, sc = document.getElementById('opsScroll'), scr = document.getElementById('opsScreen');
      return { doc: de.scrollWidth - de.clientWidth, scroll: sc.scrollWidth - sc.clientWidth, screen: scr.scrollWidth - scr.clientWidth };
    }""")


async def overlap_report(pg, sel_groups):
    return await pg.evaluate("""(groups) => {
      const out = [];
      for (const [label, sel] of groups) {
        const els = [...document.querySelectorAll(sel)].filter(e => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0; });
        for (let i = 0; i < els.length; i++) for (let j = i + 1; j < els.length; j++) {
          const a = els[i].getBoundingClientRect(), b = els[j].getBoundingClientRect();
          const ix = Math.max(0, Math.min(a.right, b.right) - Math.max(a.left, b.left));
          const iy = Math.max(0, Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top));
          const area = ix * iy;
          if (area > 4) out.push([label, i, j, Math.round(area)]);
        }
      }
      return out;
    }""", sel_groups)


async def contrast_many(pg, pairs):
    js = "(arr) => { " + CONTRAST_FN + """
      const out = [];
      for (const [label, sel] of arr) {
        const e = document.querySelector(sel);
        if (!e) { out.push([label, null]); continue; }
        const cs = getComputedStyle(e); const bg = bgOf(e);
        out.push([label, ratio(cs.color, bg)]);
      }
      return out;
    }"""
    return await pg.evaluate(js, pairs)


async def wait_until(pg, expr, timeout=5000, interval=100):
    """CSP(unsafe-eval 없음) 환경에서 wait_for_function 대신 evaluate 로 폴링한다."""
    loop = asyncio.get_event_loop()
    end = loop.time() + timeout / 1000.0
    while loop.time() < end:
        try:
            if await pg.evaluate(expr):
                return True
        except Exception:
            pass
        await asyncio.sleep(interval / 1000.0)
    return False


async def main():
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT), '--bind', '127.0.0.1'], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    await asyncio.sleep(1)
    all_errs = []
    try:
        # ── 0. 산출물 ────────────────────────────────────────────────
        for f in ('index.html', 'ops.html', 'demo.html'):
            try:
                with urllib.request.urlopen(BASE + f, timeout=15) as r:
                    body = r.read().decode('utf-8', 'ignore')
                    chk(f'0 HTTP 200 · {f} · meta v257', r.status == 200 and '<meta name="app-version" content="v257">' in body, r.status)
                    if f == 'ops.html':
                        chk('0 ops.html — 경량 번들(≤420KB) · 선생님 페이지 v257 5탭 탑재 · 선생님 스텁 문구 0 · v158 흔적 0 · CSP(relay 허용)',
                            len(body.encode('utf-8')) <= 420000 and 'id="tpGatePhone"' in body and 'var TP_TABS' in body and '똑똑쌤 선생님' in body and '서버 정산 원장 연동 준비 중' in body and
                            '선생님 페이지를 새로 준비하고 있어요' not in body and 'ops234' not in body and "connect-src 'self' https://49-247-132-133.sslip.io" in body,
                            len(body.encode('utf-8')))
                    if f == 'demo.html':
                        chk('0 demo.html — 시연 가드(__TT_DEMO156__ · DEMO_BLOCKED) · v257 · ≤440KB', '__TT_DEMO156__' in body and 'DEMO_BLOCKED' in body and len(body.encode('utf-8')) <= 440000, len(body.encode('utf-8')))
                    if f == 'index.html':
                        chk('0 index.html — 쿠폰 문구 통일(홈 캡슐 "신규 가입 무료 평가 쿠폰") · 옛 "첫 결제 시 무료 평가 쿠폰" 0 · ops.html?v=257 링크', '신규 가입 무료 평가 쿠폰' in body and '첫 결제 시 무료 평가 쿠폰' not in body and 'ops.html?v=257' in body)
            except Exception as e:
                chk(f'0 HTTP 200 · {f}', False, e)

        async with async_playwright() as p:
            browser = await p.chromium.launch(args=['--no-sandbox'])

            # ═════════════════════════════════════════════════════════
            # A. 선생님 OTP 게이트 → 오늘 탭
            # ═════════════════════════════════════════════════════════
            db = base_db()
            mock = Mock(db)
            ctx = await new_ctx(browser)
            errs = []
            pg = await new_page(ctx, mock, errs)
            await pg.goto(BASE + 'ops.html?v=257#screen=tp-home', wait_until='domcontentloaded')
            await pg.wait_for_timeout(700)
            st = await pg.evaluate("""() => ({
              screen: document.getElementById('opsApp').getAttribute('data-screen'),
              tabOn: document.getElementById('opsTabbar').classList.contains('on'),
              h1: (document.getElementById('tpGateTitle') || {}).innerText || '',
              phone: !!document.getElementById('tpGatePhone'),
              sendDis: (document.getElementById('tpGateSend') || {}).disabled,
              links: [...document.querySelectorAll('.op-gate .gate-links a')].map(a => a.getAttribute('href')),
              gateH: Math.round((document.querySelector('.op-gate') || {getBoundingClientRect: () => ({height: 0})}).getBoundingClientRect().height),
              stub: !!document.querySelector('.op-stub')
            })""")
            chk('A1 비인증 #screen=tp-home — 선생님 OTP 게이트(data-screen=tp-gate · 탭바 0 · 스텁 0) · "선생님으로 로그인해요" · 인증번호 받기 비활성 · 390×844 게이트가 화면을 채움',
                st['screen'] == 'tp-gate' and not st['tabOn'] and '로그인해요' in st['h1'] and st['phone'] and st['sendDis'] and st['gateH'] >= 844 and not st['stub'], st)
            chk('A2 게이트 링크 — 환자 앱 index.html?v=257 · 운영 콘솔 #screen=admin', st['links'] == ['index.html?v=257', '#screen=admin'], st['links'])

            await pg.fill('#tpGatePhone', '01012348577')
            await pg.wait_for_timeout(150)
            chk('A3 번호 입력 → "인증번호 받기" 활성', await pg.evaluate("document.getElementById('tpGateSend').disabled === false"))
            await pg.click('#tpGateSend')
            await pg.wait_for_selector('#tpOtpRow', timeout=4000)
            chk('A4 인증번호 받기 → POST /api/otp/send · 6칸 입력 화면', len(calls(db, '/api/otp/send', 'POST')) == 1 and await pg.evaluate("document.querySelectorAll('#tpOtpRow input').length === 6"))
            for i, dgt in enumerate('123456'):
                await pg.fill(f'#tpOtpRow input[data-tp-otp="{i}"]', dgt)
            await pg.wait_for_timeout(80)
            mock.verify_ok = False
            await pg.click('#tpGateVerify')
            await pg.wait_for_timeout(500)
            e1 = await pg.evaluate("(document.getElementById('tpGateErr') || {}).textContent || ''")
            chk('A5 인증번호 틀림 → "인증번호가 맞지 않아요" 안내 · 게이트 유지', '맞지 않아요' in e1 and await pg.evaluate("document.getElementById('opsApp').getAttribute('data-screen')") == 'tp-gate', e1)
            mock.verify_ok = True
            for i, dgt in enumerate('123456'):
                await pg.fill(f'#tpOtpRow input[data-tp-otp="{i}"]', dgt)
            await pg.click('#tpGateVerify')
            await wait_until(pg, "document.getElementById('opsApp').getAttribute('data-screen') === 'tp-today'", 5000)
            await pg.wait_for_timeout(500)
            a4 = await pg.evaluate("""() => ({
              screen: document.getElementById('opsApp').getAttribute('data-screen'),
              tabs: [...document.querySelectorAll('#opsTabbar .tab')].map(b => b.getAttribute('aria-label')),
              sel: (document.querySelector('#opsTabbar .tab[aria-selected="true"]') || {}).textContent || '',
              sess: JSON.parse(localStorage.getItem('ttokttok_auth_session_v1') || 'null'),
              kpi: [...document.querySelectorAll('.op-kpi .k-val')].map(x => x.textContent.trim())
            })""")
            bcall = calls(db, '/api/bookings', 'GET')
            chk('A6 OTP 통과 → 선생님 페이지 오늘 탭 · 5탭 캡슐 바[오늘·일정·환자·정산·내 정보] · ttokttok_auth_session_v1 저장 · GET /api/bookings(X-User-Token·X-User-Phone)',
                a4['screen'] == 'tp-today' and a4['tabs'] == ['오늘', '일정', '환자', '정산', '내 정보'] and '오늘' in a4['sel'] and a4['sess'] and a4['sess']['token'] == 'utok-teacher' and a4['sess']['phone'] == '01012348577' and
                len(bcall) >= 1 and (bcall[0]['headers'].get('x-user-token') == 'utok-teacher') and (bcall[0]['headers'].get('x-user-phone') == '01012348577'), [a4['tabs'], a4.get('sess'), bcall[:1]])
            chk('A7 오늘 KPI(실데이터) — [오늘 방문:2, 대기 요청:1, 작성할 일지:1, 이번 달 정산:7만원] · 정직 안내(회당 70,000원 · 원장 연동 준비 중)', a4['kpi'] == ['2', '1', '1', '7만원'] and '회당 70,000원' in await pg.inner_text('#opsScreen'), a4['kpi'])

            # ═════════════════════════════════════════════════════════
            # B. 오늘 탭 — 오늘 방문 · 대기 요청 · 수락/거절 · 방문 시작 · 바로 가기
            # ═════════════════════════════════════════════════════════
            tinfo = await pg.evaluate("""() => ({
              cards: document.querySelectorAll('.tp-vcard').length,
              times: [...document.querySelectorAll('.tp-vcard .tp-vtime')].map(x => x.textContent),
              start: !!document.querySelector('[data-tp-act="visit-start"][data-id="TB1"]'),
              accept: !!document.querySelector('[data-tp-act="accept"][data-id="TB2"]'),
              reject: !!document.querySelector('[data-tp-act="reject"][data-id="TB2"]'),
              links: [...document.querySelectorAll('.tp-link')].map(a => [a.textContent.trim(), a.getAttribute('href')]),
              img: [...document.querySelectorAll('.tp-vcard .tp-vname')].map(b => b.textContent)
            })""")
            chk('B1 오늘 탭 — 오늘 방문 카드 2(이숙자 09:00 · 박지호 14:00) · 대기 요청 카드 1(김민은 · 수락·거절) · 바로 가기(환자 앱 index.html?v=257 · 운영 콘솔 #screen=admin)',
                tinfo['cards'] == 3 and '09:00' in tinfo['times'] and '14:00' in tinfo['times'] and tinfo['start'] and tinfo['accept'] and tinfo['reject'] and
                tinfo['links'] == [['환자 앱', 'index.html?v=257'], ['운영 콘솔', '#screen=admin']], tinfo)
            await shot(pg, 'v257-tp-home-390.png')

            await pg.click('[data-tp-act="accept"][data-id="TB2"]')
            await pg.wait_for_timeout(350)
            acc = await pg.evaluate("""() => ({ kpi: [...document.querySelectorAll('.op-kpi .k-val')].map(x => x.textContent.trim()),
              loc: JSON.parse(localStorage.getItem('ttokttok_tp_local_v253') || '{}'), toast: document.getElementById('opsToast').textContent })""")
            chk('B2 대기 요청 수락 → 이 기기 저장(decisions.TB2=accepted) · KPI 대기 요청 0 · 오늘 방문 3 · 토스트 "수락했어요"',
                acc['loc'].get('decisions', {}).get('TB2') == 'accepted' and acc['kpi'][0] == '3' and acc['kpi'][1] == '0' and '수락' in acc['toast'], acc)
            await pg.click('[data-tp-act="visit-start"][data-id="TB1"]')
            await pg.wait_for_timeout(350)
            vs = await pg.evaluate("""() => ({ loc: JSON.parse(localStorage.getItem('ttokttok_tp_local_v253') || '{}'), txt: document.getElementById('opsScreen').innerText })""")
            chk('B3 방문 시작 → 이 기기 저장(visits.TB1=started) · "방문 중" 표시 · "2분 일지 쓰기" 버튼', vs['loc'].get('visits', {}).get('TB1') == 'started' and '방문 중' in vs['txt'] and '2분 일지 쓰기' in vs['txt'])

            # ═════════════════════════════════════════════════════════
            # C. 일정 탭 — 월간 달력 · 날짜 탭 · 마감/예외일 · 정기 스케줄 편집
            # ═════════════════════════════════════════════════════════
            await pg.click('[data-tp-tab="schedule"]')
            await pg.wait_for_timeout(450)
            cal = await pg.evaluate("""() => ({
              screen: document.getElementById('opsApp').getAttribute('data-screen'),
              title: (document.getElementById('tpCalTitle') || {}).textContent || '',
              days: document.querySelectorAll('.tp-cal-day').length,
              sel: document.querySelectorAll('.tp-cal-day.is-sel').length,
              dots: document.querySelectorAll('.tp-cal-day .tp-cal-dots i').length,
              dayTitle: (document.getElementById('tpCalDayTitle') || {}).textContent || '',
              rows: document.querySelectorAll('.tp-vrow').length,
              reg: !!document.querySelector('[data-tp-act="regular-open"]'),
              next: !!document.querySelector('[data-tp-month="1"]'), prev: !!document.querySelector('[data-tp-month="-1"]')
            })""")
            chk('C1 일정 탭 — 월간 달력(날짜 칸 ≥28 · 이전/다음 달 · 오늘) · 오늘 선택(is-sel) · 예약·요청 점(•) · 달력 바로 아래 선택 날짜 상세 카드(' + cal['dayTitle'] + ') · 예약 3건',
                cal['screen'] == 'tp-schedule' and cal['days'] >= 28 and cal['sel'] == 1 and cal['dots'] >= 1 and '오늘' in cal['dayTitle'] and cal['rows'] == 3 and cal['next'] and cal['prev'] and '년' in cal['title'], cal)
            await shot(pg, 'v257-tp-schedule-390.png')

            # 다른 날짜 탭 → 상세 카드 변경(일정 없는 날)
            other = await pg.evaluate("""() => { const b = [...document.querySelectorAll('.tp-cal-day')].find(x => !x.classList.contains('is-today') && !x.classList.contains('is-sel') && !x.querySelector('.tp-cal-dots i')); if (b) { b.click(); return b.getAttribute('data-tp-day'); } return ''; }""")
            await pg.wait_for_timeout(350)
            dd = await pg.evaluate("""() => ({ t: (document.getElementById('tpCalDayTitle') || {}).textContent || '', txt: document.getElementById('opsScreen').innerText })""")
            chk('C2 다른 날짜 탭 → 달력 바로 아래 상세 카드가 그 날짜로 바뀜 · 일정 없으면 "이 날은 예약·요청이 없어요"', bool(other) and '요일' in dd['t'] and '이 날은 예약·요청이 없어요' in dd['txt'], [other, dd['t']])
            await pg.click('[data-tp-act="cal-today"]')
            await pg.wait_for_timeout(300)
            await pg.click('[data-tp-act="day-closed"]')
            await pg.wait_for_timeout(300)
            dc = await pg.evaluate("""() => ({ loc: JSON.parse(localStorage.getItem('ttokttok_tp_local_v253') || '{}'), pressed: document.querySelector('[data-tp-act="day-closed"]').getAttribute('aria-pressed'), toast: document.getElementById('opsToast').textContent })""")
            chk('C3 날짜 마감 → 이 기기 저장(dayStatus[오늘]=closed) · aria-pressed=true · 토스트 · "마감·예외일은 이 기기에 저장" 안내', dc['loc'].get('dayStatus', {}).get(TODAY) == 'closed' and dc['pressed'] == 'true' and '마감' in dc['toast'])
            await pg.click('[data-tp-act="day-exception"]')
            await pg.wait_for_timeout(300)
            de = await pg.evaluate("() => JSON.parse(localStorage.getItem('ttokttok_tp_local_v253') || '{}').dayStatus || {}")
            chk('C4 예외일 지정 → dayStatus[오늘]=exception(마감 해제)', de.get(TODAY) == 'exception', de)

            t0 = await pg.inner_text('#tpCalTitle')
            await pg.click('[data-tp-month="1"]')
            await pg.wait_for_timeout(300)
            t1 = await pg.inner_text('#tpCalTitle')
            await pg.click('[data-tp-month="-1"]')
            await pg.wait_for_timeout(300)
            t2 = await pg.inner_text('#tpCalTitle')
            chk('C5 달력 이전/다음 달 이동 · "오늘" 버튼으로 복귀', t0 != t1 and t0 == t2, [t0, t1, t2])

            await pg.click('[data-tp-act="regular-open"]')
            await pg.wait_for_timeout(400)
            rs = await pg.evaluate("""() => ({ on: document.getElementById('opsSheet').classList.contains('on'), title: document.getElementById('opsSheetTitle').textContent,
              days: document.querySelectorAll('#opsSheetBody [data-tp-pick="rday"]').length, times: document.querySelectorAll('#opsSheetBody [data-tp-pick="rtime"]').length,
              pre: [...document.querySelectorAll('#opsSheetBody [data-tp-pick="rday"][aria-pressed="true"]')].map(b => b.getAttribute('data-v')).join(','),
              note: document.getElementById('opsSheetBody').innerText })""")
            chk('C6 정기 스케줄 편집 시트 — 요일 7칩(지원서 화·목 기본 선택) · 시간대 3칩(오전·오후·저녁) · 저장 버튼 · "이 기기에만 저장" 안내',
                rs['on'] and rs['title'] == '정기 스케줄 편집' and rs['days'] == 7 and rs['times'] == 3 and rs['pre'] == '화,목' and '이 기기에만 저장' in rs['note'], rs)
            await pg.click('#opsSheetBody [data-tp-pick="rday"][data-v="수"]')
            await pg.click('#opsSheetBody [data-tp-pick="rtime"][data-v="오후"]')
            await pg.click('#opsSheetFoot [data-tp-act="save-regular"]')
            await pg.wait_for_timeout(450)
            rg = await pg.evaluate("""() => ({ on: document.getElementById('opsSheet').classList.contains('on'), loc: JSON.parse(localStorage.getItem('ttokttok_tp_local_v253') || '{}'), txt: document.getElementById('opsScreen').innerText })""")
            chk('C7 정기 스케줄 저장 → regular.days 화·목·수 · regular.times 오전·오후 · 시트 닫힘 · 화면 표시',
                (not rg['on']) and sorted(rg['loc'].get('regular', {}).get('days', [])) == sorted(['화', '목', '수']) and sorted(rg['loc'].get('regular', {}).get('times', [])) == sorted(['오전', '오후']) and '정기 스케줄' in rg['txt'], rg['loc'].get('regular'))

            # ═════════════════════════════════════════════════════════
            # D. 환자 탭 — 목록 → 환자 상세 시트 → 일지 · 평가 · 메시지 · 고정 스케줄
            # ═════════════════════════════════════════════════════════
            await pg.click('[data-tp-tab="patients"]')
            await pg.wait_for_timeout(450)
            pl = await pg.evaluate("""() => ({ screen: document.getElementById('opsApp').getAttribute('data-screen'), rows: document.querySelectorAll('#opsScreen .tp-prow').length,
              names: [...document.querySelectorAll('#opsScreen .tp-prow .r-name')].map(x => x.textContent), txt: document.getElementById('opsScreen').innerText })""")
            chk('D1 환자 탭 — 담당 환자 목록 2명(박지호·이숙자·김민은 중 중복 묶음) · 아바타·방문 N회·다음 방문 · 탭 → 환자 상세', pl['screen'] == 'tp-patients' and pl['rows'] == 3 and '박지호 님' in pl['names'] and '이숙자 님' in pl['names'], pl)
            await shot(pg, 'v257-tp-patients-390.png')

            await pg.click('#opsScreen .tp-prow')
            await pg.wait_for_timeout(450)
            ps = await pg.evaluate("""() => ({ on: document.getElementById('opsSheet').classList.contains('on'), title: document.getElementById('opsSheetTitle').textContent,
              txt: document.getElementById('opsSheetBody').innerText, hub: [...document.querySelectorAll('#opsSheetBody .tp-hubbtn b')].map(b => b.textContent) })""")
            chk('D2 환자 상세 시트 — 환자 정보(연락처·방문 지역·증상·이용권·다음 방문) · 2단계 허브 [일지 보기 · 2분 일지 작성 · 평가 눈금 · 고정 스케줄 · 1:1 메시지 · 보호자 리포트]',
                ps['on'] and '박지호' in ps['title'] and '010-****-4444' in ps['txt'] and '파주시 야당동' in ps['txt'] and '허리 디스크' in ps['txt'] and
                ps['hub'] == ['일지 보기', '2분 일지 작성', '평가 눈금', '고정 스케줄', '1:1 메시지', '보호자 리포트'], ps['hub'])

            # 일지 보기
            await pg.click('#opsSheetBody [data-tp-open="journal-view"]')
            await pg.wait_for_timeout(700)
            jv = await pg.evaluate("""() => ({ title: document.getElementById('opsSheetTitle').textContent, txt: document.getElementById('opsSheetBody').innerText,
              foot: document.getElementById('opsSheetFoot').innerText })""")
            chk('D3 일지 보기 시트 — GET /api/records?bookingId= · 기록 없으면 정직 빈 상태 · 하단 "2분 일지 작성" 버튼 · 뒤로 "박지호 상세로"',
                '방문 일지' in jv['title'] and '아직 기록이 없어요' in jv['txt'] and '2분 일지 작성' in jv['foot'] and '박지호 상세로' in jv['txt'] and len(calls(db, '/api/records', 'GET')) >= 1, jv['title'])

            # 2분 일지 작성
            await pg.click('#opsSheetFoot [data-tp-open="journal"]')
            await pg.wait_for_timeout(450)
            js = await pg.evaluate("""() => ({ title: document.getElementById('opsSheetTitle').textContent,
              pain: document.querySelectorAll('#opsSheetBody [data-tp-set="pain"]').length, cond: document.querySelectorAll('#opsSheetBody [data-tp-set="cond"]').length,
              act: document.querySelectorAll('#opsSheetBody [data-tp-set="act"]').length, focus: document.querySelectorAll('#opsSheetBody [data-tp-set="focus"]').length,
              note: !!document.getElementById('tpJNote'), dis: document.getElementById('tpJournalSave').disabled })""")
            chk('D4 2분 일지 시트 — 통증 1~5칩 · 컨디션 1~5칩 · 수행 동작 6칩(다중) · 특이사항 입력 · 다음 포커스 5칩 · 선택 전 저장 비활성',
                js['title'] == '2분 일지' and js['pain'] == 5 and js['cond'] == 5 and js['act'] == 6 and js['focus'] == 5 and js['note'] and js['dis'], js)
            await pg.click('#opsSheetBody [data-tp-set="pain"][data-v="3"]')
            await pg.click('#opsSheetBody [data-tp-set="cond"][data-v="4"]')
            await pg.click('#opsSheetBody [data-tp-set="act"][data-v="걷기"]')
            await pg.click('#opsSheetBody [data-tp-set="act"][data-v="계단"]')
            await pg.click('#opsSheetBody [data-tp-set="focus"][data-v="균형"]')
            await pg.fill('#tpJNote', '계단 오를 때 무릎 흔들림이 줄었어요')
            await pg.wait_for_timeout(150)
            chk('D5 칩 선택 → 통증·컨디션 선택 후 저장 활성 · 수행 동작 다중 선택', await pg.evaluate("document.getElementById('tpJournalSave').disabled === false"))
            await pg.click('#tpJournalSave')
            await wait_until(pg, "document.getElementById('opsSheetTitle').textContent.includes('방문 일지') && document.getElementById('opsSheetBody').innerText.includes('통증 3/5')", 5000)
            jpost = [c for c in calls(db, '/api/records', 'POST') if (c['body'] or {}).get('kind') == 'journal']
            jt = await pg.inner_text('#opsSheetBody')
            chk('D6 일지 저장 → POST /api/records{kind:journal, bookingId:TB1, pain:3, condition:4, activities:[걷기,계단], note, nextFocus:균형} · 저장 후 일지 보기로 전환 · 통증 3/5 · 컨디션 4/5',
                len(jpost) == 1 and jpost[0]['body'].get('bookingId') == 'TB1' and jpost[0]['body'].get('pain') == 3 and jpost[0]['body'].get('condition') == 4 and
                jpost[0]['body'].get('activities') == ['걷기', '계단'] and jpost[0]['body'].get('nextFocus') == '균형' and '계단 오를 때' in jpost[0]['body'].get('note', '') and
                '통증 3/5' in jt and '컨디션 4/5' in jt, jpost)

            # 평가 눈금 슬라이더
            await pg.click('#opsSheetBody [data-tp-open="patient"]')
            await pg.wait_for_timeout(450)
            await pg.click('#opsSheetBody [data-tp-open="eval"]')
            await pg.wait_for_timeout(450)
            ev = await pg.evaluate("""() => ({ title: document.getElementById('opsSheetTitle').textContent,
              sliders: [...document.querySelectorAll('#opsSheetBody input[type="range"][data-tp-score]')].map(i => i.getAttribute('data-tp-score')),
              min: document.querySelector('#opsSheetBody input[type="range"]').min, max: document.querySelector('#opsSheetBody input[type="range"]').max,
              phase: !!document.querySelector('#opsSheetBody [data-tp-set="phase"][data-v="follow"]'), save: !!document.getElementById('tpEvalSave') })""")
            chk('D7 평가 눈금 시트 — 슬라이더 4(통증·움직임·균형·일상동작 0~10) · 초기/추후 평가 · 저장 버튼',
                ev['title'] == '평가 눈금' and ev['sliders'] == ['pain', 'motion', 'balance', 'adl'] and ev['min'] == '0' and ev['max'] == '10' and ev['phase'] and ev['save'], ev)
            await pg.evaluate("""() => { const set = (k, v) => { const el = document.getElementById('tpScore_' + k); el.value = String(v); el.dispatchEvent(new Event('input', { bubbles: true })); };
              set('pain', 7); set('balance', 3); set('motion', 6); set('adl', 4); }""")
            await pg.wait_for_timeout(120)
            chk('D8 슬라이더 이동 → 값 표시 갱신(통증 7 · 균형 3)', await pg.evaluate("document.querySelector('[data-tp-scoreval=\"pain\"]').textContent === '7' && document.querySelector('[data-tp-scoreval=\"balance\"]').textContent === '3'"))
            await pg.click('#tpEvalSave')
            await wait_until(pg, "document.getElementById('opsSheetTitle').textContent.includes('방문 일지') && !!document.querySelector('#opsSheetBody .tp-evallist')", 5000)
            epost = [c for c in calls(db, '/api/records', 'POST') if (c['body'] or {}).get('kind') == 'assessment']
            evtxt = await pg.inner_text('#opsSheetBody')
            chk('D9 평가 저장 → POST /api/records{kind:assessment, scores:{pain:7, motion:6, balance:3, adl:4}, phase:eval} · 일지 보기 평가 기록 표시',
                len(epost) == 1 and epost[0]['body'].get('scores') == {'pain': 7, 'motion': 6, 'balance': 3, 'adl': 4} and epost[0]['body'].get('phase') == 'eval' and '평가 기록' in evtxt and '초기 평가' in evtxt, epost)

            # 1:1 메시지
            await pg.click('#opsSheetBody [data-tp-open="patient"]')
            await pg.wait_for_timeout(450)
            await pg.click('#opsSheetBody [data-tp-open="chat"]')
            await pg.wait_for_timeout(700)
            ch = await pg.evaluate("""() => ({ title: document.getElementById('opsSheetTitle').textContent, msgs: document.querySelectorAll('#opsSheetBody .op-msg').length,
              dis: document.querySelector('#opsSheetBody [data-tp-act="chat-send"]').disabled, txt: document.getElementById('opsSheetBody').innerText })""")
            chk('D10 1:1 메시지 시트 — GET /api/chat/messages?bookingId=TB1 · 환자 메시지 버블 1 · 입력 전 보내기 비활성', '1:1 메시지' in ch['title'] and ch['msgs'] == 1 and ch['dis'] and '준비할 게' in ch['txt'], ch)
            await pg.fill('#tpChatInput', '네, 편한 복장으로 계세요')
            await pg.wait_for_timeout(120)
            await pg.click('#opsSheetBody [data-tp-act="chat-send"]')
            await wait_until(pg, "document.querySelectorAll('#opsSheetBody .op-msg').length === 2", 5000)
            mp = calls(db, '/api/chat/messages', 'POST')
            chk('D11 답장 전송 → POST /api/chat/messages{bookingId:TB1, text} · 말풍선 2개(환자·선생님) · 입력창 비움',
                len(mp) == 1 and mp[0]['body'].get('bookingId') == 'TB1' and mp[0]['body'].get('text') == '네, 편한 복장으로 계세요' and await pg.evaluate("document.getElementById('tpChatInput').value === ''"), mp)

            # 고정 스케줄
            await pg.click('#opsSheetBody [data-tp-open="patient"]')
            await pg.wait_for_timeout(450)
            await pg.click('#opsSheetBody [data-tp-open="fixed"]')
            await pg.wait_for_timeout(450)
            fx = await pg.evaluate("""() => ({ title: document.getElementById('opsSheetTitle').textContent, days: document.querySelectorAll('#opsSheetBody [data-tp-pick="fday"]').length,
              times: document.querySelectorAll('#opsSheetBody [data-tp-pick="ftime"]').length, txt: document.getElementById('opsSheetBody').innerText })""")
            chk('D12 고정 스케줄 시트 — 요일 7칩 · 시간대 3칩 · 저장 · "이 기기에만 저장" 안내', fx['title'] == '고정 스케줄' and fx['days'] == 7 and fx['times'] == 3 and '이 기기에만 저장' in fx['txt'], fx)
            await pg.click('#opsSheetBody [data-tp-pick="fday"][data-v="화"]')
            await pg.click('#opsSheetBody [data-tp-pick="ftime"][data-v="오후"]')
            await pg.click('#opsSheetFoot [data-tp-act="save-fixed"]')
            await pg.wait_for_timeout(450)
            fxl = await pg.evaluate("() => JSON.parse(localStorage.getItem('ttokttok_tp_local_v253') || '{}').fixed || {}")
            fv = list(fxl.values())
            chk('D13 고정 스케줄 저장 → localStorage fixed[key] {days:[화], times:[오후]} · 시트 닫힘', len(fv) == 1 and fv[0].get('days') == ['화'] and fv[0].get('times') == ['오후'] and not await pg.evaluate("document.getElementById('opsSheet').classList.contains('on')"), fxl)

            # ═════════════════════════════════════════════════════════
            # E. 정산 탭
            # ═════════════════════════════════════════════════════════
            await pg.click('[data-tp-tab="settle"]')
            await pg.wait_for_timeout(450)
            se = await pg.evaluate("() => ({ screen: document.getElementById('opsApp').getAttribute('data-screen'), txt: document.getElementById('opsScreen').innerText.replace(/\\s+/g, ' ') })")
            chk('E1 정산 탭 — 이번 달 예정 정산(원장 연동 준비 중 정직 표시) · 방문 완료 N회 · 회당 70,000원 · D+3 · 지급 15일·말일 · 완료 내역 카드 · 가짜 확정 금액 0',
                se['screen'] == 'tp-settle' and '이번 달 예정 정산' in se['txt'] and '원장 연동 준비 중' in se['txt'] and '회당 수당' in se['txt'] and '70,000원' in se['txt'] and
                'D+3' in se['txt'] and '15일 · 말일' in se['txt'] and '완료 내역' in se['txt'] and '예정' in se['txt'] and '확정 완료' not in se['txt'], se['txt'][:200])
            await shot(pg, 'v257-tp-settle-390.png')

            # ═════════════════════════════════════════════════════════
            # F. 내 정보 탭 — 프로필 · 지원서 · 역할 전환 · 로그아웃
            # ═════════════════════════════════════════════════════════
            await pg.click('[data-tp-tab="my"]')
            await pg.wait_for_timeout(600)
            my = await pg.evaluate("""() => ({ screen: document.getElementById('opsApp').getAttribute('data-screen'), txt: document.getElementById('opsScreen').innerText.replace(/\\s+/g, ' '),
              apply: !!document.querySelector('#opsScreen a[href="index.html?v=257#/apply"]'),
              role: [...document.querySelectorAll('#opsScreen .op-roleswitch a')].map(a => a.getAttribute('href')),
              cur: (document.querySelector('#opsScreen .op-roleswitch [aria-selected="true"]') || {}).textContent || '',
              ver: (document.querySelector('.op-foot .ver') || {}).textContent || '' })""")
            chk('F1 내 정보 탭 — 프로필(김하늘 · 승인 완료 · 작업치료사 · 경력 10년 · 분야) · 활동 지역(파주시) · 검증 배지(면허 확인·경력 확인·보험 확인 중) · 선생님 지원서(index.html?v=257#/apply) · 역할 전환(환자 index.html?v=257 · 운영 #screen=admin · 선생님 현재) · "똑똑쌤 선생님 v257"',
                my['screen'] == 'tp-my' and '김하늘' in my['txt'] and '승인 완료' in my['txt'] and '작업치료사' in my['txt'] and '10년' in my['txt'] and '파주시' in my['txt'] and
                '면허 확인' in my['txt'] and '경력 확인' in my['txt'] and '보험 확인 중' in my['txt'] and my['apply'] and my['role'] == ['index.html?v=257', '#screen=admin'] and
                '선생님' in my['cur'] and my['ver'] == '똑똑쌤 선생님 v257', [my['role'], my['ver'], my['txt'][:140]])
            await shot(pg, 'v257-tp-my-390.png')

            await pg.click('#opsScreen [data-tp-open="guide"]')
            await pg.wait_for_timeout(400)
            gd = await pg.evaluate("() => ({ title: document.getElementById('opsSheetTitle').textContent, txt: document.getElementById('opsSheetBody').innerText })")
            chk('F2 공지·이용안내 시트 — 방문 60분 · 취소·환불 · 회당 70,000원 · D+3 · 15일·말일 · 배상책임보험 일괄 가입 예정 · 심사 2~3영업일', gd['title'] == '공지 · 이용안내' and '24시간 전' in gd['txt'] and '70,000원' in gd['txt'] and '15일 · 말일' in gd['txt'] and '일괄 가입 예정' in gd['txt'], gd['title'])
            await pg.click('#opsSheetClose')
            await pg.wait_for_timeout(350)
            await pg.click('#opsScreen [data-tp-open="settings"]')
            await pg.wait_for_timeout(400)
            st2 = await pg.evaluate("() => ({ title: document.getElementById('opsSheetTitle').textContent, txt: document.getElementById('opsSheetBody').innerText })")
            chk('F3 설정 시트 — 기기에 저장한 일정 초기화 · 알림(서버 연동 준비 중) · 앱 정보(똑똑쌤 선생님 v257)', st2['title'] == '설정' and '기기에 저장한 일정 초기화' in st2['txt'] and '준비 중' in st2['txt'] and 'v257' in st2['txt'], st2['title'])
            await pg.click('#opsSheetClose')
            await pg.wait_for_timeout(350)

            await pg.click('#opsScreen [data-tp-act="logout"]')
            await pg.wait_for_timeout(500)
            lo = await pg.evaluate("() => ({ screen: document.getElementById('opsApp').getAttribute('data-screen'), s: localStorage.getItem('ttokttok_auth_session_v1'), note: (document.querySelector('.gate-ok') || {}).textContent || '' })")
            chk('F4 로그아웃 → 선생님 게이트 복귀 · ttokttok_auth_session_v1 삭제 · "로그아웃했어요" 안내', lo['screen'] == 'tp-gate' and not lo['s'] and '로그아웃' in lo['note'], lo)

            # ═════════════════════════════════════════════════════════
            # G. 예외 — 선생님 계정 아님 · 401 · 네트워크 미연결
            # ═════════════════════════════════════════════════════════
            ctx_g = await new_ctx(browser, 390, 844,
                "try{ localStorage.setItem('ttokttok_auth_session_v1', JSON.stringify({token:'utok-user', phone:'01099998888', trust_until: Math.floor(Date.now()/1000)+86400})); }catch(e){}")
            eg = []
            mock_g = Mock(base_db())
            pgg = await new_page(ctx_g, mock_g, eg)
            await pgg.goto(BASE + 'ops.html?v=257#screen=tp-home', wait_until='domcontentloaded')
            await wait_until(pgg, "document.getElementById('opsApp').getAttribute('data-screen') === 'tp-notteacher'", 5000)
            pgg.wait_for_timeout(300)
            nt = await pgg.evaluate("""() => ({ txt: document.getElementById('opsScreen').innerText.replace(/\\s+/g, ' '), tabOn: document.getElementById('opsTabbar').classList.contains('on'),
              apply: !!document.querySelector('#opsScreen a[href="index.html?v=257#/apply"]'), logout: !!document.querySelector('#opsScreen [data-tp-act="logout"]') })""")
            chk('G1 선생님 계정 아님(403 teacher_required) — "선생님으로 등록되어 있지 않아요" · 지원서(index.html?v=257#/apply) · 환자 앱 · 다른 번호로 로그인 · 탭바 0',
                '등록되어 있지 않아요' in nt['txt'] and not nt['tabOn'] and nt['apply'] and nt['logout'], nt['txt'][:100])
            await ctx_g.close()

            # 401 → 게이트 만료 안내
            ctx_u = await new_ctx(browser, 390, 844,
                "try{ localStorage.setItem('ttokttok_auth_session_v1', JSON.stringify({token:'old-tok', phone:'01012348577', trust_until: Math.floor(Date.now()/1000)+86400})); }catch(e){}")
            eu = []
            mock_u = Mock(base_db())
            mock_u.unauth = True
            pgu = await new_page(ctx_u, mock_u, eu)
            await pgu.goto(BASE + 'ops.html?v=257#screen=tp-home', wait_until='domcontentloaded')
            await wait_until(pgu, "document.getElementById('opsApp').getAttribute('data-screen') === 'tp-gate'", 5000)
            u1 = await pgu.evaluate("() => ({ note: (document.querySelector('.gate-ok') || {}).textContent || '', s: localStorage.getItem('ttokttok_auth_session_v1') })")
            chk('G2 401 auth_required(세션 만료) → 게이트 복귀 · "로그인이 만료됐어요" 안내 · 세션 정리', '만료' in u1['note'] and not u1['s'], u1)
            await ctx_u.close()

            # 네트워크 미연결 — 정직 표시
            ctx_n = await new_ctx(browser, 390, 844,
                "try{ localStorage.setItem('ttokttok_auth_session_v1', JSON.stringify({token:'utok-teacher', phone:'01012348577', trust_until: Math.floor(Date.now()/1000)+86400})); }catch(e){}")
            pgn = await ctx_n.new_page()
            en = []
            pgn.on('pageerror', lambda e: en.append('pageerror: ' + str(e)))

            async def abort_route(route):
                await route.abort()
            await pgn.route('**/*sslip.io/**', abort_route)
            await pgn.goto(BASE + 'ops.html?v=257#screen=tp-home', wait_until='domcontentloaded')
            await pgn.wait_for_timeout(1500)
            ne = await pgn.evaluate("""() => ({ txt: document.getElementById('opsScreen').innerText.replace(/\\s+/g, ' '), err: !!document.querySelector('.op-error'), retry: !!document.querySelector('.op-error .btn') })""")
            chk('G3 서버 미연결(네트워크 실패) — "불러오지 못했어요" + 서버 안내 + 다시 시도 버튼(가짜 숫자 0)', ne['err'] and ne['retry'] and '불러오지 못했어요' in ne['txt'], ne)
            await ctx_n.close()

            # ═════════════════════════════════════════════════════════
            # H. 390×667 · 320×568 — 넘침 0 · 겹침 0 · 대비 AA · 콘솔 오류 0
            # ═════════════════════════════════════════════════════════
            for (w, h, tag) in ((390, 667, '390x667'), (320, 568, '320x568')):
                init2 = "try{ localStorage.setItem('ttokttok_auth_session_v1', JSON.stringify({token:'utok-teacher', phone:'01012348577', trust_until: Math.floor(Date.now()/1000)+86400})); }catch(e){}"
                ctx2 = await new_ctx(browser, w, h, init2)
                e2 = []
                mock2 = Mock(base_db())
                pg2 = await new_page(ctx2, mock2, e2)
                await pg2.goto(BASE + 'ops.html?v=257#screen=tp-home', wait_until='domcontentloaded')
                await wait_until(pg2, "document.getElementById('opsApp').getAttribute('data-screen') === 'tp-today'", 5000)
                await pg2.wait_for_timeout(600)
                worst = 0
                for tab in ('today', 'schedule', 'patients', 'settle', 'my'):
                    await pg2.click(f'[data-tp-tab="{tab}"]')
                    await pg2.wait_for_timeout(400)
                    ov = await overflow(pg2)
                    worst = max(worst, ov['doc'], ov['scroll'], ov['screen'])
                    if tag == '390x667' and tab == 'today':
                        await shot(pg2, 'v257-tp-home-390x667.png')
                chk(f'H1 {tag} — 선생님 5탭 가로 넘침 0 (문서·스크롤·화면)', worst <= 0, worst)
                await pg2.click('[data-tp-tab="today"]')
                await pg2.wait_for_timeout(350)
                ovl = await overlap_report(pg2, [['tabbar tabs', '#opsTabbar .tab'], ['kpi cells', '.op-kpi .cell'], ['visit cards', '.tp-vcard'], ['top row', '.tp-vcard .tp-vtop']])
                await pg2.click('[data-tp-tab="schedule"]')
                await pg2.wait_for_timeout(350)
                ovl += await overlap_report(pg2, [['cal days', '.tp-cal-day'], ['cal head', '.tp-cal-nav, .tp-cal-title, .tp-cal-today'], ['day ops', '.tp-dayops .tp-btn'], ['reg chips', '.tp-regv .tp-chipbtn']])
                await pg2.click('[data-tp-tab="patients"]')
                await pg2.wait_for_timeout(350)
                ovl += await overlap_report(pg2, [['patient rows', '.tp-prow'], ['head', '.op-head h1, .op-head .iconbtn']])
                await pg2.click('[data-tp-tab="settle"]')
                await pg2.wait_for_timeout(350)
                ovl += await overlap_report(pg2, [['sum cells', '.op-sum-grid .c'], ['done cards', '.tp-donecard']])
                await pg2.click('[data-tp-tab="my"]')
                await pg2.wait_for_timeout(450)
                ovl += await overlap_report(pg2, [['profile badges', '.tp-badges .op-pill'], ['roleswitch', '.op-roleswitch a, .op-roleswitch button'], ['menu rows', '.op-menu-row']])
                chk(f'H2 {tag} — 핵심 요소 겹침 0 (탭·KPI·방문 카드·달력·환자 행·정산·프로필·메뉴)', len(ovl) == 0, ovl[:3])
                chk(f'H3 {tag} — 콘솔 오류 0', len(e2) == 0, e2[:3])
                if tag == '390x667':
                    # 시트(환자 상세·2분 일지·평가) 넘침·겹침
                    await pg2.click('[data-tp-tab="patients"]')
                    await pg2.wait_for_timeout(350)
                    await pg2.click('#opsScreen .tp-prow')
                    await pg2.wait_for_timeout(450)
                    so = await overlap_report(pg2, [['hub btn', '.tp-hubbtn'], ['sheet back', '.tp-back']])
                    await pg2.click('#opsSheetBody .tp-hubbtn.is-pri')
                    await pg2.wait_for_timeout(450)
                    so += await overlap_report(pg2, [['journal chips', '.tp-chiprow .tp-chipbtn'], ['sheet foot', '.op-sheet-foot .btn']])
                    shv = await pg2.evaluate("""() => { const b = document.querySelector('#opsSheetBody').getBoundingClientRect(); const f = document.querySelector('.op-sheet-foot').getBoundingClientRect(); return Math.round(f.top - b.bottom); }""")
                    chk('H4 390×667 시트 — 환자 상세 허브 5칸 겹침 0 · 2분 일지 칩 겹침 0 · 하단 버튼 vs 본문 겹침 0', len(so) == 0 and shv >= -1, [so[:3], shv])
                    await pg2.click('#opsSheetClose')
                    await pg2.wait_for_timeout(350)
                await ctx2.close()

            # 대비(핵심 텍스트 AA 4.5)
            await pg.goto(BASE + 'ops.html?v=257#screen=tp-home', wait_until='domcontentloaded')
            await pg.wait_for_timeout(900)
            # 로그아웃 상태 → 다시 로그인
            await pg.fill('#tpGatePhone', '01012348577')
            await pg.wait_for_timeout(120)
            await pg.click('#tpGateSend')
            await pg.wait_for_selector('#tpOtpRow', timeout=4000)
            for i, dgt in enumerate('123456'):
                await pg.fill(f'#tpOtpRow input[data-tp-otp="{i}"]', dgt)
            await pg.click('#tpGateVerify')
            await wait_until(pg, "document.getElementById('opsApp').getAttribute('data-screen') === 'tp-today'", 5000)
            await pg.wait_for_timeout(500)
            cr = await contrast_many(pg, [
                ['kpi label', '.op-kpi .k-label'], ['card title', '.tp-vname'], ['card sub', '.tp-vsub'], ['btn', '.tp-btn'], ['btn pri', '.tp-btn.pri'],
                ['tab inactive', '#opsTabbar .tab:not([aria-selected="true"])'], ['status pill', '.tp-vcard .op-status'], ['hint', '.tp-hint'], ['kpinote', '.tp-kpinote'],
            ])
            badc = [(l, r) for (l, r) in cr if r is not None and r < 4.5]
            chk('H5 오늘 탭 핵심 텍스트 AA 대비 ≥ 4.5:1', len(badc) == 0, badc)
            await pg.click('[data-tp-tab="schedule"]')
            await pg.wait_for_timeout(400)
            cr2 = await contrast_many(pg, [['cal title', '.tp-cal-title'], ['cal week', '.tp-cal-week span'], ['cal num', '.tp-cal-day .tp-cal-num'], ['daycard title', '.tp-daycard-head b'], ['legend', '.tp-cal-legend']])
            badc2 = [(l, r) for l, r in cr2 if r is not None and r < 4.5]
            chk('H6 일정 탭 핵심 텍스트 AA 대비 ≥ 4.5:1', len(badc2) == 0, badc2)
            await pg.click('[data-tp-tab="settle"]')
            await pg.wait_for_timeout(400)
            cr3 = await contrast_many(pg, [['amount', '.tp-settle .tp-amount'], ['sum label', '.op-sum-grid .c span'], ['policy dd', '.op-policy dd'], ['done amt', '.tp-doneamt']])
            badc3 = [(l, r) for l, r in cr3 if r is not None and r < 4.5]
            chk('H7 정산 탭 핵심 텍스트 AA 대비 ≥ 4.5:1', len(badc3) == 0, badc3)

            # ═════════════════════════════════════════════════════════
            # I. demo.html#screen=tp-home — 시연
            # ═════════════════════════════════════════════════════════
            ctx_d = await new_ctx(browser, 390, 844)
            ddb = base_db()
            mock_d = Mock(ddb)
            ed = []
            pgd = await new_page(ctx_d, mock_d, ed)
            await pgd.goto(BASE + 'demo.html#screen=tp-home', wait_until='domcontentloaded')
            await pgd.wait_for_timeout(1200)
            dm = await pgd.evaluate("""() => ({ screen: document.getElementById('opsApp').getAttribute('data-screen'), note: (document.querySelector('.op-demo-note') || {}).innerText || '',
              kpi: [...document.querySelectorAll('.op-kpi .k-val')].map(x => x.textContent.trim()), cards: document.querySelectorAll('.tp-vcard').length,
              finite: !!window.__TT_DEMO156__, tabs: [...document.querySelectorAll('#opsTabbar .tab')].length })""")
            chk('I1 demo.html#screen=tp-home — 시연 가드(__TT_DEMO156__) · 게이트 없이 선생님 5탭 · "시연용 예시" 배지 · 예시 데이터 · 실제 서버 호출 0',
                dm['finite'] and dm['screen'] == 'tp-today' and '시연용 예시' in dm['note'] and dm['tabs'] == 5 and dm['cards'] >= 2 and dm['kpi'][:3] == ['1', '1', '1'] and len(ddb['calls']) == 0, [dm, len(ddb['calls'])])
            await pgd.click('[data-tp-tab="my"]')
            await pgd.wait_for_timeout(400)
            dm2 = await pgd.evaluate("() => ({ txt: document.getElementById('opsScreen').innerText.replace(/\\s+/g, ' '), calls: 0 })")
            chk('I2 demo.html 내 정보 — 예시 선생님(김하늘 · 승인 완료) · 실제 서버 호출 0', '김하늘' in dm2['txt'] and '승인 완료' in dm2['txt'] and len(ddb['calls']) == 0)
            await ctx_d.close()

            # ═════════════════════════════════════════════════════════
            # J. 쿠폰 문구 통일 — 환자 앱 홈 캡슐 · 찾기 카드
            # ═════════════════════════════════════════════════════════
            ctx_h = await new_ctx(browser, 390, 844)

            async def empty_api(route):
                await route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'items': [], 'count': 0}))
            await ctx_h.route('**/*sslip.io/**', empty_api)
            pgh = await ctx_h.new_page()
            eh = []
            pgh.on('pageerror', lambda e: eh.append('pageerror: ' + str(e)))
            pgh.on('console', lambda m: eh.append('console: ' + m.text) if m.type == 'error' else None)
            await pgh.goto(BASE + 'index.html?intro=0&gate=0&v=257#/home', wait_until='domcontentloaded')
            await pgh.wait_for_timeout(900)
            # 첫 방문 게이트가 있으면 닫기
            try:
                skip = await pgh.query_selector('#gateSkip, [data-gate-skip], .gate-skip')
                if skip:
                    await skip.click()
                    await pgh.wait_for_timeout(400)
            except Exception:
                pass
            hc = await pgh.evaluate("""() => { const el = document.getElementById('homeCouponChip224'); return { txt: el ? el.innerText.trim() : '', html: document.documentElement.innerText.includes('첫 결제 시 무료 평가 쿠폰') }; }""")
            chk('J1 환자 앱 홈 쿠폰 캡슐 — "신규 가입 무료 평가 쿠폰" · 옛 "첫 결제 시 무료 평가 쿠폰" 0', hc['txt'] == '신규 가입 무료 평가 쿠폰' and not hc['html'], hc)
            await shot(pgh, 'v257-home-coupon-390.png')
            await pgh.goto(BASE + 'index.html?intro=0&gate=0&v=257#/find', wait_until='domcontentloaded')
            await pgh.wait_for_timeout(900)
            fc = await pgh.evaluate("""() => { const els = [...document.querySelectorAll('.fcoupon223')].map(e => e.textContent.trim()); const t = document.body.innerText; return { coupons: els, old: t.includes('처음 결제할 때 무료 평가 쿠폰'), hasNew: els.every(x => x.includes('신규 가입 시 무료 평가 쿠폰')), errs: 0 }; }""")
            chk('J2 선생님 찾기 카드 쿠폰 한 줄 — "신규 가입 시 무료 평가 쿠폰 적용 예정/포함" · 옛 "처음 결제할 때 무료 평가 쿠폰" 0',
                len(fc['coupons']) >= 1 and fc['hasNew'] and not fc['old'], fc['coupons'][:3])
            await pgh.evaluate("() => { const el = document.querySelector('.fcoupon223'); if (el) el.scrollIntoView({ block: 'center' }); }")
            await pgh.wait_for_timeout(350)
            await shot(pgh, 'v257-find-coupon-390.png')
            chk('J3 환자 앱(홈·찾기) 콘솔 오류 0', len(eh) == 0, eh[:3])
            await ctx_h.close()

            # ═════════════════════════════════════════════════════════
            # K. v257 — 알림함(벨·배지·시트) · 보호자 리포트(공유) 미리보기
            # ═════════════════════════════════════════════════════════
            ctx_k = await new_ctx(browser, 390, 844)
            try:
                await ctx_k.grant_permissions(['clipboard-read', 'clipboard-write'], origin=BASE.rstrip('/'))
            except Exception as e:
                print('clipboard permission skip:', e)
            kdb = base_db()
            kmock = Mock(kdb)
            ek = []
            pgk = await new_page(ctx_k, kmock, ek)
            await pgk.goto(BASE + 'ops.html?v=257#screen=tp-home', wait_until='domcontentloaded')
            await pgk.wait_for_timeout(600)
            await pgk.fill('#tpGatePhone', '01012348577')
            await pgk.wait_for_timeout(120)
            await pgk.click('#tpGateSend')
            await pgk.wait_for_selector('#tpOtpRow', timeout=4000)
            for i, dgt in enumerate('123456'):
                await pgk.fill(f'#tpOtpRow input[data-tp-otp="{i}"]', dgt)
            await pgk.click('#tpGateVerify')
            await wait_until(pgk, "document.getElementById('opsApp').getAttribute('data-screen') === 'tp-today' && document.querySelectorAll('.tp-vcard').length >= 3", 6000)
            await pgk.wait_for_timeout(800)

            k1 = await pgk.evaluate("""() => { const b = document.querySelector('#opsScreen .tp-bell'); return { bell: !!b, badge: b ? (b.querySelector('.tp-bell-dot') || {}).textContent || '' : '', label: b ? b.getAttribute('aria-label') : '' }; }""")
            chk('K1 오늘 탭 헤더 알림 벨 — .tp-bell · 배지 3(새 방문 요청 1 · 오늘 방문 1 · 방문 완료 1) · aria-label "알림함 · 새 알림 3개"',
                k1['bell'] and k1['badge'] == '3' and '새 알림 3개' in k1['label'], k1)

            await pgk.click('#opsScreen .tp-bell')
            await wait_until(pgk, "document.getElementById('opsSheet').classList.contains('on') && document.getElementById('opsSheetTitle').textContent === '알림함'", 4000)
            await pgk.wait_for_timeout(400)
            k2 = await pgk.evaluate("""() => ({ title: document.getElementById('opsSheetTitle').textContent, rows: document.querySelectorAll('#opsSheetBody .tp-nrow').length,
              titles: [...document.querySelectorAll('#opsSheetBody .tp-ntitle')].map(x => x.textContent), news: document.querySelectorAll('#opsSheetBody .tp-nrow.is-new').length,
              head: (document.querySelector('#opsSheetBody .tp-notif-head') || {}).innerText || '', txt: document.getElementById('opsSheetBody').innerText.replace(/\\s+/g, ' '),
              foot: document.getElementById('opsSheetFoot').innerText.trim() })""")
            chk('K2 알림함 시트 — 실데이터 파생 알림 3건(오늘 방문 박지호 → 방문 완료 이숙자 → 새 방문 요청 김민은, 최신순) · "새 알림 3개 · 전체 3건" · 일지 상태 표시 · "문자·카카오·푸시 알림 발송은 아직 연동 전" · 하단 "모두 읽음으로 표시"',
                k2['title'] == '알림함' and k2['rows'] == 3 and k2['titles'] == ['오늘 방문 · 박지호 님', '방문 완료 · 이숙자 님', '새 방문 요청 · 김민은 님'] and k2['news'] == 3 and
                '새 알림 3개' in k2['head'] and '전체 3건' in k2['head'] and '일지 아직 안 씀' in k2['txt'] and '일지 저장됨' in k2['txt'] and
                '문자·카카오·푸시 알림 발송은 아직 연동 전' in k2['txt'] and '모두 읽음으로 표시' in k2['foot'], k2)
            await shot(pgk, 'v257-tp-notify-390.png')

            await pgk.click('#opsSheetBody .tp-nrow')
            await wait_until(pgk, "document.getElementById('opsSheetTitle').textContent.includes('박지호')", 4000)
            await pgk.wait_for_timeout(300)
            k3 = await pgk.evaluate("""() => ({ title: document.getElementById('opsSheetTitle').textContent, seen: (JSON.parse(localStorage.getItem('ttokttok_tp_local_v253') || '{}').notifSeen || {}) })""")
            chk('K3 알림 탭 → 그 알림만 읽음 처리(notifSeen["today:TB1"]=true) · 환자 상세 시트로 이동',
                '박지호' in k3['title'] and k3['seen'].get('today:TB1') is True and k3['seen'].get('done:TB3') is None, k3)
            await pgk.click('#opsSheetClose')
            await pgk.wait_for_timeout(500)
            k3b = await pgk.evaluate("""() => { const b = document.querySelector('#opsScreen .tp-bell'); return { badge: b ? (b.querySelector('.tp-bell-dot') || {}).textContent || '' : '', label: b ? b.getAttribute('aria-label') : '' }; }""")
            chk('K4 읽음 반영 → 헤더 벨 배지 2 · aria-label "새 알림 2개" (읽음 표시는 이 기기에 저장)',
                k3b['badge'] == '2' and '새 알림 2개' in k3b['label'], k3b)

            await pgk.click('#opsScreen .tp-bell')
            await wait_until(pgk, "document.getElementById('opsSheetTitle').textContent === '알림함'", 4000)
            await pgk.wait_for_timeout(400)
            k4 = await pgk.evaluate("""() => ({ head: (document.querySelector('#opsSheetBody .tp-notif-head') || {}).innerText || '', news: document.querySelectorAll('#opsSheetBody .tp-nrow.is-new').length,
              dots: document.querySelectorAll('#opsSheetBody .tp-ndot').length })""")
            chk('K5 알림함 다시 열기 — "새 알림 2개" · 새 알림 행 2 · 새 알림 점 2', '새 알림 2개' in k4['head'] and k4['news'] == 2 and k4['dots'] == 2, k4)

            await pgk.click('#opsSheetFoot [data-tp-act="notify-read-all"]')
            await pgk.wait_for_timeout(500)
            k5 = await pgk.evaluate("""() => ({ head: (document.querySelector('#opsSheetBody .tp-notif-head') || {}).innerText || '', news: document.querySelectorAll('#opsSheetBody .tp-nrow.is-new').length,
              footHidden: document.getElementById('opsSheetFoot').hidden, seen: JSON.parse(localStorage.getItem('ttokttok_tp_local_v253') || '{}').notifSeen || {}, toast: document.getElementById('opsToast').textContent })""")
            chk('K6 "모두 읽음으로 표시" → 새 알림 0 · "모두 확인했어요" · 하단 버튼 숨김 · notifSeen 3건 저장 · 토스트',
                k5['news'] == 0 and '모두 확인했어요' in k5['head'] and k5['footHidden'] and len(k5['seen']) >= 3 and '모두 읽음' in k5['toast'], k5)
            await pgk.click('#opsSheetClose')
            await pgk.wait_for_timeout(500)
            k6 = await pgk.evaluate("""() => { const b = document.querySelector('#opsScreen .tp-bell'); return { dot: b ? !!b.querySelector('.tp-bell-dot') : true, label: b ? b.getAttribute('aria-label') : '' }; }""")
            chk('K7 모두 읽음 후 — 헤더 벨 배지 0(점 없음) · aria-label "알림함"', (not k6['dot']) and k6['label'] == '알림함', k6)

            # 보호자 리포트(공유) 미리보기 — 방문 일지가 있는 환자(이숙자)
            await pgk.click('[data-tp-tab="patients"]')
            await pgk.wait_for_timeout(500)
            await pgk.evaluate("""() => { const r = [...document.querySelectorAll('#opsScreen .tp-prow')].find(x => x.innerText.includes('이숙자')); if (r) r.click(); }""")
            await wait_until(pgk, "document.getElementById('opsSheet').classList.contains('on') && document.getElementById('opsSheetTitle').textContent.includes('이숙자')", 4000)
            await pgk.wait_for_timeout(350)
            k8 = await pgk.evaluate("""() => ({ hub: [...document.querySelectorAll('#opsSheetBody .tp-hubbtn')].map(b => [b.querySelector('b').textContent, b.getAttribute('data-tp-open')]), txt: document.getElementById('opsSheetBody').innerText.replace(/\\s+/g, ' ') })""")
            chk('K8 환자 상세 허브 6칸 — 일지 보기 · 2분 일지 작성 · 평가 눈금 · 고정 스케줄 · 1:1 메시지 · 보호자 리포트(방문 기록 요약 미리보기)',
                [h[0] for h in k8['hub']] == ['일지 보기', '2분 일지 작성', '평가 눈금', '고정 스케줄', '1:1 메시지', '보호자 리포트'] and k8['hub'][-1][1] == 'report' and '보호자 리포트는 실제 기록만 정리한 미리보기' in k8['txt'], k8['hub'])

            await pgk.click('#opsSheetBody .tp-hubbtn[data-tp-open="report"]')
            await wait_until(pgk, "document.getElementById('opsSheetTitle').textContent === '보호자 리포트' && document.getElementById('opsSheetBody').innerText.includes('보호자 공유용 요약 미리보기')", 5000)
            await pgk.wait_for_timeout(400)
            k9 = await pgk.evaluate("""() => ({ title: document.getElementById('opsSheetTitle').textContent, txt: document.getElementById('opsSheetBody').innerText.replace(/\\s+/g, ' '), foot: document.getElementById('opsSheetFoot').innerText.trim(), preview: (document.getElementById('tpReportPreview254') || {}).innerText || '', prevLines: document.querySelectorAll('#tpReportPreview254 .rp-line').length, gaps: document.querySelectorAll('#tpReportPreview254 .rp-line.rp-gap').length })""")
            chk('K9 보호자 리포트 미리보기 — 실제 일지만(통증 2/5 · 컨디션 4/5 · 수행 동작 · 특이사항 · 다음 포커스 균형) · 공유용 요약([똑똑쌤 방문 리포트 · 이숙자 님] · [최근 방문 일지] · 운동/특이사항/다음 포커스 각 줄 · 실제 방문 기록만 정리 · 진단서 아님) · 빈 줄 3칸(rp-gap) · 하단 "보호자 공유용 요약 복사"',
                k9['title'] == '보호자 리포트' and '방문 완료 1회 · 방문 일지 1건' in k9['txt'] and '통증 2/5' in k9['txt'] and '컨디션 4/5' in k9['txt'] and
                '계단 오를 때 무릎 흔들림이 줄었어요.' in k9['txt'] and '다음 포커스 · 균형' in k9['txt'] and '[똑똑쌤 방문 리포트 · 이숙자 님]' in k9['preview'] and
                '[최근 방문 일지]' in k9['preview'] and '운동 걷기, 계단' in k9['preview'] and '다음 포커스 균형' in k9['preview'] and '실제 방문 기록만 정리했어요. 의료기관의 진단서·처방전이 아니에요.' in k9['preview'] and
                k9['prevLines'] >= 10 and k9['gaps'] == 3 and '보호자 공유용 요약 복사' in k9['foot'], k9['txt'][:300])
            await pgk.wait_for_timeout(2800)  # 앞 알림 토스트가 사라진 뒤 캡처
            await shot(pgk, 'v257-tp-report-390.png')
            await pgk.evaluate("""() => { const e = document.getElementById('tpReportPreview254'); if (e) e.scrollIntoView({ block: 'center' }); }""")
            await pgk.wait_for_timeout(400)
            await shot(pgk, 'v257-tp-report-preview-390.png')

            await pgk.click('#opsSheetFoot [data-tp-act="copy-report"]')
            await pgk.wait_for_timeout(700)
            k10 = await pgk.evaluate("""async () => { let clip = ''; try { clip = await navigator.clipboard.readText(); } catch (e) { clip = 'ERR:' + e; } return { toast: document.getElementById('opsToast').textContent, clip: clip }; }""")
            chk('K10 보호자 공유용 요약 복사 → 토스트 "복사했어요" · 클립보드 요약문이 빈 줄(\\n\\n)로 구역 구분 · 줄마다 64자 이하 · 줄바꿈 유지 · [똑똑쌤 방문 리포트 · 이숙자 님] · 통증 2/5 — 앱이 직접 보내지 않음',
                '복사했어요' in k10['toast'] and '[똑똑쌤 방문 리포트 · 이숙자 님]' in k10['clip'] and '통증 2/5' in k10['clip'] and '\n\n[최근 방문 일지]\n' in k10['clip'] and
                all(len(ln) <= 64 for ln in k10['clip'].split('\n')) and k10['clip'].count('\n\n') == 3, k10)

            await pgk.click('#opsSheetBody .tp-back')
            await pgk.wait_for_timeout(400)
            await pgk.click('#opsSheetClose')
            await pgk.wait_for_timeout(500)
            await pgk.evaluate("""() => { const r = [...document.querySelectorAll('#opsScreen .tp-prow')].find(x => x.innerText.includes('박지호')); if (r) r.click(); }""")
            await wait_until(pgk, "document.getElementById('opsSheetTitle').textContent.includes('박지호')", 4000)
            await pgk.wait_for_timeout(300)
            await pgk.click('#opsSheetBody .tp-hubbtn[data-tp-open="report"]')
            await wait_until(pgk, "document.getElementById('opsSheetTitle').textContent === '보호자 리포트' && document.getElementById('opsSheetBody').innerText.includes('보호자에게 공유할')", 5000)
            await pgk.wait_for_timeout(300)
            k11 = await pgk.evaluate("""() => ({ txt: document.getElementById('opsSheetBody').innerText.replace(/\\s+/g, ' '), footHidden: document.getElementById('opsSheetFoot').hidden, foot: document.getElementById('opsSheetFoot').innerText.trim() })""")
            chk('K11 방문 기록 없는 환자 리포트 — 정직 빈 상태("아직 보호자에게 공유할 방문 기록이 없어요") · 복사 버튼 없음 · 가짜 기록 0', '아직 보호자에게 공유할 방문 기록이 없어요' in k11['txt'] and k11['footHidden'] and '보호자 공유용 요약 복사' not in k11['foot'], k11)
            await pgk.wait_for_timeout(2700)  # 복사 토스트가 사라진 뒤 캡처
            await shot(pgk, 'v257-tp-report-empty-390.png')

            k12 = await overflow(pgk)
            chk('K12 390 알림함·보호자 리포트 시트 가로 넘침 0', k12['doc'] == 0 and k12['scroll'] == 0 and k12['screen'] == 0, k12)
            chk('K13 v257 알림함·리포트 구간 콘솔 오류 0', len(ek) == 0, ek[:3])
            await ctx_k.close()

            # ── L. v257 — requested(일정 변경 요청)·rescheduled 상태 벨 배지 누락 0 · 390×667 시트 캡처 ──
            db_l = base_db()
            NEXT_L = (datetime.now(KST) + timedelta(days=2)).strftime('%Y-%m-%d')
            db_l['bookings'] = [
                {'id': 'TL1', 'kind': 'booking', 'status': 'confirmed', 'name': '박지호', 'phoneMasked': '010-****-4444', 'region': '파주시 야당동', 'symptoms': '허리 디스크 · 오래 앉으면 통증', 'wishTime': '오늘 오후', 'passName': '4회권', 'passId': 'p4', 'dateIso': TODAY, 'time': '14:00', 'teacher': '김하늘', 'receivedAt': TODAY + 'T08:40:00+09:00'},
                {'id': 'TL2', 'kind': 'booking', 'status': 'requested', 'name': '김민은', 'phoneMasked': '010-****-2222', 'region': '경기 고양시 일산동구', 'symptoms': '무릎 수술 후 보행·계단 불편', 'wishTime': '평일 오전', 'passName': '신규 가입 무료 평가', 'passId': 'eval', 'dateIso': TODAY, 'time': '10:00', 'receivedAt': TODAY + 'T09:12:00+09:00', 'updatedAt': TODAY + 'T12:05:00+09:00'},
                {'id': 'TL3', 'kind': 'booking', 'status': 'rescheduled', 'name': '이숙자', 'phoneMasked': '010-****-9999', 'region': '일산동구 백석동', 'symptoms': '뇌졸중 후 보행 재활', 'wishTime': '오전', 'passName': '10회권', 'passId': 'p10', 'dateIso': NEXT_L, 'time': '09:00', 'receivedAt': TODAY + 'T07:00:00+09:00', 'updatedAt': TODAY + 'T11:30:00+09:00'},
            ]
            db_l['records'] = []
            lm = Mock(db_l)
            ctx_l = await new_ctx(browser, 390, 844)
            el = []
            pgl = await new_page(ctx_l, lm, el)
            await pgl.goto(BASE + 'ops.html?v=257#screen=tp-home', wait_until='domcontentloaded')
            await pgl.wait_for_timeout(600)
            await pgl.fill('#tpGatePhone', '01012348577')
            await pgl.wait_for_timeout(120)
            await pgl.click('#tpGateSend')
            await pgl.wait_for_selector('#tpOtpRow', timeout=4000)
            for i, dgt in enumerate('123456'):
                await pgl.fill(f'#tpOtpRow input[data-tp-otp="{i}"]', dgt)
            await pgl.click('#tpGateVerify')
            await wait_until(pgl, "document.getElementById('opsApp').getAttribute('data-screen') === 'tp-today' && document.querySelectorAll('.tp-vcard').length >= 1", 6000)
            await pgl.wait_for_timeout(700)
            l1 = await pgl.evaluate("""() => { const b = document.querySelector('#opsScreen .tp-bell'); const k = [...document.querySelectorAll('.op-kpi .cell')].map(e => e.innerText.replace(/\\s+/g, ' ').trim());
              return { badge: b ? (b.querySelector('.tp-bell-dot') || {}).textContent || '' : '', label: b ? b.getAttribute('aria-label') : '', kpi: k, meta: window.OPS.tpStatusMeta('requested').label, wait: window.OPS.isWaitStatus('requested') }; }""")
            chk('L1 requested(일정 변경 요청)·rescheduled 상태 — 알림 벨 배지 3(오늘 방문 1 + 일정 변경 요청 2) · aria-label "새 알림 3개" · KPI 대기 요청 2 · 상태 라벨 "일정 변경 요청" · isWaitStatus(requested) true',
                l1['badge'] == '3' and '새 알림 3개' in l1['label'] and any('대기 요청' in x and '2' in x for x in l1['kpi']) and l1['meta'] == '일정 변경 요청' and l1['wait'] is True, l1)
            await pgl.click('#opsScreen .tp-bell')
            await wait_until(pgl, "document.getElementById('opsSheet').classList.contains('on') && document.getElementById('opsSheetTitle').textContent === '알림함'", 4000)
            await pgl.wait_for_timeout(400)
            l2 = await pgl.evaluate("""() => ({ titles: [...document.querySelectorAll('#opsSheetBody .tp-ntitle')].map(x => x.textContent), txt: document.getElementById('opsSheetBody').innerText.replace(/\\s+/g, ' '), head: (document.querySelector('#opsSheetBody .tp-notif-head') || {}).innerText || '', rows: document.querySelectorAll('#opsSheetBody .tp-nrow').length })""")
            chk('L2 알림함 — "일정 변경 요청 · 김민은 님"(변경 요청 12:05) · "일정 변경 요청 · 이숙자 님"(변경 요청 11:30) · "오늘 방문 · 박지호 님" 최신순 · "새 알림 3개 · 전체 3건" · requested·rescheduled 모두 누락 0',
                l2['rows'] == 3 and l2['titles'] == ['오늘 방문 · 박지호 님', '일정 변경 요청 · 김민은 님', '일정 변경 요청 · 이숙자 님'] and '변경 요청 12:05' in l2['txt'] and '변경 요청 11:30' in l2['txt'] and
                '새 알림 3개' in l2['head'] and '전체 3건' in l2['txt'], l2)
            await shot(pgl, 'v257-tp-notify-requested-390.png')
            l3 = await overflow(pgl)
            chk('L3 390 알림함(requested 포함) 가로 넘침 0 · 콘솔 오류 0', l3['doc'] == 0 and l3['scroll'] == 0 and l3['screen'] == 0 and len(el) == 0, [l3, el[:2]])
            await ctx_l.close()

            # 390×667 — 선생님 알림함·보호자 리포트 복사 시트 캡처
            ctx_s = await new_ctx(browser, 390, 667)
            kdb_s = base_db()
            kmock_s = Mock(kdb_s)
            es = []
            pgs = await new_page(ctx_s, kmock_s, es)
            await pgs.goto(BASE + 'ops.html?v=257#screen=tp-home', wait_until='domcontentloaded')
            await pgs.wait_for_timeout(600)
            await pgs.fill('#tpGatePhone', '01012348577')
            await pgs.wait_for_timeout(120)
            await pgs.click('#tpGateSend')
            await pgs.wait_for_selector('#tpOtpRow', timeout=4000)
            for i, dgt in enumerate('123456'):
                await pgs.fill(f'#tpOtpRow input[data-tp-otp="{i}"]', dgt)
            await pgs.click('#tpGateVerify')
            await wait_until(pgs, "document.getElementById('opsApp').getAttribute('data-screen') === 'tp-today' && document.querySelectorAll('.tp-vcard').length >= 3", 6000)
            await pgs.wait_for_timeout(800)
            await shot(pgs, 'v257-tp-home-390x667.png')
            await pgs.click('#opsScreen .tp-bell')
            await wait_until(pgs, "document.getElementById('opsSheet').classList.contains('on') && document.getElementById('opsSheetTitle').textContent === '알림함'", 4000)
            await pgs.wait_for_timeout(400)
            await shot(pgs, 'v257-tp-notify-390x667.png')
            s1 = await overflow(pgs)
            chk('L4 390×667 알림함 시트 가로 넘침 0 · 시트 스크롤로 전체 알림 열람 가능', s1['doc'] == 0 and s1['scroll'] == 0 and s1['screen'] == 0, s1)
            await pgs.click('#opsSheetClose')
            await pgs.wait_for_timeout(450)
            await pgs.click('[data-tp-tab="patients"]')
            await pgs.wait_for_timeout(500)
            await pgs.evaluate("""() => { const r = [...document.querySelectorAll('#opsScreen .tp-prow')].find(x => x.innerText.includes('이숙자')); if (r) r.click(); }""")
            await wait_until(pgs, "document.getElementById('opsSheet').classList.contains('on') && document.getElementById('opsSheetTitle').textContent.includes('이숙자')", 4000)
            await pgs.wait_for_timeout(350)
            await shot(pgs, 'v257-tp-patient-hub-390x667.png')
            await pgs.click('#opsSheetBody .tp-hubbtn[data-tp-open="report"]')
            await wait_until(pgs, "document.getElementById('opsSheetTitle').textContent === '보호자 리포트' && document.getElementById('opsSheetBody').innerText.includes('보호자 공유용 요약 미리보기')", 5000)
            await pgs.wait_for_timeout(400)
            await shot(pgs, 'v257-tp-report-390x667.png')
            s2 = await overflow(pgs)
            chk('L5 390×667 보호자 리포트 복사 시트 가로 넘침 0 · 콘솔 오류 0', s2['doc'] == 0 and s2['scroll'] == 0 and s2['screen'] == 0 and len(es) == 0, [s2, es[:2]])
            await ctx_s.close()

            # ═════════════════════════════════════════════════════════
            # M. v257 — 터치 영역 보강(tp-vname · tp-cal-today · tp-linkbtn 44px+) · 내 정보 경력 careerYears 우선
            # ═════════════════════════════════════════════════════════
            ctx_m = await new_ctx(browser, 390, 844)
            mdb = base_db()
            mmock = Mock(mdb)
            em = []
            pgm = await new_page(ctx_m, mmock, em)
            await pgm.goto(BASE + 'ops.html?v=257#screen=tp-home', wait_until='domcontentloaded')
            await pgm.wait_for_timeout(600)
            await pgm.fill('#tpGatePhone', '01012348577')
            await pgm.wait_for_timeout(120)
            await pgm.click('#tpGateSend')
            await pgm.wait_for_selector('#tpOtpRow', timeout=4000)
            for i, dgt in enumerate('123456'):
                await pgm.fill(f'#tpOtpRow input[data-tp-otp="{i}"]', dgt)
            await pgm.click('#tpGateVerify')
            await wait_until(pgm, "document.getElementById('opsApp').getAttribute('data-screen') === 'tp-today' && document.querySelectorAll('.tp-vcard').length >= 3", 6000)
            await pgm.wait_for_timeout(500)
            tg = await pgm.evaluate("""() => {
              const sz = (els) => els.map(e => { const r = e.getBoundingClientRect(); return [Math.round(r.width), Math.round(r.height)]; });
              return { vname: sz([...document.querySelectorAll('.tp-vcard button.tp-vname')]), card: sz([...document.querySelectorAll('.tp-vcard')]) };
            }""")
            chk('M1 390×844 오늘 탭 환자 이름 버튼(.tp-vname) — 히트 영역 높이 44px 이상(음수 마진으로 카드 높이 유지) · 카드 24px 높이 변화 0',
                len(tg['vname']) >= 2 and all(h >= 44 for _, h in tg['vname']), tg)
            await pgm.click('[data-tp-tab="schedule"]')
            await pgm.wait_for_timeout(500)
            sg = await pgm.evaluate("""() => {
              const m = (sel) => { const e = document.querySelector(sel); if (!e) return null; const r = e.getBoundingClientRect(); return [Math.round(r.width), Math.round(r.height)]; };
              return { today: m('.tp-cal-today'), edit: m('.tp-linkbtn'), vname: [...document.querySelectorAll('button.tp-vname')].map(e => Math.round(e.getBoundingClientRect().height)), over: document.documentElement.scrollWidth - document.documentElement.clientWidth };
            }""")
            chk('M2 390×844 일정 탭 — "오늘"(.tp-cal-today) · "편집"(.tp-linkbtn) 터치 영역 44×44 이상 · 환자 이름 버튼 높이 44 이상 · 가로 넘침 0',
                sg['today'] and min(sg['today']) >= 44 and sg['edit'] and min(sg['edit']) >= 44 and (len(sg['vname']) == 0 or all(h >= 44 for h in sg['vname'])) and sg['over'] == 0, sg)
            await shot(pgm, 'v257-tp-schedule-390.png')
            await pgm.click('[data-tp-tab="my"]')
            await wait_until(pgm, "document.getElementById('opsScreen').textContent.includes('승인 완료')", 4000)
            await pgm.wait_for_timeout(300)
            mym = await pgm.evaluate("() => document.getElementById('opsScreen').innerText.replace(/\\s+/g, ' ')")
            chk('M3 내 정보(v257) — 지원서 careerYears 10 우선("작업치료사 · 경력 10년") · career 문구 "4~6년" 미노출 · 콘솔 오류 0',
                '경력 10년' in mym and '4~6년' not in mym and '작업치료사' in mym and len(em) == 0, [mym[:200], em[:2]])
            await shot(pgm, 'v257-tp-my-career-390.png')
            await ctx_m.close()

            chk('Z1 전 구간 콘솔 오류 0', len(errs) == 0, errs[:5])
            await ctx.close()
            await browser.close()
    finally:
        srv.terminate()

    passed = sum(1 for _, ok, _ in results if ok)
    total = len(results)
    print('\n===== v257 선생님 페이지 검증 결과: %d / %d =====' % (passed, total), flush=True)
    if passed != total:
        print('실패:')
        for n, ok, d in results:
            if not ok:
                print('  ✗', n, '—', str(d)[:300])
    return 0 if passed == total else 1


if __name__ == '__main__':
    sys.exit(asyncio.run(main()))
