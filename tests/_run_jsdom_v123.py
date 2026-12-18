#!/usr/bin/env python3
"""v123 · jsdom 스위트를 4개씩 병렬로 돌리고 결과만 모아 보여 준다.
사용: python3 tests/_run_jsdom_v123.py app.test.js:1 ... (없으면 qa_gate의 전체 목록)
"""
import os, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor, as_completed
HERE=os.path.dirname(os.path.abspath(__file__))
OUT=os.path.join(os.path.dirname(HERE),"tmp","logs"); os.makedirs(OUT,exist_ok=True)
NODE="/workspace/.tools/node-v22.14.0-linux-x64/bin/node"
if not os.path.exists(NODE): NODE="node"
import importlib.util
spec=importlib.util.spec_from_file_location("g", os.path.join(HERE,"qa_gate.py"))
g=importlib.util.module_from_spec(spec); spec.loader.exec_module(g)
items=sys.argv[1:] or (["app.test.js:%d"%i for i in (1,2,3,4)]+g.JSDOM_SUITES)
def one(it):
    name,_,part=it.partition(":")
    env=dict(os.environ)
    if part: env["APP_PART"]=part
    t=time.time()
    p=subprocess.run([NODE,"--max-old-space-size=3400",name],cwd=HERE,env=env,capture_output=True,text=True)
    out=(p.stdout or "")+(p.stderr or "")
    log=os.path.join(OUT,"v123_jsdom_%s%s.log"%(name,("_p"+part) if part else ""))
    open(log,"w").write(out)
    res=[l for l in out.splitlines() if "통과" in l and "실패" in l]
    return it, p.returncode, time.time()-t, (res[-1].strip() if res else "(결과 줄 없음)"), out
bad=0
with ThreadPoolExecutor(max_workers=4) as ex:
    futs=[ex.submit(one,i) for i in items]
    for f in as_completed(futs):
        it,code,took,res,out=f.result()
        print("%-28s exit %d (%4.0fs) %s"%(it,code,took,res[:80]))
        if code:
            bad+=1
            print("\n".join(out.splitlines()[-14:]))
print("JSDOM BATCH: %d 스위트, %d 실패"%(len(items),bad))
sys.exit(1 if bad else 0)
