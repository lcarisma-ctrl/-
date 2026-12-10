#!/usr/bin/env python3
"""jsdom 스위트 묶음을 병렬(4)로 돌리고 실패만 요약한다(개발 중 빠른 확인용).

실행: python3 _run_suites_v95.py app.v37 app.v38 ...
      python3 _run_suites_v95.py --all
"""
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
NODE = os.environ.get("NODE_BIN") or "/workspace/.tools/node-v22.23.5-linux-x64/bin/node"

ALL = sorted(set(
    f for f in os.listdir(HERE)
    if f.startswith("app.") and f.endswith(".test.js")
))


def run(suite):
    t = time.time()
    p = subprocess.run([NODE, "--max-old-space-size=2000", suite], cwd=HERE,
                       capture_output=True, text=True, env=dict(os.environ))
    out = (p.stdout or "") + (p.stderr or "")
    fails = [ln for ln in out.splitlines() if ln.strip().startswith("✗") or "FAILURES" in ln]
    tail = [ln for ln in out.strip().splitlines() if ln.strip()][-1:]
    return suite, p.returncode, time.time() - t, fails, tail, out


def main():
    args = [a for a in sys.argv[1:] if a]
    suites = ALL if (not args or args[0] == "--all") else [a + ("" if a.endswith(".js") else ".test.js") for a in args]
    bad = 0
    for suite in suites:
        if suite not in ALL:
            print(" (skip, 없음)", suite)
    suites = [s for s in suites if s in ALL]
    with ThreadPoolExecutor(max_workers=int(os.environ.get("W","6"))) as ex:
        futs = [ex.submit(run, s) for s in suites]
        for fut in as_completed(futs):
            suite, code, took, fails, tail, out = fut.result()
            print("%-22s exit=%d %5.0fs %s" % (suite, code, took, (tail[0] if tail else "")[:70]))
            if code:
                bad += 1
                for f in fails[:12]:
                    print("    " + f[:160])
    print("\n%d개 중 %d개 실패" % (len(suites), bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
