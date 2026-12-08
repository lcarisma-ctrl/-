#!/usr/bin/env python3
"""v87 화면 캡처 — 카카오 채널·앱 1:1 상담(CS)·후기/만족도·PC 4단계 토스 폭.

390×844(휴대폰)과 1280×900(PC)에서 실제 화면을 열어 찍는다.
실행: python3 tests/shots_v87.py   → preview/v87_*.png
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB + (":" + os.environ["LD_LIBRARY_PATH"] if os.environ.get("LD_LIBRARY_PATH") else "")
os.environ.setdefault("PYTHONPATH", "/workspace/.local/lib/python3.12/site-packages")

from playwright.sync_api import sync_playwright  # noqa: E402

SHOT = os.path.join(ROOT, "preview")
URL = "file://" + os.path.join(ROOT, "index.html") + "?auth=demo&intro=0&skipTutorial=1"


def login(page, role="customer"):
    page.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
    page.wait_for_timeout(300)
    if page.evaluate("() => !!document.querySelector('#entryGate.is-open')"):
        page.eval_on_selector("#gateCta", "el => el.click()")
        page.wait_for_timeout(320)
        if page.query_selector('[data-login="%s"]' % role):
            page.eval_on_selector('[data-login="%s"]' % role, "el => el.click()")
        page.wait_for_timeout(520)


def shot(page, name):
    page.screenshot(path=os.path.join(SHOT, name))
    print("  →", name)


def main():
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])

        # ── 390 휴대폰 ─────────────────────────────────────────────
        ctx = b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, locale="ko-KR")
        ctx.add_init_script("try{localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}")
        page = ctx.new_page()
        page.goto(URL)
        login(page, "customer")
        shot(page, "v87_390_home_consult.png")
        page.evaluate("() => window.scrollTo(0, document.body.scrollHeight)")
        page.wait_for_timeout(300)
        shot(page, "v87_390_home_reviews_footer.png")
        page.evaluate("() => window.scrollTo(0, 0)")
        page.wait_for_timeout(200)

        # 상담 목록
        page.eval_on_selector('[data-cs-open="list"]', "el => el.click()")
        page.wait_for_timeout(420)
        shot(page, "v87_390_cs_list.png")
        # FAQ 2단계
        page.eval_on_selector('#csSheetBody [data-cs-faq-topic]', "el => el.click()")
        page.wait_for_timeout(260)
        page.eval_on_selector('#csSheetBody [data-cs-faq-topic="refund"]', "el => el.click()")
        page.wait_for_timeout(260)
        page.eval_on_selector('#csSheetBody [data-cs-faq-opt]', "el => el.click()")
        page.wait_for_timeout(260)
        shot(page, "v87_390_cs_faq.png")
        # 대화 — 목록으로 돌아가 예시 상담을 연다
        page.evaluate("() => window.__ttokttokCS87.open({view: 'list'})")
        page.wait_for_timeout(300)
        page.eval_on_selector('#csSheetBody [data-cs-thread]', "el => el.click()")
        page.wait_for_timeout(320)
        shot(page, "v87_390_cs_thread.png")
        page.eval_on_selector("[data-cs-close]", "el => el.click()")
        page.wait_for_timeout(240)
        # 불만·환불 접수
        page.eval_on_selector('[data-cs-form="complaint"]', "el => el.click()")
        page.wait_for_timeout(320)
        shot(page, "v87_390_cs_complaint.png")
        page.eval_on_selector("[data-cs-close]", "el => el.click()")
        page.wait_for_timeout(200)
        # 후기 시트
        page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="journal"]', "el => el.click()")
        page.wait_for_timeout(400)
        if page.query_selector("#journalReviewList [data-review-booking], #journalReviewList [data-review]"):
            page.eval_on_selector("#journalReviewList [data-review-booking], #journalReviewList [data-review]", "el => el.click()")
            page.wait_for_timeout(400)
            page.eval_on_selector('#starPick [data-star="5"]', "el => el.click()")
            page.eval_on_selector('#reviewItems87 [data-irate="timing"][data-val="4"]', "el => el.click()")
            page.eval_on_selector('#reviewItems87 [data-irate="kind"][data-val="5"]', "el => el.click()")
            page.wait_for_timeout(200)
            shot(page, "v87_390_review_items.png")
            page.fill("#reviewText", "시간을 잘 지켜 주시고 운동 설명이 자세했어요.")
            page.eval_on_selector("#reviewSubmit", "el => el.click()")
            page.wait_for_timeout(480)
            shot(page, "v87_390_review_pending.png")
        ctx.close()

        # 관리자 — 상담·후기·알림톡 (관리자 역할로 새로 연다)
        ctx = b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, locale="ko-KR")
        ctx.add_init_script("try{localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}")
        page = ctx.new_page()
        page.goto(URL)
        login(page, "admin")
        page.wait_for_timeout(400)
        page.evaluate("() => window.__ttSeg87 && window.__ttSeg87.show('cs')")
        page.locator('#adminCsFilter87').scroll_into_view_if_needed()
        page.wait_for_timeout(360)
        shot(page, "v87_390_admin_cs.png")
        page.evaluate("() => window.__ttSeg87 && window.__ttSeg87.show('review')")
        page.locator('#adminRevFilter87').scroll_into_view_if_needed()
        page.wait_for_timeout(360)
        shot(page, "v87_390_admin_review.png")
        page.evaluate("() => window.__ttSeg87 && window.__ttSeg87.show('talk')")
        page.locator('#adminTalk87').scroll_into_view_if_needed()
        page.wait_for_timeout(360)
        shot(page, "v87_390_admin_talk.png")
        ctx.close()

        # ── 1280 PC ────────────────────────────────────────────────
        ctx = b.new_context(viewport={"width": 1280, "height": 900}, locale="ko-KR")
        ctx.add_init_script("try{localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}")
        page = ctx.new_page()
        page.goto(URL)
        login(page, "customer")
        shot(page, "v87_1280_home.png")
        page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="booking"]', "el => el.click()")
        page.wait_for_timeout(360)
        page.evaluate("""() => {
          const b = document.querySelector('[data-book="p1"]'); if (b) b.click();
        }""")
        page.wait_for_timeout(600)
        page.evaluate("""() => {
          const prov = document.querySelector('#bookProvince'); if (prov && !prov.value) { prov.value = '경기'; prov.dispatchEvent(new Event('change', {bubbles:true})); }
          const dist = document.querySelector('#bookDistrict'); if (dist) { const o = Array.from(dist.options).find(x => x.value); if (o) { dist.value = o.value; dist.dispatchEvent(new Event('change', {bubbles:true})); } }
          const nm = document.querySelector('#bookName'); if (nm && !nm.value) { nm.value = '김순자'; nm.dispatchEvent(new Event('input',{bubbles:true})); }
          const ph = document.querySelector('#bookPhone'); if (ph && !ph.value) { ph.value = '010-2222-5678'; ph.dispatchEvent(new Event('input',{bubbles:true})); }
          const ad = document.querySelector('#bookAddress'); if (ad && !ad.value) { ad.value = '경기 고양시 일산동구 백석동'; ad.dispatchEvent(new Event('input',{bubbles:true})); }
        }""")
        for step in (1, 2, 3):
            page.evaluate("() => { const b = document.querySelector('[data-next=\"%d\"]'); if (b) b.click(); }" % step)
            page.wait_for_timeout(380)
        page.wait_for_timeout(300)
        # 토스 카드는 결제 모듈이 없으면 숨김 — 자리 폭을 보기 위해 펼쳐 찍는다(실결제 없음)
        page.evaluate("() => { const c = document.getElementById('tossPayCard'); if (c) c.hidden = false; }")
        page.eval_on_selector("#wstep-4", "el => el.scrollIntoView({block:'start'})")
        page.wait_for_timeout(320)
        shot(page, "v87_1280_book4_toss.png")
        page.evaluate("() => { const c = document.getElementById('tossPayCard'); if (c) c.hidden = true; }")
        # 상담 시트 PC
        page.eval_on_selector('[data-cs-open="list"]', "el => el.click()")
        page.wait_for_timeout(420)
        shot(page, "v87_1280_cs_list.png")
        ctx.close()
        b.close()
    print("done")


if __name__ == "__main__":
    main()
