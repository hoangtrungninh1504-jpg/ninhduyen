import http from 'node:http';
import { readFile } from 'node:fs/promises';
import { run } from './run.js';

const PORT = Number(process.env.PORT) || 3000;
const job = { running: false, logs: [], id: null };
let signal = {};
const HOME = `<!DOCTYPE html><html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Nghiên cứu sản phẩm</title>
<style>body{font:16px/1.5 system-ui,sans-serif;max-width:560px;margin:40px auto;padding:0 16px;color:#1c2430}label{display:block;margin:16px 0 4px;font-weight:600}
input{width:100%;box-sizing:border-box;font:inherit;padding:10px;border:1px solid #8a94a3;border-radius:6px}button{margin-top:20px;font:inherit;font-weight:600;padding:10px 20px;border:0;border-radius:6px;background:#0b5cad;color:#fff}button:disabled{opacity:.5}pre{white-space:pre-wrap}</style>
<h1>Nghiên cứu sản phẩm</h1><form><label for="k">Từ khóa, cách nhau bằng dấu phẩy</label><input id="k" required value="máy rửa bát công nghiệp, máy rửa chén công nghiệp, máy rửa bát nhà hàng, máy rửa bát siêu âm">
<label for="c">Mã quốc gia</label><input id="c" value="VN" pattern="[A-Za-z]{2}" required><label for="p">Bỏ qua giá dưới (đồng)</label><input id="p" type="number" min="0" value="5000000">
<label for="m">Quét tối đa (phút, 0 = chỉ dùng dữ liệu đã lưu)</label><input id="m" type="number" min="0" max="180" value="20">
<button>Tạo báo cáo</button> <button type="button" id="s" hidden>Dừng và xem phần đã lấy</button></form><pre id="l" aria-live="polite"></pre><p id="r"></p><script>
const $=i=>document.getElementById(i),b=document.querySelector('button');
async function poll(){const j=await(await fetch('/api/job')).json();$('l').textContent=j.logs.join('\\n');b.disabled=j.running;$('s').hidden=!j.running;if(j.running)return setTimeout(poll,1500);
if(j.id){const a=document.createElement('a');a.href='/bao-cao/'+j.id;a.textContent='Mở báo cáo';$('r').replaceChildren(a)}}
$('s').onclick=()=>fetch('/api/stop',{method:'POST',headers:{'content-type':'application/json'},body:'{}'});
document.querySelector('form').onsubmit=async e=>{e.preventDefault();$('r').replaceChildren();b.disabled=true;
const x=await fetch('/api/job',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({keywords:$('k').value,country:$('c').value,minPrice:$('p').value,minutes:$('m').value})});
if(!x.ok){$('l').textContent=await x.text();b.disabled=false;return}poll()};poll()</script></html>`;

const send = (res, code, type, body) => res.writeHead(code, { 'content-type': `${type}; charset=utf-8` }).end(body);

export const server = http.createServer(async (req, res) => {
  try {
    if (req.method === 'GET' && req.url === '/') return send(res, 200, 'text/html', HOME);
    if (req.method === 'GET' && req.url === '/api/job') return send(res, 200, 'application/json', JSON.stringify(job));
    const m = req.url.match(/^\/bao-cao\/(\d+)$/);
    if (req.method === 'GET' && m) return send(res, 200, 'text/html', await readFile(`data/${m[1]}.html`));
    if (req.method === 'POST' && req.url === '/api/stop') {
      if (!req.headers['content-type']?.startsWith('application/json')) return send(res, 415, 'text/plain', 'Cần JSON');
      signal.stop = true;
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
      Object.assign(job, { running: true, logs: ['Đang quét, có thể mất vài phút...'], id: null });
      signal = { stop: false };
      run({ keywords, country, minPrice: Number(d.minPrice) || 0, minutes: Math.max(0, Math.min(180, Number(d.minutes ?? 20) || 0)), signal, log: (s) => job.logs.push(s) })
        .then((r) => { job.id = r.id; }, (e) => job.logs.push(`Lỗi: ${e.message}`))
        .finally(() => { job.running = false; });
      return send(res, 202, 'text/plain', 'OK');
    }
    send(res, 404, 'text/plain', 'Không tìm thấy');
  } catch (e) {
    send(res, e.code === 'ENOENT' ? 404 : 400, 'text/plain', 'Yêu cầu không hợp lệ');
  }
});
server.listen(PORT, '127.0.0.1', () => console.log(`Mở http://localhost:${PORT}`));
