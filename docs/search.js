'use strict';
(function () {
  const box = document.querySelector('#q');
  const section = document.querySelector('#results-section');
  const out = document.querySelector('#results');
  const title = document.querySelector('#results-title');
  const note = document.querySelector('#results-note');
  const clear = document.querySelector('#results-clear');
  const toggles = [...document.querySelectorAll('[data-st],[data-cat]')];
  const seoulDate = new Intl.DateTimeFormat('sv-SE', {timeZone: 'Asia/Seoul'});
  const state = {q: '', cat: '', st: ''};
  const catNames = {museum: '박물관·전시', nature: '자연·과학', park: '공원·숲', make: '교육·만들기', kids: '키즈카페'};
  let items = null;
  let wantScroll = false;

  function daysFromToday(day) {
    const today = seoulDate.format(new Date());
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
      const n = daysFromToday(card.dataset.end);
      if (n < 0) { card.hidden = true; return; }
      due.textContent = n === 0 ? '오늘 마감 · 공식 예약처 확인' : monthDay(card.dataset.end) + ' 마감 · ' + n + '일 남음';
    }
    if (soon && card.dataset.begin) {
      const n = daysFromToday(card.dataset.begin);
      soon.textContent = n <= 0 ? '접수 시작됨 · 공식 예약처 확인' : monthDay(card.dataset.begin) + ' 접수 시작 · ' + n + '일 뒤';
    }
  }
  document.querySelectorAll('.mini').forEach(relabel);

  function el(tag, cls, text) {
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text) node.textContent = text;
    return node;
  }
  function icon(name) {
    const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    svg.setAttribute('class', 'i');
    svg.setAttribute('viewBox', '0 0 24 24');
    svg.setAttribute('aria-hidden', 'true');
    const use = document.createElementNS('http://www.w3.org/2000/svg', 'use');
    use.setAttribute('href', '#i-' + name);
    svg.appendChild(use);
    return svg;
  }
  function card(it) {
    const a = el('a', 'mini');
    a.href = it.u;
    const ico = el('span', 'ico c-' + it.c);
    ico.appendChild(icon(it.c));
    const body = el('span', 'mini-body');
    const badges = el('span', 'badges');
    if (it.s === '접수중' && it.e) { a.dataset.end = it.e; badges.appendChild(el('span', 'badge due', monthDay(it.e) + ' 마감')); }
    else if (it.s === '접수 예정' && it.b) { a.dataset.begin = it.b; badges.appendChild(el('span', 'badge soon', monthDay(it.b) + ' 접수 시작')); }
    else badges.appendChild(el('span', 'badge' + (it.s === '마감' ? ' done' : ''), it.s));
    if (it.pay === '무료') badges.appendChild(el('span', 'badge free', '무료'));
    body.appendChild(badges);
    body.appendChild(el('strong', '', it.n));
    body.appendChild(el('span', 'meta', [it.p, it.a].filter(Boolean).join(' · ')));
    if (it.t) body.appendChild(el('span', 'meta', it.t));
    a.appendChild(ico);
    a.appendChild(body);
    relabel(a);
    return a;
  }
  function load() {
    if (items) return Promise.resolve(items);
    return fetch('search.json').then(function (r) { return r.json(); }).then(function (j) {
      items = j.items;
      for (const it of items) it.k = [it.n, it.a, it.p, it.t, catNames[it.c] || '', it.pay, it.s].join(' ').toLowerCase();
      return items;
    });
  }
  function run() {
    for (const b of toggles) {
      const on = (b.dataset.st && b.dataset.st === state.st) || (b.dataset.cat && b.dataset.cat === state.cat);
      b.setAttribute('aria-pressed', on ? 'true' : 'false');
    }
    if (!state.q.trim() && !state.cat && !state.st) { section.hidden = true; return; }
    load().then(function (all) {
      const toks = state.q.trim().toLowerCase().split(/\s+/).filter(Boolean);
      const order = {'접수중': 0, '접수 예정': 1};
      const found = all.filter(function (it) {
        return (!state.cat || it.c === state.cat) && (!state.st || it.s === state.st) &&
          toks.every(function (t) { return it.k.includes(t); });
      }).sort(function (x, y) {
        return (order[x.s] ?? 2) - (order[y.s] ?? 2) || (x.e || '9').localeCompare(y.e || '9');
      });
      const what = [state.q.trim() && '"' + state.q.trim() + '"', catNames[state.cat], state.st].filter(Boolean).join(' · ');
      title.textContent = what + ' ' + found.length + '개';
      out.replaceChildren(...found.slice(0, 60).map(card));
      note.textContent = found.length === 0 ? '맞는 체험이 없어요. 다른 말로 찾아보세요.'
        : found.length > 60 ? '먼저 60개만 보여드려요. 지역 이름을 함께 넣으면 더 정확해요.' : '';
      section.hidden = false;
      if (wantScroll) { wantScroll = false; section.scrollIntoView({block: 'start'}); }
    }).catch(function () {
      title.textContent = '검색을 불러오지 못했어요';
      note.textContent = '잠시 뒤 다시 시도하거나 아래 지역별 목록을 이용해 주세요.';
      out.replaceChildren();
      section.hidden = false;
    });
  }
  let timer = 0;
  box.addEventListener('input', function () {
    clearTimeout(timer);
    timer = setTimeout(function () { state.q = box.value; run(); }, 200);
  });
  for (const b of toggles) {
    b.addEventListener('click', function () {
      if (b.dataset.st) state.st = state.st === b.dataset.st ? '' : b.dataset.st;
      if (b.dataset.cat) state.cat = state.cat === b.dataset.cat ? '' : b.dataset.cat;
      wantScroll = Boolean(state.st || state.cat);
      run();
    });
  }
  clear.addEventListener('click', function () {
    state.q = ''; state.cat = ''; state.st = ''; box.value = ''; run();
  });
})();
