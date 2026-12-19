#!/usr/bin/env python3
"""v130 · 실화면 캡처 — 390px(휴대폰) · 1280px(데스크톱) + PC 탭 전환 좌표 실측.

v128 캡처에 v129 확인용 컷을 더한다.
  · PC(1280) #appHeader 탭 전환: 홈 ↔ 선생님 ↔ 예약 ↔ 기록 ↔ 내 정보 (선생님·관리자 상단 포함)
    #appHeader · tabbar · main(본문 시작)의 x·y·width·height 를 재서 JSON 으로 남긴다.
  · 공지사항 시트(#mp97Notice → #notifSheet): 맨 위 [상시 안내] 카드 접힘/펼침 + 요금·환불 규정 링크.
  · 무료 평가(0원) 예약 완료(#bookingDone): 10회권 안내 브릿지(#doneBridge129) + 요금 안내 보기(#screen-product).

출력: work/ttokttok-v80/downloads/v130-shot/
"""
import os
import sys
import json
import hashlib
import threading
import functools
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler

os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu")
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "downloads", "v130-shot")
os.makedirs(OUT, exist_ok=True)
PORT = 8799
HOST = "http://127.0.0.1:%d" % PORT
DEMO = HOST + "/index.html?auth=demo&intro=0&skipTutorial=1"


def serve():
    h = functools.partial(SimpleHTTPRequestHandler, directory=ROOT)
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def boot(pg, role="customer", fresh=False):
    pg.goto(DEMO + ("&fresh=1" if fresh else ""))
    pg.wait_for_function("window.__ttokttokBooted === true", timeout=25000)
    pg.wait_for_timeout(320)
    pg.eval_on_selector('[data-login="%s"]' % role, "el => el.click()")
    pg.wait_for_timeout(1600)


def tab(pg, mode, t, wait=700):
    pg.evaluate("(a) => { const b = document.querySelector('.tabbar[data-mode=\"' + a[0] + '\"] .tabbtn[data-tab=\"' + a[1] + '\"]'); if (b) b.click(); }", [mode, t])
    pg.wait_for_timeout(wait)


def s_home(pg):
    tab(pg, "customer", "home", 900)


def s_teachers(pg):
    tab(pg, "customer", "teachers", 1100)


def s_booking(pg):
    tab(pg, "customer", "booking", 900)


def s_journal(pg):
    tab(pg, "customer", "journal", 1100)


def s_mypage(pg):
    tab(pg, "customer", "mypage", 1000)


def s_tp_home(pg):
    tab(pg, "therapist", "tp-home", 1000)


def s_admin(pg):
    tab(pg, "admin", "admin", 1200)


def s_notice_closed(pg):
    tab(pg, "customer", "mypage", 1000)
    pg.evaluate("() => { const b = document.getElementById('mp97Notice'); if (b) b.click(); }")
    pg.wait_for_timeout(900)


def s_notice_open(pg):
    s_notice_closed(pg)
    pg.evaluate("() => { const s = document.querySelector('#notifPin129 summary'); if (s) s.click(); }")
    pg.wait_for_timeout(500)


def s_notice_rules(pg):
    s_notice_open(pg)
    pg.evaluate("() => { const b = document.querySelector('#notifPin129 .n129-more'); if (b) b.click(); }")
    pg.wait_for_timeout(600)


def open_book_sheet(pg):
    tab(pg, "customer", "booking", 500)
    pg.evaluate("() => { try { window.__ttokttokBook101.open(); } catch (e) { const s = document.getElementById('bookSheet101'); if (s) s.classList.add('is-open'); } }")
    pg.wait_for_timeout(600)


def to_step3(pg):
    pg.select_option("#bookProvince", "서울")
    pg.wait_for_timeout(140)
    pg.select_option("#bookDistrict", "강남구")
    pg.evaluate(
        """() => { const i = document.querySelector('#bookAddress'); if (!i) return;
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
    pg.wait_for_timeout(750)


def s_book_step3(pg):
    """결제 3단계 기본 선택 = 첫 방문 평가 무료(0원) — 새 계정(?fresh=1)."""
    open_book_sheet(pg)
    to_step3(pg)
    pg.evaluate("() => { const b = document.getElementById('bookSheetBody101'); if (b) b.scrollTop = 0; }")
    pg.wait_for_timeout(200)


def finish_free_eval(pg):
    """v129 · 무료 평가(0원) 예약 완료까지 — 새 계정에서 3단계 → 이름·번호·동의·약관 → 무료로 예약 완료."""
    pg.eval_on_selector("#bookCta101", "el => el.click()")
    pg.wait_for_timeout(350)
    to_step3(pg)
    pg.fill("#bookName", "임현수")
    pg.fill("#bookPhone", "010-9218-8577")
    pg.evaluate("() => { const ph = document.querySelector('#bookPhone'); if (ph) { ph.dispatchEvent(new Event('input', {bubbles:true})); ph.dispatchEvent(new Event('blur', {bubbles:true})); } }")
    pg.wait_for_timeout(600)
    pg.check("#bookAgree")
    pg.evaluate("() => window.__ttokttokConsent.open()")
    pg.wait_for_timeout(220)
    pg.evaluate("""() => { ['scope','emergency','cancel'].forEach(k => {
        const el = document.querySelector('#consentChk-' + k); el.checked = true; el.dispatchEvent(new Event('change', {bubbles:true})); }); }""")
    pg.evaluate("() => document.querySelector('#consentAgree').click()")
    pg.wait_for_timeout(350)
    pg.eval_on_selector("#payBtn", "el => el.click()")
    pg.wait_for_timeout(1900)


def s_book_done_free(pg):
    finish_free_eval(pg)
    pg.evaluate("() => { const br = document.getElementById('doneBridge129'); if (br) br.scrollIntoView({block: 'center'}); }")
    pg.wait_for_timeout(400)


def s_book_done_free_top(pg):
    finish_free_eval(pg)
    pg.evaluate("() => { const b = document.getElementById('bookSheetBody101'); if (b) b.scrollTop = 0; }")
    pg.wait_for_timeout(300)


SHOTS = [
    ("v130_01_home", s_home, False),
    ("v130_02_teachers", s_teachers, False),
    ("v130_03_booking", s_booking, False),
    ("v130_04_journal", s_journal, False),
    ("v130_05_mypage", s_mypage, False),
    ("v130_06_book_step3", s_book_step3, True),
    ("v130_07_book_done_free", s_book_done_free, True),
    ("v130_08_notice_closed", s_notice_closed, False),
    ("v130_09_notice_open", s_notice_open, False),
    ("v130_10_notice_rules", s_notice_rules, False),
    ("v130_11_tp_home", s_tp_home, False),
    ("v130_12_admin", s_admin, False),
]
WIDE = [
    ("v130_13_1280_home", s_home, "customer", False),
    ("v130_14_1280_teachers", s_teachers, "customer", False),
    ("v130_15_1280_booking", s_booking, "customer", False),
    ("v130_16_1280_journal", s_journal, "customer", False),
    ("v130_17_1280_mypage", s_mypage, "customer", False),
    ("v130_18_1280_admin", s_admin, "admin", False),
    ("v130_19_1280_notice_closed", s_notice_closed, "customer", False),
    ("v130_20_1280_notice_open", s_notice_open, "customer", False),
    ("v130_21_1280_book_done_free", s_book_done_free, "customer", True),
]

NARROW = [
    # v130 · 320·768 미세 마감 확인 컷
    ("v130_22_320_home", s_home, 320, 568, True, "customer", False),
    ("v130_23_320_notice_closed", s_notice_closed, 320, 568, True, "customer", False),
    ("v130_24_320_notice_open", s_notice_open, 320, 568, True, "customer", False),
    ("v130_25_320_book_done_free", s_book_done_free, 320, 568, True, "customer", True),
    ("v130_26_768_notice_closed", s_notice_closed, 768, 1024, True, "customer", False),
    ("v130_27_768_notice_open", s_notice_open, 768, 1024, True, "customer", False),
    ("v130_28_768_book_done_free", s_book_done_free, 768, 1024, True, "customer", True),
    ("v130_29_768_home", s_home, 768, 1024, True, "customer", False),
]

MOCK_JS = None


def attach_mock(pg):
    """서버 접수(예약·평가 확인)를 시험용 응답으로 받아 완료 화면까지 간다."""
    def handle(route):
        u = route.request.url
        if "/api/intake/eval-check" in u:
            route.fulfill(status=200, content_type="application/json",
                          body=json.dumps({"ok": True, "used": False, "remaining": True, "limit": 1, "usedAt": ""}))
        elif "/api/intake/booking" in u:
            route.fulfill(status=200, content_type="application/json",
                          body=json.dumps({"ok": True, "id": "BK-V129-0001"}))
        else:
            route.fulfill(status=200, content_type="application/json",
                          body=json.dumps({"ok": True, "admin": False, "items": [], "count": 0, "freeEvalUsed": False}))
    pg.route("https://49-247-132-133.sslip.io/**", handle)


def shot(b, W, H, mob, tag, fn, role="customer", only=None, fresh=False):
    ctx = b.new_context(viewport={"width": W, "height": H}, device_scale_factor=2,
                        is_mobile=mob, has_touch=mob, locale="ko-KR")
    init = "try{localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}"
    if role in ("therapist", "admin"):
        init = "try{window.__TT_DEVTOOLS__=true;}catch(e){}" + init
    ctx.add_init_script(init)
    pg = ctx.new_page()
    attach_mock(pg)
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    path = os.path.join(OUT, tag + ".png")
    try:
        boot(pg, role, fresh=fresh)
        fn(pg)
        over = pg.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
        pg.screenshot(path=path)
        md5 = hashlib.md5(open(path, "rb").read()).hexdigest()[:12]
        print("%-34s over=%-3s errs=%s md5=%s" % (tag, over, errs[:1], md5))
    except Exception as e:
        print("%-34s FAILED %s" % (tag, e))
    ctx.close()


MEASURE_JS = """() => {
  const r = (el) => { if (!el) return null; const q = el.getBoundingClientRect();
    return {x:Math.round(q.x*10)/10,y:Math.round(q.y*10)/10,w:Math.round(q.width*10)/10,h:Math.round(q.height*10)/10}; };
  const app = document.getElementById('appRoot');
  const hdr = document.getElementById('appHeader');
  const main = document.querySelector('#appRoot > main');
  const scr = document.querySelector('.screen.is-active');
  const navOn = [...document.querySelectorAll('nav.tabbar[data-mode]')].find(n => getComputedStyle(n).display !== 'none');
  return {body: document.body.className, vw: innerWidth,
    app: {...r(app), sw: app.scrollWidth, cw: app.clientWidth, sh: app.scrollHeight, ch: app.clientHeight},
    header: {...r(hdr), display: getComputedStyle(hdr).display},
    tabbar: r(navOn), main: r(main),
    screen: {...r(scr), id: scr ? scr.id : null}};
}"""


def measure_pc(b):
    """1280 · 고객 5탭 + 선생님 5탭 + 관리자 — #appHeader·tabbar·main 좌표를 표로 남긴다."""
    rows = []
    ctx = b.new_context(viewport={"width": 1280, "height": 900}, locale="ko-KR")
    ctx.add_init_script("try{localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}")
    pg = ctx.new_page()
    boot(pg, "customer")
    for key, t in [("customer:홈", "home"), ("customer:선생님", "teachers"), ("customer:예약", "booking"),
                   ("customer:기록", "journal"), ("customer:내 정보", "mypage"),
                   ("customer:홈(재방문)", "home"), ("customer:선생님(재방문)", "teachers")]:
        tab(pg, "customer", t, 900)
        m = pg.evaluate(MEASURE_JS)
        m["key"] = key
        rows.append(m)
    ctx.close()
    for role, keyprefix, tabs in [("therapist", "선생님", ["tp-home", "tp-schedule", "tp-journal", "tp-settle", "tp-mypage"]),
                                  ("admin", "관리자", ["admin"])]:
        ctx = b.new_context(viewport={"width": 1280, "height": 900}, locale="ko-KR")
        ctx.add_init_script("try{localStorage.setItem('ttokttok_tutorial_v1','1');window.__TT_DEVTOOLS__=true;}catch(e){}")
        pg = ctx.new_page()
        boot(pg, role)
        for t in tabs:
            if role == "admin":
                pg.evaluate("() => { const b = document.querySelector('nav.tabbar[data-mode=\"admin\"] .tabbtn, #adminSeg88 button'); if (b) b.click(); }")
            else:
                tab(pg, "therapist", t, 800)
            pg.wait_for_timeout(900)
            m = pg.evaluate(MEASURE_JS)
            m["key"] = keyprefix + ":" + t
            rows.append(m)
        ctx.close()

    print("\n=== 1280 PC 탭 전환 좌표 (#appHeader · tabbar · main) ===")
    print("%-22s | %-28s | %-28s | %-28s" % ("탭", "appHeader x,y,w,h", "tabbar x,y,w,h", "main x,y,w,h"))
    for m in rows:
        def fmt(o): return "%.1f,%.1f  %.1fx%.1f" % (o["x"], o["y"], o["w"], o["h"])
        print("%-22s | %-28s | %-28s | %-28s" % (m["key"], fmt(m["header"]), fmt(m["tabbar"]), fmt(m["main"])))

    def spread(sel, keys=("x", "y", "w", "h")):
        out = {}
        for k in keys:
            vs = [m[sel][k] for m in rows]
            out[k] = round(max(vs) - min(vs), 1)
        return out

    summary = {"rows": rows,
               "spread": {"header": spread("header"), "tabbar": spread("tabbar"),
                          "mainStart": spread("main", ("x", "y", "w"))}}
    print("흔들림(최대-최소): header", summary["spread"]["header"], "tabbar", summary["spread"]["tabbar"],
          "main 시작(x·y·w)", summary["spread"]["mainStart"])
    with open(os.path.join(OUT, "v130_pc_header_measure.json"), "w", encoding="utf-8") as fp:
        json.dump(summary, fp, ensure_ascii=False, indent=1)
    return summary


if __name__ == "__main__":
    only = set(sys.argv[1:])
    srv = serve()
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=["--no-sandbox", "--font-render-hinting=none"])
            for tag, fn, fresh in SHOTS:
                if only and tag not in only:
                    continue
                role = "therapist" if "_tp_" in tag else ("admin" if "admin" in tag else "customer")
                shot(b, 390, 844, True, tag + "_390", fn, role, fresh=fresh)
            for tag, fn, role, fresh in WIDE:
                if only and tag not in only:
                    continue
                shot(b, 1280, 900, False, tag, fn, role, fresh=fresh)
            for tag, fn, vw, vh, mob, role, fresh in NARROW:
                if only and tag not in only:
                    continue
                shot(b, vw, vh, mob, tag, fn, role, fresh=fresh)
            if not only or "measure" in only:
                measure_pc(b)
            b.close()
    finally:
        srv.shutdown()
    print("captures(v130) ->", OUT)
