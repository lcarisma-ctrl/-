#!/usr/bin/env python3
"""v71 · 줄바꿈 경계 감사 — '·'가 줄 끝/줄 앞에 홀로 남는 곳을 찾는다.

글자를 한 자씩 재어 줄을 나눈 뒤(위치 기준),
  · 줄 끝이 '·' 로 끝나는 곳(매달린 구분점)
  · 줄 앞이 '·' 로 시작하는 곳(구분점이 줄을 여는 곳)
을 찾아 화면·문구와 함께 남긴다. 320·390·1280 × 라이트/다크.

실행: python3 tests/_wrap_audit_v71.py [--vp=320,390]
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
VPS = [(320, 568), (390, 844)]
for a in sys.argv[1:]:
    if a.startswith("--vp="):
        VPS = [(int(x), {"320": 568, "390": 844, "1280": 900}[x]) for x in a.split("=", 1)[1].split(",")]

SCAN = r"""
() => {
  const out = [];
  const vis = (el) => { const cs = getComputedStyle(el); return cs.display !== 'none' && cs.visibility !== 'hidden' && el.getBoundingClientRect().width > 0; };
  for (const el of document.querySelectorAll('p,span,b,small,div,li,em,strong')) {
    if (!vis(el)) continue;
    if (el.closest('.sr-only') || el.classList.contains('sr-only')) continue;
    const nodes = [...el.childNodes].filter(n => n.nodeType === 3 && n.textContent.trim());
    if (nodes.length !== 1) continue;
    const txt = nodes[0].textContent;
    if (txt.length < 8 || txt.length > 90) continue;
    if (txt.indexOf('·') < 0) continue;
    const node = nodes[0];
    const rg = document.createRange();
    const tops = [];
    try {
      for (let i = 0; i < txt.length; i++) {
        rg.setStart(node, i); rg.setEnd(node, i + 1);
        const r = rg.getBoundingClientRect();
        if (r.width === 0 && txt[i] === ' ') { tops.push(-1); continue; }
        tops.push(Math.round(r.top));
      }
    } catch (e) { continue; }
    // 줄 경계 계산 (공백은 앞 줄에 붙인다)
    let lastTop = null, firstIdx = 0, starts = [];
    for (let i = 0; i < txt.length; i++) {
      if (tops[i] === -1) continue;
      if (lastTop === null) { lastTop = tops[i]; firstIdx = i; starts.push(i); continue; }
      if (tops[i] !== lastTop) { starts.push(i); lastTop = tops[i]; }
    }
    if (starts.length < 2) continue;
    for (let k = 0; k < starts.length; k++) {
      const s = starts[k], e = (k + 1 < starts.length) ? starts[k + 1] : txt.length;
      const line = txt.slice(s, e).trim();
      const prev = k > 0 ? txt.slice(starts[k - 1], s).trim() : '';
      if (k > 0 && line.startsWith('·')) out.push({k: 'lead', el: (el.className||'').toString().split(' ')[0], line: line.slice(0, 26), full: txt.slice(0, 80)});
      if (k < starts.length - 1 && line.endsWith('·')) out.push({k: 'tail', el: (el.className||'').toString().split(' ')[0], line: line.slice(-26), full: txt.slice(0, 80)});
    }
  }
  return out;
}
"""


def boot(page):
    page.goto(URL)
    page.wait_for_function("window.__ttokttokBooted === true", timeout=25000)
    page.wait_for_timeout(250)


def main():
    rows = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
        for (w, h) in VPS:
            for theme in ("light", "dark"):
                pre = "%d_%s" % (w, theme)
                ctx = b.new_context(viewport={"width": w, "height": h}, is_mobile=True, has_touch=True, locale="ko-KR")
                ctx.add_init_script("try{localStorage.setItem('ttokttok_theme_v1','%s');localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}" % theme)
                page = ctx.new_page()

                def scan(tag):
                    hits = page.evaluate(SCAN)
                    if hits:
                        rows.append({"view": tag + "|" + pre, "hits": hits})

                page.goto(URL); page.wait_for_function("window.__ttokttokBooted === true", timeout=25000)
                try:
                    page.evaluate("() => document.fonts.ready.then(() => true)")
                except Exception:
                    pass
                page.wait_for_timeout(700)
                scan("gate")
                page.eval_on_selector('[data-login="demo"]', "el => el.click()"); page.wait_for_timeout(2200)
                scan("guest_home")
                page.eval_on_selector('[data-login="customer"]', "el => el.click()"); page.wait_for_timeout(2000)
                scan("home")
                page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]', "el => el.click()"); page.wait_for_timeout(800)
                scan("teachers")
                page.eval_on_selector("#teacherList .teacher [data-teacher-open], #teacherList .teacher", "el => el.click()"); page.wait_for_timeout(700)
                scan("teacher_sheet")
                page.keyboard.press("Escape"); page.wait_for_timeout(300)
                page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="booking"]', "el => el.click()"); page.wait_for_timeout(500)
                scan("book1")
                page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="journal"]', "el => el.click()"); page.wait_for_timeout(600)
                scan("journal")
                page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="mypage"]', "el => el.click()"); page.wait_for_timeout(600)
                scan("mypage")
                page.eval_on_selector('[data-login="therapist"]', "el => el.click()"); page.wait_for_timeout(2200)
                scan("tp_home")
                for t in ("tp-schedule", "tp-journal", "tp-settle", "tp-mypage"):
                    page.eval_on_selector('.tabbar[data-mode="therapist"] .tabbtn[data-tab="%s"]' % t, "el => el.click()")
                    page.wait_for_timeout(600)
                    scan("tp_" + t)
                page.eval_on_selector('[data-login="admin"]', "el => el.click()"); page.wait_for_timeout(1600)
                scan("admin")
                ctx.close()
        b.close()
    out = os.path.join(ROOT, "tests", "_logs", "wrap_audit_v71.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=1)
    for r in rows:
        print(r["view"])
        seen = set()
        for hit in r["hits"]:
            key = (hit["k"], hit["full"])
            if key in seen:
                continue
            seen.add(key)
            print("   %-4s %-10s %-28s | %s" % (hit["k"], hit["el"], hit["line"], hit["full"]))
    print("saved", out)


main()
