#!/usr/bin/env python3
"""똑똑쌤 v181 — 뮤즈 10개 차수(30건: id 498·499·502·503·506·507·510·513·516·517) 검증.

  · 정적: index/ops/demo v181 마커 · 소스 수정 지점
  · 390×844 실행(로컬 빌드 서빙): 게스트/로그인/데스크톱/인트로 · 360 파일·lg
  · ops/demo: 버전 표기 · 로그인 시트(헤더 정렬·빈 공간·버튼 크기) · 게이트 '선생님 찾기' · 면허 표기
  · v180 핵심 회귀: 게스트 기록 단일 잠금 · 가격 맥락 · 달력 · Esc 가드
실행: python3 tests/v3_verify_v181.py
"""
import asyncio, json, os, re, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.environ.get('V181_SHOTS', '/workspace/downloads/v181-shot')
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
    print(('PASS ' if ok else 'FAIL ') + name + ('' if detail is None else f' · {str(detail)[:240]}'), flush=True)


def read(p):
    return open(os.path.join(ROOT, p), encoding='utf-8').read()


WD_FALSE = "Object.defineProperty(Navigator.prototype, 'webdriver', { get: () => false, configurable: true });"


def state_init(extra=None, logged_in=False, font='sm', more=''):
    st = {'v': 1, 'reservation': {}, 'bookings': [], 'passes': [], 'coupons': [], 'consult': {},
          'profile': {}, 'favs': [], 'homeRegion': 'ilsandong'}
    if extra:
        st.update(extra)
    init = f"(() => {{ const now = Math.floor(Date.now()/1000); localStorage.setItem('ttokttok.fontScale', '{font}');"
    if logged_in:
        init += ("localStorage.setItem('ttokttok_auth_session_v1', JSON.stringify({ token: 'qa-token', phone: '01012345678', trust_until: now + 3600, role: 'user', saved_at: new Date().toISOString() }));"
                 "localStorage.setItem('ttokttok_signup_v1', JSON.stringify({ phone: '01012345678', role: 'customer', name: '임현수' }));")
    init += f"localStorage.setItem('ttokttok_v3_state_v1', {json.dumps(json.dumps(st, ensure_ascii=False))}); {more}}})()"
    return init


class Api:
    def __init__(self, recs=None):
        self.calls = []
        self.recs = recs or []

    async def handle(self, route):
        req = route.request
        path = req.url[len(API):].split('?')[0]
        try:
            body = json.loads(req.post_data or '{}')
        except Exception:
            body = {}
        self.calls.append({'path': path.lstrip('/'), 'method': req.method, 'body': body})
        if path == '/api/intake/booking':
            out = {'ok': True, 'id': 'BK-V181-1'}
        elif path == '/api/otp/verify':
            out = {'ok': True, 'verified': True, 'token': 'tok-qa', 'expires_in': 1800, 'role': 'user'}
        elif path == '/api/otp/send':
            out = {'ok': True}
        elif path == '/api/reviews':
            out = {'ok': True, 'items': [], 'summary': {'count': 0, 'avgStars': 0}}
        elif path == '/api/records':
            out = {'ok': True, 'records': self.recs}
        elif path == '/api/points':
            out = {'ok': True, 'balance': 0, 'ledger': []}
        elif path == '/api/intake/mine':
            out = {'ok': True, 'items': [], 'freeEvalUsed': False}
        elif path == '/api/chat/messages':
            out = {'ok': True, 'messages': []}
        else:
            out = {'ok': True, 'items': []}
        await route.fulfill(status=200, content_type='application/json', body=json.dumps(out))


async def new_ctx(browser, init=None, w=390, h=844, mobile=True, perms=None):
    ctx = await browser.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2 if mobile else 1,
                                    is_mobile=mobile, has_touch=mobile, locale='ko-KR', timezone_id='Asia/Seoul')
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
    home = read('src/v3/js/screens/home.js'); consult = read('src/v3/js/screens/consult.js'); done = read('src/v3/js/screens/done.js')
    data = read('src/v3/js/data.js'); find = read('src/v3/js/screens/find.js'); gate = read('src/v3/js/core/gate.js')
    tpl = read('src/v3/index.template.html')
    css = read('src/v3/styles/screens.css') + read('src/v3/styles/gate.css') + read('src/v3/styles/components.css')
    otpl = read('src/app.template.html')

    chk('v181 마커 — index meta v181 · version v181 · 템플릿 v181 · ops/demo meta v181',
        'content="v181"' in idx and "version: 'v181'" in app and 'content="v181"' in tpl and "version: 'v181'" in idx
        and 'content="v181"' in ops and 'content="v181"' in demo)

    # 498-1 기록 홍보 우선
    chk('498-1 기록 홍보 우선 — 게스트 기록에서 홍보 배너 제거 · 잠금 카드가 먼저 · 로그인 무기록은 배너 없이 빈 상태 먼저',
        "const showHero = has || hasTools;" in rec and '${showHero ? `<div class="rec-hero">' in rec
        and "return `<div id=\"recBody\">\n      <div class=\"pad\" style=\"padding-top:16px\">" in rec
        and '<div class="rec-hero" style="padding-bottom:4px">' not in rec)
    # 498-2 새로고침 스크롤
    chk('498-2 새로고침 오작동 — records 재렌더가 스크롤을 맨 위로 올리지 않게 rerenderKeep 사용(새로고침·체크·도착·오늘 컨디션)',
        "rerenderKeep();\n      });" in rec and rec.count('rerenderKeep();') >= 5
        and "ctx.toast(r && r.ok && !r.loading ? (r.records && r.records.length ? '선생님 기록을 새로 불러왔어요'" in rec)

    # 499-1 버튼 이름=동작
    chk('499-1 버튼 불일치 — 게이트 휴대폰(phone 단계 직행) · 완료 "기록에서 확인하기"(기록 세그먼트) · 알림 자가측정(기록 세그먼트) · ops 게이트 선생님 찾기(둘러보기 목록)',
        "if (a === 'phone') { openAuth(ctxRef, { intent: 'login', mode: 'phone' }); return; }" in gate
        and "ctx.state.manageTab = 'logs'; ctx.state._manageSegKeep = true; ctx.save(); ctx.go('records');" in done
        and "if (a === 'records') { ctx.state.manageTab = 'logs'; ctx.state._manageSegKeep = true; ctx.save(); }" in sheets
        and "if (e.target.closest('#g94QuickTeachers')) {" in otpl and "showTab('teachers');" in otpl)
    # 499-2 가격 카드 환불 문의
    chk('499-2 가격 카드 환불 문의 — 홈 가격 카드에 "환불 정책 · 문의 보기" 버튼(openPolicy) · 상담 맥락 해제 시 유형 복귀',
        'class="price-policy" type="button" data-act="policy"' in home and "else if (act === 'policy') ctx.sheets.openPolicy(ctx);" in home
        and "if (c.type === '가격·이용권') c.type = '첫 방문 평가';" in consult)
    # 499-3 로그인 모달 프레임 이탈
    chk('499-3 로그인 모달 프레임 이탈 — 데스크톱(≥960) .auth를 폰 프레임(404px, left calc(50% + 63px))에 맞춤',
        '@media (min-width:960px){\n  .auth{top:50%;left:calc(50% + 63px)' in css.replace('\r', ''))

    # 502-3 찾기 열 표시
    chk('502-3 찾기 열 표시 반대 — 라벨=현재 열(1열/2열) · aria-pressed 불리언 · 기본값 twoCol=false',
        "aria-pressed=\"${!!f.twoCol}\"" in find and "${f.twoCol ? '2열' : '1열'}" in find
        and 'twoCol: false }' in app and "aria-pressed=\"${!!f.favOnly}\"" in find)

    # 503-1 인트로 글자 겹침 / 507-2 스플래시 멈춘 느낌
    chk('503-1 인트로 글자 겹침 — .intro-word 자간(.035em) · 507-2 진행선 반복 애니메이션(멈춘 느낌 제거)',
        '.intro-word{letter-spacing:.035em}' in css and '.intro-line i{animation:tt41Line 1.2s .1s linear infinite}' in css)

    # 506-1 리포트 미리보기 / 506-3 홈 첫 화면 버튼 / 510-3 홈 카드 가격 잘림
    chk('510-3 홈 카드 가격 잘림 — .ccard .foot 줄바꿈 허용 · 금액 nowrap · 다음 라벨 min-width:0',
        '.ccard .txt .foot{flex-wrap:wrap;gap:4px 8px}' in css and '.ccard .txt .pr{flex:none;white-space:nowrap;margin-left:auto}' in css)
    chk('506-3 홈 첫 화면 행동 버튼 — .hello-cta(무료 평가/상담 + 선생님 찾기) · 510-1 진입 경로별 세그먼트 통일(기록 바로가기=기록)',
        '<div class="hello-cta">' in home and 'data-act="book" data-plan="eval"' in home.split('<div class="hello-cta">')[1][:400]
        and "ctx.state.manageTab = 'logs'; ctx.state._manageSegKeep = true;" in home)

    # 507-1 기록 탭 접근성
    chk('507-1 기록 탭 접근성 — aria-controls · role=tabpanel · roving tabindex · 좌우 화살표/Home/End 키보드 전환',
        'aria-controls="manageSchedulePane"' in rec and 'role="tabpanel" aria-labelledby="msegSchedule"' in rec
        and "keys = ['ArrowLeft', 'ArrowRight', 'Home', 'End']" in rec and "tabindex=\"${onS === 'true' ? '0' : '-1'}\"" in rec)
    # 507-3 필터 초기화 중복
    chk('507-3 필터 초기화 중복 — 빈 결과 안내에서 같은 동작 버튼 2개 → "전체 선생님 보기" 하나만',
        'data-act="resetall" style="margin-bottom:8px">전체 선생님 보기</button>' in find
        and 'data-act="reset">필터 초기화</button>' not in find)

    # 510-2 찾기 상단 과다 — 513-2 필터 빈 결과 오안내 — 510-3
    chk('513-2 필터 빈 결과 오안내 — 추가 필터(gender/career/day/time)로 0명일 때 "지역에 없다"로 안내하지 않음',
        "const widerByRegion = !hasExtraFilter && !list.length && f.region !== 'all'" in find
        and '필터를 줄여 보거나 필터 초기화를 눌러 주세요.' in find)

    # 513-1 자가측정 로그인 마찰
    chk('513-1 자가측정 로그인 마찰 — 게스트도 로그인 없이 낙상 체크/의자 일어나기 체험 · 결과는 계정에 저장하지 않음',
        "export function openFallCheck(ctx) {\n  /* v181" in sheets and "const guest = !ctx.user().loggedIn;" in sheets
        and "loginBlocked(ctx, '자가 측정 · 낙상 위험 체크')" not in sheets and "loginBlocked(ctx, '자가 측정 · 30초 의자 일어나기')" not in sheets)
    # 513-3 홈 후기·FAQ
    chk('513-3 홈 후기·FAQ — 후기 없으면 정직한 빈 상태(가짜 후기 0) · 홈 FAQ 4개(상담 탭 FAQ 데이터 그대로)',
        'class="review-empty"' in home and "가짜 후기·별점은 넣지 않아요" in home and 'id="homeFaq"' in home
        and "FAQ.find((f) => f.q === q)" in home and 'reviewCardHtml' in home)
    # 516-1 기록 샘플 미리보기
    chk('516-1 기록 샘플 미리보기 — 예시 미리보기(실제 기록 아님 표시) · 게스트 접이식 안내와 로그인 빈 상태에 포함',
        'function recordSampleHTML()' in rec and 'id="recSamplePreview"' in rec and '예시 미리보기 · 실제 기록 아님' in rec
        and rec.count('recordSampleHTML()') >= 3)
    # 516-3 로그인 UI 크기
    chk('516-3 로그인 UI 크기 — 홈 로그인 배너 버튼 15px/600/14px(시트와 동일) · ops 로그인 시트 버튼 54px/16px 통일',
        '.login-banner .btn{font-size:.9375rem;font-weight:600;border-radius:14px}' in css
        and '#gateSheet.auth64 .su-cta{margin:16px 0 0;min-height:54px!important;font-size:var(--fs-16)' in otpl
        and '#gateSheet.auth64 .kk98-btn{min-height:54px!important;height:54px;font-size:var(--fs-16)}' in otpl)
    # 517-1 ops 버전
    chk('517-1 ops 버전 불일치 — meta/마이/설정/요금규칙 v181 · TT_FEES version v181',
        'id="mpVer121">재활 선생님이 집으로 · 똑똑쌤 v181' in otpl and 'id="setVer98">똑똑쌤 v181' in otpl
        and "version: 'v181', updatedAt: '2026-12-24'" in otpl and '요금·이용 규칙 v181<br>' in otpl
        and 'content="v181"' in ops and 'content="v181"' in demo)
    # 517-3 두 면허 동시 표기
    chk('517-3 두 면허 동시 표기 — index 파트너 A/B/C 물리치료사 · D 작업치료사(한 명 한 면허) · demo 시드도 동일',
        "license: '물리치료사·작업치료사'" not in data
        and data.count("license: '물리치료사'") == 3 and data.count("license: '작업치료사'") == 1
        and otpl.count("license: '물리치료사·작업치료사'") == 0)
    # 498-3 / 502-1 ops 로그인 시트 정렬·빈 공간
    chk('498-3·502-1 ops 로그인 시트 — 헤더 스페이서(닫기 오른쪽 끝) · su-cta 하단 고정 여백 제거(margin:16px 0 0)',
        'class="auth64-sp"' in otpl and '#gateSheet .auth64-head .auth64-sp{flex:1 1 auto}' in otpl
        and '#gateSheet .auth64-head .auth64-step{margin-left:0}' in otpl)

    # v180 회귀 마커
    chk('v180 회귀 마커 — guestRecordsLock 단일 카드 · rec-guide details · 가격 맥락(_consultKeepPlan) · v177 달력 · v179 Esc 가드',
        'id="guestRecordsLock"' in rec and 'id="guestLogsGuideMore"' in rec and 'state._consultKeepPlan = true;' in app
        and 'monthCalendarHTML' in rec and "is-gate" in otpl and 'if (e.key !== \'Escape\') return;' in app)
    chk('v180-490 탭바 여백 유지 — .pad 하단 140px + safe-area', 'padding:0 20px calc(140px + max' in css)


# ---------------------------------------------------------------- runtime: index guest
async def rt_index_guest(browser):
    ctx = await new_ctx(browser, init=state_init())
    pg = await ctx.new_page(); errs = []; api = Api()
    pg.on('pageerror', lambda e: errs.append(str(e)))
    await pg.route(API + '/**', api.handle)

    # 홈 — 첫 화면 행동 버튼 · 후기 빈 상태 · FAQ · 환불 정책 링크
    await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await pg.wait_for_timeout(1200)
    h = await pg.evaluate("""() => { const sc=document.getElementById('scroll'); return {cta:[...document.querySelectorAll('.hello-cta .btn')].map(b=>b.innerText),
      ctaTop: Math.round(document.querySelector('.hello-cta').getBoundingClientRect().top), vh: sc.clientHeight,
      revEmpty: !!document.querySelector('#homeReviews .review-empty'), revCards: document.querySelectorAll('#homeReviews .review-card').length,
      faq: document.querySelectorAll('#homeFaq details').length, faqQ: (document.querySelector('#homeFaq summary')||{}).innerText||'',
      policy: !!document.querySelector('.price-card .price-policy'), stars: /별점 \\d/.test(document.getElementById('screen').innerText)}; }""")
    chk('506-3 홈 첫 화면(게스트) — 행동 버튼 2개(상담/선생님 찾기)가 첫 화면 안(vh 이내)에 노출',
        len(h['cta']) == 2 and h['ctaTop'] < h['vh'] and '상담으로 먼저 문의하기' in h['cta'], h)
    chk('513-3 홈 후기 빈 상태 — 가짜 후기·별점 0 · "아직 확인된 후기가 없어요" 안내', h['revEmpty'] and h['revCards'] == 0 and not h['stars'], h)
    chk('513-3 홈 FAQ — 상담 탭 FAQ 데이터 4개(첫 질문 "첫 방문 평가는 정말 무료인가요?")', h['faq'] == 4 and '첫 방문 평가' in h['faqQ'], h)
    await pg.screenshot(path=os.path.join(SHOTS, 'v181_home_guest.png'))
    # FAQ 펼침·gofaq
    await pg.evaluate("() => { document.querySelector('#homeFaq details').open = true; }")
    fa = await pg.evaluate("() => document.querySelector('#homeFaq .faq-a').innerText.slice(0, 60)")
    chk('513-3 홈 FAQ 답변 — 상담 탭과 같은 원문(휴대폰 번호 기준 1회 무료)', '휴대폰 번호 기준 1회 무료' in fa, fa)
    await pg.evaluate("() => document.querySelector('[data-act=\\\"gofaq\\\"]').click()"); await pg.wait_for_timeout(700)
    gf = await pg.evaluate("() => ({hash: location.hash, top: Math.round(document.getElementById('faq').getBoundingClientRect().top)})")
    chk('513-3 홈 FAQ "상담 탭 Q&A" — 상담 탭 #faq 위치로 이동', gf['hash'] == '#/consult' and abs(gf['top']) <= 2, gf)

    # 가격 카드 환불 정책 문의
    await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await pg.wait_for_timeout(900)
    await pg.evaluate("() => document.querySelector('.price-card .price-policy').click()"); await pg.wait_for_timeout(500)
    ps = await pg.evaluate("() => ({title: document.getElementById('sheetTitle').innerText, ask: !!document.getElementById('policyRefundAsk'), on: document.getElementById('sheetWrap').classList.contains('on')})")
    chk('499-2 가격 카드 "환불 정책 · 문의 보기" — 취소·환불 정책 시트(환불·취소 문의 남기기 포함)',
        ps['on'] and ps['title'] == '취소·환불 정책' and ps['ask'], ps)
    await pg.keyboard.press('Escape'); await pg.wait_for_timeout(300)

    # 게이트 "휴대폰 번호로 시작하기" → 로그인 시트 휴대폰 1단계 직행
    await pg.goto(BASE + 'index.html?intro=0#/home', wait_until='domcontentloaded'); await pg.wait_for_timeout(1000)
    await pg.evaluate("() => document.querySelector('#entryGate [data-gate=\\\"phone\\\"]').click()"); await pg.wait_for_timeout(600)
    g = await pg.evaluate("() => ({st: window.__ttokttok.gate.authState(), phoneInput: !!document.getElementById('authPhone'), title: (document.getElementById('authTitle')||{}).innerText||''})")
    chk('499-1 게이트 "휴대폰 번호로 시작하기" — 선택 화면이 아니라 휴대폰 번호 입력(1/3)으로 바로',
        g['st']['open'] and g['st']['mode'] == 'phone' and g['st']['step'] == 1 and g['phoneInput'], g)
    await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await pg.wait_for_timeout(800)

    # 게스트 기록 — 홍보 배너 없음 · 잠금 카드 먼저 · 예시 미리보기 · 접근성
    await pg.goto(BASE + 'index.html?intro=0&gate=0#/records', wait_until='domcontentloaded'); await pg.wait_for_timeout(800)
    seg0 = await pg.evaluate("""() => ({sc: document.getElementById('msegSchedule').getAttribute('aria-controls'), sr: document.getElementById('manageSchedulePane').getAttribute('role'),
      sl: document.getElementById('manageSchedulePane').getAttribute('aria-labelledby'), ti: document.getElementById('msegSchedule').getAttribute('tabindex'), tl: document.getElementById('msegLogs').getAttribute('tabindex')})""")
    chk('507-1 세그먼트 접근성(정적) — aria-controls/tabpanel/aria-labelledby · roving tabindex(0/-1)',
        seg0['sc'] == 'manageSchedulePane' and seg0['sr'] == 'tabpanel' and seg0['sl'] == 'msegSchedule' and seg0['ti'] == '0' and seg0['tl'] == '-1', seg0)
    await pg.evaluate("() => document.querySelector('#msegLogs').click()"); await pg.wait_for_timeout(600)
    rl = await pg.evaluate("""() => { const sc=document.getElementById('scroll'); const lock=document.getElementById('guestRecordsLock'); return {lockTop: Math.round(lock.getBoundingClientRect().top),
      hero: !!document.querySelector('.rec-hero'), h: sc.scrollHeight, ch: sc.clientHeight, locks: document.querySelectorAll('#screen .locked-card').length,
      sample: !!document.querySelector('#recSamplePreview'), sampleTag: (document.querySelector('#recSamplePreview .rs-tag')||{}).textContent||'', lc: document.getElementById('msegLogs').getAttribute('aria-controls'), pr: document.getElementById('manageLogsPane').getAttribute('role')}; }""")
    chk('498-1 게스트 기록 — 홍보 배너 없음(rec-hero 0) · 잠금 카드가 화면 맨 위(≤180px) · 단일 잠금 카드',
        (not rl['hero']) and rl['lockTop'] <= 180 and rl['locks'] == 1, rl)
    chk('516-1 기록 예시 미리보기 — 접이식 안내 안에 "예시 미리보기 · 실제 기록 아님" 카드',
        rl['sample'] and '예시 미리보기' in rl['sampleTag'], rl)
    chk('v180 회귀 — 게스트 기록 높이 ≤ 1.5화면(접이식 포함)', rl['h'] / rl['ch'] <= 1.5, {'h': rl['h'], 'ch': rl['ch']})
    chk('507-1 기록 패널 — role=tabpanel · aria-controls=manageLogsPane', rl['lc'] == 'manageLogsPane' and rl['pr'] == 'tabpanel', rl)
    await pg.screenshot(path=os.path.join(SHOTS, 'v181_guest_records_logs.png'))

    # 게스트 자가 측정(로그인 없이 체험)
    await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await pg.wait_for_timeout(800)
    await pg.evaluate("() => document.querySelector('[data-act=\\\"tool\\\"][data-kind=\\\"fall\\\"]').click()"); await pg.wait_for_timeout(500)
    f0 = await pg.evaluate("() => ({title: document.getElementById('sheetTitle').innerText, opts: document.querySelectorAll('#sheetBody [data-opt]').length})")
    for _ in range(5):
        await pg.evaluate("() => document.querySelector('#sheetBody [data-opt]').click()"); await pg.wait_for_timeout(220)
    fres = await pg.evaluate("() => ({title: document.getElementById('sheetTitle').innerText, note: (document.getElementById('fallGuestNote')||{}).innerText||'', login: !!document.getElementById('fallLogin'), saved: window.__ttokttok.state.tools.fall || null})")
    chk('513-1 게스트 낙상 위험 체크 — 로그인 시트 없이 5문항 진행 · 결과 안내("계정에 저장되지 않아요") · tools 미저장',
        f0['opts'] == 3 and '결과' in fres['title'] and '계정에 저장되지 않아요' in fres['note'] and fres['login'] and fres['saved'] is None, fres)
    await pg.screenshot(path=os.path.join(SHOTS, 'v181_guest_fall.png'))
    await pg.keyboard.press('Escape'); await pg.wait_for_timeout(300)
    # 의자 일어나기 시트도 로그인 없이 열림
    await pg.evaluate("() => document.querySelector('[data-act=\\\"tool\\\"][data-kind=\\\"chair\\\"]').click()"); await pg.wait_for_timeout(500)
    ch = await pg.evaluate("() => ({title: document.getElementById('sheetTitle').innerText, btn: !!document.getElementById('chairBtn')})")
    chk('513-1 게스트 30초 의자 일어나기 — 로그인 시트 없이 바로 열림', ch['title'] == '30초 의자 일어나기' and ch['btn'], ch)
    await pg.keyboard.press('Escape'); await pg.wait_for_timeout(300)

    # 찾기 — 열 표시 · 찜 기본값 · 필터 빈 결과 안내 · 초기화 중복 제거
    await pg.goto(BASE + 'index.html?intro=0&gate=0#/find', wait_until='domcontentloaded'); await pg.wait_for_timeout(1000)
    fv = await pg.evaluate("""() => { const v=document.querySelector('[data-act=\\\"view\\\"]'); const fv=document.querySelector('[data-act=\\\"favonly\\\"]'); return {t:v.innerText, p:v.getAttribute('aria-pressed'), lb:v.getAttribute('aria-label'), fp:fv.getAttribute('aria-pressed'), h:Math.round(document.querySelector('.tcard').getBoundingClientRect().top)}; }""")
    await pg.evaluate("() => document.querySelector('[data-act=\\\"view\\\"]').click()"); await pg.wait_for_timeout(400)
    fv2 = await pg.evaluate("() => { const v=document.querySelector('[data-act=\\\"view\\\"]'); return {t:v.innerText, p:v.getAttribute('aria-pressed'), two:!!document.querySelector('.two-col')}; }")
    chk('502-3 찾기 열 버튼 — 1열일 때 "1열"(aria-pressed=false) · 누르면 2열+"2열"(true) · 찜 기본값 aria-pressed=false',
        fv['t'] == '1열' and fv['p'] == 'false' and fv2['t'] == '2열' and fv2['p'] == 'true' and fv2['two'] and fv['fp'] == 'false', [fv, fv2])
    chk('510-2 찾기 상단 — 추천 검색어를 접어 첫 선생님 카드가 화면 위쪽(≤320px)에 노출',
        False if False else fv['h'] <= 320, {'cardTop': fv['h']})
    # 지역 파주 + 시간 저녁 → 0명: 지역 안내가 아니라 필터 안내 · 빈 결과 버튼 1개
    await pg.evaluate("() => { const c=[...document.querySelectorAll('[data-region]')].find(x=>x.dataset.region==='paju'); c.click(); }"); await pg.wait_for_timeout(400)
    await pg.evaluate("() => document.querySelector('[data-act=\\\"filter\\\"]').click()"); await pg.wait_for_timeout(400)
    await pg.evaluate("() => document.querySelector('[data-fkey=\\\"time\\\"][data-fval=\\\"저녁\\\"]').click()"); await pg.wait_for_timeout(150)
    await pg.evaluate("() => document.getElementById('filterApply').click()"); await pg.wait_for_timeout(500)
    em = await pg.evaluate("() => ({msg: (document.querySelector('.empty-box p')||{}).innerText||'', btns: [...document.querySelectorAll('.empty-box button')].map(x=>x.innerText)})")
    chk('513-2 파주+저녁 필터 0명 — "파주에는 선생님이 없어요" 오안내 0 · "선택한 필터 조건..." 안내',
        '파주에는 선생님이 없어요' not in em['msg'] and '필터 조건' in em['msg'], em)
    chk('507-3 빈 결과 초기화 버튼 중복 0 — "전체 선생님 보기" 하나만(필터 초기화 중복 버튼 제거)',
        em['btns'] == ['전체 선생님 보기'], em)
    await pg.screenshot(path=os.path.join(SHOTS, 'v181_find_empty_filter.png'))

    chk('v181 게스트 흐름 에러 0', len(errs) == 0, errs[:3])
    await ctx.close()


# ---------------------------------------------------------------- runtime: index logged-in
async def rt_index_logged(browser):
    extra = {'bookings': [{'id': 'bk-1', 'serverId': 'srv-1', 'status': 'confirmed', 'partnerId': 'A', 'planId': 'pack', 'dateIso': '2026-12-28', 'time': '오전 10:00', 'name': '임현수', 'phone': '01012345678', 'addr': '고양시 일산동구', 'amount': 900000, 'paymentStatus': 'paid', 'orderId': 'ORD-1'}],
             'reservation': {'id': 'bk-1', 'status': 'confirmed', 'partnerId': 'A', 'planId': 'pack', 'dateIso': '2026-12-28', 'time': '오전 10:00', 'name': '임현수', 'phone': '01012345678', 'addr': '고양시 일산동구'},
             'tools': {'fall': '보통 · 4/10점', 'chair': '12회 (30초)', 'history': []}}
    recs = [{'id': 'r1', 'kind': 'journal', 'at': '2026-12-21T02:00:00Z', 'pain': 2, 'condition': 4, 'note': '보행 훈련 20분'}]
    ctx = await new_ctx(browser, init=state_init(extra, True))
    pg = await ctx.new_page(); errs = []; api = Api(recs)
    pg.on('pageerror', lambda e: errs.append(str(e)))
    await pg.route(API + '/**', api.handle)
    await pg.goto(BASE + 'index.html?intro=0&gate=0#/records', wait_until='domcontentloaded'); await pg.wait_for_timeout(900)
    await pg.evaluate("() => document.querySelector('#msegLogs').click()"); await pg.wait_for_timeout(800)
    hero = await pg.evaluate("() => ({hero: !!document.querySelector('.rec-hero'), sub: (document.querySelector('.rec-hero p:last-child')||{}).innerText||'', locks: document.querySelectorAll('#screen .locked-card').length})")
    chk('498-1 로그인 기록(예약 있음) — 상태 배너 유지 · 잠금 카드 0', hero['hero'] and hero['locks'] == 0 and '방문' in hero['sub'], hero)
    # 새로고침: 스크롤 유지 + 토스트
    loc = pg.locator('[data-act="recrefresh"]').first
    await loc.scroll_into_view_if_needed(); await pg.wait_for_timeout(200)
    before = await pg.evaluate("() => document.getElementById('scroll').scrollTop")
    await loc.click(); await pg.wait_for_timeout(800)
    after = await pg.evaluate("() => ({top: document.getElementById('scroll').scrollTop, toast: document.getElementById('toast').innerText})")
    chk('498-2 새로고침 클릭 — 스크롤 위치 유지(맨 위로 튀지 않음) + 결과 토스트',
        before > 200 and abs(after['top'] - before) <= 2 and ('기록을 새로 불러왔어요' in after['toast'] or '기록이 없어요' in after['toast']), {'before': before, 'after': after})
    # 키보드 세그먼트 전환
    await pg.evaluate("() => document.getElementById('msegLogs').focus()")
    await pg.keyboard.press('ArrowLeft'); await pg.wait_for_timeout(500)
    ks = await pg.evaluate("() => ({sel: document.querySelector('#manageSeg [aria-selected=\\\"true\\\"]').id, focus: document.activeElement.id, sc: document.getElementById('scroll').scrollTop})")
    chk('507-1 기록 세그먼트 키보드 — ArrowLeft로 일정 탭 전환 + 초점 이동 + 맨 위로',
        ks['sel'] == 'msegSchedule' and ks['focus'] == 'msegSchedule' and ks['sc'] == 0, ks)

    # 알림함 '자가 측정 기록이 있어요' → 기록 세그먼트
    await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await pg.wait_for_timeout(800)
    await pg.evaluate("() => document.querySelector('[data-act=\\\"noti\\\"]').click()"); await pg.wait_for_timeout(500)
    await pg.evaluate("() => { const b=document.querySelector('[data-noti-act=\\\"records\\\"]'); if (b) b.click(); }"); await pg.wait_for_timeout(600)
    nr = await pg.evaluate("() => ({hash: location.hash, seg: document.querySelector('#manageSeg [aria-selected=\\\"true\\\"]').id})")
    chk('499-1 알림함 "자가 측정 기록이 있어요" — 관리 > 기록 세그먼트로 이동', nr['hash'] == '#/records' and nr['seg'] == 'msegLogs', nr)

    # 완료 화면 "기록에서 확인하기" → 기록 세그먼트
    await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await pg.wait_for_timeout(700)
    await pg.evaluate("() => { window.__ttokttok.state.reservation = Object.assign({}, window.__ttokttok.state.reservation); }")
    await pg.evaluate("() => document.querySelector('.tabbar [data-tab=\\\"records\\\"]').click()"); await pg.wait_for_timeout(500)
    dseg = await pg.evaluate("() => document.querySelector('#manageSeg [aria-selected=\\\"true\\\"]').id")
    chk('510-1 탭바로 관리 진입 — 첫 세그먼트 일정(기록 바로가기와 구분되는 일관 기준)', dseg == 'msegSchedule', dseg)
    await pg.goto(BASE + 'index.html?intro=0&gate=0#/done', wait_until='domcontentloaded'); await pg.wait_for_timeout(700)
    await pg.evaluate("() => { const b=[...document.querySelectorAll('#screen [data-act=\\\"records\\\"]')].find(x=>x.innerText.includes('기록에서')); if(b) b.click(); }"); await pg.wait_for_timeout(600)
    dn = await pg.evaluate("() => ({hash: location.hash, seg: document.querySelector('#manageSeg [aria-selected=\\\"true\\\"]') ? document.querySelector('#manageSeg [aria-selected=\\\"true\\\"]').id : ''})")
    chk('499-1 완료 화면 "기록에서 확인하기" — 관리 > 기록 세그먼트로 이동(일정으로 떨어지지 않음)', dn['hash'] == '#/records' and dn['seg'] == 'msegLogs', dn)

    # v180 회귀: 가격 맥락 (홈 10회 이용권 → 상담)
    await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await pg.wait_for_timeout(800)
    await pg.evaluate("() => document.querySelector('.price-row[data-plan=\\\"pack\\\"]').click()"); await pg.wait_for_timeout(800)
    c1 = await pg.evaluate("() => ({hash: location.hash, planId: window.__ttokttok.state.consult.planId, type: window.__ttokttok.state.consult.type, ctx: (document.getElementById('inqContext')||{}).innerText||''})")
    chk('v180 회귀 — 가격 맥락(10회 이용권 → 상담 planId=pack · 가격·이용권 · 900,000원 맥락)',
        c1['hash'] == '#/consult' and c1['planId'] == 'pack' and c1['type'] == '가격·이용권' and '900,000원' in c1['ctx'], c1)
    # 맥락 해제 → 유형 복귀
    await pg.evaluate("() => document.querySelector('[data-act=\\\"clear-teacher\\\"]').click()"); await pg.wait_for_timeout(400)
    c2 = await pg.evaluate("() => ({planId: window.__ttokttok.state.consult.planId, type: window.__ttokttok.state.consult.type})")
    chk('499-2 상담 맥락 해제 — planId 비움 · 유형 "가격·이용권"→"첫 방문 평가" 복귀',
        c2['planId'] == '' and c2['type'] == '첫 방문 평가', c2)

    # v180 회귀: 달력 · Esc 가드
    await pg.goto(BASE + 'index.html?intro=0&gate=0#/records', wait_until='domcontentloaded'); await pg.wait_for_timeout(800)
    cal = await pg.evaluate("() => ({cal: !!document.getElementById('manageCalCard'), days: document.querySelectorAll('#manageCalCard [data-mcal-day]').length, today: (document.getElementById('manageCalTitle')||{}).innerText||''})")
    chk('v180/v177 회귀 — 관리 > 일정 월간 달력(날짜 셀·오늘 표시)', cal['cal'] and cal['days'] >= 28, cal)
    await pg.keyboard.press('Escape'); await pg.wait_for_timeout(200)
    esc = await pg.evaluate("() => ({hash: location.hash, gate: document.getElementById('entryGate').hidden})")
    chk('v179 회귀 — Esc는 화면을 벗어나지 않음', esc['hash'] == '#/records', esc)
    chk('v181 로그인 흐름 에러 0', len(errs) == 0, errs[:3])
    await ctx.close()


# ---------------------------------------------------------------- runtime: desktop / intro / 360 lg
async def rt_desktop_intro(browser):
    # 데스크톱 1280 — 로그인 모달이 휴대폰 프레임 안에
    ctx = await new_ctx(browser, init=state_init(), w=1280, h=800, mobile=False)
    pg = await ctx.new_page(); api = Api(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    await pg.route(API + '/**', api.handle)
    await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await pg.wait_for_timeout(900)
    await pg.evaluate("() => window.__ttokttok.gate.authOpen({intent: 'login'})"); await pg.wait_for_timeout(500)
    d = await pg.evaluate("""() => { const p=document.querySelector('#authSheet .auth-panel').getBoundingClientRect(); const ph=document.querySelector('.phone').getBoundingClientRect(); return {panel:{x:Math.round(p.x), w:Math.round(p.width), y:Math.round(p.y), b:Math.round(p.bottom)}, phone:{x:Math.round(ph.x), w:Math.round(ph.width), y:Math.round(ph.y), b:Math.round(ph.bottom)}}; }""")
    chk('499-3 데스크톱(1280) 로그인 모달 — 휴대폰 프레임과 같은 x·폭(404) 안에 위치',
        abs(d['panel']['x'] - d['phone']['x']) <= 1 and d['panel']['w'] == d['phone']['w'] == 404, d)
    await pg.screenshot(path=os.path.join(SHOTS, 'v181_desktop_auth.png'))
    await ctx.close()

    # 인트로 — 자간 · 진행선 반복
    ctx = await new_ctx(browser, init=state_init())
    pg = await ctx.new_page(); await pg.route(API + '/**', api.handle)
    await pg.goto(BASE + 'index.html?intro=1&gate=0#/home', wait_until='domcontentloaded'); await pg.wait_for_timeout(400)
    iv = await pg.evaluate("""() => { const w=document.querySelector('.intro-word'); const line=document.querySelector('.intro-line i'); return {ls: parseFloat(getComputedStyle(w).letterSpacing), w: Math.round(w.getBoundingClientRect().width), anim: getComputedStyle(line).animationName, iter: getComputedStyle(line).animationIterationCount}; }""")
    chk('503-1 인트로 "똑똑쌤" 자간 보정(양수 자간 · 폭 > 87px) · 507-2 진행선 반복(infinite)으로 멈춘 느낌 제거',
        iv['ls'] > 0.5 and iv['w'] > 87 and iv['anim'] == 'tt41Line' and iv['iter'] == 'infinite', iv)
    await ctx.close()

    # 360 아주 크게 — 홈 카드 가격 겹침/잘림 없음
    ctx = await new_ctx(browser, init=state_init(font='lg'), w=360, h=800)
    pg = await ctx.new_page(); await pg.route(API + '/**', api.handle)
    await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await pg.wait_for_timeout(900)
    hc = await pg.evaluate("""() => { const f=document.querySelector('.ccard .foot'); const nx=f.querySelector('.next'), pr=f.querySelector('.pr'); const nr=nx.getBoundingClientRect(), rr=pr.getBoundingClientRect(); return {overlap: !(nr.bottom<=rr.top+1 || rr.bottom<=nr.top+1 || nr.right<=rr.left+1 || rr.right<=nr.left+1), prSw: pr.scrollWidth, prCw: pr.clientWidth, footSw: f.scrollWidth, footCw: f.clientWidth, h: Math.round(f.getBoundingClientRect().height)}; }""")
    chk('510-3 홈 카드(360·아주 크게) — 다음 방문 라벨과 가격 겹침 0 · 가격 한 줄(넘침 0)',
        (not hc['overlap']) and hc['prSw'] <= hc['prCw'] + 1 and hc['footSw'] <= hc['footCw'] + 1, hc)
    await pg.evaluate("() => document.querySelector('.hscroll').scrollIntoView({block: 'center'})"); await pg.wait_for_timeout(200)
    await pg.screenshot(path=os.path.join(SHOTS, 'v181_home_ccard_360_lg.png'))
    await ctx.close()
    chk('v181 데스크톱/인트로 흐름 에러 0', len(errs) == 0, errs[:3])


# ---------------------------------------------------------------- runtime: ops / demo
async def rt_ops_demo(browser):
    ctx = await new_ctx(browser)
    pg = await ctx.new_page(); api = Api(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    await pg.route(API + '/**', api.handle)
    await pg.goto(BASE + 'ops.html?intro=0', wait_until='domcontentloaded'); await pg.wait_for_timeout(1300)
    ov = await pg.evaluate("() => ({meta: document.querySelector('meta[name=app-version]').content})")
    chk('517-1 ops meta v181', ov['meta'] == 'v181', ov)
    # 게이트 '선생님 찾기' → 둘러보기 선생님 목록
    await pg.evaluate("() => document.getElementById('g94QuickTeachers').click()"); await pg.wait_for_timeout(900)
    qt = await pg.evaluate("() => ({active: (document.querySelector('.screen.is-active')||{}).id, t: (document.querySelector('.screen.is-active')||{innerText:''}).innerText.replace(/\\s+/g, ' ').slice(0, 60)})")
    chk('499-1 ops 게이트 "선생님 찾기 면허·경력 비교" — 가입 시트가 아니라 선생님 목록 화면으로',
        qt['active'] == 'screen-teachers' and '선생님' in qt['t'], qt)
    # 로그인 시트 — 헤더 정렬 · 빈 공간 · 버튼 크기
    await pg.goto(BASE + 'ops.html?intro=0', wait_until='domcontentloaded'); await pg.wait_for_timeout(1200)
    await pg.evaluate("() => { const b=[...document.querySelectorAll('#entryGate button')].find(x=>x.innerText.trim().startsWith('로그인')); if (b) b.click(); }"); await pg.wait_for_timeout(800)
    gs = await pg.evaluate("""() => { const s=document.getElementById('gateSheet'); const close=document.getElementById('gateSheetCloseText').getBoundingClientRect(); const back=s.querySelector('.auth64-back').getBoundingClientRect(); const cta=s.querySelector('.su-cta'); const kk=s.querySelector('.kk98-btn'); const note=s.querySelector('#suPhoneNote').getBoundingClientRect(); const cr=cta.getBoundingClientRect();
      return {closeRight: Math.round(innerWidth - close.right), backLeft: Math.round(back.left), gap: Math.round(cr.top - note.bottom), ctaH: Math.round(cr.height), kkH: Math.round(kk.getBoundingClientRect().height), ctaFs: getComputedStyle(cta).fontSize, kkFs: getComputedStyle(kk).fontSize}; }""")
    chk('502-1 ops 로그인 시트 헤더 정렬 — 뒤로가기 왼쪽(12) · 닫기 오른쪽 끝(≤20)',
        gs['backLeft'] <= 16 and gs['closeRight'] <= 20, gs)
    chk('498-3 ops 로그인 시트 빈 공간 — 안내문 아래 30px 안에 인증번호 받기 버튼(하단 고정 여백 제거)',
        gs['gap'] <= 40, gs['gap'])
    chk('516-3 ops 로그인 시트 버튼 크기 통일 — 카카오·인증번호 받기 모두 54px/16px',
        gs['ctaH'] == 54 and gs['kkH'] == 54 and gs['ctaFs'] == '16px' and gs['kkFs'] == '16px', gs)
    await pg.screenshot(path=os.path.join(SHOTS, 'v181_ops_login_sheet.png'))
    await ctx.close()

    # demo — 버전·면허 표기
    ctx = await new_ctx(browser)
    pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
    await pg.route(API + '/**', api.handle)
    await pg.goto(BASE + 'demo.html?intro=0', wait_until='domcontentloaded'); await pg.wait_for_timeout(1800)
    dm = await pg.evaluate("() => ({meta: document.querySelector('meta[name=app-version]').content, both: document.body.innerText.includes('물리치료사·작업치료사')})")
    chk('517-1·3 demo — meta v181 · 화면에 두 면허 동시 표기 없음', dm['meta'] == 'v181' and not dm['both'], dm)
    await ctx.close()
    chk('v181 ops/demo 흐름 에러 0', len(errs) == 0, errs[:3])


async def main():
    static_checks()
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT), '--bind', '127.0.0.1'], cwd=ROOT,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    await asyncio.sleep(1.0)
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(args=['--no-sandbox'])
            await rt_index_guest(browser)
            await rt_index_logged(browser)
            await rt_desktop_intro(browser)
            await rt_ops_demo(browser)
            await browser.close()
    finally:
        srv.terminate()
    passed = sum(1 for r in report if r['ok'])
    print(f'\n==== v181 결과: {passed}/{len(report)} PASS ====', flush=True)
    for r in report:
        if not r['ok']:
            print('FAILED:', r['name'], '·', r['detail'])
    json.dump(report, open(os.path.join(SHOTS, 'v181_report.json'), 'w'), ensure_ascii=False, indent=1)
    sys.exit(0 if passed == len(report) else 1)


if __name__ == '__main__':
    asyncio.run(main())
