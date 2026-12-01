import os
LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB
from playwright.sync_api import sync_playwright

ROOT = "/workspace/work/ttokttok-ci-push"
URL = "file://" + ROOT + "/index.html"
OUT = os.path.join(ROOT, "preview")

FAKE = """
window.SpeechRecognition = class {
  constructor(){ this.lang=''; window.__fakeRec = this; }
  start(){}
  stop(){ if (this.onend) setTimeout(()=>this.onend(),0); }
  emit(t, fin){ if (this.onresult) this.onresult({results:[{0:{transcript:t}, isFinal: fin!==false, length:1}]}); }
};
"""


def boot(ctx, page, role="customer", fresh=False, speech=False):
    if speech:
        ctx.add_init_script(FAKE)
    page.goto(URL + "?intro=0&skipTutorial=1" + ("&fresh=1" if fresh else ""))
    page.wait_for_function("window.__ttokttokBooted === true", timeout=30000)
    page.wait_for_timeout(300)
    if role:
        page.evaluate("() => { const c=document.querySelector('#gateCta'); if (c) c.click(); }")
        page.wait_for_timeout(300)
        page.evaluate("""() => { const b=document.querySelector('#gateSheet [data-login="%s"]'); if (b) b.click(); }""" % role)
        page.wait_for_timeout(600)


def step4(page):
    page.evaluate("() => document.querySelector('.tabbtn[data-tab=\"booking\"]').click()")
    page.wait_for_timeout(300)
    page.select_option("#bookProvince", "서울")
    page.wait_for_timeout(150)
    page.evaluate("() => { const d=document.querySelector('#bookDistrict'); d.value=d.options[1].value; d.dispatchEvent(new Event('change',{bubbles:true})); }")
    page.fill("#bookAddress", "대치동 123-4, 101동 1203호")
    page.evaluate("() => document.querySelector('#bookSyms .pick').click()")
    page.evaluate("() => document.querySelector('[data-next=\"1\"]').click()")
    page.wait_for_timeout(260)
    page.evaluate("() => document.querySelector('#bookDates .date-chip').click()")
    page.wait_for_timeout(200)
    page.evaluate("() => { const b=[...document.querySelectorAll('#bookSlots button:not([disabled])')][0]; if(b) b.click(); }")
    page.wait_for_timeout(200)
    page.evaluate("() => document.querySelector('[data-next=\"2\"]').click()")
    page.wait_for_timeout(300)
    page.evaluate("() => document.querySelector('#passList [data-pass=\"p1\"]').click()")
    page.wait_for_timeout(160)
    page.evaluate("() => document.querySelector('[data-next=\"3\"]').click()")
    page.wait_for_timeout(420)


def shot(page, name, full=False, clip=None):
    kw = {"path": os.path.join(OUT, name)}
    if full:
        kw["full_page"] = True
    if clip:
        kw["clip"] = clip
    page.screenshot(**kw)
    print("saved", name)


with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])

    # 1) 동의서 시트 (390 라이트) — 토스트가 사라진 뒤
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ko-KR")
    pg = ctx.new_page()
    boot(ctx, pg, fresh=True)
    step4(pg)
    pg.evaluate("() => document.querySelector('#bookConsentOpen').click()")
    pg.wait_for_timeout(300)
    pg.evaluate("""() => ['scope','emergency','cancel'].forEach(k => { const el=document.querySelector('#consentChk-'+k); el.checked=true; el.dispatchEvent(new Event('change',{bubbles:true})); })""")
    pg.wait_for_timeout(3000)
    shot(pg, "v59_consent_sheet_390.png")
    # 동의 저장 → 동의 완료 카드
    pg.evaluate("() => document.querySelector('#consentAgree').click()")
    pg.wait_for_timeout(3000)
    pg.evaluate("() => document.querySelector('#bookConsentCard').scrollIntoView({ block: 'center' })")
    pg.wait_for_timeout(500)
    shot(pg, "v59_consent_done_390.png")
    ctx.close()

    # 2) 예약 확인서 (390) + 인쇄 모양
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ko-KR")
    pg = ctx.new_page()
    boot(ctx, pg, "customer")
    pg.evaluate("() => document.querySelector('.tabbtn[data-tab=\"mypage\"]').click()")
    pg.wait_for_timeout(400)
    pg.evaluate("() => document.querySelector('[data-booking=\"TT-261021-7302\"] [data-manage]').click()")
    pg.wait_for_timeout(400)
    pg.evaluate("() => document.querySelector('#manageSheetBody [data-visit-doc]').click()")
    pg.wait_for_timeout(3000)
    shot(pg, "v59_visit_doc_390.png")
    pg.emulate_media(media="print")
    pg.evaluate("() => window.dispatchEvent(new Event('beforeprint'))")
    pg.wait_for_timeout(600)
    shot(pg, "v59_visit_doc_print_390.png")
    pdf = os.path.join(OUT, "v59_visit_doc.pdf")
    pg.pdf(path=pdf, format="A4", print_background=True, margin={"top": "12mm", "bottom": "12mm", "left": "0mm", "right": "0mm"})
    print("saved v59_visit_doc.pdf")
    ctx.close()

    # 3) 말로 쓰기 (390) — 초안이 방문 메모에 들어간 화면
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ko-KR")
    pg = ctx.new_page()
    boot(ctx, pg, "therapist", speech=True)
    pg.evaluate("() => document.querySelector('.tabbtn[data-tab=\"tp-journal\"]').click()")
    pg.wait_for_timeout(700)
    pg.evaluate("() => document.querySelector('#qlVoiceBtn').click()")
    pg.wait_for_timeout(300)
    shot(pg, "v59_voice_listening_390.png")
    pg.evaluate("() => window.__fakeRec.emit('오늘은 계단 오르내리기를 했는데 무릎이 안쪽으로 무너지지 않았어요. 통증은 2점 정도였습니다', true)")
    pg.wait_for_timeout(300)
    pg.evaluate("() => document.querySelector('#qlVoiceStop').click()")
    pg.wait_for_timeout(3000)
    pg.evaluate("() => document.querySelector('#qlVoiceBlock').scrollIntoView({ block: 'center' })")
    pg.wait_for_timeout(600)
    shot(pg, "v59_voice_draft_390.png")
    ctx.close()

    # 4) 말로 쓰기 (320 다크)
    ctx = b.new_context(viewport={"width": 320, "height": 568}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ko-KR")
    ctx.add_init_script("try{localStorage.setItem('ttokttok_theme_v1','dark')}catch(e){}")
    pg = ctx.new_page()
    boot(ctx, pg, "therapist", speech=True)
    pg.evaluate("() => document.querySelector('.tabbtn[data-tab=\"tp-journal\"]').click()")
    pg.wait_for_timeout(700)
    pg.evaluate("() => document.querySelector('#qlVoiceBtn').click()")
    pg.wait_for_timeout(250)
    pg.evaluate("() => window.__fakeRec.emit('발목 펌핑 스무 번 하고 부종이 줄었어요', true)")
    pg.wait_for_timeout(250)
    pg.evaluate("() => document.querySelector('#qlVoiceStop').click()")
    pg.wait_for_timeout(3000)
    pg.evaluate("() => document.querySelector('#qlVoiceBlock').scrollIntoView({ block: 'center' })")
    pg.wait_for_timeout(600)
    shot(pg, "v59_voice_320_dark.png")
    ctx.close()

    # 5) 관리자 파란 배너 '처음 안내 다시 보기' — 흰 바탕 흰 글자(1.16:1) 수정 확인
    for theme in ("light",):
        ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ko-KR")
        ctx.add_init_script("try{localStorage.setItem('ttokttok_theme_v1','%s')}catch(e){}" % theme)
        pg = ctx.new_page()
        boot(ctx, pg, "admin")
        pg.wait_for_timeout(1200)
        box = pg.evaluate("""() => { const el = document.querySelector('.admin-hero [data-tut-open]'); const r = el.getBoundingClientRect();
          return {x: Math.max(0, r.left - 20), y: Math.max(0, r.top - 60), width: Math.min(390, r.width + 40), height: r.height + 90}; }""")
        shot(pg, "v59_admin_hero_link_%s.png" % theme, clip=box)
        ctx.close()

    # 6) 예약 4단계(1280) — 요약 카드·동의서 카드·결제 버튼 위계
    ctx = b.new_context(viewport={"width": 1280, "height": 900}, device_scale_factor=1, is_mobile=False, has_touch=False, locale="ko-KR")
    pg = ctx.new_page()
    boot(ctx, pg, "customer")
    step4(pg)
    pg.wait_for_timeout(600)
    shot(pg, "v59_step4_1280.png")
    ctx.close()

    # 7) 시작 화면 320 — v58에서 14px 넘쳐 법적 고지가 밀리던 것 수정
    ctx = b.new_context(viewport={"width": 320, "height": 568}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ko-KR")
    pg = ctx.new_page()
    pg.goto(URL + "?intro=0&skipTutorial=1")
    pg.wait_for_function("window.__ttokttokBooted === true", timeout=30000)
    pg.wait_for_timeout(1200)
    shot(pg, "v59_gate_320.png")
    ctx.close()

    b.close()
