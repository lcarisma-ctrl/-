#!/usr/bin/env python3
"""v123 · E2E 묶음 2개씩 병렬 실행(시간 단축) — 결과만 모아 보여 준다."""
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "tmp", "logs")
os.makedirs(OUT, exist_ok=True)


def one(c):
    t0 = time.time()
    env = dict(os.environ)
    env["E2E_ONLY"] = c
    log = os.path.join(OUT, "e2e_%s.log" % c.replace(",", "_"))
    with open(log, "w") as fh:
        p = subprocess.run([sys.executable, "-u", "e2e_chromium.py"], cwd=HERE, env=env,
                           stdout=fh, stderr=subprocess.STDOUT, text=True)
    out = open(log, encoding="utf-8", errors="replace").read()
    res = [ln for ln in out.splitlines() if ln.startswith("RESULT")]
    fails = [ln.strip() for ln in out.splitlines() if ln.strip().startswith("- ")]
    return c, p.returncode, time.time() - t0, (res[-1] if res else "(RESULT 없음)"), fails


chunks = sys.argv[1:]
bad = 0
with ThreadPoolExecutor(max_workers=2) as ex:
    for c, code, took, res, fails in ex.map(one, chunks):
        print("%-22s exit %d (%4.0fs) %s" % (c, code, took, res), flush=True)
        for f in fails[:5]:
            print("     " + f[:150])
        if code:
            bad += 1
print("E2E BATCH: %d 묶음, %d 실패" % (len(chunks), bad))
sys.exit(1 if bad else 0)
