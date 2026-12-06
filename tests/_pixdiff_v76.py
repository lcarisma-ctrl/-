#!/usr/bin/env python3
"""v76 · 두 스윕 디렉터리의 스크린샷을 픽셀 비교한다(시각 결과 동일 확인).

실행: python3 tests/_pixdiff_v76.py v76_base v76_sweep [0.1]
  · 같은 이름의 PNG끼리 비교, 다른 크기·없는 파일은 목록에 남긴다
  · 차이 픽셀 비율(%)이 기준(기본 0.1%)을 넘는 화면만 보고
"""
import os
import sys

from PIL import Image, ImageChops

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = os.path.join(ROOT, "preview", sys.argv[1] if len(sys.argv) > 1 else "v76_base")
B = os.path.join(ROOT, "preview", sys.argv[2] if len(sys.argv) > 2 else "v76_sweep")
TH = float(sys.argv[3]) if len(sys.argv) > 3 else 0.1


def main():
    fa = sorted(f for f in os.listdir(A) if f.endswith(".png"))
    fb = sorted(f for f in os.listdir(B) if f.endswith(".png"))
    only_a = sorted(set(fa) - set(fb))
    only_b = sorted(set(fb) - set(fa))
    over, same, size_bad, errs = [], 0, [], []
    for f in fa:
        if f not in fb:
            continue
        try:
            ia, ib = Image.open(os.path.join(A, f)).convert("RGB"), Image.open(os.path.join(B, f)).convert("RGB")
        except Exception as e:
            errs.append((f, str(e)[:60]))
            continue
        if ia.size != ib.size:
            size_bad.append((f, ia.size, ib.size))
            continue
        diff = ImageChops.difference(ia, ib).convert("L")
        hist = diff.histogram()
        total = ia.size[0] * ia.size[1]
        changed = total - hist[0]
        pct = 100.0 * changed / total
        if pct > TH:
            over.append((f, pct))
        elif pct > 0:
            same += 1
    print("비교 %d장 · 기준 %.2f%% 초과 %d장 · 미세 차이(기준 이하) %d장" % (len(fa) - len(only_a), TH, len(over), same))
    if only_a:
        print("  기준에만 있음:", len(only_a), only_a[:5])
    if only_b:
        print("  새쪽에만 있음:", len(only_b), only_b[:5])
    if size_bad:
        print("  크기 다름:", len(size_bad), size_bad[:5])
    if errs:
        print("  열기 실패:", len(errs), errs[:3])
    for f, p in sorted(over, key=lambda x: -x[1]):
        print("   %6.2f%%  %s" % (p, f))
    return 1 if (over or size_bad or errs) else 0


if __name__ == "__main__":
    sys.exit(main())
