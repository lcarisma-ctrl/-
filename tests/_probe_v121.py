#!/usr/bin/env python3
"""v121 · 예약 3단계(결제) 실제 기하 측정 — 옛 E2E 계약(v72·v73·v74 2절)을 현행 화면에 맞춰 다시 쓰기 위한 계측.

390 / 320 / 1280 에서 1→2→3단계로 들어가 시트 폭·회차권 카드·합계 바·요약/동의/예약자 정보 배치를 잰다.
"""
import os
import json
import threading
import functools
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler

os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu")
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8791
HOST = "http://127.0.0.1:%d" % PORT
DEMO = HOST + "/index.html?auth=demo&intro=0&skipTutorial=1"


def serve():
    h = functools.partial(SimpleHTTPRequestHandler, directory=ROOT)
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def fill_addr(pg, v="대치동 123-4, 101동 1203호"):
    pg.evaluate(
        """(v) => { const i = document.querySelector('#bookAddress'); if (!i) return;
             i.value = v; i.dispatchEvent(new Event('input', {bubbles:true})); i.dispatchEvent(new Event('change', {bubbles:true})); }""", v)


def to_step3(pg, scale="md"):
    pg.evaluate("[...document.querySelectorAll('#bookSlots .slot')].length")
    pg.select_option("#bookProvince", "서울")
    pg.wait_for_timeout(140)
    pg.select_option("#bookDistrict", "강남구")
    fill_addr(pg)
    pg.eval_on_selector('#bookSyms [data-val="뇌졸중·신경계 재활"]', "el => el.click()")
    pg.eval_on_selector("#bookDates .date-chip", "el => el.click()")
    pg.wait_for_timeout(200)
    pg.evaluate("() => { const b = [...document.querySelectorAll('#bookSlots .slot')].find(x => !x.disabled); if (b) b.click(); }")
    pg.wait_for_timeout(160)
    pg.eval_on_selector('[data-next="1"]', "el => el.click()")
    pg.wait_for_timeout(600)
    pg.evaluate("() => { const b = document.getElementById('bookNextFoot103'); if (b) b.click(); }")
    pg.wait_for_timeout(700)


GEO = """() => {
  const box = (el) => { if (!el) return null; const r = el.getBoundingClientRect();
    return {l: Math.round(r.left), r: Math.round(r.right), t: Math.round(r.top), b: Math.round(r.bottom),
            w: Math.round(r.width), h: Math.round(r.height)}; };
  const q = (s) => document.querySelector(s);
  const bar = q('#bookTotalBar');
  const cards = [...document.querySelectorAll('#passList .pass')];
  const body = q('#bookSheet101 .bsheet101-body');
  const cs = body ? getComputedStyle(body) : null;
  return {
    step: (q('#bookStepCount') || {}).textContent,
    activeStep: (q('.wstep.is-active') || {}).id,
    sheet: box(q('#bookSheet101 .bsheet101-in')),
    sheetBody: box(body),
    bodyScroll: body ? {ov: cs.overflowY, h: Math.round(body.clientHeight), sh: Math.round(body.scrollHeight)} : null,
    wizard: box(q('#bookingWizard')),
    wizNav: getComputedStyle(q('#wstep-3 .wiz4-cols') || q('#wstep-3')).display,
    bar: box(bar), barHidden: bar ? bar.hidden : null,
    barTotal: (q('#bookTotalAmount') || {}).textContent,
    passes: cards.map(c => ({id: c.getAttribute('data-pass'), ...box(c)})),
    sum: box(q('#bookSummary')), consent: box(q('#bookConsentCard')), form: box(q('#wstep-3 .form')),
    foot: box(q('#bookFoot103')),
    innerH: innerHeight,
    over: document.documentElement.scrollWidth - document.documentElement.clientWidth
  };
}"""

CONSENT = """() => {
  const l = document.querySelector('label.consent');
  const sh = document.querySelector('#bookConsentSheet, #consentSheet, #bookConsent101');
  const btns = [...document.querySelectorAll('#bookConsentCard button, .sheet.is-open label.consent')].map(b => b.textContent.trim().slice(0, 24));
  const r = l ? l.getBoundingClientRect() : null;
  return {label: r ? {w: Math.round(r.width), h: Math.round(r.height)} : null,
          sheet: sh ? sh.id : null, opens: btns,
          open: [...document.querySelectorAll('.sheet-backdrop.is-open')].map(x => x.id)};
}"""


def run(b, W, H, mob, scale, tag, sel=None, consent=False):
    ctx = b.new_context(viewport={"width": W, "height": H}, device_scale_factor=1,
                        is_mobile=mob, has_touch=mob, locale="ko-KR")
    ctx.add_init_script("try{localStorage.setItem('ttokttok_tutorial_v1','1');localStorage.setItem('ttokttok_textsize_v1','%s');}catch(e){}" % scale)
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(DEMO)
    pg.wait_for_function("window.__ttokttokBooted === true", timeout=25000)
    pg.wait_for_timeout(300)
    pg.eval_on_selector('[data-login="customer"]', "el => el.click()")
    pg.wait_for_timeout(1600)
    pg.evaluate("() => { try { window.__ttokttokBook101.open(); } catch(e) { const s = document.getElementById('bookSheet101'); if (s) s.classList.add('is-open'); } }")
    pg.wait_for_timeout(600)
    to_step3(pg)
    if sel:
        pg.eval_on_selector('#passList [data-pass="%s"]' % sel, "el => el.click()")
        pg.wait_for_timeout(700)
    g = pg.evaluate(GEO)
    print("\n[%s] %s" % (tag, json.dumps(g, ensure_ascii=False)))
    if consent:
        pg.evaluate("() => { const b = document.getElementById('bookConsentOpen'); if (b) b.click(); }")
        pg.wait_for_timeout(600)
        print("[%s consent] %s" % (tag, json.dumps(pg.evaluate(CONSENT), ensure_ascii=False)))
    print("[%s] errs %s" % (tag, errs[:2]))
    ctx.close()


if __name__ == "__main__":
    srv = serve()
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=["--no-sandbox", "--font-render-hinting=none"])
            run(b, 390, 844, True, "md", "390 step3")
            run(b, 390, 844, True, "md", "390 p12", sel="p12", consent=True)
            run(b, 320, 568, True, "xl", "320xl step3")
            run(b, 1280, 900, False, "md", "1280 step3")
            b.close()
    finally:
        srv.shutdown()
