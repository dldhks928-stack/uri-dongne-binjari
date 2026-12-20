// 사용: node sns_reel.js <sns_reel_today.json> <scene.svg> <출력.mp4> [처음멘트.wav 끝멘트.wav]
const fs=require('fs');const {execFileSync}=require('child_process');const {chromium}=require('playwright');
const plan=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));const card=plan.card;
const scene='data:image/svg+xml;base64,'+fs.readFileSync(process.argv[3]).toString('base64');
const esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const title=esc(card.title).replace(/&lt;br&gt;/g,'<br>');
const wrap=inner=>`<style>*{box-sizing:border-box;margin:0}body{font-family:'Noto Sans CJK KR','Noto Sans KR','Malgun Gothic',sans-serif;color:#1B2A4A}</style>
<body style="width:1080px;height:1920px;background:#CFE9FF url('${scene}') center bottom/100% 620px no-repeat;position:relative;overflow:hidden">
<div style="position:absolute;left:0;right:0;top:0;height:1300px;padding:150px 80px 0;display:flex;flex-direction:column">${inner}</div>
<div style="position:absolute;left:0;right:0;bottom:70px;display:flex;justify-content:center"><div style="background:#1B2A4A;color:#fff;border-radius:999px;padding:18px 44px;font-size:44px;font-weight:700">uribinjari.kr</div></div></body>`;
const slides=[wrap(`<div style="font-size:50px;font-weight:700;color:#3A4A6B">${esc(card.kicker)}</div>
<div style="font-size:124px;font-weight:900;letter-spacing:-5px;line-height:1.16;margin-top:30px">${title}</div>
<div style="margin-top:50px;align-self:flex-start;background:#FFD84D;border-radius:999px;padding:14px 40px;font-size:50px;font-weight:700">우리 동네 빈자리</div>`)];
card.rows.forEach((r,i)=>slides.push(wrap(`<div style="font-size:46px;font-weight:700;color:#3A4A6B">${i+1} / ${card.rows.length}</div>
<div style="margin-top:40px;background:#fff;border-radius:56px;padding:60px 56px;display:flex;flex-direction:column;gap:26px;box-shadow:0 16px 40px rgba(27,42,74,.10)">
<div style="display:flex;gap:16px;flex-wrap:wrap"><span style="background:${r.hot?'#B8371F':'#FFD84D'};color:${r.hot?'#fff':'#1B2A4A'};border-radius:20px;padding:6px 24px;font-size:46px;font-weight:700">${esc(r.badge)}</span>${r.free?'<span style="background:#D9F2E3;border-radius:20px;padding:6px 24px;font-size:46px;font-weight:700">무료</span>':''}</div>
<div style="font-size:84px;font-weight:900;letter-spacing:-3px;line-height:1.22;word-break:keep-all">${esc(r.t)}</div>
<div style="font-size:48px;color:#3A4A6B;line-height:1.35;word-break:keep-all">${esc(r.m)}</div></div>`)));
slides.push(wrap(`<div style="font-size:108px;font-weight:900;letter-spacing:-4px;line-height:1.2;margin-top:60px">지금 신청되는지<br>확인하고 가세요</div>
<div style="font-size:52px;line-height:1.45;margin-top:44px;color:#3A4A6B;word-break:keep-all">접수 상태와 일정은 바뀔 수 있어요.<br>우리 동네 다른 곳도 지역별로 볼 수 있어요.</div>
<div style="margin-top:50px;align-self:flex-start;background:#fff;border-radius:28px;padding:20px 40px;font-size:54px;font-weight:900">프로필 링크 → uribinjari.kr</div>`));
(async()=>{const b=await chromium.launch();const dir=fs.mkdtempSync('/tmp/reel-');
for(let i=0;i<slides.length;i++){const p=await b.newPage({viewport:{width:1080,height:1920}});await p.setContent(slides[i]);await p.screenshot({path:`${dir}/s${i}.png`});await p.close();}
await b.close();
const D=3.0,T=0.4,n=slides.length;const args=['-y'];
for(let i=0;i<n;i++)args.push('-loop','1','-t',String(D),'-i',`${dir}/s${i}.png`);
const total=n*D-(n-1)*T;const intro=process.argv[5],outro=process.argv[6];const voice=!!(intro&&outro&&fs.existsSync(intro)&&fs.existsSync(outro));
if(voice)args.push('-i',intro,'-i',outro);else args.push('-f','lavfi','-t',String(total),'-i','anullsrc=channel_layout=stereo:sample_rate=44100');
let f='';for(let i=0;i<n;i++)f+=`[${i}:v]scale=1080:1920,fps=30,format=yuv420p[v${i}];`;
let prev='v0';for(let i=1;i<n;i++){const out=i===n-1?'vout':`x${i}`;f+=`[${prev}][v${i}]xfade=transition=slideleft:duration=${T}:offset=${(i*(D-T)).toFixed(2)}[${out}];`;prev=out;}
if(voice)f+=`[${n}:a]aresample=44100,volume=1.5,adelay=300:all=1[a1];[${n+1}:a]aresample=44100,volume=1.5,adelay=${Math.round((total-3.9)*1000)}:all=1[a2];[a1][a2]amix=inputs=2:normalize=0:duration=longest,apad=whole_dur=${total}[aout];`;
args.push('-filter_complex',f.replace(/;$/,''),'-map','[vout]','-map',voice?'[aout]':`${n}:a`,'-ac','2','-t',String(total),'-c:v','libx264','-preset','medium','-crf','20','-pix_fmt','yuv420p','-c:a','aac','-shortest','-movflags','+faststart',process.argv[4]);
execFileSync('ffmpeg',args,{stdio:'ignore'});
fs.copyFileSync(`${dir}/s0.png`,process.argv[4].replace(/\.mp4$/,'-1.png'));fs.copyFileSync(`${dir}/s1.png`,process.argv[4].replace(/\.mp4$/,'-2.png'));
console.log('saved',process.argv[4],voice?'voice':'silent');})();
