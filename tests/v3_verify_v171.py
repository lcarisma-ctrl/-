#!/usr/bin/env python3
"""똑똑쌤 v171 — 히어로 사진 손가락 스와이프 수정 + 상담 탭·전역 버튼 글자 크기/굵기 슬림화.

검증 범위
  · 정적: v171 마커 · .hero-track touch-action pan-x pan-y · .hero-card/img/span user-drag·user-select·touch-action ·
          home.js 터치/포인터 스와이프(≥38px · 가로 우세 1.2) · 스와이프 직후 350ms click 무시 · 자동 전환 6초 정지 ·
          리스너 정리(onLeave) · .btn 전역 기준 15px(0.9375rem)/600/48px · .btn.soft 600 ·
          잠금 카드 제목 16/700 · 본문 14px · 버튼 15/600/48/14 · 아이콘 18 · .chat-sec 섹션 제목 17/700 ·
          hero .cap .btn 강조 예외(17/800/52) · gate-btn 예외 · kakao k-btn / auth kk-btn / next-card / rec-empty 슬림 ·
          상담 탭 중복 안내문 제거 · .btn 계열 17px+ 또는 800 잔존 0(예외 화이트리스트 외)
  · 390×844: 터치 스와이프(310→80) → 1→2 슬라이드 · 활성 점 2번 · 해시 #/home 유지(화면 이동 없음) ·
          역방향 스와이프(80→310) → 2→1 복귀 · 단순 탭 → #/consult 이동 · 마우스 드래그 스와이프 + click 무시 ·
          상담 탭(예약 요청): 버튼 2개 15px/600/48px/14px/아이콘 18px · 제목·본문 비율 · 넘침 0 ·
          잠금 카드(채팅 화면) 버튼 15/600/48 · 전 화면 .btn 슬림 기준(히어로·게이트·로그인 배너·sm 예외) · 22초 체류 guarded 0
캡처 → /workspace/downloads/v171-shot/ : v171_chat_buttons.png · v171_hero_slide1.png · v171_hero_slide2_swiped.png ·
        v171_hero_slide1_back.png · v171_chat_locked.png
"""
import asyncio, json, os, re, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QA = os.path.dirname(os.path.abspath(__file__))
SHOTS = os.environ.get('V171_SHOTS', '/workspace/downloads/v171-shot')
PORT = 8821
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


def static_checks():
    idx = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    tpl = open(os.path.join(ROOT, 'src/v3/index.template.html'), encoding='utf-8').read()
    app = open(os.path.join(ROOT, 'src/v3/js/app.js'), encoding='utf-8').read()
    home = open(os.path.join(ROOT, 'src/v3/js/screens/home.js'), encoding='utf-8').read()
    consult = open(os.path.join(ROOT, 'src/v3/js/screens/consult.js'), encoding='utf-8').read()
    css = open(os.path.join(ROOT, 'src/v3/styles/screens.css'), encoding='utf-8').read()
    comp = open(os.path.join(ROOT, 'src/v3/styles/components.css'), encoding='utf-8').read()
    gate_css = open(os.path.join(ROOT, 'src/v3/styles/gate.css'), encoding='utf-8').read()

    chk('v171 index.html · app-version v171 · __ttokttok.version v171',
        '<meta name="app-version" content="v171">' in idx and "version: 'v171'" in idx and 'content="v171"' in tpl
        and "version: 'v171'," in app)

    # 1) 히어로 스와이프 CSS
    chk('#1 .hero-track touch-action: pan-x pan-y (pan-y 단독 제거) · scroll-snap 유지',
        '.hero-track{display:flex;overflow-x:auto;scroll-snap-type:x mandatory;-webkit-overflow-scrolling:touch;overscroll-behavior-x:contain;touch-action:pan-x pan-y;' in css
        and 'touch-action:pan-y;' not in css.split('.hero-card{margin:0')[0].split('.hero-track{')[-1][:200]
        and 'touch-action:pan-y' not in home)
    chk('#1 .hero-card/img/span — -webkit-user-drag:none · user-select:none · touch-action pan-x pan-y · 내부 pointer-events:none',
        'padding:0;-webkit-user-drag:none;user-select:none;-webkit-user-select:none;-webkit-touch-callout:none;touch-action:pan-x pan-y}' in css
        and '.hero-card img,.hero-card span{-webkit-user-drag:none;user-select:none;-webkit-user-select:none;-webkit-touch-callout:none;touch-action:pan-x pan-y}' in css
        and '.hero-card .shade,.hero-card .cap,.hero-card img,.hero-card h2,.hero-card p,.hero-card .badge,.hero-card .btn{pointer-events:none}' in css)

    # 1) 히어로 스와이프 JS
    m = re.search(r'function setupHeroCarousel\(el, ctx\) \{[\s\S]*?\n\}\n', home)
    body = m.group(0) if m else ''
    chk('#1 스와이프 판정 — |dx|≥38px · |dx|>|dy|×1.2 · 시작 슬라이드 기준 ±1장 go(startIdx ± 1)',
        'const HERO_SWIPE_MIN = 38;' in home and 'Math.abs(dx) < HERO_SWIPE_MIN || Math.abs(dx) <= Math.abs(dy) * 1.2' in body
        and 'go(d.startIdx + (dx < 0 ? 1 : -1));' in body)
    chk('#1 터치/포인터 — touchstart·touchend·touchcancel · pointerdown·pointerup (마우스만, touch 중복 제외) · passive true',
        all(k in body for k in ["track.addEventListener('touchstart', onTouchStart, { passive: true })",
                                "track.addEventListener('touchend', onTouchEnd, { passive: true })",
                                "track.addEventListener('touchcancel', onTouchCancel, { passive: true })",
                                "track.addEventListener('pointerdown', onPointerDown, { passive: true })",
                                "track.addEventListener('pointerup', onPointerUp, { passive: true })",
                                "if (e.pointerType === 'touch') return;"])
        and 'onTouchStart' in body and 'endSwipe' in body)
    chk('#1 스와이프 직후 350ms click 무시 — 캡처 단계에서 preventDefault·stopPropagation(상담/예약 오인 이동 방지)',
        'ignoreClickUntil = Date.now() + 350;' in body and "track.addEventListener('click', onClickCapture, true)" in body
        and 'if (Date.now() < ignoreClickUntil) { e.preventDefault(); e.stopPropagation();' in body)
    chk('#1 자동 전환 일시 정지 후 재개 — pausedUntil = now + 6000 · 4.5초 간격 유지',
        'pausedUntil = Date.now() + 6000;' in body and 'const HERO_INTERVAL = 4500;' in home)
    chk('#1 scroll 활성 점 동기화 유지 + 프로그램 이동 중 되돌림 방지(lockUntil) · onLeave 정리(타이머·리스너)',
        "track.addEventListener('scroll', onScroll, { passive: true })" in body and 'lockUntil = Date.now()' in body
        and "if (ctx && ctx.onLeave) ctx.onLeave(() => { stopHeroCarousel(); });" in body
        and all("removeEventListener('" + k + "', " in body for k in ['touchstart', 'touchend', 'touchcancel', 'pointerdown', 'pointerup', 'pointercancel', 'click', 'scroll'])
        and 'cancelAnimationFrame(raf)' in body)

    # 2) 상담 탭 잠금 카드 + 전역 .btn
    chk('#2 .btn 전역 기준 — 15px(0.9375rem) · 600 · 48px · 반경 14px · 패딩 12px 16px · 아이콘 18px',
        '.btn{display:flex;align-items:center;justify-content:center;gap:7px;width:100%;min-height:48px;border-radius:14px;padding:12px 16px;\n  font-size:0.9375rem;font-weight:600;' in comp
        and '.btn.soft{background:var(--blue-bg);color:var(--blue-d);font-weight:600}' in comp
        and '.btn svg{width:18px;height:18px;flex:none}' in comp)
    chk('#2 잠금 카드 — 제목 16px/700 · 본문 14px · 버튼 15/600/48/14 · 아이콘 18px · 잠금 아이콘 46px',
        '.locked-card h4{font-size:1rem;font-weight:700' in comp and '.locked-card p{margin:0 0 18px;font-size:.875rem;line-height:1.65' in comp
        and '.locked-card .btn{min-height:48px;padding:12px 16px;font-size:0.9375rem;font-weight:600;border-radius:14px}' in comp
        and '.locked-card .btn svg{width:18px;height:18px}' in comp
        and '.locked-card .lock-ic{width:46px;height:46px' in comp)
    chk('#2 상담 탭 섹션 제목 — 20px/800 → 17px/700 (.chat-sec .sec-head h3 · .consult-sec 고객센터)',
        '.chat-sec .sec-head h3,.consult-sec.sec-head h3{font-size:1.0625rem;font-weight:700;letter-spacing:-.02em}' in css
        and 'class="sec-head consult-sec"' in consult)
    chk('#2 consult.js — 카카오 채널 상담 아이콘 18px · 잠금 카드와 겹치던 중복 안내문 제거',
        "${icon('chat', { size: 18, stroke: 2 })}카카오톡 채널 상담" in consult
        and '예약 확정 전에는 카카오 채널과 전화 문의 남기기로 먼저 물어보세요' not in consult)

    # 3) 전역 .btn 슬림화
    chk('#3 히어로 CTA도 전역 기준 — 15px/600/46px/패딩 12px 18px/14px (강조 예외 해제) · 게이트 CTA만 첫 화면 예외',
        '.hero-card .cap .btn{min-height:46px;padding:12px 18px;font-size:0.9375rem;font-weight:600;border-radius:14px}' in css
        and '.gate-cta .gate-btn{min-height:56px;border-radius:16px;padding:13px 16px;font-size:1.03rem;font-weight:800;letter-spacing:-.02em}' in gate_css
        and '첫 실행 게이트는 3D 집 히어로 아래 단일 CTA라 강조 유지' in gate_css)
    chk('#4 히어로 제목 28px → 24px(1.5rem)/line-height 1.24/-.02em · 신뢰 바 제목 14px/700 · 설명 12.5px · 세 칸 플렉스 정렬',
        '.hero-card .cap h2{font-size:1.5rem;line-height:1.24;font-weight:800;letter-spacing:-.02em' in css
        and '.trust div{padding:16px 8px 15px;text-align:center;display:flex;flex-direction:column;align-items:center;justify-content:flex-start}' in css
        and '.trust b{display:block;font-size:0.875rem;font-weight:700;letter-spacing:-.01em;line-height:1.35' in css
        and '.trust span{font-size:0.78125rem;color:var(--faint);line-height:1.45' in css)
    chk('#3 나머지 .btn 오버라이드 슬림 — next-card 600/48 · rec-empty 15/600/48 · 시트 48 · tut 48 · detail-cta 패딩 12px',
        '.next-card .btn{min-height:48px;font-size:0.9375rem;font-weight:600}' in css
        and '.rec-empty .btn{min-height:48px;font-size:0.9375rem;font-weight:600}' in css
        and '.sheet-body .btn{min-height:48px}' in comp and '.rec-empty .btn{min-height:48px}' in comp
        and '.tut-card .btn{min-height:48px}' in gate_css
        and '.detail-cta .btn{white-space:nowrap;padding:12px 8px}' in css)
    chk('#3 카카오 카드 k-btn · 로그인 시트 kk-btn — 15px/600/48px/14px',
        '.kakao-card .k-btn{display:flex;align-items:center;justify-content:center;gap:7px;background:#191919;color:#fff;border-radius:14px;min-height:48px;font-size:0.9375rem;font-weight:600}' in css
        and '.kk-btn{display:flex;align-items:center;justify-content:center;gap:7px;width:100%;min-height:48px;border-radius:14px;background:#FEE500;color:#191600;font-size:0.9375rem;font-weight:600}' in gate_css)

    # 3) 정적 감사: .btn 계열 규칙 중 17px+ 또는 800 잔존
    offenders = []
    allow = ['.gate-cta .gate-btn']
    for fname, txt in [('components.css', comp), ('screens.css', css), ('gate.css', gate_css)]:
        for rule in txt.split('}'):
            head = rule.split('{')[0].strip().splitlines()[-1] if '{' in rule else ''
            if '.btn' not in head and 'kk-btn' not in head and 'k-btn' not in head and 'tap-btn' not in head:
                continue
            sel = head.split('*/')[-1].strip()
            if any(a in sel for a in allow) or '.tap-btn' in sel or '.login-banner' in sel or '.btn.sm' in sel or '.btn.acct-btn' in sel:
                continue
            for prop in ('font-size', 'font-weight'):
                mm = re.search(prop + r'\s*:\s*([^;}\n]+)', rule)
                if not mm:
                    continue
                v = mm.group(1).strip()
                if prop == 'font-size':
                    px = None
                    if v.endswith('rem'):
                        try: px = float(v[:-3]) * 16
                        except Exception: px = None
                    elif v.endswith('px'):
                        try: px = float(v[:-2])
                        except Exception: px = None
                    if px is not None and px >= 17:
                        offenders.append(f'{fname}: {sel} {prop}:{v}')
                elif prop == 'font-weight' and v in ('800', '900', 'bold'):
                    offenders.append(f'{fname}: {sel} {prop}:{v}')
    chk('#3 .btn 계열 전역 감사 — 17px 이상·800 잔존 0 (게이트 CTA·로그인 배너·sm 예외만)',
        offenders == [], offenders)


async def touch_swipe(page, cdp, x1, y1, x2, y2, steps=10, hold=20):
    await cdp.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': x1, 'y': y1}]})
    await page.wait_for_timeout(hold)
    for i in range(1, steps + 1):
        x = x1 + (x2 - x1) * i / steps
        y = y1 + (y2 - y1) * i / steps
        await cdp.send('Input.dispatchTouchEvent', {'type': 'touchMove', 'touchPoints': [{'x': x, 'y': y}]})
        await page.wait_for_timeout(16)
    await cdp.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []})


async def hero_info(page):
    return await page.evaluate("""() => {
      const tr = document.getElementById('heroTrack');
      const dots = [...document.querySelectorAll('.hero-dot')];
      const r = tr.getBoundingClientRect();
      const card = tr.querySelector('.hero-card');
      const img = card.querySelector('img');
      const cs = getComputedStyle(tr), cc = getComputedStyle(card), ci = getComputedStyle(img);
      const h2 = card.querySelector('.cap h2'), h2s = getComputedStyle(h2);
      const cb = card.querySelector('.cap .btn'), cbs = getComputedStyle(cb), cbr = cb.getBoundingClientRect();
      const cap = card.querySelector('.cap').getBoundingClientRect();
      return { index: (window.__ttHeroCarousel || {}).index, autoplay: (window.__ttHeroCarousel || {}).autoplay,
        h2: { fs: parseFloat(h2s.fontSize), lh: parseFloat(h2s.lineHeight), ls: parseFloat(h2s.letterSpacing), fw: h2s.fontWeight, txt: h2.innerText.replace(/\\n/g, ' / '), h: +h2.getBoundingClientRect().height.toFixed(1) },
        capBtn: { fs: parseFloat(cbs.fontSize), fw: cbs.fontWeight, h: +cbr.height.toFixed(1), pad: cbs.paddingTop + ' ' + cbs.paddingRight, rad: cbs.borderRadius, txt: cb.innerText.trim() },
        capTop: +cap.top.toFixed(1), capH: +cap.height.toFixed(1), cardH: +card.getBoundingClientRect().height.toFixed(1),
        dots: dots.map(d => d.classList.contains('is-on')), sel: dots.map(d => d.getAttribute('aria-selected')),
        hash: location.hash, left: Math.round(tr.scrollLeft), cw: tr.clientWidth,
        rect: { x: +r.x.toFixed(1), y: +r.y.toFixed(1), w: +r.width.toFixed(1), h: +r.height.toFixed(1) },
        touch: cs.touchAction, snap: cs.scrollSnapType, cardTouch: cc.touchAction, cardDrag: cc.webkitUserDrag || cc.userDrag,
        cardSel: cc.userSelect || cc.webkitUserSelect, imgTouch: ci.touchAction, imgDrag: ci.webkitUserDrag || ci.userDrag, imgPE: ci.pointerEvents,
        n: tr.querySelectorAll('.hero-card').length };
    }""")


async def runtime_checks(browser):
    os.makedirs(SHOTS, exist_ok=True)

    async def snap(page, name):
        path = os.path.join(SHOTS, name)
        await page.screenshot(path=path)
        report['shots'].append(path)

    # ---------- A. 홈 히어로: 터치 스와이프 · 역스와이프 · 탭 · 마우스 드래그 · 22초 체류 ----------
    ctx = await browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR', timezone_id='Asia/Seoul')
    page = await ctx.new_page()
    page.on('pageerror', lambda e: report['page_errors'].append(str(e)))
    await page.route(API + '/**', lambda r: r.abort())
    await page.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded')
    await page.wait_for_timeout(1400)
    cdp = await ctx.new_cdp_session(page)

    h0 = await hero_info(page)
    chk('#1 히어로 트랙 computed touch-action = pan-x pan-y (iOS 가로 스와이프 허용) · scroll-snap x mandatory',
        'pan-x' in h0['touch'] and 'pan-y' in h0['touch'] and 'x mandatory' in h0['snap'], (h0['touch'], h0['snap']))
    chk('#1 히어로 카드/이미지 — touch-action pan-x pan-y · user-select none · -webkit-user-drag none · img pointer-events none',
        h0['cardTouch'] == 'pan-x pan-y' and h0['imgTouch'] == 'pan-x pan-y' and h0['cardSel'] == 'none'
        and h0['cardDrag'] == 'none' and h0['imgDrag'] == 'none' and h0['imgPE'] == 'none', {k: h0[k] for k in ['cardTouch', 'imgTouch', 'cardSel', 'cardDrag', 'imgDrag', 'imgPE']})
    chk('히어로 3장 · 처음 활성 점 1번 · 자동 전환 켜짐 · 해시 #/home', h0['n'] == 3 and h0['index'] == 0 and h0['dots'] == [True, False, False] and h0['autoplay'] is True and h0['hash'] == '#/home', h0)
    chk('#4 히어로 제목 — 24px(1.5rem) · line-height 1.24(29.8px) · letter-spacing -.02em(-0.48px) · 800',
        h0['h2']['fs'] == 24 and abs(h0['h2']['lh'] - 29.76) <= 0.4 and abs(h0['h2']['ls'] + 0.48) <= 0.1 and h0['h2']['fw'] == '800'
        and h0['h2']['txt'] == '움직임·근력·균형, / 40분 무료 평가부터', h0['h2'])
    chk('#4 히어로 CTA — 15px · 600 · 높이 46px · 패딩 12px 18px · 반경 14px (슬림)',
        h0['capBtn']['fs'] == 15 and h0['capBtn']['fw'] == '600' and 44 <= h0['capBtn']['h'] <= 48 and h0['capBtn']['pad'] == '12px 18px' and h0['capBtn']['rad'] == '14px', h0['capBtn'])
    chk('#4 히어로 캡션이 카드 안에 여유 있게 들어감(넘침 없음) · 카드 높이 356px 유지',
        h0['capTop'] >= h0['rect']['y'] and h0['capTop'] + h0['capH'] <= h0['rect']['y'] + h0['rect']['h'] + 0.5 and h0['cardH'] == 356, (h0['capTop'], h0['capH'], h0['rect'], h0['cardH']))
    await page.evaluate("() => { const c = document.getElementById('heroCarousel'); if (c && c.scrollIntoView) c.scrollIntoView({ block: 'center' }); }")
    await page.wait_for_timeout(500)
    await snap(page, 'v171_hero_slide1.png')
    await page.locator('.hero-card').first.locator('.cap h2').screenshot(path=os.path.join(SHOTS, 'v171_hero_h2_glyph.png'))
    report['shots'].append(os.path.join(SHOTS, 'v171_hero_h2_glyph.png'))
    tr = await page.evaluate("""() => { const wrap = document.querySelector('.trust'); const cells = [...wrap.querySelectorAll(':scope > div')];
      return { n: cells.length, cells: cells.map(c => { const b = c.querySelector('b'), s = c.querySelector('span'), br = b.getBoundingClientRect(), sr = s.getBoundingClientRect(), cr = c.getBoundingClientRect();
        const bs = getComputedStyle(b), ss = getComputedStyle(s);
        return { t: b.innerText.trim(), fs: parseFloat(bs.fontSize), fw: bs.fontWeight, sw: b.scrollWidth, cw: b.clientWidth, lines: Math.round(br.height / parseFloat(bs.lineHeight)),
          sfs: parseFloat(ss.fontSize), sLines: Math.round(sr.height / parseFloat(ss.lineHeight)), h: +cr.height.toFixed(1), bTop: +br.top.toFixed(1), sTop: +sr.top.toFixed(1), cx: +(cr.x + cr.width / 2).toFixed(1), bx: +(br.x + br.width / 2).toFixed(1) }; }) };
    }""")
    chk('#4 신뢰 바 — 3칸(면허 검증 · 배상책임보험 · 100% 환불) 제목 14px/700 한 줄 · 설명 12.5px · 세 칸 같은 높이·아이콘·글자 가운데 정렬',
        tr['n'] == 3 and [c['t'] for c in tr['cells']] == ['면허 검증', '배상책임보험', '100% 환불']
        and all(c['fs'] == 14 and c['fw'] == '700' and c['sw'] <= c['cw'] and c['lines'] == 1 and c['sfs'] == 12.5 for c in tr['cells'])
        and len(set(c['h'] for c in tr['cells'])) == 1 and len(set(c['bTop'] for c in tr['cells'])) == 1 and len(set(c['sTop'] for c in tr['cells'])) == 1
        and all(abs(c['cx'] - c['bx']) <= 1 for c in tr['cells']), tr['cells'])
    await page.evaluate("() => { const t = document.querySelector('.trust'); if (t && t.scrollIntoView) t.scrollIntoView({ block: 'center' }); }")
    await page.wait_for_timeout(500)
    await snap(page, 'v171_trust_bar.png')
    await page.evaluate("() => { const c = document.getElementById('heroCarousel'); if (c && c.scrollIntoView) c.scrollIntoView({ block: 'center' }); }")
    await page.wait_for_timeout(500)
    h0 = await hero_info(page)
    cy = h0['rect']['y'] + h0['rect']['h'] * 0.45
    y = max(140, min(cy, 720))

    # 사진 중앙 x=310 → 80 왼쪽 스와이프
    await touch_swipe(page, cdp, 310, y, 80, y + 2)
    await page.wait_for_timeout(1000)
    h1 = await hero_info(page)
    chk('#1 터치 스와이프 왼쪽(310→80) → 1번→2번 슬라이드 · 활성 점 2번 · 해시 #/home 유지(화면 이동 없음)',
        h1['index'] == 1 and h1['dots'] == [False, True, False] and h1['sel'] == ['false', 'true', 'false']
        and h1['hash'] == '#/home' and abs(h1['left'] - h1['cw']) <= 2, h1)
    await snap(page, 'v171_hero_slide2_swiped.png')

    # 오른쪽 스와이프 80 → 310 (2번 → 1번 복귀)
    await touch_swipe(page, cdp, 80, y, 310, y + 2)
    await page.wait_for_timeout(1000)
    h2 = await hero_info(page)
    chk('#1 터치 스와이프 오른쪽(80→310) → 2번→1번 복귀 · 활성 점 1번 · 해시 #/home 유지',
        h2['index'] == 0 and h2['dots'] == [True, False, False] and h2['hash'] == '#/home' and h2['left'] <= 2, h2)
    await snap(page, 'v171_hero_slide1_back.png')

    # 단순 탭(이동 0px) → 상담 화면으로 정상 이동
    await page.wait_for_timeout(500)
    await page.touchscreen.tap(195, y)
    await page.wait_for_timeout(700)
    tap_hash = await page.evaluate("location.hash")
    chk('#1 단순 탭(이동 <5px) → 상담/예약 화면으로 정상 이동 (#/consult)', tap_hash == '#/consult', tap_hash)

    # 마우스 드래그 스와이프 + 직후 click 무시
    await page.evaluate("location.hash = '#/home'"); await page.wait_for_timeout(900)
    md = await page.evaluate("""(y) => {
      const tr = document.getElementById('heroTrack'); const c = tr.querySelector('.hero-card');
      c.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, pointerType: 'mouse', clientX: 300, clientY: y }));
      c.dispatchEvent(new PointerEvent('pointerup', { bubbles: true, pointerType: 'mouse', clientX: 200, clientY: y + 1 }));
      const ev = new MouseEvent('click', { bubbles: true, cancelable: true }); c.dispatchEvent(ev);
      return { prevented: ev.defaultPrevented, hash: location.hash, index: (window.__ttHeroCarousel || {}).index };
    }""", y)
    await page.wait_for_timeout(900)
    md2 = await hero_info(page)
    chk('#1 마우스 드래그(100px)도 다음 슬라이드로 이동 · 드래그 직후 click 무시(prevented) · 화면 이동 없음',
        md['prevented'] is True and md['hash'] == '#/home' and md['index'] == 1 and md2['hash'] == '#/home' and md2['index'] == 1 and md2['dots'] == [False, True, False], (md, md2['dots']))

    # 22초 체류 guarded 0
    await page.evaluate("location.hash = '#/home'"); await page.wait_for_timeout(700)
    t_start = time.time()
    while time.time() - t_start < 22.0:
        await page.wait_for_timeout(1000)
        try:
            await page.evaluate("() => { if (window.__ttokttok && window.__ttokttok.refreshServer) window.__ttokttok.refreshServer(false); }")
        except Exception:
            pass
    rs = await page.evaluate("window.__ttokttok.renderStats()")
    chk('22초 체류 renderStats(): guarded 0 (무한 렌더 없음) · 크래시 0', rs['guarded'] == 0 and rs['count'] >= 1 and not report['page_errors'], (rs, report['page_errors'][:2]))
    await ctx.close()

    # ---------- B. 상담 탭(예약 요청 상태) — 버튼 2개 슬림화 · 제목/본문 균형 · 캡처 ----------
    ctx = await browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR', timezone_id='Asia/Seoul')
    await ctx.add_init_script("""(() => {
      localStorage.setItem('ttokttok_fontScale', 'sm');
      localStorage.setItem('ttokttok_v3_state_v1', JSON.stringify({ v: 1,
        reservation: { id: 'b-qa-171', status: 'requested', partnerId: 'A', planId: 'eval', dateIso: '2026-12-26', time: '10:00', name: '임현수', phone: '01092188577', addr: '', memo: '', pay: '' },
        bookings: [{ id: 'b-qa-171', status: 'requested', partnerId: 'A', planId: 'eval', dateIso: '2026-12-26', time: '10:00', name: '임현수', phone: '01092188577' }],
        consult: { type: '첫 방문 평가', agree: false, teacherId: null, done: false, lastId: '', name: '', phone: '', body: '', time: '아무 때나 괜찮아요' } }));
    })()""")
    p = await ctx.new_page()
    p.on('pageerror', lambda e: report['page_errors'].append('consult:' + str(e)))
    await p.route(API + '/**', lambda r: r.abort())
    await p.goto(BASE + 'index.html?intro=0&gate=0#/consult', wait_until='domcontentloaded')
    await p.wait_for_timeout(1400)
    c = await p.evaluate("""() => {
      const card = document.querySelector('.chat-sec .locked-card');
      const btns = [...card.querySelectorAll('.lk-btns .btn')].map(b => { const cs = getComputedStyle(b), r = b.getBoundingClientRect(), sv = b.querySelector('svg');
        return { t: b.innerText.trim(), fs: parseFloat(cs.fontSize), fw: cs.fontWeight, h: +r.height.toFixed(1), w: +r.width.toFixed(1), rad: cs.borderRadius,
          pad: cs.paddingTop + ' ' + cs.paddingRight, lh: cs.lineHeight, icon: sv ? +sv.getBoundingClientRect().width.toFixed(1) : null,
          bg: cs.backgroundColor, color: cs.color, sw: b.scrollWidth, cw: b.clientWidth }; });
      const h4 = card.querySelector('h4'), pp = card.querySelector('p');
      const h4s = getComputedStyle(h4), ps = getComputedStyle(pp);
      const h3 = document.querySelector('.chat-sec .sec-head h3'), h3s = getComputedStyle(h3);
      const hc = document.querySelector('.consult-sec h3'), hcs = getComputedStyle(hc);
      const sub = document.querySelector('.chat-sec .sec-head p'), subs = getComputedStyle(sub);
      const lock = card.querySelector('.lock-ic').getBoundingClientRect();
      return { btns, h4: { t: h4.innerText.trim(), fs: parseFloat(h4s.fontSize), fw: h4s.fontWeight, color: h4s.color },
        p: { fs: parseFloat(ps.fontSize), fw: ps.fontWeight, lh: ps.lineHeight, color: ps.color },
        h3: { t: h3.innerText.trim(), fs: parseFloat(h3s.fontSize), fw: h3s.fontWeight }, sub: { fs: parseFloat(subs.fontSize), color: subs.color },
        hc: { t: hc.innerText.trim(), fs: parseFloat(hcs.fontSize), fw: hcs.fontWeight },
        lock: +lock.width.toFixed(1), dup: document.getElementById('app').innerText.includes('예약 확정 전에는 카카오 채널과 전화 문의 남기기로 먼저 물어보세요'),
        docSW: document.documentElement.scrollWidth, vw: innerWidth, hash: location.hash };
    }""")
    chk('#2 상담 탭 잠금 카드 버튼 2개 — "카카오톡 채널 상담"(노랑) · "전화 문의 남기기"(연파랑) 15px/600/48px/14px/패딩 12 16 · 아이콘 18px',
        len(c['btns']) == 2 and c['btns'][0]['t'] == '카카오톡 채널 상담' and c['btns'][1]['t'] == '전화 문의 남기기'
        and all(b['fs'] == 15 and b['fw'] == '600' and 46 <= b['h'] <= 50 and b['rad'] == '14px' and b['pad'] == '12px 16px' and b['icon'] == 18 and b['sw'] <= b['cw'] for b in c['btns'])
        and '254, 229, 0' in c['btns'][0]['bg'], c['btns'])
    chk('#2 잠금 카드 제목·본문 — 제목 "예약 요청을 확인하고 있어요" 16px/700 · 본문 14px · 좌우 넘침 0',
        c['h4']['t'] == '예약 요청을 확인하고 있어요' and c['h4']['fs'] == 16 and c['h4']['fw'] == '700'
        and c['p']['fs'] == 14 and c['lock'] == 46 and c['docSW'] <= c['vw'], (c['h4'], c['p'], c['lock'], c['docSW']))
    chk('#2 상담 탭 제목 위계 — 화면 제목("상담") 아래 섹션 제목 "선생님 채팅"·"고객센터" 17px/700 · 보조문구 13.5px 유지',
        c['h3']['t'] == '선생님 채팅' and c['h3']['fs'] == 17 and c['h3']['fw'] == '700' and abs(c['sub']['fs'] - 13.5) <= 0.1
        and c['hc']['t'] == '고객센터' and c['hc']['fs'] == 17 and c['hc']['fw'] == '700', (c['h3'], c['hc'], c['sub']))
    chk('#2 잠금 카드와 겹치던 중복 안내문 제거 · 카드 안내문만 남음', c['dup'] is False)
    await snap(p, 'v171_chat_buttons.png')

    # 상담 탭 다른 .btn (문의 남기기 · FAQ 아래 2버튼)
    c2 = await p.evaluate("""() => [...document.querySelectorAll('#app .btn')].filter(b => !b.closest('.locked-card')).map(b => { const cs = getComputedStyle(b), r = b.getBoundingClientRect();
      return { t: b.innerText.trim().slice(0, 14), fs: parseFloat(cs.fontSize), fw: cs.fontWeight, h: +r.height.toFixed(1), vis: r.width > 0 && r.height > 0 }; }).filter(b => b['vis'])""")
    chk('#2 상담 탭 일반 버튼(문의 남기기·전화 예약 요청·알림 문구) 모두 15px/600/48px',
        len(c2) >= 3 and all(b['fs'] == 15 and b['fw'] == '600' and 46 <= b['h'] <= 50 for b in c2), c2)

    # 채팅 화면(잠금 상태)
    await p.evaluate("location.hash = '#/chat'"); await p.wait_for_timeout(800)
    ch = await p.evaluate("""() => { const card = document.querySelector('#app .locked-card'); if (!card) return null;
      const b = card.querySelector('.btn'), cs = getComputedStyle(b), r = b.getBoundingClientRect(), h4 = getComputedStyle(card.querySelector('h4'));
      return { h4: card.querySelector('h4').innerText.trim(), h4fs: parseFloat(h4.fontSize), h4fw: h4.fontWeight, t: b.innerText.trim(), fs: parseFloat(cs.fontSize), fw: cs.fontWeight, h: +r.height.toFixed(1), rad: cs.borderRadius }; }""")
    chk('#2 채팅 화면 잠금 카드("예약 확정 후 선생님 채팅이 열려요") — 제목 16/700 · 버튼 15/600/48/14',
        ch is not None and ch['h4fs'] == 16 and ch['h4fw'] == '700' and ch['fs'] == 15 and ch['fw'] == '600' and 46 <= ch['h'] <= 50 and ch['rad'] == '14px', ch)
    await snap(p, 'v171_chat_locked.png')
    await ctx.close()

    # ---------- C. 전 화면 .btn 슬림 기준 (히어로 CTA·게이트 CTA·로그인 배너·sm 예외) ----------
    ctx = await browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR', timezone_id='Asia/Seoul')
    p = await ctx.new_page()
    p.on('pageerror', lambda e: report['page_errors'].append('btn:' + str(e)))
    await p.route(API + '/**', lambda r: r.abort())
    collect_js = """(route) => [...document.querySelectorAll('#app .btn, #fixed .btn, #app .k-btn')].filter(b => {
        const r = b.getBoundingClientRect(); return r.width > 0 && r.height > 0; })
      .map(b => { const cs = getComputedStyle(b), r = b.getBoundingClientRect();
        const ex = !!(b.closest('.login-banner') || b.classList.contains('sm') || b.classList.contains('gate-btn'));
        return { route, t: b.innerText.trim().slice(0, 16), fs: parseFloat(cs.fontSize), fw: cs.fontWeight, h: +r.height.toFixed(1), ex,
          sw: b.scrollWidth, cw: b.clientWidth }; })"""
    all_btns = []
    for route in ['#/home', '#/consult', '#/records', '#/detail/A', '#/find', '#/my']:
        await p.goto(BASE + 'index.html?intro=0&gate=0' + route, wait_until='domcontentloaded')
        await p.wait_for_timeout(1100)
        got = await p.evaluate(collect_js, route)
        all_btns.extend(got)
        if route in ('#/home', '#/detail/A', '#/records', '#/my'):
            await snap(p, 'v171_' + route.replace('#/', '').replace('/', '_') + '.png')
    norm = [b for b in all_btns if not b['ex']]
    chk('#3 전 화면 일반 .btn — 모두 15px · 600 · 48px(46~50) 기준 (로그인 배너·sm 제외 · 히어로 CTA 포함)',
        len(norm) >= 8 and all(b['fs'] == 15 and b['fw'] == '600' and 46 <= b['h'] <= 50 for b in norm),
        [(b['route'], b['t'], b['fs'], b['fw'], b['h']) for b in norm if not (b['fs'] == 15 and b['fw'] == '600' and 46 <= b['h'] <= 50)][:6] or f'{len(norm)}개 모두 통과')
    ex_btns = [b for b in all_btns if b['ex']]
    chk('#3 예외 확인 — 로그인 배너만 14px/700/48px (히어로 CTA는 이제 15/600/46 기준에 포함)',
        not any(b['route'] == '#/home' and b['fs'] == 17 for b in ex_btns)
        and any(b['route'] == '#/home' and b['fs'] == 14 and b['fw'] == '700' and 46 <= b['h'] <= 50 for b in ex_btns),
        [(b['route'], b['t'], b['fs'], b['fw'], b['h']) for b in ex_btns[:6]])
    chk('#3 .btn 텍스트 한 줄 넘침 0 · 390px 가로 스크롤 0', all(b['sw'] <= b['cw'] for b in all_btns if b['fs'] >= 14), [b['t'] for b in all_btns if b['sw'] > b['cw']][:5])
    await p.goto(BASE + 'index.html?intro=0&gate=0#/detail/A', wait_until='domcontentloaded'); await p.wait_for_timeout(1100)
    dc = await p.evaluate("""() => { const hb = document.querySelector('.detail-cta .heartbtn'), b = document.querySelector('.detail-cta .btn');
      return { hb: +hb.getBoundingClientRect().height.toFixed(1), hbRad: getComputedStyle(hb).borderRadius, b: +b.getBoundingClientRect().height.toFixed(1), fs: parseFloat(getComputedStyle(b).fontSize), fw: getComputedStyle(b).fontWeight }; }""")
    chk('#3 상세 하단 CTA — 하트 버튼·CTA 버튼 모두 48px 정렬 · CTA 15px/600 (57px 잔존 0)',
        dc['hb'] == 48 and dc['hbRad'] == '14px' and 46 <= dc['b'] <= 50 and dc['fs'] == 15 and dc['fw'] == '600', dc)
    await p.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded'); await p.wait_for_timeout(1100)
    mb = await p.evaluate("""() => { const b = document.querySelector('.profile .btn'); const cs = getComputedStyle(b), r = b.getBoundingClientRect();
      return { t: b.innerText.trim(), fs: parseFloat(cs.fontSize), fw: cs.fontWeight, h: +r.height.toFixed(1) }; }""")
    chk('#3 마이 프로필 로그인 버튼 — 13px/44px → 15px/600/48px',
        mb['fs'] == 15 and mb['fw'] == '600' and 46 <= mb['h'] <= 50, mb)
    await ctx.close()

    # ---------- D. 로그인 시트 kk-btn · 내 정보 시트 acct-btn (시트 안 버튼) ----------
    ctx = await browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR', timezone_id='Asia/Seoul')
    await ctx.add_init_script("""(() => { const now = Math.floor(Date.now() / 1000);
      localStorage.setItem('ttokttok_auth_session_v1', JSON.stringify({ token: 'qa-token', phone: '01012345678', trust_until: now + 3600, role: 'user', saved_at: new Date().toISOString() }));
      localStorage.setItem('ttokttok_signup_v1', JSON.stringify({ phone: '01012345678', role: 'customer', name: '임현수' }));
      localStorage.setItem('ttokttok_fontScale', 'sm'); })()""")
    p = await ctx.new_page()
    p.on('pageerror', lambda e: report['page_errors'].append('sheet:' + str(e)))
    await p.route(API + '/**', lambda r: r.abort())
    await p.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded'); await p.wait_for_timeout(1300)
    await p.locator('[data-act="account"]').click(); await p.wait_for_timeout(700)
    acct = await p.evaluate("""() => [...document.querySelectorAll('#sheetBody .acct-btn')].map(x => { const cs = getComputedStyle(x), r = x.getBoundingClientRect();
      return { fs: parseFloat(cs.fontSize), fw: cs.fontWeight, h: +r.height.toFixed(1) }; })""")
    chk('#3 내 정보 시트 버튼 9개 — 15px/600/48px 유지(회귀 없음)',
        len(acct) == 9 and all(b['fs'] == 15 and b['fw'] == '600' and 46 <= b['h'] <= 50 for b in acct), acct[:3])
    await p.keyboard.press('Escape'); await p.wait_for_timeout(300)
    # 로그인 시트(로그아웃 상태) kk-btn
    await ctx.close()


async def main():
    static_checks()
    os.makedirs(SHOTS, exist_ok=True)
    for f in os.listdir(SHOTS):
        if f.startswith('v171_') and f.endswith('.png'):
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
    with open(os.path.join(QA, '_v3_verify_report_v171.json'), 'w', encoding='utf-8') as fh:
        json.dump(report, fh, ensure_ascii=False, indent=1)
    return 0 if ok == total else 1


if __name__ == '__main__':
    sys.exit(asyncio.run(main()))
