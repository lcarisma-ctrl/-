#!/usr/bin/env python3
"""v113 · CSS 여유 확보 — 동작·화면 변화 없이 지울 수 있는 것만 지운다.

지우는 것(모두 '아무도 읽지 않는' 것만)
  1) 미참조 사용자 변수 선언 — `--x:` 선언이 CSS `var(--x)`·JS 문자열 어디에도 없다
  2) 미사용 @keyframes — animation/animation-name 어디에도 이름이 없다
  3) 글자까지 같은 중복 규칙(뒤 규칙이 이김) — 앞 규칙
  4) 마크업·스크립트에 흔적조차 없는 클래스만 가진 규칙(+브라우저 확인 목록)
  5) 한 규칙 안에서 같은 속성이 뒤에 다시 나와 덮이는 앞 선언 — 단, 앞 값이 대체(fallback)일 수 있는
     var()·-webkit-·gradient·calc·url()·@supports 대체는 건드리지 않는다

실행: python3 tests/_css_prune_v113.py [--apply]
결과: tests/_logs/css_prune_v113.json (지운 것 목록) · 지운 뒤 CSS 길이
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
    """css → [{start, end, cond, sel, body}] (탑레벨·@media 내부 모두)"""
    rules = []
    i, n = 0, len(css)
    seg = 0
    while i < n:
        if css.startswith("/*", i):
            i = css.index("*/", i) + 2
            continue
        c = css[i]
        if c == "@" and re.match(r"@(media|supports|keyframes|-webkit-keyframes|font-face|layer|container)", css[i:i + 26]):
            j = i
            while j < n and css[j] not in "{;":
                j += 1
            if j < n and css[j] == ";":
                i = j + 1
                seg = i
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
                for r in split_rules(css[j + 1:k]):
                    r["start"] += j + 1
                    r["end"] += j + 1
                    r["cond"] = prelude + (" && " + r["cond"] if r["cond"] else "")
                    rules.append(r)
            else:
                rules.append({"start": i, "end": k + 1, "cond": "", "sel": prelude, "body": None})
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
            rules.append({"start": seg, "end": k + 1, "cond": "", "sel": sel, "body": css[i + 1:k]})
            i = k + 1
            seg = i
            continue
        i += 1
    return rules


def norm(s):
    return re.sub(r"\s+", " ", s).strip()


FALLBACK_TOKENS = ("var(", "-webkit-", "-moz-", "gradient(", "calc(", "url(", "env(", "clamp(", "min(", "max(")


def main():
    apply = "--apply" in sys.argv
    # 카테고리 선택(진단용) — 기본은 전부
    only = os.environ.get("PRUNE_ONLY", "")
    text = open(TPL, encoding="utf-8").read()
    a, b = style_span(text)
    css = text[a:b]
    whole = text  # 참조 확인은 템플릿 전체(마크업·스크립트 포함)에서
    # 검증 스위트가 '글자 그대로' 검사하는 토큰·선택자는 지우지 않는다
    # (예: app.v35 AH18 --shadow-hero · app.v48 B14 body .teacher.is-selected{…}).
    testtext = ""
    tdir = os.path.join(ROOT, "tests")
    for fn in sorted(os.listdir(tdir)):
        if fn.endswith((".js", ".py")):
            try:
                testtext += open(os.path.join(tdir, fn), encoding="utf-8", errors="ignore").read()
            except Exception:
                pass

    cuts = []      # (start, end, 이유)

    def on(cat):
        return (not only) or (cat in only.split(","))

    # ── 1) 미참조 사용자 변수 ────────────────────────────────────────────
    var_decls = []
    for m in re.finditer(r"(?<![\w-])(--[A-Za-z0-9_-]+)\s*:\s*([^;}]*)", css):
        var_decls.append((m.start(1), m.end(), m.group(1)))
    removed_vars = []
    for s, e, name in (var_decls if on("1") else []):
        pat = re.compile(r"var\(\s*" + re.escape(name) + r"\s*[,)]")
        refs = len(pat.findall(whole))
        js = (whole.count("'" + name + "'") + whole.count('"' + name + '"'))
        if refs == 0 and js == 0 and name not in testtext:
            cuts.append((s, e, "미참조 변수 " + name))
            removed_vars.append(name)

    # ── 2) 미사용 @keyframes ─────────────────────────────────────────────
    kf_names = re.findall(r"@(?:-webkit-)?keyframes\s+([A-Za-z0-9_-]+)", css)
    anim_used = set()
    for m in re.finditer(r"animation(?:-name)?\s*:\s*([^;}]+)", css):
        for tok in re.split(r"[,\s]+", m.group(1)):
            anim_used.add(tok.strip())
    removed_kf = []
    for r in (split_rules(css) if on("2") else []):
        m = re.match(r"@(?:-webkit-)?keyframes\s+([A-Za-z0-9_-]+)$", r["sel"])
        if m and m.group(1) not in anim_used:
            cuts.append((r["start"], r["end"], "미사용 keyframes " + m.group(1)))
            removed_kf.append(m.group(1))

    # ── 3) 같은 조건·같은 선택자의 중복 규칙 중 '뒤에 남는 규칙'이 덮는 앞 규칙 ────────
    #  같은 선택자이므로 걸리는 요소가 같고, 캐스케이드에서 값은 '마지막 선언'이 정한다.
    #  앞 규칙의 모든 선언이 뒤에 (지워지지 않고) 남는 규칙들에 같은 값으로 다시 있으면
    #  앞을 지워도 계산값이 그대로다. 뒤에서 앞으로 훑어, 지우기로 한 규칙은 '뒤에 남는 규칙'
    #  으로 세지 않는다 — 그래야 한 규칙을 두 번(중복+덮임) 지워 통째로 사라지는 일이 없다.
    groups = {}
    for r in split_rules(css):
        if r["body"] is None or not r["sel"] or r["sel"].startswith("@"):
            continue
        groups.setdefault((norm(r["cond"]), norm(r["sel"])), []).append(r)

    def decls_of(body):
        out = {}
        for part in body.split(";"):
            if ":" not in part:
                continue
            k, v = part.split(":", 1)
            out[k.strip()] = v.strip()
        return out

    removed_dupes = []
    for key, items in (groups.items() if on("3") else []):
        if len(items) < 2:
            continue
        survivors = []          # 뒤에서부터 남는 규칙들의 선언 합집합(가까운 것이 우선)
        for r in reversed(items):
            dm = decls_of(r["body"])
            if not dm:
                survivors.append((r, {}))
                continue
            covered = True
            for k, v in dm.items():
                hit = None
                for srule, sdecl in survivors:
                    if k in sdecl:
                        hit = sdecl[k]
                        break
                if hit is None or hit != v:
                    covered = False
                    break
            if covered:
                if r["sel"] in testtext:
                    survivors.append((r, dm))
                    continue
                cuts.append((r["start"], r["end"], "뒤 규칙에 덮인 규칙 " + key[1][:60]))
                removed_dupes.append(key[1][:60])
            else:
                survivors.append((r, dm))
        # survivors 원소는 (규칙, 선언) 또는 규칙 — 위 루프에서 첫 원소 형태를 통일한다
    # ── 4) 마크업·스크립트에 없는 클래스만 가진 규칙 ──────────────────────
    #      → 브라우저 전수 확인(0건)을 통과한 선택자 목록이 있을 때만 지운다.
    #      (클래스 이름이 't90-' + k 처럼 조각으로 조립되면 글자 검색으로는 살아 있는 규칙을
    #       죽었다고 잘못 판정한다 — v113에서 실제로 그렇게 색이 바뀌었다.)
    allow_path = os.path.join(ROOT, "tests", "_logs", "css_dead_verified_v113.json")
    allow = set(json.load(open(allow_path))) if os.path.exists(allow_path) else set()
    rest = text[:a] + text[b:]
    used_tokens = set(re.findall(r"[A-Za-z0-9_-]+", rest))
    PROTECT = ("is-", "can-", "has-", "js-", "on", "off", "no-", "v7")
    dead_tok = set()
    for t in re.findall(r"\.([A-Za-z_][A-Za-z0-9_-]*)", css):
        if t not in used_tokens and not t.startswith(PROTECT):
            dead_tok.add(t)
    removed_dead = []
    for r in (split_rules(css) if on("4") else []):
        if r["body"] is None or not r["sel"] or r["sel"].startswith("@"):
            continue
        parts = [p.strip() for p in r["sel"].split(",") if p.strip()]
        if not parts:
            continue
        okall = True
        for p in parts:
            ts = re.findall(r"[.#]([A-Za-z_][A-Za-z0-9_-]*)", p)
            if not ts or not any(t in dead_tok for t in ts) or any(t.startswith(PROTECT) for t in ts):
                okall = False
                break
        if okall and norm(r["sel"]) in allow and r["sel"] not in testtext:
            cuts.append((r["start"], r["end"], "죽은 클래스 규칙 " + norm(r["sel"])[:60]))
            removed_dead.append(norm(r["sel"])[:60])

    # ── 5) 한 규칙 안에서 뒤에 덮이는 앞 선언 ────────────────────────────
    #  속성 이름은 반드시 '선언 경계'에서 읽는다 — 정규식으로 아무 데서나 찾으면
    #  `--sp-2h:10px`의 꼬리 'h:10px'을 속성 h로 잘못 읽어 진짜 변수를 지운다(v113에서 실제로 났던 사고).
    PROP_RE = re.compile(r"^-{0,2}[A-Za-z][A-Za-z0-9-]*$")
    removed_decls = []
    for r in (split_rules(css) if on("5") else []):
        if r["body"] is None or "{" in r["body"]:
            continue
        base = css.index("{", r["start"], r["end"]) + 1
        seen_props = {}
        off = 0
        for seg in r["body"].split(";"):
            seg_len = len(seg)
            if ":" in seg:
                k, v = seg.split(":", 1)
                prop, val = k.strip(), v.strip()
                if PROP_RE.match(prop):
                    if prop in seen_props:
                        prev = seen_props[prop]
                        # 값이 '같은' 앞 선언만 지운다 — 값이 다르면 뒤 값이 이기지만, 앞 선언의 글자는
                        # 디자인 토큰 계약(jsdom F1·F4가 CSS 글자를 검사)에 남아 있어야 한다.
                        if prev[1] == val and not any(t in prev[1] for t in FALLBACK_TOKENS):
                            start = base + prev[0]
                            end = base + prev[0] + prev[2] + 1   # 세미콜론까지
                            cuts.append((start, end, "덮인 선언 %s:%s (%s)" % (prop, prev[1][:24], norm(r["sel"])[:40])))
                            removed_decls.append((prop, prev[1][:24], norm(r["sel"])[:40]))
                    seen_props[prop] = (off, val, seg_len)
            off += seg_len + 1

    # 겹치는 구간 정리 — 시작 순으로 정렬한 뒤, 앞 구간에 완전히 들어가는 것은 버리고
    # 걸치는 것은 합친다(지우는 구간이 겹쳐도 결과가 한 번만 빠지게).
    cuts.sort(key=lambda x: (x[0], -x[1]))
    merged = []
    for s, e, why in cuts:
        if merged and s >= merged[-1][0] and e <= merged[-1][1]:
            continue
        if merged and s < merged[-1][1]:
            ps, pe, pw = merged[-1]
            merged[-1] = (ps, max(pe, e), pw)
            continue
        merged.append((s, e, why))

    out = []
    pos = 0
    for s, e, why in merged:
        if s < pos:
            continue
        out.append(css[pos:s])
        pos = e
    out.append(css[pos:])
    new_css = "".join(out)
    saved = len(css) - len(new_css)
    print("CSS %d → %d자 (지움 %d자, %d곳)" % (len(css), len(new_css), saved, len(merged)))
    print("  변수 %d · keyframes %d · 중복규칙 %d · 죽은규칙 %d · 덮인선언 %d"
          % (len(removed_vars), len(removed_kf), len(removed_dupes), len(removed_dead), len(removed_decls)))
    json.dump({"saved": saved, "cuts": len(merged), "vars": removed_vars, "kf": removed_kf,
               "dupes": removed_dupes, "dead": removed_dead, "decls": removed_decls,
               "removed": [[s, e, w] for s, e, w in merged]},
              open(os.path.join(ROOT, "tests", "_logs", "css_prune_v113.json"), "w"), ensure_ascii=False, indent=1)
    if apply:
        open(TPL, "w", encoding="utf-8").write(text[:a] + new_css + text[b:])
        print("APPLIED")
    return saved


if __name__ == "__main__":
    main()
