#!/usr/bin/env python3
"""v78 · 전 화면 실측 캡처 + 계측 (마감 10차) — v77 도구를 그대로 이어받는다.

320·360·390·768·1024(가로 768)·1280 × 라이트/다크/아주 크게로 주요 화면·시트를 열어
가로 넘침·글자 잘림·44px 미만 누름 영역·시트 내부 스크롤·탭바 위 잘림을 남긴다.

320×568 · 390×844 · 1280×900 × 라이트/다크로 주요 화면을 실제로 열어
  · 스크린샷(preview/v75_sweep/{vp}_{theme}_{screen}.png)
  · 가로 넘침 / 글자 잘림(scrollWidth·clientHeight) / 44px 미만 누름 영역
  · 탭바 위로 잘린 내용(마지막 블록 bottom > 탭바 top)
을 JSON(tests/_logs/sweep_v75.json)으로 남긴다.

실행: python3 tests/_sweep_v78.py [--only=names] [--vp=320,360,390,768,1280]
      SWEEP_OUT=v77_xl SWEEP_JSON=sweep_v77_xl.json SWEEP_SCALE=xl python3 tests/_sweep_v78.py   # 기준선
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
SHOT = os.path.join(ROOT, "preview", os.environ.get("SWEEP_OUT", "v78_sweep"))
os.makedirs(SHOT, exist_ok=True)

ONLY = set()
VPS = [(320, 568), (360, 740), (390, 844), (768, 1024), (1024, 768), (1280, 900)]
H_OF = {"320": 568, "360": 740, "390": 844, "768": 1024, "1024": 768, "1280": 900}
for a in sys.argv[1:]:
    if a.startswith("--only="):
        ONLY = set(a.split("=", 1)[1].split(","))
    if a.startswith("--vp="):
        VPS = [(int(x), H_OF[x]) for x in a.split("=", 1)[1].split(",")]

PROBE = r"""
() => {
  const W = innerWidth, H = innerHeight;
  const de = document.documentElement;
  const vis = (el) => { const cs = getComputedStyle(el); return cs.display !== 'none' && cs.visibility !== 'hidden' && el.getBoundingClientRect().width > 0; };
  const out = { win: W, vh: H, ofx: Math.round((de.scrollWidth - W) * 10) / 10, offscreen: [], clippedText: [], smallTargets: [], bottomCut: null };
  const inScroller = (el) => { let p = el.parentElement; while (p && p !== document.body) {
      const ps = getComputedStyle(p);
      if (['auto','scroll','hidden','clip'].includes(ps.overflowX)) return true; p = p.parentElement; }
    return false; };
  // 화면 밖으로 나간 요소
  for (const el of document.querySelectorAll('body *')) {
    if (!vis(el)) continue;
    const cs = getComputedStyle(el);
    if (cs.position === 'fixed') continue;
    const r = el.getBoundingClientRect();
    if (r.width < 1 || r.height < 1) continue;
    if (r.right > W + 1.5 && !inScroller(el)) out.offscreen.push({ tag: el.tagName.toLowerCase(), cls: (el.className||'').toString().slice(0,50), right: Math.round(r.right), txt: (el.textContent||'').trim().slice(0,26) });
  }
  // 잘린 글자 — 넘치는 내용을 감춘 채 글자가 있는 곳
  for (const el of document.querySelectorAll('body *')) {
    if (!vis(el)) continue;
    const cs = getComputedStyle(el);
    if (!['hidden','clip'].includes(cs.overflowY) && !['hidden','clip'].includes(cs.overflowX)) continue;
    const kids = el.children.length;
    const own = [...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim());
    if (!own && !kids) continue;
    const cw = el.clientWidth, ch = el.clientHeight;
    const sw = el.scrollWidth, sh = el.scrollHeight;
    if (sw > cw + 2 && cs.textOverflow !== 'ellipsis') out.clippedText.push({ how: 'x', cls: (el.className||'').toString().slice(0,44), sw, cw, txt: (el.textContent||'').trim().slice(0,26) });
    if (sh > ch + 2 && kids === 0) out.clippedText.push({ how: 'y', cls: (el.className||'').toString().slice(0,44), sh, ch, txt: (el.textContent||'').trim().slice(0,26) });
  }
  for (const el of document.querySelectorAll('button, [role="button"], .tabbtn, a, input[type=checkbox] + span')) {
    if (!vis(el)) continue;
    const r = el.getBoundingClientRect();
    if (r.width < 1 || r.height < 1) continue;
    if (r.height < 43.5 || r.width < 43.5) out.smallTargets.push({ cls: (el.className||'').toString().slice(0,40), w: Math.round(r.width), h: Math.round(r.height), txt: (el.textContent||'').trim().slice(0,18) });
  }
  // 탭바·하단 바 위로 잘린 내용
  const bar = [...document.querySelectorAll('.tabbar')].find(e => getComputedStyle(e).display !== 'none' && e.getBoundingClientRect().height > 0);
  const barTop = bar ? bar.getBoundingClientRect().top : H;
  const scope = document.querySelector('.screen.is-active');
  if (scope) {
    let last = null, maxB = 0;
    for (const el of scope.querySelectorAll(':scope > *, :scope > * > *')) {
      if (!vis(el)) continue;
      const cs = getComputedStyle(el);
      if (cs.position === 'fixed' || cs.position === 'sticky') continue;
      const r = el.getBoundingClientRect();
      if (r.height < 6) continue;
      if (r.bottom > maxB) { maxB = r.bottom; last = el; }
    }
    out.bottomCut = { docH: de.scrollHeight, scrollY: Math.round(scrollY), barTop: Math.round(barTop),
                      lastBottom: Math.round(maxB), over: Math.round(maxB - barTop), last: last ? (last.className||'').toString().slice(0,40) : '' };
  }
  return out;
}
"""

SHEET_PROBE = r"""
() => {
  const W = innerWidth, H = innerHeight;
  const open = [...document.querySelectorAll('.sheet-backdrop.is-open')].filter(e => getComputedStyle(e).display !== 'none');
  if (!open.length) return { open: false };
  const sh = open[open.length - 1];
  const panel = sh.querySelector('.sheet, .sheet-panel, [role="dialog"] > *') || sh;
  const r = panel.getBoundingClientRect();
  const killer = sh.querySelector('.sheet-x, [data-sheet-close], [data-close]');
  const kr = killer ? killer.getBoundingClientRect() : null;
  return { open: true, id: sh.id, top: Math.round(r.top), bottom: Math.round(r.bottom), h: Math.round(r.height), vh: H,
           tallerThanView: r.height > H + 1, offBottom: Math.round(r.bottom - H),
           overflowY: getComputedStyle(panel).overflowY, panelScroll: panel.scrollHeight > panel.clientHeight + 2,
           closeH: kr ? Math.round(kr.height) : null, closeW: kr ? Math.round(kr.width) : null };
}
"""

rows = []


def rid():
    return (0,)


def shot(page, name, full=False):
    try:
        page.screenshot(path=os.path.join(SHOT, name + ".png"), full_page=full)
    except Exception as e:
        print("  shot fail", name, str(e)[:80])


def rec(tag, page, sheet=False):
    m = page.evaluate(PROBE)
    if sheet:
        m["sheet"] = page.evaluate(SHEET_PROBE)
    m["screen"] = tag
    rows.append(m)


def tab(page, mode, t, wait=650):
    page.eval_on_selector('.tabbar[data-mode="%s"] .tabbtn[data-tab="%s"]' % (mode, t), "el => el.click()")
    page.wait_for_timeout(wait)


def boot(page):
    page.goto(URL)
    page.wait_for_function("window.__ttokttokBooted === true", timeout=25000)
    page.wait_for_timeout(250)


def login(page, who="customer", wait=2300):
    boot(page)
    page.eval_on_selector('[data-login="%s"]' % who, "el => el.click()")
    page.wait_for_timeout(wait)


def want(n):
    return not ONLY or n in ONLY


def run_vp(b, w, h, theme):
    pre = "%d_%s" % (w, theme)
    ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2 if w < 1000 else 1,
                        is_mobile=w < 1000, has_touch=w < 1000, locale="ko-KR")
    ctx.add_init_script("try{localStorage.setItem('ttoktok_theme_v1','%s');localStorage.setItem('ttokttok_theme_v1','%s');"
                        "localStorage.setItem('ttokttok_textsize_v1','%s');localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}" % (theme, theme, os.environ.get("SWEEP_SCALE", "md")))
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))

    # 게이트
    if want("gate"):
        boot(page)
        rec("gate|" + pre, page)
        shot(page, pre + "_gate")
        page.eval_on_selector("#gateCta", "el => el.click()")
        page.wait_for_timeout(600)
        rec("gate_sheet|" + pre, page, sheet=True)
        shot(page, pre + "_gate_sheet")
        page.keyboard.press("Escape")
        page.wait_for_timeout(300)

    # 둘러보기
    if want("guest"):
        login(page, "demo")
        rec("guest_home|" + pre, page)
        shot(page, pre + "_guest_home")

    # 보호자 홈
    if want("home"):
        login(page, "customer")
        rec("home|" + pre, page)
        shot(page, pre + "_home")
        shot(page, pre + "_home_full", full=True)

    # 선생님 찾기 · 상세
    if want("teachers"):
        tab(page, "customer", "teachers", 900)
        rec("teachers|" + pre, page)
        shot(page, pre + "_teachers")
        try:
            page.eval_on_selector("#teacherList .teacher [data-teacher-open], #teacherList .teacher", "el => el.click()")
            page.wait_for_timeout(700)
            rec("teacher_sheet|" + pre, page, sheet=True)
            shot(page, pre + "_teacher_sheet")
            page.keyboard.press("Escape")
            page.wait_for_timeout(300)
        except Exception as e:
            errs.append("teacher_sheet:" + str(e)[:60])

    # 예약 1~4
    if want("booking"):
        tab(page, "customer", "booking", 700)
        rec("book1|" + pre, page)
        shot(page, pre + "_book1")
        page.eval_on_selector('#provinceQuick [data-prov="서울"]', "el => el.click()")
        page.wait_for_timeout(200)
        page.select_option("#bookDistrict", "강남구")
        page.fill("#bookAddress", "대치동 123-4, 101동 1203호")
        page.eval_on_selector('#bookSyms [data-val="뇌졸중·편마비"]', "el => el.click()")
        page.eval_on_selector('[data-next="1"]', "el => el.click()")
        page.wait_for_timeout(500)
        rec("book2|" + pre, page)
        shot(page, pre + "_book2")
        page.eval_on_selector("#bookDates .date-chip", "el => el.click()")
        page.wait_for_timeout(200)
        page.eval_on_selector("#bookSlots .slot:not([disabled])", "el => el.click()")
        page.eval_on_selector('[data-next="2"]', "el => el.click()")
        page.wait_for_timeout(500)
        rec("book3|" + pre, page)
        shot(page, pre + "_book3")
        page.eval_on_selector('#passList [data-pass="p8"]', "el => el.click()")
        page.wait_for_timeout(300)
        rec("book3_pick|" + pre, page)
        shot(page, pre + "_book3_pick")
        page.eval_on_selector('[data-next="3"]', "el => el.click()")
        page.wait_for_timeout(500)
        rec("book4|" + pre, page)
        shot(page, pre + "_book4")
        shot(page, pre + "_book4_full", full=True)

    # 일지 · 목표
    if want("journal"):
        tab(page, "customer", "journal", 800)
        rec("journal|" + pre, page)
        shot(page, pre + "_journal")
        shot(page, pre + "_journal_full", full=True)
        if page.evaluate("() => !!document.getElementById('goalOpen')"):
            page.eval_on_selector("#goalOpen", "el => el.click()")
            page.wait_for_timeout(600)
            rec("goal_sheet|" + pre, page, sheet=True)
            shot(page, pre + "_goal_sheet")
            page.keyboard.press("Escape")
            page.wait_for_timeout(300)

    # 내 정보 · 설정
    if want("mypage"):
        tab(page, "customer", "mypage", 700)
        rec("mypage|" + pre, page)
        shot(page, pre + "_mypage")
        if page.evaluate("() => !!document.getElementById('mpSettings')"):
            page.eval_on_selector("#mpSettings", "el => el.click()")
            page.wait_for_timeout(600)
            rec("settings_sheet|" + pre, page, sheet=True)
            shot(page, pre + "_settings_sheet")
            page.keyboard.press("Escape")
            page.wait_for_timeout(300)

    # 예약 내역 · 확인서
    if want("docs"):
        tab(page, "customer", "home", 500)
        page.eval_on_selector("#homeTicketBtn", "el => el.click()")
        page.wait_for_timeout(700)
        rec("bookings_sheet|" + pre, page, sheet=True)
        shot(page, pre + "_bookings_sheet")
        if page.evaluate("() => !!document.querySelector('[data-manage=\"TT-261015-7742\"]')"):
            page.eval_on_selector('[data-manage="TT-261015-7742"]', "el => el.click()")
            page.wait_for_timeout(550)
            rec("manage_sheet|" + pre, page, sheet=True)
            shot(page, pre + "_manage_sheet")
            page.eval_on_selector('[data-visit-doc="TT-261015-7742"]', "el => el.click()")
            page.wait_for_timeout(700)
            rec("visit_doc|" + pre, page, sheet=True)
            shot(page, pre + "_visit_doc")
            page.keyboard.press("Escape")
            page.wait_for_timeout(300)
        page.keyboard.press("Escape")
        page.wait_for_timeout(250)

    # 선생님 모드
    if want("teacher"):
        login(page, "therapist")
        rec("tp_home|" + pre, page)
        shot(page, pre + "_tp_home")
        for t in ("tp-schedule", "tp-journal", "tp-settle", "tp-mypage"):
            tab(page, "therapist", t, 700)
            rec("tp_" + t + "|" + pre, page)
            shot(page, pre + "_" + t)

    # 관리자
    if want("admin"):
        login(page, "admin")
        page.wait_for_timeout(600)
        rec("admin|" + pre, page)
        shot(page, pre + "_admin")
        shot(page, pre + "_admin_full", full=True)

    if errs:
        rows.append({"screen": "JSERR|" + pre, "errs": errs[:4]})
    ctx.close()


def main():
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
        for (w, h) in VPS:
            for theme in ("light", "dark"):
                print("… %d %s" % (w, theme), flush=True)
                run_vp(b, w, h, theme)
        b.close()
    out = os.path.join(ROOT, "tests", "_logs", os.environ.get("SWEEP_JSON", "sweep_v78.json"))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=1)
    for r in rows:
        if "errs" in r:
            print("JSERR", r["screen"], r["errs"])
            continue
        s = "%-28s ofx=%5.1f small=%2d clip=%2d off=%2d" % (r["screen"], r["ofx"], len(r["smallTargets"]),
                                                            len(r["clippedText"]), len(r["offscreen"]))
        if r.get("bottomCut"):
            bc = r["bottomCut"]
            s += " bottom over=%4d (barTop %4d, last %4d)" % (bc["over"], bc["barTop"], bc["lastBottom"])
        if r.get("sheet"):
            sh = r["sheet"]
            s += " | sheet %s h=%s vh=%s offB=%s scroll=%s close=%sx%s" % (sh.get("open"), sh.get("h"), sh.get("vh"),
                                                                        sh.get("offBottom"), sh.get("panelScroll"),
                                                                        sh.get("closeW"), sh.get("closeH"))
        print(s)
        for e in r["offscreen"][:3]:
            print("      OFF right=%d %s.%s %r" % (e["right"], e["tag"], e["cls"], e["txt"]))
        for e in r["clippedText"][:4]:
            print("      CLIP %s %s %s/%s %r" % (e["how"], e["cls"], e.get("sw"), e.get("cw"), e["txt"]))
        for e in r["smallTargets"][:4]:
            print("      SMALL %dx%d %s %r" % (e["w"], e["h"], e["cls"], e["txt"]))
    print("saved", out)


main()
