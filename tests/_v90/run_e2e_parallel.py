#!/usr/bin/env python3
"""v90 · E2E 묶음을 여러 개 병렬로 돌리고, 끝난 것부터 기록한다.

  python3 tests/_v90/run_e2e_parallel.py [workers]
  · 상태: tests/_v90/e2e_state.json (묶음 → passed/failed/결과 줄)
  · 이미 끝난 묶음은 건너뛴다. 시간이 모자라면 남은 묶음은 다음 실행에서 이어서.
"""
import json
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

HERE = os.path.dirname(os.path.abspath(__file__))
TESTS = os.path.dirname(HERE)
ROOT = os.path.dirname(TESTS)
STATE = os.path.join(HERE, "e2e_state.json")

CHUNKS = [
    "v65", "v66", "v67", "v68", "v72", "v73", "v74", "v75", "v76", "v87", "v89", "v90",
    "v25,v26,v27", "v28,v29,v31", "v32,v33,v34", "v35,v36,v37", "v38,v39,v40",
    "v42,v43,v45", "v46,v47,v48", "v52,v53,v54", "v55,v56,v57", "v58,v59,v60",
    "v77,v78,v79", "base,v17,v18", "v19,v20,v21", "v22,v23,v24", "v49,v50,v51",
]

ENV = dict(os.environ)
ENV["LD_LIBRARY_PATH"] = ("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:"
                          "/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu")
if "/workspace/.tools/node-v22.14.0-linux-x64/bin" not in ENV.get("PATH", ""):
    ENV["PATH"] = "/workspace/.tools/node-v22.14.0-linux-x64/bin:" + ENV.get("PATH", "")


def load():
    try:
        return json.load(open(STATE, encoding="utf-8"))
    except Exception:
        return {}


def one(chunk):
    t = time.time()
    env = dict(ENV, E2E_ONLY=chunk)
    p = subprocess.run([sys.executable, os.path.join(TESTS, "e2e_chromium.py")],
                       cwd=TESTS, capture_output=True, text=True, env=env)
    out = (p.stdout or "") + "\n" + (p.stderr or "")
    m = re.search(r"RESULT: (\d+) passed, (\d+) failed", out)
    res = {"chunk": chunk, "code": p.returncode, "sec": round(time.time() - t),
           "passed": int(m.group(1)) if m else None, "failed": int(m.group(2)) if m else None,
           "tail": out.strip().splitlines()[-12:] if m is None else []}
    if m and int(m.group(2)) > 0:
        fails = [ln for ln in out.splitlines() if ln.strip().startswith("- ")]
        res["fails"] = fails[:12]
    return res


def main():
    workers = int(sys.argv[1]) if len(sys.argv) > 1 else 5
    budget = float(sys.argv[2]) if len(sys.argv) > 2 else 260.0
    state = load()
    todo = [c for c in CHUNKS if c not in state or state[c].get("passed") is None or (state[c].get("failed") or 0) > 0]
    print("남은 묶음 %d / %d" % (len(todo), len(CHUNKS)), flush=True)
    if not todo:
        return 0
    start = time.time()
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = {ex.submit(one, c): c for c in todo}
        for fut in as_completed(futs, timeout=None):
            r = fut.result()
            state[r["chunk"]] = r
            json.dump(state, open(STATE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            print("%-16s %3ss  %s passed / %s failed" % (r["chunk"], r["sec"], r["passed"], r["failed"]), flush=True)
            if time.time() - start > budget:
                print("시간 예산 초과 — 남은 묶음은 다음 실행에서", flush=True)
                for f in futs:
                    f.cancel()
                break
    bad = [c for c, r in state.items() if (r.get("failed") or 0) > 0 or (r.get("passed") is None)]
    print("\n=== 끝난 묶음 %d / %d · 실패 %d ===" % (len(state), len(CHUNKS), len(bad)), flush=True)
    for c in bad:
        print(" - " + c + " :: " + json.dumps(state[c].get("fails") or state[c].get("tail"), ensure_ascii=False)[:400], flush=True)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
