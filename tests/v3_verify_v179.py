#!/usr/bin/env python3
"""똑똑쌤 v179 — ops '가입하기'로 연 시작하기 시트(#gateSheet) Esc 차단 (뮤즈 id:483).

재현 경로: ops.html → 둘러보기(#entryGate 닫힘) → 가입하기([data-guest-signup]) → #gateSheet("똑똑쌤 시작하기") 열림
          → Esc 2회 → 시트 유지(게이트가 닫혀 있어도) · 닫기 버튼은 정상 닫힘 · 일반 시트 Esc 닫힘 유지.

검증 범위
  · static: v179 가드 마커(ops/demo) · v178 가드 유지 · index 무변경(v177) · Escape 5곳 중 closeGate 0 · keydown 13곳
  · 390 ops(게스트 둘러보기):
      - 게이트 → 둘러보기 → 게이트 닫힘·guest·guestBar 노출(튜토리얼은 Esc로 닫힘)
      - 가입하기 → #gateSheet 열림 → Esc 2회 → 시트 유지·게이트는 닫힌 채 유지
      - 닫기 버튼(#gateSheetCloseText) → 시트 닫힘·게스트 둘러보기 유지
      - 다시 가입하기 → Esc → 유지 → 닫기 → 닫힘(반복 확인)
      - 게이트 닫힌 상태 일반 시트(#guideSheet) Esc → 시트만 닫힘
      - 게이트 열린 상태 회귀: 로그인(#gateSignupLink) → #gateSheet → Esc 2회 → 유지
  · 390 demo.html: 시작하기 시트 Esc 유지 · 390 index.html: 게이트/인증 시트 Esc 유지 회귀
캡처 → /workspace/downloads/v179-shot/
"""
import asyncio, json, os, re, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QA = os.path.dirname(os.path.abspath(__file__))
SHOTS = os.environ.get('V179_SHOTS', '/workspace/downloads/v179-shot')
PORT = 8849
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

    chk('v179 [1] ops/demo 가드 마커 — #gateSheet 무조건 차단(v179) + 기존 v178 가드 유지',
        "/* v179 — '똑똑쌤 시작하기' 시트(#gateSheet)는 #entryGate.is-open 여부와 무관하게" in otpl
        and "if (id === '#gateSheet') { e.preventDefault(); e.stopPropagation(); return; }" in otpl
        and "if (escBlockedByGate178() && escGateOwnedSheet178(id)) { e.preventDefault(); e.stopPropagation(); return; }" in otpl
        and "if (eg176 && eg176.classList.contains('is-open')) { e.preventDefault(); e.stopPropagation(); }" in otpl
        and "if (id === '#gateSheet') { e.preventDefault(); e.stopPropagation(); return; }" in ops
        and "if (id === '#gateSheet') { e.preventDefault(); e.stopPropagation(); return; }" in demo)

    chk('v179 [2] index 무변경 — 환자 앱은 v177 그대로(이번 핫픽스는 ops 전용) · v176 게이트 Esc 가드 유지',
        '<meta name="app-version" content="v177">' in idx and "version: 'v177'," in idx
        and 'content="v177"' in tpl and "version: 'v177'," in app
        and 'if (gate && !gate.hidden) { e.preventDefault(); e.stopPropagation(); }' in app
        and 'v179' not in idx and 'escGateOwnedSheet178' not in idx)

    esc_sites = [m.start() for m in re.finditer(r"['\"]Escape['\"]", otpl)]
    close_gate_hits = []
    for p in esc_sites:
        seg = otpl[max(0, p - 400):p + 700]
        if 'closeGate' in seg:
            close_gate_hits.append((p, seg[:80]))
    chk('v179 [3] ops Escape 핸들러 5곳 전수 — closeGate 를 부르는 Escape 핸들러 0',
        len(esc_sites) == 5 and len(close_gate_hits) == 0,
        {'escape_sites': len(esc_sites), 'close_gate_hits': close_gate_hits})
    kd = len(re.findall(r"addEventListener\(\s*['\"]keydown", otpl))
    chk('v179 [4] ops keydown 리스너 13곳 그대로(추가·중복 없음)', kd == 13, {'keydown_listeners': kd})

    # 핸들러 순서: v179 #gateSheet 차단 → v178 가드 → closeDialogById
    p1 = otpl.find("if (id === '#gateSheet') { e.preventDefault(); e.stopPropagation(); return; }")
    p2 = otpl.find("if (escBlockedByGate178() && escGateOwnedSheet178(id)) { e.preventDefault(); e.stopPropagation(); return; }")
    p3 = otpl.find('closeDialogById(id);\n    e.preventDefault();', p1)
    chk('v179 [5] 메인 Escape 핸들러 순서 — v179 #gateSheet 차단 → v178 가드 → closeDialogById',
        p1 > 0 and p2 > p1 and p3 > p2, {'p179': p1, 'p178': p2, 'close': p3})


# ---------------------------------------------------------------- runtime
JS_STATE = """() => {
  const vis = (id) => { const e = document.getElementById(id); if (!e) return null;
    const r = e.getBoundingClientRect(); const cs = getComputedStyle(e);
    return { open: e.classList.contains('is-open'), vis: cs.display !== 'none' && cs.visibility !== 'hidden' && Number(cs.opacity) > 0 && r.width > 0 && r.height > 0 }; };
  return { gate: vis('entryGate'), gateSheet: vis('gateSheet'), regionSheet: vis('regionSheet'), faqSheet: vis('faqSheet'),
    guideSheet: vis('guideSheet'), confirmSheet: vis('confirmSheet'), authSheet: vis('authSheet'), tutorial: vis('tutorial'),
    guestBar: vis('guestBar'),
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

    # ① 게이트 → 둘러보기
    s0 = await page.evaluate(JS_STATE)
    ok_click = await click(page, '#entryGate [data-login="demo"]')
    await page.wait_for_timeout(900)
    # 튜토리얼이 뜨면 Esc 로 닫는다(튜토리얼 캡처 핸들러가 먼저 처리)
    t1 = await page.evaluate(JS_STATE)
    tut_was = bool(t1['tutorial'] and t1['tutorial']['open'])
    if tut_was:
        await esc(page)
        await page.wait_for_timeout(300)
    s1 = await page.evaluate(JS_STATE)
    chk('v179⑥ ops 게이트 → 둘러보기 — #entryGate 닫힘·guest·guestBar 노출(튜토리얼은 따로 닫힘)',
        s0['gate']['open'] and ok_click and s1['role'] == 'guest'
        and (not s1['gate']['open']) and s1['guestBar'] and s1['guestBar']['vis']
        and (not s1['tutorial']['open']),
        {'role1': s1['role'], 'gate1': s1['gate'], 'guestBar': s1['guestBar'], 'tut': tut_was})
    await snap(page, 'v179_ops_guest_home.png')

    # ② 가입하기 → #gateSheet 열림 → Esc 2회 → 유지 (뮤즈 id:483 핵심)
    ok2 = await click(page, '[data-guest-signup]')
    await page.wait_for_timeout(600)
    g0 = await page.evaluate(JS_STATE)
    title0 = await page.evaluate("() => (document.getElementById('gateSheetTitle') || {}).innerText || ''")
    await snap(page, 'v179_ops_guest_signup_sheet_open.png')
    await esc(page); g1 = await page.evaluate(JS_STATE)
    await esc(page); g2 = await page.evaluate(JS_STATE)
    await snap(page, 'v179_ops_guest_signup_sheet_after_esc.png')
    chk('v179⑦ ops 둘러보기 후 "가입하기"로 연 "똑똑쌤 시작하기" 시트(#gateSheet) — Esc 2회에도 시트 유지·게이트 닫힘 유지',
        ok2 and title0.strip() == '똑똑쌤 시작하기'
        and g0['gateSheet']['open'] and g0['top'] == '#gateSheet' and (not g0['gate']['open'])
        and g1['gateSheet']['open'] and g1['gateSheet']['vis'] and g2['gateSheet']['open'] and g2['gateSheet']['vis']
        and g2['top'] == '#gateSheet' and (not g2['gate']['open']) and (not g2['bodyGateOpen'])
        and g2['role'] == 'guest',
        {'title': title0, 'g0_top': g0['top'], 'g1': g1['gateSheet'], 'g2': g2['gateSheet'], 'gate2': g2['gate'], 'role2': g2['role']})

    # ③ 닫기 버튼(×/닫기) → 시트만 닫힘, 게스트 둘러보기 유지
    await click(page, '#gateSheetCloseText')
    await page.wait_for_timeout(500)
    g3 = await page.evaluate(JS_STATE)
    chk('v179⑧ 시작하기 시트 닫기 버튼 — 시트 닫힘·게이트는 닫힌 채(guest 둘러보기 유지)',
        (not g3['gateSheet']['open']) and (not g3['gate']['open']) and g3['role'] == 'guest' and g3['guestBar'] and g3['guestBar']['vis'],
        {'gateSheet': g3['gateSheet'], 'gate': g3['gate'], 'role': g3['role']})
    await snap(page, 'v179_ops_after_close_guest_home.png')

    # ④ 반복: 다시 가입하기 → Esc 1회 → 유지 → 뒤로가기 버튼(suBack)으로 닫힘
    await click(page, '[data-guest-signup]'); await page.wait_for_timeout(550)
    h0 = await page.evaluate(JS_STATE)
    await esc(page); h1 = await page.evaluate(JS_STATE)
    await click(page, '#suBack'); await page.wait_for_timeout(450)
    h2 = await page.evaluate(JS_STATE)
    chk('v179⑨ 다시 가입하기 → Esc 유지 → 뒤로 가기 버튼(#suBack)으로 정상 닫힘',
        h0['gateSheet']['open'] and h1['gateSheet']['open'] and h1['gateSheet']['vis']
        and (not h2['gateSheet']['open']) and (not h2['gate']['open']),
        {'h0': h0['gateSheet'], 'h1': h1['gateSheet'], 'h2': h2['gateSheet'], 'gate2': h2['gate']})

    # ⑤ 게이트 닫힌 상태 일반 시트는 Esc 로 닫힘(그대로)
    await page.evaluate("() => window.__ttokttokSheets.open('#guideSheet')")
    await page.wait_for_timeout(450)
    n0 = await page.evaluate(JS_STATE)
    await esc(page); n1 = await page.evaluate(JS_STATE)
    chk('v179⑩ 게이트 닫힌 상태 일반 시트(#guideSheet) — Esc로 시트만 닫히고 게스트 상태 유지',
        n0['guideSheet']['open'] and n0['top'] == '#guideSheet' and (not n1['guideSheet']['open'])
        and (not n1['gate']['open']) and n1['role'] == 'guest',
        {'n0': n0['guideSheet'], 'n1': n1['guideSheet'], 'gate1': n1['gate']})

    chk('v179⑥~⑩ ops 게스트 흐름 에러 0', len(errs) == 0, errs[:3])
    await ctx.close()

    # ⑥ 게이트 열린 상태 회귀(v178 동작 유지)
    ctx, page, errs = await mk(browser, 'ops.html')
    await page.goto(BASE + 'ops.html?intro=0', wait_until='domcontentloaded')
    await page.wait_for_timeout(1700)
    await esc(page); await esc(page)
    k0 = await page.evaluate(JS_STATE)
    await click(page, '#gateSignupLink'); await page.wait_for_timeout(550)
    k1 = await page.evaluate(JS_STATE)
    await esc(page); k2 = await page.evaluate(JS_STATE)
    await esc(page); k3 = await page.evaluate(JS_STATE)
    chk('v179⑪ 회귀: 게이트만 열림 Esc 2회 유지 · 로그인(#gateSignupLink) → #gateSheet Esc 2회 유지·게이트 유지',
        k0['gate']['open'] and k0['gate']['vis'] and k1['gateSheet']['open'] and k1['top'] == '#gateSheet'
        and k2['gateSheet']['open'] and k3['gateSheet']['open'] and k3['gateSheet']['vis']
        and k3['gate']['open'] and k3['gate']['vis'] and k3['bodyGateOpen'],
        {'k0': k0['gate'], 'k1': k1['gateSheet'], 'k2': k2['gateSheet'], 'k3': k3['gateSheet'], 'gate3': k3['gate']})
    await click(page, '#gateSheetCloseText'); await page.wait_for_timeout(450)
    k4 = await page.evaluate(JS_STATE)
    chk('v179⑫ 회귀: 게이트 연 상태에서도 닫기 버튼으로 시트만 닫힘·게이트 유지',
        (not k4['gateSheet']['open']) and k4['gate']['open'] and k4['gate']['vis'], {'gateSheet': k4['gateSheet'], 'gate': k4['gate']})
    chk('v179⑪~⑫ ops 게이트 흐름 에러 0', len(errs) == 0, errs[:3])
    await ctx.close()


async def rt_demo(browser):
    ctx, page, errs = await mk(browser, 'demo.html', devtools=True)
    await page.goto(BASE + 'demo.html?intro=0', wait_until='domcontentloaded')
    await page.wait_for_timeout(1700)
    d0 = await page.evaluate(JS_STATE)
    if d0['gate'] and d0['gate']['open']:
        await click(page, '[data-login="demo"]'); await page.wait_for_timeout(900)
        t = await page.evaluate(JS_STATE)
        if t['tutorial'] and t['tutorial']['open']:
            await esc(page); await page.wait_for_timeout(300)
        await click(page, '[data-guest-signup]'); await page.wait_for_timeout(550)
        x0 = await page.evaluate(JS_STATE)
        await esc(page); x1 = await page.evaluate(JS_STATE)
        chk('v179⑬ demo.html — 둘러보기 후 가입하기 시트 Esc 유지',
            x0['gateSheet']['open'] and x1['gateSheet']['open'] and (not x1['gate']['open']),
            {'x0': x0['gateSheet'], 'x1': x1['gateSheet'], 'gate': x1['gate']})
    elif d0['guestBar'] and d0['guestBar']['vis']:
        await click(page, '[data-guest-signup]'); await page.wait_for_timeout(550)
        x0 = await page.evaluate(JS_STATE)
        await esc(page); x1 = await page.evaluate(JS_STATE)
        chk('v179⑬ demo.html — 게스트 가입하기 시트 Esc 유지',
            x0['gateSheet']['open'] and x1['gateSheet']['open'], {'x0': x0['gateSheet'], 'x1': x1['gateSheet']})
    else:
        chk('v179⑬ demo.html — v179 가드 스크립트 로드(게이트·게스트바 비노출 진입)',
            "if (id === '#gateSheet') { e.preventDefault(); e.stopPropagation(); return; }" in read('demo.html'),
            {'gate': d0['gate'], 'guestBar': d0['guestBar']})
    chk('v179⑬ demo 흐름 에러 0', len(errs) == 0, errs[:3])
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
    chk('v179⑭ index 회귀 — 게이트 Esc 유지 · 시작하기(인증) 시트 Esc 유지(메인 v176 그대로)',
        i0['gate'] is not None and i0['gate']['vis'] and i1['gate']['vis']
        and a0['authSheet']['open'] and a1['authSheet']['open'] and a1['gate']['vis'],
        {'i0': i0['gate'], 'i1': i1['gate'], 'auth0': a0['authSheet'], 'auth1': a1['authSheet']})
    chk('v179⑭ index 흐름 에러 0', len(errs) == 0, errs[:3])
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
            print('== ops 게스트 둘러보기 → 가입하기 Esc', flush=True); await rt_ops(browser)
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
    with open(os.path.join(QA, '_v3_verify_report_v179.json'), 'w', encoding='utf-8') as f:
        json.dump({'checks': report['checks'], 'ok': ok, 'total': n, 'shots': report['shots']}, f, ensure_ascii=False, indent=1)
    sys.exit(0 if not failed else 1)


if __name__ == '__main__':
    asyncio.run(main())
