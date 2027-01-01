#!/usr/bin/env node
// Trình render giả: nhận đúng tham số của chay_canh.py, ghi PNG rất nhỏ, bỏ qua khung đã có như Blender.
import { existsSync, mkdirSync, readFileSync, writeFileSync, appendFileSync } from 'node:fs';
import path from 'node:path';
const [, viec, canh, , , , giay] = process.argv.slice(2); // 'nhanh' không có số mẫu nên giay là thư mục ra
if (!['xuat', 'nhanh'].includes(viec)) process.exit(9);
const d = path.dirname(canh), ma = readFileSync(canh, 'utf8'), bao = (x) => console.log(`@@NTV ${JSON.stringify(x)}`), ngu = (n) => new Promise((r) => setTimeout(r, n));
const PNG = Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==', 'base64');
bao({ buoc: 'dung' });
if (ma.includes('LOI')) { bao({ loi: 'Dòng 3 của canh.py: NameError: x', tai_canh: true }); process.exit(3); }
if (viec === 'nhanh') {
  const ra = giay, dai = Number(process.argv[7]); appendFileSync(path.join(d, 'nhanh.log'), '1\n'); bao({ buoc: 'xuat' });
  mkdirSync(ra, { recursive: true }); writeFileSync(path.join(ra, 'canh.json'), JSON.stringify({ phien_ban: 1, fps: 24, khung: dai * 24, rong: 1, cao: 1, may: { vi_tri: 0, quat: 0, fov_doc: 0 }, dong: [] }));
  writeFileSync(path.join(ra, 'canh.bin'), Buffer.alloc(16));
  if (ma.includes('DOAN')) { // phim hai đoạn: canh.json chỉ là đoạn đầu, phim.json mới đủ khung
    const n = dai * 12, c = JSON.parse(readFileSync(path.join(ra, 'canh.json'), 'utf8')); bao({ buoc: 'dung', doan: 2, so_doan: 2 }); await ngu(80); mkdirSync(path.join(ra, 'doan_1'));
    for (const g of ['', 'doan_1']) { writeFileSync(path.join(ra, g, 'canh.json'), JSON.stringify({ ...c, khung: n })); writeFileSync(path.join(ra, g, 'canh.bin'), Buffer.alloc(16)); }
    writeFileSync(path.join(ra, 'phim.json'), JSON.stringify({ khung: 2 * n, doan: ['', 'doan_1'], hinh: [0, 1].flatMap((d) => Array.from({ length: n }, (_, f) => (d === 0 ? f >= n - 4 : f < 4) ? [d, f, { k: 'pha', v: [1], mau: [[0, 0, 0]] }] : [d, f])) }));
    writeFileSync(path.join(ra, 'them.json'), JSON.stringify({ tieng: [], nhac: [], dai_bin: 16, doan: [['', 16], ['doan_1', 16]] })); process.exit(0);
  }
  writeFileSync(path.join(ra, 'them.json'), JSON.stringify({ tieng: [], nhan_vat: [[...ma.replace(/^\s*#.*$/gm, '').matchAll(/'([^']+)'/g)].map((m) => [m[1]])], nhac: ['thử nhắc'], gio_that: ['Bắt tay (A, B): giây 1.0 đến 2.0'], ...(/# CÓ CÚ/.test(readFileSync(canh, 'utf8')) ? { phan_canh: { cu: [{ tu: 0, den: 1, ai: [] }], loi: [] } } : {}) })); process.exit(0);
}
bao({ buoc: 'render', tong: giay * 24 });
mkdirSync(path.join(d, 'phim'), { recursive: true });
for (let i = 1; i <= giay * 24; i++) {
  const f = path.join(d, 'phim', `f_${String(i).padStart(4, '0')}.png`);
  if (existsSync(f)) continue;
  writeFileSync(f, PNG); appendFileSync(path.join(d, 've.log'), `${i}\n`);
  await ngu(ma.includes('CHAM') ? 60 : 5);
}
writeFileSync(path.join(d, 'phim.mp4'), Buffer.from('0123456789'));
