#!/usr/bin/env python3
"""v76 · 줄바꿈 경계 감사 — '·'가 줄 끝/줄 앞에 홀로 남는 곳.

v71 도구는 텍스트 노드 하나짜리 요소만 봤다. v76은 점이 span.dt로 감싸지고
줄 끝 점이 감춰지므로, **보이는 글자만** 모아 줄을 만들고 점을 센다.
  · 숨은 점(.dt.is-end)은 세지 않는다 — 감춘 것이 곧 고침이다.
  · 인라인 자식(span.nw, span.dt)의 글자까지 이어서 한 줄로 본다.

실행: python3 tests/_wrap_audit_v76.py [--vp=320,360,390] [--quiet]
출력: tests/_logs/wrap_audit_v76.json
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
H_OF = {"320": 568, "360": 740, "390": 844, "768": 1024, "1280": 900}
VPS = [(320, 568), (360, 740), (390, 844)]
TS = ["md", "xl"]
QUIET = "--quiet" in sys.argv
for a in sys.argv[1:]:
    if a.startswith("--vp="):
        VPS = [(int(x), H_OF[x]) for x in a.split("=", 1)[1].split(",")]

SCAN = r"""
() => {
  const out = [];
  const visEl = (el) => { const cs = getComputedStyle(el); return cs.display !== 'none' && cs.visibility !== 'hidden'; };
  const BLOCK = /^(block|flex|grid|list-item|table|table-cell|table-row|flow-root)$/;
  const isBlock = (el) => BLOCK.test(getComputedStyle(el).display);

  // 인라인 자식까지 이어서 글자 목록을 만든다
  function charsOf(el) {
    const res = [];
    const push = (node) => {
      for (const ch of node.childNodes) {
        if (ch.nodeType === 3) {
          const t = ch.nodeValue;
          for (let i = 0; i < t.length; i++) {
            const rg = document.createRange();
            rg.setStart(ch, i); rg.setEnd(ch, i + 1);
            const r = rg.getBoundingClientRect();
            if (!r.width && !r.height) continue;
            res.push({ch: t[i], top: Math.round(r.top), left: Math.round(r.left)});
          }
        } else if (ch.nodeType === 1) {
          if (!visEl(ch)) continue;
          if (isBlock(ch)) continue;
          push(ch);
        }
      }
    };
    push(el);
    return res;
  }

  for (const el of document.querySelectorAll('p,li,div,b,small,span,em,strong,h1,h2,h3,h4,td,dd,dt,button,a,label')) {
    if (!visEl(el)) continue;
    if (el.closest('.sr-only') || el.classList.contains('sr-only')) continue;
    if (el.closest('[aria-hidden="true"]')) continue;
    if (!isBlock(el)) continue;
    const cs = charsOf(el);
    if (cs.length < 3) continue;
    // 줄 묶기
    const lines = [];
    for (const c of cs) {
      let L = lines.find(x => Math.abs(x.top - c.top) <= 6);
      if (!L) { L = {top: c.top, items: []}; lines.push(L); }
      L.items.push(c);
    }
    if (lines.length < 2) continue;
    lines.sort((a, b) => a.top - b.top);
    for (const L of lines) {
      L.items.sort((a, b) => a.left - b.left);
      L.first = L.items[0].ch; L.last = L.items[L.items.length - 1].ch;
    }
    const text = L_all(lines);
    for (let k = 0; k < lines.length; k++) {
      const L = lines[k];
      if (k > 0 && L.first === '\u00B7') out.push({k: 'lead', el: (el.className || '').toString().split(' ')[0], line: L.items.slice(0, 12).map(x => x.ch).join(''), full: text.slice(0, 80)});
      if (k < lines.length - 1 && L.last === '\u00B7') out.push({k: 'tail', el: (el.className || '').toString().split(' ')[0], line: L.items.slice(-12).map(x => x.ch).join(''), full: text.slice(0, 80)});
    }
  }
  function L_all(lines) { return lines.map(L => L.items.map(x => x.ch).join('')).join(' ').replace(/\s+/g, ' ').trim(); }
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
                for ts in TS:
                    pre = "%d_%s_%s" % (w, theme, ts)
                    ctx = b.new_context(viewport={"width": w, "height": h}, is_mobile=True, has_touch=True, locale="ko-KR")
                    ctx.add_init_script("try{localStorage.setItem('ttoktok_theme_v1','%s');"
                                        "localStorage.setItem('ttokttok_textsize_v1','%s');"
                                        "localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}" % (theme, ts))
                    page = ctx.new_page()

                    def scan(tag):
                        hits = page.evaluate(SCAN)
                        if hits:
                            rows.append({"view": tag + "|" + pre, "hits": hits})

                    boot(page)
                    try:
                        page.evaluate("() => document.fonts.ready.then(() => true)")
                    except Exception:
                        pass
                    page.wait_for_timeout(500)
                    scan("gate")
                    page.eval_on_selector('[data-login="demo"]', "el => el.click()"); page.wait_for_timeout(1600)
                    scan("guest_home")
                    page.eval_on_selector('[data-login="customer"]', "el => el.click()"); page.wait_for_timeout(1800)
                    scan("home")
                    page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]', "el => el.click()"); page.wait_for_timeout(700)
                    scan("teachers")
                    page.eval_on_selector("#teacherList .teacher [data-teacher-open], #teacherList .teacher", "el => el.click()"); page.wait_for_timeout(600)
                    scan("teacher_sheet")
                    page.keyboard.press("Escape"); page.wait_for_timeout(250)
                    page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="booking"]', "el => el.click()"); page.wait_for_timeout(500)
                    scan("book1")
                    page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="journal"]', "el => el.click()"); page.wait_for_timeout(600)
                    scan("journal")
                    page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="mypage"]', "el => el.click()"); page.wait_for_timeout(600)
                    scan("mypage")
                    page.eval_on_selector('[data-login="therapist"]', "el => el.click()"); page.wait_for_timeout(1800)
                    scan("tp_home")
                    for t in ("tp-schedule", "tp-journal", "tp-settle", "tp-mypage"):
                        page.eval_on_selector('.tabbar[data-mode="therapist"] .tabbtn[data-tab="%s"]' % t, "el => el.click()")
                        page.wait_for_timeout(500)
                        scan("tp_" + t)
                    page.eval_on_selector('[data-login="admin"]', "el => el.click()"); page.wait_for_timeout(1400)
                    scan("admin")
                    ctx.close()
        b.close()
    out = os.path.join(ROOT, "tests", "_logs", "wrap_audit_v76.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=1)
    tot = sum(len(r["hits"]) for r in rows)
    lead = sum(1 for r in rows for h in r["hits"] if h["k"] == "lead")
    print("views with hits: %d · hits %d (lead %d / tail %d)" % (len(rows), tot, lead, tot - lead))
    if not QUIET:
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
