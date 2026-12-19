#!/usr/bin/env python3
"""v127 · 실화면 캡처 — 390px(휴대폰) · 1280px(데스크톱).

v126 캡처에 v127 확인용 컷을 더한다.
  · 고객 화면은 **개발 도구 플래그 없이** 연다(실제 배포 상태 — 대표 1명).
    선생님·관리자 화면만 v119부터 개발 도구 플래그가 필요하므로 그 두 역할만 켠다.
  · v127 확인 컷: 1280 내 정보 상단 워드마크 헤더, 내 정보 하단 링크 줄(공지사항·이용 가이드·자주 묻는 질문·약관),
    390/1280 예약 화면(상단 + 버튼 제거·CTA 하나), 390 선생님 홈 요약 카드 오른쪽 페이드,
    390 선생님 내 정보 접기 문구('정산 내역·활동 지역 2건 보기'), 390 관리자 탭바(파란 글자·아이콘 칩),
    1280 관리자 히어로-본문 정렬(1080 폭).

출력: work/ttokttok-v80/downloads/v127-shot/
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
OUT = os.path.join(ROOT, "downloads", "v127-shot")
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
    """v126 · 결제 3단계 기본 선택 = 첫 방문 평가 무료(0원) — 새 계정(?fresh=1)으로 연다."""
    open_book_sheet(pg)
    to_step3(pg, pick_p12=False)
    pg.evaluate("() => { const b = document.getElementById('bookSheetBody101'); if (b) b.scrollTop = 0; }")
    pg.wait_for_timeout(200)


def s_book_step3_p12(pg):
    """v126 · 다른 회차권 선택도 그대로 동작(12회권 1,080,000원)."""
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


def s_book_step1_dates(pg):
    """v126 · 예약 1단계 — 날짜 칩 줄이 넘칠 때 오른쪽 페이드(can-r)가 보이는지."""
    open_book_sheet(pg)
    pg.evaluate("() => document.body.click()")
    pg.wait_for_timeout(450)
    pg.evaluate("() => { const b = document.getElementById('bookSheetBody101'); if (b) b.scrollTop = 250; }")
    pg.wait_for_timeout(300)


def s_teacher_sheet_slots(pg):
    """v126 · 선생님 상세(390) — 예약 가능 시간 카드 라벨(요일 중복 제거 확인)."""
    tab(pg, "customer", "teachers", 1000)
    try:
        pg.eval_on_selector("#teacherList .teacher [data-teacher-open]", "el => el.click()")
    except Exception:
        pg.eval_on_selector("#teacherList .teacher", "el => el.click()")
    pg.wait_for_timeout(700)
    pg.evaluate("""() => { const el = document.getElementById('teacherSlots94');
        const sc = el && el.closest('.sheet-scroll, #teacherSheetBody');
        if (el && sc) sc.scrollTop = el.offsetTop - 90; }""")
    pg.wait_for_timeout(400)


def s_teacher_pane_slots(pg):
    """v126 · 선생님 상세(1280 오른쪽 패널) — 예약 가능 시간 카드 라벨."""
    tab(pg, "customer", "teachers", 1000)
    try:
        pg.eval_on_selector("#teacherList .teacher [data-teacher-open]", "el => el.click()")
    except Exception:
        pg.eval_on_selector("#teacherList .teacher", "el => el.click()")
    pg.wait_for_timeout(700)
    pg.evaluate("""() => { const p = document.getElementById('teacherPane');
        const el = document.getElementById('teacherSlots94');
        if (p && el) p.scrollTop = el.offsetTop - 70; }""")
    pg.wait_for_timeout(400)


SHOTS = [
    ("v127_01_home", s_home, False),
    ("v127_02_teachers", s_teachers, False),
    ("v127_03_booking", s_booking, False),
    ("v127_04_journal", s_journal, False),
    ("v127_05_mypage", s_mypage, False),
    ("v127_06_book_step3", s_book_step3, True),
    ("v127_23_book_step1_dates", s_book_step1_dates, False),
    ("v127_24_teacher_sheet_slots", s_teacher_sheet_slots, False),
    ("v127_07_book_step3_p12", s_book_step3_p12, True),
    ("v127_08_tp_home", s_tp_home, False),
    ("v127_09_tp_mypage", s_tp_mypage, False),
    ("v127_10_admin", s_admin, False),
    ("v127_19_offline", s_offline, False),
]
WIDE = [
    ("v127_11_1280_home", s_home, "customer"),
    ("v127_12_1280_teachers", s_teachers, "customer"),
    ("v127_13_1280_teacher_side", s_teachers_side, "customer"),
    ("v127_25_1280_teacher_pane_slots", s_teacher_pane_slots, "customer"),
    ("v127_14_1280_booking", s_booking, "customer"),
    ("v127_15_1280_journal", s_journal, "customer"),
    ("v127_16_1280_mypage", s_mypage, "customer"),
    ("v127_17_1280_admin", s_admin, "admin"),
    ("v127_20_1280_offline", s_offline, "customer"),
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
