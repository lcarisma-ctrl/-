#!/usr/bin/env python3
"""v71 · e2e 묶음을 나눠 돌리는 임시 러너(CI는 qa_gate.py가 같은 묶음을 차례로 돌린다)."""
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
chunks = [a for a in sys.argv[1:] if a]
if not chunks:
    print("no chunks")
    sys.exit(2)


def one(c):
    t = time.time()
    env = dict(os.environ)
    env["E2E_ONLY"] = c
    p = subprocess.run([sys.executable, "e2e_chromium.py"], cwd=HERE, env=env, capture_output=True, text=True)
    return c, p.returncode, time.time() - t, (p.stdout or "") + (p.stderr or "")


bad = 0
with ThreadPoolExecutor(max_workers=2) as ex:
    for c, code, took, out in ex.map(one, chunks):
        tail = [ln for ln in out.strip().splitlines() if "RESULT" in ln or "failed" in ln.lower()][-1:]
        print("%-40s exit %d (%3.0fs) %s" % (c, code, took, tail[0][:80] if tail else ""))
        if code:
            bad += 1
            print(out.strip()[-1200:])
print("E2E BATCH: %d chunks, %d failed" % (len(chunks), bad))
sys.exit(1 if bad else 0)
