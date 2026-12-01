#!/usr/bin/env python3
"""v65 · 대표 스크린샷 — 스켈레톤(로딩 중)·로그인 토스트·좁은 화면 디테일."""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB

from playwright.sync_api import sync_playwright  # noqa: E402

URL = "file://" + os.path.join(ROOT, "index.html") + "?auth=demo&intro=0&skipTutorial=1"
SHOT = os.path.join(ROOT, "preview")


def main():
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
        for w, h, mob, theme, scale in ((375, 812, True, "light", "md"), (375, 812, True, "light", "xl"),
                                        (1280, 900, False, "light", "md"), (375, 812, True, "dark", "md")):
            ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2,
                                is_mobile=mob, has_touch=mob, locale="ko-KR")
            ctx.add_init_script(
                "try{localStorage.setItem('ttokttok_theme_v1','%s');"
                "localStorage.setItem('ttokttok_textsize_v1','%s');"
                "localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}" % (theme, scale))
            page = ctx.new_page()
            page.goto(URL + "&skel=1&skelms=9000")
            page.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
            page.wait_for_timeout(150)
            page.eval_on_selector('[data-login="customer"]', "el => el.click()")
            page.wait_for_timeout(3200)   # '보호자 모드로 시작합니다' 토스트가 사라진 뒤
            page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]', "el => el.click()")
            page.wait_for_timeout(300)
            page.evaluate("""() => { const l = document.getElementById('teacherList');
              window.scrollTo(0, l.getBoundingClientRect().top + window.scrollY - 100); }""")
            page.wait_for_timeout(260)
            sk = page.evaluate("""() => { const l = document.getElementById('teacherList');
              return {h: Math.round(l.getBoundingClientRect().height), n: l.querySelectorAll('.is-skel').length,
                      var: l.style.getPropertyValue('--tt-skel-h')}; }""")
            tag = "%d_%s_%s" % (w, theme, scale)
            page.screenshot(path=os.path.join(SHOT, "v65_skel_loading_%s.png" % tag))
            page.wait_for_timeout(9400)
            real = page.evaluate("""() => { const l = document.getElementById('teacherList');
              return {h: Math.round(l.getBoundingClientRect().height), n: l.querySelectorAll('.teacher').length}; }""")
            page.screenshot(path=os.path.join(SHOT, "v65_skel_loaded_%s.png" % tag))
            print(tag, "loading", sk, "loaded", real, "차이", real["h"] - sk["h"])
            ctx.close()

        # 320 아주 크게 — 예정된 방문 카드(배지·준비물)
        ctx = b.new_context(viewport={"width": 320, "height": 568}, device_scale_factor=2,
                            is_mobile=True, has_touch=True, locale="ko-KR")
        ctx.add_init_script("try{localStorage.setItem('ttokttok_textsize_v1','xl');localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}")
        page = ctx.new_page()
        page.goto(URL)
        page.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
        page.wait_for_timeout(200)
        page.eval_on_selector('[data-login="customer"]', "el => el.click()")
        page.wait_for_timeout(500)
        page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="journal"]', "el => el.click()")
        page.wait_for_timeout(500)
        page.screenshot(path=os.path.join(SHOT, "v65_320xl_journal_card.png"))
        ctx.close()

        # 320 아주 크게 — 관리자 예약 큐 버튼 2×2
        ctx = b.new_context(viewport={"width": 320, "height": 568}, device_scale_factor=2,
                            is_mobile=True, has_touch=True, locale="ko-KR")
        ctx.add_init_script("try{localStorage.setItem('ttokttok_textsize_v1','xl');localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}")
        page = ctx.new_page()
        page.goto(URL)
        page.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
        page.wait_for_timeout(200)
        page.eval_on_selector('[data-login="admin"]', "el => el.click()")
        page.wait_for_timeout(900)
        page.evaluate("""() => { const row = document.querySelector('#adminResvQueue .admin-actions');
          if (row) row.scrollIntoView({block: 'center'}); }""")
        page.wait_for_timeout(400)
        page.screenshot(path=os.path.join(SHOT, "v65_320xl_admin_actions.png"))
        ctx.close()
        b.close()


if __name__ == "__main__":
    main()
