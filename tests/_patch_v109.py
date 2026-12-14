#!/usr/bin/env python3
"""v109 패치 — ① 데스크톱 상단 헤더 내비(3역할 통일) ② 작은 화면 시작 화면 수납
③ 버전 표기 v109 ④ 스켈레톤 320 아주 크게 실측값.

  python3 tests/_patch_v109.py            # 적용(이미 적용돼 있으면 건너뜀)
"""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
TPL = ROOT / "src" / "app.template.html"
t = TPL.read_text(encoding="utf-8")
orig = t
applied = []

# ---------------------------------------------------------------- ① 내비 이동
CUST = '  <nav class="tabbar tabbar94" data-mode="customer" aria-label="고객 메뉴">'
ADM_END = '      </nav>\n</div>\n'
if "TT_NAV109" in t or "nav109-top" in t:
    applied.append("① 이미 적용됨")
else:
    start = t.index(CUST)
    end = t.index(ADM_END, start) + len('      </nav>\n')
    block = t[start:end]
    assert 'data-mode="therapist"' in block and 'data-mode="admin"' in block, "탭바 세 벌이 한 덩어리가 아님"
    t = t[:start] + t[end:]
    # app 닫는 </div> 앞 공백 정리(빈 줄 2개 → 1개)
    t = t.replace('</nav>\n</div>\n', '</nav>\n</div>\n', 1)
    hdr = "  </header>\n"
    i = t.index(hdr) + len(hdr)
    ins = (
        "\n  <!-- 109. v109 · 하단 탭바 세 벌을 헤더 아래로 옮겼다 — 1024px 이상에서는 CSS가\n"
        "       상단 내비게이션 한 줄로 세우고(본문 카드와 겹치지 않는다), 390 모바일은 지금처럼\n"
        "       화면 아래 캡슐 5탭으로 둔다(같은 DOM·같은 클릭 훅 — 역할 표시 규칙도 그대로). -->\n"
        + block
    )
    t = t[:i] + ins + t[i:]
    applied.append("① 탭바 3벌 → 헤더 아래로 이동")

# ---------------------------------------------------------------- ② CSS
CSS = r"""/* 109. v109 · 데스크톱(1024+) 상단 헤더 내비게이션 — 고객·선생님·관리자 3역할 통일.
   v108까지는 하단에 떠 있는 캡슐 탭바가 (a) 스크롤 중 카드 위를 지나가고 (b) 고객 406px ·
   선생님 앱 폭 전체 · 관리자 406px로 역할마다 폭이 달랐다(선생님은 1280에서 x=-504로 화면 밖).
   1024px 이상에서는 같은 탭바를 헤더 아래 한 줄 내비로 세워 본문과 절대 겹치지 않게 한다.
   390 모바일은 기존 캡슐 하단 5탭 그대로다.
   --nav109-top(헤더 실제 높이)·--nav109-h(보이는 내비 높이)는 TT_NAV109가 재서 넣는다
   (역할마다 헤더가 60/64px로 다르고, 하위 화면에서는 내비가 숨는다). */
:root{--nav109-top:60px;--nav109-h:0px}
@media (min-width:1024px){
  :root{--nav109-h:52px}
  nav.tabbar[data-mode]{
    position:sticky!important;top:var(--nav109-top)!important;left:auto!important;right:auto!important;bottom:auto!important;
    transform:none!important;width:100%!important;max-width:none!important;height:auto!important;min-height:52px!important;
    margin:0!important;padding:6px 28px!important;border:0!important;border-bottom:1px solid var(--line-2)!important;
    border-radius:0!important;background:var(--surface-glass-strong)!important;
    -webkit-backdrop-filter:saturate(180%) blur(18px)!important;backdrop-filter:saturate(180%) blur(18px)!important;
    box-shadow:none!important;z-index:var(--z-header);
    display:grid;grid-auto-flow:column;grid-template-columns:none!important;grid-auto-columns:max-content;
    gap:6px;justify-content:start;align-items:center;
  }
  nav.tabbar[data-mode] .tabbtn{
    flex-direction:row!important;align-items:center!important;justify-content:center!important;gap:8px!important;
    height:40px!important;min-height:40px!important;width:auto!important;padding:0 14px!important;
    border-radius:var(--r-pill)!important;background:none!important;color:var(--ink-2)!important;
    font-size:calc(14px * var(--fs-scale))!important;font-weight:700!important;letter-spacing:-.01em;
  }
  nav.tabbar[data-mode] .tabbtn .tab-ico{width:auto!important;height:auto!important;display:inline-flex;align-items:center;background:none!important;border-radius:0!important}
  nav.tabbar[data-mode] .tabbtn .tab-ico svg{width:18px!important;height:18px!important;stroke-width:1.8!important;color:currentColor!important;stroke:currentColor!important}
  nav.tabbar[data-mode] .tabbtn.is-active,nav.tabbar[data-mode] .tabbtn[aria-selected="true"]{
    background:var(--ink)!important;color:var(--v7-white)!important;font-weight:800!important;
  }
  nav.tabbar[data-mode] .tabbtn.is-active .tab-ico,nav.tabbar[data-mode] .tabbtn.is-active .tab-ico svg,
  nav.tabbar[data-mode] .tabbtn[aria-selected="true"] .tab-ico,
  nav.tabbar[data-mode] .tabbtn[aria-selected="true"] .tab-ico svg{color:var(--v7-white)!important;stroke:var(--v7-white)!important}
  nav.tabbar[data-mode] .tab-ind{display:none!important}
  nav.tabbar[data-mode] .s88-badge{position:static;margin:0 0 0 -2px;min-width:6px;width:6px;height:6px;padding:0;box-shadow:none}
  /* 시트가 열려도 상단 내비는 제자리(가림막·시트가 위를 덮는다) — 흐려지며 사라지던 v108 규칙을 되돌린다 */
  body.sheet-open nav.tabbar:not(.a104-nav){opacity:1}
  /* 헤더 아래로 내려온 내비 높이만큼, 붙는 위치(top:78px)를 민다 */
  .tt46-col.is-sticky,#teacherSideCol,#teacherPane,#teacherPaneEmpty{top:calc(var(--nav109-top) + var(--nav109-h) + 8px)}
  #teacherSideCol,#teacherPane{max-height:calc(100vh - var(--nav109-top) - var(--nav109-h) - 96px)}
  #teacherMainCol>#teacherPane{top:calc(var(--nav109-top) + var(--nav109-h) + 12px);height:calc(100vh - var(--nav109-top) - var(--nav109-h) - 116px)}
}
/* 109 · 320×568 같은 작은 화면 — 시작 화면이 스크롤 없이 한 장에 들어오게(법적 고지까지).
   세로 660px 이하에서만: 히어로를 줄이고, 예약 카드의 제목 줄을 접고(같은 동작이 아래
   '방문 운동 예약' 칸에 있다), 바로가기 4칸을 아이콘+이름 한 줄로 낮춘다. 내용은 그대로다. */
@media (max-height:660px){
  .g94 .gate-inner{padding:calc(6px + env(safe-area-inset-top)) 14px calc(8px + env(safe-area-inset-bottom))}
  .g94 .g68-logo{width:32px;height:32px;border-radius:10px}
  .g94-hello{margin-top:8px}
  .g94-eyebrow{display:none}
  .g94-title{font-size:var(--fs-21);margin-top:0;line-height:1.2}
  .g94-sub{margin-top:4px;font-size:var(--fs-12)}
  .g94-book{margin-top:8px;padding:8px}
  .g94-book-head{display:none}
  .g94-cta{margin-top:0;height:46px}
  .g94-grid{margin-top:8px;gap:6px}
  .g94-q{flex-direction:row;align-items:center;gap:8px;min-height:44px;padding:6px 8px}
  .g94-q-ico{width:24px;height:24px;border-radius:8px;margin:0}
  .g94-q-ico .ic{width:14px;height:14px}
  .g94-q b{font-size:var(--fs-12h)}
  .g94-q span{display:none}
  .g94 .gate-trust92{margin-top:8px;font-size:var(--fs-10h);line-height:1.4}
  .g94 .gate-bottom{padding-top:6px}
  .g94-product{min-height:32px}
  .g94 .gate-legal{margin-top:6px;line-height:1.45}
}
"""
if "109. v109 · 데스크톱(1024+) 상단 헤더 내비게이션" not in t:
    anchor = ".d3-v-av{width:22px;height:22px;border-radius:50%;background:var(--v7-av-a);border:1px solid var(--v7-line-av);color:var(--v7-acc-strong);display:inline-flex;align-items:center;justify-content:center;flex:0 0 22px;font-size:calc(10.5px * var(--fs-scale));font-weight:800;letter-spacing:0;line-height:1}\n</style>"
    if anchor not in t:
        print("경고: CSS 앵커를 찾지 못함 — CSS 단계 건너뜀")
    else:
        t = t.replace(anchor, anchor[: -len("\n</style>")] + "\n" + CSS + "</style>", 1)
        applied.append("② CSS v109 층 추가")
else:
    applied.append("② 이미 적용됨")

# ---------------------------------------------------------------- ③ JS (헤더/내비 높이)
JS = """
<script>
/* 109. v109 · 상단 내비 위치 — 헤더 실제 높이를 재서 --nav109-top 에 넣는다.
   역할마다 헤더가 60/64px로 다르고(고객 홈 64 · 선생님·관리자 60), 하위 화면·예약 흐름에서는
   내비가 숨는다. 그때마다 다시 재서 sticky 위치(top)와 아래 화면들의 붙는 위치가 어긋나지 않게 한다. */
(function () {
  var R = document.documentElement, D = document, W = window;
  function sync() {
    try {
      var hdr = D.getElementById('appHeader'), hh = 0;
      if (hdr) { var c = W.getComputedStyle(hdr); if (!c || c.display !== 'none') hh = hdr.getBoundingClientRect().height; }
      R.style.setProperty('--nav109-top', Math.round(hh) + 'px');
      var best = 0;
      ['customer', 'therapist', 'admin'].forEach(function (m) {
        var b = D.querySelector('nav.tabbar[data-mode="' + m + '"]');
        if (!b) return;
        var r = b.getBoundingClientRect();
        if (r.height > 0 && r.width > 0) best = r.height;
      });
      R.style.setProperty('--nav109-h', Math.round(best) + 'px');
    } catch (e) {}
  }
  var raf = W.requestAnimationFrame || function (f) { return setTimeout(f, 16); };
  var pending = false;
  function later() { if (pending) return; pending = true; raf(function () { pending = false; sync(); }); }
  ['resize', 'orientationchange', 'load', 'ttokttok:role'].forEach(function (ev) { W.addEventListener(ev, later); });
  if (D.readyState === 'loading') D.addEventListener('DOMContentLoaded', later); else later();
  try { new MutationObserver(later).observe(D.body, { attributes: true, attributeFilter: ['class'] }); } catch (e) {}
  try {
    var h = D.getElementById('appHeader');
    if (h && W.ResizeObserver) new ResizeObserver(later).observe(h);
  } catch (e) {}
  setTimeout(later, 400);
  try { W.__ttokttokNav109 = { sync: sync }; } catch (e) {}
})();
</script>
</body>"""
if "__ttokttokNav109" not in t:
    t = t.replace("\n</body>\n</html>", JS + "\n</html>", 1)
    applied.append("③ JS TT_NAV109 추가")

# ---------------------------------------------------------------- ④ 버전
if '<meta name="app-version" content="v108">' in t:
    t = t.replace('<meta name="app-version" content="v108">', '<meta name="app-version" content="v109">')
    applied.append("④ meta v109")
t = t.replace("검증된 재활 선생님이 집으로 · 똑똑쌤 v108", "검증된 재활 선생님이 집으로 · 똑똑쌤 v109")
t = t.replace("똑똑쌤 v108 · 화면 표시와 알림 설정", "똑똑쌤 v109 · 화면 표시와 알림 설정")

# ---------------------------------------------------------------- ⑤ 스켈레톤 표
OLD = "      320: [182, 206, 295], 340: [182, 206, 295],"
NEW = "      320: [182, 206, 249], 340: [182, 206, 249],"
if OLD in t:
    t = t.replace(OLD, NEW)
    applied.append("⑤ 스켈레톤 320·340 아주 크게 295 → 249(3장 평균 226·295·226 실측)")

if t == orig:
    print("변경 없음")
else:
    TPL.write_text(t, encoding="utf-8")
    print("적용:", len(t), "chars")
for a in applied:
    print(" -", a)
