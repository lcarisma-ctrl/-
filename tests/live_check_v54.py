#!/usr/bin/env python3
"""v54 라이브 확인 — 배포된 https://lcarisma-ctrl.github.io/-/?v=54 에서 v54의 핵심을 다시 잰다."""
import os
import sys

os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu")
from playwright.sync_api import sync_playwright

URL = "https://lcarisma-ctrl.github.io/-/?v=54&intro=0"
passed, failed = 0, 0
fails = []


def ok(name, cond, extra=""):
    global passed, failed
    if cond:
        passed += 1
        print("  ✓ " + name)
    else:
        failed += 1
        fails.append(name)
        print("  ✗ " + name + (" :: " + str(extra) if extra else ""))


def main():
    with sync_playwright() as p:
        br = p.chromium.launch(args=["--no-sandbox", "--font-render-hinting=none"])
        ctx = br.new_context(viewport={"width": 320, "height": 568}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ko-KR")
        ctx.add_init_script("try{localStorage.setItem('ttokttok_textsize_v1','xl')}catch(e){}")
        page = ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        page.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
        page.goto(URL, wait_until="domcontentloaded", timeout=45000)
        page.wait_for_function("window.__ttokttokBooted === true", timeout=30000)
        page.wait_for_timeout(600)
        ok("라이브 부팅·버전 v54", page.evaluate("() => document.querySelector('meta[name=app-version]').content") == "v54",
           page.evaluate("() => document.querySelector('meta[name=app-version]').content"))
        page.eval_on_selector('[data-login="demo"]', "el => el.click()")
        page.wait_for_timeout(500)

        # 1) 예약 1단계 — 상자는 첫 문제 칸 바로 위
        page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="booking"]', "el => el.click()")
        page.wait_for_timeout(500)
        page.eval_on_selector('[data-next="1"]', "el => el.click()")
        page.wait_for_timeout(900)
        m = page.evaluate("""() => { const b = document.querySelector('#wstep-1 .form-alert');
          const f = document.getElementById('f-bookProvince'); const bb = b.getBoundingClientRect(), fb = f.getBoundingClientRect();
          return { top: Math.round(bb.top), bottom: Math.round(bb.bottom), fTop: Math.round(fb.top), fBottom: Math.round(fb.bottom),
                   next: b.nextElementSibling ? b.nextElementSibling.id : '', focus: document.activeElement.id,
                   vh: innerHeight, over: document.documentElement.scrollWidth - document.documentElement.clientWidth }; }""")
        ok("1단계 상자가 시·도 칸 바로 앞", m["next"] == "f-bookProvince", m)
        ok("상자·첫 칸 8~24px", 8 <= (m["fTop"] - m["bottom"]) <= 24, m)
        ok("첫 칸이 화면 안(아래끝)", m["fBottom"] <= m["vh"], m)
        ok("초점은 첫 칸", m["focus"] == "bookProvince", m)
        ok("가로 넘침 0", m["over"] <= 0, m["over"])

        # 2) 결제 — 첫 칸이 화면 밖이던 자리(752px)가 화면 안으로
        page.evaluate("""() => { const p = document.getElementById('bookProvince'); p.value = p.options[1].value; p.dispatchEvent(new Event('change',{bubbles:true}));
          const d = document.getElementById('bookDistrict'); d.value = d.options[1].value; d.dispatchEvent(new Event('change',{bubbles:true}));
          const a = document.getElementById('bookAddress'); a.value = '대치동 123-4'; a.dispatchEvent(new Event('input',{bubbles:true}));
          document.querySelector('#bookSyms .pick').click(); }""")
        page.wait_for_timeout(240)
        page.eval_on_selector('[data-next="1"]', "el => el.click()")
        page.wait_for_timeout(500)
        page.evaluate("() => document.querySelector('#bookDates .date-chip').click()")
        page.wait_for_timeout(200)
        page.evaluate("() => { const b = document.querySelector('#bookSlots button:not([disabled])'); if (b) b.click(); }")
        page.wait_for_timeout(180)
        page.eval_on_selector('[data-next="2"]', "el => el.click()")
        page.wait_for_timeout(360)
        page.eval_on_selector('#passList [data-pass]:not([data-pass="eval"])', "el => el.click()")
        page.wait_for_timeout(220)
        page.eval_on_selector('[data-next="3"]', "el => el.click()")
        page.wait_for_timeout(560)
        page.eval_on_selector('#payBtn', "el => el.click()")
        page.wait_for_timeout(900)
        pay = page.evaluate("""() => { const b = document.querySelector('#wstep-4 .form-alert');
          const f = document.getElementById('f-bookName'); const bb = b.getBoundingClientRect(), fb = f.getBoundingClientRect();
          return { next: b.nextElementSibling ? b.nextElementSibling.id : '', gap: Math.round(fb.top - bb.bottom),
                   fTop: Math.round(fb.top), fBottom: Math.round(fb.bottom), vh: innerHeight }; }""")
        ok("결제 상자가 예약자 이름 바로 앞", pay["next"] == "f-bookName", pay)
        ok("결제 첫 칸이 화면 안", 8 <= pay["gap"] <= 120 and pay["fBottom"] <= pay["vh"], pay)
        page.screenshot(path="/workspace/work/ttokttok-ci-push/preview/live_v54_pay_alert.png")

        # 3) 320 아주 크게 선생님 카드 태그 한 줄
        page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]', "el => el.click()")
        page.wait_for_timeout(900)
        tg = page.evaluate("""() => { const c = document.querySelector('#teacherList .teacher'); const row = c.querySelector('.t-tags');
          const tags = [...row.querySelectorAll('.tag')];
          return { cardH: Math.round(c.getBoundingClientRect().height), rows: new Set(tags.map(t => Math.round(t.getBoundingClientRect().top))).size,
                   sw: row.scrollWidth, cw: row.clientWidth, over: document.documentElement.scrollWidth - document.documentElement.clientWidth }; }""")
        ok("선생님 카드 태그 한 줄", tg["rows"] == 1, tg)
        ok("카드 높이 ≤400px", tg["cardH"] <= 400, tg["cardH"])
        ok("태그 줄은 가로 스크롤", tg["sw"] > tg["cw"], tg)
        ok("가로 넘침 0", tg["over"] <= 0, tg["over"])
        ok("페이지 오류 0", not errs, errs[:2])
        ctx.close()
        br.close()
    print("\nLIVE v54: %d 통과 / %d 실패" % (passed, len(fails)))
    if fails:
        for f in fails:
            print("  -", f)
        sys.exit(1)


if __name__ == "__main__":
    main()
