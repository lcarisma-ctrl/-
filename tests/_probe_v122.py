#!/usr/bin/env python3
"""v122 · 확인용 계측(playwright) — 추천 레일 데이터 출처 · 1280 필터/카드 간격 · 390 시트 머리 경계.

사용: python3 tests/_probe_v122.py
      ① ?auth=demo 없이(환자 화면 그대로) 홈·선생님 탭의 레일이 '실제 프로필'만 그리는지
      ② 1280 왼쪽 필터 칩의 아이콘-글자 간격(겹침 여부) · 카드 신뢰 지표 줄 간격
      ③ 390 결제 3단계 시트 머리 아래 구분선·스크롤 그림자
"""
import os
import sys
import json
import threading
import functools
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler

os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu")
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8794
HOST = "http://127.0.0.1:%d" % PORT
URL = HOST + "/index.html?intro=0&skipTutorial=1"


def serve():
    h = functools.partial(SimpleHTTPRequestHandler, directory=ROOT)
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def boot_guest(pg):
    pg.goto(URL)
    pg.wait_for_function("window.__ttokttokBooted === true", timeout=25000)
    pg.wait_for_timeout(400)
    # 가입 없이 둘러보기
    try:
        pg.eval_on_selector('[data-login="demo"]', "el => el.click()")
    except Exception:
        pass
    pg.wait_for_timeout(1200)


def boot_customer(pg):
    """시연 로그인(개발 도구 플래그를 페이지에 심어 ?auth=demo 경로를 켠다)."""
    pg.add_init_script("try{window.__TT_DEVTOOLS__=true;localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}")
    pg.goto(HOST + "/index.html?auth=demo&intro=0&skipTutorial=1")
    pg.wait_for_function("window.__ttokttokBooted === true", timeout=25000)
    pg.wait_for_timeout(320)
    pg.eval_on_selector('[data-login="customer"]', "el => el.click()")
    pg.wait_for_timeout(1600)


def rail_state(pg, label):
    out = pg.evaluate("""() => {
      const near = document.getElementById('h82NearTrack');
      const sec = near && near.closest('.h82-near');
      const pick = document.getElementById('teacherPick88Track');
      const pickHost = document.getElementById('teacherPick88');
      return {
        homeHidden: sec ? !!sec.hidden : null,
        homeCards: near ? [...near.querySelectorAll('.h82-tcard .h82-tcard-name b')].map(b => b.textContent) : [],
        pickHidden: pickHost ? !!pickHost.hidden : null,
        pickCards: pick ? [...pick.querySelectorAll('.pick88-card .pick88-name b')].map(b => b.textContent) : [],
        count: (document.getElementById('teacherResultCount94') || {}).textContent || '',
        listNames: [...document.querySelectorAll('#teacherList .teacher .t-name')].map(e => e.textContent.trim()),
      };
    }""")
    print("%-28s %s" % (label, json.dumps(out, ensure_ascii=False)))
    return out


def main():
    srv = serve()
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=["--no-sandbox", "--font-render-hinting=none"])

            # ① 환자 화면(둘러보기) — 레일
            ctx = b.new_context(viewport={"width": 1280, "height": 900}, device_scale_factor=2, locale="ko-KR")
            pg = ctx.new_page()
            boot_guest(pg)
            rail_state(pg, "guest(둘러보기) 1280")
            ctx.close()

            ctx = b.new_context(viewport={"width": 1280, "height": 900}, device_scale_factor=2, locale="ko-KR")
            pg = ctx.new_page()
            boot_customer(pg)
            rail_state(pg, "customer(demo) 1280")
            pg.evaluate("() => { const b = document.querySelector('.tabbar[data-mode=\"customer\"] .tabbtn[data-tab=\"teachers\"]'); if (b) b.click(); }")
            pg.wait_for_timeout(1100)
            rail_state(pg, "customer teachers 1280")
            # ② 필터 칩 · 카드 지표 간격
            geo = pg.evaluate("""() => {
              const out = {};
              const chip = document.getElementById('teacherRegion94');
              if (chip) {
                const b = chip.querySelector('b'), sv = chip.querySelector('.t94-chev');
                const rb = b.getBoundingClientRect(), rs = sv.getBoundingClientRect();
                out.regionChip = { bRight: +rb.right.toFixed(2), chevLeft: +rs.left.toFixed(2), gap: +(rs.left - rb.right).toFixed(2),
                                   chipH: +chip.getBoundingClientRect().height.toFixed(1) };
              }
              const item = document.querySelector('#teacherList .t94c .t-trust90 .t90-i');
              if (item) {
                const k = item.querySelector('.t90-k'), v = item.querySelector('b');
                const rk = k.getBoundingClientRect(), rv = v.getBoundingClientRect();
                out.trustItem = { labelH: +rk.height.toFixed(2), valueTop: +rv.top.toFixed(2), labelBottom: +rk.bottom.toFixed(2),
                                  gap: +(rv.top - rk.bottom).toFixed(2), labelLH: getComputedStyle(k).lineHeight,
                                  valueLH: getComputedStyle(v).lineHeight };
              }
              const card = document.querySelector('#teacherList .t94c');
              if (card) out.cardH = +card.getBoundingClientRect().height.toFixed(1);
              return out;
            }""")
            print("1280 geo", json.dumps(geo, ensure_ascii=False))
            pg.screenshot(path=os.path.join(ROOT, "tmp", "probe_v122_1280_teachers.png"))
            ctx.close()

            # ③ 390 결제 3단계 머리
            ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ko-KR")
            pg = ctx.new_page()
            boot_customer(pg)
            pg.evaluate("() => { const b = document.querySelector('.tabbar[data-mode=\"customer\"] .tabbtn[data-tab=\"booking\"]'); if (b) b.click(); }")
            pg.wait_for_timeout(600)
            pg.evaluate("() => { try { window.__ttokttokBook101.open(); } catch (e) {} }")
            pg.wait_for_timeout(600)
            pg.select_option("#bookProvince", "서울")
            pg.wait_for_timeout(140)
            pg.select_option("#bookDistrict", "강남구")
            pg.evaluate("""() => { const i = document.querySelector('#bookAddress'); if (!i) return;
                 i.value = '대치동 123-4, 101동 1203호'; i.dispatchEvent(new Event('input', {bubbles:true}));
                 i.dispatchEvent(new Event('change', {bubbles:true})); }""")
            pg.eval_on_selector('#bookSyms [data-val="뇌졸중·신경계 재활"]', "el => el.click()")
            pg.eval_on_selector("#bookDates .date-chip", "el => el.click()")
            pg.wait_for_timeout(220)
            pg.evaluate("() => { const b = [...document.querySelectorAll('#bookSlots .slot')].find(x => !x.disabled); if (b) b.click(); }")
            pg.wait_for_timeout(180)
            pg.eval_on_selector('[data-next="1"]', "el => el.click()")
            pg.wait_for_timeout(600)
            pg.evaluate("() => { const b = document.getElementById('bookNextFoot103'); if (b) b.click(); }")
            pg.wait_for_timeout(700)
            pg.eval_on_selector('#passList [data-pass="p12"]', "el => el.click()")
            pg.wait_for_timeout(700)
            head = pg.evaluate("""() => {
              const h = document.querySelector('#bookSheet101 .bsheet101-head');
              const body = document.getElementById('bookSheetBody101');
              if (!h || !body) return null;
              const cs = getComputedStyle(h);
              return { borderBottom: cs.borderBottomWidth + ' ' + cs.borderBottomStyle + ' ' + cs.borderBottomColor,
                       headH: +h.getBoundingClientRect().height.toFixed(1),
                       scrolled: h.classList.contains('is-scrolled101'),
                       scrollTop: body.scrollTop, boxShadow: cs.boxShadow };
            }""")
            print("390 step3 head(scrolled)", json.dumps(head, ensure_ascii=False))
            pg.evaluate("() => { const b = document.getElementById('bookSheetBody101'); if (b) b.scrollTop = 0; }")
            pg.wait_for_timeout(200)
            head0 = pg.evaluate("""() => {
              const h = document.querySelector('#bookSheet101 .bsheet101-head');
              const body = document.getElementById('bookSheetBody101');
              return { scrolled: h.classList.contains('is-scrolled101'), scrollTop: body.scrollTop, boxShadow: getComputedStyle(h).boxShadow };
            }""")
            print("390 step3 head(top)", json.dumps(head0, ensure_ascii=False))
            pg.evaluate("() => { const b = document.getElementById('bookSheetBody101'); if (b) b.scrollTop = 260; }")
            pg.wait_for_timeout(300)
            pg.screenshot(path=os.path.join(ROOT, "tmp", "probe_v122_390_step3.png"))
            ctx.close()

            b.close()
    finally:
        srv.shutdown()


if __name__ == "__main__":
    main()
