#!/usr/bin/env python3
"""v121 · E2E 묶음(qa_gate의 E2E_CHUNKS)을 순서대로 돌리고 결과만 모아 보여 준다.

사용: python3 tests/_run_e2e_v121.py v19,v20,v21 v22,v23,v24 ...
      E2E_FAST=1 을 주면 대기 시간을 줄인다(긴 흐름용). 결과는 tmp/logs/e2e_<묶음>.log 에 남긴다.
"""
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "tmp", "logs")
os.makedirs(OUT, exist_ok=True)

chunks = sys.argv[1:]
bad = 0
for c in chunks:
    t0 = time.time()
    env = dict(os.environ)
    env["E2E_ONLY"] = c
    log = os.path.join(OUT, "e2e_%s.log" % c.replace(",", "_"))
    with open(log, "w") as fh:
        p = subprocess.run([sys.executable, "-u", "e2e_chromium.py"], cwd=HERE, env=env,
                           stdout=fh, stderr=subprocess.STDOUT, text=True)
    took = time.time() - t0
    out = open(log, encoding="utf-8").read()
    res = [ln for ln in out.splitlines() if ln.startswith("RESULT")]
    fails = [ln for ln in out.splitlines() if ln.strip().startswith("- ")]
    print("%-24s exit %d (%4.0fs) %s" % (c, p.returncode, took, res[-1] if res else "(RESULT 없음)"))
    for f in fails[:6]:
        print("     " + f[:150])
    if p.returncode:
        bad += 1
print("E2E BATCH: %d 묶음, %d 실패" % (len(chunks), bad))
sys.exit(1 if bad else 0)
