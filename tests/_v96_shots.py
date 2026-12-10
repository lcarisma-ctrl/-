#!/usr/bin/env python3
"""v96 캡처 — 일지 칩(방문 대상·다음 포커스)·평가지 가로 카드(1/4·2/4)·
관리자 요약 6장(정산 대기·승인 대기 후기)·정산 대장 월 마감 필터·쪽 나눔·320/1280."""
import os

LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB
from playwright.sync_api import sync_playwright  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = "/workspace/downloads/ttokttok-v96/"
os.makedirs(OUT, exist_ok=True)
URL = "file://" + os.path.join(ROOT, "index.html") + "?auth=demo&intro=0&skipTutorial=1"


def shot(pg, name, full=False):
    pg.screenshot(path=os.path.join(OUT, name + ".png"), full_page=full)
    print("  ·", name)


with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])

    def page(w=390, h=844, mob=True, admin=True):
        ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2, is_mobile=mob,
                            has_touch=mob, locale="ko-KR")
        if admin:
            ctx.add_init_script("""
              try {
                localStorage.setItem('ttokttok_admin_session_v1', JSON.stringify(
                  {token: 'admin.token', phone: '010-****-8577', trust_until: Math.floor(Date.now()/1000) + 86400}));
              } catch (e) {}
              var _f96 = window.fetch;
              window.fetch = function (u, o) {
                try {
                  if (String(u).indexOf('sslip.io') >= 0) {
                    return Promise.resolve({ ok: true, json: function () {
                      return Promise.resolve({ ok: true, admin: true, phone: '010-****-8577' });
                    } });
                  }
                } catch (e) {}
                return _f96.apply(this, arguments);
              };
            """)
        pg = ctx.new_page()
        pg.goto(URL)
        pg.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
        pg.wait_for_timeout(600)
        if pg.query_selector('[data-login="customer"]'):
            pg.eval_on_selector('[data-login="customer"]', "el => el.click()")
        pg.wait_for_timeout(700)
        return ctx, pg

    def to_therapist(pg):
        pg.evaluate("() => { const pr = document.querySelector('#rolePill'); if (pr) pr.click(); }")
        pg.wait_for_timeout(260)
        pg.evaluate("() => { const x = document.querySelector('#roleSheet [data-role-switch=\"therapist\"]'); if (x) x.click(); }")
        pg.wait_for_timeout(800)
        pg.eval_on_selector('.tabbar[data-mode="therapist"] .tabbtn[data-tab="tp-journal"]', "el => el.click()")
        pg.wait_for_timeout(700)

    def to_admin(pg):
        pg.evaluate("() => { const pr = document.querySelector('#rolePill'); if (pr) pr.click(); }")
        pg.wait_for_timeout(260)
        pg.evaluate("() => { const x = document.querySelector('#roleSheet [data-role-switch=\"admin\"]'); if (x) x.click(); }")
        pg.wait_for_timeout(900)

    # ── 1) 390 · 일지 — 방문 대상·다음 포커스가 칩 ─────────────────
    ctx, pg = page()
    to_therapist(pg)
    pg.evaluate("() => { const e = document.querySelector('#qlPatient96'); if (e) e.scrollIntoView({ block: 'center' }); }")
    pg.wait_for_timeout(320)
    shot(pg, "96-390-01-journal-chips-initial")
    pg.tap('#qlFocus96 [data-qlfc96="균형·낙상 예방"]')
    pg.tap('#qlPainChips [data-ql-pain="3"]')
    pg.tap('#qlCondChips [data-ql-cond="4"]')
    pg.tap('#qlActChips [data-ql-act="walk"]')
    pg.wait_for_timeout(320)
    shot(pg, "96-390-02-journal-chips-selected")
    pg.evaluate("() => { const e = document.querySelector('#qlFocus96'); if (e) e.scrollIntoView({ block: 'center' }); }")
    pg.wait_for_timeout(220)
    shot(pg, "96-390-03-journal-focus-rail")

    # ── 2) 390 · 평가지 한 장씩 넘기는 가로 카드 ────────────────────
    pg.eval_on_selector("#as81FollowBtn", "el => el.click()")
    pg.wait_for_timeout(700)
    pg.evaluate("() => { const e = document.querySelector('#as81Scales95'); if (e) e.scrollIntoView({ block: 'center' }); }")
    pg.wait_for_timeout(320)
    shot(pg, "96-390-04-assess-card-1")
    pg.eval_on_selector("#as81Scales95", """el => { const c = el.querySelectorAll('.as95-cell')[1];
      el.scrollLeft = c.offsetLeft - el.offsetLeft; el.dispatchEvent(new Event('scroll')); }""")
    pg.wait_for_timeout(420)
    shot(pg, "96-390-05-assess-card-2")
    pg.eval_on_selector_all("#as81Scales95 .s95-track", "els => els && els[1] && els[1].focus()")
    pg.wait_for_timeout(200)
    shot(pg, "96-390-06-assess-card-3-drag")
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(400)
    ctx.close()

    # ── 3) 390 · 관리자 요약 6장 + 드릴 ────────────────────────────
    ctx, pg = page()
    to_admin(pg)
    pg.evaluate("() => { const e = document.querySelector('#adminSum95Rail'); if (e) e.scrollIntoView({ block: 'center' }); }")
    pg.wait_for_timeout(320)
    shot(pg, "96-390-07-admin-rail-6")
    pg.eval_on_selector('#adminSum95Rail [data-ad95="pending"]', "el => el.click()")
    pg.wait_for_timeout(500)
    shot(pg, "96-390-08-admin-drill-pending")
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(420)
    pg.eval_on_selector('#adminSum95Rail [data-ad95="review"]', "el => el.click()")
    pg.wait_for_timeout(500)
    shot(pg, "96-390-09-admin-drill-review")
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(420)

    # ── 4) 390 · 정산 대장 — 월 마감 필터·쪽 나눔 ──────────────────
    pg.eval_on_selector('#adminSeg88 [data-s88="admin:settle"]', "el => el.click()")
    pg.wait_for_timeout(800)
    pg.evaluate("() => { const e = document.querySelector('#as81SettleMonths96'); if (e) e.scrollIntoView({ block: 'center' }); }")
    pg.wait_for_timeout(320)
    shot(pg, "96-390-10-settle-months")
    pg.eval_on_selector_all("#as81SettleMonths96 [data-stl96-m]", "els => els[1].click()")
    pg.wait_for_timeout(420)
    shot(pg, "96-390-11-settle-month-selected")
    pg.eval_on_selector('#as81SettlePager96 [data-stl96-p="next"]', "el => el.click()")
    pg.wait_for_timeout(420)
    pg.evaluate("() => { const e = document.querySelector('#as81SettlePager96'); if (e) e.scrollIntoView({ block: 'center' }); }")
    pg.wait_for_timeout(260)
    shot(pg, "96-390-12-settle-page-2")
    pg.eval_on_selector('#adminSeg82 [data-aseg="contract"]', "el => el.click()") if pg.query_selector('#adminSeg82 [data-aseg="contract"]') else None
    pg.wait_for_timeout(320)
    pg.eval_on_selector('#adminSeg82 [data-aseg="settle"]', "el => el.click()") if pg.query_selector('#adminSeg82 [data-aseg="settle"]') else None
    pg.wait_for_timeout(320)
    ctx.close()

    # ── 5) 1280 · 넓은 화면(평가지 2열·정산 대장) ───────────────────
    ctx, pg = page(1280, 900, False)
    to_therapist(pg)
    pg.eval_on_selector("#as81FollowBtn", "el => el.click()")
    pg.wait_for_timeout(700)
    pg.evaluate("() => { const e = document.querySelector('#as81Scales95'); if (e) e.scrollIntoView({ block: 'center' }); }")
    pg.wait_for_timeout(360)
    shot(pg, "96-1280-13-assess-2col")
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(400)
    pg.evaluate("() => { const e = document.querySelector('#qlPatient96'); if (e) e.scrollIntoView({ block: 'center' }); }")
    pg.wait_for_timeout(300)
    shot(pg, "96-1280-14-journal-chips")
    ctx.close()

    ctx, pg = page(1280, 900, False)
    to_admin(pg)
    pg.evaluate("() => { const e = document.querySelector('#adminSum95Rail'); if (e) e.scrollIntoView({ block: 'center' }); }")
    pg.wait_for_timeout(320)
    shot(pg, "96-1280-15-admin-rail-6")
    pg.eval_on_selector('#adminSeg88 [data-s88="admin:settle"]', "el => el.click()")
    pg.wait_for_timeout(800)
    pg.evaluate("() => { const e = document.querySelector('#as81SettleMonths96'); if (e) e.scrollIntoView({ block: 'center' }); }")
    pg.wait_for_timeout(320)
    shot(pg, "96-1280-16-settle-months")
    ctx.close()

    # ── 6) 320 · 좁은 화면 ─────────────────────────────────────────
    ctx, pg = page(320, 568, True)
    to_therapist(pg)
    pg.evaluate("() => { const e = document.querySelector('#qlPatient96'); if (e) e.scrollIntoView({ block: 'center' }); }")
    pg.wait_for_timeout(320)
    shot(pg, "96-320-17-journal-chips")
    pg.eval_on_selector("#as81FollowBtn", "el => el.click()")
    pg.wait_for_timeout(700)
    pg.evaluate("() => { const e = document.querySelector('#as81Scales95'); if (e) e.scrollIntoView({ block: 'center' }); }")
    pg.wait_for_timeout(320)
    shot(pg, "96-320-18-assess-card")
    ctx.close()

    b.close()
print("done")
