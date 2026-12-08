#!/usr/bin/env python3
"""v88 · 나이트(다크) 모드 흔적을 CSS에서 지운다.

- `:root[data-theme="dark"]{ … }` 토큰 블록, `html[data-theme="dark"] …` 규칙 삭제
- 선택자 목록에 다크 선택자가 섞여 있으면 그 선택자만 빼고 나머지는 남긴다
- `html:not([data-theme="dark"])` → `html`
- @media/@supports 안쪽도 같은 규칙으로 처리
"""
import re
import sys

PATH = sys.argv[1] if len(sys.argv) > 1 else "src/app.template.html"
html = open(PATH, encoding="utf-8").read()

style_re = re.compile(r"(<style>)([\s\S]*?)(</style>)")
DARK_SEL = re.compile(r'\[data-theme\s*=\s*"dark"\]')


def split_top(css):
    """CSS 텍스트를 (kind, text) 조각으로 나눈다. kind=rule|atblock|text"""
    out, i, n = [], 0, len(css)
    buf = []
    while i < n:
        ch = css[i]
        if css.startswith("/*", i):
            j = css.find("*/", i + 2)
            j = n if j < 0 else j + 2
            buf.append(css[i:j]); i = j; continue
        if ch == "{":
            prelude = "".join(buf); buf = []
            depth, j = 1, i + 1
            while j < n and depth:
                if css.startswith("/*", j):
                    k = css.find("*/", j + 2); j = n if k < 0 else k + 2; continue
                if css[j] == '"' or css[j] == "'":
                    q = css[j]; j += 1
                    while j < n and css[j] != q:
                        j += 2 if css[j] == "\\" else 1
                    j += 1; continue
                if css[j] == "{": depth += 1
                elif css[j] == "}": depth -= 1
                j += 1
            body = css[i + 1:j - 1]
            out.append((prelude, body)); i = j; continue
        if ch == "}":
            buf.append(ch); i += 1; continue
        buf.append(ch); i += 1
    if buf:
        out.append(("".join(buf), None))
    return out


def split_leading_comments(prelude):
    """앞쪽 주석과 나머지 선택자를 나눈다(주석 안의 쉼표로 선택자를 잘못 쪼개지 않게)."""
    head, rest = "", prelude
    while True:
        m = re.match(r"\s*/\*[\s\S]*?\*/", rest)
        if not m:
            break
        head += m.group(0)
        rest = rest[m.end():]
    return head, rest


def clean_selectors(prelude):
    """선택자 목록에서 다크 선택자를 빼고 남은 목록을 돌려준다(전부 다크면 None)."""
    parts = [p.strip() for p in prelude.split(",")]
    kept = [p for p in parts if not DARK_SEL.search(p)]
    if len(kept) == len(parts):
        return prelude
    if not kept:
        return None
    return ",".join(kept)


def process(css, stats):
    pieces = split_top(css)
    out = []
    for prelude, body in pieces:
        if body is None:
            out.append(prelude)
            continue
        stripped = prelude.strip()
        if stripped.startswith("@"):
            # @media/@supports/@keyframes — 안쪽 규칙을 다시 처리
            inner = process(body, stats) if "{" in body else body
            out.append(prelude + "{" + inner + "}")
            continue
        head, rest = split_leading_comments(prelude)
        sel = clean_selectors(rest)
        if sel is not None:
            sel = head + sel
        if sel is None:
            stats["rules_removed"] += 1
            stats["bytes_removed"] += len(prelude) + len(body) + 2
            continue
        if sel != prelude:
            stats["selectors_trimmed"] += 1
        out.append(sel + "{" + body + "}")
    return "".join(out)


stats = {"rules_removed": 0, "selectors_trimmed": 0, "bytes_removed": 0}


def repl(m):
    cleaned = process(m.group(2), stats)
    # 남은 참조 정리: html:not([data-theme="dark"]) → html
    cleaned = re.sub(r'html:not\(\[data-theme\s*=\s*"dark"\]\)', "html", cleaned)
    return m.group(1) + cleaned + m.group(3)


html2 = style_re.sub(repl, html)
open(PATH, "w", encoding="utf-8").write(html2)
print("rules removed:", stats["rules_removed"], "selectors trimmed:", stats["selectors_trimmed"],
      "approx bytes:", stats["bytes_removed"])
print("remaining data-theme refs:", len(DARK_SEL.findall(html2)))
for m in re.finditer(r'[^\n]*data-theme[^\n]*', html2):
    print("  ", m.group(0)[:160])
