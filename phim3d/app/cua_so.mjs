// Mở app trong cửa sổ riêng bằng Edge hoặc Chrome, đếm cửa sổ đang mở, và biết lúc nào được tắt máy chủ chạy ẩn.
import { spawn } from 'node:child_process';
import { createHash } from 'node:crypto';
import { existsSync, mkdirSync, writeFileSync } from 'node:fs';
import { homedir } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { chay, heThong } from './tien_trinh.mjs';
import { dsTrinhDuyet, tenTrinhDuyet } from './ve_nhanh.mjs';
import { gioThuc } from './gio_thuc.mjs';

const WIN = process.platform === 'win32';
const MA_BAN = createHash('sha256').update(fileURLToPath(import.meta.url)).digest('hex').slice(0, 8);
const ngu = (ms) => new Promise((r) => { setTimeout(r, ms); });

/** Hồ sơ riêng của cửa sổ app: không lẫn tiện ích, tài khoản, lịch sử của người dùng. 
 *  Mỗi thư mục app một hồ sơ: chung hồ sơ thì tắt bản cũ đóng luôn cửa sổ của bản mới. */
export function hoSoCuaSo(tep, env = process.env) {
  const goc = env.NTV_CUA_SO || path.join(WIN ? env.LOCALAPPDATA || path.join(homedir(), 'AppData', 'Local') : env.XDG_DATA_HOME || path.join(homedir(), '.local', 'share'), 'NTVRenderVideoGame');
  return path.join(goc, `cua_so_${tenTrinhDuyet(tep).toLowerCase().replace(/[^a-z]+/g, '_')}_${MA_BAN}`);
}

export function thamSoCuaSo({ tep, hoSo, url, lanDau, nen = process.platform, goc = process.getuid?.() === 0 }) {
  return [
    `--app=${url}`, `--user-data-dir=${hoSo}`, '--no-first-run', '--no-default-browser-check', '--disable-sync', '--disable-background-mode',
    '--disable-features=Translate,msEdgeFirstRunExperience,msForceBrowserSignIn',
    ...(lanDau ? ['--window-size=1280,860'] : []), // các lần sau trình duyệt tự nhớ cỡ cửa sổ
    ...(/edge/i.test(tep) ? ['--edge-skip-compat-layer-relaunch'] : []),
    ...(nen === 'linux' && goc ? ['--no-sandbox'] : []),
  ];
}

/** Hồ sơ mới: tắt sẵn bảng hỏi dịch trang, nếu không Edge che mất góc app khi Windows dùng tiếng khác. */
function taoHoSo(d) { mkdirSync(path.join(d, 'Default'), { recursive: true }); writeFileSync(path.join(d, 'Default', 'Preferences'), JSON.stringify({ translate: { enabled: false } })); }

let con = null; // trình duyệt do chính app này mở, để lúc tắt app đóng luôn cửa sổ

/** Thử lần lượt từng trình duyệt cho tới khi trang nối được về app, cuối cùng mới tới trình duyệt mặc định.
 *  dem() trả về số cửa sổ đang nối, null khi không đếm được (bản cũ đang chạy). Trả về true khi đã thấy cửa sổ. */
export async function moCuaSo(u, dem, { ds = dsTrinhDuyet(), chayTep = spawn, cho = 40000, nhip = 200 } = {}) {
  if (process.env.NTV_KHONG_MO) return true;
  const truoc = await dem();
  const thay = async (p) => {
    if (truoc === null) { await ngu(Math.min(cho, 3000)); return !p.hong; }
    let mat = 0;
    // App bận đọc ổ đĩa một mạch thì trình duyệt chưa nối vào được: không tính quãng đó, kẻo mở thêm cửa sổ nữa.
    let het = Date.now() + cho, cu = Date.now(); const con = () => { const nay = Date.now(); if (nay - cu > nhip + 1000) het += nay - cu; cu = nay; return nay < het; };
    for (; con(); await ngu(nhip)) {
      const so = await dem(); if (so > truoc) return true;
      mat = so === null ? mat + 1 : 0; if (mat >= 5) throw new Error('App vừa tắt trong lúc đang mở lại.');
      if (p.hong) return false;
    }
    return false;
  };
  const mo = (tep, ts) => {
    const p = { hong: false };
    // Mã 0 là trình duyệt đang mở sẵn đã nhận lời, cứ chờ tiếp.
    p.con = chayTep(tep, ts, { stdio: 'ignore', detached: true });
    p.con.on('error', () => { p.hong = true; }).on('exit', (ma) => { if (ma) p.hong = true; }).unref();
    return p;
  };
  for (const tep of ds) {
    try {
      const hoSo = hoSoCuaSo(tep), lanDau = !existsSync(hoSo); if (lanDau) taoHoSo(hoSo);
      const p = mo(tep, thamSoCuaSo({ tep, hoSo, url: u, lanDau }));
      if (await thay(p)) { con = p.con; return true; }
      console.error(`${tenTrinhDuyet(tep)} chưa mở được cửa sổ app, thử cách khác.`);
    } catch (e) { if (/vừa tắt/.test(e.message)) return false; console.error('Không mở được cửa sổ app:', e.message); }
  }
  return await thay(mo(...(WIN ? [heThong('rundll32.exe'), ['url.dll,FileProtocolHandler', u]] : ['xdg-open', [u]]))).catch(() => false);
}

/** Đóng nhẹ nhàng cửa sổ do app mở, như khi bấm dấu X. */
export async function dongCuaSo() {
  if (!con?.pid || con.exitCode !== null || con.signalCode !== null) return;
  if (WIN) await chay(heThong('taskkill.exe'), ['/pid', String(con.pid)], { hanGiay: 5 }).xong; else con.kill('SIGTERM');
}

/** Các cửa sổ đang mở, mỗi cửa sổ giữ một luồng nối dài. Cửa sổ đóng thì luồng đứt ngay, kể cả khi trình duyệt cho trang ngủ. */
export class DemCuaSo {
  constructor() { this.ket = new Set(); this.lan = 0; this.tungCo = false; this.vang = gioThuc(); this.tim = setInterval(() => this.phat(': con\n\n'), 20000); this.tim.unref(); }
  get so() { return this.ket.size; }
  noi(res, dau = {}) {
    res.writeHead(200, { ...dau, 'content-type': 'text/event-stream; charset=utf-8', 'cache-control': 'no-store' });
    res.write('retry: 2000\n\n'); this.ket.add(res); this.lan++; this.tungCo = true;
    res.on('error', () => {}).on('close', () => { this.ket.delete(res); this.vang = gioThuc(); });
  }
  phat(chu) { for (const r of this.ket) r.write(chu); }
}

/** Máy chủ chạy ẩn tự tắt khi không còn cửa sổ nào và không còn việc gì, để không nằm lại trong máy.
 *  Đếm bằng giờ máy thức: máy ngủ dậy thì app vẫn còn đó.
 *  Chờ một lát vì tải lại trang cũng làm luồng đứt; chưa từng có cửa sổ thì chờ lâu hơn. */
export function canhVang({ dem, ban, tat, cho = 60000, choDau = 300000, nhip = 5000, nay = gioThuc }) {
  const h = setInterval(() => {
    if (dem.so) return;
    if (ban()) { dem.vang = nay(); return; }
    if (nay() - dem.vang >= (dem.tungCo ? cho : choDau)) { clearInterval(h); tat(); }
  }, nhip);
  return () => clearInterval(h);
}
