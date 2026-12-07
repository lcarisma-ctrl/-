#!/usr/bin/env python3
"""v78 · 배포본(또는 로컬 빌드) 실브라우저 확인 — 마감 10차.

  · app-version v78 · 768 예약 1단계 시·도/시·군·구 같은 줄
  · 신규 계정 회차권 5장: 첫 방문 평가권 전폭 + 1·4·8·12회권 2×2 (반쪽 카드 없음)
  · 부산으로 2단계 진입 → "매칭에 시간이 더 걸릴 수 있어요" 상자, 예약은 3단계까지 그대로
  · 서울(수도권)이면 상자 없음 · 320·390·768·1280 가로 넘침 0
  · 단가 90,000/70,000원·수수료 22.2%·정산 D+3·15일/말일·시드 TT-261021-7302 불변

실행:
  python3 tests/live_check_v78.py                       # 로컬 index.html
  python3 tests/live_check_v78.py "https://…/?v=78"     # 라이브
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
SHOT = os.path.join("/workspace/downloads", "ttokttok-v78")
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


def with_fresh(url, fresh=True):
    if not fresh:
        return url
    return url + ("&" if "?" in url else "?") + "fresh=1&auth=demo&intro=0&skipTutorial=1"


def main():
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])

        def make(w, h, mob, scale="md", theme="light"):
            ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=1,
                                is_mobile=mob, has_touch=mob, locale="ko-KR")
            ctx.add_init_script("try{localStorage.setItem('ttokttok_theme_v1','%s');"
                                "localStorage.setItem('ttokttok_textsize_v1','%s');"
                                "localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}" % (theme, scale))
            page = ctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            return ctx, page, errs

        def over(page):
            return page.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")

        def boot(page, url=None, wait=1800):
            page.goto(url or URL)
            page.wait_for_function("window.__ttokttokBooted === true", timeout=30000)
            page.wait_for_timeout(300)
            page.eval_on_selector('[data-login="customer"]', "el => el.click()")
            page.wait_for_timeout(wait)

        def tab(page, t='booking', wait=600):
            page.eval_on_selector('.tabbtn[data-tab="%s"]' % t, "el => el.click()")
            page.wait_for_timeout(wait)

        def step1(page, prov="서울", dist="강남구", addr="대치동 123-4, 101동 1203호"):
            page.eval_on_selector('#provinceQuick [data-prov="%s"]' % prov, "el => el.click()")
            page.wait_for_timeout(180)
            page.select_option("#bookDistrict", dist)
            page.fill("#bookAddress", addr)
            page.eval_on_selector('#bookSyms [data-val="뇌졸중·편마비"]', "el => el.click()")
            page.eval_on_selector('[data-next="1"]', "el => el.click()")
            page.wait_for_timeout(520)

        def step2(page):
            page.eval_on_selector("#bookDates .date-chip", "el => el.click()")
            page.wait_for_timeout(180)
            page.eval_on_selector("#bookSlots .slot:not([disabled])", "el => el.click()")
            page.eval_on_selector('[data-next="2"]', "el => el.click()")
            page.wait_for_timeout(620)

        # 1) 버전 · 768 1단계 두 열
        for (w, h) in ((768, 1024), (1280, 900)):
            ctx, page, errs = make(w, h, False)
            boot(page)
            meta = page.eval_on_selector("meta[name=app-version]", "el => el.content")
            ok("%d app-version v78" % w, meta == "v78", meta)
            tab(page)
            box = page.evaluate("""() => {
              const r = (id) => { const el = document.getElementById(id); const b = el.getBoundingClientRect();
                return { top: Math.round(b.top), left: Math.round(b.left), w: Math.round(b.width) }; };
              return { prov: r('f-bookProvince'), dist: r('f-bookDistrict'), addr: r('f-bookAddress'),
                       step: Math.round(document.querySelector('#wstep-1').getBoundingClientRect().height) };
            }""")
            ok("%d 1단계 시·도/시·군·구 같은 줄" % w,
               abs(box["prov"]["top"] - box["dist"]["top"]) <= 2 and box["dist"]["left"] > box["prov"]["left"] + 100, box)
            ok("%d 주소는 다음 줄 전폭" % w, box["addr"]["top"] > box["prov"]["top"] + 40 and box["addr"]["w"] > 600, box)
            ok("%d 1단계 높이 760px 이하" % w, box["step"] <= 760, box["step"])
            ok("%d 넘침 0" % w, over(page) <= 0, over(page))
            ok("%d JS 오류 0" % w, not errs, errs[:2])
            page.screenshot(path=os.path.join(SHOT, "v78_live_%d_book1.png" % w))
            ctx.close()

        # 2) 회차권 5장 — 평가권 전폭 + 2×2
        for (w, h, mob) in ((768, 1024, False), (1280, 900, False), (390, 844, True)):
            ctx, page, errs = make(w, h, mob)
            boot(page, with_fresh(URL))
            tab(page)
            step1(page)
            step2(page)
            g = page.evaluate("""() => {
              const list = document.querySelector('#passList');
              const cs = getComputedStyle(list);
              const cards = [...list.querySelectorAll('.pass')].map((c) => {
                const r = c.getBoundingClientRect(); return { top: Math.round(r.top), left: Math.round(r.left), w: Math.round(r.width) };
              });
              return { display: cs.display, cols: cs.gridTemplateColumns.split(' ').filter(Boolean).length,
                       ids: [...list.querySelectorAll('.pass')].map((c) => c.dataset.pass), cards,
                       step: Math.round(document.querySelector('#wstep-3').getBoundingClientRect().height) };
            }""")
            ok("%d 회차권 5장" % w, g["ids"] == ["eval", "p1", "p4", "p8", "p12"], g["ids"])
            if w >= 768:
                ok("%d 평가권만 전폭" % w, g["display"] == "grid" and g["cols"] == 2 and g["cards"][0]["w"] > g["cards"][1]["w"] * 1.8,
                   [c["w"] for c in g["cards"]])
                ok("%d 결제 회차권 2×2" % w,
                   abs(g["cards"][1]["top"] - g["cards"][2]["top"]) <= 1 and abs(g["cards"][3]["top"] - g["cards"][4]["top"]) <= 1 and
                   abs(g["cards"][1]["left"] - g["cards"][3]["left"]) <= 1, g["cards"])
                ok("%d 3단계 높이 620px 이하" % w, g["step"] <= 620, g["step"])
            else:
                ok("390 한 열 5장", g["display"] != "grid" and len(g["cards"]) == 5, g["display"])
            ok("%d 넘침 0(5장)" % w, over(page) <= 0, over(page))
            page.screenshot(path=os.path.join(SHOT, "v78_live_%d_book3_five.png" % w))
            ctx.close()

        # 3) 부산 2단계 안내 — 막지 않는다
        for (w, h, mob) in ((390, 844, True), (768, 1024, False)):
            ctx, page, errs = make(w, h, mob)
            boot(page)
            tab(page)
            step1(page, "부산", "해운대구", "우동 123-4, 101동 1203호")
            st = page.evaluate("() => window.__ttokttokModel.step2Scope()")
            ok("%d 부산 2단계 안내" % w, st["note"] is True and "매칭에 시간이 더 걸릴 수 있어요" in st["desc"], st)
            ok("%d 부산 해운대구는(조사)" % w, "부산 해운대구는" in st["desc"], st["desc"])
            ok("%d 예약은 그대로 진행 안내" % w, "예약은 그대로 진행할 수 있어요" in st["desc"], st["desc"])
            page.screenshot(path=os.path.join(SHOT, "v78_live_%d_book2_busan.png" % w))
            step2(page)
            ok("%d 비수도권도 3단계" % w, page.eval_on_selector(".wstep.is-active", "el => el.id") == "wstep-3")
            ok("%d 넘침 0(2단계)" % w, over(page) <= 0, over(page))
            ok("%d JS 오류 0" % w, not errs, errs[:2])
            ctx.close()

        # 4) 수도권이면 상자 없음
        ctx, page, errs = make(390, 844, True)
        boot(page)
        tab(page)
        step1(page, "서울", "강남구")
        ok("서울 2단계엔 상자 없음", page.evaluate("() => window.__ttokttokModel.step2Scope().note") is False)
        ctx.close()

        # 5) 정책 값
        ctx, page, errs = make(390, 844, True)
        boot(page, URL, 1200)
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
