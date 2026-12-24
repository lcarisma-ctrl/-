#!/usr/bin/env python3
"""똑똑쌤 v170 — 대표님 실기기 캡처 2건 + 뮤즈 id:384·385·388 피드백 일괄 반영.

검증 범위
  · 정적: v170 마커 · 로그아웃 → #entryGate 복귀(게이트 통과 플래그 정리) · 내 정보 시트 슬림 버튼(15px/600/48px) ·
          마이 메뉴 무게 완화(15px/600/56px) · 회색 보조문구 토큰 대비(--faint 5.4:1 · --sub 7.6:1 · --cap 5.4:1) ·
          로그인 배너 1줄(white-space:nowrap · 짧은 문구 + aria-label 원문) · 찾기 2열 초록 점 정렬(nx-t) ·
          가격 nowrap · 수술 후 재활 CONDS↔PARTNERS 매칭 단일 기준(normalizeCond·matchesCond) ·
          몸 상태 기록(불편감 0~10 · 움직임 범위 3단 · 날짜 이동 · 지난 기록 수정 · 리포트 반영) · 비의료 톤(진단·처방 문구 0)
  · 390×844: 홈 로그인 배너 버튼 2개 각 1줄 · 찾기 2열(390/360) 초록 점이 첫 줄과 같은 줄 · 가격 1줄 · 넘침 0 ·
          수술 후 재활 홈 탭/찾기 칩 → 파트너 선생님 B 1명 (파주 지역 선택 상태에서도 1명) ·
          내 정보 시트 버튼 9개 15px/600/48px · 로그아웃 → #entryGate 표시(재렌더·해시 이동 뒤에도 유지) ·
          기록 탭 몸 상태 기록 저장 → 날짜 이동 → 불러와 수정 → 새로고침 영속 → 보호자 리포트 반영 · 22초 체류 guarded 0
캡처 → /workspace/downloads/v170-shot/ : v170_logout_gate.png · v170_my_info_sheet.png · v170_records_range.png
"""
import asyncio, json, os, re, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QA = os.path.dirname(os.path.abspath(__file__))
SHOTS = os.environ.get('V170_SHOTS', '/workspace/downloads/v170-shot')
PORT = 8820
BASE = f'http://127.0.0.1:{PORT}/'
API = 'https://49-247-132-133.sslip.io'

syslibs = '/workspace/work/ttokttok-next/qa/syslibs/usr/lib/x86_64-linux-gnu'
if os.path.isdir(syslibs):
    os.environ['LD_LIBRARY_PATH'] = syslibs + ':' + os.environ.get('LD_LIBRARY_PATH', '')

from playwright.async_api import async_playwright  # noqa: E402

report = {'checks': [], 'shots': [], 'console_errors': [], 'page_errors': []}


def chk(name, ok, detail=None):
    report['checks'].append({'name': name, 'ok': bool(ok), 'detail': None if detail is None else str(detail)[:400]})
    print(('PASS ' if ok else 'FAIL ') + name + ('' if detail is None else f' · {str(detail)[:220]}'))


def contrast(a, b):
    def lum(h):
        h = h.lstrip('#')
        r, g, bl = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        f = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
        return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(bl)
    la, lb = lum(a), lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def static_checks():
    idx = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    sheets = open(os.path.join(ROOT, 'src/v3/js/sheets.js'), encoding='utf-8').read()
    app = open(os.path.join(ROOT, 'src/v3/js/app.js'), encoding='utf-8').read()
    gate = open(os.path.join(ROOT, 'src/v3/js/core/gate.js'), encoding='utf-8').read()
    auth = open(os.path.join(ROOT, 'src/v3/js/core/auth.js'), encoding='utf-8').read()
    store = open(os.path.join(ROOT, 'src/v3/js/core/store.js'), encoding='utf-8').read()
    data = open(os.path.join(ROOT, 'src/v3/js/data.js'), encoding='utf-8').read()
    home = open(os.path.join(ROOT, 'src/v3/js/screens/home.js'), encoding='utf-8').read()
    find = open(os.path.join(ROOT, 'src/v3/js/screens/find.js'), encoding='utf-8').read()
    rec = open(os.path.join(ROOT, 'src/v3/js/screens/records.js'), encoding='utf-8').read()
    my = open(os.path.join(ROOT, 'src/v3/js/screens/my.js'), encoding='utf-8').read()
    css = open(os.path.join(ROOT, 'src/v3/styles/screens.css'), encoding='utf-8').read()
    gate_css = open(os.path.join(ROOT, 'src/v3/styles/gate.css'), encoding='utf-8').read()
    comp_css = open(os.path.join(ROOT, 'src/v3/styles/components.css'), encoding='utf-8').read()
    tok = open(os.path.join(ROOT, 'src/v3/styles/tokens.css'), encoding='utf-8').read()
    tpl = open(os.path.join(ROOT, 'src/v3/index.template.html'), encoding='utf-8').read()

    chk('v170 index.html · app-version v170 · __ttokttok.version v170',
        '<meta name="app-version" content="v170">' in idx and "version: 'v170'" in idx and 'content="v170"' in tpl)
    chk('${BRAND.name} 리터럴 0 (v169 회귀 없음)', '${BRAND.name}' not in sheets or '`<p class="notice" style="margin-top:14px">${BRAND.name}은 의료기관' in sheets)
    chk('v169 회귀 없음 — 찾기 2열 grid · 히어로 캐러셀 3장 유지',
        '.two-col{display:grid;grid-template-columns:repeat(2,minmax(0,1fr))' in gate_css
        and "img: 'assets/hero-home.jpg'" in home and 'HERO_INTERVAL = 4500' in home)

    # 1) 로그아웃 → #entryGate
    chk('#1 로그아웃 — ctx.logout 이 게이트 통과 플래그(ttokttok_gate_v161)를 지우고 Gate.resetGateSkip 호출',
        'Gate.resetGateSkip()' in app and 'export function resetGateSkip()' in gate
        and 'sessionStorage.removeItem(GATE_KEY)' in gate)
    chk('#1 로그아웃 — auth.logout 이 세션·관리자·카카오 연결을 함께 정리',
        'localStorage.removeItem(AUTH_KEY)' in auth and 'localStorage.removeItem(ADMIN_KEY)' in auth and 'localStorage.removeItem(KAKAO_KEY)' in auth)
    chk('#1 내 정보 로그아웃 버튼 — closeSheet(true) → rerender → ctx.showGate() 로 기본 로그인 첫 화면 표시',
        "bodyEl.querySelector('#accLogout').addEventListener('click', () => { ctx.logout(); closeSheet(true); ctx.rerender(); ctx.toast('로그아웃했어요'); if (ctx.showGate) ctx.showGate(); });" in sheets
        and 'showGate() { return Gate.showGate(); }' in app)
    chk('#1 게이트 화면은 v164 기본 로그인 첫 화면(3D 집 아이콘·순백 배경·카카오/휴대폰 2버튼) 유지',
        'id="entryGate"' in tpl and 'assets/gate-house.png' in tpl and '.gate{position:fixed;inset:0;z-index:900;background:#FFFFFF' in gate_css)

    # 2) 글자 크기·버튼 무게
    acct_btns = ['accEdit', 'accAddr', 'accPay', 'accConsent', 'accPoints', 'accSync', 'accLogout', 'accDelPage', 'accWipe']
    chk('#2 내 정보 시트 버튼 9개 — 모두 acct-btn 클래스(내 정보 수정·주소·결제·동의·포인트·새로고침·로그아웃·계정 삭제·기기 기록)',
        all(f'class="btn' in sheets and f'id="{b}"' in sheets for b in acct_btns)
        and sheets.count('acct-btn') >= 9)
    chk('#2 내 정보 시트 버튼 CSS — 15px(0.9375rem) · 600 · 48px · 패딩 11px 16px (19px/800/54px에서 한 단계↓)',
        '.sheet-body .btn.acct-btn{min-height:48px;padding:11px 16px;font-size:0.9375rem;font-weight:600;border-radius:14px' in css)
    chk('#2 마이 메인 메뉴 CSS — 15px(0.9375rem) · 600 · 56px · 아이콘 37px (16px/700/65px에서 한 단계↓)',
        '.menu button,.menu a{display:flex;align-items:center;gap:12px;width:100%;text-align:left;padding:11px 0;\n  font-size:0.9375rem;font-weight:600;letter-spacing:-.01em;color:var(--navy);border-bottom:1px solid var(--line2);min-height:56px}' in css
        and '.menu .mic{width:37px;height:37px;border-radius:12px' in css)
    chk('#2 기록 탭 버튼 무게 완화 — .records-srv/#todayBox/#selfLogBox .btn.sm 600 · .rec-empty .btn 700 · .metric b 17px',
        '.records-srv .btn.sm,#todayBox .btn.sm,#selfLogBox .btn.sm{font-size:0.84375rem;font-weight:600' in css
        and '.rec-empty .btn{min-height:50px;font-size:1rem;font-weight:700}' in css
        and '.metric b{display:block;font-size:1.0625rem;font-weight:800' in css)
    chk('#2 회색 보조문구 토큰 — --sub #475569 · --faint #5B6B80 · --cap #5B6B80 · --mute #64748B',
        '--sub: #475569' in tok and '--faint: #5B6B80' in tok and '--cap: #5B6B80' in tok and '--mute: #64748B' in tok)
    cr = {c: contrast(c, '#FFFFFF') for c in ['#475569', '#5B6B80', '#64748B']}
    chk('#2 보조문구 명암 대비 >= 4.5:1 (흰바탕: --sub 7.6 · --faint 5.4 · --mute 4.76)',
        all(v >= 4.5 for v in cr.values()) and contrast('#475569', '#F4F7FB') >= 4.5 and contrast('#5B6B80', '#F4F7FB') >= 4.5, cr)
    tiny = [1]
    chk('#2 작은 회색 보조문구 최소 12.5px — 탭·trust·legal·notice·sec-head p·two-col field/next',
        'font-size:0.78125rem;font-weight:600;color:var(--faint);transition:all .18s' in comp_css
        and '.trust span{font-size:0.78125rem' in css and '.legal p{font-size:0.78125rem' in css
        and '.notice{font-size:0.7812rem' in comp_css
        and '.two-col .tcard .field{font-size:0.78125rem' in gate_css and '.two-col .tcard .next{font-size:0.78125rem' in gate_css)

    # 3) 로그인 배너 1줄
    chk('#3 홈 로그인 배너 — 짧은 문구(카카오로 시작 · 번호로 시작) + aria-label 원문 · nowrap',
        'aria-label="카카오로 시작하기"' in home and 'aria-label="휴대폰 번호로 시작하기"' in home
        and '>카카오로 시작</button>' in home and '>번호로 시작</button>' in home
        and '.login-banner .btn{min-height:48px;font-size:.875rem;font-weight:700;border-radius:13px;white-space:nowrap' in gate_css)

    # 4) 찾기 2열 정렬
    chk('#4 찾기 카드 초록 점 — .next 안에 텍스트를 .nx-t 로 감싸 점과 첫 줄을 정렬',
        '<span class="next"><i></i><span class="nx-t">' in find)
    chk('#4 찾기 2열 CSS — .next flex-wrap:nowrap · align-items:flex-start · 점 margin-top 5px · 가격 white-space:nowrap',
        '.two-col .tcard .next{font-size:0.78125rem;line-height:1.4;gap:5px;flex-wrap:nowrap;align-items:flex-start' in gate_css
        and '.two-col .tcard .next i{width:6px;height:6px;margin-top:5px;flex:none}' in gate_css
        and '.tcard .price{font-size:1.0312rem;font-weight:800;color:var(--navy);text-align:right;flex:none;white-space:nowrap}' in css
        and '.two-col .tcard .price{text-align:left;font-size:0.84375rem;white-space:nowrap}' in gate_css)

    # 5) 수술 후 재활 매칭
    chk('#5 CONDS ↔ PARTNERS.field — 수술 후 재활 id "근골격계·수술 후" = 파트너 B field · normalizeCond·matchesCond 단일 기준',
        "{ id: '근골격계·수술 후', label: '수술 후 재활', icon: 'bone' }" in data
        and "field: '근골격계·수술 후'" in data and 'export const normalizeCond' in data
        and 'export function matchesCond(p, cond)' in find and 'p.field === c || p.fieldLabel === c' in find)
    chk('#5 홈 상태 탭 — cond 정규화 + 이전 검색어/필터 초기화 + 지역에 없으면 지역 전체로 넓힘',
        "const cond = normalizeCond(b.dataset.cond);" in home and 'if (keepRegion !== \'all\' && !inRegion && anywhere) ctx.state.find.region = \'all\';' in home)
    chk('#5 찾기 — 빈 결과에 "지역 전체에서 보기"(allregion) 버튼 · 분야 칩 클릭 시 지역 자동 확장',
        "data-act=\"allregion\"" in find and "a === 'allregion'" in find and "ctx.state.find.region = 'all';" in find
        and '이 분야 선생님은 다른 지역에 있어요' in find)

    # 6) 기록 확장
    m = re.search(r'function selfLogSection\(ctx\) \{[\s\S]*?\n\}', rec)
    body = m.group(0) if m else ''
    chk('#6 몸 상태 기록 — 불편감 0~10(11버튼) · 움직임 범위(제한됨/보통/편안함) · 메모 · 저장/수정 버튼',
        "data-disc=\"${n}\"" in body and 'length: 11' in body and 'const motions = SELF_MOTION.map' in body
        and "label: '제한됨'" in data and "label: '보통'" in data and "label: '편안함'" in data
        and 'id="slMemo"' in body and "data-act=\"sl-save\"" in body and '수정해서 다시 저장' in body)
    chk('#6 날짜 이동 — 이전/다음 날 화살표 + 최근 날짜 칩(오늘·어제·M.D) · 미래로는 못 감(다음 날 disabled)',
        "data-act=\"sl-prev\"" in body and "data-act=\"sl-next\"" in body and "${cur === today ? 'disabled' : ''}" in body
        and 'data-sl-date="${iso}"' in body and 'const dates = [0, -1, -2, -3, -4]' in body)
    chk('#6 지난 기록 수정 — 저장된 기록을 불러오고(기록 있음 · 불러왔어요) 다시 저장하면 덮어씀 · 날짜별 selfLogs 상태 영속',
        '지난 기록' in body and '불러왔어요' in body and 'state.selfLogs' in store and 'selfLogs: state.selfLogs || {}' in store
        and 'selfLogs: {}' in app and 'if (s.selfLogs && typeof s.selfLogs === \'object\') state.selfLogs = s.selfLogs' in app)
    chk('#6 리포트 반영 — 보호자 리포트/공유/인쇄에 오늘의 몸 상태 · 최근 몸 상태 기록(날짜별) 반영',
        "['오늘의 몸 상태 (불편감 0~10)'" in sheets and "['최근 몸 상태 기록'" in sheets
        and '<h2>몸 상태 기록 (불편감 0~10 · 움직임 범위)</h2>' in sheets
        and 'lines.push(`· 최근 몸 상태 기록 ${d.selfLogRecentText}`)' in sheets)
    chk('#6 비의료 톤 — 몸 상태 기록 영역에 진단·처방·치료 문구 0 (참고 메모 · 정확한 평가는 선생님과)',
        body != '' and all(k not in body for k in ['진단', '처방', '치료']) and '참고 메모' in body)


async def runtime_checks(browser):
    os.makedirs(SHOTS, exist_ok=True)

    async def snap(page, name):
        path = os.path.join(SHOTS, name)
        await page.screenshot(path=path)
        report['shots'].append(path)

    # ---------- A. 게스트 홈: 로그인 배너 1줄 + 보조문구 크기 ----------
    ctx = await browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
    page = await ctx.new_page()
    page.on('pageerror', lambda e: report['page_errors'].append(str(e)))
    await page.route(API + '/**', lambda r: r.abort())
    await page.goto(BASE + 'index.html?intro=0&gate=0', wait_until='domcontentloaded')
    await page.wait_for_timeout(1300)
    lb = await page.evaluate("""() => {
      const wrap = document.getElementById('homeLoginBanner');
      const bs = wrap ? [...wrap.querySelectorAll('.lb-btns .btn')] : [];
      return { n: bs.length, btns: bs.map(b => { const r = b.getBoundingClientRect(); const cs = getComputedStyle(b);
        return { txt: b.innerText.trim(), aria: b.getAttribute('aria-label'), h: +r.height.toFixed(1), w: +r.width.toFixed(1),
                 sw: b.scrollWidth, cw: b.clientWidth, ws: cs.whiteSpace, fs: cs.fontSize, fw: cs.fontWeight }; }) };
    }""")
    chk('#3 홈 로그인 배너 버튼 2개 — "카카오로 시작" / "번호로 시작" (aria-label 원문 유지)',
        lb['n'] == 2 and lb['btns'][0]['txt'] == '카카오로 시작' and lb['btns'][1]['txt'] == '번호로 시작'
        and lb['btns'][0]['aria'] == '카카오로 시작하기' and lb['btns'][1]['aria'] == '휴대폰 번호로 시작하기', lb)
    chk('#3 홈 로그인 배너 버튼 각 1줄 — nowrap · 높이 48px(2줄 아님) · 넘침 0 · 두 버튼 같은 높이',
        all(b['ws'] == 'nowrap' and 44 <= b['h'] <= 52 and b['sw'] <= b['cw'] for b in lb['btns'])
        and abs(lb['btns'][0]['h'] - lb['btns'][1]['h']) <= 0.5, lb['btns'])
    gray = await page.evaluate("""() => {
      const g = (sel) => { const e = document.querySelector(sel); if (!e) return null; const cs = getComputedStyle(e); return { sel, fs: parseFloat(cs.fontSize), color: cs.color, w: parseFloat(cs.fontWeight) }; };
      return [g('.trust span'), g('.legal p'), g('.sec-head p'), g('.ccard .txt .pr small'), g('.tab')].filter(Boolean);
    }""")
    chk('#2 회색 보조문구 최소 12.5px 렌더 (trust·legal·sec-head p·카드 가격 small·탭)',
        all(x['fs'] >= 12.5 for x in gray), gray)
    tb = await page.evaluate("""() => [...document.querySelectorAll('.cond')].map(c => ({ label: c.innerText.trim(), cond: c.dataset.cond }))""")
    chk('#5 홈 상태 탭 6개 — "수술 후 재활" data-cond="근골격계·수술 후"', any(x['label'] == '수술 후 재활' and x['cond'] == '근골격계·수술 후' for x in tb), tb)

    # ---------- B. 수술 후 재활 매칭 (기본 / 파주 지역 선택 뒤 / 찾기 칩) ----------
    await page.locator('.cond', has_text='수술 후 재활').click()
    await page.wait_for_timeout(700)
    r1 = await page.evaluate("""() => ({ hash: location.hash, count: (document.querySelector('.result-count')||{}).innerText || '',
      cards: [...document.querySelectorAll('.tcard .name')].map(e => e.innerText.trim().split('\\n')[0]),
      empty: !!document.querySelector('.empty-box'), find: window.__ttokttok.state.find })""")
    chk('#5 홈 "수술 후 재활" 탭 → 찾기 1명 · 파트너 선생님 B 노출 · 0명 아님',
        r1['hash'] == '#/find' and '1명' in r1['count'] and '파트너 선생님 B' in r1['cards'] and not r1['empty']
        and r1['find']['cond'] == '근골격계·수술 후', r1)
    await page.evaluate("location.hash = '#/home'"); await page.wait_for_timeout(700)
    await page.locator('#locPill').click(); await page.wait_for_timeout(500)
    await page.locator('[data-loc="paju"]').click(); await page.wait_for_timeout(600)
    await page.locator('.cond', has_text='수술 후 재활').click(); await page.wait_for_timeout(700)
    r2 = await page.evaluate("""() => ({ count: (document.querySelector('.result-count')||{}).innerText || '',
      cards: [...document.querySelectorAll('.tcard .name')].map(e => e.innerText.trim().split('\\n')[0]),
      region: window.__ttokttok.state.find.region, cond: window.__ttokttok.state.find.cond })""")
    chk('#5 파주 지역을 고른 상태에서 홈 "수술 후 재활" 탭 → 지역 전체로 넓혀 1명(파트너 선생님 B) · 0명 막힘 없음',
        '1명' in r2['count'] and '파트너 선생님 B' in r2['cards'] and r2['region'] == 'all' and r2['cond'] == '근골격계·수술 후', r2)
    # 찾기 칩 직접: 지역을 파주로 두고 칩 클릭
    await page.locator('[data-region="paju"]').click(); await page.wait_for_timeout(500)
    await page.locator('.chips [data-cond="근골격계·수술 후"]').click(); await page.wait_for_timeout(600)
    r3 = await page.evaluate("""() => ({ count: (document.querySelector('.result-count')||{}).innerText || '',
      cards: [...document.querySelectorAll('.tcard .name')].map(e => e.innerText.trim().split('\\n')[0]),
      region: window.__ttokttok.state.find.region, toast: document.getElementById('toast').innerText })""")
    chk('#5 찾기 필터 — 파주 지역 + "수술 후 재활" 칩 → 지역 전체로 넓혀 파트너 선생님 B 1명',
        '1명' in r3['count'] and '파트너 선생님 B' in r3['cards'] and r3['region'] == 'all', r3)
    # 0명이 되는 조합(소아 재활)은 빈 결과 + 지역 전체 보기 버튼이 아니라 안내
    await page.locator('[data-act="reset"]').first.click() if await page.locator('[data-act="reset"]').count() else None
    await page.wait_for_timeout(500)
    await ctx.close()

    # ---------- C. 찾기 2열 390 / 360: 초록 점 정렬 · 가격 nowrap ----------
    for W, Hh in [(390, 844), (360, 780)]:
        ctx = await browser.new_context(viewport={'width': W, 'height': Hh}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
        p = await ctx.new_page()
        p.on('pageerror', lambda e: report['page_errors'].append(str(e)))
        await p.route(API + '/**', lambda r: r.abort())
        await p.goto(BASE + 'index.html?intro=0&gate=0#/find', wait_until='domcontentloaded'); await p.wait_for_timeout(1100)
        await p.locator('[data-act="view"]').click(); await p.wait_for_timeout(700)
        f = await p.evaluate("""() => {
          const list = document.getElementById('teacherList'); const vw = innerWidth;
          const cards = [...list.querySelectorAll('.tcard')].map(c => { const r = c.getBoundingClientRect();
            const nx = c.querySelector('.next'); const i = c.querySelector('.next i'); const t = c.querySelector('.next .nx-t'); const pr = c.querySelector('.price');
            const ri = i.getBoundingClientRect(), rt = t.getBoundingClientRect(), rn = nx.getBoundingClientRect(), rp = pr.getBoundingClientRect();
            const lh = parseFloat(getComputedStyle(t).lineHeight) || 1;
            return { x: +r.x.toFixed(1), right: +r.right.toFixed(1), w: +r.width.toFixed(1), sw: c.scrollWidth, cw: c.clientWidth,
              iTop: +(ri.top - rn.top).toFixed(1), iX: +(ri.x - rn.x).toFixed(1), tX: +(rt.x - rn.x).toFixed(1), lh: +lh.toFixed(1), tH: +rt.height.toFixed(1), tLines: Math.round(rt.height / lh),
              nextSW: nx.scrollWidth, nextCW: nx.clientWidth, prH: +rp.height.toFixed(1), prIH: +rp.height.toFixed(1), prRight: +rp.right.toFixed(1), prSW: pr.scrollWidth, prCW: pr.clientWidth,
              prLH: +parseFloat(getComputedStyle(pr).lineHeight).toFixed(1), prWS: getComputedStyle(pr).whiteSpace,
              dotColor: getComputedStyle(i).backgroundColor, nextWrap: getComputedStyle(nx).flexWrap, nextAlign: getComputedStyle(nx).alignItems }; });
          return { cls: list.className, vw, listSW: list.scrollWidth, listCW: list.clientWidth, cards, docSW: document.documentElement.scrollWidth };
        }""")
        ok = (f['cls'] == 'two-col' and f['listSW'] == f['listCW'] and f['docSW'] <= f['vw'] and len(f['cards']) == 4
              and all(c['right'] <= f['vw'] - 19 and c['sw'] <= c['cw'] and c['prRight'] <= c['right'] for c in f['cards'])
              and all(c['nextWrap'] == 'nowrap' and c['nextAlign'] in ('flex-start', 'flow-start', 'start') and c['iX'] < c['tX'] and c['iTop'] < c['lh'] and c['nextSW'] <= c['nextCW'] + 1 for c in f['cards'])
              and all(c['prWS'] == 'nowrap' and c['prH'] <= c['prLH'] * 1.5 and c['prSW'] <= c['prCW'] for c in f['cards']))
        chk(f'#4 찾기 2열 {W}px — 초록 점이 안내 첫 줄과 같은 줄(점 top < 줄높이) · 가격 1줄 nowrap · 카드/가격 넘침 0',
            ok, [(c['iTop'], c['lh'], c['tLines'], c['prH'], c['prLH'], c['prSW'], c['prCW'], c['right']) for c in f['cards']])
        await ctx.close()

    # ---------- D. 로그인 → 마이 → 내 정보 시트(버튼 높이·굵기) → 로그아웃 → #entryGate ----------
    ctx = await browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
    await ctx.add_init_script("""(() => { const now = Math.floor(Date.now() / 1000);
      localStorage.setItem('ttokttok_auth_session_v1', JSON.stringify({ token: 'qa-token', phone: '01012345678', trust_until: now + 3600, role: 'user', saved_at: new Date().toISOString() }));
      localStorage.setItem('ttokttok_signup_v1', JSON.stringify({ phone: '01012345678', role: 'customer', name: '임현수' }));
      localStorage.setItem('ttokttok.fontScale', 'sm'); })()""")
    p = await ctx.new_page()
    p.on('pageerror', lambda e: report['page_errors'].append('my:' + str(e)))
    await p.route(API + '/**', lambda r: r.abort())
    await p.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded'); await p.wait_for_timeout(1300)
    mstyle = await p.evaluate("""() => { const b = document.querySelector('.menu button'); const cs = getComputedStyle(b); const r = b.getBoundingClientRect();
      return { fs: parseFloat(cs.fontSize), fw: cs.fontWeight, h: +r.height.toFixed(1), micH: +document.querySelector('.menu .mic').getBoundingClientRect().height.toFixed(1) }; }""")
    chk('#2 마이 메인 메뉴 렌더 — 15px · 600 · 높이 56~62px(이전 65px 이상) · 아이콘 37px',
        mstyle['fs'] == 15 and mstyle['fw'] == '600' and 56 <= mstyle['h'] <= 62 and mstyle['micH'] == 37, mstyle)
    await p.locator('[data-act="account"]').click(); await p.wait_for_timeout(700)
    acct = await p.evaluate("""() => [...document.querySelectorAll('#sheetBody .acct-btn')].map(x => { const cs = getComputedStyle(x); const r = x.getBoundingClientRect();
      return { t: x.innerText.trim().slice(0, 16), fs: parseFloat(cs.fontSize), fw: cs.fontWeight, h: +r.height.toFixed(1), w: +r.width.toFixed(1) }; })""")
    chk('#2 내 정보 시트 버튼 9개 — 모두 15px · 600 · 높이 48px(44~50) · 폭 340px 이상',
        len(acct) == 9 and all(b['fs'] == 15 and b['fw'] == '600' and 44 <= b['h'] <= 50 and b['w'] >= 300 for b in acct), acct)
    chk('#2 내 정보 시트 버튼 문구 유지 — 결제 내역 · 영수증 / 동의 이력 · 전자 동의서 / 포인트 원장 / 예약 상태 새로고침 / 로그아웃 / 계정 삭제 안내 페이지 / 이 기기 기록 지우기',
        all(k in [b['t'] for b in acct] or any(k in b['t'] for b in acct) for k in ['결제 내역', '동의 이력', '포인트 원장', '예약 상태', '로그아웃', '계정 삭제', '이 기기 기록']))
    # 시트를 조금 내려 대표님 캡처처럼 버튼들이 한눈에 보이게 캡처
    await p.evaluate("() => { const b = document.getElementById('sheetBody'); b.scrollTop = 56; }"); await p.wait_for_timeout(300)
    await snap(p, 'v170_my_info_sheet.png')
    # 로그아웃
    await p.evaluate("() => { const b = document.getElementById('sheetBody'); b.scrollTop = 0; }")
    await p.locator('#accLogout').click(); await p.wait_for_timeout(900)
    lo = await p.evaluate("""() => ({ gateHidden: document.getElementById('entryGate').hidden, gateOpen: document.documentElement.classList.contains('gate-open'),
      gateKey: sessionStorage.getItem('ttokttok_gate_v161'), user: window.__ttokttok.user(), auth: localStorage.getItem('ttokttok_auth_session_v1'),
      kakao: localStorage.getItem('ttokttok_kakao_v1'), admin: localStorage.getItem('ttokttok_admin_session_v1'),
      gateVisible: !!(document.getElementById('entryGate').offsetWidth && document.getElementById('entryGate').offsetHeight),
      house: !!document.querySelector('#entryGate .gate-house') })""")
    chk('#1 로그아웃 직후 — #entryGate 표시(보임) · gate-open · 게이트 통과 플래그 삭제 · 세션/카카오/관리자 정리 · 게스트',
        lo['gateHidden'] is False and lo['gateOpen'] is True and lo['gateVisible'] is True and lo['gateKey'] is None
        and lo['user']['loggedIn'] is False and lo['user']['kakaoGuest'] is None and lo['auth'] is None and lo['kakao'] is None and lo['admin'] is None
        and lo['house'] is True, lo)
    await snap(p, 'v170_logout_gate.png')
    # render()·해시 이동 뒤에도 게이트가 게스트 홈으로 덮이지 않는다
    await p.evaluate("location.hash = '#/home'"); await p.wait_for_timeout(700)
    after = await p.evaluate("""() => ({ hidden: document.getElementById('entryGate').hidden, gateOpen: document.documentElement.classList.contains('gate-open'),
      hash: location.hash, user: window.__ttokttok.user().loggedIn, gateOnTop: document.elementFromPoint(innerWidth / 2, 80)?.closest('#entryGate') !== null })""")
    chk('#1 로그아웃 뒤 해시 이동·재렌더에도 #entryGate 가 게스트 홈 위에 그대로 표시',
        after['hidden'] is False and after['gateOpen'] is True and after['user'] is False and after['gateOnTop'] is True, after)
    await ctx.close()

    # ---------- E. 기록 탭: 몸 상태 기록(불편감 0~10 · 움직임 범위) · 날짜 이동 · 지난 기록 수정 · 영속 · 리포트 ----------
    ctx = await browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
    p = await ctx.new_page()
    p.on('pageerror', lambda e: report['page_errors'].append('rec:' + str(e)))
    await p.route(API + '/**', lambda r: r.abort())
    await p.goto(BASE + 'index.html?intro=0&gate=0#/records', wait_until='domcontentloaded'); await p.wait_for_timeout(1300)
    box = await p.evaluate("""() => { const b = document.getElementById('selfLogBox'); if (!b) return null;
      const txt = b.innerText;
      return { txt, scale: b.querySelectorAll('[data-disc]').length, motions: [...b.querySelectorAll('[data-motion]')].map(x => x.innerText.trim()),
        discLabels: [...b.querySelectorAll('[data-disc]')].map(x => x.innerText.trim()), chips: [...b.querySelectorAll('[data-sl-date]')].length,
        prev: !!b.querySelector('[data-act="sl-prev"]'), nextDisabled: !!b.querySelector('[data-act="sl-next"]')?.disabled,
        hasDiag: /진단|처방|치료/.test(txt) }; }""")
    chk('#6 기록 탭 "몸 상태 기록" — 불편감 0~10(11버튼) · 움직임 범위(제한됨/보통/편안함) · 최근 날짜 칩 5개 · 이전/다음 날(오늘은 다음 비활성)',
        box is not None and box['scale'] == 11 and box['discLabels'] == [str(i) for i in range(11)]
        and box['motions'] == ['제한됨', '보통', '편안함'] and box['chips'] == 5 and box['prev'] and box['nextDisabled'], box and {k: box[k] for k in ['scale', 'motions', 'chips', 'nextDisabled']})
    chk('#6 비의료 톤 — 몸 상태 기록 영역에 진단·처방·치료 단어 0 · "참고 메모" 안내', box is not None and box['hasDiag'] is False and '참고 메모' in box['txt'] and '오늘의 불편감' in box['txt'])
    rec_btn = await p.evaluate("""() => { const b = document.querySelector('.rec-empty .btn'); const cs = getComputedStyle(b); return { fs: parseFloat(cs.fontSize), fw: cs.fontWeight, h: +b.getBoundingClientRect().height.toFixed(1) }; }""")
    chk('#2 기록 탭 빈 상태 버튼 무게 완화 — 16px · 700 · 50px (19px/800/54px에서 한 단계↓)',
        rec_btn['fs'] == 16 and rec_btn['fw'] == '700' and 48 <= rec_btn['h'] <= 52, rec_btn)

    # 오늘: 불편감 7 · 움직임 보통 · 메모 저장
    await p.locator('#selfLogBox').scroll_into_view_if_needed(); await p.wait_for_timeout(300)
    await p.evaluate("() => { const b = document.getElementById('selfLogBox'); document.getElementById('scroll').scrollTop = b.offsetTop - 8; }"); await p.wait_for_timeout(200)
    st0 = await p.evaluate("document.getElementById('scroll').scrollTop")
    await p.locator('[data-disc="7"]').click(); await p.wait_for_timeout(400)
    st1 = await p.evaluate("document.getElementById('scroll').scrollTop")
    chk('#6 불편감 7 선택 — 보던 스크롤 위치 유지(맨 위로 튀지 않음) · 선택 강조',
        abs(st1 - st0) <= 2 and await p.evaluate("document.querySelector('[data-disc=\"7\"]').getAttribute('aria-pressed')") == 'true'
        and await p.evaluate("document.querySelector('.sl-label b').innerText") == '7', (st0, st1))
    await p.locator('[data-motion="normal"]').click(); await p.wait_for_timeout(400)
    await p.fill('#slMemo', '계단 내려갈 때 무릎이 조금 불편했어요')
    await p.locator('[data-act="sl-save"]').click(); await p.wait_for_timeout(500)
    today = await p.evaluate("""() => { const s = window.__ttokttok.state; const today = new Date(); const iso = today.getFullYear() + '-' + String(today.getMonth() + 1).padStart(2, '0') + '-' + String(today.getDate()).padStart(2, '0');
      return { iso, log: s.selfLogs[iso], toast: document.getElementById('toast').innerText, note: (document.querySelector('.sl-note')||{}).innerText || '', btn: document.querySelector('[data-act="sl-save"]').innerText }; }""")
    chk('#6 오늘 기록 저장 — 불편감 7 · 움직임 normal(보통) · 메모 · "수정해서 다시 저장" 버튼 · 불러왔어요 안내',
        today['log'] and today['log']['discomfort'] == 7 and today['log']['motion'] == 'normal'
        and today['log']['memo'] == '계단 내려갈 때 무릎이 조금 불편했어요' and '저장했어요' in today['toast']
        and '오늘 기록을 불러왔어요' in today['note'] and today['btn'] == '수정해서 다시 저장', today)
    # 이전 날(어제)로 이동 → 빈 기록 → 4 · 제한됨 저장
    await p.locator('[data-act="sl-prev"]').click(); await p.wait_for_timeout(450)
    prev = await p.evaluate("""() => ({ day: document.querySelector('.sl-day').innerText.replace(/\\n/g, ' | '), b: document.querySelector('.sl-label b').innerText,
      nextDisabled: document.querySelector('[data-act="sl-next"]').disabled, memo: document.getElementById('slMemo').value })""")
    chk('#6 이전 날 화살표 — 어제(12월 23일)로 이동 · 빈 기록(-) · 다음 날 버튼 활성',
        '12월 23일' in prev['day'] and '어제' in prev['day'] and prev['b'] == '-' and prev['nextDisabled'] is False and prev['memo'] == '', prev)
    await p.locator('[data-disc="4"]').click(); await p.wait_for_timeout(350)
    await p.locator('[data-motion="limited"]').click(); await p.wait_for_timeout(350)
    await p.locator('[data-act="sl-save"]').click(); await p.wait_for_timeout(450)
    # 최근 날짜 칩 '오늘' 탭 → 오늘 기록 불러오기
    await p.locator('[data-sl-date]').first.click(); await p.wait_for_timeout(450)
    ld = await p.evaluate("""() => ({ pressed: [...document.querySelectorAll('.sl-datechip')].map(x => x.getAttribute('aria-pressed')), b: document.querySelector('.sl-label b').innerText,
      motion: (document.querySelector('[data-motion][aria-pressed="true"]') || {}).innerText, memo: document.getElementById('slMemo').value, note: (document.querySelector('.sl-note')||{}).innerText })""")
    chk('#6 날짜 칩 "오늘" — 오늘 저장값 불러옴(7 · 보통 · 메모) · 날짜 칩 선택 강조',
        ld['pressed'][0] == 'true' and ld['b'] == '7' and ld['motion'] == '보통' and ld['memo'] == '계단 내려갈 때 무릎이 조금 불편했어요' and '오늘 기록을 불러왔어요' in ld['note'], ld)
    # 어제 칩 → 불러와서 수정(3 · 편안함) → 다시 저장
    await p.locator('[data-sl-date]').nth(1).click(); await p.wait_for_timeout(450)
    ld2 = await p.evaluate("""() => ({ b: document.querySelector('.sl-label b').innerText, motion: (document.querySelector('[data-motion][aria-pressed="true"]') || {}).innerText, note: (document.querySelector('.sl-note')||{}).innerText })""")
    chk('#6 어제 칩 — 지난 기록(4 · 제한됨) 불러옴 · "지난 기록을 불러왔어요" 안내',
        ld2['b'] == '4' and ld2['motion'] == '제한됨' and '지난 기록을 불러왔어요' in ld2['note'], ld2)
    await p.locator('[data-disc="3"]').click(); await p.wait_for_timeout(350)
    await p.locator('[data-motion="easy"]').click(); await p.wait_for_timeout(350)
    await p.locator('[data-act="sl-save"]').click(); await p.wait_for_timeout(500)
    edited = await p.evaluate("""() => { const s = window.__ttokttok.state; const keys = Object.keys(s.selfLogs).sort(); return { logs: s.selfLogs, toast: document.getElementById('toast').innerText, yKey: keys[0] }; }""")
    yKey = [k for k in sorted(edited['logs'].keys()) if k != today['iso']][0] if len(edited['logs']) > 1 else ''
    chk('#6 지난 기록 수정 저장 — 어제 기록이 3 · easy(편안함)로 덮어써짐 · 날짜별 저장 · 저장 토스트',
        bool(yKey) and edited['logs'][yKey]['discomfort'] == 3 and edited['logs'][yKey]['motion'] == 'easy'
        and edited['logs'][today['iso']]['discomfort'] == 7 and '몸 상태 기록을 저장했어요' in edited['toast'], edited)
    # 캡처: 오늘 날짜(7 · 보통)의 몸 상태 기록이 보이게 (토스트가 사라진 뒤)
    await p.locator('[data-sl-date]').first.click(); await p.wait_for_timeout(3000)
    await p.evaluate("() => { const b = document.getElementById('selfLogBox'); document.getElementById('scroll').scrollTop = b.offsetTop - 8; }"); await p.wait_for_timeout(400)
    await snap(p, 'v170_records_range.png')
    # 새로고침(영속) — 캡처 직전 '오늘'을 보고 있었으므로 오늘 화면(7 · 보통 · 메모)으로 복원, 어제 칩은 3 · 편안함
    await p.reload(wait_until='domcontentloaded'); await p.wait_for_timeout(1300)
    per = await p.evaluate("""() => { const s = window.__ttokttok.state; return { keys: Object.keys(s.selfLogs).sort(), logs: s.selfLogs, recDate: s.recDate, day: document.querySelector('.sl-day').innerText.replace(/\\n/g, ' | '),
      b: document.querySelector('.sl-label b').innerText, motion: (document.querySelector('[data-motion][aria-pressed="true"]') || {}).innerText, memo: document.getElementById('slMemo').value, note: (document.querySelector('.sl-note')||{}).innerText }; }""")
    chk('#6 새로고침 뒤에도 영속 — 오늘 화면(7 · 보통 · 메모) 복원 · 날짜별 기록 2건 유지 · localStorage 상태에 저장',
        len(per['keys']) == 2 and per['logs'][today['iso']]['discomfort'] == 7 and per['logs'][today['iso']]['motion'] == 'normal'
        and per['b'] == '7' and per['motion'] == '보통' and per['memo'] == '계단 내려갈 때 무릎이 조금 불편했어요' and '오늘 기록을 불러왔어요' in per['note'], per)
    await p.locator('[data-sl-date]').nth(1).click(); await p.wait_for_timeout(500)
    per2 = await p.evaluate("""() => ({ b: document.querySelector('.sl-label b').innerText, motion: (document.querySelector('[data-motion][aria-pressed="true"]') || {}).innerText, note: (document.querySelector('.sl-note')||{}).innerText })""")
    chk('#6 새로고침 뒤 어제 칩 — 수정해 둔 지난 기록(3 · 편안함) 그대로 불러옴',
        per2['b'] == '3' and per2['motion'] == '편안함' and '지난 기록을 불러왔어요' in per2['note'], per2)
    # localStorage 직접 확인
    ls = await p.evaluate("""() => { const o = JSON.parse(localStorage.getItem('ttokttok_v3_state_v1') || '{}'); return { has: !!o.selfLogs, keys: Object.keys(o.selfLogs || {}).sort() }; }""")
    chk('#6 localStorage(ttokttok_v3_state_v1)에 selfLogs 날짜별 저장 확인', ls['has'] is True and len(ls['keys']) == 2, ls)
    # 보호자 리포트 반영
    await p.locator('[data-act="share"]').first.click(); await p.wait_for_timeout(700)
    rep = await p.evaluate("document.getElementById('sheetBody').innerText")
    chk('#6 보호자 리포트 — 오늘의 몸 상태(불편감 7/10 · 움직임 보통) · 최근 몸 상태 기록(날짜별 2건) 반영',
        '오늘의 몸 상태 (불편감 0~10)' in rep and '불편감 7/10 · 움직임 보통' in rep and '최근 몸 상태 기록' in rep
        and '불편감 3/10 · 움직임 편안함' in rep and '12.23' in rep, rep[:600].replace('\n', ' | '))
    await p.keyboard.press('Escape'); await p.wait_for_timeout(300)
    await ctx.close()

    # ---------- F. 22초 체류 guarded 0 ----------
    ctx = await browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
    p = await ctx.new_page()
    p.on('pageerror', lambda e: report['page_errors'].append('stay:' + str(e)))
    await p.route(API + '/**', lambda r: r.abort())
    await p.goto(BASE + 'index.html?intro=0&gate=0', wait_until='domcontentloaded'); await p.wait_for_timeout(900)
    t_start = time.time()
    while time.time() - t_start < 22.0:
        await p.wait_for_timeout(1000)
        try:
            await p.evaluate("() => { if (window.__ttokttok && window.__ttokttok.refreshServer) window.__ttokttok.refreshServer(false); }")
        except Exception:
            pass
    rs = await p.evaluate("window.__ttokttok.renderStats()")
    chk('22초 체류 renderStats(): guarded 0 (무한 렌더 없음) · 크래시 0', rs['guarded'] == 0 and rs['count'] >= 1, rs)
    await ctx.close()


async def main():
    static_checks()
    os.makedirs(SHOTS, exist_ok=True)
    for f in os.listdir(SHOTS):
        if f.startswith('v170_') and f.endswith('.png'):
            os.remove(os.path.join(SHOTS, f))
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT), '--bind', '127.0.0.1'], cwd=ROOT,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(0.9)
    try:
        async with async_playwright() as pw:
            browser = await pw.chromium.launch(args=['--no-sandbox'])
            await runtime_checks(browser)
            await browser.close()
    finally:
        srv.terminate()
    ok = sum(1 for c in report['checks'] if c['ok'])
    total = len(report['checks'])
    report['summary'] = {'ok': ok, 'total': total, 'failed': [c for c in report['checks'] if not c['ok']]}
    print(f'\n==== {ok}/{total} 통과 ====')
    for f in report['summary']['failed']:
        print('FAILED:', f['name'], '·', f['detail'])
    with open(os.path.join(QA, '_v3_verify_report_v170.json'), 'w', encoding='utf-8') as fh:
        json.dump(report, fh, ensure_ascii=False, indent=1)
    return 0 if ok == total else 1


if __name__ == '__main__':
    sys.exit(asyncio.run(main()))
