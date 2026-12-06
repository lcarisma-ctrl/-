#!/usr/bin/env python3
"""v76 · @media 안쪽 + 목록 조각 단위로 확인된 미사용 CSS를 지운다.

입력: tests/_logs/css_parts_v76.json (후보)
      tests/_logs/css_parts_v76_verify.json (실브라우저 225상태에서 한 번도 안 걸린 증거)
동작:
  · kind=rule → 규칙 통째로 삭제
  · kind=part → 선택자 목록에서 그 조각만 뺀다(남는 조각은 그대로)
  · 비게 된 @media 블록 삭제
결과: src/app.template.html 를 덮어쓰고, 지운 자수·규칙 수를 출력한다.
      --dry 로 미리보기.
"""
import json
import os
import re
import sys
import importlib.util

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPEC = importlib.util.spec_from_file_location("parts", os.path.join(ROOT, "tests", "_css_parts_v76.py"))
M = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(M)

DRY = "--dry" in sys.argv
TPL = os.path.join(ROOT, "src", "app.template.html")


def main():
    text = open(TPL, encoding="utf-8").read()
    a = text.index("<style>") + len("<style>")
    b = text.index("</style>", a)
    css = text[a:b]

    cand = json.load(open(os.path.join(ROOT, "tests", "_logs", "css_parts_v76.json")))["parts"]
    ver = json.load(open(os.path.join(ROOT, "tests", "_logs", "css_parts_v76_verify.json")))
    live = set(ver["live"])
    # 실브라우저에서 한 번이라도 걸린 조각은 남긴다
    rules = M.parse_rules(css)
    bykey = {}
    for r in rules:
        bykey.setdefault((r["media"], r["sel"]), []).append(r)

    ops = []          # (start, end, replacement-or-None)
    whole = 0
    parts = 0
    used = set()
    for c in cand:
        key = (c["media"], c["rule_sel"])
        rs = [r for r in bykey.get(key, []) if (r["start"], r["end"]) not in used]
        if not rs:
            continue
        r = rs[0]
        used.add((r["start"], r["end"]))
        if c["kind"] == "rule":
            dead = [p for p in c["dead_parts"] if p not in live]
            if len(dead) != len(c["dead_parts"]):
                continue
            ops.append((r["start"], r["end"], ""))
            whole += 1
        else:
            dead = set(p for p in c["dead_parts"] if p not in live)
            if not dead:
                continue
            sel_txt = css[r["start"]:r["end"]]
            brace = sel_txt.index("{")
            head, body = sel_txt[:brace], sel_txt[brace:]
            items = head.split(",")
            keep = [it for it in items if it.strip() not in dead]
            if not keep or len(keep) == len(items):
                continue
            new_head = ",".join(keep)
            ops.append((r["start"], r["end"], new_head.rstrip() + body))
            parts += 1

    # 뒤에서부터 적용
    new_css = css
    for s, e, rep in sorted(ops, key=lambda x: -x[0]):
        new_css = new_css[:s] + rep + new_css[e:]

    # 비게 된 @media 블록 제거
    def empty_media_blocks(s):
        out = []
        for m in re.finditer(r"@media[^{]*\{", s):
            open_i = m.end() - 1
            d, k = 0, open_i
            while k < len(s):
                if s[k] == "{":
                    d += 1
                elif s[k] == "}":
                    d -= 1
                    if d == 0:
                        break
                k += 1
            inner = s[open_i + 1:k]
            if not re.sub(r"/\*.*?\*/", "", inner, flags=re.S).strip():
                out.append((m.start(), k + 1))
        return out

    removed_blocks = 0
    while True:
        empties = empty_media_blocks(new_css)
        if not empties:
            break
        for s, e in sorted(empties, key=lambda x: -x[0]):
            s2 = s
            while s2 > 0 and new_css[s2 - 1] in " \t\n":
                s2 -= 1
            new_css = new_css[:s2] + new_css[e:]
            removed_blocks += 1

    saved = len(css) - len(new_css)
    print("규칙 통째 삭제 %d · 목록 조각 삭제 %d · 빈 @media 블록 %d · CSS %d → %d자 (%+d)"
          % (whole, parts, removed_blocks, len(css), len(new_css), -saved))
    if DRY:
        return
    out = text[:a] + new_css + text[b:]
    open(TPL, "w", encoding="utf-8").write(out)
    print("wrote", TPL)


if __name__ == "__main__":
    main()
