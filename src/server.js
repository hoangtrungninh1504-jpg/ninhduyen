import http from 'node:http';
import { readFile } from 'node:fs/promises';
import { run } from './run.js';
import { latestTiktok, runTiktok } from './run-tiktok.js';
import { runYoutube, saveKey, youtubeState } from './run-youtube.js';
import { REGIONS } from './sources/youtube.js';
import { downloadVideo, openTiktokStore, parseHandle } from './sources/tiktok.js';
import { isDue, localDay, readSchedule, writeSchedule } from './schedule.js';
import { createReadStream } from 'node:fs';
import { stat } from 'node:fs/promises';
import { APP } from './app.js';
import { listReports, trimReport } from './reports.js';

const PORT = Number(process.env.PORT) || 3000;
const job = { kind: null, running: false, logs: [], id: null, progress: null, error: null, stopping: false };
let signal = {};
const send = (res, code, type, body) => res.writeHead(code, { 'content-type': `${type}; charset=utf-8` }).end(body);

function facebookParams(d) {
  const keywords = String(d.keywords ?? '').split(',').map((s) => s.trim()).filter(Boolean).slice(0, 10);
  const country = String(d.country ?? '').toUpperCase();
  if (!keywords.length || !/^[A-Z]{2}$/.test(country)) return null;
  return { keywords, country, minPrice: Number(d.minPrice) || 0, minutes: Math.max(0, Math.min(720, Number(d.minutes ?? 20) || 0)) };
}

function startFacebook(p) {
  Object.assign(job, { kind: 'facebook', running: true, logs: [], id: null, progress: null, error: null, stopping: false });
  signal = { stop: false };
  run({ ...p, signal, onProgress: (x) => { job.progress = x; }, log: (s) => job.logs.push(s) })
    .then((r) => { job.id = r.id; }, (e) => { job.error = `Không tạo được báo cáo: ${e.message.split('\n')[0]}`; job.logs.push(job.error); })
    .finally(() => { job.running = false; job.stopping = false; });
}

setInterval(async () => {
  try {
    const s = await readSchedule();
    if (job.running || !isDue(s)) return;
    await writeSchedule({ ...s, last: localDay(new Date()) });
    startFacebook(facebookParams(s));
  } catch (e) { console.error('Lịch quét gặp lỗi:', e.message); }
}, 30000).unref();

export const server = http.createServer(async (req, res) => {
  try {
    // Chỉ nhận yêu cầu gửi thẳng tới máy này, chặn trang web lạ trỏ tên miền về localhost.
    if (!/^(localhost|127\.0\.0\.1)(:\d+)?$/.test(req.headers.host ?? '')) return send(res, 403, 'text/plain', 'Từ chối');
    if (req.method === 'GET' && req.url === '/') return send(res, 200, 'text/html', APP);
    if (req.method === 'GET' && req.url === '/api/lich') return send(res, 200, 'application/json', JSON.stringify(await readSchedule()));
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
    const yt = req.url.match(/^\/api\/youtube(?:\/(\d{17}))?$/);
    if (req.method === 'GET' && yt) return send(res, 200, 'application/json', JSON.stringify(await youtubeState(yt[1])));
    if (req.method === 'POST' && ['/api/youtube', '/api/youtube/key'].includes(req.url)) {
      if (!req.headers['content-type']?.startsWith('application/json')) return send(res, 415, 'text/plain', 'Cần JSON');
      let body = '';
      for await (const c of req) if ((body += c).length > 10000) return send(res, 413, 'text/plain', 'Quá dài');
      const d = JSON.parse(body);
      if (req.url.endsWith('key')) {
        const key = String(d.key ?? '').trim();
        if (!/^[\w.-]{20,200}$/.test(key)) return send(res, 400, 'text/plain', 'Mã API không đúng định dạng');
        try { await saveKey(key); } catch (e) { return send(res, 400, 'text/plain', e.message); }
        return send(res, 200, 'text/plain', 'OK');
      }
      const keywords = [...new Set(String(d.keywords ?? '').split(/[,\n]/).map((s) => s.trim().slice(0, 100)).filter(Boolean))].slice(0, 10);
      if (d.region !== 'ALL' && !REGIONS.includes(d.region)) return send(res, 400, 'text/plain', 'Quốc gia không hợp lệ');
      if (job.running) return send(res, 409, 'text/plain', 'Đang có một lượt quét khác chạy');
      Object.assign(job, { kind: 'youtube', running: true, logs: [], id: null, progress: null, error: null, stopping: false });
      signal = { stop: false };
      runYoutube({ keywords, region: d.region, days: Math.max(1, Math.min(365, Number(d.days) || 7)), pages: Math.max(1, Math.min(3, Number(d.pages) || 1)), signal, onProgress: (p) => { job.progress = p; }, log: (s) => job.logs.push(s) })
        .then((r) => { job.id = r.id; }, (e) => { job.error = `Không quét được YouTube: ${e.message.split('\n')[0]}`; job.logs.push(job.error); })
        .finally(() => { job.running = false; job.stopping = false; });
      return send(res, 202, 'text/plain', 'OK');
    }
    if (req.method === 'GET' && req.url === '/api/tiktok') return send(res, 200, 'application/json', JSON.stringify(await latestTiktok()));
    const video = req.url.match(/^\/video\/(\d{5,25})$/);
    if (req.method === 'GET' && video) {
      const v = (await openTiktokStore()).videos[video[1]];
      if (!v) return send(res, 404, 'text/plain', 'Không có video này trong kho');
      try {
        const file = await downloadVideo(v);
        res.writeHead(200, { 'content-type': 'video/mp4', 'content-length': (await stat(file)).size, 'content-disposition': `attachment; filename="${v.handle}-${v.id}.mp4"` });
        return void createReadStream(file).on('error', () => res.destroy()).pipe(res);
      } catch (e) { return send(res, 502, 'text/plain', `Không tải được video: ${e.message}`); }
    }
    if (req.method === 'POST' && req.url === '/api/tiktok') {
      if (!req.headers['content-type']?.startsWith('application/json')) return send(res, 415, 'text/plain', 'Cần JSON');
      let body = '';
      for await (const c of req) if ((body += c).length > 20000) return send(res, 413, 'text/plain', 'Quá dài');
      const d = JSON.parse(body), split = (s) => String(s ?? '').split(/[,\n]/).map((x) => x.trim()).filter(Boolean);
      const keywords = split(d.keywords).slice(0, 10), given = split(d.channels), channels = [...new Set(given.map(parseHandle))];
      if (!keywords.length) return send(res, 400, 'text/plain', 'Thiếu từ khóa');
      if (channels.includes(null)) return send(res, 400, 'text/plain', `Kênh không hợp lệ: ${given.find((x) => !parseHandle(x)).slice(0, 80)}`);
      if (job.running) return send(res, 409, 'text/plain', 'Đang có một lượt quét khác chạy');
      Object.assign(job, { kind: 'tiktok', running: true, logs: [], id: null, progress: null, error: null, stopping: false });
      signal = { stop: false };
      runTiktok({ keywords, channels: channels.slice(0, 100), limit: Math.max(1, Math.min(1000, Number(d.limit) || 100)), useBrowser: d.useBrowser === true, signal, onProgress: (p) => { job.progress = p; }, log: (s) => job.logs.push(s) })
        .then((r) => { job.id = r.id; }, (e) => { job.error = `Không quét được TikTok: ${e.message.split('\n')[0]}`; job.logs.push(job.error); })
        .finally(() => { job.running = false; job.stopping = false; });
      return send(res, 202, 'text/plain', 'OK');
    }
    if (req.method === 'POST' && (req.url === '/api/job' || req.url === '/api/lich')) {
      // Bắt buộc JSON để trang web khác không thể ra lệnh cho app qua trình duyệt của người dùng.
      if (!req.headers['content-type']?.startsWith('application/json')) return send(res, 415, 'text/plain', 'Cần JSON');
      let body = '';
      for await (const c of req) if ((body += c).length > 10000) return send(res, 413, 'text/plain', 'Quá dài');
      const d = JSON.parse(body), p = facebookParams(d);
      if (!p) return send(res, 400, 'text/plain', 'Thiếu từ khóa hoặc sai mã quốc gia');
      if (req.url === '/api/lich') {
        if (!/^([01]\d|2[0-3]):[0-5]\d$/.test(d.time)) return send(res, 400, 'text/plain', 'Giờ không hợp lệ');
        const old = await readSchedule();
        await writeSchedule({ ...p, minutes: Math.max(10, p.minutes), keywords: p.keywords.join(', '), enabled: d.enabled === true, time: d.time, last: old.last ?? null });
        return send(res, 200, 'text/plain', 'OK');
      }
      if (job.running) return send(res, 409, 'text/plain', 'Đang có một lượt quét khác chạy');
      startFacebook(p);
      return send(res, 202, 'text/plain', 'OK');
    }
    send(res, 404, 'text/plain', 'Không tìm thấy');
  } catch (e) {
    send(res, e.code === 'ENOENT' ? 404 : 400, 'text/plain', 'Yêu cầu không hợp lệ');
  }
});
server.listen(PORT, '127.0.0.1', () => console.log(`Mở http://localhost:${PORT}`));
