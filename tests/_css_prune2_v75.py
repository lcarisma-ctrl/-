#!/usr/bin/env python3
"""v75(2차) · 앞에 섹션 주석이 붙은 죽은 규칙도 지운다 — 주석은 남기고 '선택자부터 규칙 끝'까지만.

1차 스크립트는 원본 파일의 오프셋을 썼기 때문에 1차 삭제 뒤에는 위치가 어긋난다.
여기서는 **지금 파일을 다시 파싱**해 규칙마다 선택자를 뽑고(앞 주석 제거), 그 선택자가
'브라우저에서 한 번도 걸리지 않은'(sel_hits 0) 목록에 있을 때만 그 규칙을 지운다.
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TPL = os.path.join(ROOT, "src", "app.template.html")


def rules(css):
    out = []
    i, n, seg = 0, len(css), 0
    while i < n:
        c = css[i]
        if c == "/" and css.startswith("/*", i):
            i = css.index("*/", i) + 2
            continue
        if c == "{":
            sel = css[seg:i]
            d, k = 0, i
            while k < n:
                if css[k] == "{":
                    d += 1
                elif css[k] == "}":
                    d -= 1
                    if d == 0:
                        break
                k += 1
            out.append((seg, k + 1, sel))
            i = k + 1
            seg = i
            continue
        i += 1
    return out


def main():
    dry = "--dry" in sys.argv
    cand = json.load(open(os.path.join(ROOT, "tests", "_logs", "css_deadlist_v75.json")))
    match = json.load(open(os.path.join(ROOT, "tests", "_logs", "css_match_v75.json")))
    dead_sel = set()
    for r in cand["rules"]:
        if match["sel_hits"].get(r["sel"], 0) != 0:
            continue
        raw = r["sel"]
        dead_sel.add(re.sub(r"\s+", " ", raw).strip())
        if "*/" in raw:                      # 앞 주석을 뗀 '진짜 선택자'도 같은 규칙으로 본다
            dead_sel.add(re.sub(r"\s+", " ", raw[raw.rfind("*/") + 2:]).strip())
    text = open(TPL, encoding="utf-8").read()
    a = text.index("<style>") + len("<style>")
    b = text.index("</style>", a)
    css = text[a:b]

    cuts = []
    for s, e, sel in rules(css):
        raw = sel
        if not raw.lstrip().startswith("/*"):
            continue
        k = raw.rfind("*/")
        core = raw[k + 2:]
        norm = re.sub(r"\s+", " ", core).strip()
        if norm in dead_sel:
            cuts.append((s + k + 2, e))
    cuts.sort(reverse=True)
    removed = 0
    out = css
    for s, e in cuts:
        removed += e - s
        out = out[:s] + out[e:]
    print("규칙 %d개 · %d자 삭제 (CSS %d → %d자)" % (len(cuts), removed, len(css), len(out)))
    if dry:
        return
    open(TPL, "w", encoding="utf-8").write(text[:a] + out + text[b:])
    print("저장:", TPL)


if __name__ == "__main__":
    main()
