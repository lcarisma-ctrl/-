#!/usr/bin/env python3
# v101 · 4단계 재배열 — 1 주소 / 2 증상·선생님 / 3 날짜·시간 / 4 결제·확인
import pathlib
p = pathlib.Path('src/app.template.html')
s = p.read_text(encoding='utf-8')

a = s.index('        <!-- step 1 -->')
b = s.index('        <!-- step 4 -->')
old_step4_start = b
# step 4 inner: from after the step-4 title lines to before <!-- done -->
c = s.index('      <!-- done -->')
step4 = s[b:c]
# slice off the outer div open and closing (keep inner content)
# 현재 step4: <div class="wstep" id="wstep-4"> ... </div>\n\n
inner_start = step4.index('>') + 1
inner = step4[inner_start:step4.rstrip().rindex('</div>')]
# step4 안의 '이전 단계' 버튼은 그대로 두고, 상품(회차권) 카드를 맨 위에 붙인다.

steps = '''        <!-- step 1 · 주소 하나만 (v101) -->
        <div class="wstep is-active" id="wstep-1">
          <p class="fine fw-700" id="rebookBanner" role="status" style="margin:0 0 8px;padding:9px 12px;border-radius:10px;background:var(--tint-blue);color:var(--ink-navy-5)" hidden></p>
          <p class="wstep-title">어디로 가나요?</p>
          <p class="wstep-sub">집에서 받으실 주소를 알려 주세요.</p>

          <section class="b101-card" aria-labelledby="b101AddrT">
            <div class="b101-card-h">
              <b id="b101AddrT">방문 주소 <span class="req-mark">*</span></b>
              <span class="b101-cap">동·호수까지 적어 주세요</span>
            </div>
            <div class="b101-addr-actions">
              <button class="btn btn-outline" type="button" id="addrSearch97">
                <svg class="ic" aria-hidden="true"><use href="#i-search"/></svg>주소 검색
              </button>
              <button class="btn btn-ghost" type="button" id="addrGeo101">
                <svg class="ic" aria-hidden="true"><use href="#i-map-pin"/></svg>현재 위치로 찾기
              </button>
            </div>
            <div class="b101-saved" id="addrSaved101" role="group" aria-label="저장된 장소" hidden></div>
            <!-- 주소 검색 결과로 시·도·시군구는 읽기 전용 한 줄에만 보인다(같은 값을 두 번 고르지 않게) -->
            <p class="b101-region" id="bookRegionLine101" hidden><b id="bookRegionProv101"></b><span id="bookRegionDist101"></span></p>
            <div class="field b101-addrfield" id="f-bookAddress">
              <label for="bookAddress" class="sr-only">방문 주소</label>
              <input class="input b101-input" id="bookAddress" type="text" placeholder="주소 검색을 누르면 바로 채워져요" autocomplete="street-address" enterkeyhint="next">
              <p class="err">방문 주소를 입력해 주세요. (동·호수 포함)</p>
            </div>
            <!-- v101 · 시·도/시군구는 주소 검색 결과·기존 흐름이 그대로 쓰도록 숨은 값으로만 둔다 -->
            <div class="b101-legacy">
              <select id="bookProvince"><option value="">시·도</option></select>
              <select id="bookDistrict" disabled><option value="">시·군·구</option></select>
            </div>
            <div class="scope-note" id="bookScopeNote" role="status" aria-live="polite" hidden>
              <p class="scope-note-t"><b id="bookScopeTitle">지역 매칭 상태를 확인해 드려요</b><span id="bookScopeDesc">지역을 고르면 바로 매칭 가능한지 알려드려요.</span></p>
              <button class="btn btn-outline btn-sm" type="button" id="bookScopeNotify">오픈 알림 받기</button>
            </div>
            <details class="b101-mapfold">
              <summary>지도에서 위치 보기</summary>
              <div class="addr97-map" id="addrMap97" role="img" aria-label="고른 주소 위치" hidden></div>
              <p class="addr97-note" id="addr97Note" hidden></p>
            </details>
          </section>
          <div class="wiz-nav">
            <button class="btn btn-navy" type="button" data-next="1">다음</button>
          </div>
        </div>

        <!-- step 2 · 증상·선생님 -->
        <div class="wstep" id="wstep-2">
          <p class="wstep-title">어떤 도움이 필요하세요?</p>
          <p class="wstep-sub">불편한 곳을 고르면 맞는 선생님을 추천해 드려요.</p>

          <section class="b101-card" aria-labelledby="b101SymT">
            <div class="b101-card-h">
              <b id="b101SymT">불편한 곳 <span class="req-mark">*</span></b>
              <span class="b101-cap">여러 개 선택 가능</span>
            </div>
            <div class="field mb-0" id="f-bookSyms">
              <div class="sym-chips" id="bookSyms">
                <button type="button" class="pick" data-val="허리·디스크">허리·디스크</button>
                <button type="button" class="pick" data-val="어깨·목 통증">어깨·목 통증</button>
                <button type="button" class="pick" data-val="무릎·관절 수술 후">무릎·관절 수술 후</button>
                <button type="button" class="pick" data-val="스포츠·정형 재활">스포츠·정형 재활</button>
                <button type="button" class="pick" data-val="뇌졸중·신경계 재활">뇌졸중·신경계 재활</button>
                <button type="button" class="pick" data-val="기타">기타</button>
              </div>
              <p class="err">불편한 부위를 하나 이상 선택해 주세요.</p>
            </div>
          </section>

          <section class="b101-card" aria-labelledby="b101TeacherT">
            <div class="b101-card-h">
              <b id="b101TeacherT">담당 선생님</b>
              <span class="b101-cap">비워 두면 가장 맞는 선생님을 배정해요</span>
            </div>
            <div class="field mb-0">
              <label for="bookTeacher" class="sr-only">담당 선생님</label>
              <button class="b101-selectrow" type="button" id="bookTeacherRow101" aria-haspopup="listbox" aria-controls="bookTeacherSheet101">
                <span id="bookTeacherLabel101">추천 배정</span>
                <svg class="ic" aria-hidden="true"><use href="#i-chev-d"/></svg>
              </button>
              <select id="bookTeacher" class="b101-legacy"><option value="">추천 배정</option></select>
            </div>
          </section>
          <div class="wiz-nav">
            <button class="btn btn-back" type="button" data-back="2">이전</button>
            <button class="btn btn-navy" type="button" data-next="2">다음</button>
          </div>
        </div>

        <!-- step 3 · 날짜·시간 -->
        <div class="wstep" id="wstep-3">
          <p class="wstep-title">언제 갈까요?</p>
          <p class="wstep-sub">1회 60분 · 예약 후 채팅으로 조정할 수 있어요.</p>
          <div class="scope-note" id="book2Scope" role="status" aria-live="polite" hidden>
            <p class="scope-note-t"><b id="book2ScopeTitle">지역 선생님을 확인하고 있어요</b><span id="book2ScopeDesc"></span></p>
          </div>
          <p class="wstep-sub fw-600" id="slotHint" style="margin:-6px 0 9px;color:var(--ink-3)"></p>
          <div class="card" style="padding:12px 14px 10px">
            <div class="dates" id="bookDates" role="tablist" aria-label="방문 날짜"></div>
            <div class="slots" id="bookSlots" role="tablist" aria-label="방문 시간"></div>
          </div>
          <p class="fine">* 일요일 휴무 · 회색 시간은 마감</p>
          <div class="wiz-nav">
            <button class="btn btn-back" type="button" data-back="3">이전</button>
            <button class="btn btn-navy" type="button" data-next="3">다음</button>
          </div>
        </div>

        <!-- step 4 · 결제·확인 (상품 선택 포함) -->
        <div class="wstep" id="wstep-4">
          <p class="wstep-title">확인하고 결제</p>
          <p class="wstep-sub">방문 정보와 금액을 한 번 더 확인해 주세요.</p>

          <section class="b101-card" aria-labelledby="b101PassT">
            <div class="b101-card-h">
              <b id="b101PassT">상품 선택</b>
              <span class="sec-link-wrap"><button class="sec-link" type="button" data-open-rules>요금·이용 규칙</button></span>
            </div>
            <div id="passList"></div>
            <div class="coupon-pick" id="couponPick" hidden>
              <div class="cp-head">
                <p class="cp-title">쿠폰 사용</p>
                <span class="cp-sub">고르면 총액에서 바로 빠져요</span>
              </div>
              <div class="coupon-chips" id="couponChips" role="group" aria-label="쿠폰 선택"></div>
            </div>
            <p class="b101-passnote">결제한 회차권은 내 정보 &gt; 보유 회차권에 저장되고, 방문마다 1회씩 차감돼요. · 첫 평가 무료</p>
          </section>
''' + inner + '''        </div>

'''
s = s[:a] + steps + s[c:]
p.write_text(s, encoding='utf-8')
print('ok', len(steps))
