#!/usr/bin/env python3
"""v74 · 화면마다 '가운뎃점이 줄 끝/줄 첫머리에 남는' 곳을 찾는다(320·390·1280 × 보통/아주 크게 × 라이트/다크)."""
import os, sys, json
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB
from playwright.sync_api import sync_playwright  # noqa: E402

URL = "file://" + os.path.join(ROOT, "index.html") + "?auth=demo&intro=0&skipTutorial=1"

DOTS = """() => {
  const SEL = '.pf-phone,.sheet-sub,.sheet-note,.sheet-copy,.p-meta,.tp-meta,.t-meta,.t-region,.sum-line,.wstep-sub,.pass-sub,.pass-name,.fine,.li-main > span,.cs-main > span,.mp-meta,.hs-guide,.hs-last,.who > span,.br-main > span,.admin-meta,.sec-sub,.why-line,.dday-title,.g68-sub,.row > span,.row > b,.pf-name';
  const out = [];
  const walk = (el) => {
    const doc = el.ownerDocument;
    const tw = doc.createTreeWalker(el, NodeFilter.SHOW_TEXT, null);
    let n, first = true;
    while ((n = tw.nextNode())) {
      const t = n.nodeValue;
      if (!t || !t.replace(/\\s/g, '')) continue;
      const r = doc.createRange();
      const lines = [];
      for (let i = 0; i < t.length; i++) {
        const ch = t[i];
        if (!ch.trim()) continue;
        r.setStart(n, i); r.setEnd(n, i + 1);
        const rects = [...r.getClientRects()].filter(x => x.width > 0.5);
        if (!rects.length) continue;
        const top = Math.round(rects[0].top);
        let L = lines.find(x => Math.abs(x.top - top) <= 6);
        if (!L) { L = {top, first: ch, last: ch, count: 0}; lines.push(L); }
        L.last = ch; L.count++;
      }
      const bad = lines.filter(x => x.last === '\\u00B7' || x.first === '\\u00B7');
      if (bad.length) out.push({sel: el.className || el.tagName, text: el.textContent.replace(/\\s+/g,' ').trim().slice(0, 70),
        lines: lines.map(x => x.first + '…' + x.last), bad: bad.map(x => x.top + ':' + x.last)});
      first = false;
    }
  };
  document.querySelectorAll(SEL).forEach(el => {
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden') return;
    const rr = el.getBoundingClientRect();
    if (rr.width < 1 || rr.height < 1) return;
    walk(el);
  });
  return out;
}"""

def main():
    combos = [(320,568),(390,844),(1280,900)]
    scales = ("md","xl")
    themes = ("light","dark")
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox","--allow-file-access-from-files","--font-render-hinting=none"])
        total = 0
        for (w,h) in combos:
            for ts in scales:
                for th in themes:
                    ctx = b.new_context(viewport={"width":w,"height":h}, device_scale_factor=1,
                                        is_mobile=w<1000, has_touch=w<1000, locale="ko-KR")
                    ctx.add_init_script("try{localStorage.setItem('ttokttok_theme_v1','%s');"
                                        "localStorage.setItem('ttokttok_textsize_v1','%s');"
                                        "localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}" % (th, ts))
                    page = ctx.new_page()
                    page.goto(URL)
                    page.wait_for_function("window.__ttokttokBooted === true", timeout=25000)
                    page.wait_for_timeout(120)
                    page.eval_on_selector('[data-login="customer"]', "el => el.click()")
                    page.wait_for_timeout(500)
                    for t in ("home","teachers","booking","journal","mypage"):
                        page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="%s"]' % t, "el => el.click()")
                        page.wait_for_timeout(260)
                        for it in page.evaluate(DOTS):
                            total += 1
                            print(w, ts, th, "customer/" + t, it["sel"], "|", it["text"], "|", it["lines"], flush=True)
                    # 선생님 모드
                    page.evaluate("() => document.querySelector('[data-role-switch=\"therapist\"], .tabbtn[data-tab=\"mypage\"]')")
                    page.eval_on_selector('#screen-mypage [data-role-switch], .mp-row#mpRoleRow', "el => el && el.click()")
                    page.wait_for_timeout(400)
                    page.evaluate("() => { const b = [...document.querySelectorAll('.role-opt, [data-role]')].find(x => x.textContent.includes('선생님')); if (b) b.click(); }")
                    page.wait_for_timeout(700)
                    for t in ("tp-home","tp-mypage"):
                        try:
                            page.eval_on_selector('.tabbar[data-mode="therapist"] .tabbtn[data-tab="%s"]' % t, "el => el.click()")
                        except Exception:
                            pass
                        page.wait_for_timeout(300)
                        for it in page.evaluate(DOTS):
                            total += 1
                            print(w, ts, th, "teacher/" + t, it["sel"], "|", it["text"], "|", it["lines"], flush=True)
                    ctx.close()
        print("TOTAL offenders:", total)

main()
