#!/usr/bin/env python3
"""똑똑쌤 빌드 진입점 (v255).

  · index.html — 환자 앱 (v3 틀 본체) · src/v3/ 를 단일 파일로 번들 (build_v3.build_index)
  · ops.html   — 운영 콘솔 v255 (v3 디자인 시스템 · src/v3/ops/ · 5탭 + 관리자 OTP 게이트) (build_v3.build_ops)
  · demo.html  — 위 ops.html 에서 build_demo.py 가 만드는 시연용 별도 파일

실행: python3 build.py  (→ build_v3.build_all)
"""
from build_v3 import build_all

if __name__ == "__main__":
    build_all()
