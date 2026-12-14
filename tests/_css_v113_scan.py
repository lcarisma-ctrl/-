#!/usr/bin/env python3
"""v113 · CSS 여유 확보 후보 계량 — 죽은 @keyframes · 벤더 접두 · 중복 토큰 · 셀렉터 미매치."""
import os, re, sys, json
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TPL = os.path.join(ROOT, "src", "app.template.html")
text = open(TPL, encoding="utf-8").read()
a = text.index("<style>") + len("<style>")
b = text.index("</style>", a)
css = text[a:b]
rest = text[:a] + text[b:]

print("CSS %d자" % len(css))

# 1) @keyframes 정의 vs 사용
kf = re.findall(r"@(?:-webkit-)?keyframes\s+([A-Za-z0-9_-]+)\s*\{", css)
used = set()
for m in re.finditer(r"animation(?:-name)?\s*:\s*([^;}]+)", css):
    for tok in re.split(r"[,\s]+", m.group(1)):
        used.add(tok.strip())
for m in re.finditer(r"animation-name\s*:\s*([^;}]+)", css):
    pass
unused_kf = [k for k in set(kf) if k not in used]
print("\n@keyframes 정의 %d개, 이름 %d개, 미사용 후보 %s" % (len(kf), len(set(kf)), unused_kf))

# 2) 벤더 접두 선언
pref = re.findall(r"-(?:webkit|moz|ms|o)-([a-z-]+)\s*:", css)
from collections import Counter
print("\n벤더 접두 선언:", Counter(pref).most_common(20))

# 3) :root 변수 선언 vs 사용
vars_decl = re.findall(r"(--[A-Za-z0-9_-]+)\s*:\s*[^;}]+", css)
cnt = Counter(vars_decl)
unused_vars = []
for v in set(vars_decl):
    n = css.count("var(" + v) + rest.count("var(" + v)
    # JS에서 직접 읽는 경우(getPropertyValue / setProperty)도 있음
    jsr = rest.count("'" + v + "'") + rest.count('"' + v + '"')
    if n == 0 and jsr == 0:
        unused_vars.append((v, cnt[v]))
print("\n:root 변수 %d개 선언, 미참조 %d개" % (len(set(vars_decl)), len(unused_vars)))
print(unused_vars[:40])

# 4) 규칙별 셀렉터 목록 (탑레벨·@media 내부)
def split_rules(css):
    rules = []
    i, n = 0, len(css)
    cond = []
    seg = 0
    while i < n:
        if css.startswith("/*", i):
            i = css.index("*/", i) + 2
            continue
        c = css[i]
        if c == "@" and re.match(r"@(media|supports|keyframes|-webkit-keyframes|font-face|layer|container)", css[i:i+24]):
            j = i
            while j < n and css[j] not in "{;":
                j += 1
            if j < n and css[j] == ";":
                i = j + 1
                continue
            prelude = css[i:j].strip()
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
            if prelude.startswith("@media") or prelude.startswith("@supports"):
                sub = split_rules(css[j+1:k])
                for r in sub:
                    r["start"] += j + 1
                    r["end"] += j + 1
                    r["cond"] = prelude + (" && " + r["cond"] if r["cond"] else "")
                    rules.append(r)
            i = k + 1
            seg = i
            continue
        if c == "{":
            sel = css[seg:i].strip()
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
            rules.append({"start": seg, "end": k+1, "cond": "", "sel": sel, "body": css[i+1:k]})
            i = k + 1
            seg = i
            continue
        i += 1
    return rules

rules = split_rules(css)
print("\n규칙 %d개" % len(rules))

# 5) 셀렉터의 '뼈대' 토큰 — 클래스/아이디/속성/태그가 마크업·스크립트 어디에도 없는 것
used_tokens = set(re.findall(r"[A-Za-z0-9_-]+", rest))
PROTECT = ("is-", "can-", "has-", "js-", "on", "off", "no-", "s88", "a104", "v7", "v1")

def tokens(sel):
    return re.findall(r"[.#]([A-Za-z_][A-Za-z0-9_-]*)", sel)

dead_tok = set()
for t in re.findall(r"\.([A-Za-z_][A-Za-z0-9_-]*)", css):
    if t not in used_tokens and not t.startswith(PROTECT):
        dead_tok.add(t)
print("마크업·스크립트에 없는 클래스 토큰 %d개" % len(dead_tok))

cand = []
for r in rules:
    if not r["sel"] or r["sel"].startswith("@"):
        continue
    parts = [p.strip() for p in r["sel"].split(",") if p.strip()]
    if not parts:
        continue
    okall = True
    for p in parts:
        ts = tokens(p)
        if not ts or not any(t in dead_tok for t in ts) or any(t.startswith(PROTECT) for t in ts):
            okall = False
            break
    if okall:
        cand.append((r["start"], r["end"], r["sel"], r["end"]-r["start"]))
print("죽은 토큰만 가진 규칙 %d개 · %d자" % (len(cand), sum(c[3] for c in cand)))
for c in sorted(cand, key=lambda x: -x[3])[:30]:
    print("  %5d자  %s" % (c[3], c[2][:90]))
json.dump({"dead_tokens": sorted(dead_tok), "cand": [[c[0], c[1], c[2], c[3]] for c in cand]},
          open(os.path.join(ROOT, "tests", "_logs", "css_v113_dead.json"), "w"), ensure_ascii=False, indent=1)
