import http from 'node:http';
import { readFile } from 'node:fs/promises';
import { run } from './run.js';
import { APP } from './app.js';
import { listReports, trimReport } from './reports.js';

const PORT = Number(process.env.PORT) || 3000;
const job = { running: false, logs: [], id: null, progress: null, error: null, stopping: false };
let signal = {};
const send = (res, code, type, body) => res.writeHead(code, { 'content-type': `${type}; charset=utf-8` }).end(body);

export const server = http.createServer(async (req, res) => {
  try {
    if (req.method === 'GET' && req.url === '/') return send(res, 200, 'text/html', APP);
    if (req.method === 'GET' && req.url === '/api/job') return send(res, 200, 'application/json', JSON.stringify(job));
    if (req.method === 'GET' && req.url === '/api/reports') return send(res, 200, 'application/json', JSON.stringify(await listReports()));
    const one = req.url.match(/^\/api\/reports\/(\d{17})$/);
    if (req.method === 'GET' && one) return send(res, 200, 'application/json', JSON.stringify(trimReport(one[1], JSON.parse(await readFile(`data/${one[1]}.json`, 'utf8')))));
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
