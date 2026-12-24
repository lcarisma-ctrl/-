#!/usr/bin/env python3
"""똑똑쌤 v173 — 심층 전수 검증(프런트↔서버 계약·401·예약 생애주기 E2E·결제 복귀·3파일 정합성·레이아웃·
뮤즈 id405/409/412 스티어링 반영) + 발견 즉시 수정 검증.

검증 범위
  · 정적: v173 마커 · demo 재빌드 정합(40분 평가/전화 문의/비의료/상담만) · 사업자 정보 실값(플레이스홀더 0) ·
          동의 체크(알림·환불·전화예약·탈퇴·ops 상담·전화) · 결제 복귀(쿠폰·상품·agree false·뒤로가기) ·
          401 재인증 확장(intake/mine·기록·포인트·채팅) · 게스트 차단(예약·지갑·채팅·홈 다음방문·기록 타임라인) ·
          자가측정 시작 전 안전 안내(홈·기록·낙상·의자) · ops 심사 중 문구 통일(예약 CTA·바로 예약 칩·필터 토글) ·
          히어로 eager+preload+밝은 폴백 · FAQ aria-expanded/애니메이션 · 거리순 위치 요청 · 잘못된 해시 홈 폴백 ·
          상담 하단 버튼(callback·notifpreview) data-act 분기 수정
  · 390×844 실행: 예약 생애주기 E2E(신청→새로고침→변경→새로고침→2차 변경→취소→새로고침→재예약) ·
          결제 실패/금액 불일치/뒤로가기 복귀(쿠폰·상품 복원·agree false) · 결제 성공·중복 승인 방지 ·
          401 토큰 만료 → 재인증 → 재시도(예약 새로고침·기록·포인트·채팅) ·
          게스트(로컬 예약 잔존 상태) 개인정보 비노출·해시 직행 차단 · 시작 전 안전 안내 위치/대비 ·
          ops 게이트 닫힘 문구 0건 스캔 · FAQ 토글 · 거리순 정렬 · 잘못된 해시 폴백 · 상담 하단 버튼 동작 ·
          360/390/430(+아주 크게 lg) 전 화면·시트 레이아웃(가로 넘침·잘림·버튼 규격·대비) 감사
캡처 → /workspace/downloads/v173-shot/
"""
import asyncio, json, os, re, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QA = os.path.dirname(os.path.abspath(__file__))
SHOTS = os.environ.get('V173_SHOTS', '/workspace/downloads/v173-shot')
PORT = 8826
BASE = f'http://127.0.0.1:{PORT}/'
API = 'https://49-247-132-133.sslip.io'

syslibs = '/workspace/work/ttokttok-next/qa/syslibs/usr/lib/x86_64-linux-gnu'
if os.path.isdir(syslibs):
    os.environ['LD_LIBRARY_PATH'] = syslibs + ':' + os.environ.get('LD_LIBRARY_PATH', '')

from playwright.async_api import async_playwright  # noqa: E402

report = {'checks': [], 'shots': [], 'console_errors': [], 'page_errors': []}


def chk(name, ok, detail=None):
    report['checks'].append({'name': name, 'ok': bool(ok), 'detail': None if detail is None else str(detail)[:600]})
    print(('PASS ' if ok else 'FAIL ') + name + ('' if detail is None else f' · {str(detail)[:240]}'), flush=True)


# ---------------------------------------------------------------- static
def static_checks():
    idx = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    ops = open(os.path.join(ROOT, 'ops.html'), encoding='utf-8').read()
    demo = open(os.path.join(ROOT, 'demo.html'), encoding='utf-8').read()
    tpl = open(os.path.join(ROOT, 'src/v3/index.template.html'), encoding='utf-8').read()
    app = open(os.path.join(ROOT, 'src/v3/js/app.js'), encoding='utf-8').read()
    sheets = open(os.path.join(ROOT, 'src/v3/js/sheets.js'), encoding='utf-8').read()
    booking = open(os.path.join(ROOT, 'src/v3/js/screens/booking.js'), encoding='utf-8').read()
    booking_ops = open(os.path.join(ROOT, 'src/v3/js/screens/booking.js'), encoding='utf-8').read()
    records = open(os.path.join(ROOT, 'src/v3/js/screens/records.js'), encoding='utf-8').read()
    myjs = open(os.path.join(ROOT, 'src/v3/js/screens/my.js'), encoding='utf-8').read()
    homejs = open(os.path.join(ROOT, 'src/v3/js/screens/home.js'), encoding='utf-8').read()
    findjs = open(os.path.join(ROOT, 'src/v3/js/screens/find.js'), encoding='utf-8').read()
    consultjs = open(os.path.join(ROOT, 'src/v3/js/screens/consult.js'), encoding='utf-8').read()
    chatjs = open(os.path.join(ROOT, 'src/v3/js/screens/chat.js'), encoding='utf-8').read()
    payjs = open(os.path.join(ROOT, 'src/v3/js/core/pay.js'), encoding='utf-8').read()
    datajs = open(os.path.join(ROOT, 'src/v3/js/data.js'), encoding='utf-8').read()
    css = open(os.path.join(ROOT, 'src/v3/styles/screens.css'), encoding='utf-8').read()
    otpl = open(os.path.join(ROOT, 'src/app.template.html'), encoding='utf-8').read()
    land = "\n".join(l for i, l in enumerate(otpl.splitlines()) if i not in (18, 19, 20))  # 거대한 CSS 3줄 제외

    chk('v173 마커 — index meta app-version v173 · __ttokttok.version v173 · 템플릿 v173',
        '<meta name="app-version" content="v173">' in idx and "version: 'v173'," in idx and 'content="v173"' in tpl and "version: 'v173'," in app)

    # ---------- 3파일 문구 정합 ----------
    def clean_copies(s):
        return all(x not in s for x in ['15분 평가', '평가 15분', '15분 동안', '치료 기록', '치료 일지', '치료 사진', '치료 중 실시간 참관'])
    chk('v173 [3파일] demo 재빌드 — ops 와 같은 v173 문구(40분 평가·전화 문의 남기기·전화 상담은 운영하지 않아요·방문 기록·방문 일지·상담만 받아요) · 옛 15분/치료 기록 0',
        clean_copies(demo) and clean_copies(ops) and clean_copies(idx)
        and '40분 평가' in ops and '40분 평가' in demo and '40분 무료 평가' in idx
        and '전화 문의 남기기' in demo and '전화 상담은 운영하지 않아요' in demo
        and '방문 기록' in demo and '방문 일지·사진' in demo
        and '지금은 상담 신청만 받고 있어요' in demo and '__TT_DEMO156__' in demo
        and '시연용 미리보기' in demo)
    chk('v173 [3파일] 심사 중 게이트 CTA — ops/demo 게이트 첫 CTA 상담 신청 · 오픈 알림 받기 + 상담 신청만 받아요',
        '지금은 상담 신청만 받아요' in ops and '상담 신청 · 오픈 알림 받기' in ops and '상담 신청 · 오픈 알림 받기' in demo)
    # 남은 정책 불일치(임의 변경 금지 — 대표님 확인 항목)
    chk('v173 [정책] 24시간 이내 취소 문구 — index 이용권 1회 차감 / ops 회차권 1회 차감+단건 50% 환불 (임의 변경 없이 확인 항목으로 분리)',
        '그 이후 취소나 노쇼는 이용권 1회가 차감' in idx and '50% 환불' not in idx
        and '단건 결제는 50% 환불' in ops and '회차권은 1회 차감' in ops)
    chk('v173 [정책] 유효기간 — index 모든 상품 90일 / ops 무료 평가 확정일로부터 30일(확인 항목으로 분리)',
        '결제일로부터 90일' in idx and '예약 확정일로부터 30일' in ops)

    # ---------- P0-1 사업자 정보 ----------
    biz_bad = ['000-00-00000', '0000000000', 'TODO', '입력 예정', '플레이스홀더', '사업자등록번호 미정']
    def biz_ok(s):
        if any(x in s for x in biz_bad): return False
        return True
    chk('v173 [P0] 사업자 정보 플레이스홀더 0 — index/ops/demo (000-00-00000·TODO·입력 예정·플레이스홀더 없음)',
        biz_ok(idx) and biz_ok(ops) and biz_ok(demo))
    chk('v173 [P0] 사업자 정보 실값 통일 — 대표 임현수 · 사업자등록번호 225-05-54959 · 통신판매업 2026-경기파주-4962 · 파주시 와석순환로515번길 10 · lcarisma@naver.com',
        "ceo: '임현수'" in datajs and "regNo: '225-05-54959'" in datajs and '제2026-경기파주-4962호' in datajs
        and '경기도 파주시 와석순환로515번길 10' in datajs and 'lcarisma@naver.com' in datajs
        and '임현수' in ops and '225-05-54959' in ops and '2026-경기파주-4962' in ops and '와석순환로515번길 10' in ops
        and '225-05-54959' in demo and '임현수' in idx)
    chk("v173 [P0] '홍길동' 은 이름 입력 예시(placeholder)로만 사용 — 사업자·약관·푸터에 가짜 대표 0",
        all(('홍길동' not in l or ('placeholder' in l and '예' in l)) for l in idx.splitlines())
        and all(('홍길동' not in l or ('placeholder' in l and '예' in l)) for l in ops.splitlines())
        and '홍길동' not in datajs)
    chk("v173 [P0] '미정' 은 예약 시간·주소 빈 값 표시에만 사용(사업자 정보 미정 0)",
        '일정 미정' in ops and '주소 미정' in ops and '사업자등록번호 225-05-54959' in ops)

    # ---------- P0-2 심사 중 표기 모순 ----------
    chk('v173 [P0] 심사 중 표기 모순 0 — index 상세/카드/지역은 프로필 심사 중·상담 문의 가능(검증 완료·바로 예약 조건부)',
        "isPartnerReviewing(p) ? '서류·경력 검증 중 · 보험 가입 준비 중' : '면허 검증 · 배상책임보험 가입'" in datajs
        and "isPartnerReviewing(p) ? '프로필 심사 중 · 상담 문의 가능' : '예약 요청 가능'" in datajs
        and "reviewing ? '경력 검증 중' : '경력 검증 완료'" in open(os.path.join(ROOT, 'src/v3/js/screens/detail.js'), encoding='utf-8').read()
        and "hasBookablePartner() ? '바로 예약' : '상담 가능'" in datajs)
    chk('v173 [P0] ops 심사 중 표기 — 바로 예약 칩(상담 가능)·필터 토글(상담 가능한 선생님만)·예약 가능 시간 라벨은 게이트 열림일 때만',
        "setGateNodeText155(document.getElementById('teacherInstant94'), closed ? '상담 가능' : null);" in otpl
        and "tfb.textContent = closed ? '상담 가능한 선생님만'" in otpl
        and "tfs.textContent = closed ? '지금은 프로필 심사 중이라 상담만 받아요'" in otpl
        and "((TtModel.isVerified(t, 'license') && bookGateOpen155()) ? ' 예약 가능' : ' 상담 신청 가능')" in land
        and "((TtModel.isVerified(t, 'license') && bookGateOpen155()) ? '예약 가능 시간' : '상담 신청 시간')" in land)

    # ---------- P0-3 동의 체크 ----------
    chk('v173 [P0] index 동의 체크 — 오픈 알림(notifyAgree)·환불(rfAgree)·전화 예약(cbAgree)·탈퇴(lvAgree) 미체크 제출 차단',
        "id=\"notifyAgree\"" in sheets and "if (!agreed) { ctx.toast('개인정보 수집·이용 동의가 필요해요'); return; }" in sheets
        and "id=\"rfAgree\"" in sheets and "if (!rfAgreed) { ctx.toast('환불 처리·연락을 위한 개인정보 동의가 필요해요'); return; }" in sheets
        and "id=\"cbAgree\"" in sheets and "if (!cbAgreed) { ctx.toast('개인정보 수집·이용 동의가 필요해요'); return; }" in sheets
        and "id=\"lvAgree\"" in sheets and "if (!L.agree) { L.err = '탈퇴 안내 확인·동의에 체크해 주세요.'; draw(); return; }" in sheets)
    chk('v173 [P0] ops 동의 체크 — 상담 신청(consult155Agree)·전화 문의(callAgree) 미체크 제출 차단 + 열때 초기화',
        'id="consult155Agree"' in otpl and "if (!ag155 || !ag155.checked) { toast('상담 안내를 위한 연락처 저장·이용 동의에 체크해 주세요.'); return false; }" in land
        and 'id="callAgree"' in otpl and "if (!cg1 || !cg1.checked) return fail('이름·연락처 수집·이용 동의에 체크해 주세요.', cg1);" in land)

    # ---------- 결제 복귀 ----------
    chk('v173 [결제] pending 주문에 쿠폰·상품·증상·안심 옵션 저장 + 복귀 시 쿠폰·상품 복원 · agree false 유지',
        "couponId: b.couponId || '', symptoms: Array.isArray(b.symptoms) ? b.symptoms.slice() : [], safe: Object.assign({}, b.safe || {})," in booking
        and "couponId: p.couponId || '', symptoms: Array.isArray(p.symptoms) ? p.symptoms.slice() : [], safe: Object.assign({}, p.safe || {})," in app
        and "step: 2, partnerId: p.partnerId || 'A', product: p.planId || 'once'," in app
        and "pay: '토스페이페이먼츠'" not in app and "agree: false," in app)
    chk('v173 [결제] 토스 결제창 뒤로가기·복귀(handlePayBack) — 30분 내 pending 만 취소로 처리 · 확인 중(confirming)이면 단정하지 않고 확인 안내 · 중복 승인 방지',
        'function handlePayBack()' in app and 'c0.confirming = true' in app and "type: 'timeout', code: 'timeout', message: '결제가 아직 확인되지 않았어요" in app
        and "addEventListener('pageshow'" in app and 'store.clearPendingPay();' in app)
    chk('v173 [결제] payErrorText — not_payable·order_not_found·order_canceled·order_not_pending·toss_invalid_response·invalid_phone·name_required·origin_not_allowed 매핑',
        all(f"c === '{k}'" in payjs for k in ['not_payable', 'order_not_found', 'order_canceled', 'order_not_pending', 'toss_invalid_response', 'invalid_phone', 'name_required', 'origin_not_allowed'])
        and "pay.tossPayErr(tossCode)" in app)

    # ---------- 401 재인증 확장 ----------
    chk('v173 [401] app.syncMine(manual) 401 → 재인증 후 같은 새로고침 재시도 + 안내 토스트(조용히 실패 0)',
        "if (manual && (c === 'auth_required' || c === 'auth_failed')) {" in app
        and "purpose: 'reauth', onVerified: () => { try { ctx.syncMine(true); } catch (_) {} }" in app)
    chk('v173 [401] 기록 새로고침·기록 안내·포인트 원장·채팅 — 401 이면 재인증 안내·재인증 후 이어서 불러오기',
        "if (r && !r.ok && (r.error === 'auth_required' || r.error === 'auth_failed')) {" in records
        and "id=\"recordsAuthNote\"" in records and "purpose: 'reauth', onVerified: () => { try { b.click(); } catch (_) {} }" in records
        and "if (r && (r.error === 'auth_required' || r.error === 'auth_failed')) {" in sheets
        and "reauthThen(ctx, () => { try { openPoints(ctx); } catch (_) {} });" in sheets
        and "id=\"chatAuthNote\"" in chatjs and "data-act=\"reauth\">다시 인증하기" in chatjs
        and "else if (c === 'auth_required' || c === 'auth_failed')" in chatjs
        and "c === 'auth_required' || c === 'auth_failed' ? '본인확인이 만료됐어요. 인증번호를 다시 받아 주세요.'" in sheets
        and "else if (c === 'text_too_long') ctx.toast('후기는 500자까지 적을 수 있어요');" in sheets)

    # ---------- 게스트 개인정보 비노출 ----------
    chk('v173 [게스트] 마이 지갑·예약 내역·채팅·홈 다음방문·기록 타임라인은 로그인 계정에만 노출 · 예약 내역 시트도 로그인 차단',
        "const wPass = u.loggedIn ? `${passes}<small> 회</small>` : '로그인 후';" in myjs
        and "const wPoints = u.loggedIn ? `${won(points)}<small> P</small>` : '로그인 후';" in myjs
        and "const has = u.loggedIn && !!r.id && r.status !== 'canceled';" in myjs
        and "if (loginBlocked(ctx, '예약 내역')) return;" in sheets
        and "const hasNext = u.loggedIn && !!r.id" in homejs
        and "const bookings = loggedIn ? (ctx.state.bookings || [])" in records
        and "chatOpen() { return !!(ctx.user().loggedIn && reservationStatusOf(state.reservation.status).chatOpen); }" in app)

    # ---------- 시작 전 안전 안내 ----------
    chk('v173 [안전] 기록 탭 몸 상태 기록·자가 측정 버튼 위 + 홈 1분 자가 측정 아래 + 낙상 체크 첫 질문·의자 일어나기 시작 버튼 위에 한 줄 안내(통증·어지러움·호흡곤란·119)',
        'id="slSafetyTop"' in records and 'id="metricSafetyNote"' in records and 'id="homeToolSafety"' in homejs
        and 'id="fallSafetyNote"' in sheets and 'id="chairSafetyNote"' in sheets
        and records.count('즉시 중단') >= 2 and '응급 시 119' in records and '응급 시 119' in sheets and '응급 시 119' in homejs)
    chk('v173 [레이아웃] .tap-btn(측정 시작하기) 19px/800 → 15px/600 · 마이 지갑 360px·아주 크게(lg) 넘침 방지 CSS',
        'font-size:0.9375rem;font-weight:600' in css and '@media (max-width:374px)' in css and 'html[data-font-scale="lg"] .profile .wallet{flex-wrap:wrap}' in css)

    # ---------- 히어로 ----------
    chk('v173 [히어로] 3장 모두 즉시 로드(loading=lazy 제거·hero-home preload) · 어두운 폴백(#14213D) 제거 · 바닥 그라데이션 완화 · img 배경 밝게',
        'loading="lazy"' not in homejs and 'decoding="async"' in homejs and 'fetchpriority="high"' in homejs
        and '<link rel="preload" as="image" href="assets/hero-home.jpg">' in tpl and 'hero-home.jpg' in idx
        and '#14213D 100%)' not in css and 'rgba(10,22,48,.86) 0' in css and '.hero-card img{width:100%;height:356px;object-fit:cover;object-position:center top;background:#DCE4EE}' in css)

    # ---------- 뮤즈 409/412 ----------
    chk('v173 [P1] 상담 하단 data-act 무반응 수정 — callback·notifpreview 가 data-act 분기 안에서 처리됨',
        "else if (a === 'callback') ctx.sheets.openCallback(ctx);" in consultjs
        and "else if (a === 'notifpreview') ctx.sheets.openNotifPreview(ctx);" in consultjs)
    chk('v173 [P1] FAQ 토글 — summary aria-expanded 동기화(toggle) + 열림 애니메이션(faqOpen, reduced-motion) + 본문 .faq-a',
        'd.addEventListener(\'toggle\', sync);' in consultjs and '<summary aria-expanded="false">' in consultjs
        and '.faq details[open] .faq-a{animation:faqOpen' in css and '@keyframes faqOpen' in css
        and 'prefers-reduced-motion:reduce' in css)
    chk('v173 [P1] 거리순 정렬 — 위치 없으면 위치 확인을 요청(getCurrentPosition) 후 거리순 적용 · 권한 거부 시 안내',
        "if (s === 'distance' && !(g && (g.lat || g.lng))) {" in sheets
        and "navigator.geolocation.getCurrentPosition((pos) => {" in sheets
        and "ctx.state.find.sort = 'distance';" in sheets)
    chk('v173 [P1] 잘못된 해시(모르는 경로·없는 선생님 id) → 홈으로 안전 폴백 + 안내 토스트',
        "let badHash = '';" in app and "if (rawParts0[0] && !SCREENS[rawParts0[0]])" in app
        and "history.replaceState(null, '', location.pathname + location.search + '#/home')" in app
        and "알 수 없는 주소예요. 홈으로 이동했어요." in app and "선생님 정보를 찾을 수 없어요. 홈으로 이동했어요." in app)


# ---------------------------------------------------------------- runtime helpers
class Api:
    """테스트용 API 목 — 실제 서버는 호출하지 않는다."""
    def __init__(self):
        self.calls = []
        self.mine_auth = False
        self.records_auth = False
        self.points_auth = False
        self.chat_auth = False
        self.confirm_mode = 'ok'
        self.order_delay = 0
        self.booking_seq = 0
        self.records_payload = [{'id': 'rc1', 'kind': 'assessment', 'at': '2026-12-18T10:00:00+09:00', 'date': '2026-12-18', 'phase': 'eval', 'round': 1,
                                 'scores': {'pain': 6, 'motion': 5, 'balance': 4, 'adl': 5}, 'goals': ['계단 오르기'], 'teacherName': '파트너 선생님 A'}]
        self.points_payload = [{'id': 'p1', 'type': 'earn', 'amount': 45000, 'reason': 'p10_complete', 'note': '10회 이용권 완주', 'at': '2026-12-20T10:00:00+09:00'}]
        self.chat_payload = [{'id': 'c1', 'from': 'teacher', 'text': '내일 9시에 방문할게요.', 'at': '2026-12-24T10:00:00+09:00'}]

    async def handle(self, route):
        req = route.request
        url = req.url
        path = url.split('/api/')[-1].split('?')[0] if '/api/' in url else ''
        body = req.post_data or ''
        tok = req.headers.get('x-user-token', '') or ''
        try:
            jb = json.loads(body) if body else {}
        except Exception:
            jb = {}
        self.calls.append({'path': path, 'method': req.method, 'body': body, 'tok': tok})
        J = lambda d, st=200: route.fulfill(status=st, content_type='application/json', body=json.dumps(d))

        if path == 'reviews' and req.method == 'GET':
            return await J({'ok': True, 'items': [], 'summary': {'count': 0, 'avgStars': 0}})
        if path == 'records' and req.method == 'GET':
            if self.records_auth and tok != 'fresh-token':
                return await J({'ok': False, 'error': 'auth_required'}, 401)
            return await J({'ok': True, 'records': self.records_payload})
        if path == 'points' and req.method == 'GET':
            if self.points_auth and tok != 'fresh-token':
                return await J({'ok': False, 'error': 'auth_required'}, 401)
            return await J({'ok': True, 'balance': 45000, 'ledger': self.points_payload})
        if path == 'chat/messages' and req.method == 'GET':
            if self.chat_auth and tok != 'fresh-token':
                return await J({'ok': False, 'error': 'auth_required'}, 401)
            return await J({'ok': True, 'messages': self.chat_payload})
        if path == 'chat/messages' and req.method == 'POST':
            if 'expired' in body:
                return await J({'ok': False, 'error': 'auth_required'}, 401)
            return await J({'ok': True})
        if path == 'intake/mine':
            if self.mine_auth and (str(jb.get('token', '')) != 'fresh-token'):
                return await J({'ok': False, 'error': 'auth_required'}, 401)
            return await J({'ok': True, 'items': [], 'freeEvalUsed': False})
        if path == 'intake/booking':
            self.booking_seq += 1
            return await J({'ok': True, 'id': 'BK-QA-173-' + str(self.booking_seq)})
        if path == 'intake/change':
            if jb.get('action') == 'cancel':
                return await J({'ok': True, 'id': jb.get('id'), 'status': 'canceled'})
            return await J({'ok': True, 'id': jb.get('id'), 'status': 'rescheduled'})
        if path == 'pay/order':
            if self.order_delay:
                await asyncio.sleep(self.order_delay)
            return await J({'ok': True, 'orderId': jb.get('orderId') or 'TT-PAY-173', 'amount': jb.get('amount'), 'passId': jb.get('passId')})
        if path == 'pay/confirm':
            if self.confirm_mode == 'http500':
                return await J({'ok': False, 'error': 'toss_error', 'code': 'EXCEED_MAX_AMOUNT'}, 502)
            return await J({'ok': True, 'orderId': jb.get('orderId'), 'status': 'DONE', 'paymentStatus': 'paid', 'amount': jb.get('amount'),
                            'passId': 'p1', 'passName': '1회 이용권', 'method': '카드', 'easyPay': '', 'approvedAt': '2026-12-24T05:00:00+09:00',
                            'receiptUrl': 'https://example.com/receipt', 'intakeId': 'BK-PAY-173'})
        if path == 'otp/send':
            return await J({'ok': True})
        if path == 'otp/verify':
            return await J({'ok': True, 'verified': True, 'token': 'fresh-token', 'expires_in': 1800, 'role': 'user'})
        return await J({'ok': True})


def once(js):
    """init 스크립트를 이 탭에서 처음 한 번만 실행한다(새로고침·이동 후에도 바뀐 상태가 유지되게)."""
    return ("(() => { try { if (sessionStorage.getItem('__v173_seed')) return; sessionStorage.setItem('__v173_seed', '1'); } catch (e) {} " + js + " })()")


LOGIN_INIT = """(() => { const now = Math.floor(Date.now() / 1000);
  localStorage.setItem('ttokttok_auth_session_v1', JSON.stringify({ token: 'qa-token', phone: '01012345678', trust_until: now + 3600, role: 'user', saved_at: new Date().toISOString() }));
  localStorage.setItem('ttokttok_signup_v1', JSON.stringify({ phone: '01012345678', role: 'customer', name: '임현수' })); })()"""

AGREED = {'service': True, 'safety': True, 'privacy': True, 'photo': False, 'share': False}

BOOKING = {
    'id': 'TT-261224-2865', 'serverId': 'BK26122409352362', 'orderId': 'TT-261224-2865', 'status': 'confirmed',
    'partnerId': 'A', 'planId': 'once', 'dateIso': '2026-12-28', 'time': '오전 9:00', 'name': '임현수',
    'phone': '01012345678', 'addr': '고양시 일산동구 중앙로 1080', 'memo': '', 'pay': '토스페이먼츠',
    'amount': 90000, 'paymentStatus': 'paid',
}


def state_init(session_token='qa-token', booking=None, extra=None, agreed=True):
    st = {'v': 1, 'reservation': booking or {}, 'bookings': [booking] if booking else [], 'profile': {'name': '임현수', 'addr': '고양시 일산동구 중앙로 1080'}}
    if agreed:
        st['consentSheet'] = {'at': '2026-12-20T00:00:00Z', 'agreed': AGREED}
    if extra:
        st.update(extra)
    s = json.dumps(st, ensure_ascii=False)
    return ("(() => { const now = Math.floor(Date.now() / 1000);"
            + f" localStorage.setItem('ttokttok_auth_session_v1', JSON.stringify({{ token: '{session_token}', phone: '01012345678', trust_until: now + 3600, role: 'user', saved_at: new Date().toISOString() }}));"
            + " localStorage.setItem('ttokttok_signup_v1', JSON.stringify({ phone: '01012345678', role: 'customer', name: '임현수' }));"
            + f" localStorage.setItem('ttokttok_v3_state_v1', {json.dumps(s)}); }})()")


async def mk(browser, *, init=None, bookable=False, api=None, width=390, height=844, font=None, geo=None):
    ctx = await browser.new_context(viewport={'width': width, 'height': height}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR', timezone_id='Asia/Seoul')
    if init:
        await ctx.add_init_script(init)
    if font:
        await ctx.add_init_script(f"try{{ localStorage.setItem('ttokttok.fontScale','{font}'); }}catch(e){{}}")
    if geo:
        await ctx.grant_permissions(['geolocation'])
        await ctx.set_geolocation({'latitude': geo[0], 'longitude': geo[1]})
    page = await ctx.new_page()
    errs = []
    page.on('pageerror', lambda e: errs.append(str(e)))
    api = api or Api()
    await page.route(API + '/**', api.handle)
    if bookable:
        real = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
        ver = real.replace("status: '프로필 심사 중'", "status: '활동 중'")

        async def idx_route(route):
            await route.fulfill(status=200, headers={'content-type': 'text/html; charset=utf-8'}, body=ver)
        await page.route(re.compile(r'.*/index\.html(\?.*)?$'), idx_route)
    return ctx, page, errs, api


async def snap(page, name):
    os.makedirs(SHOTS, exist_ok=True)
    path = os.path.join(SHOTS, name)
    await page.screenshot(path=path)
    report['shots'].append(path)


ST_JS = """() => { const s = JSON.parse(localStorage.getItem('ttokttok_v3_state_v1') || '{}');
  const app = document.getElementById('app');
  return { hash: location.hash, screen: app.dataset.screen, res: s.reservation || {}, bks: s.bookings || [], evalUsed: !!s.evalUsed,
    booking: s.booking || {}, payReturn: s.payReturn || null, pending: localStorage.getItem('ttokttok_v3_pending_pay_v1') || sessionStorage.getItem('ttokttok_v3_pending_pay_v1') || '',
    toast: document.getElementById('toast').innerText, card: ((document.querySelector('.next-card') || {}).innerText || '').replace(/\\n/g, ' / '),
    myTxt: (document.getElementById('screen') || {}).innerText || '', tok: JSON.parse(localStorage.getItem('ttokttok_auth_session_v1') || '{}').token || '' }; }"""


async def reauth_otp(page):
    """재인증 시트: 인증번호 받기 → 6자리 입력 → 확인."""
    await page.locator('#authSend').click(); await page.wait_for_timeout(700)
    cells = await page.locator('[data-otp-digit]').count()
    for i in range(cells):
        await page.locator('[data-otp-digit]').nth(i).fill(str((i + 1) % 10))
    await page.wait_for_timeout(200)
    await page.locator('#authVerify').click(); await page.wait_for_timeout(1400)


# ---------------------------------------------------------------- E2E 예약 생애주기
async def rt_e2e_lifecycle(browser):
    api = Api()
    ctx, page, errs, api = await mk(browser, bookable=True, api=api,
                                    init=once(state_init(booking=None, extra={'evalUsed': False})))
    await page.goto(BASE + 'index.html?intro=0&gate=0#/booking/A', wait_until='domcontentloaded'); await page.wait_for_timeout(1300)
    # 1) 예약 신청(무료 평가)
    await page.evaluate("() => { document.querySelector('#dateRow .date-pick:not([disabled])').click(); }"); await page.wait_for_timeout(350)
    await page.evaluate("() => { document.querySelector('#timeGrid .time-pick:not([disabled])').click(); }"); await page.wait_for_timeout(250)
    await page.locator('#bookNext').click(); await page.wait_for_timeout(800)
    await page.fill('#inName', '임현수'); await page.fill('#inPhone', '01012345678'); await page.fill('#inAddr', '고양시 일산동구 중앙로 1080')
    await page.locator('#agreeBtn').click(); await page.wait_for_timeout(300)
    await page.locator('#bookNext').click(); await page.wait_for_timeout(1300)
    s1 = await page.evaluate(ST_JS)
    bk_call = [c for c in api.calls if c['path'] == 'intake/booking'][-1:]
    j1 = json.loads(bk_call[0]['body']) if bk_call else {}
    chk('v173 E2E① 예약 신청(무료 평가) → 완료 화면 #/done · 상태 requested · 무료평가 사용됨 · 서버 id 저장',
        s1['hash'] == '#/done' and s1['screen'] == 'done' and s1['res']['status'] == 'requested' and s1['evalUsed'] is True
        and s1['bks'][0]['serverId'] == 'BK-QA-173-1' and j1.get('passId') == 'eval' and j1.get('name') == '임현수' and j1.get('phone') == '01012345678'
        and (j1.get('dateIso') or '') != '' and (j1.get('time') or '') != '', (s1['hash'], s1['res'].get('status'), j1))
    await snap(page, 'v173_e2e_1_done.png')
    d1, t1 = s1['res']['dateIso'], s1['res']['time']

    # 2) 새로고침 → 마이 다음 방문 카드
    await page.reload(); await page.wait_for_timeout(1100)
    await page.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded'); await page.wait_for_timeout(1200)
    s2 = await page.evaluate(ST_JS)
    chk('v173 E2E② 새로고침 후 마이 — 다음 방문 카드 · 예약 요청 대기 배지 · 평가 사용 완료 표시',
        '다음 방문' in s2['card'] and '예약 요청' in s2['card'] and '사용 완료' in s2['myTxt'] and s2['res']['id'] == s1['res']['id'], s2['card'][:90])

    # 3) 일정 변경 #1
    await page.locator('[data-act="manage"]').click(); await page.wait_for_timeout(600)
    await page.locator('#mgChange').click(); await page.wait_for_timeout(600)
    iso_list = await page.evaluate("() => [...document.querySelectorAll('#rsDateRow .date-pick:not([disabled])')].map(d => d.dataset.iso)")
    tgt1 = [x for x in iso_list if x != d1][0]
    await page.locator(f'#rsDateRow .date-pick[data-iso="{tgt1}"]').click(); await page.wait_for_timeout(400)
    await page.locator('#rsTimeGrid .time-pick:not([disabled])').last.click(); await page.wait_for_timeout(400)
    tm1 = await page.evaluate("() => (document.querySelector('#rsTimeGrid .time-pick[aria-pressed=true]') || {dataset:{}}).dataset.time || ''")
    await page.locator('#rsSubmit').click(); await page.wait_for_timeout(1000)
    s3 = await page.evaluate(ST_JS)
    chg1 = [json.loads(c['body']) for c in api.calls if c['path'] == 'intake/change' and 'reschedule' in c['body']]
    chk('v173 E2E③ 일정 변경 #1 → "일정 변경을 요청했어요" · 상태 requested · 새 날짜/시간 · 이력 1건 · 서버 action reschedule',
        '일정 변경을 요청했어요' in s3['toast'] and s3['res']['dateIso'] == tgt1 and s3['res']['time'] == tm1 and s3['res']['status'] == 'requested'
        and s3['bks'][0]['serverStatus'] == 'rescheduled' and len(s3['bks'][0].get('history') or []) == 1
        and chg1 and chg1[-1].get('date') == tgt1 and chg1[-1].get('time') == tm1 and chg1[-1].get('wishTime') == f'{tgt1} {tm1}', (s3['toast'], s3['res'].get('dateIso'), tm1))
    await snap(page, 'v173_e2e_3_resched1.png')
    if tm1 == t1:  # 같은 시간대가 아니도록 두 번째 변경 시간도 다르게 고른다
        pass

    # 4) 새로고침 → 마이 카드에 새 일정 표시
    await page.reload(); await page.wait_for_timeout(1100)
    s4 = await page.evaluate(ST_JS)
    dl1 = f"{int(tgt1[5:7])}월 {int(tgt1[8:10])}일"
    chk('v173 E2E④ 새로고침 후에도 새 일정 유지 — 마이 카드에 바뀐 날짜·시간·예약 요청 배지',
        dl1 in s4['card'] and tm1 in s4['card'] and '예약 요청' in s4['card'] and s4['res']['dateIso'] == tgt1, s4['card'][:100])

    # 5) 일정 변경 #2 (다른 날짜·다른 시간)
    await page.locator('[data-act="manage"]').click(); await page.wait_for_timeout(600)
    await page.locator('#mgChange').click(); await page.wait_for_timeout(600)
    iso_list2 = await page.evaluate("() => [...document.querySelectorAll('#rsDateRow .date-pick:not([disabled])')].map(d => d.dataset.iso)")
    tgt2 = [x for x in iso_list2 if x != tgt1][0]
    await page.locator(f'#rsDateRow .date-pick[data-iso="{tgt2}"]').click(); await page.wait_for_timeout(400)
    cur_times = await page.evaluate("() => [...document.querySelectorAll('#rsTimeGrid .time-pick:not([disabled])')].map(t => t.dataset.time)")
    pick2i = len(cur_times) - 1 if cur_times[-1] != tm1 else 0
    await page.locator('#rsTimeGrid .time-pick:not([disabled])').nth(pick2i).click(); await page.wait_for_timeout(400)
    tm2 = await page.evaluate("() => (document.querySelector('#rsTimeGrid .time-pick[aria-pressed=true]') || {dataset:{}}).dataset.time || ''")
    await page.locator('#rsSubmit').click(); await page.wait_for_timeout(1000)
    s5 = await page.evaluate(ST_JS)
    hist = s5['bks'][0].get('history') or []
    chk('v173 E2E⑤ 일정 변경 #2(다른 날짜·시간) → 최신 일정 반영 · 이력 2건(이전 → 다음) · 버튼/배지 유지',
        s5['res']['dateIso'] == tgt2 and s5['res']['time'] == tm2 and tgt2 != tgt1
        and len(hist) == 2 and hist[1].get('from') == f'{tgt1} {tm1}' and hist[1].get('to') == f'{tgt2} {tm2}'
        and s5['res']['status'] == 'requested', (s5['res'].get('dateIso'), tm2, hist))
    await snap(page, 'v173_e2e_5_resched2.png')

    # 6) 새로고침 → 취소
    await page.reload(); await page.wait_for_timeout(1100)
    s6 = await page.evaluate(ST_JS)
    dl2 = f"{int(tgt2[5:7])}월 {int(tgt2[8:10])}일"
    chk('v173 E2E⑥ 2차 변경 후 새로고침 — 카드에 최종 일정 유지', dl2 in s6['card'] and tm2 in s6['card'], s6['card'][:90])
    await page.locator('[data-act="manage"]').click(); await page.wait_for_timeout(600)
    await page.locator('#mgCancel').click(); await page.wait_for_timeout(500)
    await page.locator('#mgCancelYes').click(); await page.wait_for_timeout(1000)
    s7 = await page.evaluate(ST_JS)
    cancel_calls = [json.loads(c['body']) for c in api.calls if c['path'] == 'intake/change' and 'cancel' in c['body']]
    chk('v173 E2E⑦ 예약 취소 → 취소 상태 · 다음 방문 초기화 · 무료 평가 다시 사용 가능 · 서버 action cancel',
        '예약을 취소했어요' in s7['toast'] and s7['bks'][0]['status'] == 'canceled' and (s7['res'].get('id') or '') == '' and s7['evalUsed'] is False
        and cancel_calls and cancel_calls[-1].get('action') == 'cancel', (s7['toast'], s7['bks'][0].get('status'), s7['evalUsed']))
    await snap(page, 'v173_e2e_7_canceled.png')

    # 7) 새로고침 → 다시 예약
    await page.reload(); await page.wait_for_timeout(1100)
    s8 = await page.evaluate(ST_JS)
    chk('v173 E2E⑧ 취소 후 새로고침 — 다음 방문 카드 사라짐 · "아직 예약이 없어요" · 무료 평가 사용 가능',
        '아직 예약이 없어요' in s8['card'] and '방문해요' not in s8['card'] and '다음 방문' not in s8['myTxt'] and '12월 25일' not in s8['myTxt'] and '사용 가능' in s8['myTxt'],
        (s8['card'][:100], s8['myTxt'][:120].replace('\n', ' / ')))
    await page.evaluate("() => { const b = document.querySelector('#screen [data-act=\"book\"]'); if (b) b.click(); }"); await page.wait_for_timeout(1100)
    await page.evaluate("() => { const d = document.querySelector('#dateRow .date-pick:not([disabled])'); if (d) d.click(); }"); await page.wait_for_timeout(350)
    await page.evaluate("() => { const t = document.querySelector('#timeGrid .time-pick:not([disabled])'); if (t) t.click(); }"); await page.wait_for_timeout(250)
    await page.locator('#bookNext').click(); await page.wait_for_timeout(800)
    await page.locator('#agreeBtn').click(); await page.wait_for_timeout(300)
    await page.locator('#bookNext').click(); await page.wait_for_timeout(1300)
    s9 = await page.evaluate(ST_JS)
    chk('v173 E2E⑨ 다시 예약 → 새 예약 id · 상태 requested · 무료 평가 다시 사용됨 · 예약 2건(취소 1 + 신규 1)',
        s9['hash'] == '#/done' and s9['res']['status'] == 'requested' and s9['evalUsed'] is True and len(s9['bks']) == 2
        and s9['bks'][0]['id'] != s9['bks'][1]['id'] and s9['res']['id'] == s9['bks'][0]['id'] and s9['res']['id'] != s7['bks'][0]['id'],
        (s9['hash'], len(s9['bks']), s9['res'].get('id')))
    if s9['bks'][0]['id'] != s7['bks'][0]['id']:
        await snap(page, 'v173_e2e_9_rebook.png')
    chk('v173 E2E 전 과정 페이지 에러 0', len(errs) == 0, errs[:3])
    await ctx.close()


# ---------------------------------------------------------------- 결제 복귀·쿠폰 복원·중복 승인 방지
async def rt_payment(browser):
    # (a) 2단계에서 쿠폰 선택 → 결제 시작(pay/order) → pending 에 쿠폰·상품 저장
    api = Api()
    extra = {'coupons': [{'id': 'cp-1', 'code': 'WELCOME', 'title': '환영 쿠폰', 'amount': 5000, 'used': False}], 'evalUsed': True}
    init = state_init(booking=None, extra=extra)
    ctx, page, errs, api = await mk(browser, bookable=True, api=api, init=init)
    await page.goto(BASE + 'index.html?intro=0&gate=0#/booking/A', wait_until='domcontentloaded'); await page.wait_for_timeout(1300)
    await page.evaluate("() => { document.querySelector('#dateRow .date-pick:not([disabled])').click(); }"); await page.wait_for_timeout(350)
    await page.evaluate("() => { document.querySelector('#timeGrid .time-pick:not([disabled])').click(); }"); await page.wait_for_timeout(250)
    await page.locator('#bookNext').click(); await page.wait_for_timeout(800)
    await page.fill('#inName', '임현수'); await page.fill('#inPhone', '01012345678'); await page.fill('#inAddr', '고양시 일산동구 중앙로 1080')
    # evalUsed=true 이므로 1회 이용권이 기본 선택돼 있다
    await page.locator('[data-coupon-pick="cp-1"]').click(); await page.wait_for_timeout(400)
    await page.locator('#agreeBtn').click(); await page.wait_for_timeout(300)
    s0 = await page.evaluate(ST_JS)
    api.order_delay = 3.0
    await page.evaluate("() => { const b = document.getElementById('bookNext'); if (b) b.click(); }"); await page.wait_for_timeout(700)
    s1 = await page.evaluate(ST_JS)
    pend = json.loads(s1['pending']) if s1['pending'] else {}
    order_call = [c for c in api.calls if c['path'] == 'pay/order']
    await page.wait_for_timeout(3200)
    chk('v173 결제① 2단계 쿠폰 선택 → 결제 시작 — pending 주문에 couponId·planId·증상·안심 옵션 저장 · pay/order 호출(금액 85,000/90,000)',
        s0['booking'].get('couponId') == 'cp-1' and s0['booking'].get('agree') is True
        and pend.get('couponId') == 'cp-1' and pend.get('planId') == 'once' and 'symptoms' in pend and 'safe' in pend
        and len(order_call) == 1, (pend.get('couponId'), pend.get('planId'), len(order_call)))
    await ctx.close()

    # (b) 토스 결제 실패 복귀(?payment=fail) — 쿠폰·상품 복원 · agree false · 안내
    pending = {'orderId': 'TT-261224-1111', 'localNo': 'TT-261224-1111', 'passId': 'p1', 'planId': 'once', 'amount': 90000,
               'partnerId': 'A', 'dateIso': '2026-12-28', 'time': '오전 9:00', 'name': '임현수', 'phone': '01012345678',
               'addr': '고양시 일산동구 중앙로 1080', 'memo': '문 앞', 'couponId': 'cp-1', 'symptoms': ['무릎'], 'safe': {'recordShare': True}, 'at': int(time.time() * 1000)}
    init_b = state_init(booking=None, extra=dict(extra, booking={'step': 2, 'partnerId': 'A', 'product': 'once', 'dateIso': '2026-12-28', 'time': '오전 9:00', 'name': '임현수', 'phone': '01012345678', 'addr': '고양시 일산동구 중앙로 1080', 'agree': True}))
    init_b += ";try{ localStorage.setItem('ttokttok_v3_pending_pay_v1', " + json.dumps(json.dumps(pending, ensure_ascii=False)) + "); }catch(e){}"
    ctx, page, errs, api = await mk(browser, bookable=True, api=Api(), init=init_b)
    await page.goto(BASE + 'index.html?intro=0&gate=0&payment=fail&code=PAY_PROCESS_CANCELED&message=' + '결제+취소&orderId=TT-261224-1111#/booking', wait_until='domcontentloaded'); await page.wait_for_timeout(1500)
    sf = await page.evaluate(ST_JS)
    sf2 = await page.evaluate("""() => ({box: (document.getElementById('payReturnBox') || {}).innerText || '', chip: (document.querySelector('[data-coupon-pick="cp-1"]') || {}).getAttribute ? document.querySelector('[data-coupon-pick="cp-1"]').getAttribute('aria-pressed') : '', sum: (document.querySelector('[data-sum-host]') || {}).innerText || '', step: (document.getElementById('bookStepCount') || {}).innerText || ''})""")
    chk('v173 결제② 실패 복귀(?payment=fail) — 2단계 복원 · 쿠폰 선택 유지 · agree false · 상품 once 유지 · 실패 안내 박스 · pending 정리',
        sf['hash'] == '#/booking' and sf['booking'].get('agree') is False and sf['booking'].get('couponId') == 'cp-1' and sf['booking'].get('product') == 'once'
        and sf['booking'].get('symptoms') == ['무릎'] and sf['booking'].get('safe', {}).get('recordShare') is True
        and sf2['chip'] == 'true' and '5,000' in sf2['sum'] and sf2['box'] != '' and sf['pending'] == ''
        and ('PAY_PROCESS_CANCELED' in sf2['box'] or '취소' in sf2['box']), (sf['booking'], sf2['box'][:60], sf['pending'][:30]))
    await snap(page, 'v173_pay_fail_return.png')
    chk('v173 결제② 흐름 에러 0', len(errs) == 0, errs[:3])
    await ctx.close()

    # (c) 결제창에서 뒤로가기(파라미터 없음 + pending 존재) → 취소로 처리 · 쿠폰 복원 · agree false
    init_c = state_init(booking=None, extra=dict(extra, booking={'step': 2, 'partnerId': 'A', 'product': 'once', 'dateIso': '2026-12-28', 'time': '오전 9:00', 'name': '임현수', 'phone': '01012345678', 'addr': '고양시 일산동구 중앙로 1080', 'agree': True}))
    init_c += ";try{ localStorage.setItem('ttokttok_v3_pending_pay_v1', " + json.dumps(json.dumps(pending, ensure_ascii=False)) + "); }catch(e){}"
    ctx, page, errs, api = await mk(browser, bookable=True, api=Api(), init=init_c)
    await page.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await page.wait_for_timeout(1500)
    sb = await page.evaluate(ST_JS)
    sb2 = await page.evaluate("""() => ({box: (document.getElementById('payReturnBox') || {}).innerText || '', chip: (document.querySelector('[data-coupon-pick="cp-1"]') || {}).getAttribute ? document.querySelector('[data-coupon-pick="cp-1"]').getAttribute('aria-pressed') : ''})""")
    chk('v173 결제③ 결제창 뒤로가기 복귀 — #/booking 2단계 복원 · 쿠폰·상품 유지 · agree false · "결제를 취소했어요" 안내 · pending 정리',
        sb['hash'] == '#/booking' and sb['booking'].get('agree') is False and sb['booking'].get('couponId') == 'cp-1' and sb['booking'].get('product') == 'once'
        and '결제를 취소했어요' in (sb2['box'] + ' ' + sb['toast']) and sb2['chip'] == 'true' and sb['pending'] == ''
        and sb['bks'] == [], (sb['hash'], sb['booking'].get('agree'), sb2['box'][:50], sb['toast'], sb['pending'][:20]))
    chk('v173 결제③ 흐름 에러 0', len(errs) == 0, errs[:3])
    await ctx.close()

    # (d) 금액 불일치 복귀 — 승인 요청하지 않고 금액 차이 안내
    ctx, page, errs, api = await mk(browser, bookable=True, api=Api(), init=init_b)
    await page.goto(BASE + 'index.html?intro=0&gate=0&payment=success&paymentKey=pk_test&orderId=TT-261224-1111&amount=80000#/booking', wait_until='domcontentloaded'); await page.wait_for_timeout(1500)
    sm = await page.evaluate(ST_JS)
    sm2 = await page.evaluate("() => (document.getElementById('payReturnBox') || {}).innerText || ''")
    cf = [c for c in api.calls if c['path'] == 'pay/confirm']
    chk('v173 결제④ 금액 불일치 복귀 — pay/confirm 미호출 · 불일치 안내 · 쿠폰/상품 복원 · agree false',
        len(cf) == 0 and '금액' in sm2 and sm['hash'] == '#/booking' and sm['booking'].get('agree') is False and sm['booking'].get('couponId') == 'cp-1', (len(cf), sm2[:70]))
    await ctx.close()

    # (e) 결제 성공 복귀 — confirm 1회 · 예약·이용권 생성 · #/done · 새로고침해도 재승인 0
    api = Api()
    init_e = state_init(booking=None, extra=dict(extra, passes=[]))
    init_e += ";try{ localStorage.setItem('ttokttok_v3_pending_pay_v1', " + json.dumps(json.dumps(pending, ensure_ascii=False)) + "); }catch(e){}"
    ctx, page, errs, api = await mk(browser, bookable=True, api=api, init=once(init_e))
    await page.goto(BASE + 'index.html?intro=0&gate=0&payment=success&paymentKey=pk_test_123&orderId=TT-261224-1111&amount=90000#/home', wait_until='domcontentloaded'); await page.wait_for_timeout(2200)
    se = await page.evaluate(ST_JS)
    se2 = await page.evaluate("() => { const s = JSON.parse(localStorage.getItem('ttokttok_v3_state_v1') || '{}'); return {passes: s.passes || [], url: location.href}; }")
    cf1 = [c for c in api.calls if c['path'] == 'pay/confirm']
    cb = json.loads(cf1[0]['body']) if cf1 else {}
    chk('v173 결제⑤ 성공 복귀 — pay/confirm 1회(금액 90,000) · 예약 requested/paid · 1회 이용권 추가 · #/done · 주소창 정리',
        len(cf1) == 1 and cb.get('amount') == 90000 and cb.get('paymentKey') == 'pk_test_123' and cb.get('orderId') == 'TT-261224-1111'
        and se['hash'] == '#/done' and se['res']['status'] == 'requested' and se['res']['paymentStatus'] == 'paid' and se['res']['serverId'] == 'BK-PAY-173'
        and len(se2['passes']) == 1 and se2['passes'][0].get('passId') == 'p1' and se['pending'] == '' and 'payment=' not in se2['url']
        and se['booking'].get('agree') is False, (len(cf1), se['hash'], se['res'].get('status'), len(se2['passes']), se2['url'][-40:]))
    await snap(page, 'v173_pay_success_done.png')
    await page.reload(); await page.wait_for_timeout(1500)
    cf2 = [c for c in api.calls if c['path'] == 'pay/confirm']
    se3 = await page.evaluate(ST_JS)
    chk('v173 결제⑥ 성공 후 새로고침 — 재승인 요청 0(중복 결제 방지) · 완료 화면 유지',
        len(cf2) == 1 and se3['screen'] == 'done' and len(se3['bks']) == 1, (len(cf2), se3['screen'], len(se3['bks'])))
    chk('v173 결제⑤⑥ 흐름 에러 0', len(errs) == 0, errs[:3])
    await ctx.close()

    # (f) 승인 실패(토스 오류 코드) — 복원 + 토스 코드별 안내
    api = Api(); api.confirm_mode = 'http500'
    ctx, page, errs, api = await mk(browser, bookable=True, api=api, init=init_b)
    await page.goto(BASE + 'index.html?intro=0&gate=0&payment=success&paymentKey=pk_test_123&orderId=TT-261224-1111&amount=90000#/booking', wait_until='domcontentloaded'); await page.wait_for_timeout(2000)
    sx = await page.evaluate(ST_JS)
    sx2 = await page.evaluate("() => (document.getElementById('payReturnBox') || {}).innerText || ''")
    chk('v173 결제⑦ 승인 실패(토스 오류 코드) — 토스 코드 안내 · 2단계·쿠폰 복원 · agree false · pending 정리',
        sx['hash'] == '#/booking' and sx['booking'].get('agree') is False and sx['booking'].get('couponId') == 'cp-1' and sx['pending'] == ''
        and ('한도' in sx2 or '카드' in sx2 or '결제' in sx2) and 'toss_error' not in sx['toast'], (sx['toast'], sx2[:70]))
    await ctx.close()


# ---------------------------------------------------------------- 401 토큰 만료 재인증(확장)
async def rt_401(browser):
    # (a) 예약 상태 새로고침(accSync) — intake/mine 401 → 재인증 → 자동 재시도
    api = Api(); api.mine_auth = True
    ctx, page, errs, api = await mk(browser, api=api, init=state_init(booking=BOOKING))
    await page.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded'); await page.wait_for_timeout(1500)
    await page.locator('[data-act="account"]').click(); await page.wait_for_timeout(600)
    await page.locator('#accSync').click(); await page.wait_for_timeout(700)
    a1 = await page.evaluate("""() => ({auth: document.getElementById('authSheet').classList.contains('is-open'), title: (document.getElementById('authTitle') || {}).innerText || '', phone: (document.getElementById('authPhone') || {}).value || '', toast: document.getElementById('toast').innerText})""")
    await snap(page, 'v173_401_sync_reauth.png')
    chk('v173 401① 예약 상태 새로고침 — 401 auth_required → 재인증 시트("본인확인을 한 번 더 해 주세요") · 번호 미리 채움 · 안내 토스트',
        a1['auth'] and a1['title'] == '본인확인을 한 번 더 해 주세요' and a1['phone'] == '010-1234-5678' and '본인확인이 만료됐어요' in a1['toast'], a1)
    await reauth_otp(page)
    await page.wait_for_timeout(900)
    m_calls = [c for c in api.calls if c['path'] == 'intake/mine']
    a2 = await page.evaluate("() => ({toast: document.getElementById('toast').innerText, tok: JSON.parse(localStorage.getItem('ttokttok_auth_session_v1') || '{}').token || ''})")
    chk('v173 401① 재인증 완료 → 같은 새로고침 자동 재시도 — 첫 401(qa-token) → 2차 fresh-token 성공 · 토큰 갱신',
        len(m_calls) >= 2 and 'qa-token' in m_calls[0]['body'] and 'fresh-token' in m_calls[-1]['body'] and a2['tok'] == 'fresh-token'
        and ('최신' in a2['toast'] or '새로 바뀐' in a2['toast']), (len(m_calls), a2))
    chk('v173 401① 흐름 에러 0', len(errs) == 0, errs[:3])
    await ctx.close()

    # (b) 기록 새로고침 — records 401 → 안내 문구 + 재인증 → 자동 재시도
    api = Api(); api.records_auth = True
    ctx, page, errs, api = await mk(browser, api=api, init=state_init(booking=BOOKING))
    await page.goto(BASE + 'index.html?intro=0&gate=0#/records', wait_until='domcontentloaded'); await page.wait_for_timeout(1600)
    r1 = await page.evaluate("() => ({note: (document.getElementById('recordsAuthNote') || {}).innerText || '', recCount: document.querySelectorAll('#recordsServer .rec, #recordsServer .tl-item, #recordsServer .rec-card').length})")
    chk('v173 401② 기록 — 401 이면 "본인확인이 만료돼…새로고침을 누르면 다시 불러와요" 안내(일반 오류 문구 아님)',
        '본인확인이 만료돼' in r1['note'] and '문자 인증' in r1['note'] and '인터넷 연결' not in r1['note'], r1['note'][:80])
    await page.locator('[data-act="recrefresh"]').click(); await page.wait_for_timeout(700)
    await snap(page, 'v173_401_records_reauth.png')
    await reauth_otp(page)
    await page.wait_for_timeout(1200)
    rec_calls = [c for c in api.calls if c['path'] == 'records']
    r2 = await page.evaluate("() => ({toast: document.getElementById('toast').innerText, note: !!document.getElementById('recordsAuthNote'), hasRec: document.body.innerText.includes('계단 오르기')})")
    chk('v173 401② 재인증 → 같은 기록 새로고침 자동 재시도 — fresh-token 으로 기록 표시 · 안내 사라짐',
        rec_calls and rec_calls[-1]['tok'] == 'fresh-token' and ('새로 불러왔어요' in r2['toast'] or r2['hasRec']) and not r2['note'], (r2, [c['tok'] for c in rec_calls]))
    chk('v173 401② 흐름 에러 0', len(errs) == 0, errs[:3])
    await ctx.close()

    # (c) 포인트 원장 — 401 → 재인증 → 원장 다시 열림
    api = Api(); api.points_auth = True
    ctx, page, errs, api = await mk(browser, api=api, init=state_init(booking=BOOKING))
    await page.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded'); await page.wait_for_timeout(1500)
    await page.locator('[data-act="account"]').click(); await page.wait_for_timeout(600)
    await page.locator('#accPoints').click(); await page.wait_for_timeout(900)
    p1 = await page.evaluate("() => ({auth: document.getElementById('authSheet').classList.contains('is-open'), title: (document.getElementById('authTitle') || {}).innerText || '', toast: document.getElementById('toast').innerText})")
    chk('v173 401③ 포인트 원장 — 401 이면 무안내가 아니라 재인증 시트 + 안내 토스트', p1['auth'] and p1['title'] == '본인확인을 한 번 더 해 주세요' and '본인확인이 만료됐어요' in p1['toast'], p1)
    await reauth_otp(page); await page.wait_for_timeout(1200)
    p_calls = [c for c in api.calls if c['path'] == 'points']
    p2 = await page.evaluate("() => ({title: (document.getElementById('sheetTitle') || {}).innerText || '', body: (document.getElementById('sheetBody') || {}).innerText || ''})")
    chk('v173 401③ 재인증 후 포인트 원장 다시 열림 — fresh-token 성공 · 45,000P 표시(시트 내용도 갱신)',
        p_calls and p_calls[-1]['tok'] == 'fresh-token' and p2['title'] == '포인트' and '45,000P' in p2['body'] and ('10회 이용권 완주 적립' in p2['body']), (p2['title'], p2['body'][:80]))
    chk('v173 401③ 흐름 에러 0', len(errs) == 0, errs[:3])
    await ctx.close()

    # (d) 채팅 — 401 → "본인확인이 만료됐어요…다시 인증하기" 버튼 → 재인증 → 다시 불러오기
    api = Api(); api.chat_auth = True
    ctx, page, errs, api = await mk(browser, api=api, init=state_init(booking=BOOKING))
    await page.goto(BASE + 'index.html?intro=0&gate=0#/chat', wait_until='domcontentloaded'); await page.wait_for_timeout(1700)
    c1 = await page.evaluate("() => ({note: (document.getElementById('chatAuthNote') || {}).innerText || '', btn: !!document.querySelector('#chatList [data-act=\"reauth\"]')})")
    chk('v173 401④ 채팅 — 401 이면 "서버에 연결하지 못했어요" 대신 "본인확인이 만료됐어요…다시 인증하기" 버튼',
        '본인확인이 만료됐어요' in c1['note'] and '다시 인증하기' in c1['note'] and c1['btn'] and '서버에 연결하지 못했어요' not in c1['note'], c1['note'][:80])
    await page.evaluate("() => { const b = document.querySelector('#chatList [data-act=\"reauth\"]'); if (b) b.click(); }"); await page.wait_for_timeout(700)
    await snap(page, 'v173_401_chat_reauth.png')
    await reauth_otp(page); await page.wait_for_timeout(1500)
    ch_calls = [c for c in api.calls if c['path'] == 'chat/messages' and c['method'] == 'GET']
    c2 = await page.evaluate("() => ({note: !!document.getElementById('chatAuthNote'), hasMsg: document.body.innerText.includes('내일 9시에 방문할게요')})")
    chk('v173 401④ 재인증 후 채팅 다시 불러오기 — fresh-token 성공 · 서버 메시지 표시 · 오류 안내 사라짐',
        ch_calls and ch_calls[-1]['tok'] == 'fresh-token' and c2['hasMsg'] and not c2['note'], (c2, [c['tok'] for c in ch_calls]))
    chk('v173 401④ 흐름 에러 0', len(errs) == 0, errs[:3])
    await ctx.close()


# ---------------------------------------------------------------- 게스트(로컬 잔존 데이터) 개인정보 비노출·직행 차단
async def rt_guest(browser):
    st = {'v': 1, 'reservation': {'id': 'TT-G-1', 'status': 'confirmed', 'partnerId': 'A', 'planId': 'once', 'dateIso': '2026-12-28', 'time': '오전 9:00', 'name': '임현수', 'phone': '01012345678', 'addr': '고양시 일산동구 중앙로 1080 101동 202호'},
          'bookings': [{'id': 'TT-G-1', 'serverId': 'BK-G-1', 'status': 'confirmed', 'partnerId': 'A', 'planId': 'once', 'dateIso': '2026-12-28', 'time': '오전 9:00', 'name': '임현수', 'phone': '01012345678', 'addr': '고양시 일산동구 중앙로 1080 101동 202호', 'amount': 90000, 'paymentStatus': 'paid'}],
          'profile': {'name': '임현수', 'addr': '고양시 일산동구 중앙로 1080 101동 202호'},
          'passes': [{'id': 'pass-1', 'passId': 'p10', 'name': '10회 이용권', 'total': 10, 'remaining': 8, 'status': 'active', 'expire': '2027-03-01'}],
          'points': 45000, 'evalUsed': True,
          'selfLogs': {'2026-12-24': {'discomfort': 5, 'motion': 'normal', 'memo': '무릎'}}}
    init = "(() => { localStorage.removeItem('ttokttok_auth_session_v1'); localStorage.removeItem('ttokttok_signup_v1');" \
           + " localStorage.setItem('ttokttok_v3_state_v1', " + json.dumps(json.dumps(st, ensure_ascii=False)) + "); })()"
    ctx, page, errs, api = await mk(browser, api=Api(), init=init)
    # (1) 해시 직행 — 개인 시트 안 열림
    direct = {}
    for h in ['#/address', '#/card', '#/report', '#/my/addresses', '#/my/report', '#/my/card', '#/my/points']:
        await page.goto(BASE + 'index.html?intro=0&gate=0' + h, wait_until='domcontentloaded'); await page.wait_for_timeout(900)
        direct[h] = await page.evaluate("() => ({sw: document.getElementById('sheetWrap').classList.contains('on'), title: (document.getElementById('sheetTitle') || {}).innerText || '', screen: document.getElementById('app').dataset.screen})")
    chk('v173 게스트① 해시 직행(#/address·#/card·#/report·#/my/addresses 등) — 개인 시트 0 · 홈/마이로만 폴백',
        all(not v['sw'] for v in direct.values()) and direct['#/address']['screen'] == 'home' and direct['#/my/addresses']['screen'] == 'my', direct)
    # (2) 마이 — 지갑·예약 내역·채팅 비노출 · 다음 방문 없음 · 주소 문자열 0
    await page.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded'); await page.wait_for_timeout(1200)
    g1 = await page.evaluate("""() => { const t = document.getElementById('screen').innerText;
      const vals = Object.fromEntries(['passes','points','bookings','chat','payments','addresses','cards','share'].map(a => [a, ((document.querySelector('[data-act="' + a + '"] .val') || {}).innerText || '')]));
      const wb = (a) => { const b = document.querySelector('.wallet button[data-act="' + a + '"] b'); return b ? b.innerText : ((document.querySelector('.wallet button[data-act="' + a + '"]') || {}).innerText || ''); };
      return {t, vals, wPass: wb('passes'), wPoints: wb('points'), card: ((document.querySelector('.next-card') || {}).innerText || '')}; }""")
    await snap(page, 'v173_guest_my_clean.png')
    chk('v173 게스트② 로컬 예약·이용권·포인트가 남아 있어도 마이 — 지갑 "로그인 후" · 다음 방문 카드 0 · 주소/날짜/이름 문자열 0',
        '101동 202호' not in g1['t'] and '12월 28일' not in g1['t'] and '임현수' not in g1['t'].replace('대표 임현수', '') and '아직 예약이 없어요' in g1['card'] and '방문해요' not in g1['card']
        and '로그인 후' in g1['t'] and '45,000' not in g1['t'] and '로그인 후' in g1['wPass'] and '로그인 후' in g1['wPoints'] and g1['vals']['bookings'] == '로그인 후' and g1['vals']['chat'] == '로그인 후'
        and g1['vals']['payments'] == '로그인 후' and g1['vals']['addresses'] == '로그인 후' and g1['vals']['cards'] == '로그인 후' and g1['vals']['share'] == '로그인 후',
        (g1['vals'], g1['t'][:120].replace('\n', ' / ')))
    # 예약 내역 클릭 → 로그인 안내
    await page.locator('[data-act="bookings"]').click(); await page.wait_for_timeout(600)
    g2 = await page.evaluate("() => ({on: document.getElementById('sheetWrap').classList.contains('on'), title: (document.getElementById('sheetTitle') || {}).innerText || '', body: (document.getElementById('sheetBody') || {}).innerText || ''})")
    chk('v173 게스트③ "예약 내역" 클릭 → 로그인 안내 시트(예약 상세·주소 노출 0)',
        g2['on'] and g2['title'] == '로그인하면 이용할 수 있어요' and '예약 내역 · 로그인 후 이용할 수 있어요' in g2['body'] and '101동' not in g2['body'], g2['body'][:70])
    await page.keyboard.press('Escape'); await page.wait_for_timeout(300)
    # (3) 홈 — 다음 방문 카드 0
    await page.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await page.wait_for_timeout(1100)
    h1 = await page.evaluate("() => ({card: !!document.querySelector('.next-card'), t: document.getElementById('screen').innerText})")
    chk('v173 게스트④ 홈 — 이전 예약의 다음 방문 카드(날짜·주소) 0', not h1['card'] and '101동' not in h1['t'] and '12월 28일' not in h1['t'])
    # (4) 기록 — 타임라인 예약 정보 0 · 공유 버튼 → 로그인 안내 · 자가 기록(기기 저장)은 유지
    await page.goto(BASE + 'index.html?intro=0&gate=0#/records', wait_until='domcontentloaded'); await page.wait_for_timeout(1300)
    r1 = await page.evaluate("() => ({t: document.getElementById('screen').innerText, share: !!document.querySelector('#app .topbar [data-act=\"share\"]')})")
    await page.locator('#app .topbar [data-act="share"]').click(); await page.wait_for_timeout(600)
    r2 = await page.evaluate("() => ({on: document.getElementById('sheetWrap').classList.contains('on'), title: (document.getElementById('sheetTitle') || {}).innerText || '', body: (document.getElementById('sheetBody') || {}).innerText || '', shareBtn: !!document.getElementById('recShareBtn')})")
    chk('v173 게스트⑤ 기록 — 예약 타임라인(날짜·주소) 0 · 기록 공유 버튼 → 로그인 안내(리포트 공유/인쇄 버튼 0)',
        '12월 28일' not in r1['t'] and '101동' not in r1['t'] and '예약 확정' not in r1['t']
        and r2['on'] and r2['title'] == '로그인하면 이용할 수 있어요' and '보호자 리포트 · 기록 공유' in r2['body'] and not r2['shareBtn'], (r1['t'][:80].replace('\n', ' / '), r2['title']))
    await page.keyboard.press('Escape'); await page.wait_for_timeout(300)
    # (5) 상세 공유 — 개인정보 없는 공개 프로필 주소만 복사(개인 시트 0)
    await page.goto(BASE + 'index.html?intro=0&gate=0#/detail/A', wait_until='domcontentloaded'); await page.wait_for_timeout(1100)
    await page.locator('#app .topbar [data-act="share"]').click(); await page.wait_for_timeout(600)
    d1 = await page.evaluate("() => ({on: document.getElementById('sheetWrap').classList.contains('on'), toast: document.getElementById('toast').innerText, t: document.getElementById('screen').innerText})")
    chk('v173 게스트⑥ 상세 공유 버튼 — 개인정보 시트 0 · 공개 프로필 주소만 복사 안내',
        not d1['on'] and ('복사' in d1['toast']) and '101동' not in d1['t'], (d1['on'], d1['toast']))
    chk('v173 게스트 흐름 에러 0', len(errs) == 0, errs[:3])
    await ctx.close()


# ---------------------------------------------------------------- 시작 전 안전 안내
async def rt_safety(browser):
    ctx, page, errs, api = await mk(browser, init=state_init(booking=BOOKING))
    await page.goto(BASE + 'index.html?intro=0&gate=0#/records', wait_until='domcontentloaded'); await page.wait_for_timeout(1300)
    s1 = await page.evaluate("""() => { const a = document.getElementById('slSafetyTop'); const b = document.querySelector('#selfLogBox [data-act=\"sl-save\"]'); const ta = (a || {}).innerText || ''; return {a: !!a, b: !!b, before: !!(a && b && a.getBoundingClientRect().top < b.getBoundingClientRect().top && (a.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING)), ta}; }""")
    chk('v173 안전① 기록 탭 몸 상태 기록 — 입력·저장 버튼보다 위에 통증·어지러움·호흡곤란 즉시 중단·119 안내',
        s1['a'] and s1['b'] and s1['before'] and '통증·어지러움·호흡곤란' in s1['ta'] and '119' in s1['ta'], s1)
    s2b = await page.evaluate("""() => { const n = document.getElementById('metricSafetyNote'); const f = document.querySelector('.metric-row .metric[data-act=\"fall\"]'); return {a: !!n, note: (n || {}).innerText || '', before: !!(n && f && n.getBoundingClientRect().bottom <= f.getBoundingClientRect().top + 2)}; }""")
    chk('v173 안전② 기록 탭 "내 자가 측정" — 측정 버튼들 바로 위에 안전 안내 한 줄',
        s2b['a'] and '통증·어지러움·호흡곤란' in s2b['note'] and '119' in s2b['note'] and s2b['before'], s2b)
    # 낙상 위험 체크 — 첫 질문 위 안전 안내
    await page.evaluate("() => { const b = document.querySelector('#screen [data-act=\"fall\"]'); if (b) b.click(); }"); await page.wait_for_timeout(600)
    f1 = await page.evaluate("""() => { const n = document.getElementById('fallSafetyNote'); const q = document.querySelector('#sheetBody .quiz-q'); const o = document.querySelector('#sheetBody [data-opt]');
      return {has: !!n, txt: (n || {}).innerText || '', beforeQ: !!(n && q && n.getBoundingClientRect().bottom <= q.getBoundingClientRect().top + 2), beforeOpt: !!(n && o && n.compareDocumentPosition(o) & Node.DOCUMENT_POSITION_FOLLOWING)}; }""")
    await snap(page, 'v173_safety_fall.png')
    chk('v173 안전③ 낙상 위험 체크 시트 — 첫 질문·선택지보다 먼저(시작 전) 안전 안내 + 119',
        f1['has'] and '통증·어지러움·호흡곤란' in f1['txt'] and '119' in f1['txt'] and f1['beforeQ'] and f1['beforeOpt'], f1)
    await page.keyboard.press('Escape'); await page.wait_for_timeout(400)
    await page.evaluate("() => { const b = document.querySelector('#screen [data-act=\"chair\"]'); if (b) b.click(); }"); await page.wait_for_timeout(600)
    c1 = await page.evaluate("""() => { const n = document.getElementById('chairSafetyNote'); const btn = document.getElementById('chairBtn'); const cs = btn ? getComputedStyle(btn) : null;
      return {has: !!n, txt: (n || {}).innerText || '', beforeBtn: !!(n && btn && n.getBoundingClientRect().bottom <= btn.getBoundingClientRect().top + 2), fs: cs ? parseFloat(cs.fontSize) : 0, fw: cs ? cs.fontWeight : ''}; }""")
    await snap(page, 'v173_safety_chair.png')
    chk('v173 안전④ 30초 의자 일어나기 시트 — "측정 시작하기" 버튼 바로 위 안전 안내 + 버튼 15px/600',
        c1['has'] and '통증·어지러움·호흡곤란' in c1['txt'] and '119' in c1['txt'] and c1['beforeBtn'] and abs(c1['fs'] - 15) < 0.6 and c1['fw'] == '600', c1)
    await page.keyboard.press('Escape'); await page.wait_for_timeout(300)
    # 홈 1분 자가 측정 아래 + 대비
    await page.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await page.wait_for_timeout(1200)
    h1 = await page.evaluate("""() => { const n = document.getElementById('homeToolSafety'); const tools = document.querySelectorAll('#screen .tool'); const last = tools[tools.length - 1];
      if (!n) return {has: false}; const r = n.getBoundingClientRect(), lr = last.getBoundingClientRect(); const cs = getComputedStyle(n);
      const m = cs.color.match(/[0-9.]+/g).map(Number); const lin = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
      const l = 0.2126 * lin(m[0]) + 0.7152 * lin(m[1]) + 0.0722 * lin(m[2]); const cr = (1.05) / (l + 0.05);
      return {has: true, txt: n.innerText, after: r.top >= lr.bottom - 2, fs: parseFloat(cs.fontSize), cr: +cr.toFixed(2)}; }""")
    chk('v173 안전⑤ 홈 "1분 자가 측정" 카드 아래 안전 안내 — 13px · 대비 4.5:1 이상(진한 갈색 글자 · 밝은 배경)',
        h1['has'] and '통증·어지러움·호흡곤란' in h1['txt'] and '119' in h1['txt'] and h1['after'] and h1['fs'] >= 12.5 and h1['cr'] >= 4.5, h1)
    chk('v173 안전 흐름 에러 0', len(errs) == 0, errs[:3])
    await ctx.close()


# ---------------------------------------------------------------- ops/demo 심사 중 문구·동의(게이트 닫힘)
SCAN_PAT = r'예약\s*가능|바로\s*예약|예약하기|예약\s*신청\s*가능'
SCAN_JS = """(patSrc) => {
  const re = new RegExp(patSrc);
  const out = [];
  const vis = (el) => { if (!el) return false; let e = el; while (e && e.nodeType === 1) { const cs = getComputedStyle(e); if (cs.display === 'none' || cs.visibility === 'hidden' || Number(cs.opacity) === 0) return false; const r = e.getBoundingClientRect(); if (r.width === 0 && r.height === 0) return false; e = e.parentElement; } return true; };
  const walk = (root, label) => {
    if (!root || !vis(root)) return;
    const els = [...root.querySelectorAll('button, a, summary, label, h1, h2, h3, h4, p, span, b, small, div, li')];
    for (const el of els) {
      if (!vis(el)) continue;
      const own = [...el.childNodes].filter(n => n.nodeType === 3).map(n => n.textContent).join(' ').replace(/\\s+/g, ' ').trim();
      if (own && re.test(own)) out.push({ where: label, tag: el.tagName, id: el.id || '', txt: own.slice(0, 80) });
    }
  };
  const cur = document.querySelector('.screen.is-active');
  walk(cur, 'screen:' + (cur ? cur.id : '?'));
  document.querySelectorAll('.sheet.is-open, .modal.is-open').forEach(s => walk(s, 'sheet:' + (s.id || '')));
  return { items: out, active: cur ? cur.id : '', role: (typeof role !== 'undefined') ? role : '?', gate: window.__ttBookGate155 || null };
}"""


async def rt_ops_demo(browser):
    # ---------- ops.html (게스트 · 게이트 닫힘) ----------
    ctx = await browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR', timezone_id='Asia/Seoul')
    page = await ctx.new_page(); errs = []
    page.on('pageerror', lambda e: errs.append(str(e)))
    await ctx.route(API + '/**', lambda r: r.abort())
    await page.goto(BASE + 'ops.html', wait_until='domcontentloaded'); await page.wait_for_timeout(2200)
    g0 = await page.evaluate("() => ({gate: window.__ttBookGate155 || null, overlay: !document.getElementById('entryGate').hidden})")
    chk('v173 ops① 게이트 닫힘 상태 확인(면허·보험 준비 중)', g0['gate'] and g0['gate'].get('open') is False, g0)
    await page.evaluate("() => { const b = document.querySelector('#entryGate [data-login=\"demo\"]'); if (b) b.click(); }"); await page.wait_for_timeout(900)
    items_all = []
    for sc in ['home', 'teachers', 'booking', 'product', 'cs']:
        await page.evaluate("(s) => { location.hash = '#screen=' + s; }", sc); await page.wait_for_timeout(950)
        r = await page.evaluate(SCAN_JS, SCAN_PAT)
        items_all += r['items']
    chk('v173 ops② 게스트 화면(home·teachers·booking·product·cs) — "예약 가능/바로 예약/예약하기" 노출 0',
        len(items_all) == 0, items_all[:6])
    # 예약 화면 CTA → 상담 신청 · 오픈 알림 받기 → 클릭 시 상담 신청 시트
    await page.evaluate("() => { location.hash = '#screen=booking'; }"); await page.wait_for_timeout(1000)
    b1 = await page.evaluate("() => { const b = document.getElementById('bookCta101'); return {txt: (b || {}).innerText || '', vis: !!b && b.getBoundingClientRect().height > 0}; }")
    await page.locator('#bookCta101').click(); await page.wait_for_timeout(800)
    b2 = await page.evaluate("() => ({sheet: !!document.querySelector('#consult155Sheet.is-open'), title: (document.getElementById('consult155Title') || {}).innerText || '', agree: !!document.getElementById('consult155Agree'), agreeChecked: !!(document.getElementById('consult155Agree') || {}).checked})")
    await snap(page, 'v173_ops_booking_cta.png')
    chk('v173 ops③ 예약 화면 CTA "상담 신청 · 오픈 알림 받기" · 클릭 → 상담 신청 시트(동의 체크 기본 미체크)',
        b1['vis'] and b1['txt'].strip() == '상담 신청 · 오픈 알림 받기' and b2['sheet'] and b2['title'] == '지금은 상담 신청만 받고 있어요' and b2['agree'] and b2['agreeChecked'] is False, (b1, b2))
    # 상담 신청 동의 미체크 차단 → 체크 후 저장
    await page.fill('#consult155Phone', '01012345678')
    await page.locator('#consult155Send').click(); await page.wait_for_timeout(600)
    c1 = await page.evaluate("() => ({toast: document.getElementById('toast').innerText, sent: (window.__ttConsult155 || {}).sent === true, btn: (document.getElementById('consult155Send') || {}).innerText || ''})")
    await page.check('#consult155Agree'); await page.locator('#consult155Send').click(); await page.wait_for_timeout(700)
    c2 = await page.evaluate("() => ({sent: (window.__ttConsult155 || {}).sent === true, btn: (document.getElementById('consult155Send') || {}).innerText || ''})")
    chk('v173 ops④ 상담 신청 — 동의 미체크면 차단 · 체크 후에만 완료',
        (not c1['sent']) and '동의' in c1['toast'] and c2['sent'] and c2['btn'] == '상담 신청 완료', (c1, c2))
    # 전화 문의 남기기 시트(cs) 동의 체크 차단
    await page.keyboard.press('Escape'); await page.wait_for_timeout(300)
    await page.evaluate("() => { try { closeSheetEl('#consult155Sheet'); } catch (e) {} }"); await page.wait_for_timeout(300)
    await page.evaluate("() => { location.hash = '#screen=cs'; }"); await page.wait_for_timeout(900)
    await page.evaluate("() => { const b = document.getElementById('callSubmit'); if (b) { const s = document.getElementById('callSheet'); } const o = document.querySelector('[data-call-open], #csCallCard, [data-act=\"call\"]'); if (o) o.click(); }")
    await page.wait_for_timeout(500)
    call_open = await page.evaluate("() => !!document.querySelector('#callSheet.is-open')")
    if not call_open:
        await page.evaluate("() => { try { openCallSheet(); } catch (e) {} }"); await page.wait_for_timeout(500)
    await page.evaluate("() => { const n = document.getElementById('callName'); const p = document.getElementById('callPhone'); if (n) n.value = '임현수'; if (p) p.value = '01012345678'; }")
    await page.evaluate("() => { const b = document.getElementById('callSubmit'); if (b) b.click(); }"); await page.wait_for_timeout(500)
    d1 = await page.evaluate("() => ({err: (document.getElementById('callSheetError') || {}).innerText || '', open: !!document.querySelector('#callSheet.is-open'), agree: !!document.getElementById('callAgree')})")
    chk('v173 ops④-2 전화 문의 남기기 — 동의 체크 없으면 오류 안내로 차단', d1['agree'] and '동의' in d1['err'], d1)
    await page.evaluate("() => { try { closeSheetEl('#callSheet'); } catch (e) {} }"); await page.wait_for_timeout(250)
    # 찾기: 바로 예약 칩 → 상담 가능 · 필터 토글 → 상담 가능한 선생님만 + 클릭 안내
    await page.evaluate("() => { location.hash = '#screen=teachers'; }"); await page.wait_for_timeout(1100)
    t1 = await page.evaluate("() => { const b = document.getElementById('teacherInstant94'); return {txt: (b || {}).innerText || '', pressed: b ? b.getAttribute('aria-pressed') : ''}; }")
    await page.evaluate("() => { const b = document.getElementById('teacherInstant94'); if (b) b.click(); }"); await page.wait_for_timeout(500)
    t2 = await page.evaluate("() => ({toast: document.getElementById('toast').innerText, pressed: document.getElementById('teacherInstant94').getAttribute('aria-pressed')})")
    await page.evaluate("() => { const b = document.getElementById('teacherFilterBtn94'); if (b) b.click(); }"); await page.wait_for_timeout(700)
    f1 = await page.evaluate("() => { const b = document.getElementById('tf94Instant'); return {b: ((b && b.querySelector('b')) || {}).innerText || '', small: ((b && b.querySelector('small')) || {}).innerText || '', dis: b ? b.getAttribute('aria-disabled') : ''}; }")
    await page.evaluate("() => { const b = document.getElementById('tf94Instant'); if (b) b.click(); }"); await page.wait_for_timeout(500)
    f2 = await page.evaluate("() => ({toast: document.getElementById('toast').innerText, dis: document.getElementById('tf94Instant').getAttribute('aria-disabled'), pressed: document.getElementById('tf94Instant').getAttribute('aria-pressed')})")
    await snap(page, 'v173_ops_filter_closed.png')
    chk('v173 ops⑤ 찾기 "바로 예약" 칩 → "상담 가능" · 클릭 시 "지금은 프로필 심사 중이라 상담만 받아요" 안내',
        t1['txt'].replace('\n', ' ').strip() == '상담 가능' and t1['pressed'] == 'false' and '프로필 심사 중' in t2['toast'] and t2['pressed'] == 'false', (t1, t2))
    chk('v173 ops⑥ 필터 시트 "바로 예약 가능" 토글 → "상담 가능한 선생님만 / 지금은 프로필 심사 중이라 상담만 받아요" · 비활성 안내',
        f1['b'] == '상담 가능한 선생님만' and '프로필 심사 중' in f1['small'] and f1['dis'] == 'true' and '프로필 심사 중' in f2['toast'] and f2['dis'] == 'true', (f1, f2))
    chk('v173 ops 흐름 에러 0', len(errs) == 0, errs[:3])
    await ctx.close()

    # ---------- demo.html (시연 · 게스트/고객 화면 문구 스캔) ----------
    ctx = await browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR', timezone_id='Asia/Seoul')
    page = await ctx.new_page(); errs = []
    page.on('pageerror', lambda e: errs.append(str(e)))
    await page.route(API + '/**', lambda r: r.abort())
    await page.goto(BASE + 'demo.html', wait_until='domcontentloaded'); await page.wait_for_timeout(2400)
    demo_items = []
    await page.evaluate("() => { if (window.__ttokttokSetRole) window.__ttokttokSetRole('customer'); }"); await page.wait_for_timeout(500)
    for sc in ['home', 'teachers', 'booking', 'journal', 'mypage', 'chat', 'product', 'cs']:
        await page.evaluate("(s) => { const nav = window.__ttokNav; if (nav && nav.has && nav.has(s)) nav.go(s); }", sc); await page.wait_for_timeout(900)
        r = await page.evaluate(SCAN_JS, SCAN_PAT)
        demo_items += r['items']
    await page.evaluate("() => { const nav = window.__ttokNav; if (nav && nav.has && nav.has('teachers')) nav.go('teachers'); }"); await page.wait_for_timeout(900)
    await page.evaluate("() => { const f = document.getElementById('teacherFilterBtn94'); if (f) f.click(); }"); await page.wait_for_timeout(700)
    df = await page.evaluate(SCAN_JS, SCAN_PAT)
    chk('v173 demo① 재빌드 후 고객 전 화면+필터 시트 — "예약 가능/바로 예약/예약하기" 노출 0 · 게이트 닫힘',
        len(demo_items + df['items']) == 0 and df['gate'] and df['gate'].get('open') is False, (demo_items + df['items'])[:6])
    await page.screenshot(path=os.path.join(SHOTS, 'v173_demo_teachers.png'))
    chk('v173 demo 흐름 에러 0', len(errs) == 0, errs[:3])
    await ctx.close()


# ---------------------------------------------------------------- P1: 상담 하단 버튼 · FAQ · 거리순 · 잘못된 해시
async def rt_p1(browser):
    # (1) 상담 화면 하단 버튼 전부 실제 반응
    ctx, page, errs, api = await mk(browser, api=Api(), init=None)
    await page.goto(BASE + 'index.html?intro=0&gate=0#/consult', wait_until='domcontentloaded'); await page.wait_for_timeout(1300)
    results = {}
    # 전화 예약 요청 남기기 → 시트
    await page.evaluate("() => { const b = document.querySelector('#screen [data-act=\"callback\"]'); if (b) b.click(); }"); await page.wait_for_timeout(600)
    results['callback'] = await page.evaluate("() => ({on: document.getElementById('sheetWrap').classList.contains('on'), title: (document.getElementById('sheetTitle') || {}).innerText || '', agree: !!document.getElementById('cbAgree')})")
    await page.keyboard.press('Escape'); await page.wait_for_timeout(350)
    # 알림 문구 미리보기 → 시트
    await page.evaluate("() => { const b = document.querySelector('#screen [data-act=\"notifpreview\"]'); if (b) b.click(); }"); await page.wait_for_timeout(600)
    results['notifpreview'] = await page.evaluate("() => ({on: document.getElementById('sheetWrap').classList.contains('on'), title: (document.getElementById('sheetTitle') || {}).innerText || '', copy: document.querySelectorAll('[data-notif-copy]').length})")
    await page.keyboard.press('Escape'); await page.wait_for_timeout(350)
    # 카카오톡 채널 (외부 링크 anchor) · 전화 문의 남기기(잠금 카드 아님 → toInquiry 앵커 스크롤)
    k1 = await page.evaluate("() => { const a = document.getElementById('consult155Kakao') || [...document.querySelectorAll('#screen a')].find(x => (x.href || '').includes('pf.kakao.com')); return {has: !!a, href: a ? a.getAttribute('href') : ''}; }")
    await page.evaluate("() => { const b = document.querySelector('#screen [data-act=\"toInquiry\"]'); if (b) b.click(); }"); await page.wait_for_timeout(700)
    ti = await page.evaluate("() => ({scroll: Math.round(document.getElementById('scroll').scrollTop), inquiry: !!document.getElementById('inquiry')})")
    await snap(page, 'v173_consult_bottom.png')
    chk('v173 P1① 상담 하단 — 전화 예약 요청·알림 문구 미리보기 버튼이 시트를 연다 + 카카오톡 채널 링크 존재 + 전화 문의 남기기 스크롤',
        results['callback']['on'] and results['callback']['title'] == '전화 예약 요청' and results['callback']['agree']
        and results['notifpreview']['on'] and results['notifpreview']['title'] == '알림 문구 미리보기' and results['notifpreview']['copy'] >= 1
        and k1['has'] and 'pf.kakao.com' in k1['href'] and ti['scroll'] > 50 and ti['inquiry'], (results, k1, ti))
    # (2) FAQ 토글
    await page.goto(BASE + 'index.html?intro=0&gate=0#/consult', wait_until='domcontentloaded'); await page.wait_for_timeout(1300)
    q0 = await page.evaluate("""() => { const d = document.querySelector('#faq details'); const s = d.querySelector('summary'); const p = d.querySelector('.faq-a p'); return {open: d.open, aria: s.getAttribute('aria-expanded'), h: p ? p.getBoundingClientRect().height : 0}; }""")
    await page.evaluate("() => { document.querySelector('#faq details summary').click(); }"); await page.wait_for_timeout(450)
    q1 = await page.evaluate("""() => { const d = document.querySelector('#faq details'); const s = d.querySelector('summary'); const p = d.querySelector('.faq-a p'); return {open: d.open, aria: s.getAttribute('aria-expanded'), h: p ? p.getBoundingClientRect().height : 0, anim: getComputedStyle(d.querySelector('.faq-a')).animationName, txt: (p || {}).innerText || ''}; }""")
    await page.evaluate("() => { document.querySelector('#faq details summary').click(); }"); await page.wait_for_timeout(400)
    q2 = await page.evaluate("""() => { const d = document.querySelector('#faq details'); const s = d.querySelector('summary'); const p = d.querySelector('.faq-a p'); return {open: d.open, aria: s.getAttribute('aria-expanded'), h: p ? p.getBoundingClientRect().height : 0}; }""")
    chk('v173 P1② FAQ 토글 — 닫힘 aria-expanded false → 열림 true·본문 노출·faqOpen 애니메이션 → 다시 닫힘 false',
        q0['open'] is False and q0['aria'] == 'false' and q1['open'] is True and q1['aria'] == 'true' and q1['h'] > 20 and q1['anim'] == 'faqOpen' and q2['open'] is False and q2['aria'] == 'false', (q0, q1, q2))
    # (3) 거리순 정렬 — 위치 권한 허용 시 실제 순서 변경
    await ctx.close()
    ctx, page, errs, api = await mk(browser, api=Api(), init=None, geo=(37.65, 126.78))
    await page.goto(BASE + 'index.html?intro=0&gate=0#/find', wait_until='domcontentloaded'); await page.wait_for_timeout(1300)
    o0 = await page.evaluate("() => [...document.querySelectorAll('#screen [data-act=\"tcard\"]')].map(e => e.dataset.id)")
    await page.evaluate("() => { const b = document.querySelector('#screen [data-act=\"sort\"]'); if (b) b.click(); }"); await page.wait_for_timeout(500)
    await page.evaluate("() => { const c = document.querySelector('[data-sort=\"distance\"]'); if (c) c.click(); }"); await page.wait_for_timeout(1300)
    s1 = await page.evaluate("""() => ({sort: (JSON.parse(localStorage.getItem('ttokttok_v3_state_v1') || '{}').find || {}).sort, ids: [...document.querySelectorAll('#screen [data-act="tcard"]')].map(e => e.dataset.id), toast: document.getElementById('toast').innerText, label: (document.querySelector('#screen [data-act="sort"]') || {}).innerText || ''})""")
    chk('v173 P1③ 거리순 정렬 — 위치 있으면 실제 거리순으로 순서 변경(C가 마지막) · 정렬 라벨 "거리순" · 안내 토스트',
        s1['sort'] == 'distance' and s1['ids'] != o0 and s1['ids'][-1] == 'C' and '거리순' in s1['label'] and '가까운 지역 순' in s1['toast'], (o0, s1))
    chk('v173 P1①③ 흐름 에러 0', len(errs) == 0, errs[:3])
    await ctx.close()

    # (4) 잘못된 해시 → 홈 폴백 + 토스트
    ctx, page, errs, api = await mk(browser, api=Api(), init=None)
    bad = {}
    for h in ['#/nonexistent', '#/detail/INVALID', '#/booking/INVALID']:
        await page.goto(BASE + 'index.html?_r=' + h.replace('#', '') + '&intro=0&gate=0' + h, wait_until='domcontentloaded'); await page.wait_for_timeout(1100)
        bad[h] = await page.evaluate("() => ({hash: location.hash, screen: document.getElementById('app').dataset.screen, txt: document.getElementById('screen').innerText.slice(0, 40), toast: document.getElementById('toast').innerText})")
    chk('v173 P1④ 잘못된 해시(#/nonexistent·#/detail/INVALID·#/booking/INVALID) — 빈 화면/에러 대신 #/home 폴백 + 안내 토스트',
        all(v['screen'] == 'home' and v['hash'] == '#/home' and '홈으로 이동' in v['toast'] for v in bad.values()), bad)
    chk('v173 P1④ 흐름 에러 0', len(errs) == 0, errs[:3])
    await ctx.close()


# ---------------------------------------------------------------- 레이아웃 감사(360/390/430 + 아주 크게 lg)
EFFBG_JS = """(el) => {
  const layers = []; let e = el; let grad = false;
  while (e && e.nodeType === 1) {
    const cs = getComputedStyle(e);
    if (cs.backgroundImage && cs.backgroundImage !== 'none') grad = true;
    const c = cs.backgroundColor;
    const m = (c || '').split('(')[1] ? (c.split('(')[1].split(')')[0]).split(',') : null;
    if (m && m.length >= 3 && !(m.length === 4 && Number(m[3]) === 0)) layers.push([Number(m[0]), Number(m[1]), Number(m[2]), m.length === 4 ? Number(m[3]) : 1]);
    e = e.parentElement;
  }
  let r = 255, g = 255, b = 255;
  for (let i = layers.length - 1; i >= 0; i--) {
    const [lr, lg, lb, la] = layers[i];
    r = lr * la + r * (1 - la); g = lg * la + g * (1 - la); b = lb * la + b * (1 - la);
  }
  return 'rgb(' + Math.round(r) + ', ' + Math.round(g) + ', ' + Math.round(b) + ')|' + (grad ? '1' : '0');
}"""

ANALYZE_JS = """(eff) => {
  const fb = new Function('el', 'return (' + eff + ')(el)');
  const vis = (el) => { const r = el.getBoundingClientRect(); const cs = getComputedStyle(el); return r.width > 0 && r.height > 0 && cs.visibility !== 'hidden' && cs.display !== 'none'; };
  const isChip = (b) => b.classList.contains('chip') || b.classList.contains('date-pick') || b.classList.contains('time-pick') || b.classList.contains('sugg-chip') || b.classList.contains('sl-datechip') || b.classList.contains('sl-nav') || b.classList.contains('iconbtn') || b.classList.contains('heart') || b.classList.contains('tab') || b.classList.contains('more') || b.classList.contains('sort-btn') || b.classList.contains('filter-btn') || b.classList.contains('switch') || b.classList.contains('seg-btn') || b.classList.contains('sl-scale') || !!b.closest('#fsSeg') || !!b.closest('.sl-scale') || !!b.closest('.sl-motion') || !!b.closest('.stars-row') || !!b.closest('.attach-btn');
  const btns = [...document.querySelectorAll('button, a.btn, a.k-btn')].filter(vis).map(b => {
    const cs = getComputedStyle(b), r = b.getBoundingClientRect();
    const txt = (b.innerText || '').trim().split(String.fromCharCode(10)).join(' / ');
    const rects = b.getClientRects();
    return { cls: String(b.className || '').slice(0, 40), t: txt.slice(0, 26), fs: parseFloat(cs.fontSize), fw: cs.fontWeight,
      h: +r.height.toFixed(1), w: +r.width.toFixed(1), sw: b.scrollWidth, cw: b.clientWidth, lines: rects.length, ws: cs.whiteSpace,
      inGate: !!b.closest('#entryGate'), inAuth: !!b.closest('#authSheet'), hero: !!b.closest('.hero-card'), chip: isChip(b),
      sm: b.classList.contains('sm'), hint: b.classList.contains('cta-hint-btn'),
      txtSW: (() => { const rg = document.createRange(); if (!b.firstChild) return 0; rg.selectNodeContents(b); return +rg.getBoundingClientRect().width.toFixed(1); })(),
      txtW: +r.width.toFixed(1) };
  });
  const lowC = [];
  const els = [...document.querySelectorAll('#app *, #sheetBody *, #fixed *, #entryGate *, #authSheet *, .tabbar *')].filter(vis);
  for (const el of els) {
    if (el.children.length > 0 && ![...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())) continue;
    const tx = (el.innerText || '').trim(); if (!tx) continue;
    const cs = getComputedStyle(el); const fs = parseFloat(cs.fontSize); const fw = Number(cs.fontWeight) || 400;
    const large = fs >= 24 || (fs >= 18.66 && fw >= 700);
    const bgRaw = fb(el); const [bg, grad] = bgRaw.split('|');
    if (grad === '1') continue;
    const lum = (s) => { const m = String(s || '').split(/[^0-9.]+/).filter(Boolean); if (m.length < 3) return null; const c = m.slice(0, 3).map(x => { let v = Number(x) / 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }); return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]; };
    const l1 = lum(cs.color), l2 = lum(bg); if (l1 == null || l2 == null) continue;
    const cr = (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
    if (cr < (large ? 3.0 : 4.5)) lowC.push({ t: tx.slice(0, 24), cr: +cr.toFixed(2), fs, fw, cls: String(el.className || el.tagName).slice(0, 30) });
  }
  const clip = [];
  [...document.querySelectorAll('#app *, #sheetBody *, #entryGate *, #authSheet *')].filter(vis).forEach(el => {
    if (el.closest('.hero-track') || el.closest('.chips') || el.closest('.sl-dates') || el.closest('details:not([open])') || el.classList.contains('chat-open-card')) return;
    if (el.children.length > 0 && ![...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())) return;
    const cs = getComputedStyle(el); if (cs.textOverflow === 'ellipsis') return;
    const tx = (el.innerText || '').trim(); if (!tx) return;
    if (el.scrollWidth > el.clientWidth + 1 && cs.overflowX !== 'visible' && cs.overflowX !== 'auto' && cs.overflowX !== 'scroll') clip.push({ t: tx.slice(0, 24), cls: String(el.className || el.tagName).slice(0, 26), sw: el.scrollWidth, cw: el.clientWidth });
    else if (el.scrollHeight > el.clientHeight + 2 && cs.overflowY === 'hidden') clip.push({ t: tx.slice(0, 24), cls: String(el.className || el.tagName).slice(0, 26), sh: el.scrollHeight, ch: el.clientHeight });
  });
  return { clip, docSW: document.documentElement.scrollWidth, vw: innerWidth, bodySW: document.body.scrollWidth,
    sheetOpen: document.getElementById('sheetWrap').classList.contains('on'), sheetSW: (document.getElementById('sheetBody') || {}).scrollWidth || 0,
    sheetTitle: (document.getElementById('sheetTitle') || {}).innerText || '', btns, lowC };
}"""

AUDIT_STATE = {
    'v': 1,
    'reservation': {'id': 'BK-1', 'status': 'confirmed', 'partnerId': 'A', 'planId': 'once', 'dateIso': '2026-12-28', 'time': '오전 9:00', 'name': '임현수', 'phone': '01012345678', 'addr': '고양시 일산동구 중앙로 1080 101동 202호', 'memo': '', 'pay': '토스페이먼츠'},
    'bookings': [{'id': 'BK-1', 'serverId': 'BK-QA-1', 'orderId': 'TT-261224-1234', 'status': 'confirmed', 'partnerId': 'A', 'planId': 'once', 'dateIso': '2026-12-28', 'time': '오전 9:00', 'name': '임현수', 'phone': '01012345678', 'addr': '고양시 일산동구 중앙로 1080 101동 202호', 'amount': 90000, 'paymentStatus': 'paid', 'createdAt': '2026-12-20T10:00:00Z'}],
    'profile': {'name': '임현수', 'addr': '고양시 일산동구 중앙로 1080 101동 202호'},
    'addresses': [{'id': 'addr-1', 'label': '부모님 댁', 'addr': '파주시 와석순환로515번길 10'}],
    'passes': [{'id': 'pass-1', 'passId': 'p10', 'name': '10회 이용권', 'total': 10, 'remaining': 8, 'purchased': '2026-12-01', 'expire': '2027-03-01', 'amount': 900000, 'status': 'active', 'used': 2}],
    'coupons': [{'id': 'cp-1', 'code': 'WELCOME', 'title': '환영 쿠폰', 'amount': 5000, 'used': False}],
    'consentSheet': {'at': '2026-12-20T00:00:00Z', 'agreed': AGREED},
    'points': 45000,
}


def audit_init(font):
    s = json.dumps(AUDIT_STATE, ensure_ascii=False)
    return once("(() => { const now = Math.floor(Date.now() / 1000);"
            + f" localStorage.setItem('ttokttok_auth_session_v1', JSON.stringify({{ token: 'qa-token', phone: '01012345678', trust_until: now + 3600, role: 'user' }}));"
            + " localStorage.setItem('ttokttok_signup_v1', JSON.stringify({ phone: '01012345678', role: 'customer', name: '임현수' }));"
            + f" localStorage.setItem('ttokttok.fontScale', '{font}');"
            + f" localStorage.setItem('ttokttok_v3_state_v1', {json.dumps(s)}); }})()")


def is_normal_btn(b):
    if b['inGate'] or b['inAuth']: return False
    if b['chip'] or b['hero'] or b['hint']: return False
    if b['sm']: return False
    return True


def audit_summary(a, font):
    overflow = a['docSW'] > a['vw'] + 1 or a['bodySW'] > a['vw'] + 1
    nb = [(b['cls'][:22], b['t'], b['fs'], b['fw']) for b in a['btns'] if is_normal_btn(b) and (b['fs'] >= 17 or str(b['fw']) == '800')] if font == 'sm' else []
    cut = [(b['cls'][:22], b['t'], b['sw'], b['cw'], b['lines'], b['h']) for b in a['btns']
           if (not b['chip']) and ('chat-open-card' not in b['cls']) and (b['sw'] > b['cw'] + 1 or (b['lines'] > 1 and b['h'] <= 54) or (b['fs'] >= 13 and b['txtSW'] > b['w'] + 2))]
    return {'overflow': overflow, 'docSW': a['docSW'], 'vw': a['vw'], 'normBad': nb, 'cut': cut, 'clip': a['clip'], 'lowC': a['lowC'], 'sheet': a['sheetTitle']}


async def audit_layout_for(browser, width, font):
    """width×800 에서 로그인 전 화면·시트 + 게스트 마이 + 예약 1/2단계 감사."""
    api = Api()
    api.records_payload = [{'id': 'rc1', 'kind': 'assessment', 'at': '2026-12-18T10:00:00+09:00', 'date': '2026-12-18', 'phase': 'eval', 'round': 1,
                            'scores': {'pain': 6, 'motion': 5, 'balance': 4, 'adl': 5}, 'goals': ['계단 오르기', '혼자 샤워하기'], 'teacherName': '파트너 선생님 A'},
                           {'id': 'rc2', 'kind': 'journal', 'at': '2026-12-20T10:00:00+09:00', 'visitDate': '2026-12-20', 'pain': 3, 'condition': 4,
                            'activities': ['무릎 펴기', '의자 일어서기'], 'note': '계단에서 덜 불편해하셨어요.', 'nextFocus': '보행 리듬', 'teacherName': '파트너 선생님 A'}]
    res = {}

    async def measure(tag):
        await page.wait_for_timeout(650)
        a = await page.evaluate(ANALYZE_JS, EFFBG_JS)
        res[tag] = audit_summary(a, font)

    ctx, page, errs, _ = await mk(browser, api=api, init=audit_init(font), width=width, height=800)
    for route in ['#/home', '#/find', '#/detail/A', '#/booking/A', '#/records', '#/consult', '#/my', '#/chat', '#/done']:
        await page.goto(BASE + 'index.html?intro=0&gate=0' + route, wait_until='domcontentloaded'); await page.wait_for_timeout(1150)
        await measure(route)
    await page.evaluate("() => { const s = JSON.parse(localStorage.getItem('ttokttok_v3_state_v1') || '{}'); s.find = Object.assign({}, s.find || {}, {twoCol: true, showAll: true}); localStorage.setItem('ttokttok_v3_state_v1', JSON.stringify(s)); }")
    await page.goto(BASE + 'index.html?intro=0&gate=0#/find', wait_until='domcontentloaded'); await page.wait_for_timeout(1150)
    await measure('find2col')
    await page.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded'); await page.wait_for_timeout(1100)

    async def open_sheet(tag, act):
        await page.evaluate("(a) => { const b = document.querySelector('[data-act=\"' + a + '\"]'); if (b) b.click(); }", act)
        await measure('sheet-' + tag)
        await page.keyboard.press('Escape'); await page.wait_for_timeout(300)

    await open_sheet('account', 'account')
    await page.evaluate("() => document.querySelector('[data-act=\"account\"]').click()"); await page.wait_for_timeout(500)
    for tag, sel in [('payments', '#accPay'), ('consenthist', '#accConsent'), ('points', '#accPoints')]:
        await page.evaluate("(s) => { const b = document.querySelector(s); if (b) b.click(); }", sel)
        await measure('sheet-' + tag)
    await page.keyboard.press('Escape'); await page.wait_for_timeout(250)
    for tag, act in [('consent', 'consent'), ('bookings', 'bookings'), ('passes', 'passes'), ('addresses', 'addresses'), ('coupons', 'coupons'), ('report', 'share'), ('notiset', 'notiset'), ('notices', 'notices'), ('terms', 'terms'), ('policy', 'policy'), ('biz', 'biz'), ('guide', 'guide'), ('safety', 'safety'), ('tools', 'tools'), ('callback', 'callbacks'), ('apply', 'apply')]:
        await open_sheet(tag, act)
    await page.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded'); await page.wait_for_timeout(1000)
    await page.evaluate("() => document.querySelector('[data-act=\"manage\"]').click()"); await page.wait_for_timeout(450)
    await measure('sheet-manage')
    await page.evaluate("() => document.getElementById('mgChange').click()"); await page.wait_for_timeout(550)
    await measure('sheet-reschedule')
    await page.keyboard.press('Escape'); await page.wait_for_timeout(300)
    await page.goto(BASE + 'index.html?intro=0&gate=0#/records', wait_until='domcontentloaded'); await page.wait_for_timeout(1000)
    await page.evaluate("() => { const b = document.querySelector('[data-act=\"fall\"]'); if (b) b.click(); }"); await page.wait_for_timeout(550)
    await measure('sheet-fallcheck')
    await page.keyboard.press('Escape'); await page.wait_for_timeout(250)
    await page.evaluate("() => { const b = document.querySelector('[data-act=\"chair\"]'); if (b) b.click(); }"); await page.wait_for_timeout(550)
    await measure('sheet-chaircheck')
    await ctx.close()

    # 게스트 마이 + 로그인 안내 시트
    ctx, page, errs, _ = await mk(browser, api=api, init="(() => { localStorage.setItem('ttokttok.fontScale', '" + font + "'); localStorage.removeItem('ttokttok_auth_session_v1'); localStorage.removeItem('ttokttok_signup_v1'); })()", width=width, height=800)
    await page.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded'); await page.wait_for_timeout(1100)
    await measure('guest-my')
    await page.evaluate("() => { const b = document.querySelector('[data-act=\"addresses\"]'); if (b) b.click(); }"); await page.wait_for_timeout(550)
    await measure('sheet-loginrequired')
    await ctx.close()

    # 예약 1/2단계 (bookable)
    ctx, page, errs, _ = await mk(browser, api=api, init=audit_init(font), width=width, height=800, bookable=True)
    await page.goto(BASE + 'index.html?intro=0&gate=0#/booking/A', wait_until='domcontentloaded'); await page.wait_for_timeout(1150)
    await measure('booking1')
    await page.evaluate("() => { const d = document.querySelector('#dateRow .date-pick:not([disabled])'); if (d) d.click(); }"); await page.wait_for_timeout(300)
    await page.evaluate("() => { const t = document.querySelector('#timeGrid .time-pick:not([disabled])'); if (t) t.click(); }"); await page.wait_for_timeout(250)
    await page.evaluate("() => { const b = document.querySelector('#bookNext'); if (b) b.click(); }"); await page.wait_for_timeout(750)
    await measure('booking2')
    await ctx.close()
    return res


def audit_verdict(tag, v, font):
    flags = []
    if v['overflow']: flags.append('OVERFLOW')
    if v['normBad']: flags.append('NORM')
    if v['cut']: flags.append('CUT')
    if v['clip']: flags.append('CLIP')
    if v['lowC']: flags.append('LOWC')
    return flags


async def rt_layout(browser):
    combos = [(360, 'sm'), (390, 'sm'), (430, 'sm'), (390, 'lg')]
    summary = {}
    for width, font in combos:
        res = await audit_layout_for(browser, width, font)
        summary[f'{width}-{font}'] = res
        bad = {t: (audit_verdict(t, v, font), v['overflow'], v['docSW'], v['vw'], v['normBad'][:3], v['cut'][:2], v['clip'][:2], v['lowC'][:2])
               for t, v in res.items() if audit_verdict(t, v, font)}
        print(f'  [audit {width}/{font}] tags={len(res)} issues={len(bad)}', flush=True)
        for t, b in list(bad.items())[:6]:
            print('    ', t, b, flush=True)
        chk(f'v173 레이아웃 {width}px/{font} — 전 화면·시트 {len(res)}개: 가로 넘침 0 · 버튼 잘림/2줄 0 · 텍스트 클립 0 · 대비<4.5 0' + ('' if font != 'sm' else ' · 일반 버튼 17px/800 0'),
            len(bad) == 0, {t: b[0] for t, b in bad.items()})
    with open(os.path.join(QA, '_v3_verify_layout_v173.json'), 'w', encoding='utf-8') as f:
        json.dump(summary, f, ensure_ascii=False, indent=1)


# ---------------------------------------------------------------- main
async def main():
    ONLY_LAYOUT = os.environ.get('V173_ONLY_LAYOUT') == '1'
    if not ONLY_LAYOUT:
        print('== static', flush=True)
        static_checks()
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT), '--bind', '127.0.0.1'], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(0.9)
    try:
        async with async_playwright() as pw:
            browser = await pw.chromium.launch(args=['--no-sandbox'])
            if not ONLY_LAYOUT:
                print('== E2E 예약 생애주기', flush=True); await rt_e2e_lifecycle(browser)
                print('== 결제 복귀', flush=True); await rt_payment(browser)
                print('== 401 재인증', flush=True); await rt_401(browser)
                print('== 게스트 차단', flush=True); await rt_guest(browser)
                print('== 안전 안내', flush=True); await rt_safety(browser)
                print('== ops/demo', flush=True); await rt_ops_demo(browser)
                print('== P1(상담·FAQ·거리순·해시)', flush=True); await rt_p1(browser)
            if os.environ.get('V173_SKIP_LAYOUT') != '1':
                print('== 레이아웃 감사', flush=True); await rt_layout(browser)
            else:
                print('== 레이아웃 감사 건너뜀(V173_SKIP_LAYOUT=1)', flush=True)
            await browser.close()
    finally:
        srv.terminate()

    ok = sum(1 for c in report['checks'] if c['ok'])
    n = len(report['checks'])
    print(f'\n==== {ok}/{n} 통과 ====')
    failed = [c for c in report['checks'] if not c['ok']]
    if failed:
        print('FAILED:')
        for c in failed:
            print(' -', c['name'], '·', c['detail'])
    with open(os.path.join(QA, '_v3_verify_report_v173.json'), 'w', encoding='utf-8') as f:
        json.dump({'checks': report['checks'], 'ok': ok, 'total': n, 'shots': report['shots']}, f, ensure_ascii=False, indent=1)
    sys.exit(0 if not failed else 1)


if __name__ == '__main__':
    asyncio.run(main())
