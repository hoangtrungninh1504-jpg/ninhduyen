// Dựng, xem dải khung và vẽ từng chương của phim 3 phút bằng đúng máy vẽ nhanh của app.
//   node chuong.mjs xem <thư mục chương> [số ảnh mỗi cú=3] [tu] [den]   -> dai.png (dải khung, mỗi hàng một cú)
//   node chuong.mjs khung <thư mục chương> <t1,t2,...>                 -> khung.png (ảnh lớn ghép)
//   node chuong.mjs ve <thư mục chương> <cao> <khung đầu> <khung cuối> <thư mục ảnh ra>   -> f_00001.jpg... (bỏ qua khung đã có)
// Thư mục chương có canh.py và viec.json {dai, ti_le}. Đặt NTV_PYTHON, NTV_KHO (bản cất cảnh đã dựng).
import { existsSync, mkdirSync, mkdtempSync, readFileSync, renameSync, rmSync } from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
const A = path.join(path.dirname(fileURLToPath(import.meta.url)), '../../phim3d/app/');
const { chuanBiCanh } = await import(A + 'canh_nhanh.mjs'), { veNhanh } = await import(A + 've_nhanh.mjs');
const [lenh, d0, ...ts] = process.argv.slice(2), d = path.resolve(d0), dai = JSON.parse(readFileSync(path.join(d, 'viec.json'), 'utf8')).dai;
const kho = process.env.NTV_KHO || path.join('/opt/ntv/kho', path.basename(d)); mkdirSync(kho, { recursive: true });
const ff = (...a) => { const r = spawnSync('ffmpeg', ['-y', '-nostdin', '-loglevel', 'error', ...a]); if (r.status) throw new Error(String(r.stderr)); };
let c; try { c = await chuanBiCanh({ canh: path.join(d, 'canh.py'), dai, rong: 1920, cao: 1080, kho }); } catch (e) { console.error('LỖI:', e.message); process.exit(2); }
for (const s of c.nhac) console.log('CẢNH BÁO:', s);
const chup = async (ks, rong, cao, tam) => { const ds = [...new Set(ks)].sort((a, b) => a - b); await veNhanh({ thuMucCanh: c.thuMuc, tepRa: path.join(tam, 'k_%04d.png'), rong, cao, anhTai: ds, ffmpeg: 'ffmpeg' }); return (k) => path.join(tam, `k_${String(ds.indexOf(k) + 1).padStart(4, '0')}.png`); };
const kep = (t) => Math.max(0, Math.min(Math.round(dai * 24) - 1, Math.round(t * 24)));
const ghep = (o, cot, r, ra) => ff(...o.flatMap((x) => ['-i', x.tep]), '-filter_complex', o.map((x, i) => `[${i}:v]scale=${r}:-2,drawtext=text='${x.chu}':fontsize=18:fontcolor=white:box=1:boxcolor=black@0.6:x=4:y=4[a${i}]`).join(';') + ';' + o.map((_, i) => `[a${i}]`).join('') + `concat=n=${o.length}:v=1,tile=${cot}x${Math.ceil(o.length / cot)}:padding=4:color=white`, '-frames:v', '1', '-update', '1', ra);
if (lenh === 'xem') {
  const n = +(ts[0] ?? 3), tu = +(ts[1] ?? 0), den = +(ts[2] ?? dai), cu = (c.phanCanh?.cu ?? []).filter((x) => x.tu >= tu - .01 && x.tu < den), tam = mkdtempSync('/tmp/xem_');
  const o = cu.flatMap((x, i) => Array.from({ length: n }, (_, j) => { const t = n === 1 ? (x.tu + x.den) / 2 : x.tu + .08 + (x.den - x.tu - .16) * j / (n - 1); return { k: kep(t), chu: `cu ${i + 1}  ${t.toFixed(2)}` }; }));
  const f = await chup(o.map((x) => x.k), 480, 270, tam); o.forEach((x) => { x.tep = f(x.k); }); ghep(o, n, 400, path.join(d, 'dai.png')); rmSync(tam, { recursive: true }); console.log(`xong ${path.join(d, 'dai.png')}: ${cu.length} cú`);
} else if (lenh === 'khung') {
  const g = ts[0].split(',').map(Number), tam = mkdtempSync('/tmp/xem_'), f = await chup(g.map(kep), 960, 540, tam);
  ghep(g.map((t) => ({ tep: f(kep(t)), chu: String(t) })), g.length > 1 ? 2 : 1, 800, path.join(d, 'khung.png')); rmSync(tam, { recursive: true }); console.log('xong', path.join(d, 'khung.png'));
} else if (lenh === 've') {
  const cao = +ts[0], rong = 2 * Math.round(cao * 8 / 9), ra = path.resolve(ts[3]), ten = (k) => path.join(ra, `f_${String(k).padStart(5, '0')}.jpg`); mkdirSync(ra, { recursive: true });
  const thieu = []; for (let k = +ts[1]; k <= Math.min(+ts[2], dai * 24 - 1); k++) if (!existsSync(ten(k))) thieu.push(k);
  for (let i = 0; i < thieu.length; i += 48) { // mỗi khúc 48 khung: đứt giữa chừng thì chạy lại chỉ vẽ phần thiếu
    const ks = thieu.slice(i, i + 48), tam = mkdtempSync('/opt/ntv/ve_'), t0 = Date.now(), f = await chup(ks, rong, cao, tam);
    ff('-start_number', '1', '-i', path.join(tam, 'k_%04d.png'), '-q:v', '1', '-qmin', '1', '-pix_fmt', 'yuvj444p', path.join(tam, 'j_%04d.jpg'));
    ks.forEach((k) => renameSync(f(k).replace('k_', 'j_').replace('.png', '.jpg'), ten(k))); rmSync(tam, { recursive: true }); console.log(`${path.basename(d)} ${ks[0]}-${ks.at(-1)} ${((Date.now() - t0) / 1000 / ks.length).toFixed(2)} giây/khung`);
  }
}
process.exit(0);
