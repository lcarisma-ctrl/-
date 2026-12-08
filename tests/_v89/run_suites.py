#!/usr/bin/env python3
"""v89 · jsdom 스위트를 4개씩 병렬로 돌리고 실패만 요약한다."""
import glob
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

HERE = os.path.dirname(os.path.abspath(__file__))
TESTS = os.path.dirname(HERE)
NODE = os.environ.get("NODE_BIN") or "/workspace/.tools/node-v22.14.0-linux-x64/bin/node"


def node_bin():
    if os.path.exists(NODE):
        return NODE
    for base in ("/workspace/.tools",):
        for name in sorted(os.listdir(base), reverse=True):
            cand = os.path.join(base, name, "bin", "node")
            if os.path.exists(cand):
                return cand
    return "node"


def one(suite):
    t = time.time()
    p = subprocess.run([node_bin(), "--max-old-space-size=2600", suite], cwd=TESTS,
                       capture_output=True, text=True)
    out = (p.stdout or "") + (p.stderr or "")
    tail = [ln for ln in out.strip().splitlines() if ln.strip()][-3:]
    return suite, p.returncode, time.time() - t, tail, out


def main():
    suites = sorted(os.path.basename(x) for x in glob.glob(os.path.join(TESTS, "app.v*.test.js")))
    if len(sys.argv) > 1:
        suites = [s for s in suites if any(a in s for a in sys.argv[1:])]
    bad = []
    with ThreadPoolExecutor(max_workers=4) as ex:
        futs = [ex.submit(one, s) for s in suites]
        for fut in as_completed(futs):
            suite, code, took, tail, out = fut.result()
            print("%-22s exit %d (%3.0fs) %s" % (suite, code, took, " | ".join(tail)), flush=True)
            if code:
                bad.append((suite, out))
    print("\n=== %d suites · 실패 %d ===" % (len(suites), len(bad)))
    for suite, out in bad:
        print("\n---- " + suite)
        print(out.strip()[-2500:])
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
