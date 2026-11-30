#!/usr/bin/env python3
"""
똑똑쌤 v57 라이브 확인 — 배포된 https://lcarisma-ctrl.github.io/-/?v=57
· 튜토리얼 2·3단계 선택 알약(0px 아님·고른 칸과 일치), 단계 제목 줄, 로그인 토스트, 세로/가로 스와이프,
  설정 시트 알약·리사이즈·글자 크기 변경·Escape 초점 복귀, 오류 0.
· 실행: python3 tests/live_check_v57.py   (스크린샷 preview/live_v57_*.png)
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB + (":" + os.environ["LD_LIBRARY_PATH"] if os.environ.get("LD_LIBRARY_PATH") else "")
from playwright.sync_api import sync_playwright

LIVE = "https://lcarisma-ctrl.github.io/-/?v=57"
SHOT = os.path.join(ROOT, "preview")
passed = failed = 0
fails = []


def ok(name, cond, extra=""):
    global passed, failed
    if cond:
        passed += 1
        print("  ✓ " + name)
    else:
        failed += 1
        fails.append(name + (" :: " + str(extra) if extra else ""))
        print("  ✗ " + name + (" :: " + str(extra) if extra else ""))


def shot(page, name):
    page.screenshot(path=os.path.join(SHOT, "live_v57_%s.png" % name))


def near(v, lim=1.6):
    return v is not None and abs(v) <= lim


def main():
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox", "--font-render-hinting=none"])
        ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                            is_mobile=True, has_touch=True, locale="ko-KR")
        page = ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        page.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
        page.goto(LIVE, wait_until="domcontentloaded")
        page.wait_for_function("window.__ttokttokBooted === true", timeout=25000)
        ok("라이브 부팅·app-version v57",
           page.evaluate("() => document.querySelector('meta[name=app-version]').content") == "v57",
           page.evaluate("() => document.querySelector('meta[name=app-version]').content"))
        page.wait_for_timeout(300)
        page.eval_on_selector('[data-login="demo"]', "el => el.click()")
        page.wait_for_timeout(1300)

        # 튜토리얼 자동/수동 열기
        st = page.evaluate("() => window.__ttokttokGuide56.tutorial()")
        if not st["open"]:
            page.evaluate("() => window.__ttokttokGuide56.openTutorial()")
            page.wait_for_timeout(450)
        ok("안내가 열린다", page.evaluate("() => window.__ttokttokGuide56.tutorial().open"))
        ok("안내를 열면 로그인 토스트가 닫힌다",
           not page.evaluate("() => document.getElementById('toast').classList.contains('is-on')"))
        shot(page, "tutorial_step1")

        def pill(seg_id):
            return page.evaluate("""(id) => { const seg = document.getElementById(id);
              const on = seg.querySelector('button.is-on'), th = seg.querySelector('.seg-thumb');
              if (!th || !on) return null;
              return {hasThumb: seg.classList.contains('has-thumb'), op: getComputedStyle(th).opacity,
                w: th.getBoundingClientRect().width,
                dx: th.getBoundingClientRect().x - on.getBoundingClientRect().x,
                dw: th.getBoundingClientRect().width - on.getBoundingClientRect().width}; }""", seg_id)

        def eyebrow():
            return page.evaluate("() => document.querySelector('.tut-step.is-on .tut-eyebrow').getBoundingClientRect().y")

        y1 = eyebrow()
        page.keyboard.press("ArrowRight"); page.wait_for_timeout(500)
        p2 = pill("tutTextSize")
        ok("2단계 선택 알약이 고른 칸 위에 있다",
           p2 and p2["hasThumb"] and p2["op"] == "1" and p2["w"] >= 20 and near(p2["dx"]) and near(p2["dw"]), p2)
        y2 = eyebrow()
        shot(page, "tutorial_step2")
        page.keyboard.press("ArrowRight"); page.wait_for_timeout(500)
        p3 = pill("tutTheme")
        ok("3단계 선택 알약이 고른 칸 위에 있다",
           p3 and p3["hasThumb"] and p3["op"] == "1" and p3["w"] >= 20 and near(p3["dx"]) and near(p3["dw"]), p3)
        y3 = eyebrow()
        ok("단계마다 제목 줄이 같은 높이", max(y1, y2, y3) - min(y1, y2, y3) <= 2, [y1, y2, y3])
        shot(page, "tutorial_step3")

        # 세로 드래그는 단계를 넘기지 않는다
        box = page.eval_on_selector("#tutView", "el => { const r = el.getBoundingClientRect(); return {x:r.x,y:r.y,w:r.width,h:r.height}; }")
        cx, cy = box["x"] + box["w"] / 2, box["y"] + box["h"] * 0.55
        page.keyboard.press("Escape"); page.wait_for_timeout(350)
        page.evaluate("() => window.__ttokttokGuide56.openTutorial()"); page.wait_for_timeout(400)
        page.mouse.move(cx, cy); page.mouse.down(); page.mouse.move(cx + 8, cy - 100, steps=5); page.mouse.up()
        page.wait_for_timeout(300)
        ok("세로로 넘기면 단계가 그대로", page.evaluate("() => window.__ttokttokGuide56.tutorial().step") == 1)
        page.evaluate("() => { try { getSelection().removeAllRanges(); } catch (e) {} }")
        page.mouse.move(cx, cy); page.mouse.down(); page.mouse.move(cx - 120, cy + 4, steps=6); page.mouse.up()
        page.wait_for_timeout(400)
        ok("가로로 넘기면 다음 단계", page.evaluate("() => window.__ttokttokGuide56.tutorial().step") == 2)
        page.keyboard.press("Escape"); page.wait_for_timeout(350)
        ok("Escape로 닫히고 초점이 지금 탭으로",
           not page.evaluate("() => document.getElementById('tutorial').classList.contains('is-open')") and
           "tabbtn" in page.evaluate("() => String(document.activeElement.className || '')"),
           page.evaluate("() => String(document.activeElement.className || '')"))

        # 설정 시트
        page.eval_on_selector(".tabbar[data-mode=customer] .tabbtn[data-tab=mypage]", "el => el.click()")
        page.wait_for_timeout(450)
        page.eval_on_selector("#mpSettings", "el => el.click()")
        page.wait_for_timeout(500)
        s1 = pill("mpTextSize")
        ok("설정 시트 알약이 고른 칸 위에 있다", s1 and s1["hasThumb"] and near(s1["dx"]) and near(s1["dw"]), s1)
        shot(page, "settings")
        page.eval_on_selector('#mpTextSize [data-textsize="lg"]', "el => el.click()")
        page.wait_for_timeout(450)
        s2 = pill("mpTextSize")
        ok("글자 크기를 바꿔도 알약이 따라온다", s2 and s2["hasThumb"] and near(s2["dx"]) and near(s2["dw"]), s2)
        page.set_viewport_size({"width": 320, "height": 844})
        page.wait_for_timeout(700)
        page.set_viewport_size({"width": 390, "height": 844})
        page.wait_for_timeout(700)
        s3 = pill("mpTextSize")
        ok("창 폭을 바꿔도 알약이 살아 있다",
           s3 and s3["hasThumb"] and s3["op"] == "1" and s3["w"] >= 20 and near(s3["dx"]) and near(s3["dw"]), s3)
        page.keyboard.press("Escape"); page.wait_for_timeout(350)
        ok("설정을 닫으면 톱니바퀴로 초점 복귀",
           page.evaluate("() => document.activeElement.id") == "mpSettings",
           page.evaluate("() => document.activeElement.id"))

        ok("오류 0", not errs, errs[:3])
        b.close()

    print("\nRESULT: %d passed, %d failed" % (passed, failed))
    if fails:
        print("FAILURES:")
        for f in fails:
            print(" - " + f)
        sys.exit(1)


if __name__ == "__main__":
    main()
