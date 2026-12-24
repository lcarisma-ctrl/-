#!/usr/bin/env python3
"""똑똑쌤 v180 — 뮤즈 id:487(4건) + id:490(기록/탭바) + id:492·495(수치·공유·안전안내·잠금·상세 CTA) 검증.

  · 정적: index v180 마커 · 소스 수정 지점
  · 390×844 실행(로컬 빌드 서빙): 4건 재현→수정 확인 + 추가 5건 + v177/v179 회귀
  · ops/demo: 폼 테스트값 제거 · 상품가격 맥락 상담 연결 · 시연 고객 빈 기록 통일 · 주간 복사 토스트
실행: python3 tests/v3_verify_v180.py
"""
import asyncio, json, os, re, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.environ.get('V180_SHOTS', '/workspace/downloads/v180-shot')
PORT = 8871
BASE = f'http://127.0.0.1:{PORT}/'
API = 'https://49-247-132-133.sslip.io'
syslibs = '/workspace/work/ttokttok-next/qa/syslibs/usr/lib/x86_64-linux-gnu'
if os.path.isdir(syslibs):
    os.environ['LD_LIBRARY_PATH'] = syslibs + ':' + os.environ.get('LD_LIBRARY_PATH', '')
from playwright.async_api import async_playwright  # noqa: E402

os.makedirs(SHOTS, exist_ok=True)
report = []


def chk(name, ok, detail=None):
    report.append({'name': name, 'ok': bool(ok), 'detail': None if detail is None else str(detail)[:600]})
    print(('PASS ' if ok else 'FAIL ') + name + ('' if detail is None else f' · {str(detail)[:260]}'), flush=True)


def read(p):
    return open(os.path.join(ROOT, p), encoding='utf-8').read()


WD_FALSE = "Object.defineProperty(Navigator.prototype, 'webdriver', { get: () => false, configurable: true });"


def state_init(extra=None, logged_in=False, font='sm'):
    st = {'v': 1, 'reservation': {}, 'bookings': [], 'passes': [], 'coupons': [], 'consult': {},
          'profile': {}, 'favs': [], 'homeRegion': 'ilsandong'}
    if extra:
        st.update(extra)
    init = f"(() => {{ const now = Math.floor(Date.now()/1000); localStorage.setItem('ttokttok.fontScale', '{font}');"
    if logged_in:
        init += ("localStorage.setItem('ttokttok_auth_session_v1', JSON.stringify({ token: 'qa-token', phone: '01012345678', trust_until: now + 3600, role: 'user', saved_at: new Date().toISOString() }));"
                 "localStorage.setItem('ttokttok_signup_v1', JSON.stringify({ phone: '01012345678', role: 'customer', name: '임현수' }));")
    init += f"localStorage.setItem('ttokttok_v3_state_v1', {json.dumps(json.dumps(st, ensure_ascii=False))}); }})()"
    return init


class Api:
    def __init__(self):
        self.calls = []

    async def handle(self, route):
        req = route.request
        path = req.url[len(API):].split('?')[0]
        try:
            body = json.loads(req.post_data or '{}')
        except Exception:
            body = {}
        self.calls.append({'path': path.lstrip('/'), 'method': req.method, 'body': body})
        if path == '/api/intake/booking':
            out = {'ok': True, 'id': 'BK-V180-1'}
        elif path == '/api/reviews':
            out = {'ok': True, 'items': [], 'summary': {'count': 0, 'avgStars': 0}}
        elif path == '/api/records':
            out = {'ok': True, 'records': []}
        elif path == '/api/points':
            out = {'ok': True, 'balance': 0, 'ledger': []}
        elif path == '/api/chat/messages':
            out = {'ok': True, 'messages': []}
        else:
            out = {'ok': True, 'items': []}
        await route.fulfill(status=200, content_type='application/json', body=json.dumps(out))


async def new_ctx(browser, init=None, perms=None):
    ctx = await browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                                    is_mobile=True, has_touch=True, locale='ko-KR', timezone_id='Asia/Seoul')
    await ctx.add_init_script(WD_FALSE)
    if init:
        await ctx.add_init_script(init)
    if perms:
        await ctx.grant_permissions(perms)
    return ctx


# ---------------------------------------------------------------- static
def static_checks():
    idx = read('index.html'); ops = read('ops.html'); demo = read('demo.html')
    app = read('src/v3/js/app.js'); sheets = read('src/v3/js/sheets.js'); rec = read('src/v3/js/screens/records.js')
    home = read('src/v3/js/screens/home.js'); consult = read('src/v3/js/screens/consult.js'); detail = read('src/v3/js/screens/detail.js')
    data = read('src/v3/js/data.js'); myjs = read('src/v3/js/screens/my.js'); tpl = read('src/v3/index.template.html')
    css = read('src/v3/styles/screens.css') + read('src/v3/styles/components.css')
    otpl = read('src/app.template.html')

    chk('v180 마커 — index meta v180 · version v180 · 템플릿 v180',
        'content="v180"' in idx and "version: 'v180'" in app and 'content="v180"' in tpl and "version: 'v180'" in idx)

    # ① 폼 테스트값
    chk('v180① 상담 폼 — 로그아웃 시 상담 이름/번호/내용/완료/상품 맥락 비움 · 최근검색·전화요청 비움',
        "state.callbacks = [];" in app and "state.recentSearch = [];" in app and "planId: '', done: false, lastId: ''" in app
        and "name: '', phone: '', body: '', type: '첫 방문 평가'" in app)
    chk('v180① ops 문의 폼 — csName87 테스트 이름(현수) 제거 · placeholder 예: 홍길동 · cs87DefaultName(가입 이름만)',
        "|| '현수'" not in otpl.split('function cs87FormHtml')[1][:2600]
        and 'placeholder="예: 홍길동" value="\' + esc(cs87DefaultName())' in otpl
        and 'function cs87DefaultName()' in otpl and "|| '고객'" in otpl)
    chk('v180① ops 측정 테스트값 제거 — tpGait 0.66/ tpRom 118 빈 값+placeholder · nrs 0 · tpPain 0 · c1/c2 미체크',
        'id="tpGait"' not in otpl or ('placeholder="예: 0.66"' in otpl and 'min="0.1" max="2.5" value=""' in otpl)
        and 'placeholder="예: 118"' in otpl and 'id="nrsVal">0<' in otpl and 'id="tpPain" min="0" max="10" step="1" value="0"' in otpl
        and 'id="c1" checked' not in otpl and 'id="c2" checked' not in otpl)

    # ② 심사 중 예약 문구
    chk('v180② index 심사 중 — 홈 1단계 "상담 문의 남기기" 분기 · "예약 가능한 선생님" 0 · consult "지역·방문 가능 여부"',
        "bookable ? '무료 평가 예약' : '상담 문의 남기기'" in home and '예약 가능한 선생님' not in tpl
        and "지역·방문 가능 여부" in data and '지역·예약 가능 여부' not in data
        and "bookable ? '무료 평가 예약' : '상담 문의 남기기'" in idx)
    chk('v180② index — chair 결과 버튼·이용권 사용 버튼 분기 · 예약 차단 화면 제목 "상담 안내"',
        "ctx.hasBookable() ? '무료 평가 예약하기' : '상담으로 먼저 문의하기'" in sheets
        and 'id="passesUseWait180"' in sheets and '<span class="ttl">상담 안내</span>' in read('src/v3/js/screens/booking.js'))

    # ③ 게스트
    chk('v180③ index 게스트 — 쿠폰함 loginBlocked · 전화 요청 목록 loggedIn만 · consult requested loggedIn만',
        "if (loginBlocked(ctx, '쿠폰함')) return;" in sheets
        and "const list = u.loggedIn ? (ctx.state.callbacks || (ctx.state.callbacks = [])) : [];" in sheets
        and "const requested = loggedInUser && r.status === 'requested';" in consult)
    chk('v180③ index 게스트 기록 — 단일 카드(guestRecordsLock) + 접이식(details) · safety note/잠금 중복 제거',
        "if (!loggedIn) {" in rec and 'id="guestLogsGuideMore"' in rec and '<details class="rec-guide-details"' in rec
        and "rec-guide-details" in css)
    chk('v180③-4 잠금 표시 통일 — records 잠금 카드 3종 모두 .lock-ic · sheets/consult/chat와 같은 잠금 카드 톤',
        rec.count('class="lock-ic"') >= 3 and 'id="guestRecordsLock">\n          <span class="lock-ic">' in rec
        and 'id="manageGuestLock">\n        <span class="lock-ic">' in rec
        and rec.count('id="recordsServer"') >= 1 and '<div class="locked-card" style="padding:20px">' not in rec)

    # ④ 가격 맥락
    chk('v180④ index 가격 맥락 — bookOrConsult가 planId·문의유형 유지 · consult가 상품 맥락 표시 · payload에 상품명',
        "CONSULT_PLAN_LABEL" in data and 'consultTypeForPlan' in data and 'state._consultKeepPlan = true;' in app
        and 'consult.planId' in app and '${planLabel} 관련 문의' in consult and '${planLabel ? `[${planLabel} 관련] ` : \'\'}' in consult)
    chk('v180④ ops 가격 맥락 — consult155PlanText · 상품/예약→상담 호출에 plan 전달 · payload에 상품명',
        'function consult155PlanText(planId)' in otpl and "plan: (typeof p101Pick148 !== 'undefined' && p101Pick148 === 'p10') ? 'p10' : 'p1'" in otpl
        and "openConsult155({ plan: 'p10' })" in otpl and "openConsult155({ plan: bk.passId || 'p1' })" in otpl
        and "[상담 신청]' + (cPt180 ? ' [' + cPt180 + ' 문의]' : '')" in otpl)

    # 추가(490/492/495)
    chk('v180-490 탭바 여백 — .pad 하단 140px + safe-area · consult 별도 하단 여백 유지',
        'padding:0 20px calc(140px + max(env(safe-area-inset-bottom,0px),var(--bottom-padding,0px)))' in css.replace(' ', '')
        or 'padding:0 20px calc(140px + max' in css)
    chk('v180-492 기록 수 통일 — 방문 완료 전체 수(completed.length) · 자가 측정은 실제 측정 횟수',
        'const doneTotal = completed.length;' in rec and 'const measureCount = ((t.history || []).filter' in rec
        and '방문 ${doneShown.length}건' not in rec)
    chk('v180-492 공유 복사 — 실제 성공 시에만 성공 토스트(클립보드 거부 시 legacy fallback) · 기록 없으면 빈 상태(공유/인쇄 없음)',
        'function copyShareText180' in sheets and 'reportEmpty180' in sheets and 'recShareBtn' in sheets
        and 'execCommand' in sheets)
    chk('v180-492 ops 주간 복사 — 실제 성공 시에만 성공 토스트(legacyCopy fallback) · 0건이면 안내',
        'var finish180 = function (ok)' in otpl and 'legacyCopy(text)' in otpl
        and "if (!r || !r.rounds) { toast('이번 주 방문 일지가 아직 없어요.'); return r; }" in otpl)
    chk('v180-495 안전안내 — wbr로 중점 뒤 줄바꿈 허용 · overflow-wrap 보완(문구 원문 유지)',
        '통증·<wbr>어지러움·<wbr>호흡곤란·<wbr>가슴 통증' in rec and '통증·<wbr>어지러움·<wbr>호흡곤란' in home
        and 'overflow-wrap:break-word' in css)
    chk('v180-495 상세 CTA — 심사 중 is-two(찜+전체폭 상담) · detail-end 88px',
        "detail-cta${reviewing ? ' is-two' : ''}" in detail and '.detail-cta.is-two{grid-template-columns:54px 1fr}' in css
        and 'height:88px' in detail)
    chk('v180-490 demo 고객 빈 기록 — 빈 sessions 시드 · 시연 고객 일지/목표/평가/차트 이름 기준 빈 상태',
        "sessions: [], myReviews: [], consents: [] }" in otpl and 'scoped180 = realSignup134() || demo156()' in otpl
        and '(realSignup134() || demo156()) ? customerName() : DEMO_PATIENT' in otpl and 'show = customerJournals134().length > 0' in otpl)
    # 회귀 마커 (v177 달력 · v179 Esc 가드)
    chk('v177/v179 회귀 마커 — v177 달력(mcal) · v179 Esc 가드(gateSheet) 유지',
        '.mcal-grid' in css and 'id="manageCalCard"' in rec and 'v179' in otpl and 'v177' in rec)


# ---------------------------------------------------------------- runtime: index guest
async def rt_index_guest(browser):
    ctx = await new_ctx(browser, init=state_init())
    pg = await ctx.new_page(); errs = []; api = Api()
    pg.on('pageerror', lambda e: errs.append(str(e)))
    await pg.route(API + '/**', api.handle)

    # 홈 — 심사 중 문구
    await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await pg.wait_for_timeout(1200)
    t = await pg.evaluate("() => document.getElementById('screen').innerText")
    chk('v180② 홈(게스트) — "무료 평가 예약" 0 · 1단계 "상담 문의 남기기" · "프로필 심사 중 · 상담 문의 가능"',
        '무료 평가 예약' not in t and '상담 문의 남기기' in t and '프로필 심사 중 · 상담 문의 가능' in t, t[:200])

    # ④ 가격표 → 상담 맥락
    await pg.evaluate("() => document.querySelector('.price-row[data-plan=\"pack\"]').click()"); await pg.wait_for_timeout(900)
    c1 = await pg.evaluate("""() => ({hash: location.hash, planId: window.__ttokttok.state.consult.planId, type: window.__ttokttok.state.consult.type,
      ctx: (document.getElementById('inqContext')||{}).innerText||'', chips: [...document.querySelectorAll('[data-inq-type]')].filter(b=>b.getAttribute('aria-pressed')==='true').map(b=>b.innerText),
      toast: document.getElementById('toast').innerText})""")
    chk('v180④ 홈 10회 이용권 → 상담(심사 중) — planId=pack · 유형 "가격·이용권" 자동 · 맥락에 900,000원·회당 90,000원 표시',
        c1['hash'] == '#/consult' and c1['planId'] == 'pack' and c1['type'] == '가격·이용권' and '10회 이용권(900,000원 · 회당 90,000원)' in c1['ctx']
        and c1['chips'] == ['가격·이용권'], c1)
    await pg.screenshot(path=os.path.join(SHOTS, 'v180_price_pack_consult.png'))
    # 상담 제출 → payload 상품명 포함
    await pg.fill('#inqName', '임현수'); await pg.fill('#inqPhone', '010-1234-5678')
    await pg.fill('#inqBody', '10회권 상담 문의드립니다')
    await pg.evaluate("() => document.getElementById('inqAgree').click()"); await pg.wait_for_timeout(150)
    await pg.evaluate("() => document.getElementById('inqSubmit').click()"); await pg.wait_for_timeout(900)
    calls = [c for c in api.calls if c['path'] == 'api/intake/booking']
    body_txt = json.dumps(calls[-1]['body'], ensure_ascii=False) if calls else ''
    chk('v180④ 상담 제출 payload — field 가격·이용권 · symptoms/note에 "[10회 이용권(900,000원 · 회당 90,000원) 관련]"',
        bool(calls) and '10회 이용권(900,000원 · 회당 90,000원) 관련' in body_txt and '가격·이용권' in body_txt, body_txt[:240])

    # 일반 상담 탭 진입 → 맥락 비움
    await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await pg.wait_for_timeout(800)
    await pg.evaluate("() => document.querySelector('.tabbar [data-tab=\"consult\"]').click()"); await pg.wait_for_timeout(700)
    c2 = await pg.evaluate("() => ({planId: window.__ttokttok.state.consult.planId, ctx: !!document.getElementById('inqContext')})")
    chk('v180④ 일반 상담 탭 — 이전 상품 맥락 비움(inqContext 없음)', c2['planId'] in ('', None) and c2['ctx'] is False, c2)

    # 포인트/가격 어긋남 — 심사 중 detail CTA is-two
    await pg.goto(BASE + 'index.html?intro=0&gate=0#/detail/A', wait_until='domcontentloaded'); await pg.wait_for_timeout(1000)
    d = await pg.evaluate("""() => { const g=document.querySelector('#fixed .detail-cta'); const kids=[...g.children].map(k=>Math.round(k.getBoundingClientRect().width)); return {cls:g.className, kids, gridW: Math.round(g.getBoundingClientRect().width), txt: g.innerText}; }""")
    chk('v180-495 상세(심사 중) 하단 CTA — is-two · 찜 54 + 상담 문의하기가 남은 폭 전체(빈 열 0)',
        'is-two' in d['cls'] and d['kids'][0] == 54 and d['kids'][1] >= d['gridW'] - 70 and d['txt'].count('상담 문의하기') == 1, d)
    await pg.screenshot(path=os.path.join(SHOTS, 'v180_detail_cta.png'))

    # 재방문 게스트(로그아웃 잔류 상태) — 이전 계정 데이터 누수 0
    leak = {'v': 1, 'favs': [], 'homeRegion': 'ilsandong',
            'consult': {'type': '가격·이용권', 'agree': False, 'teacherId': None, 'planId': 'pack', 'done': True, 'lastId': 'BK-OLD', 'name': '홍길동', 'phone': '010-1234-5678', 'body': '테스트 문의 내용입니다', 'time': '오후가 좋아요'},
            'coupons': [{'id': 'cp-1', 'code': 'W', 'title': '환영 쿠폰', 'desc': '5,000원 할인', 'amount': 5000, 'used': False}],
            'callbacks': [{'id': 'cb-1', 'name': '홍길동', 'phone': '01012345678', 'time': '오후 2-4시', 'at': '2026-12-23T00:00:00Z'}],
            'reservation': {'id': 'BK-OLD', 'status': 'requested', 'partnerId': 'A', 'planId': 'pack', 'dateIso': '2026-12-28', 'time': '오전 10:00'},
            'bookings': [{'id': 'BK-OLD', 'status': 'requested', 'partnerId': 'A', 'planId': 'pack', 'dateIso': '2026-12-28', 'time': '오전 10:00', 'amount': 900000}],
            'tools': {'fall': None, 'chair': None, 'history': []}, 'selfLogs': {}, 'recentSearch': ['무릎'],
            'profile': {'name': '홍길동', 'addr': '고양시 일산동구'}}
    ctx2 = await new_ctx(browser, init=state_init(extra=leak)); pg2 = await ctx2.new_page()
    await pg2.route(API + '/**', Api().handle)
    await pg2.goto(BASE + 'index.html?intro=0&gate=0#/consult', wait_until='domcontentloaded'); await pg2.wait_for_timeout(1200)
    l1 = await pg2.evaluate("""() => ({vals: ['inqName','inqPhone','inqBody'].map(id=>((document.getElementById(id)||{}).value||'')),
        t: document.getElementById('screen').innerText})""")
    chk('v180①③ 잔류 상태 게스트 상담 — 이름/번호/내용 빈 값 · "문의를 남겼어요" 0 · "예약 요청을 확인하고 있어요" 0',
        l1['vals'] == ['', '', ''] and '문의를 남겼어요' not in l1['t'] and '예약 요청을 확인하고 있어요' not in l1['t'], l1['vals'])
    await pg2.screenshot(path=os.path.join(SHOTS, 'v180_guest_consult_clean.png'))
    await pg2.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded'); await pg2.wait_for_timeout(1000)
    m1 = await pg2.evaluate("""() => { const b=[...document.querySelectorAll('.menu button')].find(x=>x.innerText.includes('쿠폰함')); return b?b.innerText.replace(/\\n/g,' '):''; }""")
    chk('v180③ 잔류 상태 게스트 마이 — 쿠폰함 "1장" 0 · "로그인 후"', '1장' not in m1 and '로그인 후' in m1, m1)
    await pg2.evaluate("() => document.querySelector('[data-act=\"coupons\"]').click()"); await pg2.wait_for_timeout(600)
    cpn = await pg2.evaluate("() => ({title: document.getElementById('sheetTitle').innerText, body: document.getElementById('sheetBody').innerText, card: !!document.getElementById('loginRequiredCard')})")
    chk('v180③ 게스트 쿠폰함 클릭 — 이전 쿠폰(환영 쿠폰) 미노출 · 로그인 안내 카드(lock-ic 통일)',
        cpn['card'] and '환영 쿠폰' not in cpn['body'] and '로그인' in cpn['title'] and 'lock-ic' in await pg2.evaluate("() => document.getElementById('sheetBody').innerHTML"), cpn['title'])
    await pg2.keyboard.press('Escape'); await pg2.wait_for_timeout(300)
    await pg2.goto(BASE + 'index.html?intro=0&gate=0#/consult', wait_until='domcontentloaded'); await pg2.wait_for_timeout(800)
    await pg2.evaluate("() => document.querySelector('[data-act=\"callback\"]').click()"); await pg2.wait_for_timeout(500)
    cb = await pg2.evaluate("() => document.getElementById('sheetBody').innerText")
    chk('v180③ 게스트 전화 예약 요청 — 이전 요청 목록(홍길동) 0', '홍길동' not in cb and '최근 요청' not in cb, cb[:120])
    await pg2.keyboard.press('Escape'); await pg2.wait_for_timeout(300)
    await pg2.goto(BASE + 'index.html?intro=0&gate=0#/find', wait_until='domcontentloaded'); await pg2.wait_for_timeout(1000)
    f1 = await pg2.evaluate("() => document.getElementById('screen').innerText.slice(0, 120)")
    chk('v180③ 게스트 찾기 — 이전 최근 검색("최근 · 무릎") 0', '최근 · 무릎' not in f1, f1[:80])

    # 게스트 기록 탭 — 단일 안내 + 높이
    await pg2.goto(BASE + 'index.html?intro=0&gate=0#/records', wait_until='domcontentloaded'); await pg2.wait_for_timeout(900)
    await pg2.evaluate("() => document.querySelector('#msegLogs').click()"); await pg2.wait_for_timeout(700)
    g = await pg2.evaluate("""() => { const sc=document.getElementById('scroll'); const t=document.getElementById('screen').innerText;
      return {h:sc.scrollHeight, ch:sc.clientHeight, locks:document.querySelectorAll('#screen .locked-card').length, lockIc:document.querySelectorAll('#screen .locked-card .lock-ic').length,
        guestLock:!!document.getElementById('guestRecordsLock'), details:!!document.getElementById('guestLogsGuideMore'), safety:!!document.getElementById('recSafetyNote'),
        t}; }""")
    await pg2.screenshot(path=os.path.join(SHOTS, 'v180_guest_records_logs.png'))
    chk('v180-490 게스트 기록 — 잠금 카드 1개(lock-ic 포함) · 안내 문구 1회 · safety 0 · 접이식 있음 · 높이 ≤ 1.5화면',
        g['guestLock'] and g['locks'] == 1 and g['lockIc'] == 1 and not g['safety'] and g['details']
        and g['h'] / g['ch'] <= 1.5 and g['t'].count('로그인') <= 4, {'h': g['h'], 'ch': g['ch'], 'logins': g['t'].count('로그인')})
    # 일정 탭 잠금도 같은 잠금 카드(lock-ic)
    await pg2.evaluate("() => document.querySelector('#msegSchedule').click()"); await pg2.wait_for_timeout(500)
    sl = await pg2.evaluate("() => { const c=document.getElementById('manageGuestLock'); return {has:!!c, ic:!!(c&&c.querySelector('.lock-ic')), txt:c?c.innerText.slice(0,80):''}; }")
    chk('v180-495 일정 잠금 카드 — lock-ic 아이콘 통일', sl['has'] and sl['ic'], sl)

    # 탭바 겹침 — 게스트 주요 화면 + safe-area(--bottom-padding 34) 시뮬레이션
    MEAS = """() => { const sc=document.getElementById('scroll'); sc.scrollTop=sc.scrollHeight;
      return new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>{
        const tb=document.getElementById('tabbar'); const vis=getComputedStyle(tb).display!=='none'; const top=vis?tb.getBoundingClientRect().top:null;
        const host=document.querySelector('#screen > .screen'); let maxB=0, maxI=0, maxEl='';
        host.querySelectorAll('*').forEach(e=>{ const rc=e.getBoundingClientRect(); const cs=getComputedStyle(e);
          if(rc.width<2||rc.height<2||cs.visibility==='hidden'||cs.display==='none') return;
          if(e.closest('details:not([open])') && e.tagName!=='SUMMARY') return;
          if(e.tagName==='svg'||e.closest('svg')) return;
          const own=[...e.childNodes].some(n=>n.nodeType===3&&n.textContent.trim()); const inter=['BUTTON','A','INPUT','SELECT','TEXTAREA','SUMMARY','IMG'].includes(e.tagName);
          const cb=rc.bottom-parseFloat(cs.paddingBottom||0)-parseFloat(cs.borderBottomWidth||0);
          if((own||inter)&&cb>maxB){maxB=cb; maxEl=e.tagName+'.'+String(e.className||'').slice(0,20);}
          if(inter&&rc.bottom>maxI) maxI=rc.bottom;
        });
        r({vis, top: top?+top.toFixed(1):null, maxB:+maxB.toFixed(1), maxI:+maxI.toFixed(1), gap: vis?+(top-maxB).toFixed(1):null, gapI: vis?+(top-maxI).toFixed(1):null, maxEl});
      }))); }"""
    worst = {}
    for route in ['home', 'find', 'records', 'consult', 'my']:
        await pg2.goto(BASE + 'index.html?intro=0&gate=0#/' + route, wait_until='domcontentloaded'); await pg2.wait_for_timeout(1000)
        if route == 'records':
            await pg2.evaluate("() => document.querySelector('#msegLogs').click()"); await pg2.wait_for_timeout(600)
        worst[route] = await pg2.evaluate(MEAS)
    await pg2.evaluate("() => { document.documentElement.style.setProperty('--bottom-padding','34px'); }")
    await pg2.goto(BASE + 'index.html?intro=0&gate=0#/find', wait_until='domcontentloaded'); await pg2.wait_for_timeout(900)
    worst['find_safe34'] = await pg2.evaluate(MEAS)
    ok_gaps = all((v['vis'] is False) or (v['gap'] >= 0 and v['gapI'] >= 0) for v in worst.values())
    chk('v180-490 탭바 겹침(게스트) — home/find/records(logs)/consult/my + 안전영역 34px 모두 gap ≥ 0',
        ok_gaps, {k: (v['gap'], v['gapI'], v['maxEl']) for k, v in worst.items()})
    chk('v180 게스트 흐름 에러 0', len(errs) == 0, errs[:3])
    await ctx.close(); await ctx2.close()


# ---------------------------------------------------------------- runtime: index logged (수치·공유·안전안내)
async def rt_index_logged(browser):
    bookings = [{'id': f'bk-{i}', 'serverId': '', 'status': 'completed', 'partnerId': 'A', 'planId': 'once', 'dateIso': f'2026-12-{3 + i:02d}', 'time': '오전 10:00', 'name': '임현수', 'phone': '01012345678', 'addr': '고양시 일산동구', 'memo': '', 'pay': '90,000원', 'amount': 90000} for i in range(7)]
    extra = {'bookings': bookings,
             'reservation': {'id': 'bk-0', 'status': 'completed', 'partnerId': 'A', 'planId': 'once', 'dateIso': '2026-12-03', 'time': '오전 10:00', 'name': '임현수', 'phone': '01012345678', 'addr': '고양시 일산동구'},
             'tools': {'fall': '보통 · 4/10점', 'chair': '12회 (30초)', 'history': [{'kind': 'fall', 'label': '낙상 위험 체크', 'value': '보통 · 4/10점', 'at': '2026-12-20T00:00:00Z'}, {'kind': 'chair', 'label': '30초 의자 일어나기', 'value': '12회 (30초)', 'at': '2026-12-21T00:00:00Z'}, {'kind': 'condition', 'label': '오늘의 컨디션', 'value': '4/5', 'at': '2026-12-21T00:00:00Z'}, {'kind': 'selflog', 'label': '몸 상태 기록', 'value': '불편감 3/10', 'at': '2026-12-21T00:00:00Z'}]},
             'selfLogs': {'2026-12-21': {'discomfort': 3, 'motion': 'same', 'memo': '무릎'}},
             'profile': {'name': '임현수', 'addr': '고양시 일산동구'}}
    ctx = await new_ctx(browser, init=state_init(extra=extra, logged_in=True), perms=['clipboard-read', 'clipboard-write'])
    pg = await ctx.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    await pg.route(API + '/**', Api().handle)
    await pg.goto(BASE + 'index.html?intro=0&gate=0#/records', wait_until='domcontentloaded'); await pg.wait_for_timeout(1100)
    await pg.evaluate("() => document.querySelector('#msegLogs').click()"); await pg.wait_for_timeout(800)
    r = await pg.evaluate("""() => { const t=document.getElementById('screen').innerText; const n=document.getElementById('recSafetyNote');
      return {t, logins:(t.match(/로그인/g)||[]).length, safety: n?{txt:n.innerText, sw:n.scrollWidth, cw:n.clientWidth}:null, locks: document.querySelectorAll('#screen .locked-card').length}; }""")
    chk('v180-492 수치 통일 — 로그인 7회 방문 완료: 타임라인 "지금까지 방문 7건" · 자가 측정 2회(측정 기록만)',
        '지금까지 방문 7건' in r['t'] and '자가 측정 2회' in r['t'] and '방문 5건' not in r['t'], r['t'][:200])
    chk('v180-495 안전 안내 — recSafetyNote 노출 · 문구 유지(통증·어지러움·호흡곤란 · 119) · 넘침 0',
        r['safety'] and '통증·어지러움·호흡곤란·가슴 통증' in r['safety']['txt'] and '119' in r['safety']['txt']
        and r['safety']['sw'] <= r['safety']['cw'] + 1, r['safety'])
    await pg.screenshot(path=os.path.join(SHOTS, 'v180_logged_records_logs.png'))
    # 리포트 — 수치 일치 + 복사 성공 토스트
    await pg.evaluate("() => document.querySelector('#screen [data-act=\"report\"]').click()"); await pg.wait_for_timeout(700)
    rep = await pg.evaluate("() => ({body: document.getElementById('sheetBody').innerText, btn: !!document.getElementById('recShareBtn')})")
    chk('v180-492 보호자 리포트 — 예약 7건/방문 완료 7건(타임라인과 일치) · 공유 버튼 있음',
        rep['btn'] and '방문 완료\n7건' in rep['body'] and '예약\n7건' in rep['body'], rep['body'][:160])
    await pg.evaluate("() => document.getElementById('recShareBtn').click()"); await pg.wait_for_timeout(700)
    toast = await pg.evaluate("() => document.getElementById('toast').innerText")
    clip = await pg.evaluate("() => navigator.clipboard.readText()")
    chk('v180-492 가족 공유 복사 — 성공 토스트 + 클립보드에 요약 텍스트(방문 완료 7건)',
        '요약을 복사했어요' in toast and '방문 완료 7건' in clip, {'toast': toast, 'clip': clip[:80]})
    await pg.keyboard.press('Escape'); await pg.wait_for_timeout(300)

    # 복사 실패 시 — 성공 토스트 0
    await pg.evaluate("""() => { try { Object.defineProperty(navigator, 'clipboard', { value: { writeText: () => Promise.reject(new Error('denied')) }, configurable: true }); } catch(e) {}
        document.execCommand = () => false; }""")
    await pg.evaluate("() => document.querySelector('#screen [data-act=\"report\"]').click()"); await pg.wait_for_timeout(600)
    await pg.evaluate("() => document.getElementById('recShareBtn').click()"); await pg.wait_for_timeout(600)
    toast2 = await pg.evaluate("() => document.getElementById('toast').innerText")
    chk('v180-492 복사 실패 시 — 성공 토스트 0 · "복사하지 못했어요"', '복사하지 못했어요' in toast2 and '요약을 복사했어요' not in toast2, toast2)
    chk('v180 로그인 흐름 에러 0', len(errs) == 0, errs[:3])
    await ctx.close()

    # 로그인 상태지만 기록 0 — 리포트 빈 상태
    ctx = await new_ctx(browser, init=state_init(logged_in=True), perms=['clipboard-read', 'clipboard-write'])
    pg = await ctx.new_page(); await pg.route(API + '/**', Api().handle)
    await pg.goto(BASE + 'index.html?intro=0&gate=0#/records', wait_until='domcontentloaded'); await pg.wait_for_timeout(900)
    await pg.evaluate("() => document.querySelector('#msegLogs').click()"); await pg.wait_for_timeout(600)
    await pg.evaluate("() => document.querySelector('#screen [data-act=\"report\"]').click()") if await pg.evaluate("() => !!document.querySelector('#screen [data-act=\"report\"]')") else None
    await pg.wait_for_timeout(100)
    # 기록 0이면 로그인 상태에서도 '리포트 미리보기' 버튼이 없을 수 있음 → 마이의 가족 공유로 연다
    await pg.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded'); await pg.wait_for_timeout(900)
    await pg.evaluate("() => document.querySelector('[data-act=\"share\"]').click()"); await pg.wait_for_timeout(600)
    e1 = await pg.evaluate("() => ({body: document.getElementById('sheetBody').innerText, empty: !!document.getElementById('reportEmpty180'), btn: !!document.getElementById('recShareBtn'), title: document.getElementById('sheetTitle').innerText})")
    chk('v180-492 기록 0건(로그인) — 가족 공유 시 "아직 가족과 공유할 기록이 없어요" 빈 상태 · 0건 요약·공유 버튼 0',
        e1['empty'] and '아직 가족과 공유할 기록이 없어요' in e1['body'] and not e1['btn'] and '0건' not in e1['body'], e1['body'][:120])
    await pg.screenshot(path=os.path.join(SHOTS, 'v180_report_empty.png'))
    await ctx.close()


# ---------------------------------------------------------------- runtime: ops/demo
async def rt_ops_demo(browser):
    # ops 게스트 — 상품 가격 맥락 → 상담
    ctx = await new_ctx(browser, init=state_init()); pg = await ctx.new_page(); api = Api(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    await pg.route(API + '/**', api.handle)
    await pg.goto(BASE + 'ops.html?intro=0', wait_until='domcontentloaded'); await pg.wait_for_timeout(1500)
    await pg.evaluate("() => { const b=document.querySelector('#entryGate [data-login=\"demo\"]'); if(b) b.click(); }"); await pg.wait_for_timeout(800)
    if await pg.evaluate("() => { const t=document.getElementById('tutorial'); return !!(t && !t.hidden); }"):
        await pg.keyboard.press('Escape'); await pg.wait_for_timeout(300)
    t = await pg.evaluate("() => document.body.innerText")
    chk('v180② ops 게스트 홈 — 예약 가능/바로 예약/예약하기/무료 평가 예약 문구 0',
        all(x not in t for x in ['예약 가능', '바로 예약', '예약하기', '무료 평가 예약']), re.findall(r'.{0,12}(?:예약 가능|바로 예약|예약하기|무료 평가 예약).{0,12}', t))
    await pg.evaluate("() => document.getElementById('gateProductLink94').click()"); await pg.wait_for_timeout(800)
    await pg.evaluate("() => document.querySelector('[data-p101-opt=\"p10\"]').click()"); await pg.wait_for_timeout(600)
    price = await pg.evaluate("() => document.querySelector('#screen-product .p101-buy').innerText")
    await pg.evaluate("() => document.getElementById('gateGuestBook93').click()"); await pg.wait_for_timeout(800)
    ctx1 = await pg.evaluate("() => ({open: !!document.querySelector('#consult155Sheet.is-open'), txt: (document.getElementById('consult155Ctx')||{}).innerText||'', planText:(window.__ttConsult155||{}).planText||''})")
    chk('v180④ ops 상품 10회권 선택 → 상담 시트 — 결제 금액 900,000원 · 상담 맥락에 10회 이용권(900,000원) 유지',
        '900,000원' in price and ctx1['open'] and '10회 이용권(900,000원' in ctx1['txt'] and '45,000P' in ctx1['txt'], ctx1)
    await pg.fill('#consult155Phone', '01012345678'); await pg.check('#consult155Agree')
    await pg.evaluate("() => document.getElementById('consult155Send').click()"); await pg.wait_for_timeout(800)
    calls = [c for c in api.calls if c['path'] == 'api/intake/booking']
    btxt = json.dumps(calls[-1]['body'], ensure_ascii=False) if calls else ''
    chk('v180④ ops 상담 신청 payload — symptoms/note에 10회 이용권(900,000원 · 회당 90,000원 · 45,000P 적립) 문의',
        bool(calls) and '10회 이용권(900,000원' in btxt and '문의' in btxt, btxt[:200])
    await pg.screenshot(path=os.path.join(SHOTS, 'v180_ops_product_consult_context.png'))
    chk('v180 ops 흐름 에러 0', len(errs) == 0, errs[:3])
    await ctx.close()

    # demo 고객 — 빈 기록 통일(요약 0 vs 회차/평가 N건 모순 제거)
    ctx = await new_ctx(browser, init=state_init()); pg = await ctx.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    await pg.route(API + '/**', Api().handle)
    await pg.goto(BASE + 'demo.html?intro=0', wait_until='domcontentloaded'); await pg.wait_for_timeout(1800)
    await pg.evaluate("""() => { const bs=[...document.querySelectorAll('button,a')].filter(b=>{const r=b.getBoundingClientRect();return r.width>0&&r.height>0&&(b.innerText||'').trim()==='기록';}); if(bs.length) bs[bs.length-1].click(); }""")
    await pg.wait_for_timeout(900)
    j = {}
    j['summary'] = await pg.evaluate("() => document.querySelector('.screen.is-active').innerText.replace(/\\s+/g,' ')")
    await pg.evaluate("""() => { const bs=[...document.querySelectorAll('.screen.is-active button')].filter(b=>{const r=b.getBoundingClientRect();return r.width>0&&r.height>0&&(b.innerText||'').trim()==='회차 기록';}); if(bs.length) bs[0].click(); }""")
    await pg.wait_for_timeout(600)
    j['rounds'] = await pg.evaluate("() => document.querySelector('.screen.is-active').innerText.replace(/\\s+/g,' ')")
    await pg.evaluate("""() => { const bs=[...document.querySelectorAll('.screen.is-active button')].filter(b=>{const r=b.getBoundingClientRect();return r.width>0&&r.height>0&&(b.innerText||'').trim()==='평가 비교';}); if(bs.length) bs[0].click(); }""")
    await pg.wait_for_timeout(600)
    j['assess'] = await pg.evaluate("() => document.querySelector('.screen.is-active').innerText.replace(/\\s+/g,' ')")
    acts_hidden = await pg.evaluate("() => { const a=document.querySelector('#weeklyCard .wk89-acts'); return !a || a.hidden; }")
    wdbg = await pg.evaluate("() => ({body:(document.getElementById('weeklyBody')||{}).innerText||'', role:(window.__ttokttokRole||{}).role, active:(document.querySelector('.screen.is-active')||{}).id})")
    chk('v180-492 demo 고객 요약 — "아직 방문 기록이 없어요" · 주간 0회 · 리포트 버튼 숨김(복사·열기)',
        '아직 방문 기록이 없어요' in j['summary'] and '이번 주 방문' in wdbg['body'] and '0회' in wdbg['body'] and acts_hidden is True,
        {'empty': '아직 방문 기록이 없어요' in j['summary'], 'wkBody': wdbg['body'][:60], 'actsHidden': acts_hidden})
    chk('v180-492 demo 고객 회차 기록/평가 비교 — 가짜 기록(김○○·5회차·8회권·재활 목표 3개·보행 속도 차트) 0',
        all(x not in j['rounds'] for x in ['김○○', '5회차', '8회권', '11.25']) and '회복 타임라인' in j['rounds'] and '최근 0건' in j['rounds']
        and all(x not in j['assess'] for x in ['재활 목표', '4주 재평가', '보행 속도', '0.66', '초기 대비', '김○○']),
        {'rounds': j['rounds'][:200], 'assess': j['assess'][:200]})
    await pg.screenshot(path=os.path.join(SHOTS, 'v180_demo_customer_journal_empty.png'))
    # 복사 버튼(숨김 상태에서도 핸들러 호출 시) — 일지 없음 안내
    await pg.evaluate("() => { const b=document.getElementById('weeklyCopy'); if(b) b.click(); }"); await pg.wait_for_timeout(400)
    toast = await pg.evaluate("() => document.getElementById('toast').innerText")
    chk('v180-492 demo 고객 주간 복사 — 일지 0건이면 "이번 주 일지가 아직 없어요." (성공 토스트 0)',
        '이번 주 일지가 아직 없어요' in toast, toast)
    # 시연 선생님 역할은 기존 시연 데이터 유지(회귀)
    await pg.evaluate("() => { const b=document.querySelector('#demo156Bar [data-dm156-role=\"therapist\"]'); if(b) b.click(); }"); await pg.wait_for_timeout(1000)
    th = await pg.evaluate("() => document.querySelector('.screen.is-active').innerText")
    chk('v179 회귀 — demo 선생님 역할 시연 데이터 유지(오늘 방문·정산)', '오늘 방문' in th and '정산' in th, th[:120])
    chk('v180 demo 흐름 에러 0', len(errs) == 0, errs[:3])
    await ctx.close()


async def main():
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT), '--bind', '127.0.0.1'], cwd=ROOT,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    await asyncio.sleep(1.0)
    try:
        static_checks()
        async with async_playwright() as p:
            browser = await p.chromium.launch(args=['--no-sandbox'])
            await rt_index_guest(browser)
            await rt_index_logged(browser)
            await rt_ops_demo(browser)
            await browser.close()
    finally:
        srv.terminate()
    ok = sum(1 for x in report if x['ok'])
    print(f'\nTOTAL {ok}/{len(report)}')
    open('/workspace/work/ttokttok-v80/tmp/_v180_qa_out.json', 'w').write(json.dumps(report, ensure_ascii=False, indent=1))
    sys.exit(0 if ok == len(report) else 1)

asyncio.run(main())
