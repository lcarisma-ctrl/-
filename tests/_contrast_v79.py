#!/usr/bin/env python3
"""v79 · 테스트 콘솔·배지·결제 시뮬의 본문 대비(WCAG AA) 측정.

앱 전체는 기존 _contrast_audit.py가 본다. 이 파일은 v79에서 새로 그린 면
(#testBar · #testConsole · #testPayPanel · 관리자 입금 배지)만 라이트/다크
× 390/1280에서 재어 위반 0을 확인한다.
"""
import json
import os

LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB
from playwright.sync_api import sync_playwright  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = "file://" + os.path.join(ROOT, "index.html") + "?test=1&intro=0&skipTutorial=1"

JS = r"""
(roots) => {
  const parse = (s) => {
    const m = String(s || '').match(/rgba?\(([^)]+)\)/);
    if (!m) return null;
    const p = m[1].split(',').map((x) => parseFloat(x));
    return { r: p[0], g: p[1], b: p[2], a: p.length > 3 ? p[3] : 1 };
  };
  const over = (f, b) => ({ r: f.r * f.a + b.r * (1 - f.a), g: f.g * f.a + b.g * (1 - f.a), b: f.b * f.a + b.b * (1 - f.a), a: 1 });
  const lum = (c) => {
    const f = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
    return 0.2126 * f(c.r) + 0.7152 * f(c.g) + 0.0722 * f(c.b);
  };
  const ratio = (a, b) => { const l1 = lum(a), l2 = lum(b); return (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05); };
  function stopsOf(cs) {
    const img = cs.backgroundImage || '';
    if (!img || img === 'none') return null;
    const found = img.match(/rgba?\([^)]+\)/g);
    if (!found) return null;
    return found.map(parse).filter((c) => c && c.a > 0.2);
  }
  function bgCandidates(el) {
    let stack = [];
    let cur = el;
    while (cur) {
      const cs = getComputedStyle(cur);
      const c = parse(cs.backgroundColor);
      if (c && c.a > 0) stack.push(c);
      if (cur === document.body) break;
      cur = cur.parentElement;
    }
    let base = { r: 255, g: 255, b: 255, a: 1 };
    for (let i = stack.length - 1; i >= 0; i--) base = over(stack[i], base);
    const own = stopsOf(getComputedStyle(el));
    if (own && own.length) return own.map((s) => over(s, base));
    return [base];
  }
  const out = [];
  const seen = new Set();
  roots.forEach((rootSel) => {
    const root = document.querySelector(rootSel);
    if (!root) return;
    const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, null);
    let n;
    while ((n = w.nextNode())) {
      const text = String(n.nodeValue || '').replace(/\s+/g, ' ').trim();
      if (!text) continue;
      const el = n.parentElement;
      if (!el || seen.has(el)) continue;
      const cs = getComputedStyle(el);
      if (cs.display === 'none' || cs.visibility === 'hidden') continue;
      const r = el.getBoundingClientRect();
      if (r.width < 1 || r.height < 1) continue;
      if (el.closest('[aria-hidden="true"], script, style')) continue;
      const fgRaw = parse(cs.color);
      if (!fgRaw) continue;
      const cands = bgCandidates(el);
      const size = parseFloat(cs.fontSize) || 14;
      const weight = parseInt(cs.fontWeight, 10) || 400;
      const large = size >= 24 || (size >= 18.66 && weight >= 700);
      const need = large ? 3.0 : 4.5;
      let cr = 99;
      cands.forEach((bg) => {
        const fg = fgRaw.a < 1 ? over(fgRaw, bg) : fgRaw;
        cr = Math.min(cr, ratio(fg, bg));
      });
      seen.add(el);
      if (cr + 0.005 < need) {
        out.push({ root: rootSel, text: text.slice(0, 30), cr: Math.round(cr * 100) / 100, need, size: Math.round(size), weight });
      }
    }
  });
  return out;
}
"""


def main():
    roots = ["#testBar", "#testConsole.is-open", "#testPayPanel", "#adminResvQueue", "#testBookings"]
    report = {}
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files"])
        for theme in ("light", "dark"):
            for w, h, mob in ((390, 844, True), (1280, 900, False)):
                ctx = b.new_context(viewport={"width": w, "height": h}, is_mobile=mob, has_touch=mob,
                                    locale="ko-KR", color_scheme=theme)
                pg = ctx.new_page()
                pg.goto(URL)
                pg.wait_for_timeout(700)
                pg.evaluate("document.querySelector('#testConsoleOpen').click()")
                pg.wait_for_timeout(300)
                pg.evaluate("document.querySelector('#testSeed').click()")
                pg.wait_for_timeout(350)
                bad = pg.evaluate(JS, roots)
                # 관리자 화면 입금 배지도 같은 기준으로
                pg.evaluate("document.querySelector('#testConsole [data-test-role=\"admin\"]').click()")
                pg.wait_for_timeout(700)
                bad += pg.evaluate(JS, ["#adminResvQueue"])
                report["%s/%s" % (theme, w)] = len(bad)
                if bad:
                    report["%s/%s detail" % (theme, w)] = sorted(set(json.dumps(x, ensure_ascii=False) for x in bad))[:12]
                ctx.close()
        b.close()
    print(json.dumps(report, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
