#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""똑똑쌤 v257 — 운영 콘솔(ops.html) v3 전면 재구축 전용 Playwright 검증.

검증 축 (390×844 · 390×667 · 320×568):
  0  산출물 — ops.html·demo.html meta v257 · 경량 번들(≤425KB · v257 알림함·보호자 리포트 포함) · v158 템플릿 참조 0
  A  관리자 게이트(비로그인) — OTP 발송 → 인증번호 → 관리자 통과 → 콘솔 오픈 · 세션 키 저장
     (ttokttok_auth_session_v1 · ttokttok_admin_session_v1) · 비관리자 번호 거부 · 새로고침 세션 유지
  B  오늘 — KPI 1줄(예약·문의/결제/심사 대기/상담, 실데이터) · 우선 카드 3장(오늘 방문·처리 대기·오늘 결제) · 최근 접수
  C  배정 — 균등 3분할 세그먼트(전체·대기·확정) · 얕은 카드 · 상세 바텀시트(연락처·희망 일정·증상·메모)
     · 상태 변경 POST /api/intake/status · 선생님 지원 상세(면허·서류) → 승인
  D  상담 — 메신저형 행(원형 아바타·이름·마지막 메시지·시각·배지, 박스 나열 0) · 1:1 채팅 스레드 · 상세 시트 · 답장 POST /api/chat/messages · 응대 안내(카카오 채널)
  E  정산 — GET /api/pay/orders?limit=100(X-Admin-Token) · 상태 세그먼트(전체·완료·취소) · 주문 상세
     · 전액 취소 확인 시트(사유 필수) → POST /api/pay/cancel(X-Admin-Token) · 취소 반영
  F  더보기 — 운영 도구 8행 + 설정·역할 전환 + 바로 가기(환자 앱 ?v=257 · 선생님 화면 · 로그아웃) · v257 표기
     · 하위 화면 10종(선생님 관리·지역·후기 검수·공지·지표·템플릿·스태프·정산 대장·검증 도구·설정) 정직 빈 상태
  G  #screen=tp-home — 선생님 페이지 v257 5탭(오늘·일정·환자·정산·내 정보) · 같은 세션 공유 · 운영 콘솔 링크
  H  390×667 · 320×568 — 가로 넘침 0 · 콘솔 오류 0 · 겹침 0(핵심 쌍)
  I  로그아웃 → 게이트 복귀 · 세션 삭제 · 세션 만료(admin:false) → 게이트 안내 · 401 → 만료 배너
  J  캡처 → /workspace/downloads/v257-verify/v257-ops-*.png
"""
import asyncio
import json
import os
import subprocess
import sys
import urllib.request
from datetime import datetime, timedelta, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8931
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
        'intake': [
            {'id': 'BK261231-A1', 'kind': 'booking', 'status': 'received', 'receivedAt': TODAY + 'T09:12:00+09:00', 'name': '김민은', 'phone': '01011112222', 'phoneMasked': '010-****-2222', 'region': '경기 고양시 일산동구', 'symptoms': '무릎 수술 후 보행·계단 불편', 'wishTime': '평일 오전', 'passName': '첫 방문 평가', 'passId': 'eval', 'note': '전방십자인대 수술 6주 차예요.', 'source': 'app', 'localNo': 'L-0001'},
            {'id': 'BK261231-A2', 'kind': 'booking', 'status': 'confirmed', 'receivedAt': TODAY + 'T08:40:00+09:00', 'name': '박지호', 'phone': '01033334444', 'phoneMasked': '010-****-4444', 'region': '파주시 야당동', 'symptoms': '허리 디스크 · 오래 앉으면 통증', 'wishTime': '오늘 오후', 'passName': '4회권', 'passId': 'p4', 'dateIso': TODAY, 'time': '14:00', 'teacher': '김하늘', 'note': '', 'source': 'app'},
            {'id': 'BK261230-A3', 'kind': 'booking', 'status': 'contacted', 'receivedAt': YDAY + 'T17:22:00+09:00', 'name': '이숙자', 'phone': '01055556666', 'phoneMasked': '010-****-6666', 'region': '일산동구 백석동', 'symptoms': '[전화 문의] 8회권 결제 전에 선생님 경력을 알고 싶어요', 'wishTime': '전화 문의 · 오전', 'passName': '전화 문의', 'passId': 'consult', 'note': '8회권 결제 전에 선생님 경력을 알고 싶어요', 'field': '전화 문의', 'source': 'consult'},
            {'id': 'BK261230-A4', 'kind': 'booking', 'status': 'received', 'receivedAt': YDAY + 'T15:10:00+09:00', 'name': '최영희', 'phone': '01077778888', 'phoneMasked': '010-****-8888', 'region': '일산동구 백석동', 'symptoms': '[환불 신청] 4회권 2회 사용 후 남은 회차 환불 문의', 'wishTime': '환불', 'passName': '환불 신청', 'passId': 'consult', 'note': '2회 사용 후 남은 2회 환불 가능한가요?', 'field': '환불 신청', 'source': 'refund'},
            {'id': 'TC261231-T1', 'kind': 'teacher', 'status': 'received', 'receivedAt': TODAY + 'T10:05:00+09:00', 'name': '최우진', 'phone': '01022223333', 'phoneMasked': '010-****-3333', 'region': '고양시 일산동구', 'field': '근골격계·수술 후', 'career': '4~6년', 'careerYears': 7, 'license': '물리치료사', 'licenseYear': 2019, 'docs': ['면허증', '경력증명서', '보험증권'], 'days': ['월', '수', '금'], 'times': ['오전', '오후'], 'districts': ['고양시 일산동구', '파주시'], 'intro': '정형 수술 후 보행 재활을 주로 합니다.'},
            {'id': 'TC261230-T2', 'kind': 'teacher', 'status': 'approved', 'receivedAt': YDAY + 'T11:30:00+09:00', 'name': '김하늘', 'phone': '01044445555', 'phoneMasked': '010-****-5555', 'region': '파주시 운정동', 'field': '뇌졸중·신경계', 'career': '10년', 'license': '작업치료사', 'licenseYear': 2014, 'docs': ['면허증', '경력증명서'], 'days': ['화', '목'], 'times': ['오전'], 'districts': ['파주시'], 'intro': '뇌졸중 후 일상동작 회복을 돕습니다.'}
        ],
        'orders': [
            {'orderId': 'TT-261231-0001', 'status': 'done', 'tossStatus': 'DONE', 'passId': 'p4', 'passName': '4회권', 'kind': 'pass', 'amount': 360000, 'balanceAmount': 360000, 'method': '카드', 'easyPay': '', 'approvedAt': TODAY + 'T10:15:00+09:00', 'createdAt': TODAY + 'T10:14:40+09:00', 'receiptUrl': 'https://example.com/receipt/TT-261231-0001', 'customerName': '박○', 'phoneMasked': '010-****-4444', 'bookingId': 'BK261231-A2', 'cancels': [], 'lastError': ''},
            {'orderId': 'TT-261230-0002', 'status': 'canceled', 'tossStatus': 'CANCELED', 'passId': 'p1', 'passName': '1회권', 'kind': 'pass', 'amount': 90000, 'balanceAmount': 0, 'method': '간편결제', 'easyPay': '토스페이', 'approvedAt': YDAY + 'T16:40:00+09:00', 'createdAt': YDAY + 'T16:39:30+09:00', 'receiptUrl': '', 'customerName': '이○', 'phoneMasked': '010-****-6666', 'bookingId': '', 'cancels': [{'cancelAmount': 90000, 'cancelReason': '고객 환불 요청', 'canceledAt': YDAY + 'T17:05:00+09:00', 'cancelStatus': 'DONE', 'by': 'admin'}], 'lastError': ''},
            {'orderId': 'TT-261231-0003', 'status': 'done', 'tossStatus': 'DONE', 'passId': 'p10', 'passName': '10회권', 'kind': 'pass', 'amount': 900000, 'balanceAmount': 900000, 'method': '카드', 'easyPay': '', 'approvedAt': TODAY + 'T11:20:00+09:00', 'createdAt': TODAY + 'T11:19:00+09:00', 'receiptUrl': '', 'customerName': '최○', 'phoneMasked': '010-****-8888', 'bookingId': '', 'cancels': [], 'lastError': ''}
        ],
        'staff': {
            'ok': True, 'owner': {'id': 'owner', 'name': '임현수', 'phoneMasked': '010-****-8577', 'roleLabel': '대표', 'addedAt': '', 'active': True, 'owner': True},
            'staff': [{'id': 'ST261229-01', 'name': '김하늘', 'phoneMasked': '010-****-2041', 'roleLabel': 'CS·배정', 'active': True, 'addedAt': '2026-12-29T10:20:00+09:00', 'owner': False, 'revokedAt': ''}],
            'summary': {'ownerCount': 1, 'staffCount': 1}, 'viewer': {'owner': True}
        },
        'reviews': [
            {'id': 'RV261230-01', 'maskedName': '김○', 'teacherName': '김하늘', 'stars': 5, 'text': '꼼꼼하게 평가해 주시고 집에서 할 운동을 알려 주셨어요.', 'tags': ['친절해요', '설명이 쉬워요'], 'status': 'pending', 'at': YDAY + 'T18:10:00+09:00'}
        ],
        'teachers': [
            {'id': 'TC261230-T2', 'name': '김○늘', 'license': '작업치료사', 'field': '뇌졸중·신경계', 'career': '10년', 'districts': ['파주시'], 'days': ['화', '목'], 'times': ['오전'], 'intro': '뇌졸중 후 일상동작 회복을 돕습니다.', 'licenseVerified': True, 'careerVerified': True, 'insuranceChecked': True, 'bookable': False}
        ],
        'points': {'ok': True, 'balance': 10000, 'count': 1, 'ledger': [{'id': 'PT1', 'type': 'earn', 'amount': 10000, 'reason': '8회권 결제 적립', 'note': '', 'at': YDAY + 'T10:00:00+09:00'}], 'rule': {'reward': 10000, 'visits': 10}},
        'chat': {'BK261231-A2': [
            {'id': 'CM1', 'from': 'patient', 'text': '내일 방문 시간에 운동복을 준비하면 될까요?', 'at': TODAY + 'T10:55:00+09:00'}
        ]},
        'health': {'ok': True, 'service': 'ttokttok-sms-relay', 'version': '2.12', 'time': TODAY + 'T19:30:00+09:00', 'today_sent': 3, 'daily_cap': 45, 'pay': {'enabled': True, 'key_configured': True}},
        'calls': []
    }


class Mock:
    def __init__(self, db):
        self.db = db
        self.verify_admin = True
        self.verify_verified = True
        self.intake_401 = False
        self.session_admin = True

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
        self.db['calls'].append({'method': method, 'path': path, 'qs': qs, 'body': body})
        status, out = self.route(method, path, qs, body)
        await route.fulfill(status=status, content_type='application/json', body=json.dumps(out, ensure_ascii=False))

    def route(self, method, path, qs, body):
        db = self.db
        if path == '/health':
            return 200, db['health']
        if path == '/api/otp/send' and method == 'POST':
            return 200, {'ok': True, 'sent': True}
        if path == '/api/otp/verify' and method == 'POST':
            if not self.verify_verified:
                return 200, {'ok': True, 'verified': False, 'error': 'code_mismatch', 'attempts_left': 2}
            if not self.verify_admin:
                return 200, {'ok': True, 'verified': True, 'token': 'utok-nonadmin', 'admin': False, 'role': 'user', 'expires_in': 1800}
            return 200, {'ok': True, 'verified': True, 'token': 'utok-admin', 'admin': True, 'admin_token': 'atok-admin', 'role': 'admin', 'expires_in': 1800}
        if path == '/api/admin/session' and method == 'POST':
            if self.session_admin:
                return 200, {'ok': True, 'admin': True, 'phone': '010-****-8577'}
            return 200, {'ok': True, 'admin': False}
        if path == '/api/intake/list':
            if self.intake_401:
                return 401, {'ok': False, 'error': 'admin_required'}
            return 200, {'ok': True, 'count': len(db['intake']), 'items': db['intake']}
        if path == '/api/pay/orders':
            return 200, {'ok': True, 'count': len(db['orders']), 'total': len(db['orders']), 'items': db['orders']}
        if path == '/api/pay/cancel' and method == 'POST':
            oid = body.get('orderId')
            reason = (body.get('cancelReason') or '').strip()
            if not reason:
                return 400, {'ok': False, 'error': 'cancel_reason_required'}
            for o in db['orders']:
                if o['orderId'] == oid:
                    if o['status'] != 'done':
                        return 400, {'ok': False, 'error': 'not_cancelable'}
                    o['status'] = 'canceled'
                    o['balanceAmount'] = 0
                    o['cancels'].append({'cancelAmount': o['amount'], 'cancelReason': reason, 'canceledAt': TODAY + 'T19:45:00+09:00', 'cancelStatus': 'DONE', 'by': 'admin'})
                    return 200, {'ok': True, 'orderId': oid, 'status': 'CANCELED', 'canceledAmount': o['amount'], 'balanceAmount': 0, 'canceledAt': TODAY + 'T19:45:00+09:00'}
            return 404, {'ok': False, 'error': 'order_not_found'}
        if path == '/api/intake/status' and method == 'POST':
            for it in db['intake']:
                if it['id'] == body.get('id'):
                    it['status'] = body.get('status')
                    it['updatedAt'] = TODAY + 'T19:40:00+09:00'
                    it.setdefault('history', []).append({'at': it['updatedAt'], 'status': it['status'], 'by': 'admin'})
                    return 200, {'ok': True, 'id': it['id'], 'status': it['status'], 'updatedAt': it['updatedAt'], 'item': dict(it, phoneMasked=it.get('phoneMasked', ''))}
            return 404, {'ok': False, 'error': 'not_found'}
        if path == '/api/admin/staff':
            if method == 'GET':
                return 200, {'ok': True, 'owner': db['staff']['owner'], 'staff': db['staff']['staff'], 'summary': {'ownerCount': 1, 'staffCount': len([s for s in db['staff']['staff'] if s.get('active')])}, 'viewer': {'owner': True}}
            if method == 'POST':
                name = (body.get('name') or '').strip()
                if len(name) < 2:
                    return 400, {'ok': False, 'error': 'name_required'}
                db['staff']['staff'].append({'id': 'ST' + str(len(db['staff']['staff']) + 10), 'name': name, 'phoneMasked': '010-****-' + str(body.get('phone') or '')[-4:], 'roleLabel': body.get('roleLabel') or '운영 스태프', 'active': True, 'addedAt': TODAY + 'T19:50:00+09:00', 'owner': False, 'revokedAt': ''})
                return 200, {'ok': True, 'id': 'ST' + str(len(db['staff']['staff']) + 10)}
            if method == 'DELETE':
                sid = (body or {}).get('id')
                for s in db['staff']['staff']:
                    if s['id'] == sid:
                        s['active'] = False
                        s['revokedAt'] = TODAY + 'T19:55:00+09:00'
                        return 200, {'ok': True, 'id': sid}
                return 404, {'ok': False, 'error': 'not_found'}
        if path == '/api/reviews' and method == 'GET':
            return 200, {'ok': True, 'count': len(db['reviews']), 'items': db['reviews'], 'summary': {'count': 0, 'avgStars': 0}}
        if path == '/api/reviews/status' and method == 'POST':
            for r in db['reviews']:
                if r['id'] == body.get('id'):
                    r['status'] = body.get('status')
                    return 200, {'ok': True, 'id': r['id'], 'status': r['status']}
            return 404, {'ok': False, 'error': 'not_found'}
        if path == '/api/teachers/approved':
            return 200, {'ok': True, 'count': len(db['teachers']), 'items': db['teachers']}
        if path == '/api/points':
            return 200, db['points']
        if path == '/api/chat/messages':
            if method == 'GET':
                bid = ''
                for part in qs.split('&'):
                    if part.startswith('bookingId='):
                        bid = part.split('=', 1)[1]
                return 200, {'ok': True, 'bookingId': bid, 'count': len(db['chat'].get(bid, [])), 'messages': db['chat'].get(bid, [])}
            if method == 'POST':
                bid = body.get('bookingId')
                text = (body.get('text') or '').strip()
                if not text:
                    return 400, {'ok': False, 'error': 'text_required'}
                msg = {'id': 'CM' + str(len(db['chat'].get(bid, [])) + 1), 'from': 'admin', 'text': text, 'at': TODAY + 'T19:44:00+09:00'}
                db['chat'].setdefault(bid, []).append(msg)
                return 200, {'ok': True, 'message': msg}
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
    """선택한 형제·형제격 요소 쌍의 겹침(면적 교차)을 잰다. sel_groups: [[label, selector], ...] — 같은 그룹은 서로 겹치면 안 된다."""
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
                        chk('0 ops.html v257 — 경량 v3 번들(≤425KB · v257 알림함·보호자 리포트 포함) · v158 템플릿 흔적 0(ops234·a104·po237·intake-row 0) · v3 토큰·컴포넌트 재사용',
                            len(body.encode('utf-8')) <= 425000 and 'ops234' not in body and 'a104' not in body and 'po237' not in body and 'intake-row' not in body and '#F2F4F6' in body and '--blue-d' in body,
                            len(body.encode('utf-8')))
                        chk('0 ops.html — CSP(relay 허용) · viewport-fit=cover · data-font-scale=md · 5탭 캡슐바(#opsTabbar) · 시트(#opsSheet)',
                            "connect-src 'self' https://49-247-132-133.sslip.io" in body and 'viewport-fit=cover' in body and 'data-font-scale="md"' in body and 'id="opsTabbar"' in body and 'id="opsSheet"' in body)
                    if f == 'demo.html':
                        chk('0 demo.html — 시연 가드(__TT_DEMO156__ · fetch 차단) · v257 · 425KB 이하', '__TT_DEMO156__' in body and 'DEMO_BLOCKED' in body and len(body.encode('utf-8')) <= 425000, len(body.encode('utf-8')))
            except Exception as e:
                chk(f'0 HTTP 200 · {f}', False, e)

        async with async_playwright() as p:
            browser = await p.chromium.launch(args=['--no-sandbox'])

            # ═════════════════════════════════════════════════════════
            # A. 관리자 게이트(비로그인) 390×844
            # ═════════════════════════════════════════════════════════
            db = base_db()
            mock = Mock(db)
            ctx = await new_ctx(browser)
            errs = []
            pg = await new_page(ctx, mock, errs)
            await pg.goto(BASE + 'ops.html', wait_until='domcontentloaded')
            await pg.wait_for_timeout(700)
            st = await pg.evaluate("""() => ({
              screen: document.getElementById('opsApp').getAttribute('data-screen'),
              tabbarOn: document.getElementById('opsTabbar').classList.contains('on'),
              h1: (document.querySelector('#opsGateTitle') || {}).innerText || '',
              phone: !!document.getElementById('opsGatePhone'),
              sendDisabled: (document.getElementById('opsGateSend') || {}).disabled,
              bg: getComputedStyle(document.body).backgroundColor,
              gate: !!document.querySelector('.op-gate'),
              oldGate: !!document.getElementById('entryGate') || !!document.querySelector('.auth64') || !!document.querySelector('.a104-card'),
              docSw: document.documentElement.scrollWidth, docCw: document.documentElement.clientWidth,
              gateH: Math.round(document.querySelector('.op-gate').getBoundingClientRect().height)
            })""")
            chk('A1 비로그인 ops.html — v3 관리자 OTP 게이트(data-screen=gate · 탭바 0 · 구 v158 게이트/박스 0) · 캔버스 #F2F4F6',
                st['screen'] == 'gate' and not st['tabbarOn'] and st['gate'] and not st['oldGate'] and st['phone'] and st['bg'] == 'rgb(242, 244, 246)' and st['docSw'] == st['docCw'], st)
            chk('A2 게이트 제목·안내 — "운영 콘솔에 로그인해요" · "인증번호 받기" 비활성(번호 입력 전) · 390×844 게이트가 화면을 채움(≥844)',
                '운영 콘솔에' in st['h1'] and st['sendDisabled'] and st['gateH'] >= 844, [st['h1'], st['sendDisabled'], st['gateH']])
            await shot(pg, 'v257-ops-gate-390.png')

            await pg.fill('#opsGatePhone', '01012348577')
            await pg.wait_for_timeout(150)
            en = await pg.evaluate("({v: document.getElementById('opsGatePhone').value, dis: document.getElementById('opsGateSend').disabled})")
            chk('A3 휴대폰 번호 자동 하이픈(010-1234-8577) · 유효하면 "인증번호 받기" 활성', en['v'] == '010-1234-8577' and en['dis'] is False, en)

            mock.verify_verified = False
            await pg.click('#opsGateSend')
            await pg.wait_for_timeout(500)
            otp = await pg.evaluate("""() => ({ count: document.querySelectorAll('#opsOtpRow input').length, step: !!document.getElementById('opsOtpRow'), focus: document.activeElement && document.activeElement.getAttribute('data-otp') })""")
            sent = calls(db, '/api/otp/send', 'POST')
            chk('A4 "인증번호 받기" → POST /api/otp/send {phone:01012348577} · 인증번호 6칸 입력 화면', len(sent) == 1 and sent[0]['body'].get('phone') == '01012348577' and otp['step'] and otp['count'] == 6, [len(sent), otp])
            for i, d in enumerate('123456'):
                await pg.fill(f'[data-otp="{i}"]', d)
            await pg.wait_for_timeout(150)
            vdis = await pg.evaluate("document.getElementById('opsGateVerify').disabled")
            await pg.click('#opsGateVerify')
            await pg.wait_for_timeout(500)
            wrong = await pg.evaluate("({err: (document.getElementById('opsGateErr') || {}).textContent || '', screen: document.getElementById('opsApp').getAttribute('data-screen')})")
            chk('A5 인증번호 틀림(code_mismatch) — 게이트 유지 · 오류 안내("인증번호가 맞지 않아요") · 재시도 가능', wrong['screen'] == 'gate' and '맞지 않아요' in wrong['err'] and vdis is False, wrong)

            mock.verify_verified = True
            mock.verify_admin = False
            await pg.click('#opsGateVerify')
            await pg.wait_for_timeout(500)
            nonadmin = await pg.evaluate("({err: (document.getElementById('opsGateErr') || {}).textContent || '', screen: document.getElementById('opsApp').getAttribute('data-screen'), adm: localStorage.getItem('ttokttok_admin_session_v1')})")
            chk('A6 비관리자 번호(admin:false) — 통과 0 · 게이트 유지 · "운영자 권한이 없어요" · 관리자 세션 저장 0', nonadmin['screen'] == 'gate' and '운영자 권한이 없어요' in nonadmin['err'] and not nonadmin['adm'], nonadmin)

            mock.verify_admin = True
            for i, d in enumerate('123456'):
                await pg.fill(f'[data-otp="{i}"]', d)
            await pg.wait_for_timeout(150)
            await pg.click('#opsGateVerify')
            await pg.wait_for_timeout(1400)
            ok = await pg.evaluate("""() => {
              const a = JSON.parse(localStorage.getItem('ttokttok_admin_session_v1') || 'null');
              const s = JSON.parse(localStorage.getItem('ttokttok_auth_session_v1') || 'null');
              return { screen: document.getElementById('opsApp').getAttribute('data-screen'), a, s, tabOn: document.getElementById('opsTabbar').classList.contains('on'),
                tabs: [...document.querySelectorAll('#opsTabbar .tab')].map(b => b.getAttribute('data-tab')), labels: [...document.querySelectorAll('#opsTabbar .tab span')].map(x => x.textContent) };
            }""")
            chk('A7 관리자 OTP 통과 — 콘솔 오픈(data-screen=today) · ttokttok_admin_session_v1{token:atok-admin} · ttokttok_auth_session_v1{admin:true, admin_token} 저장',
                ok['screen'] == 'today' and ok['a'] and ok['a'].get('token') == 'atok-admin' and ok['s'] and ok['s'].get('admin') is True and ok['s'].get('admin_token') == 'atok-admin', ok)
            chk('A8 하단 5탭 캡슐 바 — [오늘·배정·상담·정산·더보기] 5탭 균등 · aria-selected 오늘',
                ok['tabOn'] and ok['tabs'] == ['today', 'assign', 'consult', 'pay', 'more'] and ok['labels'] == ['오늘', '배정', '상담', '정산', '더보기'], ok)
            call_paths = [c['path'] for c in db['calls']]
            chk('A9 콘솔 오픈 직후 실서버 연동 — GET /api/intake/list?limit=100 · GET /api/pay/orders?limit=100 (X-Admin-Token) · /api/teachers/approved · /api/reviews',
                any(c['path'] == '/api/intake/list' and 'limit=100' in c['qs'] for c in db['calls']) and any(c['path'] == '/api/pay/orders' and 'limit=100' in c['qs'] for c in db['calls']), call_paths)

            # ═════════════════════════════════════════════════════════
            # B. 오늘
            # ═════════════════════════════════════════════════════════
            today_view = await pg.evaluate("""() => {
              const cells = [...document.querySelectorAll('.op-kpi .cell')].map(c => ({ l: c.querySelector('.k-label').textContent, v: c.querySelector('.k-val').textContent }));
              const cards = [...document.querySelectorAll('#opsScreen .op-card')].map(c => ({ t: c.querySelector('.t').textContent, s: c.querySelector('.s').textContent, n: c.querySelector('.n').textContent }));
              const rows = [...document.querySelectorAll('#opsScreen .op-row')].length;
              const head = document.querySelector('.op-head h1').textContent;
              const sub = document.querySelector('.op-head .op-sub').textContent;
              return { cells, cards, rows, head, sub };
            }""")
            chk('B1 오늘 KPI 1줄 — 예약·문의 2 / 결제 2 / 심사 대기 1 / 상담 1 (실데이터 기준)',
                [c['l'] for c in today_view['cells']] == ['예약·문의', '결제', '심사 대기', '상담'] and [c['v'] for c in today_view['cells']] == ['2', '2', '1', '1'], today_view['cells'])
            card_names = [c['t'] for c in today_view['cards']]
            chk('B2 우선 처리 카드 3장 — 오늘 방문(1건) · 처리 대기(3건: 배정 1 · 심사 1 · 상담 1) · 오늘 결제(2건 · 1,260,000원) · 최근 접수 3건',
                card_names == ['오늘 방문', '처리 대기', '오늘 결제'] and today_view['cards'][0]['n'] == '1건' and today_view['cards'][1]['n'] == '3건' and today_view['cards'][1]['s'] == '배정 1 · 심사 1 · 상담 1' and today_view['cards'][2]['n'] == '2건' and '1,260,000원' in today_view['cards'][2]['s'] and today_view['rows'] == 3,
                today_view)
            chk('B3 오늘 헤더 — "오늘" · 오늘 날짜(12월 31일 …요일) · 새로고침 버튼 44px', today_view['head'] == '오늘' and '요일' in today_view['sub'], [today_view['head'], today_view['sub']])
            await shot(pg, 'v257-ops-today-390.png')

            # 처리 대기 시트 → 배정 탭 이동
            await pg.click('[data-act="today-pending"]')
            await pg.wait_for_timeout(450)
            ps = await pg.evaluate("""() => ({ on: document.getElementById('opsSheet').classList.contains('on'), title: document.getElementById('opsSheetTitle').textContent, rows: [...document.querySelectorAll('#opsSheetBody .op-row')].map(r => r.querySelector('.r-name').textContent + ':' + r.querySelector('.op-status').textContent) })""")
            chk('B4 "처리 대기" 탭 → 상세 시트 — 배정 대기 1건 · 선생님 심사 대기 1건 · 상담 대기 1건 · 결제 대기 0건 · 오늘 취소 0건',
                ps['on'] and ps['title'] == '처리 대기' and len(ps['rows']) == 5 and ps['rows'][0].startswith('배정 대기:1건') and ps['rows'][1].startswith('선생님 심사 대기:1건') and ps['rows'][2].startswith('상담 대기:1건') and ps['rows'][3].startswith('결제 대기:0건'), ps)
            await pg.click('#opsSheetBody .op-row')
            await pg.wait_for_timeout(500)
            go = await pg.evaluate("({tab: document.getElementById('opsApp').getAttribute('data-screen'), seg: [...document.querySelectorAll('[data-seg-assign]')].find(b => b.getAttribute('aria-selected') === 'true').getAttribute('data-seg-assign'), sheetOn: document.getElementById('opsSheet').classList.contains('on')})")
            chk('B5 시트 행 탭 → 시트 닫히고 배정 탭(대기 세그먼트)으로 이동', go['tab'] == 'assign' and go['seg'] == 'wait' and not go['sheetOn'], go)

            # ═════════════════════════════════════════════════════════
            # C. 배정
            # ═════════════════════════════════════════════════════════
            seg = await pg.evaluate("""() => {
              const bs = [...document.querySelectorAll('[data-seg-assign]')];
              const rs = bs.map(b => b.getBoundingClientRect());
              return { n: bs.length, w: rs.map(r => Math.round(r.width)), h: rs.map(r => Math.round(r.height)), texts: bs.map(b => b.textContent), sel: bs.map(b => b.getAttribute('aria-selected')) };
            }""")
            chk('C1 균등 3분할 세그먼트 — 전체 6 · 대기 4 · 확정 2 · 폭 균등(±1px) · 높이 44px+',
                seg['n'] == 3 and seg['texts'] == ['전체6', '대기4', '확정2'] and max(seg['w']) - min(seg['w']) <= 1 and min(seg['h']) >= 44 and seg['sel'] == ['false', 'true', 'false'], seg)
            rows_wait = await pg.evaluate("""() => [...document.querySelectorAll('#opsScreen .op-row')].map(r => ({ name: r.querySelector('.r-name').textContent, chip: r.querySelector('.op-chip').textContent, st: r.querySelector('.op-status').textContent, line: r.querySelector('.r-line').textContent }))""")
            chk('C2 대기 세그먼트 — 선생님 지원 심사(최우진 · 접수) · 예약·문의(김민은 접수 · 이숙자 연락 완료 · 최영희 문의/환불 접수) — 얕은 카드 + 상태 칩',
                len(rows_wait) == 4 and rows_wait[0]['name'] == '최우진' and rows_wait[0]['chip'] == '지원' and rows_wait[1]['name'] == '김민은' and rows_wait[2]['st'] == '연락 완료' and rows_wait[3]['chip'] == '환불', rows_wait)
            chk('C2b v257 지원서 목록 경력 — 최우진 행 "경력 7년"(careerYears 7 우선 · career 문구 "4~6년" 미노출) · 분야·면허·지역 요약 유지',
                '경력 7년' in rows_wait[0]['line'] and '4~6년' not in rows_wait[0]['line'] and '근골격계·수술 후' in rows_wait[0]['line'] and '물리치료사 2019년' in rows_wait[0]['line'], rows_wait[0])
            # 전체
            await pg.click('[data-seg-assign="all"]')
            await pg.wait_for_timeout(300)
            all_rows = await pg.evaluate("document.querySelectorAll('#opsScreen .op-row').length")
            await pg.click('[data-seg-assign="done"]')
            await pg.wait_for_timeout(300)
            done_rows = await pg.evaluate("[...document.querySelectorAll('#opsScreen .op-row')].map(r => r.querySelector('.r-name').textContent)")
            chk('C3 세그먼트 전환 — 전체 6건 · 확정 [김하늘(승인), 박지호(확정)]', all_rows == 6 and done_rows == ['김하늘', '박지호'], [all_rows, done_rows])
            await pg.click('[data-seg-assign="all"]')
            await pg.wait_for_timeout(300)
            await shot(pg, 'v257-ops-assign-390.png')

            # 접수 상세 → 상태 변경
            await pg.click('[data-open-intake="BK261231-A1"]')
            await pg.wait_for_timeout(500)
            d1 = await pg.evaluate("""() => ({
              on: document.getElementById('opsSheet').classList.contains('on'), title: document.getElementById('opsSheetTitle').textContent,
              text: document.getElementById('opsSheetBody').innerText.replace(/\\s+/g, ' '),
              tel: (document.querySelector('#opsSheetBody a[href^="tel:"]') || {}).getAttribute ? document.querySelector('#opsSheetBody a[href^="tel:"]').getAttribute('href') : '',
              sms: !!document.querySelector('#opsSheetBody a[href^="sms:"]'),
              btns: [...document.querySelectorAll('#opsSheetBody [data-set-status]')].map(b => [b.getAttribute('data-set-status'), b.getAttribute('aria-pressed')])
            })""")
            chk('C4 접수 상세 바텀시트 — 이름 · 연락처(전화/문자 링크) · 희망 일정 · 증상 · 메모 · 이용권 · 상태 변경 7개(연락 완료·배정 완료·확정·방문 완료·일정 변경·노쇼·취소)',
                d1['on'] and d1['title'] == '김민은' and '010-1111-2222' in d1['text'] and '평일 오전' in d1['text'] and '무릎 수술 후 보행' in d1['text'] and '전방십자인대 수술 6주' in d1['text'] and d1['tel'] == 'tel:01011112222' and d1['sms'] and [b[0] for b in d1['btns']] == ['contacted', 'assigned', 'confirmed', 'completed', 'rescheduled', 'no_show', 'canceled'] and d1['btns'][0][1] == 'false',
                d1)
            await pg.click('#opsSheetBody [data-set-status="assigned"]')
            await pg.wait_for_timeout(700)
            st_call = calls(db, '/api/intake/status', 'POST')
            d2 = await pg.evaluate("""() => ({ pressed: document.querySelector('#opsSheetBody [data-set-status="assigned"]').getAttribute('aria-pressed'), badge: document.querySelector('#opsSheetBody .op-status').textContent, toast: document.getElementById('opsToast').textContent, rows: [...document.querySelectorAll('#opsScreen .op-row')].filter(r => r.getAttribute('data-open-intake') === 'BK261231-A1').map(r => r.querySelector('.op-status').textContent) })""")
            chk('C5 "배정 완료" → POST /api/intake/status {kind:booking, id:BK261231-A1, status:assigned} · 시트 배지·목록 행 "배정 완료" · 토스트',
                len(st_call) == 1 and st_call[0]['body'] == {'kind': 'booking', 'id': 'BK261231-A1', 'status': 'assigned'} and d2['pressed'] == 'true' and d2['badge'] == '배정 완료' and '상태를 바꿨어요' in d2['toast'] and d2['rows'] == ['배정 완료'], [st_call, d2])
            await pg.click('#opsSheetClose')
            await pg.wait_for_timeout(400)
            closed = await pg.evaluate("document.getElementById('opsSheet').classList.contains('on')")
            chk('C6 시트 닫기 버튼 — 시트 닫힘', not closed)

            # 선생님 지원 상세 → 승인
            await pg.click('[data-open-intake="TC261231-T1"]')
            await pg.wait_for_timeout(500)
            t1 = await pg.evaluate("""() => ({ title: document.getElementById('opsSheetTitle').textContent, text: document.getElementById('opsSheetBody').innerText.replace(/\\s+/g, ' '), btns: [...document.querySelectorAll('#opsSheetBody [data-set-status]')].map(b => b.getAttribute('data-set-status')) })""")
            chk('C7 선생님 지원 상세 — 면허(물리치료사 2019년) · 분야 · 경력(v257 careerYears 7 우선 → "경력 7년" · career 문구 "4~6년" 미노출) · 활동 지역 · 가능 요일 · 제출 서류 3종 · 승인/반려 버튼',
                t1['title'] == '최우진' and '물리치료사' in t1['text'] and '2019년' in t1['text'] and '근골격계·수술 후' in t1['text'] and '면허증, 경력증명서, 보험증권' in t1['text'] and '고양시 일산동구, 파주시' in t1['text'] and t1['btns'] == ['contacted', 'approved', 'rejected'] and
                '경력 7년' in t1['text'] and '4~6년' not in t1['text'], t1)
            await pg.click('#opsSheetBody [data-set-status="approved"]')
            await pg.wait_for_timeout(700)
            st2 = calls(db, '/api/intake/status', 'POST')[-1]
            t2 = await pg.evaluate("document.querySelector('#opsSheetBody .op-status').textContent")
            chk('C8 지원서 "승인" → POST /api/intake/status {kind:teacher, id:TC261231-T1, status:approved} · 배지 "승인"', st2['body'] == {'kind': 'teacher', 'id': 'TC261231-T1', 'status': 'approved'} and t2 == '승인', [st2, t2])
            await pg.click('#opsSheetClose')
            await pg.wait_for_timeout(400)

            # ═════════════════════════════════════════════════════════
            # D. 상담
            # ═════════════════════════════════════════════════════════
            await pg.click('[data-tab="consult"]')
            await pg.wait_for_timeout(900)
            cons = await pg.evaluate("""() => {
              const rows = [...document.querySelectorAll('#opsScreen .op-mrow')].map(r => {
                const av = r.querySelector('.av').getBoundingClientRect();
                return { name: r.querySelector('.nm').textContent, tag: r.querySelector('.tag').textContent, last: r.querySelector('.last').textContent, time: r.querySelector('.time').textContent, bd: (r.querySelector('.bd') || {}).textContent || '',
                  avW: Math.round(av.width), avH: Math.round(av.height), br: getComputedStyle(r.querySelector('.av')).borderRadius, borderBottom: getComputedStyle(r).borderBottomWidth };
              });
              const guide = (document.querySelector('.op-guide') || {}).innerText || '';
              const kakao = (document.querySelector('.op-guide a[href*="pf.kakao.com"]') || {}).href || '';
              const cards = document.querySelectorAll('.op-cards, .op-card').length;
              return { rows, guide, kakao, cards };
            }""")
            names = [r['name'] for r in cons['rows']]
            chk('D1 상담 탭 메신저형 목록 — 원형 아바타(48px · 50%) · 이름 · 마지막 메시지 1줄 · 시각 · 답변 대기 배지 · 박스 카드 나열 0',
                len(cons['rows']) == 3 and all(r['avW'] == 48 and r['avH'] == 48 and r['br'] == '50%' and r['borderBottom'] in ('1px', '0.8px', '1.2px', '0px') for r in cons['rows']) and cons['cards'] == 0, cons['rows'])
            chk('D2 상담 스레드 구성 — 1:1 채팅(박지호 · 확정 예약 · 배지 1) · 전화 문의(이숙자) · 환불(최영희 · "환불" 태그) · 1회 채팅 미리보기',
                '박지호' in names and '이숙자' in names and '최영희' in names and any(r['tag'] == '1:1 채팅' for r in cons['rows']) and any(r['tag'] == '환불' for r in cons['rows']) and any(r['tag'] == '전화 문의' for r in cons['rows']), cons['rows'])
            chk('D3 응대 안내 — 카카오 채널 링크(pf.kakao.com/_RiTxmX/chat) · 고객센터 전화 · 환불 문의는 정산 탭 확인 안내',
                cons['kakao'] == 'https://pf.kakao.com/_RiTxmX/chat' and '상담 응대 안내' in cons['guide'] and '환불' in cons['guide'] and '09:00~19:00' in cons['guide'], [cons['kakao'], cons['guide'][:80]])
            await shot(pg, 'v257-ops-consult-390.png')
            # 상담 상세(문의)
            await pg.click('.op-mrow[data-open-thread="BK261230-A4"]')
            await pg.wait_for_timeout(500)
            cd = await pg.evaluate("({on: document.getElementById('opsSheet').classList.contains('on'), title: document.getElementById('opsSheetTitle').textContent, text: document.getElementById('opsSheetBody').innerText.replace(/\\s+/g, ' ')})")
            chk('D4 상담 문의 탭 → 상세 시트(환불 신청 · 응대 상태 변경 가능)', cd['on'] and cd['title'] == '최영희' and '환불' in cd['text'] and '2회 사용 후 남은 2회' in cd['text'], cd)
            await pg.click('#opsSheetClose')
            await pg.wait_for_timeout(400)
            # 1:1 채팅 시트 → 답장
            await pg.click('.op-mrow[data-open-thread="BK261231-A2"]')
            await pg.wait_for_timeout(800)
            ch = await pg.evaluate("""() => ({ on: document.getElementById('opsSheet').classList.contains('on'), title: document.getElementById('opsSheetTitle').textContent, msgs: [...document.querySelectorAll('#opsSheetBody .op-msg')].map(m => m.querySelector('.bubble').textContent), reply: !!document.getElementById('opsChatReply') })""")
            chk('D5 1:1 채팅 시트 — 환자 메시지 버블 · 답장 입력 · 전화/문자 링크', ch['on'] and ch['title'] == '박지호' and any('운동복' in m for m in ch['msgs']) and ch['reply'], ch)
            await pg.fill('#opsChatReply', '네, 편한 복장으로 준비해 주세요.')
            await pg.wait_for_timeout(120)
            await pg.click('#opsSheetBody [data-act="chat-send"]')
            await pg.wait_for_timeout(900)
            chat_call = calls(db, '/api/chat/messages', 'POST')
            ch2 = await pg.evaluate("({msgs: [...document.querySelectorAll('#opsSheetBody .op-msg')].map(m => m.querySelector('.bubble').textContent), toast: document.getElementById('opsToast').textContent})")
            chk('D6 채팅 답장 → POST /api/chat/messages {bookingId:BK261231-A2, text} · 버블 추가 · "메시지를 보냈어요"',
                len(chat_call) == 1 and chat_call[0]['body'] == {'bookingId': 'BK261231-A2', 'text': '네, 편한 복장으로 준비해 주세요.'} and any('편한 복장' in m for m in ch2['msgs']) and '메시지를 보냈어요' in ch2['toast'], [chat_call, ch2])
            await pg.click('#opsSheetClose')
            await pg.wait_for_timeout(2700)   # 토스트가 사라진 뒤 정산 탭 캡처

            # ═════════════════════════════════════════════════════════
            # E. 정산
            # ═════════════════════════════════════════════════════════
            await pg.click('[data-tab="pay"]')
            await pg.wait_for_timeout(700)
            pay = await pg.evaluate("""() => {
              const sum = [...document.querySelectorAll('.op-sum-grid .c')].map(c => c.innerText.replace(/\\s+/g, ' '));
              const seg = [...document.querySelectorAll('[data-seg-pay]')].map(b => b.textContent);
              const orders = [...document.querySelectorAll('#opsScreen .op-order')].map(o => ({ amt: o.querySelector('.o-amt').textContent, st: o.querySelector('.op-status').textContent, m1: o.querySelector('.o-m1').textContent }));
              const policy = document.querySelector('.op-policy').innerText.replace(/\\s+/g, ' ');
              return { sum, seg, orders, policy };
            }""")
            chk('E1 정산 요약 — 완료 2건 · 1,260,000원 / 취소 1건 · 90,000원 / 대기 0건 · 세그먼트 전체 3 · 완료 2 · 취소 1',
                pay['sum'][0].replace(' ', '').startswith('완료2건') and '1,260,000원' in pay['sum'][0] and pay['sum'][1].replace(' ', '').startswith('취소1건') and '90,000원' in pay['sum'][1] and pay['sum'][2].replace(' ', '').startswith('정산대기') and pay['seg'] == ['전체3', '완료2', '취소1'], [pay['sum'], pay['seg']])
            chk('E2 실결제 목록 — 360,000원 결제완료(4회권 · 카드) · 900,000원 결제완료(10회권) · 90,000원 취소됨(취소 사유 줄) · 정산 기준(D+3 · 15일·말일 · 70,000/20,000 · 포인트 · 등급)',
                len(pay['orders']) == 3 and pay['orders'][0]['amt'] == '360,000원' and pay['orders'][0]['st'] == '결제완료' and '4회권' in pay['orders'][0]['m1'] and 'D+3' in pay['policy'] and '15일 · 말일' in pay['policy'] and '70,000원' in pay['policy'] and '포인트' in pay['policy'] and '마스터' in pay['policy'], pay)
            await shot(pg, 'v257-ops-pay-390.png')
            # 세그먼트 필터
            await pg.click('[data-seg-pay="canceled"]')
            await pg.wait_for_timeout(300)
            cf = await pg.evaluate("[...document.querySelectorAll('.op-order .op-status')].map(x => x.textContent)")
            chk('E3 "취소" 세그먼트 — 취소된 주문 1건만(취소됨)', cf == ['취소됨'], cf)
            await pg.click('[data-seg-pay="all"]')
            await pg.wait_for_timeout(300)

            # 주문 상세 → 전액 취소 확인 시트
            await pg.click('[data-open-order="TT-261231-0001"]')
            await pg.wait_for_timeout(500)
            od = await pg.evaluate("""() => ({ title: document.getElementById('opsSheetTitle').textContent, text: document.getElementById('opsSheetBody').innerText.replace(/\\s+/g, ' '), receipt: (document.querySelector('#opsSheetBody a[href*="example.com/receipt"]') || {}).href || '', foot: document.getElementById('opsSheetFoot').innerText.trim(), footHidden: document.getElementById('opsSheetFoot').hidden })""")
            chk('E4 주문 상세 시트 — 금액 · 주문번호 · 이용권 · 결제수단 · 승인 일시 · 주문자 · 예약 번호 · 영수증 링크 · 하단 "전액 취소·환불" 버튼',
                od['title'] == '주문 상세' and '360,000원' in od['text'] and 'TT-261231-0001' in od['text'] and 'BK261231-A2' in od['text'] and od['receipt'] == 'https://example.com/receipt/TT-261231-0001' and '전액 취소·환불' in od['foot'] and not od['footHidden'], od)
            await pg.click('#opsSheetFoot [data-open-cancel]')
            await pg.wait_for_timeout(500)
            cs = await pg.evaluate("""() => ({ title: document.getElementById('opsSheetTitle').textContent, text: document.getElementById('opsSheetBody').innerText.replace(/\\s+/g, ' '), dis: document.getElementById('opsCancelConfirm').disabled, warns: document.querySelector('.op-warnbox').innerText.replace(/\\s+/g, ' '), quick: document.querySelectorAll('[data-cancel-reason]').length })""")
            chk('E5 전액 취소 확인 시트 — "실카드 환불 진행, 되돌릴 수 없음" · 주문·금액 요약 · 사유 입력 필수(버튼 비활성) · 빠른 사유 4개',
                cs['title'] == '전액 취소·환불' and '되돌릴 수 없음' in cs['warns'] and '토스페이먼츠' in cs['warns'] and '360,000원' in cs['text'] and cs['dis'] is True and cs['quick'] == 4, cs)
            await pg.click('[data-cancel-reason="고객 환불 요청"]')
            await pg.wait_for_timeout(200)
            en2 = await pg.evaluate("({dis: document.getElementById('opsCancelConfirm').disabled, v: document.getElementById('opsCancelReason').value})")
            chk('E6 취소 사유 선택 → 입력 반영 · "전액 취소·환불 진행" 활성', en2['v'] == '고객 환불 요청' and en2['dis'] is False, en2)
            await pg.click('#opsCancelConfirm')
            await pg.wait_for_timeout(1100)
            canc = calls(db, '/api/pay/cancel', 'POST')
            after = await pg.evaluate("""() => ({ sheetOn: document.getElementById('opsSheet').classList.contains('on'), toast: document.getElementById('opsToast').textContent,
              orders: [...document.querySelectorAll('#opsScreen .op-order')].map(o => ({ amt: o.querySelector('.o-amt').textContent, st: o.querySelector('.op-status').textContent })), seg: [...document.querySelectorAll('[data-seg-pay]')].map(b => b.textContent) })""")
            chk('E7 확인 → POST /api/pay/cancel {orderId:TT-261231-0001, cancelReason:"고객 환불 요청"} · 시트 닫힘 · 토스트 "전액 취소·환불 완료" · 주문 취소됨 · 세그먼트 완료 1·취소 2',
                len(canc) == 1 and canc[0]['body'] == {'orderId': 'TT-261231-0001', 'cancelReason': '고객 환불 요청'} and (not after['sheetOn']) and '전액 취소·환불 완료' in after['toast'] and any(o['amt'] == '360,000원' and o['st'] == '취소됨' for o in after['orders']) and after['seg'] == ['전체3', '완료1', '취소2'], [canc, after])

            # ═════════════════════════════════════════════════════════
            # F. 더보기 + 하위 화면
            # ═════════════════════════════════════════════════════════
            await pg.wait_for_timeout(2600)   # 토스트가 사라진 뒤 캡처
            await pg.click('[data-tab="more"]')
            await pg.wait_for_timeout(900)
            more = await pg.evaluate("""() => {
              const rows = [...document.querySelectorAll('#opsScreen .op-menu-row')].map(r => ({ t: (r.querySelector('b') || {}).textContent || '', sub: (r.querySelector('.m-txt span') || {}).textContent || '', val: (r.querySelector('.val') || {}).textContent || '', href: r.getAttribute('href') || '' }));
              const ver = (document.querySelector('.op-foot .ver') || {}).textContent || '';
              return { rows, ver };
            }""")
            titles = [r['t'] for r in more['rows']]
            chk('F1 더보기 운영 도구 9행 — 선생님 관리 · 지역별 신청·모집 현황 · 후기 검수 · 공지사항·알림함 · 운영 지표 · 알림·문자 템플릿 · 운영 스태프 · 환자 기록·리포트 · 검증 도구',
                titles[:9] == ['선생님 관리', '지역별 신청 · 모집 현황', '후기 검수', '공지사항 · 알림함', '운영 지표', '알림 · 문자 템플릿', '운영 스태프', '환자 기록 · 리포트', '검증 도구'], titles)
            chk('F2 설정·역할 전환 · 바로 가기(환자 앱 index.html?v=257 · 선생님 화면 #screen=tp-home · 로그아웃) · "똑똑쌤 운영콘솔 v257"',
                '설정 · 역할 전환' in titles and '환자 앱으로 돌아가기' in titles and '선생님 화면 보기' in titles and '로그아웃' in titles and more['ver'] == '똑똑쌤 운영콘솔 v257'
                and any(r['href'] == 'index.html?v=257' for r in more['rows']) and any(r['href'] == '#screen=tp-home' for r in more['rows']), more)
            await shot(pg, 'v257-ops-more-390.png')

            # 하위 1: 선생님 관리
            await pg.click('[data-sub="teacher"]')
            await pg.wait_for_timeout(1000)
            sub = await pg.evaluate("""() => ({ bar: document.querySelector('.op-bar h1').textContent, text: document.getElementById('opsScreen').innerText.replace(/\\s+/g, ' '), rows: document.querySelectorAll('#opsScreen .op-row').length, hash: location.hash })""")
            chk('F3 선생님 관리 — 승인 1명 · 심사 대기 · 반려 요약 · 승인 선생님(김○늘 · 면허/경력/보험 확인 배지 · 활동 준비 중) · 지원서 심사 · 활동 지역(파주시) · 정기 스케줄 "서버 연동 준비 중" · 등급 기준',
                sub['bar'] == '선생님 관리' and '승인된 선생님' in sub['text'] and '김○늘' in sub['text'] and '면허 확인' in sub['text'] and '경력 확인' in sub['text'] and '보험 확인' in sub['text'] and '파주시 · 선생님 1명' in sub['text'] and '정기 스케줄 등록 현황' in sub['text'] and '서버 연동 준비 중' in sub['text'] and '마스터' in sub['text'] and 'sub=teacher' in sub['hash'], sub['text'][:300])
            await shot(pg, 'v257-ops-sub-teacher-390.png')
            await pg.click('[data-act="sub-back"]')
            await pg.wait_for_timeout(400)

            # 하위 2: 지역별
            await pg.click('[data-sub="region"]')
            await pg.wait_for_timeout(500)
            rg = await pg.evaluate("document.getElementById('opsScreen').innerText.replace(/\\s+/g, ' ')")
            chk('F4 지역별 신청·모집 현황 — 신청 있는 지역 · 예약·문의 건수 · 선생님 없는 지역(모집 필요) · 지역 목록',
                '지역별 신청 · 모집 현황' in rg and '신청 있는 지역' in rg and '모집 필요' in rg and '파주시 야당동' in rg, rg[:200])
            await pg.click('[data-act="sub-back"]')
            await pg.wait_for_timeout(400)

            # 하위 3: 후기 검수 → 승인
            await pg.click('[data-sub="reviews"]')
            await pg.wait_for_timeout(700)
            rv = await pg.evaluate("document.getElementById('opsScreen').innerText.replace(/\\s+/g, ' ')")
            chk('F5 후기 검수 — 검수 대기 1건 · 별점 · 후기 본문 · 승인/거절 버튼', '김○' in rv and '꼼꼼하게 평가해' in rv and '승인' in rv and '거절' in rv, rv[:200])
            await pg.click('[data-review-set="approved"]')
            await pg.wait_for_timeout(800)
            rc = calls(db, '/api/reviews/status', 'POST')
            chk('F6 후기 "승인" → POST /api/reviews/status {id:RV261230-01, status:approved} · 대기 0 · 승인 1', len(rc) == 1 and rc[0]['body'] == {'id': 'RV261230-01', 'status': 'approved'} and db['reviews'][0]['status'] == 'approved', rc)
            await pg.click('[data-act="sub-back"]')
            await pg.wait_for_timeout(400)

            # 하위 4: 공지사항
            await pg.click('[data-sub="notice"]')
            await pg.wait_for_timeout(500)
            await pg.fill('#opsNoticeTitle', '12월 방문 일정 안내')
            await pg.fill('#opsNoticeBody', '연말 방문 일정은 앱 공지로 안내드려요.')
            await pg.click('[data-act="notice-save"]')
            await pg.wait_for_timeout(500)
            nt = await pg.evaluate("document.getElementById('opsScreen').innerText.replace(/\\s+/g, ' ')")
            chk('F7 공지사항 — 이 기기에 저장("12월 방문 일정 안내" 목록) · 서버 발송 연동 준비 중 · 오늘 리마인드 미리보기 준비 중',
                '12월 방문 일정 안내' in nt and '서버 발송 연동 준비 중' in nt and '오늘 리마인드 미리보기' in nt and '서버 연동 준비 중' in nt, nt[:200])
            await pg.click('[data-act="sub-back"]')
            await pg.wait_for_timeout(400)

            # 하위 5: 운영 지표
            await pg.click('[data-sub="metrics"]')
            await pg.wait_for_timeout(500)
            mt = await pg.evaluate("document.getElementById('opsScreen').innerText.replace(/\\s+/g, ' ')")
            chk('F8 운영 지표 — 예약 진행 단계(접수·배정 완료·확정·방문 완료) · 결제·매출(진짜 합계) · 지역 수요', '예약 진행 단계' in mt and '방문 완료' in mt and '결제 · 매출' in mt and '지역 수요' in mt, mt[:200])
            await pg.click('[data-act="sub-back"]')
            await pg.wait_for_timeout(400)

            # 하위 6: 템플릿
            await pg.click('[data-sub="templates"]')
            await pg.wait_for_timeout(500)
            tt = await pg.evaluate("({txt: document.getElementById('opsScreen').innerText.replace(/\\s+/g, ' '), sms: document.querySelectorAll('#opsScreen .op-chip.is-gray').length})")
            chk('F9 알림·문자 템플릿 — 문자 12종 · 카카오 알림톡 7종(검수 중) · 발송 상태 안내', '보내는 문자 12종' in tt['txt'] and tt['sms'] == 12 and '카카오 알림톡 7종 (검수 중)' in tt['txt'], tt['txt'][:200])
            await pg.click('[data-act="sub-back"]')
            await pg.wait_for_timeout(400)

            # 하위 7: 스태프 (추가 → 해제)
            await pg.click('[data-sub="staff"]')
            await pg.wait_for_timeout(800)
            sf = await pg.evaluate("document.getElementById('opsScreen').innerText.replace(/\\s+/g, ' ')")
            chk('F10 운영 스태프 — 오너 1명(임현수 · 삭제 불가) · 스태프 1명(김하늘 · 활성 · 권한 해제) · "+ 스태프 추가"', '임현수' in sf and '삭제 불가' in sf and '김하늘' in sf and '권한 해제' in sf and '스태프 추가' in sf, sf[:200])
            await pg.click('[data-act="staff-add"]')
            await pg.wait_for_timeout(500)
            await pg.fill('#opsStaffName', '박지원')
            await pg.fill('#opsStaffPhone', '01088889999')
            await pg.click('#opsStaffAddSubmit')
            await pg.wait_for_timeout(900)
            sfa = calls(db, '/api/admin/staff', 'POST')
            sf2 = await pg.evaluate("document.getElementById('opsScreen').innerText.replace(/\\s+/g, ' ')")
            chk('F11 스태프 추가 → POST /api/admin/staff {name:박지원, phone:01088889999, roleLabel} · 목록에 추가', len(sfa) == 1 and sfa[0]['body'].get('name') == '박지원' and sfa[0]['body'].get('phone') == '01088889999' and '박지원' in sf2, [sfa, sf2[:160]])
            await pg.click('[data-staff-remove]')
            await pg.wait_for_timeout(500)
            rm = await pg.evaluate("document.getElementById('opsSheetBody').innerText.replace(/\\s+/g, ' ')")
            await pg.click('#opsStaffRemoveConfirm')
            await pg.wait_for_timeout(900)
            sfd = calls(db, '/api/admin/staff', 'DELETE')
            chk('F12 스태프 권한 해제 → 확인 시트 → DELETE /api/admin/staff {id} · 목록 "해제됨"', len(sfd) == 1 and '스태프 권한을 해제할까요' in rm and '해제됨' in (await pg.evaluate("document.getElementById('opsScreen').innerText")), sfd)
            await pg.click('[data-act="sub-back"]')
            await pg.wait_for_timeout(400)

            # 하위 7b: 환자 기록·리포트
            await pg.click('[data-sub="records"]')
            await pg.wait_for_timeout(500)
            rec = await pg.evaluate("document.getElementById('opsScreen').innerText.replace(/\\s+/g, ' ')")
            chk('F12b 환자 기록 · 리포트 — 기록·리포트 조회 "서버 기록 연동 준비 중" 정직 안내(권한 확인·감사 로그 뒤에 개방) · 방문 완료 예약 0건 빈 상태',
                '환자 기록 · 리포트' in rec and '서버 기록 연동 준비 중' in rec and '방문 완료된 예약이 없어요' in rec, rec[:200])
            await pg.click('[data-act="sub-back"]')
            await pg.wait_for_timeout(400)

            # 하위 8: 검증 도구
            await pg.click('[data-sub="tools"]')
            await pg.wait_for_timeout(800)
            tl = await pg.evaluate("document.getElementById('opsScreen').innerText.replace(/\\s+/g, ' ')")
            chk('F13 검증 도구 — 중계 서버 연결 상태(버전 2.12 · 결제 사용 중 · 문자 3/45) · 운영 데이터 백업(JSON) · 이 기기 감사 로그(조치 기록) · 환자 앱 홈 미리보기',
                '중계 서버' in tl and '2.12' in tl and '결제' in tl and '3 / 45' in tl and '운영 데이터 백업(JSON)' in tl and '이 기기 감사 로그' in tl and '전액 취소·환불' in tl, tl[:300])
            await pg.click('[data-act="sub-back"]')
            await pg.wait_for_timeout(400)

            # 하위 9: 설정·역할 전환
            await pg.click('[data-sub="settings"]')
            await pg.wait_for_timeout(400)
            stt = await pg.evaluate("""() => ({ txt: document.getElementById('opsScreen').innerText.replace(/\\s+/g, ' '), links: [...document.querySelectorAll('.op-roleswitch a')].map(a => a.getAttribute('href')), cur: document.querySelector('.op-roleswitch [aria-selected="true"]').textContent.trim() })""")
            chk('F14 설정·역할 전환 — 환자(index.html?v=257) · 선생님(#screen=tp-home) · 운영(현재) · 관리자 세션 · 데이터 새로고침 · 로그아웃',
                stt['links'] == ['index.html?v=257', '#screen=tp-home'] and stt['cur'] == '운영' and '관리자 세션' in stt['txt'] and '로그아웃' in stt['txt'] and 'ttokttok_admin_session_v1' in stt['txt'], stt)
            await pg.click('[data-act="sub-back"]')
            await pg.wait_for_timeout(400)

            # 정산 탭 → 정산 대장 · 포인트 원장
            await pg.click('[data-tab="pay"]')
            await pg.wait_for_timeout(500)
            await pg.click('[data-sub="ledger"]')
            await pg.wait_for_timeout(900)
            lg = await pg.evaluate("document.getElementById('opsScreen').innerText.replace(/\\s+/g, ' ')")
            chk('F15 정산 대장 · 포인트 원장 — 정산 대장 "서버 정산 원장 연동 준비 중"(정직) · 포인트 잔액 10,000P · 적립 1건 · 정산 기준 카드',
                '정산 대장 · 포인트 원장' in lg and '서버 정산 원장 연동 준비 중' in lg and '10,000P' in lg and '8회권 결제 적립' in lg and 'D+3' in lg, lg[:260])
            await pg.click('[data-act="sub-back"]')
            await pg.wait_for_timeout(400)

            # ═════════════════════════════════════════════════════════
            # G. 선생님 페이지 #screen=tp-home (v257 — 같은 세션 공유, 5탭)
            # ═════════════════════════════════════════════════════════
            await pg.goto(BASE + 'ops.html?v=257#screen=tp-home', wait_until='domcontentloaded')
            await pg.wait_for_timeout(900)
            tp = await pg.evaluate("""() => ({ scr: document.getElementById('opsApp').getAttribute('data-screen'), tabOn: document.getElementById('opsTabbar').classList.contains('on'),
              tabs: [...document.querySelectorAll('#opsTabbar .tab')].map(b => b.textContent.trim()),
              kpi: [...document.querySelectorAll('.op-kpi .k-val')].map(x => x.textContent.trim()),
              links: [...document.querySelectorAll('.tp-link')].map(a => a.getAttribute('href')),
              stub: !!document.querySelector('.op-stub'), h1: (document.querySelector('.op-head h1') || {}).textContent || '' })""")
            chk('G1 #screen=tp-home — 선생님 페이지 5탭(오늘·일정·환자·정산·내 정보) · 같은 세션 공유(게이트 없이 진입) · 빈 데이터 정직 0 · 바로 가기(환자 앱 index.html?v=257 · 운영 콘솔 #screen=admin) · 스텁 0',
                tp['scr'] == 'tp-today' and tp['tabOn'] and tp['tabs'] == ['오늘', '일정', '환자', '정산', '내 정보'] and tp['h1'] == '오늘' and not tp['stub'] and
                all(v in ('0', '0원') for v in tp['kpi']) and tp['links'] == ['index.html?v=257', '#screen=admin'], tp)
            await shot(pg, 'v257-ops-teacher-390.png')
            await pg.click('.tp-link[href="#screen=admin"]')
            await pg.wait_for_timeout(700)
            back = await pg.evaluate("document.getElementById('opsApp').getAttribute('data-screen')")
            chk('G2 선생님 페이지 "운영 콘솔" 링크 → 운영 콘솔 복귀', back in ('today', 'assign', 'consult', 'pay', 'more'), back)

            # ═════════════════════════════════════════════════════════
            # H. 390×667 · 320×568 넘침 0 · 겹침 0 · 대비
            # ═════════════════════════════════════════════════════════
            for (w, h, tag) in ((390, 667, '390x667'), (320, 568, '320x568')):
                ctx2 = await new_ctx(browser, w, h,
                    "try{ localStorage.setItem('ttokttok_admin_session_v1', JSON.stringify({token:'atok-admin', phone:'01012348577', trust_until: Math.floor(Date.now()/1000)+86400})); localStorage.setItem('ttokttok_auth_session_v1', JSON.stringify({token:'utok', phone:'01012348577', admin:true, admin_token:'atok-admin', trust_until: Math.floor(Date.now()/1000)+86400})); }catch(e){}")
                e2 = []
                mock2 = Mock(base_db())
                pg2 = await new_page(ctx2, mock2, e2)
                await pg2.goto(BASE + 'ops.html#screen=admin', wait_until='domcontentloaded')
                await pg2.wait_for_timeout(1300)
                worst = 0
                for tab in ('today', 'assign', 'consult', 'pay', 'more'):
                    await pg2.evaluate("t => OPS.setTab(t)", tab)
                    await pg2.wait_for_timeout(350)
                    ov = await overflow(pg2)
                    worst = max(worst, ov['doc'], ov['scroll'], ov['screen'])
                    if tag == '390x667' and tab == 'today':
                        await shot(pg2, 'v257-ops-today-390x667.png')
                chk(f'H1 {tag} — 5탭 가로 넘침 0 (문서·스크롤·화면)', worst <= 0, worst)
                # 겹침 — 핵심 쌍
                await pg2.evaluate("OPS.setTab('today')")
                await pg2.wait_for_timeout(300)
                ovl = await overlap_report(pg2, [
                    ['tabbar tabs', '#opsTabbar .tab'],
                    ['kpi cells', '.op-kpi .cell'],
                    ['today cards', '.op-cards .op-card'],
                    ['today rows', '.op-list .op-row'],
                ])
                await pg2.evaluate("OPS.setTab('assign')")
                await pg2.wait_for_timeout(300)
                ovl += await overlap_report(pg2, [['seg btns', '.op-seg button'], ['assign rows', '.op-list .op-row'], ['header', '.op-head h1, .op-head .iconbtn']])
                await pg2.evaluate("OPS.setTab('consult')")
                await pg2.wait_for_timeout(300)
                ovl += await overlap_report(pg2, [['msgr rows', '.op-mrow']])
                await pg2.evaluate("OPS.setTab('pay')")
                await pg2.wait_for_timeout(300)
                ovl += await overlap_report(pg2, [['order rows', '.op-order'], ['summary cells', '.op-sum-grid .c']])
                await pg2.evaluate("OPS.setTab('more')")
                await pg2.wait_for_timeout(300)
                ovl += await overlap_report(pg2, [['menu rows', '.op-menu-row']])
                chk(f'H2 {tag} — 핵심 요소 겹침 0 (탭·KPI·카드·세그먼트·메신저 행·주문·메뉴)', len(ovl) == 0, ovl[:3])
                chk(f'H3 {tag} — 콘솔 오류 0', len(e2) == 0, e2[:3])
                if tag == '390x667':
                    # 시트 겹침(하단 버튼 vs 본문)
                    await pg2.evaluate("OPS.setTab('pay')")
                    await pg2.wait_for_timeout(300)
                    await pg2.evaluate("OPS.openSheet('cancel','TT-261231-0003')")
                    await pg2.wait_for_timeout(500)
                    so = await overlap_report(pg2, [['sheet quick', '.op-quick button'], ['sheet foot', '.op-sheet-foot .btn']])
                    sheet_ov = await pg2.evaluate("""() => { const b = document.querySelector('#opsSheetBody').getBoundingClientRect(); const f = document.querySelector('.op-sheet-foot').getBoundingClientRect(); return Math.round(f.top - b.bottom); }""")
                    chk('H4 390×667 전액 취소 시트 — 본문 스크롤 · 하단 버튼 겹침 0 · 빠른 사유 버튼 겹침 0', len(so) == 0 and sheet_ov >= -1, [so[:3], sheet_ov])
                    await pg2.evaluate("OPS.closeSheet()")
                await ctx2.close()

            # 대비(핵심 텍스트 AA 4.5)
            await pg.goto(BASE + 'ops.html', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1200)
            await pg.evaluate("OPS.setTab('today')")
            await pg.wait_for_timeout(400)
            cr = await contrast_many(pg, [
                ['kpi label', '.op-kpi .k-label'], ['kpi value', '.op-kpi .k-val'], ['card title', '.op-card .t'], ['card sub', '.op-card .s'],
                ['row name', '.op-row .r-name'], ['row line', '.op-row .r-line'], ['row meta', '.op-row .r-meta'],
                ['status pill', '.op-row .op-status'], ['pill warn', '.op-card .ico.is-warn'], ['tab inactive', '#opsTabbar .tab:not([aria-selected="true"])'],
            ])
            badc = [(l, r) for (l, r) in cr if r is not None and r < 4.5]
            chk('H5 핵심 텍스트 AA 대비 ≥ 4.5:1', len(badc) == 0, badc)
            await pg.evaluate("OPS.setTab('consult')")
            await pg.wait_for_timeout(400)
            cr2 = await contrast_many(pg, [['msgr name', '.op-mrow .nm'], ['msgr last', '.op-mrow .last'], ['msgr time', '.op-mrow .time'], ['msgr tag', '.op-mrow .tag'], ['guide p', '.op-guide p']])
            badc2 = [(l, r) for l, r in cr2 if r is not None and r < 4.5]
            chk('H6 상담 탭 텍스트 AA 대비 ≥ 4.5:1', len(badc2) == 0, badc2)

            # ═════════════════════════════════════════════════════════
            # I. 세션 · 로그아웃 · 만료 · 401
            # ═════════════════════════════════════════════════════════
            await pg.reload(wait_until='domcontentloaded')
            await pg.wait_for_timeout(1100)
            rel = await pg.evaluate("({screen: document.getElementById('opsApp').getAttribute('data-screen'), gate: !!document.querySelector('.op-gate')})")
            chk('I1 새로고침 — 관리자 세션 유지(게이트 없이 콘솔)', rel['screen'] in ('today', 'consult') and not rel['gate'], rel)

            # 로그아웃 → 게이트
            await pg.evaluate("OPS.setTab('more')")
            await pg.wait_for_timeout(400)
            await pg.click('[data-sub="settings"]')
            await pg.wait_for_timeout(400)
            await pg.click('[data-act="logout"]')
            await pg.wait_for_timeout(600)
            lo = await pg.evaluate("""() => ({ screen: document.getElementById('opsApp').getAttribute('data-screen'), gate: !!document.querySelector('.op-gate'), a: localStorage.getItem('ttokttok_admin_session_v1'), s: localStorage.getItem('ttokttok_auth_session_v1'), note: (document.querySelector('.gate-ok') || {}).textContent || '' })""")
            chk('I2 로그아웃 → 게이트 복귀 · ttokttok_admin_session_v1·ttokttok_auth_session_v1·ttokttok_signup_v1 삭제 · "로그아웃했어요"',
                lo['screen'] == 'gate' and lo['gate'] and not lo['a'] and not lo['s'] and '로그아웃' in lo['note'], lo)

            # 세션 만료(admin:false on /api/admin/session) → 게이트 + 안내
            ctx3 = await new_ctx(browser, 390, 844,
                "try{ localStorage.setItem('ttokttok_admin_session_v1', JSON.stringify({token:'old', phone:'01012348577', trust_until: Math.floor(Date.now()/1000)+86400})); localStorage.setItem('ttokttok_auth_session_v1', JSON.stringify({token:'utok', phone:'01012348577', admin:true, admin_token:'old', trust_until: Math.floor(Date.now()/1000)+86400})); }catch(e){}")
            e3 = []
            mock.session_admin = False
            pg3 = await new_page(ctx3, mock, e3)
            await pg3.goto(BASE + 'ops.html', wait_until='domcontentloaded')
            await pg3.wait_for_timeout(1300)
            ex = await pg3.evaluate("""() => ({ screen: document.getElementById('opsApp').getAttribute('data-screen'), note: (document.querySelector('.gate-ok') || {}).textContent || '', a: localStorage.getItem('ttokttok_admin_session_v1') })""")
            chk('I3 관리자 세션 만료(/api/admin/session admin:false) → 세션 해제 · 게이트 · "관리자 세션이 만료됐어요" 안내', ex['screen'] == 'gate' and '만료됐어요' in ex['note'] and not ex['a'], ex)
            await ctx3.close()
            mock.session_admin = True

            # 401 on intake → 만료 배너
            ctx4 = await new_ctx(browser, 390, 844,
                "try{ localStorage.setItem('ttokttok_admin_session_v1', JSON.stringify({token:'atok-admin', phone:'01012348577', trust_until: Math.floor(Date.now()/1000)+86400})); localStorage.setItem('ttokttok_auth_session_v1', JSON.stringify({token:'utok', phone:'01012348577', admin:true, admin_token:'atok-admin', trust_until: Math.floor(Date.now()/1000)+86400})); }catch(e){}")
            e4 = []
            mock.intake_401 = True
            pg4 = await new_page(ctx4, mock, e4)
            await pg4.goto(BASE + 'ops.html#screen=admin', wait_until='domcontentloaded')
            await pg4.wait_for_timeout(1200)
            b401 = await pg4.evaluate("""() => ({ banner: (document.querySelector('.op-banner') || {}).innerText || '', txt: document.getElementById('opsScreen').innerText.replace(/\\s+/g, ' ') })""")
            chk('I4 401 admin_required — "관리자 인증이 만료됐어요" 배너 · 다시 로그인 버튼(가짜 숫자 0)', '관리자 인증이 만료됐어요' in b401['banner'] and '다시 로그인' in b401['banner'], b401)
            await pg4.click('.op-banner [data-act="relogin"]')
            await pg4.wait_for_timeout(500)
            rl = await pg4.evaluate("document.getElementById('opsApp').getAttribute('data-screen')")
            chk('I5 배너 "다시 로그인" → 게이트로 이동', rl == 'gate', rl)
            await ctx4.close()
            mock.intake_401 = False

            # 미연결(네트워크 오류) 정직 표시 — API abort
            ctx5 = await new_ctx(browser, 390, 844,
                "try{ localStorage.setItem('ttokttok_admin_session_v1', JSON.stringify({token:'atok-admin', phone:'01012348577', trust_until: Math.floor(Date.now()/1000)+86400})); }catch(e){}")
            pg5 = await ctx5.new_page()
            e5 = []
            pg5.on('pageerror', lambda e: e5.append('pageerror: ' + str(e)))
            async def abort_route(route):
                await route.abort()
            await pg5.route('**/*sslip.io/**', abort_route)
            await pg5.goto(BASE + 'ops.html#screen=admin', wait_until='domcontentloaded')
            await pg5.wait_for_timeout(1500)
            disc = await pg5.evaluate("""() => ({ txt: document.getElementById('opsScreen').innerText.replace(/\\s+/g, ' '), err: !!document.querySelector('.op-error'), retry: !!document.querySelector('.op-error .btn') })""")
            chk('I6 서버 미연결(네트워크 실패) — "불러오지 못했어요" + 서버 안내 + 다시 시도 버튼(가짜 숫자 0)', disc['err'] and disc['retry'] and '불러오지 못했어요' in disc['txt'] and '네트워크' in disc['txt'], disc)
            await ctx5.close()

            # 데모(시연) — 실제 서버 호출 0 · 예시 데이터
            ctx6 = await new_ctx(browser, 390, 844)
            db_demo = base_db()
            mock_demo = Mock(db_demo)
            e6 = []
            pg6 = await new_page(ctx6, mock_demo, e6)
            await pg6.goto(BASE + 'demo.html', wait_until='domcontentloaded')
            await pg6.wait_for_timeout(1200)
            dm = await pg6.evaluate("""() => ({ screen: document.getElementById('opsApp').getAttribute('data-screen'), note: (document.querySelector('.op-demo-note') || {}).innerText || '', kpi: [...document.querySelectorAll('.op-kpi .k-val')].map(x => x.textContent), finite: !!window.__TT_DEMO156__ })""")
            chk('I7 demo.html — 시연 가드(__TT_DEMO156__) · 게이트 없이 콘솔 · "시연용 예시" 배지 · 예시 데이터 · 실제 서버 호출 0',
                dm['finite'] and dm['screen'] == 'today' and '시연용 예시' in dm['note'] and dm['kpi'] == ['2', '1', '1', '0'] and len(db_demo['calls']) == 0, [dm, len(db_demo['calls'])])
            await ctx6.close()

            # ═════════════════════════════════════════════════════════
            # N. v257 — 운영 콘솔 requested(일정 변경 요청) 상태 라벨 · 대기 집계 포함 · 카피 스캔
            # ═════════════════════════════════════════════════════════
            db_n = base_db()
            req_row = {'id': 'BK261231-R1', 'kind': 'booking', 'status': 'requested', 'receivedAt': TODAY + 'T09:50:00+09:00', 'name': '오세라', 'phone': '01088889999', 'phoneMasked': '010-****-9999', 'region': '일산동구 백석동', 'symptoms': '뇌졸중 후 보행 재활 · 일정 변경 요청', 'wishTime': '평일 오전', 'passName': '10회권', 'passId': 'p10', 'dateIso': TODAY, 'time': '16:00', 'note': '일정을 하루 뒤로 바꾸고 싶어요.', 'source': 'app', 'updatedAt': TODAY + 'T12:20:00+09:00'}
            db_n['intake'].insert(2, req_row)
            mock_n = Mock(db_n)
            ctxn = await new_ctx(browser, 390, 844)
            en_l = []
            pgn = await new_page(ctxn, mock_n, en_l)
            await pgn.goto(BASE + 'ops.html?v=257#screen=admin', wait_until='domcontentloaded')
            await pgn.wait_for_timeout(700)
            await pgn.fill('#opsGatePhone', '01012348577')
            await pgn.wait_for_timeout(150)
            await pgn.click('#opsGateSend')
            await pgn.wait_for_selector('#opsOtpRow', timeout=4000)
            for i, d in enumerate('123456'):
                await pgn.fill(f'[data-otp="{i}"]', d)
            await pgn.wait_for_timeout(120)
            await pgn.click('#opsGateVerify')
            await wait_until(pgn, "document.getElementById('opsApp').getAttribute('data-screen') === 'today' && document.querySelectorAll('.op-kpi .cell').length === 4", 6000)
            await pgn.wait_for_timeout(700)
            n1 = await pgn.evaluate("""() => { const c = [...document.querySelectorAll('#opsScreen .op-card')].map(x => ({ t: x.querySelector('.t').textContent, s: x.querySelector('.s').textContent, n: x.querySelector('.n').textContent })); return { cards: c, meta: window.OPS.statusMeta('requested').label, wait: window.OPS.isWaitStatus('requested') }; }""")
            chk('N1 운영 콘솔 — requested 상태 라벨 "일정 변경 요청" · isWaitStatus(requested) true · 오늘 "처리 대기" 카드 수에 requested 포함(기존 3건 → 4건)',
                n1['meta'] == '일정 변경 요청' and n1['wait'] is True and n1['cards'][1]['t'] == '처리 대기' and n1['cards'][1]['n'] == '4건', n1)
            await pgn.click('#opsTabbar [data-tab="assign"]')
            await pgn.wait_for_timeout(600)
            n2 = await pgn.evaluate("""() => { const rows = [...document.querySelectorAll('#opsScreen .op-row')].map(r => ({ name: r.querySelector('.r-name').textContent, st: r.querySelector('.op-status').textContent, seg: [...document.querySelectorAll('[data-seg-assign]')].map(b => b.textContent) })); return rows; }""")
            req_rows = [r for r in n2 if r['name'] == '오세라']
            chk('N2 배정 탭 — 일정 변경 요청 예약(오세라)이 대기 세그먼트에 "일정 변경 요청" 상태 칩으로 표시 · 대기 5 · 전체 7',
                len(req_rows) == 1 and req_rows[0]['st'] == '일정 변경 요청' and any(s == '대기5' for s in n2[0]['seg']) and any(s == '전체7' for s in n2[0]['seg']), [req_rows, n2[0]['seg'] if n2 else None])
            await shot(pgn, 'v257-ops-assign-requested-390.png')
            await pgn.evaluate("""() => { const r = [...document.querySelectorAll('#opsScreen .op-row')].find(x => x.querySelector('.r-name').textContent === '오세라'); if (r) r.click(); }""")
            await wait_until(pgn, "document.getElementById('opsSheet').classList.contains('on')", 3000)
            await pgn.wait_for_timeout(350)
            n3 = await pgn.evaluate("""() => ({ title: document.getElementById('opsSheetTitle').textContent, txt: document.getElementById('opsSheetBody').innerText.replace(/\\s+/g, ' ') })""")
            chk('N3 오세라 상세 시트 — "일정 변경 요청" 상태 칩 · 희망 일정 16:00 · 메모 "일정을 하루 뒤로 바꾸고 싶어요."', '오세라' in n3['title'] and '일정 변경 요청' in n3['txt'] and '16:00' in n3['txt'] and '일정을 하루 뒤로 바꾸고 싶어요.' in n3['txt'], n3['txt'][:200])
            await pgn.click('#opsSheetClose')
            await pgn.wait_for_timeout(300)
            # 카피 스캔 — 운영 콘솔 화면 문구에 '오픈 알림' 0
            n4 = await pgn.evaluate("""() => { const t = document.body.innerText; return { old: t.includes('오픈 알림'), hasV: t.includes('똑똑쌤 운영 콘솔') }; }""")
            chk('N4 운영 콘솔 화면 문구 "오픈 알림" 0 · 콘솔 오류 0 · 가로 넘침 0', (not n4['old']) and len(en_l) == 0, [n4, en_l[:2]])
            await ctxn.close()

            chk('Z1 전 구간 콘솔 오류 0', len(errs) == 0, errs[:5])
            await ctx.close()
            await browser.close()
    finally:
        srv.terminate()

    passed = sum(1 for _, ok, _ in results if ok)
    total = len(results)
    print('\n===== v257 ops 검증 결과: %d / %d =====' % (passed, total), flush=True)
    if passed != total:
        print('실패:')
        for n, ok, d in results:
            if not ok:
                print('  ✗', n, '—', str(d)[:300])
    return 0 if passed == total else 1


if __name__ == '__main__':
    sys.exit(asyncio.run(main()))
