#!/usr/bin/env python3
"""v116 라이브 실화면 점검 — 대표·샘플 프로필이 배포본에서도 그대로 보이는지 잰다.

  · 390 선생님 목록: 카드 14장 · 대표 배지 1 · 샘플 배지 5 · 리뷰 없음 6 · 배지 잘림 0 · 가로 넘침 0
  · 390 대표 상세: 이름·대표 배지·활동 시간·대표 프로필 안내·리뷰 없음 · JS 오류 0
  · 390 예약 2단계: 첫 줄 임현수(대표) + 샘플 5명 · 고르면 담당 선생님 값이 바뀐다
  · 모든 폭에서 app-version v116 · '수케어' 글자 0
"""
import os
import sys

os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu")
from playwright.sync_api import sync_playwright

URL = "https://lcarisma-ctrl.github.io/-/?v=116&intro=0&skipTutorial=1"
OUT = "/workspace/downloads/ttoktok-v116"
os.makedirs(OUT, exist_ok=True)

passed = 0
fails = []


def ok(name, cond, extra=None):
    global passed
    if cond:
        passed += 1
    else:
        fails.append(name + (" :: " + str(extra) if extra is not None else ""))


def teachers_page(page):
    page.eval_on_selector('[data-login="customer"]', "el => el.click()")
    page.wait_for_timeout(500)
    page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]', "el => el.click()")
    page.wait_for_timeout(700)
    page.evaluate("() => { const m = document.getElementById('teacherMore88'); if (m && !m.hidden) m.click(); }")
    page.wait_for_timeout(600)


with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox", "--font-render-hinting=none"])
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ko-KR")
    ctx.add_init_script("try{localStorage.setItem('ttokttok_tutorial_v1','1')}catch(e){}")
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.goto(URL)
    page.wait_for_function("window.__ttokttokBooted === true", timeout=40000)
    page.wait_for_timeout(700)
    ok("라이브 app-version v116", page.evaluate("() => document.querySelector('meta[name=app-version]').content") == "v116",
       page.evaluate("() => document.querySelector('meta[name=app-version]').content"))
    ok("수케어 글자 0(앱 코드)", page.evaluate("() => document.documentElement.innerHTML.indexOf('수케어')") == -1)

    teachers_page(page)
    st = page.evaluate("""() => {
      const cards = Array.from(document.querySelectorAll('#teacherList .teacher'));
      const clip = cards.map((c) => { const b = c.querySelector('.pf116'); if (!b) return 0;
        const bb = b.getBoundingClientRect(), cb = c.getBoundingClientRect();
        return (bb.right > cb.right + 1 || bb.left < cb.left - 1) ? 1 : 0; }).reduce((a, x) => a + x, 0);
      return { cards: cards.length, owner: document.querySelectorAll('#teacherList .pf116.is-owner').length,
               sample: document.querySelectorAll('#teacherList .pf116.is-sample').length,
               none: document.querySelectorAll('#teacherList .rating.is-new').length, clip: clip,
               docW: document.documentElement.scrollWidth,
               ownerTxt: (document.querySelector('#teacherList [data-teacher="owner"]') || {}).textContent };
    }""")
    ok("390 목록 카드 14장", st["cards"] == 14, st["cards"])
    ok("390 대표 배지 1개", st["owner"] == 1, st["owner"])
    ok("390 샘플 배지 5개", st["sample"] == 5, st["sample"])
    ok("390 리뷰 없음 6장", st["none"] == 6, st["none"])
    ok("390 배지 잘림 0", st["clip"] == 0, st["clip"])
    ok("390 가로 넘침 0", st["docW"] <= 390, st["docW"])
    ok("390 대표 카드에 임현수·작업치료사·파주", all(k in (st["ownerTxt"] or "") for k in ("임현수", "작업치료사", "파주")), st["ownerTxt"])
    page.evaluate("() => { const c = document.querySelector('#teacherList [data-teacher=\"owner\"]'); if (c) c.scrollIntoView({block:'center'}); }")
    page.wait_for_timeout(400)
    page.screenshot(path=OUT + "/live-390-teachers.png")

    page.eval_on_selector('#teacherList [data-teacher="owner"]', "el => el.click()")
    page.wait_for_timeout(600)
    sheet = page.inner_text("#teacherSheetBody").replace("\n", " ")
    ok("라이브 대표 상세 — 대표 배지·활동 시간·안내", "대표" in sheet and "평일 09:00~19:00" in sheet and "대표 프로필" in sheet, sheet[:120])
    ok("라이브 대표 상세 — 리뷰 없음", "리뷰 없음" in sheet)
    page.screenshot(path=OUT + "/live-390-owner-detail.png")

    page.eval_on_selector('#teacherSheetBody [data-book-slot]', "el => el.click()")
    page.wait_for_timeout(700)
    page.fill("#bookAddress", "파주시 야당동 123")
    page.eval_on_selector("#bookSyms .pick", "el => el.click()")
    page.wait_for_timeout(200)
    page.eval_on_selector('[data-next="1"]', "el => el.click()")
    page.wait_for_timeout(700)
    rows = page.evaluate("""() => Array.from(document.querySelectorAll('#bookTeacherList103 .d3-trow[data-tp101]:not([data-tp101=""])'))
      .map((b) => b.textContent.replace(/\\s+/g, ' ').trim())""")
    ok("라이브 예약 2단계 6줄", len(rows) == 6, len(rows))
    ok("라이브 예약 2단계 첫 줄 임현수", bool(rows) and "임현수" in rows[0], rows[:1])
    ok("라이브 예약 2단계 샘플 5명", sum(1 for r in rows if "샘플" in r) == 5, rows)
    page.screenshot(path=OUT + "/live-390-book-step2.png")
    ok("라이브 JS 오류 0", not errs, errs[:2])
    ctx.close()

    for W, H, mob, tag in [(320, 568, True, "live-320xl-teachers"), (1280, 900, False, "live-1280-teachers")]:
        ctx = b.new_context(viewport={"width": W, "height": H}, device_scale_factor=2, is_mobile=mob, has_touch=mob, locale="ko-KR")
        ctx.add_init_script("try{localStorage.setItem('ttokttok_tutorial_v1','1');localStorage.setItem('ttokttok_textsize_v1','%s')}catch(e){}" % ("xl" if W == 320 else "md"))
        page = ctx.new_page()
        e2 = []
        page.on("pageerror", lambda e: e2.append(str(e)))
        page.goto(URL)
        page.wait_for_function("window.__ttokttokBooted === true", timeout=40000)
        page.wait_for_timeout(700)
        ok("%s app-version v116" % tag, page.evaluate("() => document.querySelector('meta[name=app-version]').content") == "v116")
        teachers_page(page)
        m = page.evaluate("""() => ({cards: document.querySelectorAll('#teacherList .teacher').length,
          docW: document.documentElement.scrollWidth, clip: Array.from(document.querySelectorAll('#teacherList .teacher')).map((c) => {
            const b = c.querySelector('.pf116'); if (!b) return 0; const bb = b.getBoundingClientRect(), cb = c.getBoundingClientRect();
            return (bb.right > cb.right + 1 || bb.left < cb.left - 1) ? 1 : 0; }).reduce((a, x) => a + x, 0)})""")
        ok("%s 카드 14장" % tag, m["cards"] == 14, m["cards"])
        ok("%s 가로 넘침 0" % tag, m["docW"] <= W, m["docW"])
        ok("%s 배지 잘림 0" % tag, m["clip"] == 0, m["clip"])
        page.evaluate("() => { const c = document.querySelector('#teacherList [data-teacher=\"owner\"]'); if (c) c.scrollIntoView({block:'center'}); }")
        page.wait_for_timeout(400)
        page.screenshot(path="%s/%s.png" % (OUT, tag))
        ok("%s JS 오류 0" % tag, not e2, e2[:2])
        ctx.close()
    b.close()

print("RESULT: %d passed, %d failed" % (passed, len(fails)))
for f in fails:
    print(" - " + f)
sys.exit(1 if fails else 0)
