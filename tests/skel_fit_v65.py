#!/usr/bin/env python3
"""v65 · 선생님 목록 스켈레톤이 실제 카드 높이와 맞는지 — 처음 켠 순간(기억 없음)부터 전수 확인.

v47 계약: 스켈레톤은 실제 카드와 같은 자리를 예약해, 내용이 채워질 때 목록 아래가 밀리지 않는다.
v63~v64에서 카드 여백이 바뀌어 기본 높이가 실제보다 커졌고(8장 기준 +80px), 카드 규칙이
`--tt-skel-h`를 스스로 정해 목록이 잰 값을 이기지도 못했다. 이 검사는 그 계약을 화면 폭 ×
글자 크기 전수로 다시 고정한다.

  · `?skel=1&skelms=2500`으로 열어 **기억이 비어 있는 첫 스켈레톤**의 목록 높이를 잰다
  · 응답이 온 뒤 같은 목록의 실제 높이를 재고, 그 차이(밀림)를 본다
  · 목록 아래에 있는 요소(안내·푸터)의 y가 로딩 전후로 움직이지 않는지도 함께 본다

실행: python3 tests/skel_fit_v65.py            (전수)
      python3 tests/skel_fit_v65.py --quick    (폭 375·1280만)
결과: 마지막 줄 "RESULT: N passed, 0 failed"
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB

from playwright.sync_api import sync_playwright  # noqa: E402

URL = "file://" + os.path.join(ROOT, "index.html") + "?auth=demo&intro=0&skipTutorial=1"
SHOT = os.path.join(ROOT, "preview")

passed, failed, failures = 0, 0, []


def ok(name, cond, extra=""):
    global passed, failed
    if cond:
        passed += 1
        print("  ✓ " + name)
    else:
        failed += 1
        failures.append(name + (" :: " + str(extra) if extra else ""))
        print("  ✗ " + name + (" :: " + str(extra) if extra else ""))


MEASURE = """() => {
  const l = document.getElementById('teacherList');
  const sk = l.querySelectorAll('.teacher.is-skel').length;
  const cards = [...l.querySelectorAll('.teacher:not(.is-skel)')];
  const hs = cards.map(c => c.getBoundingClientRect().height);
  const sum = hs.reduce((a, b) => a + b, 0);
  const after = document.querySelector('#teacherMainCol > .fine') ||
                document.querySelector('#teacherMainCol > *:last-child');
  const ar = after ? after.getBoundingClientRect() : null;
  const skh = [...l.querySelectorAll('.teacher.is-skel')].map(c => Math.round(c.getBoundingClientRect().height));
  return {
    skel: sk, real: cards.length,
    listH: Math.round(l.getBoundingClientRect().height),
    avg: hs.length ? +(sum / hs.length).toFixed(2) : null,
    min: hs.length ? Math.round(Math.min(...hs)) : null,
    max: hs.length ? Math.round(Math.max(...hs)) : null,
    skelH: skh[0] || null, afterY: ar ? Math.round(ar.top) : null,
    var: l.style.getPropertyValue('--tt-skel-h'),
    hook: window.__ttokttokSkeleton ? window.__ttokttokSkeleton.cardHeight : null,
    expected: window.__ttokttokSkeleton ? window.__ttokttokSkeleton.expected : null,
    busy: l.getAttribute('aria-busy')
  };
}"""

WIDTHS = [(320, 568, True), (360, 640, True), (375, 812, True), (390, 844, True),
          (414, 896, True), (768, 1024, False), (1024, 900, False), (1280, 900, False)]


def main():
    quick = "--quick" in sys.argv
    widths = [w for w in WIDTHS if (not quick or w[0] in (375, 1280))]
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
        # v88 · 라이트 단일 — 옛 다크 저장값이 남은 경우까지 같은 기준으로 한 번 더 잰다.
        for theme in ("light", "darkvalue"):
            for scale in ("md", "lg", "xl"):
                for w, h, mob in widths:
                    ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=1,
                                        is_mobile=mob, has_touch=mob, locale="ko-KR")
                    ctx.add_init_script(
                        "try{localStorage.setItem('ttokttok_theme_v1','%s');"
                        "localStorage.setItem('ttokttok_textsize_v1','%s');"
                        "localStorage.setItem('ttokttok_skel_v1','1');"
                        "localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}" % ("dark" if theme == "darkvalue" else theme, scale))
                    page = ctx.new_page()
                    errs = []
                    page.on("pageerror", lambda e: errs.append(str(e)))
                    page.goto(URL + "&skelms=2200")
                    page.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
                    page.wait_for_timeout(150)
                    # 데모 로그인 → 선생님 찾기(첫 진입에서 스켈레톤이 먼저 그려진다)
                    page.eval_on_selector('[data-login="customer"]', "el => el.click()")
                    page.wait_for_timeout(400)
                    page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]', "el => el.click()")
                    page.wait_for_timeout(200)
                    sk = page.evaluate(MEASURE)
                    page.wait_for_timeout(2400)
                    real = page.evaluate(MEASURE)
                    tag = "%d %s %s" % (w, theme, scale)
                    # v123 · v119부터 목록은 '실제 배정 가능한 선생님' 수대로 그린다(대표 1명이면 1장).
                    #   스켈레톤도 같은 수를 그려야 목록이 밀리지 않는다 — 8장 고정 계약은 끝났다.
                    exp = sk.get("expected")
                    ok(tag + " — 스켈레톤 장수 = 실제 보여 줄 선생님 수",
                       bool(sk["skel"]) and sk["skel"] >= 1 and (exp is None or sk["skel"] == exp),
                       (sk["skel"], exp))
                    ok(tag + " — 스켈레톤 카드 높이가 그 화면 값(1~400px)", bool(sk["skelH"]) and 60 < sk["skelH"] < 460,
                       (sk["skelH"], sk["var"], sk["hook"]))
                    diff = abs(real["listH"] - sk["listH"])
                    ok(tag + " — 목록 높이 차 6px 이내(밀림 없음)", diff <= 6, [sk["listH"], real["listH"], diff])
                    print("      %s · 스켈레톤 %s / 실측 %s (%.1f)" % (tag, sk["listH"], real["listH"], real["avg"] or 0))
                    if sk["afterY"] is not None and real["afterY"] is not None:
                        ok(tag + " — 목록 아래 요소 y 6px 이내", abs(real["afterY"] - sk["afterY"]) <= 6,
                           [sk["afterY"], real["afterY"]])
                    ok(tag + " — 오류 0", not errs, errs[:2])
                    if w in (375, 1280) and theme == "light" and scale in ("md", "xl"):
                        page.screenshot(path=os.path.join(SHOT, "v65_skel_%d_%s_%s.png" % (w, theme, scale)))
                    ctx.close()
        b.close()
    print("\nRESULT: %d passed, %d failed" % (passed, failed))
    if failures:
        print("FAILURES:")
        for f in failures:
            print(" -", f)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
