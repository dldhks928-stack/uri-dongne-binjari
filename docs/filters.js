'use strict';

const filters = document.querySelector('#filters');
const cards = [...document.querySelectorAll('.cards article')];
const count = document.querySelector('#count');
const koreaDate = new Intl.DateTimeFormat('sv-SE', {timeZone:'Asia/Seoul'});
const maxSeatAge = 4 * 60 * 60 * 1000;

function updateResults() {
  const now = new Date();
  const today = koreaDate.format(now);
  const values = new FormData(filters);
  const area = values.get('area');
  const date = values.get('date');
  let visible = 0;

  for (const card of cards) {
    const availability = card.querySelector('[data-verified-seats]');
    if (availability) {
      const age = now.getTime() - Date.parse(availability.dataset.checkedAt);
      const fresh = age >= 0 && age < maxSeatAge;
      availability.textContent = fresh
        ? availability.dataset.verifiedSeats
        : '여석은 공식 예약처에서 확인';
    }
    card.hidden = card.dataset.until < today ||
      (area !== '' && card.dataset.area !== area) ||
      (date !== '' && card.dataset.date !== date);
    if (!card.hidden) visible++;
  }

  const message = visible ? `${visible}개 일정` : '조건에 맞는 진행 중 일정이 없습니다.';
  if (count.textContent !== message) count.textContent = message;
}

filters.hidden = false;
filters.addEventListener('change', updateResults);
document.addEventListener('visibilitychange', updateResults);
setInterval(updateResults, 30_000);
updateResults();
