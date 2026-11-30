#!/usr/bin/env python3
"""선생님 카드 전후(라이트·다크) — v57(HEAD) vs v58."""
import os, subprocess
os.environ["LD_LIBRARY_PATH"] = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
from playwright.sync_api import sync_playwright
ROOT = "/workspace/work/ttokttok-ci-push"
BEFORE = os.path.join(ROOT, "preview", "_before_v57.html")
with open(BEFORE, "w", encoding="utf-8") as f:
    f.write(subprocess.check_output(["git", "-C", ROOT, "show", "HEAD:index.html"], text=True))
SHOT = os.path.join(ROOT, "preview")
ARGS = ["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"]

def run(br, url, theme, name):
    c = br.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=False, has_touch=True, locale="ko-KR")
    c.add_init_script("try{localStorage.setItem('ttokttok_theme_v1','%s')}catch(e){}" % theme)
    c.add_init_script("try{localStorage.setItem('ttokttok_tutorial_v1','1')}catch(e){}")
    pg = c.new_page(); pg.goto(url + "?skipTutorial=1")
    pg.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
    pg.wait_for_timeout(300)
    pg.eval_on_selector('#gateCta', 'el=>el.click()'); pg.wait_for_timeout(120)
    pg.eval_on_selector('[data-login="customer"]', 'el=>el.click()'); pg.wait_for_timeout(600)
    pg.eval_on_selector('.tabbtn[data-tab="teachers"]', 'el=>el.click()'); pg.wait_for_timeout(2800)
    pg.evaluate("() => document.querySelector('#teacherList .teacher').scrollIntoView({block:'start'})")
    pg.wait_for_timeout(300)
    pg.screenshot(path=os.path.join(SHOT, name + ".png"))
    print("shot", name)

def main():
    with sync_playwright() as p:
        br = p.chromium.launch(args=ARGS)
        for theme in ("light", "dark"):
            run(br, "file://" + BEFORE, theme, "v58_before_teacher_" + theme)
            run(br, "file://" + os.path.join(ROOT, "index.html"), theme, "v58_after_teacher_" + theme)
        br.close()

if __name__ == "__main__":
    main()
