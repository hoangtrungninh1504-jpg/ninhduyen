// Vẽ các góc đã xuất bằng xem_xe.py: node xem_xe.mjs <thư mục cảnh>... -> <thư mục cảnh>/xem.png (ảnh ghép)
import { execFileSync } from 'node:child_process';
import { mkdirSync, readFileSync, rmSync } from 'node:fs';
import path from 'node:path';
import { veNhanh } from '../ve_nhanh.mjs';
for (const d of process.argv.slice(2).map((x) => path.resolve(x))) {
  const n = +readFileSync(path.join(d, 'so.txt'), 'utf8'), t = path.join(d, 'k'); rmSync(t, { recursive: true, force: true }); mkdirSync(t);
  await veNhanh({ thuMucCanh: d, tepRa: path.join(t, '%02d.png'), rong: 640, cao: 400, anhTai: Array.from({ length: n }, (_, i) => i * 12 + 6) });
  const cot = Math.min(n, n > 6 ? 4 : n > 2 ? 3 : n); execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-i', path.join(t, '%02d.png'), '-vf', `tile=${cot}x${Math.ceil(n / cot)}:padding=4`, '-frames:v', '1', path.join(d, 'xem.png')]);
}
process.exit(0);
