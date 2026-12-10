#!/usr/bin/env python3
"""v95 · 390px 전 화면 스크롤 길이 실측(v94와 같은 화면·같은 순서).

보호자 · 선생님 · 관리자 · 둘러보기 화면을 실제로 열어 문서 높이(스크롤 길이)를 잰다.
결과는 tests/_logs/measure_v95.json 에 남기고, v94 보고서·DESIGN-v94.md의 표에 쓴다.

실행: cd tests && python3 _v94_measure.py [index.html]
"""
import json
import os
import sys

LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB
from playwright.sync_api import sync_playwright  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILE = sys.argv[1] if len(sys.argv) > 1 else "index.html"
URL = "file://" + os.path.join(ROOT, FILE) + "?auth=demo&intro=0&skipTutorial=1"
OUT = os.path.join(ROOT, "tests", "_logs", "measure_v95.json")
os.makedirs(os.path.dirname(OUT), exist_ok=True)


def doc(pg):
    return pg.evaluate("""() => {
      const s = document.querySelector('.screen.is-active');
      return { scroll: Math.round(s ? s.getBoundingClientRect().height : document.documentElement.scrollHeight),
               doc: document.documentElement.scrollHeight, win: window.innerHeight };
    }""")


def run():
    out = {}
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])

        def page(width=390, height=844):
            ctx = b.new_context(viewport={"width": width, "height": height}, device_scale_factor=2,
                                is_mobile=True, has_touch=True, locale="ko-KR")
            pg = ctx.new_page()
            pg.goto(URL)
            pg.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
            pg.wait_for_timeout(600)
            return ctx, pg

        # 게이트
        ctx, pg = page()
        pg.evaluate("() => { const g = document.getElementById('entryGate'); if (g) g.classList.add('is-open'); }")
        pg.wait_for_timeout(250)
        out["gate"] = doc(pg)
        pg.eval_on_selector('[data-login="customer"]', "el => el.click()")
        pg.wait_for_timeout(800)
        out["home"] = doc(pg)
        pg.eval_on_selector("#h81More", "el => el.click()")
        pg.wait_for_timeout(400)
        out["home_full"] = doc(pg)

        # 선생님 찾기
        pg.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]', "el => el.click()")
        pg.wait_for_timeout(900)
        out["teachers"] = doc(pg)
        out["teachers_cards"] = pg.evaluate("() => [...document.querySelectorAll('#teacherList .teacher')].slice(0, 6).map(c => Math.round(c.getBoundingClientRect().height))")
        out["teachers_count"] = pg.evaluate("() => document.querySelectorAll('#teacherList .teacher').length")
        # 상세 시트
        pg.eval_on_selector("#teacherList [data-teacher-open]", "el => el.click()")
        pg.wait_for_timeout(600)
        out["teacher_sheet"] = pg.evaluate("() => { const s = document.querySelector('#teacherSheet .sheet-scroll'); return s ? {h: Math.round(s.getBoundingClientRect().height), scroll: s.scrollHeight} : null }")
        pg.evaluate("() => { const x = document.querySelector('#teacherSheet [data-teacher-close]'); if (x) x.click(); }")
        pg.wait_for_timeout(300)

        # 예약 1~4단계
        pg.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="booking"]', "el => el.click()")
        pg.wait_for_timeout(700)
        out["book1"] = doc(pg)
        # 증상 선택 후 다음
        pg.evaluate("() => { const c = document.querySelector('#booking [data-sym], #symChips [data-sym]'); if (c) c.click(); }")
        pg.wait_for_timeout(200)

        # 일지
        pg.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="journal"]', "el => el.click()")
        pg.wait_for_timeout(700)
        out["journal"] = doc(pg)

        # 내 정보
        pg.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="mypage"]', "el => el.click()")
        pg.wait_for_timeout(600)
        out["mypage"] = doc(pg)

        # 방문 일정(예약 내역)
        pg.eval_on_selector("#mpBookLink", "el => el.click()")
        pg.wait_for_timeout(500)
        out["booking_list"] = doc(pg)
        ctx.close()

        # 선생님 역할
        ctx, pg = page()
        pg.eval_on_selector('[data-login="therapist"]', "el => el.click()")
        pg.wait_for_timeout(900)
        out["tp_home"] = doc(pg)
        pg.eval_on_selector('.tabbar[data-mode="therapist"] [data-tab="tp-schedule"]', "el => el.click()")
        pg.wait_for_timeout(700)
        out["tp_schedule"] = doc(pg)
        pg.eval_on_selector('.tabbar[data-mode="therapist"] [data-tab="tp-journal"]', "el => el.click()")
        pg.wait_for_timeout(600)
        out["tp_journal"] = doc(pg)
        pg.eval_on_selector('.tabbar[data-mode="therapist"] [data-tab="tp-settle"]', "el => el.click()")
        pg.wait_for_timeout(600)
        out["tp_settle"] = doc(pg)
        pg.eval_on_selector('.tabbar[data-mode="therapist"] [data-tab="tp-mypage"]', "el => el.click()")
        pg.wait_for_timeout(600)
        out["tp_mypage"] = doc(pg)
        ctx.close()

        # 관리자
        ctx, pg = page()
        pg.eval_on_selector('[data-login="admin"]', "el => el.click()")
        pg.wait_for_timeout(900)
        out["admin_today"] = doc(pg)
        for tab in ("sched", "settle", "cs", "tools"):
            try:
                pg.eval_on_selector('[data-s88="admin:%s"]' % tab, "el => el.click()")
                pg.wait_for_timeout(500)
                out["admin_" + tab] = doc(pg)
            except Exception as e:  # noqa: BLE001
                out["admin_" + tab] = {"error": str(e)[:120]}
        ctx.close()

        # 둘러보기
        ctx, pg = page()
        pg.eval_on_selector('[data-login="demo"]', "el => el.click()")
        pg.wait_for_timeout(700)
        out["guest_home"] = doc(pg)
        pg.eval_on_selector('.tabbar[data-mode="customer"] [data-tab="teachers"]', "el => el.click()")
        pg.wait_for_timeout(800)
        out["guest_teachers"] = doc(pg)
        ctx.close()

        # 선생님 지원(파트너)
        ctx, pg = page()
        try:
            pg.eval_on_selector('[data-login="customer"]', "el => el.click()")
            pg.wait_for_timeout(600)
            pg.evaluate("() => { const a = document.querySelector('[data-open-partner], #partnerOpen, a[href=\"#partner\"]'); if (a) a.click(); }")
            pg.wait_for_timeout(500)
            out["partner"] = doc(pg)
        except Exception as e:  # noqa: BLE001
            out["partner"] = {"error": str(e)[:120]}
        ctx.close()
        b.close()
    return out


if __name__ == "__main__":
    res = run()
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    print(json.dumps(res, ensure_ascii=False, indent=1))
