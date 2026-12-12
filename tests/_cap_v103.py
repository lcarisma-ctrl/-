#!/usr/bin/env python3
"""v103 화면 캡처 — 로컬 index.html을 390/1280으로 찍는다."""
import os, sys, json
LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB + (":" + os.environ["LD_LIBRARY_PATH"] if os.environ.get("LD_LIBRARY_PATH") else "")
from playwright.sync_api import sync_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = "file://" + os.path.join(ROOT, "index.html")
OUT = sys.argv[1] if len(sys.argv) > 1 else "/workspace/downloads/ttokttok-v103"
os.makedirs(OUT, exist_ok=True)
W = int(os.environ.get("W", "390"))
H = int(os.environ.get("H", "844"))
shots = json.loads(os.environ.get("SHOTS", "[]"))

def main():
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": W, "height": H}, device_scale_factor=2)
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL + "?v=103")
        pg.wait_for_timeout(1200)
        # gate 통과
        try:
            pg.evaluate("() => { const g=document.querySelector('#entryGate'); if(g){const btn=g.querySelector('[data-gate-role],button');} }")
        except Exception:
            pass
        for name, js in shots:
            try:
                pg.evaluate(js)
            except Exception as e:
                print("js fail", name, e)
            pg.wait_for_timeout(500)
            pg.screenshot(path=os.path.join(OUT, name + ".png"), full_page=False)
            print("saved", name)
        print("pageerrors", len(errs), errs[:3])
        b.close()

main()
