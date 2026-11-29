#!/usr/bin/env python3
"""v53 라이브 확인 — 배포된 https://lcarisma-ctrl.github.io/-/?v=53 에서 v53의 핵심을 다시 잰다."""
import os
import sys

os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu")
from playwright.sync_api import sync_playwright

URL = "https://lcarisma-ctrl.github.io/-/?v=53&intro=0"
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
        ctx = br.new_context(viewport={"width": 320, "height": 568}, device_scale_factor=2, is_mobile=False, has_touch=True, locale="ko-KR")
        ctx.add_init_script("try{localStorage.setItem('ttokttok_textsize_v1','xl')}catch(e){}")
        page = ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        page.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
        page.goto(URL, wait_until="domcontentloaded", timeout=45000)
        page.wait_for_function("window.__ttokttokBooted === true", timeout=30000)
        page.wait_for_timeout(600)
        ok("라이브 부팅·버전 v53", page.evaluate("() => document.querySelector('meta[name=app-version]').content") == "v53",
           page.evaluate("() => document.querySelector('meta[name=app-version]').content"))
        page.eval_on_selector('[data-login="demo"]', "el => el.click()")
        page.wait_for_timeout(500)
        page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]', "el => el.click()")
        page.wait_for_timeout(700)
        card = page.evaluate("""() => { const c = document.querySelector('#teacherList .teacher');
          const h = c.querySelector('.t-head').getBoundingClientRect(); const r = c.querySelector('.rating').getBoundingClientRect();
          return {h: Math.round(c.getBoundingClientRect().height), headW: Math.round(h.width),
                  below: r.y >= h.y + h.height - 8, docOver: document.documentElement.scrollWidth - document.documentElement.clientWidth}; }""")
        ok("320 아주 크게 카드 높이 ≤440", card["h"] <= 440, card["h"])
        ok("320 아주 크게 이름 칸 ≥120", card["headW"] >= 120, card["headW"])
        ok("평점은 아래 줄", card["below"], card)
        ok("가로 넘침 0", card["docOver"] <= 0, card["docOver"])
        page.screenshot(path="/workspace/work/ttokttok-ci-push/preview/live_v53_320_xl_card.png")

        # 이름 띠
        page.eval_on_selector("#teacherList .t-open", "el => el.click()")
        page.wait_for_timeout(700)
        page.evaluate("() => { const s = document.querySelector('.sheet-backdrop.is-open .sheet-scroll'); s.scrollTop = 420; s.dispatchEvent(new Event('scroll', {bubbles:true})); }")
        page.wait_for_timeout(500)
        mini = page.evaluate("""() => { const sc = document.querySelector('.sheet-backdrop.is-open .sheet-scroll');
          const m = sc.querySelector('.sheet-mini'), b = m.querySelector('b'), s = m.querySelector('span');
          const close = m.closest('.sheet').querySelector('.sheet-close-top'); const r = (e) => e.getBoundingClientRect();
          const lh = (e) => parseFloat(getComputedStyle(e).lineHeight) || parseFloat(getComputedStyle(e).fontSize) * 1.4;
          return {on: m.classList.contains('is-on'), bl: Math.round(r(b).height / lh(b)), sl: Math.round(r(s).height / lh(s)),
                  right: Math.round(Math.max(r(b).right, r(s).right)), close: Math.round(r(close).left)}; }""")
        ok("이름 띠 표시·한 줄", mini["on"] and mini["bl"] == 1 and mini["sl"] == 1, mini)
        ok("이름 띠가 닫기 버튼을 침범하지 않음", mini["right"] <= mini["close"] + 1, mini)
        page.screenshot(path="/workspace/work/ttokttok-ci-push/preview/live_v53_320_xl_mini.png")
        page.keyboard.press("Escape")
        page.wait_for_timeout(400)

        # 알림함 머리말
        page.evaluate("() => { document.getElementById('tpNotiSheet').classList.add('is-open'); }")
        page.wait_for_timeout(500)
        head = page.evaluate("""() => { const row = document.querySelector('#tpNotiSheet .sheet-head-row');
          const b = row.querySelector('.sec-link'), t = row.querySelector('.sheet-title');
          const close = document.querySelector('#tpNotiSheet .sheet-close-top'); const r = (e) => e.getBoundingClientRect();
          return {rowH: Math.round(r(row).height), below: r(b).top > r(t).bottom, rightGap: Math.round(r(row).right - r(b).right),
                  btnRight: Math.round(r(b).right), closeLeft: Math.round(r(close).left)}; }""")
        ok("알림함 '모두 읽음' 둘째 줄 오른쪽", head["below"] and head["rightGap"] <= 70, head)
        ok("알림함 버튼이 닫기 버튼을 침범하지 않음", head["btnRight"] <= head["closeLeft"] + 1, head)
        page.screenshot(path="/workspace/work/ttokttok-ci-push/preview/live_v53_320_xl_notif.png")
        page.keyboard.press("Escape")
        page.wait_for_timeout(400)

        # 여러 칸 안내
        page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="booking"]', "el => el.click()")
        page.wait_for_timeout(600)
        page.eval_on_selector('[data-next="1"]', "el => el.click()")
        page.wait_for_timeout(1200)
        st = page.evaluate("""() => { const s = window.__ttokttokFormAlert53.state();
          const b = document.querySelector('#wstep-1 > .form-alert'); const r = b.getBoundingClientRect();
          return {s, toast: document.getElementById('toast').textContent, focus: document.activeElement.id,
                  top: Math.round(r.top), chips: [...b.querySelectorAll('li button')].map((x) => x.textContent)}; }""")
        ok("안내 상자 4항목", st["s"]["open"] and st["chips"] == ["시·도", "시·군·구", "방문 주소", "불편한 부위"], st["chips"])
        ok("토스트 '필수 4곳'", "필수 4곳" in st["toast"], st["toast"])
        ok("첫 칸 초점 유지", st["focus"] == "bookProvince", st["focus"])
        ok("안내 상자가 화면 안", 0 <= st["top"] < 284, st["top"])
        page.screenshot(path="/workspace/work/ttokttok-ci-push/preview/live_v53_320_xl_alert.png")
        ok("라이브 오류 0", not errs, errs[:2])
        br.close()
    print("\nRESULT: %d passed, %d failed" % (passed, failed))
    if fails:
        print("FAILURES:", fails)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
