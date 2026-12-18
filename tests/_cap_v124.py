#!/usr/bin/env python3
"""v123 · 실화면 캡처 — 390px(휴대폰) · 1280px(데스크톱).

v122 캡처에 v123 확인용 컷을 더한다.
  · 고객 화면은 **개발 도구 플래그 없이** 연다(실제 배포 상태 — 대표 1명).
    선생님·관리자 화면만 v119부터 개발 도구 플래그가 필요하므로 그 두 역할만 켠다.
  · v123 확인 컷: 1280 게스트 홈 2열, 1280 예약 2열, 1280 선생님 필터 칩(잘림),
    390/1280 오프라인 안내 띠.

출력: work/ttokttok-v80/downloads/v124-shot/
"""
import os
import sys
import hashlib
import threading
import functools
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler

os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu")
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "downloads", "v124-shot")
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


def open_book_sheet(pg):
    tab(pg, "customer", "booking", 500)
    pg.evaluate("() => { try { window.__ttokttokBook101.open(); } catch (e) { const s = document.getElementById('bookSheet101'); if (s) s.classList.add('is-open'); } }")
    pg.wait_for_timeout(600)


def to_step3(pg, pick_p12=True):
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
    if pick_p12:
        pg.eval_on_selector('#passList [data-pass="p12"]', "el => el.click()")
        pg.wait_for_timeout(700)


def s_home(pg):
    tab(pg, "customer", "home", 900)


def s_teachers(pg):
    tab(pg, "customer", "teachers", 1100)


def s_teachers_side(pg):
    tab(pg, "customer", "teachers", 1000)
    try:
        pg.eval_on_selector("#teacherList .teacher [data-teacher-open]", "el => el.click()")
    except Exception:
        pg.eval_on_selector("#teacherList .teacher", "el => el.click()")
    pg.wait_for_timeout(900)


def s_booking(pg):
    tab(pg, "customer", "booking", 900)


def s_book_step3(pg):
    """v124 · 결제 3단계 기본 선택 = 첫 방문 평가 무료(0원) — 새 계정(?fresh=1)으로 연다."""
    open_book_sheet(pg)
    to_step3(pg, pick_p12=False)
    pg.evaluate("() => { const b = document.getElementById('bookSheetBody101'); if (b) b.scrollTop = 0; }")
    pg.wait_for_timeout(200)


def s_book_step3_p12(pg):
    """v124 · 다른 회차권 선택도 그대로 동작(12회권 1,080,000원)."""
    open_book_sheet(pg)
    to_step3(pg, pick_p12=True)
    pg.evaluate("() => { const b = document.getElementById('bookSheetBody101'); if (b) b.scrollTop = 0; }")
    pg.wait_for_timeout(200)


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


def s_offline(pg):
    """v123 · 끊긴 상태의 안내 띠(홈 위 한 줄)."""
    tab(pg, "customer", "home", 700)
    pg.evaluate("() => window.dispatchEvent(new Event('offline'))")
    pg.wait_for_timeout(400)


SHOTS = [
    ("v124_01_home", s_home, False),
    ("v124_02_teachers", s_teachers, False),
    ("v124_03_booking", s_booking, False),
    ("v124_04_journal", s_journal, False),
    ("v124_05_mypage", s_mypage, False),
    ("v124_06_book_step3", s_book_step3, True),
    ("v124_07_book_step3_p12", s_book_step3_p12, True),
    ("v124_08_tp_home", s_tp_home, False),
    ("v124_09_tp_mypage", s_tp_mypage, False),
    ("v124_10_admin", s_admin, False),
    ("v124_19_offline", s_offline, False),
]
WIDE = [
    ("v124_11_1280_home", s_home, "customer"),
    ("v124_12_1280_teachers", s_teachers, "customer"),
    ("v124_13_1280_teacher_side", s_teachers_side, "customer"),
    ("v124_14_1280_booking", s_booking, "customer"),
    ("v124_15_1280_journal", s_journal, "customer"),
    ("v124_16_1280_mypage", s_mypage, "customer"),
    ("v124_17_1280_admin", s_admin, "admin"),
    ("v124_20_1280_offline", s_offline, "customer"),
]


def shot(b, W, H, mob, tag, fn, role="customer", only=None, fresh=False):
    ctx = b.new_context(viewport={"width": W, "height": H}, device_scale_factor=2,
                        is_mobile=mob, has_touch=mob, locale="ko-KR")
    init = "try{localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}"
    if role in ("therapist", "admin"):
        init = "try{window.__TT_DEVTOOLS__=true;}catch(e){}" + init
    ctx.add_init_script(init)
    pg = ctx.new_page()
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
            for tag, fn, role in WIDE:
                if only and tag not in only:
                    continue
                shot(b, 1280, 900, False, tag, fn, role)
            b.close()
    finally:
        srv.shutdown()
    print("captures ->", OUT)
