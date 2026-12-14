#!/usr/bin/env python3
"""v110 패치 — ① 시작 화면 높이 수납 3단(≤800·≤760·≤660) ② 1280 찾기 상세 열 높이·내부 여백
③ 버전 표기 v110.

  python3 tests/_patch_v110.py            # 적용(이미 적용돼 있으면 건너뜀)
"""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
TPL = ROOT / "src" / "app.template.html"
t = TPL.read_text(encoding="utf-8")
orig = t
applied = []

MARK = "/* 109 · 세로 660px 이하"

# ---------------------------------------------------------------- ① 시작 화면 2단 추가
CSS_TIERS = r"""/* 110 · 시작 화면 높이 수납 — 세로 800px 이하(아이폰 SE/8 375×667, 작은 노트북 1024×768)에서도
   스크롤 없이 첫 화면 한 장. v109는 660px 이하(320×568)에만 압축을 걸어 375×667·1024×768이
   각각 816px·809px로 넘쳤다. 세로 길이에 따라 세 단계로 나눠 **내용은 그대로 두고 여백·카드 높이만**
   줄인다(특허·사업자·법적 고지는 글자를 키우지 않고 그대로 남긴다).
   단계 순서가 중요하다 — 아래로 갈수록 세게 잡아야 작은 화면에서 앞 단계를 덮는다. */
@media (max-height:800px){
  #entryGate .gate-inner{padding:calc(6px + env(safe-area-inset-top)) 16px calc(8px + env(safe-area-inset-bottom))}
  #entryGate .g94-head{padding:4px 0 2px}
  #entryGate .g68-logo{width:36px;height:36px;border-radius:12px}
  #entryGate .g94-hello{margin-top:7px}
  #entryGate .g94-title{font-size:calc(25px * var(--fs-scale));line-height:1.16}
  #entryGate .g94-sub{margin-top:4px}
  #entryGate .g94-book{margin-top:8px;padding:8px}
  #entryGate .g94-cta{height:48px;min-height:48px;margin-top:5px}
  #entryGate .g94-grid{gap:6px;margin-top:6px}
  #entryGate .g94-q{padding:6px 10px}
  #entryGate .g94-q-ico{margin-bottom:4px}
  #entryGate .gate-trust92{margin-top:5px}
  #entryGate .gate-bottom{margin-top:6px;padding-top:4px}
  #entryGate .gate-legal{margin-top:2px}
}
@media (max-height:760px){
  #entryGate .gate-inner{padding:calc(6px + env(safe-area-inset-top)) 15px calc(8px + env(safe-area-inset-bottom))}
  #entryGate .g94-head{padding:4px 0 2px}
  #entryGate .g68-logo{width:34px;height:34px;border-radius:11px}
  #entryGate .g68-word{font-size:calc(17px * var(--fs-scale))}
  #entryGate .g94-hello{margin-top:10px}
  #entryGate .g94-eyebrow{padding:3px 9px;margin-bottom:4px;font-size:calc(11px * var(--fs-scale))}
  #entryGate .g94-title{font-size:calc(25px * var(--fs-scale));line-height:1.2}
  #entryGate .g94-sub{margin-top:4px;font-size:calc(12.5px * var(--fs-scale))}
  #entryGate .g94-book{margin-top:9px;padding:9px;border-radius:16px}
  #entryGate .g94-book-head{display:none}
  #entryGate .g94-cta{height:48px;min-height:48px;margin-top:0;font-size:calc(15.5px * var(--fs-scale))}
  #entryGate .g94-grid{gap:6px;margin-top:7px}
  #entryGate .g94-q{flex-direction:row;align-items:center;gap:8px;min-height:46px;padding:0 10px;border-radius:14px}
  #entryGate .g94-q-ico{width:26px;height:26px;border-radius:8px;margin:0}
  #entryGate .g94-q-ico .ic{width:15px;height:15px}
  #entryGate .g94-q b{font-size:calc(13px * var(--fs-scale));line-height:1.2}
  #entryGate .g94-q>span:last-child{display:none}
  #entryGate .gate-trust92{margin-top:8px;font-size:calc(10.5px * var(--fs-scale));line-height:1.4}
  #entryGate .gate-bottom{margin-top:auto;padding-top:8px}
  #entryGate .g94-product{min-height:46px}
  #entryGate .gate-legal{margin-top:5px;font-size:calc(10px * var(--fs-scale));line-height:1.45}
}
"""
if "@media (max-height:800px){\n  #entryGate .gate-inner{padding:calc(6px" not in t:
    i = t.index(MARK)
    t = t[:i] + CSS_TIERS + t[i:]
    applied.append("① 시작 화면 ≤800·≤760 두 단계 CSS 추가")
else:
    applied.append("① 이미 적용됨")

# 660 이하(320×568) 단계 — 바로가기 아이콘은 남기고 부제만 접는다 · 아래 여백은 auto로 바닥에 붙인다
OLD_Q = "  #entryGate .g94-q span{display:none}\n"
NEW_Q = "  #entryGate .g94-q>span:last-child{display:none}\n"
if OLD_Q in t:
    t = t.replace(OLD_Q, NEW_Q, 1)
    applied.append("① 660 이하 — 바로가기 아이콘 유지(부제만 숨김)")
OLD_B = "  #entryGate .gate-bottom{padding-top:4px}\n"
NEW_B = "  #entryGate .gate-bottom{margin-top:auto;padding-top:6px}\n"
if OLD_B in t:
    t = t.replace(OLD_B, NEW_B, 1)
    applied.append("① 660 이하 — 아래 안내를 화면 바닥에 붙임")

# ---------------------------------------------------------------- ② 1280 상세 열
CSS_PANE = r"""/* 110 · 데스크톱 찾기 상세 열 높이 — v109는 top:내비+4 · height:100vh-내비-108 이라
   1280×768에서 열이 535px에서 끝나 화면 아래 104px을 비웠다(내부 스크롤이 잦았다).
   열을 화면 바닥 12px까지 내려 열고, 낮은 노트북(≤820px)에서는 안쪽 여백·구역 사이도 줄인다. */
@media (min-width:1280px){
  #teacherMainCol>#teacherPane{top:calc(var(--nav109-stop) + 4px);height:calc(100vh - var(--nav109-stop) - 16px)}
}
@media (min-width:1280px) and (max-height:820px){
  #teacherPane{padding:12px 14px 4px}
  #teacherPane .sheet-head{padding-top:4px;padding-bottom:6px}
  #teacherPane .t94-pricebar,#teacherPane .t94-jump{margin-top:6px}
  #teacherPane .sheet-quiet{margin-top:10px;padding:10px 12px}
  #teacherPane .pane-cta{margin:0 0 10px}
  #teacherPane .sheet-block{margin-top:14px}
  #teacherPane .sheet-block .sheet-label{margin-bottom:6px}
}
"""
if "110 · 데스크톱 찾기 상세 열 높이" not in t:
    k = t.index("</style>")  # 첫 <style>(머리) 끝 — 뒤쪽 인쇄 템플릿 문자열의 </style>가 아니다
    t = t[:k] + CSS_PANE + t[k:]
    applied.append("② 1280 상세 열 높이·낮은 화면 여백 CSS 추가")
else:
    applied.append("② 이미 적용됨")

# ---------------------------------------------------------------- ③ 버전
if '<meta name="app-version" content="v109">' in t:
    t = t.replace('<meta name="app-version" content="v109">', '<meta name="app-version" content="v110">')
    applied.append("③ meta v110")
t = t.replace("검증된 재활 선생님이 집으로 · 똑똑쌤 v109", "검증된 재활 선생님이 집으로 · 똑똑쌤 v110")
t = t.replace("똑똑쌤 v109 · 화면 표시와 알림 설정", "똑똑쌤 v110 · 화면 표시와 알림 설정")

# ---------------------------------------------------------------- ④ 스켈레톤 표(320·340 아주 크게)
OLD_SK = "      320: [182, 206, 249], 340: [182, 206, 249],"
NEW_SK = "      320: [182, 206, 272], 340: [182, 206, 272],"
if OLD_SK in t:
    t = t.replace(OLD_SK, NEW_SK, 1)
    applied.append("④ 스켈레톤 320·340 아주 크게 249 → 272(3장 226·295·295 실측)")

if t == orig:
    print("변경 없음")
else:
    TPL.write_text(t, encoding="utf-8")
    print("적용:", len(t), "chars")
for a in applied:
    print(" -", a)
