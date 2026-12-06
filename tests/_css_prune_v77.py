#!/usr/bin/env python3
"""v77 · @media 안쪽(과 그 바깥) 남은 미사용 조각 정리.

v76이 후보 목록에서 빼 둔 '인쇄·가로 블록' 계열을 실브라우저로 확인해 지운다.
죽은 토큰(브라우저 25+상태 × print 미디어에서 querySelectorAll 0건, 템플릿 마크업에도 없음):
  hero62 · hero62-img · hero64 · hero64-img · side-card · side-label · side-list
  sc-title · gate-cta2 · .hero64-cap .gate64-tip
  (hero64-cap 자체는 지금 첫 화면이 쓰므로 남긴다 — 안쪽 gate64-tip만 죽었다)

실행: python3 tests/_css_prune_v77.py [--dry]
"""
import re
import sys

ROOT = "/workspace/work/ttokttok-v77"
TPL = ROOT + "/src/app.template.html"
DRY = "--dry" in sys.argv

DEAD = re.compile(r"\.(?:hero62|hero62-img|hero64|hero64-img|side-card|side-label|side-list|sc-title|gate-cta2)(?![\w-])")
DEAD_PAIR = re.compile(r"\.hero64-cap\s+\.gate64-tip(?![\w-])")


def is_dead(sel):
    return bool(DEAD.search(sel) or DEAD_PAIR.search(sel))


def split_top(sel):
    """쉼표로 나누되 괄호·대괄호 안은 나누지 않는다."""
    out, cur, depth = [], "", 0
    for ch in sel:
        if ch in "([":
            depth += 1
        elif ch in ")]":
            depth -= 1
        if ch == "," and depth == 0:
            out.append(cur)
            cur = ""
        else:
            cur += ch
    out.append(cur)
    return out


def main():
    src = open(TPL, encoding="utf-8").read()
    a = src.index("<style>") + len("<style>")
    b = src.index("</style>", a)
    css = src[a:b]

    removed_rules, trimmed, edits = [], [], []
    i, n, seg, depth = 0, len(css), 0, 0
    media_start = {}
    while i < n:
        c = css[i]
        if c == "/" and css.startswith("/*", i):
            i = css.index("*/", i) + 2
            seg = i
            continue
        if c == "{":
            sel = css[seg:i]
            clean = re.sub(r"/\*[\s\S]*?\*/", "", sel).strip()
            if clean.startswith("@media"):
                depth += 1
                media_start[depth] = seg
                i += 1
                seg = i
                continue
            if clean.startswith("@"):
                i += 1
                seg = i
                continue
            k, d = i, 0
            while k < n:
                if css[k] == "{":
                    d += 1
                elif css[k] == "}":
                    d -= 1
                    if not d:
                        break
                k += 1
            body = css[i:k + 1]
            if clean:
                parts = split_top(clean)
                keep = [p for p in parts if not is_dead(p)]
                if len(keep) != len(parts):
                    if not keep:
                        # 규칙을 지우되 바로 앞의 주석은 남긴다(절 머리글·계약 설명이 사라지면 안 된다)
                        lead = sel
                        cm = list(re.finditer(r"/\*[\s\S]*?\*/", lead))
                        keep_comments = "".join(m.group(0) for m in cm)
                        if keep_comments:
                            keep_comments = keep_comments + "\n"
                        removed_rules.append((clean, len(sel) + len(body)))
                        edits.append((seg, k + 1, keep_comments))
                    else:
                        newsel = ",".join(p.strip() for p in keep)
                        # 원래 앞 공백(들여쓰기) 유지
                        lead = sel[:len(sel) - len(sel.lstrip())]
                        tail = sel[len(sel.rstrip()):] if sel.strip() else ""
                        trimmed.append((clean, newsel))
                        edits.append((seg, i, lead + newsel + tail))
            i = k + 1
            seg = i
            continue
        if c == "}":
            if depth > 0:
                depth -= 1
                if depth == 0:
                    ms = media_start.pop(1, None)
            i += 1
            seg = i
            continue
        i += 1

    # 빈 @media 블록 정리(남은 규칙이 공백/주석뿐)
    def empty_media_blocks(text):
        out, removed = text, 0
        for _ in range(6):
            m = re.search(r"@media[^{]*\{(\s|/\*[\s\S]*?\*/)*\}", out)
            if not m:
                break
            # 블록 안의 주석은 살린다(절 머리글·계약 설명)
            keep = "".join(c.group(0) for c in re.finditer(r"/\*[\s\S]*?\*/", m.group(0)))
            if keep:
                keep = keep + "\n"
            out = out[:m.start()] + keep + out[m.end():]
            removed += 1
        return out, removed

    for (s0, e0, rep) in sorted(edits, key=lambda x: -x[0]):
        css = css[:s0] + rep + css[e0:]
    css, empt = empty_media_blocks(css)
    new_src = src[:a] + css + src[b:]

    print("규칙 통째 삭제 %d · 목록에서 조각만 삭제 %d · 빈 @media %d · CSS %d → %d자 (-%d)"
          % (len(removed_rules), len(trimmed), empt, len(src[a:b]), len(css), len(src[a:b]) - len(css)))
    for s, size in removed_rules:
        print("  -", " ".join(s.split())[:110])
    for s, keep in trimmed:
        print("  ~", " ".join(s.split())[:70], "→", " ".join(keep.split())[:70])
    if not DRY:
        open(TPL, "w", encoding="utf-8").write(new_src)
        print("written", TPL)


if __name__ == "__main__":
    main()
