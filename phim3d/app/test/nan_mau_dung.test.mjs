// Dựng thật nhân vật nặn theo mẫu: con hai chân vẫy tay và cưỡi xe, con bốn chân đi, xe chạy. Công thức cố định trong nan_mau/ nên không cần Claude.
import test, { after } from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdirSync, mkdtempSync, readFileSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
const GOC = mkdtempSync(path.join(tmpdir(), 'ntv_nan_')); Object.assign(process.env, { NTV_TU_TAO: path.join(GOC, 'tt'), NTV_KHO_TN: path.join(GOC, 'kt'), NTV_KHO_AM: path.join(GOC, 'ka'), NTV_DU_AN: path.join(GOC, 'da'), NTV_COVER: path.join(GOC, 'cv') });
const { pythonMoiTruong } = await import('../moi_truong.mjs');
const { docCongThuc } = await import('../tu_tao.mjs');
const { chuanBiCanh } = await import('../canh_nhanh.mjs');
const { chay } = await import('../tien_trinh.mjs');
const { taoServer, moCong } = await import('../server.mjs');

const py = process.env.NTV_PYTHON_BPY || pythonMoiTruong(), coBpy = spawnSync(py, ['-c', 'import bpy']).status === 0, doc = (t) => docCongThuc({ nhom: 'nhan_vat', loai: 'nan_mau', ...JSON.parse(readFileSync(new URL(`./nan_mau/${t}.json`, import.meta.url), 'utf8')) });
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

/** Hình người bằng hộp: tệp OBJ nhỏ có màu theo đỉnh, tay buông xéo. */
function objNguoi() {
  const v = [], f = [], hop = (cx, cy, cz, a, b, c, nga = 0) => { const n = v.length; for (let i = 0; i < 8; i++) { let x = i & 1 ? a : -a, y = i & 2 ? b : -b, z = i & 4 ? c : -c; const r = nga; [x, z] = [x * Math.cos(r) - z * Math.sin(r), x * Math.sin(r) + z * Math.cos(r)]; v.push(`v ${cx + x} ${cz + z} ${-(cy + y)} .8 .5 .2`); } for (const q of [[1, 3, 4, 2], [5, 6, 8, 7], [1, 2, 6, 5], [3, 7, 8, 4], [1, 5, 7, 3], [2, 4, 8, 6]]) f.push(`f ${q.map((i) => i + n).join(' ')}`); };
  hop(0, 0, 1.0, .25, .15, .35); hop(0, 0, 1.65, .2, .18, .2); for (const s of [-1, 1]) { hop(s * .45, 0, 1.05, .25, .07, .07, -s * .8); hop(s * .14, 0, .35, .09, .1, .35); } return `${v.join('\n')}\n${f.join('\n')}\n`;
}
test('tệp 3D: gửi lên, đọc, chụp bốn phía có kẻ ô, gắn xương và cử động được; tệp lạ bị từ chối', { skip: !coBpy && 'máy này chưa có bộ dựng hình (đặt NTV_PYTHON_BPY)', timeout: 300e3 }, async () => {
  const srv = taoServer({ xemMoiTruong: async () => ({ muc: [], san: true }) }), u = `http://127.0.0.1:${(await moCong(srv, 42000 + (process.pid % 15000))).cong}`, gui = async (ten, than) => { const r = await fetch(`${u}/api/tu-tao/mo-hinh`, { method: 'POST', headers: { 'content-type': 'application/octet-stream', 'x-ten-tep': encodeURIComponent(ten) }, body: than }); return { ma: r.status, j: await r.json() }; };
  try {
    const { ma, j } = await gui('người hộp.obj', objNguoi()); assert.equal(ma, 201, JSON.stringify(j)); assert.match(j.mo_hinh, /^[0-9a-f]{24}$/); assert.match(j.anh, /^data:image\/png/); assert.equal((await gui('x.exe', 'MZ')).ma, 400); assert.equal((await gui('hong.glb', 'khong phai glb')).ma, 400);
    const { Xuong } = await import('../tu_tao.mjs'), x = new Xuong(), d = path.join(GOC, 'tep'); mkdirSync(d); const anh = await x.soiLuoi(j.mo_hinh, d); for (const a of anh) assert.ok(statSync(path.join(d, a)).size > 5000, a);
    const ct = docCongThuc({ nhom: 'nhan_vat', loai: 'nan_mau', ten: 'Hộp', gia_tri: { cao: 1.5 }, tep: { luoi: j.mo_hinh, xuong: { hong: [0, .38], nguc: [0, .6], co: [0, .74], dau: [0, .78], vai: [.16, 0, .66], khuyu: [.25, 0, .57], co_tay: [.32, 0, .5], ngon_tay: [.36, 0, .46], hang: [.076, 0, .36], goi: [.076, 0, .19], co_chan: [.076, 0, .03], mui_chan: [.076, -.05, .01] }, mieng: { z: .87, rong: .04 } } });
    writeFileSync(path.join(d, 'tu_tao.json'), JSON.stringify({ nv_hop000: { ...ct, ma: 'nv_hop000' } })); writeFileSync(path.join(d, 'canh.py'), "from phim import Phim\n\ndef tao():\n    p = Phim('phong', giay=2)\n    n = p.dien_vien('nv_hop000', s=100)\n    n.lam(0, 'vẫy', den=1)\n    n.cam_xuc(1, 'cuoi')\n    p.may_khung(n, huong=(3, -7, 1), tieu_cu=36)\n    return p\n");
    const c = await chuanBiCanh({ canh: path.join(d, 'canh.py'), dai: 2, rong: 320, cao: 180, chayPy: (l, t, o) => chay(l, t, o).xong, kho: path.join(d, 'kho') }); const J = JSON.parse(readFileSync(path.join(c.thuMuc, 'canh.json'), 'utf8')); assert.ok(J.dong.length >= 1, 'nhân vật cử động được'); assert.ok(J.luoi.reduce((n, l) => n + l.chi_so.n / 3, 0) >= 72, 'đủ sáu hộp của tệp');
    // chia sẻ sang máy khác: lưới đi theo món; gói bị gỡ lưới thì từ chối
    const { KhoTaiNguyen } = await import('../kho_tai_nguyen.mjs'), ve = async (_, a) => writeFileSync(a, Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==', 'base64')), x1 = new Xuong({ ve }), k1 = new KhoTaiNguyen({ thuMuc: path.join(GOC, 'k1'), xuong: x1 }), { ma: nv } = await x1.luu({ ...ct, ten: 'Hộp Gỗ' }), goi = readFileSync(k1.goi(/([a-f0-9]{24})/.exec((await k1.xuat({ ma: [nv] })).tep)[1]).tep);
    const x2 = new Xuong({ thuMuc: path.join(GOC, 'may khac'), ve }), k2 = new KhoTaiNguyen({ thuMuc: path.join(GOC, 'k2'), xuong: x2 }), r = await k2.nhap((async function* () { yield goi; })(), { ten: 'x.ntv' }); assert.equal(r.mon.length, 1); assert.ok(statSync(x2.tepLuoi(j.mo_hinh)).size > 100); assert.equal(x2.lay(r.mon[0]).tep.luoi, j.mo_hinh);
    rmSync(x1.d(nv, 'luoi.npz')); const thieu = readFileSync(k1.goi(/([a-f0-9]{24})/.exec((await k1.xuat({ ma: [nv] })).tep)[1]).tep); await assert.rejects(new KhoTaiNguyen({ thuMuc: path.join(GOC, 'k3'), xuong: new Xuong({ thuMuc: path.join(GOC, 'x3'), ve }) }).nhap((async function* () { yield thieu; })(), { ten: 'x.ntv' }));
  } finally { await srv.hang.tat(); srv.close(); srv.closeAllConnections?.(); }
});
