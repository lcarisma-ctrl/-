#!/usr/bin/env python3
"""v113 · 앱(템플릿)에 넣은 수정 — CSS 정리(_css_prune_v113.py)와 분리해 두는 재적용 스크립트.

정리 전/후 화면을 같은 코드로 비교하려면 '정리만 안 한 빌드'가 필요하다.
  python3 tests/_v113_patch.py --from-head    # HEAD(v112) → v113 수정만 적용(정리 없음)
  python3 tests/_css_prune_v113.py --apply    # 그 위에 CSS 정리
"""
import subprocess
import sys
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TPL = os.path.join(ROOT, "src", "app.template.html")

OPS = [
    # 버전
    ('<meta name="app-version" content="v112">', '<meta name="app-version" content="v113">'),
    ('검증된 재활 선생님이 집으로 · 똑똑쌤 v112', '검증된 재활 선생님이 집으로 · 똑똑쌤 v113'),
    ('<p class="fine" id="setVer98">똑똑쌤 v112 · 화면 표시와 알림 설정은 이 기기에 저장돼요.</p>',
     '<p class="fine" id="setVer98">똑똑쌤 v113 · 화면 표시와 알림 설정은 이 기기에 저장돼요.</p>'),
    # (3)-① 아주 크게·좁은 폭에서 평점이 글자를 덮음
    ('#teacherList .t94c .rating{position:absolute;top:2px;right:38px;margin:0!important}',
     '#teacherList .t94c .rating{position:absolute;top:2px;right:38px;margin:0!important}\n'
     '/* v113 · 아주 크게·좁은 폭에서 평점이 이름·경력 글자를 덮었다 — 그 조건만 흐름 안 오른쪽 줄로 */\n'
     '@media(max-width:430px){ html[data-textsize="xl"] #teacherList .t94c .t-name, html[data-textsize="xl"] #teacherList .t94c .t-meta{padding-right:62px} }'),
    # 추천 선생님 레일 카드 — 글자 배율을 따라 넓힌다
    ('#teacherPick88Track .pick88-card{width:152px;padding:10px;',
     '/* v113 · 아주 크게에서 첫 빈자리 시각이 잘려 글자 배율을 따라 넓힌다 */\n'
     '#teacherPick88Track .pick88-card{width:calc(152px * var(--fs-scale));padding:10px;'),
    # (3)-③ 결제 시트 본문 바닥 여백
    ('.bsheet101-body{flex:1 1 auto;min-height:0;overflow-y:auto;padding:14px 20px 0}',
     '/* v113 · 바닥 여백 0에서 마지막 줄이 발에 1px 걸쳤다 */\n'
     '.bsheet101-body{flex:1 1 auto;min-height:0;overflow-y:auto;padding:14px 20px 14px}'),
    # (3)-② 단계를 그릴 때마다 가운뎃점 규칙 적용
    ("""    try { window.scrollTo({ top: 0, behavior: 'smooth' }); }
    catch (err) { window.scrollTo(0, 0); }
  }""",
     """    try { window.scrollTo({ top: 0, behavior: 'smooth' }); }
    catch (err) { window.scrollTo(0, 0); }
    /* v113 · 단계를 그릴 때 새로 생긴 가운뎃점 문구에도 같은 규칙을 적용한다 */
    try { if (window.__ttokttokGlueDots) window.__ttokttokGlueDots(document.getElementById('bookSheet101') || document); } catch (eDot113) {}
  }"""),
    # 홈 방문 추가 카드 — 가운뎃점 덩어리를 .nw로(v76 규칙)
    ("'<b>방문 추가 예약</b><span>원하는 날짜·시간으로</span></button>';",
     "'<b>방문 추가 예약</b><span>원하는 <span class=\"nw\">날짜·시간으로</span></span></button>';"),
    # 스켈레톤 표 — 좁은 폭 아주 크게 카드 높이
    ('''      320: [182, 206, 295], 340: [182, 206, 226], 360: [171, 187, 226], 375: [171, 187, 205],
      390: [171, 187, 205], 414: [171, 187, 205], 430: [171, 187, 205], 768: [171, 187, 205],''',
     '''      /* v113: 좁은 폭 아주 크게는 평점 자리를 비워 두어 이름·경력이 먼저 접힌다 — 320 347 · 340 257 · 360~414 226 */
      320: [182, 206, 301], 340: [182, 206, 257], 360: [171, 187, 226], 375: [171, 187, 226],
      390: [171, 187, 226], 414: [171, 187, 226], 430: [171, 187, 219], 768: [171, 187, 205],'''),
    # 긴 이력 주석 압축(CSS 길이) — 규칙과 이유는 남긴다
    ('''/* 110 · 시작 화면 높이 수납 — 세로 800px 이하(아이폰 SE/8 375×667, 작은 노트북 1024×768)에서도
   스크롤 없이 첫 화면 한 장. v109는 660px 이하(320×568)에만 압축을 걸어 375×667·1024×768이
   각각 816px·809px로 넘쳤다. 세로 길이에 따라 세 단계로 나눠 **내용은 그대로 두고 여백·카드 높이만**
   줄인다(특허·사업자·법적 고지는 글자를 키우지 않고 그대로 남긴다).
   단계 순서가 중요하다 — 아래로 갈수록 세게 잡아야 작은 화면에서 앞 단계를 덮는다. */''',
     '''/* 110 · 시작 화면 높이 수납 — 세로 800px 이하에서도 스크롤 없이 한 장. 여백·카드 높이만 줄이고
   내용(특허·사업자·법적 고지)은 그대로 둔다. 아래로 갈수록 세게 잡아 작은 화면에서 앞 단계를 덮는다. */'''),
    ('''/* 111 · PC(넓은 화면) 예약 단계 시트 — 시트는 뷰포트와 상관없이 폭 430px다.
   ① v77·v78의 '768px 이상 회차권 두 열' 규칙이 시트 안에도 걸려 카드가 173px로 쪼개지고
      설명이 한 글자씩 세로로 서고 이름·금액이 겹쳤다(규칙은 위에서 없앴다 — 한 열이 기본).
   ② 합계 바는 1024px부터 max-width 760px로 시트(430px)보다 넓게 떠 시트를 덮었다.
      시트 폭에 맞춰 390px로 줄이고, 발(56px 버튼 줄) 위 12px에 앉힌다. */''',
     '''/* 111 · PC에서도 예약 시트는 폭 430px — 시트 안은 언제나 한 열이고, 합계 바는 시트 폭(390)으로
   줄여 발(버튼 줄) 위 12px에 앉힌다. 뷰포트 기준 두 열·760px 규칙이 시트 안에 걸리면 안 된다. */'''),
    ('''/* v111 · v77·v78의 '768px 이상 회차권 두 열' 규칙은 v101에서 회차권 목록이 예약 단계 시트(폭 430px) 안으로
   들어오면서 없어졌다. 뷰포트가 넓어도 시트는 430px이라 두 열이 되면 카드가 173px로 쪼개져 설명이 한 글자씩
   세로로 서고 이름·금액이 겹쳤다 → 시트 안에서는 언제나 한 열(기본 block)이다. */''',
     '''/* v111 · 회차권 목록이 시트(430px) 안에 들어온 뒤로는 뷰포트가 넓어도 한 열이 기본이다
   (두 열이면 카드 173px로 쪼개져 설명이 세로로 서고 이름·금액이 겹쳤다). */'''),
    ("""/* 110 · 데스크톱 찾기 상세 열 높이 — v109는 top:내비+4 · height:100vh-내비-108 이라
   1280×768에서 열이 535px에서 끝나 화면 아래 104px을 비웠다(내부 스크롤이 잦았다).
   열을 화면 바닥 12px까지 내려 열고, 낮은 노트북(≤820px)에서는 안쪽 여백·구역 사이도 줄인다. */""",
     """/* 110 · 데스크톱 찾기 상세 열은 화면 바닥 12px까지. 낮은 노트북(≤820px)은 여백·구역 사이도 줄인다. */"""),
    ("""/* v107 · 1280·1024 찾기 왼쪽 패널: [목록|내 주변]·[가까운 순|추천 순]이 좁은 폭에서 줄바꿈되며 아래 '전국' 줄과 겹쳤다.
   패널 안 조작 줄은 칸 폭을 줄이지 않고(자연 폭) 줄 단위로만 내려가게 한다 — 찜 버튼은 다음 줄로. */""",
     """/* v107 · 찾기 왼쪽 패널 조작 줄은 자연 폭으로 줄 단위로만 내려간다(줄바꿈이 '전국' 줄과 겹치던 것). */"""),
    ("""/* 109. v109 · 데스크톱(1024+)은 하단 캡슐 탭바 대신 헤더 아래 한 줄 내비로 — 3역할 통일(폭·규격 동일).
   390 모바일은 기존 하단 5탭. --nav109-top/h는 TT_NAV109가 헤더·내비 높이를 재서 넣는다. */""",
     """/* 109 · 1024+는 헤더 아래 한 줄 내비(3역할 통일), 390은 하단 5탭. --nav109-top/h는 TT_NAV109가 잰다. */"""),
]



def main():
    if "--from-head" in sys.argv:
        subprocess.run(["git", "checkout", "--", "src/app.template.html"], cwd=ROOT, check=True)
    t = open(TPL, encoding="utf-8").read()
    done = 0
    for old, new in OPS:
        if new in t:
            continue
        if old not in t:
            print("MISS:", old[:60])
            continue
        t = t.replace(old, new, 1)
        done += 1
    open(TPL, "w", encoding="utf-8").write(t)
    print("적용 %d곳" % done)


if __name__ == "__main__":
    main()
