#!/usr/bin/env python3
"""v113 · 화면 픽셀 대조 — CSS 정리 전/후가 '같은 화면'인지 본다.

실행:
  python3 tests/_px_v113.py before   # 정리 전 스냅샷(.qa/v113_px/before)
  python3 tests/_px_v113.py after    # 정리 후
  python3 tests/_px_v113.py diff     # 두 폴더 픽셀 비교
"""
import os
import sys
import json

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB + (":" + os.environ["LD_LIBRARY_PATH"] if os.environ.get("LD_LIBRARY_PATH") else "")

DIR = os.path.join(ROOT, ".qa", "v113_px")
BASE = "file://" + os.path.join(ROOT, "index.html") + "?intro=0&skipTutorial=1&auth=demo"


def shots(p, out):
    from playwright.sync_api import sync_playwright  # noqa

    def mk(w, h, mob=False, scale="md"):
        ctx = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
        return ctx

    browser = mk(0, 0)

    def page_for(w, h, mob, scale="md"):
        ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=1,
                                  is_mobile=mob, has_touch=mob, locale="ko-KR")
        ctx.add_init_script("try{localStorage.setItem('ttokttok_textsize_v1','%s');"
                            "localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}" % scale)
        pg = ctx.new_page()
        pg.goto(BASE)
        pg.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
        pg.wait_for_timeout(300)
        return ctx, pg

    def snap(pg, name, full=True):
        pg.wait_for_timeout(250)
        pg.screenshot(path=os.path.join(out, name + ".png"), full_page=full)

    for (w, h, mob, tag) in ((390, 844, True, "390"), (1280, 900, False, "1280")):
        # 고객 홈·찾기·일지·마이페이지
        ctx, pg = page_for(w, h, mob)
        pg.eval_on_selector('[data-login="customer"]', "el => el.click()")
        pg.wait_for_timeout(1700)
        snap(pg, tag + "_home")
        for t in ("teachers", "journal", "mypage"):
            pg.evaluate("(t) => { const b=[...document.querySelectorAll('.tabbtn')].find(x=>x.dataset.tab===t); if(b) b.click(); }", t)
            pg.wait_for_timeout(650)
            snap(pg, tag + "_" + t)
        # 일지 쓰기 / 회차 기록
        pg.evaluate("() => { const b=document.querySelector('#journalSeg82 [data-jseg=\"record\"]'); if(b) b.click(); }")
        pg.wait_for_timeout(500)
        snap(pg, tag + "_journal_record")
        pg.evaluate("() => { const b=document.querySelector('#journalSub107 [data-js107=\"write\"]'); if(b) b.click(); }")
        pg.wait_for_timeout(500)
        snap(pg, tag + "_journal_write")
        # 선생님 상세 시트
        pg.evaluate("() => { const b=[...document.querySelectorAll('.tabbtn')].find(x=>x.dataset.tab==='teachers'); if(b) b.click(); }")
        pg.wait_for_timeout(600)
        pg.evaluate("() => { const c=document.querySelector('#teacherList .t-open'); if(c) c.click(); }")
        pg.wait_for_timeout(700)
        snap(pg, tag + "_teacher_sheet", full=False)
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(300)
        # 예약 3단계
        pg.evaluate("() => window.__ttokttokBook101 && window.__ttokttokBook101.open()")
        pg.wait_for_timeout(400)
        snap(pg, tag + "_book1", full=False)
        pg.evaluate("() => { const s=document.querySelector('#bookProvince'); s.value='서울'; s.dispatchEvent(new Event('change',{bubbles:true})); }")
        pg.wait_for_timeout(140)
        pg.select_option("#bookDistrict", "강남구")
        pg.evaluate("""() => { const a=document.querySelector('#bookAddress'); a.value='대치동 123-4, 101동 1203호';
          a.dispatchEvent(new Event('input',{bubbles:true})); a.dispatchEvent(new Event('change',{bubbles:true})); }""")
        pg.eval_on_selector('#bookSyms [data-val="뇌졸중·신경계 재활"]', "el => el.click()")
        pg.eval_on_selector("#bookDates .date-chip", "el => el.click()")
        pg.wait_for_timeout(180)
        pg.evaluate("() => { const b=[...document.querySelectorAll('#bookSlots .slot')].find(x=>!x.disabled); if(b) b.click(); }")
        pg.eval_on_selector('[data-next="1"]', "el => el.click()")
        pg.wait_for_timeout(520)
        snap(pg, tag + "_book2", full=False)
        pg.evaluate("() => { const b=document.getElementById('bookNextFoot103'); if(b) b.click(); }")
        pg.wait_for_timeout(700)
        snap(pg, tag + "_book3_top", full=False)
        pg.evaluate("() => { const s=document.querySelector('#bookSheet101 .bsheet101-body, #bookSheet101 .sheet-scroll'); if(s) s.scrollTop = 99999; }")
        pg.wait_for_timeout(400)
        snap(pg, tag + "_book3_bottom", full=False)
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(300)
        # 상품 페이지
        pg.evaluate("() => { const b=document.querySelector('[data-tab=\"products\"], [data-open-product]'); if(b) b.click(); }")
        pg.wait_for_timeout(600)
        snap(pg, tag + "_product")
        ctx.close()

        # 선생님·관리자
        ctx, pg = page_for(w, h, mob)
        pg.eval_on_selector('[data-login="customer"]', "el => el.click()")
        pg.wait_for_timeout(1700)
        for role in ("teacher", "admin"):
            pg.evaluate("() => { const p=document.querySelector('#rolePill'); if(p) p.click(); }")
            pg.wait_for_timeout(260)
            pg.evaluate("(r) => { const b=document.querySelector('#roleSheet [data-role-switch=\"'+r+'\"]'); if(b) b.click(); }", role)
            pg.wait_for_timeout(1700)
            # 역할 시트는 확인 문구가 남아 화면을 덮는다 — 닫고 애니메이션이 끝난 뒤에 찍는다
            pg.keyboard.press("Escape")
            pg.wait_for_timeout(900)
            snap(pg, tag + "_" + role + "_home")
            tabs = pg.evaluate("() => [...new Set([...document.querySelectorAll('.tabbar .tabbtn')].map(b=>b.dataset.tab))]")
            for t in (tabs or [])[:5]:
                pg.evaluate("(t) => { const b=[...document.querySelectorAll('.tabbtn')].find(x=>x.dataset.tab===t); if(b) b.click(); }", t)
                pg.wait_for_timeout(600)
                snap(pg, tag + "_" + role + "_" + str(t))
        ctx.close()
    browser.close()


def diff():
    from PIL import Image, ImageChops
    a = os.path.join(DIR, "before")
    b = os.path.join(DIR, "after")
    names = sorted(set(os.listdir(a)) & set(os.listdir(b)))
    bad = []
    for n in names:
        ia = Image.open(os.path.join(a, n)).convert("RGB")
        ib = Image.open(os.path.join(b, n)).convert("RGB")
        if ia.size != ib.size:
            bad.append((n, "size %s vs %s" % (ia.size, ib.size)))
            continue
        d = ImageChops.difference(ia, ib)
        box = d.getbbox()
        if box:
            px = sum(1 for p in d.getdata() if p != (0, 0, 0))
            bad.append((n, "%d px differ bbox=%s" % (px, box)))
    print("비교 %d장 · 다른 화면 %d장" % (len(names), len(bad)))
    for n, why in bad:
        print("  ✗", n, why)
    json.dump({"n": len(names), "bad": bad}, open(os.path.join(DIR, "diff.json"), "w"), ensure_ascii=False, indent=1)
    return 1 if bad else 0


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "before"
    if what == "diff":
        sys.exit(diff())
    out = os.path.join(DIR, what)
    os.makedirs(out, exist_ok=True)
    with __import__("playwright.sync_api", fromlist=["sync_playwright"]).sync_playwright() as p:
        shots(p, out)
    print("saved", out, len(os.listdir(out)), "shots")
