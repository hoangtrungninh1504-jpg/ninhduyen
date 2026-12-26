import http from 'node:http';
import { readFile, readdir } from 'node:fs/promises';
import { run } from './run.js';
import { page } from './ui.js';

const PORT = Number(process.env.PORT) || 3000;
const job = { running: false, logs: [], id: null, progress: null, error: null, stopping: false };
let signal = {};
const HOME = page('Nghiên cứu sản phẩm', `
.wrap{max-width:1000px}h1{margin:32px 0 4px}.cols{display:grid;grid-template-columns:minmax(0,5fr) minmax(0,6fr);gap:16px;align-items:start}.cols section{margin:16px 0 0}
label{display:block;font-weight:600;margin:16px 0 4px}form input{width:100%}.row{display:grid;grid-template-columns:1fr 1fr 1fr;gap:12px;align-items:end}form button{margin-top:20px}
.live{display:grid;grid-template-columns:1fr auto;gap:6px 12px;margin:14px 0}.live .track{grid-column:1/-1;margin-bottom:8px}
pre{white-space:pre-wrap;overflow-wrap:anywhere;max-height:260px;overflow:auto;font:13px/1.5 ui-monospace,Consolas,monospace;margin:0}summary{cursor:pointer;color:var(--link);padding:8px 0}
.done{display:inline-block;margin-top:12px;font-weight:600}
@media(max-width:760px){.cols{grid-template-columns:minmax(0,1fr)}.row{grid-template-columns:1fr}}`, `
<main class="wrap"><h1>Nghiên cứu sản phẩm</h1><p class="soft">Xem ai đang quảng cáo một sản phẩm trên Facebook và Instagram, từ bao giờ, với giá nào.</p>
<div class="cols"><section><h2>Báo cáo mới</h2><form><label for="k">Từ khóa sản phẩm</label><input id="k" required value="máy rửa bát công nghiệp, máy rửa chén công nghiệp" aria-describedby="kh"><p id="kh" class="soft small">Cách nhau bằng dấu phẩy. Thêm các cách gọi khác để ít bị sót.</p>
<div class="row"><div><label for="c">Mã quốc gia</label><input id="c" value="VN" pattern="[A-Za-z]{2}" maxlength="2" required></div><div><label for="p">Bỏ giá dưới (đ)</label><input id="p" type="number" min="0" value="5000000"></div><div><label for="m">Quét (phút)</label><input id="m" type="number" min="0" max="180" value="20" required></div></div>
<p class="soft small">Đặt 0 phút để dựng báo cáo từ dữ liệu đã lưu.</p><button id="go">Tạo báo cáo</button></form></section>
<section><h2>Tiến độ</h2><div id="state" role="status"><p class="soft">Chưa có lượt quét nào đang chạy.</p></div><div id="bars" class="live"></div><button type="button" class="alt" id="s" hidden>Dừng và xem phần đã lấy</button>
<details id="logs" hidden><summary>Nhật ký quét</summary><pre id="l"></pre></details></section></div>
<section><h2>Báo cáo đã tạo</h2><div class="scroll" id="h"></div></section></main><script>
const $=i=>document.getElementById(i),el=(t,x,c)=>{const e=document.createElement(t);if(x!=null)e.textContent=x;if(c)e.className=c;return e},json={'content-type':'application/json'};
let was=false;
async function history(){const a=await(await fetch('/api/reports')).json();if(!a.length)return $('h').replaceChildren(el('p','Chưa có báo cáo. Nhập từ khóa ở trên để tạo báo cáo đầu tiên.','soft'));
const t=el('table'),h=el('tr');[['Sản phẩm'],['Thời gian'],['Quảng cáo','n'],['Page','n'],['Dữ liệu']].forEach(x=>h.append(el('th',...x)));t.append(h);
for(const r of a){const tr=el('tr'),d=el('td'),l=el('a',r.keywords.join(', '));l.href='/bao-cao/'+r.id;d.append(l);tr.append(d,el('td',new Date(r.time).toLocaleString('vi-VN',{dateStyle:'short',timeStyle:'short'})),el('td',r.ads,'n'),el('td',r.pages,'n'),el('td',{ok:'✓ Đủ',partial:'! Chưa đủ',blocked:'✕ Bị chặn',empty:'Không có quảng cáo'}[r.status]||r.status,'state '+({ok:'good',partial:'warn',blocked:'bad'}[r.status]||'soft')));t.append(tr)}$('h').replaceChildren(t)}
function show(j){const p=j.progress,b=[];if(j.running){const left=p?Math.max(0,Math.ceil((p.deadline-Date.now())/60000)):null;
$('state').replaceChildren(el('p',j.stopping?'Đang dừng, chờ trang hiện tại xong...':p?'Đang quét: '+p.current:'Đang khởi động...'));if(p)$('state').append(el('p',p.ads+' quảng cáo khớp từ khóa, '+p.pagesDone+'/'+p.pagesTotal+' page đã quét, còn tối đa '+left+' phút','soft'))}
else if(j.id){const a=el('a','Mở báo cáo','done');a.href='/bao-cao/'+j.id;$('state').replaceChildren(el('p',j.logs.at(-1)),a)}
else if(j.error)$('state').replaceChildren(el('p',j.error,'bad'));
for(const s of p?.searches??[]){const t=el('span',null,'track'),i=el('i');i.style.width=(s.total?Math.min(100,100*s.got/s.total):0)+'%';t.append(i);b.push(el('span',s.keyword),el('b',s.total===null?'đang chờ':s.got+'/'+s.total,'n'),t)}
$('bars').replaceChildren(...b);$('s').hidden=!j.running;$('s').disabled=j.stopping;$('go').disabled=j.running;$('logs').hidden=!j.logs.length;if($('l').textContent!==j.logs.join('\\n'))$('l').textContent=j.logs.join('\\n')}
async function poll(){try{const j=await(await fetch('/api/job')).json();show(j);if(was&&!j.running)history();was=j.running;if(j.running)setTimeout(poll,1500)}catch{$('state').replaceChildren(el('p','Mất kết nối với app. Kiểm tra cửa sổ terminal còn chạy không.','bad'));setTimeout(poll,4000)}}
$('s').onclick=async()=>{$('s').disabled=true;await fetch('/api/stop',{method:'POST',headers:json,body:'{}'})};
document.querySelector('form').onsubmit=async e=>{e.preventDefault();$('go').disabled=true;
const x=await fetch('/api/job',{method:'POST',headers:json,body:JSON.stringify({keywords:$('k').value,country:$('c').value,minPrice:$('p').value,minutes:$('m').value})}).catch(()=>null);
if(!x?.ok){$('state').replaceChildren(el('p',x?await x.text():'Không kết nối được với app.','bad'));$('go').disabled=false;return}was=true;poll()};history();poll()</script>`);

/** Danh sách báo cáo, mới nhất trước. Bỏ qua file hỏng hoặc của bản cũ. */
async function listReports() {
  const ids = (await readdir('data').catch(() => [])).map((f) => f.match(/^(\d{17})\.json$/)?.[1]).filter(Boolean).sort().reverse().slice(0, 20);
  const all = await Promise.all(ids.map(async (id) => {
    try {
      const r = JSON.parse(await readFile(`data/${id}.json`, 'utf8'));
      const [, y, mo, d, h, mi, s] = id.match(/^(\d{4})(\d\d)(\d\d)(\d\d)(\d\d)(\d\d)/);
      return { id, keywords: r.keywords, ads: r.ads.length, pages: r.pages.length, status: r.meta.status, time: `${y}-${mo}-${d}T${h}:${mi}:${s}Z` };
    } catch { return null; }
  }));
  return all.filter(Boolean);
}

const send = (res, code, type, body) => res.writeHead(code, { 'content-type': `${type}; charset=utf-8` }).end(body);

export const server = http.createServer(async (req, res) => {
  try {
    if (req.method === 'GET' && req.url === '/') return send(res, 200, 'text/html', HOME);
    if (req.method === 'GET' && req.url === '/api/job') return send(res, 200, 'application/json', JSON.stringify(job));
    if (req.method === 'GET' && req.url === '/api/reports') return send(res, 200, 'application/json', JSON.stringify(await listReports()));
    const m = req.url.match(/^\/bao-cao\/(\d+)$/);
    if (req.method === 'GET' && m) return send(res, 200, 'text/html', await readFile(`data/${m[1]}.html`));
    if (req.method === 'POST' && req.url === '/api/stop') {
      if (!req.headers['content-type']?.startsWith('application/json')) return send(res, 415, 'text/plain', 'Cần JSON');
      signal.stop = true;
      job.stopping = job.running;
      return send(res, 202, 'text/plain', 'Đang dừng');
    }
    if (req.method === 'POST' && req.url === '/api/job') {
      // Bắt buộc JSON để trang web khác không thể ra lệnh cho app qua trình duyệt của người dùng.
      if (!req.headers['content-type']?.startsWith('application/json')) return send(res, 415, 'text/plain', 'Cần JSON');
      let body = '';
      for await (const c of req) if ((body += c).length > 10000) return send(res, 413, 'text/plain', 'Quá dài');
      const d = JSON.parse(body);
      const keywords = String(d.keywords ?? '').split(',').map((s) => s.trim()).filter(Boolean).slice(0, 10);
      const country = String(d.country ?? '').toUpperCase();
      if (!keywords.length || !/^[A-Z]{2}$/.test(country)) return send(res, 400, 'text/plain', 'Thiếu từ khóa hoặc sai mã quốc gia');
      if (job.running) return send(res, 409, 'text/plain', 'Đang chạy một báo cáo khác');
      Object.assign(job, { running: true, logs: [], id: null, progress: null, error: null, stopping: false });
      signal = { stop: false };
      run({ keywords, country, minPrice: Number(d.minPrice) || 0, minutes: Math.max(0, Math.min(180, Number(d.minutes ?? 20) || 0)), signal, onProgress: (p) => { job.progress = p; }, log: (s) => job.logs.push(s) })
        .then((r) => { job.id = r.id; }, (e) => { job.error = `Không tạo được báo cáo: ${e.message.split('\n')[0]}`; job.logs.push(job.error); })
        .finally(() => { job.running = false; job.stopping = false; });
      return send(res, 202, 'text/plain', 'OK');
    }
    send(res, 404, 'text/plain', 'Không tìm thấy');
  } catch (e) {
    send(res, e.code === 'ENOENT' ? 404 : 400, 'text/plain', 'Yêu cầu không hợp lệ');
  }
});
server.listen(PORT, '127.0.0.1', () => console.log(`Mở http://localhost:${PORT}`));
