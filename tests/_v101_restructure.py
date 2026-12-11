#!/usr/bin/env python3
# v101 booking restructure: 예약 탭 = 달력, 단계 = 전체 화면 시트, 4단계 재배열
import re, pathlib
p = pathlib.Path('src/app.template.html')
s = p.read_text(encoding='utf-8')

# ---------- 1) 화면과 일지 사이 구간에서 예약 화면 전체를 뽑는다 ----------
sec_start = s.index('    <section class="screen" id="screen-booking" aria-label="예약">')
journal = s.index('    <!-- ================= 일지 (고객) ================= -->')
old = s[sec_start:journal]

# 위저드·완료·고지·안내 블록을 그대로 시트로 옮긴다
wiz_start = old.index('      <!-- v52 · 단계가 바뀌면 화면 낭독기에')
wiz_end = old.rindex('    </section>')
moved = old[wiz_start:wiz_end]

guest_start = old.index('      <!-- v86 · 비회원 예약 안내')
guest_end = old.index('      <!-- v68 · 전화 예약 카드는')
guest = old[guest_start:guest_end]

# ---------- 2) 새 예약 탭(달력) 마크업 ----------
screen = '''    <section class="screen" id="screen-booking" aria-label="예약">
      <!-- v101 · 예약 탭 = 달력 중심. 새 예약은 아래 고정 CTA → 전체 화면 단계 시트 -->
      <div class="page-head b101-head">
        <div class="b101-row">
          <h1>예약</h1>
          <button class="b101-new" type="button" id="bookNew101" aria-label="새 예약">
            <svg class="ic" aria-hidden="true"><use href="#i-plus"/></svg>
          </button>
        </div>
      </div>

      <section class="b101-cal" aria-label="방문 예약 달력">
        <div class="cal93-head">
          <button class="cal93-nav" type="button" id="bookCalPrev101" aria-label="이전 달">
            <svg class="ic" aria-hidden="true"><use href="#i-chev-l"/></svg>
          </button>
          <b class="cal93-title" id="bookCalTitle101">-</b>
          <button class="cal93-nav" type="button" id="bookCalNext101" aria-label="다음 달">
            <svg class="ic" aria-hidden="true"><use href="#i-chev-r"/></svg>
          </button>
          <button class="cal93-today" type="button" id="bookCalToday101">오늘</button>
        </div>
        <div class="cal93-legend">
          <span><i class="cal93-dot is-book"></i>예정</span>
          <span><i class="cal93-dot is-done"></i>완료</span>
          <span><i class="cal93-dot is-noshow"></i>노쇼</span>
        </div>
        <div class="cal93-week" aria-hidden="true">
          <span class="is-sun">일</span><span>월</span><span>화</span><span>수</span><span>목</span><span>금</span><span>토</span>
        </div>
        <div id="bookCalGrid101" role="grid" aria-label="방문 예약 달력"></div>
      </section>

      <div id="bookNext101" class="b101-next" hidden></div>
      <div id="bookDay101" class="b101-day"></div>

      <div class="b101-cta">
        <button class="btn btn-navy" type="button" id="bookCta101">방문 예약하기</button>
      </div>
    </section>

'''
s = s[:sec_start] + screen + s[journal:]

# ---------- 3) 시트 마크업 추가 (내 예약 시트 앞) ----------
sheet = '''<!-- v101 · 방문 예약 단계 시트 — 1주소 · 2증상·선생님 · 3날짜·시간 · 4결제·확인 -->
<div class="sheet-backdrop bsheet101" id="bookSheet101" role="dialog" aria-modal="true" aria-labelledby="bookSheetTitle101">
  <div class="bsheet101-in">
    <div class="bsheet101-head">
      <button class="bsheet101-x" type="button" data-book-close101 aria-label="닫기">
        <svg class="ic" aria-hidden="true"><use href="#i-x"/></svg>
      </button>
      <b id="bookSheetTitle101">방문 예약</b>
      <span class="b101-count" id="bookStepCount">1/4</span>
    </div>
    <div class="bk-progress" id="bookingStepper" role="group" aria-label="예약 진행">
      <p class="sr-only" id="bookStepLabel">예약 진행</p>
      <div class="bk-prog-bar" id="bkProgBar" role="progressbar" aria-valuemin="1" aria-valuemax="4" aria-valuenow="1" aria-label="예약 단계 진행률"><span id="bookingProgress"></span></div>
      <p class="b101-hint" id="bookStepHint">방문 정보를 입력해 주세요</p>
    </div>
    <div class="bsheet101-body" id="bookSheetBody101">
''' + guest + moved + '''    </div>
  </div>
</div>

'''
marker = '<!-- 내 예약 · 회차권 시트 -->'
s = s.replace(marker, sheet + marker, 1)

p.write_text(s, encoding='utf-8')
print('screen len', len(screen), 'sheet len', len(sheet), 'moved len', len(moved))
