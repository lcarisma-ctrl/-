#!/usr/bin/env python3
"""v95 캡처 — 눈금 슬라이더(초깃값·드래그 후)·관리자 가로 요약·정리된 폼·320/1280."""
import os

LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB
from playwright.sync_api import sync_playwright  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = "/workspace/downloads/ttokttok-v95/"
os.makedirs(OUT, exist_ok=True)
URL = "file://" + os.path.join(ROOT, "index.html") + "?auth=demo&intro=0&skipTutorial=1"


def shot(pg, name, full=False):
    pg.screenshot(path=os.path.join(OUT, name + ".png"), full_page=full)
    print("  ·", name)


def drag(pg, sel, frac):
    b = pg.eval_on_selector(sel, "el => { const r = el.getBoundingClientRect(); return {x:r.x,y:r.y,w:r.width,h:r.height}; }")
    y = b["y"] + b["h"] / 2
    pg.mouse.move(b["x"] + b["w"] * 0.5, y)
    pg.mouse.down()
    pg.mouse.move(b["x"] + 14 + (b["w"] - 28) * frac, y, steps=8)
    pg.mouse.up()
    pg.wait_for_timeout(220)


with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])

    def page(w=390, h=844, mob=True):
        ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2, is_mobile=mob,
                            has_touch=mob, locale="ko-KR")
        pg = ctx.new_page()
        pg.goto(URL)
        pg.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
        pg.wait_for_timeout(600)
        pg.eval_on_selector('[data-login="customer"]', "el => el.click()") if pg.query_selector('[data-login="customer"]') else None
        pg.wait_for_timeout(700)
        return ctx, pg

    # ── 선생님 일지 — 눈금 슬라이더 ─────────────────────────────
    ctx, pg = page()
    pg.evaluate("() => { const pr = document.querySelector('#rolePill'); if (pr) pr.click(); }")
    pg.wait_for_timeout(260)
    pg.evaluate("() => { const x = document.querySelector('#roleSheet [data-role-switch=\"therapist\"]'); if (x) x.click(); }")
    pg.wait_for_timeout(800)
    pg.eval_on_selector('.tabbar[data-mode="therapist"] .tabbtn[data-tab="tp-journal"]', "el => el.click()")
    pg.wait_for_timeout(700)
    pg.evaluate("() => { const e = document.querySelector('#qlPainChips'); if (e) e.scrollIntoView({ block: 'center' }); }")
    pg.wait_for_timeout(300)
    shot(pg, "95-390-01-journal-slider-initial")
    drag(pg, "#qlPainChips .s95-track", 0.75)
    pg.tap('#qlCondChips [data-ql-cond="4"]')
    pg.wait_for_timeout(250)
    shot(pg, "95-390-02-journal-slider-after-drag")
    pg.evaluate("() => { const e = document.querySelector('#qlGoals'); if (e) e.scrollIntoView({ block: 'center' }); }")
    pg.wait_for_timeout(260)
    shot(pg, "95-390-03-goal-slider")
    # 평가지 2×2
    pg.eval_on_selector("#as81FollowBtn", "el => el.click()")
    pg.wait_for_timeout(700)
    drag(pg, '#as81Scales95 [data-as95="pain"] .s95-track', 0.8)
    pg.wait_for_timeout(220)
    shot(pg, "95-390-04-assess-2x2")
    pg.evaluate("() => { const x = document.querySelector('#assessSheet [data-as81-close]'); if (x) x.click(); }")
    pg.wait_for_timeout(300)
    shot(pg, "95-390-05-journal-full", True)
    # 선생님 홈
    pg.eval_on_selector('.tabbar[data-mode="therapist"] .tabbtn[data-tab="tp-home"]', "el => el.click()")
    pg.wait_for_timeout(600)
    shot(pg, "95-390-06-teacher-home")
    # 정산
    pg.eval_on_selector('.tabbar[data-mode="therapist"] .tabbtn[data-tab="tp-settle"]', "el => el.click()")
    pg.wait_for_timeout(600)
    shot(pg, "95-390-07-teacher-settle")
    ctx.close()

    # ── 관리자 가로 요약 + 드릴다운 ──────────────────────────────
    ctx, pg = page()
    pg.evaluate("() => { const pr = document.querySelector('#rolePill'); if (pr) pr.click(); }")
    pg.wait_for_timeout(260)
    pg.evaluate("() => { const x = document.querySelector('#roleSheet [data-role-switch=\"admin\"]'); if (x) x.click(); }")
    pg.wait_for_timeout(900)
    shot(pg, "95-390-08-admin-summary")
    pg.eval_on_selector('#adminSum95Rail [data-ad95="verify"]', "el => el.click()")
    pg.wait_for_timeout(520)
    shot(pg, "95-390-09-admin-drill")
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(300)
    pg.eval_on_selector('#adminSum95Rail [data-ad95="cs"]', "el => el.click()")
    pg.wait_for_timeout(460)
    shot(pg, "95-390-10-admin-drill-cs")
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(300)
    ctx.close()

    # ── 상담 시트·지원서 폼 ──────────────────────────────────────
    ctx, pg = page()
    pg.evaluate("() => { const x = document.querySelector('[data-cs-form=\"complaint\"]'); if (x) x.click(); }")
    pg.wait_for_timeout(600)
    shot(pg, "95-390-11-cs-form")
    pg.evaluate("() => { const x = document.querySelector('#csSheet [data-cs-close]'); if (x) x.click(); }")
    pg.wait_for_timeout(300)
    pg.evaluate("() => { const x = document.querySelector('[data-partner=\"apply\"]'); if (x) x.click(); }")
    pg.wait_for_timeout(700)
    pg.eval_on_selector('#pName', "el => { el.value = '김현수'; el.dispatchEvent(new Event('input',{bubbles:true})); }")
    pg.eval_on_selector('#pPhone', "el => { el.value = '010-9876-5432'; el.dispatchEvent(new Event('input',{bubbles:true})); }")
    shot(pg, "95-390-12-partner-step1")
    pg.eval_on_selector('[data-pnext="1"]', "el => el.click()")
    pg.wait_for_timeout(400)
    pg.eval_on_selector('[data-pnext="2"]', "el => el.click()")
    pg.wait_for_timeout(400)
    pg.evaluate("() => { const e = document.querySelector('#pYears95'); if (e) e.scrollIntoView({ block: 'center' }); }")
    pg.wait_for_timeout(260)
    pg.eval_on_selector('#pYears95 [data-pyrs="4"]', "el => el.click()")
    pg.wait_for_timeout(260)
    shot(pg, "95-390-13-partner-step3-chips")
    ctx.close()

    # ── 320 ─────────────────────────────────────────────────────
    ctx, pg = page(320, 568)
    pg.evaluate("() => { const pr = document.querySelector('#rolePill'); if (pr) pr.click(); }")
    pg.wait_for_timeout(260)
    pg.evaluate("() => { const x = document.querySelector('#roleSheet [data-role-switch=\"therapist\"]'); if (x) x.click(); }")
    pg.wait_for_timeout(800)
    pg.eval_on_selector('.tabbar[data-mode="therapist"] .tabbtn[data-tab="tp-journal"]', "el => el.click()")
    pg.wait_for_timeout(700)
    pg.evaluate("() => { const e = document.querySelector('#qlPainChips'); if (e) e.scrollIntoView({ block: 'center' }); }")
    pg.wait_for_timeout(260)
    shot(pg, "95-320-01-journal-slider")
    ctx.close()

    # ── 1280 관리자 ─────────────────────────────────────────────
    ctx, pg = page(1280, 900, False)
    pg.evaluate("() => { const pr = document.querySelector('#rolePill'); if (pr) pr.click(); }")
    pg.wait_for_timeout(260)
    pg.evaluate("() => { const x = document.querySelector('#roleSheet [data-role-switch=\"admin\"]'); if (x) x.click(); }")
    pg.wait_for_timeout(900)
    shot(pg, "95-1280-01-admin-summary")
    ctx.close()
    b.close()
print("done →", OUT)
