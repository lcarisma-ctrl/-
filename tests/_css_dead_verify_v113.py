#!/usr/bin/env python3
"""v113 · '죽은 규칙'을 브라우저에서 확인한다 — 화면 상태를 넓게 열어 선택자가 한 번도 걸리지 않는 것만 남긴다.

글자 검색만으로 죽었다고 판정하면 't90-' + k 처럼 조각으로 조립되는 클래스를 잘못 지운다(v113 실측).
그래서 후보는 글자 검색으로 좁히되, 지우기 전에 실제 화면 어딘가에서 querySelectorAll > 0 인지 본다.

출력: tests/_logs/css_dead_verified_v113.json  (0건 확인된 선택자 목록)
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB + (":" + os.environ["LD_LIBRARY_PATH"] if os.environ.get("LD_LIBRARY_PATH") else "")
from playwright.sync_api import sync_playwright  # noqa: E402

URL = "file://" + os.path.join(ROOT, "index.html") + "?intro=0&skipTutorial=1&auth=demo"
CAND = json.load(open(os.path.join(ROOT, "tests", "_logs", "css_v113_dead.json")))["cand"]
SELS = [c[2] for c in CAND]

COLLECT = r"""
(sels) => {
  const hits = {};
  for (const s of sels) {
    let c = 0;
    try { c = document.querySelectorAll(s).length; } catch (e) { c = 1; }   // 해석 불가 → 살아 있는 것으로 본다
    hits[s] = c;
  }
  return hits;
}
"""

best = {s: 0 for s in SELS}
states = []


def collect(page, tag):
    try:
        h = page.evaluate(COLLECT, SELS)
        for s, c in h.items():
            if c > best[s]:
                best[s] = c
    except Exception as e:
        print("  ! collect 실패", tag, e)


def main():
    with sync_playwright() as p:
        br = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
        for (w, h, mob, scale) in ((390, 844, True, "md"), (1280, 900, False, "md"), (320, 568, True, "xl")):
            ctx = br.new_context(viewport={"width": w, "height": h}, device_scale_factor=1,
                                 is_mobile=mob, has_touch=mob, locale="ko-KR")
            ctx.add_init_script("try{localStorage.setItem('ttokttok_textsize_v1','%s');"
                                "localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}" % scale)
            pg = ctx.new_page()
            pg.goto(URL)
            pg.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
            pg.wait_for_timeout(300)
            # 게이트·둘러보기
            collect(pg, "gate")
            pg.eval_on_selector('[data-login="guest"]', "el => el.click()") if pg.query_selector('[data-login="guest"]') else None
            pg.wait_for_timeout(600)
            collect(pg, "guest")
            pg.evaluate("() => { const p=document.querySelector('#rolePill'); if(p) p.click(); }")
            pg.wait_for_timeout(250)
            pg.evaluate("() => { const b=document.querySelector('#roleSheet [data-role-switch=\"customer\"]'); if(b) b.click(); }")
            pg.wait_for_timeout(1300)
            # 고객 5탭 + 일지 하위 + 상품 페이지
            for t in ("home", "teachers", "booking", "journal", "mypage"):
                pg.evaluate("(t) => { const b=[...document.querySelectorAll('.tabbtn')].find(x=>x.dataset.tab===t); if(b) b.click(); }", t)
                pg.wait_for_timeout(500)
                collect(pg, "cust:" + t)
            pg.evaluate("() => { const b=document.querySelector('#journalSeg82 [data-jseg=\"record\"]'); if(b) b.click(); }")
            pg.wait_for_timeout(400)
            collect(pg, "journal-record")
            pg.evaluate("() => { const b=document.querySelector('#journalSeg82 [data-jseg=\"assess\"]'); if(b) b.click(); }")
            pg.wait_for_timeout(400)
            collect(pg, "journal-assess")
            # 일지 쓰기 / 회차 기록 읽기
            pg.evaluate("() => { const b=document.querySelector('#journalSeg82 [data-jseg=\"record\"]'); if(b) b.click(); }")
            pg.wait_for_timeout(300)
            for sub in ("write", "read"):
                pg.evaluate("(v) => { const b=document.querySelector('#journalSub107 [data-js107=\"'+v+'\"]'); if(b) b.click(); }", sub)
                pg.wait_for_timeout(400)
                collect(pg, "journal-" + sub)
            # 선생님 상세 시트
            pg.evaluate("() => { const b=[...document.querySelectorAll('.tabbtn')].find(x=>x.dataset.tab==='teachers'); if(b) b.click(); }")
            pg.wait_for_timeout(600)
            pg.evaluate("() => { const c=document.querySelector('#teacherList .t-open'); if(c) c.click(); }")
            pg.wait_for_timeout(700)
            collect(pg, "teacher-sheet")
            pg.keyboard.press("Escape")
            pg.wait_for_timeout(300)
            # 설정·알림 시트
            pg.evaluate("() => { const b=[...document.querySelectorAll('.tabbtn')].find(x=>x.dataset.tab==='mypage'); if(b) b.click(); }")
            pg.wait_for_timeout(500)
            for sel in ("#mpSettings", "#mpNotifRow", "[data-safety-open]"):
                pg.evaluate("(s) => { const b=document.querySelector(s); if(b) b.click(); }", sel)
                pg.wait_for_timeout(500)
                collect(pg, "sheet:" + sel)
                pg.keyboard.press("Escape")
                pg.wait_for_timeout(250)
            pg.evaluate("() => { const b=[...document.querySelectorAll('[data-open-product], [data-tab=\"products\"], .p94-go')]; if(b[0]) b[0].click(); }")
            pg.wait_for_timeout(600)
            collect(pg, "product")
            pg.keyboard.press("Escape")
            pg.wait_for_timeout(300)
            # 예약 3단계
            pg.evaluate("() => window.__ttokttokBook101 && window.__ttokttokBook101.open()")
            pg.wait_for_timeout(400)
            collect(pg, "book1")
            pg.evaluate("() => { const s=document.querySelector('#bookProvince'); s.value='서울'; s.dispatchEvent(new Event('change',{bubbles:true})); }")
            pg.wait_for_timeout(140)
            pg.select_option("#bookDistrict", "강남구")
            pg.evaluate("""() => { const a=document.querySelector('#bookAddress'); a.value='대치동 123-4, 101동 1203호';
                    a.dispatchEvent(new Event('input',{bubbles:true})); a.dispatchEvent(new Event('change',{bubbles:true})); }""")
            pg.eval_on_selector('#bookSyms [data-val="뇌졸중·신경계 재활"]', "el => el.click()")
            pg.eval_on_selector("#bookDates .date-chip", "el => el.click()")
            pg.wait_for_timeout(160)
            pg.evaluate("() => { const b=[...document.querySelectorAll('#bookSlots .slot')].find(x=>!x.disabled); if(b) b.click(); }")
            pg.eval_on_selector('[data-next="1"]', "el => el.click()")
            pg.wait_for_timeout(500)
            collect(pg, "book2")
            pg.evaluate("() => { const b=document.getElementById('bookNextFoot103'); if(b) b.click(); }")
            pg.wait_for_timeout(600)
            collect(pg, "book3")
            pg.keyboard.press("Escape")
            pg.wait_for_timeout(300)
            # 선생님·관리자
            for role in ("teacher", "admin"):
                pg.evaluate("() => { const p=document.querySelector('#rolePill'); if(p) p.click(); }")
                pg.wait_for_timeout(250)
                pg.evaluate("(r) => { const b=document.querySelector('#roleSheet [data-role-switch=\"'+r+'\"]'); if(b) b.click(); }", role)
                pg.wait_for_timeout(1600)
                tabs = pg.evaluate("() => [...new Set([...document.querySelectorAll('.tabbar .tabbtn')].map(b=>b.dataset.tab))]")
                for t in (tabs or []):
                    pg.evaluate("(t) => { const b=[...document.querySelectorAll('.tabbtn')].find(x=>x.dataset.tab===t); if(b) b.click(); }", t)
                    pg.wait_for_timeout(600)
                    collect(pg, role + ":" + str(t))
                    # 카드 상세 열기(있으면)
                    for key in ("metrics", "resv", "ops", "sched", "settle", "cs", "verify", "callback", "notice", "reminder"):
                        pg.evaluate("(k) => { const b=document.querySelector('[data-adm-open=\"'+k+'\"], [data-a104=\"'+k+'\"]'); if(b) b.click(); }", key)
                        pg.wait_for_timeout(260)
                        collect(pg, role + ":" + str(t) + ":" + key)
            ctx.close()
        br.close()

    alive = {s: c for s, c in best.items() if c > 0}
    dead = [s for s, c in best.items() if c == 0]
    print("후보 %d · 화면에서 걸린 선택자 %d · 0건 %d" % (len(SELS), len(alive), len(dead)))
    by = {c[2]: c[3] for c in CAND}
    print("0건 후보 글자 합 %d자" % sum(by.get(s, 0) for s in dead))
    for s in dead:
        print("   ✗0  %5d자  %s" % (by.get(s, 0), s[:90]))
    json.dump(dead, open(os.path.join(ROOT, "tests", "_logs", "css_dead_verified_v113.json"), "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
