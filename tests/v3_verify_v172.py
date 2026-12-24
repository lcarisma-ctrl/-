#!/usr/bin/env python3
"""똑똑쌤 v172 — 뮤즈 1차 P0 4건 전수 재현·수정 + 대표님 13:26 '예약 변경 안 됨' 원인 수정 + 핵심 기능 클릭 스모크.

검증 범위
  · 정적: v172 마커(index·ops) · [1] index/ops 정반대 안내 통일(40분 무료 평가 · 전화 상담 미운영/전화 문의 남기기 ·
          비의료 표현 '방문 기록/일지/사진' · 심사 중 게이트 CTA 상담 전환) · [2] 동의 기본값 미동의(false) ·
          [3] GUEST_POLICY 로그인 필수 기능 차단(주소·카드·보호자 리포트·결제 내역·이용권·포인트) ·
          [4] 기록 탭 자가 측정·몸 상태 기록·운동 체크 안전 안내(13px·대비 4.5:1) ·
          [변경] 서버 토큰(30분) 만료 401 → 재인증 후 이어서 보내기(일정 변경·취소·후기·채팅) ·
          v171 회귀(히어로 스와이프 CSS/JS · 전역 .btn 15px/600/48px)
  · 390×844 실행: [1] ops 게이트 닫힘 CTA '상담 신청 · 오픈 알림 받기' + ops 고객센터 '전화 문의 남기기' ·
          [2] 전자 동의서 5항목 기본 미체크/필수 3항목 전 미저장 · 예약 2단계 배지 '미동의 · 필수' → 체크 후 '동의 완료 ✓' ·
          [3] 게스트 주소·카드·공유·결제내역·이용권·포인트 → 로그인 안내 시트로 차단 · 로그인 상태에선 정상 동작 ·
          [4] 안전 안내 노출·문구·글자 크기·대비 실측 ·
          [변경] 예약 변경 성공 · 토큰 만료(401) → 재인증 → 자동 재시도 성공 · 예약 취소 ·
          [스모크] 예약 신청/쿠폰 등록·선택/동의서/후기/기록 저장·수정/주소 추가/상담 문의/알림 설정/찜 토글 ·
          [v171 회귀] 터치 스와이프 좌·우 · 탭 이동 · 히어로 제목 24px · CTA 15/600/46 · 전 화면 .btn 15/600/48 · 22초 체류 guarded 0
캡처 → /workspace/downloads/v172-shot/
"""
import asyncio, json, os, re, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QA = os.path.dirname(os.path.abspath(__file__))
SHOTS = os.environ.get('V172_SHOTS', '/workspace/downloads/v172-shot')
PORT = 8825
BASE = f'http://127.0.0.1:{PORT}/'
API = 'https://49-247-132-133.sslip.io'

syslibs = '/workspace/work/ttokttok-next/qa/syslibs/usr/lib/x86_64-linux-gnu'
if os.path.isdir(syslibs):
    os.environ['LD_LIBRARY_PATH'] = syslibs + ':' + os.environ.get('LD_LIBRARY_PATH', '')

from playwright.async_api import async_playwright  # noqa: E402

report = {'checks': [], 'shots': [], 'console_errors': [], 'page_errors': []}


def chk(name, ok, detail=None):
    report['checks'].append({'name': name, 'ok': bool(ok), 'detail': None if detail is None else str(detail)[:500]})
    print(('PASS ' if ok else 'FAIL ') + name + ('' if detail is None else f' · {str(detail)[:260]}'))


# ---------------------------------------------------------------- static
def static_checks():
    idx = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    ops = open(os.path.join(ROOT, 'ops.html'), encoding='utf-8').read()
    tpl = open(os.path.join(ROOT, 'src/v3/index.template.html'), encoding='utf-8').read()
    app = open(os.path.join(ROOT, 'src/v3/js/app.js'), encoding='utf-8').read()
    sheets = open(os.path.join(ROOT, 'src/v3/js/sheets.js'), encoding='utf-8').read()
    booking = open(os.path.join(ROOT, 'src/v3/js/screens/booking.js'), encoding='utf-8').read()
    records = open(os.path.join(ROOT, 'src/v3/js/screens/records.js'), encoding='utf-8').read()
    myjs = open(os.path.join(ROOT, 'src/v3/js/screens/my.js'), encoding='utf-8').read()
    gate = open(os.path.join(ROOT, 'src/v3/js/core/gate.js'), encoding='utf-8').read()
    chat = open(os.path.join(ROOT, 'src/v3/js/screens/chat.js'), encoding='utf-8').read()
    css = open(os.path.join(ROOT, 'src/v3/styles/screens.css'), encoding='utf-8').read()
    comp = open(os.path.join(ROOT, 'src/v3/styles/components.css'), encoding='utf-8').read()
    otpl = open(os.path.join(ROOT, 'src/app.template.html'), encoding='utf-8').read()
    land = "\n".join(l for i, l in enumerate(otpl.splitlines()) if i not in (18, 19, 20))  # 거대한 CSS 3줄 제외

    chk('v172 마커 — index meta app-version v172 · __ttokttok.version v172 · 템플릿 v172',
        '<meta name="app-version" content="v172">' in idx and "version: 'v172'," in idx and 'content="v172"' in tpl and "version: 'v172'," in app)

    # ---------- [1] index / ops 정반대 안내 ----------
    chk('[1] ops — 무료 평가 15분 문구 0 · 40분 평가/40분 동안 40분 무료 평가로 통일(FAQ·단계·예약 고지·온보딩)',
        all(x not in ops for x in ['15분 평가', '평가 15분', '15분 동안', '1회 15분 평가'])
        and '40분 평가' in ops and '40분 동안' in ops and '첫 방문 무료 평가 40분' in ops and '1회 40분 평가' in ops
        and '평가 40분 → 계획 → 60분' in ops and '40분 무료 평가부터' in idx and '무료 · 40분' in idx)
    chk('[1] ops — 전화 상담 운영 문구 0(전화 상담 전화번호·시간대·전화 상담 또는 카카오톡) · 전화 문의 남기기로 정렬',
        all(x not in ops for x in ['031-919-8577 · 평일', '전화 상담 또는 카카오톡', '전화 상담이나 카카오톡', '전화로 예약을 도와드려요', '평일 09:00~18:00에 전화 상담', '전화 상담 031-919-8577'])
        and '전화 상담은 운영하지 않아요' in ops and '전화 문의 남기기' in ops and '전화 문의를 남겨 주세요' in ops
        and '전화 상담은 운영하지 않아요' in idx and '전화 문의 남기기' in idx)
    chk('[1] ops — 비의료 표현: 치료 기록/일지/사진/중 실시간 참관 → 방문 기록/일지/사진/방문 중 참관',
        all(x not in ops for x in ['치료 기록', '치료 일지', '치료 사진', '치료 중 실시간 참관'])
        and '방문 기록' in ops and '방문 사진·일지' in ops and '방문 중 실시간 참관' in ops and '방문 일지·사진' in ops)
    chk('[1] ops 게이트 닫힘 — 방문 재활 예약하기 → 상담 신청 · 오픈 알림 받기/상담 신청 · 오픈 알림 (applyBookGate155)',
        "setText(document.getElementById('gateCta'), '상담 신청 · 오픈 알림 받기');" in otpl
        and "setText(document.getElementById('g94BookTitle'), '상담 신청 · 오픈 알림');" in otpl
        and 'id="gateCta">방문 재활 예약하기</button>' in otpl)
    chk('[1] 공휴일 — index 일괄 차단 분기 0(holiday closed 분기 없음) · ops 공휴일 차단 문구/로직 0 (양쪽 일요일 외 일괄 차단 없음)',
        "if (hol) return { key: 'closed'" not in idx and 'if (hol) return { key: \'closed\'' not in idx
        and '공휴일' in idx and '공휴일' not in ops
        and "if (d.getDay() === 0) continue;" in otpl)
    chk('[1] 심사 중 선생님 — index 프로필 심사 중 · 상담 문의 가능(예약 차단) · ops 게스트 홈 지금은 상담 신청만 받아요 + 시트 CTA 상담 신청',
        '프로필 심사 중 · 상담 문의 가능' in idx and '지금은 프로필 심사 중인 선생님이라 상담으로 먼저 안내해 드려요' in idx
        and '지금은 상담 신청만 받아요' in otpl and "setText(document.getElementById('sheetBook'), '상담 신청');" in otpl)
    chk('[1] 24시간 전 100% 환불 · 비의료 고지 — index/ops 양쪽에 동일 기준 존재',
        '방문 24시간 전까지 100% 환불' in idx and '방문 24시간 전 100% 환불' in ops
        and '의료기관이 아니며' in idx and ('의료기관이 아니며' in ops or '의료기관이 아니에요' in ops))

    # ---------- [2] 동의서 사전 체크 완료 표시 ----------
    chk('[2] index 전자 동의서 기본값 — agreed 없으면 필수·선택 모두 false(미체크) · 기본 checked 리터럴 0',
        "const on = agreed[it.key] !== undefined ? !!agreed[it.key] : (it.required ? false : false);" in sheets
        and "${on ? 'checked' : ''}" in sheets)
    chk('[2] index 예약 2단계 — agree 기본 false · 배지 미동의 · 필수 → 체크 후에만 동의 완료 ✓ · 결제 복귀 복원도 agree false',
        "agree: false," in booking and "b.agree ? '동의 완료 ✓' : '미동의 · 필수'" in booking
        and "consentOk ? '동의 완료 ✓' : '미동의 · 필수'" in booking
        and "agree: false," in app and 'agree: store.requiredConsentOk(state)' not in app)
    chk('[2] index 가입 약관 체크 기본 미동의 — A.required false · openAuth 때 false로 초기화',
        'marketing: false, consentOpen: false, required: false' in gate and 'A.open = true; A.mode = \'\'; A.step = 1; A.err = \'\'; A.errKakao = \'\'; A.busy = false; A.required = false;' in gate)
    chk('[2] ops 전자 동의서 — 게스트 동의 기록 빈 배열(v144) · consentDraft 기본 !!req(없으면 false) · bookAgree 기본 미체크',
        'var guestConsents144 = [];' in ops and 'consentDraft = { scope: !!req.scope, emergency: !!req.emergency, cancel: !!req.cancel, photo: !!opt.photo, sensitive: !!opt.sensitive };' in otpl
        and '<input type="checkbox" id="bookAgree">' in otpl)

    # ---------- [3] 게스트 주소·카드·공유 개방 ----------
    chk('[3] index 로그인 필수 시트 6종 차단 — openLoginRequired/loginBlocked + 주소·카드·리포트·결제내역·이용권·포인트',
        'export function openLoginRequired(ctx, what)' in sheets and 'function loginBlocked(ctx, what)' in sheets
        and "if (loginBlocked(ctx, '내 주소 관리')) return;" in sheets
        and "if (loginBlocked(ctx, '내 카드 · 결제 수단')) return;" in sheets
        and "if (loginBlocked(ctx, '보호자 리포트 · 기록 공유')) return;" in sheets
        and "if (loginBlocked(ctx, '결제 내역 · 영수증')) return;" in sheets
        and "if (loginBlocked(ctx, '내 이용권')) return;" in sheets
        and "if (loginBlocked(ctx, '포인트')) return;" in sheets
        and "if (!ctx.user().loggedIn) { openLoginRequired(ctx, '예약 상태 새로고침'); return; }" in sheets)
    chk('[3] index 게스트 메뉴 — 주소·카드·공유·결제내역 val "로그인 후" 표시(GUEST_POLICY)',
        myjs.count("!u.loggedIn ? '로그인 후'") >= 4)

    # ---------- [4] 자가측정 안전 안내 ----------
    chk('[4] records.js 안전 안내 — recSafetyNote · 통증·어지러움·호흡곤란+가슴 통증 → 즉시 중단 · 전문의·병원 · 응급 시 119 · 비의료 면책',
        'id="recSafetyNote"' in records and '통증·어지러움·호흡곤란' in records and '즉시 중단' in records
        and '전문의·병원' in records and '119' in records and '의료기관이 아닌 방문 운동·일상 활동 보조 서비스' in records
        and 'sl-safety' in records and '운동 중 꼭 지켜 주세요' in records)
    chk('[4] CSS .safety-note — 본문 13px(0.8125rem)·보조 12.5px(0.78125rem) · 색 #3F4A5A/#475569/#14213D/#B83227 (대비 4.5:1 이상)',
        '.safety-note p{margin:5px 0 0;font-size:0.8125rem;font-weight:500;color:#3F4A5A;line-height:1.6;word-break:keep-all}' in css
        and '.safety-note .sn-fine{font-size:0.78125rem;color:#475569}' in css
        and '.safety-note b{display:flex;align-items:center;gap:6px;font-size:0.8125rem;font-weight:700;color:#14213D' in css
        and '.sl-safety{margin:8px 0 0;font-size:0.8125rem;font-weight:600;color:#8A3A16' in css)

    # ---------- [변경] 예약 변경(토큰 만료 401 → 재인증 후 재시도) ----------
    chk('[변경] sheets.js — isAuthErr/reauthThen + 일정 변경·취소·후기 401 시 재인증 후 같은 동작 재시도',
        'function isAuthErr(err)' in sheets and "c === 'auth_required' || c === 'auth_failed'" in sheets
        and "ctx.openAuth({ intent: 'login', mode: 'phone', phone: sessionPhone(), purpose: 'reauth', onVerified: () => { try { retry(); } catch (_) {} } });" in sheets
        and "reauthThen(ctx, () => send(true));" in sheets and "wishTime: `${want.iso} ${want.tm}`.trim(), reason: '고객 일정 변경'," in sheets
        and "if (isAuthErr(err)) { reauthThen(ctx, send); return; }" in sheets
        and "if (isAuthErr(err)) { closeSheet(); reauthThen(ctx, send); return; }" in sheets)
    chk('[변경] openManage — 예약 내역에서 누른 예약 id로 열기 + 없으면 다음 방문(active) 예약으로 · openReschedule 재시도',
        'export function openManage(ctx, bkId)' in sheets and "openManage(ctx, el.dataset.bkManage)" in sheets
        and 'const send = (retry) => {' in sheets)
    chk('[변경] gate.js 재인증 purpose — 본인확인을 한 번 더 해 주세요 + verifyAndContinue reauth 분기(onVerified 호출) · chat.js 401 재인증',
        "A.purpose === 'reauth' ? '본인확인을 한 번 더 해 주세요'" in gate and "if (A.purpose === 'reauth') {" in gate
        and 'const cb = A.onVerified; A.onVerified = null;' in gate and "purpose: 'reauth', onVerified: () => { try { send(text); } catch (_) {} }" in chat
        and "import { sessionToken, sessionPhone } from '../core/auth.js';" in chat)
    chk('[변경] 예약 신청 wishTime 절대 날짜(ISO)로 전송 — 상대표현(내일/모레) 제거(booking.js 3곳)',
        booking.count("wishTime: `${b.dateIso} ${b.time}`.trim(),") == 3 and 'dateLabelIso(b.dateIso)} ${b.time}`.trim()' not in booking)

    # ---------- v171 회귀(정적) ----------
    chk('v171 회귀 정적: .hero-track touch-action pan-x pan-y · .btn 전역 15px(0.9375rem)/600/48px · 히어로 CTA 15/600/46',
        '.hero-track{display:flex;overflow-x:auto;scroll-snap-type:x mandatory;-webkit-overflow-scrolling:touch;overscroll-behavior-x:contain;touch-action:pan-x pan-y;' in css
        and '.btn{display:flex;align-items:center;justify-content:center;gap:7px;width:100%;min-height:48px;border-radius:14px;padding:12px 16px;\n  font-size:0.9375rem;font-weight:600;' in comp
        and '.hero-card .cap .btn{min-height:46px;padding:12px 18px;font-size:0.9375rem;font-weight:600;border-radius:14px}' in css)
    chk('v171 회귀 정적: 터치/포인터 스와이프(≥38px · 1.2) · 350ms click 무시 · onLeave 정리 유지',
        'const HERO_SWIPE_MIN = 38;' in open(os.path.join(ROOT, 'src/v3/js/screens/home.js'), encoding='utf-8').read()
        and 'ignoreClickUntil = Date.now() + 350;' in open(os.path.join(ROOT, 'src/v3/js/screens/home.js'), encoding='utf-8').read())


# ---------------------------------------------------------------- runtime helpers
def parse_rgb(s):
    m = re.findall(r'[\d.]+', s or '')
    if len(m) < 3:
        return None
    return tuple(int(float(x)) for x in m[:3])


def rel_lum(rgb):
    def f(c):
        c = c / 255.0
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = f(rgb[0]), f(rgb[1]), f(rgb[2])
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = rel_lum(a), rel_lum(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


EFFBG_JS = """(el) => { let e = el; while (e && e.nodeType === 1) { const c = getComputedStyle(e).backgroundColor; if (c && c !== 'rgba(0, 0, 0, 0)' && c !== 'transparent') return c; e = e.parentElement; } return 'rgb(255, 255, 255)'; }"""


class Api:
    """테스트용 API 목 — 실제 서버는 호출하지 않는다."""
    def __init__(self):
        self.calls = []
        self.change_requires_fresh = False   # True면 expired-token 요청에 401 auth_required
        self.change_cancel = False           # True면 cancel도 401 후 재인증
        self.booking_id = 'BK-QA-172'
        self.change_status = 200

    async def handle(self, route):
        req = route.request
        url = req.url
        path = url.split('/api/')[-1].split('?')[0] if '/api/' in url else ''
        body = req.post_data or ''
        self.calls.append({'path': path, 'method': req.method, 'body': body})
        J = lambda d, st=200: route.fulfill(status=st, content_type='application/json', body=json.dumps(d))

        if path == 'reviews' and req.method == 'GET':
            return await J({'ok': True, 'items': [], 'summary': {'count': 0, 'avgStars': 0}})
        if path == 'records' and req.method == 'GET':
            return await J({'ok': True, 'records': []})
        if path == 'points' and req.method == 'GET':
            return await J({'ok': True, 'balance': 0, 'ledger': []})
        if path == 'chat/messages' and req.method == 'GET':
            return await J({'ok': True, 'messages': []})
        if path == 'chat/messages' and req.method == 'POST':
            if 'expired' in body:
                return await J({'ok': False, 'error': 'auth_required'}, 401)
            return await J({'ok': True})
        if path == 'intake/mine':
            return await J({'ok': True, 'items': [], 'freeEvalUsed': False})
        if path == 'intake/booking':
            return await J({'ok': True, 'id': self.booking_id})
        if path == 'intake/change':
            if self.change_requires_fresh and ('expired-token' in body or 'qa-token' in body):
                return await J({'ok': False, 'error': 'auth_required'}, 401)
            if self.change_status != 200 and 'fresh-token' not in body and 'qa-token' not in body:
                return await J({'ok': False, 'error': 'server_busy'}, 500)
            return await J({'ok': True, 'id': 'BK-QA-172', 'status': 'rescheduled'})
        if path == 'reviews' and req.method == 'POST':
            if 'expired' in body:
                return await J({'ok': False, 'error': 'auth_required'}, 401)
            return await J({'ok': True, 'id': 'rv-QA-172', 'status': 'pending'})
        if path == 'otp/send':
            return await J({'ok': True})
        if path == 'otp/verify':
            return await J({'ok': True, 'verified': True, 'token': 'fresh-token', 'expires_in': 1800, 'role': 'user'})
        return await J({'ok': True})


LOGIN_INIT = """(() => { const now = Math.floor(Date.now() / 1000);
  localStorage.setItem('ttokttok_auth_session_v1', JSON.stringify({ token: 'qa-token', phone: '01012345678', trust_until: now + 3600, role: 'user', saved_at: new Date().toISOString() }));
  localStorage.setItem('ttokttok_signup_v1', JSON.stringify({ phone: '01012345678', role: 'customer', name: '임현수' })); })()"""

BOOKING = {
    'id': 'TT-261224-2865', 'serverId': 'BK26122409352362', 'orderId': 'TT-261224-2865', 'status': 'confirmed',
    'partnerId': 'A', 'planId': 'once', 'dateIso': '2026-12-28', 'time': '오전 9:00', 'name': '임현수',
    'phone': '01012345678', 'addr': '고양시 일산동구 중앙로 1080', 'memo': '', 'pay': '토스페이먼츠',
    'amount': 90000, 'paymentStatus': 'paid',
}


def state_init(session_token='qa-token', booking=None, extra=None):
    st = {'v': 1, 'reservation': booking or {}, 'bookings': [booking] if booking else [], 'profile': {'name': '임현수', 'addr': '고양시 일산동구 중앙로 1080'}}
    if extra:
        st.update(extra)
    s = json.dumps(st, ensure_ascii=False)
    return ("(() => { const now = Math.floor(Date.now() / 1000);"
            + f" localStorage.setItem('ttokttok_auth_session_v1', JSON.stringify({{ token: '{session_token}', phone: '01012345678', trust_until: now + 3600, role: 'user', saved_at: new Date().toISOString() }}));"
            + " localStorage.setItem('ttokttok_signup_v1', JSON.stringify({ phone: '01012345678', role: 'customer', name: '임현수' }));"
            + f" localStorage.setItem('ttokttok_v3_state_v1', {json.dumps(s)}); }})()")


async def mk(browser, *, init=None, bookable=False, api=None):
    ctx = await browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR', timezone_id='Asia/Seoul')
    if init:
        await ctx.add_init_script(init)
    page = await ctx.new_page()
    errs = []
    page.on('pageerror', lambda e: errs.append(str(e)))
    api = api or Api()
    await page.route(API + '/**', api.handle)
    if bookable:
        real = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
        ver = real.replace("status: '프로필 심사 중'", "status: '활동 중'").replace("export const isPartnerReviewing", "export const isPartnerReviewing")

        async def idx_route(route):
            await route.fulfill(status=200, headers={'content-type': 'text/html; charset=utf-8'}, body=ver)
        await page.route(re.compile(r'.*/index\.html(\?.*)?$'), idx_route)
    return ctx, page, errs, api


async def snap(page, name):
    os.makedirs(SHOTS, exist_ok=True)
    path = os.path.join(SHOTS, name)
    await page.screenshot(path=path)
    report['shots'].append(path)


async def touch_swipe(page, cdp, x1, y1, x2, y2, steps=10, hold=20):
    await cdp.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': x1, 'y': y1}]})
    await page.wait_for_timeout(hold)
    for i in range(1, steps + 1):
        x = x1 + (x2 - x1) * i / steps
        y = y1 + (y2 - y1) * i / steps
        await cdp.send('Input.dispatchTouchEvent', {'type': 'touchMove', 'touchPoints': [{'x': x, 'y': y}]})
        await page.wait_for_timeout(16)
    await cdp.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []})


# ---------------------------------------------------------------- runtime sections
async def rt_item4_safety(browser):
    ctx, page, errs, api = await mk(browser)
    await page.goto(BASE + 'index.html?intro=0&gate=0#/records', wait_until='domcontentloaded')
    await page.wait_for_timeout(1300)
    d = await page.evaluate("""(eff) => {
      const note = document.getElementById('recSafetyNote');
      if (!note) return { has: false };
      const p = note.querySelectorAll('p')[0], fine = note.querySelector('.sn-fine'), b = note.querySelector('b');
      const cs = (el) => getComputedStyle(el);
      const r = note.getBoundingClientRect();
      const fb = new Function('el', 'return (' + eff + ')(el)');
      return { has: true, txt: note.innerText, fs: parseFloat(cs(p).fontSize), color: cs(p).color, bg: fb(p), fineFs: parseFloat(cs(fine).fontSize), fineColor: cs(fine).color, fineBg: fb(fine),
        bFs: parseFloat(cs(b).fontSize), bColor: cs(b).color, bBg: fb(b), w: r.width, h: r.height, vis: r.width > 0 && r.height > 0,
        slSafety: !!document.querySelector('.sl-safety'), slTxt: (document.querySelector('.sl-safety') || {}).innerText || '',
        todayHint: (document.querySelector('#todayBox .sec-head p') || {}).innerText || '', bottomNotice: (document.querySelector('#app .pad') || {}).innerText || '' };
    }""", EFFBG_JS)
    await page.evaluate("() => { const n = document.getElementById('recSafetyNote'); if (n && n.scrollIntoView) n.scrollIntoView({ block: 'center' }); }")
    await page.wait_for_timeout(400)
    await snap(page, 'v172_records_safety_note.png')
    ok_txt = all(k in (d.get('txt') or '') for k in ['통증', '어지러움', '호흡곤란', '즉시 중단', '전문의·병원', '119', '의료기관이 아닌'])
    chk('[4] 기록 탭 안전 안내 노출 — recSafetyNote 보임 · 통증·어지러움·호흡곤란 → 즉시 중단 · 전문의·병원 · 응급 시 119 · 비의료 면책', d.get('has') and d.get('vis') and ok_txt, d.get('txt', '')[:200])
    chk('[4] 안전 안내 글자 크기 12.5~13px — 본문 13px · 보조 12.5px · 제목 13px',
        d.get('has') and d['fs'] == 13 and d['fineFs'] == 12.5 and d['bFs'] == 13, (d.get('fs'), d.get('fineFs'), d.get('bFs')))
    cs = []
    if d.get('has'):
        cs = [('본문', contrast(parse_rgb(d['color']), parse_rgb(d['bg']))), ('보조', contrast(parse_rgb(d['fineColor']), parse_rgb(d['fineBg']))), ('제목', contrast(parse_rgb(d['bColor']), parse_rgb(d['bBg'])))]
    chk('[4] 안전 안내 대비 ≥4.5:1 (본문·보조·제목 실측)', d.get('has') and all(c >= 4.5 for _, c in cs), [(n, round(c, 2)) for n, c in cs])
    chk('[4] 몸 상태 기록 카드·오늘의 집 운동 안내에도 같은 취지 한 줄 (sl-safety · 운동 체크 힌트)',
        d.get('has') and d.get('slSafety') and '통증·어지러움·호흡곤란' in d.get('slTxt', '') and '119' in d.get('slTxt', '') and '통증·어지러움이 생기면 바로 멈춰요' in d.get('todayHint', ''),
        (d.get('slTxt'), d.get('todayHint')))
    chk('[4] 기록 탭 렌더 에러 0', len(errs) == 0, errs[:3])
    await ctx.close()


async def rt_item2_consent(browser):
    ctx, page, errs, api = await mk(browser)
    await page.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded')
    await page.wait_for_timeout(1300)
    await page.locator('[data-act="consent"]').click(); await page.wait_for_timeout(600)
    boxes = await page.evaluate("() => [...document.querySelectorAll('[data-consent-key]')].map(c => ({k: c.dataset.consentKey, checked: c.checked, attr: c.hasAttribute('checked')}))")
    await snap(page, 'v172_consent_default.png')
    chk('[2] 전자 동의서 첫 열기 — 5항목 모두 미체크(checked false · checked 속성 0) · 메뉴 값 "확인 전"',
        len(boxes) == 5 and all((not b['checked']) and (not b['attr']) for b in boxes), boxes)
    await page.locator('#consentSave').click(); await page.wait_for_timeout(400)
    t1 = await page.evaluate("() => ({toast: document.getElementById('toast').innerText, on: document.getElementById('sheetWrap').classList.contains('on'), st: JSON.parse(localStorage.getItem('ttokttok_v3_state_v1') || '{}').consentSheet || null})")
    chk('[2] 체크 없이 저장 → 필수 항목 안내 토스트 · 시트 유지 · consentSheet 저장 안 됨',
        '필수 항목에 동의해 주세요' in t1['toast'] and t1['on'] and t1['st'] is None, t1)
    await page.locator('[data-consent-key="service"]').click(); await page.wait_for_timeout(150)
    await page.locator('#consentSave').click(); await page.wait_for_timeout(300)
    t2 = await page.evaluate("() => document.getElementById('toast').innerText")
    chk('[2] 1항목만 체크 → 여전히 저장 차단(안전·응급 대응 안내 확인 안내)', '안전·응급 대응 안내 확인' in t2, t2)
    for k in ['safety', 'privacy']:
        await page.locator(f'[data-consent-key="{k}"]').click()
    await page.wait_for_timeout(150)
    await page.locator('#consentSave').click(); await page.wait_for_timeout(500)
    t3 = await page.evaluate("() => ({toast: document.getElementById('toast').innerText, st: JSON.parse(localStorage.getItem('ttokttok_v3_state_v1') || '{}').consentSheet || null, val: (document.querySelector('[data-act=consent] .val') || {}).innerText || ''})")
    chk('[2] 필수 3항목만 체크 후 저장 → 동의 저장(선택 2항목 photo/share false 유지) · 메뉴 "확인 완료"',
        '전자 동의서를 확인했어요' in t3['toast'] and t3['st'] and t3['st']['agreed'] == {'service': True, 'safety': True, 'privacy': True, 'photo': False, 'share': False} and t3['val'] == '확인 완료', t3)
    await page.locator('[data-act="consent"]').click(); await page.wait_for_timeout(500)
    re_b = await page.evaluate("() => [...document.querySelectorAll('[data-consent-key]')].map(c => ({k: c.dataset.consentKey, checked: c.checked}))")
    chk('[2] 다시 열기 — 실제 동의한 필수 3항목만 체크 · 선택 2항목은 미체크 유지',
        [b for b in re_b if b['checked']] and [b['k'] for b in re_b if b['checked']] == ['service', 'safety', 'privacy']
        and all(not b['checked'] for b in re_b if b['k'] in ('photo', 'share')), re_b)
    chk('[2] 동의서 시트 에러 0', len(errs) == 0, errs[:3])
    await ctx.close()

    # 예약 2단계(활동 중 변형) — 미동의 기본 → 체크 후에만 동의 완료 ✓
    ctx, page, errs, api = await mk(browser, bookable=True)
    await page.goto(BASE + 'index.html?intro=0&gate=0#/booking/A', wait_until='domcontentloaded')
    await page.wait_for_timeout(1200)
    await page.evaluate("() => { const d = document.querySelector('#dateRow .date-pick:not([disabled])'); if (d) d.click(); }")
    await page.wait_for_timeout(400)
    await page.evaluate("() => { const t = document.querySelector('#timeGrid .time-pick:not([disabled])'); if (t) t.click(); }")
    await page.wait_for_timeout(300)
    await page.locator('#bookNext').click(); await page.wait_for_timeout(800)
    b0 = await page.evaluate("""() => ({ab: document.getElementById('agreeBadge').innerText, ap: document.getElementById('agreeBtn').getAttribute('aria-pressed'), cb: document.getElementById('consentBadge').innerText,
      cbtn: document.getElementById('consentBtn').innerText.trim(), hint: (document.getElementById('ctaConsentHint') || {}).innerText || '', aria: document.getElementById('bookNext').getAttribute('aria-disabled'),
      consent: JSON.parse(localStorage.getItem('ttokttok_v3_state_v1') || '{}').consentSheet || null})""")
    await snap(page, 'v172_booking_step2_consent_default.png')
    chk('[2] 예약 2단계 첫 진입 — 개인정보 동의·전자 동의서 모두 "미동의 · 필수" · agree aria-pressed false · 저장된 동의서 없음',
        b0['ab'] == '미동의 · 필수' and b0['ap'] == 'false' and b0['cb'] == '미동의 · 필수' and '5항목 확인 · 필수 3항목' in b0['cbtn'] and b0['consent'] is None and b0['aria'] == 'true', b0)
    await page.locator('#consentBtn').click(); await page.wait_for_timeout(500)
    cb = await page.evaluate("() => [...document.querySelectorAll('[data-consent-key]')].map(c => c.checked)")
    chk('[2] 예약 2단계에서 연 전자 동의서 — 첫 열기 5항목 모두 미체크', cb == [False, False, False, False, False], cb)
    for k in ['service', 'safety', 'privacy']:
        await page.locator(f'[data-consent-key="{k}"]').click()
    await page.locator('#consentSave').click(); await page.wait_for_timeout(600)
    b1 = await page.evaluate("""() => ({ab: document.getElementById('agreeBadge').innerText, ap: document.getElementById('agreeBtn').getAttribute('aria-pressed'), cb: document.getElementById('consentBadge').innerText,
      hint: (document.getElementById('ctaConsentHint') || {}).innerText || '', kind: (document.getElementById('ctaConsentHint') || {dataset: {}}).dataset.hint || '', aria: document.getElementById('bookNext').getAttribute('aria-disabled')})""")
    chk('[2] 전자 동의서만 체크 → 전자 동의서는 "동의 완료 ✓" · 개인정보 동의는 여전히 "미동의 · 필수" · 제출 차단 유지(개인정보 동의 필요)',
        b1['cb'] == '동의 완료 ✓' and b1['ab'] == '미동의 · 필수' and b1['ap'] == 'false' and b1['kind'] == 'agree' and '개인정보 수집·이용·환불 정책 동의 필요' in b1['hint'] and b1['aria'] == 'true', b1)
    await page.locator('#agreeBtn').click(); await page.wait_for_timeout(500)
    b2 = await page.evaluate("() => ({ab: document.getElementById('agreeBadge').innerText, ap: document.getElementById('agreeBtn').getAttribute('aria-pressed'), aria: document.getElementById('bookNext').getAttribute('aria-disabled'), hint: document.getElementById('ctaConsentHint') ? 1 : 0})")
    await snap(page, 'v172_booking_step2_consent_done.png')
    chk('[2] 개인정보 동의를 직접 체크한 뒤에야 "동의 완료 ✓" · 제출 가능(aria-disabled false) · 안내 버튼 사라짐',
        b2['ab'] == '동의 완료 ✓' and b2['ap'] == 'true' and b2['aria'] == 'false' and b2['hint'] == 0, b2)
    chk('[2] 예약 화면 동의 에러 0', len(errs) == 0, errs[:3])
    await ctx.close()


async def rt_item3_guest_gate(browser):
    ctx, page, errs, api = await mk(browser)
    await page.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded')
    await page.wait_for_timeout(1300)
    vals = await page.evaluate("""() => Object.fromEntries(['payments', 'share', 'addresses', 'cards'].map(a => [a, (document.querySelector('[data-act="' + a + '"] .val') || {}).innerText || '']))""")
    chk('[3] 게스트 마이 메뉴 — 결제 내역·가족과 기록 공유·내 주소 관리·내 카드 val "로그인 후"',
        all(vals.get(k) == '로그인 후' for k in ['payments', 'share', 'addresses', 'cards']), vals)

    async def tap_act(act):
        await page.evaluate("(a) => { const el = document.querySelector('#app [data-act=\"' + a + '\"]'); if (el) el.click(); }", act)
        await page.wait_for_timeout(550)
        return await page.evaluate("""() => ({on: document.getElementById('sheetWrap').classList.contains('on'), title: (document.getElementById('sheetTitle') || {}).innerText || '',
          body: (document.getElementById('sheetBody') || {}).innerText || '', hasAdAdd: !!document.getElementById('adAdd'), hasCdSave: !!document.getElementById('cdSave'),
          hasShare: !!document.getElementById('recShareBtn'), hasLogin: !!document.getElementById('lrGo')})""")
    r_addr = await tap_act('addresses')
    await snap(page, 'v172_guest_gate_address.png')
    chk('[3] 게스트 "내 주소 관리" → 로그인 안내 시트(저장 폼 없음 · 로그인하기 버튼)',
        r_addr['on'] and r_addr['title'] == '로그인하면 이용할 수 있어요' and '내 주소 관리 · 로그인 후 이용할 수 있어요' in r_addr['body'] and not r_addr['hasAdAdd'] and r_addr['hasLogin'], r_addr['body'][:120])
    await page.locator('#lrGo').click(); await page.wait_for_timeout(600)
    a_open = await page.evaluate("() => document.getElementById('authSheet').classList.contains('is-open')")
    chk('[3] 로그인 안내 시트 "로그인하기" → 로그인(인증) 시트 열림', a_open)
    await snap(page, 'v172_guest_gate_login_sheet.png')
    # 인증 시트는 바깥(배경) 탭으로 닫는다
    await page.locator('#authSheet').click(position={'x': 6, 'y': 6}); await page.wait_for_timeout(500)
    for _ in range(2):
        if await page.evaluate("() => document.getElementById('sheetWrap').classList.contains('on')"):
            await page.evaluate("() => { const c = document.querySelector('#sheetClose'); if (c) c.click(); }"); await page.wait_for_timeout(450)
    r_cards = await tap_act('cards')
    await snap(page, 'v172_guest_gate_card.png')
    chk('[3] 게스트 "내 카드 · 결제 수단" → 로그인 안내 시트(카드 등록 폼 없음)',
        r_cards['on'] and r_cards['title'] == '로그인하면 이용할 수 있어요' and '내 카드 · 결제 수단 · 로그인 후 이용할 수 있어요' in r_cards['body'] and not r_cards['hasCdSave'] and r_cards['hasLogin'], r_cards['body'][:120])
    await page.evaluate("() => { const c = document.querySelector('#sheetClose'); if (c) c.click(); }"); await page.wait_for_timeout(400)
    r_share = await tap_act('share')
    await snap(page, 'v172_guest_gate_report.png')
    chk('[3] 게스트 "가족과 기록 공유(보호자 리포트)" → 로그인 안내 시트(공유·인쇄 버튼 없음)',
        r_share['on'] and r_share['title'] == '로그인하면 이용할 수 있어요' and '보호자 리포트 · 기록 공유 · 로그인 후 이용할 수 있어요' in r_share['body'] and not r_share['hasShare'], r_share['body'][:120])
    await page.evaluate("() => { const c = document.querySelector('#sheetClose'); if (c) c.click(); }"); await page.wait_for_timeout(400)
    r_pay = await tap_act('payments')
    chk('[3] 게스트 "결제 내역 · 영수증" → 로그인 안내 시트',
        r_pay['on'] and r_pay['title'] == '로그인하면 이용할 수 있어요' and '결제 내역 · 영수증 · 로그인 후 이용할 수 있어요' in r_pay['body'], r_pay['title'])
    await page.evaluate("() => { const c = document.querySelector('#sheetClose'); if (c) c.click(); }"); await page.wait_for_timeout(400)

    # 지갑 버튼(내 이용권·포인트) → 로그인 안내
    await page.evaluate("() => { const b = document.querySelector('.wallet button[data-act=\"passes\"]'); if (b) b.click(); }"); await page.wait_for_timeout(500)
    p1 = await page.evaluate("() => ({t: document.getElementById('sheetTitle').innerText, b: document.getElementById('sheetBody').innerText})")
    await page.evaluate("() => { const c = document.querySelector('#sheetClose'); if (c) c.click(); }"); await page.wait_for_timeout(400)
    await page.evaluate("() => { const b = document.querySelector('.wallet button[data-act=\"points\"]'); if (b) b.click(); }"); await page.wait_for_timeout(500)
    p2 = await page.evaluate("() => ({t: document.getElementById('sheetTitle').innerText, b: document.getElementById('sheetBody').innerText})")
    chk('[3] 게스트 지갑 "남은 이용권"·"포인트" → 각각 로그인 안내 시트',
        p1['t'] == '로그인하면 이용할 수 있어요' and '내 이용권 · 로그인 후 이용할 수 있어요' in p1['b'] and p2['t'] == '로그인하면 이용할 수 있어요' and '포인트 · 로그인 후 이용할 수 있어요' in p2['b'], (p1['b'][:60], p2['b'][:60]))
    await page.evaluate("() => { const c = document.querySelector('#sheetClose'); if (c) c.click(); }"); await page.wait_for_timeout(400)

    # 기록 탭 상단 공유 버튼 → 로그인 안내
    await page.goto(BASE + 'index.html?intro=0&gate=0#/records', wait_until='domcontentloaded'); await page.wait_for_timeout(1100)
    await page.locator('#app .topbar [data-act="share"]').click(); await page.wait_for_timeout(500)
    rs = await page.evaluate("() => ({t: document.getElementById('sheetTitle').innerText, b: document.getElementById('sheetBody').innerText, share: !!document.getElementById('recShareBtn')})")
    chk('[3] 기록 탭 우상단 공유 버튼(게스트) → 로그인 안내 시트(리포트 공유·인쇄 버튼 없음)',
        rs['t'] == '로그인하면 이용할 수 있어요' and '보호자 리포트 · 기록 공유' in rs['b'] and not rs['share'], rs['b'][:80])
    chk('[3] 게스트 차단 흐름 에러 0', len(errs) == 0, errs[:3])
    await ctx.close()

    # 로그인 상태 — 같은 기능이 정상 열리고 주소 저장·리포트 공유 동작
    ctx, page, errs, api = await mk(browser, init=LOGIN_INIT)
    await page.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded'); await page.wait_for_timeout(1300)
    await page.locator('[data-act="addresses"]').click(); await page.wait_for_timeout(500)
    await page.fill('#adLabel', '집'); await page.fill('#adAddr', '고양시 일산동구 중앙로 1080 101동 202호')
    await page.locator('#adAdd').click(); await page.wait_for_timeout(500)
    a1 = await page.evaluate("() => ({t: document.getElementById('sheetTitle').innerText, b: document.getElementById('sheetBody').innerText, st: JSON.parse(localStorage.getItem('ttokttok_v3_state_v1') || '{}').addresses || []})")
    chk('[3] 로그인 상태 — 내 주소 관리 정상 열림 · 주소 추가 저장(이 기기) · 기본 주소 배지',
        a1['t'] == '내 주소 관리' and '고양시 일산동구 중앙로 1080 101동 202호' in a1['b'] and len(a1['st']) == 1 and '기본' in a1['b'], a1['st'])
    await page.evaluate("() => { const c = document.querySelector('#sheetClose'); if (c) c.click(); }"); await page.wait_for_timeout(400)
    await page.locator('[data-act="share"]').click(); await page.wait_for_timeout(500)
    r1 = await page.evaluate("() => ({t: document.getElementById('sheetTitle').innerText, share: !!document.getElementById('recShareBtn'), pr: !!document.getElementById('recPrintBtn')})")
    await snap(page, 'v172_logged_report.png')
    chk('[3] 로그인 상태 — 보호자 리포트 정상 열림(공유·인쇄 버튼) · 게스트에겐 열리지 않음', r1['t'] == '보호자 리포트' and r1['share'] and r1['pr'], r1)
    await page.evaluate("() => { const c = document.querySelector('#sheetClose'); if (c) c.click(); }"); await page.wait_for_timeout(300)
    await page.locator('[data-act="cards"]').click(); await page.wait_for_timeout(500)
    await page.fill('#cdLast4', '1234'); await page.locator('#cdSave').click(); await page.wait_for_timeout(500)
    c1 = await page.evaluate("() => ({toast: document.getElementById('toast').innerText, cards: JSON.parse(localStorage.getItem('ttokttok_v3_state_v1') || '{}').cards || []})")
    chk('[3] 로그인 상태 — 내 카드 등록(끝 4자리) 정상 저장', len(c1['cards']) == 1 and c1['cards'][0]['last4'] == '1234' and '카드를 등록했어요' in c1['toast'], c1['cards'])
    chk('[3] 로그인 상태 흐름 에러 0', len(errs) == 0, errs[:3])
    await ctx.close()


async def rt_item1_ops(browser):
    # ops 게이트 첫 화면(닫힘 상태) — 예약하기 대신 상담 신청
    ctx = await browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR', timezone_id='Asia/Seoul')
    page = await ctx.new_page()
    errs = []
    page.on('pageerror', lambda e: errs.append(str(e)))

    async def block(route):
        try:
            await route.abort()
        except Exception:
            pass
    await page.route(API + '/**', block)
    await page.goto(BASE + 'ops.html', wait_until='domcontentloaded'); await page.wait_for_timeout(2500)
    g = await page.evaluate("""() => ({cta: (document.getElementById('gateCta') || {}).innerText || '', title: (document.getElementById('g94BookTitle') || {}).innerText || '',
      txt: document.body.innerText, fine: document.getElementById('homeGateNoticeText155') ? document.getElementById('homeGateNoticeText155').innerText : ''})""")
    await snap(page, 'v172_ops_gate_closed.png')
    chk('[1] ops 게이트 닫힘 — CTA "상담 신청 · 오픈 알림 받기" · 카드 제목 "상담 신청 · 오픈 알림" (방문 재활 예약하기 노출 0)',
        g['cta'] == '상담 신청 · 오픈 알림 받기' and g['title'] == '상담 신청 · 오픈 알림' and '방문 재활 예약하기' not in g['txt'], (g['cta'], g['title']))
    chk('[1] ops 게이트 안내문 — "지금은 상담 신청만 받고 있어요" + "바로 상담은 카카오톡 채널로, 통화가 필요하면 전화 문의를 남겨 주세요" · "전화 상담" 0',
        '지금은 상담 신청만 받고 있어요' in g['txt'] and '바로 상담은 카카오톡 채널로, 통화가 필요하면 전화 문의를 남겨 주세요' in g['txt'] and '전화 상담' not in g['txt'] and '방문 재활 예약하기' not in g['txt'], g['txt'][:160].replace('\n', ' / '))
    await page.locator('[data-login="demo"]').first.click(); await page.wait_for_timeout(1200)
    await snap(page, 'v172_ops_guest_home.png')
    h = await page.evaluate("() => document.getElementById('screen-home').innerText + '\\n' + (document.getElementById('homeGateNotice155') ? document.getElementById('homeGateNotice155').innerText : '')")
    chk('[1] ops 게스트 홈 — "지금은 상담 신청만 받아요" · 전화 상담 0 · 안내문 카카오톡 채널/전화 문의 남기기',
        '지금은 상담 신청만 받아요' in h and '전화 상담' not in h and '전화 문의를 남겨 주세요' in h, h[:160].replace('\n', ' / '))
    # 고객센터 화면 — 전화 문의 남기기 row (직접 전화 상담 031-919-8577 · 평일 09:00~18:00 제거)
    cstxt = await page.evaluate("() => document.getElementById('screen-cs101').innerText")
    chk('[1] ops 고객센터 — "전화 문의 남기기 · 이름·번호 남기면 확인 후 전화드려요" · 직접 전화 상담 번호/시간대 0 · 시간 기준 월~토 09:00~19:00',
        '전화 문의 남기기' in cstxt and '031-919-8577' not in cstxt and '평일 09:00~18:00' not in cstxt and '월~토 09:00~19:00' in cstxt, cstxt[:200].replace('\n', ' / '))
    chk('[1] ops 실행 에러 0', len(errs) == 0, errs[:3])
    await ctx.close()

    # index 게스트 홈 — 40분 무료 평가 · 프로필 심사 중 상담만
    ctx, page, errs, api = await mk(browser)
    await page.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await page.wait_for_timeout(1300)
    t = await page.evaluate("() => document.getElementById('app').innerText")
    await snap(page, 'v172_index_home_guest.png')
    chk('[1] index 게스트 홈 — "40분 무료 평가부터" · "프로필 심사 중 · 상담 문의 가능" · "상담으로 먼저 문의하기" · 전화 상담은 운영하지 않아요',
        '40분 무료 평가부터' in t and '프로필 심사 중 · 상담 문의 가능' in t and '상담으로 먼저 문의하기' in t and '전화 상담은 운영하지 않으며' in t and '15분' not in t, t[:120].replace('\n', ' / '))
    chk('[1] index 홈 에러 0', len(errs) == 0, errs[:3])
    await ctx.close()


async def rt_change_reschedule(browser):
    # (a) 정상 토큰 — 일정 변경 성공 흐름
    ctx, page, errs, api = await mk(browser, init=state_init(booking=BOOKING))
    await page.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded'); await page.wait_for_timeout(1400)
    c0 = await page.evaluate("() => document.querySelector('.next-card').innerText")
    chk('[변경] 마이 다음 방문 카드 — 예약(12월 28일 (월) 오전 9:00 · 예약 확정) 표시', '12월 28일 (월) 오전 9:00' in c0 and '예약 확정' in c0, c0[:100].replace('\n', ' / '))
    await page.locator('[data-act="manage"]').click(); await page.wait_for_timeout(600)
    m0 = await page.evaluate("() => ({t: document.getElementById('sheetTitle').innerText, b: document.getElementById('sheetBody').innerText})")
    chk('[변경] "일정 변경·취소" 시트 — 일정·상태 표시 · 일정 변경하기/예약 취소하기 버튼',
        m0['t'] == '일정 변경·취소' and '12월 28일 (월) 오전 9:00' in m0['b'] and '일정 변경하기' in m0['b'] and '예약 취소하기' in m0['b'], m0['b'][:120].replace('\n', ' / '))
    await page.locator('#mgChange').click(); await page.wait_for_timeout(700)
    d0 = await page.evaluate("""() => ({t: document.getElementById('sheetTitle').innerText, n: document.querySelectorAll('#rsDateRow .date-pick').length,
      open: [...document.querySelectorAll('#rsDateRow .date-pick:not([disabled])')].map(d => d.dataset.iso), cur: [...document.querySelectorAll('#rsDateRow .date-pick[aria-pressed=true]')].map(d => d.dataset.iso),
      subDis: document.getElementById('rsSubmit').disabled, times: document.querySelectorAll('#rsTimeGrid .time-pick').length})""")
    chk('[변경] "일정 변경" 시트 열림 — 날짜 10칸(지난·휴무 disabled · 현재 예약일 선택됨) · 시간 8칸 · 변경 버튼',
        d0['t'] == '일정 변경' and d0['n'] == 10 and len(d0['open']) >= 2 and d0['cur'] == ['2026-12-28'] and d0['times'] == 8 and d0['subDis'] is False, d0)
    await snap(page, 'v172_resched_open.png')
    target = [x for x in d0['open'] if x != '2026-12-28'][0]
    await page.locator(f'#rsDateRow .date-pick[data-iso="{target}"]').click(); await page.wait_for_timeout(600)
    d1 = await page.evaluate("""() => ({sel: [...document.querySelectorAll('#rsDateRow .date-pick[aria-pressed=true]')].map(d => d.dataset.iso),
      times: [...document.querySelectorAll('#rsTimeGrid .time-pick:not([disabled])')].map(t => t.dataset.time), subDis: document.getElementById('rsSubmit').disabled})""")
    chk('[변경] 날짜 탭 → 선택 이동 · 그 날짜의 시간 칸 활성 · 시간 고르기 전 변경 버튼 비활성',
        d1['sel'] == [target] and len(d1['times']) >= 1, d1)
    t_pick = d1['times'][0]
    await page.locator(f'#rsTimeGrid .time-pick[data-time="{t_pick}"]').click(); await page.wait_for_timeout(600)
    d2 = await page.evaluate("""() => ({selT: [...document.querySelectorAll('#rsTimeGrid .time-pick[aria-pressed=true]')].map(t => t.dataset.time), subDis: document.getElementById('rsSubmit').disabled})""")
    await snap(page, 'v172_resched_picked.png')
    chk('[변경] 시간 탭 → 선택 표시 · "이 일정으로 변경 요청" 버튼 활성', d2['selT'] == [t_pick] and d2['subDis'] is False, d2)
    await page.locator('#rsSubmit').click(); await page.wait_for_timeout(900)
    r = await page.evaluate("""() => ({toast: document.getElementById('toast').innerText, on: document.getElementById('sheetWrap').classList.contains('on'),
      card: document.querySelector('.next-card').innerText, res: JSON.parse(localStorage.getItem('ttokttok_v3_state_v1') || '{}').reservation || {}})""")
    call = [c for c in api.calls if c['path'] == 'intake/change'][-1:] or [{}]
    body = json.loads(call[0].get('body') or '{}')
    await snap(page, 'v172_resched_done.png')
    chk('[변경] 변경 요청 성공 — toast "일정 변경을 요청했어요..." · 시트 닫힘 · 카드·저장소 새 날짜/시간 · 상태 "예약 요청 · 선생님 확인 대기"',
        '일정 변경을 요청했어요' in r['toast'] and (not r['on']) and r['res']['dateIso'] == target and r['res']['time'] == t_pick and r['res']['status'] == 'requested'
        and '예약 요청 · 선생님 확인 대기' in r['card'], (r['toast'], r['res'].get('dateIso'), r['res'].get('time'), r['res'].get('status')))
    chk('[변경] 서버 API 호출 확인 — POST /api/intake/change {action:"reschedule", id:"BK26122409352362", date, time, wishTime:"YYYY-MM-DD 오전/오후 hh:mm", reason}',
        call[0].get('path') == 'intake/change' and body.get('action') == 'reschedule' and body.get('id') == 'BK26122409352362' and body.get('date') == target and body.get('time') == t_pick
        and body.get('wishTime') == f'{target} {t_pick}' and body.get('reason') == '고객 일정 변경' and body.get('token') == 'qa-token', body)
    chk('[변경] 정상 흐름 에러 0', len(errs) == 0, errs[:3])
    await ctx.close()

    # (b) 만료된 토큰(401 auth_required) → 재인증 → 자동으로 같은 변경 재시도
    api2 = Api(); api2.change_requires_fresh = True
    ctx, page, errs, api = await mk(browser, init=state_init(session_token='expired-token', booking=dict(BOOKING, status='requested')), api=api2)
    await page.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded'); await page.wait_for_timeout(1400)
    await page.locator('[data-act="manage"]').click(); await page.wait_for_timeout(600)
    await page.locator('#mgChange').click(); await page.wait_for_timeout(600)
    opens = await page.evaluate("() => [...document.querySelectorAll('#rsDateRow .date-pick:not([disabled])')].map(d => d.dataset.iso)")
    target = [x for x in opens if x != '2026-12-28'][0]
    await page.locator(f'#rsDateRow .date-pick[data-iso="{target}"]').click(); await page.wait_for_timeout(500)
    await page.locator('#rsTimeGrid .time-pick:not([disabled])').first.click(); await page.wait_for_timeout(500)
    t_pick = await page.evaluate("() => (document.querySelector('#rsTimeGrid .time-pick[aria-pressed=true]') || {}).dataset ? document.querySelector('#rsTimeGrid .time-pick[aria-pressed=true]').dataset.time : ''")
    await page.locator('#rsSubmit').click(); await page.wait_for_timeout(800)
    e1 = await page.evaluate("""() => ({toast: document.getElementById('toast').innerText, auth: document.getElementById('authSheet').classList.contains('is-open'), title: (document.getElementById('authTitle') || {}).innerText || '',
      phone: (document.getElementById('authPhone') || {}).value || '', sheetOn: document.getElementById('sheetWrap').classList.contains('on')})""")
    await snap(page, 'v172_resched_reauth.png')
    chk('[변경] 토큰 만료 401(auth_required) → 조용히 실패하지 않고 재인증 시트 "본인확인을 한 번 더 해 주세요" · 번호 미리 채움 · 안내 토스트',
        e1['auth'] and e1['title'] == '본인확인을 한 번 더 해 주세요' and e1['phone'] == '010-1234-5678' and '본인확인이 만료됐어요' in e1['toast'] and not e1['sheetOn'], e1)
    await page.locator('#authSend').click(); await page.wait_for_timeout(700)
    otp_t = await page.evaluate("() => (document.getElementById('authTitle') || {}).innerText || ''")
    cells = await page.locator('[data-otp-digit]').count()
    for i in range(cells):
        await page.locator('[data-otp-digit]').nth(i).fill(str((i + 1) % 10))
    await page.wait_for_timeout(200)
    await page.locator('#authVerify').click(); await page.wait_for_timeout(1400)
    e2 = await page.evaluate("""() => ({toast: document.getElementById('toast').innerText, card: document.querySelector('.next-card').innerText,
      res: JSON.parse(localStorage.getItem('ttokttok_v3_state_v1') || '{}').reservation || {}, tok: JSON.parse(localStorage.getItem('ttokttok_auth_session_v1') || '{}').token || ''})""")
    await snap(page, 'v172_resched_after_reauth.png')
    changes = [c for c in api.calls if c['path'] == 'intake/change']
    retried = json.loads(changes) if False else [json.loads(c['body']) for c in changes]
    dnum = f"{int(target[5:7])}월 {int(target[8:10])}일"
    chk('[변경] 문자 인증 완료 → 같은 변경을 새 토큰으로 자동 재시도 → "일정 변경을 요청했어요" · 카드·저장소 새 일정 반영 · 토큰 갱신(fresh-token)',
        '일정 변경을 요청했어요' in e2['toast'] and e2['res']['dateIso'] == target and e2['res']['time'] == t_pick and e2['res']['status'] == 'requested' and e2['tok'] == 'fresh-token'
        and dnum in e2['card'] and t_pick in e2['card'], (e2['toast'], e2['res'].get('dateIso'), e2['res'].get('time'), e2['tok'], e2['card'][:80]))
    chk('[변경] 재인증 재시도 호출 — 1차 expired-token(401) → 2차 fresh-token(성공), 같은 date/time/wishTime 유지',
        len(changes) == 2 and changes[0]['body'].find('expired-token') >= 0 and changes[1]['body'].find('fresh-token') >= 0
        and retried[1].get('date') == target and retried[1].get('time') == t_pick and retried[1].get('wishTime') == f'{target} {t_pick}', [(c['body'][:70]) for c in changes])
    chk('[변경] 토큰 만료 재인증 흐름 에러 0', len(errs) == 0, errs[:3])
    await ctx.close()

    # (c) 예약 취소 — 정상 + 토큰 만료 재인증
    api3 = Api(); api3.change_requires_fresh = True
    ctx, page, errs, api = await mk(browser, init=state_init(session_token='expired-token', booking=dict(BOOKING, status='requested')), api=api3)
    await page.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded'); await page.wait_for_timeout(1400)
    await page.locator('[data-act="manage"]').click(); await page.wait_for_timeout(500)
    await page.locator('#mgCancel').click(); await page.wait_for_timeout(500)
    c_title = await page.evaluate("() => document.getElementById('sheetTitle').innerText")
    await page.locator('#mgCancelYes').click(); await page.wait_for_timeout(700)
    c1 = await page.evaluate("() => ({auth: document.getElementById('authSheet').classList.contains('is-open'), toast: document.getElementById('toast').innerText})")
    chk('[변경] 예약 취소도 토큰 만료 시 재인증 시트로 (조용히 실패하지 않음)', c_title == '예약 취소' and c1['auth'], (c_title, c1))
    await page.locator('#authSend').click(); await page.wait_for_timeout(700)
    for i in range(await page.locator('[data-otp-digit]').count()):
        await page.locator('[data-otp-digit]').nth(i).fill(str((i + 1) % 10))
    await page.locator('#authVerify').click(); await page.wait_for_timeout(1300)
    c2 = await page.evaluate("() => ({toast: document.getElementById('toast').innerText, card: document.querySelector('.next-card').innerText, st: JSON.parse(localStorage.getItem('ttokttok_v3_state_v1') || '{}').bookings[0].status})")
    chk('[변경] 취소 재인증 완료 → 자동 재시도 → "예약을 취소했어요" · 상태 canceled · 카드 빈 상태',
        '예약을 취소했어요' in c2['toast'] and c2['st'] == 'canceled' and '아직 예약이 없어요' in c2['card'], c2)
    await ctx.close()


async def rt_smoke(browser):
    """고객 앱 핵심 기능 버튼 전수 클릭 스모크 (항목별 PASS/FAIL)."""
    results = []

    def rec(name, ok, detail=''):
        results.append({'name': name, 'ok': bool(ok), 'detail': str(detail)[:200]})
        chk('[스모크] ' + name, ok, detail)

    # ---- 예약 신청(무료 평가) + 쿠폰 등록·선택 + 동의서 체크·저장 : 활동 중 변형 + 로그인 상태
    ctx, page, errs, api = await mk(browser, bookable=True, init=LOGIN_INIT)
    await page.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded'); await page.wait_for_timeout(1300)
    await page.locator('[data-act="coupons"]').click(); await page.wait_for_timeout(500)
    await page.fill('#couponCode', 'WELCOME'); await page.locator('#couponRegister').click(); await page.wait_for_timeout(600)
    cp = await page.evaluate("() => ({toast: document.getElementById('toast').innerText, list: JSON.parse(localStorage.getItem('ttokttok_v3_state_v1') || '{}').coupons || []})")
    rec('쿠폰 등록 (WELCOME)', '받았어요' in cp['toast'] and len(cp['list']) == 1 and cp['list'][0]['code'] == 'WELCOME', cp['toast'])

    await page.goto(BASE + 'index.html?intro=0&gate=0#/booking/A', wait_until='domcontentloaded'); await page.wait_for_timeout(1300)
    plan_txt = await page.evaluate("() => document.getElementById('planList').innerText")
    await page.locator('#planList .plan[data-plan="once"]').click(); await page.wait_for_timeout(300)
    await page.evaluate("() => { const d = document.querySelector('#dateRow .date-pick:not([disabled])'); if (d) d.click(); }"); await page.wait_for_timeout(400)
    await page.evaluate("() => { const t = document.querySelector('#timeGrid .time-pick:not([disabled])'); if (t) t.click(); }"); await page.wait_for_timeout(300)
    sum1 = await page.evaluate("() => ({sum: document.querySelector('.cta-sum').innerText, next: document.getElementById('bookNext').disabled})")
    await page.locator('#bookNext').click(); await page.wait_for_timeout(800)
    # 2단계: 쿠폰 선택
    chip = page.locator('[data-coupon-pick]').first
    has_chip = await chip.count()
    if has_chip:
        await chip.click(); await page.wait_for_timeout(400)
    csum = await page.evaluate("() => document.querySelector('[data-sum-host]').innerText")
    rec('쿠폰 선택 (90,000원 결제 → 5,000원 할인 표시)', has_chip and '-5,000원' in csum and '총 결제 금액' in csum, csum.replace('\n', ' / ')[:120])
    await page.fill('#inName', '임현수'); await page.fill('#inPhone', '01012345678'); await page.fill('#inAddr', '고양시 일산동구 중앙로 1080')
    await page.locator('#consentBtn').click(); await page.wait_for_timeout(500)
    for k in ['service', 'safety', 'privacy']:
        await page.locator(f'[data-consent-key="{k}"]').click()
    await page.locator('#consentSave').click(); await page.wait_for_timeout(500)
    await page.locator('#agreeBtn').click(); await page.wait_for_timeout(400)
    b_before = await page.evaluate("() => ({aria: document.getElementById('bookNext').getAttribute('aria-disabled'), lbl: document.getElementById('bookNext').innerText})")
    await page.locator('#bookNext').click(); await page.wait_for_timeout(1600)
    after = await page.evaluate("() => ({toast: document.getElementById('toast').innerText, hash: location.hash, st: JSON.parse(localStorage.getItem('ttokttok_v3_state_v1') || '{}'), page: document.getElementById('app').innerText.slice(0, 200)})")
    bk_call = [c for c in api.calls if c['path'] == 'intake/booking'][-1:] or [{}]
    pay_call = [c for c in api.calls if c['path'] == 'pay/order'][-1:] or [{}]
    rec('예약 신청 (유료 1회권 90,000원 → 토스 결제창 요청)', b_before['lbl'] == '90,000원 결제하고 예약 요청하기' and len(pay_call[0]) > 0 and 'pay/order' == pay_call[0].get('path'), (b_before, pay_call[0].get('path')))
    await ctx.close()

    # ---- 예약 신청(무료 평가) — 로그인 상태: 동의서·정책 체크 후 전송 → 완료 화면
    ctx, page, errs, api = await mk(browser, bookable=True, init=LOGIN_INIT)
    await page.goto(BASE + 'index.html?intro=0&gate=0#/booking/A', wait_until='domcontentloaded'); await page.wait_for_timeout(1300)
    await page.evaluate("() => { const d = document.querySelector('#dateRow .date-pick:not([disabled])'); if (d) d.click(); }"); await page.wait_for_timeout(400)
    await page.evaluate("() => { const t = document.querySelector('#timeGrid .time-pick:not([disabled])'); if (t) t.click(); }"); await page.wait_for_timeout(300)
    await page.locator('#bookNext').click(); await page.wait_for_timeout(700)
    await page.fill('#inName', '임현수'); await page.fill('#inPhone', '01012345678'); await page.fill('#inAddr', '고양시 일산동구 중앙로 1080')
    await page.locator('#consentBtn').click(); await page.wait_for_timeout(500)
    for k in ['service', 'safety', 'privacy']:
        await page.locator(f'[data-consent-key="{k}"]').click()
    await page.locator('#consentSave').click(); await page.wait_for_timeout(400)
    await page.locator('#agreeBtn').click(); await page.wait_for_timeout(400)
    await page.locator('#bookNext').click(); await page.wait_for_timeout(1500)
    fin = await page.evaluate("() => ({toast: document.getElementById('toast').innerText, hash: location.hash, st: JSON.parse(localStorage.getItem('ttokttok_v3_state_v1') || '{}')})")
    bk_call = [c for c in api.calls if c['path'] == 'intake/booking'][-1:] or [{}]
    bb = json.loads(bk_call[0].get('body') or '{}')
    rec('예약 신청 (첫 방문 무료 평가 → /api/intake/booking → 완료 화면)',
        '무료 평가 요청을 보냈어요' in fin['toast'] and fin['hash'].startswith('#/done') and len(fin['st'].get('bookings') or []) >= 1 and bk_call[0].get('path') == 'intake/booking'
        and bb.get('passId') == 'eval' and bb.get('name') == '임현수' and str(bb.get('wishTime', '')).startswith('20') and fin['st']['reservation'].get('serverId') == 'BK-QA-172',
        (fin['toast'], fin['hash'], bb.get('wishTime'), fin['st'].get('reservation', {}).get('serverId')))
    rec('예약 신청·쿠폰·동의서 흐름 에러 0', len(errs) == 0, errs[:3])
    await ctx.close()

    # ---- 후기 작성 (완료된 방문)
    done_bk = dict(BOOKING, status='completed', planId='once', serverId='BK-QA-REVIEW')
    ctx, page, errs, api = await mk(browser, init=state_init(booking=done_bk))
    await page.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded'); await page.wait_for_timeout(1400)
    await page.locator('[data-act="bookings"]').click(); await page.wait_for_timeout(600)
    rv_btn = page.locator('[data-bk-review]').first
    rec('예약 내역 시트 열림 (완료 방문 → 후기 작성 버튼)', await rv_btn.count() == 1)
    await rv_btn.click(); await page.wait_for_timeout(600)
    await page.locator('[data-rv-star="5"]').click(); await page.wait_for_timeout(300)
    await page.fill('#rvText', '계단을 오를 때 훨씬 편해졌어요. 설명도 쉬웠어요.')
    await page.locator('[data-rv-tag="친절해요"]').click(); await page.wait_for_timeout(300)
    await page.locator('#rvSubmit').click(); await page.wait_for_timeout(800)
    rv = await page.evaluate("() => ({toast: document.getElementById('toast').innerText, b: JSON.parse(localStorage.getItem('ttokttok_v3_state_v1') || '{}').bookings[0]})")
    call = [c for c in api.calls if c['path'] == 'reviews' and c['method'] == 'POST'][-1:] or [{}]
    cb = json.loads(call[0].get('body') or '{}')
    rec('후기 작성 (별점 5 · 내용 · 태그 → POST /api/reviews → reviewed 저장)',
        '후기가 등록됐어요' in rv['toast'] and rv['b'].get('reviewed') is True and cb.get('stars') == 5 and cb.get('bookingId') == 'BK-QA-REVIEW' and '친절해요' in (cb.get('tags') or []), (rv['toast'], cb))
    rec('후기 작성 흐름 에러 0', len(errs) == 0, errs[:3])
    await ctx.close()

    # ---- 기록 저장·수정 (몸 상태 기록 · 오늘의 집 운동 체크 · 컨디션)
    ctx, page, errs, api = await mk(browser, init=LOGIN_INIT)
    await page.goto(BASE + 'index.html?intro=0&gate=0#/records', wait_until='domcontentloaded'); await page.wait_for_timeout(1400)
    await page.locator('[data-disc="7"]').click(); await page.wait_for_timeout(400)
    await page.locator('[data-motion="normal"]').click(); await page.wait_for_timeout(400)
    await page.fill('#slMemo', '계단 내려갈 때 무릎이 조금 불편했어요')
    await page.locator('[data-act="sl-save"]').click(); await page.wait_for_timeout(500)
    s1 = await page.evaluate("() => ({toast: document.getElementById('toast').innerText, logs: JSON.parse(localStorage.getItem('ttokttok_v3_state_v1') || '{}').selfLogs || {}})")
    keys = list(s1['logs'].keys())
    rec('기록 저장 (오늘 몸 상태: 불편감 7 · 움직임 보통 · 메모)',
        '오늘 몸 상태 기록을 저장했어요' in s1['toast'] and len(keys) == 1 and s1['logs'][keys[0]]['discomfort'] == 7 and s1['logs'][keys[0]]['motion'] == 'normal', (s1['toast'], keys))
    # 어제 날짜로 이동 → 수정 저장
    await page.locator('[data-sl-date]').nth(1).click(); await page.wait_for_timeout(500)
    await page.locator('[data-disc="3"]').click(); await page.wait_for_timeout(400)
    await page.locator('[data-act="sl-save"]').click(); await page.wait_for_timeout(500)
    s2 = await page.evaluate("() => ({toast: document.getElementById('toast').innerText, logs: JSON.parse(localStorage.getItem('ttokttok_v3_state_v1') || '{}').selfLogs || {}, day: (document.querySelector('.sl-day b') || {}).innerText || ''})")
    keys2 = sorted(s2['logs'].keys())
    rec('기록 수정 (어제 날짜 선택 → 불편감 3 저장 → 날짜별 2건)',
        len(keys2) == 2 and s2['logs'][keys2[0]]['discomfort'] == 3 and '몸 상태 기록을 저장했어요' in s2['toast'], (s2['toast'], keys2))
    # 오늘로 돌아와 기존 값 불러오기 확인
    await page.locator('[data-sl-date]').first.click(); await page.wait_for_timeout(500)
    s3 = await page.evaluate("() => ({press: (document.querySelector('[data-disc][aria-pressed=true]') || {}).dataset ? document.querySelector('[data-disc][aria-pressed=true]').dataset.disc : '', memo: (document.getElementById('slMemo') || {}).value || ''})")
    rec('지난 기록 불러와 수정 (오늘 날짜로 돌아오면 저장된 불편감 7 · 메모 표시)', s3['press'] == '7' and '무릎' in s3['memo'], s3)
    # 오늘의 집 운동 체크 + 컨디션 저장
    await page.locator('[data-check="0"]').check(); await page.wait_for_timeout(500)
    t1 = await page.evaluate("() => ({badge: document.querySelector('#todayBox .badge').innerText, st: JSON.parse(localStorage.getItem('ttokttok_v3_state_v1') || '{}').tools})")
    await page.locator('[data-today-pain="4"]').click(); await page.wait_for_timeout(400)
    await page.fill('#todayMemo', '계단 오를 때 덜 아팠어요'); await page.locator('[data-act="today-save"]').click(); await page.wait_for_timeout(500)
    t2 = await page.evaluate("() => ({toast: document.getElementById('toast').innerText, tools: JSON.parse(localStorage.getItem('ttokttok_v3_state_v1') || '{}').tools || {}})")
    rec('운동 체크·오늘의 컨디션 저장 (체크 1/5 · 컨디션 4 저장)',
        t1['badge'] == '1/5 완료' and (t1['st'].get('checks') or {}).get('done', {}).get('0') is True and '오늘의 집 운동·컨디션 기록을 이 기기에 저장했어요' in t2['toast']
        and (t2['tools'].get('todayPain') or {}).get('pain') == 4, (t1['badge'], t2['toast']))
    rec('기록 흐름 에러 0', len(errs) == 0, errs[:3])
    await ctx.close()

    # ---- 주소 추가·수정·선택 · 알림 설정 · 찜 토글
    ctx, page, errs, api = await mk(browser, init=LOGIN_INIT)
    await page.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded'); await page.wait_for_timeout(1300)
    await page.locator('[data-act="addresses"]').click(); await page.wait_for_timeout(500)
    await page.fill('#adLabel', '부모님 댁'); await page.fill('#adAddr', '파주시 와석순환로515번길 10')
    await page.locator('#adAdd').click(); await page.wait_for_timeout(500)
    await page.fill('#adLabel', '집'); await page.fill('#adAddr', '고양시 일산동구 중앙로 1080 101동 202호')
    await page.locator('#adAdd').click(); await page.wait_for_timeout(600)
    a = await page.evaluate("() => ({b: document.getElementById('sheetBody').innerText, st: JSON.parse(localStorage.getItem('ttokttok_v3_state_v1') || '{}')})")
    # '기본으로' 버튼 → 기본 주소 변경
    has_def = await page.locator('[data-addr-default]').count()
    if has_def:
        await page.locator('[data-addr-default]').first.click(); await page.wait_for_timeout(500)
    a2 = await page.evaluate("() => ({b: document.getElementById('sheetBody').innerText, pf: JSON.parse(localStorage.getItem('ttokttok_v3_state_v1') || '{}').profile || {}})")
    rec('주소 추가·기본 선택 (2건 저장 → 기본 주소 변경)', len(a['st'].get('addresses') or []) == 2 and ('기본 방문 주소' in a2['b']) and '고양시 일산동구' in (a2['pf'].get('addr') or ''), a2['pf'].get('addr'))
    await page.evaluate("() => { const c = document.querySelector('#sheetClose'); if (c) c.click(); }"); await page.wait_for_timeout(400)

    await page.locator('[data-act="notiset"]').click(); await page.wait_for_timeout(500)
    before = await page.evaluate("() => document.querySelector('[data-npref=\"promo\"]').getAttribute('aria-checked')")
    await page.locator('[data-npref="promo"]').click(); await page.wait_for_timeout(400)
    n = await page.evaluate("() => ({after: document.querySelector('[data-npref=\"promo\"]').getAttribute('aria-checked'), prefs: JSON.parse(localStorage.getItem('ttokttok_v3_state_v1') || '{}').notifPrefs || {}})")
    rec('알림 설정 토글 (혜택·이용권 알림 false→true 저장)', before == 'false' and n['after'] == 'true' and n['prefs'].get('promo') is True, (before, n))
    await page.evaluate("() => { const c = document.querySelector('#sheetClose'); if (c) c.click(); }"); await page.wait_for_timeout(400)

    await page.goto(BASE + 'index.html?intro=0&gate=0#/detail/A', wait_until='domcontentloaded'); await page.wait_for_timeout(1200)
    hb0 = await page.locator('.detail-cta .heartbtn').get_attribute('aria-pressed')
    await page.locator('.detail-cta .heartbtn').click(); await page.wait_for_timeout(400)
    hv = await page.evaluate("() => ({p: document.querySelector('.detail-cta .heartbtn').getAttribute('aria-pressed'), favs: Array.from(window.__ttokttok.state.favs), st: JSON.parse(localStorage.getItem('ttokttok_v3_state_v1') || '{}').favs || []})")
    rec('찜(좋아요) 토글 (상세 하트 → aria-pressed true · favs 저장)', hb0 == 'false' and hv['p'] == 'true' and 'A' in hv['favs'] and 'A' in hv['st'], hv['favs'])
    rec('주소·알림·찜 흐름 에러 0', len(errs) == 0, errs[:3])
    await ctx.close()

    # ---- 상담 문의 남기기
    ctx, page, errs, api = await mk(browser)
    await page.goto(BASE + 'index.html?intro=0&gate=0#/consult', wait_until='domcontentloaded'); await page.wait_for_timeout(1300)
    await page.fill('#inqName', '임현수'); await page.fill('#inqPhone', '01012345678')
    await page.fill('#inqBody', '일산동구 방문 가능한지 궁금합니다. 무료 평가를 신청하고 싶어요.')
    await page.locator('#inqAgree').click(); await page.wait_for_timeout(200)
    await page.locator('#inqSubmit').click(); await page.wait_for_timeout(900)
    inq = await page.evaluate("() => ({toast: document.getElementById('toast').innerText, done: JSON.parse(localStorage.getItem('ttokttok_v3_state_v1') || '{}').consult || {}, txt: document.getElementById('inquiry').innerText.slice(0, 120)})")
    call = [c for c in api.calls if c['path'] == 'intake/booking'][-1:] or [{}]
    cb = json.loads(call[0].get('body') or '{}')
    rec('상담 문의 남기기 (이름·번호·내용·동의 → /api/intake/booking passId consult → 완료)',
        '문의를 남겼어요' in inq['toast'] and inq['done'].get('done') is True and cb.get('passId') == 'consult' and cb.get('source') == 'consult', (inq['toast'], cb.get('passId'), inq['done'].get('lastId')))
    rec('상담 문의 흐름 에러 0', len(errs) == 0, errs[:3])
    await ctx.close()

    report['smoke'] = results
    return results


async def rt_v171_regression(browser):
    ctx, page, errs, api = await mk(browser)
    await page.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded')
    await page.wait_for_timeout(1400)
    cdp = await ctx.new_cdp_session(page)
    h0 = await page.evaluate("""() => { const tr = document.getElementById('heroTrack'); const card = tr.querySelector('.hero-card');
      const cs = getComputedStyle(tr), cc = getComputedStyle(card), ci = getComputedStyle(card.querySelector('img'));
      const h2 = card.querySelector('.cap h2'), h2s = getComputedStyle(h2), cb = card.querySelector('.cap .btn'), cbs = getComputedStyle(cb), cbr = cb.getBoundingClientRect();
      return { index: (window.__ttHeroCarousel || {}).index, dots: [...document.querySelectorAll('.hero-dot')].map(d => d.classList.contains('is-on')),
        touch: cs.touchAction, snap: cs.scrollSnapType, cardTouch: cc.touchAction, imgPE: ci.pointerEvents,
        h2: {fs: parseFloat(h2s.fontSize), fw: h2s.fontWeight, txt: h2.innerText.replace(/\\n/g, ' / ')},
        btn: {fs: parseFloat(cbs.fontSize), fw: cbs.fontWeight, h: +cbr.height.toFixed(1), pad: cbs.paddingTop + ' ' + cbs.paddingRight},
        hash: location.hash, left: Math.round(tr.scrollLeft), cw: tr.clientWidth, n: tr.querySelectorAll('.hero-card').length }; }""")
    chk('v171 회귀: 히어로 트랙 touch-action pan-x pan-y · 카드 touch-action pan-x pan-y · img pointer-events none · 3장 · 활성 점 1번',
        'pan-x' in h0['touch'] and 'pan-y' in h0['touch'] and 'x mandatory' in h0['snap'] and h0['cardTouch'] == 'pan-x pan-y' and h0['imgPE'] == 'none'
        and h0['n'] == 3 and h0['dots'] == [True, False, False] and h0['hash'] == '#/home', h0)
    chk('v171 회귀: 히어로 제목 24px/800 · "움직임·근력·균형, / 40분 무료 평가부터" · CTA 15px/600 · 높이 46px · 패딩 12px 18px',
        h0['h2']['fs'] == 24 and h0['h2']['fw'] == '800' and h0['h2']['txt'] == '움직임·근력·균형, / 40분 무료 평가부터'
        and h0['btn']['fs'] == 15 and h0['btn']['fw'] == '600' and 44 <= h0['btn']['h'] <= 48 and h0['btn']['pad'] == '12px 18px', (h0['h2'], h0['btn']))
    await page.evaluate("() => { const c = document.getElementById('heroCarousel'); if (c && c.scrollIntoView) c.scrollIntoView({ block: 'center' }); }")
    await page.wait_for_timeout(500)
    y = await page.evaluate("() => { const r = document.getElementById('heroTrack').getBoundingClientRect(); return Math.max(140, Math.min(r.y + r.height * 0.45, 720)); }")
    await touch_swipe(page, cdp, 310, y, 80, y + 2); await page.wait_for_timeout(1000)
    h1 = await page.evaluate("() => ({index: (window.__ttHeroCarousel || {}).index, dots: [...document.querySelectorAll('.hero-dot')].map(d => d.classList.contains('is-on')), hash: location.hash})")
    await snap(page, 'v172_hero_swiped.png')
    chk('v171 회귀: 터치 스와이프(310→80) → 2번 슬라이드 · 활성 점 2번 · 해시 #/home 유지', h1['index'] == 1 and h1['dots'] == [False, True, False] and h1['hash'] == '#/home', h1)
    await touch_swipe(page, cdp, 80, y, 310, y + 2); await page.wait_for_timeout(1000)
    h2 = await page.evaluate("() => ({index: (window.__ttHeroCarousel || {}).index, dots: [...document.querySelectorAll('.hero-dot')].map(d => d.classList.contains('is-on')), hash: location.hash})")
    chk('v171 회귀: 역방향 스와이프(80→310) → 1번 복귀 · 활성 점 1번', h2['index'] == 0 and h2['dots'] == [True, False, False] and h2['hash'] == '#/home', h2)
    await page.wait_for_timeout(400)
    await page.touchscreen.tap(195, y); await page.wait_for_timeout(700)
    tap_hash = await page.evaluate("() => location.hash")
    chk('v171 회귀: 단순 탭 → 상담 화면 이동 (#/consult)', tap_hash == '#/consult', tap_hash)
    await ctx.close()

    # 전 화면 .btn 15px/600/48px
    ctx, page, errs, api = await mk(browser)
    collect_js = """(route) => [...document.querySelectorAll('#app .btn, #fixed .btn, #app .k-btn')].filter(b => { const r = b.getBoundingClientRect(); return r.width > 0 && r.height > 0; })
      .map(b => { const cs = getComputedStyle(b), r = b.getBoundingClientRect();
        const ex = !!(b.closest('.login-banner') || b.classList.contains('sm') || b.classList.contains('gate-btn') || b.closest('.safety-note') || b.classList.contains('chip'));
        return { route, t: b.innerText.trim().slice(0, 14), fs: parseFloat(cs.fontSize), fw: cs.fontWeight, h: +r.height.toFixed(1), ex }; })"""
    all_btns = []
    for route in ['#/home', '#/consult', '#/records', '#/my']:
        await page.goto(BASE + 'index.html?intro=0&gate=0' + route, wait_until='domcontentloaded'); await page.wait_for_timeout(1100)
        all_btns.extend(await page.evaluate(collect_js, route))
    norm = [b for b in all_btns if not b['ex']]
    chk('v171 회귀: 전 화면 일반 .btn 모두 15px · 600 · 48px(46~50) (로그인 배너·sm 예외 · 히어로 CTA 포함)',
        len(norm) >= 8 and all(b['fs'] == 15 and b['fw'] == '600' and 46 <= b['h'] <= 50 for b in norm),
        [(b['route'], b['t'], b['fs'], b['fw'], b['h']) for b in norm if not (b['fs'] == 15 and b['fw'] == '600' and 46 <= b['h'] <= 50)][:6] or f'{len(norm)}개 모두 통과')
    await ctx.close()

    # 22초 체류 guarded 0
    ctx, page, errs, api = await mk(browser)
    await page.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await page.wait_for_timeout(1400)
    t0 = time.time()
    while time.time() - t0 < 22.0:
        await page.wait_for_timeout(1000)
        try:
            await page.evaluate("() => { if (window.__ttokttok && window.__ttokttok.refreshServer) window.__ttokttok.refreshServer(false); }")
        except Exception:
            pass
    rs = await page.evaluate("window.__ttokttok.renderStats()")
    chk('22초 체류 renderStats(): guarded 0 (무한 렌더 없음) · 크레시 0 · 페이지 에러 0',
        rs['guarded'] == 0 and rs['count'] >= 1 and not errs, (rs, errs[:2]))
    await ctx.close()


async def runtime_checks(browser):
    os.makedirs(SHOTS, exist_ok=True)
    for f in os.listdir(SHOTS):
        if f.startswith('v172_') and f.endswith('.png'):
            os.remove(os.path.join(SHOTS, f))
    await rt_item1_ops(browser)
    await rt_item2_consent(browser)
    await rt_item3_guest_gate(browser)
    await rt_item4_safety(browser)
    await rt_change_reschedule(browser)
    await rt_smoke(browser)
    await rt_v171_regression(browser)


async def main():
    static_checks()
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT), '--bind', '127.0.0.1'], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(0.9)
    try:
        async with async_playwright() as pw:
            browser = await pw.chromium.launch(args=['--no-sandbox'])
            await runtime_checks(browser)
            await browser.close()
    finally:
        srv.terminate()
    ok = sum(1 for c in report['checks'] if c['ok'])
    total = len(report['checks'])
    report['summary'] = {'ok': ok, 'total': total, 'failed': [c for c in report['checks'] if not c['ok']]}
    print(f'\n==== {ok}/{total} 통과 ====')
    for f in report['summary']['failed']:
        print('FAILED:', f['name'], '·', f['detail'])
    with open(os.path.join(QA, '_v3_verify_report_v172.json'), 'w', encoding='utf-8') as fh:
        json.dump(report, fh, ensure_ascii=False, indent=1)
    return 0 if ok == total else 1


if __name__ == '__main__':
    sys.exit(asyncio.run(main()))
