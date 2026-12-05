#!/usr/bin/env python3
"""v73 · 실측 — ① 선생님 시트 머리(부제 줄바꿈·별점 줄 정렬) ② 예약 3단계 합계 바 아래 카드.

실행: python3 tests/_probe_v73.py [--shot] [--vp=320,390,1280]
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
SHOT = os.path.join(ROOT, "preview", "v73_probe")
DO_SHOT = "--shot" in sys.argv
if DO_SHOT:
    os.makedirs(SHOT, exist_ok=True)

VPS = [(320, 568), (390, 844), (1280, 900)]
for a in sys.argv[1:]:
    if a.startswith("--vp="):
        VPS = [(int(x), {"320": 568, "390": 844, "1280": 900}[x]) for x in a.split("=", 1)[1].split(",")]

HEAD = r"""
() => {
  const out = {};
  const sc = document.querySelector('.sheet-backdrop.is-open');
  const root = sc || document.querySelector('#teacherPane');
  if (!root) return null;
  const q = (s) => root.querySelector(s);
  const box = (el) => { if (!el) return null; const r = el.getBoundingClientRect();
    const cs = getComputedStyle(el);
    return { x: Math.round(r.left * 10) / 10, y: Math.round(r.top * 10) / 10,
             w: Math.round(r.width * 10) / 10, h: Math.round(r.height * 10) / 10,
             mw: cs.maxWidth, fs: cs.fontSize, lh: cs.lineHeight, ws: cs.whiteSpace, disp: cs.display }; };
  const head = q('.sheet-head');
  out.head = box(head);
  out.av = box(q('.sheet-av'));
  out.main = box(q('.sheet-head-main'));
  out.name = box(q('.sheet-name'));
  out.fav = box(q('.t-fav, .sheet-fav'));
  out.rating = box(q('.sheet-rating'));
  const sub = q('.sheet-sub');
  out.sub = box(sub);
  if (sub) {
    const range = document.createRange();
    range.selectNodeContents(sub);
    const rects = [...range.getClientRects()].filter(r => r.width > 0.5 && r.height > 0.5)
      .map(r => ({ x: Math.round(r.left), y: Math.round(r.top), w: Math.round(r.width), h: Math.round(r.height) }));
    // 단어(span) 별 위치
    const words = [...sub.children].map(el => box(el));
    const lines = {};
    rects.forEach(r => { const k = Math.round(r.top); lines[k] = lines[k] || []; lines[k].push(r); });
    out.subLines = Object.keys(lines).sort((a,b)=>a-b).map(k => ({ y: +k, rects: lines[k], text: lines[k].map(r=>'').join('') }));
    out.subWords = words;
    out.subText = sub.textContent.trim();
  }
  const ratingKids = q('.sheet-rating') ? [...q('.sheet-rating').children].map(box) : [];
  out.ratingKids = ratingKids;
  // 별점 줄의 첫 글자 x (아이콘 포함)
  const b = q('.sheet-rating b');
  out.ratingB = box(b);
  // 시트 패널 안쪽 여백
  const panel = head ? head.parentElement : null;
  out.panelPad = panel ? getComputedStyle(panel).padding : null;
  // 헤더의 부제·이름열 시작 x
  out.nameX = out.name ? out.name.x : null;
  out.avX = out.av ? out.av.x : null;
  out.ratingX = out.rating ? out.rating.x : null;
  return out;
}
"""

BOOK = r"""
() => {
  const out = {};
  const tb = document.getElementById('bookTotalBar');
  out.barHidden = tb ? tb.hidden : null;
  if (tb && !tb.hidden) { const br = tb.getBoundingClientRect();
    out.bar = { top: Math.round(br.top), bottom: Math.round(br.bottom), h: Math.round(br.height) }; }
  out.passes = [...document.querySelectorAll('#passList .pass')].map(el => {
    const r = el.getBoundingClientRect();
    return { id: el.getAttribute('data-pass'), top: Math.round(r.top), bottom: Math.round(r.bottom),
             h: Math.round(r.height), on: el.classList.contains('is-on') };
  });
  // 스크롤 조상 사슬
  let el = document.querySelector('#passList');
  const chain = [];
  while (el && el !== document.documentElement) {
    const cs = getComputedStyle(el);
    const oy = cs.overflowY;
    chain.push({ tag: el.tagName.toLowerCase(),	id: el.id || '', cls: (el.className||'').toString().slice(0,30),
                 oy, sh: el.scrollHeight, ch: el.clientHeight, st: Math.round(el.scrollTop),
                 max: el.scrollHeight - el.clientHeight, pb: cs.paddingBottom });
    el = el.parentElement;
  }
  out.chain = chain;
  out.winY = Math.round(scrollY);
  const list = document.querySelector('#passList');
  const lr = list.getBoundingClientRect();
  out.list = { top: Math.round(lr.top), bottom: Math.round(lr.bottom), pb: getComputedStyle(list).paddingBottom };
  const wrap = document.getElementById('passList').parentElement;
  out.wrap = { pb: getComputedStyle(wrap).paddingBottom, mb: getComputedStyle(wrap).marginBottom };
  return out;
}
"""


def boot(page):
    page.goto(URL)
    page.wait_for_function("window.__ttokttokBooted === true", timeout=25000)
    page.wait_for_timeout(250)


def login(page, who="customer", wait=2300):
    boot(page)
    page.eval_on_selector('[data-login="%s"]' % who, "el => el.click()")
    page.wait_for_timeout(wait)


def tab(page, mode, t, wait=700):
    page.eval_on_selector('.tabbar[data-mode="%s"] .tabbtn[data-tab="%s"]' % (mode, t), "el => el.click()")
    page.wait_for_timeout(wait)


def main():
    res = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
        for w, h in VPS:
            for ts in ("md", "xl"):
                ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2 if w < 1000 else 1,
                                    is_mobile=w < 1000, has_touch=w < 1000, locale="ko-KR")
                ctx.add_init_script("try{localStorage.setItem('ttokttok_theme_v1','light');"
                                    "localStorage.setItem('ttokttok_textsize_v1','%s');"
                                    "localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}" % ts)
                page = ctx.new_page()
                tag = "%d_%s" % (w, ts)
                login(page)
                tab(page, "customer", "teachers", 900)
                page.eval_on_selector("#teacherList .teacher [data-teacher-open]", "el => el.click()")
                page.wait_for_timeout(800)
                res.append({"k": "head|" + tag, "v": page.evaluate(HEAD)})
                if DO_SHOT:
                    page.screenshot(path=os.path.join(SHOT, tag + "_head.png"))
                    try:
                        page.locator(".sheet-head").first.screenshot(path=os.path.join(SHOT, tag + "_head_only.png"))
                    except Exception:
                        pass
                if w < 1280:
                    page.keyboard.press("Escape")
                    page.wait_for_timeout(300)

                tab(page, "customer", "booking", 700)
                page.eval_on_selector('#provinceQuick [data-prov="서울"]', "el => el.click()")
                page.wait_for_timeout(200)
                page.select_option("#bookDistrict", "강남구")
                page.fill("#bookAddress", "대치동 123-4, 101동 1203호")
                page.eval_on_selector('#bookSyms [data-val="뇌졸중·편마비"]', "el => el.click()")
                page.eval_on_selector('[data-next="1"]', "el => el.click()")
                page.wait_for_timeout(500)
                page.eval_on_selector("#bookDates .date-chip", "el => el.click()")
                page.wait_for_timeout(200)
                page.eval_on_selector("#bookSlots .slot:not([disabled])", "el => el.click()")
                page.eval_on_selector('[data-next="2"]', "el => el.click()")
                page.wait_for_timeout(600)
                res.append({"k": "book3|" + tag, "v": page.evaluate(BOOK)})
                page.eval_on_selector('#passList [data-pass="p8"]', "el => el.click()")
                page.wait_for_timeout(800)
                res.append({"k": "pick8|" + tag, "v": page.evaluate(BOOK)})
                if DO_SHOT:
                    page.screenshot(path=os.path.join(SHOT, tag + "_pick8.png"))
                ctx.close()
        b.close()
    for r in res:
        print(r["k"], json.dumps(r["v"], ensure_ascii=False))


if __name__ == "__main__":
    main()
