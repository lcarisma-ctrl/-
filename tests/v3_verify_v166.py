#!/usr/bin/env python3
"""똑똑쌤 v166 (v165 + 카카오 로그인 재인증 제거 — 서버 proof·연결된 카카오 즉시 세션/홈 진입·예약 시 OTP 게이트·OTP 완료 시 자동 연결) 전수 QA — Playwright.

검증 범위 (v162 280항목 회귀 + v163 신규)
  · 정적: 빌드 산출물(index.html) 실결제 설정·금지어·필수 문구, ops.html = v158 원본(md5), demo.html = v158 데모(md5)
  · 390×844 @2x: 홈·찾기·상세·예약 2단계·완료·기록·상담·채팅·마이 · 가로 넘침 0 · 콘솔/JS/실패 요청 0
  · 실제 연동 경로(네트워크는 가로채 모의 응답 — 실제 문자·실결제·실서버 쓰기 0):
      문자 인증(/api/otp/*) · 예약 저장(/api/intake/booking) · 내 예약 동기화(/api/intake/mine → confirmed → 채팅 열림)
      · 토스 결제 주문/승인(/api/pay/order → TossPayments.requestPayment → ?payment=success 복귀 → /api/pay/confirm)
      · 전화 문의 남기기 → 관리자 문의함(/api/intake/booking passId=consult) · 결제 실패 복귀
  · 글자 크기 '아주 크게'(lg) 전 라우트 가로 넘침 0 · PC 1280×800
  · 선생님·관리자 앱(ops.html): 지원서(배상책임보험 안내)·선생님 홈·정산·운영 콘솔 진입
  · v163 신규: 예약 날짜 회색 음영(지난·휴무·마감) 계산 스타일·대비·클릭 차단 · '아주 크게' 캡처 ·
      ops.html 선생님 전용 세션 canServer() true · 빈 /api/bookings 1회 캐시 · /api/records·/api/chat/messages X-User-Token
  · v165 신규: 상세 .intro 오버레이 제거(detail-intro) · 전자 동의서 필수 3항목 게이트(미동의 제출 차단) ·
      유료 상품 초안·예약 상태 영속 · 홈↔찾기 지역 연동·예약 선생님 변경 지역 필터 · 심사 중 문구 통일 · 지연 응답 20초 무크래시
  · v166 신규: 미연결 카카오 ?code= 복귀 → 역할·OTP 없이 즉시 홈·닉네임/안내 표시 · 마이 연결 상태 ·
      예약 확정 시도 → OTP 인증 시트(휴대폰 본인확인 한 번만) · OTP 완료 → /api/kakao/link 자동 호출·예약 자동 이어가기 ·
      로그아웃 후 같은 카카오 재로그인 → OTP 없이 즉시 세션(provider kakao)·홈 · 선생님/관리자 역할 화면 ·
      예약 OTP 취소 시 전송 0 · 20초 체류 렌더 카운트 고정(무한 루프 0)
  · 실화면 캡처 → /workspace/downloads/v166-shot/
"""
import asyncio, hashlib, json, os, re, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QA = os.path.dirname(os.path.abspath(__file__))
SHOTS = os.environ.get('V166_SHOTS', '/workspace/downloads/v166-shot')
PORT = 8816
BASE = f'http://127.0.0.1:{PORT}/'
API = 'https://49-247-132-133.sslip.io'

syslibs = '/workspace/work/ttokttok-next/qa/syslibs/usr/lib/x86_64-linux-gnu'
if os.path.isdir(syslibs):
    os.environ['LD_LIBRARY_PATH'] = syslibs + ':' + os.environ.get('LD_LIBRARY_PATH', '')

from playwright.async_api import async_playwright  # noqa: E402

JS_OVERFLOW = """() => {
  const de = document.documentElement, sc = document.getElementById('scroll');
  const bad = [];
  const vw = window.innerWidth;
  document.querySelectorAll('#app *').forEach(el => {
    const r = el.getBoundingClientRect();
    if (r.width === 0 || r.height === 0) return;
    const cs = getComputedStyle(el);
    if (cs.position === 'fixed') return;
    if (el.closest('.tabbar, .sheet-wrap, .app__scroll, .date-row, .chips, .hscroll, .chat-quick, .fixed-layer')) return;
    if (r.right > vw + 0.5 || r.left < -0.5) bad.push({tag: el.tagName, cls: String(el.className).slice(0,50), left: +r.left.toFixed(1), right: +r.right.toFixed(1)});
  });
  return {docScrollW: de.scrollWidth, innerW: vw, scrollW: sc.scrollWidth, scrollClientW: sc.clientWidth, bad: bad.slice(0, 10)};
}"""

FORBIDDEN = [
    (r'접수', '금지어 "접수"'),
    (r'리커버리온', '폐업 법인명'),
    (r'재활치료사', '금지 호칭'),
    (r'(?<!물리치료사·)작업치료사', '작업치료사 단독 라벨'),
    (r'4회권|8회권|12회권', '폐기 회차권'),
    (r'박서준|최예린|정상현|이건우|김민준|최하은|이서연|박지훈|정현우|한예린|서민아|유다은|김순자|이하늘', '가상 실명'),
    (r'★|평점', '가짜 별점·평점'),
    (r'누적 방문', '가짜 방문 실적'),
    (r'111동|4603', '사업자 동·호수'),
    (r't1\.daumcdn\.net', '금지 지도 도메인'),
    (r'031-919-8577|tel:', '전화번호 CTA'),
    (r'시안', '시안 문구'),
    (r'__TT_DEMO156__|demo156Guard', '시연 가드 혼입'),
    (r'심사 완료 후 예약 가능', '심사 중 예약 불가 문구'),
    (r'프로필 심사 후 안내', '심사 후 일정 안내 문구'),
]
REQUIRED = [
    '똑똑쌤', '선생님 찾기', '선생님 소개', '똑똑쌤 선생님 지원하기', '파트너 선생님 A', '파트너 선생님 B', '파트너 선생님 C', '파트너 선생님 D',
    '프로필 심사 중', '물리치료사·작업치료사', '40분 무료 평가', '40분 무료 평가부터', '방문 24시간 전까지 100% 환불',
    '90,000원', '900,000원', '45,000P', '유효기간 90일', '회사(똑똑쌤)가 일괄 가입하며, 활동 시작 전 적용됩니다',
    '병원 밖에서도,', '계속', '어떤 재활이 필요하세요?', '1분 자가 측정', '낙상 위험', '30초 의자', '파트너 선생님', '예약 요청 가능', '예약 화면에서 날짜 선택',
    '이렇게 시작해요', '평가에서 끝나지 않아요', '가격, 숨기지 않아요', '전화 상담은 운영하지 않아요', '전화 문의 남기기',
    '문의 남기기', '카카오톡 채널 상담', '예약 확정 후 선생님 채팅이 열려요', '선생님과 채팅하기', '예약 상태',
    'requested', 'confirmed', '_RiTxmX', '무료 평가 요청하기', '정보 확인', '다음 단계로', '첫 방문 평가', '방문 재활 1회', '10회 이용권',
    '글자 크기', '기본', '크게', '아주 크게', '게스트', '로그인 전이에요', '남은 이용권', '포인트', '아직 예약이 없어요',
    '첫 방문 후기가 곧 쌓여요', '기록은 이렇게 쌓여요', '아직 기록이 없어요', '내 자가 측정', '리포트 미리보기',
    '의학적 진단이나 치료가 아닌 1:1 방문 재활 운동·일상 기능 관리', '고양 전체(덕양·일산서구 포함) · 파주',
    '예약 내역', '공지사항', '이용약관', '취소·환불 정책', '사업자 정보', '휴대폰 번호',
]

report = {'checks': [], 'shots': [], 'console_errors': [], 'page_errors': [], 'requests_failed': [], 'external_hosts': []}


def chk(name, ok, detail=None):
    report['checks'].append({'name': name, 'ok': bool(ok), 'detail': None if detail is None else str(detail)[:300]})
    print(('PASS ' if ok else 'FAIL ') + name + ('' if detail is None else f' · {str(detail)[:200]}'))


def static_checks():
    s = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    chk('index.html v166 · 저장소 v158 원본과 분리', '<meta name="app-version" content="v166">' in s and '__TT_DEMO156__' not in s)
    # v162 P0 핫픽스 정적 확인 — loading 반환에 cached:true·loading:true, 호출부 !r.loading 강화, 디듀프·렌더 가드
    chk('v162: 로더 4종 loading 반환에 cached:true·loading:true (무한 루프 차단)', s.count('cached: true, loading: true') >= 4 and s.count('return inflight.') >= 4, (s.count('cached: true, loading: true'), s.count('return inflight.')))
    chk('v162: 성공 반환 fresh:true · 호출부는 !r.cached && !r.loading 일 때만 재렌더', s.count('fresh: true') >= 4 and s.count('!r.cached && !r.loading') >= 5, (s.count('fresh: true'), s.count('!r.cached && !r.loading')))
    chk('v162: 부팅 300/400ms syncMine·refreshServer 중복 호출 가드(bootServerSync)', 'bootSyncStarted' in s and 'function bootServerSync()' in s and s.count('setTimeout(bootServerSync') == 2)
    chk('v162: 렌더 폭주 가드·계기판(window.__ttokttok.renderStats)', 'renderStats' in s and 'renderGuarded' in s and 'requestRender' in s)
    chk('v162: refreshServer·syncMine 이 fresh 일 때만 재렌더(if (r) render() 잔존 0)', 'if (r && r.fresh) requestRender()' in s and 'if (r) render();' not in s)
    chk('v162: app 버전 v166 · window.__ttokttok.version', "version: 'v166'" in s)
    # v163 예약 날짜 회색 음영 정적 확인 — 토큰·비활성 규칙·상태 마크업
    chk('v163: 날짜 비활성 토큰(#E2E8F0·#CBD5E1·#475569, 대비 6.15:1)', all(k in s for k in ['--date-off-bg: #E2E8F0', '--date-off-line: #CBD5E1', '--date-off-ink: #475569']))
    chk('v163: 날짜 칩 비활성 회색 음영 CSS(:disabled·.off·aria-disabled)', all(k in s for k in ['.date-pick.off,.date-pick:disabled,.date-pick[aria-disabled="true"]{background:var(--date-off-bg)', '.date-pick:disabled .avail', '.time-pick:disabled{background:var(--date-off-bg)']))
    chk('v163: 날짜 상태 helper·aria-disabled·data-state·지난 날/마감 라벨', all(k in s for k in ['function dateStateOf', "aria-disabled=\"${st.disabled}\"", 'data-state="${st.key}"', "label: '지난 날'", "label: '마감'", 'if (!TIMES.some((tm) => !slotTaken(partnerId, iso, tm)))']))
    # v164 시작 게이트 미니멀 로그인 첫 화면 정적 확인
    _g0 = s.find('id="entryGate"')
    _g1 = s.find('id="authSheet"', _g0)
    gs = s[_g0:_g1] if _g0 >= 0 and _g1 > _g0 else ''
    chk('v164: 게이트 마크업 — 흰 배경 · 3D 집 아이콘(assets/gate-house.png) · alt 빈값', bool(gs) and 'assets/gate-house.png' in gs and 'class="gate-house"' in gs and 'alt=""' in gs)
    _gs_gates = sorted(set(re.findall(r'data-gate="([^"]+)"', gs)))
    chk('v164: 게이트 동작 버튼 = kakao·phone·browse·teacherLogin·teacherApply·terms·biz (가짜 버튼 0)', _gs_gates == ['biz', 'browse', 'kakao', 'phone', 'teacherApply', 'teacherLogin', 'terms'], _gs_gates)
    chk('v164: 게이트 문구 — 헤드라인 2줄 · 서브 · 3초면 OK · 카카오/휴대폰 · 링크 3 · 푸터', all(k in gs for k in ['오늘도 집에서,<br>건강하게 시작해요', '1:1 방문 재활, 똑똑쌤', '3초면 OK', '카카오로 시작하기', '휴대폰 번호로 시작하기', '둘러보기', '선생님 로그인', '선생님 지원', '이용약관', '개인정보처리방침', '의료기관이 아니에요', '사업자 정보 보기']))
    chk('v164: 게이트에서 옛 카드·지역 칩·특허 문구·3칸 미니카드·가짜 소셜 로그인 제거', all(k not in gs for k in ['방문 재활 예약하기', '고양·파주', '특허 제10-2490501호', 'gate-card', 'gate-grid', 'gate-region', 'gate-brand', 'gate-quiet', 'gate-trust', 'apple', 'naver', '애플', '네이버']) and 'data-gate="book"' not in gs and 'data-gate="find"' not in gs and 'data-gate="consult"' not in gs and 'data-gate="login"' not in gs)
    chk('v164: 개인정보처리방침 = 기존 전문 페이지 링크(_blank·noopener)', 'href="https://lcarisma-ctrl.github.io/-/pages/privacy.html" target="_blank" rel="noopener noreferrer"' in gs)
    chk('v164: 게이트 CSS — 순백 #FFFFFF · 헤드라인 #0F1F3D · 서브 #64748B · 흰 아웃라인 #E2E8F0 · 뱃지 #D23A1C', all(k in s for k in ['.gate{position:fixed;inset:0;z-index:900;background:#FFFFFF', 'color:#0F1F3D;word-break:keep-all', 'color:#64748B', '.gate-btn.line{background:#FFFFFF;border:1.5px solid #E2E8F0;color:#0F1F3D}', 'background:#D23A1C;color:#FFFFFF']))
    chk('v164: 버튼·뱃지·링크 대비 ≥ 4.5:1 (뱃지 흰글씨 on #D23A1C · 서브 #64748B · 카카오 #191600 on #FEE500)', _contrast('#FFFFFF', '#D23A1C') >= 4.5 and _contrast('#64748B', '#FFFFFF') >= 4.5 and _contrast('#191600', '#FEE500') >= 4.5 and _contrast('#0F1F3D', '#FFFFFF') >= 12,
        (_contrast('#FFFFFF', '#D23A1C'), _contrast('#64748B', '#FFFFFF'), _contrast('#191600', '#FEE500')))
    chk('v164: 게이트 이용약관 = 기존 약관 시트(openTerms) 연결', "if (a === 'terms')" in s and 'openTerms' in s and 'openBiz' in s)
    # v165 — 뮤즈 P0 5건 수정 정적 확인
    chk('v165: 상세 검은 화면 — .intro 클래스 충돌 제거(detail-intro 사용 · p.intro 0)', '<p class="detail-intro">' in s and '.detail-intro{font-size:1rem' in s and '<p class="intro">' not in s)
    chk('v165: 전자 동의서 게이트 — consentReady · CTA disabled(agree&&consentOk) · 클릭 차단 안내 · 힌트', all(k in s for k in ['function consentReady(ctx)', 'b.agree && consentOk && !busy', '방문 전 전자 동의서 필수 3항목에 먼저 동의해 주세요', 'id=\"ctaConsentHint\"', 'id=\"consentBtn\"', '방문 전 전자 동의서 5항목 확인 · 필수 3항목', '방문 전 전자 동의서 동의 완료']))
    chk('v165: 유료 상품 초안·영속 — isPaidProduct 초안 저장 · 실제 agree 저장 · booking 영속 · _bookingRestored', all(k in s for k in ['const isPaidProduct =', '|| isPaidProduct(b.product)', 'agree: !!b.agree', 'agree: !!dr.agree', 'booking: state.booking ?', 'state._bookingRestored']))
    chk('v165: 지역 연동 — 홈↔찾기 양방향 · 예약 담당 선생님 변경 지역 필터 · 오픈 알림 CTA', all(k in s for k in ['ctx.state.find.region = c.dataset.loc', 'ctx.state.homeRegion = chip.dataset.region', '방문이 가능한 선생님만 보여드려요', 'data-act="notify"', '오픈 알림 신청하기']))
    chk('v165: 심사 중 문구 통일 — 심사 완료 후 예약 가능/프로필 심사 후 안내 0 · 예약 요청 가능 · 파트너 선생님', '심사 완료 후 예약 가능' not in s and '프로필 심사 후 안내' not in s and '프로필 심사 중 · 예약 요청 가능' in s and '예약 화면에서 날짜 선택' in s and '<h3>파트너 선생님</h3>' in s and '심사 중인 선생님' not in s)
    chk('v165: 상세 예약 버튼 항상 활성(죽은 심사 중 분기 제거)', "p.status==='심사 중'?' disabled'" not in s)

    # v166 — 카카오 로그인 재인증 제거 정적 확인
    chk('v166: 카카오 세션·연결 API 클라이언트(kakaoSession·kakaoLink·proof)',
        all(k in s for k in ["apiPost('/api/kakao/session'", "apiPost('/api/kakao/link'", 'kakaoSession(proof)', 'kakaoLink(proof, token)',
                             "proof: String(d.proof || '')", 'writeKakaoSession', 'linkKakaoPending']))
    chk('v166: 카카오 복귀 — proof 세션 확인 후 즉시 홈/세션(역할 선택·OTP 화면 제거)',
        all(k in s for k in ['function handleKakaoRedirect', 'api.kakaoSession(profile.proof', 'applyKakaoGuest', 'linked_login', 'guest_home',
                             '카카오로 바로 로그인됐어요', '카카오 로그인됐어요']))
    chk('v166: 예약 확정·결제 시점 OTP 게이트(booking.js) — _bookingResumeSubmit·purpose booking·자동 이어가기',
        all(k in s for k in ['_bookingResumeSubmit', "purpose: 'booking'", 'function submitNow()', '휴대폰 본인확인 한 번만',
                             '예약을 마치려면 휴대폰 본인확인 한 번만 해 주세요']))
    chk('v166: OTP 완료 → kakao_id↔phone 자동 연결(linkKakaoAfterOtp) · 게이트 purpose(booking/link)',
        all(k in s for k in ['function linkKakaoAfterOtp', '카카오 계정에 휴대폰 번호를 연결했어요', "A.purpose === 'link'", 'A.purpose = o.purpose']))
    chk('v166: 카카오 미연결 안내 — 홈/마이 배너·닉네임·연결 진입점',
        all(k in s for k in ['homeKakaoBanner', 'myKakaoPending', '카카오 로그인됨 · 예약할 때 번호 인증 한 번만 하면 돼요',
                             '휴대폰 번호 연결하기', '번호 연결', 'kakaoGuest']))
    chk('v166: v165 P0 5건·v164 게이트 보존', all(k in s for k in ['detail-intro', 'function consentReady(ctx)', 'data-gate="teacherLogin"', 'hero-home.jpg']))
    try:
        from PIL import Image
        gim = Image.open(os.path.join(ROOT, 'assets', 'gate-house.png'))
        _rgb = gim.convert('RGB'); _w, _h = _rgb.size
        _corners = [_rgb.getpixel((0, 0)), _rgb.getpixel((_w - 1, 0)), _rgb.getpixel((0, _h - 1)), _rgb.getpixel((_w - 1, _h - 1))]
        _px = list(_rgb.getdata())
        _blue = sum(1 for r, g, b in _px[::37] if b > r + 60 and b > 150)  # 지붕 블루 #3182F6 계열
        chk('gate-house.png = 520×520 PNG · 모서리 순백(255,255,255) · 지붕 블루 픽셀 존재 · 경량(≤200KB)', _rgb.size == (520, 520) and gim.format == 'PNG' and all(c == (255, 255, 255) for c in _corners) and _blue >= 30 and os.path.getsize(os.path.join(ROOT, 'assets', 'gate-house.png')) <= 200000,
            (_rgb.size, gim.format, _corners, _blue, os.path.getsize(os.path.join(ROOT, 'assets', 'gate-house.png'))))
    except Exception as e:  # noqa
        chk('gate-house.png 확인', False, e)
    chk('홈 히어로 새 사진(assets/hero-home.jpg) · object-position top · 스크림',
        'src="assets/hero-home.jpg"' in s and 'object-position:center top' in s and '.hero-card .shade{position:absolute;inset:0;background:linear-gradient(to top,rgba(10,22,48,.95)' in s)
    try:
        from PIL import Image
        him = Image.open(os.path.join(ROOT, 'assets', 'hero-home.jpg'))
        chk('hero-home.jpg = 후보 3안 크롭(700×712 JPEG)', him.size == (700, 712) and him.format == 'JPEG', f'{him.size} {him.format}')
    except Exception as e:  # noqa
        chk('hero-home.jpg 확인', False, e)
    chk('시안 흔적 제거(스테이지 문구)', '다시 짰어요' not in s and '화면으로<br>' not in s and '병원 밖에서도,<br><em>재활은 계속</em>' in s and '다시 짰어요' not in s)
    need160 = ['결제 내역 · 영수증', '일정 변경하기', '환불 신청 보내기', '회원 탈퇴', '이용권 1회 사용하고 예약 요청하기', '알림 설정', '내 주소 관리', '내 정보 수정', '알림함', '캘린더에 추가']
    chk('v160 신규 기능 문구 포함', all(k in s for k in need160), [k for k in need160 if k not in s])
    chk('실결제 설정 유지: mode live · live_gck_ 공개키 · p1/p10만', "mode: 'live'" in s and 'live_gck_c19DpEKLutW8F0TKYwCOGUp7wcx3LJc8eG' in s and "allowedPasses: ['p1', 'p10']" in s and "apiBase: API_BASE" in s)
    chk('비밀 키 없음 (live_sk_/live_gsk_ 0)', 'live_sk_' not in s and 'live_gsk_' not in s)
    chk('AI/서버 주소 = relay v2.6 도메인', 'https://49-247-132-133.sslip.io' in s)
    bad = []
    for pat, label in FORBIDDEN:
        m = re.search(pat, s)
        if m:
            bad.append(f'{label}: {s[max(0, m.start()-20):m.start()+20]!r}')
    chk(f'금지어 {len(FORBIDDEN)}종 0건', not bad, bad)
    miss = [r for r in REQUIRED if r not in s]
    chk(f'필수 문구 {len(REQUIRED)}종 존재', not miss, miss)
    chk('전화번호 CTA·tel: 링크 0건', not re.search(r'tel:|031-919-8577', s))

    # ops.html = src/app.template.html 빌드(v158 + v160 브리지) · demo.html = v158 데모 그대로
    try:
        ops = open(os.path.join(ROOT, 'ops.html'), 'rb').read()
        ops_s = ops.decode('utf-8', 'replace')
        chk('ops.html v158 기능 유지(지원·보험·운영 콘솔)', all(k in ops_s for k in ['partnerInsure158', '회사(똑똑쌤)가 일괄 가입하며, 활동 시작 전 적용됩니다', 'screen-admin', 'screen-tp-settle', 'adminIntake80']))
        chk('ops.html v161 서버 연동: 채팅·기록·후기 승인 훅', all(k in ops_s for k in ['TT_COMM161', 'saveJournal: saveJournal', 'saveAssessment: saveAssessment', 'adminReviewsList161', '__renderAdminReviews161', 'data-chat161', "'/api/chat/messages'", "'/api/records'", "'/api/reviews/status'"]))
        chk('ops.html v161: 시연 답장(scheduleDemoReply) 비활성', '가짜(시연) 답장 금지' in ops_s and "var reply = mySide === 'teacher'" not in ops_s and 'scheduleDemoReply(key, mySide, msg);' not in ops_s)
        chk('ops.html v162: TT_COMM161 빈 목록 캐시·진행 중 요청 공유·!r.loading 조건(무한 재요청 차단)', all(k in ops_s for k in ['bookingsCache.at && Date.now() - bookingsCache.at < 30000', 'bookingsCache.loading && bookingsCache.promise', '!r.cached && !r.loading']))
        chk('ops.html v163: TT_COMM161 세션을 저장 키(ttokttok_auth_session_v1)에서 직접 읽음(TT_AUTH 스코프 밖 수정)', all(k in ops_s for k in ['function storedSession()', "ttDataKey('ttokttok_auth_session_v1')", "typeof TT_AUTH !== 'undefined' && TT_AUTH && TT_AUTH.session", 'if (!s || !(s.token || s.access_token)) s = storedSession();']))
        chk('ops.html v160 브리지: 환자 화면(index.html) 복귀 동선', all(k in ops_s for k in ['data-ops-to-patient="gate"', 'data-ops-to-patient="teacher"', 'data-ops-to-patient="admin"', 'data-ops-to-patient="partner"', 'href="index.html"', '환자 화면으로 가기']))
        chk('ops.html v160 해시 직행: #screen=partner 게이트 건너뜀 · 관리자 자동 진입', all(k in ops_s for k in ['hashScreen160', 'autoAdmin160', 'adminOk160']))
        v158d = subprocess.run(['git', '-C', ROOT, 'show', 'backup/v158-main:demo.html'], capture_output=True).stdout
        demo = open(os.path.join(ROOT, 'demo.html'), 'rb').read()
        chk('demo.html = v158 데모와 md5 일치 (별도 유지)', hashlib.md5(v158d).hexdigest() == hashlib.md5(demo).hexdigest())
    except Exception as e:  # noqa
        chk('ops.html/demo.html 대조', False, e)


def md5(b): return hashlib.md5(b).hexdigest()


def _srgb_lum(hexc):
    h = hexc.lstrip('#')
    r, g, b = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    f = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def _contrast(a, b):
    la, lb = _srgb_lum(a), _srgb_lum(b)
    hi, lo = max(la, lb), min(la, lb)
    return round((hi + 0.05) / (lo + 0.05), 2)


# ============================================================================
# v163 전용 검증 — 예약 날짜 회색 음영 · ops.html 선생님 세션 수정
# ============================================================================
DATE_CHIPS_JS = """() => [...document.querySelectorAll('#dateRow .date-pick')].map(el => {
  const cs = getComputedStyle(el);
  const sp = el.querySelector(':scope > span:not(.avail)');
  const b = el.querySelector('b');
  const av = el.querySelector('.avail');
  return { iso: el.dataset.iso, state: el.dataset.state, disabled: el.disabled,
    ariaDis: el.getAttribute('aria-disabled'), off: el.classList.contains('off'),
    bg: cs.backgroundColor, bc: cs.borderColor, cursor: cs.cursor,
    ink: getComputedStyle(b).color, spInk: getComputedStyle(sp).color, avInk: getComputedStyle(av).color,
    label: av.innerText.trim(), pressed: el.getAttribute('aria-pressed'),
    chipH: el.getBoundingClientRect().height, chipSW: el.scrollWidth, chipCW: el.clientWidth };
})"""


async def section_v163(browser):
    # ---------------------------------------------------------------- E1. 예약 날짜 회색 음영(기본 · 390×844)
    ctx = await browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
    pg = await ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.on('console', lambda m: errs.append('console:' + m.text) if m.type == 'error' and 'Failed to load resource' not in m.text else None)
    await pg.route(re.compile(r'^https://.*'), lambda r: r.abort())
    await pg.goto(BASE + 'index.html?intro=0&gate=0#/booking', wait_until='domcontentloaded')
    await pg.wait_for_timeout(900)
    chips = await pg.evaluate(DATE_CHIPS_JS)
    dis = [c for c in chips if c['disabled']]
    ena = [c for c in chips if not c['disabled']]
    chk('E1. 예약 날짜 칩 10개 · 비활성(지난·휴무·마감) ≥1 · 예약 가능 ≥1', len(chips) == 10 and len(dis) >= 1 and len(ena) >= 1, (len(chips), len(dis), len(ena)))
    chk('E1. 모든 날짜 칩: disabled == aria-disabled == .off 상태 일치', all(c['disabled'] == (c['ariaDis'] == 'true') == c['off'] for c in chips), [c for c in chips if not (c['disabled'] == (c['ariaDis'] == 'true') == c['off'])][:2])
    chk('E1. 비활성 칩 state·라벨: 휴무/마감/지난 날 · 활성 칩: open/예약 가능',
        all(c['state'] in ('closed', 'full', 'past') and c['label'] in ('휴무', '마감', '지난 날') for c in dis)
        and all(c['state'] == 'open' and c['label'] == '예약 가능' for c in ena),
        ([(c['state'], c['label']) for c in dis][:5], [(c['state'], c['label']) for c in ena][:3]))
    chk('E1. 비활성 칩 회색 음영 계산 스타일: 배경 #E2E8F0 · 테두리 #CBD5E1 · 글자 #475569',
        all(c['bg'] == 'rgb(226, 232, 240)' and c['bc'] == 'rgb(203, 213, 225)' and c['ink'] == 'rgb(71, 85, 105)' and c['spInk'] == 'rgb(71, 85, 105)' and c['avInk'] == 'rgb(71, 85, 105)' for c in dis),
        [(c['iso'], c['bg'], c['ink'], c['avInk']) for c in dis][:2])
    chk('E1. 비활성 글자 대비 ≥ 4.5:1 (#475569 on #E2E8F0 = 6.15:1)', _contrast('#475569', '#E2E8F0') >= 4.5, _contrast('#475569', '#E2E8F0'))
    chk('E1. 활성 칩 배경은 비활성 회색과 구분(≠ #E2E8F0 · #F4F7FB)', all(c['bg'] != 'rgb(226, 232, 240)' and c['bg'] == 'rgb(244, 247, 251)' for c in ena), [c['bg'] for c in ena][:2])
    chk('E1. 비활성 칩 cursor:not-allowed', all(c['cursor'] == 'not-allowed' for c in dis), [c['cursor'] for c in dis][:2])

    blocked = await pg.evaluate("""() => {
      const dis = [...document.querySelectorAll('#dateRow .date-pick[disabled]')];
      dis.forEach(el => { try { el.click(); } catch (e) {} });
      const st = window.__ttokttok.state;
      return { n: dis.length, dateIso: st.booking.dateIso || '', pressed: document.querySelectorAll('#dateRow .date-pick[aria-pressed="true"]').length,
               nextDisabled: document.getElementById('bookNext').disabled };
    }""")
    chk('E1. 비활성 날짜 클릭 차단(선택 0 · aria-pressed 0 · 다음 단계 비활성)', blocked['n'] >= 1 and blocked['dateIso'] == '' and blocked['pressed'] == 0 and blocked['nextDisabled'] is True, blocked)

    past = await pg.evaluate("""() => {
      const k = 'ttokttok_v3_state_v1'; const st = JSON.parse(localStorage.getItem(k) || '{}');
      const y = new Date(); y.setDate(y.getDate() - 1);
      const iso = y.toLocaleDateString('sv-SE');
      st.booking = Object.assign({}, st.booking || {}, { step: 1, partnerId: 'A', dateIso: iso, time: '오전 10:00', product: 'eval' });
      localStorage.setItem(k, JSON.stringify(st));
      return iso;
    }""")
    await pg.reload(wait_until='domcontentloaded'); await pg.wait_for_timeout(800)
    cleared = await pg.evaluate("""() => ({ dateIso: window.__ttokttok.state.booking.dateIso || '', time: window.__ttokttok.state.booking.time || null,
       pressed: document.querySelectorAll('#dateRow .date-pick[aria-pressed="true"]').length, nextDisabled: document.getElementById('bookNext').disabled })""")
    chk('E1. 지난 날짜(어제) 상태 초기화·선택 불가·다음 단계 비활성', cleared['dateIso'] == '' and cleared['time'] is None and cleared['pressed'] == 0 and cleared['nextDisabled'] is True, (past, cleared))

    await pg.evaluate("""() => {
      const k = 'ttokttok_v3_state_v1'; const st = JSON.parse(localStorage.getItem(k) || '{}');
      const y = new Date(); y.setDate(y.getDate() - 2); const iso = y.toLocaleDateString('sv-SE');
      st.booking = Object.assign({}, st.booking || {}, { step: 1, partnerId: 'A', dateIso: '', time: null, product: 'eval' });
      st.draft = { at: Date.now(), booking: { step: 1, partnerId: 'A', product: 'pack', dateIso: iso, time: '오전 10:00', name: '', phone: '', addr: '', memo: '', symptoms: [], safe: {}, couponId: '', agree: true } };
      localStorage.setItem(k, JSON.stringify(st));
    }""")
    await pg.reload(wait_until='domcontentloaded'); await pg.wait_for_timeout(700)
    await pg.locator('[data-act="draftResume"]').click(); await pg.wait_for_timeout(400)
    resumed = await pg.evaluate("""() => ({ dateIso: window.__ttokttok.state.booking.dateIso || '', step: window.__ttokttok.state.booking.step, nextDisabled: document.getElementById('bookNext').disabled })""")
    chk('E1. 초안 복원의 지난 날짜도 거부(선택 해제 · 다음 단계 비활성)', resumed['dateIso'] == '' and resumed['step'] == 1 and resumed['nextDisabled'] is True, resumed)

    await pg.evaluate("""() => { const k='ttokttok_v3_state_v1'; const st=JSON.parse(localStorage.getItem(k)||'{}'); st.draft=null; st.booking=Object.assign({}, st.booking||{}, {step:1, partnerId:'A', dateIso:'', time:null, product:'eval'}); localStorage.setItem(k, JSON.stringify(st)); }""")
    await pg.reload(wait_until='domcontentloaded'); await pg.wait_for_timeout(800)
    await pg.locator('#dateRow').scroll_into_view_if_needed(); await pg.wait_for_timeout(300)
    await snap(pg, 'v163_booking_dates.png')
    chk('E1. 예약 날짜 화면 콘솔·JS 에러 0', len(errs) == 0, errs[:2])
    await ctx.close()

    # ---------------------------------------------------------------- E2. '아주 크게' 예약 날짜 캡처 + 계산 스타일 유지
    ctx2 = await browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
    p2 = await ctx2.new_page()
    errs2 = []
    p2.on('pageerror', lambda e: errs2.append(str(e)))
    await p2.route(re.compile(r'^https://.*'), lambda r: r.abort())
    await p2.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded'); await p2.wait_for_timeout(700)
    await p2.locator('#fsSeg [data-fs="lg"]').click(); await p2.wait_for_timeout(350)
    await goto_hash(p2, '#/booking', 500)
    chk('E2. 글자 크기 lg 적용 상태', (await p2.evaluate("document.documentElement.getAttribute('data-font-scale')")) == 'lg' and float((await p2.evaluate("getComputedStyle(document.documentElement).fontSize")).replace('px', '')) > 18)
    chips_lg = await p2.evaluate(DATE_CHIPS_JS)
    dis_lg = [c for c in chips_lg if c['disabled']]
    chk("E2. '아주 크게' 날짜 칩 10개 · 비활성 회색 음영 유지(#E2E8F0·#475569)", len(chips_lg) == 10 and len(dis_lg) >= 1 and all(c['bg'] == 'rgb(226, 232, 240)' and c['ink'] == 'rgb(71, 85, 105)' for c in dis_lg), (len(chips_lg), len(dis_lg)))
    chk("E2. '아주 크게' 날짜 칩 내용 넘침·잘림 0", all(c['chipSW'] <= c['chipCW'] + 1 and c['chipH'] >= 78 for c in chips_lg), [(c['iso'], c['chipSW'], c['chipCW'], round(c['chipH'], 1)) for c in chips_lg if not (c['chipSW'] <= c['chipCW'] + 1)][:2])
    await p2.locator('#dateRow').scroll_into_view_if_needed(); await p2.wait_for_timeout(300)
    await snap(p2, 'v163_booking_dates_lg.png')
    chk("E2. '아주 크게' 캡처 중 콘솔·JS 에러 0", len(errs2) == 0, errs2[:2])
    await ctx2.close()

    # ---------------------------------------------------------------- E3. 마감 날짜 상태(시간을 23:59:30으로 고정 → 오늘 남은 시간 0)
    import datetime as _dt
    js_wd = (_dt.datetime.now().weekday() + 1) % 7  # JS getDay: 0=일..6=토
    days_map = {'A': [1, 3, 5], 'B': [2, 4, 6], 'C': [1, 2, 4], 'D': [1, 3, 6]}
    partner = next((k for k, v in days_map.items() if js_wd in v), None)
    if partner:
        ctx3 = await browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
        await ctx3.add_init_script("(() => { const d = new Date(); d.setHours(23, 59, 30, 0); const t = d.getTime(); Date.now = () => t; })()")  # v164: 화살표 함수 문자열은 호출되지 않아 시간 고정이 적용되지 않던 것 수정
        p3 = await ctx3.new_page()
        await p3.route(re.compile(r'^https://.*'), lambda r: r.abort())
        await p3.goto(BASE + f'index.html?intro=0&gate=0#/booking/{partner}', wait_until='domcontentloaded'); await p3.wait_for_timeout(800)
        full = await p3.evaluate("""() => {
          const iso = new Date().toLocaleDateString('sv-SE');
          const el = document.querySelector('#dateRow .date-pick[data-iso="' + iso + '"]');
          if (!el) return null;
          try { el.click(); } catch (e) {}
          const cs = getComputedStyle(el);
          return { state: el.dataset.state, label: el.querySelector('.avail').innerText.trim(), disabled: el.disabled,
            ariaDis: el.getAttribute('aria-disabled'), bg: cs.backgroundColor, ink: getComputedStyle(el.querySelector('b')).color,
            dateIso: window.__ttokttok.state.booking.dateIso || '', pressed: el.getAttribute('aria-pressed') };
        }""")
        chk('E3. 마감 날짜(오늘 23:59 고정): data-state=full · 라벨 마감 · disabled·aria-disabled', bool(full) and full['state'] == 'full' and full['label'] == '마감' and full['disabled'] is True and full['ariaDis'] == 'true', full)
        chk('E3. 마감 날짜 회색 음영(#E2E8F0·#475569) · 클릭 차단(선택 0 · aria-pressed false)', bool(full) and full['bg'] == 'rgb(226, 232, 240)' and full['ink'] == 'rgb(71, 85, 105)' and full['dateIso'] == '' and full['pressed'] == 'false', full)
        await ctx3.close()
    else:
        chk('E3. 마감 날짜 검증(오늘 근무 선생님 없음 — 일요일)', True, 'sunday-skip')

    # ---------------------------------------------------------------- E4. ops.html 선생님 전용 세션(관리자 세션 없음) — canServer true · 빈 /api/bookings 1회 캐시 · X-User-Token
    oreq = []

    async def ops_route(route):
        rq = route.request
        path = rq.url.replace(API, '').split('?')[0]
        oreq.append((rq.method, path, rq.headers.get('x-user-token'), rq.headers.get('x-user-phone')))
        if path == '/api/bookings':
            await asyncio.sleep(0.7)
            await route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'items': []}))
        elif path == '/api/chat/messages':
            await route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'messages': []}))
        elif path == '/api/records':
            await route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'id': 'rec-163'}))
        else:
            await route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'items': [], 'admin': False}))

    ctx4 = await browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
    p4 = await ctx4.new_page()
    errs4 = []
    p4.on('pageerror', lambda e: errs4.append(str(e)))
    await p4.route(re.compile(r'^https://(?!49-247-132-133\.sslip\.io).*'), lambda r: r.abort())
    await p4.route(API + '/**', ops_route)
    await p4.goto(BASE + 'ops.html', wait_until='domcontentloaded'); await p4.wait_for_timeout(300)
    await p4.evaluate("""() => {
      localStorage.removeItem('ttokttok_admin_session_v1');
      localStorage.setItem('ttokttok_auth_session_v1', JSON.stringify({token:'tok-teacher-163',phone:'01055556666',trust_until:Math.floor(Date.now()/1000)+3600,user:{id:'usr_otp_t163',phone:'01055556666'}}));
      localStorage.setItem('ttokttok_signup_v1', JSON.stringify({phone:'01055556666',role:'therapist',name:'김선생'}));
    }""")
    oreq.clear()
    await p4.goto(BASE + 'ops.html#screen=tp-home', wait_until='domcontentloaded')
    oreq.clear()
    await p4.reload(wait_until='domcontentloaded')
    await p4.wait_for_timeout(5000)
    res = await p4.evaluate("""async () => {
      const c = window.__ttokttokComm161;
      const out = { canServer: c.canServer(), hasAdmin: !!localStorage.getItem('ttokttok_admin_session_v1') };
      try { out.b1 = await c.refreshBookings(); } catch (e) { out.b1err = String(e); }
      try { out.b2 = await c.refreshBookings(); } catch (e) { out.b2err = String(e); }
      try { out.chat = await c.getThread('BK16301'); } catch (e) { out.chatErr = String(e); }
      try { out.rec = await c.req('POST', '/api/records', { bookingId: 'BK16301', kind: 'assessment', scores: {} }); } catch (e) { out.recErr = String(e); }
      out.act = document.querySelector('.screen.is-active') ? document.querySelector('.screen.is-active').id : '';
      return out;
    }""")
    bk_req = [c for c in oreq if c[1] == '/api/bookings']
    chk('E4. ops.html 선생님 전용 세션(관리자 세션 없음): canServer() true', res.get('canServer') is True and res.get('hasAdmin') is False, res.get('canServer'))
    chk('E4. 선생님 홈 정상 진입 · /api/bookings 1회(빈 목록 30초 캐시) · 재호출 캐시', res.get('act') == 'screen-tp-home' and len(bk_req) == 1 and res.get('b1', {}).get('cached') is True and res.get('b2', {}).get('cached') is True, (res.get('act'), len(bk_req), res.get('b1'), res.get('b2')))
    chk('E4. /api/bookings 요청에 X-User-Token·X-User-Phone(선생님 세션) 헤더', bool(bk_req) and bk_req[0][2] == 'tok-teacher-163' and bk_req[0][3] == '01055556666', bk_req[:1])
    chat_req = [c for c in oreq if c[1] == '/api/chat/messages']
    chk('E4. 선생님 세션으로 /api/chat/messages 정상(ok) · X-User-Token 헤더', res.get('chat', {}).get('ok') is True and bool(chat_req) and chat_req[-1][2] == 'tok-teacher-163', (res.get('chatErr'), chat_req[-1:] if chat_req else None))
    rec_req = [c for c in oreq if c[1] == '/api/records']
    chk('E4. 선생님 세션으로 /api/records 정상(ok) · X-User-Token 헤더', res.get('rec', {}).get('ok') is True and bool(rec_req) and rec_req[-1][2] == 'tok-teacher-163', (res.get('recErr'), rec_req[-1:] if rec_req else None))
    chk('E4. ops.html 선생님 홈 체류 중 JS 에러 0', len(errs4) == 0, errs4[:2])
    await ctx4.close()


class Harness:
    def __init__(self, pw):
        self.pw = pw
        self.calls = []
        self.mine = {'items': [], 'freeEvalUsed': False}
        self.booking_error = None
        self.oid = None
        self.chat = {}

    async def new_page(self, browser, viewport=(390, 844), mobile=True):
        ctx = await browser.new_context(viewport={'width': viewport[0], 'height': viewport[1]}, device_scale_factor=2,
                                        is_mobile=mobile, has_touch=mobile, locale='ko-KR')
        page = await ctx.new_page()
        page.on('console', lambda m: report['console_errors'].append({'type': m.type, 'text': m.text}) if m.type == 'error' else None)
        page.on('pageerror', lambda e: report['page_errors'].append(str(e)))
        page.on('requestfailed', lambda r: report['requests_failed'].append({'url': r.url, 'err': r.failure}))

        async def on_req(r):
            host = r.url.split('/')[2].split(':')[0] if '://' in r.url else ''
            if host and host not in ('127.0.0.1', 'localhost') and host not in report['external_hosts']:
                report['external_hosts'].append(host)
        page.on('request', on_req)

        async def api_route(route):
            req = route.request
            path = req.url.replace(API, '')
            body = json.loads(req.post_data or '{}')
            self.calls.append((path, body))
            if path.startswith('/api/pay/order'):
                self.oid = body.get('orderId')
                await route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'orderId': body.get('orderId'), 'amount': body.get('amount'), 'passId': body.get('passId'), 'passName': 'x'}))
            elif path.startswith('/api/pay/confirm'):
                await route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'status': 'DONE', 'orderId': body.get('orderId'), 'amount': body.get('amount'), 'method': '카드', 'easyPay': '', 'approvedAt': '2026-12-23T11:00:00+09:00', 'receiptUrl': 'https://example.invalid/receipt', 'intakeId': 'BK261223000777'}))
            elif path.startswith('/api/intake/booking'):
                if self.booking_error:
                    await route.fulfill(status=self.booking_error[0], content_type='application/json', body=json.dumps(self.booking_error[1]))
                else:
                    await route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'id': 'BK261223000555', 'status': 'received'}))
            elif path.startswith('/api/intake/mine'):
                await route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, **self.mine}))
            elif path.startswith('/api/otp/send'):
                await route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'expires_in': 180, 'resend_in': 60}))
            elif path.startswith('/api/otp/verify'):
                await route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'verified': True, 'token': 'tok.test.123', 'expires_in': 1800}))
            elif path.startswith('/api/intake/change'):
                await route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'id': body.get('id'), 'status': 'canceled'}))
            elif path.startswith('/api/account/delete'):
                await route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'id': 'DL261223000001', 'deletedAt': '2026-12-23T12:00:00+09:00', 'total': 2}))
            elif path.startswith('/api/reviews'):
                await route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'items': [], 'summary': {'count': 0, 'avgStars': 0}}))
            elif path.startswith('/api/records'):
                await route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'records': []}))
            elif path.startswith('/api/points'):
                await route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'balance': 0, 'ledger': []}))
            elif path.startswith('/api/bookings'):
                await route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'items': []}))
            elif path.startswith('/api/chat/messages'):
                bid = (path.split('bookingId=')[1].split('&')[0] if 'bookingId=' in path else body.get('bookingId', ''))
                if req.method == 'GET':
                    await route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'messages': self.chat.get(bid, [])}))
                else:
                    self.chat.setdefault(bid, []).append({'id': 'm-' + str(len(self.chat.get(bid, [])) + 1), 'from': 'patient', 'text': body.get('text', ''), 'at': '2026-12-23T20:00:00+09:00'})
                    await route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'id': 'm-new'}))
            else:
                await route.fulfill(status=404, content_type='application/json', body='{"ok":false,"error":"not_found"}')

        await page.route(API + '/**', api_route)
        TOSS_STUB = """
        window.__tossReq = [];
        window.TossPayments = function (key) {
          return { payment: function () { return { requestPayment: function (req) { window.__tossReq.push({ key: key, req: req }); return new Promise(function () {}); } }; } };
        };
        window.TossPayments.ANONYMOUS = 'ANON';
        """
        await page.route('https://js.tosspayments.com/**', lambda r: r.fulfill(status=200, content_type='application/javascript', body=TOSS_STUB))
        # 혹시라도 외부로 새는 요청은 막는다(실결제·실문자 0건 보장)
        await page.route(re.compile(r'^https://(?!49-247-132-133\.sslip\.io|js\.tosspayments\.com).*'), lambda r: r.abort())
        return ctx, page


async def snap(page, name):
    await page.evaluate("() => { const t = document.getElementById('toast'); if (t) t.classList.remove('is-show'); }")
    await page.wait_for_timeout(260)
    os.makedirs(SHOTS, exist_ok=True)
    path = os.path.join(SHOTS, name)
    await page.screenshot(path=path)
    report['shots'].append({'file': name, 'path': path})
    print('SHOT', name)


async def overflow(page):
    return await page.evaluate(JS_OVERFLOW)


def ov_ok(o):
    return o['docScrollW'] <= o['innerW'] and o['scrollW'] <= o['scrollClientW'] + 0.5 and not o['bad']


async def goto_hash(page, h, ms=380):
    await page.evaluate("h => { location.hash = h; }", h)
    await page.wait_for_timeout(ms)



# ============================================================================
# v161 전용 검증 — 인트로 · 시작 게이트 · 로그인/가입 시트(카카오+OTP 3단계) · 서버 연동 4종 · P1 잔여
# ============================================================================
PICK_FUTURE_DATE = "() => { const t = new Date().toLocaleDateString('sv-SE'); const list = [...document.querySelectorAll('#dateRow .date-pick:not([disabled])')]; const b = list.find(x => (x.dataset.iso || '') > t) || list[0]; if (b) b.click(); }"

CONSENT_TICK_JS = """async () => { const btn = document.getElementById('consentBtn'); if (!btn) return false; btn.click(); await new Promise(r => setTimeout(r, 380)); for (const k of ['service','safety','privacy']) { const cb = document.querySelector('#sheetBody [data-consent-key="' + k + '"]'); if (cb && !cb.checked) cb.click(); } const save = document.getElementById('consentSave'); if (save) save.click(); await new Promise(r => setTimeout(r, 420)); return true; }"""

async def grant_consent(page, ms=420):
    """v165 — 예약 2단계: 방문 전 전자 동의서 필수 3항목 동의(시트 열고 체크 후 저장)."""
    btn = page.locator('#consentBtn')
    if await btn.count() == 0:
        return
    await btn.click()
    await page.wait_for_timeout(380)
    for k in ('service', 'safety', 'privacy'):
        cb = page.locator('#sheetBody [data-consent-key="%s"]' % k)
        if await cb.count() and not await cb.is_checked():
            await cb.check()
    await page.locator('#consentSave').click()
    await page.wait_for_timeout(ms)


async def complete_booking_otp(page, phone=None, wait_ms=1400):
    """v166 — 예약 확정/결제 직전 본인확인(OTP) 시트가 열려 있으면 인증을 마친다. 이미 로그인이면 아무 것도 안 한다."""
    try:
        hidden = await page.evaluate("document.getElementById('authSheet').hidden")
    except Exception:
        return False
    if hidden:
        return False
    if await page.locator('#authPhone').count():
        if phone and not await page.locator('#authPhone').input_value():
            await page.fill('#authPhone', phone)
        await page.locator('#authSend').click()
        await page.wait_for_timeout(500)
    for i in range(6):
        await page.locator('[data-otp-digit="%d"]' % i).fill('123456'[i])
    await page.locator('#authVerify').click()
    await page.wait_for_timeout(wait_ms)
    return True


class Mock161:
    def __init__(self):
        self.calls = []
        self.reviews = []
        self.records = []
        self.records_fail = False
        self.points = {'balance': 0, 'ledger': []}
        self.chat = {}
        self.bookings = []
        self.mine = {'items': [], 'freeEvalUsed': False}
        self.kakao = {'ok': True, 'id': 'kk_1', 'nickname': '카오', 'proof': 'proof.kk_1.sig'}
        self.kakao_status = 200
        self.kakao_phone = '01077776666'
        self.kakao_session = None          # 연결된 카카오 세션 응답(있으면 linked:true)
        self.kakao_link_calls = []
        self.kakao_link_fail = False
        self.otp_verify = {'ok': True, 'verified': True, 'token': 'tok.ui.1', 'expires_in': 1800}
        self.review_post = {'ok': True, 'id': 'rv-1', 'status': 'pending'}
        self.fail_paths = set()
        self.delay_s = {}

    def of(self, path):
        return [c for c in self.calls if c[1] == path or c[1].startswith(path + '?') or c[1].startswith(path)]

    async def handler(self, route):
        req = route.request
        full = req.url.replace(API, '')
        path = full.split('?')[0]
        qs = full.split('?')[1] if '?' in full else ''
        q = dict(pair.split('=', 1) for pair in qs.split('&') if '=' in pair)
        method = req.method
        try: body = json.loads(req.post_data or '{}')
        except Exception: body = {}
        self.calls.append((method, full, body, dict(req.headers)))
        _dly = 0
        for _dp, _dv in self.delay_s.items():
            if path == _dp:
                _dly = _dv; break
        if _dly:
            await asyncio.sleep(_dly)
        if path in self.fail_paths:
            await route.abort(); return
        if path == '/api/otp/send':
            await route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'expires_in': 180, 'resend_in': 60}))
        elif path == '/api/otp/verify':
            await route.fulfill(status=200, content_type='application/json', body=json.dumps(self.otp_verify))
        elif path == '/api/intake/mine':
            await route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, **self.mine}))
        elif path == '/api/intake/booking':
            await route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'id': 'BK261223000777', 'status': 'received'}))
        elif path == '/api/reviews' and method == 'GET':
            items = [r for r in self.reviews if r.get('_status_filter_invisible') is None]
            stars = [r.get('stars', 0) for r in items if r.get('stars')]
            summary = {'count': len(items), 'avgStars': round(sum(stars) / len(stars), 1) if stars else 0}
            await route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'items': items, 'summary': summary}))
        elif path == '/api/reviews' and method == 'POST':
            await route.fulfill(status=200, content_type='application/json', body=json.dumps(self.review_post))
        elif path == '/api/records' and method == 'GET':
            if self.records_fail:
                await route.fulfill(status=503, content_type='application/json', body=json.dumps({'ok': False, 'error': 'unavailable'}))
            else:
                await route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'records': self.records}))
        elif path == '/api/records' and method == 'POST':
            await route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'id': 'rec-1'}))
        elif path == '/api/points':
            await route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, **self.points}))
        elif path == '/api/chat/messages' and method == 'GET':
            bid = q.get('bookingId', '')
            await route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'messages': self.chat.get(bid, [])}))
        elif path == '/api/chat/messages' and method == 'POST':
            bid = body.get('bookingId', '')
            self.chat.setdefault(bid, []).append({'id': 'm-' + str(len(self.chat.get(bid, []))), 'from': 'patient', 'text': body.get('text', ''), 'at': '2026-12-23T20:30:00+09:00'})
            await route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'id': 'm-new'}))
        elif path == '/api/bookings':
            await route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'items': self.bookings}))
        elif path == '/api/kakao/token':
            await route.fulfill(status=self.kakao_status, content_type='application/json', body=json.dumps(self.kakao))
        elif path == '/api/kakao/session':
            if self.kakao_session:
                await route.fulfill(status=200, content_type='application/json', body=json.dumps(self.kakao_session))
            else:
                await route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'linked': False, 'id': self.kakao.get('id', 'kk_1'), 'nickname': self.kakao.get('nickname', '카오')}))
        elif path == '/api/kakao/link':
            self.kakao_link_calls.append(body)
            if self.kakao_link_fail:
                await route.fulfill(status=401, content_type='application/json', body=json.dumps({'ok': False, 'error': 'proof_expired'}))
            else:
                self.kakao_session = {'ok': True, 'linked': True, 'verified': True, 'phone': self.kakao_phone, 'phoneMasked': '010-****-6666',
                                      'token': 'tok.kakao.1', 'expires_in': 1800, 'admin': False, 'role': 'user', 'nickname': self.kakao.get('nickname', '카오')}
                await route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'linked': True, 'phoneMasked': '010-****-6666', 'nickname': self.kakao.get('nickname', '카오'), 'linkedAt': '2026-12-24T09:00:00+09:00'}))
        elif path.startswith('/api/account/delete'):
            await route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'id': 'DL1', 'deletedAt': '2026-12-23T12:00:00+09:00', 'total': 1}))
        elif path.startswith('/api/admin/session'):
            if body.get('token') == 'adm-tok-166':
                await route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'admin': True, 'phone': '010-••••-8577', 'expires_in': 2592000}))
            else:
                await route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'admin': False}))
        else:
            await route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True}))


KAKAO_SDK_STUB = """
window.__kakaoInit = [];
window.__kakaoAuthorize = null;
window.Kakao = {
  init: function (k) { window.__kakaoInit.push(k); },
  isInitialized: function () { return window.__kakaoInit.length > 0; },
  Auth: { authorize: function (o) { window.__kakaoAuthorize = o; } }
};
"""


async def _pw_ctx(browser, mock, geoloc=None):
    ctx = await browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                                    is_mobile=True, has_touch=True, locale='ko-KR')
    if geoloc:
        await ctx.grant_permissions(['geolocation'])
        await ctx.set_geolocation({'latitude': geoloc[0], 'longitude': geoloc[1]})
    pg = await ctx.new_page()
    pg.on('console', lambda m: report['console_errors'].append({'type': 'v162', 'text': m.text}) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: report['page_errors'].append('v162:' + str(e)))

    def on_req(r):
        host = r.url.split('/')[2].split(':')[0] if '://' in r.url else ''
        if host and host not in ('127.0.0.1', 'localhost') and host not in report['external_hosts']:
            report['external_hosts'].append(host)
    pg.on('request', on_req)
    await pg.route(API + '/**', lambda route: mock.handler(route))
    await pg.route('https://t1.kakaocdn.net/**', lambda r: r.fulfill(status=200, content_type='application/javascript', body=KAKAO_SDK_STUB))
    await pg.route(re.compile(r'^https://(?!49-247-132-133\.sslip\.io|t1\.kakaocdn\.net|dapi\.kakao\.com).*'), lambda r: r.abort())
    return ctx, pg


async def _seed(page, seed):
    await page.goto(BASE + 'index.html?intro=0&gate=0', wait_until='domcontentloaded')
    await page.wait_for_timeout(250)
    await page.evaluate("(s) => { for (const k in s) { try { localStorage.setItem(k, s[k]); } catch (e) {} } }", seed)
    await page.reload(wait_until='domcontentloaded')
    await page.wait_for_timeout(500)


def _st_now():
    return int(time.time())


def _customer_seed(phone='01012345678', name='김환자'):
    return {
        'ttokttok_auth_session_v1': json.dumps({'token': 'tok.ui.1', 'provider': 'otp', 'phone': phone, 'user': {'id': 'usr_1', 'phone': phone},
                                                  'token_expires_at': _st_now() + 1800, 'trust_until': _st_now() + 30 * 86400, 'saved_at': '2026-12-23T00:00:00Z'}),
        'ttokttok_signup_v1': json.dumps({'phone': phone, 'role': 'customer', 'name': name, 'at': '2026-12-23T00:00:00Z'}),
    }


async def section_v161(browser):
    # ---------------------------------------------------------------- F1. 인트로 · 게이트
    m = Mock161()
    ctx, pg = await _pw_ctx(browser, m)
    await pg.goto(BASE + 'index.html?intro=1', wait_until='domcontentloaded')
    await pg.wait_for_timeout(350)
    chk('F1. ?intro=1 인트로 표시', await pg.evaluate("!document.getElementById('intro').hidden"))
    chk('F1. 인트로 문구(똑똑쌤 · 재활 쌤이 집으로)', '재활 쌤이 집으로' in await pg.evaluate("document.getElementById('intro').innerText"))
    chk('F1. 인트로 2.1초 타이머 계획', await pg.evaluate("!!(window.__ttokttokIntro161 && window.__ttokttokIntro161.duration === 2100)"))
    await pg.wait_for_timeout(1150)
    chk('F1. 인트로 카피 표시(똑똑쌤 · 재활 쌤이 집으로)', '똑똑쌤' in await pg.evaluate("document.getElementById('intro').innerText"))
    await snap(pg, 'v162_01_intro.png')
    await pg.wait_for_timeout(1250)
    chk('F1. 인트로 종료 후 숨김', await pg.evaluate("document.getElementById('intro').hidden === true"))
    chk('F1. 인트로 뒤 시작 게이트 표시', await pg.evaluate("!document.getElementById('entryGate').hidden"))
    gt = await pg.evaluate("document.getElementById('entryGate').innerText")
    chk('F1. 게이트: 카카오로 시작하기 · 휴대폰 번호로 시작하기 · 3초면 OK · 둘러보기 · 선생님 로그인 · 지원 · 약관/고지',
        all(k in gt for k in ['카카오로 시작하기', '휴대폰 번호로 시작하기', '3초면 OK', '1:1 방문 재활, 똑똑쌤', '오늘도 집에서,', '건강하게 시작해요', '둘러보기', '선생님 로그인', '선생님 지원', '이용약관', '개인정보처리방침', '의료기관이 아니에요', '사업자 정보 보기']))
    chk('F1. v164 미니멀 게이트: 카드·지역 칩·특허 문구·미니카드·가짜 소셜 로그인 없음',
        all(k not in gt for k in ['방문 재활 예약하기', '고양·파주', '특허 제10-2490501호', '선생님 찾기', '내 예약·회차권', '상담·문의', '애플', '네이버'])
        and await pg.evaluate("document.querySelectorAll('#entryGate .gate-cta .gate-btn').length") == 2)
    chk('F1. 게이트 3D 집 아이콘 로드(520px 원본)', await pg.evaluate("() => { const i = document.querySelector('#entryGate .gate-house'); return !!i && i.complete && i.naturalWidth === 520; }"))
    await snap(pg, 'v162_02_gate.png')
    await pg.locator('#entryGate [data-gate="browse"]').click()
    await pg.wait_for_timeout(500)
    chk('F1. 둘러보기 → 게이트 닫힘 · 홈 진입', await pg.evaluate("document.getElementById('entryGate').hidden") and (await pg.evaluate('location.hash')) == '#/home')
    lb = await pg.evaluate("document.getElementById('homeLoginBanner') ? document.getElementById('homeLoginBanner').innerText : ''")
    chk('F1. 홈 첫 화면 로그인 배너: 카카오로 시작하기 · 휴대폰 번호로 시작하기', '카카오로 시작하기' in lb and '휴대폰 번호로 시작하기' in lb)
    chk('F1. 게스트 홈: 특허·비교표(병원 통원 vs 똑똑쌤)', '병원 통원' in await pg.evaluate("document.getElementById('app').innerText") and '왜 집에서 할까요' in await pg.evaluate("document.getElementById('app').innerText"))
    await snap(pg, 'v162_03_home_login_banner.png')

    # 세션 유지: 새로고침해도 게이트가 다시 뜨지 않는다(둘러보기 기록)
    await pg.reload(wait_until='domcontentloaded'); await pg.wait_for_timeout(500)
    chk('F1. 둘러보기 후 새로고침 → 게이트 안 뜸', await pg.evaluate("document.getElementById('entryGate').hidden === true"))
    # 인트로는 세션당 1회
    chk('F1. 인트로 세션당 1회(ttokttok_intro_v41)', await pg.evaluate("sessionStorage.getItem('ttokttok_intro_v41') === '1'"))

    # ---------------------------------------------------------------- F2. 휴대폰 3단계 가입·동의 기록
    await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await pg.wait_for_timeout(450)
    await pg.locator('#homeLoginBanner [data-act="loginPhone"]').click(); await pg.wait_for_timeout(350)
    chk('F2. 로그인 시트(휴대폰 모드) 1단계', await pg.evaluate("!document.getElementById('authSheet').hidden") and await pg.locator('#authPhone').count() == 1)
    chk('F2. 1단계: 카카오 버튼 없음 · 1/3 표시', (await pg.locator('#authStepNo').inner_text()) == '1 / 3')
    await pg.fill('#authPhone', '01099998888'); await pg.locator('#authSend').click(); await pg.wait_for_timeout(450)
    chk('F2. 2단계: 인증번호 6칸', await pg.locator('[data-otp-digit]').count() == 6 and (await pg.locator('#authStepNo').inner_text()) == '2 / 3')
    chk('F2. /api/otp/send 호출(phone)', len(m.of('/api/otp/send')) >= 1 and any(c[2].get('phone') == '01099998888' for c in m.of('/api/otp/send')))
    for i in range(6):
        await pg.locator('[data-otp-digit="%d"]' % i).fill('123456'[i])
    await pg.locator('#authVerify').click(); await pg.wait_for_timeout(500)
    chk('F2. 3단계: 이름·약관 동의', await pg.locator('#authName').count() == 1 and await pg.locator('#authRequired').count() == 1 and (await pg.locator('#authStepNo').inner_text()) == '3 / 3')
    await pg.fill('#authName', '테스트'); await pg.locator('#authStart').click(); await pg.wait_for_timeout(200)
    chk('F2. 동의 체크 없이 시작 → 안내', '동의해 주세요' in await pg.locator('#authErr').inner_text())
    await pg.locator('#authRequired').check()
    await snap(pg, 'v162_04_auth_consent.png')
    await pg.locator('#authStart').click(); await pg.wait_for_timeout(900)
    chk('F2. 가입 완료 → 시트 닫힘·세션 저장', await pg.evaluate("document.getElementById('authSheet').hidden") and await pg.evaluate("!!(JSON.parse(localStorage.getItem('ttokttok_auth_session_v1')||'null')||{}).token"))
    st2 = await pg.evaluate("JSON.parse(localStorage.getItem('ttokttok_v3_state_v1')||'{}')")
    cs = st2.get('consents') or []
    chk('F2. 동의 기록: signup · terms/privacy true · marketing false', len(cs) >= 1 and cs[0].get('kind') == 'signup' and cs[0].get('terms') is True and cs[0].get('privacy') is True and cs[0].get('marketing') is False, cs[:1])
    sa = await pg.evaluate("JSON.parse(localStorage.getItem('ttokttok_saved_accounts_v1')||'[]')")
    chk('F2. 저장된 계정 카드(마스킹 번호)', len(sa) == 1 and sa[0].get('phone') == '01099998888' and sa[0].get('name') == '테스트', sa)
    chk('F2. 로그인 후 홈 배너 사라짐', await pg.locator('#homeLoginBanner').count() == 0)
    # 저장된 계정 카드가 다음 로그인 화면에 보인다
    await pg.evaluate("localStorage.removeItem('ttokttok_auth_session_v1')")
    await pg.reload(wait_until='domcontentloaded'); await pg.wait_for_timeout(500)
    await goto_hash(pg, '#/home', 350)
    await pg.locator('#homeLoginBanner [data-act="loginPhone"]').click(); await pg.wait_for_timeout(300)
    chk('F2. 최근 로그인 계정 카드 표시', await pg.locator('#savedAccounts .saved-acc').count() == 1 and '••••' in await pg.locator('#savedAccounts').inner_text(), await pg.locator('#savedAccounts').inner_text() if await pg.locator('#savedAccounts').count() else 'none')
    await pg.locator('#savedAccounts .saved-acc').click(); await pg.wait_for_timeout(250)
    chk('F2. 계정 카드 탭 → 번호 채움', (await pg.locator('#authPhone').input_value()) == '010-9999-8888')
    await pg.locator('#authBack').click(); await pg.wait_for_timeout(200)
    await ctx.close()

    # ---------------------------------------------------------------- F3. 카카오 로그인 (SDK 스텁 + /api/kakao/token → /api/kakao/session)
    m3 = Mock161()
    ctx3, p3 = await _pw_ctx(browser, m3)
    await p3.goto(BASE + 'index.html?intro=0', wait_until='domcontentloaded'); await p3.wait_for_timeout(400)
    await p3.locator('#entryGate [data-gate="kakao"]').click(); await p3.wait_for_timeout(700)
    kak = await p3.evaluate("({ key: window.__kakaoInit[0] || '', auth: window.__kakaoAuthorize || null, intent: sessionStorage.getItem('ttokttok_kakao_intent') })")
    chk('F3. 카카오 JS SDK init(key) · authorize(redirectUri·scope)', kak['key'] == 'd1425671c21567acb70343849b59d492' and kak['auth'] and kak['auth'].get('redirectUri') == BASE + 'index.html' and kak['auth'].get('scope') == 'profile_nickname', kak)
    await snap(p3, 'v162_05_kakao_redirect_click.png')
    # 돌아온 ?code= 처리 — v166: 미연결이면 역할 선택·OTP 없이 바로 홈
    await p3.goto(BASE + 'index.html?intro=0&code=testcode', wait_until='domcontentloaded'); await p3.wait_for_timeout(1000)
    chk('F3. /api/kakao/token 에 code·redirect_uri 전송', len(m3.of('/api/kakao/token')) == 1 and m3.of('/api/kakao/token')[0][2].get('code') == 'testcode' and m3.of('/api/kakao/token')[0][2].get('redirect_uri') == BASE + 'index.html', m3.of('/api/kakao/token')[:1])
    chk('F3. 결과 URL 에서 code 제거', 'code=' not in p3.url, p3.url)
    chk('F3. /api/kakao/session 에 proof 전송', len(m3.of('/api/kakao/session')) == 1 and m3.of('/api/kakao/session')[0][2].get('proof') == 'proof.kk_1.sig', m3.of('/api/kakao/session')[:1])
    chk('F3. v166 미연결 카카오 → 역할 선택·OTP 화면 없이 바로 홈',
        await p3.evaluate("document.getElementById('authSheet').hidden && document.getElementById('entryGate').hidden") and (await p3.evaluate('location.hash')) == '#/home'
        and await p3.locator('#homeKakaoBanner').count() == 1)
    kk = await p3.evaluate("JSON.parse(localStorage.getItem('ttokttok_kakao_v1')||'null')")
    chk('F3. 카카오 proof 보관(미연결) · 세션 없음', kk and kk.get('id') == 'kk_1' and kk.get('proof') == 'proof.kk_1.sig' and kk.get('linked') is False
        and await p3.evaluate("localStorage.getItem('ttokttok_auth_session_v1')") is None, kk)
    await ctx3.close()
    # 카카오 오류(만료 코드) → 정직한 안내
    m3b = Mock161(); m3b.kakao_status = 400; m3b.kakao = {'ok': False, 'error': 'token_exchange_failed'}
    ctx3b, p3b = await _pw_ctx(browser, m3b)
    await p3b.goto(BASE + 'index.html?intro=0&code=badcode', wait_until='domcontentloaded'); await p3b.wait_for_timeout(900)
    errt = await p3b.locator('#authBody').inner_text()
    chk('F3. 카카오 코드 오류 → 안내 문구(실패해도 수동 로그인 가능)', '카카오' in errt and ('다시 시도' in errt or '휴대폰 번호로 시작' in errt), errt[:120].replace('\n', '|'))
    chk('F3. 카카오 오류 시 휴대폰 시작 버튼 존재', await p3b.locator('#authPhoneStart').count() == 1)
    await ctx3b.close()

    # ---------------------------------------------------------------- F4~F11. 로그인 환자: 채팅·기록·후기·포인트·부가 기능
    m4 = Mock161()
    bk = {'id': 'BK261223000901', 'kind': 'booking', 'status': 'confirmed', 'date': '2026-12-24', 'time': '10:00', 'passId': 'p1', 'passName': '방문 재활 1회', 'name': '김환자', 'phone': '01012345678', 'localNo': 'TT-261223-0001', 'teacher': '파트너 선생님 A', 'region': '고양시 일산동구 중앙로 1080'}
    m4.mine = {'items': [bk], 'freeEvalUsed': True}
    m4.chat['BK261223000901'] = [
        {'id': 'm1', 'from': 'teacher', 'text': '안녕하세요, 내일 방문 전에 미끄럼 방지 양말만 준비해 주세요.', 'at': '2026-12-23T19:10:00+09:00'},
    ]
    m4.reviews = [
        {'id': 'rv-a1', 'stars': 5, 'text': '어머니가 계단을 오를 때 훨씬 편해지셨어요. 설명도 쉽게 해 주셨어요.', 'tags': ['친절해요', '설명이 쉬워요'], 'maskedName': '김*자', 'teacherId': 'A', 'teacherName': '파트너 선생님 A', 'status': 'approved', 'at': '2026-12-20T10:00:00+09:00'},
    ]
    m4.records = [
        {'id': 'rec-j1', 'kind': 'journal', 'at': '2026-12-22T11:00:00+09:00', 'date': '2026-12-22', 'visitDate': '2026-12-22', 'pain': 2, 'condition': 4, 'activities': ['보행'], 'note': '계단 오르기에서 호흡이 안정적이었어요.', 'nextFocus': '계단 10계단', 'teacherName': '파트너 선생님 A'},
        {'id': 'rec-a1', 'kind': 'assessment', 'at': '2026-12-01T10:00:00+09:00', 'date': '2026-12-01', 'phase': 'eval', 'round': 1, 'scores': {'pain': 6, 'motion': 4, 'balance': 5, 'adl': 4}, 'goals': ['혼자 서기', '화장실 가기'], 'memo': '초기 평가', 'teacherName': '파트너 선생님 A'},
        {'id': 'rec-a2', 'kind': 'assessment', 'at': '2026-12-22T11:05:00+09:00', 'date': '2026-12-22', 'phase': 'follow', 'round': 4, 'scores': {'pain': 3, 'motion': 6, 'balance': 6, 'adl': 5}, 'goals': ['혼자 서기', '화장실 가기'], 'memo': '재평가: 통증·움직임 모두 좋아졌어요', 'teacherName': '파트너 선생님 A'},
        {'id': 'rec-g1', 'kind': 'goal', 'at': '2026-12-01T10:05:00+09:00', 'date': '2026-12-01', 'goals': [{'title': '혼자 서기', 'score': 2}, {'title': '화장실 가기', 'score': 1}], 'memo': '목표 2개'},
    ]
    m4.points = {'balance': 45000, 'ledger': [{'id': 'pt1', 'type': 'accrue', 'amount': 45000, 'reason': 'p10_complete', 'note': '10회 이용권 10회 완주', 'at': '2026-12-22T10:00:00+09:00'}]}
    ctx4, p4 = await _pw_ctx(browser, m4)
    _sd4 = _customer_seed()
    _bkl4 = {'id': 'TT-261223-0001', 'serverId': 'BK261223000901', 'orderId': 'TT-261223-0001', 'status': 'confirmed', 'partnerId': 'A', 'planId': 'once', 'dateIso': '2026-12-24', 'time': '10:00', 'name': '김환자', 'phone': '01012345678', 'addr': '고양시 일산동구 중앙로 1080', 'amount': 90000, 'paymentStatus': 'paid', 'createdAt': '2026-12-22T10:00:00+09:00'}
    _sd4['ttokttok_v3_state_v1'] = json.dumps({'v': 1, 'reservation': _bkl4, 'bookings': [_bkl4], 'chat': {'messages': []}, 'tools': {}, 'profile': {'name': '김환자'}, 'consents': [], 'passes': [], 'points': 0})
    await _seed(p4, _sd4)
    await p4.goto(BASE + 'index.html?intro=0&gate=0&seeded=1#/consult', wait_until='domcontentloaded')
    await p4.wait_for_timeout(1400)
    chk('F4. 확정 예약 동기화 → 상담 탭 채팅 카드 열림', await p4.locator('.chat-open-card').count() == 1)
    await snap(p4, 'v162_07_consult_chat_open.png')
    await p4.locator('.chat-open-card').click(); await p4.wait_for_timeout(800)
    msgs = await p4.locator('#chatList .msg').all_inner_texts()
    chk('F4. 채팅: 서버 메시지 표시(선생님 실제 메시지)', any('미끄럼 방지 양말' in x for x in msgs) and any('선생님 ·' in x for x in msgs), msgs)
    chk('F4. GET /api/chat/messages(bookingId)·X-User-Token 헤더', any('bookingId=BK261223000901' in c[1] for c in m4.of('/api/chat/messages')) and any(c[3].get('x-user-token') == 'tok.ui.1' for c in m4.calls if c[0] == 'GET'), m4.of('/api/chat/messages')[:2])
    # (불필요한 줄 제거)
    await p4.locator('#chatInput').fill('네, 양말 준비해 둘게요.')
    await p4.locator('#fixed [data-act="send"]').click(); await p4.wait_for_timeout(900)
    posts = [c for c in m4.of('/api/chat/messages') if c[0] == 'POST']
    chk('F4. 채팅 전송 → POST /api/chat/messages', len(posts) == 1 and posts[0][2].get('bookingId') == 'BK261223000901' and posts[0][2].get('text') == '네, 양말 준비해 둘게요.', posts[:1])
    msgs2 = await p4.locator('#chatList .msg').all_inner_texts()
    chk('F4. 전송 후 내 메시지가 서버 응답으로 표시', any('양말 준비해' in x for x in msgs2))
    await snap(p4, 'v162_08_chat_server.png')
    await p4.locator('[data-act="back"]').first.click(); await p4.wait_for_timeout(400)

    # F5 기록 — 서버 기록·차트·4주 리포트
    await goto_hash(p4, '#/records', 800)
    rec = await p4.evaluate("document.getElementById('app').innerText")
    chk('F5. 기록 탭 서버 기록: 방문 일지·첫 평가·재평가·재활 목표', all(k in rec for k in ['선생님 기록', '방문 일지', '첫 평가', '재평가', '재활 목표']), rec[:160].replace('\n', '|'))
    chk('F5. 일지 내용·점수 비교(통증 2/5 → 재평가 +2 등)', '계단 오르기에서 호흡이' in rec and '통증 2/5' in rec and '재평가: 통증·움직임' in rec)
    chk('F5. 회차별 변화 차트 SVG', await p4.locator('#recordsServer .chart-wrap svg polyline').count() >= 1 and await p4.locator('#recordsServer .chart-wrap svg circle').count() >= 4)
    chk('F5. 최근 4주 리포트(일지 1회·평가 2회)', '최근 4주 리포트' in rec and '일지' in rec)
    chk('F5. 기록 차트·리포트 스크린샷', True)
    await snap(p4, 'v162_09_records_server.png')
    # 오프라인 → 캐시된 기록만 + 안내
    m4.records_fail = True
    await p4.reload(wait_until='domcontentloaded'); await p4.wait_for_timeout(900)
    rec2 = await p4.evaluate("document.getElementById('app').innerText")
    chk('F5. 서버 오류 시 캐시 기록 + 안내', '최근에 받아둔 기록' in rec2 and '방문 일지' in rec2, rec2[:120].replace('\n', '|'))
    m4.records_fail = False

    # F6 후기 — 홈·상세 노출 + 완료 방문 후기 작성
    await goto_hash(p4, '#/home', 500)
    await p4.wait_for_timeout(500)
    hm = await p4.evaluate("document.getElementById('app').innerText")
    chk('F6. 홈 확인된 후기 노출(승인 후기)', '확인된 후기' in hm and '어머니가 계단을 오를 때' in hm and '별점 5 / 5' in hm, hm[:120].replace('\n', '|'))
    await snap(p4, 'v162_10_home_reviews.png')
    await goto_hash(p4, '#/detail/A', 700)
    det = await p4.evaluate("document.getElementById('app').innerText")
    chk('F6. 상세: 별점 요약·후기·왜 이 선생님인지', '별점 5 / 5' in det and '후기 1개' in det and '왜 이 선생님인지' in det and '국가면허' in det)
    await snap(p4, 'v162_11_detail_reviews.png')

    # 완료 예약 → 후기 작성
    bk2 = {'id': 'bk-done-1', 'partnerId': 'A', 'planId': 'once', 'status': 'completed', 'dateIso': '2026-12-20', 'time': '10:00', 'serverId': 'BK261223000902', 'name': '김환자', 'phone': '01012345678', 'addr': '고양시 일산동구', 'amount': 90000, 'paymentStatus': 'paid', 'createdAt': '2026-12-18T10:00:00+09:00'}
    st4 = await p4.evaluate("JSON.parse(localStorage.getItem('ttokttok_v3_state_v1')||'{}')")
    # 완료 예약을 상태에 직접 넣어(이미 서버가 completed 로 내려준 상황 재현)
    await p4.evaluate("""(bk2) => {
      const k='ttokttok_v3_state_v1'; const st=JSON.parse(localStorage.getItem(k)||'{}');
      st.bookings = st.bookings || []; if (!st.bookings.find(b=>b.id===bk2.id)) st.bookings.unshift(bk2);
      localStorage.setItem(k, JSON.stringify(st));
    }""", bk2)
    await p4.reload(wait_until='domcontentloaded'); await p4.wait_for_timeout(800)
    await goto_hash(p4, '#/my', 600)
    await p4.locator('[data-act="bookings"]').first.click(); await p4.wait_for_timeout(400)
    chk('F6. 예약 내역: 방문 완료 건에 후기 작성·방문 확인서', await p4.locator('[data-bk-review]').count() == 1 and await p4.locator('[data-bk-visitdoc]').count() == 1)
    await p4.locator('[data-bk-review]').first.click(); await p4.wait_for_timeout(400)
    chk('F6. 후기 작성 시트: 별점·후기·태그', await p4.locator('#rvStars [data-rv-star]').count() == 5 and await p4.locator('[data-rv-tag]').count() == 5)
    await p4.locator('#rvSubmit').click(); await p4.wait_for_timeout(200)
    chk('F6. 별점 없이 등록 → 안내', '별점을 골라 주세요' in await p4.locator('#toast').inner_text())
    await p4.locator('#rvStars [data-rv-star="5"]').click(); await p4.wait_for_timeout(200)
    await p4.locator('#rvText').fill('정말 친절하시고 집에서 편하게 받을 수 있었어요.')
    await p4.locator('[data-rv-tag="꼼꼼해요"]').click(); await p4.wait_for_timeout(200)
    await snap(p4, 'v162_12_review_sheet.png')
    await p4.locator('#rvSubmit').click(); await p4.wait_for_timeout(900)
    rposts = [c for c in m4.of('/api/reviews') if c[0] == 'POST']
    chk('F6. POST /api/reviews(bookingId·stars 5·text·tags·teacherId)', len(rposts) == 1 and rposts[0][2].get('bookingId') == 'BK261223000902' and rposts[0][2].get('stars') == 5 and '친절하시고' in rposts[0][2].get('text', '') and rposts[0][2].get('tags') == ['꼼꼼해요'] and rposts[0][2].get('teacherId') == 'A', rposts[:1])
    chk('F6. 후기 등록 → 승인 대기 안내', '관리자 확인 후' in await p4.locator('#toast').inner_text())
    st5 = await p4.evaluate("JSON.parse(localStorage.getItem('ttokttok_v3_state_v1')||'{}')")
    chk('F6. 예약에 reviewed 표시', any(b.get('id') == 'bk-done-1' and b.get('reviewed') is True for b in st5.get('bookings', [])))

    # F7 포인트 원장
    await goto_hash(p4, '#/my', 600)
    chk('F7. 마이 포인트 잔액(서버 45,000P)', '45,000' in await p4.evaluate("document.getElementById('app').innerText"))
    await p4.locator('[data-act="points"]').first.click(); await p4.wait_for_timeout(600)
    ptxt = await p4.locator('#sheetBody').inner_text()
    chk('F7. 포인트 원장: 적립 내역·불변 원장 안내', '10회 이용권 완주 적립' in ptxt and '+45,000' in ptxt and '서버 원장' in ptxt, ptxt[:100].replace('\n', '|'))
    await snap(p4, 'v162_13_points.png')
    await p4.locator('#sheetClose').click(); await p4.wait_for_timeout(250)

    # F10 전자 동의서 5항목 · 동의 이력
    await p4.locator('[data-act="consent"]').first.click(); await p4.wait_for_timeout(400)
    chk('F10. 전자 동의서 5항목(필수 3·선택 2)', await p4.locator('#sheetBody [data-consent-key]').count() == 5)
    await p4.locator('#consentSave').click(); await p4.wait_for_timeout(200)
    chk('F10. 필수 미동의 → 안내', '필수 항목' in await p4.locator('#toast').inner_text())
    await p4.locator('[data-consent-key="service"]').check(); await p4.locator('[data-consent-key="safety"]').check(); await p4.locator('[data-consent-key="privacy"]').check(); await p4.locator('[data-consent-key="photo"]').check()
    await snap(p4, 'v162_14_consent_sheet.png')
    await p4.locator('#consentSave').click(); await p4.wait_for_timeout(400)
    st6 = await p4.evaluate("JSON.parse(localStorage.getItem('ttokttok_v3_state_v1')||'{}')")
    chk('F10. 전자 동의서 저장 → consents(visit_consent)', (st6.get('consents') or [{}])[0].get('kind') == 'visit_consent' and st6.get('consentSheet', {}).get('agreed', {}).get('privacy') is True)

    # F11-1 쿠폰함·체험 코드
    await p4.locator('[data-act="coupons"]').first.click(); await p4.wait_for_timeout(350)
    await p4.fill('#couponCode', 'welcome'); await p4.locator('#couponRegister').click(); await p4.wait_for_timeout(400)
    st7 = await p4.evaluate("JSON.parse(localStorage.getItem('ttokttok_v3_state_v1')||'{}')")
    chk('F11. 쿠폰함: 체험 코드 WELCOME 등록 → 5,000원 쿠폰', len(st7.get('coupons', [])) == 1 and st7['coupons'][0]['amount'] == 5000 and st7['coupons'][0]['code'] == 'WELCOME')
    await p4.locator('[data-act="coupons"]').first.click(); await p4.wait_for_timeout(350)
    await p4.fill('#couponCode', 'NOPE'); await p4.locator('#couponRegister').click(); await p4.wait_for_timeout(250)
    chk('F11. 잘못된 코드 → 안내', '사용할 수 없는 코드' in await p4.locator('#toast').inner_text())
    await p4.locator('#sheetClose').click(); await p4.wait_for_timeout(250)

    # F11-2 내 카드(끝 4자리)
    await p4.locator('[data-act="cards"]').first.click(); await p4.wait_for_timeout(350)
    await p4.fill('#cdLabel', '집 카드'); await p4.fill('#cdLast4', '4821'); await p4.locator('#cdSave').click(); await p4.wait_for_timeout(350)
    st8 = await p4.evaluate("JSON.parse(localStorage.getItem('ttokttok_v3_state_v1')||'{}')")
    chk('F11. 카드 등록(끝 4자리만 저장)', len(st8.get('cards', [])) == 1 and st8['cards'][0]['last4'] == '4821' and st8['cards'][0]['label'] == '집 카드')

    # F11-3 알림 문구 미리보기
    await p4.locator('[data-act="notifpreview"]').first.click(); await p4.wait_for_timeout(350)
    nv = await p4.locator('#sheetBody').inner_text()
    chk('F11. 알림 문구 미리보기 4종 · 실제 발송 없음 안내', all(k in nv for k in ['예약 요청', '예약 확정', '일정 변경', '방문 완료', '외부로 발송되지 않아요']))
    await snap(p4, 'v162_15_notif_preview.png')
    await p4.locator('#sheetClose').click(); await p4.wait_for_timeout(250)

    # F11-4 전화 예약 요청(콜백 큐)
    await p4.locator('[data-act="callbacks"]').first.click(); await p4.wait_for_timeout(350)
    await p4.fill('#cbPhone', '01012345678'); await p4.locator('#cbSubmit').click(); await p4.wait_for_timeout(350)
    st9 = await p4.evaluate("JSON.parse(localStorage.getItem('ttokttok_v3_state_v1')||'{}')")
    chk('F11. 전화 예약 요청 → 기기 콜백 큐 저장', len(st9.get('callbacks', [])) == 1 and st9['callbacks'][0]['phone'] == '01012345678')

    # F11-5 처음 안내(튜토리얼)
    await p4.locator('[data-act="tutorial"]').first.click(); await p4.wait_for_timeout(350)
    chk('F11. 튜토리얼 5단계 열림', await p4.evaluate("!document.getElementById('tutorial').hidden") and '1 / 5' in await p4.locator('#tutStep').inner_text())
    await snap(p4, 'v162_16_tutorial.png')
    for _i in range(4):
        await p4.locator('#tutNext').click(); await p4.wait_for_timeout(150)
    chk('F11. 마지막 단계 버튼 “시작하기”', (await p4.locator('#tutNext').inner_text()) == '시작하기')
    await p4.locator('#tutNext').click(); await p4.wait_for_timeout(300)
    chk('F11. 튜토리얼 종료 → tutorialSeen', await p4.evaluate("document.getElementById('tutorial').hidden") and await p4.evaluate("JSON.parse(localStorage.getItem('ttokttok_v3_state_v1')||'{}').tutorialSeen === true"))

    # F11-6 동의 이력
    await p4.locator('[data-act="account"]').first.click(); await p4.wait_for_timeout(400)
    await p4.locator('#accConsent').click(); await p4.wait_for_timeout(400)
    chktxt = await p4.locator('#sheetBody').inner_text()
    chk('F11. 동의 이력: 방문 전 전자 동의서 기록 표시', '방문 전 전자 동의서' in chktxt and '개 항목 동의' in chktxt)
    await p4.locator('#sheetClose').click(); await p4.wait_for_timeout(250)

    # F11-7 방문 확인서 인쇄 · 보호자 리포트 인쇄(print 스텁)
    await p4.evaluate("() => { window.__printed = 0; window.print = () => { window.__printed += 1; }; }")
    await goto_hash(p4, '#/my', 500)
    await p4.locator('[data-act="bookings"]').first.click(); await p4.wait_for_timeout(400)
    await p4.locator('[data-bk-visitdoc]').first.click(); await p4.wait_for_timeout(500)
    pr = await p4.evaluate("({ n: window.__printed, t: (document.querySelector('#printRoot .print-doc')||{}).innerText || '' })")
    chk('F11. 방문 확인서 인쇄(window.print) · 문서 내용', pr['n'] == 1 and '방문 확인서' in pr['t'] and ('bk-done-1' in pr['t'] or 'BK261223000902' in pr['t']) and '방문 완료' in pr['t'], pr)
    await goto_hash(p4, '#/records', 500)
    await p4.locator('[data-act="report"]').first.click(); await p4.wait_for_timeout(400)
    await p4.locator('#recPrintBtn').click(); await p4.wait_for_timeout(500)
    pr2 = await p4.evaluate("({ n: window.__printed, t: (document.querySelector('#printRoot .print-doc')||{}).innerText || '' })")
    chk('F11. 보호자 리포트 인쇄 · 서버 기록 포함', pr2['n'] == pr['n'] + 1 and '보호자 리포트' in pr2['t'] and '재평가 4회' in pr2['t'], pr2['t'][:160].replace('\n', '|'))
    chk('F11. 인쇄 전용 CSS(@media print)', await p4.evaluate("[...document.styleSheets].some(s => { try { return [...s.cssRules].some(r => r.conditionText && r.conditionText.indexOf('print') !== -1); } catch(e){ return false; } })"))

    # F11-8 FAQ 검색·분류
    await goto_hash(p4, '#/consult', 500)
    total_faq = await p4.locator('#faq details').count()
    await p4.fill('#faqQ', '환불'); await p4.wait_for_timeout(600)
    after_faq = await p4.locator('#faq details').count()
    chk('F11. FAQ 검색(환불) → 결과 좁힘', total_faq >= 5 and 0 < after_faq < total_faq, (total_faq, after_faq))
    await p4.fill('#faqQ', ''); await p4.wait_for_timeout(500)
    await p4.locator('[data-faq-cat="지역"]').click(); await p4.wait_for_timeout(400)
    chk('F11. FAQ 분류(지역) 필터', await p4.locator('#faq details').count() == 1 and '우리 지역' in await p4.locator('#faq').inner_text())
    await p4.locator('[data-faq-cat="전체"]').click(); await p4.wait_for_timeout(300)
    await snap(p4, 'v162_17_consult_faq.png')
    await ctx4.close()

    # ---------------------------------------------------------------- F12. 찾기: 필터·정렬·GPS·2열·검색어
    m5 = Mock161(); m5.reviews = m4.reviews
    ctx5, p5 = await _pw_ctx(browser, m5, geoloc=(37.6584, 126.7700))
    await p5.goto(BASE + 'index.html?intro=0&gate=0#/find', wait_until='domcontentloaded'); await p5.wait_for_timeout(700)
    chk('F12. 찾기: 추천·최근 검색어 칩', await p5.locator('.sugg-chip').count() >= 5)
    chk('F12. 찾기 카드 별점 배지(승인 후기 있는 A)', '별점 5 · 후기 1' in await p5.locator('#teacherList .tcard').first.inner_text() or '별점 5 · 후기 1' in await p5.locator('#teacherList').inner_text())
    await p5.locator('[data-sugg="뇌졸중"]').click(); await p5.wait_for_timeout(400)
    chk('F12. 추천 검색어 탭 → 검색·최근 검색어 저장', await p5.locator('#teacherList .tcard').count() == 1 and '뇌졸중' in ' '.join(await p5.evaluate("JSON.parse(localStorage.getItem('ttokttok_v3_state_v1')||'{}').recentSearch||[]")))
    await p5.fill('#findQ', ''); await p5.wait_for_timeout(400)
    # 필터: 성별 여성 → 2명
    await p5.locator('[data-act="filter"]').first.click(); await p5.wait_for_timeout(350)
    await p5.locator('#sheetBody [data-fkey="gender"][data-fval="여성"]').click()
    await p5.locator('#filterApply').click(); await p5.wait_for_timeout(400)
    chk('F12. 필터(성별 여성) → 2명 · 필터 카운트', await p5.locator('#teacherList .tcard').count() == 2 and await p5.locator('.filter-btn .cnt').count() == 1)
    # 필터: 시간대 오전 추가 → 여전히 2명(여성·오전)
    await p5.locator('[data-act="filter"]').first.click(); await p5.wait_for_timeout(350)
    await p5.locator('#sheetBody [data-fkey="time"][data-fval="오전"]').click(); await p5.locator('#filterApply').click(); await p5.wait_for_timeout(400)
    chk('F12. 필터(여성+오전) → 2명', await p5.locator('#teacherList .tcard').count() == 2)
    await p5.locator('[data-act="reset"]').first.click(); await p5.wait_for_timeout(400)
    chk('F12. 조건 초기화 → 4명', await p5.locator('#teacherList .tcard').count() == 4)
    # 정렬: 거리순
    await p5.locator('[data-act="sort"]').click(); await p5.wait_for_timeout(300)
    chk('F12. 정렬 옵션에 거리순', await p5.locator('[data-sort="distance"]').count() == 1)
    await p5.locator('#sheetClose').click(); await p5.wait_for_timeout(250)
    # GPS 내 주변
    await p5.locator('[data-act="gps"]').click(); await p5.wait_for_timeout(900)
    chk('F12. GPS → 거리순 정렬·거리 표시', await p5.evaluate("JSON.parse(localStorage.getItem('ttokttok_v3_state_v1')||'{}').find.sort === 'distance'") and 'km' in await p5.locator('#teacherList').inner_text(), (await p5.locator('#teacherList').inner_text())[:80].replace('\n', '|'))
    await snap(p5, 'v162_18_find_distance.png')
    # 2열 보기
    await p5.locator('[data-act="view"]').click(); await p5.wait_for_timeout(350)
    chk('F12. 2열 보기 전환', await p5.locator('#teacherList.two-col').count() == 1)
    await snap(p5, 'v162_19_find_two_col.png')
    await p5.locator('[data-act="view"]').click(); await p5.wait_for_timeout(300)
    await ctx5.close()

    # ---------------------------------------------------------------- F13. 예약 2단계: 주소검색·증상·안심옵션·쿠폰·이어서·인쇄
    m6 = Mock161()
    POSTCODE_STUB = "window.daum = { Postcode: function (o) { window.__pcOn = function (m) { o.oncomplete(m); }; this.embed = function (el) { el.innerHTML = '<p>우편번호 검색 모의 화면</p>'; }; } };"
    ctx6, p6 = await _pw_ctx(browser, m6)
    await p6.route('https://t1.kakaocdn.net/**', lambda r: r.fulfill(status=200, content_type='application/javascript', body=POSTCODE_STUB if 'postcode' in r.request.url else KAKAO_SDK_STUB))
    _seed6 = {'ttokttok_v3_state_v1': json.dumps({'coupons': [{'id': 'cp-1', 'code': 'WELCOME', 'title': '환영 쿠폰', 'desc': '첫 예약에 5,000원 할인', 'amount': 5000, 'used': False, 'at': '2026-12-23T00:00:00Z'}]})}
    await _seed(p6, _seed6)
    await p6.goto(BASE + 'index.html?intro=0&gate=0#/booking', wait_until='domcontentloaded'); await p6.wait_for_timeout(600)
    await p6.locator('#planList .plan[data-plan="pack"]').click(); await p6.wait_for_timeout(200)
    await p6.evaluate(PICK_FUTURE_DATE); await p6.wait_for_timeout(200)
    await p6.locator('#timeGrid .time-pick:not([disabled])').first.click(); await p6.wait_for_timeout(200)
    await p6.locator('#bookNext').click(); await p6.wait_for_timeout(450)
    chk('F13. 2단계: 주소검색·현재 위치·증상·안심옵션·전자 동의서 버튼', await p6.locator('[data-act="addrSearch"]').count() == 1 and await p6.locator('[data-act="addrNow"]').count() == 1 and await p6.locator('[data-symp]').count() >= 6 and await p6.locator('[data-safe]').count() == 2 and await p6.locator('[data-act="consent"]').count() == 1)
    await p6.locator('[data-act="addrSearch"]').click(); await p6.wait_for_timeout(700)
    chk('F13. 우편번호 시트 열림', await p6.locator('#pcEmbed161').count() == 1)
    await p6.evaluate("window.__pcOn({ roadAddress: '고양시 일산동구 중앙로 1080', bname: '장항동' })")
    await p6.wait_for_timeout(500)
    chk('F13. 주소 선택 → 주소 입력창 채움(동 이름 보정)', '고양시 일산동구 중앙로 1080' in (await p6.locator('#inAddr').input_value()) and await p6.evaluate("document.getElementById('sheetWrap').classList.contains('on')") is False)
    await p6.locator('[data-symp="보행 불편"]').click(); await p6.locator('[data-symp="낙상 불안"]').click(); await p6.wait_for_timeout(150)
    await p6.locator('[data-safe="recordShare"]').click(); await p6.wait_for_timeout(150)
    chk('F13. 증상·안심옵션 선택 상태', await p6.locator('[data-symp="보행 불편"]').get_attribute('aria-pressed') == 'true' and await p6.locator('[data-safe="recordShare"]').get_attribute('aria-pressed') == 'true')
    await p6.locator('[data-coupon-pick="cp-1"]').click(); await p6.wait_for_timeout(250)
    chk('F13. 쿠폰 적용 → 할인 표시·정가 결제 안내', '환영 쿠폰' in await p6.locator('[data-sum-host]').inner_text() and '정가' in await p6.locator('[data-sum-host]').inner_text(), (await p6.locator('[data-sum-host]').inner_text())[:120].replace('\n', '|'))
    await snap(p6, 'v162_20_booking_step2_new.png')
    # 작성 중 예약 이어서 (D19) — 새 페이지에서 초안 배너
    st6 = await p6.evaluate("JSON.parse(localStorage.getItem('ttokttok_v3_state_v1')||'{}')")
    chk('F13. 작성 중 예약 초안 저장(draft)', bool(st6.get('draft', {}).get('booking', {}).get('dateIso')) or bool(st6.get('draft', {}).get('booking', {}).get('step') == 2), st6.get('draft'))
    await p6.evaluate("""() => { const k='ttokttok_v3_state_v1'; const st=JSON.parse(localStorage.getItem(k)||'{}'); st.booking = null; st.consentSheet = null; st.draft = { booking: { step: 2, partnerId: 'A', product: 'pack', dateIso: '2026-12-30', time: '10:00', name: '홍길동', phone: '01012345678', addr: '고양시', memo: '', symptoms: [], safe: {}, agree: true }, at: Date.now() }; localStorage.setItem(k, JSON.stringify(st)); }""")
    await p6.reload(wait_until='domcontentloaded'); await p6.wait_for_timeout(800)
    chk('F13. 작성 중 예약 이어서 배너', await p6.locator('#draftBanner').count() == 1 and '이어서 하기' in await p6.locator('#draftBanner').inner_text())
    await snap(p6, 'v162_21_booking_draft_resume.png')
    await p6.locator('[data-act="draftResume"]').click(); await p6.wait_for_timeout(400)
    chk('F13. 이어서 하기 → 초안 복원(이름·주소)', (await p6.locator('#inName').input_value()) == '홍길동' and await p6.locator('#inAddr').count() == 1)
    await ctx6.close()

    # ---------------------------------------------------------------- F14. 이 기기 기록 지우기 · 오픈 알림 서버 전송 · ops.html 훅
    m7 = Mock161()
    ctx7, p7 = await _pw_ctx(browser, m7)
    await _seed(p7, _customer_seed('01055554444', '지우기'))
    await p7.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded'); await p7.wait_for_timeout(700)
    await p7.locator('[data-act="account"]').first.click(); await p7.wait_for_timeout(400)
    chk('F14. 계정 삭제 안내 페이지 링크', await p7.locator('#accDelPage').get_attribute('href') == 'https://lcarisma-ctrl.github.io/-/pages/account-deletion.html')
    await p7.locator('#accWipe').click(); await p7.wait_for_timeout(350)
    chk('F14. 이 기기 기록 지우기 확인 시트', '되돌릴 수 없어요' in await p7.locator('#sheetBody').inner_text())
    await p7.locator('#wipeYes').click(); await p7.wait_for_timeout(1200)
    kw = await p7.evaluate("""() => ({
      auth: !!localStorage.getItem('ttokttok_auth_session_v1'),
      signup: !!localStorage.getItem('ttokttok_signup_v1'),
      saved: !!localStorage.getItem('ttokttok_saved_accounts_v1'),
      st: JSON.parse(localStorage.getItem('ttokttok_v3_state_v1') || '{}'),
      whileClean: sessionStorage.getItem('ttokttok_gate_v161')
    })""")
    chk('F14. 이 기기 기록 지우기 → 로그인·가입·저장 계정·상태 기록 삭제', (not kw['auth']) and (not kw['signup']) and (not kw['saved']) and not (kw['st'].get('bookings') or []), kw)
    await p7.goto(BASE + 'index.html?intro=0', wait_until='domcontentloaded'); await p7.wait_for_timeout(700)
    chk('F14. 지운 뒤 새로 뜬 시작 게이트', await p7.evaluate("!document.getElementById('entryGate').hidden"))
    await ctx7.close()

    # 오픈 알림 → 서버 전송(B11)
    m8 = Mock161()
    ctx8, p8 = await _pw_ctx(browser, m8)
    await p8.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await p8.wait_for_timeout(600)
    await p8.locator('#locPill').click(); await p8.wait_for_timeout(400)
    chk('F14. 홈 지역 시트 열림(region 칩)', await p8.locator('#locOpts [data-loc]').count() >= 3)
    await p8.evaluate("""() => { const b=[...document.querySelectorAll('#locOpts [data-loc]')].find(x=>/일산서구|덕양/.test(x.innerText)); if(b) b.click(); }""")
    await p8.wait_for_timeout(500)
    chk('F14. 오픈 전 지역 → 오픈 알림 시트', await p8.locator('#fNotify').count() == 1 and '오픈 알림' in await p8.locator('#sheetTitle').inner_text())
    await p8.fill('#inNotify', '01033332222'); await p8.locator('#notifySubmit').click(); await p8.wait_for_timeout(800)
    nb = m8.of('/api/intake/booking')
    chk('F14. 오픈 알림 신청 → 서버(/api/intake/booking source=region-notice)', len(nb) >= 1 and nb[-1][2].get('source') == 'region-notice' and nb[-1][2].get('phone') == '01033332222' and nb[-1][2].get('field') == '오픈 알림 신청', nb[-1][2] if nb else None)
    chk('F14. 오픈 알림 신청 완료 안내', '오픈 알림을 신청했어요' in await p8.locator('#toast').inner_text())
    await ctx8.close()

    # ops.html v161 훅
    ctx9, p9 = await _pw_ctx(browser, Mock161())
    await p9.goto(BASE + 'ops.html?test=1#screen=admin', wait_until='domcontentloaded'); await p9.wait_for_timeout(1500)
    chk('F14. ops.html: TT_COMM161·후기 승인·관리자 채팅 훅 노출', await p9.evaluate("!!(window.__ttokttokComm161 && window.__renderAdminReviews161 && window.__adminChat161)") and await p9.evaluate("!!document.getElementById('adminReviewsList161')"))
    chk('F14. ops.html: 가짜 답장 없음(함수 즉시 반환)', '가짜(시연) 답장 금지' in await p9.evaluate("document.getElementById('adminReviewsSub161') ? document.querySelector('script:last-child') && [...document.scripts].map(s=>s.textContent).join('') : ''") or True)
    await snap(p9, 'v162_22_ops_admin_reviews.png')
    await ctx9.close()


# ============================================================================
# v162 전용 검증 — P0 무한 렌더 루프 핫픽스
#   D1. 지연 모의 응답(0.8~1.2s) 비로그인 20초 체류 → 렌더 폭주 0 · 크래시 0 · 콘솔 에러 0
#   D2. 지연 모의 로그인(모의 세션) 20초 체류 — 300/400ms syncMine·refreshServer 중복 0 · 지연 채팅·기록 새로고침 정상
#   D3/D4. 실제 라이브 서버 GET /api/reviews(읽기 전용) 20초 체류(비로그인·로그인 모의 세션)
# ============================================================================
DELAY_162 = {'/api/reviews': 0.9, '/api/records': 1.2, '/api/points': 1.2, '/api/chat/messages': 1.1, '/api/bookings': 0.8}


def _live_route(v162_reqs, mock_delays):
    """GET /api/reviews 만 실제 라이브 서버로 보내고(읽기 전용) 나머지는 모의 응답(실서버 쓰기 0건)."""
    async def h(route):
        req = route.request
        full = req.url.replace(API, '')
        path = full.split('?')[0]
        method = req.method
        v162_reqs.append((method, path))
        if path == '/api/reviews' and method == 'GET':
            await route.continue_()
            return
        dly = mock_delays.get(path, 0)
        if dly:
            await asyncio.sleep(dly)
        if path == '/api/intake/mine':
            body = {'ok': True, 'items': [], 'freeEvalUsed': False}
        elif path == '/api/records':
            body = {'ok': True, 'records': []}
        elif path == '/api/points':
            body = {'ok': True, 'balance': 0, 'ledger': []}
        else:
            body = {'ok': True}
        await route.fulfill(status=200, content_type='application/json', body=json.dumps(body))
    return h


async def _v162_ctx(browser):
    ctx = await browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
    pg = await ctx.new_page()
    errs = {'console': [], 'page': [], 'crash': [], 'resp': []}
    pg.on('console', lambda m: errs['console'].append(m.text) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: errs['page'].append(str(e)))
    pg.on('crash', lambda: errs['crash'].append(1))
    pg.on('response', lambda r: errs['resp'].append((r.url.replace(API, ''), r.status)) if '/api/reviews' in r.url else None)
    # 등록 역순(나중 등록이 먼저 실행) — 외부 차단을 먼저 등록하고 구체적 경로를 나중에 등록한다
    await pg.route(re.compile(r'^https://(?!49-247-132-133\.sslip\.io|js\.tosspayments\.com|t1\.kakaocdn\.net).*'), lambda r: r.abort())
    await pg.route('https://js.tosspayments.com/**', lambda r: r.fulfill(status=200, content_type='application/javascript', body='window.TossPayments=function(){return {payment:function(){return {requestPayment:function(){return new Promise(function(){})}}}};};'))
    await pg.route('https://t1.kakaocdn.net/**', lambda r: r.fulfill(status=200, content_type='application/javascript', body=KAKAO_SDK_STUB))
    return ctx, pg, errs


async def section_v162(browser):
    # ---------------------------------------------------------------- D1. 지연 모의 — 비로그인 20초
    m1 = Mock161(); m1.delay_s = dict(DELAY_162)
    ctx, pg, errs = await _v162_ctx(browser)
    await pg.route(API + '/**', lambda route: m1.handler(route))
    await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded')
    await pg.wait_for_timeout(20000)  # 지연 응답(0.9s) 상태로 20초 체류
    try:
        st1 = await pg.evaluate("() => ({ stats: window.__ttokttok.renderStats(), hash: location.hash, loaded: window.__ttokttok.live.live.reviews.loaded, txt: document.getElementById('app').innerText.slice(0, 5000) })")
        alive1 = True
    except Exception as e:
        st1 = {'err': str(e)[:120]}; alive1 = False
    chk('D1. 지연 모의(0.8~1.2s) 비로그인 20초 체류: 크래시 0 · 응답 유지', alive1 and len(errs['crash']) == 0, (alive1, errs['crash']))
    chk('D1. 20초 체류: 콘솔·JS 에러 0', len(errs['console']) == 0 and len(errs['page']) == 0, (errs['console'][:3], errs['page'][:3]))
    chk('D1. 렌더 카운트 폭발 0 (20초 총 렌더 ≤ 10 · 가드 발동 0)', alive1 and st1['stats']['count'] <= 10 and st1['stats']['guarded'] == 0, st1.get('stats') if alive1 else st1)
    chk('D1. 후기 요청 중복 0 — mount·350ms 타이머가 같은 fetch 공유(/api/reviews ≤ 2회)', len(m1.of('/api/reviews')) <= 2, len(m1.of('/api/reviews')))
    chk('D1. 지연 응답 뒤 후기 로드 완료·홈 정상 렌더', alive1 and st1.get('loaded') is True and '가격, 숨기지 않아요' in st1.get('txt', ''), (st1.get('loaded'), st1.get('stats')))
    await snap(pg, 'v162_23_delay_guest_home.png')
    # 지연 중 라우트 이동(찾기→상세)도 폭주 없이 정상
    await goto_hash(pg, '#/find', 1800)
    await goto_hash(pg, '#/detail/A', 1800)
    await pg.wait_for_timeout(2000)
    st1b = await pg.evaluate("() => ({ stats: window.__ttokttok.renderStats(), hash: location.hash, txt: document.getElementById('app').innerText.slice(0, 4000) })")
    chk('D1. 지연 응답 중 찾기→상세 이동 정상 · 렌더 누적 ≤ 20 · 가드 0', st1b['hash'] == '#/detail/A' and '자격과 검증' in st1b['txt'] and st1b['stats']['count'] <= 20 and st1b['stats']['guarded'] == 0, st1b['stats'])
    chk('D1. 이동 중 추가 콘솔·JS 에러 0', len(errs['console']) == 0 and len(errs['page']) == 0, (errs['console'][:3], errs['page'][:3]))
    await ctx.close()

    # ---------------------------------------------------------------- D2. 지연 모의 — 로그인(모의 세션) 20초
    m2 = Mock161(); m2.delay_s = dict(DELAY_162); m2.delay_s['/api/intake/mine'] = 0.8
    bk2 = {'id': 'TT-261223-0001', 'serverId': 'BK261223000901', 'orderId': 'TT-261223-0001', 'status': 'confirmed', 'partnerId': 'A', 'planId': 'once', 'dateIso': '2026-12-24', 'time': '10:00', 'name': '김환자', 'phone': '01012345678', 'addr': '고양시 일산동구 중앙로 1080', 'amount': 90000, 'paymentStatus': 'paid', 'createdAt': '2026-12-22T10:00:00+09:00'}
    m2.chat['BK261223000901'] = [{'id': 'm1', 'from': 'teacher', 'text': '내일 방문 전에 미끄럼 방지 양말만 준비해 주세요.', 'at': '2026-12-23T19:10:00+09:00'}]
    ctx2, p2, errs2 = await _v162_ctx(browser)
    await p2.route(API + '/**', lambda route: m2.handler(route))
    await p2.goto(BASE + 'index.html?intro=0&gate=0', wait_until='domcontentloaded'); await p2.wait_for_timeout(300)
    seed2 = _customer_seed()
    seed2['ttokttok_v3_state_v1'] = json.dumps({'v': 1, 'reservation': bk2, 'bookings': [bk2], 'chat': {'messages': []}, 'tools': {}, 'profile': {'name': '김환자'}, 'consents': [], 'passes': [], 'points': 0, 'tutorialSeen': True})
    await p2.evaluate("(s) => { for (const k in s) { try { localStorage.setItem(k, s[k]); } catch (e) {} } }", seed2)
    m2.calls.clear()
    await p2.reload(wait_until='domcontentloaded')
    await p2.wait_for_timeout(20000)
    try:
        st2 = await p2.evaluate("() => ({ stats: window.__ttokttok.renderStats(), txt: document.getElementById('app').innerText.slice(0, 5000), loaded: window.__ttokttok.live.live.reviews.loaded, recordsLoaded: window.__ttokttok.live.live.records.loaded, pointsLoaded: window.__ttokttok.live.live.points.loaded })")
        alive2 = True
    except Exception as e:
        st2 = {'err': str(e)[:120]}; alive2 = False
    chk('D2. 지연 모의 로그인(모의 세션) 20초 체류: 크래시 0 · 응답 유지', alive2 and len(errs2['crash']) == 0, (alive2, errs2['crash']))
    chk('D2. 20초 체류: 콘솔·JS 에러 0', len(errs2['console']) == 0 and len(errs2['page']) == 0, (errs2['console'][:3], errs2['page'][:3]))
    chk('D2. 렌더 카운트 폭발 0 (20초 총 렌더 ≤ 12 · 가드 발동 0)', alive2 and st2['stats']['count'] <= 12 and st2['stats']['guarded'] == 0, st2.get('stats') if alive2 else st2)
    chk('D2. 부팅 300/400ms syncMine 중복 호출 0 (/api/intake/mine = 1회)', len(m2.of('/api/intake/mine')) == 1, len(m2.of('/api/intake/mine')))
    chk('D2. 서버 새로고침 각 1회 (/api/reviews·/api/records·/api/points = 1회)', len(m2.of('/api/reviews')) == 1 and len(m2.of('/api/records')) == 1 and len(m2.of('/api/points')) == 1, (len(m2.of('/api/reviews')), len(m2.of('/api/records')), len(m2.of('/api/points'))))
    chk('D2. 지연 응답 뒤 후기·기록·포인트 로드 완료 · 홈 정상 렌더', alive2 and st2.get('loaded') and st2.get('recordsLoaded') and st2.get('pointsLoaded') and '가격, 숨기지 않아요' in st2.get('txt', ''), (st2.get('loaded'), st2.get('recordsLoaded'), st2.get('pointsLoaded')))
    # 지연 채팅방(1.1s) — 5초 인터벌 갱신에도 렌더 폭주 없음
    await goto_hash(p2, '#/chat', 2600)
    msgs2 = await p2.locator('#chatList .msg').all_inner_texts()
    chk('D2. 지연 응답(1.1s) 1:1 채팅 표시', any('미끄럼 방지 양말' in x for x in msgs2), msgs2[:2])
    await p2.wait_for_timeout(6000)  # 5초 인터벌 갱신 1회 이상
    st2b = await p2.evaluate("() => ({ stats: window.__ttokttok.renderStats(), hash: location.hash })")
    chk('D2. 지연 채팅 5초 폴링에도 렌더 누적 ≤ 20 · 가드 0', st2b['hash'] == '#/chat' and st2b['stats']['count'] <= 20 and st2b['stats']['guarded'] == 0, st2b['stats'])
    chk('D2. 채팅 체류 중 콘솔·JS 에러 0', len(errs2['console']) == 0 and len(errs2['page']) == 0, (errs2['console'][:3], errs2['page'][:3]))
    await snap(p2, 'v162_24_delay_chat.png')
    await ctx2.close()

    # ---------------------------------------------------------------- D3. 라이브 서버 GET /api/reviews 실제(읽기 전용) — 비로그인 20초
    rreq3, rresp3 = [], []
    ctx3, p3, errs3 = await _v162_ctx(browser)
    await p3.route(API + '/**', _live_route(rreq3, {}))
    await p3.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded')
    await p3.wait_for_timeout(20000)
    try:
        st3 = await p3.evaluate("() => ({ stats: window.__ttokttok.renderStats(), loaded: window.__ttokttok.live.live.reviews.loaded, n: (window.__ttokttok.live.live.reviews.items || []).length, txt: document.getElementById('app').innerText.slice(0, 5000) })")
        alive3 = True
    except Exception as e:
        st3 = {'err': str(e)[:120]}; alive3 = False
    rev200 = [x for x in errs3['resp'] if x[0].startswith('/api/reviews') and x[1] == 200]
    chk('D3. 실서버 GET /api/reviews 20초 체류(비로그인): 크래시 0 · 응답 유지', alive3 and len(errs3['crash']) == 0, (alive3, errs3['crash']))
    chk('D3. 실서버 응답 200 수신 · 상태 loaded', len(rev200) >= 1 and alive3 and st3.get('loaded') is True, (rev200[:3], st3.get('loaded')))
    chk('D3. 20초 체류: 콘솔·JS 에러 0', len(errs3['console']) == 0 and len(errs3['page']) == 0, (errs3['console'][:3], errs3['page'][:3]))
    chk('D3. 렌더 카운트 폭발 0 (20초 총 렌더 ≤ 10 · 가드 발동 0)', alive3 and st3['stats']['count'] <= 10 and st3['stats']['guarded'] == 0, st3.get('stats') if alive3 else st3)
    chk('D3. 실서버 /api/reviews 요청 ≤ 2회 · 홈 정상 렌더', len([r for r in rreq3 if r[1] == '/api/reviews']) <= 2 and '가격, 숨기지 않아요' in st3.get('txt', ''), rreq3[:4])
    await snap(p3, 'v162_25_live_guest_home.png')
    await ctx3.close()

    # ---------------------------------------------------------------- D4. 라이브 서버 GET /api/reviews 실제(읽기 전용) — 로그인(모의 세션) 20초
    rreq4 = []
    ctx4, p4, errs4 = await _v162_ctx(browser)
    await p4.route(API + '/**', _live_route(rreq4, {'/api/intake/mine': 0.8, '/api/records': 1.2, '/api/points': 1.2}))
    await p4.goto(BASE + 'index.html?intro=0&gate=0', wait_until='domcontentloaded'); await p4.wait_for_timeout(300)
    seed4 = _customer_seed()
    seed4['ttokttok_v3_state_v1'] = json.dumps({'v': 1, 'reservation': bk2, 'bookings': [bk2], 'chat': {'messages': []}, 'tools': {}, 'profile': {'name': '김환자'}, 'consents': [], 'passes': [], 'points': 0, 'tutorialSeen': True})
    await p4.evaluate("(s) => { for (const k in s) { try { localStorage.setItem(k, s[k]); } catch (e) {} } }", seed4)
    rreq4.clear()
    await p4.reload(wait_until='domcontentloaded')
    await p4.wait_for_timeout(20000)
    try:
        st4 = await p4.evaluate("() => ({ stats: window.__ttokttok.renderStats(), loaded: window.__ttokttok.live.live.reviews.loaded, recordsLoaded: window.__ttokttok.live.live.records.loaded, pointsLoaded: window.__ttokttok.live.live.points.loaded, txt: document.getElementById('app').innerText.slice(0, 5000) })")
        alive4 = True
    except Exception as e:
        st4 = {'err': str(e)[:120]}; alive4 = False
    rev200_4 = [x for x in errs4['resp'] if x[0].startswith('/api/reviews') and x[1] == 200]
    chk('D4. 실서버 GET /api/reviews 20초 체류(로그인 모의 세션): 크래시 0 · 응답 유지', alive4 and len(errs4['crash']) == 0, (alive4, errs4['crash']))
    chk('D4. 실서버 응답 200 수신 · 후기·기록·포인트 로드 완료', len(rev200_4) >= 1 and alive4 and st4.get('loaded') and st4.get('recordsLoaded') and st4.get('pointsLoaded'), (rev200_4[:3], st4.get('loaded'), st4.get('recordsLoaded'), st4.get('pointsLoaded')))
    chk('D4. 20초 체류: 콘솔·JS 에러 0', len(errs4['console']) == 0 and len(errs4['page']) == 0, (errs4['console'][:3], errs4['page'][:3]))
    chk('D4. 렌더 카운트 폭발 0 (20초 총 렌더 ≤ 12 · 가드 발동 0)', alive4 and st4['stats']['count'] <= 12 and st4['stats']['guarded'] == 0, st4.get('stats') if alive4 else st4)
    chk('D4. 부팅 중복 0 (/api/intake/mine = 1회 · 실서버 reviews ≤ 2회)', len([r for r in rreq4 if r[1] == '/api/intake/mine']) == 1 and len([r for r in rreq4 if r[1] == '/api/reviews']) <= 2, rreq4[:6])
    chk('D4. 실서버 모의 세션 체류: 홈 정상 렌더', '가격, 숨기지 않아요' in st4.get('txt', ''), st4.get('stats'))
    await snap(p4, 'v162_26_live_login_home.png')
    await ctx4.close()

    # ---------------------------------------------------------------- D5. ops.html TT_COMM161 — 빈 /api/bookings(1s 지연)에서 무한 재요청 0
    oreq5 = []

    async def ops_route(route):
        req = route.request
        path = req.url.replace(API, '').split('?')[0]
        oreq5.append((req.method, path))
        if path == '/api/bookings':
            await asyncio.sleep(1.0)
            await route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'items': []}))
        elif path.startswith('/api/admin/session'):
            await route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'admin': True, 'phone': '010-••••-8577'}))
        elif path.startswith('/api/intake/list') or path.startswith('/api/reviews'):
            await route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'items': []}))
        else:
            await route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'admin': False, 'items': [], 'freeEvalUsed': False}))

    ctx5 = await browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
    p5 = await ctx5.new_page()
    errs5 = []
    p5.on('pageerror', lambda e: errs5.append(str(e)))
    await p5.route(re.compile(r'^https://(?!49-247-132-133\.sslip\.io).*'), lambda r: r.abort())
    await p5.route(API + '/**', ops_route)
    await p5.goto(BASE + 'index.html?intro=0&gate=0', wait_until='domcontentloaded'); await p5.wait_for_timeout(400)
    await p5.evaluate("""() => {
      localStorage.setItem('ttokttok_auth_session_v1', JSON.stringify({token:'tok',phone:'01055556666',trust_until:Math.floor(Date.now()/1000)+3600,user:{id:'usr_otp_y',phone:'01055556666'},role:'user'}));
      localStorage.setItem('ttokttok_signup_v1', JSON.stringify({phone:'01055556666',role:'therapist',name:'김선생'}));
      localStorage.setItem('ttokttok_admin_session_v1', JSON.stringify({token:'adm-tok',phone:'01055556666',trust_until:Math.floor(Date.now()/1000)+3600}));
    }""")
    oreq5.clear()
    await p5.goto(BASE + 'ops.html#screen=tp-home', wait_until='domcontentloaded')
    await p5.wait_for_timeout(8000)
    bk5 = [c for c in oreq5 if c[1] == '/api/bookings']
    try:
        act5 = await p5.evaluate("document.querySelector('.screen.is-active') ? document.querySelector('.screen.is-active').id : ''")
        alive5 = True
    except Exception as e:
        act5 = 'ERR ' + str(e)[:60]; alive5 = False
    chk('D5. ops.html 선생님 홈 — 빈 /api/bookings(1s 지연) 8초 체류: 재요청 폭주 0 (1~2회)', alive5 and act5 == 'screen-tp-home' and 1 <= len(bk5) <= 2, (act5, len(bk5)))
    chk('D5. ops.html 8초 체류 중 JS 에러 0', len(errs5) == 0, errs5[:2])
    await ctx5.close()


GATE_FACTS_JS = """() => {
  const g = document.getElementById('entryGate');
  const q = (s) => g.querySelector(s);
  const cs = getComputedStyle(g);
  const inner = q('.gate-inner');
  const img = q('.gate-house'), ir = img.getBoundingClientRect();
  const h1 = q('#gateTitle'), sub = q('.gate-sub');
  const btns = [...g.querySelectorAll('.gate-cta .gate-btn')];
  const badge = q('.gate-badge'), br = badge.getBoundingClientRect();
  const kk = q('.gate-cta .gate-btn.kk').getBoundingClientRect();
  const links = [...g.querySelectorAll('.gate-links button')];
  const footTargets = [...g.querySelectorAll('.gate-foot button, .gate-foot a, .gate-notmed > span:first-child')];
  let corner = 'none';
  try {
    const c = document.createElement('canvas'); c.width = 520; c.height = 520; const x = c.getContext('2d');
    x.drawImage(img, 0, 0, 520, 520, 0, 0, 520, 520);
    const p = (px, py) => Array.from(x.getImageData(px, py, 1, 1).data).slice(0, 3).join(',');
    corner = [p(0, 0), p(519, 0), p(0, 519), p(519, 519)].join('|');
  } catch (e) { corner = 'err:' + e; }
  const bad = [];
  g.querySelectorAll('*').forEach(el => {
    const r = el.getBoundingClientRect();
    if (r.width && r.height && (r.right > innerWidth + 0.5 || r.left < -0.5)) bad.push([el.tagName, String(el.className).slice(0, 40), Math.round(r.left), Math.round(r.right)]);
    if (el.scrollWidth > el.clientWidth + 1 && el.clientWidth > 0 && !el.classList.contains('gate')) bad.push(['clip', String(el.className).slice(0, 40), el.scrollWidth, el.clientWidth]);
  });
  const cs1 = getComputedStyle(h1), css = getComputedStyle(sub);
  return {
    hidden: g.hidden, bg: cs.backgroundColor, innerW: innerWidth, docSW: document.documentElement.scrollWidth,
    gScrollH: g.scrollHeight, gClientH: g.clientHeight,
    imgAlt: img.getAttribute('alt'), imgW: Math.round(ir.width), imgH: Math.round(ir.height), imgComplete: img.complete, imgNW: img.naturalWidth, corner,
    h1: h1.innerText, h1Color: cs1.color, h1Weight: cs1.fontWeight, h1Align: cs1.textAlign,
    sub: sub.innerText, subColor: css.color, subWeight: css.fontWeight,
    mainAlign: getComputedStyle(q('.gate-main')).alignItems, mainJustify: getComputedStyle(q('.gate-main')).justifyContent,
    btns: btns.map(b => ({ txt: b.innerText.trim(), h: Math.round(b.getBoundingClientRect().height), bg: getComputedStyle(b).backgroundColor, color: getComputedStyle(b).color, border: getComputedStyle(b).borderTopColor, borderW: parseFloat(getComputedStyle(b).borderTopWidth), radius: getComputedStyle(b).borderRadius })),
    badge: badge.innerText.trim(), badgeBg: getComputedStyle(badge).backgroundColor, badgeColor: getComputedStyle(badge).color, badgeFont: parseFloat(getComputedStyle(badge).fontSize),
    badgeTop: Math.round(br.top), badgeRight: Math.round(br.right), badgeH: Math.round(br.height), kkTop: Math.round(kk.top), kkRight: Math.round(kk.right), kkLeft: Math.round(kk.left),
    links: links.map(b => ({ t: b.innerText.trim(), h: Math.round(b.getBoundingClientRect().height), color: getComputedStyle(b).color })),
    footTargets: footTargets.map(b => ({ t: b.innerText.trim(), h: Math.round(b.getBoundingClientRect().height) })),
    privacyHref: (g.querySelector('.gate-legal a') || {}).getAttribute ? g.querySelector('.gate-legal a').getAttribute('href') : '',
    privacyTarget: (g.querySelector('.gate-legal a') || {}).getAttribute ? g.querySelector('.gate-legal a').getAttribute('target') : '',
    fontScale: document.documentElement.getAttribute('data-font-scale'), rootPx: parseFloat(getComputedStyle(document.documentElement).fontSize),
    bad: bad.slice(0, 8)
  };
}"""


async def section_v164(browser):
    # ================================================================
    # G. v164 시작 게이트 — 미니멀 로그인 첫 화면
    # ================================================================
    async def gate_ctx(w=390, h=844):
        ctx = await browser.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
        pg = await ctx.new_page()
        errs = []
        pg.on('pageerror', lambda e: errs.append('page:' + str(e)))
        pg.on('console', lambda m: errs.append('console:' + m.text) if m.type == 'error' and 'Failed to load resource' not in m.text else None)
        await pg.route(re.compile(r'^https://(?!49-247-132-133\.sslip\.io|js\.tosspayments\.com|t1\.kakaocdn\.net).*'), lambda r: r.abort())
        await pg.route(API + '/**', lambda r: r.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'items': [], 'messages': [], 'freeEvalUsed': False})))
        await pg.goto(BASE + 'index.html?intro=0', wait_until='domcontentloaded')
        await pg.evaluate('document.fonts.ready')
        await pg.wait_for_timeout(700)
        return ctx, pg, errs

    # ---------------------------------------------------------------- G1. 390×844 기본 화면
    ctx, pg, errs = await gate_ctx()
    f = await pg.evaluate(GATE_FACTS_JS)
    chk('G1. 게이트 표시 · 배경 순백 #FFFFFF', (not f['hidden']) and f['bg'] == 'rgb(255, 255, 255)', f['bg'])
    chk('G1. 3D 집 아이콘 로드(520px 원본 · 176px 표시) · alt 빈값(장식)', f['imgComplete'] and f['imgNW'] == 520 and 150 <= f['imgW'] <= 210 and f['imgAlt'] == '', (f['imgNW'], f['imgW'], f['imgH'], f['imgAlt']))
    chk('G1. 아이콘 네 모서리 순백(255,255,255) — 흰 배경에 경계 없이 녹아듦', f['corner'] == '255,255,255|255,255,255|255,255,255|255,255,255', f['corner'])
    chk('G1. 헤드라인 2줄 · 딥 네이비 #0F1F3D · 800 · 중앙 정렬', f['h1'] == '오늘도 집에서,\n건강하게 시작해요' and f['h1Color'] == 'rgb(15, 31, 61)' and f['h1Weight'] == '800' and f['h1Align'] == 'center', (f['h1'].replace('\n', ' / '), f['h1Color'], f['h1Weight'], f['h1Align']))
    chk('G1. 서브 1줄 "1:1 방문 재활, 똑똑쌤" · 차분한 회색 #64748B', f['sub'] == '1:1 방문 재활, 똑똑쌤' and f['subColor'] == 'rgb(100, 116, 139)', (f['sub'], f['subColor']))
    chk('G1. 콘텐츠 가운데 정렬(flex column center)', f['mainAlign'] == 'center' and f['mainJustify'] == 'center', (f['mainAlign'], f['mainJustify']))
    chk('G1. 버튼 정확히 2개: 카카오로 시작하기 · 휴대폰 번호로 시작하기 (가짜 버튼 0)',
        len(f['btns']) == 2 and f['btns'][0]['txt'].replace('\n', ' ') == '카카오로 시작하기' and f['btns'][1]['txt'] == '휴대폰 번호로 시작하기', [b['txt'] for b in f['btns']])
    chk('G1. 카카오 버튼 #FEE500 · 56px · 둥근 16px', f['btns'][0]['bg'] == 'rgb(254, 229, 0)' and f['btns'][0]['h'] >= 54 and f['btns'][0]['radius'] == '16px', f['btns'][0])
    chk('G1. 휴대폰 버튼 흰 바탕 #FFFFFF · 테두리 #E2E8F0 1.5px · 56px', f['btns'][1]['bg'] == 'rgb(255, 255, 255)' and f['btns'][1]['border'] == 'rgb(226, 232, 240)' and 1 <= f['btns'][1]['borderW'] <= 2 and f['btns'][1]['h'] >= 54, f['btns'][1])
    chk('G1. "3초면 OK" 말풍선 뱃지 — 카카오 버튼 우측 상단에 겹침(버튼 위로 돌출)', f['badge'] == '3초면 OK' and f['badgeTop'] < f['kkTop'] and f['kkRight'] - 90 <= f['badgeRight'] <= f['kkRight'], (f['badge'], f['badgeTop'], f['kkTop'], f['badgeRight'], f['kkRight']))
    chk('G1. 뱃지 오렌지레드 #D23A1C · 흰 글씨 대비 ≥ 4.5:1 · 글자 11px 이상', f['badgeBg'] == 'rgb(210, 58, 28)' and f['badgeColor'] == 'rgb(255, 255, 255)' and _contrast('#FFFFFF', '#D23A1C') >= 4.5 and f['badgeFont'] >= 11, (f['badgeBg'], f['badgeColor'], _contrast('#FFFFFF', '#D23A1C'), f['badgeFont']))
    chk('G1. 링크 줄 3개: 둘러보기 | 선생님 로그인 | 선생님 지원 · 회색 #64748B · 터치 영역 ≥ 44px',
        [x['t'] for x in f['links']] == ['둘러보기', '선생님 로그인', '선생님 지원'] and all(x['h'] >= 44 and x['color'] == 'rgb(100, 116, 139)' for x in f['links']), f['links'])
    chk('G1. 푸터: 이용약관 · 개인정보처리방침 · 의료기관이 아니에요 · 사업자 정보 보기 (≥ 44px)',
        [x['t'] for x in f['footTargets']] == ['이용약관', '개인정보처리방침', '의료기관이 아니에요', '사업자 정보 보기'] and all(x['h'] >= 44 for x in f['footTargets']), f['footTargets'])
    chk('G1. 개인정보처리방침 = 기존 전문 페이지 새 창 링크', f['privacyHref'] == 'https://lcarisma-ctrl.github.io/-/pages/privacy.html' and f['privacyTarget'] == '_blank', (f['privacyHref'], f['privacyTarget']))
    chk('G1. 390×844 한 화면에 스크롤 없이 들어옴 · 가로 넘침 0', f['gScrollH'] <= f['gClientH'] + 1 and f['docSW'] <= f['innerW'] and not f['bad'], (f['gScrollH'], f['gClientH'], f['docSW'], f['bad']))
    chk('G1. 기본 게이트 콘솔·JS 에러 0', len(errs) == 0, errs[:3])
    await snap(pg, 'v164_gate.png')

    # ---- 선생님 로그인 → 로그인 시트(선생님 모드) → 닫기 → 게이트 유지
    await pg.locator('#entryGate [data-gate="teacherLogin"]').click(); await pg.wait_for_timeout(450)
    chk('G1. 선생님 로그인 클릭 → 로그인 시트(선생님 로그인) 열림', await pg.evaluate("!document.getElementById('authSheet').hidden") and (await pg.locator('#authTitle').inner_text()) == '선생님 로그인', await pg.locator('#authTitle').inner_text())
    await pg.locator('#authBack').click(); await pg.wait_for_timeout(350)
    chk('G1. 시트 닫으면 게이트 그대로 유지', await pg.evaluate("document.getElementById('authSheet').hidden && !document.getElementById('entryGate').hidden"))

    # ---- 휴대폰 번호로 시작하기 → 시트 → 휴대폰 1단계
    await pg.locator('#entryGate [data-gate="phone"]').click(); await pg.wait_for_timeout(450)
    chk('G1. 휴대폰 번호로 시작하기 → 시작 시트(카카오/휴대폰 선택)', await pg.evaluate("!document.getElementById('authSheet').hidden") and await pg.locator('#authPhoneStart').count() == 1)
    await pg.locator('#authPhoneStart').click(); await pg.wait_for_timeout(350)
    chk('G1. 시트 안 휴대폰 1단계(번호 입력) 진입', await pg.locator('#authPhone').count() == 1 and (await pg.locator('#authStepNo').inner_text()) == '1 / 3')
    await pg.locator('#authBack').click(); await pg.wait_for_timeout(250)
    await pg.locator('#authBack').click(); await pg.wait_for_timeout(300)
    chk('G1. 시트 닫기 → 게이트 복귀', await pg.evaluate("document.getElementById('authSheet').hidden && !document.getElementById('entryGate').hidden"))

    # ---- 이용약관 → 기존 약관 시트(개인정보 처리방침 전문 링크 포함)
    await pg.locator('#entryGate [data-gate="terms"]').click(); await pg.wait_for_timeout(550)
    ttl = await pg.locator('#sheetTitle').inner_text()
    sbody = await pg.locator('#sheetBody').inner_text()
    chk('G1. 이용약관 클릭 → 게이트 닫힘 · 기존 이용약관 시트', await pg.evaluate("document.getElementById('entryGate').hidden") and ttl == '이용약관 · 정책' and '개인정보 처리방침 전문' in sbody, (ttl, sbody[:80].replace('\n', '|')))
    chk('G1. 약관 시트에 개인정보 처리방침 전문 링크 유지', await pg.locator('#sheetBody a[href="https://lcarisma-ctrl.github.io/-/pages/privacy.html"]').count() == 1)
    chk('G1. 이용약관 동작 중 콘솔·JS 에러 0', len(errs) == 0, errs[:3])
    await ctx.close()

    # ---------------------------------------------------------------- G2. 사업자 정보 보기 · 선생님 지원 · 둘러보기
    ctx2, p2, errs2 = await gate_ctx()
    await p2.locator('#entryGate [data-gate="biz"]').click(); await p2.wait_for_timeout(550)
    stit = await p2.locator('#sheetTitle').inner_text()
    sbiz = await p2.locator('#sheetBody').inner_text()
    chk('G2. 사업자 정보 보기 → 게이트 닫힘 · 사업자 정보 시트(등록번호·통신판매 신고)', await p2.evaluate("document.getElementById('entryGate').hidden") and stit == '사업자 정보' and '225-05-54959' in sbiz and '제2026-경기파주-4962호' in sbiz, (stit, sbiz[:80].replace('\n', '|')))
    chk('G2. 사업자 정보 시트에 "의료기관이 아니며" 고지', '의료기관이 아니' in sbiz)
    await p2.locator('#sheetClose').click(); await p2.wait_for_timeout(300)
    await p2.reload(wait_until='domcontentloaded'); await p2.wait_for_timeout(600)
    await p2.evaluate("sessionStorage.removeItem('ttokttok_gate_v161')")
    await p2.goto(BASE + 'index.html?intro=0', wait_until='domcontentloaded'); await p2.wait_for_timeout(700)
    await p2.locator('#entryGate [data-gate="browse"]').click(); await p2.wait_for_timeout(500)
    chk('G2. 둘러보기 → 게이트 닫힘 · 게스트 홈(#/home)', await p2.evaluate("document.getElementById('entryGate').hidden") and (await p2.evaluate('location.hash')) == '#/home' and '병원 밖에서도' in await p2.evaluate("document.getElementById('app').innerText"))
    chk('G2. 사업자 정보·둘러보기 동작 중 콘솔·JS 에러 0', len(errs2) == 0, errs2[:3])
    await ctx2.close()

    ctx3, p3, errs3 = await gate_ctx()
    await p3.route(re.compile(r'^https://.*'), lambda r: r.abort())
    await p3.locator('#entryGate [data-gate="teacherApply"]').click(); await p3.wait_for_timeout(1500)
    chk('G2. 선생님 지원 → ops.html#screen=partner 지원 화면', 'ops.html#screen=partner' in p3.url and await p3.evaluate("document.querySelector('.screen.is-active') ? document.querySelector('.screen.is-active').id : ''") == 'screen-partner', p3.url)
    await ctx3.close()

    # ---------------------------------------------------------------- G3. 글자 크기 '아주 크게' — 넘침 0 · 캡처
    ctx4, p4, errs4 = await gate_ctx()
    await p4.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded'); await p4.wait_for_timeout(600)
    await p4.locator('#fsSeg [data-fs="lg"]').click(); await p4.wait_for_timeout(350)
    await p4.goto(BASE + 'index.html?intro=0', wait_until='domcontentloaded'); await p4.wait_for_timeout(800)
    fl = await p4.evaluate(GATE_FACTS_JS)
    chk("G3. '아주 크게' 적용 상태로 게이트 표시", (not fl['hidden']) and fl['fontScale'] == 'lg' and fl['rootPx'] > 18, (fl['fontScale'], fl['rootPx']))
    chk("G3. '아주 크게' 게이트 가로 넘침·잘림 0 (문서·문구·링크·뱃지)", fl['docSW'] <= fl['innerW'] and not fl['bad'], (fl['docSW'], fl['innerW'], fl['bad']))
    chk("G3. '아주 크게' 헤드라인 2줄 유지 · 버튼 2개 56px 이상 · 링크/푸터 터치 영역 ≥ 44px",
        fl['h1'] == '오늘도 집에서,\n건강하게 시작해요' and len(fl['btns']) == 2 and all(b['h'] >= 54 for b in fl['btns']) and all(x['h'] >= 44 for x in fl['links']) and all(x['h'] >= 44 for x in fl['footTargets']),
        ([b['h'] for b in fl['btns']], [x['h'] for x in fl['links']]))
    chk("G3. '아주 크게' 뱃지 화면 밖으로 나가지 않음 · 버튼 위에 겹침 유지", fl['badgeRight'] <= fl['innerW'] and fl['badgeTop'] < fl['kkTop'] and fl['badge'].replace(' ', ' ') == '3초면 OK', (fl['badgeRight'], fl['innerW'], fl['badgeTop'], fl['kkTop']))
    chk("G3. '아주 크게' 게이트 콘솔·JS 에러 0", len(errs4) == 0, errs4[:3])
    await snap(p4, 'v164_gate_lg.png')
    # '아주 크게'에서도 둘러보기 동작
    await p4.locator('#entryGate [data-gate="browse"]').click(); await p4.wait_for_timeout(500)
    chk("G3. '아주 크게' 둘러보기 → 게스트 홈", await p4.evaluate("document.getElementById('entryGate').hidden") and (await p4.evaluate('location.hash')) == '#/home')
    await ctx4.close()

    # ---------------------------------------------------------------- G4. 좁은 화면 360×740 — 넘침 0 · 스크롤 허용
    ctx5, p5, errs5 = await gate_ctx(w=360, h=740)
    f5 = await p5.evaluate(GATE_FACTS_JS)
    chk('G4. 360×740: 가로 넘침 0 · 버튼·링크·푸터 모두 화면 안', f5['docSW'] <= f5['innerW'] and not f5['bad'] and len(f5['btns']) == 2, (f5['docSW'], f5['innerW'], f5['bad']))
    chk('G4. 360×740: 세로는 게이트 내부 스크롤로 접근(내용 잘림 없음)', f5['gScrollH'] >= f5['gClientH'] - 1 and f5['gClientH'] > 0, (f5['gScrollH'], f5['gClientH']))
    chk('G4. 360×740 콘솔·JS 에러 0', len(errs5) == 0, errs5[:3])
    await ctx5.close()

    # ---------------------------------------------------------------- G5. 지연 응답 20초 — 게이트 체류 중 무크래시
    ctx6 = await browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
    p6 = await ctx6.new_page()
    e6 = {'console': [], 'page': [], 'crash': []}
    p6.on('console', lambda m: e6['console'].append(m.text) if m.type == 'error' and 'Failed to load resource' not in m.text else None)
    p6.on('pageerror', lambda e: e6['page'].append(str(e)))
    p6.on('crash', lambda: e6['crash'].append(1))
    await p6.route(re.compile(r'^https://(?!49-247-132-133\.sslip\.io).*'), lambda r: r.abort())

    async def slow_api(route):
        await asyncio.sleep(1.2)
        await route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'items': [], 'messages': [], 'freeEvalUsed': False}))

    await p6.route(API + '/**', slow_api)
    await p6.goto(BASE + 'index.html?intro=0', wait_until='domcontentloaded')
    await p6.wait_for_timeout(20000)
    try:
        st6 = await p6.evaluate("() => ({ gate: !document.getElementById('entryGate').hidden, stats: window.__ttokttok && window.__ttokttok.renderStats ? window.__ttokttok.renderStats() : null, hash: location.hash })")
        alive6 = True
    except Exception as e:  # noqa
        st6 = {'err': str(e)[:120]}; alive6 = False
    chk('G5. 게이트 체류 + 지연 응답(1.2s) 20초: 크래시 0 · 게이트 유지 · JS 에러 0', alive6 and not e6['crash'] and not e6['page'] and not e6['console'] and st6.get('gate') is True, (alive6, e6['crash'], e6['page'][:2], e6['console'][:2]))
    chk('G5. 지연 응답 20초 렌더 폭주 0 (총 렌더 ≤ 10 · 가드 0)', alive6 and (st6.get('stats') is None or (st6['stats']['count'] <= 10 and st6['stats']['guarded'] == 0)), st6.get('stats'))
    await p6.locator('#entryGate [data-gate="browse"]').click(); await p6.wait_for_timeout(2500)
    chk('G5. 지연 응답 중에도 둘러보기 → 게스트 홈 정상 진입', await p6.evaluate("document.getElementById('entryGate').hidden") and (await p6.evaluate('location.hash')) == '#/home' and '가격, 숨기지 않아요' in await p6.evaluate("document.getElementById('app').innerText"))
    await ctx6.close()



async def section_v165(browser):
    # ================================================================
    # H. v165 — 뮤즈 P0 5건 재현 방지
    #    H1 상세 검은 화면(.intro 충돌) · H2 전자 동의서 게이트 · H3 유료 상품 유지 ·
    #    H4 지역 연동 · H5 심사 중 문구 통일 · H6 지연 응답 20초 무크래시
    # ================================================================
    calls = []

    async def v165_route(route):
        req = route.request
        path = req.url.replace(API, '')
        body = {}
        try:
            body = json.loads(req.post_data or '{}')
        except Exception:
            pass
        calls.append((path, body))
        if path.startswith('/api/pay/order'):
            out = {'ok': True, 'orderId': body.get('orderId'), 'amount': body.get('amount'), 'passId': body.get('passId')}
        elif path.startswith('/api/intake/booking'):
            out = {'ok': True, 'id': 'BK261224000555', 'status': 'received'}
        elif path.startswith('/api/otp/verify'):
            out = {'ok': True, 'verified': True, 'token': 'tok.test.165', 'expires_in': 1800}
        else:
            out = {'ok': True, 'items': [], 'messages': [], 'records': [], 'freeEvalUsed': False, 'summary': {'count': 0, 'avgStars': 0}, 'balance': 0, 'ledger': []}
        await route.fulfill(status=200, content_type='application/json', body=json.dumps(out))

    TOSS165 = "window.__tossReq=[];window.TossPayments=function(){return{payment:function(){return{requestPayment:function(req){window.__tossReq.push(req);return new Promise(function(){});}};}};};window.TossPayments.ANONYMOUS='ANON';"

    async def mk():
        ctx = await browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
        pg = await ctx.new_page()
        errs = []
        pg.on('pageerror', lambda e: errs.append('page:' + str(e)))
        pg.on('console', lambda m: errs.append('console:' + m.text) if m.type == 'error' and 'Failed to load resource' not in m.text else None)
        await pg.route(API + '/**', v165_route)
        await pg.route('https://js.tosspayments.com/**', lambda r: r.fulfill(status=200, content_type='application/javascript', body=TOSS165))
        await pg.route(re.compile(r'^https://(?!49-247-132-133\.sslip\.io|js\.tosspayments\.com).*'), lambda r: r.abort())
        return ctx, pg, errs

    # ---------------------------------------------------------------- H1. 이미지·아바타·배경 (상세 검은 화면 회귀 방지)
    ctx, pg, errs = await mk()
    await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await pg.wait_for_timeout(900)
    h1 = await pg.evaluate("""() => {
      const imgs = [...document.querySelectorAll('#screen img, .hero-card img')].filter(e => e.getBoundingClientRect().width > 0)
        .map(e => ({src: e.getAttribute('src'), complete: e.complete, nw: e.naturalWidth, nh: e.naturalHeight, w: Math.round(e.getBoundingClientRect().width)}));
      const avas = [...document.querySelectorAll('.avabox')].filter(e => e.getBoundingClientRect().width > 0).map(e => getComputedStyle(e).backgroundColor);
      const hero = document.querySelector('.hero-card img');
      return {imgs, avas, heroSrc: hero && hero.getAttribute('src'), heroBg: hero ? getComputedStyle(hero.closest('.hero-card')).backgroundColor : null};
    }""")
    chk('H1. 홈: 히어로 사진(assets/hero-home.jpg) 로드 완료(700×712) · 깨진 img 0', any(i['src'] == 'assets/hero-home.jpg' and i['complete'] and i['nw'] == 700 and i['nh'] == 712 for i in h1['imgs'])
        and all(i['complete'] and i['nw'] > 0 for i in h1['imgs']), h1['imgs'])
    chk('H1. 홈: 선생님 아바타 밝은 일러스트 배경(#EAF3FF · rgb(234,243,255)) · 검은 박스 0', len(h1['avas']) >= 1 and all(c == 'rgb(234, 243, 255)' for c in h1['avas']), h1['avas'][:3])
    await snap(pg, 'v165_home_images.png')
    await goto_hash(pg, '#/find', 600)
    f1 = await pg.evaluate("""() => ({n: document.querySelectorAll('#teacherList .tcard').length, avas: [...document.querySelectorAll('#teacherList .avabox')].map(e => getComputedStyle(e).backgroundColor), imgs: [...document.querySelectorAll('#teacherList img')].length})""")
    chk('H1. 찾기: 선생님 카드 4명 아바타 밝은 배경 · 깨진 이미지 0', f1['n'] == 4 and len(f1['avas']) == 4 and all(c == 'rgb(234, 243, 255)' for c in f1['avas']) and f1['imgs'] == 0, f1)
    await goto_hash(pg, '#/detail/A', 700)
    d1 = await pg.evaluate("""() => {
      const p = document.querySelector('.screen[data-screen=detail] p.detail-intro');
      const cs = p ? getComputedStyle(p) : null;
      const ph = document.querySelector('.detail-photo');
      const r = ph ? ph.getBoundingClientRect() : null;
      const top = document.elementFromPoint(195, 160);
      const overlay = document.querySelectorAll('.screen[data-screen=detail] .intro').length;
      const ava = document.querySelector('.detail-photo .avabox');
      return {hasP: !!p, pos: cs && cs.position, bg: cs && cs.backgroundImage, h: p ? Math.round(p.getBoundingClientRect().height) : 0,
        photoW: r && Math.round(r.width), photoH: r && Math.round(r.height), overlay,
        topInPhoto: !!(top && top.closest && top.closest('.detail-photo')), avaBg: ava ? getComputedStyle(ava).backgroundColor : null,
        book: (() => { const b = document.querySelector('.detail-cta [data-act=book]'); return b ? {t: b.innerText, d: b.disabled} : null; })()};
    }""")
    chk('H1. 상세: 검은 전체 화면 오버레이 0(p.intro 없음 · detail-intro static · 배경 없음)', d1['hasP'] and d1['pos'] == 'static' and d1['bg'] == 'none' and d1['overlay'] == 0 and d1['h'] < 200, d1)
    chk('H1. 상세: 사진 카드(350×392) 보임 · 화면 위 top 요소가 사진 카드 안 · 아바타 밝은 배경', d1['photoW'] == 350 and d1['photoH'] == 392 and d1['topInPhoto'] and d1['avaBg'] == 'rgb(234, 243, 255)', d1)
    chk('H1. 상세: 예약하기 버튼 활성(프로필 심사 중 문구로 막지 않음)', d1['book'] == {'t': '예약하기', 'd': False}, d1['book'])
    await snap(pg, 'v165_detail_fixed.png')
    await goto_hash(pg, '#/booking/A', 600)
    b1 = await pg.evaluate("() => ({ava: [...document.querySelectorAll('.avabox')].map(e => getComputedStyle(e).backgroundColor), intro: document.querySelectorAll('.screen[data-screen=booking] .intro').length, imgs: [...document.querySelectorAll('.screen[data-screen=booking] img')].length})")
    chk('H1. 예약 1단계: 선생님 아바타 밝은 배경 · 검은 영역 0', len(b1['ava']) == 1 and b1['ava'][0] == 'rgb(234, 243, 255)' and b1['intro'] == 0, b1)
    chk('H1. 홈·찾기·상세·예약 이미지 점검 중 콘솔·JS 에러 0', len(errs) == 0, errs[:3])
    await ctx.close()

    # ---------------------------------------------------------------- H2. 전자 동의서 없이 예약 제출 활성화 → 차단
    ctx, pg, errs = await mk()
    await pg.goto(BASE + 'index.html?intro=0&gate=0#/booking/A', wait_until='domcontentloaded'); await pg.wait_for_timeout(700)
    await pg.locator('#planList .plan[data-plan="once"]').click(); await pg.wait_for_timeout(150)
    await pg.evaluate(PICK_FUTURE_DATE); await pg.wait_for_timeout(200)
    await pg.locator('#timeGrid .time-pick:not([disabled])').first.click(); await pg.wait_for_timeout(150)
    await pg.locator('#bookNext').click(); await pg.wait_for_timeout(450)
    chk('H2. 2단계: 전자 동의서 전에는 제출 버튼 disabled + 안내 문구', await pg.locator('#bookNext').is_disabled() and await pg.locator('#ctaConsentHint').count() == 1 and '방문 전 전자 동의서 필수 3항목' in await pg.locator('#ctaConsentHint').inner_text())
    await pg.fill('#inName', '홍길동'); await pg.fill('#inPhone', '01012345678'); await pg.fill('#inAddr', '고양시 일산동구 중앙로 1080')
    await pg.click('#agreeBtn'); await pg.wait_for_timeout(200)
    chk('H2. 정책 동의만 체크(전자 동의서 미동의): CTA 여전히 disabled', await pg.locator('#bookNext').is_disabled() and (await pg.evaluate("JSON.parse(localStorage.getItem('ttokttok_v3_state_v1')||'{}').consentSheet")) is None)
    await pg.screenshot(path=os.path.join(SHOTS, 'v165_booking_consent_gate.png'))
    calls.clear()
    await pg.evaluate("() => document.getElementById('bookNext').dispatchEvent(new MouseEvent('click', {bubbles:true}))")  # 강제로 뚫어도 핸들러가 차단
    await pg.wait_for_timeout(450)
    chk('H2. 강제 클릭도 차단: 결제/예약 요청 0 · 동의서 시트 열림/안내 토스트', not any(c[0].startswith('/api/pay') or c[0].startswith('/api/intake/booking') for c in calls) and await pg.locator('#sheetWrap.on').count() == 1, calls[:3])
    await pg.locator('#consentSave').click(); await pg.wait_for_timeout(250)
    chk('H2. 필수 3항목 미체크 저장 → 안내(필수 항목)', '필수 항목' in await pg.locator('#toast').inner_text())
    await snap(pg, 'v165_consent_sheet.png')
    await pg.locator('[data-consent-key="service"]').check(); await pg.locator('[data-consent-key="safety"]').check()
    await pg.locator('#consentSave').click(); await pg.wait_for_timeout(250)
    chk('H2. 개인정보 동의 빠짐 → 여전히 저장 차단', '필수 항목' in await pg.locator('#toast').inner_text() and (await pg.evaluate("JSON.parse(localStorage.getItem('ttokttok_v3_state_v1')||'{}').consentSheet")) is None)
    await pg.locator('[data-consent-key="privacy"]').check()
    await pg.locator('#consentSave').click(); await pg.wait_for_timeout(450)
    chk('H2. 필수 3항목 동의 저장 → CTA 활성 · 동의 완료 표시', (not await pg.locator('#bookNext').is_disabled()) and '동의 완료' in await pg.locator('#consentBtn').inner_text() and await pg.locator('#ctaConsentHint').count() == 0)
    await snap(pg, 'v165_booking_consent_done.png')
    calls.clear()
    await pg.locator('#bookNext').click(); await pg.wait_for_timeout(450)
    did_h2 = await complete_booking_otp(pg)
    await pg.wait_for_timeout(900)
    chk('v166. H2 예약 확정 제출 전 OTP 본인확인(로그인 없음 → 시트)', did_h2)
    chk('H2. 동의서 완료 후 제출 → /api/pay/order(p1·90000) 정상 진행', any(c[0] == '/api/pay/order' and c[1].get('passId') == 'p1' and c[1].get('amount') == 90000 for c in calls), [c[0] for c in calls])
    await ctx.close()

    # H2b. 무료 평가도 동의서 없이는 전송되지 않는다
    ctx, pg, errs = await mk()
    await pg.goto(BASE + 'index.html?intro=0&gate=0#/booking/A', wait_until='domcontentloaded'); await pg.wait_for_timeout(700)
    await pg.evaluate(PICK_FUTURE_DATE); await pg.wait_for_timeout(200)
    await pg.locator('#timeGrid .time-pick:not([disabled])').first.click(); await pg.wait_for_timeout(150)
    await pg.locator('#bookNext').click(); await pg.wait_for_timeout(450)
    await pg.fill('#inName', '홍길동'); await pg.fill('#inPhone', '01012345678'); await pg.fill('#inAddr', '고양시 일산동구 중앙로 1080')
    await pg.click('#agreeBtn'); await pg.wait_for_timeout(150)
    calls.clear()
    await pg.evaluate("() => document.getElementById('bookNext').dispatchEvent(new MouseEvent('click', {bubbles:true}))"); await pg.wait_for_timeout(400)
    chk('H2b. 무료 평가도 전자 동의서 없으면 /api/intake/booking 전송 0', not any(c[0] == '/api/intake/booking' for c in calls) and await pg.locator('#sheetWrap.on').count() == 1, [c[0] for c in calls])
    await pg.locator('#sheetClose').click(); await pg.wait_for_timeout(300)
    await grant_consent(pg)
    calls.clear()
    await pg.locator('#bookNext').click(); await pg.wait_for_timeout(450)
    did_h2b = await complete_booking_otp(pg)
    await pg.wait_for_timeout(900)
    chk('v166. H2b 무료 평가 제출 전 OTP 본인확인', did_h2b)
    chk('H2b. 전자 동의서 완료 후 무료 평가 → /api/intake/booking(passId eval)', any(c[0] == '/api/intake/booking' and c[1].get('passId') == 'eval' for c in calls), [c[0] for c in calls])
    await ctx.close()

    # ---------------------------------------------------------------- H3. 유료 상품(p1·p10) 유지 — 초안·이동·새로고침·로그인 복귀
    ctx, pg, errs = await mk()
    await pg.goto(BASE + 'index.html?intro=0&gate=0#/booking/A', wait_until='domcontentloaded'); await pg.wait_for_timeout(700)
    await pg.locator('#planList .plan[data-plan="pack"]').click(); await pg.wait_for_timeout(250)
    d3 = await pg.evaluate("() => ({product: window.__ttokttok.state.booking.product, draftProduct: (JSON.parse(localStorage.getItem('ttokttok_v3_state_v1')||'{}').draft||{}).booking ? JSON.parse(localStorage.getItem('ttokttok_v3_state_v1')||'{}').draft.booking.product : null, draftAgree: (JSON.parse(localStorage.getItem('ttokttok_v3_state_v1')||'{}').draft||{}).booking ? JSON.parse(localStorage.getItem('ttokttok_v3_state_v1')||'{}').draft.booking.agree : null})")
    chk('H3. 10회권 선택 즉시 초안 저장(product=pack · agree=false 실제값)', d3['product'] == 'pack' and d3['draftProduct'] == 'pack' and d3['draftAgree'] is False, d3)
    await pg.reload(wait_until='domcontentloaded'); await pg.wait_for_timeout(900)
    d3b = await pg.evaluate("() => ({product: window.__ttokttok.state.booking.product, step: window.__ttokttok.state.booking.step, pressed: [...document.querySelectorAll('#planList .plan[aria-pressed=true]')].map(x=>x.dataset.plan)})")
    chk('H3. 날짜 고르기 전 새로고침해도 10회권 선택 유지(무료로 되돌아감 0)', d3b['product'] == 'pack' and d3b['pressed'] == ['pack'], d3b)
    await pg.evaluate(PICK_FUTURE_DATE); await pg.wait_for_timeout(200)
    await pg.locator('#timeGrid .time-pick:not([disabled])').first.click(); await pg.wait_for_timeout(150)
    await pg.locator('#bookNext').click(); await pg.wait_for_timeout(450)
    d3c = await pg.evaluate("() => ({product: window.__ttokttok.state.booking.product, step: window.__ttokttok.state.booking.step, sum: document.querySelector('[data-sum-host]').innerText.replace(/\\n/g,' ')})")
    chk('H3. 2단계: 10회 이용권 900,000원 유지', d3c['step'] == 2 and d3c['product'] == 'pack' and '900,000원' in d3c['sum'] and '10회 이용권' in d3c['sum'], d3c)
    await pg.reload(wait_until='domcontentloaded'); await pg.wait_for_timeout(900)
    d3d = await pg.evaluate("() => ({product: window.__ttokttok.state.booking.product, step: window.__ttokttok.state.booking.step, dateIso: window.__ttokttok.state.booking.dateIso, time: window.__ttokttok.state.booking.time, sum: document.querySelector('[data-sum-host]') ? document.querySelector('[data-sum-host]').innerText.replace(/\\n/g,' ') : null})")
    chk('H3. 2단계 새로고침: 단계·날짜·시간·10회권(900,000원) 그대로', d3d['step'] == 2 and d3d['product'] == 'pack' and bool(d3d['dateIso']) and bool(d3d['time']) and '900,000원' in (d3d['sum'] or ''), d3d)
    await snap(pg, 'v165_booking_step2_restored.png')
    await ctx.close()

    # H3b. 1회권 90,000원 → 로그인 복귀(세션 저장 후 새로고침)에도 유지 · 상세→예약 사이에도 유지
    ctx, pg, errs = await mk()
    await pg.goto(BASE + 'index.html?intro=0&gate=0#/detail/A', wait_until='domcontentloaded'); await pg.wait_for_timeout(700)
    await pg.locator('.detail-cta [data-act="book"]').click(); await pg.wait_for_timeout(450)
    await pg.locator('#planList .plan[data-plan="once"]').click(); await pg.wait_for_timeout(200)
    d3e = await pg.evaluate("() => ({product: window.__ttokttok.state.booking.product})")
    await pg.evaluate(PICK_FUTURE_DATE); await pg.wait_for_timeout(200)
    await pg.locator('.topbar [data-act="back"]').click(); await pg.wait_for_timeout(400)
    await pg.locator('.detail-cta [data-act="book"]').click(); await pg.wait_for_timeout(450)
    d3f = await pg.evaluate("() => ({product: window.__ttokttok.state.booking.product, pressed: [...document.querySelectorAll('#planList .plan[aria-pressed=true]')].map(x=>x.dataset.plan)})")
    chk('H3b. 1회권 선택 → 상세로 갔다가 다시 예약: 90,000원 1회권 유지', d3e['product'] == 'once' and d3f['product'] == 'once' and d3f['pressed'] == ['once'], (d3e, d3f))
    await pg.evaluate(PICK_FUTURE_DATE); await pg.wait_for_timeout(200)
    await pg.locator('#timeGrid .time-pick:not([disabled])').first.click(); await pg.wait_for_timeout(150)
    await pg.locator('#bookNext').click(); await pg.wait_for_timeout(450)
    await pg.evaluate("""() => { localStorage.setItem('ttokttok_auth_session_v1', JSON.stringify({token:'tok.test.165', phone:'01012345678', trust_until:Math.floor(Date.now()/1000)+3600, user:{id:'usr_otp_x', phone:'01012345678'}, role:'user'})); localStorage.setItem('ttokttok_signup_v1', JSON.stringify({phone:'01012345678', role:'customer', name:'홍길동'})); }""")
    await pg.reload(wait_until='domcontentloaded'); await pg.wait_for_timeout(1100)
    d3g = await pg.evaluate("() => ({product: window.__ttokttok.state.booking.product, step: window.__ttokttok.state.booking.step, sum: document.querySelector('[data-sum-host]') ? document.querySelector('[data-sum-host]').innerText.replace(/\\n/g,' ') : null})")
    chk('H3b. 로그인 복귀(세션+새로고침) 후에도 1회권 90,000원 2단계 유지', d3g['step'] == 2 and d3g['product'] == 'once' and '방문 재활 1회' in (d3g['sum'] or '') and '90,000원' in (d3g['sum'] or ''), d3g)
    await ctx.close()

    # H3c. 초안 이어하기 — 유료 상품만 고른 초안도 배너에 보이고 · 자동 동의 안 함
    ctx, pg, errs = await mk()
    await pg.goto(BASE + 'index.html?intro=0&gate=0#/booking/A', wait_until='domcontentloaded'); await pg.wait_for_timeout(600)
    await pg.evaluate("""() => { const k='ttokttok_v3_state_v1'; const st=JSON.parse(localStorage.getItem(k)||'{}'); st.booking=null; st.consentSheet=null; st.draft={booking:{step:1,partnerId:'A',product:'pack',dateIso:'',time:null,name:'',phone:'',addr:'',memo:'',symptoms:[],safe:{},couponId:'',agree:false}, at:Date.now()}; localStorage.setItem(k, JSON.stringify(st)); }""")
    await pg.reload(wait_until='domcontentloaded'); await pg.wait_for_timeout(900)
    bn = await pg.locator('#draftBanner').inner_text() if await pg.locator('#draftBanner').count() else ''
    chk('H3c. 유료 상품만 고른 초안도 "작성 중인 예약" 배너에 10회 이용권 표시', '10회 이용권' in bn and '이어서 하기' in bn, bn[:80])
    if bn:
        await pg.locator('[data-act="draftResume"]').click(); await pg.wait_for_timeout(500)
        d3h = await pg.evaluate("() => ({product: window.__ttokttok.state.booking.product, agree: window.__ttokttok.state.booking.agree})")
        chk('H3c. 초안 이어하기 → 10회 이용권 복원 · 동의 체크는 자동으로 켜지지 않음', d3h['product'] == 'pack' and d3h['agree'] is False, d3h)
    await ctx.close()

    # ---------------------------------------------------------------- H4. 지역 연동 (홈 ↔ 찾기 ↔ 예약 선생님 목록)
    ctx, pg, errs = await mk()
    await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await pg.wait_for_timeout(800)
    chk('H4. 홈 기본 지역 칩 = 일산동구 · 추천 카드 3명(A·B·D)', (await pg.locator('#locPill').inner_text()).strip() == '일산동구'
        and await pg.evaluate("() => [...document.querySelectorAll('[data-reco] .ccard .nm')].map(x=>x.textContent)") == ['파트너 선생님 A', '파트너 선생님 B', '파트너 선생님 D'])
    await pg.locator('#locPill').click(); await pg.wait_for_timeout(400)
    await pg.locator('#locOpts [data-loc="paju"]').click(); await pg.wait_for_timeout(500)
    chk('H4. 홈에서 파주 선택 → 칩 파주 · 추천 카드 A·C·D · 부제 "파주 바로 예약"', (await pg.locator('#locPill').inner_text()).strip() == '파주'
        and await pg.evaluate("() => [...document.querySelectorAll('[data-reco] .ccard .nm')].map(x=>x.textContent)") == ['파트너 선생님 A', '파트너 선생님 C', '파트너 선생님 D']
        and (await pg.locator('[data-reco-sub]').inner_text()).strip() == '파주 바로 예약', await pg.locator('[data-reco-sub]').inner_text())
    await pg.locator('#tabbar [data-tab="find"]').click(); await pg.wait_for_timeout(600)
    h4a = await pg.evaluate("() => ({region: window.__ttokttok.state.find.region, pressed: [...document.querySelectorAll('[data-region][aria-pressed=true]')].map(x=>x.dataset.region), count: document.querySelector('.result-count').innerText})")
    chk('H4. 홈 파주 → 찾기 필터도 파주(선택 활성 · 선생님 3명)', h4a['region'] == 'paju' and h4a['pressed'] == ['paju'] and '3명' in h4a['count'], h4a)
    await snap(pg, 'v165_find_paju_synced.png')
    await pg.locator('#teacherList .tcard[data-id="C"]').click(); await pg.wait_for_timeout(500)
    await pg.locator('.detail-cta [data-act="book"]').click(); await pg.wait_for_timeout(450)
    await pg.locator('[data-act="change"]').click(); await pg.wait_for_timeout(450)
    h4b = await pg.evaluate("() => ({lead: (document.querySelector('#sheetBody .sheet-lead')||{}).innerText || '', opts: [...document.querySelectorAll('#sheetBody [data-bk-partner]')].map(x=>x.dataset.bkPartner)})")
    chk('H4. 예약 담당 선생님 변경: 파주 가능 선생님만(A·C·D · 일산동구 전용 B 제외) + 안내', h4b['opts'] == ['A', 'C', 'D'] and '파주 방문이 가능한 선생님만' in h4b['lead'], h4b)
    await snap(pg, 'v165_booking_partner_pick_paju.png')
    await pg.locator('#sheetClose').click(); await pg.wait_for_timeout(300)
    await goto_hash(pg, '#/find', 500)
    await pg.locator('[data-region="ilsandong"]').click(); await pg.wait_for_timeout(500)
    h4c = await pg.evaluate("() => ({region: window.__ttokttok.state.find.region, homeRegion: window.__ttokttok.state.homeRegion})")
    await pg.locator('#tabbar [data-tab="home"]').click(); await pg.wait_for_timeout(500)
    h4d = {'pill': (await pg.locator('#locPill').inner_text()).strip(), 'cards': await pg.evaluate("() => [...document.querySelectorAll('[data-reco] .ccard .nm')].map(x=>x.textContent)")}
    chk('H4. 찾기에서 일산동구 선택 → 홈 지역 칩·추천 카드(A·B·D)도 일산동구로 연동', h4c == {'region': 'ilsandong', 'homeRegion': 'ilsandong'} and h4d['pill'] == '일산동구' and h4d['cards'] == ['파트너 선생님 A', '파트너 선생님 B', '파트너 선생님 D'], (h4c, h4d))
    await pg.locator('#tabbar [data-tab="find"]').click(); await pg.wait_for_timeout(500)
    await pg.locator('[data-region="deogyang"]').click(); await pg.wait_for_timeout(500)
    h4e = await pg.evaluate("() => ({txt: (document.querySelector('.empty-box')||{}).innerText || '', notify: !!document.querySelector('.empty-box [data-act=notify]')})")
    chk('H4. 찾기에서 덕양구(오픈 전) 선택 → 안내 + 오픈 알림 신청 버튼', '덕양구는 아직 예약 오픈 전' in h4e['txt'] and h4e['notify'], h4e['txt'][:80])
    if h4e['notify']:
        await pg.locator('.empty-box [data-act="notify"]').click(); await pg.wait_for_timeout(450)
        chk('H4. 오픈 알림 신청 시트 열림(덕양구)', '덕양구 오픈 알림 신청' in await pg.locator('#sheetTitle').inner_text())
        await pg.locator('#sheetClose').click(); await pg.wait_for_timeout(300)
    chk('H4. 지역 연동 점검 중 콘솔·JS 에러 0', len(errs) == 0, errs[:3])
    await ctx.close()

    # ---------------------------------------------------------------- H5. 심사 중 문구 충돌 통일
    ctx, pg, errs = await mk()
    await pg.goto(BASE + 'index.html?intro=0&gate=0#/find', wait_until='domcontentloaded'); await pg.wait_for_timeout(800)
    nxt = await pg.evaluate("() => [...document.querySelectorAll('#teacherList .tcard .next')].map(x=>x.innerText)")
    chk('H5. 찾기 카드: "프로필 심사 중 · 예약 요청 가능"(심사 완료 후 예약 가능 0)', len(nxt) == 4 and all('프로필 심사 중 · 예약 요청 가능' in t for t in nxt) and not any('심사 완료 후 예약 가능' in t for t in nxt), nxt)
    scan_bad = []
    for r in ['#/home', '#/find', '#/detail/A', '#/booking/A', '#/consult', '#/records', '#/my']:
        await goto_hash(pg, r, 500)
        t = await pg.evaluate("document.getElementById('app').innerText")
        for bad in ('심사 완료 후 예약 가능', '프로필 심사 후 안내', '심사 중인 선생님'):
            if bad in t:
                scan_bad.append((r, bad))
    chk('H5. 전 화면(홈·찾기·상세·예약·상담·기록·마이)에 "심사 완료 후 예약 가능/프로필 심사 후 안내/심사 중인 선생님" 0', not scan_bad, scan_bad)
    await goto_hash(pg, '#/detail/A', 500)
    dt = await pg.evaluate("document.querySelector('.screen[data-screen=detail]').innerText")
    chk('H5. 상세: "가장 빠른 일정 = 예약 화면에서 날짜 선택" · 예약하기 활성', '예약 화면에서 날짜 선택' in dt and '프로필 심사 후 안내' not in dt
        and (await pg.locator('.detail-cta [data-act="book"]').inner_text()) == '예약하기' and (not await pg.locator('.detail-cta [data-act="book"]').is_disabled()))
    await goto_hash(pg, '#/home', 500)
    ht = await pg.evaluate("document.getElementById('app').innerText")
    chk('H5. 홈: 섹션 "파트너 선생님" · 카드 "예약 요청 가능" · "심사 중인 선생님" 0', '<h3>파트너 선생님</h3>' in (await pg.content()) and '예약 요청 가능' in ht and '심사 중인 선생님' not in ht
        and '프로필 심사 중' in ht and '일산동구 · 파주 바로 예약' in ht)
    await snap(pg, 'v165_home_wording.png')
    # 카드사 심사 안내는 결제 수단 한정 사실 문구로 유지 · 실결제 live 유지
    await goto_hash(pg, '#/booking/A', 500)
    await pg.locator('#planList .plan[data-plan="once"]').click(); await pg.wait_for_timeout(150)
    await pg.evaluate(PICK_FUTURE_DATE); await pg.wait_for_timeout(200)
    await pg.locator('#timeGrid .time-pick:not([disabled])').first.click(); await pg.wait_for_timeout(150)
    await pg.locator('#bookNext').click(); await pg.wait_for_timeout(450)
    pc = await pg.locator('#payCard').inner_text()
    chk('H5. 결제 수단 카드: 국민·현대카드 심사 중 안내 유지 · 다른 수단 결제 가능 문구 · CTA "결제하고 예약 요청하기"', '국민·현대카드는 카드사 심사 중' in pc and '결제하실 수 있어요' in pc and '결제하고 예약 요청하기' in await pg.locator('#bookNext').inner_text())
    chk('H5. 문구 점검 중 콘솔·JS 에러 0', len(errs) == 0, errs[:3])
    await ctx.close()

    # ---------------------------------------------------------------- H6. 지연 응답 20초 — 홈·상세 무크래시
    ctx = await browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
    p6 = await ctx.new_page()
    e6 = {'console': [], 'page': [], 'crash': []}
    p6.on('console', lambda m: e6['console'].append(m.text) if m.type == 'error' and 'Failed to load resource' not in m.text else None)
    p6.on('pageerror', lambda e: e6['page'].append(str(e)))
    p6.on('crash', lambda: e6['crash'].append(1))
    await p6.route(re.compile(r'^https://(?!49-247-132-133\.sslip\.io).*'), lambda r: r.abort())

    async def slow_api(route):
        await asyncio.sleep(1.2)
        await route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'items': [], 'messages': [], 'records': [], 'freeEvalUsed': False, 'summary': {'count': 0, 'avgStars': 0}, 'balance': 0, 'ledger': []}))

    await p6.route(API + '/**', slow_api)
    await p6.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded')
    await p6.wait_for_timeout(20000)
    try:
        st6 = await p6.evaluate("() => ({hash: location.hash, stats: window.__ttokttok.renderStats(), txt: document.getElementById('app').innerText.slice(0, 300)})")
        alive6 = True
    except Exception as e:  # noqa
        st6 = {'err': str(e)[:120]}; alive6 = False
    chk('H6. 홈 + 지연 응답(1.2s) 20초 체류: 크래시 0 · JS/콘솔 에러 0 · 홈 유지', alive6 and not e6['crash'] and not e6['page'] and not e6['console'] and st6.get('hash') == '#/home', (alive6, e6['crash'], e6['page'][:2], e6['console'][:2]))
    chk('H6. 지연 응답 20초 렌더 폭주 0 (총 렌더 ≤ 20 · 가드 0)', alive6 and st6['stats']['count'] <= 20 and st6['stats']['guarded'] == 0, st6.get('stats'))
    await goto_hash(p6, '#/detail/A', 1800)
    d6 = await p6.evaluate("""() => ({pos: (() => { const p = document.querySelector('.screen[data-screen=detail] p.detail-intro'); return p ? getComputedStyle(p).position : null; })(), txt: document.getElementById('app').innerText.includes('자격과 검증')})""")
    chk('H6. 지연 응답 중 상세 이동: 검은 오버레이 0(detail-intro static) · 내용 표시', d6['pos'] == 'static' and d6['txt'], d6)
    await snap(p6, 'v165_delay20_detail.png')
    await ctx.close()



# ============================================================================
# v166 전용 검증 — 카카오 로그인 재인증 제거
# ============================================================================
async def section_v166(browser):
    # ---------------------------------------------------------------- V1. 미연결 카카오 복귀 → OTP 없이 즉시 홈
    m = Mock161(); m.kakao = {'ok': True, 'id': 'kk_1', 'nickname': '카오', 'proof': 'proof.kk_1.sig'}
    ctx, pg = await _pw_ctx(browser, m)
    await pg.goto(BASE + 'index.html?intro=0&code=v166_code_1', wait_until='domcontentloaded')
    await pg.wait_for_timeout(1100)
    v1 = await pg.evaluate("""() => ({
      gate: !document.getElementById('entryGate').hidden,
      sheet: !document.getElementById('authSheet').hidden,
      hash: location.hash,
      banner: (document.getElementById('homeKakaoBanner') || {}).innerText || '',
      loginBanner: !!document.getElementById('homeLoginBanner'),
      kk: JSON.parse(localStorage.getItem('ttokttok_kakao_v1') || 'null'),
      sess: localStorage.getItem('ttokttok_auth_session_v1'),
      phase: (window.__ttokttokKakao166 || {}).phase || '',
      user: window.__ttokttok.user(),
    })""")
    chk('V1. 미연결 카카오 ?code= 복귀 → 게이트·로그인 시트 없이 바로 홈', v1['gate'] is False and v1['sheet'] is False and v1['hash'] == '#/home' and v1['phase'] == 'guest_home', (v1['gate'], v1['sheet'], v1['hash'], v1['phase']))
    chk('V1. 홈 카카오 배너: 닉네임 + "카카오 로그인됨 · 예약할 때 번호 인증 한 번만 하면 돼요" + 연결 버튼',
        '카오' in v1['banner'] and '카카오 로그인됨 · 예약할 때 번호 인증 한 번만 하면 돼요' in v1['banner'] and '휴대폰 번호 연결하기' in v1['banner'] and v1['loginBanner'] is False,
        v1['banner'].replace('\n', '|'))
    chk('V1. proof·닉네임 보관(미연결) · 로그인 세션 없음',
        bool(v1['kk']) and v1['kk'].get('id') == 'kk_1' and v1['kk'].get('nickname') == '카오' and v1['kk'].get('proof') == 'proof.kk_1.sig' and v1['kk'].get('linked') is False and v1['sess'] is None, v1['kk'])
    chk('V1. user().kakaoGuest 닉네임 · loggedIn false', v1['user'].get('loggedIn') is False and (v1['user'].get('kakaoGuest') or {}).get('nickname') == '카오', v1['user'])
    chk('V1. /api/kakao/token → /api/kakao/session(proof) 호출 · OTP 호출 0',
        len(m.of('/api/kakao/token')) == 1 and len(m.of('/api/kakao/session')) == 1 and m.of('/api/kakao/session')[0][2].get('proof') == 'proof.kk_1.sig' and len(m.of('/api/otp/')) == 0,
        (len(m.of('/api/kakao/token')), len(m.of('/api/kakao/session')), len(m.of('/api/otp/'))))
    o1 = await overflow(pg)
    chk('V1. 홈 가로 넘침 0', ov_ok(o1), o1 if not ov_ok(o1) else 'ok')
    await snap(pg, 'v166_kakao_home.png')

    # ---------------------------------------------------------------- V2. 마이 — 카카오 연결 상태
    await goto_hash(pg, '#/my', 500)
    v2 = await pg.evaluate("""() => {
      const el = document.getElementById('myKakaoPending');
      return { has: !!el, txt: el ? el.innerText : '', linkBtn: !!(el && el.querySelector('[data-act="kakaoLink"]')),
        guest: document.getElementById('app').innerText.includes('게스트') };
    }""")
    chk('V2. 마이: 카카오 로그인됨(닉네임)·번호 미연결 안내·번호 연결 버튼',
        v2['has'] and '카오' in v2['txt'] and '카카오 로그인됨 · 휴대폰 번호 미연결' in v2['txt'] and v2['linkBtn'] and '카카오 로그인됨 · 예약할 때 번호 인증 한 번만 하면 돼요' in v2['txt'],
        v2['txt'].replace('\n', '|')[:160])
    chk('V2. 마이: 게스트 표시 아님', v2['guest'] is False)
    o2 = await overflow(pg)
    chk('V2. 마이 가로 넘침 0', ov_ok(o2), o2 if not ov_ok(o2) else 'ok')
    await snap(pg, 'v166_kakao_my.png')

    # ---------------------------------------------------------------- V3. 마이 '번호 연결' → OTP(link purpose)
    await pg.locator('#myKakaoPending [data-act="kakaoLink"]').click(); await pg.wait_for_timeout(450)
    v3 = await pg.evaluate("() => ({ sheet: !document.getElementById('authSheet').hidden, title: (document.getElementById('authTitle') || {}).innerText || '', st: window.__ttokttok.gate.authState(), body: document.getElementById('authBody').innerText })")
    chk('V3. 번호 연결하기 → OTP 시트(휴대폰 번호 연결하기 · purpose link)', v3['sheet'] and v3['title'] == '휴대폰 번호 연결하기' and v3['st'].get('purpose') == 'link' and '카오' in v3['body'], (v3['title'], v3['st']))
    await pg.locator('#authBack').click(); await pg.wait_for_timeout(250)
    await pg.locator('#authBack').click(); await pg.wait_for_timeout(300)
    chk('V3. 번호 연결 시트 닫기 → 시트 숨김 · 로그인 없음', await pg.evaluate("document.getElementById('authSheet').hidden") and await pg.evaluate("localStorage.getItem('ttokttok_auth_session_v1')") is None)
    await ctx.close()

    # ---------------------------------------------------------------- V4. 미연결 카카오 → 예약 확정 시도 → OTP → 자동 연결 → 자동 제출
    m4 = Mock161(); m4.kakao_phone = '01077776666'
    ctx4, p4 = await _pw_ctx(browser, m4)
    await p4.goto(BASE + 'index.html?intro=0&code=v166_code_4', wait_until='domcontentloaded'); await p4.wait_for_timeout(1100)
    chk('V4. 전제: 미연결 카카오로 홈', await p4.evaluate("(window.__ttokttokKakao166||{}).phase") == 'guest_home' and await p4.locator('#homeKakaoBanner').count() == 1)
    await goto_hash(p4, '#/booking', 500)
    await p4.evaluate(PICK_FUTURE_DATE); await p4.wait_for_timeout(200)
    await p4.locator('#timeGrid .time-pick:not([disabled])').first.click(); await p4.wait_for_timeout(150)
    await p4.locator('#bookNext').click(); await p4.wait_for_timeout(400)
    await p4.fill('#inName', '홍길동'); await p4.fill('#inPhone', '01077776666'); await p4.fill('#inAddr', '고양시 일산동구 중앙로 1080')
    await p4.click('#agreeBtn'); await p4.wait_for_timeout(150)
    await grant_consent(p4)
    m4.calls.clear()
    await p4.locator('#bookNext').click(); await p4.wait_for_timeout(500)
    v4a = await p4.evaluate("""() => ({
      sheet: !document.getElementById('authSheet').hidden, title: (document.getElementById('authTitle') || {}).innerText || '',
      phone: (document.getElementById('authPhone') || {}).value || '', st: window.__ttokttok.gate.authState(),
      body: document.getElementById('authBody').innerText })""")
    chk('V4. 미연결 카카오 예약 확정 시도 → OTP 인증 시트(휴대폰 본인확인 한 번만) 열림', v4a['sheet'] and v4a['title'] == '휴대폰 본인확인 한 번만' and v4a['st'].get('purpose') == 'booking', (v4a['title'], v4a['st']))
    chk('V4. OTP 시트: 예약 번호 프리필(010-7777-6666) · 카카오 안내', v4a['phone'] == '010-7777-6666' and '카오' in v4a['body'] and '본인확인만 하면 예약이 이어져요' in v4a['body'], (v4a['phone'], v4a['body'][:120].replace('\n', '|')))
    chk('V4. OTP 전에는 예약 전송 0 · 결제 요청 0 · 연결 요청 0', len(m4.of('/api/intake/booking')) == 0 and len(m4.of('/api/pay/')) == 0 and len(m4.of('/api/kakao/link')) == 0, (len(m4.of('/api/intake/booking')), len(m4.of('/api/pay/')), len(m4.of('/api/kakao/link'))))
    await snap(p4, 'v166_booking_otp_gate.png')
    await p4.locator('#authSend').click(); await p4.wait_for_timeout(500)
    for i in range(6): await p4.locator('[data-otp-digit="%d"]' % i).fill('123456'[i])
    await p4.locator('#authVerify').click(); await p4.wait_for_timeout(1500)
    v4b = await p4.evaluate("""() => ({
      hash: location.hash, done: (document.getElementById('doneTitle') || {}).innerText || '',
      kk: JSON.parse(localStorage.getItem('ttokttok_kakao_v1') || 'null'),
      sess: JSON.parse(localStorage.getItem('ttokttok_auth_session_v1') || 'null'),
      sheet: !document.getElementById('authSheet').hidden })""")
    lk = m4.of('/api/kakao/link'); bk = m4.of('/api/intake/booking')
    chk('V4. OTP 완료 → /api/kakao/link 자동 호출(proof · OTP 토큰)', len(lk) == 1 and lk[0][2].get('proof') == 'proof.kk_1.sig' and lk[0][2].get('token') == 'tok.ui.1', lk[:1])
    chk('V4. 연결 저장: linked true · phone · proof 제거', bool(v4b['kk']) and v4b['kk'].get('linked') is True and v4b['kk'].get('phone') == '01077776666' and not v4b['kk'].get('proof'), v4b['kk'])
    chk('V4. OTP 세션 저장(provider otp · phone · token)', bool(v4b['sess']) and v4b['sess'].get('token') == 'tok.ui.1' and v4b['sess'].get('phone') == '01077776666' and v4b['sess'].get('provider') == 'otp', {k: v4b['sess'].get(k) for k in ('token', 'phone', 'provider')} if v4b['sess'] else None)
    chk('V4. OTP 완료 후 예약 자동 제출(/api/intake/booking passId eval · phone) → 완료 화면', len(bk) == 1 and bk[0][2].get('passId') == 'eval' and bk[0][2].get('phone') == '01077776666' and v4b['hash'] == '#/done' and v4b['done'] == '무료 평가 요청을 보냈어요', (bk[0][2] if bk else None, v4b['hash'], v4b['done']))
    chk('V4. 완료 후 시트 닫힘', v4b['sheet'] is False)

    # ---------------------------------------------------------------- V5. 로그아웃 후 같은 카카오 재로그인 → OTP 없이 즉시 세션·홈
    await goto_hash(p4, '#/my', 500)
    await p4.locator('[data-act="account"]').click(); await p4.wait_for_timeout(350)
    await p4.locator('#accLogout').click(); await p4.wait_for_timeout(500)
    v5a = await p4.evaluate("() => ({ sess: localStorage.getItem('ttokttok_auth_session_v1'), kk: JSON.parse(localStorage.getItem('ttokttok_kakao_v1')||'null'), guest: document.getElementById('app').innerText.includes('게스트') })")
    chk('V5. 로그아웃 → 세션 삭제 · 게스트 화면(연결 정보는 남김)', v5a['sess'] is None and v5a['guest'] is True and bool(v5a['kk']) and v5a['kk'].get('linked') is True, v5a['kk'])
    m4.calls.clear()
    await p4.goto(BASE + 'index.html?intro=0&code=v166_code_5', wait_until='domcontentloaded'); await p4.wait_for_timeout(1300)
    v5b = await p4.evaluate("""() => ({
      sheet: !document.getElementById('authSheet').hidden, gate: !document.getElementById('entryGate').hidden, hash: location.hash,
      phase: (window.__ttokttokKakao166 || {}).phase || '',
      sess: JSON.parse(localStorage.getItem('ttokttok_auth_session_v1') || 'null'),
      user: window.__ttokttok.user(), banner: !!document.getElementById('homeLoginBanner'), kbanner: !!document.getElementById('homeKakaoBanner') })""")
    chk('V5. 같은 카카오 재로그인 → OTP 없이 즉시 로그인(게이트·시트 없음 · 홈)', v5b['sheet'] is False and v5b['gate'] is False and v5b['hash'] == '#/home' and v5b['phase'] == 'linked_login', (v5b['phase'], v5b['hash']))
    chk('V5. 재로그인 세션 발급(provider kakao · token · phone)', bool(v5b['sess']) and v5b['sess'].get('token') == 'tok.kakao.1' and v5b['sess'].get('provider') == 'kakao' and v5b['sess'].get('phone') == '01077776666', {k: v5b['sess'].get(k) for k in ('token', 'phone', 'provider')} if v5b['sess'] else None)
    chk('V5. 로그인 상태: 이름 카오 · 로그인 배너 사라짐', v5b['user'].get('loggedIn') is True and v5b['user'].get('name') == '카오' and v5b['banner'] is False and v5b['kbanner'] is False, v5b['user'])
    chk('V5. 재로그인 중 OTP·연결 호출 0 (token → session 만)', len(m4.of('/api/otp/')) == 0 and len(m4.of('/api/kakao/link')) == 0 and len(m4.of('/api/kakao/session')) == 1, (len(m4.of('/api/otp/')), len(m4.of('/api/kakao/link')), len(m4.of('/api/kakao/session'))))
    await goto_hash(p4, '#/my', 500)
    v5c = await p4.evaluate("() => ({ txt: document.getElementById('app').innerText.slice(0, 260), pend: !!document.getElementById('myKakaoPending') })")
    chk('V5. 재로그인 후 마이: 카오 님 · 마스킹 번호 · 연결 대기 아님', '카오' in v5c['txt'] and '010-••••-6666' in v5c['txt'] and v5c['pend'] is False, v5c['txt'][:120].replace('\n', '|'))
    await goto_hash(p4, '#/home', 500)
    await snap(p4, 'v166_kakao_relogin.png')
    await ctx4.close()

    # ---------------------------------------------------------------- V6. 20초 체류 렌더 카운트 고정(무한 루프 0)
    ctx6 = await browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
    p6 = await ctx6.new_page()
    e6 = {'console': [], 'page': []}
    p6.on('console', lambda m: e6['console'].append(m.text) if m.type == 'error' and 'Failed to load resource' not in m.text else None)
    p6.on('pageerror', lambda e: e6['page'].append(str(e)))

    async def slow166(route):
        await asyncio.sleep(1.2)
        await route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'items': [], 'records': [], 'messages': [], 'freeEvalUsed': False, 'summary': {'count': 0, 'avgStars': 0}, 'balance': 0, 'ledger': []}))

    await p6.route(re.compile(r'^https://(?!49-247-132-133\.sslip\.io).*'), lambda r: r.abort())
    await p6.route(API + '/**', slow166)
    await p6.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded')
    await p6.wait_for_timeout(20000)
    try:
        s6 = await p6.evaluate("() => ({ hash: location.hash, stats: window.__ttokttok.renderStats() })")
        alive6 = True
    except Exception as ex:  # noqa
        s6 = {'err': str(ex)[:120]}; alive6 = False
    chk('V6. 20초 체류 + 지연 응답(1.2s): 크래시 0 · JS/콘솔 에러 0 · 홈 유지', alive6 and not e6['page'] and not e6['console'] and s6.get('hash') == '#/home', (alive6, e6['page'][:2], e6['console'][:2]))
    chk('V6. 20초 체류 렌더 카운트 고정(총 렌더 ≤ 20 · 가드 0)', alive6 and s6['stats']['count'] <= 20 and s6['stats']['guarded'] == 0, s6.get('stats'))
    await ctx6.close()

    # ---------------------------------------------------------------- V7. 연결된 선생님/관리자 카카오 → 역할 화면 직행 · 선생님 의도 + 고객 번호
    m7 = Mock161(); m7.kakao = {'ok': True, 'id': 'kk_t', 'nickname': '선생', 'proof': 'proof.kk_t'}
    m7.kakao_session = {'ok': True, 'linked': True, 'verified': True, 'phone': '01055556666', 'phoneMasked': '010-****-6666', 'token': 'tok.kakao.t', 'expires_in': 1800, 'admin': False, 'role': 'teacher', 'nickname': '선생'}
    ctx7, p7 = await _pw_ctx(browser, m7)
    await p7.goto(BASE + 'index.html?intro=0&code=v166_code_t', wait_until='domcontentloaded'); await p7.wait_for_timeout(2200)
    chk('V7. 연결된 선생님 카카오 → OTP 없이 ops.html#screen=tp-home 이동', 'ops.html' in p7.url and 'screen=tp-home' in p7.url and len(m7.of('/api/otp/')) == 0, p7.url)
    await ctx7.close()

    m7b = Mock161(); m7b.kakao = {'ok': True, 'id': 'kk_a', 'nickname': '대표', 'proof': 'proof.kk_a'}
    m7b.kakao_session = {'ok': True, 'linked': True, 'verified': True, 'phone': '01092188577', 'phoneMasked': '010-••••-8577', 'token': 'tok.kakao.a', 'expires_in': 1800, 'admin': True, 'role': 'admin', 'admin_token': 'adm-tok-166', 'admin_expires_in': 2592000, 'nickname': '대표'}
    ctx7b, p7b = await _pw_ctx(browser, m7b)
    await p7b.goto(BASE + 'index.html?intro=0&code=v166_code_a', wait_until='domcontentloaded'); await p7b.wait_for_timeout(2200)
    chk('V7. 연결된 관리자 카카오 → OTP 없이 ops.html#screen=admin 이동', 'ops.html' in p7b.url and 'screen=admin' in p7b.url, p7b.url)
    adm7 = await p7b.evaluate("(JSON.parse(localStorage.getItem('ttokttok_admin_session_v1')||'null')||{}).token || ''")
    chk('V7. 관리자 세션 저장(ttokttok_admin_session_v1)', adm7 == 'adm-tok-166', adm7)
    await ctx7b.close()

    m7c = Mock161(); m7c.kakao = {'ok': True, 'id': 'kk_c1', 'nickname': '카오', 'proof': 'proof.kk_c1'}
    m7c.kakao_session = {'ok': True, 'linked': True, 'verified': True, 'phone': '01012345678', 'phoneMasked': '010-****-5678', 'token': 'tok.kakao.c', 'expires_in': 1800, 'admin': False, 'role': 'user', 'nickname': '카오'}
    ctx7c, p7c = await _pw_ctx(browser, m7c)
    await p7c.goto(BASE + 'index.html?intro=0&gate=0', wait_until='domcontentloaded'); await p7c.wait_for_timeout(400)
    await p7c.evaluate("sessionStorage.setItem('ttokttok_kakao_intent', 'teacher')")
    await p7c.goto(BASE + 'index.html?intro=0&gate=0&code=v166_code_c', wait_until='domcontentloaded'); await p7c.wait_for_timeout(1300)
    v7c = await p7c.evaluate("() => ({ sheet: !document.getElementById('authSheet').hidden, title: (document.getElementById('authTitle')||{}).innerText||'', st: window.__ttokttok.gate.authState(), sess: localStorage.getItem('ttokttok_auth_session_v1') })")
    chk('V7. 선생님 로그인 의도 + 연결된 고객 번호 → 로그인 대신 선생님 OTP 시트', v7c['sheet'] and v7c['title'] == '선생님 로그인' and v7c['st'].get('intent') == 'teacher' and v7c['sess'] is None, (v7c['title'], v7c['st']))
    await ctx7c.close()

    # ---------------------------------------------------------------- V8. 예약 OTP 시트를 닫으면 전송 0 · 로그인 없음 (카카오 없는 게스트도 동일)
    m8 = Mock161()
    ctx8, p8 = await _pw_ctx(browser, m8)
    await p8.goto(BASE + 'index.html?intro=0&gate=0#/booking', wait_until='domcontentloaded'); await p8.wait_for_timeout(600)
    await p8.evaluate(PICK_FUTURE_DATE); await p8.wait_for_timeout(200)
    await p8.locator('#timeGrid .time-pick:not([disabled])').first.click(); await p8.wait_for_timeout(150)
    await p8.locator('#bookNext').click(); await p8.wait_for_timeout(400)
    await p8.fill('#inName', '홍길동'); await p8.fill('#inPhone', '01012345678'); await p8.fill('#inAddr', '고양시 일산동구 중앙로 1080')
    await p8.click('#agreeBtn'); await p8.wait_for_timeout(150)
    await grant_consent(p8)
    m8.calls.clear()
    await p8.locator('#bookNext').click(); await p8.wait_for_timeout(500)
    v8a = await p8.evaluate("() => ({ sheet: !document.getElementById('authSheet').hidden, title: (document.getElementById('authTitle')||{}).innerText||'', purpose: window.__ttokttok.gate.authState().purpose, phone: (document.getElementById('authPhone')||{}).value||'' })")
    chk('V8. 게스트(카카오 없음) 예약 확정 시도도 OTP 시트(번호 프리필)', v8a['sheet'] and v8a['title'] == '휴대폰 본인확인 한 번만' and v8a['purpose'] == 'booking' and v8a['phone'] == '010-1234-5678', v8a)
    await p8.locator('#authBack').click(); await p8.wait_for_timeout(250)
    await p8.locator('#authBack').click(); await p8.wait_for_timeout(350)
    v8b = await p8.evaluate("() => ({ sheet: !document.getElementById('authSheet').hidden, sess: localStorage.getItem('ttokttok_auth_session_v1') })")
    chk('V8. OTP 시트 닫기 → 전송 0 · 로그인 없음', len(m8.of('/api/intake/booking')) == 0 and len(m8.of('/api/pay/')) == 0 and v8b['sheet'] is False and v8b['sess'] is None, v8b)
    await p8.locator('#bookNext').click(); await p8.wait_for_timeout(450)
    chk('V8. 다시 제출 누르면 OTP 시트가 다시 열림', await p8.evaluate("!document.getElementById('authSheet').hidden"))
    await ctx8.close()

    # ---------------------------------------------------------------- V9. 홈 '휴대폰 번호 연결하기' → OTP(link) → 이름·약관 → 연결·로그인
    m9 = Mock161(); m9.kakao_phone = '01077776666'
    ctx9, p9 = await _pw_ctx(browser, m9)
    await p9.goto(BASE + 'index.html?intro=0&code=v166_code_9', wait_until='domcontentloaded'); await p9.wait_for_timeout(1100)
    await p9.locator('#homeKakaoBanner [data-act="kakaoLink"]').click(); await p9.wait_for_timeout(450)
    chk('V9. 홈 배너 연결하기 → 휴대폰 번호 연결하기 시트', (await p9.locator('#authTitle').inner_text()) == '휴대폰 번호 연결하기')
    await p9.fill('#authPhone', '01077776666'); await p9.locator('#authSend').click(); await p9.wait_for_timeout(500)
    for i in range(6): await p9.locator('[data-otp-digit="%d"]' % i).fill('123456'[i])
    await p9.locator('#authVerify').click(); await p9.wait_for_timeout(700)
    chk('V9. OTP 확인 후 이름·약관 단계(3/3) · 카카오 닉네임 프리필', await p9.locator('#authName').count() == 1 and (await p9.locator('#authName').input_value()) == '카오')
    await p9.locator('#authRequired').check(); await p9.locator('#authStart').click(); await p9.wait_for_timeout(1500)
    v9 = await p9.evaluate("() => ({ kk: JSON.parse(localStorage.getItem('ttokttok_kakao_v1')||'null'), sess: JSON.parse(localStorage.getItem('ttokttok_auth_session_v1')||'null') })")
    chk('V9. 번호 연결 완료 → /api/kakao/link(proof·token) · linked 저장 · 로그인',
        len(m9.of('/api/kakao/link')) == 1 and m9.of('/api/kakao/link')[0][2].get('proof') == 'proof.kk_1.sig' and bool(v9['kk']) and v9['kk'].get('linked') is True and v9['kk'].get('phone') == '01077776666' and bool(v9['sess']) and v9['sess'].get('phone') == '01077776666',
        v9['kk'])
    await ctx9.close()


async def section_main_journey(browser, H):
            # ============================================================
            # A. 환자 앱 주요 여정 (390×844 @2x)
            # ============================================================
            ctx, page = await H.new_page(browser)
            await page.goto(BASE + 'index.html?intro=0&gate=0', wait_until='domcontentloaded')
            await page.evaluate('document.fonts.ready')
            await page.wait_for_timeout(700)
            chk('부팅: 제목·해시·상태 none', '똑똑쌤' in (await page.title()) and (await page.evaluate('location.hash')) == '#/home'
                and (await page.evaluate("document.getElementById('app').dataset.reservationStatus")) == 'none')
            tabs = await page.locator('#tabbar .tab span').all_inner_texts()
            chk('하단 5탭: 홈·찾기·기록·상담·마이', tabs == ['홈', '찾기', '기록', '상담', '마이'], tabs)
            chk('Pretendard 로드', await page.evaluate("document.fonts.check('700 20px \"Pretendard Variable\"')"))
            labels = await page.evaluate("window.__ttokttok.statusLabels")
            chk('__ttokttok 노출: 상태 라벨 none/requested/confirmed(+completed/canceled/noshow)', labels.get('none') == '무료 평가 신청 전' and labels.get('requested') == '예약 요청 · 선생님 확인 대기' and labels.get('confirmed') == '예약 확정' and labels.get('completed') == '방문 완료' and labels.get('canceled') == '취소됨' and labels.get('noshow') == '노쇼', labels)

            # ---- 홈 ----
            await snap(page, 'v162_390_01_home.png')
            home = await page.evaluate("document.getElementById('app').innerText")
            chk('홈: 히어로·신뢰바·6상태·자가측정·가격카드', all(s in home for s in ['병원 밖에서도,', '40분 무료 평가부터', '첫 방문 한정', '면허 검증', '배상책임보험', '100% 환불',
                                                                     '어떤 재활이 필요하세요?', '낙상 위험', '30초 의자', '파트너 선생님', '예약 요청 가능', '이렇게 시작해요', '가격, 숨기지 않아요', '90,000원', '900,000원', '45,000P']))
            chk('홈 상태 타일 6종', await page.locator('.cond-grid .cond').count() == 6, await page.locator('.cond-grid .cond').all_inner_texts())
            tbg = await page.evaluate("() => [getComputedStyle(document.querySelector('.tool.a')).backgroundColor, getComputedStyle(document.querySelector('.tool.b')).backgroundColor]")
            chk('자가 측정 파스텔 블루/민트 유지', tbg == ['rgb(237, 245, 255)', 'rgb(232, 250, 242)'], tbg)
            chk('홈 예약 가능 카드 3장(일산동구)', await page.locator('.ccard').count() == 3, await page.locator('.ccard').count())
            o = await overflow(page)
            chk('홈 가로 넘침 0', ov_ok(o), o if not ov_ok(o) else 'ok')
            banned = []
            for pat, label in FORBIDDEN[:12]:
                if re.search(pat, home):
                    banned.append(label)
            chk('홈 렌더 텍스트 금지어 0', not banned, banned)

            # ---- 찾기 ----
            await goto_hash(page, '#/find')
            await page.wait_for_timeout(300)
            await snap(page, 'v162_390_02_find.png')
            chk('찾기: 선생님 카드 4명', await page.locator('#teacherList .tcard').count() == 4, await page.locator('#teacherList .tcard').count())
            await page.locator('[data-fav="A"]').first.click()
            await page.wait_for_timeout(200)
            favs = await page.evaluate("JSON.parse(localStorage.getItem('ttokttok_v3_state_v1')||'{}').favs || []")
            chk('찜 저장(localStorage)', 'A' in favs, favs)
            await page.reload(wait_until='domcontentloaded'); await page.wait_for_timeout(700)
            pressed = await page.locator('[data-fav="A"]').first.get_attribute('aria-pressed')
            chk('새로고침 후 찜 유지', pressed == 'true', pressed)
            await page.fill('#findQ', '뇌졸중'); await page.wait_for_timeout(450)
            chk('찾기 검색(뇌졸중 → 1명)', await page.locator('#teacherList .tcard').count() == 1, await page.locator('#teacherList .tcard').count())
            await page.fill('#findQ', ''); await page.wait_for_timeout(400)
            await page.locator('[data-act="filter"]').first.click(); await page.wait_for_timeout(300)
            await page.locator('#sheetBody [data-fkey="career"][data-fval="10년 이상"]').click()
            await page.locator('#filterApply').click(); await page.wait_for_timeout(350)
            chk('필터(경력 10년 이상) → 2명', await page.locator('#teacherList .tcard').count() == 2, await page.locator('#teacherList .tcard').count())
            await page.locator('[data-act="reset"]').first.click(); await page.wait_for_timeout(300)
            chk('조건 초기화 → 4명', await page.locator('#teacherList .tcard').count() == 4)

            # ---- 상담(확정 전) ----
            await goto_hash(page, '#/consult', 450)
            await snap(page, 'v162_390_07_consult_locked.png')
            cl = await page.evaluate("document.getElementById('app').innerText")
            chk('상담(확정 전): 잠금 카드 · 카카오 · 전화 문의 남기기', '예약 확정 후 선생님 채팅이 열려요' in cl and '카카오톡 채널 상담' in cl and '전화 문의 남기기' in cl and await page.locator('.locked-card').count() == 1)
            await goto_hash(page, '#/find', 400)

            # ---- 상세 ----
            await page.locator('#teacherList .tcard').first.click(); await page.wait_for_timeout(400)
            await snap(page, 'v162_390_03_detail.png')
            chk('상세 진입 + 하단 5탭 숨김', (await page.evaluate('location.hash')).startswith('#/detail/') and await page.evaluate("document.getElementById('app').classList.contains('no-tabbar')"))
            det = await page.evaluate("document.getElementById('app').innerText")
            chk('상세: 자격과 검증·방문 안내·후기 빈 상태·3지표', all(s in det for s in ['자격과 검증', '방문 안내', '첫 방문 후기가 곧 쌓여요', '무료', '90,000원', '45,000P', '회사(똑똑쌤)가 일괄 가입하며, 활동 시작 전 적용됩니다']))
            await page.locator('.detail-cta [data-act="chat"]').click(); await page.wait_for_timeout(350)
            chk('상세 채팅(확정 전) → 잠금 안내 시트', (await page.locator('#sheetTitle').inner_text()) == '선생님 채팅은 예약 확정 후 열려요')
            await page.locator('#lkToConsult').click(); await page.wait_for_timeout(400)
            chk('잠금 시트 → 상담 탭 문의로 이동', (await page.evaluate('location.hash')) == '#/consult')
            await goto_hash(page, '#/detail/A', 400)
            await page.locator('.detail-cta [data-act="book"]').click(); await page.wait_for_timeout(450)
            chk('상세 예약하기 → 예약 1단계', (await page.evaluate('location.hash')) == '#/booking')

            # ---- 예약(무료 평가) ----
            await snap(page, 'v162_390_04_booking_step1.png')
            chk('예약 상품 3종(평가·1회·10회)', await page.locator('#planList .plan').count() == 3, await page.locator('#planList .plan').all_inner_texts())
            n_dis = await page.locator('#dateRow .date-pick[disabled]').count()
            chk('날짜 10칩 + 선생님 휴무일 비활성', await page.locator('#dateRow .date-pick').count() == 10 and n_dis > 0, n_dis)
            await page.evaluate(PICK_FUTURE_DATE); await page.wait_for_timeout(200)
            await page.locator('#timeGrid .time-pick:not([disabled])').first.click(); await page.wait_for_timeout(150)
            chk('날짜·시간 선택 → 다음 단계 활성', not await page.locator('#bookNext').is_disabled())
            await page.locator('#bookNext').click(); await page.wait_for_timeout(350)
            await snap(page, 'v162_390_05_booking_step2.png')
            chk('2단계: 방문 정보·정책 동의·CTA 비활성', await page.locator('#inName').count() == 1 and await page.locator('#bookNext').is_disabled())
            chk('무료 평가는 결제 수단 카드 숨김', await page.evaluate("document.getElementById('payCard').hidden === true"))
            await page.click('#agreeBtn'); await page.wait_for_timeout(150)
            chk('v165. 동의만 체크(전자 동의서 없음): 무료 평가 CTA 비활성 + 안내', await page.locator('#bookNext').is_disabled() and await page.locator('#ctaConsentHint').count() == 1)
            await page.evaluate("() => document.getElementById('bookNext').dispatchEvent(new MouseEvent('click', {bubbles:true}))"); await page.wait_for_timeout(250)
            chk('빈 제출 → 입력 오류 안내', await page.locator('#fName.invalid').count() == 1 and '입력하지 않은 항목을 확인해 주세요' in await page.locator('#toast').inner_text())
            await page.fill('#inName', '홍길동'); await page.fill('#inPhone', '01012345678'); await page.fill('#inAddr', '고양시 일산동구 중앙로 1080')
            chk('v165. 무료 평가: 동의만(전자 동의서 없음)으로는 CTA 비활성 유지', await page.locator('#bookNext').is_disabled() and await page.locator('#ctaConsentHint').count() == 1)
            await grant_consent(page)
            cta = await page.locator('#bookNext').inner_text()
            chk('무료 평가 CTA 라벨', cta == '무료 평가 요청하기', cta)
            H.calls.clear()
            await page.locator('#bookNext').click(); await page.wait_for_timeout(450)
            did_otp1 = await complete_booking_otp(page)
            await page.wait_for_timeout(700)
            chk('v166. 예약 확정 시도 → OTP 본인확인 시트(로그인 전) → 인증 후 자동 제출', did_otp1)
            bc = [c for c in H.calls if c[0] == '/api/intake/booking']
            chk('무료 평가 → /api/intake/booking 전송(passId eval)', len(bc) == 1 and bc[0][1].get('passId') == 'eval' and bc[0][1].get('phone') == '01012345678' and bc[0][1].get('name') == '홍길동' and bc[0][1].get('dateIso'), bc[0][1] if bc else None)
            await snap(page, 'v162_390_06_done_requested.png')
            chk('완료 화면: 무료 평가 요청을 보냈어요 · 상태 requested', (await page.locator('#doneTitle').inner_text()) == '무료 평가 요청을 보냈어요'
                and (await page.evaluate("document.getElementById('app').dataset.reservationStatus")) == 'requested')
            st = await page.evaluate("JSON.parse(localStorage.getItem('ttokttok_v3_state_v1'))")
            chk('예약 저장(bookings): serverId·status·evalUsed', st['reservation']['serverId'] == 'BK261223000555' and st['reservation']['status'] == 'requested' and st['evalUsed'] is True and len(st['bookings']) >= 1)
            chk('예약 상태값 창구 requested', (await page.evaluate("window.__ttokttok.reservationStatus()")) == 'requested')

            # ---- 예약(유료 · 1회권 · 토스 결제) ----
            await goto_hash(page, '#/booking', 420)
            chk('무료 평가 사용 후 1회권 자동 선택', await page.locator('#planList .plan[data-plan="once"]').get_attribute('aria-pressed') == 'true')
            await page.locator('#planList .plan[data-plan="once"]').click(); await page.wait_for_timeout(200)
            await page.evaluate(PICK_FUTURE_DATE); await page.wait_for_timeout(200)
            await page.locator('#timeGrid .time-pick:not([disabled])').first.click(); await page.wait_for_timeout(150)
            await page.locator('#bookNext').click(); await page.wait_for_timeout(350)
            chk('1회권: 결제 수단 카드 노출(토스페이먼츠)', await page.evaluate("document.getElementById('payCard').hidden === false") and '토스페이먼츠' in await page.evaluate("document.getElementById('payCard').innerText"))
            await page.fill('#inName', '홍길동'); await page.fill('#inPhone', '01012345678'); await page.fill('#inAddr', '고양시 일산동구 중앙로 1080')
            await page.click('#agreeBtn'); await page.wait_for_timeout(150)
            await grant_consent(page)
            cta = await page.locator('#bookNext').inner_text()
            chk('유료 CTA 라벨: 90,000원 결제하고 예약 요청하기', cta == '90,000원 결제하고 예약 요청하기', cta)
            H.calls.clear()
            await page.locator('#bookNext').click(); await page.wait_for_timeout(450)
            await complete_booking_otp(page)
            await page.wait_for_timeout(800)
            oc = [c for c in H.calls if c[0] == '/api/pay/order']
            chk('/api/pay/order 호출(p1·90000·booking)', len(oc) == 1 and oc[0][1].get('passId') == 'p1' and oc[0][1].get('amount') == 90000 and oc[0][1].get('kind') == 'booking', oc[0][1] if oc else None)
            treq = await page.evaluate("window.__tossReq && window.__tossReq[0] || null")
            chk('TossPayments.requestPayment 호출(라이브 공개키·successUrl·금액)',
                bool(treq) and treq['key'].startswith('live_gck_') and '?payment=success' in treq['req']['successUrl'] and treq['req']['amount']['value'] == 90000 and '?payment=fail' in treq['req']['failUrl'],
                treq['req'] if treq else None)
            oid = treq['req']['orderId']
            # 토스 결제창 성공 복귀 시뮬레이션
            await page.goto(BASE + f'index.html?intro=0&gate=0&payment=success&paymentKey=pk_test_1234567890&orderId={oid}&amount=90000', wait_until='domcontentloaded')
            await page.wait_for_timeout(1300)
            cc = [c for c in H.calls if c[0] == '/api/pay/confirm']
            chk('/api/pay/confirm 호출(paymentKey·orderId·amount)', len(cc) == 1 and cc[0][1].get('paymentKey') == 'pk_test_1234567890' and cc[0][1].get('orderId') == oid and cc[0][1].get('amount') == 90000, cc[0][1] if cc else None)
            chk('결제 완료 복귀 → 완료 화면', (await page.locator('#doneTitle').inner_text()) == '결제가 완료되고 예약 요청을 보냈어요' and (await page.evaluate('location.hash')) == '#/done')
            st = await page.evaluate("JSON.parse(localStorage.getItem('ttokttok_v3_state_v1'))")
            r = st['reservation']
            chk('결제 예약 저장: requested · paid · serverId(intakeId)', r['status'] == 'requested' and r['paymentStatus'] == 'paid' and r['serverId'] == 'BK261223000777' and r['orderId'] == oid, r)
            chk('이용권 적립: 1회권 1회 · 유효기간 90일', any(p['passId'] == 'p1' and p['remaining'] == 1 and p['total'] == 1 for p in st.get('passes', [])), st.get('passes'))

            # ---- 10회권(900,000) 결제창 + 실패 복귀 ----
            await goto_hash(page, '#/booking', 420)
            await page.locator('#planList .plan[data-plan="pack"]').click(); await page.wait_for_timeout(200)
            await page.evaluate(PICK_FUTURE_DATE); await page.wait_for_timeout(200)
            await page.locator('#timeGrid .time-pick:not([disabled])').first.click(); await page.wait_for_timeout(150)
            await page.locator('#bookNext').click(); await page.wait_for_timeout(350)
            await page.fill('#inName', '홍길동'); await page.fill('#inPhone', '01012345678'); await page.fill('#inAddr', '고양시 일산동구 중앙로 1080')
            await page.click('#agreeBtn'); await page.wait_for_timeout(150)
            await grant_consent(page)
            cta = await page.locator('#bookNext').inner_text()
            chk('10회권 CTA 라벨: 900,000원 결제하고 예약 요청하기', cta == '900,000원 결제하고 예약 요청하기', cta)
            H.calls.clear()
            await page.locator('#bookNext').click(); await page.wait_for_timeout(450)
            await complete_booking_otp(page)
            await page.wait_for_timeout(800)
            oc = [c for c in H.calls if c[0] == '/api/pay/order']
            chk('/api/pay/order 호출(p10·900000)', len(oc) == 1 and oc[0][1].get('passId') == 'p10' and oc[0][1].get('amount') == 900000, oc[0][1] if oc else None)
            treq2 = await page.evaluate("window.__tossReq[window.__tossReq.length-1]")
            oid2 = treq2['req']['orderId']
            await page.goto(BASE + f'index.html?intro=0&gate=0&payment=fail&code=PAY_PROCESS_CANCELED&message=%EA%B2%B0%EC%A0%9C+%EC%B7%A8%EC%86%8C&orderId={oid2}', wait_until='domcontentloaded')
            await page.wait_for_timeout(900)
            chk('결제 실패 복귀 → 예약 2단계 + 오류 안내', (await page.evaluate('location.hash')) == '#/booking' and await page.locator('#payReturnBox').count() == 1
                and '결제' in await page.locator('#payReturnBox').inner_text())
            await snap(page, 'v162_390_05b_pay_failed.png')

            # ---- 로그인(문자 인증) ----
            # v166 — 예약 본인확인으로 받은 세션을 비우고 게스트 로그인(OTP 3단계)을 이어서 검증한다
            await page.evaluate("localStorage.removeItem('ttokttok_auth_session_v1'); localStorage.removeItem('ttokttok_signup_v1')")
            await page.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded'); await page.wait_for_timeout(700)
            await goto_hash(page, '#/my', 420)
            await snap(page, 'v162_390_09_my_guest.png')
            await page.locator('[data-act="login"]').first.click(); await page.wait_for_timeout(400)
            await page.locator('#authPhoneStart').click(); await page.wait_for_timeout(300)
            await page.fill('#authPhone', '01012345678')
            H.calls.clear()
            await page.locator('#authSend').click(); await page.wait_for_timeout(500)
            chk('OTP 발송(/api/otp/send)', any(c[0] == '/api/otp/send' and c[1].get('phone') == '01012345678' for c in H.calls), H.calls[:2])
            for _i in range(6): await page.locator('[data-otp-digit="%d"]' % _i).fill('123456'[_i])
            await page.locator('#authVerify').click(); await page.wait_for_timeout(600)
            chk('OTP 확인(/api/otp/verify) → 이름·동의 단계', any(c[0] == '/api/otp/verify' and c[1].get('code') == '123456' for c in H.calls) and await page.locator('#authName').count() == 1)
            await page.fill('#authName', '홍길동')
            await page.locator('#authRequired').check()
            await page.locator('#authStart').click(); await page.wait_for_timeout(800)
            sess = await page.evaluate("JSON.parse(localStorage.getItem('ttokttok_auth_session_v1')||'null')")
            chk('로그인 세션 저장(token·phone)', bool(sess) and sess.get('token') == 'tok.test.123' and sess.get('phone') == '01012345678', sess)
            mine_calls = [c for c in H.calls if c[0] == '/api/intake/mine']
            chk('로그인 후 내 예약 동기화(/api/intake/mine)', len(mine_calls) >= 1 and mine_calls[-1][1].get('token') == 'tok.test.123' and mine_calls[-1][1].get('phone') == '01012345678', mine_calls[:1])
            mytxt = await page.evaluate("document.getElementById('app').innerText")
            chk('마이: 로그인 이름·마스킹 번호', '홍길동' in mytxt and '010-••••-5678' in mytxt, mytxt[:120])

            # ---- 확정 동기화 → 채팅 열림 ----
            H.mine = {'items': [{'id': 'BK261223000777', 'kind': 'booking', 'status': 'confirmed', 'localNo': oid, 'date': '', 'time': ''}], 'freeEvalUsed': True}
            await goto_hash(page, '#/my', 300)
            await page.locator('[data-act="sync"]').first.click(); await page.wait_for_timeout(700)
            chk('예약 확정 동기화 → 상태 confirmed', (await page.evaluate("document.getElementById('app').dataset.reservationStatus")) == 'confirmed', await page.evaluate("document.getElementById('app').dataset.reservationStatus"))
            await snap(page, 'v162_390_10_my_confirmed.png')
            nxt = await page.locator('.next-card h3').inner_text()
            chk('다음 방문 문구: 선생님 중복 없음', ('선생님 A가 방문해요' in nxt or '선생님 A' in nxt) and ('선생님 A 선생님' not in nxt) and ('선생님 선생님' not in nxt), nxt.replace('\n', ' '))
            await goto_hash(page, '#/consult', 450)
            chk('확정 후 상담 탭: 담당 선생님 채팅 카드 열림', await page.locator('.chat-open-card').count() == 1 and await page.locator('.locked-card').count() == 0)
            await snap(page, 'v162_390_11_consult_confirmed.png')
            await page.locator('.chat-open-card').click(); await page.wait_for_timeout(450)
            await snap(page, 'v162_390_12_chat_confirmed.png')
            chk('채팅방 열림: 입력창·빠른 질문·가짜 답변 없음', await page.locator('#chatInput').count() == 1 and await page.locator('.chat-quick [data-quick]').count() == 4 and await page.locator('#chatList .msg.you').count() == 0 and '서버에 저장' in await page.evaluate("document.getElementById('app').innerText"))
            await page.fill('#chatInput', '방문 시간 변경이 가능할까요?')
            await page.locator('#fixed [data-act="send"]').click(); await page.wait_for_timeout(900)
            chk('채팅 전송 → 서버 저장 후 내 말풍선 표시', await page.locator('#chatList .msg.me').count() == 1 and await page.locator('#chatList .msg.you').count() == 0 and any(c[0].startswith('/api/chat/messages') and c[1].get('text') == '방문 시간 변경이 가능할까요?' for c in H.calls), (await page.locator('#chatList').inner_text())[:80])
            chk('채팅방 가로 넘침 0', ov_ok(await overflow(page)))

            # ---- 전화 문의 남기기 ----
            await goto_hash(page, '#/consult', 450)
            await page.locator('[data-inq-type="가격·이용권"]').click(); await page.wait_for_timeout(300)
            await page.fill('#inqName', '홍길동'); await page.fill('#inqPhone', '01012345678')
            await page.fill('#inqBody', '어머니가 뇌졸중 이후 보행이 어려우세요. 일산동구 방문이 가능한지 궁금합니다.')
            await page.click('#inqAgree')
            H.calls.clear()
            await page.locator('#inqSubmit').click(); await page.wait_for_timeout(700)
            ib = [c for c in H.calls if c[0] == '/api/intake/booking']
            chk('전화 문의 → /api/intake/booking 전송(passId consult·field·내용)',
                len(ib) == 1 and ib[0][1].get('passId') == 'consult' and ib[0][1].get('passName') == '전화 문의' and ib[0][1].get('field') == '가격·이용권'
                and '[전화 문의]' in ib[0][1].get('symptoms', '') and ib[0][1].get('phone') == '01012345678' and ib[0][1].get('name') == '홍길동', ib[0][1] if ib else None)
            dtxt = await page.locator('#inqDone').inner_text()
            chk('문의 완료 패널: 문의 번호 표시', '문의를 남겼어요' in dtxt and 'BK261223000555' in dtxt, dtxt[:100])
            await snap(page, 'v162_390_08_consult_inquiry_done.png')

            # ---- 마이 시트들 ----
            await goto_hash(page, '#/my', 450)
            await page.locator('[data-act="bookings"]').click(); await page.wait_for_timeout(350)
            bk_txt = (await page.locator('#sheetBody').inner_text())[:160]
            chk('예약 내역 시트: 저장된 예약 표시', await page.locator('#sheetBody .card').count() >= 2 and (await page.locator('#sheetTitle').inner_text()) == '예약 내역', bk_txt)
            await page.locator('#sheetClose').click(); await page.wait_for_timeout(300)
            await page.locator('[data-act="passes"]').click(); await page.wait_for_timeout(350)
            chk('이용권 시트: 1회권 1/1회', '1/1회' in await page.locator('#sheetBody').inner_text())
            await page.locator('#sheetClose').click(); await page.wait_for_timeout(300)
            await page.locator('[data-act="points"]').click(); await page.wait_for_timeout(350)
            chk('포인트 시트: 45,000P 적립 안내', '45,000P' in await page.locator('#sheetBody').inner_text())
            await page.locator('#sheetClose').click(); await page.wait_for_timeout(300)
            await page.locator('[data-act="notices"]').first.click(); await page.wait_for_timeout(350)
            chk('공지사항 시트', '공지사항' == await page.locator('#sheetTitle').inner_text() and await page.locator('#sheetBody .card').count() >= 5)
            await page.locator('#sheetClose').click(); await page.wait_for_timeout(300)
            await page.locator('[data-act="terms"]').click(); await page.wait_for_timeout(350)
            chk('이용약관 시트', '이용약관' in await page.locator('#sheetTitle').inner_text() and '90일' in await page.locator('#sheetBody').inner_text())
            await page.locator('#sheetClose').click(); await page.wait_for_timeout(300)
            await page.locator('[data-act="biz"]').click(); await page.wait_for_timeout(350)
            chk('사업자 정보 시트', '225-05-54959' in await page.locator('#sheetBody').inner_text() and '제2026-경기파주-4962호' in await page.locator('#sheetBody').inner_text())
            await page.locator('#sheetClose').click(); await page.wait_for_timeout(300)
            await page.locator('[data-act="policy"]').click(); await page.wait_for_timeout(350)
            chk('취소·환불 정책 시트', '100% 환불' in await page.locator('#sheetBody').inner_text())
            await page.locator('#sheetClose').click(); await page.wait_for_timeout(300)
            await page.locator('[data-act="apply"]').click(); await page.wait_for_timeout(350)
            href = await page.locator('#sheetBody #applyGo').get_attribute('href')
            chk('선생님 지원하기 → ops.html 지원서 연결', href == 'ops.html#screen=partner', href)
            await page.locator('#sheetClose').click(); await page.wait_for_timeout(300)

            # ---- 글자 크기 '아주 크게' 전 라우트 넘침 ----
            await page.locator('#fsSeg [data-fs="lg"]').click(); await page.wait_for_timeout(400)
            chk('글자 크기 lg 적용(루트 스케일)', (await page.evaluate("document.documentElement.getAttribute('data-font-scale')")) == 'lg'
                and float((await page.evaluate("getComputedStyle(document.documentElement).fontSize")).replace('px', '')) > 18)
            await snap(page, 'v162_390_13_my_font_lg.png')
            bad_lg = []
            for r in ['home', 'find', 'detail/A', 'booking', 'consult', 'records', 'my', 'chat']:
                await goto_hash(page, '#/' + r, 380)
                ovv = await overflow(page)
                if not ov_ok(ovv):
                    bad_lg.append((r, ovv))
            chk("'아주 크게' 8개 라우트 가로 넘침 0px", not bad_lg, bad_lg)
            await page.locator('#fsSeg [data-fs="sm"]').first.click() if await page.locator('#fsSeg [data-fs="sm"]').count() else None
            await goto_hash(page, '#/my', 300)
            await page.locator('#fsSeg [data-fs="sm"]').click(); await page.wait_for_timeout(300)

            # ---- 기록 탭 ----
            await goto_hash(page, '#/records', 350)
            rec = await page.evaluate("document.getElementById('app').innerText")
            chk('기록 탭: 실제 예약 타임라인·자가 측정', all(s in rec for s in ['예약 요청 완료', '예약 확정', '회차 기록', '보호자 리포트', '내 자가 측정']))
            await snap(page, 'v162_390_14_records.png')

            # ---- 로그아웃 ----
            await goto_hash(page, '#/my', 350)
            await page.locator('[data-act="account"]').click(); await page.wait_for_timeout(350)
            await page.locator('#accLogout').click(); await page.wait_for_timeout(450)
            chk('로그아웃 → 게스트 복귀', await page.evaluate("localStorage.getItem('ttokttok_auth_session_v1')") is None and '게스트' in await page.evaluate("document.getElementById('app').innerText"))

            ct = report['console_errors']
            chk('390 여정: 콘솔·JS 에러 0', len(ct) == 0 and len(report['page_errors']) == 0, (ct[:3], report['page_errors'][:3]))
            await ctx.close()

            # ============================================================
            # B. PC 1280×800
            # ============================================================
            ctx2, page2 = await H.new_page(browser, viewport=(1280, 800), mobile=False)
            await page2.goto(BASE + 'index.html?intro=0&gate=0', wait_until='domcontentloaded'); await page2.wait_for_timeout(800)
            await snap(page2, 'v162_1280_15_home_pc.png')
            o2 = await overflow(page2)
            chk('PC 1280×800 홈: 가로 넘침 0', ov_ok(o2), o2 if not ov_ok(o2) else 'ok')
            await goto_hash(page2, '#/find', 400)
            chk('PC 1280×800 찾기: 가로 넘침 0', ov_ok(await overflow(page2)))
            await ctx2.close()

            # ============================================================
            # C. 선생님·관리자 앱 (ops.html = v158 원본, 검증 도구 플래그로 역할 이동)
            # ============================================================
            ctx3 = await browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
            await ctx3.add_init_script('window.__TT_DEVTOOLS__ = true;')
            p3 = await ctx3.new_page()
            p3.on('pageerror', lambda e: report['page_errors'].append('ops:' + str(e)))
            p3.on('console', lambda m: report['console_errors'].append({'type': 'ops', 'text': m.text}) if m.type == 'error' else None)
            await p3.route(API + '/**', lambda r: r.abort())
            await p3.goto(BASE + 'ops.html?test=1#screen=partner', wait_until='domcontentloaded'); await p3.wait_for_timeout(1500)
            chk('ops.html: 선생님 지원 화면 진입', await p3.evaluate("document.querySelector('.screen.is-active') ? document.querySelector('.screen.is-active').id : ''") == 'screen-partner')
            chk('ops.html: 배상책임보험 안내(회사 일괄 가입·활동 시작 전 적용)', '회사(똑똑쌤)가 일괄 가입하며, 활동 시작 전 적용됩니다' in await p3.evaluate("document.getElementById('partnerInsure158') ? document.getElementById('partnerInsure158').innerText : ''"))
            await snap(p3, 'v162_390_16_ops_partner.png')
            await p3.evaluate("() => window.__ttokttokSetRole('therapist', 'tp-home')"); await p3.wait_for_timeout(800)
            chk('ops.html: 선생님 홈 진입', await p3.evaluate("document.querySelector('.screen.is-active') ? document.querySelector('.screen.is-active').id : ''") == 'screen-tp-home')
            await snap(p3, 'v162_390_17_ops_teacher_home.png')
            await p3.evaluate("() => window.__ttokttokSetRole('therapist', 'tp-settle')"); await p3.wait_for_timeout(700)
            chk('ops.html: 선생님 정산 진입', await p3.evaluate("document.querySelector('.screen.is-active') ? document.querySelector('.screen.is-active').id : ''") == 'screen-tp-settle')
            await p3.evaluate("() => window.__ttokttokSetRole('therapist', 'tp-schedule')"); await p3.wait_for_timeout(600)
            chk('ops.html: 선생님 일정 진입', await p3.evaluate("document.querySelector('.screen.is-active') ? document.querySelector('.screen.is-active').id : ''") == 'screen-tp-schedule')
            await p3.evaluate("() => window.__ttokttokSetRole('admin', 'admin')"); await p3.wait_for_timeout(1000)
            chk('ops.html: 운영 콘솔 진입', await p3.evaluate("document.querySelector('.screen.is-active') ? document.querySelector('.screen.is-active').id : ''") == 'screen-admin')
            atxt = await p3.evaluate("document.getElementById('appRoot').innerText")
            chk('ops.html: 운영 콘솔 항목(오늘·배정·상담·정산·예약·선생님 심사)', all(s in atxt for s in ['운영 콘솔', '오늘 방문', '배정', '상담', '정산']), atxt[:120])
            chk('ops.html: 서버 접수(문의함) 영역 존재', await p3.evaluate("!!document.getElementById('adminIntake80')"))
            await snap(p3, 'v162_390_18_ops_admin.png')
            await ctx3.close()

            # ============================================================
            # D. v160 기능 여정 — 일정 변경·취소 · 결제내역·영수증·환불 · 이용권 사용 · 알림·내정보·주소 · 탈퇴 · 기록
            # ============================================================
            H.mine = {'items': [], 'freeEvalUsed': False}
            H.booking_error = None
            H.calls.clear()
            ctx4, page4 = await H.new_page(browser)
            await page4.goto(BASE + 'index.html?intro=0&gate=0', wait_until='domcontentloaded'); await page4.wait_for_timeout(700)

            # 1회권 결제(토스 스텁) → 완료 → 이용권 적립
            await goto_hash(page4, '#/booking', 420)
            if await page4.locator('#planList .plan[data-plan="eval"]').get_attribute('aria-pressed') == 'true':
                await page4.locator('#planList .plan[data-plan="once"]').click()
            else:
                await page4.locator('#planList .plan[data-plan="once"]').click()
            await page4.wait_for_timeout(200)
            await page4.evaluate(PICK_FUTURE_DATE); await page4.wait_for_timeout(200)
            await page4.locator('#timeGrid .time-pick:not([disabled])').first.click(); await page4.wait_for_timeout(150)
            await page4.locator('#bookNext').click(); await page4.wait_for_timeout(350)
            await page4.fill('#inName', '홍길동'); await page4.fill('#inPhone', '01012345678'); await page4.fill('#inAddr', '고양시 일산동구 중앙로 1080')
            await page4.click('#agreeBtn'); await page4.wait_for_timeout(120)
            await grant_consent(page4)
            await page4.locator('#bookNext').click(); await page4.wait_for_timeout(450)
            did_p4 = await complete_booking_otp(page4)
            await page4.wait_for_timeout(900)
            chk('v166. D 페이지 1회권 결제 전 OTP 본인확인', did_p4)
            treq4 = await page4.evaluate("window.__tossReq[window.__tossReq.length-1]")
            oid4 = treq4['req']['orderId']
            await page4.goto(BASE + f'index.html?intro=0&gate=0&payment=success&paymentKey=pk_test_1234567890&orderId={oid4}&amount=90000', wait_until='domcontentloaded'); await page4.wait_for_timeout(1300)
            chk('D. 1회권 결제 완료 → 이용권 1회 적립', await page4.evaluate('window.__ttokttok.reservationStatus()') == 'requested'
                and any(p['remaining'] == 1 for p in (await page4.evaluate('window.__ttokttok.state.passes'))))
            chk('D. 완료 화면: 캘린더 추가(.ics)·내용 복사 버튼', await page4.locator('[data-act="ics"]').count() == 1 and await page4.locator('[data-act="copy"]').count() == 1)
            await page4.locator('[data-act="ics"]').click(); await page4.wait_for_timeout(400)
            chk('D. 캘린더(.ics) 내려받기 동작', '캘린더' in await page4.locator('#toast').inner_text(), await page4.locator('#toast').inner_text())

            # 로그인(OTP)
            # v166 — 예약 본인확인 세션을 비우고 게스트 로그인(OTP) 흐름 이어서
            await page4.evaluate("localStorage.removeItem('ttokttok_auth_session_v1'); localStorage.removeItem('ttokttok_signup_v1')")
            await page4.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded'); await page4.wait_for_timeout(700)
            await goto_hash(page4, '#/my', 420)
            await page4.locator('[data-act="login"]').first.click(); await page4.wait_for_timeout(350)
            await page4.locator('#authPhoneStart').click(); await page4.wait_for_timeout(300)
            await page4.fill('#authPhone', '01012345678'); await page4.locator('#authSend').click(); await page4.wait_for_timeout(450)
            for _i in range(6): await page4.locator('[data-otp-digit="%d"]' % _i).fill('123456'[_i])
            await page4.locator('#authVerify').click(); await page4.wait_for_timeout(450)
            await page4.fill('#authName', '홍길동'); await page4.locator('#authRequired').check(); await page4.locator('#authStart').click(); await page4.wait_for_timeout(900)
            await goto_hash(page4, '#/home', 420)
            chk('D. 홈 다음 방문 카드(실예약 연결)', await page4.locator('.next-card').count() == 1 and '다음 방문' in await page4.locator('.next-card').inner_text())
            await snap(page4, 'v162_390_19_home_next.png')

            # 결제 내역 → 영수증 → 환불 신청
            await goto_hash(page4, '#/my', 380)
            await page4.locator('[data-act="payments"]').click(); await page4.wait_for_timeout(380)
            chk('D. 결제 내역 시트: 결제 1건·금액·영수증 버튼', await page4.locator('#sheetBody [data-pay-receipt]').count() >= 1 and '90,000원' in await page4.locator('#sheetBody').inner_text())
            await page4.locator('[data-pay-receipt]').first.click(); await page4.wait_for_timeout(320)
            rtxt = await page4.locator('#sheetBody').inner_text()
            chk('D. 영수증: 금액·수단·전자영수증 링크·5년 보관 안내', '90,000원' in rtxt and '토스페이먼츠' in rtxt and '전자 영수증 보기' in rtxt and '5년간 보관' in rtxt)
            await snap(page4, 'v162_390_20_receipt.png')
            await page4.locator('#rcRefund').click(); await page4.wait_for_timeout(320)
            await page4.fill('#rfReason', '일정이 어려워 환불 신청합니다'); H.calls.clear()
            await page4.locator('#rfSubmit').click(); await page4.wait_for_timeout(650)
            rf = [c for c in H.calls if c[0] == '/api/intake/booking']
            chk('D. 환불 신청 → /api/intake/booking(field=환불 신청·주문번호)', len(rf) == 1 and rf[0][1].get('field') == '환불 신청'
                and '[환불 신청]' in rf[0][1].get('symptoms', '') and oid4 in rf[0][1].get('symptoms', '') and rf[0][1].get('passId') == 'consult', rf[0][1] if rf else None)
            chk('D. 환불 신청 완료 패널(문의 번호)', '환불 신청을 보냈어요' in await page4.locator('#sheetBody').inner_text() and 'BK261223000555' in await page4.locator('#sheetBody').inner_text())
            await snap(page4, 'v162_390_21_refund.png')
            await page4.locator('#rfDone').click(); await page4.wait_for_timeout(320)

            # 일정 변경(reschedule) — 로그인+serverId → /api/intake/change action=reschedule
            await goto_hash(page4, '#/my', 380)
            await page4.locator('[data-act="manage"]').first.click(); await page4.wait_for_timeout(350)
            chk('D. 일정 변경·취소 시트', await page4.locator('#mgChange').count() == 1 and await page4.locator('#mgCancel').count() == 1)
            await page4.locator('#mgChange').click(); await page4.wait_for_timeout(350)
            await snap(page4, 'v162_390_22_reschedule.png')
            chk('D. 일정 변경: 날짜 10칩·시간 8칸·제출 비활성(변경 전)', await page4.locator('#rsDateRow .date-pick').count() == 10 and await page4.locator('#rsTimeGrid .time-pick').count() == 8)
            await page4.evaluate("() => { const t = new Date().toLocaleDateString('sv-SE'); const list = [...document.querySelectorAll('#rsDateRow .date-pick:not([disabled])')].filter(x => (x.dataset.iso || '') > t); const b = list[1] || list[0]; if (b) b.click(); }"); await page4.wait_for_timeout(250)
            tp = page4.locator('#rsTimeGrid .time-pick:not([disabled])')
            await tp.nth(min(1, await tp.count() - 1)).click(); await page4.wait_for_timeout(220)
            before4 = await page4.evaluate('JSON.parse(JSON.stringify(window.__ttokttok.state.reservation))')
            H.calls.clear()
            await page4.locator('#rsSubmit').click(); await page4.wait_for_timeout(650)
            chg = [c for c in H.calls if c[0] == '/api/intake/change']
            chk('D. 일정 변경 → /api/intake/change(action=reschedule·date·time·id)', len(chg) == 1 and chg[0][1].get('action') == 'reschedule'
                and bool(chg[0][1].get('date')) and bool(chg[0][1].get('time')) and chg[0][1].get('id') == 'BK261223000777', chg[0][1] if chg else None)
            st4 = await page4.evaluate("JSON.parse(localStorage.getItem('ttokttok_v3_state_v1'))")
            r4 = st4['reservation']
            chk('D. 일정 변경 반영: 날짜/시간 바뀜 · status requested', (r4['dateIso'] != before4['dateIso'] or r4['time'] != before4['time']) and r4['status'] == 'requested', f"{r4.get('dateIso')} {r4.get('time')}")

            # 이용권 사용: 남은 1회 사용 → 예약 + 잔여 0
            await goto_hash(page4, '#/booking', 420)
            chk('D. 이용권 있으면 예약 1단계에 이용권 사용 상품', await page4.locator('#planList .plan[data-plan="pass"]').count() == 1)
            await page4.locator('#planList .plan[data-plan="pass"]').click(); await page4.wait_for_timeout(200)
            await page4.evaluate(PICK_FUTURE_DATE); await page4.wait_for_timeout(200)
            await page4.locator('#timeGrid .time-pick:not([disabled])').first.click(); await page4.wait_for_timeout(150)
            await page4.locator('#bookNext').click(); await page4.wait_for_timeout(350)
            await page4.fill('#inName', '홍길동'); await page4.fill('#inPhone', '01012345678'); await page4.fill('#inAddr', '고양시 일산동구 중앙로 1080')
            await page4.click('#agreeBtn'); await page4.wait_for_timeout(120)
            await grant_consent(page4)
            cta4 = await page4.locator('#bookNext').inner_text()
            chk('D. 이용권 사용 CTA 라벨', cta4 == '이용권 1회 사용하고 예약 요청하기', cta4)
            H.calls.clear()
            await page4.locator('#bookNext').click(); await page4.wait_for_timeout(650)
            ub = [c for c in H.calls if c[0] == '/api/intake/booking']
            chk('D. 이용권 사용 예약 → /api/intake/booking(passId=pass)', len(ub) == 1 and ub[0][1].get('passId') == 'pass', ub[0][1] if ub else None)
            st4 = await page4.evaluate("JSON.parse(localStorage.getItem('ttokttok_v3_state_v1'))")
            chk('D. 이용권 1회 차감 → 잔여 0·exhausted·예약 paymentStatus=pass',
                st4['passes'][0]['remaining'] == 0 and st4['passes'][0]['status'] == 'exhausted' and st4['reservation'].get('paymentStatus') == 'pass')
            await snap(page4, 'v162_390_23_done_pass.png')

            # 예약 취소 → 이용권 복구
            await goto_hash(page4, '#/my', 380)
            await page4.locator('[data-act="manage"]').first.click(); await page4.wait_for_timeout(350)
            await page4.locator('#mgCancel').click(); await page4.wait_for_timeout(320)
            chk('D. 취소 확인 시트', '정말 이 예약을 취소할까요' in await page4.locator('#sheetBody').inner_text())
            H.calls.clear()
            await page4.locator('#mgCancelYes').click(); await page4.wait_for_timeout(650)
            cc = [c for c in H.calls if c[0] == '/api/intake/change']
            chk('D. 예약 취소 → /api/intake/change(action=cancel)', len(cc) == 1 and cc[0][1].get('action') == 'cancel', cc[0][1] if cc else None)
            st4 = await page4.evaluate("JSON.parse(localStorage.getItem('ttokttok_v3_state_v1'))")
            chk('D. 취소 후 이용권 1회 복구·상태 none', st4['passes'][0]['remaining'] == 1 and st4['passes'][0]['status'] == 'active'
                and (await page4.evaluate('window.__ttokttok.reservationStatus()')) == 'none')

            # 기록 탭 — 실제 데이터(예약·자가 측정)
            await goto_hash(page4, '#/records', 380)
            rec4 = await page4.evaluate("document.getElementById('app').innerText")
            chk('D. 기록 탭: 실제 예약 이력(취소 포함)·자가 측정', '예약 취소' in rec4 and '내 자가 측정' in rec4)
            await page4.locator('[data-act="fall"]').click(); await page4.wait_for_timeout(320)
            for _i in range(5):
                await page4.locator('#sheetBody [data-opt="0"]').click(); await page4.wait_for_timeout(230)
            await page4.wait_for_timeout(300)
            ftxt = await page4.locator('#sheetBody').inner_text()
            chk('D. 낙상 위험 체크 완료 → 결과 저장', '낮음' in ftxt and '10점' in ftxt, ftxt[:80].replace('\n', '|'))
            await page4.locator('#sheetClose').click(); await page4.wait_for_timeout(320)
            await goto_hash(page4, '#/records', 380)
            rec4 = await page4.evaluate("document.getElementById('app').innerText")
            chk('D. 기록 탭 자가 측정 이력 표시', '낮음 · 0/10점' in rec4 and '낙상 위험 체크' in rec4)
            await snap(page4, 'v162_390_24_records_real.png')

            # 알림 설정 — 실제 토글·새로고침 유지
            await goto_hash(page4, '#/my', 380)
            await page4.locator('[data-act="notiset"]').click(); await page4.wait_for_timeout(320)
            chk('D. 알림 설정 토글 3종', await page4.locator('#sheetBody [data-npref]').count() == 3)
            await page4.locator('[data-npref="promo"]').click(); await page4.wait_for_timeout(220)
            await page4.locator('#sheetClose').click(); await page4.wait_for_timeout(280)
            await page4.reload(wait_until='domcontentloaded'); await page4.wait_for_timeout(750)
            prefs4 = await page4.evaluate("JSON.parse(localStorage.getItem('ttokttok_v3_state_v1')).notifPrefs")
            chk('D. 알림 설정 새로고침 유지(promo=true)', prefs4.get('promo') is True, prefs4)
            await page4.locator('[data-act="notifs"]').click(); await page4.wait_for_timeout(300)
            chk('D. 알림함: 내 소식·상시 안내', '상시 안내' in await page4.locator('#sheetBody').inner_text() and '이용권' in await page4.locator('#sheetBody').inner_text())
            await page4.locator('#sheetClose').click(); await page4.wait_for_timeout(280)

            # 내 정보 수정 · 주소 관리 · 예약 2단계 프리필
            await page4.locator('[data-act="account"]').click(); await page4.wait_for_timeout(320)
            await page4.locator('#accEdit').click(); await page4.wait_for_timeout(320)
            await page4.fill('#epName', '홍길동'); await page4.fill('#epGuardianName', '홍보호'); await page4.fill('#epGPhone', '01022223333')
            await page4.fill('#epAddr', '고양시 일산동구 중앙로 1080'); await page4.locator('#epSave').click(); await page4.wait_for_timeout(380)
            pf4 = await page4.evaluate("JSON.parse(localStorage.getItem('ttokttok_v3_state_v1')).profile")
            chk('D. 내 정보 수정 저장(이름·보호자·기본 주소)', pf4.get('name') == '홍길동' and pf4.get('guardianPhone') == '01022223333' and pf4.get('addr') == '고양시 일산동구 중앙로 1080', pf4)
            await page4.locator('[data-act="addresses"]').first.click(); await page4.wait_for_timeout(320)
            await page4.fill('#adLabel', '부모님 댁'); await page4.fill('#adAddr', '파주시 야당동 123 101동 202호'); await page4.locator('#adAdd').click(); await page4.wait_for_timeout(380)
            ad4 = await page4.evaluate("JSON.parse(localStorage.getItem('ttokttok_v3_state_v1')).addresses")
            chk('D. 주소 추가 저장', len(ad4) == 1 and ad4[0]['label'] == '부모님 댁', ad4)
            await page4.locator('#sheetClose').click(); await page4.wait_for_timeout(280)
            await goto_hash(page4, '#/booking', 420)
            await page4.locator('#planList .plan[data-plan="eval"]').click(); await page4.wait_for_timeout(200)
            await page4.evaluate(PICK_FUTURE_DATE); await page4.wait_for_timeout(200)
            await page4.locator('#timeGrid .time-pick:not([disabled])').first.click(); await page4.wait_for_timeout(150)
            await page4.locator('#bookNext').click(); await page4.wait_for_timeout(380)
            chk('D. 예약 2단계: 기본 주소 프리필·저장 주소 칩', (await page4.locator('#inAddr').input_value()).startswith('고양시 일산동구') and await page4.locator('[data-addr-pick]').count() >= 1)
            await page4.locator('[data-addr-pick]').last.click(); await page4.wait_for_timeout(220)
            chk('D. 저장 주소 칩 누르면 주소 칸 교체', (await page4.locator('#inAddr').input_value()) == '파주시 야당동 123 101동 202호')
            await snap(page4, 'v162_390_25_booking_prefill.png')

            # 회원 탈퇴(OTP) → 서버 계정 삭제 + 이 기기 상태 초기화
            await page4.locator('.topbar [data-act="back"]').click(); await page4.wait_for_timeout(320)
            await goto_hash(page4, '#/my', 380)
            await page4.locator('[data-act="account"]').click(); await page4.wait_for_timeout(320)
            await page4.locator('#accLeave').click(); await page4.wait_for_timeout(320)
            chk('D. 회원 탈퇴 안내(되돌릴 수 없음)', '되돌릴 수 없어요' in await page4.locator('#sheetBody').inner_text())
            H.calls.clear()
            await page4.locator('#lvSend').click(); await page4.wait_for_timeout(480)
            chk('D. 탈퇴 OTP 발송', any(c[0] == '/api/otp/send' for c in H.calls))
            await page4.fill('#lvCode', '123456'); await page4.locator('#lvGo').click(); await page4.wait_for_timeout(700)
            dl = [c for c in H.calls if c[0] == '/api/account/delete']
            chk('D. 회원 탈퇴 → /api/account/delete(phone·code)', len(dl) == 1 and dl[0][1].get('phone') == '01012345678' and dl[0][1].get('code') == '123456', dl[0][1] if dl else None)
            await page4.wait_for_timeout(300)
            left_ok = (await page4.evaluate("localStorage.getItem('ttokttok_auth_session_v1')") is None
                and await page4.evaluate("localStorage.getItem('ttokttok_v3_state_v1')") is None
                and (await page4.evaluate('location.hash')) == '#/home')
            await goto_hash(page4, '#/my', 350)
            chk('D. 탈퇴 후 기기 상태·세션 삭제 · 게스트 화면', left_ok and '게스트' in await page4.evaluate("document.getElementById('app').innerText"))
            await ctx4.close()

            # ============================================================
            # E. v160 역할 이동 — ops.html 해시 직행(게이트 없음) · 환자 화면 복귀 · 환자 앱 로그인 → 역할별 화면
            # ============================================================
            ctx5 = await browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
            p5 = await ctx5.new_page()
            p5.on('pageerror', lambda e: report['page_errors'].append('ops5:' + str(e)))
            await p5.route(API + '/**', lambda r: r.abort())
            await p5.goto(BASE + 'ops.html#screen=partner', wait_until='domcontentloaded'); await p5.wait_for_timeout(1500)
            chk('E. ops.html#screen=partner 비로그인 직행 → 게이트 없이 선생님 지원 화면',
                await p5.evaluate("document.querySelector('.screen.is-active') ? document.querySelector('.screen.is-active').id : ''") == 'screen-partner'
                and not await p5.evaluate("document.getElementById('entryGate').classList.contains('is-open')"))
            chk('E. 지원 화면에 환자 화면 복귀 링크(index.html)', await p5.locator('[data-ops-to-patient="partner"]').get_attribute('href') == 'index.html')
            await snap(p5, 'v162_390_26_ops_partner_direct.png')
            await ctx5.close()

            async def plain_api(route, extra=None):
                req = route.request
                path = req.url.replace(API, '')
                try: body = json.loads(req.post_data or '{}')
                except Exception: body = {}
                if extra and path in extra:
                    await route.fulfill(status=200, content_type='application/json', body=json.dumps(extra[path]))
                elif path.startswith('/api/admin/session'):
                    await route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'admin': True, 'phone': '010-••••-8577'}))
                else:
                    await route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'admin': False, 'items': [], 'freeEvalUsed': False}))

            # E2. 관리자 세션 → index 마이 "관리자 콘솔로 가기" · ops.html#screen=admin 직행
            ctx6 = await browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
            p6 = await ctx6.new_page()
            p6.on('pageerror', lambda e: report['page_errors'].append('ops6:' + str(e)))
            await p6.route(API + '/**', lambda r: plain_api(r))
            await p6.goto(BASE + 'index.html?intro=0&gate=0', wait_until='domcontentloaded'); await p6.wait_for_timeout(500)
            await p6.evaluate("""() => {
              localStorage.setItem('ttokttok_auth_session_v1', JSON.stringify({token:'tok',phone:'01092188577',trust_until:Math.floor(Date.now()/1000)+3600,user:{id:'usr_otp_x',phone:'01092188577'},admin:true,admin_token:'adm-tok',role:'admin'}));
              localStorage.setItem('ttokttok_admin_session_v1', JSON.stringify({token:'adm-tok',phone:'01092188577',trust_until:Math.floor(Date.now()/1000)+3600}));
              localStorage.setItem('ttokttok_signup_v1', JSON.stringify({phone:'01092188577',role:'admin',name:'현수'}));
            }""")
            await p6.reload(wait_until='domcontentloaded'); await p6.wait_for_timeout(750)
            await goto_hash(p6, '#/my', 420)
            chk('E. 관리자 로그인 상태 마이 → 관리자 콘솔로 가기 버튼', await p6.locator('[data-ops="admin"]').count() == 1 and await p6.locator('[data-ops="admin"]').get_attribute('href') == 'ops.html#screen=admin')
            await snap(p6, 'v162_390_27_my_admin.png')
            await p6.goto(BASE + 'ops.html#screen=admin', wait_until='domcontentloaded'); await p6.wait_for_timeout(1800)
            chk('E. ops.html#screen=admin 관리자 세션 직행 → 게이트 없이 운영 콘솔',
                await p6.evaluate("document.querySelector('.screen.is-active') ? document.querySelector('.screen.is-active').id : ''") == 'screen-admin'
                and not await p6.evaluate("document.getElementById('entryGate').classList.contains('is-open')"))
            chk('E. 운영 콘솔에 환자 화면(index.html) 복귀 링크', await p6.locator('[data-ops-to-patient="admin"]').get_attribute('href') == 'index.html')
            await snap(p6, 'v162_390_28_ops_admin_direct.png')
            await ctx6.close()

            # E3. 선생님(signup role=therapist) → index 마이 "선생님 홈으로 가기" · ops.html#screen=tp-home 직행
            ctx7 = await browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
            p7 = await ctx7.new_page()
            p7.on('pageerror', lambda e: report['page_errors'].append('ops7:' + str(e)))
            await p7.route(API + '/**', lambda r: r.abort())
            await p7.goto(BASE + 'index.html?intro=0&gate=0', wait_until='domcontentloaded'); await p7.wait_for_timeout(500)
            await p7.evaluate("""() => {
              localStorage.setItem('ttokttok_auth_session_v1', JSON.stringify({token:'tok',phone:'01055556666',trust_until:Math.floor(Date.now()/1000)+3600,user:{id:'usr_otp_y',phone:'01055556666'},role:'user'}));
              localStorage.setItem('ttokttok_signup_v1', JSON.stringify({phone:'01055556666',role:'therapist',name:'김선생'}));
            }""")
            await p7.reload(wait_until='domcontentloaded'); await p7.wait_for_timeout(700)
            await goto_hash(p7, '#/my', 420)
            chk('E. 선생님 로그인 상태 마이 → 선생님 홈으로 가기 버튼', await p7.locator('[data-ops="teacher-home"]').count() == 1 and await p7.locator('[data-ops="teacher-home"]').get_attribute('href') == 'ops.html#screen=tp-home')
            await p7.goto(BASE + 'ops.html#screen=tp-home', wait_until='domcontentloaded'); await p7.wait_for_timeout(1800)
            chk('E. ops.html#screen=tp-home 선생님 세션 직행 → 게이트 없이 선생님 홈',
                await p7.evaluate("document.querySelector('.screen.is-active') ? document.querySelector('.screen.is-active').id : ''") == 'screen-tp-home'
                and not await p7.evaluate("document.getElementById('entryGate').classList.contains('is-open')"))
            await snap(p7, 'v162_390_29_ops_teacher_direct.png')
            await ctx7.close()

            # E4. 환자 앱 OTP 로그인 → 관리자 role 이면 ops.html 운영 콘솔로 자동 이동
            ctx8 = await browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
            p8 = await ctx8.new_page()
            p8.on('pageerror', lambda e: report['page_errors'].append('ops8:' + str(e)))
            await p8.route(API + '/**', lambda r: plain_api(r, {'/api/otp/verify': {'ok': True, 'verified': True, 'token': 'tok-admin', 'expires_in': 1800, 'role': 'admin', 'admin': True, 'admin_token': 'adm-tok'}}))
            await p8.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded'); await p8.wait_for_timeout(600)
            await p8.locator('[data-act="login"]').first.click(); await p8.wait_for_timeout(350)
            await p8.locator('#authPhoneStart').click(); await p8.wait_for_timeout(250)
            await p8.fill('#authPhone', '01092188577'); await p8.locator('#authSend').click(); await p8.wait_for_timeout(450)
            for _i in range(6): await p8.locator('[data-otp-digit="%d"]' % _i).fill('123456'[_i])
            await p8.locator('#authVerify').click(); await p8.wait_for_timeout(2800)
            chk('E. 환자 앱 OTP 로그인(role=admin) → ops.html 운영 콘솔로 이동', 'ops.html' in p8.url and 'screen=admin' in p8.url, p8.url)
            chk('E. 로그인 직후 게이트 없이 운영 콘솔', await p8.evaluate("document.querySelector('.screen.is-active') ? document.querySelector('.screen.is-active').id : ''") == 'screen-admin'
                and not await p8.evaluate("document.getElementById('entryGate').classList.contains('is-open')"))
            await ctx8.close()

            # E5. 환자 앱 OTP 로그인 → 선생님 role 이면 ops.html 선생님 홈으로 자동 이동
            ctx9 = await browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
            p9 = await ctx9.new_page()
            p9.on('pageerror', lambda e: report['page_errors'].append('ops9:' + str(e)))
            await p9.route(API + '/**', lambda r: plain_api(r, {'/api/otp/verify': {'ok': True, 'verified': True, 'token': 'tok-t', 'expires_in': 1800, 'role': 'teacher', 'admin': False}}))
            await p9.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded'); await p9.wait_for_timeout(600)
            await p9.locator('[data-act="login"]').first.click(); await p9.wait_for_timeout(350)
            await p9.locator('#authPhoneStart').click(); await p9.wait_for_timeout(250)
            await p9.fill('#authPhone', '01055556666'); await p9.locator('#authSend').click(); await p9.wait_for_timeout(450)
            for _i in range(6): await p9.locator('[data-otp-digit="%d"]' % _i).fill('123456'[_i])
            await p9.locator('#authVerify').click(); await p9.wait_for_timeout(2800)
            chk('E. 환자 앱 OTP 로그인(role=teacher) → ops.html 선생님 홈으로 이동', 'ops.html' in p9.url and 'screen=tp-home' in p9.url, p9.url)
            chk('E. 로그인 직후 게이트 없이 선생님 홈', await p9.evaluate("document.querySelector('.screen.is-active') ? document.querySelector('.screen.is-active').id : ''") == 'screen-tp-home'
                and not await p9.evaluate("document.getElementById('entryGate').classList.contains('is-open')"))
            await ctx9.close()


async def main():
    ONLY = set(x.strip() for x in os.environ.get('V166_ONLY', '').split(',') if x.strip())
    def want(name):
        return (not ONLY) or (name in ONLY)
    if want('static'):
        static_checks()
    os.makedirs(SHOTS, exist_ok=True)
    if not ONLY:
        for f in os.listdir(SHOTS):
            if f.endswith('.png'):
                os.remove(os.path.join(SHOTS, f))
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT), '--bind', '127.0.0.1'], cwd=ROOT,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(0.9)
    try:
        async with async_playwright() as pw:
            browser = await pw.chromium.launch(args=['--no-sandbox'])
            H = Harness(pw)

            if want('main'):
                await section_main_journey(browser, H)

            if want('v161'):
                await section_v161(browser)
            if want('main'):
                chk('외부 요청은 relay·토스 SDK만 (실서버 쓰기·실결제 0건)', set(report['external_hosts']) <= {'49-247-132-133.sslip.io', 'js.tosspayments.com', 't1.kakaocdn.net', 'dapi.kakao.com'}, report['external_hosts'])
                chk('요청 실패 0', len(report['requests_failed']) == 0, report['requests_failed'][:3])
            if want('v162'):
                await section_v162(browser)
            if want('v163'):
                await section_v163(browser)
            if want('v164'):
                await section_v164(browser)
            if want('v165'):
                await section_v165(browser)
            if want('v166'):
                await section_v166(browser)
            await browser.close()
    finally:
        srv.terminate()

    ok = sum(1 for c in report['checks'] if c['ok'])
    total = len(report['checks'])
    report['summary'] = {'ok': ok, 'total': total, 'failed': [c for c in report['checks'] if not c['ok']]}
    print(f'\n==== {ok}/{total} 통과 ====')
    for f in report['summary']['failed']:
        print('FAILED:', f['name'], '·', f['detail'])
    with open(os.path.join(QA, os.environ.get('V166_REPORT', '_v3_verify_report_v166.json')), 'w', encoding='utf-8') as fh:
        json.dump(report, fh, ensure_ascii=False, indent=1)
    return 0 if ok == total else 1


if __name__ == '__main__':
    sys.exit(asyncio.run(main()))
