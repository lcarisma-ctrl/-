#!/usr/bin/env python3
# v101 · 예약 탭 달력·단계 시트 JS + 선생님 고르기 시트
import pathlib
p = pathlib.Path('src/app.template.html')
s = p.read_text(encoding='utf-8')

anchor = "  /* v101 · 저장된 장소 — 마지막으로 예약한 주소를 한 번에 다시 채운다(기기에만). */"
js = r'''  /* ═════ v101 · 예약 탭 달력 + 전체 화면 단계 시트 ═════
     예약 탭 = 달력(예약 점) + 다음 예약 + 고른 날 카드. 새 예약은 하단 CTA → 단계 시트. */
  var bcal101 = { y: 0, m: 0, sel: '' };
  function bpad2(n) { return (n < 10 ? '0' : '') + n; }
  function bcalInit() {
    if (bcal101.y) return;
    var t = String(TtModel.todayIsoKst()).split('-');
    bcal101.y = Number(t[0]); bcal101.m = Number(t[1]); bcal101.sel = TtModel.todayIsoKst();
  }
  function bcalStatus(b) {
    var st = TtModel.reservationStatus(b && b.status);
    if (st === 'completed') return 'done';
    if (st === 'no_show') return 'noshow';
    if (st === 'canceled') return 'canceled';
    return 'up';
  }
  function bcalOn(iso) {
    return (account.bookings || []).filter(function (b) {
      return b && String(b.dateIso || '').slice(0, 10) === iso;
    }).sort(function (a, b) { return String(a.time || '').localeCompare(String(b.time || '')); });
  }
  function bcalNextBooking() {
    var today = TtModel.todayIsoKst();
    var list = (account.bookings || []).filter(function (b) {
      var k = bcalStatus(b);
      return k === 'up' && String(b.dateIso || '').slice(0, 10) >= today;
    }).sort(function (a, b) { return String(a.dateIso + a.time).localeCompare(String(b.dateIso + b.time)); });
    return list[0] || null;
  }
  function bcalStatusLabel(k) {
    return k === 'done' ? '방문 완료' : (k === 'noshow' ? '노쇼' : (k === 'canceled' ? '취소' : '예정'));
  }
  function bcalTeacherLine(b) {
    var t = null;
    try { t = b.teacherId ? teacherById(b.teacherId) : null; } catch (e) { t = null; }
    var name = (b.teacher || '').replace(' 선생님', '');
    var lic = t && t.license ? t.license : '';
    return { name: name || '추천 배정', license: lic, demo: !b.teacherId || !t || !!(t && t.demoSeed) };
  }
  function bcalCardHtml(b, compact) {
    var k = bcalStatus(b);
    var tl = bcalTeacherLine(b);
    var addr = String(b.address || b.region || '').replace(/\s+/g, ' ').trim();
    var detail = String(b.addrDetail || '').trim();
    var line = (addr + (detail ? ' ' + detail : '')).trim();
    return '<article class="b101-bk is-' + k + '" data-b101-bk="' + esc(b.no || '') + '">' +
      '<button class="b101-bk-main" type="button" data-visit="' + esc(b.no || '') + '">' +
        '<span class="b101-bk-time">' + esc(b.time || '') + '</span>' +
        '<span class="b101-bk-body">' +
          '<span class="b101-bk-t"><b>' + esc(tl.name) + '</b>' +
            (tl.license ? '<em class="b101-lic">' + esc(tl.license) + '</em>' : '') +
            (tl.demo ? '<em class="b101-demo">예시</em>' : '') +
          '</span>' +
          '<span class="b101-bk-addr">' + esc(line || '주소 미정') + '</span>' +
        '</span>' +
        '<span class="b101-bk-st is-' + k + '">' + bcalStatusLabel(k) + '</span>' +
      '</button>' +
      (compact ? '' : '<div class="b101-bk-btns">' +
        '<button class="btn btn-outline" type="button" data-manage="' + esc(b.no || '') + '">변경·상세</button>' +
        (k === 'up' ? '<button class="btn btn-ghost" type="button" data-manage-cancel="' + esc(b.no || '') + '">취소</button>' : '') +
        (k === 'done' ? '<button class="btn btn-ghost" type="button" data-go="journal">일지 보기</button>' : '') +
      '</div>') +
    '</article>';
  }
  function renderBookNext101() {
    var box = $('#bookNext101');
    if (!box) return;
    var nb = bcalNextBooking();
    if (!nb) { box.hidden = true; box.innerHTML = ''; return; }
    box.hidden = false;
    var tl = bcalTeacherLine(nb);
    var d = String(nb.date || '') + ' (' + String(nb.day || '') + ')';
    box.innerHTML = '<p class="b101-next-k">다음 예약</p>' +
      '<button class="b101-next-card" type="button" data-visit="' + esc(nb.no || '') + '">' +
        '<span class="b101-next-when"><b>' + esc(d) + '</b><span>' + esc(nb.time || '') + '</span></span>' +
        '<span class="b101-next-who"><b>' + esc(tl.name) + '</b><span>' + esc(String(nb.region || '')) + '</span></span>' +
        '<svg class="ic" aria-hidden="true"><use href="#i-chev-r"/></svg>' +
      '</button>';
  }
  function renderBookDay101() {
    var box = $('#bookDay101');
    if (!box) return;
    bcalInit();
    var iso = bcal101.sel;
    if (!iso) { box.innerHTML = ''; return; }
    var list = bcalOn(iso);
    var d = new Date(iso + 'T00:00:00');
    var head = (d.getMonth() + 1) + '월 ' + d.getDate() + '일 ' + TtModel.weekdayOf(iso) + '요일';
    box.innerHTML = '<p class="b101-day-k">' + esc(head) + (list.length ? ' · ' + list.length + '건' : '') + '</p>' +
      (list.length
        ? list.map(function (b) { return bcalCardHtml(b, false); }).join('')
        : '<div class="b101-day-empty"><p>이 날은 예약이 없어요.</p>' +
          '<button class="btn btn-outline" type="button" id="bookDayCta101">방문 예약하기</button></div>');
  }
  function renderBookCal101() {
    var grid = $('#bookCalGrid101');
    if (!grid) return;
    bcalInit();
    var title = $('#bookCalTitle101');
    if (title) title.textContent = bcal101.y + '년 ' + bcal101.m + '월';
    var y = bcal101.y, m = bcal101.m;
    var startPad = new Date(y, m - 1, 1).getDay();
    var days = new Date(y, m, 0).getDate();
    var rows = Math.ceil((startPad + days) / 7);
    var today = TtModel.todayIsoKst();
    var html = '';
    for (var r = 0; r < rows; r++) {
      html += '<div class="cal93-row" role="row">';
      for (var c = 0; c < 7; c++) {
        var idx = r * 7 + c;
        var dayNum = idx - startPad + 1;
        if (dayNum < 1 || dayNum > days) { html += '<div class="cal93-day is-out" role="gridcell" aria-disabled="true"></div>'; continue; }
        var iso = y + '-' + bpad2(m) + '-' + bpad2(dayNum);
        var list = bcalOn(iso);
        var dots = '';
        var hasUp = false, hasDone = false, hasNo = false;
        list.forEach(function (b) {
          var k = bcalStatus(b);
          if (k === 'up') hasUp = true; else if (k === 'done') hasDone = true; else if (k === 'noshow') hasNo = true;
        });
        if (hasUp) dots += '<i class="is-book"></i>';
        if (hasDone) dots += '<i class="is-done"></i>';
        if (hasNo) dots += '<i class="is-noshow"></i>';
        var isToday = iso === today;
        var aria = (m) + '월 ' + dayNum + '일 ' + TtModel.weekdayOf(iso) + '요일' + (list.length ? ', 예약 ' + list.length + '건' : ', 예약 없음');
        html += '<div class="cal93-day' + (isToday ? ' is-today' : '') + (bcal101.sel === iso ? ' is-sel' : '') + '" role="gridcell" tabindex="' + (bcal101.sel === iso ? '0' : '-1') + '"' +
          ' data-bcal-day="' + iso + '" aria-selected="' + (bcal101.sel === iso) + '" aria-label="' + esc(aria) + '">' +
          '<em>' + dayNum + '</em><span class="cal93-dots" aria-hidden="true">' + dots + '</span>' +
        '</div>';
      }
      html += '</div>';
    }
    grid.innerHTML = html;
    renderBookNext101();
    renderBookDay101();
  }
  function bcalShift(delta) {
    bcalInit();
    var m = bcal101.m + delta, y = bcal101.y;
    if (m < 1) { m = 12; y -= 1; } else if (m > 12) { m = 1; y += 1; }
    bcal101.y = y; bcal101.m = m;
    renderBookCal101();
  }
  function openBookFlow101() {
    var sheet = $('#bookSheet101');
    if (!sheet) return;
    if (sheet.classList.contains('is-open')) return;
    sheet.classList.add('is-open');
    document.body.classList.add('bookflow101');
    showTab('booking', false);
    goStep(bk.step || 1);
    setTimeout(function () { var sb = $('#bookSheetBody101'); if (sb) sb.scrollTop = 0; }, 30);
  }
  function closeBookFlow101() {
    var sheet = $('#bookSheet101');
    if (!sheet) return;
    sheet.classList.remove('is-open');
    document.body.classList.remove('bookflow101');
    try { renderBookCal101(); } catch (e) {}
  }
  document.addEventListener('click', function (e) {
    var t = e.target;
    if (!t || !t.closest) return;
    if (t.closest('[data-book-close101]') || t.id === 'bookSheet101') { e.preventDefault(); closeBookFlow101(); return; }
    if (t.closest('#bookCta101') || t.closest('#bookNew101') || t.closest('#bookDayCta101')) {
      e.preventDefault(); startBooking({ passId: freeAssessmentOpen() ? 'eval' : 'p1' }); return;
    }
    var day = t.closest('[data-bcal-day]');
    if (day) { bcal101.sel = day.getAttribute('data-bcal-day'); renderBookCal101(); return; }
    if (t.closest('#bookCalPrev101')) { e.preventDefault(); bcalShift(-1); return; }
    if (t.closest('#bookCalNext101')) { e.preventDefault(); bcalShift(1); return; }
    if (t.closest('#bookCalToday101')) { bcalInit(); bcal101.sel = TtModel.todayIsoKst(); var tt = bcal101.sel.split('-'); bcal101.y = +tt[0]; bcal101.m = +tt[1]; renderBookCal101(); return; }
    if (t.closest('#addrGeo101')) { e.preventDefault(); bcalGeo101(); return; }
    if (t.closest('#bookTeacherRow101')) { e.preventDefault(); openTeacherPick101(); return; }
    if (t.closest('[data-tp101]')) {
      e.preventDefault();
      var id = t.getAttribute('data-tp101') || '';
      bookTeacher.value = id;
      try { bookTeacher.dispatchEvent(new Event('change', { bubbles: true })); } catch (er) {}
      var lab = $('#bookTeacherLabel101');
      if (lab) {
        var tt2 = id ? teacherById(id) : null;
        lab.textContent = tt2 ? tt2.name + ' ' + (tt2.license || '') : '추천 배정';
      }
      closeSheetEl('#bookTeacherSheet101');
      return;
    }
    if (t.closest('[data-tpick-close101]') || t.id === 'bookTeacherSheet101') { e.preventDefault(); closeSheetEl('#bookTeacherSheet101'); return; }
  });
  function openTeacherPick101() {
    var body = $('#bookTeacherList101');
    if (body) {
      var cur = bookTeacher.value || '';
      body.innerHTML = '<button class="b101-pick' + (!cur ? ' is-on' : '') + '" type="button" data-tp101=""><b>추천 배정</b><span>가장 맞는 선생님을 배정해 드려요</span></button>' +
        teachers.map(function (t) {
          return '<button class="b101-pick' + (cur === t.id ? ' is-on' : '') + '" type="button" data-tp101="' + esc(t.id) + '"><b>' + esc(t.name) + '</b><span>' + esc((t.license || '') + ' · ' + (t.regions || '')) + '</span></button>';
        }).join('');
    }
    var sheet = $('#bookTeacherSheet101');
    if (sheet) sheet.classList.add('is-open');
  }
  function bcalGeo101() {
    var done = function (lat, lng) {
      try {
        if (!window.kakao || !window.kakao.maps || !window.kakao.maps.services) { toast('지도 준비 중이에요. 주소 검색을 이용해 주세요.'); return; }
        var geocoder = new window.kakao.maps.services.Geocoder();
        geocoder.coord2Address(lng, lat, function (result, status) {
          if (status !== window.kakao.maps.services.Status.OK || !result || !result.length) { toast('현재 위치의 주소를 찾지 못했어요.'); return; }
          var road = result[0].roadAddress && result[0].roadAddress.addressName;
          var jibun = result[0].address && result[0].address.addressName;
          var inp = $('#bookAddress');
          if (inp) { inp.value = road || jibun || ''; inp.dispatchEvent(new Event('input', { bubbles: true })); }
          if (result[0].address) setRegion101(result[0].address.region_1depth_name, result[0].address.region_2depth_name);
          toast('현재 위치로 주소를 채웠어요. 동·호수를 붙여 주세요.', { ok: true });
        });
      } catch (e) { toast('현재 위치를 주소로 바꾸지 못했어요.'); }
    };
    if (!navigator.geolocation) { toast('이 기기에서는 현재 위치를 쓸 수 없어요.'); return; }
    toast('현재 위치를 확인하고 있어요…');
    navigator.geolocation.getCurrentPosition(function (pos) {
      loadScriptOnce('https://dapi.kakao.com/v2/maps/sdk.js?appkey=d1425671c21567acb70343849b59d492&libraries=services&autoload=false', 'kakaoMaps97')
        .then(function (ok) {
          if (!ok) { toast('지도를 불러오지 못했어요. 주소 검색을 이용해 주세요.'); return; }
          try { window.kakao.maps.load(function () { done(pos.coords.latitude, pos.coords.longitude); }); } catch (e) { done(pos.coords.latitude, pos.coords.longitude); }
        });
    }, function () { toast('위치 권한이 꺼져 있어요. 주소 검색을 이용해 주세요.'); }, { timeout: 8000, maximumAge: 60000 });
  }
  function setRegion101(prov, dist) {
    if (prov && bookProvince.querySelector('option[value="' + prov + '"]')) {
      bookProvince.value = prov;
      try { bookProvince.dispatchEvent(new Event('change', { bubbles: true })); } catch (e) {}
    }
    if (dist) {
      var o = Array.prototype.slice.call(bookDistrict.options).filter(function (x) { return x.value === dist || x.value.indexOf(dist) === 0; })[0];
      if (o) { bookDistrict.value = o.value; try { bookDistrict.dispatchEvent(new Event('change', { bubbles: true })); } catch (e2) {} }
    }
    syncRegionLine101();
  }
  function syncRegionLine101() {
    var line = $('#bookRegionLine101');
    if (!line) return;
    var p = bookProvince.value || '', d = bookDistrict.value || '';
    if (!p && !d) { line.hidden = true; return; }
    line.hidden = false;
    var pe = $('#bookRegionProv101'), de = $('#bookRegionDist101');
    if (pe) pe.textContent = p;
    if (de) de.textContent = d;
  }
  (function bindRegionSync101() {
    ['#bookProvince', '#bookDistrict'].forEach(function (sel) {
      var el = $(sel);
      if (!el) return;
      el.addEventListener('change', function () { syncRegionLine101(); });
      el.addEventListener('input', function () { syncRegionLine101(); });
    });
    syncRegionLine101();
  })();
  try { window.__ttokttokBook101 = { open: openBookFlow101, close: closeBookFlow101, cal: renderBookCal101, setRegion: setRegion101 }; } catch (e) {}

'''
assert anchor in s
s = s.replace(anchor, js + anchor, 1)

# 선생님 고르기 시트 마크업 (예약 시트 뒤)
marker = '<!-- 내 예약 · 회차권 시트 -->'
sheet = '''<!-- v101 · 담당 선생님 고르기 시트 -->
<div class="sheet-backdrop" id="bookTeacherSheet101" role="dialog" aria-modal="true" aria-labelledby="bookTeacherSheetTitle101">
  <div class="sheet">
    <div class="sheet-handle" aria-hidden="true"></div>
    <button class="sheet-close sheet-close-top" type="button" data-tpick-close101 aria-label="닫기"><svg class="ic" aria-hidden="true"><use href="#i-x"/></svg></button>
    <div class="sheet-scroll">
      <h2 class="sheet-title" id="bookTeacherSheetTitle101">담당 선생님</h2>
      <p class="sheet-desc">비워 두면 가장 맞는 선생님을 배정해 드려요.</p>
      <div class="b101-picks" id="bookTeacherList101" role="listbox" aria-label="담당 선생님"></div>
      <p class="sheet-note">시연용 예시 선생님은 실제 배정 선생님이 아니에요.</p>
    </div>
  </div>
</div>

'''
s = s.replace(marker, sheet + marker, 1)

# startBooking 끝에 시트 열기
old_start = """    resetWizard();
    if (opts.province) {"""
assert old_start in s
s = s.replace(old_start, """    resetWizard();
    try { openBookFlow101(); } catch (e0) {}
    if (opts.province) {""", 1)

p.write_text(s, encoding='utf-8')
print('ok')
