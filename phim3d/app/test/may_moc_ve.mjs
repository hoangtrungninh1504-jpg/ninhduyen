// Vẽ một ảnh từ thư mục cảnh của may_moc_thu.py: node may_moc_ve.mjs <thư mục cảnh> <ảnh ra.png>
import { readFileSync } from 'node:fs';
import path from 'node:path';
import { veNhanh } from '../ve_nhanh.mjs';
const [, , d, ra] = process.argv, c = JSON.parse(readFileSync(path.join(d, 'canh.json'), 'utf8'));
await veNhanh({ thuMucCanh: d, tepRa: ra, rong: c.rong, cao: c.cao, tong: 1, anhTai: 0 }); process.exit(0);
