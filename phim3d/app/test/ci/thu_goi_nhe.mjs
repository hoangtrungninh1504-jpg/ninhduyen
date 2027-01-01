// Thử gói nhẹ như người dùng: node app/test/ci/thu_goi_nhe.mjs <thư mục đã giải nén> [thư mục giữ kết quả]
// Mở app bằng tệp người dùng bấm, bấm Cài phần còn thiếu, chờ app tự cài Python, Blender, ffmpeg, giọng đọc, rồi làm một phim 4 giây.
import { spawn, spawnSync } from 'node:child_process';
import { copyFileSync, existsSync, mkdirSync, openSync, readFileSync, readdirSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const CI = path.dirname(fileURLToPath(import.meta.url)), WIN = process.platform === 'win32', [goi, dich] = process.argv.slice(2), G = path.resolve(goi), CONG = 4390, U = `http://127.0.0.1:${CONG}`;
const ngu = (ms) => new Promise((r) => { setTimeout(r, ms); }), dau = Date.now(), luc = () => `${((Date.now() - dau) / 1000).toFixed(0)}s`, nhatKy = [];
const ghi = (...s) => { const d = `[${luc()}] ${s.join(' ')}`; console.log(d); nhatKy.push(d); };
const giu = (f, ten) => { if (!dich || !existsSync(f)) return; mkdirSync(dich, { recursive: true }); copyFileSync(f, path.join(dich, ten)); };
const xong = (ma) => { if (dich) { mkdirSync(dich, { recursive: true }); writeFileSync(path.join(dich, 'goi_nhe.txt'), nhatKy.join('\n')); } try { const d = path.join(G, '.moi_truong', 'nhat_ky'); for (const f of readdirSync(d)) giu(path.join(d, f), `nhat_ky_${f}`); } catch { /* chưa có nhật ký */ } process.exit(ma); };
const hong = (s) => { ghi('HỎNG:', s); console.log(`::error title=NTV gói nhẹ::${String(s).split('\n').join('%0A').slice(0, 3000)}`); xong(1); };
const api = async (d, than) => { const r = await fetch(U + d, { signal: AbortSignal.timeout(120000), ...(than ? { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(than) } : {}) }); const t = await r.text(); if (!r.ok) hong(`${d} trả lời ${r.status}: ${t.slice(0, 500)}`); return JSON.parse(t); };
const trang = async () => { await fetch(`${U}/api/song`).catch(() => {}); return api('/api/trang-thai'); }; // như một cửa sổ đang mở, kẻo app tự tắt

if (existsSync(path.join(G, 'bo_chay'))) hong('đây không phải gói nhẹ: có sẵn bo_chay');
const env = { ...process.env, NTV_CONG: String(CONG), NTV_CLAUDE: path.join(CI, 'claude_goi.mjs') };
if (WIN) { for (const t of ['python', 'py', 'ffmpeg']) { const r = spawnSync('where.exe', [t], { encoding: 'utf8' }); ghi(`${t}:`, r.status === 0 ? r.stdout.trim().split(/\r?\n/).join(' ; ') : 'máy không có'); } spawnSync('powershell.exe', ['-NoProfile', '-Command', 'Start-Process -FilePath $env:L'], { env: { ...env, L: path.join(G, 'NTVRenderVideoGame.bat') }, stdio: 'inherit' }); }
else { const f = openSync(path.join(G, 'mo.log'), 'w'); spawn('sh', ['app/chay.sh'], { cwd: G, env: { ...env, NTV_KHONG_MO: '1' }, detached: true, stdio: ['ignore', f, f] }).unref(); }
for (let i = 0; ; i++) { if (await fetch(`${U}/api/song`).then((r) => r.ok, () => false)) break; if (i > 180) hong('90 giây rồi app chưa mở'); await ngu(500); }
ghi('App đã mở');

await api('/api/cai-dat', {}); let buoc = '';
for (const h = Date.now() + 25 * 60000; ;) {
  const { cai, moi_truong: m } = await trang(), b = cai.tien_do?.buoc; if (b && b !== buoc) ghi('Cài:', buoc = b);
  if (!cai.chay && cai.loi) hong(`Cài không xong: ${cai.loi}`);
  if (!cai.chay && m) { for (const x of m.muc) ghi(`  ${x.tot ? 'được ' : 'THIẾU'} ${x.ten}: ${x.chu}`); if (!m.san) hong('Cài xong mà app vẫn báo chưa sẵn sàng'); break; }
  if (Date.now() > h) hong(`Cài quá 25 phút, đang ở bước "${buoc}"`); await ngu(1000);
}
ghi('Cài xong');

const { id } = await api('/api/viec', { prompt: 'Bé Na chúc Tết Lam Lam', boi_canh: 'tu_chon', chat_luong: 'nhap', dai: 4, phu_de: true, am_thanh: { giong: true, tu_dong: true } }); buoc = '';
for (const h = Date.now() + 25 * 60000; ;) {
  const v = (await trang()).viec.find((x) => x.id === id), b = v.buoc; if (b !== buoc) ghi('Phim:', buoc = b);
  if (v.trang_thai === 'xong') break; if (!['cho', 'claude', 'render', 'ghep'].includes(v.trang_thai)) hong(`Phim ${v.trang_thai}: ${v.loi}`);
  if (Date.now() > h) hong(`Làm phim quá 25 phút, đang ở bước "${buoc}"`); await ngu(1000);
}
const D = path.join(G, 'du_an', id), f = path.join(D, 'phim.mp4'); giu(f, 'phim_goi_nhe.mp4'); giu(path.join(D, 'bia.png'), 'bia_goi_nhe.png');
const ff = WIN ? path.join(G, '.moi_truong', 'bin', 'ffmpeg.exe') : 'ffmpeg', kem = existsSync(ff) ? ff : timFf(path.join(G, '.moi_truong')), r = spawnSync(kem, ['-hide_banner', '-i', f, '-af', 'volumedetect', '-f', 'null', '-'], { encoding: 'utf8' }), t = r.stderr;
function timFf(d) { for (const x of readdirSync(d, { withFileTypes: true })) { const p = path.join(d, x.name); if (x.isFile() && /^ffmpeg(\.exe)?$/.test(x.name)) return p; if (x.isDirectory() && !/^(Lib|lib|lib64|Include|include)$/.test(x.name)) { const y = timFf(p); if (y) return y; } } return d === path.join(G, '.moi_truong') ? 'ffmpeg' : null; }
const dai = /Duration: 00:00:0([\d.]+)/.exec(t)?.[1], to = Number(/mean_volume: (-?[\d.]+) dB/.exec(t)?.[1]), loi = JSON.parse(readFileSync(path.join(D, 'phan_canh.json'), 'utf8')).loi.map((x) => x.chu);
ghi(`Phim: ${dai} giây, tiếng trung bình ${to} dB, lời: ${loi.join(' | ')}`);
if (Math.abs(Number(dai) - 4) > .15 || !/Video: h264.*640x360/.test(t) || !/Audio: aac/.test(t)) hong(`Phim không đúng khuôn:\n${t.slice(-1500)}`);
if (!(to > -40)) hong('Phim câm hoặc quá nhỏ tiếng'); if (loi.length !== 2) hong('Phim thiếu lời nói');
const may = (await trang()).viec.find((x) => x.id === id); ghi(`Máy vẽ: ${may.may ?? '?'}, ${may.phan_mem ? 'bằng bộ xử lý' : 'bằng card'}`); ghi('ĐẠT'); xong(0);
