#!/usr/bin/env python3
"""v118 검증용 jsdom 묶음 러너 — JSDOM_SUITES를 4개씩 병렬로 돌린다."""
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = "/workspace/work/ttokttok-v80/tests"
NODE = "/workspace/.tools/node-v22.14.0-linux-x64/bin/node"
SUITES = ["app.v32.test.js", "app.v33.test.js", "app.v34.test.js", "app.v35.test.js",
          "app.v36.test.js", "app.v37.test.js", "app.v38.test.js", "app.v39.test.js",
          "app.v40.test.js", "app.v42.test.js", "app.v43.test.js", "app.v44.test.js",
          "app.v45.test.js", "app.v46.test.js", "app.v47.test.js", "app.v48.test.js",
          "app.v49.test.js", "app.v50.test.js", "app.v51.test.js", "app.v52.test.js",
          "app.v53.test.js", "app.v54.test.js", "app.v55.test.js", "app.v56.test.js",
          "app.v57.test.js", "app.v58.test.js", "app.v59.test.js", "app.v60.test.js",
          "app.v61.test.js", "app.v65.test.js", "app.v66.test.js", "app.v67.test.js",
          "app.v68.test.js", "app.v69.test.js", "app.v70.test.js", "app.v71.test.js",
          "app.v72.test.js", "app.v73.test.js", "app.v74.test.js", "app.v75.test.js",
          "app.v76.test.js", "app.v77.test.js", "app.v78.test.js", "app.v79.test.js",
          "app.v80.test.js", "app.v81.test.js", "app.v82.test.js", "app.v84.test.js",
          "app.v85.test.js", "app.v86.test.js", "app.v87.test.js", "app.v89.test.js",
          "app.v90.test.js", "app.v91.test.js", "app.v92.test.js", "app.v93.test.js",
          "app.v94.test.js", "app.v95.test.js", "app.v96.test.js", "app.v97.test.js",
          "app.v98.test.js", "app.v104.test.js", "app.v111.test.js", "app.v112.test.js", "app.v116.test.js", "app.v117.test.js", "app.v118.test.js"]

start = int(sys.argv[1]) if len(sys.argv) > 1 else 0
count = int(sys.argv[2]) if len(sys.argv) > 2 else len(SUITES)
batch = SUITES[start:start + count]


def one(s):
    p = subprocess.run([NODE, "--max-old-space-size=3400", s], cwd=HERE, capture_output=True, text=True)
    out = (p.stdout or "") + (p.stderr or "")
    tail = [ln for ln in out.strip().splitlines() if ln.strip()][-1:] or [""]
    return s, p.returncode, tail[0][:90]


bad = 0
with ThreadPoolExecutor(max_workers=4) as ex:
    for s, code, tail in ex.map(one, batch):
        print("%-22s exit %d  %s" % (s, code, tail), flush=True)
        if code:
            bad += 1
print("BATCH %d-%d: %d suites, %d failed" % (start, start + len(batch), len(batch), bad))
sys.exit(1 if bad else 0)
