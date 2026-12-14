#!/usr/bin/env python3
"""v113 · 두 빌드의 계산 스타일 대조 — CSS 정리로 '실제로' 달라진 요소·속성 찾기."""
import os, sys, json
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu")
from playwright.sync_api import sync_playwright

PROPS = ["background-color", "background-image", "color", "border-radius", "padding-top", "padding-left",
         "padding-bottom", "padding-right", "margin-top", "margin-bottom", "font-size", "font-weight",
         "line-height", "box-shadow", "opacity", "display", "width", "height", "transform", "filter",
         "backdrop-filter", "border-top-width", "border-bottom-width", "border-left-width", "border-right-width",
         "gap", "letter-spacing", "text-align", "flex-basis", "top", "position", "z-index", "overflow-y", "transition"]

DUMP = """
(props) => {
  const out = [];
  const all = [...document.querySelectorAll('body *')];
  all.forEach((el, i) => {
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden') return;
    const r = el.getBoundingClientRect();
    if (!r.width && !r.height) return;
    const o = {i, tag: el.tagName, id: el.id || '', cls: (el.getAttribute('class') || '').slice(0, 60),
               rect: [Math.round(r.x), Math.round(r.y), Math.round(r.width), Math.round(r.height)]};
    props.forEach((p) => { const v = cs.getPropertyValue(p); if (v) o[p] = v; });
    out.push(o);
  });
  return out;
}
"""


def dump(browser, path, w, h, mob, steps):
    ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=1,
                              is_mobile=mob, has_touch=mob, locale="ko-KR")
    pg = ctx.new_page()
    pg.goto("file://" + os.path.abspath(path) + "?intro=0&skipTutorial=1&auth=demo")
    pg.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
    try:
        pg.evaluate("() => document.fonts && document.fonts.ready")
    except Exception:
        pass
    pg.wait_for_timeout(700)
    res = {}
    for name, fn in steps:
        fn(pg)
        pg.wait_for_timeout(900)
        res[name] = pg.evaluate(DUMP, PROPS)
    ctx.close()
    return res


def login(role):
    def f(pg):
        pg.evaluate("() => { const p=document.querySelector('#rolePill'); if(p) p.click(); }")
        pg.wait_for_timeout(250)
        pg.evaluate("(r) => { const b=document.querySelector('#roleSheet [data-role-switch=\"'+r+'\"]'); if(b) b.click(); }", role)
        pg.wait_for_timeout(1500)
    return f


def customer(pg):
    pg.eval_on_selector('[data-login="customer"]', "el => el.click()")
    pg.wait_for_timeout(1700)


def tab(t):
    def f(pg):
        pg.evaluate("(t) => { const b=[...document.querySelectorAll('.tabbtn')].find(x=>x.dataset.tab===t); if(b) b.click(); }", t)
    return f


def teacher_sheet(pg):
    pg.evaluate("() => { const c=document.querySelector('#teacherList .t-open'); if(c) c.click(); }")


def main():
    a = os.environ.get("DUMP_A", ".qa/index_v113_before.html")
    b = os.environ.get("DUMP_B", ".qa/index_v113_after.html")
    with sync_playwright() as p:
        br = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
        steps = [("home", lambda pg: None), ("teachers", tab("teachers")), ("sheet", teacher_sheet),
                 ("t_home", login("teacher")), ("t_journal", tab("journal")), ("a_home", login("admin")),
                 ("a_settle", tab("settle"))]
        out = {}
        for tag, f in (("before", a), ("after", b)):
            out[tag] = {"1280": dump(br, f, 1280, 900, False, steps),
                        "390": dump(br, f, 390, 844, True, steps)}
        br.close()
    bad = 0
    for w in ("1280", "390"):
        for st in ("home", "teachers", "sheet"):
            x = {e["i"]: e for e in out["before"][w][st]}
            y = {e["i"]: e for e in out["after"][w][st]}
            for i in sorted(set(x) & set(y)):
                ea, eb = x[i], y[i]
                diffs = {k: (ea.get(k), eb.get(k)) for k in set(ea) | set(eb) if ea.get(k) != eb.get(k) and k != "rect"}
                if ea["rect"] != eb["rect"]:
                    diffs["rect"] = (ea["rect"], eb["rect"])
                if diffs:
                    bad += 1
                    print("%s/%s #%d %s %s %s" % (w, st, i, ea["tag"], ea["id"], ea["cls"][:40]))
                    for k, (v1, v2) in list(diffs.items())[:6]:
                        print("     %-20s %r -> %r" % (k, v1, v2))
    print("달라진 요소 %d" % bad)


if __name__ == "__main__":
    main()
