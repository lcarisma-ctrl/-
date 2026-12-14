#!/usr/bin/env python3
"""v113 · 디테일 전수 점검 — 긴 문장 줄바꿈(가운뎃점) · 잘린 글자 · 시트 내부 스크롤·하단 여백.

화면: 고객 5탭 + 시트 4종 + 예약 3단계 + 상품 페이지 / 선생님·관리자 탭 + 상세.
폭: 390 · 1280, 글자 크기: 보통 · 아주 크게.

출력: 위반 목록(화면·폭·규칙·선택자·값). 위반 0이면 exit 0.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB + (":" + os.environ["LD_LIBRARY_PATH"] if os.environ.get("LD_LIBRARY_PATH") else "")
from playwright.sync_api import sync_playwright  # noqa: E402

URL = "file://" + os.path.join(ROOT, "index.html") + "?intro=0&skipTutorial=1&auth=demo"

AUDIT = r"""
() => {
  const out = { dots: [], clip: [], sheets: [], cut: [] };
  const vis = (el) => { const cs = getComputedStyle(el); const r = el.getBoundingClientRect();
    return cs.display !== 'none' && cs.visibility !== 'hidden' && r.width > 0 && r.height > 0; };

  /* 1) 가운뎃점이 줄 끝/줄 앞에 남는 곳 — v76 DOT_PROBE와 같은 판정 */
  const BLOCK = /^(block|flex|grid|list-item|table|table-cell|table-row|flow-root)$/;
  const isBlock = (el) => BLOCK.test(getComputedStyle(el).display);
  function charsOf(el) {
    const res = [];
    const push = (node) => {
      for (const ch of node.childNodes) {
        if (ch.nodeType === 3) {
          const t = ch.nodeValue;
          for (let i = 0; i < t.length; i++) {
            const rg = document.createRange(); rg.setStart(ch, i); rg.setEnd(ch, i + 1);
            const r = rg.getBoundingClientRect();
            if (!r.width && !r.height) continue;
            res.push({ ch: t[i], top: Math.round(r.top), left: Math.round(r.left) });
          }
        } else if (ch.nodeType === 1) {
          if (!vis(ch) || isBlock(ch)) continue;
          push(ch);
        }
      }
    };
    push(el);
    return res;
  }
  for (const el of document.querySelectorAll('p,li,div,b,small,span,em,strong,h1,h2,h3,h4,td,dd,dt,button,a,label')) {
    if (!vis(el)) continue;
    if (el.closest('.sr-only') || el.closest('[aria-hidden="true"]')) continue;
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
      if (k > 0 && L.first === '\u00B7') out.dots.push({ k: 'lead', el: (el.className || '').toString().slice(0, 30), t: text.slice(0, 60) });
      if (k < lines.length - 1 && L.last === '\u00B7') out.dots.push({ k: 'tail', el: (el.className || '').toString().slice(0, 30), t: text.slice(0, 60) });
    }
  }

  /* 2) 글자가 잘린 곳 — 넘치는 글자를 감춘 상자(overflow hidden)인데 스크롤이 더 있다 */
  for (const el of document.querySelectorAll('body *')) {
    if (!vis(el)) continue;
    const cs = getComputedStyle(el);
    if (!/hidden|clip/.test(cs.overflowX)) continue;
    if (el.closest('.sr-only') || el.classList.contains('sr-only') || el.classList.contains('b101-hide')) continue;
    if (el.closest('[aria-hidden="true"]')) continue;
    if (el.getBoundingClientRect().width <= 4 || el.getBoundingClientRect().height <= 4) continue;
    if (!el.children.length && !(el.textContent || '').trim()) continue;
    if (cs.textOverflow === 'ellipsis') continue;          /* 말줄임은 의도된 표시 */
    if (el.scrollWidth > el.clientWidth + 2) {
      out.cut.push({ sel: (el.id ? '#' + el.id + ' ' : '') + (el.className || '').toString().slice(0, 40),
                     sw: el.scrollWidth, cw: el.clientWidth, t: (el.textContent || '').replace(/\s+/g, ' ').slice(0, 40) });
    }
  }

  /* 3) 열린 시트 — 본문 스크롤이 바닥까지 닿는지, 마지막 내용이 바닥 여백을 갖는지, 발이 본문을 덮지 않는지 */
  for (const sheet of document.querySelectorAll('.sheet-backdrop.is-open, .bsheet101.is-open, .rules-sheet, [id$="Sheet"].is-open')) {
    if (!vis(sheet)) continue;
    const body = sheet.querySelector('.sheet-scroll, .bsheet101-body');
    if (!body || !vis(body)) continue;
    const bs = getComputedStyle(body);
    const foot = sheet.querySelector('.sheet-foot, .bsheet101-foot, .bsheet101-bar');
    /* 바닥까지 스크롤한 뒤 마지막 내용이 본문 안에 들어오는지·발에 가리지 않는지 잰다 */
    const had = body.scrollTop;
    body.scrollTop = body.scrollHeight;
    const last = [...body.children].filter(vis).pop();
    const contentBottom = last ? last.getBoundingClientRect().bottom : 0;
    const bodyBottom = body.getBoundingClientRect().bottom;
    const footTop = foot && vis(foot) ? foot.getBoundingClientRect().top : null;
    out.sheets.push({
      id: sheet.id || (sheet.className || '').toString().slice(0, 24),
      scrollable: bs.overflowY === 'auto' || bs.overflowY === 'scroll',
      padB: Math.round(parseFloat(bs.paddingBottom) || 0),
      gap: Math.round(bodyBottom - contentBottom),
      footGap: footTop === null ? null : Math.round(footTop - contentBottom),
    });
    body.scrollTop = had;
  }
  return out;
}
"""

VIOL = []


def audit(pg, tag):
    r = pg.evaluate(AUDIT)
    for d in r["dots"]:
        VIOL.append({"screen": tag, "rule": "DOT", "msg": "가운뎃점이 줄 %s에 남음" % ("끝" if d["k"] == "tail" else "앞"),
                     "sel": d["el"], "t": d["t"]})
    for c in r["cut"]:
        VIOL.append({"screen": tag, "rule": "CUT", "msg": "가로로 잘린 글자 %d > %d" % (c["sw"], c["cw"]), "sel": c["sel"], "t": c["t"]})
    for s in r["sheets"]:
        if s["gap"] < 8:
            VIOL.append({"screen": tag, "rule": "TAIL", "msg": "바닥에서 마지막 내용 여백 %dpx" % s["gap"], "sel": s["id"]})
        if s["footGap"] is not None and s["footGap"] < 0:
            VIOL.append({"screen": tag, "rule": "FOOT", "msg": "발이 마지막 내용을 %dpx 덮음" % (-s["footGap"]), "sel": s["id"]})
    return r


def open_customer(pg):
    pg.eval_on_selector('[data-login="customer"]', "el => el.click()")
    pg.wait_for_timeout(1700)


def tab(t):
    def f(pg):
        pg.evaluate("(t) => { const b=[...document.querySelectorAll('.tabbtn')].find(x=>x.dataset.tab===t); if(b) b.click(); }", t)
        pg.wait_for_timeout(550)
    return f


def esc(pg, ms=400):
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(ms)


def run():
    with sync_playwright() as p:
        br = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
        for (w, h, mob) in ((390, 844, True), (1280, 900, False)):
            for scale in ("md", "xl"):
                ctx = br.new_context(viewport={"width": w, "height": h}, device_scale_factor=1,
                                     is_mobile=mob, has_touch=mob, locale="ko-KR")
                ctx.add_init_script("try{localStorage.setItem('ttokttok_textsize_v1','%s');"
                                    "localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}" % scale)
                pg = ctx.new_page()
                pg.goto(URL)
                pg.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
                pg.wait_for_timeout(320)
                base = "%d/%s" % (w, scale)
                open_customer(pg)
                for t in ("home", "teachers", "booking", "journal", "mypage"):
                    tab(t)(pg)
                    audit(pg, base + "/c-" + t)
                # 고객 시트
                tab("teachers")(pg)
                pg.evaluate("() => { const c=document.querySelector('#teacherList .t-open'); if(c) c.click(); }")
                pg.wait_for_timeout(650)
                audit(pg, base + "/c-teacher-sheet")
                esc(pg)
                tab("mypage")(pg)
                for sel, name in (("#mpSettings", "settings"), ("#mpNotifRow", "notif")):
                    pg.evaluate("(s) => { const b=document.querySelector(s); if(b) b.click(); }", sel)
                    pg.wait_for_timeout(550)
                    audit(pg, base + "/c-" + name)
                    esc(pg)
                pg.evaluate("() => { const b=[...document.querySelectorAll('[data-safety-open]')].find(x=>x.getBoundingClientRect().height>0); if(b) b.click(); }")
                pg.wait_for_timeout(550)
                audit(pg, base + "/c-safety")
                esc(pg)
                # 일지 쓰기/읽기
                tab("journal")(pg)
                pg.evaluate("() => { const b=document.querySelector('#journalSeg82 [data-jseg=\"record\"]'); if(b) b.click(); }")
                pg.wait_for_timeout(450)
                for sub in ("write", "read"):
                    pg.evaluate("(v) => { const b=document.querySelector('#journalSub107 [data-js107=\"'+v+'\"]'); if(b) b.click(); }", sub)
                    pg.wait_for_timeout(450)
                    audit(pg, base + "/c-journal-" + sub)
                # 예약 3단계
                pg.evaluate("() => window.__ttokttokBook101 && window.__ttokttokBook101.open()")
                pg.wait_for_timeout(420)
                audit(pg, base + "/c-book1")
                pg.evaluate("() => { const s=document.querySelector('#bookProvince'); s.value='서울'; s.dispatchEvent(new Event('change',{bubbles:true})); }")
                pg.wait_for_timeout(140)
                pg.select_option("#bookDistrict", "강남구")
                pg.evaluate("""() => { const a=document.querySelector('#bookAddress'); a.value='대치동 123-4, 101동 1203호';
                        a.dispatchEvent(new Event('input',{bubbles:true})); a.dispatchEvent(new Event('change',{bubbles:true})); }""")
                pg.eval_on_selector('#bookSyms [data-val="뇌졸중·신경계 재활"]', "el => el.click()")
                pg.eval_on_selector("#bookDates .date-chip", "el => el.click()")
                pg.wait_for_timeout(180)
                pg.evaluate("() => { const b=[...document.querySelectorAll('#bookSlots .slot')].find(x=>!x.disabled); if(b) b.click(); }")
                pg.wait_for_timeout(160)
                pg.eval_on_selector('[data-next="1"]', "el => el.click()")
                pg.wait_for_timeout(520)
                audit(pg, base + "/c-book2")
                pg.evaluate("() => { const b=document.getElementById('bookNextFoot103'); if(b) b.click(); }")
                pg.wait_for_timeout(700)
                audit(pg, base + "/c-book3")
                pg.evaluate("() => { const s=document.querySelector('#bookSheet101 .bsheet101-body'); if(s) s.scrollTop=99999; }")
                pg.wait_for_timeout(400)
                audit(pg, base + "/c-book3-bottom")
                esc(pg)
                # 역할
                for role in ("teacher", "admin"):
                    pg.evaluate("() => { const p=document.querySelector('#rolePill'); if(p) p.click(); }")
                    pg.wait_for_timeout(250)
                    pg.evaluate("(r) => { const b=document.querySelector('#roleSheet [data-role-switch=\"'+r+'\"]'); if(b) b.click(); }", role)
                    pg.wait_for_timeout(1700)
                    esc(pg, 700)
                    tabs = pg.evaluate("() => [...new Set([...document.querySelectorAll('.tabbar .tabbtn')].map(b=>b.dataset.tab))]") or []
                    for t in tabs:
                        tab(t)(pg)
                        audit(pg, base + "/" + role[0] + "-" + str(t))
                ctx.close()
        br.close()


def main():
    run()
    print("위반 %d건" % len(VIOL))
    seen = {}
    for v in VIOL:
        key = (v["rule"], v["screen"], v["sel"], v["msg"])
        seen[key] = seen.get(key, 0) + 1
    for (rule, screen, sel, msg), n in sorted(seen.items()):
        print("  %-4s %-24s %-34s %s%s" % (rule, screen, sel[:34], msg, (" ×%d" % n) if n > 1 else ""))
    json.dump(VIOL, open(os.path.join(ROOT, ".qa", "detail_v113.json"), "w"), ensure_ascii=False, indent=1)
    return 1 if VIOL else 0


if __name__ == "__main__":
    sys.exit(main())
