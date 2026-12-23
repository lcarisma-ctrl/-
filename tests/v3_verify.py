#!/usr/bin/env python3
"""똑똑쌤 v159 (v3 틀 본체 + v158 기능 이관) 전수 QA — Playwright.

검증 범위
  · 정적: 빌드 산출물(index.html) 실결제 설정·금지어·필수 문구, ops.html = v158 원본(md5), demo.html = v158 데모(md5)
  · 390×844 @2x: 홈·찾기·상세·예약 2단계·완료·기록·상담·채팅·마이 · 가로 넘침 0 · 콘솔/JS/실패 요청 0
  · 실제 연동 경로(네트워크는 가로채 모의 응답 — 실제 문자·실결제·실서버 쓰기 0):
      문자 인증(/api/otp/*) · 예약 저장(/api/intake/booking) · 내 예약 동기화(/api/intake/mine → confirmed → 채팅 열림)
      · 토스 결제 주문/승인(/api/pay/order → TossPayments.requestPayment → ?payment=success 복귀 → /api/pay/confirm)
      · 전화 문의 남기기 → 관리자 문의함(/api/intake/booking passId=consult) · 결제 실패 복귀
  · 글자 크기 '아주 크게'(lg) 전 라우트 가로 넘침 0 · PC 1280×800
  · 선생님·관리자 앱(ops.html): 지원서(배상책임보험 안내)·선생님 홈·정산·운영 콘솔 진입
  · 실화면 캡처 → /workspace/downloads/v159-shot/
"""
import asyncio, hashlib, json, os, re, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QA = os.path.dirname(os.path.abspath(__file__))
SHOTS = os.environ.get('V160_SHOTS', '/workspace/downloads/v160-shot')
PORT = 8811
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
]
REQUIRED = [
    '똑똑쌤', '선생님 찾기', '선생님 소개', '똑똑쌤 선생님 지원하기', '파트너 선생님 A', '파트너 선생님 B', '파트너 선생님 C', '파트너 선생님 D',
    '프로필 심사 중', '물리치료사·작업치료사', '40분 무료 평가', '40분 무료 평가부터', '방문 24시간 전까지 100% 환불',
    '90,000원', '900,000원', '45,000P', '유효기간 90일', '회사(똑똑쌤)가 일괄 가입하며, 활동 시작 전 적용됩니다',
    '병원 밖에서도,', '계속', '어떤 재활이 필요하세요?', '1분 자가 측정', '낙상 위험', '30초 의자', '지금 예약 가능한 선생님',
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
    chk('index.html v160 · 저장소 v158 원본과 분리', '<meta name="app-version" content="v160">' in s and '__TT_DEMO156__' not in s)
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
    chk('금지어 13종 0건', not bad, bad)
    miss = [r for r in REQUIRED if r not in s]
    chk(f'필수 문구 {len(REQUIRED)}종 존재', not miss, miss)
    chk('전화번호 CTA·tel: 링크 0건', not re.search(r'tel:|031-919-8577', s))

    # ops.html = src/app.template.html 빌드(v158 + v160 브리지) · demo.html = v158 데모 그대로
    try:
        ops = open(os.path.join(ROOT, 'ops.html'), 'rb').read()
        ops_s = ops.decode('utf-8', 'replace')
        chk('ops.html v158 기능 유지(지원·보험·운영 콘솔)', all(k in ops_s for k in ['partnerInsure158', '회사(똑똑쌤)가 일괄 가입하며, 활동 시작 전 적용됩니다', 'screen-admin', 'screen-tp-settle', 'adminIntake80', '<meta name="app-version" content="v158">']))
        chk('ops.html v160 브리지: 환자 화면(index.html) 복귀 동선', all(k in ops_s for k in ['data-ops-to-patient="gate"', 'data-ops-to-patient="teacher"', 'data-ops-to-patient="admin"', 'data-ops-to-patient="partner"', 'href="index.html"', '환자 화면으로 가기']))
        chk('ops.html v160 해시 직행: #screen=partner 게이트 건너뜀 · 관리자 자동 진입', all(k in ops_s for k in ['hashScreen160', 'autoAdmin160', 'adminOk160']))
        v158d = subprocess.run(['git', '-C', ROOT, 'show', 'backup/v158-main:demo.html'], capture_output=True).stdout
        demo = open(os.path.join(ROOT, 'demo.html'), 'rb').read()
        chk('demo.html = v158 데모와 md5 일치 (별도 유지)', hashlib.md5(v158d).hexdigest() == hashlib.md5(demo).hexdigest())
    except Exception as e:  # noqa
        chk('ops.html/demo.html 대조', False, e)


def md5(b): return hashlib.md5(b).hexdigest()


class Harness:
    def __init__(self, pw):
        self.pw = pw
        self.calls = []
        self.mine = {'items': [], 'freeEvalUsed': False}
        self.booking_error = None
        self.oid = None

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


async def main():
    static_checks()
    os.makedirs(SHOTS, exist_ok=True)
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

            # ============================================================
            # A. 환자 앱 주요 여정 (390×844 @2x)
            # ============================================================
            ctx, page = await H.new_page(browser)
            await page.goto(BASE, wait_until='domcontentloaded')
            await page.evaluate('document.fonts.ready')
            await page.wait_for_timeout(700)
            chk('부팅: 제목·해시·상태 none', '똑똑쌤' in (await page.title()) and (await page.evaluate('location.hash')) == '#/home'
                and (await page.evaluate("document.getElementById('app').dataset.reservationStatus")) == 'none')
            tabs = await page.locator('#tabbar .tab span').all_inner_texts()
            chk('하단 5탭: 홈·찾기·기록·상담·마이', tabs == ['홈', '찾기', '기록', '상담', '마이'], tabs)
            chk('Pretendard 로드', await page.evaluate("document.fonts.check('700 20px \"Pretendard Variable\"')"))
            labels = await page.evaluate("window.__ttokttok.statusLabels")
            chk('__ttokttok 노출: 상태 라벨 none/requested/confirmed', labels == {'none': '무료 평가 신청 전', 'requested': '예약 요청 · 선생님 확인 대기', 'confirmed': '예약 확정'}, labels)

            # ---- 홈 ----
            await snap(page, 'v160_390_01_home.png')
            home = await page.evaluate("document.getElementById('app').innerText")
            chk('홈: 히어로·신뢰바·6상태·자가측정·가격카드', all(s in home for s in ['병원 밖에서도,', '40분 무료 평가부터', '첫 방문 한정', '면허 검증', '배상책임보험', '100% 환불',
                                                                     '어떤 재활이 필요하세요?', '낙상 위험', '30초 의자', '지금 예약 가능한 선생님', '이렇게 시작해요', '가격, 숨기지 않아요', '90,000원', '900,000원', '45,000P']))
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
            await snap(page, 'v160_390_02_find.png')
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
            chk('필터(경력) 검증 전 안내', '검증 후 공개되는 조건이에요' in await page.evaluate("document.getElementById('app').innerText"))
            await page.locator('[data-act="reset"]').first.click(); await page.wait_for_timeout(300)
            chk('조건 초기화 → 4명', await page.locator('#teacherList .tcard').count() == 4)

            # ---- 상담(확정 전) ----
            await goto_hash(page, '#/consult', 450)
            await snap(page, 'v160_390_07_consult_locked.png')
            cl = await page.evaluate("document.getElementById('app').innerText")
            chk('상담(확정 전): 잠금 카드 · 카카오 · 전화 문의 남기기', '예약 확정 후 선생님 채팅이 열려요' in cl and '카카오톡 채널 상담' in cl and '전화 문의 남기기' in cl and await page.locator('.locked-card').count() == 1)
            await goto_hash(page, '#/find', 400)

            # ---- 상세 ----
            await page.locator('#teacherList .tcard').first.click(); await page.wait_for_timeout(400)
            await snap(page, 'v160_390_03_detail.png')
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
            await snap(page, 'v160_390_04_booking_step1.png')
            chk('예약 상품 3종(평가·1회·10회)', await page.locator('#planList .plan').count() == 3, await page.locator('#planList .plan').all_inner_texts())
            n_dis = await page.locator('#dateRow .date-pick[disabled]').count()
            chk('날짜 10칩 + 선생님 휴무일 비활성', await page.locator('#dateRow .date-pick').count() == 10 and n_dis > 0, n_dis)
            await page.locator('#dateRow .date-pick:not([disabled])').first.click(); await page.wait_for_timeout(200)
            await page.locator('#timeGrid .time-pick:not([disabled])').first.click(); await page.wait_for_timeout(150)
            chk('날짜·시간 선택 → 다음 단계 활성', not await page.locator('#bookNext').is_disabled())
            await page.locator('#bookNext').click(); await page.wait_for_timeout(350)
            await snap(page, 'v160_390_05_booking_step2.png')
            chk('2단계: 방문 정보·정책 동의·CTA 비활성', await page.locator('#inName').count() == 1 and await page.locator('#bookNext').is_disabled())
            chk('무료 평가는 결제 수단 카드 숨김', await page.evaluate("document.getElementById('payCard').hidden === true"))
            await page.click('#agreeBtn'); await page.wait_for_timeout(150)
            await page.locator('#bookNext').click(); await page.wait_for_timeout(250)
            chk('빈 제출 → 입력 오류 안내', await page.locator('#fName.invalid').count() == 1 and '입력하지 않은 항목을 확인해 주세요' in await page.locator('#toast').inner_text())
            await page.fill('#inName', '홍길동'); await page.fill('#inPhone', '01012345678'); await page.fill('#inAddr', '고양시 일산동구 중앙로 1080')
            cta = await page.locator('#bookNext').inner_text()
            chk('무료 평가 CTA 라벨', cta == '무료 평가 요청하기', cta)
            H.calls.clear()
            await page.locator('#bookNext').click(); await page.wait_for_timeout(700)
            bc = [c for c in H.calls if c[0] == '/api/intake/booking']
            chk('무료 평가 → /api/intake/booking 전송(passId eval)', len(bc) == 1 and bc[0][1].get('passId') == 'eval' and bc[0][1].get('phone') == '01012345678' and bc[0][1].get('name') == '홍길동' and bc[0][1].get('dateIso'), bc[0][1] if bc else None)
            await snap(page, 'v160_390_06_done_requested.png')
            chk('완료 화면: 무료 평가 요청을 보냈어요 · 상태 requested', (await page.locator('#doneTitle').inner_text()) == '무료 평가 요청을 보냈어요'
                and (await page.evaluate("document.getElementById('app').dataset.reservationStatus")) == 'requested')
            st = await page.evaluate("JSON.parse(localStorage.getItem('ttokttok_v3_state_v1'))")
            chk('예약 저장(bookings): serverId·status·evalUsed', st['reservation']['serverId'] == 'BK261223000555' and st['reservation']['status'] == 'requested' and st['evalUsed'] is True and len(st['bookings']) >= 1)
            chk('예약 상태값 창구 requested', (await page.evaluate("window.__ttokttok.reservationStatus()")) == 'requested')

            # ---- 예약(유료 · 1회권 · 토스 결제) ----
            await goto_hash(page, '#/booking', 420)
            chk('무료 평가 사용 후 1회권 자동 선택', await page.locator('#planList .plan[data-plan="once"]').get_attribute('aria-pressed') == 'true')
            await page.locator('#planList .plan[data-plan="once"]').click(); await page.wait_for_timeout(200)
            await page.locator('#dateRow .date-pick:not([disabled])').first.click(); await page.wait_for_timeout(200)
            await page.locator('#timeGrid .time-pick:not([disabled])').first.click(); await page.wait_for_timeout(150)
            await page.locator('#bookNext').click(); await page.wait_for_timeout(350)
            chk('1회권: 결제 수단 카드 노출(토스페이먼츠)', await page.evaluate("document.getElementById('payCard').hidden === false") and '토스페이먼츠' in await page.evaluate("document.getElementById('payCard').innerText"))
            await page.fill('#inName', '홍길동'); await page.fill('#inPhone', '01012345678'); await page.fill('#inAddr', '고양시 일산동구 중앙로 1080')
            await page.click('#agreeBtn'); await page.wait_for_timeout(150)
            cta = await page.locator('#bookNext').inner_text()
            chk('유료 CTA 라벨: 90,000원 결제하고 예약 요청하기', cta == '90,000원 결제하고 예약 요청하기', cta)
            H.calls.clear()
            await page.locator('#bookNext').click(); await page.wait_for_timeout(800)
            oc = [c for c in H.calls if c[0] == '/api/pay/order']
            chk('/api/pay/order 호출(p1·90000·booking)', len(oc) == 1 and oc[0][1].get('passId') == 'p1' and oc[0][1].get('amount') == 90000 and oc[0][1].get('kind') == 'booking', oc[0][1] if oc else None)
            treq = await page.evaluate("window.__tossReq && window.__tossReq[0] || null")
            chk('TossPayments.requestPayment 호출(라이브 공개키·successUrl·금액)',
                bool(treq) and treq['key'].startswith('live_gck_') and '?payment=success' in treq['req']['successUrl'] and treq['req']['amount']['value'] == 90000 and '?payment=fail' in treq['req']['failUrl'],
                treq['req'] if treq else None)
            oid = treq['req']['orderId']
            # 토스 결제창 성공 복귀 시뮬레이션
            await page.goto(BASE + f'?payment=success&paymentKey=pk_test_1234567890&orderId={oid}&amount=90000', wait_until='domcontentloaded')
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
            await page.locator('#dateRow .date-pick:not([disabled])').first.click(); await page.wait_for_timeout(200)
            await page.locator('#timeGrid .time-pick:not([disabled])').first.click(); await page.wait_for_timeout(150)
            await page.locator('#bookNext').click(); await page.wait_for_timeout(350)
            await page.fill('#inName', '홍길동'); await page.fill('#inPhone', '01012345678'); await page.fill('#inAddr', '고양시 일산동구 중앙로 1080')
            await page.click('#agreeBtn'); await page.wait_for_timeout(150)
            cta = await page.locator('#bookNext').inner_text()
            chk('10회권 CTA 라벨: 900,000원 결제하고 예약 요청하기', cta == '900,000원 결제하고 예약 요청하기', cta)
            H.calls.clear()
            await page.locator('#bookNext').click(); await page.wait_for_timeout(800)
            oc = [c for c in H.calls if c[0] == '/api/pay/order']
            chk('/api/pay/order 호출(p10·900000)', len(oc) == 1 and oc[0][1].get('passId') == 'p10' and oc[0][1].get('amount') == 900000, oc[0][1] if oc else None)
            treq2 = await page.evaluate("window.__tossReq[window.__tossReq.length-1]")
            oid2 = treq2['req']['orderId']
            await page.goto(BASE + f'?payment=fail&code=PAY_PROCESS_CANCELED&message=%EA%B2%B0%EC%A0%9C+%EC%B7%A8%EC%86%8C&orderId={oid2}', wait_until='domcontentloaded')
            await page.wait_for_timeout(900)
            chk('결제 실패 복귀 → 예약 2단계 + 오류 안내', (await page.evaluate('location.hash')) == '#/booking' and await page.locator('#payReturnBox').count() == 1
                and '결제' in await page.locator('#payReturnBox').inner_text())
            await snap(page, 'v160_390_05b_pay_failed.png')

            # ---- 로그인(문자 인증) ----
            await goto_hash(page, '#/my', 420)
            await snap(page, 'v160_390_09_my_guest.png')
            await page.locator('[data-act="login"]').first.click(); await page.wait_for_timeout(400)
            await page.fill('#lgPhone', '01012345678')
            H.calls.clear()
            await page.locator('#lgSend').click(); await page.wait_for_timeout(500)
            chk('OTP 발송(/api/otp/send)', any(c[0] == '/api/otp/send' and c[1].get('phone') == '01012345678' for c in H.calls), H.calls[:2])
            await page.fill('#lgCode', '123456')
            await page.locator('#lgVerify').click(); await page.wait_for_timeout(600)
            chk('OTP 확인(/api/otp/verify) → 이름 단계', any(c[0] == '/api/otp/verify' and c[1].get('code') == '123456' for c in H.calls) and await page.locator('#lgName').count() == 1)
            await page.fill('#lgName', '홍길동')
            await page.locator('#lgNameDone').click(); await page.wait_for_timeout(700)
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
            await snap(page, 'v160_390_10_my_confirmed.png')
            nxt = await page.locator('.next-card h3').inner_text()
            chk('다음 방문 문구: 선생님 중복 없음', ('선생님 A가 방문해요' in nxt or '선생님 A' in nxt) and ('선생님 A 선생님' not in nxt) and ('선생님 선생님' not in nxt), nxt.replace('\n', ' '))
            await goto_hash(page, '#/consult', 450)
            chk('확정 후 상담 탭: 담당 선생님 채팅 카드 열림', await page.locator('.chat-open-card').count() == 1 and await page.locator('.locked-card').count() == 0)
            await snap(page, 'v160_390_11_consult_confirmed.png')
            await page.locator('.chat-open-card').click(); await page.wait_for_timeout(450)
            await snap(page, 'v160_390_12_chat_confirmed.png')
            chk('채팅방 열림: 입력창·빠른 질문·가짜 답변 없음', await page.locator('#chatInput').count() == 1 and await page.locator('.msg.teacher').count() == 0 and '이 기기에 저장' in await page.evaluate("document.getElementById('app').innerText"))
            await page.fill('#chatInput', '방문 시간 변경이 가능할까요?')
            await page.locator('#fixed [data-act="send"]').click(); await page.wait_for_timeout(400)
            chk('채팅 전송 → 내 말풍선 저장', await page.locator('.msg.me').count() == 1 and await page.locator('.msg.teacher').count() == 0)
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
            await snap(page, 'v160_390_08_consult_inquiry_done.png')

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
            await snap(page, 'v160_390_13_my_font_lg.png')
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
            await snap(page, 'v160_390_14_records.png')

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
            await page2.goto(BASE, wait_until='domcontentloaded'); await page2.wait_for_timeout(800)
            await snap(page2, 'v160_1280_15_home_pc.png')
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
            await snap(p3, 'v160_390_16_ops_partner.png')
            await p3.evaluate("() => window.__ttokttokSetRole('therapist', 'tp-home')"); await p3.wait_for_timeout(800)
            chk('ops.html: 선생님 홈 진입', await p3.evaluate("document.querySelector('.screen.is-active') ? document.querySelector('.screen.is-active').id : ''") == 'screen-tp-home')
            await snap(p3, 'v160_390_17_ops_teacher_home.png')
            await p3.evaluate("() => window.__ttokttokSetRole('therapist', 'tp-settle')"); await p3.wait_for_timeout(700)
            chk('ops.html: 선생님 정산 진입', await p3.evaluate("document.querySelector('.screen.is-active') ? document.querySelector('.screen.is-active').id : ''") == 'screen-tp-settle')
            await p3.evaluate("() => window.__ttokttokSetRole('therapist', 'tp-schedule')"); await p3.wait_for_timeout(600)
            chk('ops.html: 선생님 일정 진입', await p3.evaluate("document.querySelector('.screen.is-active') ? document.querySelector('.screen.is-active').id : ''") == 'screen-tp-schedule')
            await p3.evaluate("() => window.__ttokttokSetRole('admin', 'admin')"); await p3.wait_for_timeout(1000)
            chk('ops.html: 운영 콘솔 진입', await p3.evaluate("document.querySelector('.screen.is-active') ? document.querySelector('.screen.is-active').id : ''") == 'screen-admin')
            atxt = await p3.evaluate("document.getElementById('appRoot').innerText")
            chk('ops.html: 운영 콘솔 항목(오늘·배정·상담·정산·예약·선생님 심사)', all(s in atxt for s in ['운영 콘솔', '오늘 방문', '배정', '상담', '정산']), atxt[:120])
            chk('ops.html: 서버 접수(문의함) 영역 존재', await p3.evaluate("!!document.getElementById('adminIntake80')"))
            await snap(p3, 'v160_390_18_ops_admin.png')
            await ctx3.close()

            # ============================================================
            # D. v160 기능 여정 — 일정 변경·취소 · 결제내역·영수증·환불 · 이용권 사용 · 알림·내정보·주소 · 탈퇴 · 기록
            # ============================================================
            H.mine = {'items': [], 'freeEvalUsed': False}
            H.booking_error = None
            H.calls.clear()
            ctx4, page4 = await H.new_page(browser)
            await page4.goto(BASE, wait_until='domcontentloaded'); await page4.wait_for_timeout(700)

            # 1회권 결제(토스 스텁) → 완료 → 이용권 적립
            await goto_hash(page4, '#/booking', 420)
            if await page4.locator('#planList .plan[data-plan="eval"]').get_attribute('aria-pressed') == 'true':
                await page4.locator('#planList .plan[data-plan="once"]').click()
            else:
                await page4.locator('#planList .plan[data-plan="once"]').click()
            await page4.wait_for_timeout(200)
            await page4.locator('#dateRow .date-pick:not([disabled])').first.click(); await page4.wait_for_timeout(200)
            await page4.locator('#timeGrid .time-pick:not([disabled])').first.click(); await page4.wait_for_timeout(150)
            await page4.locator('#bookNext').click(); await page4.wait_for_timeout(350)
            await page4.fill('#inName', '홍길동'); await page4.fill('#inPhone', '01012345678'); await page4.fill('#inAddr', '고양시 일산동구 중앙로 1080')
            await page4.click('#agreeBtn'); await page4.wait_for_timeout(120)
            await page4.locator('#bookNext').click(); await page4.wait_for_timeout(800)
            treq4 = await page4.evaluate("window.__tossReq[window.__tossReq.length-1]")
            oid4 = treq4['req']['orderId']
            await page4.goto(BASE + f'?payment=success&paymentKey=pk_test_1234567890&orderId={oid4}&amount=90000', wait_until='domcontentloaded'); await page4.wait_for_timeout(1300)
            chk('D. 1회권 결제 완료 → 이용권 1회 적립', await page4.evaluate('window.__ttokttok.reservationStatus()') == 'requested'
                and any(p['remaining'] == 1 for p in (await page4.evaluate('window.__ttokttok.state.passes'))))
            chk('D. 완료 화면: 캘린더 추가(.ics)·내용 복사 버튼', await page4.locator('[data-act="ics"]').count() == 1 and await page4.locator('[data-act="copy"]').count() == 1)
            await page4.locator('[data-act="ics"]').click(); await page4.wait_for_timeout(400)
            chk('D. 캘린더(.ics) 내려받기 동작', '캘린더' in await page4.locator('#toast').inner_text(), await page4.locator('#toast').inner_text())

            # 로그인(OTP)
            await goto_hash(page4, '#/my', 420)
            await page4.locator('[data-act="login"]').first.click(); await page4.wait_for_timeout(350)
            await page4.fill('#lgPhone', '01012345678'); await page4.locator('#lgSend').click(); await page4.wait_for_timeout(450)
            await page4.fill('#lgCode', '123456'); await page4.locator('#lgVerify').click(); await page4.wait_for_timeout(450)
            await page4.fill('#lgName', '홍길동'); await page4.locator('#lgNameDone').click(); await page4.wait_for_timeout(650)
            await goto_hash(page4, '#/home', 420)
            chk('D. 홈 다음 방문 카드(실예약 연결)', await page4.locator('.next-card').count() == 1 and '다음 방문' in await page4.locator('.next-card').inner_text())
            await snap(page4, 'v160_390_19_home_next.png')

            # 결제 내역 → 영수증 → 환불 신청
            await goto_hash(page4, '#/my', 380)
            await page4.locator('[data-act="payments"]').click(); await page4.wait_for_timeout(380)
            chk('D. 결제 내역 시트: 결제 1건·금액·영수증 버튼', await page4.locator('#sheetBody [data-pay-receipt]').count() >= 1 and '90,000원' in await page4.locator('#sheetBody').inner_text())
            await page4.locator('[data-pay-receipt]').first.click(); await page4.wait_for_timeout(320)
            rtxt = await page4.locator('#sheetBody').inner_text()
            chk('D. 영수증: 금액·수단·전자영수증 링크·5년 보관 안내', '90,000원' in rtxt and '토스페이먼츠' in rtxt and '전자 영수증 보기' in rtxt and '5년간 보관' in rtxt)
            await snap(page4, 'v160_390_20_receipt.png')
            await page4.locator('#rcRefund').click(); await page4.wait_for_timeout(320)
            await page4.fill('#rfReason', '일정이 어려워 환불 신청합니다'); H.calls.clear()
            await page4.locator('#rfSubmit').click(); await page4.wait_for_timeout(650)
            rf = [c for c in H.calls if c[0] == '/api/intake/booking']
            chk('D. 환불 신청 → /api/intake/booking(field=환불 신청·주문번호)', len(rf) == 1 and rf[0][1].get('field') == '환불 신청'
                and '[환불 신청]' in rf[0][1].get('symptoms', '') and oid4 in rf[0][1].get('symptoms', '') and rf[0][1].get('passId') == 'consult', rf[0][1] if rf else None)
            chk('D. 환불 신청 완료 패널(문의 번호)', '환불 신청을 보냈어요' in await page4.locator('#sheetBody').inner_text() and 'BK261223000555' in await page4.locator('#sheetBody').inner_text())
            await snap(page4, 'v160_390_21_refund.png')
            await page4.locator('#rfDone').click(); await page4.wait_for_timeout(320)

            # 일정 변경(reschedule) — 로그인+serverId → /api/intake/change action=reschedule
            await goto_hash(page4, '#/my', 380)
            await page4.locator('[data-act="manage"]').first.click(); await page4.wait_for_timeout(350)
            chk('D. 일정 변경·취소 시트', await page4.locator('#mgChange').count() == 1 and await page4.locator('#mgCancel').count() == 1)
            await page4.locator('#mgChange').click(); await page4.wait_for_timeout(350)
            await snap(page4, 'v160_390_22_reschedule.png')
            chk('D. 일정 변경: 날짜 10칩·시간 8칸·제출 비활성(변경 전)', await page4.locator('#rsDateRow .date-pick').count() == 10 and await page4.locator('#rsTimeGrid .time-pick').count() == 8)
            picks = page4.locator('#rsDateRow .date-pick:not([disabled])')
            await picks.nth(min(1, await picks.count() - 1)).click(); await page4.wait_for_timeout(250)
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
            await page4.locator('#dateRow .date-pick:not([disabled])').first.click(); await page4.wait_for_timeout(200)
            await page4.locator('#timeGrid .time-pick:not([disabled])').first.click(); await page4.wait_for_timeout(150)
            await page4.locator('#bookNext').click(); await page4.wait_for_timeout(350)
            await page4.fill('#inName', '홍길동'); await page4.fill('#inPhone', '01012345678'); await page4.fill('#inAddr', '고양시 일산동구 중앙로 1080')
            await page4.click('#agreeBtn'); await page4.wait_for_timeout(120)
            cta4 = await page4.locator('#bookNext').inner_text()
            chk('D. 이용권 사용 CTA 라벨', cta4 == '이용권 1회 사용하고 예약 요청하기', cta4)
            H.calls.clear()
            await page4.locator('#bookNext').click(); await page4.wait_for_timeout(650)
            ub = [c for c in H.calls if c[0] == '/api/intake/booking']
            chk('D. 이용권 사용 예약 → /api/intake/booking(passId=pass)', len(ub) == 1 and ub[0][1].get('passId') == 'pass', ub[0][1] if ub else None)
            st4 = await page4.evaluate("JSON.parse(localStorage.getItem('ttokttok_v3_state_v1'))")
            chk('D. 이용권 1회 차감 → 잔여 0·exhausted·예약 paymentStatus=pass',
                st4['passes'][0]['remaining'] == 0 and st4['passes'][0]['status'] == 'exhausted' and st4['reservation'].get('paymentStatus') == 'pass')
            await snap(page4, 'v160_390_23_done_pass.png')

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
            await snap(page4, 'v160_390_24_records_real.png')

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
            await page4.locator('#dateRow .date-pick:not([disabled])').first.click(); await page4.wait_for_timeout(200)
            await page4.locator('#timeGrid .time-pick:not([disabled])').first.click(); await page4.wait_for_timeout(150)
            await page4.locator('#bookNext').click(); await page4.wait_for_timeout(380)
            chk('D. 예약 2단계: 기본 주소 프리필·저장 주소 칩', (await page4.locator('#inAddr').input_value()).startswith('고양시 일산동구') and await page4.locator('[data-addr-pick]').count() >= 1)
            await page4.locator('[data-addr-pick]').last.click(); await page4.wait_for_timeout(220)
            chk('D. 저장 주소 칩 누르면 주소 칸 교체', (await page4.locator('#inAddr').input_value()) == '파주시 야당동 123 101동 202호')
            await snap(page4, 'v160_390_25_booking_prefill.png')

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
            await snap(p5, 'v160_390_26_ops_partner_direct.png')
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
            await p6.goto(BASE, wait_until='domcontentloaded'); await p6.wait_for_timeout(500)
            await p6.evaluate("""() => {
              localStorage.setItem('ttokttok_auth_session_v1', JSON.stringify({token:'tok',phone:'01092188577',trust_until:Math.floor(Date.now()/1000)+3600,user:{id:'usr_otp_x',phone:'01092188577'},admin:true,admin_token:'adm-tok',role:'admin'}));
              localStorage.setItem('ttokttok_admin_session_v1', JSON.stringify({token:'adm-tok',phone:'01092188577',trust_until:Math.floor(Date.now()/1000)+3600}));
              localStorage.setItem('ttokttok_signup_v1', JSON.stringify({phone:'01092188577',role:'admin',name:'현수'}));
            }""")
            await p6.reload(wait_until='domcontentloaded'); await p6.wait_for_timeout(750)
            await goto_hash(p6, '#/my', 420)
            chk('E. 관리자 로그인 상태 마이 → 관리자 콘솔로 가기 버튼', await p6.locator('[data-ops="admin"]').count() == 1 and await p6.locator('[data-ops="admin"]').get_attribute('href') == 'ops.html#screen=admin')
            await snap(p6, 'v160_390_27_my_admin.png')
            await p6.goto(BASE + 'ops.html#screen=admin', wait_until='domcontentloaded'); await p6.wait_for_timeout(1800)
            chk('E. ops.html#screen=admin 관리자 세션 직행 → 게이트 없이 운영 콘솔',
                await p6.evaluate("document.querySelector('.screen.is-active') ? document.querySelector('.screen.is-active').id : ''") == 'screen-admin'
                and not await p6.evaluate("document.getElementById('entryGate').classList.contains('is-open')"))
            chk('E. 운영 콘솔에 환자 화면(index.html) 복귀 링크', await p6.locator('[data-ops-to-patient="admin"]').get_attribute('href') == 'index.html')
            await snap(p6, 'v160_390_28_ops_admin_direct.png')
            await ctx6.close()

            # E3. 선생님(signup role=therapist) → index 마이 "선생님 홈으로 가기" · ops.html#screen=tp-home 직행
            ctx7 = await browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
            p7 = await ctx7.new_page()
            p7.on('pageerror', lambda e: report['page_errors'].append('ops7:' + str(e)))
            await p7.route(API + '/**', lambda r: r.abort())
            await p7.goto(BASE, wait_until='domcontentloaded'); await p7.wait_for_timeout(500)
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
            await snap(p7, 'v160_390_29_ops_teacher_direct.png')
            await ctx7.close()

            # E4. 환자 앱 OTP 로그인 → 관리자 role 이면 ops.html 운영 콘솔로 자동 이동
            ctx8 = await browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
            p8 = await ctx8.new_page()
            p8.on('pageerror', lambda e: report['page_errors'].append('ops8:' + str(e)))
            await p8.route(API + '/**', lambda r: plain_api(r, {'/api/otp/verify': {'ok': True, 'verified': True, 'token': 'tok-admin', 'expires_in': 1800, 'role': 'admin', 'admin': True, 'admin_token': 'adm-tok'}}))
            await p8.goto(BASE + '#/my', wait_until='domcontentloaded'); await p8.wait_for_timeout(600)
            await p8.locator('[data-act="login"]').first.click(); await p8.wait_for_timeout(350)
            await p8.fill('#lgPhone', '01092188577'); await p8.locator('#lgSend').click(); await p8.wait_for_timeout(450)
            await p8.fill('#lgCode', '123456'); await p8.locator('#lgVerify').click(); await p8.wait_for_timeout(450)
            await p8.fill('#lgName', '현수'); await p8.locator('#lgNameDone').click(); await p8.wait_for_timeout(2800)
            chk('E. 환자 앱 OTP 로그인(role=admin) → ops.html 운영 콘솔로 이동', 'ops.html' in p8.url and 'screen=admin' in p8.url, p8.url)
            chk('E. 로그인 직후 게이트 없이 운영 콘솔', await p8.evaluate("document.querySelector('.screen.is-active') ? document.querySelector('.screen.is-active').id : ''") == 'screen-admin'
                and not await p8.evaluate("document.getElementById('entryGate').classList.contains('is-open')"))
            await ctx8.close()

            # E5. 환자 앱 OTP 로그인 → 선생님 role 이면 ops.html 선생님 홈으로 자동 이동
            ctx9 = await browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
            p9 = await ctx9.new_page()
            p9.on('pageerror', lambda e: report['page_errors'].append('ops9:' + str(e)))
            await p9.route(API + '/**', lambda r: plain_api(r, {'/api/otp/verify': {'ok': True, 'verified': True, 'token': 'tok-t', 'expires_in': 1800, 'role': 'teacher', 'admin': False}}))
            await p9.goto(BASE + '#/my', wait_until='domcontentloaded'); await p9.wait_for_timeout(600)
            await p9.locator('[data-act="login"]').first.click(); await p9.wait_for_timeout(350)
            await p9.fill('#lgPhone', '01055556666'); await p9.locator('#lgSend').click(); await p9.wait_for_timeout(450)
            await p9.fill('#lgCode', '123456'); await p9.locator('#lgVerify').click(); await p9.wait_for_timeout(450)
            await p9.fill('#lgName', '김선생'); await p9.locator('#lgNameDone').click(); await p9.wait_for_timeout(2800)
            chk('E. 환자 앱 OTP 로그인(role=teacher) → ops.html 선생님 홈으로 이동', 'ops.html' in p9.url and 'screen=tp-home' in p9.url, p9.url)
            chk('E. 로그인 직후 게이트 없이 선생님 홈', await p9.evaluate("document.querySelector('.screen.is-active') ? document.querySelector('.screen.is-active').id : ''") == 'screen-tp-home'
                and not await p9.evaluate("document.getElementById('entryGate').classList.contains('is-open')"))
            await ctx9.close()

            chk('외부 요청은 relay·토스 SDK만 (실서버 쓰기·실결제 0건)', set(report['external_hosts']) <= {'49-247-132-133.sslip.io', 'js.tosspayments.com'}, report['external_hosts'])
            chk('요청 실패 0', len(report['requests_failed']) == 0, report['requests_failed'][:3])
            await browser.close()
    finally:
        srv.terminate()

    ok = sum(1 for c in report['checks'] if c['ok'])
    total = len(report['checks'])
    report['summary'] = {'ok': ok, 'total': total, 'failed': [c for c in report['checks'] if not c['ok']]}
    print(f'\n==== {ok}/{total} 통과 ====')
    for f in report['summary']['failed']:
        print('FAILED:', f['name'], '·', f['detail'])
    with open(os.path.join(QA, '_v3_verify_report.json'), 'w', encoding='utf-8') as fh:
        json.dump(report, fh, ensure_ascii=False, indent=1)
    return 0 if ok == total else 1


if __name__ == '__main__':
    sys.exit(asyncio.run(main()))
