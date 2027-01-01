// Lệnh duy nhất Claude được chạy: node app/xem_thu.mjs <mã việc> <giây>. Dựng một ảnh xem_thu.png để tự kiểm tra.
// node app/xem_thu.mjs <mã việc> dai: dựng xem_dai.png, mỗi hàng một cú máy gồm lúc vào, lúc giữa, lúc ra.
import { existsSync, mkdtempSync, readFileSync, renameSync, rmSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { TEP_XEM, chay } from './tien_trinh.mjs';
import { KHOA } from './khoa_nang.mjs';
import { DU_AN, APP, coNhanh, pythonMoiTruong, envDung, timFfmpeg } from './moi_truong.mjs';
import { chuanBiCanh } from './canh_nhanh.mjs';
import { coHinh } from './kho.mjs';
import { duongViec } from './ma_viec.mjs';
import { veNhanh } from './ve_nhanh.mjs';

const [viec, giay = '0'] = process.argv.slice(2);
const thoat = (s) => { console.error(s); process.exit(2); };
if (!/^[a-z0-9]{6,40}$/.test(viec ?? '')) thoat('Mã việc không hợp lệ');
const ca = giay === 'dai';
if (!ca && !/^\d+(\.\d+)?$/.test(giay)) thoat('Giây xem thử phải là số, ví dụ: 1.5, hoặc chữ dai để xem mọi cú máy');
const cho = duongViec(viec), d = path.join(DU_AN, cho), canh = path.join(d, 'canh.py'), anh = path.join(d, ca ? 'xem_dai.png' : 'xem_thu.png');
if (!existsSync(canh)) thoat(`Chưa có du_an/${cho}/canh.py`);
const { dai, ti_le } = JSON.parse(readFileSync(path.join(d, 'viec.json'), 'utf8')), [rong, cao] = coHinh({ ti_le, chat_luong: 'nhap' });
if (!ca && +giay > dai) thoat(`LỖI: Giây xem thử phải từ 0 đến ${dai}`);
rmSync(anh, { force: true });
const dau = path.join(d, TEP_XEM); writeFileSync(dau, String(process.pid)); process.on('exit', () => rmSync(dau, { force: true })); // để app không tính lúc này vào hạn của Claude
let t = null; const dung = new AbortController();
const chayPy = (...ts) => { t = chay(...ts); return t.xong; };
for (const s of ['SIGTERM', 'SIGINT', 'SIGHUP']) process.on(s, async () => { t?.huy(); dung.abort(); setTimeout(() => process.exit(1), 1500); });
const xong = (them = '') => { console.log(`${ca ? `Đã dựng xong ảnh ghép.${them} Tệp: du_an/${cho}/xem_dai.png.` : `Đã dựng xong ảnh ở giây ${giay}: du_an/${cho}/xem_thu.png.`} Dùng công cụ Read mở ảnh này để kiểm tra.`); process.exit(0); };

/** Mỗi cú một hàng ba ảnh; nhiều cú quá thì mỗi cú hai hoặc một ảnh, để cả tấm không quá 18 ô. */
async function anhDai(c) {
  const cu = c.phanCanh?.cu ?? []; if (!cu.length) throw new Error('không đọc được danh sách cú máy');
  const moi = cu.length <= 6 ? 3 : cu.length <= 9 ? 2 : 1, cot = (moi === 1 ? 3 : moi) * (ti_le === 'doc' ? 2 : 1), tam = mkdtempSync(path.join(d, 'xem_'));
  const o = cu.slice(0, 18).flatMap((x, i) => (moi === 3 ? [[x.tu + .1, 'vào'], [(x.tu + x.den) / 2, 'giữa'], [x.den - .1, 'ra']] : moi === 2 ? [[x.tu + .1, 'vào'], [x.den - .1, 'ra']] : [[(x.tu + x.den) / 2, 'giữa']]).map(([t, ten]) => ({ i, ten, k: Math.max(0, Math.min(dai * 24 - 1, Math.round(t * 24))) })));
  const ds = [...new Set(o.map((x) => x.k))].sort((a, b) => a - b), r = 480, h = 2 * Math.round((480 * cao) / rong / 2), hang = Math.ceil(o.length / cot);
  try {
    await veNhanh({ thuMucCanh: c.thuMuc, tepRa: path.join(tam, 'k_%02d.png'), rong: ti_le === 'doc' ? 270 : r, cao: ti_le === 'doc' ? 480 : h, anhTai: ds, ffmpeg: timFfmpeg(), tinHieu: dung.signal });
    o.forEach((x) => { x.tep = `k_${String(ds.indexOf(x.k) + 1).padStart(2, '0')}.png`; });
    const f = await chayPy(timFfmpeg(), ['-y', '-nostdin', '-loglevel', 'error', ...o.flatMap((x) => ['-i', x.tep]), '-filter_complex', `${o.map((_, i) => `[${i}:v]`).join('')}concat=n=${o.length}:v=1,tile=${cot}x${hang}:padding=6:color=white`, '-frames:v', '1', '-update', '1', 'dai.png'], { cwd: tam, hanGiay: 60 });
    if (f.ma !== 0) throw new Error(f.duoi.slice(-2).join(' ')); renameSync(path.join(tam, 'dai.png'), anh);
  } finally { rmSync(tam, { recursive: true, force: true }); }
  return ` ${cot} cột, đọc từ trái sang phải, từ trên xuống: ${o.map((x) => `cú ${x.i + 1} ${x.ten} (giây ${(x.k / 24).toFixed(1)})`).join(', ')}.`;
}

// Máy ít bộ nhớ: chờ xưởng hay phim khác dùng xong. Chờ quá mười phút thì làm luôn, kẻo lệnh của Claude hết hạn. Khóa tự thả khi tiến trình này thoát.
await new Promise((r) => { KHOA.giu('dựng ảnh xem thử của phim đang viết', () => { r(); return new Promise(() => {}); }, { tinHieu: dung.signal, toiDa: 600000 }).catch(() => process.exit(1)); });
if (coNhanh()) {
  try {
    const c = await chuanBiCanh({ canh, dai, rong, cao, chayPy });
    if (ca) {
      const chu = await anhDai(c); for (const s of c.nhac) console.log(`CẢNH BÁO: ${s}`); xong(chu);
    }
    await veNhanh({ thuMucCanh: c.thuMuc, tepRa: anh, rong: rong * 2, cao: cao * 2, anhTai: Math.min(Math.round(giay * 24), dai * 24 - 1), ffmpeg: timFfmpeg(), tinHieu: dung.signal });
    for (const s of c.nhac) console.log(`CẢNH BÁO: ${s}`);
    xong();
  } catch (e) {
    if (e.taiCanh) thoat(`LỖI: ${e.message}`);
    if (dung.signal.aborted) process.exit(1);
    console.error(`Máy vẽ nhanh không dùng được (${e.message}), chuyển sang cách vẽ cũ.`);
  }
}
if (ca) thoat('Xem thử nhiều cú chỉ có khi máy vẽ nhanh chạy được. Dùng: node app/xem_thu.mjs <mã việc> <giây>');
const lyDo = [];
const kq = await chayPy(pythonMoiTruong(), [path.join(APP, 'chay_canh.py'), 'xem', canh, giay, String(dai), String(rong), String(cao)], {
  cwd: d, env: envDung(), hanGiay: 900,
  dong: (s) => {
    if (s.startsWith('CẢNH BÁO:')) console.log(s);
    if (s.startsWith('@@NTV ')) { const e = JSON.parse(s.slice(6)); if (e.loi) lyDo.push(e.loi); }
  },
});
if (kq.ma !== 0 || !existsSync(anh)) thoat(`LỖI: ${lyDo[0] ?? kq.loi ?? kq.duoi.slice(-8).join('\n')}`);
xong();
