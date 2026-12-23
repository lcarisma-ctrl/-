#!/usr/bin/env python3
"""똑똑쌤 배포 전 QA 게이트 — 한 번에 돌려 하나라도 실패하면 멈춘다.

v46에서 만든 이유
  v45까지는 대비(WCAG AA) 검사를 손으로 돌려야 했다. 그래서 '라이트 0 / 다크 0'이
  다음 빌드에서도 지켜졌는지 자동으로 확인되는 곳이 없었다. 이 게이트는
    build → jsdom 단위 → Chromium E2E → 전수 QA → 대비(라이트·다크 × 모바일·데스크톱)
  을 정해진 순서로 돌리고, 하나라도 0 failed가 아니면 0이 아닌 코드로 끝난다.

실행:
  cd projects/ttokttok-app && python3 tests/qa_gate.py              # 전부
  python3 tests/qa_gate.py --only contrast                          # 대비만
  python3 tests/qa_gate.py --skip e2e                               # E2E 빼고(빠른 확인)
  python3 tests/qa_gate.py --list                                   # 단계 목록

단계:
  build     템플릿 → index.html (python3 build.py) + 버전 표기 확인
  jsdom     app.test.js(APP_PART=1~4) + app.v32~v118 (node)
  e2e       Chromium E2E 흐름 (E2E_ONLY 묶음)
  qa        qa_v24.py 전수 QA (QA_PART=1~7 — 6은 v46 태블릿 768, 7은 v47 1024·1280 다크)
  contrast  contrast_v45.py 라이트·다크 × 375·768·1024·1280
  print     인쇄 줄 맞춤(print_align_v50) + Chromium PDF 백지 감사(print_pdf_v51)
  format    표기 전수 스캔(format_scan_v51 --gate) — 날짜·시간·금액·전화 규칙 위반 0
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

JSDOM_SUITES = ["app.v32.test.js", "app.v33.test.js", "app.v34.test.js", "app.v35.test.js",
                "app.v36.test.js", "app.v37.test.js", "app.v38.test.js", "app.v39.test.js",
                "app.v40.test.js", "app.v42.test.js", "app.v43.test.js", "app.v44.test.js",
                "app.v45.test.js", "app.v46.test.js", "app.v47.test.js", "app.v48.test.js",
                "app.v49.test.js",
                "app.v50.test.js",
                "app.v51.test.js",
                "app.v52.test.js",
                "app.v53.test.js",
                "app.v54.test.js",
                "app.v55.test.js",
                "app.v56.test.js",
                "app.v57.test.js",
                "app.v58.test.js",
                "app.v59.test.js",
                "app.v60.test.js",
                "app.v61.test.js",
                "app.v65.test.js",
                "app.v66.test.js",
                "app.v67.test.js",
                "app.v68.test.js",
                "app.v69.test.js",
                "app.v70.test.js",
                "app.v71.test.js",
                "app.v72.test.js",
                "app.v73.test.js",
                "app.v74.test.js",
                "app.v75.test.js",
                "app.v76.test.js",
                "app.v77.test.js",
                "app.v78.test.js",
                "app.v79.test.js",
                "app.v80.test.js",
                "app.v81.test.js", "app.v82.test.js", "app.v84.test.js", "app.v85.test.js",
                "app.v86.test.js", "app.v87.test.js", "app.v89.test.js", "app.v90.test.js",
                "app.v91.test.js", "app.v92.test.js", "app.v93.test.js",
                "app.v94.test.js", "app.v95.test.js", "app.v96.test.js", "app.v97.test.js",
                "app.v98.test.js", "app.v104.test.js", "app.v111.test.js", "app.v112.test.js",
                "app.v116.test.js",
                "app.v117.test.js",
                "app.v118.test.js", "app.v120.test.js", "app.v121.test.js", "app.v122.test.js",
                "app.v123.test.js", "app.v124.test.js", "app.v125.test.js",
                "app.v126.test.js",
                "app.v127.test.js",
                "app.v128.test.js",
                "app.v129.test.js", "app.v130.test.js", "app.v131.test.js", "app.v132.test.js",
                "app.v133.test.js",
                "app.v134.test.js", "app.v135.test.js", "app.v136.test.js", "app.v137.test.js", "app.v138.test.js",
                "app.v139.test.js",
                "app.v140.test.js",
                "app.v141.test.js", "app.v142.test.js", "app.v143.test.js", "app.v144.test.js", "app.v145.test.js", "app.v146.test.js", "app.v147.test.js", "app.v148.test.js", "app.v149.test.js", "app.v150.test.js", "app.v151.test.js", "app.v152.test.js", "app.v153.test.js", "app.v154.test.js", "app.v155.test.js", "app.v156.test.js", "app.v157.test.js", "app.v158.test.js"]

E2E_CHUNKS = [
    "base,v17,v18",
    "v19,v20,v21",
    "v22,v23,v24",
    "v25,v26,v27",
    "v28,v29,v31",
    "v32,v33,v34",
    "v35,v36,v37",
    "v38,v39,v40",
    "v42,v43,v45",
    "v46,v47,v48",
    "v49,v50,v51",
    "v52,v53,v54",
    "v55,v56,v57",
    "v58,v59,v60",
    "v65",
    "v66",
    "v67",
    "v68",
    "v72",
    "v73",
    "v74",
    "v75",
    "v76",
    "v77", "v78", "v79",
    "v87",
    "v89",
    "v90",
    "v93",
    "v95",
    "v96",
    "v97",
    "v98",
    "v112",
]

QA_PARTS = ["1", "2", "3", "4", "5", "6", "7", "8"]
# v88 · 나이트(다크) 모드 제거 — 밝은 화면 하나만 검사한다.
CONTRAST = [("light", "375"), ("light", "768"), ("light", "1024"), ("light", "1280")]

steps_order = ["build", "jsdom", "e2e", "qa", "skel", "contrast", "print", "format"]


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


def step_build():
    """v159: index.html = 환자 앱(v3 틀 본체, src/v3) · ops.html = 선생님·관리자 앱(v158 원본 src/app.template.html).
    두 산출물 모두 템플릿과 버전 표기가 같은지 확인한다."""
    code = run([sys.executable, "build.py"], label="build.py")
    if code:
        return code
    pairs = [("index.html", os.path.join("src", "v3", "index.template.html")),
             ("ops.html", os.path.join("src", "app.template.html"))]
    for out_name, tpl_rel in pairs:
        html = open(os.path.join(ROOT, out_name), encoding="utf-8").read()
        m = re.search(r'<meta name="app-version" content="(v\d+)">', html)
        tpl = open(os.path.join(ROOT, tpl_rel), encoding="utf-8").read()
        mt = re.search(r'<meta name="app-version" content="(v\d+)">', tpl)
        if not m or not mt or m.group(1) != mt.group(1):
            print("  ✗ 템플릿과 빌드 결과의 버전 표기가 다릅니다:", out_name, m and m.group(1), mt and mt.group(1))
            return 1
        print("  ✓ " + out_name + " app-version " + m.group(1) + " · " + str(len(html.encode())) + " bytes")
    return 0


def step_jsdom():
    """jsdom 전수 — app.test.js(1~4)는 차례로, 나머지 묶음은 3개씩 나란히.

    v68: 묶음이 33개로 늘어 차례로 돌리면 20분을 넘겨 CI(25분 상한)가 취소됐다.
    작은 묶음들은 서로 독립(같은 파일을 읽기만)이므로 3개씩 병렬로 돌려 시간을 줄인다
    — 검사 항목은 하나도 줄이지 않는다. 실패하면 그 묶음의 출력을 그대로 보여 준다.
    """
    node = node_bin()
    if not node:
        print("  ✗ node 실행 파일을 찾지 못했습니다 (NODE_BIN 환경변수로 지정)")
        return 1
    bad = 0
    # v81: 스위트가 46개로 늘어 25분 상한에 가까워졌다 — app.test 4파트를 2개씩,
    # 스위트를 4개씩 병렬로 돌린다(검사 항목은 그대로, 각 프로세스는 독립).
    from concurrent.futures import ThreadPoolExecutor, as_completed
    def one_part(part):
        p = subprocess.run([node, "--max-old-space-size=3400", "app.test.js"], cwd=HERE,
                           env=dict(os.environ, APP_PART=part), capture_output=True, text=True)
        return part, p.returncode, (p.stdout or "") + (p.stderr or "")
    with ThreadPoolExecutor(max_workers=2) as ex:
        for part, code, out in ex.map(one_part, ("1", "2", "3", "4")):
            print("\n▶ jsdom app.test.js APP_PART=%s → exit %d" % (part, code), flush=True)
            tail = [ln for ln in out.strip().splitlines() if ln.strip()][-2:]
            for ln in tail:
                print("    " + ln, flush=True)
            if code:
                print(out.strip(), flush=True)
                bad |= 1

    def one(suite):
        t = time.time()
        p = subprocess.run([node, "--max-old-space-size=3400", suite], cwd=HERE,
                           env=dict(os.environ), capture_output=True, text=True)
        return suite, p.returncode, time.time() - t, (p.stdout or "") + (p.stderr or "")

    # v83 · 6개 병렬은 메모리 경합으로 각 묶음이 2~4배 느려졌다 — 4개로 되돌린다(검사 항목 그대로).
    with ThreadPoolExecutor(max_workers=4) as ex:
        futs = [ex.submit(one, suite) for suite in JSDOM_SUITES]
        for fut in as_completed(futs):
            suite, code, took, out = fut.result()
            print("\n▶ jsdom %s → exit %d (%.0fs)" % (suite, code, took), flush=True)
            tail = [ln for ln in out.strip().splitlines() if ln.strip()][-2:]
            for ln in tail:
                print("    " + ln, flush=True)
            if code:
                print(out.strip(), flush=True)
                bad |= 1
    return 1 if bad else 0


def step_e2e():
    bad = 0
    for chunk in E2E_CHUNKS:
        bad |= run([sys.executable, "e2e_chromium.py"], {"E2E_ONLY": chunk},
                   cwd=HERE, label="e2e " + chunk)
    return 1 if bad else 0


def step_qa():
    bad = 0
    for part in QA_PARTS:
        bad |= run([sys.executable, "qa_v24.py"], {"QA_PART": part}, cwd=HERE, label="qa_v24 QA_PART=" + part)
    return 1 if bad else 0


def step_skel():
    """v65 · 목록 스켈레톤 높이가 실제 카드와 맞는지(폭 × 글자 크기 × 테마) — 밀림 6px 이내."""
    return run([sys.executable, "skel_fit_v65.py"], cwd=HERE, label="skel_fit_v65")


def step_contrast():
    bad = 0
    for theme, viewport in CONTRAST:
        bad |= run([sys.executable, "contrast_v45.py"], {"THEME": theme, "VIEWPORT": viewport},
                   cwd=HERE, label="contrast %s @%s" % (theme, viewport))
    return 1 if bad else 0


def step_print():
    """인쇄 검사 — 줄 맞춤(print_align_v50) + 실제 PDF 백지 판정(print_pdf_v51)."""
    bad = run([sys.executable, "print_align_v50.py"], cwd=HERE, label="print_align_v50")
    bad |= run([sys.executable, "print_pdf_v51.py"], cwd=HERE, label="print_pdf_v51")
    return 1 if bad else 0


def step_format():
    """표기 전수 스캔 — 날짜·시간·금액·전화가 v51 규칙에서 벗어난 곳 0."""
    return run([sys.executable, "format_scan_v51.py", "--gate"], cwd=HERE, label="format_scan_v51")



def _legacy_index():
    """v159: index.html은 환자 앱(v3 틀 본체)으로 교체됐다. v158 레거시 스위트(jsdom·e2e·qa·contrast·print·format)는
    선생님·관리자 앱 원본 ops.html(= v158 index.html과 바이트 일치)을 대상으로 한다.
    레거시 단계를 도는 동안에만 index.html 자리에 ops.html을 잠시 세우고, 끝나면 원래 index.html로 되돌린다."""
    import contextlib
    @contextlib.contextmanager
    def cm():
        idx = os.path.join(ROOT, "index.html")
        ops = os.path.join(ROOT, "ops.html")
        if not os.path.exists(ops) or not os.path.exists(idx):
            yield
            return
        head = open(idx, encoding="utf-8", errors="ignore").read(4000)
        # v161: v159 이후 모든 버전(v159~)에서 환자 앱(v3)이 index.html 이므로 레거시 스위트는 ops.html(v158 원본)로 돌린다.
        mv = re.search(r'<meta name="app-version" content="v(\d+)">', head)
        if not mv or int(mv.group(1)) < 159:
            yield
            return
        bak = idx + ".v159.bak"
        shutil.copyfile(idx, bak)
        shutil.copyfile(ops, idx)
        try:
            yield
        finally:
            shutil.move(bak, idx)
    return cm()

STEPS = {"build": step_build, "jsdom": step_jsdom, "e2e": step_e2e, "qa": step_qa, "skel": step_skel,
         "contrast": step_contrast,
         "print": step_print, "format": step_format}


def main():
    ap = argparse.ArgumentParser(description="똑똑쌤 배포 전 QA 게이트")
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
    print("QA GATE — " + " → ".join(plan))
    results = []
    t0 = time.time()
    for s in plan:
        if s == "build":
            code = STEPS[s]()
        else:
            with _legacy_index():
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
