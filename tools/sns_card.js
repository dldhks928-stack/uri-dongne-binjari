// 사용: node sns_card.js <sns_today.json> <출력.jpg>  (Playwright 가 있는 곳에서 실행)
const fs = require('fs');
const { chromium } = require('playwright');
const esc = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const plan = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const card = plan.card;
if (!card) { console.log('no card'); process.exit(0); }
const cloud = '<svg viewBox="0 0 240 90" style="position:absolute;width:380px;right:-80px;top:60px"><path fill="#fff" fill-opacity=".8" d="M40 70a26 26 0 0 1 8-51 34 34 0 0 1 64-4 30 30 0 0 1 52 12 22 22 0 0 1 36 43z"/></svg>';
const hills = '<svg viewBox="0 0 1200 220" preserveAspectRatio="none" style="position:absolute;left:0;bottom:0;width:100%;height:260px"><path fill="#D3EBDD" d="M0 120c160-90 330-90 480-20s300 80 430 10 220-60 290-20v130H0z"/><path fill="#BFE2CE" d="M0 170c200-70 380-50 560 0s400 40 640-30v80H0z"/></svg>';
const title = esc(card.title).replace(/&lt;br&gt;/g, '<br>');
const foot = esc(card.foot).replace(/&lt;br&gt;/g, '<br>');
const rows = card.rows.map((r) => `<div style="background:#fff;border-radius:36px;padding:22px 32px;display:flex;flex-direction:column;gap:4px;box-shadow:0 10px 28px rgba(27,42,74,.08)">
<div style="display:flex;gap:12px;align-items:center"><span style="background:${r.hot ? '#B8371F' : '#FFD84D'};color:${r.hot ? '#fff' : '#1B2A4A'};border-radius:14px;padding:2px 14px;font-size:27px;font-weight:700">${esc(r.badge)}</span>${r.free ? '<span style="background:#D9F2E3;border-radius:14px;padding:2px 14px;font-size:27px;font-weight:700">무료</span>' : ''}</div>
<div style="font-size:42px;font-weight:900;letter-spacing:-1.5px;line-height:1.25;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${esc(r.t)}</div>
<div style="font-size:29px;color:#3A4A6B;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${esc(r.m)}</div></div>`).join('');
const html = `<style>*{box-sizing:border-box;margin:0}body{font-family:'Noto Sans CJK KR','Noto Sans KR','Malgun Gothic',sans-serif;color:#1B2A4A}</style>
<body style="width:1080px;height:1350px;background:#EAF4FF;position:relative;overflow:hidden;padding:64px 64px 56px">${cloud}${hills}
<div style="position:relative;display:flex;flex-direction:column;height:100%">
<div style="font-size:38px;font-weight:700;color:#3A4A6B">${esc(card.kicker)}</div>
<div style="font-size:76px;font-weight:900;letter-spacing:-3px;line-height:1.18;margin:10px 0 34px">${title}</div>
<div style="display:flex;flex-direction:column;gap:18px">${rows}</div>
<div style="margin-top:auto;display:flex;justify-content:space-between;align-items:flex-end;padding-bottom:6px">
<div style="font-size:28px;line-height:1.4">${foot}</div>
<div style="background:#1B2A4A;color:#fff;border-radius:999px;padding:16px 34px;font-size:36px;font-weight:700">uribinjari.kr</div></div>
</div></body>`;
(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1080, height: 1350 } });
  await page.setContent(html);
  await page.screenshot({ path: process.argv[3], type: 'jpeg', quality: 92 });
  await browser.close();
  console.log('saved', process.argv[3]);
})();
