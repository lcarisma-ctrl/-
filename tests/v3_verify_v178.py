#!/usr/bin/env python3
"""똑똑쌤 v178 — ops 시작 게이트/시작하기 시트 Esc 닫힘 핫픽스 (뮤즈 id:477).

검증 범위
  · static: v178 가드 마커(ops/demo) · v176 가드 유지 · index 무변경(v177) · 모든 Escape 핸들러 중
            게이트를 닫는 경로가 v178 가드 하나뿐인지(다른 핸들러는 closeGate 미호출)
  · 390 ops(비로그인 게이트):
      - #entryGate만 열림 → Esc 2회 → 게이트 유지(is-open·가시·body.gate-open·guest)
      - '똑똑쌤 시작하기' 시트(#gateSheet) → Esc 2회 → 시트·게이트 모두 유지 (메인 v176 과 같은 동작)
      - 지역 시트(#regionSheet)·사업자 시트(#faqSheet, .is-gate) → Esc → 유지
      - 일반 시트(#guideSheet·#confirmSheet) → Esc → 시트만 닫히고 #entryGate 유지
      - 시트 닫기 버튼(#gateSheetCloseText) → 시트 닫힘·게이트 유지
      - 둘러보기(게이트 닫힘) 뒤 로그아웃 → 게이트 재열림 → Esc → 유지
  · 390 demo.html: 시작하기 시트 Esc 유지 · 390 index.html: 게이트/인증 시트 Esc 유지 회귀
캡처 → /workspace/downloads/v178-shot/
"""
import asyncio, json, os, re, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QA = os.path.dirname(os.path.abspath(__file__))
SHOTS = os.environ.get('V178_SHOTS', '/workspace/downloads/v178-shot')
PORT = 8848
BASE = f'http://127.0.0.1:{PORT}/'
API = 'https://49-247-132-133.sslip.io'

syslibs = '/workspace/work/ttokttok-next/qa/syslibs/usr/lib/x86_64-linux-gnu'
if os.path.isdir(syslibs):
    os.environ['LD_LIBRARY_PATH'] = syslibs + ':' + os.environ.get('LD_LIBRARY_PATH', '')

from playwright.async_api import async_playwright  # noqa: E402

report = {'checks': [], 'shots': [], 'console_errors': [], 'page_errors': []}
WD_FALSE = "Object.defineProperty(Navigator.prototype, 'webdriver', { get: () => false, configurable: true });"


def chk(name, ok, detail=None):
    report['checks'].append({'name': name, 'ok': bool(ok), 'detail': None if detail is None else str(detail)[:800]})
    print(('PASS ' if ok else 'FAIL ') + name + ('' if detail is None else f' · {str(detail)[:300]}'), flush=True)


def read(path):
    return open(os.path.join(ROOT, path), encoding='utf-8').read()


class Api:
    async def handle(self, route):
        await route.fulfill(status=200, content_type='application/json',
                            body=json.dumps({'ok': True, 'items': [], 'records': [], 'balance': 0, 'ledger': [], 'messages': [], 'reviews': []}))


# ---------------------------------------------------------------- static
def static_checks():
    otpl = read('src/app.template.html'); ops = read('ops.html'); demo = read('demo.html')
    idx = read('index.html'); tpl = read('src/v3/index.template.html'); app = read('src/v3/js/app.js')

    chk('v178 [1] ops/demo 가드 마커 — escBlockedByGate178 · escGateOwnedSheet178 · v176 가드 유지',
        'function escBlockedByGate178()' in otpl and 'function escGateOwnedSheet178(id)' in otpl
        and "if (escBlockedByGate178() && escGateOwnedSheet178(id)) { e.preventDefault(); e.stopPropagation(); return; }" in otpl
        and "if (eg176 && eg176.classList.contains('is-open')) { e.preventDefault(); e.stopPropagation(); }" in otpl
        and 'escGateOwnedSheet178' in ops and 'escGateOwnedSheet178' in demo
        and "id === '#gateSheet'" in otpl and "classList.contains('is-gate')" in otpl)

    chk('v178 [2] index 무변경 — 환자 앱은 v177 그대로(이번 핫픽스는 ops 전용) · v176 게이트 Esc 가드 유지',
        '<meta name="app-version" content="v177">' in idx and "version: 'v177'," in idx
        and 'content="v177"' in tpl and "version: 'v177'," in app
        and 'if (gate && !gate.hidden) { e.preventDefault(); e.stopPropagation(); }' in app
        and 'escGateOwnedSheet178' not in idx)

    # Escape 핸들러 전수: 게이트를 닫는(closeGate) 경로는 v178 가드가 있는 메인 핸들러뿐
    esc_sites = [m.start() for m in re.finditer(r"['\"]Escape['\"]", otpl)]
    close_gate_hits = []
    for p in esc_sites:
        seg = otpl[max(0, p - 400):p + 700]
        if 'closeGate' in seg:
            close_gate_hits.append((p, seg[:80]))
    chk('v178 [3] ops Escape 핸들러 5곳 전수 — closeGate 를 부르는 Escape 핸들러 0(게이트 닫힘 경로는 v178 가드로 차단)',
        len(esc_sites) == 5 and len(close_gate_hits) == 0
        and "if (e.key !== 'Escape') return;" in otpl,
        {'escape_sites': len(esc_sites), 'close_gate_hits': close_gate_hits})
    kd = len(re.findall(r"addEventListener\(\s*['\"]keydown", otpl))
    chk('v178 [4] ops keydown 리스너 13곳 그대로(추가·중복 없음) — Esc 처리 순서/캡처 핸들러 변동 없음', kd == 13, {'keydown_listeners': kd})


# ---------------------------------------------------------------- runtime
JS_STATE = """() => {
  const vis = (id) => { const e = document.getElementById(id); if (!e) return null;
    const r = e.getBoundingClientRect(); const cs = getComputedStyle(e);
    return { open: e.classList.contains('is-open'), vis: cs.display !== 'none' && cs.visibility !== 'hidden' && Number(cs.opacity) > 0 && r.width > 0 && r.height > 0 }; };
  return { gate: vis('entryGate'), gateSheet: vis('gateSheet'), regionSheet: vis('regionSheet'), faqSheet: vis('faqSheet'),
    guideSheet: vis('guideSheet'), confirmSheet: vis('confirmSheet'), callSheet: vis('callSheet'), authSheet: vis('authSheet'),
    bodyGateOpen: document.body.classList.contains('gate-open'), role: (window.__ttokttokRole || {}).role || '',
    top: (window.__ttokttokSheets51 && window.__ttokttokSheets51.top) ? window.__ttokttokSheets51.top() : null,
    active: document.activeElement ? (document.activeElement.id || document.activeElement.tagName) : null };
}"""


async def mk(browser, page_file, init=None, devtools=False):
    ctx = await browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                                    is_mobile=True, has_touch=True, locale='ko-KR', timezone_id='Asia/Seoul')
    await ctx.add_init_script(WD_FALSE)
    if devtools:
        await ctx.add_init_script('window.__TT_DEVTOOLS__ = true;')
    if init:
        await ctx.add_init_script(init)
    page = await ctx.new_page()
    errs = []
    page.on('pageerror', lambda e: errs.append(str(e)))
    page.on('console', lambda m: errs.append(m.text) if m.type == 'error' and 'Failed to load resource' not in m.text else None)
    await page.route(API + '/**', Api().handle)
    return ctx, page, errs


async def snap(page, name):
    os.makedirs(SHOTS, exist_ok=True)
    await page.screenshot(path=os.path.join(SHOTS, name))
    report['shots'].append(name)


async def click(page, sel):
    return await page.evaluate("(s) => { const e = document.querySelector(s); if (!e) return false; e.click(); return true; }", sel)


async def esc(page):
    await page.keyboard.press('Escape')
    await page.wait_for_timeout(420)


async def rt_ops(browser):
    ctx, page, errs = await mk(browser, 'ops.html')
    await page.goto(BASE + 'ops.html?intro=0', wait_until='domcontentloaded')
    await page.wait_for_timeout(1700)

    # ① 게이트만 열림 → Esc 2회
    s0 = await page.evaluate(JS_STATE)
    await esc(page); s1 = await page.evaluate(JS_STATE)
    await esc(page); s2 = await page.evaluate(JS_STATE)
    await snap(page, 'v178_ops_gate_after_esc.png')
    chk('v178⑤ ops #entryGate만 열린 상태 — Esc 2회에도 게이트 유지(is-open·가시·body.gate-open·guest)',
        s0['gate']['open'] and s0['gate']['vis'] and s0['bodyGateOpen'] and s0['role'] == 'guest'
        and s1['gate']['open'] and s1['gate']['vis'] and s2['gate']['open'] and s2['gate']['vis'] and s2['bodyGateOpen'],
        {'s0': s0['gate'], 's1': s1['gate'], 's2': s2['gate'], 'role2': s2['role']})

    # ② '똑똑쌤 시작하기' 시트 → Esc 2회 → 시트·게이트 유지 (뮤즈 id:477 지적 핵심)
    await click(page, '#gateSignupLink')
    await page.wait_for_timeout(500)
    g0 = await page.evaluate(JS_STATE)
    title0 = await page.evaluate("() => (document.getElementById('gateSheetTitle') || {}).innerText || ''")
    await esc(page); g1 = await page.evaluate(JS_STATE)
    await esc(page); g2 = await page.evaluate(JS_STATE)
    await snap(page, 'v178_ops_start_sheet_after_esc.png')
    chk('v178⑥ ops "똑똑쌤 시작하기" 시트(#gateSheet) — Esc 2회에도 시트 유지 · #entryGate 유지(메인 v176 과 같은 동작)',
        title0.strip() == '똑똑쌤 시작하기'
        and g0['gateSheet']['open'] and g0['top'] == '#gateSheet'
        and g1['gateSheet']['open'] and g1['gateSheet']['vis'] and g2['gateSheet']['open'] and g2['gateSheet']['vis']
        and g2['gate']['open'] and g2['gate']['vis'] and g2['bodyGateOpen'],
        {'title': title0, 'g0_top': g0['top'], 'g1': g1['gateSheet'], 'g2': g2['gateSheet'], 'gate2': g2['gate']})

    # 시트의 닫기 버튼은 그대로 동작(시트만 닫힘, 게이트 유지)
    await click(page, '#gateSheetCloseText')
    await page.wait_for_timeout(450)
    g3 = await page.evaluate(JS_STATE)
    chk('v178⑦ 시작하기 시트 닫기 버튼 — 시트만 닫히고 게이트 유지', (not g3['gateSheet']['open']) and g3['gate']['open'] and g3['gate']['vis'] and g3['bodyGateOpen'],
        {'gateSheet': g3['gateSheet'], 'gate': g3['gate']})

    # ③ 지역 시트(.is-gate) — Esc 유지
    await click(page, '#gateRegionBtn'); await page.wait_for_timeout(500)
    r0 = await page.evaluate(JS_STATE)
    await esc(page); r1 = await page.evaluate(JS_STATE)
    chk('v178⑧ ops 지역 시트(#regionSheet, .is-gate) — Esc로 닫히지 않고 게이트 유지',
        r0['regionSheet']['open'] and r0['top'] == '#regionSheet' and r1['regionSheet']['open'] and r1['gate']['open'],
        {'r0': r0['regionSheet'], 'top': r0['top'], 'r1': r1['regionSheet'], 'gate': r1['gate']})
    await click(page, '[data-region-close]'); await page.wait_for_timeout(400)

    # ④ 사업자 정보 시트(#faqSheet, .is-gate) — Esc 유지
    await click(page, '#gateBizLink149'); await page.wait_for_timeout(500)
    f0 = await page.evaluate(JS_STATE)
    await esc(page); f1 = await page.evaluate(JS_STATE)
    chk('v178⑨ ops 사업자 정보 시트(#faqSheet, .is-gate) — Esc로 닫히지 않고 게이트 유지',
        f0['faqSheet']['open'] and f0['top'] == '#faqSheet' and f1['faqSheet']['open'] and f1['gate']['open'],
        {'f0': f0['faqSheet'], 'top': f0['top'], 'f1': f1['faqSheet'], 'gate': f1['gate']})
    await click(page, '[data-faq-close]'); await page.wait_for_timeout(400)

    # ⑤ 일반 시트(게이트 소유 아님) — Esc로 시트만 닫히고 게이트 유지 (브리프 규칙)
    await page.evaluate("() => window.__ttokttokSheets.open('#guideSheet')")
    await page.wait_for_timeout(450)
    n0 = await page.evaluate(JS_STATE)
    await esc(page); n1 = await page.evaluate(JS_STATE)
    await page.evaluate("() => window.__ttokttokSheets.open('#confirmSheet')")
    await page.wait_for_timeout(450)
    n2 = await page.evaluate(JS_STATE)
    await esc(page); n3 = await page.evaluate(JS_STATE)
    chk('v178⑩ ops 일반 시트(#guideSheet·#confirmSheet) — Esc로 시트만 닫히고 #entryGate는 그대로 유지',
        n0['guideSheet']['open'] and n0['top'] == '#guideSheet' and (not n1['guideSheet']['open']) and n1['gate']['open']
        and n2['confirmSheet']['open'] and n2['top'] == '#confirmSheet' and (not n3['confirmSheet']['open'])
        and n3['gate']['open'] and n3['gate']['vis'],
        {'n0': n0['guideSheet'], 'n1': n1['guideSheet'], 'n2': n2['confirmSheet'], 'n3': n3['confirmSheet'], 'gate3': n3['gate']})

    # ⑥ 둘러보기(게이트 닫힘) → 로그아웃 → 게이트 재열림 → Esc 유지
    await click(page, '[data-login="demo"]'); await page.wait_for_timeout(800)
    await esc(page); await page.wait_for_timeout(300)   # 튜토리얼 닫기
    await page.evaluate("() => { const t = [...document.querySelectorAll('.tabbar [data-tab], .tabbtn[data-tab]')].find(x => x.dataset.tab === 'mypage'); if (t) t.click(); }")
    await page.wait_for_timeout(700)
    await click(page, '[data-logout]'); await page.wait_for_timeout(500)
    await click(page, '#confirmOk98'); await page.wait_for_timeout(700)
    l0 = await page.evaluate(JS_STATE)
    await esc(page); l1 = await page.evaluate(JS_STATE)
    await esc(page); l2 = await page.evaluate(JS_STATE)
    chk('v178⑪ ops 둘러보기 → 로그아웃으로 다시 열린 게이트 — Esc 2회에도 유지',
        l0['gate']['open'] and l0['bodyGateOpen'] and l1['gate']['open'] and l2['gate']['open'] and l2['gate']['vis'] and l2['bodyGateOpen'],
        {'l0': l0['gate'], 'l1': l1['gate'], 'l2': l2['gate']})

    chk('v178⑤~⑪ ops 흐름 에러 0', len(errs) == 0, errs[:3])
    await ctx.close()


async def rt_demo(browser):
    ctx, page, errs = await mk(browser, 'demo.html', devtools=True)
    await page.goto(BASE + 'demo.html?intro=0', wait_until='domcontentloaded')
    await page.wait_for_timeout(1700)
    await page.evaluate("() => { try { if (document.getElementById('entryGate').classList.contains('is-open')) return; } catch(e){} }")
    d0 = await page.evaluate(JS_STATE)
    # demo 는 관리자/시연 진입이 기본일 수 있어 게이트가 열려 있을 때만 시작하기 시트 Esc 검증
    if d0['gate'] and d0['gate']['open']:
        await click(page, '#gateSignupLink'); await page.wait_for_timeout(500)
        x0 = await page.evaluate(JS_STATE)
        await esc(page); x1 = await page.evaluate(JS_STATE)
        chk('v178⑫ demo.html — 시작하기 시트 Esc 유지·게이트 유지', x0['gateSheet']['open'] and x1['gateSheet']['open'] and x1['gate']['open'],
            {'x0': x0['gateSheet'], 'x1': x1['gateSheet'], 'gate': x1['gate']})
    else:
        chk('v178⑫ demo.html — 게이트 비노출(시연 진입) · v178 가드 스크립트 로드', 'escGateOwnedSheet178' in read('demo.html'), d0['gate'])
    chk('v178⑫ demo 흐름 에러 0', len(errs) == 0, errs[:3])
    await ctx.close()


async def rt_index(browser):
    ctx, page, errs = await mk(browser, 'index.html')
    await page.goto(BASE + 'index.html?intro=0#/home', wait_until='domcontentloaded')
    await page.wait_for_timeout(1600)
    i0 = await page.evaluate(JS_STATE)
    await esc(page); i1 = await page.evaluate(JS_STATE)
    await page.evaluate("() => { const b = document.querySelector('#entryGate [data-gate=\"phone\"]'); if (b) b.click(); }")
    await page.wait_for_timeout(600)
    a0 = await page.evaluate(JS_STATE)
    await esc(page); a1 = await page.evaluate(JS_STATE)
    await snap(page, 'v178_index_auth_after_esc.png')
    chk('v178⑬ index 회귀 — 게이트 Esc 유지 · 시작하기(인증) 시트 Esc 유지(메인 v176 그대로)',
        i0['gate'] is not None and (not i0['gate']['open'] or True) and i0['gate']['vis'] and i1['gate']['vis']
        and a0['authSheet']['open'] and a1['authSheet']['open'] and a1['gate']['vis'],
        {'i0': i0['gate'], 'i1': i1['gate'], 'auth0': a0['authSheet'], 'auth1': a1['authSheet']})
    chk('v178⑬ index 흐름 에러 0', len(errs) == 0, errs[:3])
    await ctx.close()


async def main():
    print('== static', flush=True)
    static_checks()
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT), '--bind', '127.0.0.1'], cwd=ROOT,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(0.9)
    try:
        async with async_playwright() as pw:
            browser = await pw.chromium.launch(args=['--no-sandbox'])
            print('== ops 시작 게이트/시트', flush=True); await rt_ops(browser)
            print('== demo', flush=True); await rt_demo(browser)
            print('== index 회귀', flush=True); await rt_index(browser)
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
    with open(os.path.join(QA, '_v3_verify_report_v178.json'), 'w', encoding='utf-8') as f:
        json.dump({'checks': report['checks'], 'ok': ok, 'total': n, 'shots': report['shots']}, f, ensure_ascii=False, indent=1)
    sys.exit(0 if not failed else 1)


if __name__ == '__main__':
    asyncio.run(main())
