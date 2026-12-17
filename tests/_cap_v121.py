#!/usr/bin/env python3
"""v121 · 실화면 캡처 — 390px(휴대폰) · 1280px(데스크톱)에서 고객 5탭·예약 3단계·동의서·선생님 화면.

모든 컷은 화면을 실제로 눌러 들어간 상태를 찍는다(찍은 뒤 파일 해시를 출력해 서로 다른 화면인지 확인한다).
출력: work/ttokttok-v80/downloads/v121-shot/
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
OUT = os.path.join(ROOT, "downloads", "v121-shot")
os.makedirs(OUT, exist_ok=True)
PORT = 8793
HOST = "http://127.0.0.1:%d" % PORT
DEMO = HOST + "/index.html?auth=demo&intro=0&skipTutorial=1"


def serve():
    h = functools.partial(SimpleHTTPRequestHandler, directory=ROOT)
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def boot(pg, role="customer"):
    pg.goto(DEMO)
    pg.wait_for_function("window.__ttokttokBooted === true", timeout=25000)
    pg.wait_for_timeout(320)
    pg.eval_on_selector('[data-login="%s"]' % role, "el => el.click()")
    pg.wait_for_timeout(1600)


def tab(pg, mode, t, wait=700):
    pg.evaluate("(a) => { const b = document.querySelector('.tabbar[data-mode=\"' + a[0] + '\"] .tabbtn[data-tab=\"' + a[1] + '\"]'); if (b) b.click(); }", [mode, t])
    pg.wait_for_timeout(wait)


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


def s_home(pg):
    tab(pg, "customer", "home", 900)


def s_teachers(pg):
    tab(pg, "customer", "teachers", 1100)


def s_teachers_side(pg):
    """1280 — 선생님 카드를 눌러 오른쪽 열 프로필까지."""
    tab(pg, "customer", "teachers", 1000)
    try:
        pg.eval_on_selector("#teacherList .teacher [data-teacher-open]", "el => el.click()")
    except Exception:
        pg.eval_on_selector("#teacherList .teacher", "el => el.click()")
    pg.wait_for_timeout(900)


def s_booking(pg):
    tab(pg, "customer", "booking", 900)


def s_book_step3(pg):
    open_book_sheet(pg)
    to_step3(pg)
    pg.eval_on_selector('#passList [data-pass="p12"]', "el => el.click()")
    pg.wait_for_timeout(800)


def s_consent(pg):
    s_book_step3(pg)
    pg.evaluate("() => { const b = document.getElementById('bookConsentOpen'); if (b) b.click(); }")
    pg.wait_for_timeout(800)


def s_journal(pg):
    tab(pg, "customer", "journal", 1100)


def s_mypage(pg):
    tab(pg, "customer", "mypage", 1000)


def s_tp_home(pg):
    tab(pg, "therapist", "tp-home", 1000)


def s_tp_mypage(pg):
    tab(pg, "therapist", "tp-mypage", 900)
    pg.evaluate("() => { const b = document.querySelector('[data-f106-t=\"t-profile\"]'); if (b && b.getAttribute('aria-expanded') === 'false') b.click(); }")
    pg.wait_for_timeout(500)


def s_admin(pg):
    tab(pg, "admin", "admin", 1200)


SHOTS = [
    ("v121_01_home", s_home),
    ("v121_02_teachers", s_teachers),
    ("v121_03_booking", s_booking),
    ("v121_04_journal", s_journal),
    ("v121_05_mypage", s_mypage),
    ("v121_06_book_step3", s_book_step3),
    ("v121_07_consent", s_consent),
    ("v121_08_tp_home", s_tp_home),
    ("v121_09_tp_mypage", s_tp_mypage),
    ("v121_10_admin", s_admin),
]
WIDE = [
    ("v121_11_1280_home", s_home, "customer"),
    ("v121_12_1280_teachers", s_teachers, "customer"),
    ("v121_13_1280_teacher_side", s_teachers_side, "customer"),
    ("v121_14_1280_book_step3", s_book_step3, "customer"),
    ("v121_15_1280_journal", s_journal, "customer"),
    ("v121_16_1280_mypage", s_mypage, "customer"),
    ("v121_17_1280_admin", s_admin, "admin"),
]


def shot(b, W, H, mob, tag, fn, role="customer", only=None):
    ctx = b.new_context(viewport={"width": W, "height": H}, device_scale_factor=2,
                        is_mobile=mob, has_touch=mob, locale="ko-KR")
    ctx.add_init_script("try{localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}")
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    path = os.path.join(OUT, tag + ".png")
    try:
        boot(pg, role)
        fn(pg)
        over = pg.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
        pg.screenshot(path=path)
        md5 = hashlib.md5(open(path, "rb").read()).hexdigest()[:12]
        print("%-28s over=%-3s errs=%s md5=%s" % (tag, over, errs[:1], md5))
    except Exception as e:
        print("%-28s FAILED %s" % (tag, e))
    ctx.close()


if __name__ == "__main__":
    only = set(sys.argv[1:])
    srv = serve()
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=["--no-sandbox", "--font-render-hinting=none"])
            for tag, fn in SHOTS:
                if only and tag not in only:
                    continue
                role = "therapist" if "_tp_" in tag else ("admin" if "admin" in tag else "customer")
                shot(b, 390, 844, True, tag + "_390", fn, role)
            for tag, fn, role in WIDE:
                if only and tag not in only:
                    continue
                shot(b, 1280, 900, False, tag, fn, role)
            b.close()
    finally:
        srv.shutdown()
    print("captures ->", OUT)
