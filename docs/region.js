'use strict';
(function () {
  const seoulDate = new Intl.DateTimeFormat('sv-SE', {timeZone: 'Asia/Seoul'});
  const today = seoulDate.format(new Date());
  function days(day) {
    return Math.round((Date.parse(day + 'T00:00:00+09:00') - Date.parse(today + 'T00:00:00+09:00')) / 86400000);
  }
  function monthDay(day) {
    const p = day.split('-');
    return Number(p[1]) + '월 ' + Number(p[2]) + '일';
  }
  function relabel(card) {
    const due = card.querySelector('.badge.due');
    const soon = card.querySelector('.badge.soon');
    if (due && card.dataset.end) {
      const n = days(card.dataset.end);
      if (n < 0) { card.hidden = true; return; }
      due.textContent = n === 0 ? '오늘 마감 · 공식 예약처 확인' : monthDay(card.dataset.end) + ' 마감 · ' + n + '일 남음';
    }
    if (soon && card.dataset.begin) {
      const n = days(card.dataset.begin);
      soon.textContent = n <= 0 ? '접수 시작됨 · 공식 예약처 확인' : monthDay(card.dataset.begin) + ' 접수 시작 · ' + n + '일 뒤';
    }
  }
  window.ubRelabel = relabel;
  window.ubMonthDay = monthDay;
  document.querySelectorAll('.mini').forEach(relabel);
  document.querySelectorAll('.pic[data-end]').forEach(function (card) {
    if (card.dataset.end && card.dataset.end < today) card.remove();
  });

  const body = document.body;
  if (body.dataset.region) {
    try {
      localStorage.setItem('ub-region', JSON.stringify({name: body.dataset.region, path: body.dataset.regionPath}));
    } catch (e) { /* 저장이 막혀 있어도 그대로 둔다 */ }
  }

  const select = document.querySelector('#sg');
  const count = document.querySelector('#sg-count');
  const grids = [...document.querySelectorAll('.grid')];
  function apply() {
    const sg = select ? select.value : '';
    let total = 0;
    for (const g of grids) {
      const limit = (g.dataset.open === '1' || sg) ? Infinity : Number(g.dataset.limit || 24);
      let shown = 0;
      let match = 0;
      for (const card of g.children) {
        const ok = !sg || card.dataset.sg === sg;
        if (ok) match++;
        card.hidden = !(ok && shown < limit);
        if (!card.hidden) shown++;
      }
      total += match;
      const btn = g.nextElementSibling;
      if (btn && btn.classList.contains('more-btn')) {
        btn.hidden = match <= shown;
        btn.textContent = '더 보기 (' + (match - shown) + '곳 더)';
      }
      const sec = g.closest('section');
      if (sec) sec.hidden = match === 0;
    }
    if (count) count.textContent = sg ? sg + ' ' + total + '곳' : '';
  }
  for (const g of grids) {
    const btn = g.nextElementSibling;
    if (btn && btn.classList.contains('more-btn')) {
      btn.addEventListener('click', function () { g.dataset.open = '1'; apply(); });
    }
  }
  if (select) select.addEventListener('change', apply);
  if (grids.length) apply();
})();
