// Hiệu ứng: mức chọn trong app, tài liệu khớp mã, phần tính bằng bpy thật (khi máy có).
import test, { after } from 'node:test';
import assert from 'node:assert/strict';
import { mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const T = path.dirname(fileURLToPath(import.meta.url)), GOC = mkdtempSync(path.join(tmpdir(), 'ntv hu ')), PY = process.env.NTV_PYTHON_THAT ?? process.env.NTV_PYTHON;
Object.assign(process.env, { NTV_DU_AN: path.join(GOC, 'du_an'), NTV_CLAUDE: path.join(GOC, 'khong_co'), NTV_TU_TAO: path.join(GOC, 'tu_tao') });
const { docYeuCau, loiNhac, HIEU_UNG } = await import('../kho.mjs'), { HangDoi } = await import('../viec.mjs'), { khoaCanh } = await import('../canh_nhanh.mjs'), { hoi } = await import('../tien_trinh.mjs');
after(() => { try { rmSync(GOC, { recursive: true, force: true, maxRetries: 20, retryDelay: 250 }); } catch { /* Windows còn giữ tệp tạm */ } });
const doc = (...f) => readFileSync(path.join(T, '..', '..', ...f), 'utf8'), YC = { prompt: 'Hổ chạy', boi_canh: 'pho', chat_luong: 'nhap', dai: 6, nhan_vat: [{ ten: 'ho' }], loi_thoai: [] };

test('mức hiệu ứng: mặc định vừa, sai thì từ chối, Claude được cho biết', () => {
  assert.equal(docYeuCau(YC).yc.hieu_ung, 'vua');
  for (const m of Object.keys(HIEU_UNG)) { const { yc } = docYeuCau({ ...YC, hieu_ung: m }); assert.equal(yc.hieu_ung, m); assert.ok(loiNhac({ ...yc, id: 'abc123' }).includes(`"${HIEU_UNG[m].ten}"`)); }
  for (const m of ['tat', 'x', '__proto__', 3, {}]) assert.throws(() => docYeuCau({ ...YC, hieu_ung: m }), /hiệu ứng/);
});

test('mức đi theo phim; bản đẹp của phim cũ không tự thêm hiệu ứng; đổi mức thì dựng lại cảnh', () => {
  const h = new HangDoi(); h.keTiep = () => {}; const muc = (v) => JSON.parse(readFileSync(h.d(v.id, 'hieu_ung.json'), 'utf8')).muc;
  const v = h.tao({ ...YC, hieu_ung: 'ruc_ro' }); assert.equal(muc(v), 'ruc_ro'); v.trang_thai = 'xong'; writeFileSync(h.d(v.id, 'canh.py'), 'x');
  assert.equal(muc(h.banDep(v.id, {})), 'ruc_ro'); assert.equal(muc(h.sua(v.id, { yeu_cau: 'nhanh hơn' })), 'ruc_ro');
  delete v.hieu_ung; assert.equal(muc(h.banDep(v.id, {})), 'tat'); assert.equal(muc(h.sua(v.id, { yeu_cau: 'nhanh hơn' })), 'vua');
  const cu = h.banDep(v.id, {}); cu.trang_thai = 'xong'; assert.equal(muc(cu), 'tat'); const sua = h.sua(cu.id, { yeu_cau: 'thêm khói' }); assert.equal(muc(sua), 'vua'); assert.equal(sua.hieu_ung, 'vua'); // phim cũ -> bản đẹp -> sửa: phải có hiệu ứng
  assert.equal(muc(h.sua(cu.id, { yeu_cau: 'x', hieu_ung: 'nhe' })), 'nhe'); assert.throws(() => h.sua(cu.id, { yeu_cau: 'x', hieu_ung: '__proto__' }), /hiệu ứng/);
  const f = h.d(v.id, 'canh.py'), a = khoaCanh(f, 6); writeFileSync(h.d(v.id, 'hieu_ung.json'), '{"muc":"nhe"}'); assert.notEqual(khoaCanh(f, 6), a);
});

test('làm tiếp phim cũ đã viết xong cảnh thì không tự thêm hiệu ứng', () => {
  const h = new HangDoi(); h.keTiep = () => {}; const muc = (v) => JSON.parse(readFileSync(h.d(v.id, 'hieu_ung.json'), 'utf8')).muc;
  for (const [canh_xong, m] of [[true, 'tat'], [false, 'vua']]) { const v = h.tao(YC); rmSync(h.d(v.id, 'hieu_ung.json')); Object.assign(v, { hieu_ung: undefined, canh_xong, trang_thai: 'loi' }); assert.equal(muc(h.lamLai(v.id)), m); }
});

test('tài liệu cho Claude khớp với mã', () => {
  const muc = ['HUONG_DAN_CLAUDE.md', 'TRA_CUU.md', 'DAO_DIEN.md'].map((f) => doc('app', f)).join('\n'), m = doc('nguon', 'hieu_ung.py'), ham = new Set([...['hieu_ung.py', 'phim.py', 'may_quay.py'].map((f) => doc('nguon', f)).join('\n').matchAll(/^ {4}def ([a-z]\w*)\(/gm)].map((x) => x[1]));
  const goi = [...muc.matchAll(/\b(?:p|nv|a|ho|x)\.(\w+)\(/g)].map((x) => x[1]); assert.ok(goi.length > 15); for (const g of goi) assert.ok(ham.has(g), g);
  const cac = (ten) => [...new RegExp(`^${ten} = \\((.*)\\)$`, 'm').exec(m)[1].matchAll(/'(\w+)'/g)].map((x) => x[1]);
  for (const t of [...cac('NO_TAI_CHO'), ...cac('QUANH_MAY'), ...cac('MAN_HINH')]) assert.match(muc, new RegExp(`\\b${t}\\b`), t);
  assert.ok(!/—/.test(muc));
});

test('trang vẽ nạp hiệu ứng trước máy vẽ, gói tải có đủ tệp', () => {
  const v = doc('app', 'web3d', 've.html'); assert.ok(v.indexOf('hieu_ung.js') > 0 && v.indexOf('hieu_ung.js') < v.indexOf('"ve.js"'));
  const g = doc('dong_goi.py'); for (const f of ['app/web3d/hieu_ung.js', 'nguon/hieu_ung.py']) assert.ok(g.includes(`"${f}"`), f);
});

test('mẫu cảnh qua được bộ lọc an toàn; số liệu hiệu ứng tính bằng bpy', { timeout: 300000 }, async (t) => {
  if (!PY || /\.mjs$/.test(PY)) return t.skip('đặt NTV_PYTHON_THAT trỏ tới Python có bpy để chạy bài này');
  for (const f of readdirSync(path.join(T, '..', 'mau'))) if (f.endsWith('.py')) assert.equal((await hoi(PY, [path.join(T, '..', 'chay_canh.py'), 'kiem', path.join(T, '..', 'mau', f)])).ma, 0, f);
  for (const m of ['g = (x for x in [1]); g.gi_frame.f_builtins', 'match random:\n        case object(_os=o): pass']) { const f = path.join(GOC, 'xau.py'); writeFileSync(f, `import random\ndef tao():\n    ${m}\n`); assert.notEqual((await hoi(PY, [path.join(T, '..', 'chay_canh.py'), 'kiem', f])).ma, 0, m); }
  const kho = process.env.NTV_KHO_DEM ?? path.join(GOC, 'kho'); mkdirSync(kho, { recursive: true });
  const r = await hoi(PY, [path.join(T, 'hieu_ung_thu.py')], { hanGiay: 280, env: { ...process.env, NTV_KHO_DEM: kho, PYTHONDONTWRITEBYTECODE: '1' } }); assert.equal(r.ma, 0, r.duoi.join('\n')); assert.match(r.ra, /TỐT/);
});
