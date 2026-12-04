#!/usr/bin/env python3
"""v71 · qa_v24 파트를 나눠 돌리는 임시 러너."""
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
parts = [a for a in sys.argv[1:] if a]
if not parts:
    print("no parts")
    sys.exit(2)


def one(p):
    t = time.time()
    env = dict(os.environ)
    env["QA_PART"] = p
    r = subprocess.run([sys.executable, "qa_v24.py"], cwd=HERE, env=env, capture_output=True, text=True)
    return p, r.returncode, time.time() - t, (r.stdout or "") + (r.stderr or "")


bad = 0
with ThreadPoolExecutor(max_workers=2) as ex:
    for p, code, took, out in ex.map(one, parts):
        tail = [ln for ln in out.strip().splitlines() if "RESULT" in ln or "실패" in ln][-1:]
        print("QA_PART=%-3s exit %d (%3.0fs) %s" % (p, code, took, tail[0][:90] if tail else ""))
        if code:
            bad += 1
            print(out.strip()[-1200:])
print("QA BATCH: %d parts, %d failed" % (len(parts), bad))
sys.exit(1 if bad else 0)
