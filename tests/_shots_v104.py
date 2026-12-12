#!/usr/bin/env python3
"""v104 실화면 캡처 — 고객 홈 · 선생님 환자 허브 · 관리자 5탭 (390px)."""
import os, sys
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.abspath(os.path.join(ROOT, '..', '..', 'downloads', 'ttokttok-v104'))
os.makedirs(OUT, exist_ok=True)


def shot(pg, name, full=False):
    pg.screenshot(path=os.path.join(OUT, name), full_page=full)


def main():
    errs = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={'width': 390, 'height': 844}, device_scale_factor=2)
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
        pg.goto('file://' + os.path.join(ROOT, 'index.html'))
        pg.wait_for_timeout(1000)

        # 고객
        pg.evaluate("""() => { const b = document.querySelector('[data-login="customer"]'); if (b) b.click(); }""")
        pg.wait_for_timeout(1200)
        shot(pg, '01-customer-home-390.png')

        # 선생님 — 환자 탭(목록 → 상세)
        pg.evaluate("""() => { const p = document.querySelector('#rolePill'); if (p) p.click(); }""")
        pg.wait_for_timeout(300)
        pg.evaluate("""() => { const b = document.querySelector('#roleSheet [data-role-switch="therapist"]'); if (b) b.click(); }""")
        pg.wait_for_timeout(1000)
        pg.evaluate("""() => { const b = document.querySelector('.tabbar[data-mode="therapist"] [data-tab="tp-journal"]'); if (b) b.click(); }""")
        pg.wait_for_timeout(700)
        shot(pg, '02-teacher-patients-390.png')
        pg.evaluate("""() => { const b = document.querySelector('#tpPatList103 [data-pat103]'); if (b) b.click(); }""")
        pg.wait_for_timeout(700)
        shot(pg, '03-teacher-patient-detail-390.png')

        # 관리자 5탭
        pg.evaluate("""() => { const p = document.querySelector('#rolePill'); if (p) p.click(); }""")
        pg.wait_for_timeout(300)
        pg.evaluate("""() => { const b = document.querySelector('#roleSheet [data-role-switch="admin"]'); if (b) b.click(); }""")
        pg.wait_for_timeout(1200)
        for key, name in [('today', '04-admin-today-390.png'), ('sched', '05-admin-assign-390.png'),
                          ('cs', '06-admin-cs-390.png'), ('settle', '07-admin-settle-390.png'),
                          ('tools', '08-admin-more-390.png')]:
            pg.evaluate("""(k) => { const b = document.querySelector('#adminSeg88 [data-s88="admin:' + k + '"]'); if (b) b.click(); }""", key)
            pg.wait_for_timeout(500)
            shot(pg, name)
        # 상세 1장 + 문자 알림
        pg.evaluate("""() => { window.__ttokttokAdm104Api.open('verify'); }""")
        pg.wait_for_timeout(600)
        shot(pg, '09-admin-detail-verify-390.png')
        pg.evaluate("""() => { window.__ttokttokAdm104Api.close(); const b = document.querySelector('#adminSeg88 [data-s88="admin:tools"]'); if (b) b.click(); }""")
        pg.wait_for_timeout(500)
        pg.evaluate("""() => { window.__ttokttokAdm104Api.open('talk-alert'); }""")
        pg.wait_for_timeout(600)
        shot(pg, '10-admin-sms-390.png')

        # 1280 — 2열
        pg.set_viewport_size({'width': 1280, 'height': 900})
        pg.evaluate("""() => { window.__ttokttokAdm104Api.close(); const b = document.querySelector('#adminSeg88 [data-s88="admin:today"]'); if (b) b.click(); }""")
        pg.wait_for_timeout(600)
        shot(pg, '11-admin-today-1280.png')
        pg.evaluate("""() => { const b = document.querySelector('#adminSeg88 [data-s88="admin:settle"]'); if (b) b.click(); }""")
        pg.wait_for_timeout(500)
        pg.evaluate("""() => { window.__ttokttokAdm104Api.open('metrics'); }""")
        pg.wait_for_timeout(600)
        shot(pg, '12-admin-detail-metrics-1280.png')

        b.close()
    print('errors:', errs[:5])
    print('saved to', OUT)
    print(sorted(os.listdir(OUT)))
    return 1 if errs else 0


if __name__ == '__main__':
    sys.exit(main())
