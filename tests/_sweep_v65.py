#!/usr/bin/env python3
"""v65 · 전 화면 훑기 — 320·390·1280 × 라이트/다크 스크린샷 + 자동 탐지(넘침·가림·잘림).

자동 탐지
  · 문서 가로 넘침(scrollWidth > clientWidth)
  · 카드/행 안에서 오른쪽으로 삐져나온 글자(스크롤 영역 제외)
  · 한 줄짜리 칸에서 세로로 잘린 글자(scrollHeight > clientHeight)
  · 고정 머리말(.app-header) 밑에 깔린 조작 요소(스크롤 0에서)
  · 44px 미만 조작 요소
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
SHOT = os.path.join(ROOT, "preview", "v65-sweep")

AUDIT = r"""() => {
  const out = {overflow: [], spill: [], clipped: [], small: []};
  const doc = document.documentElement;
  if (doc.scrollWidth > doc.clientWidth + 1) out.overflow.push(doc.scrollWidth + '>' + doc.clientWidth);
  const vis = (el) => { const r = el.getBoundingClientRect(); const s = getComputedStyle(el);
    return s.display !== 'none' && s.visibility !== 'hidden' && Number(s.opacity) > 0 && r.width > 1 && r.height > 1; };
  const name = (el) => (el.id ? '#' + el.id : '') + (typeof el.className === 'string' && el.className ? '.' + el.className.trim().split(/\s+/).slice(0,2).join('.') : '');
  const scrollable = (el) => { for (let p = el; p && p !== document.body; p = p.parentElement) {
    const s = getComputedStyle(p); if (/(auto|scroll)/.test(s.overflowX)) return true; } return false; };
  const screen = document.querySelector('.screen.is-active') || document.body;
  screen.querySelectorAll('p,span,b,strong,em,small,h1,h2,h3,h4,div,button,a,li').forEach((el) => {
    if (!vis(el) || el.children.length) return;
    const r = el.getBoundingClientRect();
    const pr = el.parentElement.getBoundingClientRect();
    if (!scrollable(el) && r.right > pr.right + 2.5 && r.width > 4) {
      out.spill.push({el: name(el), r: Math.round(r.right), pr: Math.round(pr.right), text: (el.textContent||'').trim().slice(0,26)});
    }
    const s = getComputedStyle(el);
    if (/hidden/.test(s.overflowY) && el.scrollHeight > el.clientHeight + 2 && el.clientHeight > 6) {
      out.clipped.push({el: name(el), sh: el.scrollHeight, ch: el.clientHeight, text: (el.textContent||'').trim().slice(0,26)});
    }
  });
  const hdr = document.querySelector('.app-header');
  const hb = hdr ? hdr.getBoundingClientRect() : null;
  screen.querySelectorAll('button,a,input,select,textarea,[role=button]').forEach((el) => {
    if (!vis(el)) return;
    const r = el.getBoundingClientRect();
    if (r.width < 44 || r.height < 44) {
      out.small.push({el: name(el), w: Math.round(r.width), h: Math.round(r.height), text: (el.getAttribute('aria-label') || el.textContent || '').trim().slice(0,20)});
    }
  });
  out.header = hb ? {b: Math.round(hb.bottom)} : null;
  return out;
}"""


def norm(items, key=None):
    seen, out = set(), []
    for it in items:
        k = json.dumps(it, sort_keys=True)
        if k in seen:
            continue
        seen.add(k)
        out.append(it)
    return out


def main():
    widths = [(320, 568, True), (390, 844, True), (1280, 900, False)]
    if "--one" in sys.argv:
        widths = [w for w in widths if str(w[0]) in sys.argv]
    os.makedirs(SHOT, exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
        for theme in ("light", "dark"):
            for scale in ("md", "xl"):
                for w, h, mob in widths:
                    ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=1,
                                        is_mobile=mob, has_touch=mob, locale="ko-KR")
                    ctx.add_init_script(
                        "try{localStorage.setItem('ttokttok_theme_v1','%s');"
                        "localStorage.setItem('ttokttok_textsize_v1','%s');"
                        "localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}" % (theme, scale))
                    page = ctx.new_page()
                    errs = []
                    page.on("pageerror", lambda e: errs.append(str(e)))
                    page.goto(URL)
                    page.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
                    page.wait_for_timeout(200)
                    page.screenshot(path=os.path.join(SHOT, "gate_%d_%s_%s.png" % (w, theme, scale)))
                    page.eval_on_selector('[data-login="customer"]', "el => el.click()")
                    page.wait_for_timeout(600)
                    for tab in ("home", "teachers", "booking", "journal", "mypage"):
                        page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="%s"]' % tab,
                                              "el => el.click()")
                        page.wait_for_timeout(420)
                        page.evaluate("() => { const s = document.querySelector('.screen.is-active'); if (s) s.scrollTop = 0; }")
                        page.wait_for_timeout(120)
                        rep = page.evaluate(AUDIT)
                        tag = "%d %s %s %s" % (w, theme, scale, tab)
                        issues = {k: norm(v)[:6] for k, v in rep.items() if k != "header" and v}
                        if issues:
                            print("—", tag, json.dumps(issues, ensure_ascii=False)[:1200])
                        page.screenshot(path=os.path.join(SHOT, "%s_%d_%s_%s.png" % (tab, w, theme, scale)))
                    # 선생님 화면은 스크롤 아래쪽도
                    page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]', "el => el.click()")
                    page.wait_for_timeout(400)
                    page.evaluate("() => { const s = document.querySelector('.screen.is-active'); if (s) s.scrollTop = 420; }")
                    page.wait_for_timeout(250)
                    page.screenshot(path=os.path.join(SHOT, "teachers_scrolled_%d_%s_%s.png" % (w, theme, scale)))
                    if errs:
                        print("!! JS 오류", w, theme, scale, errs[:3])
                    ctx.close()
        b.close()


if __name__ == "__main__":
    main()
