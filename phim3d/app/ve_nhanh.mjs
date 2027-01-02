// Máy vẽ nhanh: mở trang web3d trong trình duyệt ẩn để card đồ họa vẽ từng khung, rồi rót thẳng khung vào ffmpeg.
// Mọi thứ nằm trong máy: máy chủ riêng ở 127.0.0.1, mã ngẫu nhiên, hồ sơ trình duyệt tạm, không đụng hồ sơ của người dùng.
import http from 'node:http';
import { spawn } from 'node:child_process';
import { randomBytes } from 'node:crypto';
import { createReadStream, existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, realpathSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { rm } from 'node:fs/promises';
import { availableParallelism, cpus, freemem, homedir, tmpdir, totalmem } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { chay, doiTen, heThong, hoi } from './tien_trinh.mjs';
import { henThuc, lanNgu } from './gio_thuc.mjs';
import { canhCon, envCoDau } from './canh_con.mjs';
import { chacDan } from './khong_dung.mjs';
import { pngNho } from './anh_nho.mjs';

const WIN = process.platform === 'win32', FPS = 24;
/** Chờ trình duyệt mở trang vẽ. Ổ cứng chậm cộng trình diệt virus quét có thể mất cả phút; bỏ cuộc sớm là phim rơi xuống Blender, lâu gấp nhiều lần. */
const CHO_MO = 120000;
export const WEB3D = process.env.NTV_WEB3D || path.join(path.dirname(fileURLToPath(import.meta.url)), 'web3d');
const KIEU = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.mjs': 'text/javascript; charset=utf-8', '.json': 'application/json', '.png': 'image/png', '.jpg': 'image/jpeg', '.webp': 'image/webp', '.wasm': 'application/wasm', '.css': 'text/css' };
const CSP = "default-src 'none'; script-src 'self' 'unsafe-inline' 'wasm-unsafe-eval'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; connect-src 'self' data: blob:; worker-src 'self' blob:; base-uri 'none'; form-action 'none'; frame-ancestors 'none'";

// Chỉnh tay khi đo máy yếu, ví dụ NTV_VE_THEM="msaa=2&ao=0": ít lớp khử răng cưa hơn, bỏ tối khe; mt=0 bỏ phản chiếu, kv=0 bỏ bóng trời; bu=0 bỏ phần bù sáng cho nhân vật; nhe=1 bật chế độ nhẹ (tự bật khi vẽ bằng bộ xử lý), nhe=0 cấm; don=0 không tự dọn bộ nhớ, don=1 dọn sau mỗi khung (để thử).
export const themVe = (s = process.env.NTV_VE_THEM ?? '') => /^(msaa|ao|mt|kv|bu|nhe|don)=\d(&(msaa|ao|mt|kv|bu|nhe|don)=\d)*$/.test(s) ? `&${s}` : '';

/** Lỗi của máy vẽ nhanh. doiMay: hỏng ở trình duyệt hay card, nên thử trình duyệt khác. maHoa: hỏng ở bộ mã hóa của card.
 *  thuLai: hỏng nhất thời (card bị ngắt, trình duyệt sập, máy vừa ngủ dậy), nên mở lại một lần. hetDia: ổ đĩa đầy, cách vẽ nào cũng hỏng. */
export class LoiVeNhanh extends Error { constructor(s, them = {}) { super(s); Object.assign(this, them); } }

/* ── Trình duyệt ── */

/** Mọi trình duyệt nhân Chromium có trên máy, ưu tiên từ trên xuống. NTV_TRINH_DUYET ép dùng đúng một tệp. */
export function dsTrinhDuyet({ nen = process.platform, env = process.env, co = existsSync } = {}) {
  if (env.NTV_TRINH_DUYET) return co(env.NTV_TRINH_DUYET) ? [env.NTV_TRINH_DUYET] : [];
  const ra = [];
  if (nen === 'win32') {
    const goc = [env['ProgramFiles(x86)'], env.ProgramFiles, env.ProgramW6432, env.LOCALAPPDATA].filter(Boolean);
    for (const t of [['Microsoft', 'Edge', 'Application', 'msedge.exe'], ['Google', 'Chrome', 'Application', 'chrome.exe'], ['BraveSoftware', 'Brave-Browser', 'Application', 'brave.exe']]) for (const g of goc) ra.push(path.win32.join(g, ...t));
  } else {
    for (const t of ['google-chrome', 'google-chrome-stable', 'microsoft-edge', 'microsoft-edge-stable', 'brave-browser', 'chromium', 'chromium-browser']) for (const d of [...(env.PATH ?? '').split(':').filter((x) => x.startsWith('/')), '/usr/bin', '/usr/local/bin', '/snap/bin']) ra.push(path.posix.join(d, t));
    // Bản chính hãng đứng trước vì vài bản Linux chặn lớp bảo vệ của Chromium tự cài.
    ra.push('/opt/google/chrome/chrome', '/opt/microsoft/msedge/msedge', path.posix.join(env.HOME || homedir(), '.local/bin/chromium'), '/opt/pw-browsers/chromium');
  }
  // Nhiều tên cùng trỏ một trình duyệt: thử một lần thôi, để lượt thứ hai dành cho trình duyệt khác.
  const that = (f) => { try { return realpathSync(f); } catch { return f; } }, da = new Set();
  return ra.filter((f) => co(f) && !da.has(that(f)) && da.add(that(f)));
}
export const timTrinhDuyet = (tc) => dsTrinhDuyet(tc)[0] ?? null;

export function tenTrinhDuyet(f) {
  const t = path.basename(String(f).replace(/\\/g, '/')).toLowerCase();
  return /edge/.test(t) ? 'Microsoft Edge' : /brave/.test(t) ? 'Brave' : /chromium/.test(t) ? 'Chromium' : /chrome/.test(t) ? 'Google Chrome' : t;
}

/** Tên card dễ đọc từ chuỗi của ANGLE: "ANGLE (AMD, AMD Radeon 780M Graphics (0x15BF) Direct3D11 vs_5_0 ps_5_0, D3D11)". */
export function tenCard(s) {
  const m = /^ANGLE \([^,]*, (.*?)(?:, [^,]*)?\)$/.exec(String(s ?? '').trim());
  return ((m?.[1] ?? String(s ?? '')).replace(/\s*\(0x[0-9a-f]+\)/gi, '').replace(/\s+(?:Direct3D|OpenGL|vs_\d).*$/i, '').trim() || 'không rõ').slice(0, 120);
}
export const laPhanMem = (s) => /swiftshader|llvmpipe|softpipe|lavapipe|basic render|\bwarp\b|software/i.test(String(s ?? ''));

/** cach: { bo, them } bớt và thêm tham số để vẽ bằng card người dùng chọn (card.mjs). */
export function thamSoTrinhDuyet({ tep, hoSo, url, cong, nen = process.platform, goc = process.getuid?.() === 0, cach = null }) {
  const ts = [
    '--headless=new', `--user-data-dir=${hoSo}`, '--no-first-run', '--no-default-browser-check', '--hide-crash-restore-bubble',
    '--disable-extensions', '--disable-sync', '--disable-background-networking', '--disable-component-update', '--disable-default-apps', '--disable-domain-reliability', '--disable-breakpad', '--disable-crash-reporter',
    '--disable-search-engine-choice-screen', '--metrics-recording-only', '--mute-audio', '--password-store=basic', '--use-mock-keychain',
    // Trang này là của app và chỉ được nói chuyện với đúng cổng của app; proxy của máy không liên quan.
    '--no-proxy-server', '--host-resolver-rules=MAP * ~NOTFOUND , EXCLUDE 127.0.0.1',
    // Vẽ bằng card thật kể cả khi không có cửa sổ, và không bị làm chậm vì chạy nền.
    '--js-flags=--expose-gc', /* để trang tự dọn khung đã gửi, xem ve.js */ '--enable-gpu', '--ignore-gpu-blocklist', '--force_high_performance_gpu', '--enable-unsafe-swiftshader', '--disable-gpu-watchdog', '--disable-gpu-vsync', '--disable-frame-rate-limit',
    '--disable-background-timer-throttling', '--disable-renderer-backgrounding', '--disable-backgrounding-occluded-windows', '--disable-hang-monitor',
    '--disable-features=CalculateNativeWinOcclusion,Translate,MediaRouter,OptimizationHints,msEdgeFirstRunExperience',
    ...(nen === 'win32' ? ['--use-angle=d3d11'] : []),
    ...(/edge/i.test(tep) ? ['--edge-skip-compat-layer-relaunch'] : []), // Edge tự mở lại chính nó thì app mất dấu tiến trình
    ...(nen === 'linux' && goc ? ['--no-sandbox'] : []),
    '--window-size=640,360',
  ];
  return [...ts.filter((t) => !cach?.bo?.includes(t)), ...(cach?.them ?? []), url];
}

/* Chạy trước mã của trang: báo lỗi, báo tên card, và tự đóng khi app đã tắt đột ngột. */
const GIUP = `(() => {
  const gui = (d, x) => fetch(d, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(x) }).catch(() => {});
  const chu = (e) => String(e?.stack || e?.message || e).slice(0, 1500);
  addEventListener('error', (e) => { if (e.target && e.target !== window && (e.target.src || e.target.href)) gui('/loi', { loi: 'Không tải được ' + (e.target.src || e.target.href) }); else gui('/loi', { loi: chu(e.error || e.message) }); }, true);
  addEventListener('unhandledrejection', (e) => gui('/loi', { loi: chu(e.reason) }));
  fetch('/giu').catch(() => {}); // app giữ yêu cầu này không trả lời: trang sập là app biết ngay
  let mat = 0; setInterval(() => fetch('/tim').then(() => { mat = 0; }, () => { if (++mat > 3) window.close(); }), 2000);
  const g = document.createElement('canvas').getContext('webgl2', { powerPreference: 'high-performance' });
  if (!g) return gui('/loi', { loi: 'Trình duyệt không mở được WebGL2', card: true });
  const x = g.getExtension('WEBGL_debug_renderer_info');
  gui('/may', { may: String(g.getParameter(x ? x.UNMASKED_RENDERER_WEBGL : g.RENDERER)) });
  g.getExtension('WEBGL_lose_context')?.loseContext();
})();`;

export const laHetDia = (s) => /No space left on device|ENOSPC|not enough space on the disk/i.test(String(s ?? ''));

/** Giết những tiến trình trình duyệt còn sót của đúng hồ sơ tạm này (chỉ khi xóa hồ sơ không được trên Windows).
 *  Dòng lệnh của chính PowerShell cũng chứa tên hồ sơ nên phải trừ nó ra, không thì nó tự giết mình trước. */
export function lenhDonSot(hoSo) {
  const ten = path.win32.basename(hoSo); if (!/^ntv_ve_\w{6}$/.test(ten)) return null;
  return `Get-CimInstance Win32_Process | Where-Object { $_.ProcessId -ne $PID -and $_.CommandLine -like '*user-data-dir=*${ten}*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }`;
}
async function donSotWindows(hoSo) {
  const lenh = lenhDonSot(hoSo); if (!lenh) return;
  await hoi(heThong('WindowsPowerShell', 'v1.0', 'powershell.exe'), ['-NoProfile', '-NonInteractive', '-Command', lenh], { hanGiay: 20 });
}

const conSong = (pid) => { try { process.kill(pid, 0); return true; } catch (e) { return e.code === 'EPERM'; } };
const TEP_CHU = 'ntv_chu.txt'; // số tiến trình của app đã tạo hồ sơ

/** Dọn hồ sơ tạm mà app tạo ra nó đã tắt ngang, kể cả trình duyệt còn chạy ngầm trên hồ sơ đó. */
export async function donHoSoCu(goc = tmpdir()) {
  let ds; try { ds = readdirSync(goc); } catch { return; }
  for (const t of ds) {
    if (!/^ntv_(ve|mh)_\w{6}$/.test(t)) continue;
    const f = path.join(goc, t);
    try {
      let chu = 0; try { chu = Number(readFileSync(path.join(f, TEP_CHU), 'utf8')); } catch { /* bản cũ không ghi */ }
      if (chu > 0 ? conSong(chu) && Date.now() - statSync(f).mtimeMs < 86400e3 : Date.now() - statSync(f).mtimeMs < 86400e3) continue;
      if (process.platform === 'linux') for (const p of readdirSync('/proc')) if (/^\d+$/.test(p)) try { if (readFileSync(`/proc/${p}/cmdline`, 'utf8').split('\0').includes(`--user-data-dir=${f}`)) process.kill(+p, 'SIGKILL'); } catch { /* vừa thoát */ }
      const xoa = () => rm(f, { recursive: true, force: true, maxRetries: 3, retryDelay: 100 }).then(() => true, () => false);
      if (!(await xoa()) && WIN) { await donSotWindows(f); await xoa(); }
    } catch { /* đang bị giữ: lần sau dọn */ }
  }
}

/** Mở máy chủ riêng cùng một trình duyệt ẩn. xuLy(req, res, url) trả false khi không nhận đường dẫn đó. */
async function moPhien({ trinhDuyet, cach = null, themUrl = '', trang, xuLy, tep = () => null, hanMoMs = CHO_MO, tinHieu }) {
  donHoSoCu(); // chạy song song, không bắt lượt vẽ chờ
  const ma = randomBytes(24).toString('hex'), hoSo = mkdtempSync(path.join(tmpdir(), 'ntv_ve_')); writeFileSync(path.join(hoSo, TEP_CHU), String(process.pid));
  const p = { may: null, trangDaMo: false, dong: false };
  p.hong = new Promise((_, h) => { p.baoHong = h; }); p.hong.catch(() => {});
  p.coMay = new Promise((x) => { p.baoMay = x; });
  let cong;
  const srv = http.createServer(async (req, res) => {
    const gui = (m, than = '', kieu = 'text/plain') => { if (res.headersSent) return; res.writeHead(m, { 'content-type': kieu, 'cache-control': 'no-store', 'x-content-type-options': 'nosniff', 'referrer-policy': 'no-referrer', 'cross-origin-resource-policy': 'same-origin' }); res.end(than); };
    try {
      const chu = `127.0.0.1:${cong}`, u = new URL(req.url, `http://${chu}`), duong = u.pathname;
      const phep = req.headers.host === chu && (req.headers.origin === undefined || req.headers.origin === `http://${chu}`) && (u.searchParams.get('viec') === ma || req.headers['x-viec'] === ma || (req.headers.cookie ?? '').split(/;\s*/).includes(`ntv=${ma}`));
      if (!phep) { req.resume(); return gui(403, 'Từ chối'); }
      if (req.method === 'POST') {
        if (duong === '/may' || duong === '/loi') {
          let s = ''; for await (const c of req) if (s.length < 20000) s += c;
          let d = {}; try { d = JSON.parse(s); } catch { d = { loi: s }; }
          gui(204);
          if (duong === '/loi') p.baoHong(new LoiVeNhanh(d.card ? d.loi : `Trang vẽ báo lỗi: ${String(d.loi).slice(0, 600)}`, { doiMay: d.card === true, thuLai: d.mat === true }));
          else { p.may = String(d.may).slice(0, 300); p.baoMay(p.may); }
          return;
        }
        if (await xuLy(req, res, duong, gui) === false) { req.resume(); gui(404); }
        return;
      }
      if (req.method !== 'GET') return gui(405);
      if (duong === '/tim') return gui(204);
      // Không trả lời. Kết nối đứt khi app chưa đóng nghĩa là trang đã sập; chờ một nhịp để lỗi rõ hơn (trình duyệt tự đóng) tới trước.
      if (duong === '/giu') return void res.on('close', () => { if (!p.dong) setTimeout(() => p.baoHong(new LoiVeNhanh('Trang vẽ bị sập giữa chừng, có thể do thiếu bộ nhớ.', { doiMay: true, thuLai: true })), 700).unref(); });
      if (duong === '/ve.html') {
        p.trangDaMo = true;
        const h = trang(), m = /<head[^>]*>/i.exec(h) ?? /<html[^>]*>/i.exec(h) ?? /<!doctype[^>]*>/i.exec(h), j = m ? m.index + m[0].length : 0; // trước mọi mã khác, sau doctype
        res.writeHead(200, { 'content-type': KIEU['.html'], 'cache-control': 'no-store', 'content-security-policy': CSP, 'x-content-type-options': 'nosniff', 'referrer-policy': 'no-referrer', 'set-cookie': `ntv=${ma}; Path=/; HttpOnly; SameSite=Strict` });
        return res.end(`${h.slice(0, j)}<script src="/_giup.js"></script>${h.slice(j)}`);
      }
      if (duong === '/_giup.js') return gui(200, GIUP, KIEU['.js']);
      if (duong === '/favicon.ico') return gui(204);
      const t = tep(duong);
      if (t && 'than' in t) return gui(200, t.than, t.kieu);
      if (!t) return gui(404);
      res.writeHead(200, { 'content-type': KIEU[path.extname(t.f).toLowerCase()] ?? 'application/octet-stream', 'content-length': statSync(t.f).size, 'cache-control': 'no-store', 'x-content-type-options': 'nosniff' });
      createReadStream(t.f, { highWaterMark: 1 << 20 }).on('error', () => res.destroy()).pipe(res);
    } catch (e) { if (!p.dong) p.baoHong(e instanceof LoiVeNhanh ? e : new LoiVeNhanh(`Máy vẽ nhanh gặp lỗi: ${e.message}`)); res.destroy(); }
  });
  srv.requestTimeout = 0; srv.headersTimeout = 0; srv.keepAliveTimeout = 60000;
  let t = null, hen = null;
  const huy = () => p.baoHong(new LoiVeNhanh('Đã hủy', { huy: true }));
  p.dongLai = async () => {
    if (p.dong) return; p.dong = true;
    clearTimeout(hen); tinHieu?.removeEventListener('abort', huy);
    t?.huy(); srv.close(); srv.closeAllConnections();
    if (t) await Promise.race([t.xong, new Promise((r) => setTimeout(r, 5000).unref())]);
    const xoa = () => rm(hoSo, { recursive: true, force: true, maxRetries: 6, retryDelay: 150 }).then(() => true, () => false);
    if (!(await xoa()) && WIN) { await donSotWindows(hoSo); await xoa(); }
  };
  try {
    if (tinHieu?.aborted) throw new LoiVeNhanh('Đã hủy', { huy: true });
    tinHieu?.addEventListener('abort', huy, { once: true });
    await new Promise((r, h) => { srv.once('error', h); srv.listen(0, '127.0.0.1', r); }); cong = srv.address().port;
    const url = `http://127.0.0.1:${cong}/ve.html?viec=${ma}${themUrl}`, ts = thamSoTrinhDuyet({ tep: trinhDuyet, hoSo, url, cach }), tc = cach?.env ? { env: { ...process.env, ...cach.env } } : {};
    t = /\.mjs$/.test(trinhDuyet) ? chay(process.execPath, [trinhDuyet, ...ts], tc) : chay(trinhDuyet, ts, tc); // .mjs: trình duyệt giả khi thử
    const ten = tenTrinhDuyet(trinhDuyet);
    t.xong.then((r) => {
      if (p.dong) return;
      const hong = () => p.baoHong(new LoiVeNhanh(`${ten} đã tự đóng${r.ma === null || r.ma === undefined ? '' : ` (mã ${r.ma})`}. ${r.loi ?? r.duoi.slice(-2).join(' ')}`.trim(), { doiMay: true, thuLai: p.may !== null }));
      // Thoát êm mà trang chưa mở: có thể nó giao việc cho tiến trình khác, chờ thêm một chút.
      if (r.ma === 0 && !p.trangDaMo) setTimeout(() => { if (!p.trangDaMo) hong(); }, Math.min(8000, hanMoMs)).unref(); else hong();
    });
    hen = henThuc(() => { if (p.may === null) p.baoHong(new LoiVeNhanh(`${ten} không mở được trang vẽ sau ${Math.round(hanMoMs / 1000)} giây.`, { doiMay: true })); }, hanMoMs);
  } catch (e) { await p.dongLai(); throw e; }
  return p;
}

/** Mở thử trình duyệt một lần để biết nó vẽ bằng card nào. */
export async function thuTrinhDuyet({ trinhDuyet = timTrinhDuyet(), cach = null, tinHieu, hanMoMs = CHO_MO } = {}) {
  if (!trinhDuyet) throw new LoiVeNhanh('Không thấy Microsoft Edge, Chrome hay trình duyệt cùng loại trên máy.');
  const p = await moPhien({ trinhDuyet, cach, tinHieu, hanMoMs, trang: () => '<!DOCTYPE html><html><head><meta charset="utf-8"></head><body></body></html>', xuLy: () => false });
  try { const may = await Promise.race([p.coMay, p.hong]); return { trinhDuyet, chuoi: may, mayVe: tenCard(may), phanMem: laPhanMem(may) }; } finally { await p.dongLai(); }
}

/* ── ffmpeg ── */

/** ngan: cạnh ngắn của khung hình, để khung dọc 1080x1920 được tính như 1080p. */
const X264 = (ngan) => ['-c:v', 'libx264', '-preset', 'veryfast', '-crf', ngan > 1080 ? '19' : '18', '-pix_fmt', 'yuv420p'];
const MA_HOA_CARD = {
  h264_amf: ['-c:v', 'h264_amf', '-usage', 'transcoding', '-quality', 'quality', '-rc', 'cqp', '-qp_i', '18', '-qp_p', '20', '-pix_fmt', 'yuv420p'],
  h264_nvenc: ['-c:v', 'h264_nvenc', '-preset', 'p5', '-rc', 'vbr', '-cq', '19', '-b:v', '0', '-pix_fmt', 'yuv420p'],
  h264_qsv: ['-c:v', 'h264_qsv', '-preset', 'medium', '-global_quality', '19', '-pix_fmt', 'nv12'],
};
const daThu = new Map();

/** Chọn bộ mã hóa. Từ 1080p trở xuống, libx264 veryfast nhanh hơn hẳn tốc độ vẽ và đẹp hơn nên không cần nhờ card.
 *  Trên cỡ đó mới thử bộ mã hóa của card: phải mã hóa thật được một giây hình đúng cỡ rồi đọc lại đủ khung mới dùng. */
export async function chonMaHoa({ ffmpeg, rong, cao, nen = process.platform, epThu = false, tinHieu }) {
  const ngan = Math.min(rong, cao);
  if (ngan <= 1080 && !epThu) return X264(ngan);
  const khoa = `${ffmpeg}|${rong}x${cao}`; if (daThu.has(khoa)) return daThu.get(khoa);
  let chon = X264(ngan);
  const tam = mkdtempSync(path.join(tmpdir(), 'ntv_mh_')), f = path.join(tam, 'thu.mp4');
  try {
    for (const [ten, ts] of Object.entries(MA_HOA_CARD)) {
      if (nen !== 'win32' && ten === 'h264_amf') continue;
      const r = await hoi(ffmpeg, ['-y', '-nostdin', '-loglevel', 'error', '-f', 'lavfi', '-i', `testsrc2=s=${rong}x${cao}:r=${FPS}:d=1`, ...ts, f], { hanGiay: 25, tinHieu });
      if (tinHieu?.aborted) return chon;
      if (r.ma !== 0 || !existsSync(f) || statSync(f).size < 2000) continue;
      const d = await hoi(ffmpeg, ['-nostdin', '-loglevel', 'error', '-i', f, '-map', '0:v', '-f', 'framecrc', '-'], { hanGiay: 25, tinHieu });
      if (d.ma === 0 && d.ra.split('\n').filter((l) => /^\d/.test(l)).length === FPS) { chon = ts; break; }
    }
  } finally { rmSync(tam, { recursive: true, force: true }); }
  if (!tinHieu?.aborted) daThu.set(khoa, chon);
  return chon;
}

/** Tham số ffmpeg: hình thô từ stdin, ghép tiếng đúng như phim.ghep(), ghi màu theo chuẩn BT.709. */
/** Lọc tiếng của cả phim: mỗi tiếng vào đúng giờ của nó rồi trộn. */
const locTieng = (tieng) => `${tieng.map(([t], i) => `[${i + 1}:a]adelay=${Math.trunc(t * 1000)}:all=1[a${i}]`).join(';')};${tieng.map((_, i) => `[a${i}]`).join('')}amix=inputs=${tieng.length}:normalize=0[a]`;
export function thamSoFfmpeg({ rong, cao, tong, tieng = [], lat = false, maHoa, tepRa, it = false }) {
  const ts = ['-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', `${rong}x${cao}`, '-framerate', String(FPS), '-thread_queue_size', it ? '1' : '8', '-i', 'pipe:0'];
  for (const [, w] of tieng) ts.push('-i', path.resolve(w));
  const hinh = `[0:v]${lat ? 'vflip,' : ''}scale=out_color_matrix=bt709:out_range=tv,format=${maHoa.at(-1)},setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709[v]`; // ffmpeg từ 7.1 lấy thẻ màu theo khung hình, bỏ qua -colorspace ở đầu ra
  const am = tieng.length ? `;${locTieng(tieng)}` : '';
  return [...ts, ...(it ? ['-filter_complex_threads', '1'] : []), '-filter_complex', hinh + am, '-map', '[v]', ...(tieng.length ? ['-map', '[a]'] : []), ...maHoa, ...(it && maHoa[1] === 'libx264' ? ['-threads', '4', '-x264-params', 'sliced-threads=1:sync-lookahead=0:rc-lookahead=5'] : []),
    '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', '-movflags', '+faststart', '-t', String(tong / FPS), path.resolve(tepRa)];
}

function moFfmpeg(ffmpeg, ts, cwd) {
  const con = spawn(ffmpeg, ts, { cwd, env: envCoDau(), shell: false, windowsHide: true, stdio: ['pipe', 'ignore', 'pipe'] }); canhCon(con.pid);
  let duoi = '', chet = false; con.stderr.on('data', (b) => { duoi = (duoi + b).slice(-1500); }); con.stdin.on('error', () => {});
  const xong = new Promise((r) => { con.on('error', (e) => { chet = true; r({ ma: -1, duoi: e.message }); }); con.on('close', (ma) => { chet = true; r({ ma, duoi }); }); });
  return {
    xong, het: () => con.stdin.end(), giet: () => { if (!chet) con.kill('SIGKILL'); },
    /** Ghi một khúc, chờ khi ffmpeg chưa kịp nhận. */
    async ghi(b) {
      if (chet || con.stdin.destroyed) return false;
      if (con.stdin.write(b)) return true;
      let khi; const thoat = new Promise((r) => { khi = r; con.stdin.once('drain', r); });
      await Promise.race([thoat, xong]); con.stdin.off('drain', khi); return !chet;
    },
  };
}

/* ── Vẽ cả phim ── */

/** Chỉ trả tệp nằm thật trong thư mục cho phép. */
export function tepTrong(goc, duong) {
  let r; try { r = decodeURIComponent(duong); } catch { return null; }
  if (/[\\:\0]/.test(r) || r.split('/').some((x) => x === '..' || x.startsWith('.'))) return null;
  try { const g = realpathSync(goc), f = realpathSync(path.join(g, r)); return f.startsWith(g + path.sep) && statSync(f).isFile() ? f : null; } catch { return null; }
}

/** Một lượt vẽ: trang vẽ gửi khung, app rót đúng thứ tự vào một ffmpeg. so > 1: chừng ấy trình duyệt vẽ xen kẽ khung (1, 5, 9... rồi 2, 6, 10...),
 *  nên phim ra giống từng byte so với một trình duyệt. Một trình duyệt sập thì chỉ nó mở lại và vẽ nốt những khung của nó. */
async function veMotLuot({ cach, bot = '', canhJson, phimJson, thuMucCanh, tepRa, rong, cao, tong, tieng, ffmpeg, baoKhung, baoMay, tinHieu, trinhDuyet, maHoa, hanMoMs, hanKhungMs, anh, dau, den, it, ds, baoAnh, raTrong, so = 1 }) {
  const co = rong * cao * 4, cho = new Map(), tam = ds ? tepRa : tepRa.replace(/(\.\w+)$/, '_tam$1');
  let tiep = 0, dangGhi = false, soDo = {}, ff = null, lat = null, henKhung = null, xongHinh, hongHet, het = false, lucDau = 0, lucAnh = 0, dangNen = false;
  const duHinh = new Promise((r, h) => { xongHinh = r; hongHet = h; }), ps = Array(so).fill(null); duHinh.catch(() => {});
  const dongHo = () => { clearTimeout(henKhung); henKhung = henThuc(() => ps[tiep % so]?.baoHong(new LoiVeNhanh(`Trang vẽ đứng ở khung ${tiep}/${tong} quá ${Math.round(hanKhungMs / 1000)} giây.`, { doiMay: tiep === 0, thuLai: tiep > 0 })), hanKhungMs); };
  const loiFf = (r) => laHetDia(r.duoi) ? new LoiVeNhanh('Ổ đĩa đã đầy nên không ghi được phim. Dọn bớt chỗ trống rồi bấm Làm lại.', { hetDia: true }) : new LoiVeNhanh(`Ghép video dừng giữa chừng: ${r.duoi.trim().slice(-300) || `mã ${r.ma}`}`, { maHoa: true });
  // Khung chưa tới lượt thì chưa đọc: dữ liệu nằm lại ở trình duyệt, nên bộ nhớ không phình khi ffmpeg chậm.
  const rot = async () => {
    if (dangGhi) return; dangGhi = true; let chu = ps[tiep % so];
    try {
      while (cho.has(tiep)) {
        chu = ps[tiep % so]; // trình duyệt đã gửi khung này: nó sập thì chỉ nó phải mở lại
        const { req, gui, l } = cho.get(tiep); cho.delete(tiep);
        if (!ff) {
          lat = l; lucDau = Date.now();
          ff = moFfmpeg(ffmpeg, anh ? ['-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', `${rong}x${cao}`, '-i', 'pipe:0', ...(l ? ['-vf', 'vflip'] : []), ...(ds ? ['-frames:v', String(tong), '-start_number', '1'] : ['-frames:v', '1', '-update', '1']), '-pix_fmt', 'rgb24', ds ? path.basename(tam) : path.resolve(tam)] : thamSoFfmpeg({ rong, cao, tong, tieng, lat: l, maHoa, tepRa: tam, it }), ds ? path.dirname(tam) : undefined); // chạy trong thư mục ra để dấu % của đường dẫn không lẫn với mẫu số thứ tự
          ff.xong.then((r) => { if (tiep < tong || r.ma !== 0) hongHet(loiFf(r)); });
        }
        if (l !== lat) throw new LoiVeNhanh('Trang vẽ đổi chiều hình giữa phim.');
        // Cứ 1,5 giây giữ lại một khung cho màn Đang vẽ; ảnh trước chưa nén xong thì bỏ lượt này.
        const giu = baoAnh && !dangNen && Date.now() >= lucAnh ? [] : null; let n = 0;
        const ca = so > 1 ? [] : null; // nhiều trình duyệt: nhận trọn khung rồi mới ghi, để cái này sập giữa khung thì phim không hỏng
        for await (const b of req) { n += b.length; giu?.push(b); if (ca) ca.push(b); else if (!(await ff.ghi(b))) throw loiFf(await ff.xong); }
        if (n !== co) throw new LoiVeNhanh(`Khung ${tiep} bị cắt ngang.`, { thuLai: so > 1 });
        for (const b of ca ?? []) if (!(await ff.ghi(b))) return void hongHet(loiFf(await ff.xong));
        tiep++; gui(204); dongHo(); baoKhung?.(tiep, tong);
        if (giu) { dangNen = true; lucAnh = Date.now() + 1500; pngNho(giu, rong, cao, l).then(baoAnh).catch(() => {}).finally(() => { dangNen = false; }); }
      }
      if (tiep === tong) { clearTimeout(henKhung); ff.het(); xongHinh(); }
    } catch (e) { chu?.baoHong(e instanceof LoiVeNhanh ? e : new LoiVeNhanh(`Mất khung ${tiep}: ${e.message}`, { thuLai: true })); } finally { dangGhi = false; }
  };
  /** Mở trình duyệt thứ k, chỉ cho nó vẽ những khung còn thiếu của nó. */
  const mo = (k) => { const cua = so > 1 ? Array.from({ length: tong }, (_, i) => i).filter((i) => i >= tiep && i % so === k).map((i) => (ds ? ds[i] : dau + i)) : ds; return moPhien({
      trinhDuyet, cach, tinHieu, hanMoMs, themUrl: bot + (phimJson ? '&phim=1' : '') + (cua ? `&ds=${cua.join(',')}` : anh ? `&tu=${dau}&den=${dau + 1}` : den ? `&tu=${dau}&den=${den}` : '') + (it ? '&it=1' : '') + (raTrong ? '&trong=1' : '') + themVe(), trang: () => readFileSync(path.join(WEB3D, 've.html'), 'utf8'),
      tep: (d) => {
        if (d === '/phim.json' && phimJson) return { than: phimJson, kieu: 'application/json' };
        if (d === '/canh.json') return { than: canhJson, kieu: 'application/json' };
        const f = d === '/canh.bin' ? path.join(thuMucCanh, 'canh.bin') : tepTrong(WEB3D, d) ?? tepTrong(thuMucCanh, d);
        return f && { f };
      },
      xuLy: async (req, res, duong, gui) => {
        const m = /^\/khung\/(\d{1,6})$/.exec(duong);
        if (m) {
          const i = ds ? ds.indexOf(+m[1]) : +m[1] - dau, dai = Number(req.headers['content-length']);
          if (i < 0 || i >= tong || i < tiep || i % so !== k || cho.has(i) || dai !== co) { req.resume(); gui(409); throw new LoiVeNhanh(dai !== co ? `Khung ${i} dài ${dai} byte, cần ${co} (${rong}x${cao}).` : `Khung ${i} không đúng thứ tự.`); }
          cho.set(i, { req, gui, l: req.headers['x-lat'] === '1' }); await rot(); return;
        }
        if (duong === '/nhip') { req.resume(); gui(204); if (tiep < tong) dongHo(); return; } // trang còn sống nhưng đang vẽ hình phụ, chưa có khung để gửi
        if (duong === '/trong' && raTrong) { // ảnh nhân vật đã tách nền, tới trước khung cuối
          const kh = []; let n = 0; for await (const b of req) if ((n += b.length) < 8e6) kh.push(b);
          const b = Buffer.concat(kh); if (n < 8e6 && b.toString('latin1', 1, 4) === 'PNG') writeFileSync(raTrong, b); gui(204); return;
        }
        if (duong === '/xong') { let s = ''; for await (const c of req) if (s.length < 20000) s += c; try { soDo = JSON.parse(s); } catch { /* không bắt buộc */ } gui(204); if (so === 1 && tiep < tong && !cho.size && !dangGhi) throw new LoiVeNhanh(`Trang vẽ dừng sớm ở khung ${tiep}/${tong}.`); return; }
        return false;
      },
    }); };
  const chayMot = async (k) => {
    for (let lai = 0; ; lai++) {
      const p = ps[k] = await mo(k); if (het) return void await p.dongLai(); // phần khác hỏng trong lúc đang mở: khối catch đã đóng xong danh sách cũ, cái mới này phải tự đóng
      if (k === 0) p.coMay.then((m) => baoMay?.({ mayVe: tenCard(m), phanMem: laPhanMem(m) }));
      try { return await Promise.race([duHinh, p.hong]); } catch (e) {
        if (so === 1 || lai || !e.thuLai || e.huy || het || tinHieu?.aborted) throw e;
        for (const [i, x] of cho) if (i % so === k) { x.req.resume(); cho.delete(i); }
        await p.dongLai(); if (het) return; dongHo();
      }
    }
  };
  try {
    dongHo(); await Promise.all(ps.map((_, k) => chayMot(k))); const p = ps[0];
    for (let k = 0; k < 20 && !Object.keys(soDo).length; k++) await new Promise((r) => setTimeout(r, 10)); // số đo của trang tới ngay sau khung cuối
    const giayVe = (Date.now() - lucDau) / 1000, may = p.may, dong = Promise.all(ps.map((x) => x.dongLai())); // đóng trình duyệt trong lúc ffmpeg ghi nốt
    const r = await ff.xong; await dong;
    if (tinHieu?.aborted) throw new LoiVeNhanh('Đã hủy', { huy: true });
    if (r.ma !== 0 || !ds && (!existsSync(tam) || !statSync(tam).size)) throw loiFf(r);
    if (!ds && !anh) await chacDan(tam);
    if (!ds) await doiTen(tam, tepRa);
    return { mayVe: tenCard(may), chuoi: may, phanMem: laPhanMem(may), trinhDuyet: tenTrinhDuyet(trinhDuyet), maHoa: anh ? null : maHoa[1], giayVe, soDo: so > 1 ? { ...soDo, msMoiKhung: +(giayVe * 1000 / tong).toFixed(1), so_trinh_duyet: so } : soDo };
  } catch (e) {
    const p = ps.find((x) => x?.may); het = true; if (e instanceof LoiVeNhanh) e.card = !!p && !laPhanMem(p.may); // trang đã mở được bằng card thật
    ff?.giet(); await Promise.all([...ps.map((x) => x?.dongLai()), ff?.xong]); if (!ds) rmSync(tam, { force: true });
    throw e;
  } finally { het = true; clearTimeout(henKhung); }
}

/** Các mức vẽ nhẹ dần khi card thiếu bộ nhớ hoặc hỏng: đủ; bớt khử răng cưa và phản chiếu; chế độ nhẹ. */
export const MUC_VE = ['', '&msaa=2&mt=0', '&nhe=1'];
export const laHetNho = (s) => /hết bộ nhớ|không tạo được bộ đệm/i.test(String(s ?? ''));

/** Vẽ cảnh đã xuất trong thuMucCanh thành tepRa. tieng = [[giây bắt đầu, tệp], ...].
 *  baoAnh(png): cứ 1,5 giây một ảnh nhỏ của khung đang vẽ. raTrong: tệp ghi thêm ảnh khung anhTai chỉ có nhân vật, nền trong suốt, cắt sát.
 *  anhTai: chỉ vẽ một khung (số thứ tự từ 0) ra ảnh PNG; hoặc danh sách khung tăng dần, khi đó tepRa có mẫu số như cu_%02d.png. */
/* ── Máy ít bộ nhớ ── */

export const ramGB = () => Number(process.env.NTV_RAM_GB) || totalmem() / 2 ** 30;
/** Bộ nhớ app cần lúc vẽ ở mức tiết kiệm, GB: đo thật ở 4K là 2,1 GB cho trình duyệt và ffmpeg, cộng phần của app và một ít dự phòng. */
export const canNhoGB = (rong, cao) => Math.round((1 + rong * cao * 1.9e-7) * 10) / 10;
/** Máy dưới 13 GB mà vẽ từ 2K trở lên: giữ ít khung chờ hơn và vẽ từng khúc 5 giây, mỗi khúc một trình duyệt mới nên bộ nhớ không dồn từ đầu tới cuối phim. */
export const mucNhoMay = (rong, cao, gb = ramGB()) => (gb < 13 && rong * cao >= 2560 * 1440 ? { khuc: 5 * FPS } : null);

/** Lời báo trước khi vẽ cỡ này trên máy gb GB; máy đủ thì null. Hệ điều hành và app khác thường chiếm sẵn chừng 3,5 GB. */
export function nhacNho(rong, cao, ten, gb = ramGB()) {
  if (!mucNhoMay(rong, cao, gb)) return null; const can = canNhoGB(rong, cao), s = (x) => String(Math.round(x * 10) / 10).replace('.', ',');
  return gb < can + 3.5 ? { nang: true, chu: `Máy có ${s(gb)} GB bộ nhớ, bản ${ten} cần máy từ ${Math.ceil(can + 3.5)} GB nên có thể hỏng giữa chừng. Nên chọn độ nét thấp hơn.` } : { nang: false, chu: `Máy có ${s(gb)} GB bộ nhớ nên app vẽ bản ${ten} thành từng khúc ngắn cho đỡ nặng. Đóng bớt app khác trong lúc vẽ.` };
}

/* ── Vẽ bằng bộ xử lý ── */
/** Trình duyệt vẽ bằng bộ xử lý chỉ dùng chừng một nhân, nên máy nhiều nhân thì mở vài cái cùng vẽ. Mỗi cái cần moi GB của phần bộ nhớ đang trống, chừa 1,5 GB. Đo thật ở 640x360: bốn cái dùng 2,9 GB. */
export const nhoTrang = (rong, cao) => .7 + rong * cao * 1.9e-7;
export const soTrinhDuyetCpu = ({ nhan = availableParallelism?.() ?? cpus().length, trong = freemem() / 2 ** 30, moi = 1 } = {}) => Math.max(1, Math.min(6, nhan, Math.floor((trong - 1.5) / moi)));
let cpuLanTruoc = null; // lượt vẽ trước của chính app này thấy vẽ bằng gì
/** Máy này vẽ bằng bộ xử lý? Chỉ đọc điều đã biết (người dùng chọn, lượt vẽ trước, lần app kiểm máy), không mở trình duyệt để thử. Chưa biết thì coi như có card. */
async function laCpu(cach) { if (cach?.cpu) return true; if (cpuLanTruoc !== null) return cpuLanTruoc; try { return JSON.parse(readFileSync(path.join((await import('./moi_truong.mjs')).MOI_TRUONG, 'may_nhanh.json'), 'utf8')).phan_mem === true; } catch { return false; } }

/** Vẽ phim thành từng khúc rồi nối lại không mã hóa lần nữa. Hỏng giữa chừng thì chỉ vẽ lại khúc đang dở, miễn vẫn cùng trình duyệt, mức chi tiết và bộ mã hóa. */
function taoKhuc({ tong, moiKhuc, tepRa, tieng, ffmpeg, tinHieu }) {
  const n = Math.round(tong / moiKhuc), moc = Array.from({ length: n + 1 }, (_, i) => Math.round(tong * i / n)), tam = tepRa.replace(/(\.\w+)$/, '_khuc'), xong = new Map(); let khoa = null;
  const bo = () => rmSync(tam, { recursive: true, force: true });
  return { bo, async ve(ts, k0) {
    if (khoa !== k0) { bo(); xong.clear(); khoa = k0; } mkdirSync(tam, { recursive: true }); let r, giay = 0;
    for (let i = 0; i < n; i++) {
      if (!xong.has(i)) xong.set(i, await veMotLuot({ ...ts, dau: moc[i], den: moc[i + 1], tong: moc[i + 1] - moc[i], tieng: [], tepRa: path.join(tam, `k${i}.mp4`), baoKhung: ts.baoKhung && ((x) => ts.baoKhung(moc[i] + x, tong)) }));
      r = xong.get(i); giay += r.giayVe;
    }
    writeFileSync(path.join(tam, 'ds.txt'), moc.slice(1).map((m, i) => `file 'k${i}.mp4'\nduration ${(m - moc[i]) / FPS}\n`).join('')); const ra = path.join(tam, 'noi.mp4');
    const kq = await hoi(ffmpeg, ['-y', '-nostdin', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', path.join(tam, 'ds.txt'), ...tieng.flatMap(([, w]) => ['-i', path.resolve(w)]), ...(tieng.length ? ['-filter_complex', locTieng(tieng)] : []), '-map', '0:v', ...(tieng.length ? ['-map', '[a]'] : []), '-c:v', 'copy', '-movflags', '+faststart', '-t', String(tong / FPS), ra], { hanGiay: 1800, tinHieu });
    if (tinHieu?.aborted) throw new LoiVeNhanh('Đã hủy', { huy: true });
    if (kq.ma !== 0 || !existsSync(ra)) { const d = kq.duoi.join(' '); throw laHetDia(d) ? new LoiVeNhanh('Ổ đĩa đã đầy nên không ghi được phim. Dọn bớt chỗ trống rồi bấm Làm lại.', { hetDia: true }) : new LoiVeNhanh(`Nối các khúc phim dừng giữa chừng: ${d.slice(-300)}`); }
    await chacDan(ra); await doiTen(ra, tepRa); return { ...r, giayVe: giay, soDo: { ...r.soDo, khuc: n } };
  } };
}

export async function veNhanh({ thuMucCanh, tepRa, rong, cao, tong, tieng = [], ffmpeg = 'ffmpeg', baoKhung, baoMay, tinHieu, anhTai, baoAnh, raTrong, trinhDuyet, hanMoMs = CHO_MO, hanKhungMs = 180000, tietKiem = mucNhoMay(rong, cao), soMay }) {
  const C = await import('./card.mjs'), cach = await C.cachVe(), ds = trinhDuyet ? [trinhDuyet] : C.xepTrinhDuyet(dsTrinhDuyet(), cach).slice(0, 2);
  if (!ds.length) throw new LoiVeNhanh('Không thấy Microsoft Edge, Chrome hay trình duyệt cùng loại trên máy.');
  if (rong % 2 || cao % 2) throw new LoiVeNhanh('Cỡ hình phải là số chẵn.');
  const c = JSON.parse(readFileSync(path.join(thuMucCanh, 'canh.json'), 'utf8'));
  const anh = anhTai !== undefined;
  // Có chuyển cảnh hoặc nhiều đoạn: phim.json nói từng khung ghép từ hình nào, canh.json chỉ là đoạn đầu.
  const fPhim = path.join(thuMucCanh, 'phim.json'), phim = existsSync(fPhim) ? JSON.parse(readFileSync(fPhim, 'utf8')) : null, soKhung = phim ? phim.khung : c.khung;
  const dsAnh = Array.isArray(anhTai) ? [...new Set(anhTai.map((k) => Math.max(0, Math.min(soKhung - 1, k))))].sort((a, b) => a - b) : null;
  if (dsAnh) tong = dsAnh.length; else if (anh) tong = 1; else if (soKhung !== tong) throw new LoiVeNhanh(`Cảnh có ${soKhung} khung, phim cần ${tong}.`);
  const canhJson = JSON.stringify({ ...c, rong, cao }), chung = { canhJson, phimJson: phim && JSON.stringify({ ...phim, rong, cao }), thuMucCanh, tepRa, rong, cao, tong, tieng, ffmpeg, baoKhung, baoMay, tinHieu, hanMoMs, hanKhungMs, anh, baoAnh, raTrong, ds: dsAnh, dau: anh && !dsAnh ? Math.max(0, Math.min(soKhung - 1, anhTai)) : 0 };
  const it = !anh && !!tietKiem, khuc = it && tong > tietKiem.khuc * 1.5 ? taoKhuc({ tong, moiKhuc: tietKiem.khuc, tepRa, tieng, ffmpeg, tinHieu }) : null;
  // Card thật thì một trình duyệt đã dùng hết card.
  const soCho = (cpu) => (it || raTrong || anh && !dsAnh ? 1 : Math.min(soMay ?? (cpu ? soTrinhDuyetCpu({ moi: nhoTrang(rong, cao) }) : 1), Math.ceil(tong / (anh ? 3 : 12)))); let so = soCho(!trinhDuyet && await laCpu(cach));
  let maHoa = anh ? null : await chonMaHoa({ ffmpeg, rong, cao, tinHieu }), loi, daLai = -1, nguCu = lanNgu(), coCard = false, hetNho = false; const dau = cach?.cpu ? 0 : C.mucNho(rong * cao); let muc = dau;
  const luot = async (td, cachNay, m) => {
    for (;;) try {
      const ts = { ...chung, trinhDuyet: td, cach: cachNay, bot: MUC_VE[m], maHoa, it, so }; return await (khuc ? khuc.ve(ts, [td, m, JSON.stringify(cachNay), maHoa.join()].join('|')) : veMotLuot(ts)); } catch (e) {
      if (e.huy || tinHieu?.aborted) throw new LoiVeNhanh('Đã hủy', { huy: true });
      if (so > 1 && !e.hetDia && !e.maHoa) { so = 1; continue; } // mở nhiều cái mà hỏng hai lần, có thể vì thiếu bộ nhớ: vẽ lại bằng một cái
      if (!e.maHoa || !maHoa || maHoa[1] === 'libx264') throw e;
      maHoa = X264(Math.min(rong, cao)); daThu.set(`${ffmpeg}|${rong}x${cao}`, maHoa); // card mã hóa hỏng giữa phim: vẽ lại, mã hóa bằng CPU
    }
  };
  const xong = (r, them = {}) => { const lech = cach?.khop && !cach.khop(r.chuoi) ? cach.chon.ten : null; return { ...r, muc, baoCard: C.cauBao({ muc: r.phanMem ? 0 : muc, hetNho, tuCu: dau > 0 && muc === dau, lech, mat: cach?.mat ? cach.chon.ten : null, may: r.phanMem ? 'bộ xử lý' : r.mayVe, ...them }) }; };
  try {
  for (let i = 0; i < ds.length;) {
    try { const r = await luot(ds[i], cach, muc); if (!trinhDuyet) cpuLanTruoc = r.phanMem; if (hetNho && !r.phanMem) await C.nhoMuc(rong * cao, muc, r.mayVe); return xong(r); } catch (e) {
      loi = e; if (e.huy) throw e; coCard ||= e.card === true;
      // Thiếu bộ nhớ thì vẽ nguyên mức cũ cũng hỏng lại: bớt chi tiết ngay.
      if (e.card && laHetNho(e.message) && muc < 2) { hetNho = true; muc++; continue; }
      if (e.thuLai && (daLai !== i || lanNgu() !== nguCu)) { daLai = i; nguCu = lanNgu(); continue; } // mở lại đúng trình duyệt đó một lần: tiến trình card mới, vẽ lại từ đầu. Máy vừa ngủ dậy thì không tính là lần hỏng
      if (e.thuLai && e.card && muc < 2) { muc = 2; continue; } // card ngắt hai lần liền: thử mức nhẹ trước khi bỏ card này
      if (!e.doiMay && !e.thuLai && !laHetNho(e.message)) throw e;
      i++; if (i < ds.length) muc = hetNho ? 1 : dau;
    }
  }
  // Card mở được trang mà vẽ không nổi: bộ xử lý qua chính trình duyệt đó vẫn nhanh hơn Blender nhiều.
  if (coCard && !cach?.cpu) try { muc = 0; so = soCho(true); return xong(await luot(ds[0], C.raThamSo('cpu'), 0), { lui: 'cpu' }); } catch (e) { if (e.huy) throw e; }
  throw loi;
  } finally { khuc?.bo(); }
}
