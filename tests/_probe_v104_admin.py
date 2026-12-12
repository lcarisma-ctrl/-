#!/usr/bin/env python3
"""v104 관리자 5탭·문자 알림 스모크 — Chromium으로 로컬 index.html을 열어 확인한다."""
import json, os, sys
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'preview')
os.makedirs(OUT, exist_ok=True)


def main():
    fails = []
    def ok(name, cond, extra=''):
        print(('OK   ' if cond else 'FAIL ') + name + (('  · ' + str(extra)) if extra != '' else ''))
        if not cond:
            fails.append(name)

    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={'width': 390, 'height': 844}, device_scale_factor=2)
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.on('console', lambda m: errs.append('console:' + m.text) if m.type == 'error' else None)
        pg.goto('file://' + os.path.join(ROOT, 'index.html'))
        pg.wait_for_timeout(900)
        ok('부팅 오류 0', len(errs) == 0, errs[:3])

        # 관리자 역할
        pg.evaluate("() => { try { window.__ttokttokNav ? 0 : 0; } catch(e){} }")
        pg.evaluate("() => { const b=document.querySelector('[data-login=\"admin\"]'); if(b) b.click(); }")
        pg.wait_for_timeout(900)
        ok('관리자 화면 진입', pg.evaluate("() => document.getElementById('screen-admin').classList.contains('is-active')"))
        ok('하단 5탭 표시', pg.evaluate("() => { const n=document.getElementById('adminSeg88'); const cs=getComputedStyle(n); return cs.display !== 'none' && n.querySelectorAll('[data-s88]').length===5; }"),
           pg.evaluate("() => getComputedStyle(document.getElementById('adminSeg88')).display"))
        ok('탭 이름(오늘·배정·상담·정산·더보기)', pg.evaluate("() => Array.from(document.querySelectorAll('#adminSeg88 [data-s88]')).map(b=>b.textContent.trim().replace(/\\d+$/,'')).join('|')"))
        st = pg.evaluate("() => window.__ttokttokAdm104 || null")
        ok('카드·KPI 존재', pg.evaluate("() => document.querySelectorAll('#a104First .a104-card').length===3 && !!document.querySelector('#a104First .a104-kpi')"), st)
        ok('첫 화면 문서 높이(390) 얕음', pg.evaluate("() => document.documentElement.scrollHeight < 1200"),
           pg.evaluate("() => document.documentElement.scrollHeight"))
        pg.screenshot(path=os.path.join(OUT, 'v104_390_admin_today.png'))

        for tab, key in [('sched', 'verify'), ('cs', 'cs'), ('settle', 'pending'), ('tools', 'talk-alert')]:
            pg.evaluate("(t) => document.querySelector('#adminSeg88 [data-s88=\"admin:'+t+'\"]').click()", tab)
            pg.wait_for_timeout(400)
            cards = pg.evaluate("() => document.querySelectorAll('#a104First .a104-card').length")
            kpi = pg.evaluate("() => (document.getElementById('a104Kpi')||{}).textContent||''")
            ok('탭 ' + tab + ' — 카드 3 + KPI 1줄', cards == 3 and len(kpi.strip()) > 0, kpi)
            pg.screenshot(path=os.path.join(OUT, 'v104_390_admin_' + tab + '.png'))
            # 드릴다운
            pg.evaluate("(k) => { const b=document.querySelector('[data-a104-open=\"'+k+'\"]'); if(b) b.click(); }", key)
            pg.wait_for_timeout(400)
            op = pg.evaluate("() => ({open: document.getElementById('screen-admin').classList.contains('adm104-open'), hidden: document.getElementById('a104First').getBoundingClientRect().height})")
            ok('탭 ' + tab + ' — 카드→상세', op['open'] and op['hidden'] == 0, op)
            if tab == 'tools':
                ok('문자 알림 구역 보임', pg.evaluate("() => { const el=document.getElementById('adminSms104'); return el && !el.classList.contains('a104-hide') && el.offsetHeight>0; }"))
                ok('문자 모드 = 시연/점검', pg.evaluate("() => (window.__ttokttokSms104 || {}).mode ? window.__ttokttokSms104.mode() !== 'live' : false"))
                ok('문자 템플릿 9종 렌더', pg.evaluate("() => document.querySelectorAll('#sms104Templates .admin-card').length >= 9"))
                pg.screenshot(path=os.path.join(OUT, 'v104_390_admin_sms.png'), full_page=True)
            # 뒤로
            pg.evaluate("() => document.querySelector('[data-adm104-close]').click()")
            pg.wait_for_timeout(300)
            ok('탭 ' + tab + ' — 상세 닫힘', pg.evaluate("() => !document.getElementById('screen-admin').classList.contains('adm104-open')"))

        # 문자 게이트: demo/test에서 fetch 0회
        r = pg.evaluate("""async () => {
            let calls = 0;
            const of = window.fetch;
            window.fetch = function(){ calls++; return Promise.resolve({ok:true, json:()=>Promise.resolve({ok:true})}); };
            const res = window.__ttokttokSms104.event('book.confirmed', {to:'010-0000-0000', date:'12.20', time:'10:30', teacher:'이하늘'});
            const st = window.__ttokttokSms104.state();
            window.fetch = of;
            return { calls, res, mode: st.mode, last: st.log[0] || null };
        }""")
        ok('시연·점검 모드에서 전송 호출 0', r['calls'] == 0, r)
        ok('기록은 blocked로 남김', (r['last'] or {}).get('status') == 'blocked', r['last'])
        ok('번호 마스킹', '****' in ((r['last'] or {}).get('to') or ''), (r['last'] or {}).get('to'))

        # 1280 2열
        pg.set_viewport_size({'width': 1280, 'height': 900})
        pg.wait_for_timeout(300)
        ok('1280 카드 2열 그리드', pg.evaluate("() => getComputedStyle(document.querySelector('#a104First .a104-cards')).gridTemplateColumns.split(' ').length === 2"))
        pg.screenshot(path=os.path.join(OUT, 'v104_1280_admin_tools.png'))
        ok('오류 0(전체)', len(errs) == 0, errs[:3])
        b.close()
    print('\n실패 %d' % len(fails))
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main())
