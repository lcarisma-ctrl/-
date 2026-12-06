#!/usr/bin/env python3
"""v76 · 배포본(또는 로컬 빌드) 실브라우저 확인 — 마감 8차.

  · 줄 끝 가운뎃점 — 320·320아주크게·360·390·768 × 라이트/다크에서 보이는 '·'가
    줄 끝이나 줄 앞에 남지 않는다(숨은 점은 빼고 센다).
  · 768 찾기 레일 머리글('전문분야'/'권역')이 칩 줄에 덮이지 않는다.
  · 관리자 핵심 지표 6칸 — 768·1024는 3열 두 줄(5+1·4+2 아님), 1280은 3열.
  · 768 선생님 카드 꼬리(.t-foot)가 같은 줄에서 같은 높이.
  · CSS 365,632자(@media 안쪽 죽은 규칙 5,873자 정리 뒤) · app-version v76.
  · 단가·수수료·정산·시드, 가로 넘침 0.

실행:
  python3 tests/live_check_v76.py                       # 로컬 index.html
  python3 tests/live_check_v76.py https://…/?v=76      # 라이브
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB

from playwright.sync_api import sync_playwright  # noqa: E402

LIVE = sys.argv[1] if len(sys.argv) > 1 else None
TAG = "live" if LIVE else "local"
URL = LIVE or ("file://" + os.path.join(ROOT, "index.html") + "?intro=0&skipTutorial=1&auth=demo")
SHOT = os.path.join("/workspace/downloads", "ttokttok-v76")
os.makedirs(SHOT, exist_ok=True)

passed, failed, failures = 0, 0, []


def ok(name, cond, extra=""):
    global passed, failed
    if cond:
        passed += 1
    else:
        failed += 1
        failures.append(name + (" :: %s" % (extra,) if extra != "" else ""))


DOT_PROBE = r"""
() => {
  const out = [];
  const visEl = (el) => { const cs = getComputedStyle(el); return cs.display !== 'none' && cs.visibility !== 'hidden'; };
  const BLOCK = /^(block|flex|grid|list-item|table|table-cell|table-row|flow-root)$/;
  const isBlock = (el) => BLOCK.test(getComputedStyle(el).display);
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
            res.push({ ch: t[i], top: Math.round(r.top), left: Math.round(r.left) });
          }
        } else if (ch.nodeType === 1) {
          if (!visEl(ch) || isBlock(ch)) continue;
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
    const lines = [];
    for (const c of cs) {
      let L = lines.find((x) => Math.abs(x.top - c.top) <= 6);
      if (!L) { L = { top: c.top, items: [] }; lines.push(L); }
      L.items.push(c);
    }
    if (lines.length < 2) continue;
    lines.sort((a, b) => a.top - b.top);
    for (const L of lines) { L.items.sort((a, b) => a.left - b.left); L.first = L.items[0].ch; L.last = L.items[L.items.length - 1].ch; }
    const text = lines.map((L) => L.items.map((x) => x.ch).join('')).join(' ').replace(/\s+/g, ' ').trim();
    for (let k = 0; k < lines.length; k++) {
      const L = lines[k];
      if (k > 0 && L.first === '\u00B7') out.push({ k: 'lead', el: (el.className || '').toString().slice(0, 24), full: text.slice(0, 60) });
      if (k < lines.length - 1 && L.last === '\u00B7') out.push({ k: 'tail', el: (el.className || '').toString().slice(0, 24), full: text.slice(0, 60) });
    }
  }
  return out;
}
"""

with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])

    def ctx_for(w, h, theme="light", scale="md"):
        ctx = b.new_context(viewport={"width": w, "height": h}, is_mobile=w < 1000, has_touch=w < 1000, locale="ko-KR")
        ctx.add_init_script("try{localStorage.setItem('ttoktok_theme_v1','%s');"
                            "localStorage.setItem('ttokttok_textsize_v1','%s');"
                            "localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}" % (theme, scale))
        page = ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        page.goto(URL)
        page.wait_for_function("window.__ttokttokBooted === true", timeout=25000)
        page.wait_for_timeout(250)
        return ctx, page, errs

    def over(page):
        return page.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")

    # 1) 점 — 5조합 × 보호자 5탭 + 선생님 시트
    for (w, h, theme, scale) in ((320, 568, "light", "md"), (320, 568, "dark", "xl"),
                                 (360, 740, "light", "md"), (390, 844, "light", "xl"),
                                 (768, 1024, "dark", "md")):
        ctx, page, errs = ctx_for(w, h, theme, scale)
        page.eval_on_selector('[data-login="customer"]', "el => el.click()")
        page.wait_for_timeout(1500)
        bad = []
        for t in ("home", "teachers", "booking", "journal", "mypage"):
            page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="%s"]' % t, "el => el.click()")
            page.wait_for_timeout(520)
            bad += page.evaluate(DOT_PROBE)
        page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]', "el => el.click()")
        page.wait_for_timeout(600)
        page.eval_on_selector("#teacherList .teacher", "el => el.click()")
        page.wait_for_timeout(650)
        bad += page.evaluate(DOT_PROBE)
        nm = "%d/%s/%s" % (w, scale, theme)
        ok("[" + TAG + "] 점 줄 끝·줄 앞 0 · " + nm, not bad, bad[:3])
        ok("[" + TAG + "] 가로 넘침 0 · " + nm, over(page) <= 0, over(page))
        ok("[" + TAG + "] JS 오류 0 · " + nm, not errs, errs[:2])
        if w == 320 and scale == "md":
            page.screenshot(path=os.path.join(SHOT, "v76_live_320_journal.png"))
        ctx.close()

    # 2) 768 레일 머리글
    ctx, page, errs = ctx_for(768, 1024)
    page.eval_on_selector('[data-login="customer"]', "el => el.click()")
    page.wait_for_timeout(1500)
    page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]', "el => el.click()")
    page.wait_for_timeout(800)
    rail = page.evaluate("""() => {
      const l = document.getElementById('railLabelCat'), f = document.getElementById('teacherFilters');
      if (!l || !f) return null;
      const lr = l.getBoundingClientRect(), fr = f.getBoundingClientRect();
      return { labelBottom: Math.round(lr.bottom), chipsTop: Math.round(fr.top), text: (l.textContent || '').trim(),
               h: Math.round(lr.height), w: Math.round(lr.width) };
    }""")
    ok("[" + TAG + "] 768 레일 머리글 보임", bool(rail) and rail["text"] == "전문분야" and rail["h"] >= 10 and rail["w"] >= 40, rail)
    ok("[" + TAG + "] 768 칩 줄이 머리글을 덮지 않음", bool(rail) and rail["chipsTop"] >= rail["labelBottom"] + 2, rail)
    page.screenshot(path=os.path.join(SHOT, "v76_live_768_rail.png"))
    # 3) 768 카드 꼬리
    page.eval_on_selector("#teacherList .teacher", "el => el.scrollIntoView({block:'start'})")
    page.wait_for_timeout(500)
    foots = page.evaluate("""() => [...document.querySelectorAll('#teacherList .teacher')].slice(0, 6).map((c) => {
      const r = c.getBoundingClientRect(); const f = c.querySelector('.t-foot');
      return { top: Math.round(r.top), foot: f ? Math.round(f.getBoundingClientRect().top) : null };
    })""")
    rows = {}
    for c in foots:
        rows.setdefault(c["top"], []).append(c["foot"])
    pairs = [v for v in rows.values() if len(v) > 1]
    ok("[" + TAG + "] 768 카드 꼬리 같은 높이", bool(pairs) and all(max(v) - min(v) <= 1 for v in pairs), pairs)
    page.screenshot(path=os.path.join(SHOT, "v76_live_768_cards.png"))
    ctx.close()

    # 4) 관리자 지표 3+3
    for (w, h) in ((768, 1024), (1024, 800), (1280, 900)):
        ctx, page, errs = ctx_for(w, h)
        page.eval_on_selector('[data-login="admin"]', "el => el.click()")
        page.wait_for_timeout(1400)
        g = page.evaluate("""() => {
          const grid = document.querySelector('#adminMetricsSec .settle-grid');
          if (!grid) return null;
          const cols = getComputedStyle(grid).gridTemplateColumns.split(' ').filter(Boolean).length;
          const rows = {};
          [...grid.children].forEach((t) => { const top = Math.round(t.getBoundingClientRect().top); rows[top] = (rows[top] || 0) + 1; });
          return { cols, rows: Object.values(rows) };
        }""")
        ok("[" + TAG + "] 관리자 지표 %dpx 3열" % w, bool(g) and g["cols"] == 3, g)
        ok("[" + TAG + "] 관리자 지표 %dpx 3+3" % w, bool(g) and sorted(g["rows"]) == [3, 3], g)
        if w == 768:
            page.screenshot(path=os.path.join(SHOT, "v76_live_768_admin.png"))
        ctx.close()

    # 5) CSS·표기·정책
    ctx, page, errs = ctx_for(390, 844)
    info = page.evaluate("""() => { const s = document.querySelector('style').textContent;
      return { css: s.length, media: (s.match(/@media/g) || []).length,
               meta: document.querySelector('meta[name=app-version]').content }; }""")
    ok("[" + TAG + "] CSS 365,632자", info["css"] == 365632, info["css"])
    ok("[" + TAG + "] @media 101개", info["media"] == 101, info["media"])
    ok("[" + TAG + "] app-version v76", info["meta"] == "v76", info["meta"])
    src = page.content()
    ok("[" + TAG + "] 회당 90,000원", "90,000원" in src)
    ok("[" + TAG + "] 4·8·12회권 금액", "320,000원" in src and "592,000원" in src and "840,000원" in src)
    ok("[" + TAG + "] 선생님 70,000원", "70,000원" in src)
    ok("[" + TAG + "] 수수료 22.2%", "22.2%" in src)
    ok("[" + TAG + "] 정산 D+3·15일/말일", "D+3" in src and "말일" in src)
    ok("[" + TAG + "] 시드 예약 TT-261021-7302", "TT-261021-7302" in src)
    page.screenshot(path=os.path.join(SHOT, "v76_live_390_home.png"))
    ctx.close()
    b.close()

print("RESULT: %d passed, %d failed" % (passed, failed))
if failures:
    print("FAILURES:")
    for f in failures:
        print(" - " + f)
    sys.exit(1)
