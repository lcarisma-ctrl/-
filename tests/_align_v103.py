#!/usr/bin/env python3
"""v103 · 칸(탭·세그먼트·날짜·칩) 안 글자의 가로 중심이 칸 중심에서 2px 넘게 벗어난 곳을 센다."""
import os, sys, json
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu")
from playwright.sync_api import sync_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = "file://" + os.path.join(ROOT, "index.html")
JS = r"""
() => {
  const sels = ['nav.tabbar .tabbtn', '.segmented > button', '.seg88 > button', '.tabbar94 .tabbtn',
    '#bookDates .date-chip', '.week-chip', '.d3-filter .chip', '#teacherFilters button', '.mp-text-card .segmented button'];
  const out = [];
  const seen = new Set();
  for (const sel of sels) {
    document.querySelectorAll(sel).forEach((el) => {
      if (seen.has(el)) return; seen.add(el);
      const r = el.getBoundingClientRect();
      if (r.width < 20 || r.height < 10) return;
      const cs = getComputedStyle(el);
      if (cs.display === 'none' || cs.visibility === 'hidden') return;
      // 라벨+배지 그룹의 경계 = 자식 요소 전체의 합집합
      let left = Infinity, right = -Infinity;
      const walk = (node) => {
        node.childNodes.forEach((n) => {
          if (n.nodeType === 3) {
            const t = String(n.nodeValue || '').trim(); if (!t) return;
            const rg = document.createRange(); rg.selectNodeContents(n);
            const rr = rg.getBoundingClientRect(); if (rr.width < 1) return;
            left = Math.min(left, rr.left); right = Math.max(right, rr.right);
          } else if (n.nodeType === 1) {
            const kr = n.getBoundingClientRect(); if (kr.width < 1) return;
            left = Math.min(left, kr.left); right = Math.max(right, kr.right);
          }
        });
      };
      walk(el);
      if (!isFinite(left)) { left = r.left; right = r.right; }
      const tc = (left + right) / 2, bc = r.left + r.width / 2;
      const d = Math.abs(tc - bc);
      if (d > 2) out.push({ sel, id: el.id || '', w: Math.round(r.width), off: Math.round(d * 10) / 10, text: (el.textContent || '').trim().slice(0, 14) });
    });
  }
  return out;
}
"""
def main():
    W = int(os.environ.get("W", "390"))
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files"])
        ctx = b.new_context(viewport={"width": W, "height": 900 if W > 600 else 844}, is_mobile=W < 600, has_touch=W < 600, locale="ko-KR")
        pg = ctx.new_page(); pg.goto(URL); pg.wait_for_function("window.__ttokttokBooted === true", timeout=25000)
        pg.wait_for_timeout(500); pg.eval_on_selector('[data-login="customer"]', "el => el.click()"); pg.wait_for_timeout(700)
        found = []
        tabs = ["home", "teachers", "booking", "chat", "mypage"]
        for t in tabs:
            pg.evaluate("(t) => { const b=document.querySelector('.tabbar[data-mode=customer] .tabbtn[data-tab='+t+']'); if (b) b.click(); }", t)
            pg.wait_for_timeout(350)
            for x in pg.evaluate(JS): x['screen'] = 'customer/' + t; found.append(x)
        # 선생님 모드
        pg.evaluate("() => { const p=document.querySelector('#rolePill'); if (p) p.click(); }"); pg.wait_for_timeout(300)
        pg.evaluate("() => { const b=document.querySelector('[data-role-switch=therapist]'); if (b) b.click(); }"); pg.wait_for_timeout(700)
        for t in ["tp-home", "tp-schedule", "tp-journal", "tp-settle", "tp-mypage"]:
            pg.evaluate("(t) => { const b=document.querySelector('.tabbar[data-mode=therapist] .tabbtn[data-tab='+t+']'); if (b) b.click(); }", t)
            pg.wait_for_timeout(350)
            for x in pg.evaluate(JS): x['screen'] = 'teacher/' + t; found.append(x)
        b.close()
    print(json.dumps({"width": W, "count": len(found), "items": found[:40]}, ensure_ascii=False, indent=1))
main()
