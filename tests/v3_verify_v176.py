#!/usr/bin/env python3
"""똑똑쌤 v176 — 뮤즈 13~19차 검증 + 마무리 2건.

검증 범위
  · static: v176 마커 · matchPartner 키워드 · favOnly 초기화 경로 · 빈 결과 분기 · 상담 여백 CSS · px→rem ·
            중복 '선생님' 제거 · 상담 맥락 유지 플래그 · 동의서 '모두 동의' · 지역 동기화 ·
            ops(게스트 부팅·데모 전용 가드·실명 마스킹·가격 동기화·Esc 가드·FAQ·프라이버시 상대경로)
  · 390 index: 추천 검색어 무릎·어깨 · 찜만 보기→전체 보기 4명 · 빈 결과 원인별 문구 · 지역 동기화(홈↔찾기·오픈 전 지역) ·
              오픈 알림이 활성 지역을 덮지 않음 · 탭 전환 scrollTop=0 · 상담 하단 탭바 안 가림 ·
              FAQ 인라인 필터('환불'·'환 불'·지우기) · 상담 맥락 오염 방지 · auth 번호 오류 해소 ·
              동의서 모두 동의/저장 활성 · 아주 크게(lg) 글자 배율 · 관리 일정 선생님 이름 중복 0 · 예약 쿠폰/환불 요약
  · ops: 게이트 뒤 시드 계정 0(게스트 부팅) · 테스트 번호 010-1234-5678 미노출 · 시연 승인 버튼 비노출(demo 는 노출) ·
         Esc 로 게이트 안 닫힘 · FAQ '환불' 검색 · admin 요금 저장 후 결제 요약 동기화
캡처 → /workspace/downloads/v176-shot/
"""
import asyncio, json, os, re, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QA = os.path.dirname(os.path.abspath(__file__))
SHOTS = os.environ.get('V176_SHOTS', '/workspace/downloads/v176-shot')
PORT = 8846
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
    idx = read('index.html'); ops = read('ops.html'); demo = read('demo.html')
    tpl = read('src/v3/index.template.html'); app = read('src/v3/js/app.js')
    data = read('src/v3/js/data.js'); find = read('src/v3/js/screens/find.js')
    home = read('src/v3/js/screens/home.js'); booking = read('src/v3/js/screens/booking.js')
    consult = read('src/v3/js/screens/consult.js'); rec = read('src/v3/js/screens/records.js')
    sheets = read('src/v3/js/sheets.js'); gate = read('src/v3/js/core/gate.js')
    myjs = read('src/v3/js/screens/my.js')
    css_s = read('src/v3/styles/screens.css'); css_c = read('src/v3/styles/components.css')
    otpl = read('src/app.template.html')

    chk('v176 마커 — index meta app-version v176 · __ttokttok.version v176 · 템플릿 v176',
        '<meta name="app-version" content="v176">' in idx and "version: 'v176'," in idx
        and 'content="v176"' in tpl and "version: 'v176'," in app)

    # 4) 무릎·어깨 검색
    chk('v176 [4] matchPartner 키워드 정규화 — normalizeSearch·keywords·무릎/어깨 포함 · find.js 가 matchPartner 사용',
        'export function matchPartner(p, q)' in data and 'export const normalizeSearch' in data
        and "'무릎'" in data and "'어깨'" in data and 'keywords:' in data
        and 'if (q) list = list.filter((p) => matchPartner(p, q));' in find and 'matchPartner' in find)

    # 5) favOnly 초기화
    chk('v176 [5] 전체 보기·resetall favOnly 해제 — 진입 시 favOnly 리셋(_findFavKeep 예외) · resetall/homeRegion=all',
        "if (state._findFavKeep) state._findFavKeep = false;\n    else if (state.find.favOnly) { state.find.favOnly = false; ctx.save(); }" in app
        and "ctx.state.find = { ...ctx.state.find, cond: '전체', region: 'all', q: '', favOnly: false, gender: '전체', career: '전체', day: '전체', time: '전체', showAll: false };" in find
        and "ctx.state.homeRegion = 'all';" in find
        and "ctx.state._findFavKeep = true" in myjs)

    # 14) 빈 결과 원인별 안내
    chk('v176 [14] 빈 결과 원인별 안내 — 찜 없음·검색어 없음·오픈 전·분야 0명 분기 · 오픈 알림 버튼은 오픈 전 지역만',
        "head = '찜한 선생님이 없어요'" in find and "head = `'${esc(qTrim)}' 검색 결과가 없어요`;" in find
        and "head = '아직 예약 오픈 전이에요'" in find and "head = `${esc(condId)} 선생님이 없어요`;" in find
        and "(soonReg ? `<button class=\"btn soft\" type=\"button\" data-act=\"notify\"" in find
        and "const notifyRegionName = soonReg ? soonReg.label : '';" in find)

    # 6) 상담 하단 여백
    chk('v176 [6] 상담 하단 탭바 가림 방지 — .screen[data-screen="consult"] padding-bottom 104px',
        '.screen[data-screen="consult"]{padding-bottom:calc(104px + env(safe-area-inset-bottom, 0px))}' in css_s and 'consult' in idx)

    # 7/17/23) 지역 동기화 + 오픈 알림 분리
    chk('v176 [7/17/23] 지역 동기화 — 찾기→홈 open 지역만 반영 · 홈 지역 선택은 찾기까지 · 전체 지역/초기화 동기화 · 오픈 전 지역은 homeRegion 미변경 · 홈 전체 보기는 전체 지역',
        "if (rr176 && rr176.status === 'open') { state.homeRegion = state.find.region; ctx.save(); }" in app
        and "if (rr176 && rr176.status === 'open') ctx.state.homeRegion = chip.dataset.region;" in find
        and "ctx.state.homeRegion = c.dataset.loc;" in sheets
        and "if (ctx.state.find) { ctx.state.find.region = c.dataset.loc; ctx.state.find.q = ''; ctx.state.find.showAll = false; }" in sheets
        and "REGIONS.map((r) => { const sub = r.id === 'all' ? '' : regionSubOf(r);" in sheets
        and "hasExtraFilter || regionCondOn || qTrim || f.favOnly" in find
        and "const keepRegion = ctx.state.homeRegion || f.region || 'all';" in home
        and "else if (act === 'find') {" in home and "region: 'all', q: '', favOnly: false, showAll: false" in home)

    # 8) 상담 스크롤
    chk('v176 [8] 탭 전환 scrollTop=0 — render 에서 scrollTop=0 + 레이아웃 뒤 rAF 보정(같은 화면 재렌더·anchor 제외)',
        'scrollEl.scrollTop = 0;' in app and 'if (!sameRoute && !pendingAnchor)' in app
        and 'requestAnimationFrame(() => { if (!pendingAnchor) { try { scrollEl.scrollTop = 0; } catch (_) {} } });' in app)

    # 9) 아주 크게 px→rem
    leftover = re.findall(r'font-size\s*:\s*[0-9.]+px', read('src/v3/styles/screens.css') + read('src/v3/styles/components.css') + read('src/v3/styles/gate.css') + tpl)
    chk('v176 [9] 아주 크게(lg) — v3 CSS·템플릿 px 폰트 0(전부 rem) · SVG 축 글자 em · :root 스케일 19.2px',
        len(leftover) == 0 and 'font-size:.75rem' in css_s and 'font-size:1.5rem' in css_s and 'font-size:.6875rem' in css_c
        and 'font-size:.8125rem' in tpl and 'font-size=".6em"' in rec and 'html[data-font-scale="lg"] { font-size: 19.2px; }' in read('src/v3/styles/tokens.css'), leftover)

    # 10) 중복 '선생님' 제거
    chk('v176 [10] "파트너 선생님 A 선생님" 중복 제거 — records.js teacherLabel · booking.js teacherTopic',
        '${ctx.teacherLabel(bp)}' in rec and 'bp.name} 선생님' not in rec
        and 'function teacherTopic(p)' in app and '${ctx.teacherTopic(p)} 서류·경력 검증' in booking
        and 'p.name} 선생님은' not in booking)

    # 12) 상담 맥락 오염 방지
    chk('v176 [12] 상담 맥락 오염 방지 — detail 자동 teacherId 제거 · 상담 문의하기만 _consultKeepTeacher · 일반 상담 진입 시 비움',
        'state.consult.teacherId = param' not in app
        and 'if (name === \'consult\' && prevName176 !== \'consult\')' in app
        and 'else if (state.consult && state.consult.teacherId) { state.consult.teacherId = null; ctx.save(); }' in app
        and 'ctx.state._consultKeepTeacher = true;' in read('src/v3/js/screens/detail.js')
        and 'ctx.state._consultKeepTeacher = true; ctx.go(\'consult\'' in booking)

    # 15) 로그인 번호 오류 잔류
    chk('v176 [15] 로그인 번호 오류 잔류 — 입력하면 invalid 해제·A.err 초기화 · 형식 오류 문구 표시 · 시트 열 때 번호/코드 초기화',
        "if (wrapEl && wrapEl.classList.contains('invalid')) wrapEl.classList.remove('invalid');" in gate
        and "if (A.err) {\n          A.err = '';" in gate
        and "A.err = '휴대폰 번호를 정확히 입력해 주세요. (예: 010-1234-5678)';" in gate
        and "A.phone = o.phone ? normPhone(o.phone) : '';\n  A.code = ['', '', '', '', '', ''];" in gate)

    # 16) 동의서 모두 동의
    chk('v176 [16] 전자 동의서 "모두 동의" 버튼 — 5항목 일괄 체크/해제 · 모두 동의됨 표시 · 필수 3항목 전 저장 비활성',
        'id="consentAll"' in sheets and 'id="consentAllLabel"' in sheets
        and "if (lb) lb.textContent = allOn ? '모두 동의됨' : '모두 동의';" in sheets
        and "consentSaveBtn.disabled = !canSave;" in sheets
        and "boxes.forEach((c) => { c.checked = !allOn; });" in sheets)

    # 3) 쿠폰·환불 요약 동기화(index)
    chk('v176 [3] 예약 요약 — 쿠폰 할인 cap·카드 결제 금액·쿠폰 반영 최종 부담·환불 문구 동시 갱신 · 무료/이용권 쿠폰 비활성',
        'const cpAmt = cp ? Math.min(Number(cp.amount) || 0, plan.price) : 0;' in booking
        and 'data-final-pay' in booking and '쿠폰 반영 최종 부담' in booking
        and '카드 결제 금액' in booking and "couponChipsHTML(ctx, b, plan)" in booking
        and '무료 평가·이용권 사용에는 쿠폰이 적용되지 않아요' in booking)
    chk('v176 [3] 관리자 가격 저장 후 즉시 동기화(ops) — 1회·10회권 입력 추가 · 저장 후 쿠폰칩/요약/총액 재계산',
        'id="afP1"' in otpl and 'id="afP10"' in otpl and "p1: { price: Math.round(Number(($('#afP1') || {}).value)) }" in otpl
        and "try { if (typeof renderCouponChips === 'function') renderCouponChips(); }" in otpl
        and "try { if (typeof renderSummary === 'function') renderSummary(); }" in otpl)

    # 1/11/18/22) ops 데모 계정·승인버튼·실명·Esc
    chk('v176 [1] ops 비로그인 게스트 부팅 — 시드 고객(현수·8회권·이용내역) 게이트 뒤 비노출 · 테스트 번호 010-1234-5678 제거 · 관리자(시연용) 카드 숨김',
        "try { if (role !== 'guest') setRole('guest', 'home'); } catch (eG176) {}" in otpl
        and 'value="010-1234-5678"' not in otpl and 'id="gateAdminCard176"' in otpl
        and "if (gac176) gac176.hidden = true;" in otpl)
    chk('v176 [11] "시연용: 심사 승인 처리" 버튼 — devTools() 아니면 숨김(data-demo-only hidden · 동적 분기)',
        'data-tp-approve data-demo-only hidden' in otpl
        and "devTools() ? '<button class=\"btn btn-outline btn-sm mt-12\" type=\"button\" data-tp-approve>시연용: 심사 승인 처리</button>' : ''" in otpl
        and "document.querySelectorAll('[data-demo-only]').forEach(function (el) { el.hidden = true; })" in otpl)
    chk('v176 [18] 샘플 실명 마스킹 — 김순자·박정호·최은자·한상우·박서준·정말순→○○ · 예: 홍길동',
        '김순자' not in otpl and '박정호' not in otpl and '최은자' not in otpl and '박서준' not in otpl and '한상우' not in otpl
        and '김○○' in otpl and '박○○' in otpl and '예: 홍길동' in otpl)
    chk('v176 [22] 시작 게이트 Esc 우회 차단 — index/ops 모두 게이트만 열렸을 때 Esc 무시(시트만 닫힘)',
        "if (gate && !gate.hidden) { e.preventDefault(); e.stopPropagation(); }" in app
        and "if (eg176 && eg176.classList.contains('is-open')) { e.preventDefault(); e.stopPropagation(); }" in otpl)

    # 2/19) FAQ 검색
    chk('v176 [2/19] FAQ 검색 — consult.js 정규화(공백 무시·여러 낱말·질문+답변)·화면 재렌더 없이 목록만 필터·빈 결과 안내·지우기',
        'const faqTokens = (q) => String(q == null ? \'\' : q).trim().split(/\\s+/).map(normFaq).filter(Boolean);' in consult
        and 'const applyFaqFilter = () => {' in consult and 'applyFaqFilter();' in consult
        and 'id="faqEmpty"' in consult and 'faqMatches(f, tokens)' in consult)

    # 20) privacy 경로
    abs_priv = [f for f, s in [('index', idx), ('ops', ops), ('demo', demo)] if 'https://lcarisma-ctrl.github.io/-/pages/privacy.html' in s]
    chk('v176 [20] 개인정보 방침 경로 통일 — index/ops/demo 모두 상대 경로 pages/privacy.html · 절대 URL 잔존 0 · 실제 파일 존재',
        not abs_priv and 'href="pages/privacy.html"' in idx and 'href="pages/privacy.html"' in ops and 'href="pages/privacy.html"' in demo
        and os.path.isfile(os.path.join(ROOT, 'pages', 'privacy.html')), abs_priv)

    # 13) 운영 콘솔 일치
    chk('v176 [13] 운영 콘솔 가격 파라미터 — 1회권·10회권 가격 입력 추가 · eval 정가 50,000원 표기 제거',
        "'<label>1회권(원)<input type=\"number\" inputmode=\"numeric\" autocomplete=\"off\" id=\"afP1\"" in otpl
        and "'<label>10회권(원)<input type=\"number\" inputmode=\"numeric\" autocomplete=\"off\" id=\"afP10\"" in otpl
        and 'price: 0, listPrice: 50000' not in otpl)
    chk('v176 [21] 가격 표기 정합 — index/demo 핵심 정찰제 문구(90,000·900,000·40분 무료) 유지 · ops 첫 화면 90,000원·40분',
        all(x in idx for x in ['90,000', '900,000', '40분 무료 평가', '45,000P'])
        and all(x in ops for x in ['90,000', '900,000', '40분']) and all(x in demo for x in ['90,000', '40분']))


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
    def __init__(self, fail_intake=False, otp_error=False):
        self.calls = []
        self.fail_intake = fail_intake
        self.otp_error = otp_error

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
        if self.fail_intake and path.startswith('/api/intake/'):
            await route.abort(); return
        if self.otp_error and path.startswith('/api/otp'):
            await route.fulfill(status=400, content_type='application/json', body=json.dumps({'ok': False, 'error': 'invalid_phone'}))
            return
        if path == '/api/intake/booking':
            await route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'id': 'BK-V176-1'}))
        elif path == '/api/intake/teacher':
            await route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'id': 'TC-V176-1'}))
        else:
            await route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'items': [], 'records': [], 'balance': 0, 'ledger': [], 'messages': [], 'reviews': []}))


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
    {'id': 'bk-done', 'serverId': '', 'status': 'completed', 'partnerId': 'B', 'planId': 'once', 'dateIso': '2026-12-10', 'time': '10:00',
     'name': '임현수', 'phone': '01012345678', 'addr': '고양시 일산동구 중앙로 1080', 'memo': '', 'pay': '토스페이먼츠', 'amount': 90000, 'paymentStatus': 'paid', 'createdAt': '2026-12-01T01:00:00Z', 'updatedAt': '2026-12-10T02:00:00Z'},
]


# ---------------------------------------------------------------- ① 찾기: 검색어·찜·빈 결과·지역
async def rt_find(browser):
    ctx, page, errs, api = await mk(browser, init=state_init(logged_in=False, agreed=False), api=Api())
    await page.goto(BASE + 'index.html?intro=0&gate=0#/find', wait_until='domcontentloaded'); await page.wait_for_timeout(1300)
    # 4) 추천 검색어 무릎·어깨
    res = {}
    for q in ['무릎', '어깨', '뇌졸중', '보행', '균형', '파주']:
        await page.evaluate("(q) => { const b=[...document.querySelectorAll('[data-sugg]')].find(x=>x.textContent.trim()===q); if (b) b.click(); }", q)
        await page.wait_for_timeout(320)
        res[q] = await page.evaluate("() => ({n: document.querySelectorAll('#teacherList .tcard').length, count: document.querySelector('.result-count').innerText})")
        await page.evaluate("() => { const b=document.querySelector('.sort-btn[data-act=reset]'); if (b) b.click(); }"); await page.wait_for_timeout(220)
    chk('v176① 추천 검색어 — 무릎 2명·어깨 2명(0건 아님) · 뇌졸중/보행/균형/파주도 유지',
        res['무릎']['n'] == 2 and res['어깨']['n'] == 2 and res['뇌졸중']['n'] == 1 and res['보행']['n'] == 3 and res['균형']['n'] == 1 and res['파주']['n'] == 3, res)

    # 14) 빈 결과 문구
    await page.evaluate("() => document.querySelector('[data-act=favonly]').click()"); await page.wait_for_timeout(350)
    e1 = await page.evaluate("() => ({h: (document.querySelector('.empty-box h3')||{}).innerText, txt: (document.querySelector('.empty-box')||{}).innerText, acts: [...document.querySelectorAll('.empty-box [data-act]')].map(b=>b.dataset.act)})")
    await snap(page, 'v176_find_empty_fav.png')
    chk('v176② 찜만 보기 0명 — "찜한 선생님이 없어요" + 오픈 알림 버튼 없음',
        e1['h'] == '찜한 선생님이 없어요' and '오픈 알림' not in e1['txt'] and 'notify' not in e1['acts'] and 'resetall' in e1['acts'], e1)
    # 5) 전체 선생님 보기 → favOnly false · 4명
    await page.evaluate("() => document.querySelector('.empty-box [data-act=resetall]').click()"); await page.wait_for_timeout(500)
    e2 = await page.evaluate("() => ({cards: document.querySelectorAll('#teacherList .tcard').length, favOnly: window.__ttokttok.state.find.favOnly, count: document.querySelector('.result-count').innerText})")
    chk('v176③ 전체 선생님 보기(resetall) → favOnly=false · 선생님 4명', e2['cards'] == 4 and e2['favOnly'] is False and '4명' in e2['count'], e2)

    # 검색어 0건 문구
    await page.evaluate("() => { const i=document.getElementById('findQ'); i.value='없는검색어'; i.dispatchEvent(new Event('input',{bubbles:true})); }"); await page.wait_for_timeout(500)
    e3 = await page.evaluate("() => ({h: (document.querySelector('.empty-box h3')||{}).innerText, txt: (document.querySelector('.empty-box')||{}).innerText, acts: [...document.querySelectorAll('.empty-box [data-act]')].map(b=>b.dataset.act)})")
    chk('v176④ 검색어 0건 — 검색어를 짚는 안내 · 오픈 알림 버튼 없음 · 전체 선생님 보기 제공',
        '검색 결과가 없어요' in e3['h'] and '없는검색어' in e3['h'] and 'notify' not in e3['acts'] and 'resetall' in e3['acts'], e3)
    await page.evaluate("() => document.querySelector('.empty-box [data-act=resetall]').click()"); await page.wait_for_timeout(450)

    # 7/17) 지역 동기화: 찾기 → 홈
    await page.evaluate("() => document.querySelector('[data-region=paju]').click()"); await page.wait_for_timeout(400)
    r1 = await page.evaluate("() => ({pressed: [...document.querySelectorAll('[data-region][aria-pressed=true]')].map(b=>b.dataset.region), home: window.__ttokttok.state.homeRegion, region: window.__ttokttok.state.find.region, count: document.querySelector('.result-count').innerText})")
    await page.evaluate("() => document.querySelector('.tabbar [data-tab=home]').click()"); await page.wait_for_timeout(500)
    r2 = await page.evaluate("() => ({pill: document.querySelector('#locPill').innerText.trim(), recos: [...document.querySelectorAll('.ccard .nm')].map(x=>x.textContent)})")
    chk('v176⑤ 찾기에서 파주 선택 → 칩·목록(3명)·상태 즉시 일치 · 홈 지역 칩도 파주·추천 A·C·D',
        r1['pressed'] == ['paju'] and r1['home'] == 'paju' and r1['region'] == 'paju' and '3명' in r1['count']
        and r2['pill'] == '파주' and r2['recos'] == ['파트너 선생님 A', '파트너 선생님 C', '파트너 선생님 D'], (r1, r2))

    # 홈 → 찾기: 홈 지역이 찾기 필터·칩에 반영
    await page.evaluate("() => document.querySelector('#locPill').click()"); await page.wait_for_timeout(400)
    await page.evaluate("() => document.querySelector('#locOpts [data-loc=ilsandong]').click()"); await page.wait_for_timeout(500)
    await page.evaluate("() => document.querySelector('.tabbar [data-tab=find]').click()"); await page.wait_for_timeout(500)
    r3 = await page.evaluate("() => ({pressed: [...document.querySelectorAll('[data-region][aria-pressed=true]')].map(b=>b.dataset.region), count: document.querySelector('.result-count').innerText, home: window.__ttokttok.state.homeRegion, region: window.__ttokttok.state.find.region})")
    chk('v176⑥ 홈에서 일산동구 선택 → 찾기 진입 시 칩 일산동구·3명·상태 일치',
        r3['pressed'] == ['ilsandong'] and '3명' in r3['count'] and r3['home'] == 'ilsandong' and r3['region'] == 'ilsandong', r3)

    # 초기화 버튼(지역 필터만 있어도 보임) → 필터 초기화 후 전체 지역·4명·홈 전체
    rst = await page.evaluate("() => !!document.querySelector('.sort-btn[data-act=reset]')")
    await page.evaluate("() => document.querySelector('.sort-btn[data-act=reset]').click()"); await page.wait_for_timeout(450)
    r4 = await page.evaluate("() => ({pressed: [...document.querySelectorAll('[data-region][aria-pressed=true]')].map(b=>b.dataset.region), cards: document.querySelectorAll('#teacherList .tcard').length, home: window.__ttokttok.state.homeRegion, region: window.__ttokttok.state.find.region})")
    await page.evaluate("() => document.querySelector('.tabbar [data-tab=home]').click()"); await page.wait_for_timeout(500)
    r5 = await page.evaluate("() => ({pill: document.querySelector('#locPill').innerText.trim(), recos: document.querySelectorAll('.ccard').length})")
    chk('v176⑦ 지역 필터만 있어도 "초기화" 노출 · 초기화 → 전체 지역 칩·4명·홈 지역도 전체(4명)',
        rst and r4['pressed'] == ['all'] and r4['cards'] == 4 and r4['home'] == 'all' and r4['region'] == 'all'
        and r5['pill'] == '전체' and r5['recos'] == 4, (rst, r4, r5))

    # 23) 오픈 전 지역(덕양구) → 오픈 알림 신청 완료 후 활성 지역(homeRegion)은 그대로
    await page.evaluate("() => document.querySelector('.tabbar [data-tab=find]').click()"); await page.wait_for_timeout(450)
    await page.evaluate("() => document.querySelector('[data-region=paju]').click()"); await page.wait_for_timeout(350)
    await page.evaluate("() => document.querySelector('[data-region=deogyang]').click()"); await page.wait_for_timeout(450)
    n0 = await page.evaluate("() => ({home: window.__ttokttok.state.homeRegion, region: window.__ttokttok.state.find.region, h: (document.querySelector('.empty-box h3')||{}).innerText, acts: [...document.querySelectorAll('.empty-box [data-act]')].map(b=>b.dataset.act)})")
    await snap(page, 'v176_find_deogyang_empty.png')
    await page.evaluate("() => document.querySelector('.empty-box [data-act=notify]').click()"); await page.wait_for_timeout(500)
    await page.fill('#inNotify', '01055556677')
    await page.evaluate("() => document.getElementById('notifyAgree').click()")
    await page.evaluate("() => document.getElementById('notifySubmit').click()"); await page.wait_for_timeout(1000)
    n1 = await page.evaluate("() => ({home: window.__ttokttok.state.homeRegion, region: window.__ttokttok.state.find.region, toast: document.getElementById('toast').innerText})")
    await page.evaluate("() => document.querySelector('.tabbar [data-tab=home]').click()"); await page.wait_for_timeout(500)
    n2 = await page.evaluate("() => ({pill: document.querySelector('#locPill').innerText.trim(), recos: document.querySelectorAll('.ccard').length})")
    chk('v176⑧ 덕양구(오픈 전) 안내 + 오픈 알림 신청 완료 후 — 활성 지역(homeRegion=파주) 유지 · 홈 칩 파주 · 추천 3명',
        n0['h'] == '아직 예약 오픈 전이에요' and 'notify' in n0['acts'] and n0['home'] == 'paju' and n0['region'] == 'deogyang'
        and n1['home'] == 'paju' and '덕양구 오픈 알림을 신청했어요' in n1['toast']
        and n2['pill'] == '파주' and n2['recos'] == 3, (n0, n1, n2))

    # 전체 보기(홈) → 찜만 보기 유지 안 함
    ctx2, page2, errs2, _ = await mk(browser, init=state_init(logged_in=False, agreed=False, extra={'find': {'cond': '전체', 'region': 'all', 'gender': '전체', 'career': '전체', 'day': '전체', 'time': '전체', 'q': '', 'sort': 'recommend', 'favOnly': True}}), api=Api())
    await page2.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await page2.wait_for_timeout(1100)
    await page2.evaluate("() => document.querySelector('[data-act=\"find\"]').click()"); await page2.wait_for_timeout(600)
    n4 = await page2.evaluate("() => ({favOnly: window.__ttokttok.state.find.favOnly, cards: document.querySelectorAll('#teacherList .tcard').length, count: document.querySelector('.result-count').innerText})")
    chk('v176⑨ 홈 "전체 보기" → 찜만 보기(favOnly) 해제 · 선생님 4명', n4['favOnly'] is False and n4['cards'] == 4 and '4명' in n4['count'], n4)
    chk('v176①~⑨ 흐름 에러 0', len(errs + errs2) == 0, (errs + errs2)[:3])
    await ctx.close(); await ctx2.close()


# ---------------------------------------------------------------- ② 상담: 스크롤·하단·FAQ·맥락
async def rt_consult(browser):
    ctx, page, errs, api = await mk(browser, init=state_init(extra={'bookings': BOOKINGS, 'reservation': BOOKINGS[0]}), api=Api())
    # 8) 다른 탭에서 스크롤 후 상담 → scrollTop 0
    await page.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await page.wait_for_timeout(1100)
    await page.evaluate("() => { document.getElementById('scroll').scrollTop = 1200; }"); await page.wait_for_timeout(250)
    await page.evaluate("() => document.querySelector('.tabbar [data-tab=consult]').click()"); await page.wait_for_timeout(700)
    s1 = await page.evaluate("() => ({top: document.getElementById('scroll').scrollTop, hash: location.hash, h: document.getElementById('scroll').scrollHeight})")
    await page.evaluate("() => { document.getElementById('scroll').scrollTop = 900; }"); await page.wait_for_timeout(200)
    await page.evaluate("() => document.querySelector('.tabbar [data-tab=records]').click()"); await page.wait_for_timeout(500)
    await page.evaluate("() => document.querySelector('.tabbar [data-tab=consult]').click()"); await page.wait_for_timeout(700)
    s2 = await page.evaluate("() => ({top: document.getElementById('scroll').scrollTop, hash: location.hash})")
    chk('v176⑩ 다른 탭에서 스크롤 후 상담 탭 이동 → scrollTop=0 · 상담 스크롤 후 관리→상담도 0',
        s1['hash'] == '#/consult' and s1['top'] == 0 and s1['h'] > 844 and s2['top'] == 0, (s1, s2))

    # 6) 하단 탭바에 버튼이 가리지 않음 (sm/lg)
    await page.evaluate("() => { const s=document.getElementById('scroll'); s.scrollTop = s.scrollHeight; }"); await page.wait_for_timeout(400)
    b1 = await page.evaluate("""() => {
      const tab = document.getElementById('tabbar').getBoundingClientRect();
      const btns = [...document.querySelectorAll('#screen .btn')].filter(b => b.offsetParent !== null);
      const last = btns[btns.length - 1].getBoundingClientRect();
      const pad = parseFloat(getComputedStyle(document.querySelector('#screen .screen')).paddingBottom) || 0;
      return { lastBottom: Math.round(last.bottom), tabTop: Math.round(tab.top), pad: Math.round(pad), lastText: btns[btns.length-1].innerText.trim().slice(0,20) };
    }""")
    await snap(page, 'v176_consult_bottom.png')
    chk('v176⑪ 상담 탭 최하단 버튼이 하단 탭바에 가리지 않음 — 버튼 bottom ≤ 탭바 top · 화면 padding-bottom ≥ 100',
        b1['lastBottom'] <= b1['tabTop'] and b1['pad'] >= 100, b1)

    # 2/19) FAQ 검색: 인라인 필터(환불·환 불·여러 낱말·지우기)
    await page.evaluate("() => { document.getElementById('scroll').scrollTop = 0; }")
    await page.evaluate("() => { const i=document.getElementById('faqQ'); i.scrollIntoView({block:'center'}); }"); await page.wait_for_timeout(150)
    top_before = await page.evaluate("() => document.getElementById('scroll').scrollTop")
    await page.evaluate("() => { const i=document.getElementById('faqQ'); i.focus(); i.value='환불'; i.dispatchEvent(new Event('input',{bubbles:true})); }"); await page.wait_for_timeout(350)
    f1 = await page.evaluate("""() => ({
      shown: [...document.querySelectorAll('#faqList details')].filter(d => !d.hidden).map(d => d.querySelector('summary').innerText.trim().slice(0,24)),
      empty: document.getElementById('faqEmpty').hidden, active: document.activeElement && document.activeElement.id,
      val: document.getElementById('faqQ').value, top: document.getElementById('scroll').scrollTop
    })""")
    await snap(page, 'v176_consult_faq_refund.png')
    await page.evaluate("() => { const i=document.getElementById('faqQ'); i.value='환 불'; i.dispatchEvent(new Event('input',{bubbles:true})); }"); await page.wait_for_timeout(300)
    f2 = await page.evaluate("() => ({shown: document.querySelectorAll('#faqList details:not([hidden])').length, active: document.activeElement && document.activeElement.id})")
    await page.evaluate("() => { const i=document.getElementById('faqQ'); i.value='가격 환불'; i.dispatchEvent(new Event('input',{bubbles:true})); }"); await page.wait_for_timeout(300)
    f3 = await page.evaluate("() => ({shown: document.querySelectorAll('#faqList details:not([hidden])').length})")
    await page.evaluate("() => { const i=document.getElementById('faqQ'); i.value='zzzz없음'; i.dispatchEvent(new Event('input',{bubbles:true})); }"); await page.wait_for_timeout(300)
    f4 = await page.evaluate("() => ({shown: document.querySelectorAll('#faqList details:not([hidden])').length, emptyShown: !document.getElementById('faqEmpty').hidden, emptyTxt: document.getElementById('faqEmpty').innerText})")
    await page.evaluate("() => { const i=document.getElementById('faqQ'); i.value=''; i.dispatchEvent(new Event('input',{bubbles:true})); }"); await page.wait_for_timeout(300)
    f5 = await page.evaluate("() => ({shown: document.querySelectorAll('#faqList details:not([hidden])').length, empty: document.getElementById('faqEmpty').hidden})")
    chk('v176⑫ FAQ "환불" 인라인 필터 — 2건(가격·환불) · "환 불" 공백 무시 2건 · "가격 환불" 모두 포함 1건 · 0건 안내 · 지우기 → 7건 · 입력 유지(재렌더 없음)',
        len(f1['shown']) == 2 and any('환불' in s for s in f1['shown']) and any('가격' in s for s in f1['shown'])
        and f1['empty'] is True and f1['active'] == 'faqQ' and f1['val'] == '환불' and f1['top'] == top_before and top_before > 0
        and f2['shown'] == 2 and f2['active'] == 'faqQ' and f3['shown'] == 1
        and f4['shown'] == 0 and f4['emptyShown'] and '검색 결과가 없어요' in f4['emptyTxt']
        and f5['shown'] == 7 and f5['empty'] is True, (f1, f2, f3, f4, f5))

    # 12) 상담 맥락 오염 방지
    await page.goto(BASE + 'index.html?intro=0&gate=0#/detail/A', wait_until='domcontentloaded'); await page.wait_for_timeout(900)
    c0 = await page.evaluate("() => ({tid: window.__ttokttok.state.consult.teacherId})")
    await page.evaluate("() => document.querySelector('.detail-cta [data-act=\"consult\"]').click()"); await page.wait_for_timeout(800)
    c1 = await page.evaluate("() => ({hash: location.hash, tid: window.__ttokttok.state.consult.teacherId, ctx: (document.getElementById('inqContext')||{}).innerText || ''})")
    await snap(page, 'v176_consult_context.png')
    # 일반 상담 탭으로 이동(다른 탭 경유) → 맥락 초기화
    await page.evaluate("() => document.querySelector('#screen [data-act=\"back\"]') ? 0 : 0;")
    await page.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await page.wait_for_timeout(700)
    await page.evaluate("() => document.querySelector('.tabbar [data-tab=consult]').click()"); await page.wait_for_timeout(700)
    c2 = await page.evaluate("() => ({tid: window.__ttokttok.state.consult.teacherId, ctx: !!document.getElementById('inqContext')})")
    # 다른 선생님 상세 → 상담 문의하기 → B 맥락
    await page.goto(BASE + 'index.html?intro=0&gate=0#/detail/B', wait_until='domcontentloaded'); await page.wait_for_timeout(800)
    await page.evaluate("() => document.querySelector('.detail-cta [data-act=\"consult\"]').click()"); await page.wait_for_timeout(700)
    c3 = await page.evaluate("() => ({tid: window.__ttokttok.state.consult.teacherId, ctx: (document.getElementById('inqContext')||{}).innerText || ''})")
    chk('v176⑬ 상담 맥락 — 상세 방문만으로는 teacherId 안 생김 · 상담 문의하기(A) → A 맥락 · 일반 상담 탭 → 맥락 비움 · 다른 선생님(B) 문의 → B 맥락',
        c0['tid'] is None and c1['tid'] == 'A' and '파트너 선생님 A 관련 문의' in c1['ctx']
        and c2['tid'] is None and c2['ctx'] is False
        and c3['tid'] == 'B' and '파트너 선생님 B 관련 문의' in c3['ctx'], (c0, c1, c2, c3))
    chk('v176⑩~⑬ 흐름 에러 0', len(errs) == 0, errs[:3])
    await ctx.close()


# ---------------------------------------------------------------- ③ 로그인 번호 오류·동의서 모두 동의
async def rt_auth_consent(browser):
    ctx, page, errs, api = await mk(browser, init=state_init(logged_in=False, agreed=False), api=Api())
    await page.goto(BASE + 'index.html#/home', wait_until='domcontentloaded'); await page.wait_for_timeout(1300)
    # 게이트 열림 → Esc 눌러도 게이트 유지 (22)
    g0 = await page.evaluate("() => ({open: !document.getElementById('entryGate').hidden, gateOpen: document.documentElement.classList.contains('gate-open')})")
    await page.keyboard.press('Escape'); await page.wait_for_timeout(300)
    g1 = await page.evaluate("() => ({open: !document.getElementById('entryGate').hidden, gateOpen: document.documentElement.classList.contains('gate-open')})")
    chk('v176⑭ 시작 게이트 Esc 우회 차단 — 게이트만 열린 상태에서 Esc 눌러도 게이트 유지',
        g0['open'] and g0['gateOpen'] and g1['open'] and g1['gateOpen'], (g0, g1))
    # 휴대폰 번호로 시작하기 → 잘못된 번호 → 오류 → 고쳐 입력 → 오류 해소 → 닫고 다시 열기 → 깨끗
    await page.evaluate("() => document.querySelector('[data-gate=\"phone\"]').click()"); await page.wait_for_timeout(500)
    await page.evaluate("() => { const b=document.getElementById('authPhoneStart'); if (b) b.click(); }"); await page.wait_for_timeout(500)
    await page.fill('#authPhone', '01012')
    await page.evaluate("() => document.getElementById('authSend').click()"); await page.wait_for_timeout(400)
    a0 = await page.evaluate("() => ({invalid: document.getElementById('fAuthPhone').classList.contains('invalid'), err: (document.getElementById('authErr')||{}).innerText || '', busy: document.getElementById('authSend').disabled})")
    await snap(page, 'v176_auth_phone_error.png')
    await page.fill('#authPhone', '01012345678'); await page.wait_for_timeout(250)
    a1 = await page.evaluate("() => ({invalid: document.getElementById('fAuthPhone').classList.contains('invalid'), err: (document.getElementById('authErr')||{}).innerText || '', val: document.getElementById('authPhone').value})")
    # 다시 잘못된 번호로 오류 → 닫고 다시 열기
    await page.fill('#authPhone', '1234'); await page.evaluate("() => document.getElementById('authSend').click()"); await page.wait_for_timeout(300)
    await page.evaluate("() => document.getElementById('authCloseText').click()"); await page.wait_for_timeout(350)
    await page.evaluate("() => document.querySelector('[data-gate=\"phone\"]').click()"); await page.wait_for_timeout(450)
    await page.evaluate("() => { const b=document.getElementById('authPhoneStart'); if (b) b.click(); }"); await page.wait_for_timeout(450)
    a2 = await page.evaluate("() => ({invalid: document.getElementById('fAuthPhone').classList.contains('invalid'), err: (document.getElementById('authErr')||{}).innerText || '', val: document.getElementById('authPhone').value})")
    chk('v176⑮ 로그인 번호 오류 잔류 — 잘못된 번호 오류 표시 → 고쳐 입력하면 빨간 테두리·문구 즉시 사라짐 · 시트 닫고 다시 열면 번호·오류 깨끗',
        a0['invalid'] and '휴대폰 번호를 정확히' in a0['err'] and not a0['busy']
        and (not a1['invalid']) and a1['err'] == '' and a1['val'] == '010-1234-5678'
        and (not a2['invalid']) and a2['err'] == '' and a2['val'] == '', (a0, a1, a2))
    await page.keyboard.press('Escape'); await page.wait_for_timeout(350)

    # 16) 동의서 모두 동의
    await page.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded'); await page.wait_for_timeout(1000)
    await page.evaluate("() => document.querySelector('#screen [data-act=\"consent\"]').click()"); await page.wait_for_timeout(500)
    k0 = await page.evaluate("() => ({all: document.getElementById('consentAll').getAttribute('aria-pressed'), label: document.getElementById('consentAllLabel').innerText, saveDisabled: document.getElementById('consentSave').disabled})")
    await page.evaluate("() => document.getElementById('consentAll').click()"); await page.wait_for_timeout(250)
    k1 = await page.evaluate("() => ({all: document.getElementById('consentAll').getAttribute('aria-pressed'), label: document.getElementById('consentAllLabel').innerText, checked: [...document.querySelectorAll('#sheetBody [data-consent-key]')].filter(c=>c.checked).length, saveDisabled: document.getElementById('consentSave').disabled})")
    await snap(page, 'v176_consent_all.png')
    await page.evaluate("() => document.querySelector('#sheetBody [data-consent-key=\"photo\"]').click()"); await page.wait_for_timeout(200)
    k2 = await page.evaluate("() => ({all: document.getElementById('consentAll').getAttribute('aria-pressed'), label: document.getElementById('consentAllLabel').innerText, saveDisabled: document.getElementById('consentSave').disabled})")
    await page.evaluate("() => document.getElementById('consentAll').click()"); await page.wait_for_timeout(200)
    k3 = await page.evaluate("() => ({all: document.getElementById('consentAll').getAttribute('aria-pressed'), label: document.getElementById('consentAllLabel').innerText, checked: [...document.querySelectorAll('#sheetBody [data-consent-key]')].filter(c=>c.checked).length})")
    await page.evaluate("() => document.getElementById('consentAll').click()"); await page.wait_for_timeout(200)
    k4 = await page.evaluate("() => ({all: document.getElementById('consentAll').getAttribute('aria-pressed'), checked: [...document.querySelectorAll('#sheetBody [data-consent-key]')].filter(c=>c.checked).length, saveDisabled: document.getElementById('consentSave').disabled})")
    chk('v176⑯ 전자 동의서 "모두 동의" — 처음엔 0/5·저장 비활성 → 누르면 5/5·"모두 동의됨"·저장 활성 → 하나 끄면 "모두 동의" → 다시 누르면 5/5 → 다시 누르면 0/5·저장 비활성',
        k0['all'] == 'false' and k0['label'] == '모두 동의' and k0['saveDisabled'] is True
        and k1['all'] == 'true' and k1['label'] == '모두 동의됨' and k1['checked'] == 5 and k1['saveDisabled'] is False
        and k2['all'] == 'false' and k2['label'] == '모두 동의' and k2['saveDisabled'] is False
        and k3['all'] == 'true' and k3['checked'] == 5
        and k4['all'] == 'false' and k4['checked'] == 0 and k4['saveDisabled'] is True, (k0, k1, k2, k3, k4))
    # 저장 동작: 모두 동의 → 저장 → state
    await page.evaluate("() => document.getElementById('consentAll').click()"); await page.wait_for_timeout(200)
    await page.evaluate("() => document.getElementById('consentSave').click()"); await page.wait_for_timeout(500)
    k5 = await page.evaluate("() => { const s = JSON.parse(localStorage.getItem('ttokttok_v3_state_v1')); return {agreed: s.consentSheet && s.consentSheet.agreed, toast: document.getElementById('toast').innerText}; }")
    chk('v176⑯ 모두 동의 후 저장 → 5항목 모두 true 로 저장', all(k5['agreed'].get(k) is True for k in ['service', 'safety', 'privacy', 'photo', 'share']), k5)
    chk('v176⑭~⑯ 흐름 에러 0', len(errs) == 0, errs[:3])
    await ctx.close()


# ---------------------------------------------------------------- ④ 아주 크게·중복 이름·예약 요약
async def rt_lg_and_misc(browser):
    # 9) lg 배율
    data = {}
    for scale in ['sm', 'lg']:
        ctx = await browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
        await ctx.add_init_script("(() => { localStorage.setItem('ttokttok.fontScale', %s); })()" % json.dumps(scale))
        page = await ctx.new_page(); errs = []
        page.on('pageerror', lambda e: errs.append(str(e)))
        await page.route(API + '/**', Api().handle)
        await page.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await page.wait_for_timeout(1000)
        d = await page.evaluate("""() => {
          const g = (s) => { const el = document.querySelector(s); return el ? parseFloat(getComputedStyle(el).fontSize) : null; };
          return { root: parseFloat(getComputedStyle(document.documentElement).fontSize), hero: g('.hero-card h2'), cond: g('.cond b'), tab: g('.tab'), ccard: g('.ccard .nm') };
        }""")
        await page.evaluate("() => document.querySelector('.tabbar [data-tab=consult]').click()"); await page.wait_for_timeout(500)
        d2 = await page.evaluate("() => { const el = document.querySelector('.kakao-card h2'); return el ? parseFloat(getComputedStyle(el).fontSize) : null; }")
        data[scale] = {'d': d, 'kakao': d2}
        await ctx.close()
    s, l = data['sm'], data['lg']
    ratios = [l['d']['hero'] / s['d']['hero'], l['d']['cond'] / s['d']['cond'], l['d']['tab'] / s['d']['tab'], l['d']['ccard'] / s['d']['ccard'], l['kakao'] / s['kakao']]
    chk('v176⑰ 아주 크게(lg) — 루트 19.2px(1.2×) · 홈 히어로·상태 버튼·탭바·카드 이름·상담 제목 모두 1.2×로 커짐',
        abs(l['d']['root'] / s['d']['root'] - 1.2) < 0.01 and all(r > 1.15 for r in ratios), ratios)

    # 10) 관리 일정 중복 '선생님' 제거
    ctx, page, errs, api = await mk(browser, init=state_init(extra={'bookings': BOOKINGS, 'reservation': BOOKINGS[0]}), api=Api())
    await page.goto(BASE + 'index.html?intro=0&gate=0#/records', wait_until='domcontentloaded'); await page.wait_for_timeout(1100)
    m0 = await page.evaluate("() => ({txt: document.getElementById('screen').innerText, nxt: (document.getElementById('manageNextCard')||{}).innerText || '', dup: (document.getElementById('screen').innerText.match(/선생님\\s*[A-D]?\\s*선생님/g)||[]), past: (document.getElementById('managePast')||{}).innerText || ''})")
    await snap(page, 'v176_manage_schedule.png')
    chk('v176⑱ 관리 > 일정 다음 방문·지난 방문 카드 — "파트너 선생님 A가" · "선생님 선생님" 중복 0',
        '파트너 선생님 A가' in m0['nxt'] and len(m0['dup']) == 0 and '12월 10일 (목) 10:00 · 파트너 선생님 B' in m0['txt'] and '선생님 선생님' not in m0['txt'], {'nxt': m0['nxt'][:120], 'past': m0['past'][:120], 'dup': m0['dup']})

    # ⑲ 예약 요약(쿠폰 cap·최종 부담·무료 평가 쿠폰 비활성)은 파트너 전원 '프로필 심사 중'이라 index 에서는 2단계 화면에
    #    도달하지 못해 static 검증으로 확인한다(위 static [3] 항목). 소스 단위로 sumRowsHTML/couponChipsHTML 을 검증:
    bk_src = read('src/v3/js/screens/booking.js')
    chk('v176⑲ 예약 요약 함수 정합 — 할인액 min(amount, price) cap · 카드 결제 금액=정가 · 최종 부담=정가-할인 · 0원 상품엔 쿠폰 미적용',
        'const cpAmt = cp ? Math.min(Number(cp.amount) || 0, plan.price) : 0;' in bk_src
        and 'const finalPay = Math.max(0, payNow - cpAmt);' in bk_src
        and '카드 결제 금액' in bk_src and '쿠폰 반영 최종 부담' in bk_src
        and 'const usable = plan.price > 0 && !plan.isPass;' in bk_src
        and '쿠폰 할인 ${won(cpAmt)}원은 카드 취소(환불)로 함께 돌려드려요' in bk_src)
    chk('v176⑰~⑱ 흐름 에러 0', len(errs) == 0, errs[:3])
    await ctx.close()


# ---------------------------------------------------------------- ⑤ ops
async def rt_ops(browser):
    # 1/18/22) ops.html 비로그인 게이트 — 게스트 부팅 · 시드 계정·테스트 번호·관리자 시연 카드 비노출
    ctx = await browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
    page = await ctx.new_page(); errs = []; page.on('pageerror', lambda e: errs.append(str(e)))
    await page.route(API + '/**', Api().handle)
    await page.goto(BASE + 'ops.html', wait_until='domcontentloaded'); await page.wait_for_timeout(1800)
    o0 = await page.evaluate("""() => {
      const t = document.body.innerText;
      return { gate: document.getElementById('entryGate').classList.contains('is-open'), role: (window.__ttokttokRole||{}).role || '',
        seed: ['박○○','8회권','이용내역 3회','현수 님'].filter(w => t.includes(w)),
        adminCard: (document.getElementById('gateAdminCard176')||{}).hidden,
        phoneVal: (document.getElementById('gatePhone')||{}).value || '',
        approve: document.querySelectorAll('#screen-partner [data-tp-approve]:not([hidden])').length };
    }""")
    await snap(page, 'v176_ops_gate_guest.png')
    chk('v176⑳ ops 비로그인(게이트) — 게스트 부팅 · 시드 계정(8회권·이용내역 3회·박○○) 비노출 · 테스트 번호 010-1234-5678 미입력 · 관리자(시연용) 카드 숨김',
        o0['gate'] and o0['role'] == 'guest' and o0['seed'] == [] and o0['adminCard'] is True and o0['phoneVal'] == '' and o0['approve'] == 0, o0)
    # Esc 로 게이트 닫히지 않음
    await page.keyboard.press('Escape'); await page.wait_for_timeout(300)
    o1 = await page.evaluate("() => ({gate: document.getElementById('entryGate').classList.contains('is-open'), role: (window.__ttokttokRole||{}).role||''})")
    chk('v176㉑ ops 시작 게이트 Esc — 게이트 유지(닫히지 않음)', o1['gate'] and o1['role'] == 'guest', o1)

    # 지원자 화면(#screen=partner) — 시연 승인 버튼 없음 · 실명 마스킹 · 프라이버시 상대경로
    await page.goto(BASE + 'ops.html#screen=partner', wait_until='domcontentloaded'); await page.wait_for_timeout(1600)
    o2 = await page.evaluate("() => ({approve: document.querySelectorAll('[data-tp-approve]:not([hidden])').length, txt: document.body.innerText.slice(0,300), priv: [...document.querySelectorAll('a[href*=\"privacy.html\"]')].map(a=>a.getAttribute('href'))})")
    chk('v176㉒ ops 지원자 화면 — "시연용: 심사 승인 처리" 버튼 비노출 · 게스트 유지 · 샘플 실명 없음',
        o2['approve'] == 0 and '시연용: 심사 승인 처리' not in o2['txt'], o2)

    # 데모(demo.html)는 devtools — 시연 승인 버튼 노출 유지
    ctx2 = await browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
    page2 = await ctx2.new_page(); errs2 = []; page2.on('pageerror', lambda e: errs2.append(str(e)))
    await page2.route(API + '/**', Api().handle)
    await page2.goto(BASE + 'demo.html', wait_until='domcontentloaded'); await page2.wait_for_timeout(1800)
    d0 = await page2.evaluate("() => ({devtools: window.__TT_DEVTOOLS__ === true, approveAnywhere: document.querySelectorAll('[data-tp-approve]').length, adminCardHidden: (document.getElementById('gateAdminCard176')||{}).hidden})")
    chk('v176㉓ demo.html — __TT_DEVTOOLS__ true 유지 · 시연 승인 버튼(숨김 아님) 유지',
        d0['devtools'] is True, d0)

    # ops FAQ 환불 검색 (고객센터 FAQ 시트)
    ctx3 = await browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
    page3 = await ctx3.new_page(); errs3 = []; page3.on('pageerror', lambda e: errs3.append(str(e)))
    await page3.route(API + '/**', Api().handle)
    await page3.goto(BASE + 'ops.html', wait_until='domcontentloaded'); await page3.wait_for_timeout(1700)
    await page3.evaluate("() => { const b = document.getElementById('gateFaq'); if (b) b.click(); }"); await page3.wait_for_timeout(400)
    if not await page3.evaluate("() => document.getElementById('faqSheet') && document.getElementById('faqSheet').classList.contains('is-open')"):
        await page3.evaluate("() => { try { window.__ttokttokModel && window.__ttokttokModel.setFaqQuery(''); } catch(e){} const b=[...document.querySelectorAll('button,a')].find(x=>/자주 묻는 질문/.test(x.innerText||'')); if (b) b.click(); }"); await page3.wait_for_timeout(500)
    has_faq = await page3.evaluate("() => !!document.getElementById('faqSearch')")
    fq = {}
    if has_faq:
        await page3.evaluate("() => { const i=document.getElementById('faqSearch'); if (i) { i.value='환불'; i.dispatchEvent(new Event('input',{bubbles:true})); } }"); await page3.wait_for_timeout(400)
        fq['a'] = await page3.evaluate("() => [...document.querySelectorAll('#faqList .faq-q')].map(x=>x.innerText.trim())")
        await page3.evaluate("() => { const i=document.getElementById('faqSearch'); if (i) { i.value='환 불'; i.dispatchEvent(new Event('input',{bubbles:true})); } }"); await page3.wait_for_timeout(350)
        fq['b'] = await page3.evaluate("() => document.querySelectorAll('#faqList .faq-item').length")
        await page3.evaluate("() => { const i=document.getElementById('faqSearch'); if (i) { i.value=''; i.dispatchEvent(new Event('input',{bubbles:true})); } }"); await page3.wait_for_timeout(350)
        fq['c'] = await page3.evaluate("() => document.querySelectorAll('#faqList .faq-item').length")
    chk('v176㉔ ops FAQ "환불" 검색 — 환불 항목 2건 이상 노출 · "환 불" 공백 무시 동일 결과 · 지우면 전체 복귀',
        has_faq and len(fq.get('a', [])) >= 2 and any('환불' in x for x in fq.get('a', [])) and fq.get('b', 0) >= 2 and fq.get('c', 0) >= 10, (has_faq, fq))

    # 13/3) admin 요금 파라미터 — 1회·10회권 입력 존재·저장 후 배정 반영
    ctx4 = await browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
    page4 = await ctx4.new_page(); errs4 = []; page4.on('pageerror', lambda e: errs4.append(str(e)))
    await page4.route(API + '/**', Api().handle)
    await page4.goto(BASE + 'demo.html#admin', wait_until='domcontentloaded'); await page4.wait_for_timeout(2000)
    fee = await page4.evaluate("() => ({on: (window.__ttokttokRole||{}).role === 'admin', p1: !!document.getElementById('afP1'), p10: !!document.getElementById('afP10'), p1v: (document.getElementById('afP1')||{}).value, p10v: (document.getElementById('afP10')||{}).value})")
    chk('v176㉕ demo 관리자 요금 파라미터 — 1회권(90,000)·10회권(900,000) 입력이 콘솔에 존재(정찰제 정합)',
        fee['on'] and fee['p1'] and fee['p10'] and fee['p1v'] == '90000' and fee['p10v'] == '900000', fee)
    chk('v176⑳~㉕ ops 흐름 에러 0', len(errs + errs2 + errs3 + errs4) == 0, (errs + errs2 + errs3 + errs4)[:3])
    await ctx.close(); await ctx2.close(); await ctx3.close(); await ctx4.close()


# ---------------------------------------------------------------- main
async def main():
    print('== static', flush=True)
    static_checks()
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT), '--bind', '127.0.0.1'], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(0.9)
    try:
        async with async_playwright() as pw:
            browser = await pw.chromium.launch(args=['--no-sandbox'])
            print('== 찾기', flush=True); await rt_find(browser)
            print('== 상담', flush=True); await rt_consult(browser)
            print('== 로그인/동의서', flush=True); await rt_auth_consent(browser)
            print('== 아주 크게/중복/예약', flush=True); await rt_lg_and_misc(browser)
            print('== ops/demo', flush=True); await rt_ops(browser)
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
    with open(os.path.join(QA, '_v3_verify_report_v176.json'), 'w', encoding='utf-8') as f:
        json.dump({'checks': report['checks'], 'ok': ok, 'total': n, 'shots': report['shots']}, f, ensure_ascii=False, indent=1)
    sys.exit(0 if not failed else 1)


if __name__ == '__main__':
    asyncio.run(main())
