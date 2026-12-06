#!/usr/bin/env python3
"""v77 · @media 안쪽 선택자가 실제로 화면에 걸리는지 실브라우저로 확인한다.

v76이 @media 안쪽 죽은 규칙을 정리하고 남긴 '인쇄·가로 블록의 8조각'을
  ① 인쇄 미리보기(emulate_media('print')) ② 가로 로그인(667×375) ③ 일반 화면 25상태
에서 querySelectorAll로 세어 0건인 조각만 후보로 남긴다.

실행: python3 tests/_css_media_v77.py
출력: tests/_logs/css_media_v77.json  {zero:[{media,sel,count}], checked:n}
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB

from playwright.sync_api import sync_playwright  # noqa: E402

URL = "file://" + os.path.join(ROOT, "index.html") + "?auth=demo&intro=0&skipTutorial=1"
OUT = os.path.join(ROOT, "tests", "_logs", "css_media_v77.json")


def media_rules(css):
    """@media 블록 안쪽 규칙의 (media, selector) 목록."""
    out = []
    i, n, seg, depth = 0, len(css), 0, 0
    media = ""
    while i < n:
        c = css[i]
        if c == "/" and css.startswith("/*", i):
            i = css.index("*/", i) + 2
            seg = i
            continue
        if c == "{":
            sel = css[seg:i].strip()
            if sel.startswith("@media"):
                depth += 1
                media = sel
                i += 1
                seg = i
                continue
            if sel.startswith("@"):
                i += 1
                seg = i
                continue
            k, d = i, 0
            while k < n:
                if css[k] == "{":
                    d += 1
                elif css[k] == "}":
                    d -= 1
                    if not d:
                        break
                k += 1
            if depth and sel:
                out.append((media, " ".join(sel.split())))
            i = k + 1
            seg = i
            continue
        if c == "}":
            if depth > 0:
                depth -= 1
                if not depth:
                    media = ""
            i += 1
            seg = i
            continue
        i += 1
    return out


COUNT = r"""
(sels) => {
  const out = {};
  for (const s of sels) {
    try { out[s] = document.querySelectorAll(s).length; } catch (e) { out[s] = -1; }
  }
  return out;
}
"""

SHEETS = [
    ("teachers", lambda p: p.eval_on_selector('.tabbtn[data-tab="teachers"]', "el => el.click()")),
]


def boot(page):
    page.goto(URL)
    page.wait_for_function("window.__ttokttokBooted === true", timeout=25000)
    page.wait_for_timeout(300)


def collect(page, sels, acc):
    counts = page.evaluate(COUNT, sels)
    for s, c in counts.items():
        if c and acc.get(s, 0) == 0:
            acc[s] = c


def main():
    css = re.search(r"<style>([\s\S]*?)</style>", open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()).group(1)
    rules = media_rules(css)
    sels = sorted({s for _, s in rules})
    print("media rules:", len(rules), "unique selectors:", len(sels))
    acc = {s: 0 for s in sels}
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        # 화면 상태들
        for w, h, theme in [(390, 844, "light"), (320, 568, "light"), (768, 1024, "light"),
                            (1280, 900, "light"), (390, 844, "dark"), (667, 375, "light"),
                            (844, 390, "light")]:
            ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=1,
                                is_mobile=w < 1000, has_touch=w < 1000, locale="ko-KR")
            ctx.add_init_script("try{localStorage.setItem('ttokttok_theme_v1','%s');"
                                "localStorage.setItem('ttokttok_textsize_v1','md');"
                                "localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}" % theme)
            page = ctx.new_page()
            boot(page)
            collect(page, sels, acc)                      # 게이트
            page.eval_on_selector("#gateCta", "el => el.click()")
            page.wait_for_timeout(500)
            collect(page, sels, acc)                      # 게이트 시트
            page.keyboard.press("Escape")
            page.wait_for_timeout(250)
            page.eval_on_selector('[data-login="customer"]', "el => el.click()")
            page.wait_for_timeout(1800)
            collect(page, sels, acc)                      # 보호자 홈
            for tab in ["teachers", "booking", "journal", "mypage"]:
                try:
                    page.eval_on_selector('.tabbtn[data-tab="%s"]' % tab, "el => el.click()")
                    page.wait_for_timeout(500)
                    collect(page, sels, acc)
                except Exception:
                    pass
            for sel in ["#manageSheet", "#notifSheet", "#faqSheet", "#guideSheet", "#safetySheet"]:
                try:
                    page.evaluate("(id) => { const b = document.querySelector(id); if (b) b.classList.add('is-open'); }", sel)
                    page.wait_for_timeout(150)
                    collect(page, sels, acc)
                    page.evaluate("(id) => { const b = document.querySelector(id); if (b) b.classList.remove('is-open'); }", sel)
                except Exception:
                    pass
            # 인쇄 미리보기 — 정산서·주간 리포트·방문 확인서 시트를 인쇄 상태로
            try:
                page.emulate_media(media="print")
                page.wait_for_timeout(150)
                collect(page, sels, acc)
                page.emulate_media(media="screen")
            except Exception:
                pass
            ctx.close()
        # 선생님·관리자 모드
        for who in ["therapist", "admin"]:
            ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1,
                                is_mobile=True, has_touch=True, locale="ko-KR")
            ctx.add_init_script("try{localStorage.setItem('ttokttok_theme_v1','light');"
                                "localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}")
            page = ctx.new_page()
            boot(page)
            page.eval_on_selector('[data-login="%s"]' % who, "el => el.click()")
            page.wait_for_timeout(2000)
            collect(page, sels, acc)
            for tab in (["tp-today", "tp-schedule", "tp-journals", "tp-settle", "tp-mypage"] if who == "therapist" else []):
                try:
                    page.eval_on_selector('.tabbar[data-mode="%s"] .tabbtn[data-tab="%s"]' % ('teacher' if who == 'therapist' else who, tab), "el => el.click()")
                    page.wait_for_timeout(400)
                    collect(page, sels, acc)
                except Exception:
                    pass
            ctx.close()
        b.close()

    zero = [{"media": m, "sel": s} for (m, s) in rules if acc.get(s, 0) == 0]
    seen, uniq = set(), []
    for z in zero:
        if z["sel"] in seen:
            continue
        seen.add(z["sel"])
        uniq.append(z)
    data = {"checked": len(sels), "zero": uniq, "rules": len(rules)}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    print("0건 선택자 %d개 (규칙 %d개 중)" % (len(uniq), len(zero)))
    for z in uniq:
        print("  ", z["media"][:46], "|", z["sel"][:100])
    print("→", OUT)


if __name__ == "__main__":
    main()
