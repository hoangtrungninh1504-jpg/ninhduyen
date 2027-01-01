// Soi phim thật: dựng canh.py rồi vẽ đúng những khung cần xem, ghép thành dải có số giây để xem liền nhau.
//   node app/test/soi_khung.mjs <canh.py> <thư mục ra> [--giay 0,1.5,2 | --tu 2 --den 4 --buoc .125] [--co 960x540] [--cot 4] [--nho 480]
// -> <ra>/f_0036.png (khung gốc), <ra>/dai.png (dải khung), <ra>/nhat_ky.txt (lời nhắc của app). NTV_PYTHON: python có bpy.
import { execFile } from 'node:child_process';
import { mkdirSync, readFileSync, renameSync, rmSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { promisify } from 'node:util';
import { veNhanh } from '../ve_nhanh.mjs';
const [canh, ra, ...t] = process.argv.slice(2), o = (k, m) => { const i = t.indexOf(`--${k}`); return i < 0 ? m : t[i + 1]; }, [rong, cao] = o('co', '960x540').split('x').map(Number);
const chay = promisify(execFile), PY = process.env.NTV_PYTHON || 'python3', APP = path.resolve(import.meta.dirname, '..'), R = path.resolve(ra), D = path.join(R, 'canh');
const giay = Number(/giay=([\d.]+)/.exec(readFileSync(canh, 'utf8'))[1]), tu = Number(o('tu', 0)), den = Number(o('den', giay)), buoc = Number(o('buoc', .5));
const ds = o('giay') ? o('giay').split(',').map(Number) : Array.from({ length: Math.floor((den - tu) / buoc + 1e-6) + 1 }, (_, i) => tu + i * buoc), khung = [...new Set(ds.map((s) => Math.min(Math.round(s * 24), Math.round(giay * 24) - 1)))].sort((a, b) => a - b);
mkdirSync(R, { recursive: true }); rmSync(D, { recursive: true, force: true }); const luc = Date.now();
const k = await chay(PY, [path.join(APP, 'chay_canh.py'), 'nhanh', path.resolve(canh), String(rong), String(cao), String(giay), D], { maxBuffer: 1 << 27, env: { ...process.env, PYTHONIOENCODING: 'utf-8' } }).catch((e) => ({ hong: true, stdout: e.stdout, stderr: e.stderr }));
const nk = `${k.stdout}\n${k.stderr}`; writeFileSync(path.join(R, 'nhat_ky.txt'), nk); for (const d of new Set(nk.split('\n').filter((x) => /CẢNH BÁO|"loi"|Error/.test(x)))) console.log(d.slice(0, 600));
if (k.hong) process.exit(1); const t1 = Date.now();
await veNhanh({ thuMucCanh: D, tepRa: path.join(R, 'tam_%04d.png'), rong, cao, anhTai: khung }); khung.forEach((n, i) => renameSync(path.join(R, `tam_${String(i + 1).padStart(4, '0')}.png`), path.join(R, `f_${String(n).padStart(4, '0')}.png`)));
console.log(`dựng ${((t1 - luc) / 1e3).toFixed(0)} giây, vẽ ${khung.length} khung ${((Date.now() - t1) / 1e3).toFixed(0)} giây`);
await chay(PY, ['-c', `import sys,os
from PIL import Image,ImageDraw,ImageFont
R,cot,nho=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]);K=sys.argv[4].split(',');A=[Image.open(os.path.join(R,f'f_{int(k):04d}.png')).convert('RGB') for k in K]
h=round(nho*A[0].height/A[0].width);B=Image.new('RGB',(cot*nho,-(-len(A)//cot)*h));d=ImageDraw.Draw(B)
for i,(k,a) in enumerate(zip(K,A)):
  x,y=i%cot*nho,i//cot*h;B.paste(a.resize((nho,h)),(x,y));d.rectangle((x,y,x+52,y+14),fill=(0,0,0));d.text((x+3,y+1),f'{int(k)/24:.2f}s',fill=(255,255,0))
B.save(os.path.join(R,'dai.png'))`, R, o('cot', '4'), o('nho', '480'), khung.join()]).catch((e) => console.log('ghép dải:', String(e.stderr).slice(-300)));
process.exit();
