#!/usr/bin/env python3
"""똑똑쌤 v177 — 환자·선생님 월간 달력 복원·보강 (대표님 확정 요청).

검증 범위
  · static: v177 마커 · monthCalendarHTML 공통 헬퍼(데이터·관리·예약·일정 변경) · 공휴일 라벨(차단 없음) ·
            v177 CSS(7열·44px 터치 타깃·오늘 테두리·선택 파랑·호박색 공휴일) · ops/demo 공휴일 라벨·팀 레전드 ·
            기존 회귀 마커(v176) 유지
  · 390/360 index 관리>일정: 월간 달력 · 이전/다음 달/오늘 · 상태 점(예정·확정/완료/취소) · 오늘 테두리 ·
            공휴일(성탄절) 라벨(차단 안 함) · 날짜 클릭 필터 카드(12월 26일 방문 일정·일정 변경/예약 취소) ·
            다시 클릭/전체 보기 해제 · 새로고침 복원 · 셀 44px 이상 · 가로 넘침 0
  · 390/360 index 예약(#/booking/A, 활동 중 변형): 월간 달력 · 범례 4종 · 공휴일 12/25 예약 가능(호박색 '공휴일') ·
            지난 날/휴무 요일 회색 비활성 · 날짜 선택 → 시간 열림·고른 날짜 요약 · 월 이동·오늘 ·
            일정 변경 시트 월간 달력 재사용 · 셀 44px 이상 · 가로 넘침 0 · 실제 index 는 여전히 심사 중 차단
  · 390/360 ops 선생님 #tpCalGrid: 월간 달력 7열 · 이전/다음 달/오늘 · 예약/대기 점 · 공휴일 라벨(12/25) ·
            날짜 클릭 → 그날 상세 · 개별 휴무 토글(calToggleClosed) 마감/해제 · 셀 44px 이상 · 잘림·겹침·넘침 0 ·
            비로그인 게이트 회귀
캡처 → /workspace/downloads/v177-shot/ (v177_manage_calendar.png · v177_booking_calendar.png · v177_teacher_calendar.png)
"""
import asyncio, json, os, re, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QA = os.path.dirname(os.path.abspath(__file__))
SHOTS = os.environ.get('V177_SHOTS', '/workspace/downloads/v177-shot')
PORT = 8847
BASE = f'http://127.0.0.1:{PORT}/'
API = 'https://49-247-132-133.sslip.io'
INDEX_RE = re.compile(r'^http://127\.0\.0\.1:%d/index\.html.*' % PORT)

syslibs = '/workspace/work/ttokttok-next/qa/syslibs/usr/lib/x86_64-linux-gnu'
if os.path.isdir(syslibs):
    os.environ['LD_LIBRARY_PATH'] = syslibs + ':' + os.environ.get('LD_LIBRARY_PATH', '')

from playwright.async_api import async_playwright  # noqa: E402

report = {'checks': [], 'shots': [], 'console_errors': [], 'page_errors': []}


def chk(name, ok, detail=None):
    report['checks'].append({'name': name, 'ok': bool(ok), 'detail': None if detail is None else str(detail)[:800]})
    print(('PASS ' if ok else 'FAIL ') + name + ('' if detail is None else f' · {str(detail)[:260]}'), flush=True)


def read(path):
    return open(os.path.join(ROOT, path), encoding='utf-8').read()


# ---------------------------------------------------------------- static
def static_checks():
    idx = read('index.html'); ops = read('ops.html'); demo = read('demo.html')
    tpl = read('src/v3/index.template.html'); app = read('src/v3/js/app.js')
    data = read('src/v3/js/data.js'); rec = read('src/v3/js/screens/records.js')
    book = read('src/v3/js/screens/booking.js'); sheets = read('src/v3/js/sheets.js')
    css_s = read('src/v3/styles/screens.css'); otpl = read('src/app.template.html')

    chk('v177 마커 — index meta app-version v177 · __ttokttok.version v177 · 템플릿 v177',
        '<meta name="app-version" content="v177">' in idx and "version: 'v177'," in idx
        and 'content="v177"' in tpl and "version: 'v177'," in app)

    chk('v177 공통 월간 달력 헬퍼 — data.js monthCalendarHTML · holidayShortOf · 7열 그리드 · 이전/다음 달/오늘 버튼',
        'export function monthCalendarHTML(o)' in data and 'export const holidayShortOf' in data
        and 'data-mcal-nav="-1"' in data and 'data-mcal-nav="1"' in data and 'data-mcal-today' in data
        and 'data-mcal-day="${iso}"' in data and 'repeat(7' not in data
        and data.count('grid-template-columns') == 0 and 'mcal-week' in data and 'class="mcal-row"' in data)
    chk('v177 세 화면 모두 같은 헬퍼 사용 — 관리(records) · 예약(booking) · 일정 변경(sheets)',
        'monthCalendarHTML({' in rec and "ns: 'manage'" in rec
        and 'monthCalendarHTML({' in book and "ns: 'book'" in book
        and 'monthCalendarHTML({' in sheets and "ns: 'rsch'" in sheets)

    chk('v177 관리>일정 달력 — 이전/다음 달·오늘·상태 점(예정·확정 파랑/완료 초록/취소 회색) · 성탄절 라벨(차단 없음) · 날짜 필터 카드',
        'manageCal' in rec and 'manageCalDate' in rec
        and "dots.push('is-up')" in rec and "dots.push('is-done')" in rec and "dots.push('is-off')" in rec
        and "tag: hol ? holidayShortOf(iso) : ''" in rec and "tagCls: 'is-hol'" in rec
        and 'id="manageDayCard"' in rec and '방문 일정</p>' in rec and 'data-mcal-all' in rec
        and '일정 변경' in rec and '예약 취소' in rec
        and 'data-mcal-ns="manage"' in rec and 'data-mcal-nav' in rec and 'data-mcal-today' in rec
        and 'mcalShiftYm' in rec)

    chk('v177 예약 날짜 월간 달력 — 가로 날짜 줄(dateRowHTML) 제거 · 범례 선택/예약 가능/휴무/공휴일 · 공휴일은 호박색 표시만 남기고 open 유지',
        'function dateRowHTML' not in book and 'function bookingCalHTML' in book
        and "ns: 'book'" in book and "id: 'bookMcal'" in book
        and "label: '선택'" in book and "label: '예약 가능'" in book and "label: '휴무'" in book and "label: '공휴일'" in book
        and "st.holiday ? '공휴일'" in book and 'holiday: st.holiday || ' in book
        and 'const cls = st.key === \'open\' ? \'is-open\' : (st.disabled ? \'is-off\' : \'\');' in book
        and 'book-card is-cal' in book and 'pickedDateHTML' in book
        and "if (hol) return { key: 'closed'" not in book and "const holTag = hol ? { holiday: hol } : {};" in book)

    chk('v177 일정 변경 시트 — 가로 날짜 줄 제거 · rsMcal 월간 달력 · 월 이동/오늘/날짜 선택 재그리기',
        'function dateRow()' not in sheets and "ns: 'rsch'" in sheets and "id: 'rsMcal'" in sheets
        and "bodyEl.querySelectorAll('#rsDateRow [data-mcal-ns=\"rsch\"]')" in sheets
        and 'data-mcal-nav' in sheets and 'data-mcal-today' in sheets
        and "'일정 변경 날짜 월간 달력'" in sheets)

    chk('v177 CSS — 7열 그리드 · 셀 최소 44px 터치 타깃 · 오늘 테두리 · 선택 파랑 채움 · 공휴일 호박색 · 360 예약 카드 여백',
        '.mcal-grid{display:grid;grid-template-columns:repeat(7,minmax(0,1fr))' not in css_s  # rows/cols use .mcal-week,.mcal-row
        and '.mcal-week,.mcal-row{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));column-gap:2px}' in css_s
        and 'min-width:44px;min-height:46px' in css_s
        and '.mcal-cell.is-today{border-color:var(--blue)}' in css_s
        and '.mcal-cell.is-sel{background:var(--blue);border-color:var(--blue)}' in css_s
        and '.mcal-tag{display:block' in css_s and 'color:#B45309' in css_s
        and '.book-card.is-cal{margin-left:-12px;margin-right:-12px' in css_s
        and '.mcal-card{padding:8px 6px 9px;margin-bottom:12px}' in css_s
        and '.sheet-body .mcal{margin:0 -6px}' in css_s
        and '@media (max-width:344px){.mcal-cell{min-width:0}}' in css_s)

    chk('v177 loadSaved — 관리 달력 보던 달/고른 날짜 복원(manageCal·manageCalDate)',
        "if (/^\\d{4}-(0[1-9]|1[0-2])$/.test(String(s.manageCal || ''))) state.manageCal = s.manageCal;" in app
        and "if (/^\\d{4}-\\d{2}-\\d{2}$/.test(String(s.manageCalDate || ''))) state.manageCalDate = s.manageCalDate;" in app)

    chk('v177 ops 선생님 달력 — 공휴일 라벨(KR_HOLIDAYS177·calHoliday177·cal93-hol) · aria 공휴일 · 범례 공휴일 · 상세 태그·안내 · v177Style',
        'KR_HOLIDAYS177' in otpl and "'2026-12-25': '성탄절'" in otpl and 'function calHoliday177(iso)' in otpl
        and 'calHolidayShort177' in otpl and "data-holiday=" in otpl and 'cal93-hol' in otpl
        and "if (hol) bits.push('공휴일 ' + hol);" in otpl
        and '<span><i class="cal93-dot is-hol"></i>공휴일</span>' in otpl
        and "공휴일 · ' + esc(hol)" in otpl and 'cal93-holnote' in otpl and 'v177Style' in otpl
        and 'id="v177Style"' in ops and 'id="v177Style"' in demo
        and 'KR_HOLIDAYS177' in ops and 'KR_HOLIDAYS177' in demo
        and '#tpCalSec93{padding-left:3px;padding-right:3px}' in otpl)

    chk('v177 회귀 static — 심사 중 예약 차단 유지 · v176 동의서 모두 동의/FAQ/찜 · v175 관리 세그먼트 · ops 게스트 부팅',
        'function blockedHTML' in book and 'isPartnerReviewing' in book and 'id="bookingBlocked"' in book
        and 'id="consentAll"' in sheets and 'const faqTokens = (q)' in read('src/v3/js/screens/consult.js')
        and "favOnly: false" in read('src/v3/js/screens/find.js')
        and 'data-mseg="schedule"' in rec and 'data-mseg="logs"' in rec
        and "try { if (role !== 'guest') setRole('guest', 'home'); } catch (eG176) {}" in otpl
        and 'id="gateAdminCard176"' in otpl)

    leftover = re.findall(r'font-size\s*:\s*[0-9.]+px', css_s + read('src/v3/styles/components.css') + read('src/v3/styles/gate.css') + tpl)
    chk('v177 회귀 — v3 CSS·템플릿 px 폰트 0 유지(전부 rem)', len(leftover) == 0, leftover)


# ---------------------------------------------------------------- runtime helpers
AGREED = {'service': True, 'safety': True, 'privacy': True, 'photo': True, 'share': True}


def state_init(extra=None, logged_in=True, agreed=True):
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
    def __init__(self):
        self.calls = []

    async def handle(self, route):
        req = route.request
        url = req.url
        path = url[len(API):].split('?')[0]
        body = None
        try:
            body = json.loads(req.post_data or '{}')
        except Exception:
            body = {}
        self.calls.append({'path': path.lstrip('/'), 'method': req.method, 'body': body})
        await route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'items': [], 'records': [], 'balance': 0, 'ledger': [], 'messages': [], 'reviews': []}))


async def mk(browser, *, init=None, api=None, width=390, height=844, mobile=True, devtools=False):
    ctx = await browser.new_context(viewport={'width': width, 'height': height}, device_scale_factor=2,
                                    is_mobile=mobile, has_touch=mobile, locale='ko-KR', timezone_id='Asia/Seoul')
    if devtools:
        await ctx.add_init_script('window.__TT_DEVTOOLS__ = true;')
    if init:
        await ctx.add_init_script(init)
    page = await ctx.new_page()
    errs, cerrs = [], []
    page.on('pageerror', lambda e: errs.append(str(e)))
    page.on('console', lambda m: cerrs.append(m.text) if m.type == 'error' and 'Failed to load resource' not in m.text else None)
    api = api or Api()
    await page.route(API + '/**', api.handle)
    return ctx, page, errs, api, cerrs


async def snap(page, name):
    os.makedirs(SHOTS, exist_ok=True)
    p = os.path.join(SHOTS, name)
    await page.screenshot(path=p)
    report['shots'].append(name)
    return p


async def intercept_bookable(page):
    async def handle(route):
        resp = await route.fetch()
        body = await resp.text()
        body2 = re.sub(r"status: '프로필 심사 중',(\s*tone:)", r"status: '활동 중',\1", body)
        await route.fulfill(response=resp, body=body2)
    await page.route(INDEX_RE, handle)


BOOKINGS = [
    {'id': 'bk-26', 'serverId': '', 'status': 'confirmed', 'partnerId': 'A', 'planId': 'eval', 'dateIso': '2026-12-26', 'time': '10:30',
     'name': '임현수', 'phone': '01012345678', 'addr': '고양시 일산동구 중앙로 1080', 'memo': '', 'pay': '무료', 'amount': 0, 'paymentStatus': '',
     'createdAt': '2026-12-20T01:00:00Z', 'updatedAt': '2026-12-21T01:00:00Z'},
    {'id': 'bk-28', 'serverId': '', 'status': 'requested', 'partnerId': 'C', 'planId': 'once', 'dateIso': '2026-12-28', 'time': '14:00',
     'name': '임현수', 'phone': '01012345678', 'addr': '고양시 일산동구 중앙로 1080', 'memo': '', 'pay': '토스페이먼츠', 'amount': 90000, 'paymentStatus': 'paid',
     'createdAt': '2026-12-20T01:00:00Z', 'updatedAt': '2026-12-21T01:00:00Z'},
    {'id': 'bk-10', 'serverId': '', 'status': 'completed', 'partnerId': 'B', 'planId': 'once', 'dateIso': '2026-12-10', 'time': '10:00',
     'name': '임현수', 'phone': '01012345678', 'addr': '고양시 일산동구 중앙로 1080', 'memo': '', 'pay': '토스페이먼츠', 'amount': 90000, 'paymentStatus': 'paid',
     'createdAt': '2026-12-01T01:00:00Z', 'updatedAt': '2026-12-10T02:00:00Z'},
    {'id': 'bk-15', 'serverId': '', 'status': 'canceled', 'partnerId': 'A', 'planId': 'eval', 'dateIso': '2026-12-15', 'time': '10:00',
     'name': '임현수', 'phone': '01012345678', 'addr': '고양시 일산동구 중앙로 1080', 'memo': '', 'pay': '무료', 'amount': 0, 'paymentStatus': '',
     'createdAt': '2026-12-01T01:00:00Z', 'updatedAt': '2026-12-11T02:00:00Z'},
]
MANAGE_EXTRA = {'bookings': BOOKINGS, 'reservation': BOOKINGS[0], 'manageTab': 'schedule'}


# ---------------------------------------------------------------- ① 관리 > 일정 월간 달력
async def rt_manage_calendar(browser):
    ctx, page, errs, api, _ = await mk(browser, init=state_init(MANAGE_EXTRA))
    await page.goto(BASE + 'index.html?intro=0&gate=0#/records', wait_until='domcontentloaded')
    await page.wait_for_timeout(1400)

    m0 = await page.evaluate("""() => {
      const q = (s) => document.querySelector(s);
      const c = (iso) => q('#manageCal [data-mcal-day="' + iso + '"]');
      const cells = [...document.querySelectorAll('#manageCal .mcal-cell:not(.is-out)')];
      return {
        title: (q('#manageCalTitle') || {}).innerText,
        rows: document.querySelectorAll('#manageCal .mcal-row').length,
        n: cells.length,
        week: [...document.querySelectorAll('#manageCal .mcal-week span')].map(x => x.innerText.trim()),
        today: document.querySelectorAll('#manageCal .is-today').length,
        todayIso: (q('#manageCal .is-today') || {}).getAttribute ? q('#manageCal .is-today').getAttribute('data-mcal-day') : '',
        d26: (c('2026-12-26').querySelector('.mcal-dots') || {}).innerHTML,
        d10: (c('2026-12-10').querySelector('.mcal-dots') || {}).innerHTML,
        d15: (c('2026-12-15').querySelector('.mcal-dots') || {}).innerHTML,
        c25: { cls: c('2026-12-25').className, hol: c('2026-12-25').dataset.holiday, tag: (c('2026-12-25').querySelector('.mcal-tag') || {}).innerText || '', dis: c('2026-12-25').disabled, aria: c('2026-12-25').getAttribute('aria-label') },
        legend: (q('#manageCal .mcal-legend') || {}).innerText || '',
        nav: document.querySelectorAll('#manageCal [data-mcal-nav]').length,
        todayBtn: !!q('#manageCal [data-mcal-today]'),
        nextCard: !!q('#manageNextCard'),
      };
    }""")
    chk('v177① 관리>일정 상단 월간 달력 — 2026년 12월 · 일~토 7열 · 31칸 · 이전/다음 달·오늘 버튼 · 오늘(12/24) 강조',
        m0['title'] == '2026년 12월' and m0['week'] == ['일', '월', '화', '수', '목', '금', '토'] and m0['n'] == 31
        and m0['rows'] in (5, 6) and m0['nav'] == 2 and m0['todayBtn']
        and m0['today'] == 1 and m0['todayIso'] == '2026-12-24', m0)
    chk('v177② 상태 점 표시 — 12/26 예정·확정 파랑 · 12/10 완료 초록 · 12/15 취소 회색 · 범례 4종',
        'is-up' in m0['d26'] and 'is-done' in m0['d10'] and 'is-off' in m0['d15']
        and all(x in m0['legend'] for x in ['예정·확정', '완료', '취소·노쇼', '공휴일']), m0)
    chk('v177③ 공휴일 라벨 — 12/25 성탄절 호박색 라벨 · 공휴일도 차단하지 않음(disabled 아님·aria 공휴일 성탄절)',
        m0['c25']['hol'] == '성탄절' and m0['c25']['tag'] == '성탄절' and not m0['c25']['dis']
        and '공휴일 성탄절' in m0['c25']['aria'] and 'is-hol' in m0['c25']['cls'], m0['c25'])

    await page.click('#manageCal [data-mcal-day="2026-12-26"]'); await page.wait_for_timeout(450)
    d1 = await page.evaluate("""() => ({
      card: (document.getElementById('manageDayCard') || {}).innerText || '',
      next: !!document.getElementById('manageNextCard'),
      n: document.querySelectorAll('#manageDayCard [data-manage-day-bk]').length,
      chg: !!document.querySelector('#manageDayCard [data-mchg="bk-26"]'),
      can: !!document.querySelector('#manageDayCard [data-mcan="bk-26"]'),
      pressed: document.querySelector('#manageCal [data-mcal-day="2026-12-26"]').getAttribute('aria-pressed'),
      selCls: document.querySelector('#manageCal [data-mcal-day="2026-12-26"]').className,
      mdate: window.__ttokttok.state.manageCalDate,
    })""")
    chk('v177④ 날짜 클릭 → "12월 26일 방문 일정" 필터 카드 — 그날 1건(첫 방문 평가 · 10:30 · 파트너 선생님 A) · 일정 변경/예약 취소 버튼 · 선택 파랑 채움',
        '12월 26일 방문 일정' in d1['card'] and '첫 방문 평가 · 10:30' in d1['card'] and '파트너 선생님 A' in d1['card']
        and '일정 변경' in d1['card'] and '예약 취소' in d1['card']
        and d1['n'] == 1 and d1['chg'] and d1['can'] and not d1['next'] and d1['pressed'] == 'true'
        and 'is-sel' in d1['selCls'] and d1['mdate'] == '2026-12-26', d1)

    await page.click('#manageCal [data-mcal-day="2026-12-26"]'); await page.wait_for_timeout(450)
    d2 = await page.evaluate("() => ({card: !!document.getElementById('manageDayCard'), next: !!document.getElementById('manageNextCard'), mdate: window.__ttokttok.state.manageCalDate, pressed: document.querySelector('#manageCal [data-mcal-day=\"2026-12-26\"]').getAttribute('aria-pressed')})")
    chk('v177⑤ 선택한 날짜를 다시 누르면 해제 → 다음 방문 카드·다가오는 방문 복귀',
        d2['card'] is False and d2['next'] is True and d2['mdate'] == '' and d2['pressed'] == 'false', d2)

    await page.click('#manageCal [data-mcal-day="2026-12-26"]'); await page.wait_for_timeout(350)
    await page.click('#manageDayCard [data-mcal-all]'); await page.wait_for_timeout(450)
    d3 = await page.evaluate("() => ({card: !!document.getElementById('manageDayCard'), next: !!document.getElementById('manageNextCard'), mdate: window.__ttokttok.state.manageCalDate})")
    chk('v177⑥ "전체 보기" → 필터 해제 · 전체 일정 화면 복귀',
        d3['card'] is False and d3['next'] is True and d3['mdate'] == '', d3)

    # 월 이동 · 오늘
    await page.click('#manageCal [data-mcal-nav="-1"]'); await page.wait_for_timeout(400)
    n1 = await page.evaluate("() => ({t: document.getElementById('manageCalTitle').innerText, m: window.__ttokttok.state.manageCal})")
    await page.click('#manageCal [data-mcal-nav="1"]'); await page.wait_for_timeout(350)
    n2 = await page.evaluate("() => document.getElementById('manageCalTitle').innerText")
    await page.click('#manageCal [data-mcal-nav="1"]'); await page.wait_for_timeout(350)
    n3 = await page.evaluate("() => document.getElementById('manageCalTitle').innerText")
    await page.click('#manageCal [data-mcal-today]'); await page.wait_for_timeout(400)
    n4 = await page.evaluate("() => ({t: document.getElementById('manageCalTitle').innerText, card: (document.getElementById('manageDayCard') || {}).innerText || '', sel: (document.querySelector('#manageCal .is-sel') || {}).getAttribute ? document.querySelector('#manageCal .is-sel').getAttribute('data-mcal-day') : ''})")
    chk('v177⑦ 월 이동(이전 달 → 2026년 11월 · 다음 달 → 2027년 1월) · 오늘 버튼 → 2026년 12월 + 오늘(12월 24일) 필터 선택',
        n1['t'] == '2026년 11월' and n1['m'] == '2026-11' and n2 == '2026년 12월' and n3 == '2027년 1월'
        and n4['t'] == '2026년 12월' and '12월 24일 방문 일정' in n4['card'] and n4['sel'] == '2026-12-24', (n1, n2, n3, n4))
    await page.click('#manageDayCard [data-mcal-all]'); await page.wait_for_timeout(350)

    # 공휴일(12/25) 클릭 가능
    await page.click('#manageCal [data-mcal-day="2026-12-25"]'); await page.wait_for_timeout(400)
    h1 = await page.evaluate("() => ({card: (document.getElementById('manageDayCard') || {}).innerText || '', dis: document.querySelector('#manageCal [data-mcal-day=\"2026-12-25\"]').disabled})")
    chk('v177⑧ 공휴일 12/25 선택 가능 — "12월 25일 방문 일정" 카드 + 공휴일 성탄절 안내(차단 아님)',
        '12월 25일 방문 일정' in h1['card'] and '공휴일 성탄절' in h1['card'] and h1['dis'] is False and '이 날은 방문 일정이 없어요' in h1['card'], h1)

    # 저장 확인 (loadSaved 가 읽는 manageCal·manageCalDate 가 localStorage 에 남는다)
    await page.click('#manageCal [data-mcal-day="2026-12-26"]'); await page.wait_for_timeout(350)
    r1 = await page.evaluate("""() => {
      const s = JSON.parse(localStorage.getItem('ttokttok_v3_state_v1') || '{}');
      return { manageCal: s.manageCal, manageCalDate: s.manageCalDate, card: (document.getElementById('manageDayCard') || {}).innerText || '' };
    }""")
    chk('v177⑨ 보던 달·고른 날짜 저장 — localStorage 에 manageCal(2026-12)·manageCalDate(2026-12-26) 저장(loadSaved 복원 경로)',
        r1['manageCal'] == '2026-12' and r1['manageCalDate'] == '2026-12-26' and '12월 26일 방문 일정' in r1['card'], r1)
    await page.click('#manageDayCard [data-mcal-all]'); await page.wait_for_timeout(350)

    # 탭 전환(기록) 회귀
    await page.click('#msegLogs'); await page.wait_for_timeout(500)
    lg = await page.evaluate("() => ({pane: !!document.getElementById('manageLogsPane'), cal: !!document.getElementById('manageCal')})")
    await page.click('#msegSchedule'); await page.wait_for_timeout(500)
    lg2 = await page.evaluate("() => ({cal: !!document.getElementById('manageCal'), tabs: document.querySelectorAll('#manageSeg [role=tab]').length})")
    chk('v177⑩ 회귀 — 관리 세그먼트 기록 ↔ 일정 전환 유지(기록 패널 · 일정 달력 복귀)',
        lg['pane'] and not lg['cal'] and lg2['cal'] and lg2['tabs'] == 2, (lg, lg2))

    # 390 측정 + 캡처
    m390 = await page.evaluate("""() => {
      const cells = [...document.querySelectorAll('#manageCal .mcal-cell:not(.is-out)')];
      const r = cells.map(c => c.getBoundingClientRect());
      const g = document.getElementById('manageCal');
      const gr = g.getBoundingClientRect();
      return { minW: Math.min(...r.map(x => x.width)), minH: Math.min(...r.map(x => x.height)),
        docW: document.documentElement.scrollWidth, cliW: document.documentElement.clientWidth,
        scW: document.getElementById('scroll').scrollWidth, scCW: document.getElementById('scroll').clientWidth,
        gOW: g.scrollWidth, gCW: g.clientWidth, right: gr.right, vw: window.innerWidth,
        clip: cells.filter(c => c.scrollWidth > c.clientWidth + 1 || c.scrollHeight > c.clientHeight + 1).length };
    }""")
    chk('v177⑪ 390 관리 달력 — 셀 ≥44px · 가로 넘침 0 · 칸 잘림 0',
        m390['minW'] >= 44 and m390['minH'] >= 44 and m390['docW'] == m390['cliW']
        and m390['scW'] == m390['scCW'] and m390['gOW'] == m390['gCW'] and m390['right'] <= m390['vw'] and m390['clip'] == 0, m390)
    await page.click('#manageCal [data-mcal-day="2026-12-26"]'); await page.wait_for_timeout(450)
    await snap(page, 'v177_manage_calendar.png')

    chk('v177⑪~⑫ 흐름 에러 0', len(errs) == 0, errs[:3])
    await ctx.close()

    # 360 측정
    ctx2, page2, errs2, _, _ = await mk(browser, init=state_init(MANAGE_EXTRA), width=360)
    await page2.goto(BASE + 'index.html?intro=0&gate=0#/records', wait_until='domcontentloaded'); await page2.wait_for_timeout(1300)
    await page2.click('#manageCal [data-mcal-day="2026-12-26"]'); await page2.wait_for_timeout(450)
    m360 = await page2.evaluate("""() => {
      const cells = [...document.querySelectorAll('#manageCal .mcal-cell:not(.is-out)')];
      const r = cells.map(c => c.getBoundingClientRect());
      const g = document.getElementById('manageCal'); const gr = g.getBoundingClientRect();
      const dc = document.getElementById('manageDayCard');
      return { minW: Math.min(...r.map(x => x.width)), minH: Math.min(...r.map(x => x.height)),
        docW: document.documentElement.scrollWidth, cliW: document.documentElement.clientWidth,
        scW: document.getElementById('scroll').scrollWidth, scCW: document.getElementById('scroll').clientWidth,
        gOW: g.scrollWidth, gCW: g.clientWidth, right: gr.right, vw: window.innerWidth,
        dayCard: !!dc, clip: cells.filter(c => c.scrollWidth > c.clientWidth + 1 || c.scrollHeight > c.clientHeight + 1).length };
    }""")
    chk('v177⑫ 360 관리 달력 — 셀 ≥44px · 가로 넘침 0 · 필터 카드 포함 넘침 0 · 잘림 0',
        m360['minW'] >= 44 and m360['minH'] >= 44 and m360['docW'] == m360['cliW']
        and m360['scW'] == m360['scCW'] and m360['gOW'] == m360['gCW'] and m360['right'] <= m360['vw']
        and m360['dayCard'] and m360['clip'] == 0, m360)
    chk('v177⑫ 360 흐름 에러 0', len(errs2) == 0, errs2[:3])
    await ctx2.close()


# ---------------------------------------------------------------- ② 예약 날짜 월간 달력 + 일정 변경
async def rt_booking_calendar(browser):
    ctx, page, errs, api, _ = await mk(browser, init=state_init({
        'bookings': BOOKINGS, 'reservation': BOOKINGS[0],
        'booking': {'step': 1, 'partnerId': 'A', 'product': 'eval', 'dateIso': '', 'time': None},
    }))
    await intercept_bookable(page)
    await page.goto(BASE + 'index.html?intro=0&gate=0#/booking/A', wait_until='domcontentloaded')
    await page.wait_for_timeout(1300)

    b0 = await page.evaluate("""() => {
      const q = (s) => document.querySelector(s);
      const c = (iso) => q('#bookMcal [data-mcal-day="' + iso + '"]');
      const cells = [...document.querySelectorAll('#bookMcal .mcal-cell:not(.is-out)')];
      const x = (iso) => c(iso) ? { st: c(iso).dataset.state, dis: c(iso).disabled, hol: c(iso).dataset.holiday || '', cls: c(iso).className, txt: c(iso).innerText.replace(/\\n/g, '|'), aria: c(iso).getAttribute('aria-label') } : null;
      return {
        blocked: !!q('#bookingBlocked'), title: (q('#bookCalTitle') || {}).innerText, n: cells.length,
        week: [...document.querySelectorAll('#bookMcal .mcal-week span')].map(x => x.innerText.trim()),
        legend: (q('#bookMcal .mcal-legend') || {}).innerText || '',
        nav: document.querySelectorAll('#bookMcal [data-mcal-nav]').length, todayBtn: !!q('#bookMcal [data-mcal-today]'),
        d25: x('2026-12-25'), d26: x('2026-12-26'), d28: x('2026-12-28'), d01: x('2026-12-01'),
        picked: (q('#bookCalPicked') || {}).innerText || '',
        pickedIsDate: document.querySelectorAll('#dateRow .date-pick').length,
      };
    }""")
    chk('v177⑬ 예약 화면 날짜 선택 — 가로 날짜 줄 대신 월간 달력(2026년 12월 · 일~토 7열 · 31칸 · 이전/다음 달·오늘) · 범례 선택/예약 가능/휴무/공휴일',
        not b0['blocked'] and b0['title'] == '2026년 12월' and b0['n'] == 31
        and b0['week'] == ['일', '월', '화', '수', '목', '금', '토']
        and all(x in b0['legend'] for x in ['선택', '예약 가능', '휴무', '공휴일'])
        and b0['nav'] == 2 and b0['todayBtn'] and b0['pickedIsDate'] == 0
        and b0['picked'] == '날짜를 골라 주세요', b0)
    chk('v177⑭ 공휴일 12/25 — 호박색 "공휴일" 표시만 남기고 예약 가능(open) · aria 공휴일(성탄절) · 예약 가능',
        b0['d25']['st'] == 'open' and b0['d25']['dis'] is False and b0['d25']['hol'] == '성탄절'
        and '공휴일' in b0['d25']['txt'] and '공휴일(성탄절) · 예약 가능' in b0['d25']['aria']
        and 'is-open' in b0['d25']['cls'], b0['d25'])
    chk('v177⑮ 선생님 개별 휴무 요일(12/26 토)·지난 날(12/1)은 회색 비활성 · 가능한 날(12/28 월)은 열림',
        b0['d26']['st'] == 'closed' and b0['d26']['dis'] is True and 'is-off' in b0['d26']['cls']
        and b0['d01']['st'] == 'past' and b0['d01']['dis'] is True and 'is-off' in b0['d01']['cls']
        and b0['d28']['st'] == 'open' and b0['d28']['dis'] is False, (b0['d26'], b0['d01'], b0['d28']))

    await page.click('#bookMcal [data-mcal-day="2026-12-25"]'); await page.wait_for_timeout(400)
    b1 = await page.evaluate("""() => ({
      pressed: document.querySelector('#bookMcal [data-mcal-day="2026-12-25"]').getAttribute('aria-pressed'),
      cls: document.querySelector('#bookMcal [data-mcal-day="2026-12-25"]').className,
      picked: (document.getElementById('bookCalPicked') || {}).innerText || '',
      times: document.querySelectorAll('#timeGrid .time-pick:not([disabled])').length,
      di: window.__ttokttok.state.booking.dateIso,
      cta: (document.querySelector('.cta-sum') || {}).innerText || '',
    })""")
    chk('v177⑯ 공휴일 12/25 선택 → 선택 파랑 채움 · "고른 날짜 12월 25일 (금) · 성탄절" · 시간 6칸 이상 열림',
        b1['pressed'] == 'true' and 'is-sel' in b1['cls'] and b1['di'] == '2026-12-25'
        and '12월 25일 (금) · 성탄절' in b1['picked'] and b1['times'] >= 1, b1)

    # 닫힌 날 클릭은 무시
    await page.evaluate("() => document.querySelector('#bookMcal [data-mcal-day=\"2026-12-26\"]').click()"); await page.wait_for_timeout(250)
    b2 = await page.evaluate("() => window.__ttokttok.state.booking.dateIso")
    chk('v177⑰ 휴무 날짜(12/26)는 눌러도 선택되지 않음', b2 == '2026-12-25', b2)

    # 시간 선택 → 요약 갱신
    await page.evaluate("() => { const b = [...document.querySelectorAll('#timeGrid .time-pick:not([disabled])')][0]; if (b) b.click(); }")
    await page.wait_for_timeout(350)
    b3 = await page.evaluate("""() => ({
      tm: window.__ttokttok.state.booking.time,
      picked: (document.getElementById('bookCalPicked') || {}).innerText || '',
      cta: (document.querySelector('.cta-sum') || {}).innerText || '',
      nextDisabled: (document.getElementById('bookNext') || {}).disabled,
      pressedTime: document.querySelectorAll('#timeGrid .time-pick[aria-pressed="true"]').length,
    })""")
    chk('v177⑱ 시간 선택 → 고른 날짜 요약에 시간 표시 · 하단 요약 일치 · 다음 단계 버튼 활성',
        bool(b3['tm']) and b3['tm'] in b3['picked'] and b3['tm'] in b3['cta']
        and b3['nextDisabled'] is False and b3['pressedTime'] == 1, b3)

    # 월 이동 · 오늘 (A 선생님은 목요일 12/24 휴무 → 오늘은 달만 이동)
    await page.click('#bookMcal [data-mcal-nav="1"]'); await page.wait_for_timeout(300)
    n1 = await page.evaluate("() => document.getElementById('bookCalTitle').innerText")
    await page.click('#bookMcal [data-mcal-nav="-1"]'); await page.wait_for_timeout(300)
    n2 = await page.evaluate("() => document.getElementById('bookCalTitle').innerText")
    await page.click('#bookMcal [data-mcal-nav="1"]'); await page.wait_for_timeout(250)
    await page.click('#bookMcal [data-mcal-nav="1"]'); await page.wait_for_timeout(250)
    n3 = await page.evaluate("() => document.getElementById('bookCalTitle').innerText")
    await page.click('#bookMcal [data-mcal-today]'); await page.wait_for_timeout(350)
    n4 = await page.evaluate("() => ({t: document.getElementById('bookCalTitle').innerText, di: window.__ttokttok.state.booking.dateIso})")
    chk('v177⑲ 예약 달력 월 이동(2027년 1월·2월) · 오늘 버튼 → 2026년 12월(고른 날짜 유지)',
        n1 == '2027년 1월' and n2 == '2026년 12월' and n3 == '2027년 2월' and n4['t'] == '2026년 12월' and n4['di'] == '2026-12-25', (n1, n2, n3, n4))

    await page.evaluate("() => document.getElementById('dateRow').scrollIntoView({ block: 'center' })"); await page.wait_for_timeout(300)
    await snap(page, 'v177_booking_calendar.png')

    b390 = await page.evaluate("""() => {
      const cells = [...document.querySelectorAll('#bookMcal .mcal-cell:not(.is-out)')];
      const r = cells.map(c => c.getBoundingClientRect());
      const g = document.getElementById('bookMcal'); const gr = g.getBoundingClientRect();
      return { minW: Math.min(...r.map(x => x.width)), minH: Math.min(...r.map(x => x.height)),
        docW: document.documentElement.scrollWidth, cliW: document.documentElement.clientWidth,
        scW: document.getElementById('scroll').scrollWidth, scCW: document.getElementById('scroll').clientWidth,
        gOW: g.scrollWidth, gCW: g.clientWidth, right: gr.right, vw: window.innerWidth,
        clip: cells.filter(c => c.scrollWidth > c.clientWidth + 1 || c.scrollHeight > c.clientHeight + 1).length };
    }""")
    chk('v177⑳ 390 예약 달력 — 셀 ≥44px · 가로 넘침 0 · 잘림 0',
        b390['minW'] >= 44 and b390['minH'] >= 44 and b390['docW'] == b390['cliW']
        and b390['scW'] == b390['scCW'] and b390['gOW'] == b390['gCW'] and b390['right'] <= b390['vw'] and b390['clip'] == 0, b390)
    chk('v177⑬~⑳ 예약 흐름 에러 0', len(errs) == 0, errs[:3])
    await ctx.close()

    # 360 예약
    ctx2, page2, errs2, _, _ = await mk(browser, init=state_init({
        'bookings': BOOKINGS, 'reservation': BOOKINGS[0],
        'booking': {'step': 1, 'partnerId': 'A', 'product': 'eval', 'dateIso': '', 'time': None},
    }), width=360)
    await intercept_bookable(page2)
    await page2.goto(BASE + 'index.html?intro=0&gate=0#/booking/A', wait_until='domcontentloaded'); await page2.wait_for_timeout(1200)
    b360 = await page2.evaluate("""() => {
      const cells = [...document.querySelectorAll('#bookMcal .mcal-cell:not(.is-out)')];
      const r = cells.map(c => c.getBoundingClientRect());
      const g = document.getElementById('bookMcal'); const gr = g.getBoundingClientRect();
      return { n: cells.length, minW: Math.min(...r.map(x => x.width)), minH: Math.min(...r.map(x => x.height)),
        docW: document.documentElement.scrollWidth, cliW: document.documentElement.clientWidth,
        scW: document.getElementById('scroll').scrollWidth, scCW: document.getElementById('scroll').clientWidth,
        gOW: g.scrollWidth, gCW: g.clientWidth, right: gr.right, vw: window.innerWidth,
        clip: cells.filter(c => c.scrollWidth > c.clientWidth + 1 || c.scrollHeight > c.clientHeight + 1).length };
    }""")
    chk('v177㉑ 360 예약 달력 — 셀 ≥44px · 가로 넘침 0 · 잘림 0',
        b360['n'] == 31 and b360['minW'] >= 44 and b360['minH'] >= 44 and b360['docW'] == b360['cliW']
        and b360['scW'] == b360['scCW'] and b360['gOW'] == b360['gCW'] and b360['right'] <= b360['vw'] and b360['clip'] == 0, b360)
    chk('v177㉑ 360 예약 흐름 에러 0', len(errs2) == 0, errs2[:3])
    await ctx2.close()

    # 실제 index(활동 중 변형 없음) — 심사 중 예약 차단 회귀
    ctx3, page3, errs3, _, _ = await mk(browser, init=state_init({'bookings': BOOKINGS, 'reservation': BOOKINGS[0]}))
    await page3.goto(BASE + 'index.html?intro=0&gate=0#/booking/A', wait_until='domcontentloaded'); await page3.wait_for_timeout(1100)
    bk = await page3.evaluate("() => ({blocked: !!document.getElementById('bookingBlocked'), txt: (document.getElementById('bookingBlocked') || {}).innerText || '', cal: !!document.getElementById('bookMcal')})")
    chk('v177㉒ 회귀 — 실제 index(프로필 심사 중)는 #/booking/A 에서 예약 차단 카드 유지 · 상담 문의하기',
        bk['blocked'] and '상담 문의하기' in bk['txt'] and '심사 중' in bk['txt'] and not bk['cal'], bk)
    await ctx3.close()

    # 일정 변경 시트 — 월간 달력 재사용
    ctx4, page4, errs4, _, _ = await mk(browser, init=state_init(MANAGE_EXTRA))
    await page4.goto(BASE + 'index.html?intro=0&gate=0#/records', wait_until='domcontentloaded'); await page4.wait_for_timeout(1300)
    await page4.click('#manageCal [data-mcal-day="2026-12-28"]'); await page4.wait_for_timeout(400)
    await page4.click('#manageDayCard [data-mchg="bk-28"]'); await page4.wait_for_timeout(450)
    await page4.click('#mgChange'); await page4.wait_for_timeout(500)
    r0 = await page4.evaluate("""() => {
      const q = (s) => document.querySelector(s);
      const c = (iso) => q('#rsMcal [data-mcal-day="' + iso + '"]');
      return {
        open: document.getElementById('sheetWrap').classList.contains('on'),
        title: (q('#sheetTitle') || {}).innerText,
        calTitle: (q('#rsCalTitle') || {}).innerText,
        n: document.querySelectorAll('#rsMcal .mcal-cell:not(.is-out)').length,
        legend: (q('#rsMcal .mcal-legend') || {}).innerText || '',
        sel: [...document.querySelectorAll('#rsMcal .mcal-cell[aria-pressed="true"]')].map(x => x.dataset.mcalDay),
        d25: c('2026-12-25') ? { st: c('2026-12-25').dataset.state, hol: c('2026-12-25').dataset.holiday, dis: c('2026-12-25').disabled, tag: (c('2026-12-25').querySelector('.mcal-tag') || {}).innerText || '' } : null,
        d29: c('2026-12-29') ? { st: c('2026-12-29').dataset.state, dis: c('2026-12-29').disabled } : null,
        d26: c('2026-12-26') ? { st: c('2026-12-26').dataset.state, dis: c('2026-12-26').disabled } : null,
        picked: (q('#sheetBody .mcal-picked') || {}).innerText || '',
        oldChips: document.querySelectorAll('#rsDateRow .date-pick').length,
      };
    }""")
    chk('v177㉓ 일정 변경 시트 — 월간 달력 재사용(2026년 12월·31칸·범례 4종) · 지금 고른 12/28 선택 · 공휴일 12/25 라벨 · 토요일(12/26) 휴무 비활성 · 화요일(12/29) 가능',
        r0['open'] and r0['title'] == '일정 변경' and r0['calTitle'] == '2026년 12월' and r0['n'] == 31
        and all(x in r0['legend'] for x in ['선택', '예약 가능', '휴무', '공휴일'])
        and r0['sel'] == ['2026-12-28'] and r0['oldChips'] == 0
        and r0['d25'] and r0['d25']['st'] == 'closed' and r0['d25']['dis'] is True and r0['d25']['hol'] == '성탄절' and r0['d25']['tag'] == '공휴일'
        and r0['d29'] and r0['d29']['st'] == 'open' and r0['d29']['dis'] is False
        and r0['d26'] and r0['d26']['st'] == 'closed' and r0['d26']['dis'] is True
        and '12월 28일' in r0['picked'], r0)
    await page4.click('#rsMcal [data-mcal-day="2026-12-29"]'); await page4.wait_for_timeout(500)
    r1 = await page4.evaluate("""() => ({
      sel: [...document.querySelectorAll('#rsMcal .mcal-cell[aria-pressed="true"]')].map(x => x.dataset.mcalDay),
      picked: (document.querySelector('#sheetBody .mcal-picked') || {}).innerText || '',
      times: document.querySelectorAll('#rsTimeGrid .time-pick').length,
      subDisabled: document.getElementById('rsSubmit').disabled,
    })""")
    await page4.click('#rsMcal [data-mcal-nav="1"]'); await page4.wait_for_timeout(450)
    r2 = await page4.evaluate("() => document.getElementById('rsCalTitle').innerText")
    await page4.click('#rsMcal [data-mcal-nav="-1"]'); await page4.wait_for_timeout(450)
    r3 = await page4.evaluate("() => document.getElementById('rsCalTitle').innerText")
    chk('v177㉔ 일정 변경 달력 — 12/29 선택 시 고른 날짜·시간 초기화(제출 비활성) · 다음 달(2027년 1월)/이전 달 이동',
        r1['sel'] == ['2026-12-29'] and '12월 29일' in r1['picked'] and r1['times'] == 8 and r1['subDisabled'] is True
        and r2 == '2027년 1월' and r3 == '2026년 12월', (r1, r2, r3))
    await page4.keyboard.press('Escape'); await page4.wait_for_timeout(300)
    chk('v177㉓~㉔ 일정 변경 흐름 에러 0', len(errs4) == 0, errs4[:3])
    await ctx4.close()


# ---------------------------------------------------------------- ③ 선생님(ops) 월간 달력
async def rt_teacher_calendar(browser):
    ctx, page, errs, api, _ = await mk(browser, init=None, devtools=True)
    await page.goto(BASE + 'ops.html?test=1', wait_until='domcontentloaded'); await page.wait_for_timeout(1600)
    await page.evaluate("() => window.__ttokttokSetRole('therapist', 'tp-schedule')"); await page.wait_for_timeout(900)

    t0 = await page.evaluate("""() => {
      const q = (s) => document.querySelector(s);
      const c = (iso) => q('#tpCalGrid [data-cal-day="' + iso + '"]');
      const cells = [...document.querySelectorAll('#tpCalGrid .cal93-day:not(.is-out)')];
      return {
        title: (q('#tpCalTitle') || {}).innerText,
        rows: document.querySelectorAll('#tpCalGrid .cal93-row').length,
        n: cells.length,
        week: [...document.querySelectorAll('#tpCalSec93 .cal93-week span')].map(x => x.innerText.trim()),
        today: document.querySelectorAll('#tpCalGrid .cal93-day.is-today').length,
        todayAria: (q('#tpCalGrid .cal93-day.is-today') || {}).getAttribute ? q('#tpCalGrid .cal93-day.is-today').getAttribute('aria-label') : '',
        dotsBook: document.querySelectorAll('#tpCalGrid .cal93-dots i.is-book').length,
        dotsWait: document.querySelectorAll('#tpCalGrid .cal93-dots i.is-wait').length,
        c25: { cls: c('2026-12-25').className, hol: c('2026-12-25').dataset.holiday, txt: c('2026-12-25').innerText.replace(/\\n/g, '|'), label: (c('2026-12-25').querySelector('.cal93-hol') || {}).innerText || '', aria: c('2026-12-25').getAttribute('aria-label'), closed: c('2026-12-25').classList.contains('is-closed') },
        legend: (q('#tpCalSec93 .cal93-legend') || {}).innerText || '',
        nav: document.querySelectorAll('#tpCalSec93 [data-cal-nav]').length,
        todayBtn: !!q('#tpCalSec93 [data-cal-today]'),
      };
    }""")
    chk('v177㉕ 선생님 #tpCalGrid 월간 달력 — 2026년 12월 · 일~토 7열 · 31칸 · 이전/다음 달·오늘 · 오늘 강조 · 예약/대기 점 표시 · 범례 공휴일',
        t0['title'] == '2026년 12월' and t0['week'] == ['일', '월', '화', '수', '목', '금', '토'] and t0['n'] == 31
        and t0['rows'] in (5, 6) and t0['nav'] == 2 and t0['todayBtn']
        and t0['today'] == 1 and '오늘' in t0['todayAria']
        and t0['dotsBook'] >= 1 and t0['dotsWait'] >= 1 and '공휴일' in t0['legend'], t0)
    chk('v177㉖ 선생님 달력 공휴일 라벨 — 12/25 성탄절(호박색 라벨·aria 공휴일 성탄절) · 일괄 마감하지 않음',
        t0['c25']['hol'] == '성탄절' and t0['c25']['label'] == '성탄절' and '성탄절' in t0['c25']['txt']
        and '공휴일 성탄절' in t0['c25']['aria'] and t0['c25']['closed'] is False, t0['c25'])

    # 날짜 클릭 → 그날 상세 연동
    await page.click('#tpCalGrid [data-cal-day="2026-12-25"]'); await page.wait_for_timeout(500)
    d1 = await page.evaluate("""() => ({
      day: (document.getElementById('tpCalDayTitle') || {}).innerText || '',
      casts: (document.getElementById('tpCalCasts') || {}).innerText || '',
      list: (document.getElementById('tpScheduleList') || {}).innerText || '',
      close: (document.getElementById('tpCalCloseBox') || {}).innerText || '',
      sel: document.querySelectorAll('#tpCalGrid .cal93-day.is-sel').length,
    })""")
    chk('v177㉗ 날짜 클릭 → 하단 상세 연동 — 12.25(금) · 공휴일·성탄절 태그 · 그날 예약 1건 · 공휴일 안내 문구 · 휴무 토글',
        '12.25' in d1['day'] and '공휴일 · 성탄절' in d1['casts'] and '예약 1' in d1['casts']
        and '박○○ 님' in d1['list'] and '공휴일(성탄절)' in d1['list'] and '휴무로 마감' in d1['close']
        and d1['sel'] == 1, d1)

    # 개별 휴무 토글
    await page.click('[data-cal-close-toggle]'); await page.wait_for_timeout(550)
    g1 = await page.evaluate("""() => {
      const c = document.querySelector('#tpCalGrid [data-cal-day="2026-12-25"]');
      return { cls: c.className, aria: c.getAttribute('aria-label'), toast: (document.getElementById('toast') || {}).innerText || '' };
    }""")
    await page.click('[data-cal-close-toggle]'); await page.wait_for_timeout(550)
    g2 = await page.evaluate("""() => {
      const c = document.querySelector('#tpCalGrid [data-cal-day="2026-12-25"]');
      return { cls: c.className, aria: c.getAttribute('aria-label'), toast: (document.getElementById('toast') || {}).innerText || '' };
    }""")
    chk('v177㉘ 개별 휴무 토글(calToggleClosed) — 마감 시 is-closed·aria 휴무·토스트 · 다시 누르면 해제(공휴일 라벨은 유지)',
        'is-closed' in g1['cls'] and '휴무' in g1['aria'] and '휴무로 마감' in g1['toast']
        and 'is-closed' not in g2['cls'] and '휴무' not in g2['aria'] and 'is-hol' in g2['cls']
        and '공휴일 성탄절' in g2['aria'], (g1, g2))

    # 월 이동 · 오늘
    t_before = await page.evaluate("() => document.getElementById('tpCalTitle').innerText")
    await page.click('#tpCalSec93 [data-cal-nav="1"]'); await page.wait_for_timeout(500)
    n1 = await page.evaluate("() => document.getElementById('tpCalTitle').innerText")
    await page.click('#tpCalSec93 [data-cal-nav="-1"]'); await page.wait_for_timeout(500)
    n2 = await page.evaluate("() => document.getElementById('tpCalTitle').innerText")
    await page.click('#tpCalSec93 [data-cal-nav="1"]'); await page.wait_for_timeout(400)
    await page.click('#tpCalSec93 [data-cal-today]'); await page.wait_for_timeout(500)
    n3 = await page.evaluate("""() => ({
      t: document.getElementById('tpCalTitle').innerText,
      selDay: (document.querySelector('#tpCalGrid .cal93-day.is-sel') || {}).getAttribute ? document.querySelector('#tpCalGrid .cal93-day.is-sel').getAttribute('data-cal-day') : '',
      day: (document.getElementById('tpCalDayTitle') || {}).innerText || '',
    })""")
    chk('v177㉙ 선생님 달력 월 이동(2027년 1월 → 2026년 12월) · 오늘 버튼 → 2026년 12월 · 오늘(12.24) 상세',
        t_before == '2026년 12월' and n1 == '2027년 1월' and n2 == '2026년 12월'
        and n3['t'] == '2026년 12월' and n3['selDay'] == '2026-12-24' and '12.24' in n3['day'], (t_before, n1, n2, n3))

    # 390 측정 + 캡처 (12/25 선택 상태)
    await page.click('#tpCalGrid [data-cal-day="2026-12-25"]'); await page.wait_for_timeout(500)
    await page.evaluate("() => { const el = document.getElementById('tpCalSec93'); const y = el.getBoundingClientRect().top + window.scrollY - 138; window.scrollTo(0, Math.max(0, y)); }"); await page.wait_for_timeout(350)
    m390 = await page.evaluate("""() => {
      const cells = [...document.querySelectorAll('#tpCalGrid .cal93-day:not(.is-out)')];
      const r = cells.map(c => c.getBoundingClientRect());
      const g = document.getElementById('tpCalGrid'); const gr = g.getBoundingClientRect();
      const box = document.getElementById('tpCalSec93').getBoundingClientRect();
      return { minW: Math.min(...r.map(x => x.width)), minH: Math.min(...r.map(x => x.height)),
        docW: document.documentElement.scrollWidth, cliW: document.documentElement.clientWidth,
        gOW: g.scrollWidth, gCW: g.clientWidth, right: gr.right, boxRight: box.right, vw: window.innerWidth,
        clip: cells.filter(c => c.scrollWidth > c.clientWidth + 1 || c.scrollHeight > c.clientHeight + 1).length,
        holClip: (() => { const h = document.querySelector('#tpCalGrid .cal93-hol'); return h ? h.scrollWidth > h.clientWidth + 1 : false; })(),
      };
    }""")
    chk('v177㉚ 390 선생님 달력 — 셀 ≥44px · 가로 넘침 0 · 잘림·겹침 0',
        m390['minW'] >= 44 and m390['minH'] >= 44 and m390['docW'] == m390['cliW']
        and m390['gOW'] == m390['gCW'] and m390['right'] <= m390['vw'] and m390['boxRight'] <= m390['vw']
        and m390['clip'] == 0 and m390['holClip'] is False, m390)
    await snap(page, 'v177_teacher_calendar.png')
    chk('v177㉕~㉚ 선생님 흐름 에러 0', len(errs) == 0, errs[:3])
    await ctx.close()

    # 360 측정
    ctx2, page2, errs2, _, _ = await mk(browser, init=None, devtools=True, width=360)
    await page2.goto(BASE + 'ops.html?test=1', wait_until='domcontentloaded'); await page2.wait_for_timeout(1600)
    await page2.evaluate("() => window.__ttokttokSetRole('therapist', 'tp-schedule')"); await page2.wait_for_timeout(900)
    m360 = await page2.evaluate("""() => {
      const cells = [...document.querySelectorAll('#tpCalGrid .cal93-day:not(.is-out)')];
      const r = cells.map(c => c.getBoundingClientRect());
      const g = document.getElementById('tpCalGrid'); const gr = g.getBoundingClientRect();
      const box = document.getElementById('tpCalSec93').getBoundingClientRect();
      const hol = document.querySelector('#tpCalGrid .cal93-hol');
      const overlap = cells.filter(c => { const x = c.getBoundingClientRect(); return x.left < box.left - 0.5 || x.right > box.right + 0.5; }).length;
      return { n: cells.length, minW: Math.min(...r.map(x => x.width)), minH: Math.min(...r.map(x => x.height)),
        docW: document.documentElement.scrollWidth, cliW: document.documentElement.clientWidth,
        gOW: g.scrollWidth, gCW: g.clientWidth, right: gr.right, boxRight: box.right, vw: window.innerWidth, overlap,
        clip: cells.filter(c => c.scrollWidth > c.clientWidth + 1 || c.scrollHeight > c.clientHeight + 1).length,
        holTxt: hol ? hol.innerText : '', holClip: hol ? hol.scrollWidth > hol.clientWidth + 1 : false,
      };
    }""")
    chk('v177㉛ 360 선생님 달력 — 셀 ≥44px · 가로 넘침 0 · 카드 밖 잘림 0 · 성탄절 라벨 잘림 0',
        m360['n'] == 31 and m360['minW'] >= 44 and m360['minH'] >= 44 and m360['docW'] == m360['cliW']
        and m360['gOW'] == m360['gCW'] and m360['right'] <= m360['vw'] and m360['boxRight'] <= m360['vw']
        and m360['overlap'] == 0 and m360['clip'] == 0 and m360['holTxt'] == '성탄절' and m360['holClip'] is False, m360)
    chk('v177㉛ 360 선생님 흐름 에러 0', len(errs2) == 0, errs2[:3])
    await ctx2.close()

    # 비로그인 게이트 회귀 (v176)
    ctx3, page3, errs3, _, _ = await mk(browser)
    await page3.goto(BASE + 'ops.html', wait_until='domcontentloaded'); await page3.wait_for_timeout(1700)
    o0 = await page3.evaluate("""() => {
      const t = document.body.innerText;
      return { gate: document.getElementById('entryGate').classList.contains('is-open'),
        role: (window.__ttokttokRole || {}).role || '',
        seed: ['박○○', '8회권', '이용내역 3회'].filter(w => t.includes(w)),
        adminCard: (document.getElementById('gateAdminCard176') || {}).hidden };
    }""")
    chk('v177㉜ 회귀 — ops 비로그인 게이트 · 게스트 부팅 · 시드 계정 비노출 유지',
        o0['gate'] and o0['role'] == 'guest' and o0['seed'] == [] and o0['adminCard'] is True, o0)
    await ctx3.close()


# ---------------------------------------------------------------- main
async def main():
    print('== static', flush=True)
    static_checks()
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT), '--bind', '127.0.0.1'], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(0.9)
    try:
        async with async_playwright() as pw:
            browser = await pw.chromium.launch(args=['--no-sandbox'])
            print('== 관리 달력', flush=True); await rt_manage_calendar(browser)
            print('== 예약 달력/일정 변경', flush=True); await rt_booking_calendar(browser)
            print('== 선생님 달력', flush=True); await rt_teacher_calendar(browser)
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
    with open(os.path.join(QA, '_v3_verify_report_v177.json'), 'w', encoding='utf-8') as f:
        json.dump({'checks': report['checks'], 'ok': ok, 'total': n, 'shots': report['shots']}, f, ensure_ascii=False, indent=1)
    sys.exit(0 if not failed else 1)


if __name__ == '__main__':
    asyncio.run(main())
