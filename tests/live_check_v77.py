#!/usr/bin/env python3
"""v77 · 배포본(또는 로컬 빌드) 실브라우저 확인 — 마감 9차.

  · 예약 1단계: 수도권 안내 · 부산 선택 시 오픈 알림 상자 · 알림 신청 완료 · 서울이면 숨김
  · 768·1280: 회차권 두 열 · 금액이 가까움
  · 1024·1280: 1단계 시·도/시·군·구 같은 줄
  · 선생님 카드 꼬리 가능 시간 · 시트 지역 태그 · 권역 칩 '수도권'
  · app-version v77 · 가로 넘침 0 · 단가·시드 불변

실행:
  python3 tests/live_check_v77.py                       # 로컬 index.html
  python3 tests/live_check_v77.py "https://…/?v=77"     # 라이브
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB

from playwright.sync_api import sync_playwright  # noqa: E402

LIVE = sys.argv[1] if len(sys.argv) > 1 else None
TAG = "live" if LIVE else "local"
URL = LIVE or ("file://" + os.path.join(ROOT, "index.html") + "?intro=0&skipTutorial=1&auth=demo")
SHOT = os.path.join("/workspace/downloads", "ttokttok-v77")
os.makedirs(SHOT, exist_ok=True)

passed, failed, failures = 0, 0, []


def ok(name, cond, extra=""):
    global passed, failed
    if cond:
        passed += 1
        print("  ✓ [" + TAG + "] " + name)
    else:
        failed += 1
        failures.append(name + (" :: " + str(extra) if extra else ""))
        print("  ✗ [" + TAG + "] " + name + (" :: " + str(extra) if extra else ""))


def main():
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])

        def make(w, h, mob):
            ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=1,
                                is_mobile=mob, has_touch=mob, locale="ko-KR")
            ctx.add_init_script("try{localStorage.setItem('ttokttok_theme_v1','light');"
                                "localStorage.setItem('ttokttok_textsize_v1','md');"
                                "localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}")
            page = ctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            return ctx, page, errs

        def over(page):
            return page.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")

        # 1) 390 — 1단계 안내·부산 상자·알림
        ctx, page, errs = make(390, 844, True)
        page.goto(URL)
        page.wait_for_function("window.__ttokttokBooted === true", timeout=30000)
        page.wait_for_timeout(300)
        meta = page.eval_on_selector("meta[name=app-version]", "el => el.content")
        ok("app-version v77 이상", meta in ("v77", "v78"), meta)
        page.eval_on_selector('[data-login="customer"]', "el => el.click()")
        page.wait_for_timeout(1800)
        page.eval_on_selector('.tabbtn[data-tab="booking"]', "el => el.click()")
        page.wait_for_timeout(600)
        ok("1단계 수도권 안내", "수도권(서울·경기·인천)" in page.inner_text("#bookScopeLead"))
        page.select_option("#bookProvince", "부산")
        page.wait_for_timeout(700)
        st = page.evaluate("() => window.__ttokttokModel.bookScope()")
        ok("부산 → 오픈 알림 상자", st["note"] is True and "부산은 선생님을 모으고 있어요" in st["title"], st)
        page.screenshot(path=os.path.join(SHOT, "v77_live_390_book1_busan.png"))
        page.tap("#bookScopeNotify")
        page.wait_for_timeout(350)
        st2 = page.evaluate("() => window.__ttokttokModel.bookScope()")
        ok("알림 신청 완료", "알림 신청 완료" in st2["button"] and st2["disabled"] is True, st2["button"])
        page.select_option("#bookProvince", "서울")
        page.wait_for_timeout(400)
        ok("서울 → 상자 숨김", page.evaluate("() => window.__ttokttokModel.bookScope().note") is False)
        ok("390 넘침 0", over(page) <= 0, over(page))
        ok("390 JS 오류 0", not errs, errs[:2])
        ctx.close()

        # 2) 768·1280 — 회차권 두 열
        for (w, h) in ((768, 1024), (1280, 900)):
            ctx, page, errs = make(w, h, False)
            page.goto(URL)
            page.wait_for_function("window.__ttokttokBooted === true", timeout=30000)
            page.wait_for_timeout(300)
            page.eval_on_selector('[data-login="customer"]', "el => el.click()")
            page.wait_for_timeout(1800)
            page.eval_on_selector('.tabbtn[data-tab="booking"]', "el => el.click()")
            page.wait_for_timeout(500)
            page.eval_on_selector('#provinceQuick [data-prov="서울"]', "el => el.click()")
            page.wait_for_timeout(160)
            page.select_option("#bookDistrict", "강남구")
            page.fill("#bookAddress", "대치동 123-4, 101동 1203호")
            page.eval_on_selector('#bookSyms [data-val="뇌졸중·편마비"]', "el => el.click()")
            page.eval_on_selector('[data-next="1"]', "el => el.click()")
            page.wait_for_timeout(450)
            page.eval_on_selector("#bookDates .date-chip", "el => el.click()")
            page.wait_for_timeout(160)
            page.eval_on_selector("#bookSlots .slot:not([disabled])", "el => el.click()")
            page.eval_on_selector('[data-next="2"]', "el => el.click()")
            page.wait_for_timeout(600)
            g = page.evaluate("""() => {
              const cs = getComputedStyle(document.querySelector('#passList'));
              const cards = [...document.querySelectorAll('#passList .pass')].map((c) => {
                const r = c.getBoundingClientRect(); const p = c.querySelector('.pass-price b');
                return { top: Math.round(r.top), w: Math.round(r.width), left: Math.round(r.left),
                         gap: p ? Math.round(p.getBoundingClientRect().left - r.left) : null };
              });
              return { display: cs.display, cols: cs.gridTemplateColumns.split(' ').filter(Boolean).length, cards };
            }""")
            ok("%d 회차권 두 열" % w, g["display"] == "grid" and g["cols"] == 2, g)
            ok("%d 금액이 가까움(≤330)" % w, all(c["gap"] is not None and c["gap"] <= 330 for c in g["cards"]),
               [c["gap"] for c in g["cards"]])
            ok("%d 넘침 0" % w, over(page) <= 0, over(page))
            page.screenshot(path=os.path.join(SHOT, "v77_live_%d_book3.png" % w))
            ctx.close()

        # 3) 1280 — 1단계 두 열 · 카드/시트 태그
        ctx, page, errs = make(1280, 900, False)
        page.goto(URL)
        page.wait_for_function("window.__ttokttokBooted === true", timeout=30000)
        page.wait_for_timeout(300)
        page.eval_on_selector('[data-login="customer"]', "el => el.click()")
        page.wait_for_timeout(1800)
        page.eval_on_selector('.tabbtn[data-tab="booking"]', "el => el.click()")
        page.wait_for_timeout(500)
        box = page.evaluate("""() => {
          const r = (id) => { const el = document.getElementById(id); const b = el.getBoundingClientRect();
            return { top: Math.round(b.top), left: Math.round(b.left) }; };
          return { prov: r('f-bookProvince'), dist: r('f-bookDistrict'),
                   h: Math.round(document.querySelector('#bookingWizard').getBoundingClientRect().height) };
        }""")
        ok("1280 1단계 두 열", abs(box["prov"]["top"] - box["dist"]["top"]) <= 2 and box["dist"]["left"] > box["prov"]["left"] + 100, box)
        ok("1280 마법사 820px 이하", box["h"] <= 820, box["h"])
        page.screenshot(path=os.path.join(SHOT, "v77_live_1280_book1.png"))
        page.eval_on_selector('.tabbtn[data-tab="teachers"]', "el => el.click()")
        page.wait_for_timeout(900)
        foot = page.eval_on_selector("#teacherList .teacher .t-avail", "el => el.textContent.trim()")
        ok("카드 꼬리 가능 시간", "월·수·금" in foot and "1회 60분" in foot, foot)
        ok("권역 칩 '수도권'", page.eval_on_selector('#regionFilters [data-reg="수도권"]', "el => el.textContent.trim()") == "수도권")
        page.eval_on_selector("#teacherList .teacher [data-teacher-open]", "el => el.click()")
        page.wait_for_timeout(700)
        rt = page.evaluate("() => [...document.querySelectorAll('#teacherRegionTags .tag')].map(t => t.textContent.trim())")
        ok("시트 지역 태그", rt == ["수도권", "강남구", "서초구"], rt)
        ok("1280 넘침 0", over(page) <= 0, over(page))
        ok("1280 JS 오류 0", not errs, errs[:2])
        page.screenshot(path=os.path.join(SHOT, "v77_live_1280_teachers.png"))
        ctx.close()

        # 4) 정책 값
        ctx, page, errs = make(390, 844, True)
        page.goto(URL)
        page.wait_for_function("window.__ttokttokBooted === true", timeout=30000)
        page.wait_for_timeout(300)
        page.eval_on_selector('[data-login="customer"]', "el => el.click()")
        page.wait_for_timeout(1600)
        src = page.content()
        ok("회당 90,000원·선생님 70,000원", "90,000원" in src and "70,000원" in src)
        ok("수수료 22.2%·D+3·말일", "22.2%" in src and "D+3" in src and "말일" in src)
        ok("시드 TT-261021-7302", "TT-261021-7302" in src)
        ctx.close()
        b.close()
    print("\nRESULT: %d passed, %d failed" % (passed, failed))
    if failures:
        print("FAILURES:")
        for f in failures:
            print(" - " + f)
        sys.exit(1)


if __name__ == "__main__":
    main()
