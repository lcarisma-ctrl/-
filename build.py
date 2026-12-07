#!/usr/bin/env python3
"""똑똑쌤 빌드: 템플릿의 자리표시자를 채워 index.html 을 만든다.

v39: 첫 화면 성능 — 홈 화면 아이콘(180x180)과 본문 로고는 작은 PNG(180px)를 쓴다.
     512px 원본은 assets/logo-512.png 로 남겨 두고, 필요할 때만 쓴다.
v61: Supabase 공개 설정(supabase.config.json)의 URL·publishable 키를 넣는다.
     이 값은 브라우저에 그대로 들어가는 공개 값이다(RLS 가 데이터를 지킨다).
     service_role·솔라피 키 같은 비밀값은 여기서도, index.html 에서도 쓰지 않는다.
"""
import base64
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent
tpl = (ROOT / "src" / "app.template.html").read_text(encoding="utf-8")
logo = base64.b64encode((ROOT / "assets" / "logo-180.png").read_bytes()).decode("ascii")
small = base64.b64encode((ROOT / "assets" / "logo-180.png").read_bytes()).decode("ascii")
out = tpl.replace("__LOGODATA_SMALL__", "data:image/png;base64," + small)
out = out.replace("__LOGODATA__", "data:image/png;base64," + logo)

# v79: 문자 인증을 국내 OTP 서버(https://49-247-132-133.sslip.io)로 옮기면서
#      브라우저에 넣던 Supabase URL·publishable 키를 앱에서 더 이상 쓰지 않는다.
#      (그 프로젝트는 내려가 DNS 응답도 없었다. 사용자·동의 기록은 이 기기에만 남긴다.)
#      supabase.config.json 은 서버(Edge Functions) 배포 쪽 기록으로만 남겨 둔다.
if "__SUPABASE_URL__" in out or "__SUPABASE_KEY__" in out:
    print("supabase auth config: 템플릿에 자리표시자가 남아 있음 — 확인 필요")
else:
    print("supabase auth config: not injected (v79 OTP server)")

(ROOT / "index.html").write_text(out, encoding="utf-8")
print("built index.html:", len(out), "chars")
