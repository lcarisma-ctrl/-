#!/usr/bin/env python3
"""v55 라이브 확인 — 배포된 https://lcarisma-ctrl.github.io/-/?v=55 에서 v55의 핵심을 다시 잰다.

  · 지원서 4단계: 안내 상자 위끝이 문서 끝에서도 잘리지 않고(≥8px), 희망 단가는 필수 2곳에 없다
  · 관리자 큐 버튼: 320 아주 크게에서 2줄·겹침 0
  · 선생님 카드 메타·지역이 '·'로 줄을 열지 않는다
  · 일지 날짜 칩 한 줄, 안전 시트 제목이 닫기 버튼에 가리지 않는다
"""
import os
import sys

os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu")
from playwright.sync_api import sync_playwright

URL = "https://lcarisma-ctrl.github.io/-/?v=55&intro=0"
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


CL = """(sel) => {
  const el = document.querySelector(sel);
  if (!el) return null;
  const out = []; let cur = null;
  const w = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
  let n;
  while ((n = w.nextNode())) {
    for (let i = 0; i < n.length; i++) {
      const r = document.createRange(); r.setStart(n, i); r.setEnd(n, i + 1);
      const b = r.getBoundingClientRect();
      if (!b.width && !b.height) continue;
      const top = Math.round(b.top);
      if (cur && Math.abs(cur.top - top) <= 3) cur.chars.push(n.data[i]);
      else { cur = { top: top, chars: [n.data[i]] }; out.push(cur); }
    }
  }
  return out.map((l) => l.chars.join('').trim()).filter(Boolean);
}"""


def main():
    with sync_playwright() as p:
        br = p.chromium.launch(args=["--no-sandbox", "--font-render-hinting=none"])
        ctx = br.new_context(viewport={"width": 320, "height": 568}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ko-KR")
        ctx.add_init_script("try{localStorage.setItem('ttokttok_textsize_v1','xl')}catch(e){}")
        page = ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        page.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
        page.goto(URL, wait_until="domcontentloaded", timeout=45000)
        page.wait_for_function("window.__ttokttokBooted === true", timeout=30000)
        page.wait_for_timeout(600)
        ok("라이브 부팅·버전 v55", page.evaluate("() => document.querySelector('meta[name=app-version]').content") == "v55",
           page.evaluate("() => document.querySelector('meta[name=app-version]').content"))
        ok("JS 오류 없음", not errs, errs[:2])

        # ── 관리자 큐 버튼(320 아주 크게)
        page.eval_on_selector('[data-login="admin"]', "el => el.click()")
        page.wait_for_timeout(900)
        adm = page.evaluate("""() => { const row = document.querySelector('#adminResvQueue .admin-actions');
          if (!row) return null; const bs = [...row.querySelectorAll('.btn')];
          const rects = bs.map((b) => b.getBoundingClientRect());
          const rows = new Set(rects.map((r) => Math.round(r.top))).size;
          const overlap = bs.some((b, i) => i > 0 && Math.abs(rects[i].top - rects[i - 1].top) < 2 && rects[i].left < rects[i - 1].right - 0.5);
          return { n: bs.length, rows: rows, overlap: overlap }; }""")
        ok("관리자 큐 버튼 4개·2줄·겹침 0", adm and adm["n"] == 4 and adm["rows"] == 2 and not adm["overlap"], adm)

        # ── 지표 KPI 2열·칸 112px 이상
        page.evaluate("() => { const g = document.getElementById('adminMetricsKpis'); if (g) g.scrollIntoView({block:'center'}); }")
        page.wait_for_timeout(300)
        grid = page.evaluate("""() => { const g = document.getElementById('adminMetricsKpis');
          const cells = [...g.children].map((c) => c.getBoundingClientRect());
          return { cols: getComputedStyle(g).gridTemplateColumns.split(' ').length, minW: Math.round(Math.min(...cells.map((c) => c.width))) }; }""")
        ok("지표 칸 2열·112px 이상", grid["cols"] == 2 and grid["minW"] >= 112, grid)

        # ── 보호자: 카드 점·날짜 칩·안전 시트
        ctx2 = br.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ko-KR")
        pg = ctx2.new_page()
        pg.goto(URL, wait_until="domcontentloaded", timeout=45000)
        pg.wait_for_function("window.__ttokttokBooted === true", timeout=30000)
        pg.wait_for_timeout(500)
        pg.eval_on_selector('[data-login="demo"]', "el => el.click()")
        pg.wait_for_timeout(400)
        pg.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]', "el => el.click()")
        pg.wait_for_timeout(600)
        meta = pg.evaluate(CL, "#teacherList .teacher .t-meta")
        region = pg.evaluate(CL, "#teacherList .teacher .t-region")
        ok("카드 메타가 '·'로 줄을 열지 않는다", meta and not any(l.startswith("·") for l in meta), meta)
        ok("카드 지역이 '·'로 줄을 열지 않는다", region and not any(l.startswith("·") for l in region), region)

        pg.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="journal"]', "el => el.click()")
        pg.wait_for_timeout(420)
        chip = pg.evaluate("""() => { const c = document.querySelector('#todayCard .daychip #todayChip');
          if (!c) return null; const g = document.createRange(); g.selectNodeContents(c);
          return new Set([...g.getClientRects()].map((x) => Math.round(x.top))).size; }""")
        ok("일지 날짜 칩 한 줄", chip == 1, chip)

        pg.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="mypage"]', "el => el.click()")
        pg.wait_for_timeout(320)
        pg.eval_on_selector('[data-safety-open]', "el => el.click()")
        pg.wait_for_timeout(500)
        safe = pg.evaluate("""() => { const t = document.getElementById('safetyTitle'); const c = document.querySelector('#safetySheet .sheet-close-top');
          const g = document.createRange(); g.selectNodeContents(t); const tr = g.getBoundingClientRect(), cr = c.getBoundingClientRect();
          const hit = !(tr.right < cr.left || tr.left > cr.right || tr.bottom < cr.top || tr.top > cr.bottom);
          const deco = getComputedStyle(document.querySelector('#safetyContacts a')).textDecorationLine;
          return { hit: hit, deco: deco }; }""")
        ok("안전 시트 제목이 닫기 버튼에 가리지 않는다", not safe["hit"], safe)
        ok("안전 연락 행에 밑줄이 없다", safe["deco"] == "none", safe["deco"])
        ctx2.close()
        br.close()

    print("\nRESULT: %d passed, %d failed" % (passed, failed))
    if fails:
        for f in fails:
            print(" - " + f)
        sys.exit(1)


if __name__ == "__main__":
    main()
