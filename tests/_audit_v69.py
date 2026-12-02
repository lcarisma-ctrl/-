#!/usr/bin/env python3
"""v69 · 화면 계측 감사 — 넘침·잘림·탭바 가림을 숫자로 잡는다.

각 화면(게스트/보호자/선생님/관리자)을 320·390·1280 × 라이트/다크로 열어
  1) 가로 넘침(scrollWidth - innerWidth)과 화면 밖으로 나간 요소
  2) 아래로 끝까지 스크롤했을 때 마지막 내용과 탭바 윗변의 거리(가림 여부)
  3) 머리말 알약(rolePill)의 오른쪽 끝
  4) 44px 미만 누름 영역 수
를 재서 JSON 으로 남긴다.

실행: python3 tests/_audit_v69.py [--only=gate,guest,customer]
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB

from playwright.sync_api import sync_playwright  # noqa: E402

URL = "file://" + os.path.join(ROOT, "index.html") + "?auth=demo&intro=0&skipTutorial=1"
ONLY = set()
for a in sys.argv[1:]:
    if a.startswith("--only="):
        ONLY = set(a.split("=", 1)[1].split(","))


def want(n):
    return not ONLY or n in ONLY


PROBE = r"""
() => {
  const out = {};
  const W = window.innerWidth;
  const de = document.documentElement;
  out.win = W;
  out.overflowX = Math.round((de.scrollWidth - W) * 10) / 10;
  const bad = [];
  const all = document.querySelectorAll('body *');
  for (const el of all) {
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden' || cs.position === 'fixed') continue;
    if (el.closest('[aria-hidden="true"]') && !el.closest('.sprite')) {}
    const r = el.getBoundingClientRect();
    if (r.width < 1 || r.height < 1) continue;
    if (r.right > W + 1.5) {
      // 스크롤되는 가로 목록 안쪽은 정상
      let p = el.parentElement, inScroller = false;
      while (p && p !== document.body) {
        const ps = getComputedStyle(p);
        if (ps.overflowX === 'auto' || ps.overflowX === 'scroll' || ps.overflowX === 'hidden') { inScroller = true; break; }
        p = p.parentElement;
      }
      if (!inScroller) bad.push({tag: el.tagName.toLowerCase(), cls: (el.className || '').toString().slice(0, 60), right: Math.round(r.right), txt: (el.textContent || '').trim().slice(0, 24)});
    }
  }
  out.overflowEls = bad.slice(0, 8);
  const pill = document.querySelector('#rolePill');
  if (pill) { const r = pill.getBoundingClientRect(); out.pill = {right: Math.round(r.right), left: Math.round(r.left), w: Math.round(r.width), visible: r.width > 0}; }
  const tb = document.querySelector('.tabbar[data-mode="customer"]');
  const tbT = document.querySelector('.tabbar[data-mode="therapist"]');
  const vis = (e) => e && getComputedStyle(e).display !== 'none' && e.getBoundingClientRect().height > 0;
  const bar = vis(tb) ? tb : (vis(tbT) ? tbT : null);
  if (bar) { const r = bar.getBoundingClientRect(); out.tabbar = {top: Math.round(r.top), h: Math.round(r.height), bg: getComputedStyle(bar).backgroundColor}; }
  const app = document.querySelector('.app');
  if (app) out.appPadBottom = getComputedStyle(app).paddingBottom;
  // 44px 미만 누름 영역
  let small = 0;
  for (const el of document.querySelectorAll('button, [role="button"], .tabbtn, a')) {
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden') continue;
    const r = el.getBoundingClientRect();
    if (r.width < 1 || r.height < 1) continue;
    if (r.height < 43.5 || r.width < 43.5) small++;
  }
  out.smallTargets = small;
  return out;
}
"""

BOTTOM_PROBE = r"""
() => {
  const W = window.innerWidth, H = window.innerHeight;
  /* v69 · 이 앱은 window(문서)가 스크롤된다 — 하단 안전 여백을 탭바와 견준다 */
  const de = document.documentElement;
  window.scrollTo(0, de.scrollHeight);
  return new Promise(res => requestAnimationFrame(() => {
    const tb = [...document.querySelectorAll('.tabbar')].find(e => getComputedStyle(e).display !== 'none' && e.getBoundingClientRect().height > 0);
    const barTop = tb ? tb.getBoundingClientRect().top : H;
    let maxBottom = 0, which = '';
    const scope = document.querySelector('.screen.is-active') || document.querySelector('main');
    for (const el of scope.querySelectorAll('.card, .list, .btn, section, .mp-row, .g68-rows')) {
      const cs = getComputedStyle(el);
      if (cs.display === 'none' || cs.visibility === 'hidden') continue;
      const r = el.getBoundingClientRect();
      if (r.height < 4 || r.top > H) continue;
      if (r.bottom > maxBottom) { maxBottom = r.bottom; which = el.className.toString().slice(0, 40); }
    }
    res({scrollY: Math.round(window.scrollY), barTop: Math.round(barTop), lastBottom: Math.round(maxBottom), last: which, hidden: Math.round(maxBottom - barTop), docH: de.scrollHeight, vh: H});
  }));
}
"""


def ctx_for(b, w, h, theme):
    ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=1,
                        is_mobile=(w < 700), has_touch=(w < 700), locale="ko-KR")
    ctx.add_init_script(
        "try{localStorage.setItem('ttokttok_theme_v1','%s');"
        "localStorage.setItem('ttokttok_textsize_v1','md');"
        "localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}" % theme)
    return ctx


def boot(page):
    page.goto(URL)
    page.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
    page.wait_for_timeout(200)


def login(page, who, wait=2600):
    boot(page)
    page.eval_on_selector('[data-login="%s"]' % who, "el => el.click()")
    page.wait_for_timeout(wait)


def measure(page, tag, rows):
    rows.append(dict(view=tag, **page.evaluate(PROBE)))
    rows.append(dict(view=tag + "·bottom", **page.evaluate(BOTTOM_PROBE)))
    page.evaluate("window.scrollTo(0,0)")


def tab(page, mode, t):
    page.eval_on_selector('.tabbar[data-mode="%s"] .tabbtn[data-tab="%s"]' % (mode, t), "el => el.click()")
    page.wait_for_timeout(600)


def main():
    rows = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
        for (w, h) in ((320, 568), (390, 844), (1280, 900)):
            for theme in ("light", "dark"):
                ctx = ctx_for(b, w, h, theme)
                page = ctx.new_page()
                base = "%d_%s" % (w, theme)

                if want("gate"):
                    boot(page)
                    measure(page, "gate|" + base, rows)

                if want("guest"):
                    login(page, "demo")
                    measure(page, "guest_home|" + base, rows)
                    for t in ("teachers", "booking", "journal", "mypage"):
                        tab(page, "customer", t)
                        measure(page, "guest_" + t + "|" + base, rows)

                if want("customer"):
                    login(page, "customer")
                    measure(page, "home|" + base, rows)
                    for t in ("teachers", "booking", "journal", "mypage"):
                        tab(page, "customer", t)
                        measure(page, t + "|" + base, rows)

                if want("therapist"):
                    login(page, "therapist")
                    measure(page, "tp_home|" + base, rows)
                    for t in ("tp-schedule", "tp-journal", "tp-settle", "tp-mypage"):
                        tab(page, "therapist", t)
                        measure(page, "tp_" + t + "|" + base, rows)

                if want("admin"):
                    login(page, "admin")
                    measure(page, "admin|" + base, rows)

                ctx.close()
        b.close()
    out = os.path.join(ROOT, "tests", "_logs", "audit_v69.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=1)
    for r in rows:
        if r["view"].endswith("·bottom"):
            print("%-26s barTop=%4d lastBottom=%4d hidden=%4d %s" % (r["view"], r["barTop"], r["lastBottom"], r["hidden"], r["last"][:24]))
        else:
            print("%-26s ofx=%5.1f small=%2d pill=%s tabbar=%s" % (r["view"], r["overflowX"], r["smallTargets"],
                  r.get("pill", {}).get("right"), r.get("tabbar", {}).get("top")))
            for e in r["overflowEls"]:
                print("      OVER right=%d %s.%s %r" % (e["right"], e["tag"], e["cls"], e["txt"]))
    print("saved", out)


if __name__ == "__main__":
    main()
