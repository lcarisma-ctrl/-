#!/usr/bin/env python3
"""똑똑쌤 빌드 스크립트 (v257 · v3 틀 본체 + v3 운영 콘솔).

산출물:
  · index.html  — 환자 앱 (뮤즈 v3 틀: src/v3/ 의 CSS·JS 모듈을 단일 파일로 번들, GitHub Pages 호환)
  · ops.html    — 운영 콘솔 v257 (v3 디자인 시스템 · src/v3/ops/ · 390px 모바일 전용 5탭 + 관리자 OTP 게이트)
                  구 v158 src/app.template.html (3.5MB) 의존은 제거 — legacy/ops-v158.template.html 에 보존
  · demo.html   — build_demo.py 가 ops.html 에 시연 가드(외부 전송 차단 · 예시 데이터)를 주입해 만든다

외부 CDN·번들러 없음. 글꼴·이미지는 assets/ 정적 파일로 참조한다.
"""
import base64
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent
V3 = ROOT / "src" / "v3"
JS = V3 / "js"

MODULES = [
    "js/icons.js",
    "js/data.js",
    "js/core/api.js",
    "js/core/auth.js",
    "js/core/store.js",
    "js/core/pay.js",
    "js/core/live.js",
    "js/core/gate.js",
    "js/core/ui238.js",
    "js/sheets.js",
    "js/screens/home.js",
    "js/screens/find.js",
    "js/screens/detail.js",
    "js/screens/booking.js",
    "js/screens/done.js",
    "js/screens/consult.js",
    "js/screens/records.js",
    "js/screens/my.js",
    "js/screens/settings.js",
    "js/screens/chat.js",
    "js/screens/apply.js",
    "js/app.js",
]
CSS_FILES = ["styles/tokens.css", "styles/components.css", "styles/screens.css", "styles/gate.css", "styles/motion.css", "styles/v218.css", "styles/v219.css", "styles/v220.css", "styles/v221.css", "styles/v223.css", "styles/v224.css", "styles/v225.css", "styles/v226.css", "styles/v227.css", "styles/v228.css", "styles/v229.css", "styles/v230.css", "styles/v231.css", "styles/v232.css", "styles/v233.css", "styles/v234.css", "styles/v238.css", "styles/v239.css", "styles/v240.css", "styles/v241.css", "styles/v243.css", "styles/v244.css", "styles/v246.css", "styles/v247.css", "styles/v248.css", "styles/v249.css", "styles/v250.css", "styles/v251.css", "styles/v254.css", "styles/v255.css", "styles/v256.css", "styles/v257.css"]

IMPORT_RE = re.compile(r"^\s*import\s+([\s\S]*?)\s+from\s+['\"]([^'\"]+)['\"];?\s*$", re.M)
EXPORT_DECL_RE = re.compile(r"^export\s+(async\s+function|function|const|let|var|class)\s+([A-Za-z0-9_$]+)", re.M)
EXPORT_LIST_RE = re.compile(r"^export\s*\{([^}]*)\}\s*;?\s*$", re.M)


def mod_name(from_path: str, spec: str) -> str:
    """import 경로 → 모듈 이름 (src/v3/js 기준 상대 경로, .js 제외)."""
    inner = from_path[3:] if from_path.startswith("js/") else from_path
    rel_dir = str(pathlib.PurePosixPath(inner).parent)
    if rel_dir == ".":
        rel_dir = ""
    parts = [x for x in rel_dir.split("/") if x]
    for seg in spec.split("/"):
        if seg in ("", "."):
            continue
        if seg == "..":
            if parts:
                parts.pop()
        else:
            parts.append(seg)
    target = "/".join(parts)
    if target.endswith(".js"):
        target = target[:-3]
    return target


def transform_module(rel_path: str) -> str:
    src = (JS / rel_path.replace("js/", "", 1)).read_text(encoding="utf-8")
    name = rel_path[3:-3] if rel_path.startswith("js/") else rel_path[:-3]

    # imports → __imp
    def repl_import(m):
        clause = m.group(1).strip()
        spec = m.group(2)
        dep = mod_name(rel_path, spec)
        if clause.startswith("*"):
            alias = clause.split("as")[1].strip()
            return f"const {alias} = __imp('{dep}');"
        if clause.startswith("{"):
            inner = clause.strip("{}").strip()
            items = []
            for part in inner.split(","):
                part = part.strip()
                if not part:
                    continue
                if " as " in part:
                    a, b = [x.strip() for x in part.split(" as ")]
                    items.append(f"{a}: {b}")
                else:
                    items.append(part)
            return f"const {{ {', '.join(items)} }} = __imp('{dep}');"
        # default import (사용 안 함)
        return f"const {clause} = __imp('{dep}');"

    out = IMPORT_RE.sub(repl_import, src)

    exports = []
    out = EXPORT_DECL_RE.sub(lambda m: (exports.append(m.group(2)), f"{m.group(1)} {m.group(2)}")[1], out)

    def repl_list(m):
        for part in m.group(1).split(","):
            p = part.strip()
            if p:
                exports.append(p.split(" as ")[-1].strip())
        return ""
    out = EXPORT_LIST_RE.sub(repl_list, out)

    if re.search(r"\bexport\s", out):
        raise SystemExit(f"[build_v3] 남아 있는 export 구문: {rel_path}")
    if re.search(r"^\s*import\s", out, re.M):
        raise SystemExit(f"[build_v3] 남아 있는 import 구문: {rel_path}")

    ret = ", ".join(dict.fromkeys(exports))
    return (
        f"__def('{name}', (function() {{\n{out}\nreturn {{ {ret} }};\n}})());\n"
    )


def bundle_js() -> str:
    parts = ["(function () {", "var __cache = {};", "function __def(n, o) { __cache[n] = o; }",
             "function __imp(n) { if (!(n in __cache)) throw new Error('module not loaded: ' + n); return __cache[n]; }"]
    for rel in MODULES:
        parts.append(transform_module(rel))
    parts.append("})();")
    js = "\n".join(parts)
    return js.replace("</script", "<\\/script")


def bundle_css() -> str:
    chunks = []
    for rel in CSS_FILES:
        css = (V3 / rel).read_text(encoding="utf-8")
        css = css.replace("../assets/", "assets/")
        chunks.append(css)
    return "\n".join(chunks).replace("</style", "<\\/style")


def build_index() -> str:
    tpl = (V3 / "index.template.html").read_text(encoding="utf-8")
    out = tpl.replace("/*__V3_CSS__*/", bundle_css()).replace("/*__V3_JS__*/", bundle_js())
    if "__V3_" in out:
        raise SystemExit("[build_v3] 템플릿 자리표시자가 남았습니다.")
    (ROOT / "index.html").write_text(out, encoding="utf-8")
    print("built index.html (v3 본체):", len(out), "chars")
    return out


OPS_DIR = V3 / "ops"
# v253 — 운영 콘솔 v3 모듈 (플레인 스크립트 · window.OPS 네임스페이스 · 순서 중요)
OPS_JS_FILES = [
    "js/ops-core.js",
    "js/ops-gate.js",
    "js/ops-today.js",
    "js/ops-assign.js",
    "js/ops-consult.js",
    "js/ops-pay.js",
    "js/ops-more.js",
    "js/ops-teacher.js",
    "js/ops-teacher-sheets.js",
    "js/ops-app.js",
]
# v253 — v3 토큰·공통 컴포넌트 재사용 + 운영 전용 ops.css
OPS_CSS_FILES = ["styles/tokens.css", "styles/components.css", "ops/ops.css"]


def bundle_ops_css() -> str:
    chunks = []
    for rel in OPS_CSS_FILES:
        css = (V3 / rel).read_text(encoding="utf-8")
        css = css.replace("../assets/", "assets/")
        chunks.append(css)
    return "\n".join(chunks).replace("</style", "<\\/style")


def bundle_ops_js() -> str:
    parts = []
    for rel in OPS_JS_FILES:
        js = (OPS_DIR / rel).read_text(encoding="utf-8")
        parts.append(js)
    js = "\n;\n".join(parts)
    return js.replace("</script", "<\\/script")


def build_ops() -> str:
    """v253 — 운영 콘솔(ops.html) v3 전면 재구축. 구 v158 템플릿·구 v234 레이어 주입 없음."""
    tpl = (OPS_DIR / "ops.template.html").read_text(encoding="utf-8")
    out = tpl.replace("/*__V3_CSS__*/", bundle_ops_css()).replace("/*__OPS_JS__*/", bundle_ops_js())
    if "__V3_CSS__" in out or "__OPS_JS__" in out:
        raise SystemExit("[build_v3] ops 템플릿 자리표시자가 남았습니다.")
    (ROOT / "ops.html").write_text(out, encoding="utf-8")
    print("built ops.html (v257 v3 운영 콘솔 + 선생님 페이지 · 5탭 + OTP 게이트):", len(out), "chars")
    return out


def build_all():
    build_index()
    build_ops()


if __name__ == "__main__":
    build_all()
