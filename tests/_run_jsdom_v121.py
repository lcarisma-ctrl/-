#!/usr/bin/env python3
"""v121 · jsdom 스위트를 한 번에 하나씩(메모리 여유) 돌리고 결과만 모아 보여 준다.

사용: python3 tests/_run_jsdom_v121.py app.test.js:1 app.test.js:2 app.v121.test.js ...
      '이름:PART' 는 APP_PART를 주고 app.test.js를 돌린다.
"""
import os
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "tmp", "logs")
os.makedirs(OUT, exist_ok=True)
NODE = "/workspace/.tools/node-v22.14.0-linux-x64/bin/node"
if not os.path.exists(NODE):
    NODE = "node"

items = sys.argv[1:]
bad = 0
for it in items:
    name, _, part = it.partition(":")
    env = dict(os.environ)
    if part:
        env["APP_PART"] = part
    t0 = time.time()
    log = os.path.join(OUT, "jsdom_%s%s.log" % (name, ("_p" + part) if part else ""))
    with open(log, "w") as fh:
        p = subprocess.run([NODE, "--max-old-space-size=2000", name], cwd=HERE, env=env,
                           stdout=fh, stderr=subprocess.STDOUT, text=True)
    took = time.time() - t0
    out = open(log, encoding="utf-8", errors="replace").read()
    res = [ln for ln in out.splitlines() if "RESULT" in ln or re.search(r"통과 /", ln)]
    fails = [ln for ln in out.splitlines() if ln.strip().startswith("✗")]
    print("%-26s exit %d (%4.0fs) %s" % (it, p.returncode, took, (res[-1] if res else "(결과 줄 없음)").strip()[:80]))
    for f in fails[:5]:
        print("      " + f.strip()[:150])
    if p.returncode:
        bad += 1
print("JSDOM BATCH: %d 스위트, %d 실패" % (len(items), bad))
sys.exit(1 if bad else 0)
