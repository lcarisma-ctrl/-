#!/usr/bin/env python3
"""v75 · app.vXX.test.js 묶음을 3개씩 나란히 돌린다.

실행: python3 tests/_run_suites_v75.py [시작번호] [개수]
로그: tests/_logs/suites_v75/{suite}.log
"""
import glob
import json
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

HERE = os.path.dirname(os.path.abspath(__file__))
NODE = "/workspace/.tools/node-v22.23.5-linux-x64/bin/node"
LOG = os.path.join(HERE, "_logs", "suites_v75")
os.makedirs(LOG, exist_ok=True)


def one(suite):
    t = time.time()
    p = subprocess.run([NODE, "--max-old-space-size=800", suite], cwd=HERE,
                       capture_output=True, text=True)
    out = (p.stdout or "") + (p.stderr or "")
    open(os.path.join(LOG, suite + ".log"), "w").write(out)
    tail = [ln for ln in out.strip().splitlines() if ln.strip()][-2:]
    return suite, p.returncode, time.time() - t, tail


def main():
    start = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    count = int(sys.argv[2]) if len(sys.argv) > 2 else 99
    suites = sorted(glob.glob(os.path.join(HERE, "app.v*.test.js")))[start:start + count]
    bad = 0
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=3) as ex:
        futs = [ex.submit(one, s) for s in suites]
        for fut in as_completed(futs):
            suite, code, took, tail = fut.result()
            print("%-28s exit %d  %4.0fs  %s" % (os.path.basename(suite), code, took,
                                                 " | ".join(tail)[:120]), flush=True)
            if code:
                bad += 1
    print("\n%d개 묶음 · 실패 %d · %.0fs" % (len(suites), bad, time.time() - t0))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
