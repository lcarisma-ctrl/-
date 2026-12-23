#!/usr/bin/env python3
"""똑똑쌤 빌드 진입점 (v159).

  · index.html — 환자 앱 (v3 틀 본체) · src/v3/ 를 단일 파일로 번들 (build_v3.build_index)
  · ops.html   — 선생님·관리자 앱 (v158 원본 src/app.template.html 그대로) (build_v3.build_ops)
  · demo.html  — 위 ops.html 에서 build_demo.py 가 만드는 시연용 별도 파일

실행: python3 build.py  (→ build_v3.build_all)
"""
from build_v3 import build_all

if __name__ == "__main__":
    build_all()
