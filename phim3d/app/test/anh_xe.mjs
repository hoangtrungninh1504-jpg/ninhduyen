// Vẽ ảnh giới thiệu xe biết nói: node app/test/anh_xe.mjs <thư mục tạm> <mã xe>... -> anh/<mã>.png và app/web/hinh/nv-<mã>.webp (nền trong)
import { execFileSync } from 'node:child_process';
import { mkdirSync } from 'node:fs';
import path from 'node:path';
import { veNhanh } from '../ve_nhanh.mjs';

const [tam, ...ma] = process.argv.slice(2), PY = process.env.NTV_PYTHON || 'python3', APP = path.resolve(import.meta.dirname, '..');
for (const m of ma) {
  const d = path.resolve(tam, m); mkdirSync(d, { recursive: true }); execFileSync(PY, [path.join(APP, 'test/anh_xe.py'), path.join(d, 'ra'), m], { stdio: ['ignore', 'ignore', 'pipe'] });
  await veNhanh({ thuMucCanh: path.join(d, 'ra'), tepRa: path.join(d, 'anh.png'), rong: 1600, cao: 1000, anhTai: 12, raTrong: path.join(d, 'trong.png') });
  execFileSync(PY, ['-c', "import sys;from PIL import Image;L=Image.LANCZOS;Image.open(sys.argv[1]).convert('RGB').resize((800,500),L).save(sys.argv[3]);a=Image.open(sys.argv[2]).convert('RGBA');a=a.crop(a.getbbox());k=min(560/a.width,440/a.height);a=a.resize((round(a.width*k),round(a.height*k)),L);a.save(sys.argv[4],'WEBP',quality=84,method=6)", path.join(d, 'anh.png'), path.join(d, 'trong.png'), path.join(APP, '../anh', `${m}.png`), path.join(APP, 'web/hinh', `nv-${m}.webp`)]);
  console.log('OK', m);
}
process.exit();
