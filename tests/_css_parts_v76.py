#!/usr/bin/env python3
"""v76 · @media 안쪽(그리고 바깥) 선택자 '조각' 단위 미사용 후보 찾기.

v75는 규칙 통째로 죽은 것만 지웠다. 그러면 `.t-name,.h-name,.region-line`처럼
한 조각만 죽은 목록이 남는다. 이번에는 **조각 하나**씩 본다.

죽은 토큰 = CSS 클래스 토큰이 템플릿 마크업·스크립트 문자열·v75 실브라우저 관찰 클래스
어디에도 없고, 상태 접두사(is- can- has- js- data-)가 아닌 것.

선택자 조각이 죽었다 = 조각의 클래스 토큰 중 하나 이상이 죽었고,
                     상태 접두사 토큰은 하나도 없다.
(요소·속성·의사 선택자만 있는 조각은 판단 보류 — 건드리지 않는다.)

출력: tests/_logs/css_parts_v76.json
  {"dead":[tok], "parts":[{"media","rule_sel","part","chars","start","end","kind":"part|rule"}]}
  kind=rule  → 규칙 전체가 죽음(모든 조각이 죽음)
  kind=part  → 목록에서 이 조각만 뺀다
"""
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TPL = os.path.join(ROOT, "src", "app.template.html")
PROTECT = ("is-", "can-", "has-", "js-", "data-")


def style_span(text):
    a = text.index("<style>") + len("<style>")
    b = text.index("</style>", a)
    return a, b


def parse_rules(css):
    out = []
    stack = []
    i, n, seg = 0, len(css), 0
    while i < n:
        c = css[i]
        if c == "/" and css.startswith("/*", i):
            i = css.index("*/", i) + 2
            seg = i
            continue
        if c == "{":
            sel = css[seg:i].strip()
            if sel.startswith("@"):
                if sel.startswith("@media"):
                    stack.append(("media", sel))
                elif sel.startswith("@keyframes") or sel.startswith("@-webkit-keyframes"):
                    stack.append(("keyframes", sel))
                elif sel.startswith("@supports"):
                    stack.append(("supports", sel))
                else:
                    stack.append(("other", sel))
                i += 1
                seg = i
                continue
            d, k = 0, i
            while k < n:
                if css[k] == "{":
                    d += 1
                elif css[k] == "}":
                    d -= 1
                    if d == 0:
                        break
                k += 1
            media, kf, sup = None, False, False
            for kind, cond in reversed(stack):
                if kind == "media" and media is None:
                    media = cond
                elif kind == "keyframes":
                    kf = True
                elif kind == "supports":
                    sup = True
            out.append({"start": seg, "end": k + 1, "sel": sel, "media": media,
                        "keyframes": kf, "supports": sup})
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
    seen = set()
    p = os.path.join(ROOT, "tests", "_logs", "css_match_v75.json")
    if os.path.exists(p):
        seen = set(json.load(open(p))["seen_classes"])
    css_classes = set(re.findall(r"\.([A-Za-z_][A-Za-z0-9_-]*)", css))
    dead = {t for t in css_classes
            if t not in used and t not in seen and not t.startswith(PROTECT)}
    # `.mt-*` 같은 와일드카드·키프레임 이름은 제외
    dead = {t for t in dead if not re.search(r"\." + re.escape(t) + r"[*]", css)}

    rules = parse_rules(css)
    out = []
    for r in rules:
        if r["keyframes"] or r["supports"]:
            continue
        sel = r["sel"]
        if not sel or sel.startswith("@"):
            continue
        parts = [x.strip() for x in sel.split(",") if x.strip()]
        if len(parts) < 1:
            continue
        dead_parts, live_parts = [], []
        for part in parts:
            toks = re.findall(r"\.([A-Za-z_][A-Za-z0-9_-]*)", part)
            if not toks:
                live_parts.append(part)
                continue
            if any(t.startswith(PROTECT) for t in toks):
                live_parts.append(part)
                continue
            if any(t in dead for t in toks):
                dead_parts.append(part)
            else:
                live_parts.append(part)
        if not dead_parts:
            continue
        kind = "rule" if not live_parts else "part"
        out.append({"media": r["media"], "rule_sel": sel, "dead_parts": dead_parts,
                    "live_parts": live_parts, "kind": kind,
                    "line": text[:a + r["start"]].count("\n") + 1})

    inside = [x for x in out if x["media"]]
    whole = [x for x in out if x["kind"] == "rule"]
    print("후보 %d개 중 @media 안쪽 %d개" % (len(out), len(inside)))
    print("  규칙 전체가 죽음: %d (바깥 %d · 미디어 %d)" %
          (len(whole), len([x for x in whole if not x['media']]),
           len([x for x in whole if x['media']])))
    print("  조각만 죽음: %d (바깥 %d · 미디어 %d)" %
          (len(out) - len(whole), len([x for x in out if x['kind'] == 'part' and not x['media']]),
           len([x for x in out if x['kind'] == 'part' and x['media']])))
    json.dump({"dead": sorted(dead), "parts": out},
              open(os.path.join(ROOT, "tests", "_logs", "css_parts_v76.json"), "w"),
              ensure_ascii=False, indent=1)
    for x in inside[:80]:
        print("  [%s] %-40s | %s" % (x["kind"], (x["media"] or "")[:40], ", ".join(x["dead_parts"])[:110]))


if __name__ == "__main__":
    main()
