// Vẽ lại ảnh giới thiệu của diễn viên có sẵn: node app/test/anh_dien_vien.mjs <thư mục tạm> [phần/tổng] [mã...]  (ANH_TAI=khung, đổi khi trúng lúc chớp mắt; GOC_QUAY=độ, máy đứng chếch sang bên để thấy cổ, bướu, đuôi)  -> app/web/hinh/nv-<mã>.webp (cao tối đa 400, nền trong)
import { execFileSync } from 'node:child_process';
import { existsSync, mkdirSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { BANG_DV } from '../mau_san.mjs';
import { canhThu } from '../tu_tao.mjs';
import { veNhanh } from '../ve_nhanh.mjs';

const [tam, phan = '1/1', ...ma] = process.argv.slice(2), [k, n] = phan.split('/').map(Number), PY = process.env.NTV_PYTHON || 'python3', APP = path.resolve(import.meta.dirname, '..');
const ds = Object.entries(BANG_DV.loai).flatMap(([loai, l]) => l.mau_san.map((m) => ({ ma: m.ma, loai }))).filter((x, i) => (ma.length ? ma.includes(x.ma) : i % n === k - 1));
for (const x of ds) {
  const d = path.resolve(tam, x.ma), ra = path.join(APP, 'web/hinh', `nv-${x.ma}.webp`), t = Date.now(); mkdirSync(d, { recursive: true });
  try {
    writeFileSync(path.join(d, 'canh.py'), canhThu({ nhom: 'nhan_vat', loai: x.loai }).replace('nv_xem000', x.ma).replace('lech=(0, -c[1]*3.4,', (q) => { const a = Number(process.env.GOC_QUAY || 0) * Math.PI / 180; return a ? `lech=(c[1]*${(3.4 * Math.sin(a)).toFixed(3)}, -c[1]*${(3.4 * Math.cos(a)).toFixed(3)},` : q; }));
    execFileSync(PY, [path.join(APP, 'chay_canh.py'), 'nhanh', 'canh.py', '1280', '720', '2', path.join(d, 'ra')], { cwd: d, stdio: ['ignore', 'pipe', 'pipe'], maxBuffer: 1 << 26 });
    await veNhanh({ thuMucCanh: path.join(d, 'ra'), tepRa: path.join(d, 'anh.png'), rong: 1280, cao: 720, anhTai: Number(process.env.ANH_TAI) || 24, raTrong: path.join(d, 'trong.png') });
    execFileSync(PY, ['-c', "import sys;from PIL import Image;a=Image.open(sys.argv[1]).convert('RGBA');a=a.crop(a.getbbox());a.thumbnail((460,400),Image.LANCZOS);a.save(sys.argv[2],'WEBP',quality=86,method=6)", path.join(d, 'trong.png'), ra]);
    console.log('OK', x.ma, `${Math.round((Date.now() - t) / 1000)}s`);
  } catch (e) { console.log('LOI', x.ma, String(e.stdout ?? '').split('\n').filter((l) => l.includes('"loi"')).join(' ').slice(0, 300) || e.message.slice(0, 300)); }
}
if (ds.some((x) => !existsSync(path.join(APP, 'web/hinh', `nv-${x.ma}.webp`)))) process.exitCode = 1;
process.exit();
