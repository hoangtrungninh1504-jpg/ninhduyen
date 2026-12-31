// Lệnh duy nhất Claude được chạy: node app/xem_thu.mjs <mã việc> <giây>. Dựng một ảnh xem_thu.png để tự kiểm tra.
import { existsSync, readFileSync, rmSync } from 'node:fs';
import path from 'node:path';
import { chay } from './tien_trinh.mjs';
import { DU_AN, APP, pythonMoiTruong, envDung } from './moi_truong.mjs';

const [viec, giay = '0'] = process.argv.slice(2);
const thoat = (s) => { console.error(s); process.exit(2); };
if (!/^[a-z0-9]{6,40}$/.test(viec ?? '')) thoat('Mã việc không hợp lệ');
if (!/^\d+(\.\d+)?$/.test(giay)) thoat('Giây xem thử phải là số, ví dụ: 1.5');
const d = path.join(DU_AN, viec), canh = path.join(d, 'canh.py'), anh = path.join(d, 'xem_thu.png');
if (!existsSync(canh)) thoat(`Chưa có du_an/${viec}/canh.py`);
const { dai } = JSON.parse(readFileSync(path.join(d, 'viec.json'), 'utf8'));
rmSync(anh, { force: true });
const lyDo = [];
const t = chay(pythonMoiTruong(), [path.join(APP, 'chay_canh.py'), 'xem', canh, giay, String(dai)], {
  cwd: d, env: envDung(), hanGiay: 900,
  dong: (s) => {
    if (s.startsWith('CẢNH BÁO:')) console.log(s);
    if (s.startsWith('@@NTV ')) { const e = JSON.parse(s.slice(6)); if (e.loi) lyDo.push(e.loi); }
  },
});
for (const s of ['SIGTERM', 'SIGINT', 'SIGHUP']) process.on(s, () => { t.huy(); process.exit(1); });
const kq = await t.xong;
if (kq.ma !== 0 || !existsSync(anh)) thoat(`LỖI: ${lyDo[0] ?? kq.loi ?? kq.duoi.slice(-8).join('\n')}`);
console.log(`Đã dựng xong ảnh ở giây ${giay}: du_an/${viec}/xem_thu.png. Dùng công cụ Read mở ảnh này để kiểm tra.`);
