#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""똑똑쌤 v250 검증 — 뮤즈 20시 지시문 P0 5건 (Playwright Chromium, 390 풀프레임).

  A  산출물 HTTP 200 · meta v249 (index·ops·demo)
  B  P0-1 무료 평가 정의 한 문장(홈·상세→상담·쿠폰함) · 10회권 선택이 상세에서 무료 평가로 초기화되지 않음
  C  P0-2 선생님 지원이 본 앱(#/apply) 안에서 진입 → 폼 → 제출 직전까지 · 확정 조건 3개 · 보험 안내 1회 · CTA 잘림 0
  D  P0-3 ＋ 시트 — 핵심 행동 2개 · 잘림 0 (390)
  E  P0-4 상세→상담 맥락 요약 칩 · 명칭 통일 · 전화 상담 충돌 해소(설정 callback 행 · FAQ 문구) · 샘플값 비우기
  F  P0-5 관리·상담·마이 비로그인 빈 화면 보강 + 무료 평가 쿠폰 안내 · 작은 회색 문구 크기/명도
  G  찾기 분야 칩 선택 상태 캡처 · 마이 최하단 캡처
  필수 캡처(/workspace/downloads/v250-verify/):
    v245-home-390.png · v245-find-chip-390.png · v245-detail-to-consult-chip-390.png
    v245-plus-sheet-390.png · v245-teacher-apply-390.png · v245-my-bottom-390.png

실서버 호출 0 — 모든 *.sslip.io 요청은 page.route 모의 응답. 실행: python3 tests/v3_verify_v250_p0five.py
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
SHOT_DIR = os.environ.get('V243_P0FIVE_SHOT_DIR') or '/workspace/downloads/v250-verify'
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
SENTENCE = '원하는 선생님을 골라 처음 결제할 때 무료 평가 쿠폰이 적용돼요.'
ROW = {'id': 't-901', 'name': '김O', 'license': '물리치료사', 'field': '정형·통증', 'districts': ['고양시 일산동구'], 'days': ['월', '수'],
       'verified': {'license': 'verified', 'career': 'verified'}, 'insuranceChecked': True, 'bookable': True, 'career': '10년 이상'}
ROW2 = {'id': 't-902', 'name': '이O', 'license': '작업치료사', 'field': '수술 후 재활', 'districts': ['고양시 일산동구'], 'days': ['화', '목'],
        'verified': {'license': 'verified', 'career': 'verified'}, 'insuranceChecked': True, 'bookable': True, 'career': '7~10년'}

results = []


def chk(name, cond, detail=''):
    results.append((name, bool(cond), detail))
    print(('PASS ' if cond else 'FAIL ') + name + (' — ' + str(detail)[:1400] if detail and not cond else ''), flush=True)


class Mock:
    def __init__(self, approved=None):
        self.approved = approved or []
        self.bodies = []

    async def route(self, r):
        u = r.request.url
        if '/api/teachers/approved' in u or ('/api/teachers' in u and '/api/teachers/mine' not in u):
            body = {'ok': True, 'items': self.approved}
        elif '/api/intake/teacher' in u:
            try:
                self.bodies.append(json.loads(r.request.post_data or 'null'))
            except Exception:
                self.bodies.append(None)
            body = {'ok': True, 'id': 'TC-261230-1234'}
        elif '/api/intake/mine' in u:
            body = {'ok': True, 'items': [], 'freeEvalUsed': False}
        elif '/api/reviews' in u:
            body = {'ok': True, 'items': [], 'summary': {'count': 0, 'avgStars': 0}}
        elif '/api/records' in u:
            body = {'ok': True, 'records': []}
        else:
            body = {'ok': True, 'items': [], 'messages': [], 'records': [], 'summary': {'count': 0, 'avgStars': 0}}
        return await r.fulfill(status=200, content_type='application/json', body=json.dumps(body, ensure_ascii=False))


async def new_page(browser, approved=None, login=False):
    ctx = await browser.new_context(viewport={'width': 390, 'height': 844}, locale='ko-KR', timezone_id='Asia/Seoul', device_scale_factor=2, is_mobile=True, has_touch=True)
    await ctx.add_init_script(WD_FALSE)
    if login:
        await ctx.add_init_script("localStorage.setItem('ttokttok_auth_session_v1', JSON.stringify({token:'test-token-242', phone:'01012345678', trust_until:9999999999}));")
    pg = await ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
    pg.on('console', lambda m: errs.append('console: ' + m.text) if m.type == 'error' else None)
    mock = Mock(approved)
    await pg.route('**/*sslip.io/**', mock.route)
    return ctx, pg, errs, mock


async def shot(pg, name):
    try:
        await pg.screenshot(path=os.path.join(SHOT_DIR, name))
    except Exception as e:
        print('shot fail', name, e)


async def go(pg, hash_='#/home', wait=850):
    await pg.goto(BASE + 'index.html?intro=0&gate=0' + hash_, wait_until='domcontentloaded')
    await pg.wait_for_timeout(wait)


CONTRAST_JS = """(sel) => {
  const el = document.querySelector(sel); if (!el) return null;
  const cs = getComputedStyle(el);
  const parse = (s) => (s.match(/\\d+(\\.\\d+)?/g) || [0,0,0]).map(Number);
  const lum = (rgb) => { const a = rgb.slice(0,3).map(v => { v/=255; return v<=0.03928 ? v/12.92 : Math.pow((v+0.055)/1.055, 2.4); }); return 0.2126*a[0]+0.7152*a[1]+0.0722*a[2]; };
  let e = el, bg = 'rgb(255,255,255)';
  while (e) { const c = getComputedStyle(e).backgroundColor; if (c && c !== 'rgba(0, 0, 0, 0)' && c !== 'transparent') { bg = c; break; } e = e.parentElement; }
  const L1 = lum(parse(cs.color)), L2 = lum(parse(bg));
  const ratio = Math.round(((Math.max(L1,L2)+0.05)/(Math.min(L1,L2)+0.05))*100)/100;
  return { fs: parseFloat(cs.fontSize), fw: cs.fontWeight, color: cs.color, bg, ratio };
}"""


async def main():
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT), '--bind', '127.0.0.1'], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    await asyncio.sleep(1)
    all_errs = []
    try:
        # ── A. 산출물 ───────────────────────────────────────────────
        for f in ('index.html', 'ops.html', 'demo.html'):
            try:
                with urllib.request.urlopen(BASE + f, timeout=8) as r:
                    body = r.read().decode('utf-8', 'replace')
                    chk(f'A HTTP 200 · {f} · meta v249', r.status == 200 and '<meta name="app-version" content="v250">' in body, r.status)
            except Exception as e:
                chk(f'A HTTP 200 · {f}', False, str(e))

        async with async_playwright() as pw:
            browser = await pw.chromium.launch(args=['--no-sandbox'])

            # ── B. P0-1 홈 + 상세→상담 + 10회권 초기화 ─────────────
            ctx, pg, errs, mock = await new_page(browser)
            await go(pg, '#/home')
            h = await pg.evaluate("""() => { const q = (s) => document.querySelector(s);
              const leaves = [...document.querySelectorAll('#screen .screen *')].filter(e => e.children.length === 0 && /무료 평가/.test(e.innerText || ''));
              const sc = document.getElementById('scroll');
              return { ver: window.__ttokttok.version, chip: q('#homeCouponChip224').innerText.trim(), freeN: leaves.length,
                hasPrice: !!q('#screen .price-card'), hasNote: !!document.getElementById('homeEvalNote242'), hasLegal: !!q('#screen #homeLegal219'),
                hasOld: document.getElementById('screen').innerText.includes('무료 평가 상담'), over: sc.scrollWidth - sc.clientWidth, docW: document.documentElement.scrollWidth }; }""")
            chk('B1 P0-1 홈 390(v249 미니멀) — S0 배지 "선생님이 합류하면 처음 결제할 때 무료 평가 쿠폰이 적용돼요" · 홈에 요금 카드/한 문장/법적 고지 0 · "무료 평가" 요소 1곳 · "무료 평가 상담" 0 · 넘침 0',
                h['ver'] == 'v250' and h['chip'] == '선생님이 합류하면 처음 결제할 때 무료 평가 쿠폰이 적용돼요' and (not h['hasPrice']) and (not h['hasNote']) and (not h['hasLegal']) and h['freeN'] <= 1 and (not h['hasOld']) and h['over'] == 0 and h['docW'] == 390, h)
            await shot(pg, 'v245-home-390.png')
            # v245 — ＋ 시트 → 이용 요금 보기 → 요금표 시트(무료 평가 정의 한 문장·첫 행 무료 쿠폰)
            await pg.click('#tabStart'); await pg.wait_for_timeout(520)
            await pg.click('#hub-pricing'); await pg.wait_for_timeout(560)
            hp = await pg.evaluate("""() => { const note = document.getElementById('pricingEvalNote243'); const r1 = document.querySelector('#pricingPlanEval243 .r b');
              return { on: document.getElementById('sheetWrap').classList.contains('on'), title: document.getElementById('sheetTitle').innerText.trim(), note: note ? note.innerText.replace(/\\s+/g,' ').trim() : '',
                noteSz: note ? parseFloat(getComputedStyle(note).fontSize) : 0, row1: r1 ? r1.innerText.trim() : '', card: !!document.getElementById('pricingCard243') }; }""")
            chk('B1b P0-1 요금표 시트 390(v245) — 제목 "이용 요금" · 한 문장(#pricingEvalNote243 · ≥13px) · 첫 행 "무료 쿠폰"(0원 별도 상품 아님) · 카드 1', hp['on'] and hp['title'] == '이용 요금' and hp['note'] == SENTENCE and hp['noteSz'] >= 13 and hp['row1'] == '무료 쿠폰' and hp['card'], hp)
            await shot(pg, 'v245-pricing-sheet-390.png')
            await pg.click('#sheetClose'); await pg.wait_for_timeout(420)

            await go(pg, '#/booking/A')
            await pg.click('#screen [data-act="consult"]')
            await pg.wait_for_timeout(600)
            dc = await pg.evaluate("""() => { const chips = [...document.querySelectorAll('#inqCtxChips242 .inq-ctx-chip')].map(e => e.innerText.replace(/\\s+/g,' ').trim());
              const body = document.getElementById('inqBody'); const ctxTxt = (document.getElementById('inqContext') || {}).innerText || '';
              const sc = document.getElementById('scroll');
              return { hash: location.hash, chips, bodyVal: body ? body.value : 'X', ph: body ? (body.getAttribute('placeholder') || '') : '', ctxTxt: ctxTxt.replace(/\\s+/g,' ').trim(),
                formOpen: !!document.getElementById('inqFormWrap') && !document.getElementById('inqFormWrap').hidden, over: sc.scrollWidth - sc.clientWidth }; }""")
            core = [c for c in dc['chips'] if c.startswith('분야') or c.startswith('프로그램') or c.startswith('가격')]
            chk('B2 P0-4 예약 차단 → 상담 390(v249: 상세 상담 링크 제거) — #inqCtxChips242 분야(뇌졸중·신경계)·프로그램(첫 방문 무료 평가 40분)·가격(무료 쿠폰) 칩 + 선생님 칩 · 문의 문장 유지 · 본문 샘플값 0(placeholder만) · 폼 펼침',
                dc['hash'] == '#/consult' and len(core) == 3 and '뇌졸중·신경계' in core[0] and '첫 방문 무료 평가 40분' in core[1] and '무료 쿠폰' in core[2] and
                '뇌졸중·신경계' in dc['ctxTxt'] and '물리치료사 선생님' in dc['ctxTxt'] and dc['bodyVal'] == '' and bool(dc['ph']) and dc['formOpen'] and dc['over'] == 0, dc)
            await shot(pg, 'v245-detail-to-consult-chip-390.png')
            all_errs += errs
            await ctx.close()
            # 쿠폰함 시트 — 무료 평가 쿠폰 카드 (로그인 사용자)
            ctx, pg, errs, _ = await new_page(browser, login=True)
            await go(pg, '#/my')
            await pg.click('#screen [data-act="coupons"]')
            await pg.wait_for_timeout(600)
            cp = await pg.evaluate("""() => { const w = document.getElementById('sheetWrap'); const c = document.getElementById('couponEval242'); const t = document.getElementById('sheetBody') ? document.getElementById('sheetBody').innerText.replace(/\\s+/g,' ') : ''; return { on: w.classList.contains('on'), has: !!c, txt: c ? c.innerText.replace(/\\s+/g,' ').trim() : '', body: t.slice(0, 240) }; }""")
            chk('B3 P0-1 마이 쿠폰함 시트 — 무료 평가 쿠폰 카드(#couponEval242) · 정의 한 문장 · 휴대폰 번호 기준 1회 · 옛 "무료 평가 상담" 0',
                cp['on'] and cp['has'] and SENTENCE in cp['txt'] and '휴대폰 번호 기준 1회' in cp['txt'] and '무료 평가 상담' not in cp['body'], cp)
            all_errs += errs
            await ctx.close()

            # 10회권 선택 유지 — 예약 가능 선생님 2명
            ctx, pg, errs, mock = await new_page(browser, approved=[ROW, ROW2])
            await go(pg, '#/home')
            await pg.wait_for_timeout(300)
            await pg.evaluate("() => { window.__ttokttok.policy.insuranceActive = true; window.__ttPartnerSync.apply(%s); }" % json.dumps([ROW, ROW2], ensure_ascii=False))
            await pg.wait_for_timeout(650)
            await pg.click('#tabStart')
            await pg.wait_for_timeout(480)
            await pg.click('#hub-pricing')
            await pg.wait_for_timeout(520)
            await pg.click('#pricingPlanPack243')
            await pg.wait_for_timeout(700)
            pending1 = await pg.evaluate("() => ({ hash: location.hash, pending: window.__ttokttok.state._pendingBookPlan || '' })")
            await pg.click('#teacherList .fmain223')
            await pg.wait_for_timeout(700)
            await pg.click('#fixed [data-act="book"]')
            await pg.wait_for_timeout(700)
            bk = await pg.evaluate("() => ({ hash: location.hash, product: (window.__ttokttok.state.booking || {}).product || '' })")
            chk('B4 P0-1 10회권 초기화 버그(v245: 요금표 시트 경유) — ＋ 시트 → 이용 요금 → 10회권(pack) → 찾기(_pendingBookPlan=pack) → 상세 → "이 선생님으로 예약하기" → 예약 상품이 pack 유지(무료 평가로 초기화 0)',
                pending1['hash'] == '#/find' and pending1['pending'] == 'pack' and bk['hash'].startswith('#/booking/') and bk['product'] == 'pack', [pending1, bk])
            all_errs += errs
            await ctx.close()

            # ── C. P0-2 선생님 지원 인앱 ─────────────────────────────
            ctx, pg, errs, mock = await new_page(browser)
            await go(pg, '#/my')
            await pg.click('#screen [data-act="apply"]')
            await pg.wait_for_timeout(600)
            ai = await pg.evaluate("""() => { const t = document.getElementById('screen').innerText.replace(/\\s+/g,' ');
              const btn = document.getElementById('applyStart242'); const r = btn.getBoundingClientRect(); const fixed = document.getElementById('fixed').getBoundingClientRect();
              return { hash: location.hash, url: location.pathname, txt: t, insN: (t.match(/활동 시작 전 회사 일괄 가입 예정/g) || []).length,
                btn: !!btn, btnB: Math.round(r.bottom), fixB: Math.round(fixed.bottom), vh: innerHeight, over: document.getElementById('scroll').scrollWidth - document.getElementById('scroll').clientWidth,
                opsLink: !!document.querySelector('#screen a[href*="ops"]') }; }""")
            chk('C1 P0-2 지원 진입(v245: 홈 하단 링크 제거 → 마이 "똑똑쌤 선생님 지원하기") → 같은 앱 #/apply(index.html 유지 · ops.html 0) · 확정 조건 3개(회당 70,000원 고정 · 가능한 요일·시간·지역 본인 선택 · 고양 전체 모집) · 보험 안내 1회 · CTA 잘림 0',
                ai['hash'] == '#/apply' and ai['url'].endswith('index.html') and '회당 70,000원 고정' in ai['txt'] and '가능한 요일·시간·지역 본인 선택' in ai['txt'] and '고양 전체 모집' in ai['txt'] and
                ai['insN'] == 1 and ai['btn'] and ai['btnB'] <= ai['vh'] and ai['fixB'] <= ai['vh'] and ai['over'] == 0 and not ai['opsLink'], ai)
            await shot(pg, 'v245-teacher-apply-390.png')
            await pg.click('#applyStart242')
            await pg.wait_for_timeout(600)
            await pg.fill('#apName', '홍길동')
            await pg.fill('#apPhone', '01012345678')
            await pg.click('[data-ap-chip="license"][data-ap-val="물리치료사"]')
            await pg.fill('#apLicenseNo', '11-2019-004821')
            await pg.click('[data-ap-chip="years"][data-ap-val="7~10년"]')
            await pg.click('[data-ap-chip="fields"][data-ap-val="근골격계·수술 후"]')
            await pg.click('[data-ap-chip="districts"][data-ap-val="고양 일산동구"]')
            await pg.click('[data-ap-chip="days"][data-ap-val="월"]')
            await pg.click('[data-ap-chip="times"][data-ap-val="오전"]')
            await pg.click('#apAgree')
            await pg.wait_for_timeout(500)
            af = await pg.evaluate("""() => { const t = document.getElementById('screen').innerText.replace(/\\s+/g,' ');
              const btn = document.getElementById('applySubmit242'); const r = btn.getBoundingClientRect();
              const f = document.getElementById('fixed').getBoundingClientRect(); const sc = document.getElementById('scroll');
              return { hash: location.hash, form: !!document.getElementById('applyForm242'), dis: btn.disabled, btnB: Math.round(r.bottom), btnT: Math.round(r.top), fixH: Math.round(f.height), vh: innerHeight,
                insInForm: (t.match(/활동 시작 전 회사 일괄 가입 예정/g) || []).length, over: sc.scrollWidth - sc.clientWidth, h1: (document.querySelector('.topbar .ttl') || {}).innerText || '' }; }""")
            chk('C2 P0-2 지원서 폼 390(제출 직전) — 같은 프레임(#/apply · h1 "지원서 작성") · 필수 채우면 제출 활성 · 고정 CTA 화면 안(잘림 0) · 보험 문구 폼에서 반복 0 · 넘침 0',
                af['hash'] == '#/apply' and af['form'] and af['dis'] is False and af['btnB'] <= af['vh'] and af['btnT'] >= 0 and af['insInForm'] == 0 and af['over'] == 0 and af['h1'] == '지원서 작성', af)
            await shot(pg, 'v245-teacher-apply-form-390.png')
            await pg.click('#applySubmit242')
            await pg.wait_for_timeout(750)
            done = await pg.evaluate("() => ({ hash: location.hash, txt: (document.getElementById('applyDone242') || {innerText:''}).innerText.replace(/\\s+/g,' ').trim() })")
            body0 = mock.bodies[-1] if mock.bodies else {}
            chk('C3 P0-2 지원서 제출 — /api/intake/teacher 1회 POST(payload: 이름·번호·면허·경력·분야·지역·요일) · 완료 화면 "지원서를 접수했어요" + 접수번호 · 콘솔 오류 0',
                len(mock.bodies) == 1 and isinstance(body0, dict) and body0.get('name') == '홍길동' and body0.get('phone') == '01012345678' and body0.get('license') == '물리치료사' and body0.get('fields') and body0.get('districts') and body0.get('days') and
                '지원서를 접수했어요' in done['txt'] and 'TC-261230-1234' in done['txt'] and not errs, [body0, done, errs[:2]])
            all_errs += errs
            await ctx.close()

            # ── D. P0-3 ＋ 시트 ──────────────────────────────────────
            ctx, pg, errs, _ = await new_page(browser)
            await go(pg, '#/home')
            await pg.click('#tabStart')
            await pg.wait_for_timeout(600)
            ps = await pg.evaluate("""() => { const w = document.getElementById('sheetWrap'); const s = w.querySelector('.sheet'); const sr = s.getBoundingClientRect();
              const items = [...w.querySelectorAll('.hub-item')]; const rs = items.map(e => e.getBoundingClientRect());
              const titles = items.map(e => e.querySelector('.hub-t').innerText.trim());
              return { on: w.classList.contains('on'), n: items.length, titles, h: items.map(e => Math.round(e.getBoundingClientRect().height)),
                sheetT: Math.round(sr.top), sheetB: Math.round(sr.bottom), lastB: rs.length ? Math.round(rs[rs.length - 1].bottom) : 0, vh: innerHeight,
                over: [...w.querySelectorAll('*')].filter(e => { const b = e.getBoundingClientRect(); return b.width && b.height && (b.right > innerWidth + 0.5 || b.bottom > innerHeight + 1); }).length }; }""")
            chk('D1 P0-3 390 ＋ 시트(v249: 2행 · 대표님 확정) — 예약하기·이용 요금 보기 · 항목 하단 잘림 0(lastB ≤ sheetB ≤ vh) · 넘침 0 · 터치 타깃 ≥76',
                ps['on'] and ps['n'] == 2 and ps['titles'] == ['예약하기', '이용 요금 보기'] and all(x >= 76 for x in ps['h']) and ps['lastB'] <= ps['sheetB'] and ps['sheetB'] <= ps['vh'] and ps['sheetT'] >= 0 and ps['over'] == 0, ps)
            await shot(pg, 'v245-plus-sheet-390.png')
            all_errs += errs
            await ctx.close()

            # ── E. P0-4 명칭·전화 충돌·FAQ ───────────────────────────
            ctx, pg, errs, _ = await new_page(browser)
            await go(pg, '#/consult')
            nm = await pg.evaluate("""() => ({ h1: (document.querySelector('.topbar .ttl') || {}).innerText || '', txt: document.getElementById('screen').innerText.replace(/\\s+/g,' '),
              empty: !!document.getElementById('consultEmpty250'), login: (document.getElementById('consultEmptyLogin250') || {}).innerText || '', evalCard: !!document.getElementById('consultEvalCard242') })""")
            chk('E1 P0-4 채팅(상담) 탭(v250 · 비로그인) 390 — 헤더 "상담" · 메신저 빈 상태("아직 시작한 대화가 없어요" + "로그인") · 무료 평가 카드(#consultEvalCard242) 0 · "채팅" 0',
                nm['h1'] == '상담' and nm['empty'] and '아직 시작한 대화가 없어요' in nm['txt'] and nm['login'] == '로그인' and (not nm['evalCard']) and '채팅' not in nm['txt'], [nm['h1'], nm['empty'], nm['login']])
            # FAQ 전화 상담 문구 — v250: 내 정보 > 고객센터 '자주 묻는 질문' 시트
            await go(pg, '#/my')
            await pg.click('#screen [data-act="gofaq"]')
            await pg.wait_for_timeout(700)
            faq = await pg.evaluate("() => { const l = document.getElementById('faqList'); return l ? l.textContent.replace(/\\s+/g,' ') : ''; }")
            chk('E2 P0-4 FAQ 시트(v250) — "전화 상담은 운영하지 않아요" + 번호 남기면 똑똑쌤 상담팀이 직접 전화 · 고객센터 031-919-8577은 안전 관련 연락만',
                '전화 상담은 운영하지 않아요' in faq and '전화로 답변받기' in faq and '031-919-8577' in faq and '직접 전화드립니다' in faq, faq[:200])
            await pg.click('#sheetClose'); await pg.wait_for_timeout(450)
            await go(pg, '#/consult')
            await pg.click('#consultEmptyLogin250')
            await pg.wait_for_timeout(500)
            chk('E3 P0-5 채팅 빈 상태 다음 행동 — 게스트 "로그인" 버튼 → 로그인 시트 열림', await pg.evaluate("() => { const a=document.getElementById('authSheet'); return !!a && (!a.hidden || a.classList.contains('is-open')); }"))
            await pg.click('#authCloseText'); await pg.wait_for_timeout(400)
            await go(pg, '#/settings')
            st = await pg.evaluate("""() => { const t = document.getElementById('screen').innerText.replace(/\\s+/g,' ');
              const tel = [...document.querySelectorAll('#screen a[href^="tel:"]')].map(a => [a.innerText.replace(/\\s+/g,' ').trim(), a.getAttribute('href')]);
              const cb = [...document.querySelectorAll('#screen [data-act="callbacks"]')].map(e => e.innerText.replace(/\\s+/g,' ').trim());
              return { t: t.slice(0, 300), tel, cb, h1: (document.querySelector('.topbar .ttl') || {}).innerText || '' }; }""")
            chk('E4 P0-4 설정(v249) — 설정에는 전화·고객센터 행 0(마이 고객센터 밴드로 이동) · 직행 tel 행 0', st['h1'] == '설정' and not st['cb'] and not st['tel'] and not any('전화 상담' in x[0] for x in st['tel']), st)
            await go(pg, '#/my')
            st2 = await pg.evaluate("""() => { const t = document.getElementById('screen').innerText.replace(/\\s+/g,' ');
              const tel = [...document.querySelectorAll('#screen a[href^="tel:"]')].map(a => [a.innerText.replace(/\\s+/g,' ').trim(), a.getAttribute('href')]);
              const cb = [...document.querySelectorAll('#screen [data-act="callbacks"]')].map(e => e.innerText.replace(/\\s+/g,' ').trim());
              return { t: t.slice(0, 300), tel, cb }; }""")
            chk('E4a P0-4 마이 고객센터 — "전화 상담" 직행 tel 행 0 · "전화로 답변받기"(callback) 행으로 통일 · 본문 직행 전화번호 링크 0(안전·긴급 안내 시트에만)',
                bool(st2['cb']) and any('전화로 답변받기' in x for x in st2['cb']) and not any('전화 상담' in x[0] for x in st2['tel']), st2)
            await pg.click('#screen [data-act="callbacks"]')
            await pg.wait_for_timeout(500)
            cbs = await pg.evaluate("() => ({ title: (document.getElementById('sheetTitle') || {}).innerText || '', body: (document.getElementById('sheetBody') || {}).innerText.replace(/\\s+/g,' ') })")
            chk('E4b P0-4 설정 전화로 답변받기 → 시트 "전화로 답변받기" · "전화 상담은 운영하지 않고, 통화가 필요하면 번호를 남겨 주세요"',
                cbs['title'] == '전화로 답변받기' and '전화 상담은 운영하지 않고' in cbs['body'], cbs)
            all_errs += errs
            await ctx.close()

            # ── F. P0-5 관리·마이 빈 화면 ────────────────────────────
            ctx, pg, errs, _ = await new_page(browser)
            await go(pg, '#/records')
            rg = await pg.evaluate("""() => { const lock = document.getElementById('manageGuestLock'); const tp = document.getElementById('manageGuestPane');
              const t = tp ? tp.innerText.replace(/\\s+/g,' ') : '';
              return { lock: !!lock, lockBtns: lock ? lock.querySelectorAll('.btn').length : -1, card: !!document.getElementById('manageEvalCard242'), txt: t.slice(0, 300),
                over: document.getElementById('scroll').scrollWidth - document.getElementById('scroll').clientWidth }; }""")
            chk('F1 P0-5 관리 비로그인 390 — 상태 설명(잠금 카드) + 다음 행동 1개(버튼 1) + 무료 평가 쿠폰 안내 카드(#manageEvalCard242) · 정의 한 문장 · 넘침 0',
                rg['lock'] and rg['lockBtns'] == 1 and rg['card'] and SENTENCE in rg['txt'] and rg['over'] == 0, rg)
            all_errs += errs
            await ctx.close()

            ctx, pg, errs, _ = await new_page(browser)
            await go(pg, '#/my')
            my = await pg.evaluate("""() => { const c = document.getElementById('myEvalCoupon242'); const b = document.getElementById('myEvalFind242');
              const p = c ? c.querySelector('p:not(.eyebrow)') : null; return { card: !!c, btn: !!b, txt: c ? c.innerText.replace(/\\s+/g,' ') : '', h3: c && c.querySelector('h3') ? c.querySelector('h3').innerText.trim() : '' }; }""")
            cr = await pg.evaluate(CONTRAST_JS.replace('(sel) =>', '(sel) =>'), '#myEvalCoupon242 p:not(.eyebrow)') if False else None
            cr = await pg.evaluate("""() => { const el = document.querySelector('#myEvalCoupon242 p:not(.eyebrow)'); if (!el) return null; const cs = getComputedStyle(el);
              const parse = (s) => (s.match(/\\d+(\\.\\d+)?/g) || [0,0,0]).map(Number);
              const lum = (rgb) => { const a = rgb.slice(0,3).map(v => { v/=255; return v<=0.03928 ? v/12.92 : Math.pow((v+0.055)/1.055, 2.4); }); return 0.2126*a[0]+0.7152*a[1]+0.0722*a[2]; };
              const L1 = lum(parse(cs.color)), L2 = lum(parse('rgb(255,255,255)')); const ratio = Math.round(((Math.max(L1,L2)+0.05)/(Math.min(L1,L2)+0.05))*100)/100;
              return { fs: parseFloat(cs.fontSize), color: cs.color, ratio }; }""")
            chk('F2 P0-5 마이 비로그인 390 — 무료 평가 쿠폰 안내 카드(#myEvalCoupon242 · 정의 한 문장) + 다음 행동 1개(#myEvalFind242) · 안내문 ≥13px · 대비 AA(≥4.5) · 색 #4E5968 이상(md #4E5968 · lg #475569)',
                my['card'] and my['btn'] and SENTENCE in my['txt'] and cr and cr['fs'] >= 13 and cr['ratio'] >= 4.5 and cr['color'] in ('rgb(78, 89, 104)', 'rgb(71, 85, 105)'), [my['txt'][:120], cr])
            await pg.evaluate("() => { const s = document.getElementById('scroll'); s.scrollTop = s.scrollHeight; }")
            await pg.wait_for_timeout(400)
            await shot(pg, 'v245-my-bottom-390.png')
            all_errs += errs
            await ctx.close()

            # ── G. 찾기 칩 선택 상태 캡처 ────────────────────────────
            ctx, pg, errs, _ = await new_page(browser)
            await go(pg, '#/find')
            await pg.click('#findTabs225 [data-cond="뇌졸중·신경계"]')
            await pg.wait_for_timeout(600)
            fc = await pg.evaluate("""() => { const b = document.querySelector('#findTabs225 [data-cond="뇌졸중·신경계"]'); const cs = getComputedStyle(b); const lb = b.querySelector('.ff-tx247 b'); const sb = b.querySelector('.ff-tx247 small'); const all = document.querySelector('#findTabs225 [data-cond="전체"]');
              const sc = document.getElementById('scroll');
              return { cur: b.getAttribute('aria-current'), bg: cs.backgroundColor, border: cs.borderTopColor, sh: cs.boxShadow, color: getComputedStyle(lb).color, fw: getComputedStyle(lb).fontWeight, sub: getComputedStyle(sb).color, allCur: all.getAttribute('aria-current'), allBg: getComputedStyle(all).backgroundColor, h: Math.round(b.getBoundingClientRect().height), over: sc.scrollWidth - sc.clientWidth, hash: location.hash }; }""")
            chk('G1 찾기 390(v249) — 분야 카드 "뇌졸중·신경계" 선택 상태(aria-current=true · 블루 틴트 배경 rgb(234,243,255) · 1px 블루 보더 rgb(27,100,218) · 라벨 파랑 700 · 높이 ≥44) · 전체 토글 해제 · 넘침 0',
                fc['cur'] == 'true' and fc['bg'] == 'rgb(234, 243, 255)' and fc['border'] == 'rgb(27, 100, 218)' and fc['color'] == 'rgb(27, 100, 218)' and fc['fw'] == '700' and fc['allCur'] == 'false' and fc['allBg'] == 'rgb(247, 248, 250)' and fc['h'] >= 44 and fc['over'] == 0 and fc['hash'] == '#/find', fc)
            await shot(pg, 'v245-find-chip-390.png')
            all_errs += errs
            await ctx.close()

            await browser.close()
        chk('Z 콘솔 오류 0 (전 구간)', not all_errs, all_errs[:3])
    finally:
        srv.terminate()
    passed = sum(1 for _, ok, _ in results if ok)
    print('\n===== v245 P0 5건 verify: %d / %d =====' % (passed, len(results)), flush=True)
    print('SHOTS:', SHOT_DIR)
    if passed != len(results):
        print('FAIL:')
        for n, ok, d in results:
            if not ok:
                print('  ✗', n, '::', str(d)[:300])
        sys.exit(1)
    print('전부 통과')


if __name__ == '__main__':
    asyncio.run(main())
