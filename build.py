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

cfg_path = ROOT / "supabase.config.json"
if cfg_path.exists():
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    url = str(cfg.get("url") or "").strip()
    key = str(cfg.get("publishable_key") or "").strip()
    if url.startswith("https://") and key.startswith("sb_"):
        out = out.replace("__SUPABASE_URL__", url).replace("__SUPABASE_KEY__", key)
        print("supabase auth config: injected", url)
    else:
        print("supabase auth config: placeholders left (authMode falls back to demo)")
else:
    print("supabase auth config: file missing (authMode falls back to demo)")

(ROOT / "index.html").write_text(out, encoding="utf-8")
print("built index.html:", len(out), "chars")
