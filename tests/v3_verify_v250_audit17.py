#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""똑똑쌤 v241 — 수석 5인 전수 감사(v240 / report.md) 17건 재발 방지 신규 단정 테스트.

P0 1 · P1 8 · P2 8 = 17건 전부를 390×844 모바일 Chromium 으로 실제 DOM·기하·동작을 단정한다.
서버(*.sslip.io)는 전부 모의 응답 — 실전송·실결제·실DB 쓰기 0건.
캡처: /workspace/downloads/v250-verify/
실행: python3 tests/v3_verify_v241_audit17.py
"""
import asyncio
import json
import os
import subprocess
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8941
BASE = f'http://127.0.0.1:{PORT}/'
SHOT_DIR = '/workspace/downloads/v250-verify'
try:
    os.makedirs(SHOT_DIR, exist_ok=True)
except Exception:
    SHOT_DIR = os.path.join(ROOT, 'artifacts', 'v250-verify')
    os.makedirs(SHOT_DIR, exist_ok=True)

syslibs = '/workspace/work/ttokttok-next/qa/syslibs/usr/lib/x86_64-linux-gnu'
if os.path.isdir(syslibs):
    os.environ['LD_LIBRARY_PATH'] = syslibs + ':' + os.environ.get('LD_LIBRARY_PATH', '')
from playwright.async_api import async_playwright

WD_FALSE = "Object.defineProperty(Navigator.prototype, 'webdriver', { get: () => false, configurable: true });"
USER_AUTH = "localStorage.setItem('ttokttok_auth_session_v1', JSON.stringify({token:'audit17-token', phone:'01012345678', trust_until:9999999999}));"
ADMIN_AUTH = ("localStorage.setItem('ttokttok_auth_session_v1', JSON.stringify({token:'audit17-token', phone:'01092188577', trust_until:9999999999, admin:true, role:'admin', admin_token:'audit17-admin'}));"
              "localStorage.setItem('ttokttok_admin_session_v1', JSON.stringify({token:'audit17-admin', phone:'01092188577', trust_until:9999999999}));")

ROW = {'id': 't-901', 'name': '김O', 'license': '물리치료사', 'field': '정형·통증', 'districts': ['고양시 일산동구'], 'days': ['월', '수'],
       'verified': {'license': 'verified', 'career': 'verified'}, 'insuranceChecked': True, 'bookable': True, 'career': '10년 이상'}
INTAKE_ITEMS = [
    {'id': 'INQ-2601', 'kind': 'booking', 'name': '홍길동', 'phone': '010-1111-2222', 'receivedAt': '2026-12-30T05:00:00Z', 'region': '일산동구', 'symptoms': '무릎 통증', 'status': 'received', 'localNo': 'TT-261230-0011', 'dateIso': '2026-12-31', 'time': '오전 10:00', 'passName': '첫 방문 평가'},
    {'id': 'INQ-2602', 'kind': 'teacher', 'name': '김하늘', 'phone': '010-3333-4444', 'receivedAt': '2026-12-29T05:00:00Z', 'field': '정형·통증', 'career': '5년', 'license': '물리치료사', 'status': 'received'},
]

results = []


def chk(name, cond, detail=''):
    results.append((name, bool(cond), detail))
    print(('PASS ' if cond else 'FAIL ') + name + (' — ' + str(detail)[:1200] if detail and not cond else ''), flush=True)


class Mock:
    def __init__(self):
        self.intake = INTAKE_ITEMS
        self.approved = []
        self.records = []
        self.booking_ok = True

    async def route(self, r):
        u = r.request.url
        if '/api/admin/session' in u:
            return await r.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'admin': True, 'phone': '010-****-8577', 'owner': True}))
        if '/api/intake/list' in u:
            return await r.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'items': self.intake}, ensure_ascii=False))
        if '/api/intake/booking' in u:
            return await r.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': self.booking_ok, 'id': 'inq-audit17'} if self.booking_ok else {'ok': False, 'error': 'fail'}, ensure_ascii=False))
        if '/api/teachers/approved' in u or '/api/teachers' in u:
            return await r.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'items': self.approved, 'updated': 1}, ensure_ascii=False))
        if '/api/records' in u:
            return await r.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'records': self.records}, ensure_ascii=False))
        if '/api/reviews' in u:
            return await r.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'items': [], 'summary': {'count': 0, 'avgStars': 0}}))
        if '/api/admin/staff' in u:
            return await r.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'owner': {'name': '임현수', 'phoneMasked': '010-****-8577', 'roleLabel': '대표'}, 'staff': [], 'viewer': {'owner': True}, 'history': []}, ensure_ascii=False))
        return await r.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'items': [], 'messages': [], 'records': [], 'ledger': [], 'balance': 0, 'summary': {'count': 0, 'avgStars': 0}}, ensure_ascii=False))


async def new_page(browser, init=None, w=390, h=844):
    ctx = await browser.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR', timezone_id='Asia/Seoul')
    await ctx.add_init_script(WD_FALSE)
    if init:
        await ctx.add_init_script(init)
    pg = await ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
    mock = Mock()
    await pg.route('**/*sslip.io/**', mock.route)
    return ctx, pg, errs, mock


async def shot(pg, name, locator=None):
    try:
        if locator:
            await pg.locator(locator).first.screenshot(path=os.path.join(SHOT_DIR, name))
        else:
            await pg.screenshot(path=os.path.join(SHOT_DIR, name))
    except Exception as e:
        print('shot fail', name, e)


async def goto(pg, hash_, wait=900):
    await pg.goto(BASE + 'index.html?intro=0&gate=0' + hash_, wait_until='domcontentloaded')
    await pg.wait_for_timeout(wait)


async def s2_setup(pg, extra_bookings=None):
    """보험 활성 + 승인 파트너 1명(live-t-901) 적용 — 모의 응답 전용."""
    await pg.evaluate("() => { window.__ttokttok.policy.insuranceActive = true; }")
    await pg.evaluate("(row) => { window.__ttPartnerSync.apply([row]); }", ROW)
    await pg.wait_for_timeout(500)
    if extra_bookings is not None:
        await pg.evaluate("(bks) => { const s = window.__ttokttok.state; s.bookings = bks; s.reservation = Object.assign({}, s.reservation, bks[0] || {}); }", extra_bookings)
        await pg.wait_for_timeout(200)


async def main():
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT), '--bind', '127.0.0.1'], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    await asyncio.sleep(1)
    all_errs = []
    try:
        async with async_playwright() as pw:
            br = await pw.chromium.launch(args=['--no-sandbox'])

            # ══ P0-1 · ops.html maskName195 → 접수 목록 정상 렌더 ═════════════════════
            ctx, pg, errs, mock = await new_page(br, init="localStorage.setItem('ttokttok_admin_session_v1', JSON.stringify({token:'admin-tok-123', phone:'01012345678', saved_at:'2026-12-30T01:00:00Z', trust_until:4102444800}));")
            await pg.goto(BASE + 'ops.html#screen=admin', wait_until='domcontentloaded'); await pg.wait_for_timeout(2400)
            i0 = await pg.evaluate("""() => ({ txt: (document.getElementById('adminIntake80') || {}).innerText.replace(/\\s+/g, ' ').slice(0, 400), sub: (document.getElementById('adminIntakeSub80') || {}).innerText || '' })""")
            chk('P0-1a ops 관리자 접수 목록 — maskName195 ReferenceError 0 · "서버에서 접수 목록을 불러오는 중…" 0 · 홍**·김** 마스킹 렌더 · 접수 2건',
                not [e for e in errs if 'maskName195' in e] and not errs and '불러오는 중' not in i0['txt'] and '홍**' in i0['txt'] and '김**' in i0['txt'] and '2건' in i0['sub'] and '홍길동' not in i0['txt'], [i0, errs[:3]])
            # 운영 콘솔 '더보기' → '전체 현황 · 접수 보기' 에서 실제 표시 상태 확인 · 캡처
            await pg.evaluate("() => { const b = [...document.querySelectorAll('[data-s88]')].find(x => x.dataset.s88 === 'admin:tools'); if (b) b.click(); }"); await pg.wait_for_timeout(700)
            await pg.evaluate("() => { const b = document.querySelector('[data-a104-open=all]'); if (b) b.click(); }"); await pg.wait_for_timeout(800)
            i0b = await pg.evaluate("""() => { const el = document.getElementById('adminIntake80'); const r = el.getBoundingClientRect(); return { h: Math.round(r.height), disp: getComputedStyle(el).display, rows: el.querySelectorAll('.intake-row').length, txt: el.innerText.replace(/\\s+/g, ' ').slice(0, 200) }; }""")
            chk('P0-1c ops 접수 목록 화면 표시 — 더보기 > 전체 현황·접수 보기에서 #adminIntake80 높이 > 100 · 접수 행 2개 렌더(오류 문구 0) · 홍**·김** 표시',
                i0b['h'] > 100 and i0b['disp'] != 'none' and i0b['rows'] == 2 and '홍**' in i0b['txt'] and '김**' in i0b['txt'] and '불러오는 중' not in i0b['txt'], i0b)
            await pg.evaluate("() => document.getElementById('adminIntake80').scrollIntoView({ block: 'center' })"); await pg.wait_for_timeout(400)
            await shot(pg, 'v241-ops-admin-intake-390.png')
            await ctx.close()

            ctx, pg, errs, mock = await new_page(br, init="localStorage.setItem('ttokttok_admin_session_v1', JSON.stringify({token:'admin-tok-123', phone:'01012345678', saved_at:'2026-12-30T01:00:00Z', trust_until:4102444800}));")
            await pg.goto(BASE + 'ops.html#screen=tp-home', wait_until='domcontentloaded'); await pg.wait_for_timeout(2200)
            chk('P0-1b ops 선생님 모드(관리자 세션 잔존) — maskName195 ReferenceError 0 · 콘솔 오류 0',
                not [e for e in errs if 'maskName195' in e] and not errs, errs[:3])
            await ctx.close()

            # ══ P1-1 · .rows .row 좌우 패딩 0 복원 ═════════════════════════════════
            ctx, pg, errs, mock = await new_page(br)
            await goto(pg, '#/home')
            await pg.click('#tabStart'); await pg.wait_for_timeout(500)
            await pg.click('#hub-pricing'); await pg.wait_for_timeout(520)
            await pg.click('#pricingPolicy243'); await pg.wait_for_timeout(500)
            p1 = await pg.evaluate("""() => { const card = document.querySelector('#sheetBody .card.rows'); const row = card.querySelector('.row'); const k = row.querySelector('.k'); const cr = card.getBoundingClientRect(); const kr = k.getBoundingClientRect();
              return { pad: getComputedStyle(card).paddingLeft, kInset: Math.round(kr.left - cr.left), cardL: Math.round(cr.left), kL: Math.round(kr.left) }; }""")
            chk('P1-1a 정책 시트 .card.rows — 좌우 패딩 19px · 행 라벨이 카드 테두리에 닿지 않음(인셋 ≥ 18px)',
                p1['pad'] == '19px' and p1['kInset'] >= 18, p1)
            await shot(pg, 'v241-home-policy-sheet-rowpad-390.png')
            await pg.keyboard.press('Escape'); await pg.wait_for_timeout(350)
            await goto(pg, '#/detail/A')
            p1b = await pg.evaluate("""() => { const card = document.querySelector('.screen[data-screen="detail"] .card.rows'); const k = card.querySelector('.row .k'); const kr = k.getBoundingClientRect(); const cs = getComputedStyle(card);
              return { kLeft: Math.round(kr.left), border: cs.borderTopWidth, txt: card.innerText.replace(/\\s+/g, ' ').slice(0, 40) }; }""")
            chk('P1-1b 상세 방문 안내 — 풀프레임 평면 목록(테두리 0) · 라벨이 화면 좌측에서 20px 인셋(테두리에 닿지 않음)', p1b['border'] == '0px' and p1b['kLeft'] >= 19 and '방문 지역' in p1b['txt'], p1b)
            await pg.evaluate("() => { document.querySelector('.screen[data-screen=\"detail\"] .card.rows').scrollIntoView({ block: 'center' }); }"); await pg.wait_for_timeout(350)
            await shot(pg, 'v241-detail-rows-rowpad-390.png')
            await ctx.close()

            # ══ P1-2 · 찾기 추천·최근 검색어 칩 복구 ═══════════════════════════════
            ctx, pg, errs, mock = await new_page(br)
            await goto(pg, '#/find')
            await pg.click('#findQ'); await pg.wait_for_timeout(350)
            p12 = await pg.evaluate("""() => { const box = document.getElementById('findSuggBox'); const q = document.getElementById('findQ');
              return { box: !!box, hidden: box ? box.hidden : null, chips: box ? [...box.querySelectorAll('.sugg-chip')].map(x => x.innerText.trim()) : [], datalist: !!document.getElementById('findSugg161'), listAttr: q.getAttribute('list') }; }""")
            chk('P1-2a 찾기 포커스 — #findSuggBox 표시(추천 칩 ≥3) · datalist 중복 UI 제거',
                p12['box'] and p12['hidden'] is False and len(p12['chips']) >= 3 and not p12['datalist'] and not p12['listAttr'], p12)
            await shot(pg, 'v241-find-suggest-390.png')
            await pg.click('#findSuggBox .sugg-chip'); await pg.wait_for_timeout(500)
            p12b = await pg.evaluate("() => ({ q: document.getElementById('findQ').value, cards: document.querySelectorAll('#teacherList .fcard225').length, boxHidden: document.getElementById('findSuggBox') ? document.getElementById('findSuggBox').hidden : null })")
            chk('P1-2b 추천 칩 탭 — 검색어 입력·예시 카드 결과 표시(≥1) · 추천 박스 숨김/제거', p12b['q'] and p12b['cards'] >= 1 and p12b['boxHidden'] in (True, None), p12b)
            await ctx.close()

            # ══ P1-5 · 찾기 placeholder ↔ 예시 데이터 일치 ═════════════════════════
            ctx, pg, errs, mock = await new_page(br)
            await goto(pg, '#/find')
            ph0 = await pg.evaluate("() => document.getElementById('findQ').placeholder")
            res = {}
            for q in ('뇌졸중', '보행', '균형'):
                await pg.fill('#findQ', q); await pg.wait_for_timeout(420)
                res[q] = await pg.evaluate("() => document.querySelectorAll('#teacherList .fcard225').length")
            await pg.fill('#findQ', '허리디스크'); await pg.wait_for_timeout(420)
            zero = await pg.evaluate("() => ({ cards: document.querySelectorAll('#teacherList .fcard225').length, txt: (document.getElementById('findResults').innerText || '').replace(/\\s+/g, ' ').slice(0, 200) })")
            chk('P1-5a 찾기 S0 placeholder — "예) 뇌졸중, 보행, 균형" · 예시 검색어가 모두 결과 ≥1 · 없는 검색어는 정직 0건 안내',
                ph0 == '예) 뇌졸중, 보행, 균형' and all(v >= 1 for v in res.values()) and zero['cards'] == 0 and '검색 결과가 없어요' in zero['txt'], [ph0, res, zero])
            await shot(pg, 'v241-find-search-bogus-390.png')
            p15b = await pg.evaluate("() => document.getElementById('findQ').placeholder")
            await ctx.close()
            ctx, pg, errs, mock = await new_page(br, init=USER_AUTH)
            await goto(pg, '#/find'); await s2_setup(pg)
            ph2 = await pg.evaluate("() => document.getElementById('findQ').placeholder")
            chk('P1-5b 찾기 S2(실선생님) placeholder — "회전근개, 무릎수술, 허리디스크 등" 유지', ph2 == '회전근개, 무릎수술, 허리디스크 등', [ph2])
            await ctx.close()

            # ══ P1-3 · 관리 S0 빈 카드 3줄 → 1줄 + 문구 중복 제거 ═════════════════
            ctx, pg, errs, mock = await new_page(br, init=USER_AUTH)
            await goto(pg, '#/records', 800)
            p13 = await pg.evaluate("""() => { const e = document.getElementById('manageEmptyCard'); if (!e) return { missing: true }; const h = e.querySelector('h3'); const hs = getComputedStyle(h); const hr = h.getBoundingClientRect();
              return { eyebrow: e.querySelector('.eyebrow').innerText.trim(), h3: h.innerText.trim(), lines: Math.round(hr.height / parseFloat(hs.lineHeight)), p: e.querySelector('p:not(.eyebrow)').innerText.replace(/\\s+/g, ' ').trim(), brs: e.querySelectorAll('h3 br').length }; }""")
            chk('P1-3 관리 S0 빈 카드(v245) — eyebrow "무료 평가 쿠폰" · h3 "아직 방문 일정이 없어요"(1줄·중복 0) · 안내문 분리',
                not p13.get('missing') and p13['eyebrow'] == '무료 평가 쿠폰' and p13['h3'] == '아직 방문 일정이 없어요' and p13['lines'] == 1 and p13['brs'] == 0 and
                '원하는 선생님을 골라 처음 결제할 때 무료 평가 쿠폰이 적용돼요.' in p13['p'], p13)
            await shot(pg, 'v241-records-s0-empty-390.png', '#manageEmptyCard')
            await ctx.close()

            # ══ P1-6 · 완료 화면 enum 제거 ═════════════════════════════════════════
            ctx, pg, errs, mock = await new_page(br, init=USER_AUTH)
            await goto(pg, '#/home', 700); await s2_setup(pg)
            await pg.evaluate("""() => { const s = window.__ttokttok.state; s.reservation = Object.assign({}, s.reservation, {id:'TT-261230-9917', partnerId:'live-t-901', planId:'once', dateIso:'2026-12-31', time:'오전 10:00', addr:'파주시', status:'requested', paymentStatus:'paid', method:'카드'}); location.hash = '#/done'; }""")
            await pg.wait_for_timeout(700)
            p16 = await pg.evaluate("""() => { const t = (document.getElementById('doneStateNote241') || {}).innerText || ''; const all = document.getElementById('screen').innerText; return { note: t.replace(/\\s+/g, ' ').trim(), hasReq: /requested\\s*\\(/.test(all), hasConf: /confirmed\\s*\\(/.test(all), hasEnum: /\\brequested\\b|\\bconfirmed\\b/.test(all) }; }""")
            chk('P1-6 완료 화면 상태 안내 — 내부 enum(requested/confirmed) 노출 0 · "선생님 확인 대기"에서 "예약 확정"으로 한국어만',
                p16['note'] and not p16['hasEnum'] and not p16['hasReq'] and not p16['hasConf'] and '선생님 확인 대기' in p16['note'] and '예약 확정' in p16['note'], p16)
            await shot(pg, 'v241-done-fullframe-390.png')
            await shot(pg, 'v241-done-note-390.png', '#doneStateNote241')
            await ctx.close()

            # ══ P1-7 · 상세 '상담 신청하기' → 상담 폼 펼친 채 열림 ═════════════════
            ctx, pg, errs, mock = await new_page(br)
            await goto(pg, '#/booking/A')
            await pg.click('#screen [data-act="consult"]'); await pg.wait_for_timeout(800)
            p17 = await pg.evaluate("""() => { const w = document.getElementById('inqFormWrap'); const b = document.getElementById('inqOpen211'); return { hash: location.hash, room: !!document.getElementById('consultRoom226'), formVisible: !!w && !w.hidden, expanded: b ? b.getAttribute('aria-expanded') : null, name: !!document.getElementById('inqName') }; }""")
            chk('P1-7 예약 차단 화면 상담 CTA(v249: 상세 상담 링크 제거) — 상담팀 방 + 상담 폼 펼침(#inqFormWrap 표시 · aria-expanded true) · 이름 필드 존재',
                p17['hash'].startswith('#/consult') and p17['room'] and p17['formVisible'] and p17['expanded'] == 'true' and p17['name'], p17)
            await shot(pg, 'v241-detail-consult-form-open-390.png')
            await ctx.close()

            # ══ P1-8 · ops 정산 KPI 인셋 + 중복 정리 ═══════════════════════════════
            ctx, pg, errs, mock = await new_page(br, init="localStorage.setItem('ttokttok_admin_session_v1', JSON.stringify({token:'admin-tok-123', phone:'01012345678', saved_at:'2026-12-30T01:00:00Z', trust_until:4102444800}));")
            await pg.goto(BASE + 'ops.html#screen=admin', wait_until='domcontentloaded'); await pg.wait_for_timeout(2200)
            await pg.evaluate("() => { const b = document.querySelector('[data-s88=\"admin:settle\"]'); if (b) b.click(); }"); await pg.wait_for_timeout(900)
            p18 = await pg.evaluate("""() => { const host = document.getElementById('a104First'); const k = host.querySelector('.admin-kpi234'); const old = host.querySelector('.a104-kpi'); const firstChip = k ? k.querySelector('.k234') : null;
              return { padL: k ? getComputedStyle(k).paddingLeft : '', chipInset: (k && firstChip) ? Math.round(firstChip.getBoundingClientRect().left - k.getBoundingClientRect().left) : null, oldDisplay: old ? getComputedStyle(old).display : 'none', txt: k ? k.innerText.replace(/\\s+/g, ' ') : '', visibleKpis: [...host.children].filter(c => getComputedStyle(c).display !== 'none' && (c.classList.contains('admin-kpi234') || c.classList.contains('a104-kpi'))).length }; }""")
            chk('P1-8 ops 정산 탭 — KPI 칩 레일 좌우 16px 인셋(첫 칩 ≥16px) · 구형 .a104-kpi 숨김으로 지표 단일화(보이는 KPI 줄 1) · "정산 대기"·"지급 예정" 표시',
                p18['padL'] == '16px' and p18['chipInset'] is not None and p18['chipInset'] >= 16 and p18['oldDisplay'] == 'none' and p18['visibleKpis'] == 1 and '정산 대기' in p18['txt'] and '지급 예정' in p18['txt'], p18)
            await shot(pg, 'v241-ops-settle-kpi-390.png', '#a104First')
            await ctx.close()

            # ══ P1-4 · 하위 화면 풀프레임 문법 확장 ═══════════════════════════════
            ctx, pg, errs, mock = await new_page(br)
            await goto(pg, '#/detail/A')
            p14a = await pg.evaluate("""() => { const secs = [...document.querySelectorAll('.screen[data-screen="detail"] .sec')]; const b = secs[0]; const n = secs[1]; const cs = getComputedStyle(b); const br = b.getBoundingClientRect(); const nr = n.getBoundingClientRect();
              return { n: secs.length, w: Math.round(br.width), l: Math.round(br.left), rad: cs.borderTopLeftRadius, bg: cs.backgroundColor, bd: cs.borderTopColor, gap: Math.round(nr.top - br.bottom), shadow: cs.boxShadow, head: (() => { const h = document.querySelector('.detail-head233'); const hr = h.getBoundingClientRect(); return { w: Math.round(hr.width), rad: getComputedStyle(h).borderTopLeftRadius }; })() }; }""")
            chk('P1-4a 상세 풀프레임 — 밴드 폭 390·좌 0·반경 0·흰 배경·헤어라인 rgb(236,238,241)·밴드 간 8px 디바이더·그림자 none·프로필 밴드 반경 0',
                p14a['n'] >= 6 and p14a['w'] == 390 and p14a['l'] == 0 and p14a['rad'] == '0px' and p14a['bg'] == 'rgb(255, 255, 255)' and p14a['bd'] == 'rgb(236, 238, 241)' and p14a['gap'] == 8 and p14a['shadow'] == 'none' and p14a['head']['w'] == 390 and p14a['head']['rad'] == '0px', p14a)
            await shot(pg, 'v241-detail-fullframe-390.png')
            await ctx.close()

            ctx, pg, errs, mock = await new_page(br)
            await goto(pg, '#/consult')
            p14b = await pg.evaluate("""() => { const e = document.getElementById('consultEmpty250'); if (!e) return { missing: true }; const cs = getComputedStyle(e); const r = e.getBoundingClientRect();
              const scr = document.querySelector('.screen[data-screen="consult"]'); const ss = getComputedStyle(scr);
              return { w: Math.round(r.width), l: Math.round(r.left), rad: cs.borderTopLeftRadius, bg: ss.backgroundColor, shadow: cs.boxShadow, btnShadow: getComputedStyle(document.getElementById('consultEmptyLogin250')).boxShadow }; }""")
            chk('P1-4b 상담(채팅) 탭 빈 상태 풀프레임(v250) — 빈 상태 밴드 폭 390·좌 0·반경 0·흰 배경·그림자 none(빈 상태·로그인 버튼)',
                not p14b.get('missing') and p14b['w'] == 390 and p14b['l'] == 0 and p14b['rad'] == '0px' and p14b['bg'] == 'rgb(255, 255, 255)' and p14b['shadow'] == 'none' and p14b['btnShadow'] == 'none', p14b)
            await shot(pg, 'v241-consult-list-fullframe-390.png')
            await goto(pg, '#/find')
            await pg.click('#findHonest225 [data-act="toconsult"]'); await pg.wait_for_timeout(700)
            p14c = await pg.evaluate("""() => { const inq = document.getElementById('inquiry'); const r = inq.getBoundingClientRect(); const cs = getComputedStyle(inq); const b = document.getElementById('inqOpen211'); const bs = b ? getComputedStyle(b) : null;
              return { w: Math.round(r.width), l: Math.round(r.left), bg: cs.backgroundColor, rad: cs.borderTopLeftRadius, openRad: bs ? bs.borderTopLeftRadius : '', openShadow: bs ? bs.boxShadow : '', secHead: (inq.querySelector('.sec-head h3') || {}).innerText || '' }; }""")
            chk('P1-4c 상담 신청(팀 방) — "메시지 남기기" 폼 밴드 폭 390·좌 0·흰 배경·반경 0 · 상담 신청 토글 카드 반경 0·그림자 none',
                p14c['w'] == 390 and p14c['l'] == 0 and p14c['bg'] == 'rgb(255, 255, 255)' and p14c['rad'] == '0px' and p14c['openRad'] == '0px' and p14c['openShadow'] == 'none' and p14c['secHead'] == '메시지 남기기', p14c)
            await shot(pg, 'v241-consult-room-fullframe-390.png')
            await ctx.close()

            ctx, pg, errs, mock = await new_page(br, init=USER_AUTH)
            await goto(pg, '#/home', 700); await s2_setup(pg)
            await pg.evaluate("() => { location.hash = '#/booking/live-t-901'; }"); await pg.wait_for_timeout(900)
            p14d = await pg.evaluate("""() => { const cards = [...document.querySelectorAll('.screen[data-screen="booking"] .book-card')]; const c = cards[0]; const cs = getComputedStyle(c); const r = c.getBoundingClientRect(); const r2 = cards[1].getBoundingClientRect();
              return { n: cards.length, w: Math.round(r.width), l: Math.round(r.left), rad: cs.borderTopLeftRadius, bg: cs.backgroundColor, bd: cs.borderTopColor, shadow: cs.boxShadow, gap: Math.round(r2.top - r.bottom) }; }""")
            chk('P1-4d 예약 화면 풀프레임 — book-card 폭 390·좌 0·반경 0·흰 배경·헤어라인·그림자 none·카드 간 8px',
                p14d['n'] >= 3 and p14d['w'] == 390 and p14d['l'] == 0 and p14d['rad'] == '0px' and p14d['bg'] == 'rgb(255, 255, 255)' and p14d['bd'] == 'rgb(236, 238, 241)' and p14d['shadow'] == 'none' and p14d['gap'] == 8, p14d)
            await shot(pg, 'v241-booking-fullframe-390.png')
            await ctx.close()

            ctx, pg, errs, mock = await new_page(br, init=USER_AUTH)
            await goto(pg, '#/home', 700); await s2_setup(pg, extra_bookings=[{'id': 'BK-1', 'partnerId': 'live-t-901', 'planId': 'once', 'dateIso': '2026-12-31', 'time': '오전 10:00', 'addr': '파주시', 'status': 'confirmed', 'createdAt': '2026-12-25T00:00:00Z'}])
            await pg.evaluate("() => { location.hash = '#/records'; }"); await pg.wait_for_timeout(800)
            await pg.click('#msegLogs'); await pg.wait_for_timeout(800)
            p14e = await pg.evaluate("""() => { const h = document.querySelector('.screen[data-screen="records"] .rec-hero'); const hr = h.getBoundingClientRect(); const hs = getComputedStyle(h); const card = document.querySelector('#manageLogsPane .card'); const cr = card.getBoundingClientRect(); const cs = getComputedStyle(card);
              return { heroW: Math.round(hr.width), heroL: Math.round(hr.left), heroRad: hs.borderTopLeftRadius, cardW: Math.round(cr.width), cardL: Math.round(cr.left), cardRad: cs.borderTopLeftRadius, cardBg: cs.backgroundColor, over: document.getElementById('scroll').scrollWidth - document.getElementById('scroll').clientWidth }; }""")
            chk('P1-4e 관리>기록 히어로 풀프레임 — rec-hero 폭 390·좌 0·반경 0 · 타임라인 카드 폭 390·반경 0·흰 배경 · 가로 넘침 0',
                p14e['heroW'] == 390 and p14e['heroL'] == 0 and p14e['heroRad'] == '0px' and p14e['cardW'] == 390 and p14e['cardL'] == 0 and p14e['cardRad'] == '0px' and p14e['cardBg'] == 'rgb(255, 255, 255)' and p14e['over'] <= 0, p14e)
            await shot(pg, 'v241-records-logs-fullframe-390.png')
            await ctx.close()

            # ══ P2-1 · 상담 완료 상태 '접기 −' 토글 제거 ═══════════════════════════
            ctx, pg, errs, mock = await new_page(br)
            await goto(pg, '#/find')
            await pg.click('#findHonest225 [data-act="toconsult"]'); await pg.wait_for_timeout(700)
            if await pg.evaluate("() => { const w = document.getElementById('inqFormWrap'); return !w || w.hidden; }"):
                await pg.click('#inqOpen211'); await pg.wait_for_timeout(400)
            await pg.fill('#inqName', '홍길동'); await pg.fill('#inqPhone', '01012345678'); await pg.wait_for_timeout(150)
            await pg.click('#inqAgree'); await pg.wait_for_timeout(150)
            await pg.click('#inqSubmit'); await pg.wait_for_timeout(800)
            p21 = await pg.evaluate("""() => { const done = document.getElementById('inqDone'); const btn = document.getElementById('inqOpen211'); const wrap = document.getElementById('inqFormWrap');
              return { doneVisible: !!done && !done.hidden, toggle: btn ? getComputedStyle(btn).display : 'absent', wrapHidden: wrap ? wrap.hidden : null, txt: document.getElementById('screen').innerText.includes('접기 −') }; }""")
            chk('P2-1 상담 신청 완료 — 완료 카드 표시 · "상담 신청 접기 −" 토글 제거(버튼 없음) · 폼 숨김',
                p21['doneVisible'] and p21['toggle'] == 'absent' and p21['wrapHidden'] is True and not p21['txt'], p21)
            await shot(pg, 'v241-consult-done-no-toggle-390.png')
            await ctx.close()

            # ══ P2-2 · 다음 방문/다가오는 방문 중복 제거 ═══════════════════════════
            bks = [
                {'id': 'BK-1', 'partnerId': 'live-t-901', 'planId': 'once', 'dateIso': '2026-12-31', 'time': '오전 10:00', 'addr': '파주시', 'status': 'confirmed', 'createdAt': '2026-12-25T00:00:00Z'},
                {'id': 'BK-2', 'partnerId': 'live-t-901', 'planId': 'eval', 'dateIso': '2027-01-03', 'time': '오후 2:00', 'addr': '파주시', 'status': 'requested', 'createdAt': '2026-12-26T00:00:00Z'},
                {'id': 'BK-3', 'partnerId': 'live-t-901', 'planId': 'once', 'dateIso': '2026-12-20', 'time': '오전 11:00', 'addr': '파주시', 'status': 'completed', 'createdAt': '2026-12-18T00:00:00Z'},
            ]
            ctx, pg, errs, mock = await new_page(br, init=USER_AUTH)
            await goto(pg, '#/home', 700); await s2_setup(pg, extra_bookings=bks)
            await pg.evaluate("() => { location.hash = '#/records'; }"); await pg.wait_for_timeout(800)
            p22 = await pg.evaluate("""() => { const next = document.getElementById('manageNextCard'); const list = document.getElementById('manageUpList238'); const rows = list ? [...list.querySelectorAll('.ff-row')] : []; const txt = document.getElementById('manageSchedule').innerText;
              const nextTxt = next ? next.innerText.replace(/\\s+/g, ' ') : '';
              return { next: nextTxt.slice(0, 80), listRows: rows.length, listTxt: rows.map(r => r.innerText.replace(/\\s+/g, ' ').slice(0, 50)), nextCountInList: rows.filter(r => r.innerText.includes('12월 31일')).length, nextInList: list ? list.innerText.includes('12월 31일') : null, hasJan3: list ? list.innerText.includes('1월 3일') : false }; }""")
            chk('P2-2 관리 일정 — 다음 방문 카드(12/31)와 다가오는 방문 목록에 같은 방문 중복 0 · 목록에는 나머지 예정(1/3) 1건만',
                '12월 31일' in p22['next'] and p22['listRows'] == 1 and p22['nextCountInList'] == 0 and p22['hasJan3'], p22)
            await shot(pg, 'v241-records-next-dedup-390.png')
            await ctx.close()

            # ══ P2-3 · 홈 타일 aria '재활 재활' ═════════════════════════════════════
            ctx, pg, errs, mock = await new_page(br)
            await goto(pg, '#/home')
            p23home = await pg.evaluate("() => document.querySelectorAll('#homeSheet244 .cond-chip244').length")
            await goto(pg, '#/find')
            p23 = await pg.evaluate("() => [...document.querySelectorAll('#findTabs225 .ffield247')].map(t => t.getAttribute('aria-label'))")
            chk('P2-3 분야 카드 aria-label(v249) — 홈 분야 칩 0(찾기로 승격) · 찾기 분야 카드 6장 모두 "<분야> · <서브> 분야 보기" · "재활 재활" 중복 0',
                p23home == 0 and len(p23) == 6 and all('분야 보기' in x for x in p23) and not any('재활 재활' in x for x in p23) and all(not x.startswith('소아 재활 재활') for x in p23), [p23home, p23])
            await ctx.close()

            # ══ P2-4 · 마이 관리자 메타 고아 줄바꿈 ═════════════════════════════════
            ctx, pg, errs, mock = await new_page(br, init=ADMIN_AUTH)
            await goto(pg, '#/my', 1200)
            p24 = await pg.evaluate("""() => { const p = document.querySelector('.profile .row1 p'); if (!p) return { missing: true }; const cs = getComputedStyle(p); const r = p.getBoundingClientRect(); return { txt: p.innerText.trim(), lines: Math.round(r.height / parseFloat(cs.lineHeight)), h: Math.round(r.height), lh: cs.lineHeight, role: !!document.getElementById('myRoleSwitch239') }; }""")
            chk('P2-4 마이(관리자) 프로필 메타 — 한 줄("010-••••-8577 · 관리자" 형태) · 고아 줄바꿈 0 · 모드 전환 밴드는 설정(톱니) 화면으로 이동(마이 0)',
                not p24.get('missing') and p24['lines'] == 1 and p24['txt'].endswith('관리자') and p24['txt'].count('\n') == 0 and (not p24['role']), p24)
            await shot(pg, 'v249-my-admin-meta-390.png', '.profile')
            await goto(pg, '#/settings', 900)
            p24b = await pg.evaluate("() => ({ role: !!document.getElementById('myRoleSwitch239'), head: (document.querySelector('#myRoleSwitch239') ? document.querySelector('#myRoleSwitch239').closest('.set-group').querySelector('.set-head h3').innerText.trim() : '') })")
            chk('P2-4b 설정(관리자) — 역할 전환 밴드 유지(#myRoleSwitch239 · 첫 그룹 "역할 전환")', p24b['role'] and p24b['head'] == '역할 전환', p24b)
            await ctx.close()

            # ══ P2-5 · 홈 '상담 신청하기' 2곳 중복 정리 ═══════════════════════════
            ctx, pg, errs, mock = await new_page(br)
            await goto(pg, '#/home')
            p25 = await pg.evaluate("""() => { const els = [...document.querySelectorAll('#screen button, #screen a')].filter(e => e.offsetParent !== null && e.innerText.replace(/\\s+/g, ' ').trim() === '상담 신청하기'); const foot = document.querySelector('#homeQuietLinks223 .qlink223');
              const footN = document.querySelectorAll('#homeFoot240, #homeQuietLinks223, .qlink223, .quiet-links223, .ff240-foot').length;
              const txt = document.getElementById('screen').innerText;
              return { n: els.length, which: els.map(e => e.id || e.className.slice(0, 24)), foot: foot ? foot.innerText.replace(/\\s+/g, ' ').trim() : '', footN,
                footTxt: /상담 문의|선생님 지원하기/.test(txt), chatTop: !!document.querySelector('#screen [data-act="chatTop"]') }; }""")
            chk('P2-5 홈(v245) — 홈에는 "상담 신청하기" 버튼 0곳 · 최하단 상담·지원 링크 줄(#homeFoot240·#homeQuietLinks223·.qlink223) 제거(v245) · 홈 화면에 "상담 문의"·"선생님 지원하기" 0 · 상담은 상단 헤더 상담 아이콘으로',
                p25['n'] == 0 and p25['foot'] == '' and p25['footN'] == 0 and (not p25['footTxt']) and p25['chatTop'], p25)
            await ctx.close()

            # ══ P2-6 · 상담 앵커 헤더 간격 ═════════════════════════════════════════
            ctx, pg, errs, mock = await new_page(br)
            await goto(pg, '#/find')
            await pg.click('#findHonest225 [data-act="toconsult"]'); await pg.wait_for_timeout(900)
            p26 = await pg.evaluate("""() => { const inq = document.getElementById('inquiry'); const top = document.querySelector('.topbar'); const ir = inq.getBoundingClientRect(); const tr = top.getBoundingClientRect(); return { scrollMargin: getComputedStyle(inq).scrollMarginTop, top: Math.round(ir.top), headerBottom: Math.round(tr.bottom), gap: Math.round(ir.top - tr.bottom) }; }""")
            chk('P2-6 상담 앵커 진입 — scroll-margin-top 86px · "메시지 남기기"(#inquiry)가 sticky 헤더 아래 ≥ 12px 여유(기존 4px)',
                p26['scrollMargin'] == '86px' and p26['gap'] >= 12, p26)
            await shot(pg, 'v241-consult-anchor-gap-390.png')
            await ctx.close()

            # ══ P2-7 · 찾기 S0 지역 칩 미반영 정리 ═════════════════════════════════
            ctx, pg, errs, mock = await new_page(br)
            await goto(pg, '#/home')
            await pg.click('#locPill'); await pg.wait_for_timeout(450)
            await pg.click('#locOpts [data-loc="paju"]'); await pg.wait_for_timeout(450)
            await goto(pg, '#/find')
            p27 = await pg.evaluate("""() => { const af = document.getElementById('findActiveFilters'); const chips = af ? [...af.querySelectorAll('.af-chip')].map(x => x.innerText.replace(/\\s+/g, ' ').trim()) : []; const chipTxt = document.querySelector('#homeCats225') ? '' : ''; return { af: !!af, chips, count: (document.getElementById('findCount') || {}).innerText || '' }; }""")
            chk('P2-7 찾기 S0 — 지역(파주) 선택 후에도 적용되지 않는 "지역 · 파주" 칩 미노출(af-chip 0) · 목록은 예시 프로필',
                not p27['af'] and not any('지역' in c for c in p27['chips']), p27)
            await shot(pg, 'v241-find-s0-no-region-chip-390.png')
            await ctx.close()

            # ══ P2-8 · 허브 닫기 토글 도달 불가 정리 ═══════════════════════════════
            ctx, pg, errs, mock = await new_page(br)
            await goto(pg, '#/home')
            await pg.click('#tabStart'); await pg.wait_for_timeout(500)
            p28 = await pg.evaluate("""() => { const w = document.getElementById('sheetWrap'); const ts = document.getElementById('tabStart'); const r = ts.getBoundingClientRect(); const el = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2); return { open: w.classList.contains('on') && w.classList.contains('hub231'), hit: el ? (el.id || el.className || el.tagName) : null, covered: !!(el && !el.closest('#tabStart')) }; }""")
            await pg.keyboard.press('Escape'); await pg.wait_for_timeout(500)
            p28b = await pg.evaluate("() => ({ on: document.getElementById('sheetWrap').classList.contains('on'), exp: document.getElementById('tabStart').getAttribute('aria-expanded') })")
            chk('P2-8 ＋ 시작 허브 — 딤이 탭바를 덮음을 확인(재탭 토글은 도달 불가 → 죽은 코드 제거) · Esc 로 닫힘 · aria-expanded false 복귀',
                p28['open'] and p28['covered'] and not p28b['on'] and p28b['exp'] == 'false', [p28, p28b])
            await ctx.close()

            await br.close()
    finally:
        srv.terminate()

    passed = sum(1 for _, ok, _ in results if ok)
    total = len(results)
    print('\n===== v241 감사 17건 재발 방지 verify: %d / %d =====' % (passed, total), flush=True)
    fails = [(n, d) for n, ok, d in results if not ok]
    if fails:
        print('FAIL:')
        for n, d in fails:
            print('  ✗ ' + n)
    else:
        print('전부 통과')
    print('SHOTS:', SHOT_DIR)
    return 0 if passed == total else 1


if __name__ == '__main__':
    sys.exit(asyncio.run(main()))
