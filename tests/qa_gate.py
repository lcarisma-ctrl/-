#!/usr/bin/env python3
"""똑똑쌤 배포 전 QA 게이트 — v232 (환자 앱 v3 본체 + 선생님·관리자 앱 ops.html)

v159에서 환자 앱이 v3 틀(src/v3 → index.html)로 바뀌었다. v158까지의 레거시 스위트
(app.v32~v158.test.js · e2e_chromium.py · qa_v24.py · contrast_v45.py · print_*)는
v158 앱의 문구·마커·크기 예산을 기준으로 쓰여 v186 산출물과 맞지 않으므로 CI 게이트에서 뺐다.
(레거시 스크립트·스위트 파일은 기록용으로 저장소에 그대로 둔다.)

v230 CI 게이트 단계:
  build     build.py(index.html·ops.html) + build_demo.py(demo.html) → 산출물·템플릿 버전 표기 일치
  jsdom     app.v230.test.js — 버전 마커 · 크기 예산(실측+10%) · 정책 문자열 · 옛 문구 회귀 0 · v3 jsdom 부팅/정책 시트/FAQ + v194~v229 회귀 + v230(홈 신뢰 칩 1줄 정렬·S0 배너 제거→안내 시트·글자 크기 md 고정·마이 설정 메뉴 제거)
  verify    v3_verify_v230.py — Playwright(Chromium): v229 전체 회귀 + v230 실측(신뢰 칩 1줄 가운데 정렬 360~430 · S0 안내 시트 · 마이 글자 크기 메뉴 제거 · 저장 sm/lg 무시 md 고정) + AA ≥4.5 + 콘솔 오류 0

실행:
  python3 tests/qa_gate.py                  # build → jsdom → verify 전부
  python3 tests/qa_gate.py --only build     # 빌드만
  python3 tests/qa_gate.py --only jsdom     # jsdom(v230)만
  python3 tests/qa_gate.py --only verify    # 브라우저 검증만
  python3 tests/qa_gate.py --list           # 단계 목록
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

EXPECTED_VERSION = "v250"
JSDOM_SUITES = ["app.v250.test.js"]
VERIFY_SCRIPT = "v3_verify_v250.py"
FLOW_VERIFY_SCRIPT = "v3_verify_v250_flows.py"
EXTRA_VERIFY_SCRIPTS = ["v3_verify_v250_pay.py", "v3_verify_v250_p0.py", "v3_verify_v250_new.py", "v3_verify_v250_audit17.py", "v3_verify_v250_p0five.py", "v3_verify_v250_fix.py"]

steps_order = ["build", "jsdom", "verify"]


def node_bin():
    env = os.environ.get("NODE_BIN")
    if env and os.path.exists(env):
        return env
    found = shutil.which("node")
    if found:
        return found
    for base in ("/workspace/.tools", os.path.expanduser("~/.tools")):
        if not os.path.isdir(base):
            continue
        for name in sorted(os.listdir(base), reverse=True):
            cand = os.path.join(base, name, "bin", "node")
            if os.path.exists(cand):
                return cand
    return None


def run(cmd, env=None, cwd=None, label=""):
    e = dict(os.environ)
    if env:
        e.update(env)
    t = time.time()
    print("\n▶ " + (label or " ".join(cmd)), flush=True)
    p = subprocess.run(cmd, cwd=cwd or ROOT, env=e)
    took = time.time() - t
    print("  → exit %d (%.0fs)" % (p.returncode, took), flush=True)
    return p.returncode


def _version_of(html):
    m = re.search(r'<meta name="app-version" content="(v\d+)">', html)
    return m.group(1) if m else None


def step_build():
    """v198: build.py → index.html(v3 환자 앱)·ops.html(v158 원본 트리) + build_demo.py → demo.html.
    세 산출물의 app-version이 템플릿과 같고 현재 버전(v214)인지 확인한다."""
    code = run([sys.executable, "build.py"], label="build.py")
    if code:
        return code
    code = run([sys.executable, "build_demo.py"], label="build_demo.py")
    if code:
        return code
    pairs = [("index.html", os.path.join("src", "v3", "index.template.html")),
             ("ops.html", os.path.join("src", "app.template.html")),
             ("demo.html", os.path.join("src", "app.template.html"))]
    for out_name, tpl_rel in pairs:
        html = open(os.path.join(ROOT, out_name), encoding="utf-8").read()
        m = _version_of(html)
        tpl = open(os.path.join(ROOT, tpl_rel), encoding="utf-8").read()
        mt = _version_of(tpl)
        if not m or not mt or m != mt or m != EXPECTED_VERSION:
            print("  ✗ 버전 표기가 다릅니다:", out_name, m, tpl_rel, mt, "기대:", EXPECTED_VERSION)
            return 1
        print("  ✓ " + out_name + " app-version " + m + " · " + str(len(html.encode("utf-8"))) + " bytes")
    return 0


def step_jsdom():
    """jsdom — v198 기준 스위트(app.v199.test.js)를 실행한다. 실패하면 출력을 그대로 보여 준다."""
    node = node_bin()
    if not node:
        print("  ✗ node 실행 파일을 찾지 못했습니다 (NODE_BIN 환경변수로 지정)")
        return 1
    print("  node: " + node, flush=True)
    bad = 0
    for suite in JSDOM_SUITES:
        p = subprocess.run([node, "--max-old-space-size=3400", suite], cwd=HERE,
                           env=dict(os.environ), capture_output=True, text=True)
        out = (p.stdout or "") + (p.stderr or "")
        print("\n▶ jsdom %s → exit %d" % (suite, p.returncode), flush=True)
        tail = [ln for ln in out.strip().splitlines() if ln.strip()][-2:]
        for ln in tail:
            print("    " + ln, flush=True)
        if p.returncode:
            print(out.strip(), flush=True)
            bad |= 1
    return 1 if bad else 0


def step_verify():
    """브라우저 검증 — v3_verify_v235.py(v234 회귀) + v3_verify_v235_flows.py(5단계 전수 기능 테스트). Playwright Chromium, 로컬 HTTP 서버·API 응답은 mock."""
    bad = 0
    for vs in (VERIFY_SCRIPT, FLOW_VERIFY_SCRIPT) + tuple(EXTRA_VERIFY_SCRIPTS):
        if run([sys.executable, vs], cwd=HERE, label=vs):
            bad |= 1
    return 1 if bad else 0


STEPS = {"build": step_build, "jsdom": step_jsdom, "verify": step_verify}


def main():
    ap = argparse.ArgumentParser(description="똑똑쌤 배포 전 QA 게이트 (v230)")
    ap.add_argument("--only", default="", help="이 단계만 (쉼표 구분): " + ",".join(steps_order))
    ap.add_argument("--skip", default="", help="이 단계는 건너뛴다: " + ",".join(steps_order))
    ap.add_argument("--list", action="store_true", help="단계 목록 출력")
    a = ap.parse_args()
    if a.list:
        for s in steps_order:
            print(s, "—", (STEPS[s].__doc__ or "").strip() or s)
        return 0
    only = [x for x in a.only.split(",") if x]
    skip = [x for x in a.skip.split(",") if x]
    plan = [s for s in steps_order if (not only or s in only) and s not in skip]
    if not plan:
        print("실행할 단계가 없습니다.")
        return 2
    print("QA GATE (" + EXPECTED_VERSION + ") — " + " → ".join(plan))
    results = []
    t0 = time.time()
    for s in plan:
        code = STEPS[s]()
        results.append((s, code))
        if code:
            print("\n✗ %s 단계에서 실패 — 뒤 단계는 건너뜁니다." % s, flush=True)
            break
    print("\n===== QA GATE 요약 (%.1f분) =====" % ((time.time() - t0) / 60.0))
    for s, code in results:
        print("  %-9s %s" % (s, "OK" if code == 0 else "FAILED"))
    failed = [s for s, code in results if code]
    if failed or len(results) != len(plan):
        print("결과: 실패 (" + ", ".join(failed or ["중단"]) + ")")
        return 1
    print("결과: 전 단계 통과")
    return 0


if __name__ == "__main__":
    sys.exit(main())
