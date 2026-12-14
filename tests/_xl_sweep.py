#!/usr/bin/env python3
"""아주 크게(xl) 전 화면 가로 넘침 스윕 — 폰트 토큰 스케일 회귀 확인용(v112).

  python3 tests/_xl_sweep.py --base local --width 390 --json /tmp/xl390.json
  python3 tests/_xl_sweep.py --base local --width 320 --textsize xl --json /tmp/xl320.json

ui_rules.py의 화면 목록(SCREENS)과 이동 함수를 그대로 빌려 42화면을 돌며
   · 문서 가로 넘침(documentElement.scrollWidth - clientWidth)
   · 화면 오른쪽 경계를 넘는 보이는 요소 수
를 센다. 화면을 고치지 않는다(읽기 전용).
"""
from __future__ import annotations

import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ.setdefault(
    "LD_LIBRARY_PATH",
    "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu",
)

import ui_rules as U  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

MEASURE = r"""() => {
  const doc = document.documentElement;
  const over = doc.scrollWidth - doc.clientWidth;
  const vw = window.innerWidth;
  const bad = [];
  [...document.querySelectorAll('body *')].forEach((el) => {
    if (!el.getClientRects().length) return;
    const cs = getComputedStyle(el);
    if (cs.visibility === 'hidden' || cs.display === 'none' || parseFloat(cs.opacity) === 0) return;
    const r = el.getBoundingClientRect();
    if (r.width < 2 || r.height < 2) return;
    if (r.right > vw + 1.5 && !el.closest('.chips, .dates, .rail, .hs-track, [class*=rail], [class*=track], [class*=scroller]')) {
      bad.push((el.tagName + '.' + String(el.className || '').split(' ').slice(0, 2).join('.'))
        + ':' + Math.round(r.right));
    }
  });
  return { over, bad: bad.slice(0, 12), badCount: bad.length };
}"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="local", choices=["local", "live"])
    ap.add_argument("--width", type=int, default=390)
    ap.add_argument("--height", type=int, default=844)
    ap.add_argument("--textsize", default="xl")
    ap.add_argument("--roles", default="customer,teacher,admin")
    ap.add_argument("--json", default="")
    a = ap.parse_args()

    url = U.LOCAL if a.base == "local" else U.LIVE
    roles = [r.strip() for r in a.roles.split(",") if r.strip()]
    picked = [s for s in U.SCREENS if s["role"] in roles]
    out = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files"])
        for role in roles:
            ctx = b.new_context(viewport={"width": a.width, "height": a.height},
                                is_mobile=a.width < 500, has_touch=a.width < 500, locale="ko-KR")
            if a.textsize:
                ctx.add_init_script("try{localStorage.setItem('ttokttok_textsize_v1','%s')}catch(e){}" % a.textsize)
            pg = ctx.new_page()
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(url)
            pg.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
            pg.wait_for_timeout(500)
            U.click(pg, '[data-login="customer"]')
            pg.wait_for_timeout(800)
            if role != "customer":
                U.go_role(pg, role)
            ts = pg.evaluate("() => document.documentElement.getAttribute('data-textsize')")
            for s in [x for x in picked if x["role"] == role]:
                try:
                    s["nav"](pg)
                    pg.wait_for_timeout(250)
                    m = pg.evaluate(MEASURE)
                    out.append({"key": s["key"], "label": s["label"], "over": m["over"],
                                "bad": m["badCount"], "sample": m["bad"]})
                except Exception as exc:  # noqa: BLE001
                    out.append({"key": s["key"], "label": s["label"], "error": str(exc)[:120]})
            if errs:
                out.append({"key": role + "-errors", "errors": errs[:3]})
            ctx.close()
        b.close()

    bad = [o for o in out if o.get("over", 0) > 0 or o.get("bad", 0) > 0 or "error" in o]
    print("textsize=%s width=%s screens=%d" % (ts if out else "?", a.width, len(out)))
    for o in out:
        flag = "!" if o.get("over", 0) > 0 or o.get("bad", 0) > 0 else ("E" if "error" in o else " ")
        print("%s %-5s %-28s over=%-4s bad=%-3s %s" % (flag, o.get("key", "?"), o.get("label", ""),
                                                       o.get("over", ""), o.get("bad", ""),
                                                       (o.get("sample") or o.get("error") or "")[:90]))
    print("문제 화면 %d / %d" % (len(bad), len(out)))
    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, indent=1)
        print("saved", a.json)


if __name__ == "__main__":
    main()
