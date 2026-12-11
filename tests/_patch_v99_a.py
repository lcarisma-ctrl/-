import re, sys, pathlib
p = pathlib.Path('/workspace/work/ttokttok-v80/src/app.template.html')
s = p.read_text(encoding='utf-8')
orig = s

# ── 1) 홈(homeSimple81) 블록을 3단 구조로 다시 쓴다 ──────────────────
start = '      <!-- v81 · 첫 화면 다이어트'
end = '      <div class="home-body" id="homeBody81">'
i = s.index(start); j = s.index(end)
old_home = s[i:j]


def grab(marker):
    a = old_home.index(marker)
    b = old_home.index('</section>', a) + len('</section>')
    return old_home[a:b]


split = grab('<section class="h82-split"')
cmp_ = grab('<section class="h84-cmp"')
near = grab('<section class="h82-near"')
carousel = grab('<section class="h81-carousel"')

reviews_a = old_home.index('<!-- v87 · 실제 후기')
reviews_b = old_home.index('</section>', old_home.index('<section class="h87-rev"')) + len('</section>')
reviews = old_home[old_home.index('<section class="h87-rev"'):reviews_b]

strip = lambda t: '\n'.join(l[2:] if l.startswith('  ') else l for l in t.split('\n'))

new_home = '''      <!-- v99 · 홈은 3단만 — ① 안심·면허·회차권 배너(가로) ② 예약 CTA 하나 ③ 보조 카드 두 장.
           긴 안내·비교표·우리동네·내 요약·10회권 버튼은 '자세히 보기'(home-body)나 배너·마이페이지로 옮겼다.
           (2026-12-11 12:58 "환자 홈화면 진짜 뒤죽박죽" → "최대한 토스·애플답게") -->
      <div id="homeSimple81" hidden>
        <section class="hs97" id="hs97" aria-label="안심하고 받으세요">
          <div class="hs97-track" id="hs97Track"></div>
          <div class="hs97-dots" id="hs97Dots" role="tablist" aria-label="안내 카드"></div>
        </section>

        <div class="h99-act">
          <button class="btn btn-navy h81-cta hs97-cta" type="button" data-book="eval">방문 재활 예약하기</button>
          <!-- v94 · 가격은 첫 화면에서 빼고 상품 안내 페이지에서만 보여 준다. -->
          <p class="h81-sub h94-sub">첫 방문 1:1 평가 무료 · 회당 60분 방문</p>

          <!-- v99 · 바로가기는 두 장만 — 선생님 찾기 · 내 예약·10회권 -->
          <nav class="h81-quick h94-quick h99-pair" aria-label="바로 가기">
            <button class="h81-q" type="button" data-go="teachers">
              <span class="h81-q-ico" aria-hidden="true"><svg class="ic"><use href="#i-search"/></svg></span>
              <span class="h81-q-t">선생님 찾기</span>
              <span class="h81-q-d">면허·경력 보고 고르기</span>
            </button>
            <button class="h81-q" type="button" data-go="booking">
              <span class="h81-q-ico" aria-hidden="true"><svg class="ic"><use href="#i-ticket"/></svg></span>
              <span class="h81-q-t">내 예약·10회권</span>
              <span class="h81-q-d">잔여 회차·결제 내역</span>
            </button>
          </nav>
        </div>

        ''' + reviews + '''

        <button class="h81-more" type="button" id="h81More">이용 안내 · 선생님 더 보기</button>
      </div>
'''
s = s[:i] + new_home + s[j:]

# ── 2) 옮겨 둔 홈 블록을 '자세히 보기'(homeBody81) 끝에 붙인다 ─────────
anchor = '        <p class="home-fine">전국 방문 · 지역별 매칭 여부 안내 · 면허 검증 · 이동비 없음</p>'
if anchor not in s:
    anchor = '        <p class="home-fine">'
    # fall back: find the paragraph that starts with 전국 방문 inside home body
    m = re.search(r'        <p class="home-fine">[^\n]*</p>\n', s)
    anchor = m.group(0).rstrip('\n')
assert s.count(anchor) == 1, s.count(anchor)
moved = ('\n        <!-- v99 · 첫 화면에서 내린 안내 — 자세히 보기에서만 펼친다 -->\n'
         + strip(split) + '\n\n' + strip(cmp_) + '\n\n' + strip(near) + '\n\n' + strip(carousel) + '\n')
s = s.replace(anchor, moved + anchor, 1)

# ── 3) 선생님 찾기 상단 슬림화 ───────────────────────────────────────
# 3-1) 두 줄 설명 제거
desc = '        <p>어떤 전문가를 찾으세요? 지역·증상으로 찾고, 카드에서 바로 예약하세요.</p>\n'
assert s.count(desc) == 1
s = s.replace(desc, '', 1)

# 3-2) '전문분야' 라벨 제거
catlabel = '      <p class="rail-label" id="railLabelCat" aria-hidden="true">전문분야</p>\n'
assert s.count(catlabel) == 1
s = s.replace(catlabel, '', 1)

# 3-3) GPS 줄·신뢰 지표 띠를 목록 아래로 내린다
def cut(marker, closer='</div>'):
    a = s.index(marker)
    # find end of this element: count nested divs
    depth = 0
    k = a
    while True:
        m = re.search(r'<div\b|</div>', s[k:])
        if not m:
            raise SystemExit('no closer for ' + marker)
        tok = m.group(0)
        k += m.end()
        depth += 1 if tok.startswith('<div') else -1
        if depth == 0:
            return s[a:k]

gps = cut('      <div class="gps-bar is-off t94-gps" id="gpsBar"')
s = s.replace(gps, '', 1)
trust = cut('      <div class="trust-strip t94-trust" id="trustStrip"')
s = s.replace(trust, '', 1)

fine_anchor = '      <p class="fine t94-fine">* 시연용 예시 프로필이에요.'
assert s.count(fine_anchor) == 1
s = s.replace(fine_anchor, '      <!-- v99 · 통계 띠·위치 줄은 첫 화면에서 내리고 목록 아래로 — 첫 카드가 먼저 보이게 -->\n'
              + strip(strip(trust)) + '\n' + strip(strip(gps)) + '\n' + fine_anchor, 1)

# 3-4) '왜 이 선생님인지' 박스는 목록 뒤로
why_line = '      <div class="card why-card" id="whyPickCard" hidden></div>\n'
assert s.count(why_line) == 1
s = s.replace(why_line, '', 1)
more_anchor = '      <!-- v47 · 1280px에서 프로필을 아직 고르지 않았을 때'
assert s.count(more_anchor) == 1
s = s.replace(more_anchor, '      <!-- v99 · 왜 이 선생님인지 — 첫 화면이 아니라 목록 아래 접힌 카드 -->\n'
              + '      <div class="card why-card" id="whyPickCard" hidden></div>\n' + more_anchor, 1)

# 3-5) 두 줄 철학 문구 제거(브랜드 문구는 상품·이용안내에 남는다)
phil = '      <p class="cond97-phil" id="cond97Phil">여러 곳에서 활동하는 <b>검증된 선생님</b>을 보호자가 직접 보고 고르세요. 불필요한 중개 거품은 줄이고 단가는 합리적으로.</p>\n'
assert s.count(phil) == 1
s = s.replace(phil, '', 1)

p.write_text(s, encoding='utf-8')
print('ok', len(orig), '->', len(s))
