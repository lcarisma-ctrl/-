  /* ===================================================================
     v97 · 쏘카식 마이페이지 · 홈 안심 레일 · 10회권 구매 · 선생님 찾기 · 1:1 대화방
     ─ 계산은 이 모듈 한 곳, 화면은 기존 카드·행 클래스와 v97 토큰만 쓴다.
     ─ 실결제·실문자 0(이 기기 저장 시연 모드). 회당 90,000원·수당 70,000원은 그대로.
     =================================================================== */
  function t97LicenseCode(t) {
    var s = String((t && (t.license || t.occupation)) || '');
    if (/작업/.test(s)) return 'OT';
    if (/물리/.test(s)) return 'PT';
    if (/간호/.test(s)) return 'RN';
    return 'PT';
  }
  var TT97_PASS = { passId: 'p10', name: '10회권', sessions: 10, price: 900000, per: 90000, pointPct: 0.05, validDays: 90 };
  TT97_PASS.points = Math.round(TT97_PASS.price * TT97_PASS.pointPct);

  var TT97 = (function () {
    var PTS_KEY = 'ttokttok_points97_v1';
    var ST = { method: 'transfer', done: false, idx: 0 };

    function num(n) { return Number(n || 0).toLocaleString('ko-KR'); }
    function won97(n) { return num(n) + '원'; }
    function todayIso() { try { return TtModel.todayIsoKst(); } catch (e) { return ''; } }
    function labelOf(iso) { try { return TtModel.dateLabelOf(iso); } catch (e) { return String(iso || ''); } }
    function isoPlus(days) {
      var d = new Date(Date.now() + Number(days || 0) * 86400000);
      return d.getFullYear() + '-' + pad2(d.getMonth() + 1) + '-' + pad2(d.getDate());
    }

    /* ---------- 포인트(이 기기 저장) ---------- */
    function pointsState() {
      var o = { balance: 0, ledger: [] };
      try {
        var raw = SafeStorage.getItem(PTS_KEY);
        if (raw) {
          var p = JSON.parse(raw);
          if (p && typeof p === 'object') {
            o.balance = Math.max(0, Math.round(Number(p.balance) || 0));
            o.ledger = Array.isArray(p.ledger) ? p.ledger : [];
          }
        }
      } catch (e) {}
      return o;
    }
    function savePoints(s) { try { SafeStorage.setItem(PTS_KEY, JSON.stringify(s)); } catch (e) {} }
    function pointBalance() { return pointsState().balance; }

    /* ---------- 홈 상단 레일 ---------- */
    function passLeft() {
      var n = 0;
      ((account && account.passes) || []).forEach(function (p) { n += Number(p && p.remaining) || 0; });
      return n;
    }
    function railCards() {
      var left = passLeft();
      return [
        { ico: 'shield-check', cls: 'is-teal', k: '안심하고 받으세요', t: '면허·경력·신원 확인',
          d: '3단계 확인을 마친 선생님만 방문해요', attr: 'data-go="teachers"', label: '확인한 선생님 보기' },
        { ico: 'user-check', cls: '', k: '면허 확인', t: '국가시험 합격·자격증 확인',
          d: '물리·작업치료사 면허를 직접 확인했어요', attr: 'data-go="teachers"', label: '면허 확인 기준' },
        { ico: 'ticket', cls: 'is-amber', k: '보유 회차권', t: '<b>' + num(left) + '</b>회 남음',
          d: left > 0 ? '10회권 구매 시 45,000P 적립' : '10회권 900,000원 · 45,000P 적립',
          attr: left > 0 ? 'data-summary="pass"' : 'data-buy97="p10"', label: left > 0 ? '회차권 보기' : '10회권 구매' }
      ];
    }
    function syncRailDots() {
      var dots = $('#hs97Dots');
      if (!dots) return;
      var list = dots.querySelectorAll('[data-hs97-dot]');
      for (var i = 0; i < list.length; i++) {
        var on = i === ST.idx;
        list[i].classList.toggle('is-on', on);
        list[i].setAttribute('aria-selected', on ? 'true' : 'false');
      }
    }
    function renderHomeRail() {
      var track = $('#hs97Track'), dots = $('#hs97Dots');
      if (!track) return;
      var cards = railCards();
      track.innerHTML = cards.map(function (c) {
        return '<button class="hs97-card" type="button" ' + c.attr + ' aria-label="' + esc(c.k + ' · ' + c.label) + '">' +
          '<span class="hs97-ico ' + c.cls + '" aria-hidden="true">' + icon(c.ico) + '</span>' +
          '<span style="min-width:0">' +
            '<span class="hs97-k">' + esc(c.k) + '</span>' +
            '<span class="hs97-t" style="display:block">' + c.t + '</span>' +
            '<span class="hs97-d" style="display:block">' + esc(c.d) + '</span>' +
          '</span></button>';
      }).join('');
      if (dots) {
        dots.innerHTML = cards.map(function (c, i) {
          return '<button class="hs97-dot' + (i === ST.idx ? ' is-on' : '') + '" type="button" role="tab" ' +
            'aria-selected="' + (i === ST.idx) + '" aria-label="' + (i + 1) + '번째 안내 카드" data-hs97-dot="' + i + '"></button>';
        }).join('');
      }
      syncRailDots();
    }
    function goRail(i) {
      var track = $('#hs97Track');
      if (!track) return;
      var w = track.clientWidth || 1;
      var n = track.children.length || 1;
      ST.idx = Math.max(0, Math.min(n - 1, Number(i) || 0));
      try { track.scrollTo({ left: ST.idx * w * 0.86, behavior: 'smooth' }); } catch (e) { track.scrollLeft = ST.idx * w * 0.86; }
      syncRailDots();
    }
    (function bindRail() {
      var track = $('#hs97Track');
      if (!track || track.__hs97) return;
      track.__hs97 = true;
      var timer = null;
      track.addEventListener('scroll', function () {
        if (timer) clearTimeout(timer);
        timer = setTimeout(function () {
          var w = track.clientWidth || 1;
          var i = Math.round(track.scrollLeft / (w * 0.86));
          if (i !== ST.idx) { ST.idx = Math.max(0, i); syncRailDots(); }
        }, 90);
      }, { passive: true });
    })();

    /* ---------- 10회권 구매 ---------- */
    function passRowsHtml() {
      return '<div class="ps97-head">' +
          '<p class="ps97-name" id="ps97Title">' + esc(TT97_PASS.name) + ' · 방문 운동 60분 × ' + TT97_PASS.sessions + '회</p>' +
          '<p class="ps97-price"><b>' + num(TT97_PASS.price) + '원</b><small>VAT 포함</small></p>' +
        '</div>' +
        '<div class="ps97-rows">' +
          '<div class="ps97-r"><span>회당 금액</span><b>' + won97(TT97_PASS.per) + ' (정가 · 할인 없음)</b></div>' +
          '<div class="ps97-r"><span>보호자 적립</span><b class="is-point">' + num(TT97_PASS.points) + 'P (' + (TT97_PASS.pointPct * 100) + '%)</b></div>' +
          '<div class="ps97-r"><span>포인트 사용</span><b>다음 결제에 1P=1원</b></div>' +
          '<div class="ps97-r"><span>사용 기간</span><b>결제일로부터 ' + TT97_PASS.validDays + '일</b></div>' +
          '<div class="ps97-r"><span>선생님 수당</span><b>회당 70,000원 (그대로)</b></div>' +
        '</div>';
    }
    function renderPassSheet() {
      var body = $('#pass97Body');
      if (!body) return;
      body.innerHTML = passRowsHtml() +
        (ST.done
          ? '<div class="ps97-done" role="status">' + icon('check-circle') +
            '<span>' + esc(TT97_PASS.name) + ' 등록 완료 · ' + num(TT97_PASS.points) + 'P 적립</span></div>' +
            '<button class="btn btn-navy mt-14" type="button" id="ps97GoMypage">마이페이지에서 확인</button>'
          : '<p class="ps97-note">토스페이먼츠 심사가 끝나면 카드 자동결제가 열려요. 지금은 계좌이체나 상담 후 결제로 등록해 드려요. (시연 모드 · 실제 입금 없음)</p>' +
            '<div class="ps97-pays" role="group" aria-label="결제 방법">' +
              '<button class="ps97-pay' + (ST.method === 'transfer' ? ' is-on' : '') + '" type="button" data-ps97-method="transfer" aria-pressed="' + (ST.method === 'transfer') + '">계좌이체</button>' +
              '<button class="ps97-pay' + (ST.method === 'consult' ? ' is-on' : '') + '" type="button" data-ps97-method="consult" aria-pressed="' + (ST.method === 'consult') + '">상담 후 결제</button>' +
            '</div>' +
            '<p class="ps97-note">' + (ST.method === 'transfer'
              ? '계좌이체: 안내 계좌로 입금하고 아래 버튼을 누르면 회차권이 등록돼요. 영수증은 내 정보 > 결제 수단·영수증에 남아요.'
              : '상담 후 결제: 운영자가 전화로 확인한 뒤 회차권을 등록해요. 지금 누르면 회차권을 먼저 열어 드려요.') + '</p>' +
            '<button class="btn btn-navy mt-14" type="button" id="ps97Buy">' + esc(TT97_PASS.name) + ' 등록하기 · ' + num(TT97_PASS.price) + '원</button>' +
            '<p class="ps97-note">가격을 낮추는 대신 보호자에게만 5%를 포인트로 드려요. 선생님 수당은 회당 70,000원 그대로예요.</p>');
    }
    function openPassSheet() {
      ST.done = false;
      renderPassSheet();
      var sheet = $('#pass97Sheet');
      if (sheet) { sheet.classList.add('is-open'); try { syncBodyState(); } catch (e) {} }
    }
    function closePassSheet() {
      var sheet = $('#pass97Sheet');
      if (sheet) sheet.classList.remove('is-open');
      try { syncBodyState(); } catch (e) {}
    }
    function setMethod(m) {
      ST.method = m === 'consult' ? 'consult' : 'transfer';
      renderPassSheet();
    }
    function buyPass() {
      if (!Array.isArray(account.passes)) account.passes = [];
      if (!Array.isArray(account.receipts)) account.receipts = [];
      var today = todayIso();
      var expire = isoPlus(TT97_PASS.validDays);
      account.passes.unshift({
        id: 'pass97-' + Date.now(), userId: 'usr-demo', passId: TT97_PASS.passId, name: TT97_PASS.name,
        total: TT97_PASS.sessions, remaining: TT97_PASS.sessions,
        purchased: today.replace(/-/g, '.'), expire: expire.replace(/-/g, '.'), status: 'active'
      });
      account.receipts.unshift({
        id: 'pay97-' + Date.now(), no: 'TT-P10-' + today.replace(/-/g, ''),
        date: today.replace(/-/g, '.'), item: TT97_PASS.name, amount: TT97_PASS.price,
        method: ST.method === 'transfer' ? '계좌이체' : '상담 후 결제', status: 'paid'
      });
      saveAccount();
      var ps = pointsState();
      ps.balance += TT97_PASS.points;
      ps.ledger.unshift({ id: 'pt97-' + Date.now(), at: new Date().toISOString(), kind: 'pass',
        points: TT97_PASS.points, note: TT97_PASS.name + ' 구매 적립 ' + (TT97_PASS.pointPct * 100) + '%' });
      savePoints(ps);
      ST.done = true;
      renderPassSheet();
      try { renderCustomerHeader(); } catch (e) {}
      try { renderHomeSummary(); } catch (e) {}
      renderAll();
      try { toast(TT97_PASS.name + ' 등록 완료 · ' + num(TT97_PASS.points) + 'P 적립했어요.'); } catch (e) {}
    }

    /* ---------- 마이페이지 ---------- */
    function regionText() {
      try {
        var r = readRegion();
        if (r && r.province) return r.province + (r.district ? ' ' + r.district : '') + ' · 방문 주소';
      } catch (e) {}
      return '방문 주소를 등록하면 가까운 선생님부터 보여 드려요';
    }
    function renderMypage() {
      var pv = $('#mpPoint97v');
      if (pv) pv.textContent = num(pointBalance());
      var place = $('#mpPlace97');
      if (place) place.textContent = regionText();
      var bell = $('#mpBell97n');
      if (bell) {
        var n = 0;
        try { n = notifListOf('customer').filter(function (x) { return !x.read; }).length; } catch (e) { n = 0; }
        bell.hidden = !n;
        bell.textContent = n > 9 ? '9+' : String(n);
      }
    }
    function renderTpHead() {
      var host = $('#tpHead97');
      if (!host) return;
      var p = partner || {};
      var name = p.name || '박서준';
      var occ = p.occupation || p.license || '물리치료사';
      var sch = Array.isArray(p.schedule) ? p.schedule : [];
      var st = p.settlement || {};
      host.innerHTML =
        '<div class="mp-top-row mp97-row">' +
          '<div class="mp97-me">' +
            '<span class="mp97-av" aria-hidden="true" style="' + avaStyle(p.teacherId || 'park') + '">' + avaSvg(p.teacherId || 'park') + '</span>' +
            '<div class="mp97-id"><b id="tp97Name">' + esc(name) + '</b>' +
              '<span class="mp97-role">' + esc(occ) + ' · ' + esc(p.status === 'approved' ? '활동 중' : '심사 중') + '</span></div>' +
          '</div>' +
          '<div class="mp97-icons">' +
            '<button class="mp97-ico" type="button" id="tp97Profile" aria-label="프로필"><svg class="ic" aria-hidden="true"><use href="#i-user"/></svg></button>' +
            '<button class="mp97-ico" type="button" id="tp97Bell" aria-label="알림함"><svg class="ic" aria-hidden="true"><use href="#i-bell"/></svg></button>' +
            '<button class="mp97-ico" type="button" id="tp97Settings" aria-label="설정" aria-haspopup="dialog" aria-controls="settingsSheet"><svg class="ic" aria-hidden="true"><use href="#i-gear"/></svg></button>' +
          '</div>' +
        '</div>' +
        '<div class="mp97-sum">' +
          '<button class="mp97-cell" type="button" data-go97="tp-settle"><span>이번 달 지급 예정</span><b><span>' + num(st.net || 0) + '</span><em>원</em></b></button>' +
          '<button class="mp97-cell" type="button" data-go97="tp-schedule"><span>이번 주 방문</span><b><span>' + num(sch.length) + '</span><em>회</em></b></button>' +
        '</div>' +
        '<button class="mp97-bar" type="button" data-go97="tp-settle">' +
          '<span class="mp97-bar-k">정산 내역</span><span class="mp97-bar-v">' + num(st.visits || 0) + '회 · ' + won97(st.net || 0) + '</span>' +
          '<span class="chev" aria-hidden="true">' + icon('chev-r') + '</span></button>' +
        '<button class="mp97-place" type="button" data-go97="tp-mypage">' +
          '<span class="mp97-place-ico" aria-hidden="true">' + icon('map-pin') + '</span>' +
          '<span class="mp97-place-t"><b>활동 지역</b><small>' + esc((p.province || '') + ' ' + ((p.districts || [])[0] || '') + ' · ' + (p.currentDong || '동네 단위')) + '</small></span>' +
          '<span class="chev" aria-hidden="true">' + icon('chev-r') + '</span></button>';
    }

    /* ---------- 1:1 대화방 (담당 선생님 / 담당 보호자) ---------- */
    function lastVisitOf(ids) {
      var out = {};
      (account.bookings || []).forEach(function (b) {
        var id = String(b.teacherId || '');
        if (!id) return;
        var iso = String(b.dateIso || '').slice(0, 10);
        if (!out[id] || iso > out[id]) out[id] = iso;
      });
      return out;
    }
    function threadLast(key, mineSide) {
      var th = (chatStore && chatStore[key]) || [];
      var last = th[th.length - 1];
      if (!last) return { text: '', unread: 0 };
      return { text: String(last.text || ''), unread: last.from !== mineSide ? 1 : 0 };
    }
    function renderPeople() {
      var host = $('#chat97People'), count = $('#chat97PeopleCount'), title = $('#chat97PeopleTitle');
      if (!host) return;
      var teacherMode = role === 'therapist' || document.body.classList.contains('mode-therapist');
      var rows = [];
      if (teacherMode) {
        if (title && title.firstChild && title.firstChild.nodeType === 3) title.firstChild.nodeValue = '담당 보호자 ';
        var seen = [];
        var add = function (nm) { if (nm && seen.indexOf(nm) === -1) seen.push(nm); };
        (partner.schedule || []).forEach(function (s) { add(String(s.patient || '')); });
        (partner.journals || []).forEach(function (j) { add(String(j.patient || '')); });
        var tid = myPartnerTeacherId();
        rows = seen.slice(0, 6).map(function (nm, i) {
          var last = threadLast('th_' + tid + '#' + nm, 'teacher');
          return '<button class="ch97-row" type="button" data-chat97="' + esc(tid) + '" data-chat-as="teacher" data-chat-patient="' + esc(nm) + '">' +
            '<span class="ch97-av" style="' + avaStyle('p' + i) + '" aria-hidden="true">' + avaSvg('p' + i) + '</span>' +
            '<span class="ch97-b"><b>' + esc(nm) + '</b><small>' + esc(last.text || '방문 일정·운동 기록에 대해 이야기해 보세요') + '</small></span>' +
            '<span class="ch97-m"><small>보호자</small>' + (last.unread ? '<span class="ch97-n">1</span>' : '') + '</span></button>';
        });
      } else {
        if (title && title.firstChild && title.firstChild.nodeType === 3) title.firstChild.nodeValue = '내 담당 선생님 ';
        var ids = [];
        (account.bookings || []).forEach(function (b) {
          var id = String(b.teacherId || '');
          if (id && ids.indexOf(id) === -1) ids.push(id);
        });
        if (!ids.length) { try { var mp = myPartnerTeacherId(); if (mp) ids = [mp]; } catch (e) { ids = []; } }
        var lastv = lastVisitOf(ids);
        rows = ids.slice(0, 6).map(function (id) {
          var t = teacherById(id) || {};
          var last = threadLast('th_' + id, 'customer');
          var field = (t.fields && t.fields[0]) || (t.tags && t.tags[0]) || t.license || '방문재활';
          var iso = lastv[id] || '';
          return '<button class="ch97-row" type="button" data-chat97="' + esc(id) + '">' +
            '<span class="ch97-av" style="' + avaStyle(id) + '" aria-hidden="true">' + avaSvg(id) + '</span>' +
            '<span class="ch97-b"><b>' + esc(t.name || '선생님') + ' 선생님</b><small>' + esc(last.text || (field + ' · 편하게 물어보세요')) + '</small></span>' +
            '<span class="ch97-m"><small>' + esc(iso ? labelOf(iso) + ' 방문' : field) + '</small>' + (last.unread ? '<span class="ch97-n">1</span>' : '') + '</span></button>';
        });
      }
      host.innerHTML = rows.length ? rows.join('') :
        '<p class="fine" style="margin:12px 0">아직 담당 선생님이 없어요. 첫 방문 예약을 하면 담당 선생님과 1:1로 이야기할 수 있어요.</p>';
      if (count) count.textContent = rows.length ? rows.length + '명' : '';
    }

    /* ---------- 선생님 찾기 — 조건 한 줄 ---------- */
    function renderCond() {
      var box = $('#cond97');
      if (!box) return;
      var bits = [];
      try {
        if (teacherQuery) bits.push('“' + teacherQuery + '”');
        if (teacherCat && teacherCat !== 'all') bits.push(catLabel94(teacherCat));
        if (teacherZone && teacherZone !== 'all') bits.push(teacherZone);
        if (dongFilter && dongFilter.name) bits.push(dongFilter.name);
        if (favOnly) bits.push('찜한 선생님');
        if (typeof f94 === 'object' && f94) {
          if (f94.years) bits.push('경력 ' + f94.years + '년+');
          if (f94.days && f94.days.length) bits.push(f94.days.join('·') + ' 가능');
          if (f94.times && f94.times.length) bits.push(f94.times.join('·'));
        }
      } catch (e) {}
      box.innerHTML = '<span>조건</span>' +
        (bits.length
          ? bits.map(function (b) { return '<span class="chip is-on" style="pointer-events:none">' + esc(b) + '</span>'; }).join('')
          : '<span class="chip" style="pointer-events:none">전체</span>') +
        '<button class="chip" type="button" id="cond97Edit">조건 바꾸기</button>';
    }

    function renderAll() {
      try { renderHomeRail(); } catch (e) {}
      try { renderMypage(); } catch (e) {}
      try { renderTpHead(); } catch (e) {}
      try { renderPeople(); } catch (e) {}
      try { renderCond(); } catch (e) {}
      var lab = $('#hs97BuyLabel');
      if (lab) lab.textContent = TT97_PASS.name + ' 구매하기 · ' + num(TT97_PASS.price) + '원';
    }

    return { render: renderAll, homeRail: renderHomeRail, mypage: renderMypage, tpHead: renderTpHead,
      people: renderPeople, cond: renderCond, openPass: openPassSheet, closePass: closePassSheet,
      setMethod: setMethod, buy: buyPass, points: pointBalance, pass: TT97_PASS, goRail: goRail };
  })();
  try { window.__ttokttokV97 = TT97; } catch (e) {}

  document.addEventListener('click', function (e) {
    var t = e.target;
    if (!t || !t.closest) return;
    if (t.closest('[data-buy97]')) { e.preventDefault(); TT97.openPass(); return; }
    if (t.closest('[data-ps97-close]') || t.id === 'pass97Sheet') { e.preventDefault(); TT97.closePass(); return; }
    var m = t.closest('[data-ps97-method]');
    if (m) { e.preventDefault(); TT97.setMethod(m.getAttribute('data-ps97-method')); return; }
    if (t.closest('#ps97Buy')) { e.preventDefault(); TT97.buy(); return; }
    if (t.closest('#ps97GoMypage')) { e.preventDefault(); TT97.closePass(); showTab('mypage'); return; }
    var tb = t.closest('[data-tbook97]');
    if (tb) {
      e.preventDefault();
      var tid = tb.getAttribute('data-tbook97');
      var tt = teacherById(tid);
      try { startBooking({ teacherId: tid, passId: 'p1' }); } catch (er) {}
      try { closeTeacherSheet(); } catch (er) {}
      try { toast((tt ? tt.name + ' 선생님 · ' : '') + '예약을 준비했어요. 날짜와 주소만 확인해 주세요.'); } catch (er) {}
      return;
    }
    var cp = t.closest('[data-chat97]');
    if (cp) {
      e.preventDefault();
      openChat(cp.getAttribute('data-chat97'), {
        as: cp.getAttribute('data-chat-as') === 'teacher' ? 'teacher' : 'customer',
        patient: cp.getAttribute('data-chat-patient') || ''
      });
      return;
    }
    var g97 = t.closest('[data-go97]');
    if (g97) { e.preventDefault(); showTab(g97.getAttribute('data-go97')); return; }
    if (t.closest('#cond97Edit')) { e.preventDefault(); try { $('#teacherFilterBtn94').click(); } catch (er) {} return; }
    if (t.closest('#teacherBack97')) { e.preventDefault(); showTab('home'); return; }
    if (t.closest('#mpBell97') || t.closest('#tp97Bell')) { e.preventDefault(); try { $('#mpNotifRow').click(); } catch (er) {} return; }
    if (t.closest('#tp97Settings')) { e.preventDefault(); try { $('#mpSettings').click(); } catch (er) {} return; }
    if (t.closest('#mpProfile97') || t.closest('#tp97Profile') || t.closest('#tp97Name')) { e.preventDefault(); return; }
    if (t.closest('#mp97Notice') || t.closest('#tp97Notice')) { e.preventDefault(); try { toast('공지는 채팅 탭의 공지·안내에서 볼 수 있어요.'); showTab('chat'); } catch (er) {} return; }
    if (t.closest('#mp97Terms')) { e.preventDefault(); try { $('#mpFaqRow').click(); } catch (er) {} return; }
    if (t.closest('#mp97Call')) { e.preventDefault(); try { $('#callBookingOpen').click(); toast('전화 예약 요청을 열었어요.'); } catch (er) {} return; }
  }, true);

