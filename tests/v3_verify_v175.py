#!/usr/bin/env python3
"""똑똑쌤 v175 — 뮤즈 10차(439)·11차(442)·12차(446) + 대표님 결정(관리 탭 개편) + 긴급 게이트 CTA 검증.

검증 범위
  · 정적: v175 마커 · 관리 탭(라벨·아이콘·세그먼트·#/records 하위호환) · 좌측 패널 즉시 동기화(transition none) ·
          ops #screen=partner 게스트 부팅 · 지원서 서버 접수 결과 문구 · 오픈 알림/상담/전화 서버 전송+실패 고지 ·
          상담 시트 z-index·게이트 CTA closeGate · 심사 중 분기(bookOrConsult) 전 CTA · 위탁계약·등급 수당 계산식
  · 390×844 index: 관리 > 일정(다음 방문 카드·일정 변경/취소·다가오는 방문·지난 방문) · 기록 세그먼트 · 게스트 일정 잠금 ·
                    마이 예약 내역/재활 기록 · 홈 다음 방문 연결 · 자가측정 중간 종료(낙상·의자 33초 대기) 미저장 ·
                    무료평가 CTA 심사 중 상담 분기 · 동의 철회 회귀
  · 1440×900 index: 왼쪽 패널 단계 강조 즉시 동기화(클릭 직후 동기 확인)
  · ops: #screen=partner 돌아가기 데모 계정 비노출 · 게이트/선생님 로그인 탈출 · 게이트 CTA 상담 시트 가시성(elementFromPoint) ·
         지원서 서버 실패/성공 문구 · 서류 토글 유지 · 오픈 알림 서버 전송/실패 고지
캡처 → /workspace/downloads/v175-shot/
"""
import asyncio, json, os, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QA = os.path.dirname(os.path.abspath(__file__))
SHOTS = os.environ.get('V175_SHOTS', '/workspace/downloads/v175-shot')
PORT = 8841
BASE = f'http://127.0.0.1:{PORT}/'
API = 'https://49-247-132-133.sslip.io'

syslibs = '/workspace/work/ttokttok-next/qa/syslibs/usr/lib/x86_64-linux-gnu'
if os.path.isdir(syslibs):
    os.environ['LD_LIBRARY_PATH'] = syslibs + ':' + os.environ.get('LD_LIBRARY_PATH', '')

from playwright.async_api import async_playwright  # noqa: E402

report = {'checks': [], 'shots': [], 'console_errors': [], 'page_errors': []}


def chk(name, ok, detail=None):
    report['checks'].append({'name': name, 'ok': bool(ok), 'detail': None if detail is None else str(detail)[:700]})
    print(('PASS ' if ok else 'FAIL ') + name + ('' if detail is None else f' · {str(detail)[:260]}'), flush=True)


def read(path):
    return open(os.path.join(ROOT, path), encoding='utf-8').read()


# ---------------------------------------------------------------- static
def static_checks():
    idx = read('index.html')
    ops = read('ops.html')
    demo = read('demo.html')
    tpl = read('src/v3/index.template.html')
    app = read('src/v3/js/app.js')
    rec = read('src/v3/js/screens/records.js')
    sheets = read('src/v3/js/sheets.js')
    home = read('src/v3/js/screens/home.js')
    myjs = read('src/v3/js/screens/my.js')
    data = read('src/v3/js/data.js')
    icons = read('src/v3/js/icons.js')
    css_t = read('src/v3/styles/tokens.css')
    css_s = read('src/v3/styles/screens.css')
    otpl = read('src/app.template.html')

    chk('v175 마커 — index meta app-version v175 · __ttokttok.version v175 · 템플릿 v175',
        '<meta name="app-version" content="v175">' in idx and "version: 'v175'," in idx
        and 'content="v175"' in tpl and "version: 'v175'," in app)

    # ---------- 1. 관리 탭 개편 ----------
    chk('v175 [관리1] 하단 탭 라벨 관리 + 아이콘 cal-check · #/records 해시 유지(SCREENS.records)',
        "const TAB_LABEL = { home: '홈', find: '찾기', records: '관리', consult: '상담', my: '마이' };" in app
        and "records: 'cal-check'" in app and "'cal-check':" in icons and 'cal-check' in idx
        and "const SCREENS = { home: Home, find: Find, detail: Detail, booking: Booking, done: Done, consult: Consult, records: Records, my: My, chat: Chat };" in app)
    chk('v175 [관리2] 상단 세그먼트(일정 | 기록) — records.js manageSeg·data-mseg·aria-selected · CSS .mseg',
        "id=\"manageSeg\" role=\"tablist\"" in rec and 'data-mseg="schedule"' in rec and 'data-mseg="logs"' in rec
        and 'aria-selected="${onS}"' in rec and 'aria-selected="${onL}"' in rec
        and '.mseg{display:flex' in css_s and '.mseg button[aria-selected="true"]' in css_s
        and 'id="manageSeg"' in idx and 'id="manageSeg"' in idx)
    chk('v175 [관리3] 일정 화면 — 다음 방문 카드 + 일정 변경/예약 취소 바로 노출 · 다가오는 방문 · 지난 방문 · 게스트 로그인 안내',
        'id="manageNextCard"' in rec and 'data-mchg=' in rec and 'data-mcan=' in rec and '예약 취소' in rec
        and '다가오는 방문' in rec and '지난 방문' in rec and 'id="managePast"' in rec
        and '로그인하면 방문 일정을 한눈에 볼 수 있어요' in rec and 'id="manageGuestLock"' in rec and '선생님 찾기' in rec)
    chk('v175 [관리4] 기록 세그먼트는 기존 기록 내용 그대로(logsHtml) · 기본은 일정 · 진입 시 일정 리셋(_manageSegKeep)',
        'function logsHtml(ctx)' in rec and 'export function html(ctx)' in rec and '${seg === \'schedule\'' in rec
        and 'function manageTabOf(ctx) { return ctx.state.manageTab === \'logs\' ? \'logs\' : \'schedule\'; }' in rec
        and 'if (state._manageSegKeep) state._manageSegKeep = false;' in app
        and "else if (state.manageTab !== 'schedule') state.manageTab = 'schedule';" in app)
    chk('v175 [관리5] 기존 동선 연결 — 마이 예약 내역→관리·일정 / 재활 기록 보기→관리·기록 / 홈 다음 방문→관리·일정 / 튜토리얼·좌측 패널 문구',
        "else if (a === 'bookings') { ctx.state.manageTab = 'schedule'; ctx.state._manageSegKeep = true; ctx.save(); ctx.go('records'); }" in myjs
        and "else if (a === 'records') { ctx.state.manageTab = 'logs'; ctx.state._manageSegKeep = true; ctx.save(); ctx.go('records'); }" in myjs
        and 'data-act="manage"' in home and "else if (act === 'manage') { ctx.state.manageTab = 'schedule'; ctx.state._manageSegKeep = true; ctx.save(); ctx.go('records'); }" in home
        and "else if (act === 'records') { ctx.state.manageTab = 'logs'; ctx.state._manageSegKeep = true; ctx.save(); ctx.go('records'); }" in home
        and "{ tab: '관리', icon: 'cal-check'" in data
        and '<i>03</i>관리</button>' in tpl and '관리 — 일정 변경·취소' in tpl
        and 'id="manageSeg"' in idx and '>관리</span>' in idx)
    chk('v175 [관리6] 예약 취소 확인 시트 바로 열기 — openManage(ctx, id, {cancel:true})',
        'export function openManage(ctx, bkId, opts) {' in sheets and 'const openCancelStep = () => {' in sheets
        and "if (opts && opts.cancel) { openCancelStep(); return; }" in sheets
        and "ctx.sheets.openManage(ctx, mcan.getAttribute('data-mcan'), { cancel: true })" in rec)

    # ---------- 2. 좌측 패널 강조 즉시 ----------
    chk('v175 [패널] 활성 단계 강조 즉시 동기화 — syncStageSteps 를 ctx.go·back·render 에서 호출 · transition none',
        'function syncStageSteps(name) {' in app and 'syncStageSteps(rname)' in app
        and 'syncStageSteps(name);' in app and 'function syncTabbar(name)' in app
        and 'transition: none;' in css_t and 'background-color .3s' not in css_t
        and 'aria-current' in app)

    # ---------- 3. ops 지원서 돌아가기 데모 계정 노출 ----------
    chk('v175 [ops1] #screen=partner 부팅 — 가입 없으면 guest(데모 시드 계정 미노출) · 돌아가기 → 게이트 복귀',
        "var rk160 = (signup && signup.role && ROLE_DEF[signup.role]) ? signup.role : 'guest';" in otpl
        and "partnerOrigin144 = rk160 === 'guest' ? 'gate' : (rk160 === 'therapist' ? 'tp-mypage' : 'mypage');" in otpl
        and "lastPartnerFrom = rk160 === 'therapist' ? 'tp-mypage' : 'mypage';" in otpl
        and "try { openPartner('apply'); } catch (eOP175) {}" in otpl
        and "if (rk160 === 'guest') partnerOrigin144 = 'gate';" in otpl)

    # ---------- 4. 서버 미전송 고지 ----------
    chk('v175 [ops2] 지원서 제출 — 서버 결과 전에는 접수 완료라고 하지 않음 · 실패 시 "아직 서버에 접수되지 않고 이 기기에만 저장됐어요" 완료 화면·토스트',
        'function partnerReceipt175(ok, sid)' in otpl
        and '심사 신청 전송 중…' in otpl
        and "if (tEl) tEl.textContent = '아직 서버에 접수되지 않았어요';" in otpl
        and "아직 서버에 접수되지 않고 <b>이 기기에만 저장됐어요</b>" in otpl
        and "toast('아직 서버에 접수되지 않고 이 기기에만 저장됐어요');" in otpl
        and 'id="partnerIntakeFail175"' in otpl
        and "toast('심사 신청이 접수됐어요. (승인 대기)');" not in otpl)
    chk('v175 [ops3] 오픈 알림(지역 시트·예약 범위) 서버 전송 notifyRegionServer175 + 실패 고지 · 상담/전화 실패 문구',
        'function notifyRegionServer175(phone, region) {' in otpl and 'TT_INTAKE.sendBooking({ name: \'오픈 알림 신청\'' in otpl
        and "source: 'region-notice'" in otpl and "notifyRegionServer175(rph," in otpl and 'notifyRegionServer175(ph,' in otpl
        and "toast('아직 서버에 접수되지 않고 이 기기에만 저장됐어요. 잠시 뒤 다시 신청해 주세요.');" in otpl
        and "아직 서버에 접수되지 않고 이 기기에만 저장됐어요. 잠시 뒤 다시 눌러 주세요." in otpl
        and "아직 서버에 접수되지 않고 이 기기에만 저장됐어요. 대표님이 확인 후 전화드려요." in otpl
        and "지금은 서버에 전달하지 못해 이 기기에만 저장했어요" not in otpl)
    chk('v175 [index] 오픈 알림·전화 예약 실패 문구 통일 — "아직 서버에 접수되지 않고 이 기기에만 저장됐어요"',
        "아직 서버에 접수되지 않고 이 기기에만 저장됐어요. 잠시 뒤 다시 신청해 주세요" in sheets
        and "아직 서버에 접수되지 않고 이 기기에만 저장됐어요. 대표님이 확인 후 전화드려요" in sheets
        and '지금은 서버에 전달하지 못해 이 기기에만 저장했어요' not in sheets and '지금은 서버에 전달하지 못해 이 기기에만 저장했어요' not in idx)

    # ---------- 5. 지원서 서류 토글(방어) ----------
    chk('v175 [ops4] 서류 확인 항목 aria-pressed 동기화(토글 상태 일관)',
        "b.setAttribute('aria-pressed', on ? 'true' : 'false');\n    });\n    $$('#pProvinces .pick')" in otpl)

    # ---------- 6. 게이트 CTA 상담 시트 가시성 ----------
    chk('v175 [ops5] 게이트 CTA 닫힘 상태 — closeGate() 후 openConsult155 · #consult155Sheet z-index 340(게이트 300 위)',
        "if (e.target.closest('#gateCta')) { if (typeof bookGateOpen155 === 'function' && !bookGateOpen155()) { try { closeGate(); } catch (egc175) {} try { openConsult155(); } catch (egc174) {} return; } openGateSheet('signup'); return; }" in otpl
        and '#consult155Sheet{z-index:340}' in otpl and '#consult155Sheet .sheet{z-index:350}' in otpl)

    # ---------- 7. 심사 중(예약 불가) 선생님 배정 차단 ----------
    chk('v175 [분기] 무료평가 CTA 전부 bookOrConsult — 낙상/의자 결과·다시 예약·이용권·게이트 예약',
        "bodyEl.querySelector('#fallBook').addEventListener('click', () => { closeSheet(); ctx.bookOrConsult('eval'); });" in sheets
        and "bodyEl.querySelector('#chairBook').addEventListener('click', () => { closeSheet(); ctx.bookOrConsult('eval'); });" in sheets
        and 'ctx.bookOrConsult(ctx.state.evalUsed ? \'once\' : prod);' in sheets
        and "ctx.bookOrConsult('pass'); });" in sheets
        and "if (a === 'book') { hideGate(true); if (ctxRef) ctxRef.bookOrConsult('eval'); return; }" in read('src/v3/js/core/gate.js'))

    # ---------- 8. 위탁계약 계산 ----------
    chk('v175 [계산1] 등급 수당 계산식 — 환자 회당 결제는 정찰제 consumerUnit(90,000) · 등급 차액 표기(60,000+15,000+5,000+10,000=90,000)',
        "var rest175 = Math.max(0, Number(c.consumerUnit) - Number(ge.pay) - Number(c.platformFee) - Number(c.operatingCost));" in otpl
        and "html += '<div class=\"sum-row\"><span>환자 회당 결제</span><b>' + won(c.consumerUnit) + '</b></div>';" in otpl
        and "+ 등급 차액 ' + won(rest175) + '원" in otpl
        and 'Number(ge.pay) + Number(c.platformFee) + Number(c.operatingCost)' not in otpl)
    chk('v175 [계산2] 위탁계약서 문구 — 90,000 = 70,000 + 15,000 + 5,000 (인증·마스터) · 일반 60,000은 차액 10,000 똑똑쌤 몫',
        '고객 결제 90,000원 = 선생님 지급(인증·마스터 70,000원) + 플랫폼 수수료 15,000원 + 운영·결제 5,000원' in otpl
        and '일반 등급(60,000원)처럼 지급액이 낮은 등급은 남는 차액(회당 10,000원)도 똑똑쌤 몫' in otpl
        and '고객 결제 90,000원 = 선생님 지급(기본 70,000원) + 플랫폼 수수료 15,000원 + 운영·결제 5,000원입니다.' not in otpl)
    chk('v175 [계산3] 확정 기준 숫자 정합 — 회당 90,000 · 10회권 900,000 · 원천징수 3.3%(WITHHOLDING_RATE 0.033) · demo 재빌드 반영',
        all(x in idx for x in ['90,000', '900,000', '40분'])
        and 'WITHHOLDING_RATE = 0.033' in otpl
        and all(x in ops for x in ['90,000', '900,000', '3.3%'])
        and ('#consult155Sheet{z-index:340}' in demo and 'function partnerReceipt175' in demo and 'var rest175' in demo)
        and ('manageSeg' in idx))


# ---------------------------------------------------------------- runtime helpers
AGREED = {'service': True, 'safety': True, 'privacy': True, 'photo': True, 'share': True}


def state_init(session_token='qa-token', extra=None, agreed=True, logged_in=True):
    st = {'v': 1, 'reservation': {}, 'bookings': [], 'profile': {'name': '임현수', 'addr': '고양시 일산동구 중앙로 1080'}}
    if agreed:
        st['consentSheet'] = {'at': '2026-12-20T00:00:00Z', 'agreed': AGREED}
    if extra:
        st.update(extra)
    s = json.dumps(st, ensure_ascii=False)
    init = "(() => { const now = Math.floor(Date.now() / 1000);"
    if logged_in:
        init += (" localStorage.setItem('ttokttok_auth_session_v1', JSON.stringify({ token: 'qa-token', phone: '01012345678', trust_until: now + 3600, role: 'user', saved_at: new Date().toISOString() }));"
                 + " localStorage.setItem('ttokttok_signup_v1', JSON.stringify({ phone: '01012345678', role: 'customer', name: '임현수' }));")
    init += f" localStorage.setItem('ttokttok_v3_state_v1', {json.dumps(s)}); }})()"
    return init


class Api:
    def __init__(self, fail_intake=False, fail_teacher=False):
        self.calls = []
        self.fail_intake = fail_intake
        self.fail_teacher = fail_teacher

    async def handle(self, route):
        req = route.request
        url = req.url
        path = url[len(API):].split('?')[0]
        method = req.method
        body = None
        try:
            body = json.loads(req.post_data or '{}')
        except Exception:
            body = {}
        self.calls.append({'path': path.lstrip('/'), 'method': method, 'body': body})
        if self.fail_intake and path.startswith('/api/intake/booking'):
            await route.abort(); return
        if self.fail_teacher and path.startswith('/api/intake/teacher'):
            await route.abort(); return
        if path == '/api/intake/booking':
            await route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'id': 'BK-V175-1'}))
        elif path == '/api/intake/teacher':
            await route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'id': 'TC-V175-1'}))
        elif path == '/api/reviews':
            await route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'items': [], 'summary': {'count': 0, 'avgStars': 0}}))
        elif path == '/api/records':
            await route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'records': []}))
        elif path == '/api/points':
            await route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'balance': 0, 'ledger': []}))
        elif path == '/api/chat/messages':
            await route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'messages': []}))
        elif path.startswith('/api/otp'):
            await route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'token': 'tok', 'phone': '01012345678'}))
        else:
            await route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True}))


async def mk(browser, *, init=None, api=None, width=390, height=844, mobile=True):
    ctx = await browser.new_context(viewport={'width': width, 'height': height}, device_scale_factor=2,
                                    is_mobile=mobile, has_touch=mobile, locale='ko-KR', timezone_id='Asia/Seoul')
    if init:
        await ctx.add_init_script(init)
    page = await ctx.new_page()
    errs = []
    page.on('pageerror', lambda e: errs.append(str(e)))
    api = api or Api()
    await page.route(API + '/**', api.handle)
    return ctx, page, errs, api


async def snap(page, name):
    os.makedirs(SHOTS, exist_ok=True)
    p = os.path.join(SHOTS, name)
    await page.screenshot(path=p)
    report['shots'].append(name)
    return p


BOOKINGS = [
    {'id': 'bk-next', 'serverId': '', 'status': 'confirmed', 'partnerId': 'A', 'planId': 'eval', 'dateIso': '2026-12-26', 'time': '10:30',
     'name': '임현수', 'phone': '01012345678', 'addr': '고양시 일산동구 중앙로 1080', 'memo': '', 'pay': '무료', 'amount': 0, 'paymentStatus': '', 'createdAt': '2026-12-20T01:00:00Z', 'updatedAt': '2026-12-21T01:00:00Z'},
    {'id': 'bk-req', 'serverId': '', 'status': 'requested', 'partnerId': 'A', 'planId': 'once', 'dateIso': '2026-12-30', 'time': '14:00',
     'name': '임현수', 'phone': '01012345678', 'addr': '고양시 일산동구 중앙로 1080', 'memo': '', 'pay': '토스페이먼츠', 'amount': 90000, 'paymentStatus': 'paid', 'createdAt': '2026-12-19T01:00:00Z', 'updatedAt': '2026-12-20T01:00:00Z'},
    {'id': 'bk-done', 'serverId': '', 'status': 'completed', 'partnerId': 'A', 'planId': 'eval', 'dateIso': '2026-12-10', 'time': '10:00',
     'name': '임현수', 'phone': '01012345678', 'addr': '고양시 일산동구 중앙로 1080', 'memo': '', 'pay': '무료', 'amount': 0, 'paymentStatus': '', 'createdAt': '2026-12-01T01:00:00Z', 'updatedAt': '2026-12-10T02:00:00Z'},
    {'id': 'bk-cancel', 'serverId': '', 'status': 'canceled', 'partnerId': 'A', 'planId': 'eval', 'dateIso': '2026-12-05', 'time': '11:00',
     'name': '임현수', 'phone': '01012345678', 'addr': '고양시 일산동구 중앙로 1080', 'memo': '', 'pay': '무료', 'amount': 0, 'paymentStatus': '', 'createdAt': '2026-12-01T01:00:00Z', 'updatedAt': '2026-12-03T02:00:00Z'},
]


# ---------------------------------------------------------------- ① 관리 탭 (로그인)
async def rt_manage_login(browser):
    extra = {'bookings': BOOKINGS, 'reservation': {'id': 'bk-next', 'status': 'confirmed', 'partnerId': 'A', 'planId': 'eval', 'dateIso': '2026-12-26', 'time': '10:30', 'name': '', 'phone': '', 'addr': '', 'memo': '', 'pay': ''}}
    ctx, page, errs, api = await mk(browser, init=state_init(extra=extra), api=Api())
    await page.goto(BASE + 'index.html?intro=0&gate=0#/records', wait_until='domcontentloaded'); await page.wait_for_timeout(1500)
    r0 = await page.evaluate("""() => {
      const act = document.querySelector('.tabbar .tab.is-active');
      const seg = document.getElementById('manageSeg');
      const sBtn = document.querySelector('#manageSeg [data-mseg="schedule"]');
      const lBtn = document.querySelector('#manageSeg [data-mseg="logs"]');
      return {
        tab: act ? act.dataset.tab : '', tabTxt: act ? act.innerText.trim() : '',
        title: (document.querySelector('#screen .topbar .ttl')||{}).innerText || '',
        seg: !!seg, sSel: sBtn ? sBtn.getAttribute('aria-selected') : null, lSel: lBtn ? lBtn.getAttribute('aria-selected') : null,
        segTxt: (document.getElementById('manageSeg')||{}).innerText || '',
        next: !!document.getElementById('manageNextCard'), nextTxt: (document.getElementById('manageNextCard')||{}).innerText || '',
        chg: document.querySelectorAll('#manageNextCard [data-mchg]').length,
        can: document.querySelectorAll('#manageNextCard [data-mcan]').length,
        upCards: document.querySelectorAll('#manageSchedule [data-manage-bk]').length,
        past: document.querySelectorAll('#managePast [data-manage-past]').length,
        pastTxt: (document.getElementById('managePast')||{}).innerText || '',
        logsPane: !!document.getElementById('manageLogsPane'), recSafety: !!document.getElementById('recSafetyNote'),
        hash: location.hash
      };
    }""")
    await snap(page, 'v175_manage_schedule.png')
    chk('v175① 관리 탭 진입 — 하단 탭 활성 "관리" · 제목 관리 · 상단 세그먼트(일정 | 기록) · 기본 일정 · 해시 #/records 유지',
        r0['tab'] == 'records' and r0['tabTxt'] == '관리' and r0['title'] == '관리' and r0['seg']
        and r0['sSel'] == 'true' and r0['lSel'] == 'false' and '일정' in r0['segTxt'] and '기록' in r0['segTxt']
        and r0['hash'] == '#/records' and not r0['logsPane'], r0)
    chk('v175② 일정 서브탭 — 다음 방문 카드(날짜·시간·선생님·상태) + 일정 변경·예약 취소 버튼 바로 노출 · 다가오는 방문 2건 · 지난 방문(완료·취소) 2건',
        r0['next'] and '12월 26일' in r0['nextTxt'] and '10:30' in r0['nextTxt'] and '예약 확정' in r0['nextTxt']
        and r0['chg'] >= 1 and r0['can'] >= 1 and '일정 변경' in r0['nextTxt'] and '예약 취소' in r0['nextTxt']
        and r0['upCards'] == 2 and r0['past'] == 2 and '방문 완료' in r0['pastTxt'] and '취소됨' in r0['pastTxt'], r0)

    # 일정 변경 → 시트 열림 → 닫기
    await page.evaluate("() => document.querySelector('#manageNextCard [data-mchg]').click()"); await page.wait_for_timeout(500)
    m1 = await page.evaluate("() => ({on: document.getElementById('sheetWrap').classList.contains('on'), title: document.getElementById('sheetTitle').innerText, body: document.getElementById('sheetBody').innerText.slice(0,200), chg: !!document.getElementById('mgChange'), can: !!document.getElementById('mgCancel')})")
    await page.locator('#sheetClose').click(); await page.wait_for_timeout(500)
    chk('v175③ 일정 변경 버튼 → 일정 변경·취소 시트 열림(일정 변경하기·예약 취소하기)',
        m1['on'] and '일정 변경·취소' in m1['title'] and m1['chg'] and m1['can'] and '선생님' in m1['body'], m1)
    # 예약 취소 → 취소 확인 시트 바로
    await page.evaluate("() => document.querySelector('#manageNextCard [data-mcan]').click()"); await page.wait_for_timeout(500)
    m2 = await page.evaluate("() => ({on: document.getElementById('sheetWrap').classList.contains('on'), title: document.getElementById('sheetTitle').innerText, yes: !!document.getElementById('mgCancelYes'), no: !!document.getElementById('mgCancelNo')})")
    await page.locator('#sheetClose').click(); await page.wait_for_timeout(500)
    chk('v175④ 예약 취소 버튼 → 취소 확인 시트 바로 열림(예약 유지·예약 취소하기)',
        m2['on'] and m2['title'] == '예약 취소' and m2['yes'] and m2['no'], m2)

    # 기록 세그먼트 전환
    await page.evaluate("() => document.querySelector('#manageSeg [data-mseg=\"logs\"]').click()"); await page.wait_for_timeout(800)
    r1 = await page.evaluate("""() => ({
      sSel: document.querySelector('#manageSeg [data-mseg="schedule"]').getAttribute('aria-selected'),
      lSel: document.querySelector('#manageSeg [data-mseg="logs"]').getAttribute('aria-selected'),
      logsPane: !!document.getElementById('manageLogsPane'), schedulePane: document.getElementById('manageSchedulePane'),
      safety: !!document.getElementById('recSafetyNote'), selfLog: !!document.getElementById('selfLogBox'), today: !!document.getElementById('todayBox'),
      metric: !!document.getElementById('metricSafetyNote'), state: (window.__ttokttok.state || {}).manageTab,
      others: ['recBody','selfLogBox','recordsServer','metricSafetyNote'].filter((id) => document.getElementById(id)).length
    })""")
    await snap(page, 'v175_manage_records.png')
    chk('v175⑤ 기록 세그먼트 — 기존 기록 내용 그대로(안전 안내·몸 상태 · 오늘의 운동 · 방문 일지 · 자가 측정) · 세그먼트 선택 상태 즉시',
        r1['sSel'] == 'false' and r1['lSel'] == 'true' and r1['logsPane'] and not r1['schedulePane']
        and r1['safety'] and r1['selfLog'] and r1['today'] and r1['metric'] and r1['state'] == 'logs' and r1['others'] >= 4, r1)
    chk('v175①~⑤ 흐름 에러 0', len(errs) == 0, errs[:3])
    await ctx.close()

    # 마이 예약 내역 → 관리·일정 / 재활 기록 보기 → 관리·기록
    ctx, page, errs, api = await mk(browser, init=state_init(extra=extra), api=Api())
    await page.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded'); await page.wait_for_timeout(1200)
    await page.evaluate("() => document.querySelector('#screen [data-act=\"bookings\"]').click()"); await page.wait_for_timeout(900)
    m3 = await page.evaluate("() => ({hash: location.hash, sSel: (document.querySelector('#manageSeg [data-mseg=\"schedule\"]')||{}).getAttribute && document.querySelector('#manageSeg [data-mseg=\"schedule\"]').getAttribute('aria-selected'), next: !!document.getElementById('manageNextCard')})")
    chk('v175⑥ 마이 예약 내역 클릭 → 관리 > 일정으로 연결',
        m3['hash'] == '#/records' and m3['sSel'] == 'true' and m3['next'], m3)
    await page.evaluate("() => document.querySelector('.tabbar [data-tab=\"my\"]').click()"); await page.wait_for_timeout(600)
    await page.evaluate("() => { const b = document.querySelector('#screen [data-act=\"records\"]'); if (b) b.click(); }"); await page.wait_for_timeout(900)
    m4 = await page.evaluate("() => ({hash: location.hash, lSel: document.querySelector('#manageSeg [data-mseg=\"logs\"]').getAttribute('aria-selected'), logs: !!document.getElementById('manageLogsPane')})")
    chk('v175⑦ 마이 재활 기록 보기 클릭 → 관리 > 기록으로 연결',
        m4['hash'] == '#/records' and m4['lSel'] == 'true' and m4['logs'], m4)
    # 탭바로 다시 관리 진입 → 기본은 일정
    await page.evaluate("() => document.querySelector('.tabbar [data-tab=\"home\"]').click()"); await page.wait_for_timeout(500)
    await page.evaluate("() => document.querySelector('.tabbar [data-tab=\"records\"]').click()"); await page.wait_for_timeout(800)
    m5 = await page.evaluate("() => ({sSel: document.querySelector('#manageSeg [data-mseg=\"schedule\"]').getAttribute('aria-selected'), next: !!document.getElementById('manageNextCard')})")
    chk('v175⑧ 탭바로 관리 재진입 → 기본 세그먼트 일정',
        m5['sSel'] == 'true' and m5['next'], m5)
    chk('v175⑥~⑧ 흐름 에러 0', len(errs) == 0, errs[:3])
    await ctx.close()

    # 홈 다음 방문 클릭 → 관리·일정
    ctx, page, errs, api = await mk(browser, init=state_init(extra=extra), api=Api())
    await page.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await page.wait_for_timeout(1300)
    h0 = await page.evaluate("() => ({has: !!document.querySelector('.next-card[data-act=\"manage\"]'), txt: (document.querySelector('.next-card')||{}).innerText || ''})")
    await page.evaluate("() => { const c = document.querySelector('.next-card[data-act=\"manage\"]'); if (c) c.click(); }"); await page.wait_for_timeout(900)
    h1 = await page.evaluate("() => ({hash: location.hash, sSel: (document.querySelector('#manageSeg [data-mseg=\"schedule\"]')||{getAttribute:()=>null}).getAttribute('aria-selected'), next: !!document.getElementById('manageNextCard')})")
    chk('v175⑨ 홈 다음 방문 카드 클릭 → 관리 > 일정으로 연결',
        h0['has'] and '다음 방문' in h0['txt'] and h1['hash'] == '#/records' and h1['sSel'] == 'true' and h1['next'], (h0, h1))
    chk('v175⑨ 흐름 에러 0', len(errs) == 0, errs[:3])
    await ctx.close()


# ---------------------------------------------------------------- ② 관리 탭 (게스트)
async def rt_manage_guest(browser):
    ctx, page, errs, api = await mk(browser, init=state_init(logged_in=False, agreed=False), api=Api())
    await page.goto(BASE + 'index.html?intro=0&gate=0#/records', wait_until='domcontentloaded'); await page.wait_for_timeout(1300)
    g0 = await page.evaluate("""() => ({
      sSel: (document.querySelector('#manageSeg [data-mseg="schedule"]')||{getAttribute:()=>null}).getAttribute('aria-selected'),
      lock: !!document.getElementById('manageGuestLock'), txt: (document.getElementById('manageGuestLock')||{}).innerText || '',
      find: !!document.querySelector('#manageGuestLock [data-act="find"]'), next: !!document.getElementById('manageNextCard'),
      body: document.getElementById('screen').innerText.slice(0, 300)
    })""")
    chk('v175⑩ 게스트 관리 > 일정 — "로그인하면 방문 일정을 한눈에 볼 수 있어요" + 로그인 + 선생님 찾기 · 예약·데모 일정 비노출',
        g0['sSel'] == 'true' and g0['lock'] and '로그인하면 방문 일정을 한눈에 볼 수 있어요' in g0['txt']
        and '로그인하기' in g0['txt'] and g0['find'] and not g0['next']
        and '보유 회차권' not in g0['body'] and '예약 확정' not in g0['body'], g0)
    await page.evaluate("() => document.querySelector('#manageSeg [data-mseg=\"logs\"]').click()"); await page.wait_for_timeout(800)
    g1 = await page.evaluate("() => ({lint: !!document.getElementById('guestRecordsLock'), lock: !!document.getElementById('manageGuestLock'), logs: !!document.getElementById('manageLogsPane')})")
    chk('v175⑪ 게스트 기록 세그먼트 — 로그인 잠금 카드 유지(기본값 비노출)',
        g1['logs'] and g1['lint'] and not g1['lock'], g1)
    await page.evaluate("() => document.querySelector('#manageSeg [data-mseg=\"schedule\"]').click()"); await page.wait_for_timeout(600)
    await page.evaluate("() => { const f = document.querySelector('#manageGuestLock [data-act=\"login\"]'); if (f) f.click(); }"); await page.wait_for_timeout(700)
    g2 = await page.evaluate("() => ({authOpen: !!document.querySelector('#authSheet.is-open')})")
    chk('v175⑫ 게스트 일정 카드 로그인 버튼 → 로그인 시트 열림', g2['authOpen'], g2)
    chk('v175⑩~⑫ 흐름 에러 0', len(errs) == 0, errs[:3])
    await ctx.close()


# ---------------------------------------------------------------- ③ 좌측 패널 즉시 강조
async def rt_stage_immediate(browser):
    ctx, page, errs, api = await mk(browser, init=state_init(logged_in=True), api=Api(), width=1440, height=900, mobile=False)
    await page.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await page.wait_for_timeout(1500)
    r = await page.evaluate("""async () => {
      const onNow = () => [...document.querySelectorAll('#stageSteps .stage__step.is-on')].map(e => e.dataset.step);
      const tab = document.querySelector('.tabbar [data-tab="find"]');
      tab.click();
      const rightAfterTab = onNow();               // 같은 틱에서 즉시 확인(해시 변경·render 기다리지 않음)
      const tabActiveAfter = (document.querySelector('.tabbar .tab.is-active')||{}).dataset?.tab;
      await new Promise(res => setTimeout(res, 600));
      const afterRender = onNow();
      const stepBtn = document.querySelector('#stageSteps [data-step="records"]');
      stepBtn.click();
      const rightAfterStep = onNow();
      await new Promise(res => setTimeout(res, 600));
      const afterStepRender = onNow();
      const tr = getComputedStyle(document.querySelector('#stageSteps .stage__step')).transitionDuration;
      const dl = document.querySelector('#stageSteps [data-step="records"]').innerText;
      return { rightAfterTab, tabActiveAfter, afterRender, rightAfterStep, afterStepRender, tr, dl, hash: location.hash, cur: document.querySelectorAll('#stageSteps .stage__step[aria-current]').length };
    }""")
    chk('v175⑬ 왼쪽 패널 강조 즉시 동기화 — 탭 클릭 직후(같은 틱) is-on=find · 탭바 활성 즉시 · 단계 타일 클릭 직후 is-on=records · transition 0s · 라벨 관리',
        r['rightAfterTab'] == ['find'] and r['tabActiveAfter'] == 'find' and r['afterRender'] == ['find']
        and r['rightAfterStep'] == ['records'] and r['afterStepRender'] == ['records']
        and r['tr'] in ('0s', '0s, 0s, 0s', '0s, 0s') and '관리' in r['dl'] and r['cur'] == 1, r)
    chk('v175⑬ 흐름 에러 0', len(errs) == 0, errs[:3])
    await ctx.close()


# ---------------------------------------------------------------- ④ 자가측정 중간 종료 + 무료평가 CTA 분기
async def rt_selfcheck_and_cta(browser):
    ctx, page, errs, api = await mk(browser, init=state_init(logged_in=True), api=Api())
    await page.goto(BASE + 'index.html?intro=0&gate=0#/records', wait_until='domcontentloaded'); await page.wait_for_timeout(1300)
    # 기록 세그먼트로
    await page.evaluate("() => document.querySelector('#manageSeg [data-mseg=\"logs\"]').click()"); await page.wait_for_timeout(800)
    # 낙상 위험 체크 중간 종료
    await page.evaluate("() => document.querySelector('#screen [data-act=\"fall\"]').click()"); await page.wait_for_timeout(500)
    for _ in range(2):
        await page.evaluate("() => { const o = document.querySelector('#sheetBody [data-opt=\"0\"]'); if (o) o.click(); }"); await page.wait_for_timeout(250)
    mid_title = await page.evaluate("() => document.getElementById('sheetBody').innerText.slice(0, 30)")
    await page.locator('#sheetClose').click(); await page.wait_for_timeout(600)
    s1 = await page.evaluate("() => ({st: JSON.parse(localStorage.getItem('ttokttok_v3_state_v1')).tools || {}, on: document.getElementById('sheetWrap').classList.contains('on')})")
    chk('v175⑭ 낙상 위험 체크 중간 종료(X) — 미완료 상태가 완료 기록으로 저장되지 않음',
        ('3 / 5' in mid_title) and not s1['on'] and not s1['st'].get('fall') and not (s1['st'].get('history') or []), (mid_title, s1))
    # 낙상 체크 완료 → 무료 평가 CTA → 심사 중이라 상담 화면 분기
    await page.evaluate("() => document.querySelector('#screen [data-act=\"fall\"]').click()"); await page.wait_for_timeout(400)
    for _ in range(5):
        await page.evaluate("() => { const o = document.querySelector('#sheetBody [data-opt=\"0\"]'); if (o) o.click(); }"); await page.wait_for_timeout(220)
    done_title = await page.evaluate("() => document.getElementById('sheetTitle').innerText")
    await page.evaluate("() => document.getElementById('fallBook').click()"); await page.wait_for_timeout(1000)
    c1 = await page.evaluate("() => ({hash: location.hash, screen: (document.querySelector('.screen')||{}).dataset?.screen, toast: document.getElementById('toast').innerText, blocked: !!document.querySelector('#screen .blocked'), bookScreen: location.hash.indexOf('booking') >= 0})")
    chk('v175⑮ 낙상 체크 완료 → 무료 평가 CTA: 심사 중(예약 불가) 선생님 배정 없이 상담으로 분기',
        '결과' in done_title and c1['hash'].startswith('#/consult') and not c1['bookScreen'], c1)
    # 홈 40분 무료 평가 CTA
    await page.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await page.wait_for_timeout(1200)
    h0 = await page.evaluate("() => ({cta: (document.querySelector('.hero-card')||{}).dataset?.act || '', ctab: (document.querySelector('.hero-card')||{}).innerText || ''})")
    await page.evaluate("() => document.querySelector('.hero-card').click()"); await page.wait_for_timeout(900)
    h1 = await page.evaluate("() => ({hash: location.hash, toast: document.getElementById('toast').innerText})")
    chk('v175⑯ 홈 히어로 무료 평가 CTA — 심사 중 상태에서는 상담으로 분기(예약 화면 진입 0)',
        h0['cta'] == 'consult' and h1['hash'].startswith('#/consult'), (h0, h1))
    # 예약 화면 직행 → 차단 안내
    await page.goto(BASE + 'index.html?intro=0&gate=0#/booking', wait_until='domcontentloaded'); await page.wait_for_timeout(1100)
    b0 = await page.evaluate("() => ({txt: document.getElementById('screen').innerText.slice(0, 160), hash: location.hash})")
    chk('v175⑰ 예약 화면 직행 — 심사 중 선생님 예약 차단 안내(상담 문의하기·선생님 찾기로 돌아가기)',
        '프로필 심사 중' in b0['txt'] and '상담 문의하기' in b0['txt'], b0)
    # 좌측 패널 예약 단계 → 상담 분기
    chk('v175⑭~⑰ 흐름 에러 0', len(errs) == 0, errs[:3])
    await ctx.close()

    # 의자 일어나기 중간 종료 → 30초 지나도 저장 안 됨
    ctx, page, errs, api = await mk(browser, init=state_init(logged_in=True), api=Api())
    await page.goto(BASE + 'index.html?intro=0&gate=0#/records', wait_until='domcontentloaded'); await page.wait_for_timeout(1200)
    await page.evaluate("() => document.querySelector('#manageSeg [data-mseg=\"logs\"]').click()"); await page.wait_for_timeout(700)
    await page.evaluate("() => document.querySelector('#screen [data-act=\"chair\"]').click()"); await page.wait_for_timeout(500)
    await page.locator('#chairBtn').click(); await page.wait_for_timeout(3000)
    await page.locator('#sheetClose').click(); await page.wait_for_timeout(600)
    c2 = await page.evaluate("() => ({st: JSON.parse(localStorage.getItem('ttokttok_v3_state_v1')).tools || {}, on: document.getElementById('sheetWrap').classList.contains('on')})")
    await page.wait_for_timeout(29000)
    c3 = await page.evaluate("() => (JSON.parse(localStorage.getItem('ttokttok_v3_state_v1')).tools || {})")
    await page.evaluate("() => document.querySelector('#screen [data-act=\"chair\"]').click()"); await page.wait_for_timeout(400)
    c4 = await page.evaluate("() => ({time: document.getElementById('chairTime').innerText, count: document.getElementById('chairCount').innerText, btn: document.getElementById('chairBtn').innerText})")
    chk('v175⑱ 의자 일어나기 중간 종료(X) → 30초 경과 후에도 완료 기록 저장 0 · 다시 열면 처음 상태(준비·0회)',
        not c2['on'] and not c2['st'].get('chair') and not (c2['st'].get('history') or [])
        and not c3.get('chair') and not (c3.get('history') or [])
        and '준비' in c4['time'] and c4['count'] == '0' and '시작' in c4['btn'], (c2, c3, c4))
    chk('v175⑱ 흐름 에러 0', len(errs) == 0, errs[:3])
    await ctx.close()


# ---------------------------------------------------------------- ⑤ 동의 철회 회귀
async def rt_consent_withdraw(browser):
    ctx, page, errs, api = await mk(browser, init=state_init(logged_in=True, agreed=True), api=Api())
    await page.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded'); await page.wait_for_timeout(1100)
    await page.evaluate("() => document.querySelector('#screen [data-act=\"consent\"]').click()"); await page.wait_for_timeout(500)
    await page.evaluate("() => { for (const k of ['privacy','photo']) { const c = document.querySelector('#sheetBody [data-consent-key=\"' + k + '\"]'); if (c) c.checked = false; } }")
    await page.locator('#consentSave').click(); await page.wait_for_timeout(600)
    c1 = await page.evaluate("() => { const s = JSON.parse(localStorage.getItem('ttokttok_v3_state_v1')); return {agreed: s.consentSheet && s.consentSheet.agreed, withdrawn: s.consentSheet && s.consentSheet.withdrawn, toast: document.getElementById('toast').innerText}; }")
    chk('v175⑲ 동의 철회 회귀 — 필수(개인정보)·선택(사진) 해제 저장 → agreed false·withdrawn true·토스트',
        c1['agreed'] and c1['agreed'].get('privacy') is False and c1['agreed'].get('photo') is False
        and c1['withdrawn'] is True and '철회해 저장했어요' in c1['toast'], c1)
    chk('v175⑲ 흐름 에러 0', len(errs) == 0, errs[:3])
    await ctx.close()


# ---------------------------------------------------------------- ⑥ ops
async def rt_ops(browser):
    # 1) #screen=partner 직행 → 게스트 · 돌아가기 → 게이트(데모 계정 비노출)
    ctx = await browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
    page = await ctx.new_page(); errs = []
    page.on('pageerror', lambda e: errs.append(str(e)))
    api = Api(); await page.route(API + '/**', api.handle)
    await page.goto(BASE + 'ops.html#screen=partner', wait_until='domcontentloaded'); await page.wait_for_timeout(1800)
    o0 = await page.evaluate("() => ({screen: (document.querySelector('.screen.is-active')||{}).id || '', role: (window.__ttokttokRole||{}).role || '', header: (document.getElementById('headerUserLine')||{}).textContent || '', guestChip: document.body.innerText.indexOf('미가입 둘러보기') >= 0, signup: localStorage.getItem('ttokttok_signup_v1')})")
    chk('v175⑳ ops #screen=partner 직행(가입 없음) — 고객 데모 계정이 아니라 게스트로 지원서 열림',
        o0['screen'] == 'screen-partner' and o0['role'] == 'guest' and o0['guestChip'] and not o0['signup'], o0)
    await page.locator('[data-partner-back]').click(); await page.wait_for_timeout(1000)
    o1 = await page.evaluate("() => ({gate: document.getElementById('entryGate').classList.contains('is-open'), screen: (document.querySelector('.screen.is-active')||{}).id || '', role: (window.__ttokttokRole||{}).role || '', txt: document.body.innerText.replace(/\\n+/g, ' | ').slice(0, 500)})")
    await snap(page, 'v175_ops_partner_back.png')
    chk('v175㉑ 지원서 돌아가기 → 게이트 복귀 · 데모 계정(현수·8회권 5회·박서준·이용내역 3회) 노출 0 · 마이 화면 아님',
        o1['gate'] and o1['screen'] == 'screen-home' and o1['role'] == 'guest'
        and '8회권' not in o1['txt'] and '보유 회차권' not in o1['txt'] and '박서준' not in o1['txt'] and '이용내역' not in o1['txt'], o1)
    await ctx.close()

    # 2) 게이트 → 선생님 지원 → 돌아가기 → 게이트 (v174 회귀)
    ctx = await browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
    page = await ctx.new_page(); errs2 = []
    page.on('pageerror', lambda e: errs2.append(str(e)))
    await page.route(API + '/**', Api().handle)
    await page.goto(BASE + 'ops.html', wait_until='domcontentloaded'); await page.wait_for_timeout(1700)
    await page.locator('#gateTeacherLink').click(); await page.wait_for_timeout(800)
    p1 = await page.evaluate("() => ({screen: (document.querySelector('.screen.is-active')||{}).id || '', role: (window.__ttokttokRole||{}).role || ''})")
    await page.locator('[data-partner-back]').click(); await page.wait_for_timeout(900)
    p2 = await page.evaluate("() => ({gate: document.getElementById('entryGate').classList.contains('is-open'), role: (window.__ttokttokRole||{}).role || ''})")
    chk('v175㉒ 게이트 → 선생님 지원 → 돌아가기 → 게이트 복귀(게스트 유지) · 데모 계정 비노출',
        p1['screen'] == 'screen-partner' and p1['role'] == 'guest' and p2['gate'] and p2['role'] == 'guest', (p1, p2))
    chk('v175⑳~㉒ 흐름 에러 0', len(errs + errs2) == 0, (errs + errs2)[:3])
    await ctx.close()

    # 3) 선생님 로그인 탈출 + 게이트 CTA → 상담 시트 가시성
    ctx = await browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
    page = await ctx.new_page(); errs3 = []
    page.on('pageerror', lambda e: errs3.append(str(e)))
    await page.route(API + '/**', Api().handle)
    await page.goto(BASE + 'ops.html', wait_until='domcontentloaded'); await page.wait_for_timeout(1800)
    await page.locator('#gateTeacherLogin144').click(); await page.wait_for_timeout(700)
    t1 = await page.evaluate("() => ({open: !!document.querySelector('#gateSheet.is-open'), close: (document.getElementById('gateSheetCloseText')||{}).offsetParent !== null, exit: (document.getElementById('gateExitRow174')||{}).offsetParent !== null, link: !!document.querySelector('#gateExitRow174 a[href=\"index.html\"]')})")
    await page.locator('#gateSheetCloseText').click(); await page.wait_for_timeout(600)
    t2 = await page.evaluate("() => ({open: !!document.querySelector('#gateSheet.is-open'), gate: document.getElementById('entryGate').classList.contains('is-open')})")
    chk('v175㉓ ops 선생님 로그인 시트 — 닫기·이전 화면 복귀·고객 앱 링크 보임 · 닫으면 게이트로 복귀(갇힘 없음)',
        t1['open'] and t1['close'] and t1['exit'] and t1['link'] and not t2['open'] and t2['gate'], (t1, t2))
    # 게이트 CTA(예약 닫힘 상태) → 상담 시트가 게이트 위로 보여야
    cta = await page.evaluate("() => ({txt: (document.getElementById('gateCta')||{}).innerText || '', gateOpen: document.getElementById('entryGate').classList.contains('is-open')})")
    await page.locator('#gateCta').click(); await page.wait_for_timeout(900)
    t3 = await page.evaluate("""() => {
      const el = document.elementFromPoint(195, 640);
      const sh = document.getElementById('consult155Sheet');
      const inside = !!(el && sh && sh.contains(el));
      return { gateOpen: document.getElementById('entryGate').classList.contains('is-open'), sheetOpen: !!(sh && sh.classList.contains('is-open')),
        z: sh ? getComputedStyle(sh).zIndex : '', inside, elTag: el ? el.tagName + '.' + String(el.className).slice(0, 60) : '', txt: (sh||{}).innerText ? document.getElementById('consult155Sheet').innerText.slice(0, 80) : '' };
    }""")
    await snap(page, 'v175_ops_gate_cta_consult.png')
    chk('v175㉔ 게이트 CTA(예약 닫힘) → 상담 시트가 게이트 위에 가시(elementFromPoint(195,640)가 consult155Sheet 내부) · 게이트 닫힘 · z-index 340',
        cta['txt'] == '상담 신청 · 오픈 알림 받기' and t3['sheetOpen'] and not t3['gateOpen'] and t3['inside'] and t3['z'] == '340', (cta, t3))
    chk('v175㉓~㉔ 흐름 에러 0', len(errs3) == 0, errs3[:3])
    await ctx.close()

    # 4) 지원서 서류 토글 + 서버 실패 고지 + 서버 성공 문구
    async def fill_wizard(page):
        await page.fill('#pName', '홍길동')
        await page.fill('#pPhone', '01012345678')
        await page.evaluate("() => document.querySelector('[data-pnext=\"1\"]').click()"); await page.wait_for_timeout(350)
        await page.evaluate("() => document.querySelector('#pProvinces [data-pprov]').click()"); await page.wait_for_timeout(300)
        await page.evaluate("() => { const d = document.querySelector('#pDistricts [data-pdistrict]'); if (d) d.click(); }"); await page.wait_for_timeout(250)
        await page.evaluate("() => document.querySelector('#pDays [data-day]').click()"); await page.wait_for_timeout(200)
        await page.evaluate("() => document.querySelector('[data-pnext=\"2\"]').click()"); await page.wait_for_timeout(350)
        await page.evaluate("() => document.querySelector('#pLicense [data-license]').click()"); await page.wait_for_timeout(150)
        await page.fill('#pLicenseNo', '11-2019-004821')
        await page.evaluate("() => document.querySelector('#pYears95 [data-pyrs]').click()"); await page.wait_for_timeout(150)
        await page.evaluate("() => document.querySelector('#pFields [data-field]').click()"); await page.wait_for_timeout(150)
        await page.evaluate("() => document.querySelector('[data-pnext=\"3\"]').click()"); await page.wait_for_timeout(400)

    ctx = await browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
    page = await ctx.new_page(); errs4 = []
    page.on('pageerror', lambda e: errs4.append(str(e)))
    api4 = Api(fail_teacher=True); await page.route(API + '/**', api4.handle)
    await page.goto(BASE + 'ops.html#screen=partner', wait_until='domcontentloaded'); await page.wait_for_timeout(1800)
    await fill_wizard(page)
    # 서류 토글
    doc_state = []
    for i in range(4):
        await page.evaluate(f"() => document.querySelectorAll('#pDocs .doc-row')[{i}].click()"); await page.wait_for_timeout(260)
        doc_state.append(await page.evaluate("() => [...document.querySelectorAll('#pDocs .doc-row')].map(b => [b.classList.contains('is-on'), b.getAttribute('aria-pressed')].join(':'))"))
    await page.wait_for_timeout(700)
    doc_stable = await page.evaluate("() => [...document.querySelectorAll('#pDocs .doc-row')].map(b => [b.classList.contains('is-on'), b.getAttribute('aria-pressed')].join(':'))")
    # 4개 모두 켜진 뒤 하나 끄기/켜기
    await page.evaluate("() => document.querySelectorAll('#pDocs .doc-row')[1].click()"); await page.wait_for_timeout(300)
    d_off = await page.evaluate("() => document.querySelectorAll('#pDocs .doc-row')[1].classList.contains('is-on')")
    await page.evaluate("() => document.querySelectorAll('#pDocs .doc-row')[1].click()"); await page.wait_for_timeout(300)
    d_on = await page.evaluate("() => document.querySelectorAll('#pDocs .doc-row')[1].classList.contains('is-on')")
    chk('v175㉕ 지원서 서류 4종 — 누른 항목만 켜지고 스스로 풀리지 않음 · aria-pressed 동기화 · 한 번 더 누르면 정확히 꺼짐/켜짐',
        all(x == 'true:true' for x in doc_stable) and doc_state[0][0].startswith('true') and doc_state[0][1].startswith('false:false')
        and d_off is False and d_on is True, (doc_state, doc_stable, d_off, d_on))
    # 제출 (서버 실패)
    await page.evaluate("() => { const c = document.getElementById('pAgree'); if (c) c.checked = true; }")
    await page.evaluate("() => document.getElementById('pSubmit').click()"); await page.wait_for_timeout(1600)
    f1 = await page.evaluate("() => ({title: document.getElementById('partnerDoneTitle').innerText, desc: document.getElementById('partnerDoneDesc').innerText, toast: document.getElementById('toast').innerText, fail: !!document.getElementById('partnerIntakeFail175'), failTxt: (document.getElementById('partnerIntakeFail175')||{}).innerText || '', sv: (document.getElementById('partnerServerVal')||{}).innerText || '', done: !document.getElementById('partnerDone').hidden})")
    await snap(page, 'v175_ops_apply_server_fail.png')
    chk('v175㉖ 지원서 제출·서버 실패 — 완료 화면 제목 "아직 서버에 접수되지 않았어요" · "이 기기에만 저장됐어요" · 토스트 · 미전송 안내 박스',
        f1['done'] and '아직 서버에 접수되지 않았어요' in f1['title'] and '아직 서버에 접수되지 않고' in f1['desc']
        and '이 기기에만 저장됐어요' in f1['desc'] and '아직 서버에 접수되지 않고 이 기기에만 저장됐어요' in f1['toast']
        and f1['fail'] and '문자' in f1['failTxt'] and '미전송' in f1['sv'], f1)
    chk('v175㉕~㉖ 흐름 에러 0', len(errs4) == 0, errs4[:3])
    await ctx.close()

    # 5) 서버 성공 시 문구
    ctx = await browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
    page = await ctx.new_page(); errs5 = []
    page.on('pageerror', lambda e: errs5.append(str(e)))
    api5 = Api(); await page.route(API + '/**', api5.handle)
    await page.goto(BASE + 'ops.html#screen=partner', wait_until='domcontentloaded'); await page.wait_for_timeout(1800)
    await fill_wizard(page)
    for i in range(4):
        await page.evaluate(f"() => document.querySelectorAll('#pDocs .doc-row')[{i}].click()"); await page.wait_for_timeout(160)
    await page.evaluate("() => { const c = document.getElementById('pAgree'); if (c) c.checked = true; }")
    await page.evaluate("() => document.getElementById('pSubmit').click()"); await page.wait_for_timeout(1500)
    f2 = await page.evaluate("() => ({title: document.getElementById('partnerDoneTitle').innerText, desc: document.getElementById('partnerDoneDesc').innerText, toast: document.getElementById('toast').innerText, sv: (document.getElementById('partnerServerVal')||{}).innerText || '', fail: !!document.getElementById('partnerIntakeFail175')})")
    sent = [c for c in api5.calls if c['path'].endswith('intake/teacher')]
    chk('v175㉗ 지원서 제출·서버 성공 — 제목 "심사 접수 완료" · 서버 접수 완료 id 표시 · 토스트 서버 접수 · 실패 박스 0 · POST /api/intake/teacher 1회',
        '심사 접수 완료' == f2['title'] and '접수 완료' in f2['sv'] and 'TC-V175-1' in f2['sv'] and '서버에 접수됐어요' in f2['toast'] and not f2['fail']
        and len(sent) == 1 and 'name' in (sent[0]['body'] or {}), (f2, sent))
    chk('v175㉗ 흐름 에러 0', len(errs5) == 0, errs5[:3])
    await ctx.close()

    # 6) 오픈 알림 서버 전송(성공) + 실패 고지 (ops 지역 시트)
    async def region_notify_page(fail=False):
        c = await browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
        pg = await c.new_page(); e = []
        pg.on('pageerror', lambda x: e.append(str(x)))
        ap = Api(fail_intake=fail); await pg.route(API + '/**', ap.handle)
        await pg.goto(BASE + 'ops.html', wait_until='domcontentloaded'); await pg.wait_for_timeout(1700)
        await pg.evaluate("() => document.querySelector('#gateRegionBtn').click()"); await pg.wait_for_timeout(600)
        await pg.evaluate("""() => {
          const s = document.getElementById('regionProvince');
          const opt = [...s.options].find((o) => o.value && o.value !== '경기') || s.options[1];
          s.value = opt.value; s.dispatchEvent(new Event('change', { bubbles: true }));
        }"""); await pg.wait_for_timeout(400)
        await pg.evaluate("""() => {
          const d = document.getElementById('regionDistrict');
          const o = [...d.options].find((x) => x.value) || d.options[0];
          d.value = o.value; d.dispatchEvent(new Event('change', { bubbles: true }));
        }"""); await pg.wait_for_timeout(500)
        has = await pg.evaluate("() => ({phone: !!document.getElementById('regionPhone149'), notify: !!document.getElementById('regionNotify')})")
        if has['phone']:
            await pg.fill('#regionPhone149', '01055556677')
        await pg.evaluate("() => { const b = document.getElementById('regionNotify'); if (b) b.click(); }"); await pg.wait_for_timeout(900)
        out = await pg.evaluate("() => ({toast: document.getElementById('toast').innerText, txt: (document.getElementById('regionResult')||{}).innerText || ''})")
        return c, pg, ap, e, has, out

    c, pg, ap, e, has, out = await region_notify_page(False)
    sent = [x for x in ap.calls if x['path'].endswith('intake/booking') and (x['body'] or {}).get('source') == 'region-notice']
    chk('v175㉘ ops 오픈 알림 — 서버로 POST(/api/intake/booking · source region-notice) · 성공 토스트',
        has['notify'] and has['phone'] and len(sent) == 1 and '오픈 알림을 신청했어요' in out['toast'] and len(e) == 0, (has, out, sent))
    await c.close()
    c, pg, ap, e, has, out = await region_notify_page(True)
    chk('v175㉙ ops 오픈 알림·서버 실패 — "아직 서버에 접수되지 않고 이 기기에만 저장됐어요" 고지',
        '아직 서버에 접수되지 않고 이 기기에만 저장됐어요' in out['toast'] and len(e) == 0, (has, out))
    await c.close()


# ---------------------------------------------------------------- main
async def main():
    print('== static', flush=True)
    static_checks()
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT), '--bind', '127.0.0.1'], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(0.9)
    try:
        async with async_playwright() as pw:
            browser = await pw.chromium.launch(args=['--no-sandbox'])
            print('== 관리(로그인)', flush=True); await rt_manage_login(browser)
            print('== 관리(게스트)', flush=True); await rt_manage_guest(browser)
            print('== 좌측 패널 즉시 강조', flush=True); await rt_stage_immediate(browser)
            print('== 자가측정 중간 종료·CTA 분기', flush=True); await rt_selfcheck_and_cta(browser)
            print('== 동의 철회 회귀', flush=True); await rt_consent_withdraw(browser)
            print('== ops', flush=True); await rt_ops(browser)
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
    with open(os.path.join(QA, '_v3_verify_report_v175.json'), 'w', encoding='utf-8') as f:
        json.dump({'checks': report['checks'], 'ok': ok, 'total': n, 'shots': report['shots']}, f, ensure_ascii=False, indent=1)
    sys.exit(0 if not failed else 1)


if __name__ == '__main__':
    asyncio.run(main())
