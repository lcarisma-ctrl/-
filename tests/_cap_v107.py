#!/usr/bin/env python3
"""v107 · 실화면 캡처 — 로그인·홈·찾기 흐름·회차 기록·선생님·관리자.

  python3 tests/_cap_v107.py --out /tmp/cap --widths 390,1280
"""
import argparse
import os
import sys

os.environ.setdefault(
    "LD_LIBRARY_PATH",
    "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu",
)
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOCAL = "file://" + os.path.join(ROOT, "index.html") + "?v=107&auth=demo&intro=0&skipTutorial=1"


def js(pg, expr, *args):
    return pg.evaluate(expr, *args)


def click(pg, sel):
    return pg.evaluate(
        "(s)=>{const e=document.querySelector(s); if(!e) return false; e.click(); return true;}", sel)


def wait(pg, ms=400):
    pg.wait_for_timeout(ms)


def shot(pg, out, name, full=True):
    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, name + ".png")
    pg.screenshot(path=path, full_page=False)
    return path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="/tmp/cap")
    ap.add_argument("--widths", default="390")
    ap.add_argument("--url", default=LOCAL)
    ap.add_argument("--only", default="")
    args = ap.parse_args()
    only = set(args.only.split(",")) if args.only else None

    def want(k):
        return (not only) or k in only

    with sync_playwright() as p:
        br = p.chromium.launch()
        for w in [int(x) for x in args.widths.split(",")]:
            ctx = br.new_context(viewport={"width": w, "height": 844 if w < 500 else 900},
                                 device_scale_factor=2 if w < 500 else 1,
                                 is_mobile=w < 500, has_touch=w < 500)
            pg = ctx.new_page()
            pg.goto(args.url, wait_until="load")
            wait(pg, 1200)

            if want("gate"):
                shot(pg, args.out, "00_gate_%d" % w)
                js(pg, "()=>{const g=document.querySelector('#entryGate .gate-inner'); if(g) g.scrollTop=0;}")
            # login sheet
            if want("login"):
                click(pg, "#gateSignupLink")
                wait(pg, 700)
                shot(pg, args.out, "01_login_%d" % w)
                click(pg, "#suBack")
                wait(pg, 400)

            # customer
            click(pg, '[data-login="customer"]')
            wait(pg, 1200)
            if want("home"):
                shot(pg, args.out, "10_home_%d" % w)
                js(pg, "()=>{const a=document.querySelector('#appRoot')||document.scrollingElement; a.scrollTop=0; window.scrollTo(0,0);}")
            if want("teachers"):
                click(pg, '.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]')
                wait(pg, 900)
                shot(pg, args.out, "20_teachers_%d" % w)
                # full list
                click(pg, "#teacherMore88")
                wait(pg, 800)
                shot(pg, args.out, "21_teachers_all_%d" % w)
                click(pg, "#teacherMore88")
                wait(pg, 500)
                # filter
                click(pg, "#teacherFilterBtn94")
                wait(pg, 700)
                shot(pg, args.out, "22_filter_%d" % w)
                click(pg, "[data-tf94-close]")
                wait(pg, 600)
                # detail
                js(pg, "()=>{const b=document.querySelectorAll('#screen-teachers .teacher, #screen-teachers [data-teacher]'); if(b[0]) b[0].click();}")
                wait(pg, 900)
                shot(pg, args.out, "23_teacher_detail_%d" % w)
                click(pg, "[data-sheet-close],[data-td94-close]")
                wait(pg, 500)
            if want("journal"):
                click(pg, '.tabbar[data-mode="customer"] .tabbtn[data-tab="journal"]')
                wait(pg, 900)
                shot(pg, args.out, "30_journal_%d" % w)
                click(pg, '#journalSeg82 [data-jseg="record"]')
                wait(pg, 700)
                shot(pg, args.out, "31_record_%d" % w)
            if want("booking"):
                click(pg, '.tabbar[data-mode="customer"] .tabbtn[data-tab="booking"]')
                wait(pg, 900)
                shot(pg, args.out, "40_booking_%d" % w)
            if want("mypage"):
                click(pg, '.tabbar[data-mode="customer"] .tabbtn[data-tab="mypage"]')
                wait(pg, 800)
                shot(pg, args.out, "50_mypage_%d" % w)

            # teacher role
            if want("teacher"):
                click(pg, "#rolePill")
                wait(pg, 400)
                click(pg, '#roleSheet [data-role-switch="therapist"]')
                wait(pg, 1000)
                shot(pg, args.out, "60_tp_home_%d" % w)
                click(pg, '.tabbar[data-mode="therapist"] .tabbtn[data-tab="tp-journal"]')
                wait(pg, 800)
                shot(pg, args.out, "61_tp_journal_%d" % w)
                click(pg, '.tabbar[data-mode="therapist"] .tabbtn[data-tab="tp-settle"]')
                wait(pg, 800)
                shot(pg, args.out, "62_tp_settle_%d" % w)

            # admin
            if want("admin"):
                click(pg, "#rolePill")
                wait(pg, 400)
                click(pg, '#roleSheet [data-role-switch="admin"]')
                wait(pg, 1000)
                shot(pg, args.out, "70_admin_%d" % w)

            ctx.close()
        br.close()


if __name__ == "__main__":
    main()
