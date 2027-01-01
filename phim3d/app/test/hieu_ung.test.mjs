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
  const muc = ['HUONG_DAN_CLAUDE.md', 'TRA_CUU.md', 'DAO_DIEN.md'].map((f) => doc('app', f)).join('\n'), m = doc('nguon', 'hieu_ung.py'), ham = new Set([...['hieu_ung.py', 'phim.py', 'may_quay.py', 'thoi_tiet.py', 'lai_xe.py'].map((f) => doc('nguon', f)).join('\n').matchAll(/^ {4}def ([a-z]\w*)\(/gm)].map((x) => x[1]));
  const goi = [...muc.matchAll(/\b(?:p|nv|a|ho|x)\.(\w+)\(/g)].map((x) => x[1]); assert.ok(goi.length > 15); for (const g of goi) assert.ok(ham.has(g), g);
  const cac = (ten) => [...new RegExp(`^${ten} = \\((.*)\\)$`, 'm').exec(m)[1].matchAll(/'(\w+)'/g)].map((x) => x[1]);
  for (const t of [...cac('NO_TAI_CHO'), ...cac('QUANH_MAY'), ...cac('MAN_HINH'), 'phao_hoa']) assert.match(muc, new RegExp(`\\b${t}\\b`), t);
  for (const [, t] of /^KIEU = \((.*)\)$/m.exec(doc('nguon', 'thoi_tiet.py'))[1].matchAll(/'(\w+)'/g)) assert.match(muc, new RegExp(`thoi_tiet.*\`${t}\``), t);
  assert.ok(!/chưa vẽ được mưa|mưa chỉ có tiếng/.test(muc + doc('app', 'phim_dai.mjs'))); assert.match(doc('app', 'phim_dai.mjs'), /p\.thoi_tiet\('mua'\)/);
  assert.ok(!/—/.test(muc));
});

test('trang vẽ nạp hiệu ứng trước máy vẽ, gói tải có đủ tệp', () => {
  const v = doc('app', 'web3d', 've.html'); assert.ok(v.indexOf('hieu_ung.js') > 0 && v.indexOf('hieu_ung.js') < v.indexOf('"ve.js"'));
  const g = doc('dong_goi.py'); for (const f of ['app/web3d/hieu_ung.js', 'nguon/hieu_ung.py', 'nguon/thoi_tiet.py']) assert.ok(g.includes(`"${f}"`), f);
});

test('mẫu cảnh qua được bộ lọc an toàn; số liệu hiệu ứng tính bằng bpy', { timeout: 300000 }, async (t) => {
  if (!PY || /\.mjs$/.test(PY)) return t.skip('đặt NTV_PYTHON_THAT trỏ tới Python có bpy để chạy bài này');
  for (const f of readdirSync(path.join(T, '..', 'mau'))) if (f.endsWith('.py')) assert.equal((await hoi(PY, [path.join(T, '..', 'chay_canh.py'), 'kiem', path.join(T, '..', 'mau', f)])).ma, 0, f);
  for (const m of ['g = (x for x in [1]); g.gi_frame.f_builtins', 'match random:\n        case object(_os=o): pass']) { const f = path.join(GOC, 'xau.py'); writeFileSync(f, `import random\ndef tao():\n    ${m}\n`); assert.notEqual((await hoi(PY, [path.join(T, '..', 'chay_canh.py'), 'kiem', f])).ma, 0, m); }
  const kho = process.env.NTV_KHO_DEM ?? path.join(GOC, 'kho'); mkdirSync(kho, { recursive: true });
  const r = await hoi(PY, [path.join(T, 'hieu_ung_thu.py')], { hanGiay: 280, env: { ...process.env, NTV_KHO_DEM: kho, PYTHONDONTWRITEBYTECODE: '1' } }); assert.equal(r.ma, 0, r.duoi.join('\n')); assert.match(r.ra, /TỐT/);
});

test('mưa, tuyết, trời u ám ở mọi nơi; hát giữ micro; mặt diễn viên trong bóng sáng hơn, mưa không che mặt', { timeout: 600000 }, async (t) => {
  if (!PY || /\.mjs$/.test(PY)) return t.skip('đặt NTV_PYTHON_THAT trỏ tới Python có bpy để chạy bài này');
  const d = mkdtempSync(path.join(GOC, 'troi ')), r = await hoi(PY, [path.join(T, 'kiem_thoi_tiet.py'), d], { hanGiay: 560, env: { ...process.env, PYTHONDONTWRITEBYTECODE: '1' } });
  assert.equal(r.ma, 0, r.duoi.join('\n')); assert.deepEqual(JSON.parse(r.ra.trim().split('\n').at(-1)).loi, []);
  const V = await import('../ve_nhanh.mjs'), trinhDuyet = V.dsTrinhDuyet({ env: process.env })[0]; if (!trinhDuyet || (await hoi('ffmpeg', ['-version'])).ma) return;      // phần xem hình cần trình duyệt và ffmpeg
  const ve = async (ten) => { const f = path.join(d, `${ten}.png`), tho = path.join(d, `${ten}.raw`); await V.veNhanh({ thuMucCanh: path.join(d, ten), tepRa: f, rong: 320, cao: 180, anhTai: 48, trinhDuyet }); assert.equal((await hoi('ffmpeg', ['-y', '-loglevel', 'error', '-i', f, '-f', 'rawvideo', '-pix_fmt', 'rgb24', tho])).ma, 0); return readFileSync(tho); };
  const tb = (a, y0, y1) => { let s = 0; for (let i = y0 * 960; i < y1 * 960; i++) s += a[i]; return s / ((y1 - y0) * 960); }, rao = await ve('kho_rao'), mua = await ve('mua');
  const ruc = (a) => { let n = 0; for (let i = 0; i < a.length; i += 3) n += Math.max(a[i], a[i + 1], a[i + 2]) - Math.min(a[i], a[i + 1], a[i + 2]); return n / (a.length / 3); };
  assert.ok(ruc(mua) < ruc(rao) * .7, `trời mưa phải xám hơn: ${ruc(mua)} ${ruc(rao)}`); assert.ok(tb(mua, 0, 180) > 45, 'trời mưa không được tối om');
  const sang = await ve('bong'); process.env.NTV_VE_THEM = 'bu=0'; const toi = await ve('bong').finally(() => { delete process.env.NTV_VE_THEM; });
  let hon = 0, kem = 0; for (let i = 0; i < sang.length; i++) { if (sang[i] > toi[i] + 6) hon++; if (sang[i] < toi[i] - 12) kem++; } assert.ok(hon > 300 && kem < hon / 10, `bù sáng: sáng hơn ${hon}, tối đi ${kem}`);
  let n = 0, do_ = 0;      // áo hồng của bé đứng trong bóng nhà ở Phố Tết: không có ánh sáng bù thì chỉ còn khoảng 160
  for (let y = 100; y < 150; y++) for (let x = 190; x < 250; x++) { const [r, g, b] = sang.subarray((y * 320 + x) * 3, (y * 320 + x) * 3 + 3); if (r > g * 1.5 && r > b * 1.05 && b > g) { n++; do_ += r; } }
  assert.ok(n > 300 && do_ / n > 195, `nhân vật đứng trong bóng bị tối: ${n} điểm, ${do_ / n}`);
});

test('pháo hoa ở mọi nơi, ngày lẫn đêm, có tiếng; tia lửa nhận màu; khói dưới mưa không đen', { timeout: 300000 }, async (t) => {
  if (!PY || /\.mjs$/.test(PY)) return t.skip('đặt NTV_PYTHON_THAT trỏ tới Python có bpy để chạy bài này');
  const kho = process.env.NTV_KHO_DEM ?? path.join(GOC, 'kho'); mkdirSync(kho, { recursive: true });
  const r = await hoi(PY, [path.join(T, 'kiem_phao_hoa.py')], { hanGiay: 280, env: { ...process.env, NTV_KHO_DEM: kho, PYTHONDONTWRITEBYTECODE: '1' } }); assert.equal(r.ma, 0, r.duoi.join('\n')); assert.deepEqual(JSON.parse(r.ra.trim().split('\n').at(-1)).loi, []);
});
