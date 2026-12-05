#!/usr/bin/env python3
"""v75 · CSS 중복·죽은 규칙 후보 찾기 (예산 회수).

<style> 블록을 '맨 바깥 규칙' 단위로 잘라(중괄호 짝), 같은 조건(@media 앞머리 + 선택자)이
여러 번 나오는 곳을 모은다. 두 종류를 본다.

  A. 완전 중복  — 조건·선택자·선언 본문이 글자까지 같은 규칙. 뒤 규칙이 이기므로 앞을 지워도 화면은 같다.
  B. 덮인 규칙  — 같은 조건·선택자의 앞 규칙 선언이 모두 뒤 규칙에 같은 이름으로 다시 나오는 경우.
                  (그 사이에 그 선택자에 걸리는 다른 규칙이 없을 때만 안전 — 이 스크립트는 후보만 센다.)

실행: python3 tests/_css_dupes_v75.py [--apply]
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TPL = os.path.join(ROOT, "src", "app.template.html")


def style_span(text):
    a = text.index("<style>") + len("<style>")
    b = text.index("</style>", a)
    return a, b


def split_rules(css):
    """css → [{start, end, cond, sel, body, text}] (맨 바깥 단위, 주석 포함 앞머리 보존)."""
    rules = []
    i, n = 0, len(css)
    cond_stack = []
    seg_start = 0
    while i < n:
        c = css[i]
        if c == "/" and css.startswith("/*", i):
            j = css.index("*/", i) + 2
            i = j
            continue
        if c == "@" and re.match(r"@(media|supports|keyframes|-webkit-keyframes|font-face|layer|container)", css[i:i + 20]):
            # at-rule: find its prelude up to { or ;
            j = i
            while j < n and css[j] not in "{;":
                j += 1
            if j < n and css[j] == ";":
                i = j + 1
                continue
            prelude = css[i:j].strip()
            # find matching close brace
            depth = 0
            k = j
            while k < n:
                if css[k] == "{":
                    depth += 1
                elif css[k] == "}":
                    depth -= 1
                    if depth == 0:
                        break
                k += 1
            inner = css[j + 1:k]
            if prelude.startswith("@media") or prelude.startswith("@supports"):
                cond_stack.append(prelude)
                sub = split_rules(inner)
                base = j + 1
                for r in sub:
                    r["start"] += base
                    r["end"] += base
                    r["cond"] = " && ".join(cond_stack)
                    rules.append(r)
                cond_stack.pop()
            else:
                rules.append({"start": i, "end": k + 1, "cond": " && ".join(cond_stack),
                              "sel": prelude, "body": None, "text": css[i:k + 1]})
            i = k + 1
            continue
        if c == "{":
            j = i
            while j > seg_start and css[j - 1] in " \t\r\n":
                j -= 1
            sel = css[seg_start:i].strip()
            depth = 0
            k = i
            while k < n:
                if css[k] == "{":
                    depth += 1
                elif css[k] == "}":
                    depth -= 1
                    if depth == 0:
                        break
                k += 1
            body = css[i + 1:k]
            rules.append({"start": seg_start, "end": k + 1, "cond": " && ".join(cond_stack),
                          "sel": sel, "body": body, "text": css[i:k + 1]})
            i = k + 1
            seg_start = i
            continue
        i += 1
    return rules


def decl_map(body):
    out = {}
    for part in body.split(";"):
        if ":" not in part:
            continue
        k, v = part.split(":", 1)
        k = k.strip()
        if not k:
            continue
        out.setdefault(k, []).append(v.strip())
    return out


def norm(s):
    return re.sub(r"\s+", " ", s).strip()


def main():
    text = open(TPL, encoding="utf-8").read()
    a, b = style_span(text)
    css = text[a:b]
    rules = split_rules(css)
    print("규칙 %d개 · %d자" % (len(rules), len(css)))

    # group by (cond, sel)
    groups = {}
    for idx, r in enumerate(rules):
        if r["body"] is None:
            continue
        key = (norm(r["cond"]), norm(r["sel"]))
        groups.setdefault(key, []).append((idx, r))

    exact = []
    covered = []
    for key, items in groups.items():
        if len(items) < 2:
            continue
        # A: exact duplicate (same normalized body)
        seen = {}
        for idx, r in items:
            nb = norm(r["body"])
            if nb in seen:
                exact.append((key, seen[nb], idx, r))
            seen[nb] = idx
        # B: earlier rule fully overridden by any later rule of same selector group
        for gi, (idx, r) in enumerate(items[:-1]):
            dm = decl_map(r["body"])
            later_props = {}
            for idx2, r2 in items[gi + 1:]:
                later_props.update({k: v for k, v in decl_map(r2["body"]).items()})
            if dm and all(k in later_props and later_props[k] == v for k, v in dm.items()):
                covered.append((key, idx, items[-1][0]))

    tot_exact = sum(len(rules[old]["text"]) for _, old, _, _ in exact)
    tot_cov = sum(len(rules[old]["text"]) for _, old, _ in covered)
    print("A 완전 중복 %d개 · %d자" % (len(exact), tot_exact))
    for key, old, new, r in exact[:25]:
        print("   [%s] %s  (앞 %d행)" % (key[0] or "최상위", key[1][:70], text[:a + r["start"]].count("\n") + 1))
    print("B 덮인 규칙 %d개 · 약 %d자" % (len(covered), tot_cov))
    for key, old, new in covered[:25]:
        r = rules[old]
        print("   [%s] %s  (앞 %d행, 뒤 %d행)" % (key[0] or "최상위", key[1][:70],
                                              text[:a + r["start"]].count("\n") + 1,
                                              text[:a + rules[new]["start"]].count("\n") + 1))
    json.dump({"exact": [[k[0], k[1], rules[o]["start"], rules[o]["end"], rules[n]["start"]]
                         for k, o, n, _ in exact],
               "covered": [[k[0], k[1], rules[o]["start"], rules[o]["end"], rules[n]["start"]]
                           for k, o, n in covered]},
              open(os.path.join(ROOT, "tests", "_logs", "css_dupes_v75.json"), "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
