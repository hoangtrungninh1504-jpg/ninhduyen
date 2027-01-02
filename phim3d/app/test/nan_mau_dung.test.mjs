// Dựng thật nhân vật nặn theo mẫu: con hai chân vẫy tay và cưỡi xe, con bốn chân đi, xe chạy. Công thức cố định trong nan_mau/ nên không cần Claude.
import test, { after } from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdirSync, mkdtempSync, readFileSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { pythonMoiTruong } from '../moi_truong.mjs';
import { docCongThuc } from '../tu_tao.mjs';
import { chuanBiCanh } from '../canh_nhanh.mjs';
import { chay } from '../tien_trinh.mjs';

const py = process.env.NTV_PYTHON_BPY || pythonMoiTruong(), coBpy = spawnSync(py, ['-c', 'import bpy']).status === 0, GOC = mkdtempSync(path.join(tmpdir(), 'ntv_nan_')), doc = (t) => docCongThuc({ nhom: 'nhan_vat', loai: 'nan_mau', ...JSON.parse(readFileSync(new URL(`./nan_mau/${t}.json`, import.meta.url), 'utf8')) });
after(() => { try { rmSync(GOC, { recursive: true, force: true, maxRetries: 20, retryDelay: 250 }); } catch { /* Windows còn giữ tệp tạm */ } });
const CANH = {
  'hai chân vẫy, nhảy': "    n = p.dien_vien('nv_cao000', s=100)\n    n.lam(0, 'vẫy', den=1)\n    n.lam(1, 'nhảy lên', den=2)\n    n.cam_xuc(0, 'cuoi')",
  'bốn chân đi': "    n = p.dien_vien('nv_soi000', s=100)\n    n.di(0, s=101.5, den=1.5)\n    n.cam_xuc(1, 'gian')",
  'xe chạy, há miệng': "    n = p.them('nv_xe0000', s=100, toc_do=4)\n    n.cam_xuc(0, 'cuoi')\n    n.dat(1, ham=.8)",
};
for (const [ten, than] of Object.entries(CANH)) test(`dựng được: ${ten}`, { skip: !coBpy && 'máy này chưa có bộ dựng hình (đặt NTV_PYTHON_BPY)', timeout: 300e3 }, async () => {
  const d = path.join(GOC, String(Object.keys(CANH).indexOf(ten))); mkdirSync(d); writeFileSync(path.join(d, 'tu_tao.json'), JSON.stringify(Object.fromEntries([['nv_cao000', 'cao_low_poly'], ['nv_soi000', 'soi_bon_chan'], ['nv_xe0000', 'xe_te_giac']].map(([ma, t]) => [ma, { ...doc(t), ma }]))));
  writeFileSync(path.join(d, 'canh.py'), `from phim import Phim\n\ndef tao():\n    p = Phim('phong', giay=2)\n${than}\n    p.may_khung(n, huong=(4, -7, 1), tieu_cu=36)\n    return p\n`);
  const c = await chuanBiCanh({ canh: path.join(d, 'canh.py'), dai: 2, rong: 320, cao: 180, chayPy: (l, t, o) => chay(l, t, o).xong, kho: path.join(d, 'kho') }), J = JSON.parse(readFileSync(path.join(c.thuMuc, 'canh.json'), 'utf8'));
  const tg = J.luoi.reduce((n, l) => n + l.chi_so.n / 3, 0);
  assert.ok(J.dong.length > 3, 'nhân vật có phần chuyển động'); assert.ok(tg > 8000 && tg < 400000, `số tam giác: ${tg}`); assert.ok(statSync(path.join(c.thuMuc, 'canh.bin')).size > 1e5);
});
