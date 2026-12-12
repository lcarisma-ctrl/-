import os, sys
from playwright.sync_api import sync_playwright

LIVE = 'https://lcarisma-ctrl.github.io/-/?v=104'
OUT = os.path.abspath(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), '..', '..', 'downloads', 'ttokttok-v104'))
fails = []


def ok(name, cond, extra=''):
    print(('OK   ' if cond else 'FAIL ') + name + ((' · ' + str(extra)) if extra != '' else ''))
    if not cond:
        fails.append(name)


with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={'width': 390, 'height': 844}, device_scale_factor=2)
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.on('console', lambda m: errs.append('console:' + m.text) if m.type == 'error' else None)
    pg.goto(LIVE, wait_until='load')
    pg.wait_for_timeout(1500)
    ok('라이브 부팅·오류 0', len(errs) == 0, errs[:2])
    ok('meta v104', pg.evaluate("() => document.querySelector('meta[name=app-version]').content") == 'v104',
       pg.evaluate("() => document.querySelector('meta[name=app-version]').content"))
    ok('히어로 이미지 로드', pg.evaluate("() => { const i = document.querySelector('.d3-hero img'); return !!i && i.complete && i.naturalWidth > 0; }"))
    pg.evaluate("""() => { const b = document.querySelector('[data-login="customer"]'); if (b) b.click(); }""")
    pg.wait_for_timeout(1400)
    pg.screenshot(path=os.path.join(OUT, '13-live-customer-home-390.png'))

    pg.evaluate("""() => { const p = document.querySelector('#rolePill'); if (p) p.click(); }""")
    pg.wait_for_timeout(300)
    pg.evaluate("""() => { const b = document.querySelector('#roleSheet [data-role-switch="therapist"]'); if (b) b.click(); }""")
    pg.wait_for_timeout(1000)
    pg.evaluate("""() => { const b = document.querySelector('.tabbar[data-mode="therapist"] [data-tab="tp-journal"]'); if (b) b.click(); }""")
    pg.wait_for_timeout(700)
    ok('선생님 환자 탭', pg.evaluate("() => !!document.querySelector('#tpPatList103') || /환자/.test(document.getElementById('screen-tp-journal').textContent)"))
    pg.screenshot(path=os.path.join(OUT, '14-live-teacher-patients-390.png'))
    pg.evaluate("""() => { const b = document.querySelector('#tpPatRows103 [data-pat]'); if (b) b.click(); }""")
    pg.wait_for_timeout(600)
    pg.screenshot(path=os.path.join(OUT, '14b-live-teacher-patient-detail-390.png'))

    pg.evaluate("""() => { const p = document.querySelector('#rolePill'); if (p) p.click(); }""")
    pg.wait_for_timeout(300)
    pg.evaluate("""() => { const b = document.querySelector('#roleSheet [data-role-switch="admin"]'); if (b) b.click(); }""")
    pg.wait_for_timeout(1200)
    ok('관리자 5탭 표시', pg.evaluate("() => { const n = document.getElementById('adminSeg88'); return n && getComputedStyle(n).display !== 'none' && n.querySelectorAll('[data-s88]').length === 5; }"))
    ok('첫 화면 카드 3장', pg.evaluate("() => document.querySelectorAll('#a104First .a104-card').length") == 3)
    for key in ['today', 'sched', 'cs', 'settle', 'tools']:
        pg.evaluate("""(k) => { const b = document.querySelector('#adminSeg88 [data-s88="admin:' + k + '"]'); if (b) b.click(); }""", key)
        pg.wait_for_timeout(420)
        pg.screenshot(path=os.path.join(OUT, '15-live-admin-' + key + '-390.png'))
    ok('탭 전환 오류 0', len(errs) == 0, errs[:2])

    pg.evaluate("""() => { window.__ttokttokAdm104Api.open('talk-alert'); }""")
    pg.wait_for_timeout(600)
    ok('문자 알림 상세 · 시연/점검 모드', pg.evaluate("() => { const s = window.__ttokttokSms104; return !!s && s.mode() !== 'live'; }"),
       pg.evaluate("() => window.__ttokttokSms104 && window.__ttokttokSms104.mode()"))
    ok('문자 문구 9종 이상', pg.evaluate("() => document.querySelectorAll('#sms104Templates .admin-card').length") >= 9)

    calls = pg.evaluate("""async () => {
        let n = 0; const of = window.fetch;
        window.fetch = function () { n++; return Promise.resolve({ ok: true, json: () => Promise.resolve({ ok: true }) }); };
        window.__ttokttokSms104.event('book.confirmed', { to: '010-1234-5678', date: '12.20', time: '10:30', teacher: '이하늘' });
        window.fetch = of;
        return n;
    }""")
    ok('라이브에서도 시연 모드 = 전송 호출 0', calls == 0, calls)
    pg.screenshot(path=os.path.join(OUT, '16-live-admin-sms-390.png'))
    b.close()

print('\n실패 %d' % len(fails))
sys.exit(1 if fails else 0)
