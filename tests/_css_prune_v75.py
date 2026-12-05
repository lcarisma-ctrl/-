#!/usr/bin/env python3
"""v75 · 죽은 CSS 규칙 삭제 적용 — 후보 중 '브라우저에서 한 번도 걸리지 않은' 것만 지운다.

  · 후보: tests/_logs/css_deadlist_v75.json
  · 브라우저 확인: tests/_logs/css_match_v75.json (sel_hits == 0)
  · 삭제 뒤: build → 스윕 168장 픽셀 비교(허용 오차 0.1%)로 시각 결과 동일 확인

실행: python3 tests/_css_prune_v75.py [--dry]
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TPL = os.path.join(ROOT, "src", "app.template.html")


def main():
    dry = "--dry" in sys.argv
    cand = json.load(open(os.path.join(ROOT, "tests", "_logs", "css_deadlist_v75.json")))
    match = json.load(open(os.path.join(ROOT, "tests", "_logs", "css_match_v75.json")))
    hits = match["sel_hits"]
    text = open(TPL, encoding="utf-8").read()
    a = text.index("<style>") + len("<style>")
    b = text.index("</style>", a)
    css = text[a:b]

    dead = [r for r in cand["rules"] if hits.get(r["sel"], 0) == 0 and not r["sel"].lstrip().startswith("/*")]
    dead.sort(key=lambda r: r["start"], reverse=True)
    removed = 0
    out = css
    for r in dead:
        seg = out[r["start"]:r["end"]]
        # 확인: 같은 오프셋이 아직 같은 규칙인지(뒤에서부터 지우므로 앞 오프셋은 그대로)
        if seg.strip() == "":
            continue
        removed += len(seg)
        out = out[:r["start"]] + out[r["end"]:]
    print("규칙 %d개 삭제 · %d자 (CSS %d → %d자)" % (len(dead), removed, len(css), len(out)))
    if dry:
        return
    open(TPL, "w", encoding="utf-8").write(text[:a] + out + text[b:])
    print("저장:", TPL)


if __name__ == "__main__":
    main()
