#!/usr/bin/env python3
"""v77 · 예약 3·4단계 기하 측정 (마감 9차) — 회차권 카드 배치·마법사 높이·여백.

320·390·768·1280 × 라이트로 예약 3단계(회차권)와 4단계(확인·결제)를 열어
  · #passList 카드 위치·폭·높이·금액 오른쪽 끝 거리
  · #bookingWizard / #wstep-3 / #wstep-4 높이와 page-head·stepper 여백
  · 선생님 카드 높이(참고)
를 JSON으로 남긴다.

실행: python3 tests/_probe_v77_book.py [--out=name.json]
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
OUT = os.path.join(ROOT, "tests", "_logs", "probe_v77_book.json")
for a in sys.argv[1:]:
    if a.startswith("--out="):
        OUT = os.path.join(ROOT, "tests", "_logs", a.split("=", 1)[1])

VPS = [(320, 568), (390, 844), (768, 1024), (1280, 900)]

GEO = r"""
() => {
  const r = (el) => { if (!el) return null; const b = el.getBoundingClientRect();
    return { top: Math.round(b.top + scrollY), left: Math.round(b.left), w: Math.round(b.width),
             h: Math.round(b.height), bottom: Math.round(b.bottom + scrollY), right: Math.round(b.right) }; };
  const q = (s) => document.querySelector(s);
  const out = { win: innerWidth, vh: innerHeight, docH: document.documentElement.scrollHeight };
  out.head = r(q('#screen-booking .page-head'));
  out.stepper = r(q('#bookingStepper'));
  out.wizard = r(q('#bookingWizard'));
  out.step = r(q('.wstep.is-active'));
  out.title = r(q('.wstep.is-active .wstep-title'));
  out.passList = r(q('#passList'));
  out.passes = [...document.querySelectorAll('#passList .pass')].map((el) => {
    const pr = el.querySelector('.pass-price b');
    const b = el.getBoundingClientRect();
    const pb = pr ? pr.getBoundingClientRect() : null;
    return { id: el.getAttribute('data-pass'), top: Math.round(b.top + scrollY), left: Math.round(b.left),
             w: Math.round(b.width), h: Math.round(b.height),
             nameW: Math.round((el.querySelector('.pass-main') || el).getBoundingClientRect().width),
             priceGap: pb ? Math.round(pb.left - b.left) : null };
  });
  out.grid = (() => { const el = q('#passList'); if (!el) return null;
    const cs = getComputedStyle(el); return { display: cs.display, cols: cs.gridTemplateColumns, gap: cs.gap }; })();
  out.totalBar = r(q('#bookTotalBar'));
  out.nav = r(q('.wstep.is-active .wiz-nav'));
  out.bookSummary = r(q('#bookSummary'));
  out.consent = r(q('#bookConsentCard'));
  out.form = r(q('.wiz4-right .form'));
  out.cards = [...document.querySelectorAll('#teacherList .teacher')].slice(0, 3).map((el) => r(el));
  return out;
}
"""


def boot(page):
    page.goto(URL)
    page.wait_for_function("window.__ttokttokBooted === true", timeout=25000)
    page.wait_for_timeout(300)


def login(page, who="customer"):
    boot(page)
    page.eval_on_selector('[data-login="%s"]' % who, "el => el.click()")
    page.wait_for_timeout(2200)


def go_step(page, n):
    """1단계 입력을 채우고 n단계까지 이동한다(기존 스윕과 같은 경로)."""
    page.eval_on_selector('.tabbtn[data-tab="booking"]', "el => el.click()")
    page.wait_for_timeout(500)
    page.eval_on_selector('#provinceQuick [data-prov="서울"]', "el => el.click()")
    page.wait_for_timeout(150)
    page.select_option("#bookDistrict", "강남구")
    page.fill("#bookAddress", "대치동 123-4, 101동 1203호")
    page.eval_on_selector('#bookSyms [data-val="뇌졸중·편마비"]', "el => el.click()")
    page.eval_on_selector('[data-next="1"]', "el => el.click()")
    page.wait_for_timeout(450)
    if n >= 2:
        page.eval_on_selector("#bookDates .date-chip", "el => el.click()")
        page.wait_for_timeout(150)
        page.eval_on_selector("#bookSlots .slot:not([disabled])", "el => el.click()")
        page.eval_on_selector('[data-next="2"]', "el => el.click()")
        page.wait_for_timeout(450)
    if n >= 4:
        page.eval_on_selector('#passList [data-pass="p8"]', "el => el.click()")
        page.wait_for_timeout(250)
        page.eval_on_selector('[data-next="3"]', "el => el.click()")
        page.wait_for_timeout(500)


def main():
    rows = {}
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for w, h in VPS:
            ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=1,
                                is_mobile=w < 1000, has_touch=w < 1000, locale="ko-KR")
            ctx.add_init_script("try{localStorage.setItem('ttokttok_theme_v1','light');"
                                "localStorage.setItem('ttokttok_textsize_v1','md');"
                                "localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}")
            page = ctx.new_page()
            login(page)
            page.eval_on_selector('.tabbtn[data-tab="teachers"]', "el => el.click()")
            page.wait_for_timeout(700)
            rows['teachers|%d' % w] = page.evaluate(GEO)
            go_step(page, 3)
            rows['book3|%d' % w] = page.evaluate(GEO)
            go_step(page, 4) if False else None
            page.eval_on_selector('#passList [data-pass="p8"]', "el => el.click()")
            page.wait_for_timeout(250)
            page.eval_on_selector('[data-next="3"]', "el => el.click()")
            page.wait_for_timeout(600)
            rows['book4|%d' % w] = page.evaluate(GEO)
            ctx.close()
        b.close()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=1)
    for k, v in rows.items():
        print(k, "docH", v.get("docH"), "wizard", (v.get("wizard") or {}).get("h"),
              "step", (v.get("step") or {}).get("h"),
              "grid", (v.get("grid") or {}).get("cols"),
              "passes", [(p["id"], p["w"], p["h"], p["priceGap"]) for p in v.get("passes", [])][:4],
              "cards", [c["h"] for c in v.get("cards", [])])
    print("→", OUT)


if __name__ == "__main__":
    main()
