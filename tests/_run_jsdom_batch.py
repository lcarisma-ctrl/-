#!/usr/bin/env python3
"""v71 · jsdom 묶음을 나눠 돌리는 임시 러너(CI는 qa_gate.py가 같은 목록을 3병렬로 돌린다).

실행: python3 _run_jsdom_batch.py app.v32.test.js app.v33.test.js ...
"""
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
NODE = "/workspace/.tools/node-v22.23.5-linux-x64/bin/node"

suites = [a for a in sys.argv[1:] if a.endswith(".js")]
if not suites:
    print("no suites")
    sys.exit(2)


def one(s):
    t = time.time()
    p = subprocess.run([NODE, "--max-old-space-size=2600", s], cwd=HERE, capture_output=True, text=True)
    return s, p.returncode, time.time() - t, (p.stdout or "") + (p.stderr or "")


bad = 0
with ThreadPoolExecutor(max_workers=3) as ex:
    for s, code, took, out in ex.map(one, suites):
        line = [ln for ln in out.strip().splitlines() if ln.startswith("RESULT")]
        print("%-22s exit %d (%3.0fs) %s" % (s, code, took, line[-1] if line else ""))
        if code:
            bad += 1
            print(out.strip()[-1500:])
print("BATCH: %d suites, %d failed" % (len(suites), bad))
sys.exit(1 if bad else 0)
