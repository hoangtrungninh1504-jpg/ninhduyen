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
  writeFileSync(path.join(ra, 'canh.bin'), Buffer.alloc(16)); writeFileSync(path.join(ra, 'them.json'), JSON.stringify({ tieng: [], nhac: ['thử nhắc'] })); process.exit(0);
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
