#!/usr/bin/env python3
"""v76 · @media 블록 안쪽의 죽은 CSS 규칙 후보를 찾는다(보수적).

v75는 맨 바깥 규칙 216개(22,537자)를 지웠고, @media 안쪽은 미디어 조건 계약
(v46·v48·v55·v66)과 얽혀 있어 남겨 두었다. 이번에는 그 안쪽만 같은 기준으로 본다.

죽은 토큰 = CSS 클래스 토큰이
  (1) 템플릿 마크업 + 스크립트 문자열 어디에도 없고
  (2) v75 실브라우저 27화면 × 8조합에서 관찰된 DOM 클래스 집합에도 없고
  (3) is- can- has- js- data- on off no- 상태 접두사가 아니고
  (4) 그 클래스 토큰을 style 속성/인라인 문자열에서도 쓰지 않는다.

규칙의 모든 선택자 조각이 죽은 토큰을 하나 이상 가질 때만 후보.
@media 의 조건 문자열은 건드리지 않고, 안쪽 규칙만 지운다.

출력: tests/_logs/css_media_dead_v76.json
  {"dead":[tok...], "rules":[{"media","sel","chars","start","end","line"}]}
"""
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TPL = os.path.join(ROOT, "src", "app.template.html")
PROTECT = ("is-", "can-", "has-", "js-", "data-", "on", "off", "no-")


def style_span(text):
    a = text.index("<style>") + len("<style>")
    b = text.index("</style>", a)
    return a, b


def parse_rules(css):
    """(start, end, sel, media) 목록. media 는 바로 바깥 @media 조건(없으면 None)."""
    out = []
    stack = []          # [(kind, cond)] kind: 'media' | 'other'
    i, n, seg = 0, len(css), 0
    while i < n:
        c = css[i]
        if c == "/" and css.startswith("/*", i):
            i = css.index("*/", i) + 2
            seg = i
            continue
        if c == "{":
            sel = css[seg:i].strip()
            d, k = 0, i
            while k < n:
                if css[k] == "{":
                    d += 1
                elif css[k] == "}":
                    d -= 1
                    if d == 0:
                        break
                k += 1
            if sel.startswith("@"):
                stack.append(("media" if sel.startswith("@media") else "other", sel))
            else:
                media = None
                for kind, cond in reversed(stack):
                    if kind == "media":
                        media = cond
                        break
                    break
                out.append((seg, k + 1, sel, media))
            i = k + 1
            seg = i
            continue
        if c == "}":
            if stack:
                stack.pop()
            i += 1
            seg = i
            continue
        i += 1
    return out


def main():
    text = open(TPL, encoding="utf-8").read()
    a, b = style_span(text)
    css = text[a:b]
    rest = text[:a] + text[b:]
    used = set(re.findall(r"[A-Za-z0-9_-]+", rest))
    # v75 실브라우저 관찰 클래스
    seen = set()
    p = os.path.join(ROOT, "tests", "_logs", "css_match_v75.json")
    if os.path.exists(p):
        seen = set(json.load(open(p))["seen_classes"])
    css_classes = set(re.findall(r"\.([A-Za-z_][A-Za-z0-9_-]*)", css))
    dead = {t for t in css_classes if t not in used and t not in seen and not t.startswith(PROTECT)}

    rules = parse_rules(css)
    out, total = [], 0
    for s, e, sel, media in rules:
        if not sel or sel.startswith("@"):
            continue
        parts = [p.strip() for p in sel.split(",") if p.strip()]
        if not parts:
            continue
        ok = True
        for p in parts:
            toks = re.findall(r"\.([A-Za-z_][A-Za-z0-9_-]*)", p)
            if not toks:                      # 요소/속성/의사만 → 판단 보류
                ok = False
                break
            if not any(t in dead for t in toks):
                ok = False
                break
            if any(t.startswith(PROTECT) for t in toks):
                ok = False
                break
        if ok:
            total += e - s
            out.append({"media": media, "sel": sel, "chars": e - s, "start": s, "end": e,
                        "line": text[:a + s].count("\n") + 1})

    inside = [r for r in out if r["media"]]
    print("후보 %d규칙 · %d자 (그중 @media 안쪽 %d규칙 · %d자) · 죽은 토큰 %d개"
          % (len(out), total, len(inside), sum(r["chars"] for r in inside), len(dead)))
    json.dump({"dead": sorted(dead), "rules": out},
              open(os.path.join(ROOT, "tests", "_logs", "css_media_dead_v76.json"), "w"),
              ensure_ascii=False, indent=1)
    for r in inside:
        print("  %-46s %4d자  %s" % (r["media"][:46], r["chars"], r["sel"][:80]))


if __name__ == "__main__":
    main()
