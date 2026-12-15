#!/usr/bin/env python3
"""v116 캡처 — 선생님 목록의 대표·샘플 프로필(390·320 아주 크게·1280), 대표 프로필 상세, 예약 1단계 선생님 목록,
관리자 대표 프로필 편집 칸. 화면에 배지가 잘리지 않는지 함께 잰다."""
import os

os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu")
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = "file://" + os.path.join(ROOT, "index.html") + "?intro=0&skipTutorial=1"
OUT = "/workspace/downloads/ttoktok-v116"
os.makedirs(OUT, exist_ok=True)

MEASURE = """() => {
  const r = (s) => { const e = document.querySelector(s); if (!e) return null; const b = e.getBoundingClientRect();
    return { w: Math.round(b.width), h: Math.round(b.height), top: Math.round(b.top) }; };
  const cards = Array.from(document.querySelectorAll('#teacherList .teacher'));
  const badgeClip = cards.map((c) => {
    const b = c.querySelector('.pf116'); if (!b) return null;
    const bb = b.getBoundingClientRect(), cb = c.getBoundingClientRect();
    return { name: (c.querySelector('.t-name') || {}).textContent, out: bb.right > cb.right + 1 || bb.left < cb.left - 1, w: Math.round(bb.width) };
  }).filter(Boolean);
  return {
    docW: document.documentElement.scrollWidth,
    cards: cards.length,
    owner: r('#teacherList [data-teacher="owner"]'),
    sample: r('#teacherList [data-teacher="s_kimseoyeon"]'),
    badgeClip: badgeClip,
    ownerText: (document.querySelector('#teacherList [data-teacher="owner"]') || {}).textContent
  };
}"""


def open_teachers(page, role="customer"):
    page.eval_on_selector('[data-login="%s"]' % role, "el => el.click()")
    page.wait_for_timeout(420)
    page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]', "el => el.click()")
    page.wait_for_timeout(600)
    # 접힌 목록이면 '선생님 더 보기'로 14장을 펼친 뒤 잰다
    page.evaluate("() => { const m = document.getElementById('teacherMore88'); if (m && !m.hidden) m.click(); }")
    page.wait_for_timeout(500)


def run(b, W, H, mob, tag, scale="md", role="customer", after=None):
    ctx = b.new_context(viewport={"width": W, "height": H}, device_scale_factor=2,
                        is_mobile=mob, has_touch=mob, locale="ko-KR")
    ctx.add_init_script("try{localStorage.setItem('ttokttok_tutorial_v1','1');"
                        "localStorage.setItem('ttokttok_textsize_v1','%s');}catch(e){}" % scale)
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.goto(URL)
    page.wait_for_function("window.__ttokttokBooted === true", timeout=25000)
    page.wait_for_timeout(420)
    open_teachers(page, role)
    m = page.evaluate(MEASURE)
    # 대표 카드가 화면 가운데에 오게 스크롤해서 찍는다(목록 14장 중 9번째)
    page.evaluate("() => { const c = document.querySelector('#teacherList [data-teacher=\"owner\"]'); if (c) c.scrollIntoView({ block: 'center' }); }")
    page.wait_for_timeout(420)
    page.screenshot(path="%s/%s.png" % (OUT, tag))
    for tid, nm in (("owner", "owner-card"), ("s_kimseoyeon", "sample-card")):
        el = page.query_selector('#teacherList [data-teacher="%s"]' % tid)
        if el:
            try:
                el.screenshot(path="%s/%s-%s.png" % (OUT, tag, nm))
            except Exception as e:
                print("shot fail", tid, e)
    print(tag, "cards", m["cards"], "docW", m["docW"], "owner", m["owner"], "sample", m["sample"],
          "clip", [x for x in m["badgeClip"] if x["out"]], "errs", errs[:1])
    if after:
        after(page, tag)
    ctx.close()
    return page


def shot_detail(page, tag):
    page.eval_on_selector('#teacherList [data-teacher="owner"]', "el => el.click()")
    page.wait_for_timeout(500)
    page.screenshot(path="%s/%s.png" % (OUT, tag))


def shot_booking(page, tag):
    page.eval_on_selector('#teacherList [data-teacher="owner"]', "el => el.click()")
    page.wait_for_timeout(420)
    page.eval_on_selector('#teacherSheetBody [data-book-slot]', "el => el.click()")
    page.wait_for_timeout(600)
    page.fill("#bookAddress", "파주시 야당동 123")
    page.eval_on_selector("#bookSyms .pick", "el => el.click()")
    page.wait_for_timeout(200)
    page.eval_on_selector('[data-next="1"]', "el => el.click()")
    page.wait_for_timeout(600)
    rows = page.evaluate("""() => Array.from(document.querySelectorAll('#bookTeacherList103 .d3-trow'))
      .map((b) => (b.textContent || '').replace(/\\s+/g, ' ').trim())""")
    print(tag, "rows", rows)
    page.screenshot(path="%s/%s.png" % (OUT, tag))


def shot_sample_detail(page, tag):
    page.eval_on_selector('#teacherList [data-teacher="s_kimseoyeon"]', "el => el.click()")
    page.wait_for_timeout(500)
    page.screenshot(path="%s/%s.png" % (OUT, tag))


def shot_admin(page, tag):
    page.evaluate("() => { const b = document.querySelector('#settingsOpen, [data-settings-open]'); if (b) b.click(); }")
    page.wait_for_timeout(300)
    page.evaluate("""() => { const r = document.getElementById('mpRoleRow'); if (r) r.click(); }""")
    page.wait_for_timeout(300)
    page.evaluate("""() => { const b = document.querySelector('#roleSheet [data-role-switch="admin"]'); if (b) b.click(); }""")
    page.wait_for_timeout(700)
    page.evaluate("""() => { const t = document.querySelector('#adminSeg88 [data-s88="admin:tools"]'); if (t) t.click(); }""")
    page.wait_for_timeout(600)
    page.evaluate("() => { const b = document.querySelector('#a104First [data-a104-open=\"owner\"]'); if (b) b.click(); }")
    page.wait_for_timeout(600)
    page.screenshot(path="%s/%s.png" % (OUT, tag))
    ok = page.evaluate("""() => { const e = document.querySelector('#adOwnerHours116');
      return e ? { hours: e.value, intro: (document.querySelector('#adOwnerIntro116') || {}).value.slice(0, 20) } : null; }""")
    print(tag, "admin", ok)


with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    run(b, 390, 844, True, "v116-390-teachers")
    run(b, 320, 568, True, "v116-320xl-teachers", scale="xl")
    run(b, 1280, 900, False, "v116-1280-teachers")
    run(b, 390, 844, True, "v116-390-owner-detail", after=shot_detail)
    run(b, 390, 844, True, "v116-390-sample-detail", after=shot_sample_detail)
    run(b, 390, 844, True, "v116-390-book-step2", after=shot_booking)
    run(b, 390, 844, True, "v116-390-guest-teachers", role="demo")
    run(b, 390, 844, True, "v116-390-admin-owner", after=shot_admin)
    b.close()
