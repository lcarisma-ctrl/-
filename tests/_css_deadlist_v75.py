#!/usr/bin/env python3
"""v75 · 지울 후보 CSS 규칙 목록 만들기(보수적).

죽은 토큰 판정 = CSS 클래스 토큰이 '템플릿 마크업 + 스크립트 문자열 + 상태 이름 조각' 어디에도 없다.
  · is-·can-·has-·js-·data- 로 시작하는 상태 클래스는 동적 조합(`'is-' + tone`)일 수 있어 **절대 죽었다고 보지 않는다**.
  · 규칙의 모든 선택자 조각이 죽은 토큰을 하나 이상 가질 때만 후보.

결과: tests/_logs/css_deadlist_v75.json — [{"line","sel","chars","sel_sample"}]
그다음 브라우저에서 각 선택자가 실제로 하나도 걸리지 않는지 확인한다(_css_match_v75.py).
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


def main():
    text = open(TPL, encoding="utf-8").read()
    a, b = style_span(text)
    css = text[a:b]
    rest = text[:a] + text[b:]
    used = set(re.findall(r"[A-Za-z0-9_-]+", rest))
    css_classes = set(re.findall(r"\.([A-Za-z_][A-Za-z0-9_-]*)", css))
    dead = {t for t in css_classes if t not in used and not t.startswith(PROTECT)}

    rules = []
    i, n = 0, len(css)
    seg = 0
    while i < n:
        c = css[i]
        if c == "/" and css.startswith("/*", i):
            i = css.index("*/", i) + 2
            continue
        if c == "{":
            sel = css[seg:i].strip()
            d = 0
            k = i
            while k < n:
                if css[k] == "{":
                    d += 1
                elif css[k] == "}":
                    d -= 1
                    if d == 0:
                        break
                k += 1
            rules.append((seg, k + 1, sel))
            i = k + 1
            seg = i
            continue
        i += 1

    out = []
    total = 0
    for s, e, sel in rules:
        if not sel or sel.startswith("@"):
            continue
        parts = [p.strip() for p in sel.split(",") if p.strip()]
        if not parts:
            continue
        ok = True
        for p in parts:
            toks = re.findall(r"\.([A-Za-z_][A-Za-z0-9_-]*)", p)
            # element-only part, pseudo-only part, [attr] part → 판단 보류(지우지 않음)
            if not toks:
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
            out.append({"line": text[:a + s].count("\n") + 1, "sel": sel, "chars": e - s,
                        "start": s, "end": e})
    print("후보 %d규칙 · %d자 (죽은 토큰 %d개)" % (len(out), total, len(dead)))
    json.dump({"dead": sorted(dead), "rules": out},
              open(os.path.join(ROOT, "tests", "_logs", "css_deadlist_v75.json"), "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
