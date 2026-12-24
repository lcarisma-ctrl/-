#!/usr/bin/env python3
"""똑똑쌤 v169 — 뮤즈 id:376 치명 5건 + v168 정산 명세서 UI 2건 + 홈 히어로 홍보 캐러셀(대표님 11:16·11:18).

검증 범위
  · 정적: ${BRAND.name} 리터럴 0 · '군형' 0 · 히어로 폴백(파랑 그라데이션) · 투명 그라데이션 rgba(...,0)
          · 정산 명세서 2열 grid/한 문단 CSS · demo.html 정합 마커 · 캐러셀 3장/점/스크롤스냅/터치/자동전환/정리
  · 390×844(index.html): 홈 캐러셀 점 3개·aria-label·점 탭 전환·활성 점 이동·자동 전환(4.5초)·재렌더 뒤 중복 타이머 0·
          화면 이탈 시 타이머 정지·22초 체류 renderStats guarded 0 · 히어로 사진 3장 로드 · 균형 글리프 크기(28px)와 문구
  · 390/360 찾기 2열: 두 열 모두 뷰포트 안(가로 넘침 0 · 카드 잘림 0)
  · ops.html 선생님 정산 명세서 390: 지급완료/지급예정 2열 잘림 0 · 3.3% 안내 한 문단 줄바꿈
  · demo.html 고객: 파트너 4명 프로필 심사 중 · 상담만 · 40분 무료 평가 · 1회권 90,000 / 10회권 900,000 45,000P ·
          24시간 전 100% 환불 · 비의료 고지 · 예전 시드(박서준·8회권) 0
  · ${BRAND.name} 리터럴 런타임 0 (안전 안내 시트)
캡처 → /workspace/downloads/v169-shot/ : v169_hero_slide1~3.png · v169_find_grid2.png · v169_tp_settlement.png · v169_hero.png
"""
import asyncio, json, os, re, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QA = os.path.dirname(os.path.abspath(__file__))
SHOTS = os.environ.get('V169_SHOTS', '/workspace/downloads/v169-shot')
PORT = 8819
BASE = f'http://127.0.0.1:{PORT}/'
API = 'https://49-247-132-133.sslip.io'

syslibs = '/workspace/work/ttokttok-next/qa/syslibs/usr/lib/x86_64-linux-gnu'
if os.path.isdir(syslibs):
    os.environ['LD_LIBRARY_PATH'] = syslibs + ':' + os.environ.get('LD_LIBRARY_PATH', '')

from playwright.async_api import async_playwright  # noqa: E402

report = {'checks': [], 'shots': [], 'console_errors': [], 'page_errors': []}


def chk(name, ok, detail=None):
    report['checks'].append({'name': name, 'ok': bool(ok), 'detail': None if detail is None else str(detail)[:300]})
    print(('PASS ' if ok else 'FAIL ') + name + ('' if detail is None else f' · {str(detail)[:200]}'))


def single_quote_template_hits(src):
    """JS 토큰 스캔 — 작은따옴표/큰따옴표 문자열 안에 ${…} 리터럴이 들어간 곳."""
    hits = []
    i, n, line = 0, len(src), 1

    def skip_template(j):
        nonlocal line
        j += 1
        while j < n:
            c = src[j]
            if c == '\\':
                j += 2; continue
            if c == '`':
                return j + 1
            if c == '$' and j + 1 < n and src[j + 1] == '{':
                j = skip_code(j + 2, True); continue
            if c == '\n':
                line += 1
            j += 1
        return j

    def skip_code(j, until_brace):
        nonlocal line
        depth = 1
        while j < n:
            c = src[j]
            if c == '\n':
                line += 1; j += 1; continue
            if c == '/' and j + 1 < n and src[j + 1] == '/':
                k = src.find('\n', j); j = n if k < 0 else k; continue
            if c == '/' and j + 1 < n and src[j + 1] == '*':
                k = src.find('*/', j + 2)
                if k < 0:
                    return n
                line += src.count('\n', j, k); j = k + 2; continue
            if c == '/' and not (j + 1 < n and src[j + 1] in '/*'):
                pm = j - 1
                while pm >= 0 and src[pm] in ' \t\n\r':
                    pm -= 1
                prev = src[pm] if pm >= 0 else ''
                is_regex = prev == '' or prev in '=(:,[!&|?{};+-*%^~<>'
                if not is_regex:
                    j += 1; continue
                k = j + 1; incls = False
                while k < n and src[k] != '\n':
                    if src[k] == '\\':
                        k += 2; continue
                    if src[k] == '[':
                        incls = True
                    elif src[k] == ']':
                        incls = False
                    elif src[k] == '/' and not incls:
                        break
                    k += 1
                if k < n and src[k] == '/':
                    j = k + 1
                    while j < n and src[j].isalpha():
                        j += 1
                    continue
            if c in '"\'':
                q = c; k = j + 1
                while k < n:
                    if src[k] == '\\':
                        k += 2; continue
                    if src[k] == q or src[k] == '\n':
                        break
                    k += 1
                if '${' in src[j + 1:k]:
                    hits.append((line, src[j:k + 1][:140]))
                j = k + 1; continue
            if c == '`':
                j = skip_template(j); continue
            if until_brace:
                if c == '{':
                    depth += 1
                elif c == '}':
                    depth -= 1
                    if depth == 0:
                        return j + 1
            j += 1
        return j

    while i < n:
        c = src[i]
        if c == '\n':
            line += 1; i += 1; continue
        if c == '/' and i + 1 < n and src[i + 1] == '/':
            k = src.find('\n', i); i = n if k < 0 else k; continue
        if c == '/' and i + 1 < n and src[i + 1] == '*':
            k = src.find('*/', i + 2)
            if k < 0:
                break
            line += src.count('\n', i, k); i = k + 2; continue
        if c == '/' and not (i + 1 < n and src[i + 1] in '/*'):
            k = i + 1; incls = False
            while k < n and src[k] != '\n':
                if src[k] == '\\':
                    k += 2; continue
                if src[k] == '[':
                    incls = True
                elif src[k] == ']':
                    incls = False
                elif src[k] == '/' and not incls:
                    break
                k += 1
            if k < n and src[k] == '/':
                i = k + 1
                while i < n and src[i].isalpha():
                    i += 1
                continue
        if c in '"\'':
            q = c; k = i + 1
            while k < n:
                if src[k] == '\\':
                    k += 2; continue
                if src[k] == q or src[k] == '\n':
                    break
                k += 1
            if '${' in src[i + 1:k]:
                hits.append((line, src[i:k + 1][:140]))
            i = k + 1; continue
        if c == '`':
            i = skip_template(i); continue
        i += 1
    return hits


def static_checks():
    idx = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    ops = open(os.path.join(ROOT, 'ops.html'), encoding='utf-8').read()
    demo = open(os.path.join(ROOT, 'demo.html'), encoding='utf-8').read()
    sheets = open(os.path.join(ROOT, 'src/v3/js/sheets.js'), encoding='utf-8').read()
    home = open(os.path.join(ROOT, 'src/v3/js/screens/home.js'), encoding='utf-8').read()
    css = open(os.path.join(ROOT, 'src/v3/styles/screens.css'), encoding='utf-8').read()
    gate_css = open(os.path.join(ROOT, 'src/v3/styles/gate.css'), encoding='utf-8').read()
    comp_css = open(os.path.join(ROOT, 'src/v3/styles/components.css'), encoding='utf-8').read()
    tpl = open(os.path.join(ROOT, 'src/app.template.html'), encoding='utf-8').read()

    chk('v169 index.html · app-version v169 · __ttokttok.version v169',
        '<meta name="app-version" content="v169">' in idx and "version: 'v169'" in idx)
    # 1) ${BRAND.name}
    chk('#1 ${BRAND.name} 리터럴 수정 — sheets.js 안전 안내가 백틱 템플릿',
        "'<p class=\"notice\" style=\"margin-top:14px\">${BRAND.name}" not in sheets and "<p class=\"notice\" style=\"margin-top:14px\">${BRAND.name}은 의료기관이 아니며" in sheets)
    sq_hits = []
    for dp, _, fs in os.walk(os.path.join(ROOT, 'src', 'v3', 'js')):
        for fn in fs:
            if fn.endswith('.js'):
                fp = os.path.join(dp, fn)
                for ln, seg in single_quote_template_hits(open(fp, encoding='utf-8').read()):
                    sq_hits.append((os.path.relpath(fp, ROOT), ln, seg))
    chk('#1 src/v3 전체 JS 토큰 스캔 — 작은따옴표 안 ${…} 리터럴 0', len(sq_hits) == 0, sq_hits[:3])
    chk('#1 index.html 빌드 — 안전 안내가 템플릿 리터럴로 들어가 있고 수정 전 작은따옴표 패턴 0',
        "+ '<p class=\"notice\" style=\"margin-top:14px\">${BRAND.name}" not in idx
        and '`<p class="notice" style="margin-top:14px">${BRAND.name}은 의료기관이 아니며, 진단·치료를 대신하지 않습니다.</p>`' in idx)
    # 2) 찾기 2열
    chk('#2 찾기 2열 CSS — 2열 그리드(minmax 0)·카드 세로형·min-width 0·foot 세로',
        all(k in gate_css for k in ['.two-col{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px',
                                    '.two-col .tcard{margin:0;min-width:0;width:100%',
                                    '.two-col .tcard .top{display:flex;flex-direction:column',
                                    '.two-col .tcard .foot{flex-direction:column;align-items:flex-start',
                                    '.two-col .tcard .ph .avabox{width:100%!important;height:104px!important']))
    # 3) 검은 히어로
    chk('#3 히어로 폴백 — 카드 배경이 검정이 아닌 브랜드 파랑 그라데이션 · is-noimg 처리',
        '.hero-card{margin:0;flex:0 0 100%;width:100%;min-width:0;scroll-snap-align:center;scroll-snap-stop:always;background:linear-gradient(135deg,#2E7BF0 0%,#1B64DA 46%,#14213D 100%)' in css
        and '.hero-card.is-noimg .shade{background:' in css and "classList.add('is-noimg')" in home)
    chk('#3 투명 그라데이션 WebKit 검은 띠 제거 — detail-photo shade 가 rgba(10,22,48,0)',
        'transparent 66%' not in css and 'transparent 63%' not in comp_css
        and 'rgba(10,22,48,0) 66%' in css and 'rgba(10,22,48,0) 63%' in comp_css)
    chk('#3 demo/ops .d3-hero 폴백 — rgba(15,17,21,.62) 제거 · 브랜드 파랑 그라데이션 · is-noimg',
        '--d3-hero-b:rgba(15,17,21,.62)' not in tpl and '--d3-hero-b:linear-gradient(135deg,#2E7BF0 0%,#1B64DA 46%,#14213D 100%)' in tpl
        and '.d3-hero.is-noimg::after' in tpl and "closest('.d3-hero').classList.add('is-noimg')" in tpl)
    # 4) demo.html 정합
    chk('#4 demo.html — 시연 가드 유지 · v169 정합 마커(파트너 4·빈 시드·상담만·40분)',
        'demo156Guard' in demo and 'DEMO_PARTNERS169' in demo and 'demoReviewing169' in demo and 'demo156()' in demo
        and "eval: { minutes: 40" in demo and 'function demo156()' in demo)
    chk('#4 demo 정합 규칙 — 시연 고객은 빈 계정·상담만(bookGateOpen155 false)·파트너 4명 심사 중',
        "if (demo156()) return { profile: { name: '현수' }, passes: [], bookings: [], receipts: []" in tpl
        and "if (demo156()) return false;" in tpl and 'DEMO_PARTNERS169.slice()' in tpl
        and '프로필 심사 중 · 상담 문의 가능' in tpl and '서류·경력 검증 중 · 보험 가입 준비 중' in tpl)
    chk('#4 demo 히어로/비의료 고지 패치(build_demo.py) — 40분 무료 평가·프로필 심사 중·의료기관 아님',
        'patchCopy169' in demo and '프로필 심사 중 · 상담 가능' in demo and '첫 방문 40분 무료 평가 · 방문 재활 60분 90,000원' in demo
        and '똑똑쌤은 의료기관이 아니며, 안내되는 영역은 의학적 진단이나 치료가 아닌 1:1 방문 재활 운동·일상 기능 관리입니다.' in demo)
    chk('#4 demo 예전 시드 잔재 — 시연 고객 계정에 박서준·8회권 시드 미사용',
        "if (demo156()) return { profile: { name: '현수' }, passes: [], bookings: [], receipts: [], sessions: defaultSessions(), myReviews: [], consents: [] };" in demo)
    # 5) 균형 글리프
    chk('#5 "군형" 오타 0 (index/ops/demo/src)', all('군형' not in x for x in [idx, ops, demo, sheets, home]))
    chk('#5 히어로 제목 "균형" 글리프가 보이도록 28px(1.75rem) · letter-spacing -.02em',
        '.hero-card .cap h2{font-size:1.75rem;line-height:1.34;font-weight:800;letter-spacing:-.02em' in css
        and '움직임·근력·균형,<br>40분 무료 평가부터' in home)
    # 6) 정산 명세서
    chk('#6 정산 명세서 2열 — #tpsSummary .sum95 grid 1fr 1fr · min-width 0 / 안내 한 문단',
        all(k in tpl for k in ['#tpsSummary .sum95{display:grid;grid-template-columns:1fr 1fr;gap:8px;overflow:visible',
                               '#tpsSummary .sum95-c{flex:none;max-width:none;min-width:0;width:auto}',
                               '#tpsSummary .settle-note{display:block}']))
    # 7) 캐러셀
    chk('#7 캐러셀 정적 — 슬라이드 3장(hero-home·promo-pain·promo-ortho) · hero-v103/v62 미사용 · 연령대 포용 문구',
        all(k in home for k in ["img: 'assets/hero-home.jpg'", "img: 'assets/promo-pain.jpg'", "img: 'assets/promo-ortho.jpg'",
                                '어깨·허리 통증', '오래 앉아 생긴 통증,', '수술 후 재활', '수술하고 나서가',
                                '퇴근 후나 주말에 집으로 방문해요', '선생님이 1:1로 지도해요'])
        and 'hero-v103' not in home and 'hero-v62' not in home)
    chk('#7 캐러셀 정적 — 점 표시기 · scroll-snap · touch-action pan-y · 자동 4.5초 · reduced-motion · 정리',
        all(k in home for k in ['class="hero-dots"', 'data-hero-dot=', 'aria-label="${i + 1} / ${heroSlides.length} 슬라이드',
                                'HERO_INTERVAL = 4500', "matchMedia('(prefers-reduced-motion: reduce)')",
                                'stopHeroCarousel', 'ctx.onLeave', 'swiped']) and 'scroll-snap' in css
        and all(k in css for k in ['.hero-track{display:flex;overflow-x:auto;scroll-snap-type:x mandatory',
                                   'touch-action:pan-y', '.hero-dot.is-on::after']))
    for a in ['promo-pain.jpg', 'promo-ortho.jpg', 'hero-home.jpg']:
        chk(f'#7 자산 존재 assets/{a}', os.path.exists(os.path.join(ROOT, 'assets', a)) and os.path.getsize(os.path.join(ROOT, 'assets', a)) > 10000)
    # 포용 톤
    v3src = ''
    for dp, _, fs in os.walk(os.path.join(ROOT, 'src', 'v3')):
        for f in fs:
            if f.endswith(('.js', '.html')):
                v3src += open(os.path.join(dp, f), encoding='utf-8').read()
    chk('포용 톤 — v3에서 어르신·어머님·할머니 편중 표현 0 (노인·보행 재활 전용 분야명만 유지)',
        all(k not in v3src for k in ['어르신', '어머님', '어머니', '할머니', '할아버지']))
    chk('포용 톤 — "보호자 이름" 단독 라벨 제거(예약 이름 · 가족 연락처로 중립화 · 보호자 후기 → 방문 후기)',
        '<label for="inName">이름</label>' in idx and '보호자 이름' not in idx and '가족 연락처 (선택)' in idx
        and '보호자 후기' not in idx and '방문 후기' in idx)


async def runtime_checks(browser):
    os.makedirs(SHOTS, exist_ok=True)

    async def snap(page, name):
        path = os.path.join(SHOTS, name)
        await page.screenshot(path=path)
        report['shots'].append(path)

    # ---------- A. 390 홈: 캐러셀 ----------
    ctx = await browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
    page = await ctx.new_page()
    page.on('pageerror', lambda e: report['page_errors'].append(str(e)))
    page.on('console', lambda m: report['console_errors'].append(m.text) if m.type == 'error' else None)
    await page.route(API + '/**', lambda r: r.abort())
    await page.goto(BASE + 'index.html?intro=0&gate=0', wait_until='domcontentloaded')
    await page.wait_for_timeout(1400)

    car = await page.evaluate("""() => {
      const tr = document.getElementById('heroTrack');
      const cards = tr ? [...tr.querySelectorAll('.hero-card')] : [];
      const dots = [...document.querySelectorAll('.hero-dot')];
      return {
        cards: cards.length, dots: dots.length,
        dotLabels: dots.map(d => d.getAttribute('aria-label')),
        dotSel: dots.map(d => d.getAttribute('aria-selected')),
        imgs: cards.map(c => { const i = c.querySelector('img'); return { src: i.getAttribute('src'), complete: i.complete, nw: i.naturalWidth, nh: i.naturalHeight }; }),
        h2: cards.map(c => (c.querySelector('h2') || {}).innerText || ''),
        badge: cards.map(c => (c.querySelector('.badge') || {}).innerText || ''),
        caps: cards.map(c => (c.querySelector('.cap') || {}).innerText || ''),
        acts: cards.map(c => c.dataset.act),
        h2fs: parseFloat(getComputedStyle(cards[0].querySelector('h2')).fontSize),
        track: { cw: tr.clientWidth, sw: tr.scrollWidth, snap: getComputedStyle(tr).scrollSnapType, touch: getComputedStyle(tr).touchAction },
        state: window.__ttHeroCarousel,
        dotH: dots[0] ? dots[0].getBoundingClientRect().height : 0,
        dotAfter: dots.map(d => getComputedStyle(d, '::after').backgroundColor),
      };
    }""")
    chk('캐러셀: 슬라이드 3장 · 점 3개 · aria-label "1 / 3 슬라이드"',
        car['cards'] == 3 and car['dots'] == 3 and car['dotLabels'][0] == '1 / 3 슬라이드 · 현재' and car['dotLabels'][1] == '2 / 3 슬라이드' and car['dotLabels'][2] == '3 / 3 슬라이드', car['dotLabels'])
    chk('캐러셀: 점 활성 상태 초기 0번(aria-selected true·is-on)',
        car['dotSel'] == ['true', 'false', 'false'] and car['state']['index'] == 0)
    chk('캐러셀: 사진 3장 로드(hero-home 700×712 · promo-pain 895×1120 · promo-ortho 895×1120)',
        all(i['complete'] and i['nw'] > 0 for i in car['imgs']) and car['imgs'][0]['nw'] == 700 and car['imgs'][0]['nh'] == 712
        and car['imgs'][1]['nw'] == 895 and car['imgs'][2]['nw'] == 895, [(i['nw'], i['nh']) for i in car['imgs']])
    chk('캐러셀: 슬라이드별 배지·제목이 다름(첫 방문 한정 / 어깨·허리 통증 / 수술 후 재활)',
        car['badge'][0] == '첫 방문 한정' and car['badge'][1] == '어깨·허리 통증' and car['badge'][2] == '수술 후 재활'
        and '40분 무료 평가' in car['h2'][0] and '오래 앉아 생긴 통증' in car['h2'][1] and '수술하고 나서가' in car['h2'][2], (car['badge'], car['h2']))
    chk('캐러셀: 하단 점 표시기 활성 점 강조(파랑 #3182F6 vs 비활성 회색) · 터치 높이 44px',
        car['dotAfter'][0] == 'rgb(49, 130, 246)' and car['dotAfter'][1] != 'rgb(49, 130, 246)' and car['dotH'] >= 44, (car['dotAfter'], car['dotH']))
    chk('캐러셀: scroll-snap x mandatory · touch-action pan-y · 트랙 scrollWidth = 3×clientWidth',
        'x mandatory' in car['track']['snap'] and car['track']['touch'] == 'pan-y' and car['track']['sw'] == car['track']['cw'] * 3, car['track'])
    chk('캐러셀: 히어로 제목 "균형" 글리프 28px 렌더', car['h2fs'] >= 28 and '균형' in car['h2'][0], car['h2fs'])

    await page.evaluate("() => { const c = document.getElementById('heroCarousel'); if (c && c.scrollIntoView) c.scrollIntoView({ block: 'center' }); }"); await page.wait_for_timeout(400)
    await snap(page, 'v169_hero_slide1.png')
    await snap(page, 'v169_hero.png')
    # 점 탭 → 2번 슬라이드
    await page.locator('.hero-dot[data-hero-dot="1"]').click(); await page.wait_for_timeout(800)
    await page.evaluate("() => { const c = document.getElementById('heroCarousel'); if (c && c.scrollIntoView) c.scrollIntoView({ block: 'center' }); }"); await page.wait_for_timeout(300)
    s2 = await page.evaluate("""() => ({ st: window.__ttHeroCarousel, sel: [...document.querySelectorAll('.hero-dot')].map(d => d.getAttribute('aria-selected')), on: [...document.querySelectorAll('.hero-dot')].map(d => d.classList.contains('is-on')), left: document.getElementById('heroTrack').scrollLeft, cw: document.getElementById('heroTrack').clientWidth })""")
    chk('캐러셀: 점 2번 탭 → 2번 슬라이드로 이동 · 활성 점 이동', s2['st']['index'] == 1 and s2['sel'] == ['false', 'true', 'false'] and s2['on'] == [False, True, False] and abs(s2['left'] - s2['cw']) <= 2, s2)
    await snap(page, 'v169_hero_slide2.png')
    await page.locator('.hero-dot[data-hero-dot="2"]').click(); await page.wait_for_timeout(800)
    await page.evaluate("() => { const c = document.getElementById('heroCarousel'); if (c && c.scrollIntoView) c.scrollIntoView({ block: 'center' }); }"); await page.wait_for_timeout(300)
    s3 = await page.evaluate("() => ({ st: window.__ttHeroCarousel, sel: [...document.querySelectorAll('.hero-dot')].map(d => d.getAttribute('aria-selected')), left: document.getElementById('heroTrack').scrollLeft })")
    chk('캐러셀: 점 3번 탭 → 3번 슬라이드 · 활성 점 이동', s3['st']['index'] == 2 and s3['sel'] == ['false', 'false', 'true'] and s3['left'] > 0, s3)
    await snap(page, 'v169_hero_slide3.png')
    # 스와이프 모양(포인터 이동)은 클릭으로 오인되지 않는다
    await page.evaluate("location.hash = '#/find'"); await page.wait_for_timeout(500)
    await page.evaluate("location.hash = '#/home'"); await page.wait_for_timeout(900)
    sw = await page.evaluate("""() => { const tr = document.getElementById('heroTrack'); const c = tr.querySelector('.hero-card');
      c.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, clientX: 300, clientY: 700 }));
      c.dispatchEvent(new PointerEvent('pointermove', { bubbles: true, clientX: 200, clientY: 701 }));
      c.dispatchEvent(new PointerEvent('pointerup', { bubbles: true, clientX: 200, clientY: 701 }));
      const ev = new MouseEvent('click', { bubbles: true, cancelable: true }); c.dispatchEvent(ev);
      return { prevented: ev.defaultPrevented, hash: location.hash }; }""")
    chk('캐러셀: 스와이프 뒤 클릭은 예약/상담으로 오인되지 않음', sw['prevented'] is True and sw['hash'] == '#/home', sw)
    # 화면 이탈 시 타이머 정지
    await page.evaluate("location.hash = '#/find'"); await page.wait_for_timeout(500)
    off = await page.evaluate("window.__ttHeroCarousel ? window.__ttHeroCarousel.autoplay : null")
    chk('캐러셀: 다른 화면으로 이탈하면 자동 전환 타이머 정지', off is False, off)
    # 홈 복귀 + 자동 전환(4.5초) · 재렌더 뒤 중복 타이머 0
    await page.evaluate("location.hash = '#/home'"); await page.wait_for_timeout(700)
    t0 = await page.evaluate("window.__ttHeroCarousel")
    await page.wait_for_timeout(2500)
    t_mid = await page.evaluate("window.__ttHeroCarousel")
    await page.wait_for_timeout(2500)
    t_after = await page.evaluate("window.__ttHeroCarousel")
    chk('캐러셀: 자동 전환 4.5초 간격 — 2.5초엔 그대로, 5초 뒤 다음 슬라이드로 1칸만 이동(중복 타이머 0)',
        t0['index'] == 0 and t_mid['index'] == 0 and t_after['index'] == 1 and t_after['autoplay'] is True, (t0, t_mid, t_after))
    # 재렌더 유발(지역 선택 시트 → 닫기 / 해시 왕복) 뒤에도 타이머 1개인지: 한 간격에 1칸만 이동
    await page.evaluate("location.hash = '#/find'"); await page.wait_for_timeout(300)
    await page.evaluate("location.hash = '#/home'"); await page.wait_for_timeout(300)
    await page.evaluate("location.hash = '#/find'"); await page.wait_for_timeout(300)
    await page.evaluate("location.hash = '#/home'"); await page.wait_for_timeout(300)
    r0 = await page.evaluate("window.__ttHeroCarousel")
    await page.wait_for_timeout(4900)
    r1 = await page.evaluate("window.__ttHeroCarousel")
    chk('캐러셀: 화면 왕복(재렌더) 뒤에도 타이머 1개 — 한 간격에 정확히 1칸 이동',
        r1['index'] == (r0['index'] + 1) % 3, (r0, r1))
    # 클릭 동작: 기본(심사 중)은 상담으로
    await page.locator('.hero-dot[data-hero-dot="0"]').click(); await page.wait_for_timeout(600)
    await page.locator('.hero-card').first.click(); await page.wait_for_timeout(500)
    chk('캐러셀: 슬라이드 탭 → data-act 분기(심사 중이면 상담 화면)', await page.evaluate("location.hash") == '#/consult', await page.evaluate("location.hash"))
    # 22초 체류 renderStats 가드
    await page.evaluate("location.hash = '#/home'"); await page.wait_for_timeout(800)
    t_start = time.time()
    while time.time() - t_start < 22.0:
        await page.wait_for_timeout(1000)
        try:
            await page.evaluate("() => { if (window.__ttokttok && window.__ttokttok.refreshServer) window.__ttokttok.refreshServer(false); }")
        except Exception:
            pass
    rs = await page.evaluate("window.__ttokttok.renderStats()")
    chk('22초 체류 renderStats(): guarded 0 (무한 렌더 없음) · 크래시 0', rs['guarded'] == 0 and rs['count'] >= 1, rs)
    await ctx.close()

    # ---------- B. ${BRAND.name} 런타임 (안전 안내 시트) ----------
    ctx = await browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
    p = await ctx.new_page()
    p.on('pageerror', lambda e: report['page_errors'].append(str(e)))
    await p.route(API + '/**', lambda r: r.abort())
    await p.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded'); await p.wait_for_timeout(1200)
    await p.locator('[data-act="safety"]').click(); await p.wait_for_timeout(500)
    stxt = await p.evaluate("document.body.innerText")
    chk('#1 안전 안내 시트에 ${BRAND.name} 리터럴 0 · "똑똑쌤은 의료기관이 아니며" 노출',
        '${' not in stxt and '똑똑쌤은 의료기관이 아니며, 진단·치료를 대신하지 않습니다.' in stxt)
    await p.keyboard.press('Escape'); await ctx.close()

    # ---------- C. 찾기 2열 390 / 360 ----------
    for W, Hh in [(390, 844), (360, 780)]:
        ctx = await browser.new_context(viewport={'width': W, 'height': Hh}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
        p = await ctx.new_page()
        p.on('pageerror', lambda e: report['page_errors'].append(str(e)))
        await p.route(API + '/**', lambda r: r.abort())
        await p.goto(BASE + 'index.html?intro=0&gate=0#/find', wait_until='domcontentloaded'); await p.wait_for_timeout(1100)
        await p.locator('[data-act="view"]').click(); await p.wait_for_timeout(700)
        f = await p.evaluate("""() => {
          const list = document.getElementById('teacherList'); const vw = innerWidth;
          const cards = [...list.querySelectorAll('.tcard')].map(c => { const r = c.getBoundingClientRect(); const pr = c.querySelector('.price').getBoundingClientRect(); const nx = c.querySelector('.next').getBoundingClientRect(); const who = c.querySelector('.who').getBoundingClientRect();
            return { x: +r.x.toFixed(1), right: +r.right.toFixed(1), w: +r.width.toFixed(1), sw: c.scrollWidth, cw: c.clientWidth, prRight: +pr.right.toFixed(1), nxRight: +nx.right.toFixed(1), whoR: +who.right.toFixed(1) }; });
          return { cls: list.className, vw, listSW: list.scrollWidth, listCW: list.clientWidth, cards,
                   docSW: document.documentElement.scrollWidth,
                   bad: [...document.querySelectorAll('#app *')].filter(el => { const r = el.getBoundingClientRect(); if (!r.width || !r.height) return false; if (getComputedStyle(el).position === 'fixed') return false; if (el.closest('.tabbar,.sheet-wrap,.app__scroll,.date-row,.chips,.hscroll,.fixed-layer,#heroTrack')) return false; return r.right > vw + 0.5 || r.left < -0.5; }).slice(0, 6).map(e => String(e.className).slice(0, 30)) };
        }""")
        ok = (f['cls'] == 'two-col' and f['listSW'] == f['listCW'] and f['docSW'] <= f['vw'] and not f['bad']
              and len(f['cards']) == 4 and all(c['right'] <= f['vw'] - 19 and c['sw'] <= c['cw'] and c['prRight'] <= c['right'] and c['nxRight'] <= c['right'] and c['whoR'] <= c['right'] for c in f['cards'])
              and f['cards'][0]['x'] < f['cards'][1]['x'] and f['cards'][0]['w'] >= 150 if W == 390 else f['cards'][0]['w'] >= 140)
        chk(f'#2 찾기 2열 {W}px: 두 열 모두 뷰포트 안 · 카드/가격/안내 글자 잘림 0 · 가로 넘침 0', ok, f)
        if W == 390:
            await p.locator('.hero-carousel').count()
            await p.locator('#teacherList').scroll_into_view_if_needed(); await p.wait_for_timeout(200)
            await p.evaluate("() => { const sc = document.getElementById('scroll'); sc.scrollTop = document.getElementById('teacherList').offsetTop - 16; }")
            await p.wait_for_timeout(300)
            await snap(p, 'v169_find_grid2.png')
        await ctx.close()

    # ---------- D. 히어로 이미지 로딩 실패 폴백(검은 히어로 0) ----------
    ctx = await browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
    p = await ctx.new_page()
    await p.route(API + '/**', lambda r: r.abort())
    await p.route('**/assets/hero-home.jpg', lambda r: r.abort())
    await p.route('**/assets/promo-*.jpg', lambda r: r.abort())
    await p.goto(BASE + 'index.html?intro=0&gate=0', wait_until='domcontentloaded'); await p.wait_for_timeout(1500)
    fb = await p.evaluate("""() => { const c = document.querySelector('.hero-card'); const cs = getComputedStyle(c); return { cls: c.className, bg: cs.backgroundImage, bgc: cs.backgroundColor, imgVis: getComputedStyle(c.querySelector('img')).visibility }; }""")
    chk('#3 사진 로딩 실패 시 검은 히어로 0 — is-noimg · 브랜드 파랑 그라데이션 폴백',
        'is-noimg' in fb['cls'] and 'rgb(46, 123, 240)' in fb['bg'] and fb['imgVis'] == 'hidden', fb)
    await ctx.close()

    # ---------- E. ops.html 정산 명세서 390 ----------
    ctx = await browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
    await ctx.add_init_script('window.__TT_DEVTOOLS__ = true;')
    p = await ctx.new_page()
    p.on('pageerror', lambda e: report['page_errors'].append('ops:' + str(e)))
    await p.route(API + '/**', lambda r: r.abort())
    await p.goto(BASE + 'ops.html?test=1#screen=partner', wait_until='domcontentloaded'); await p.wait_for_timeout(1400)
    await p.evaluate("() => window.__ttokttokSetRole('therapist', 'tp-settle')"); await p.wait_for_timeout(800)
    s = await p.evaluate("""() => { const scr = document.getElementById('screen-tp-settle'); const sum = scr.querySelector('.sum95'); const vw = innerWidth; const r = sum.getBoundingClientRect();
      const cards = [...sum.querySelectorAll('.sum95-c')].map(c => { const q = c.getBoundingClientRect(); return { txt: c.innerText.replace(/\\n/g, '|'), x: +q.x.toFixed(1), w: +q.width.toFixed(1), right: +q.right.toFixed(1), sw: c.scrollWidth, cw: c.clientWidth }; });
      const notes = [...scr.querySelectorAll('.settle-note')].map(n => { const q = n.getBoundingClientRect(); return { txt: n.innerText.replace(/\\n/g, '⏎'), disp: getComputedStyle(n).display, h: +q.height.toFixed(1), w: +q.width.toFixed(1), right: +q.right.toFixed(1), lines: Math.round(q.height / parseFloat(getComputedStyle(n).lineHeight || 18)) }; });
      return { vw, sum: { x: +r.x.toFixed(1), w: +r.width.toFixed(1), right: +r.right.toFixed(1), sw: sum.scrollWidth, cw: sum.clientWidth, disp: getComputedStyle(sum).display, cols: getComputedStyle(sum).gridTemplateColumns }, cards, notes, docSW: document.documentElement.scrollWidth }; }""")
    chk('#6 정산 명세서 390: 지급완료/지급예정 2열 grid · 두 카드 모두 뷰포트 안(우측 잘림 0 · scrollWidth=clientWidth)',
        s['sum']['disp'] == 'grid' and len(s['sum']['cols'].split()) == 2 and s['sum']['sw'] == s['sum']['cw'] and s['docSW'] <= s['vw']
        and all(c['right'] <= s['vw'] - 15 and c['sw'] <= c['cw'] for c in s['cards'][:2]) and abs(s['cards'][0]['w'] - s['cards'][1]['w']) <= 1,
        (s['sum'], s['cards']))
    note = s['notes'][-1] if s['notes'] else {}
    chk('#6 정산 명세서 3.3% 안내: flex 3단 벌어짐 → 한 문단 block 자연 줄바꿈(2줄)',
        note.get('disp') == 'block' and '3.3%는 사업소득 원천징수 참고 계산이에요. 실제 공제 여부·금액은 세무 확인이 필요합니다.' in note.get('txt', '')
        and note.get('lines', 9) <= 3 and note.get('right', 999) <= s['vw'] - 15, note)
    await p.evaluate("() => { document.querySelectorAll('.tabbar, .tabback100').forEach(t => { t.style.display = 'none'; }); [...document.querySelectorAll('body *')].filter(el => { const cs = getComputedStyle(el); const r = el.getBoundingClientRect(); return cs.position === 'fixed' && r.bottom >= innerHeight - 5 && r.height < 180; }).forEach(el => { el.style.visibility = 'hidden'; }); }")
    await p.wait_for_timeout(200)
    path = os.path.join(SHOTS, 'v169_tp_settlement.png')
    await p.locator('#tpsSummary').screenshot(path=path)
    report['shots'].append(path)
    await ctx.close()

    # ---------- F. demo.html 고객 정합 ----------
    ctx = await browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
    p = await ctx.new_page()
    p.on('pageerror', lambda e: report['page_errors'].append('demo:' + str(e)))
    await p.route(API + '/**', lambda r: r.abort())
    await p.goto(BASE + 'demo.html', wait_until='domcontentloaded'); await p.wait_for_timeout(2200)
    home = await p.evaluate("document.body.innerText")
    chk('#4 demo 고객 홈: 프로필 심사 중 · 상담만 · 40분 무료 평가 · 비의료 고지 · 예전 시드 0',
        all(k in home for k in ['프로필 심사 중 · 상담 가능', '상담 신청하기', '첫 방문 40분 무료 평가 · 방문 재활 60분 90,000원',
                                '똑똑쌤은 의료기관이 아니며', '지금은 상담 신청만 받고 있어요'])
        and all(k not in home for k in ['박서준', '8회권', '서울 강남구', '인증 선생님', '방문 재활 예약하기']), home[:300].replace('\n', ' | '))
    await p.evaluate("() => { const b = document.querySelector('[data-tab=\"teachers\"]'); if (b) b.click(); }"); await p.wait_for_timeout(1100)
    tl = await p.evaluate("document.querySelector('.screen.is-active').textContent")
    chk('#4 demo 선생님: 4명 모두 프로필 심사 중 · 상담 문의 가능 · 서류·경력 검증 중 · 보험 가입 준비 중 · 가짜 후기/별점 0',
        '4명의 선생님' in tl and tl.count('프로필 심사 중 · 상담 문의 가능') >= 4 and '서류·경력 검증 중 · 보험 가입 준비 중' in tl
        and all(k in tl for k in ['파트너 선생님 A', '파트너 선생님 B', '파트너 선생님 C', '파트너 선생님 D', '90,000원'])
        and all(k not in tl for k in ['박서준', '후기 128', '4.9', '바로 예약']), tl[:260].replace('\n', ' | '))
    await p.evaluate("() => { const b = document.querySelector('[data-tab=\"home\"]'); if (b) b.click(); }"); await p.wait_for_timeout(700)
    await p.evaluate("() => { const el = document.querySelector('#homeSimple81 [data-open-rules]'); if (el) el.click(); }"); await p.wait_for_timeout(600)
    rules = await p.evaluate("document.body.innerText")
    chk('#4 demo 요금 규칙: 40분 무료 평가 · 24시간 전 100% 환불 · 1회 90,000 / 10회 900,000 · 4/8/12회권 0',
        '40분 1회' in rules and '100% 환불' in rules and '90,000' in rules and '900,000' in rules
        and all(k not in rules for k in ['4회권', '8회권', '12회권'])
        and '방문 24시간 전 100% 환불' in open(os.path.join(ROOT, 'demo.html'), encoding='utf-8').read(), rules[:200].replace('\n', ' | '))
    await ctx.close()


async def main():
    static_checks()
    os.makedirs(SHOTS, exist_ok=True)
    for f in os.listdir(SHOTS):
        if f.startswith('v169_') and f.endswith('.png'):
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
    with open(os.path.join(QA, '_v3_verify_report_v169.json'), 'w', encoding='utf-8') as fh:
        json.dump(report, fh, ensure_ascii=False, indent=1)
    return 0 if ok == total else 1


if __name__ == '__main__':
    sys.exit(asyncio.run(main()))
