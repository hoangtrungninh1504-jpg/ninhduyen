// Lệnh duy nhất Claude được chạy: node app/xem_thu.mjs <mã việc> <giây>. Dựng một ảnh xem_thu.png để tự kiểm tra.
import { existsSync, readFileSync, rmSync } from 'node:fs';
import path from 'node:path';
import { chay } from './tien_trinh.mjs';
import { DU_AN, APP, coNhanh, pythonMoiTruong, envDung, timFfmpeg } from './moi_truong.mjs';
import { chuanBiCanh } from './canh_nhanh.mjs';
import { veNhanh } from './ve_nhanh.mjs';

const [viec, giay = '0'] = process.argv.slice(2);
const thoat = (s) => { console.error(s); process.exit(2); };
if (!/^[a-z0-9]{6,40}$/.test(viec ?? '')) thoat('Mã việc không hợp lệ');
if (!/^\d+(\.\d+)?$/.test(giay)) thoat('Giây xem thử phải là số, ví dụ: 1.5');
const d = path.join(DU_AN, viec), canh = path.join(d, 'canh.py'), anh = path.join(d, 'xem_thu.png');
if (!existsSync(canh)) thoat(`Chưa có du_an/${viec}/canh.py`);
const { dai } = JSON.parse(readFileSync(path.join(d, 'viec.json'), 'utf8'));
if (+giay > dai) thoat(`LỖI: Giây xem thử phải từ 0 đến ${dai}`);
rmSync(anh, { force: true });
let t = null; const dung = new AbortController();
const chayPy = (...ts) => { t = chay(...ts); return t.xong; };
for (const s of ['SIGTERM', 'SIGINT', 'SIGHUP']) process.on(s, async () => { t?.huy(); dung.abort(); setTimeout(() => process.exit(1), 1500); });
const xong = () => { console.log(`Đã dựng xong ảnh ở giây ${giay}: du_an/${viec}/xem_thu.png. Dùng công cụ Read mở ảnh này để kiểm tra.`); process.exit(0); };

if (coNhanh()) {
  try {
    const c = await chuanBiCanh({ canh, dai, rong: 640, cao: 360, chayPy });
    await veNhanh({ thuMucCanh: c.thuMuc, tepRa: anh, rong: 1280, cao: 720, anhTai: Math.min(Math.round(giay * 24), dai * 24 - 1), ffmpeg: timFfmpeg(), tinHieu: dung.signal });
    for (const s of c.nhac) console.log(`CẢNH BÁO: ${s}`);
    xong();
  } catch (e) {
    if (e.taiCanh) thoat(`LỖI: ${e.message}`);
    if (dung.signal.aborted) process.exit(1);
    console.error(`Máy vẽ nhanh không dùng được (${e.message}), chuyển sang cách vẽ cũ.`);
  }
}
const lyDo = [];
const kq = await chayPy(pythonMoiTruong(), [path.join(APP, 'chay_canh.py'), 'xem', canh, giay, String(dai)], {
  cwd: d, env: envDung(), hanGiay: 900,
  dong: (s) => {
    if (s.startsWith('CẢNH BÁO:')) console.log(s);
    if (s.startsWith('@@NTV ')) { const e = JSON.parse(s.slice(6)); if (e.loi) lyDo.push(e.loi); }
  },
});
if (kq.ma !== 0 || !existsSync(anh)) thoat(`LỖI: ${lyDo[0] ?? kq.loi ?? kq.duoi.slice(-8).join('\n')}`);
xong();
