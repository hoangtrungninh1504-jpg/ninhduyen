import { laLoaiDV } from '../mau_san.mjs';
import test, { after } from 'node:test';
import assert from 'node:assert/strict';
import { chmodSync, existsSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const T = path.dirname(fileURLToPath(import.meta.url)), GOC = mkdtempSync(path.join(tmpdir(), 'ntv tu tao '));
Object.assign(process.env, { NTV_DU_AN: path.join(GOC, 'du_an'), NTV_TU_TAO: path.join(GOC, 'tu_tao'), NTV_KHO_AM: path.join(GOC, 'kho_am'), NTV_KHO_TN: path.join(GOC, 'kho_tn'), NTV_MOI_TRUONG: path.join(GOC, 'mt'), NTV_CLAUDE: path.join(T, 'claude_gia.mjs'), NTV_PYTHON: path.join(GOC, 'chua_co'), NTV_KIEU_VE: 'ky' });
const { MAU: MON_MAU, mauTrongCanh } = await import('../mau_san.mjs');
const { BANG, Xuong, canhThu, docCongThuc, docGoiY } = await import('../tu_tao.mjs'), { docYeuCau, loiNhac } = await import('../kho.mjs'), { HangDoi } = await import('../viec.mjs');
after(() => { try { rmSync(GOC, { recursive: true, force: true, maxRetries: 20, retryDelay: 250 }); } catch { /* Windows còn giữ tệp tạm */ } });
let ve = 0;
const moi = () => new Xuong({ ve: async (tam, anh) => { ve++; assert.ok(existsSync(path.join(tam, 'tu_tao.json'))); writeFileSync(anh, 'anh'); } });
const YC = { prompt: 'Chạy trong rừng', boi_canh: 'rung', chat_luong: 'nhap', dai: 2, nhan_vat: [], loi_thoai: [] };

test('bảng tùy chọn đúng khuôn, mẫu sẵn hợp lệ', () => {
  for (const [nhom, b] of Object.entries(BANG)) for (const [loai, l] of Object.entries(b.loai)) {
    assert.ok(l.ten && l.truong.length && l.mau_san.length >= (l.chi_anh ? 0 : laLoaiDV(loai) ? 1 : 6), loai); if (l.chi_anh) continue; // diễn viên chia nhiều loại nhỏ; loại nặn theo ảnh mẫu không có mẫu sẵn, kiểm ở nan_mau.test.mjs
    assert.equal(new Set(l.truong.map((t) => t.ma)).size, l.truong.length);
    const co = new Map(l.truong.map((t) => [t.ma, t]));
    for (const t of l.truong) { assert.ok(t.ten && t.nhom && t.mac_dinh !== undefined, t.ma); assert.deepEqual(docCongThuc({ nhom, loai, gia_tri: { [t.ma]: t.mac_dinh } }).gia_tri[t.ma], t.mac_dinh, `mặc định ${t.ma}`); }
    for (const m of l.mau_san) for (const [k, v] of Object.entries(m.gia_tri)) { assert.ok(co.has(k), `${m.ten}: ${k}`); assert.deepEqual(docCongThuc({ nhom, loai, gia_tri: { [k]: v } }).gia_tri[k], v, `${m.ten}: ${k}`); }
  }
});

test('công thức xấu bị đưa về an toàn', () => {
  for (const l of ['__proto__', 'constructor', 'x', null]) assert.throws(() => docCongThuc({ nhom: 'nhan_vat', loai: l }));
  assert.throws(() => docCongThuc({ nhom: 'toString', loai: 'thu' }));
  const xau = Object.fromEntries(BANG.nhan_vat.loai.thu.truong.map((t) => [t.ma, { so: 1e9, mau: 'red;', chon: 'constructor', bat: 'x', chu: '`<script>`'.repeat(50) }[t.kieu]]));
  const c = docCongThuc({ nhom: 'nhan_vat', loai: 'thu', ten: '<b>A\n</b>', gia_tri: { ...xau, la: 1 } });
  assert.ok(!('la' in c.gia_tri) && !/[<>\n]/.test(c.ten));
  for (const t of BANG.nhan_vat.loai.thu.truong) if (t.kieu === 'so') assert.equal(c.gia_tri[t.ma], t.max); else if (t.kieu !== 'chu') assert.equal(c.gia_tri[t.ma], t.mac_dinh);
  assert.match(canhThu(c), /nv_xem000/);
});

test('lưu, mở lại app, dùng trong phim, xóa mà phim cũ vẫn giữ', async () => {
  const x = moi(), { ma } = await x.luu({ nhom: 'nhan_vat', loai: 'thu', ten: 'Gấu Mật', tinh: 'ham ăn' });
  assert.match(ma, /^nv_[a-z0-9]{6}$/); assert.ok(existsSync(x.d(ma, 'anh.png')));
  await assert.rejects(x.luu({ nhom: 'nhan_vat', loai: 'xe', ten: 'gấu mật' }), /Đã có/);
  await assert.rejects(x.luu({ nhom: 'nhan_vat', loai: 'xe', ten: ' ' }), /đặt tên/);
  const bc = (await x.luu({ nhom: 'boi_canh', loai: 'pho', ten: 'Phố Kẹo' })).ma, xe = (await x.luu({ nhom: 'nhan_vat', loai: 'xe', ten: 'Bí Ngô' })).ma;
  const lan = ve; await x.luu({ ma, nhom: 'nhan_vat', loai: 'thu', ten: 'Gấu Mật Ong' }); assert.equal(ve, lan, 'không đổi dáng thì dùng lại ảnh');
  const y = moi(); assert.equal(y.danhSach().length, 3); assert.equal(y.lay(ma).ten, 'Gấu Mật Ong');
  const { yc } = docYeuCau({ ...YC, boi_canh: bc, nhan_vat: [{ ten: xe, cuoi: ma }], loi_thoai: [{ ai: ma, loi: 'Ngon!' }] });
  const n = loiNhac({ id: 'abc123', ...yc });
  assert.ok(n.includes(`p.them(('${ma}', '${xe}')`) && n.includes(`'${bc}' (Phố Kẹo)`) && n.includes(`Phim('${bc}'`) && !n.includes('undefined'), n);
  assert.throws(() => docYeuCau({ ...YC, nhan_vat: [{ ten: ma, cuoi: 'ho' }] })); assert.throws(() => docYeuCau({ ...YC, boi_canh: ma })); assert.throws(() => docYeuCau({ ...YC, nhan_vat: [{ ten: bc }] }));
  const ke = docYeuCau({ ...YC, boi_canh: 'tu_chon', prompt: 'gấu mật ong dạo phố kẹo.' }).yc; assert.deepEqual(Object.keys(ke.rieng).sort(), [bc, ma].sort());
  assert.equal(docYeuCau({ ...YC, prompt: 'bí ngôi sao' }).yc.rieng, undefined);
  const h = new HangDoi(); h.keTiep = () => {}; const v = h.tao({ ...YC, nhan_vat: [{ ten: ma }] });
  assert.equal(JSON.parse(readFileSync(h.d(v.id, 'tu_tao.json'), 'utf8'))[ma].ten, 'Gấu Mật Ong'); assert.ok(!('rieng' in h.danhSach()[0]));
  y.xoa(ma); assert.ok(loiNhac(v).includes('Gấu Mật Ong')); assert.throws(() => docYeuCau({ ...YC, nhan_vat: [{ ten: ma }] })); assert.throws(() => y.xoa('nv_khongc'));
});

test('mẫu có sẵn gọi thẳng bằng mã mau_..., phim giữ bản chép công thức', () => {
  const ds = [...MON_MAU.values()].filter((c) => !laLoaiDV(c.loai)), dem = (n) => ds.filter((c) => c.nhom === n).length; assert.deepEqual([dem('nhan_vat'), dem('boi_canh')], [30, 18]);
  for (const c of ds) { assert.match(c.ma, /^mau_[a-z_]+$/); assert.ok(c.ten && c.tinh && !/undefined/.test(c.ten + c.tinh)); }
  const hd = readFileSync(path.join(T, '..', 'HUONG_DAN_CLAUDE.md'), 'utf8'); for (const c of ds) assert.ok(hd.includes(`\`${c.ma}\``), c.ma);
  for (const [, m] of ['HUONG_DAN_CLAUDE.md', 'TRA_CUU.md', ...readdirSync(path.join(T, '..', 'mau')).map((f) => `mau/${f}`)].map((f) => readFileSync(path.join(T, '..', f), 'utf8')).join('\n').matchAll(/['`](mau_(?!sac)[a-z_]+)['`]/g)) assert.ok(MON_MAU.has(m), m);
  const { yc } = docYeuCau({ ...YC, boi_canh: 'mau_dem_trang', boi_canh_them: ['mau_pho_dem'], nhan_vat: [{ ten: 'mau_xe_kem', cuoi: 'mau_vit' }], loi_thoai: [{ ai: 'mau_vit', loi: 'Quạc!' }] }), n = loiNhac({ id: 'abc123', ...yc });
  assert.ok(n.includes("p.them(('mau_vit', 'mau_xe_kem')") && n.includes("'mau_dem_trang' (Đêm trăng đèn lồng), rồi 'mau_pho_dem'") && !n.includes('undefined') && !n.includes('MẪU CÓ SẴN'), n);
  assert.throws(() => docYeuCau({ ...YC, boi_canh: 'mau_vit' })); assert.throws(() => docYeuCau({ ...YC, nhan_vat: [{ ten: 'mau_khong_co' }] })); assert.throws(() => docYeuCau({ ...YC, nhan_vat: [{ ten: 'mau_vit', cuoi: 'ho' }] }));
  assert.match(loiNhac({ id: 'abc123', ...docYeuCau({ ...YC, boi_canh: 'tu_chon' }).yc }), /MẪU CÓ SẴN\nBối cảnh mẫu.*\n- 'mau_rung_dao'[\s\S]*Nhân vật mẫu.*\n- 'mau_gau_nau' Gấu nâu \(ho\)/);
  assert.deepEqual(Object.keys(mauTrongCanh("Phim('mau_pho_tet'); p.them((\"mau_vit\", 'mau_xe_kem')); p.mau_sac(0, 'am'); 'mau_la'")), ['mau_pho_tet', 'mau_vit', 'mau_xe_kem']);
  const h = new HangDoi(); h.keTiep = () => {}; const v = h.tao({ ...YC, nhan_vat: [{ ten: 'mau_vit' }] }); v.rieng.mau_vit = { ...v.rieng.mau_vit, ten: 'Vịt cũ' };
  writeFileSync(h.d(v.id, 'canh.py'), "p = Phim('mau_pho_tet', giay=2); p.them('mau_vit')"); h.ghiMau(v); const tep = JSON.parse(readFileSync(h.d(v.id, 'tu_tao.json'), 'utf8')); assert.equal(tep.mau_vit.ten, 'Vịt cũ', 'bản chép trong phim thắng'); assert.equal(tep.mau_pho_tet.loai, 'pho');
});

test('Claude gợi ý: điền đủ bảng, lỗi nói dễ hiểu', async () => {
  const x = moi(), d = { nhom: 'nhan_vat', loai: 'xe', mo_ta: 'chú gấu' };
  const r = await x.goiY(d); assert.equal(r.loai, 'thu'); assert.equal(r.loi_nhan, 'Chưa có cánh.'); assert.ok(!/[<>]/.test(r.ten)); assert.equal(Object.keys(r.gia_tri).length, BANG.nhan_vat.loai.thu.truong.length);
  await assert.rejects(x.goiY({ ...d, mo_ta: 'RAC' }), /đúng mẫu/); await assert.rejects(x.goiY({ ...d, mo_ta: 'LOI' }), /chưa đăng nhập/); await assert.rejects(x.goiY({ ...d, mo_ta: '' }), /tả/);
});

test('chưa cài bộ dựng hình thì báo rõ; bấm lại thì việc cũ dừng', async () => {
  const x = new Xuong({ ve: (tam, anh, th) => new Promise((ok, hong) => { const h = setTimeout(() => { writeFileSync(anh, 'a'); ok(); }, 300); th.addEventListener('abort', () => { clearTimeout(h); hong(new Error('x')); }); }) });
  const mau = BANG.nhan_vat.loai.thu.truong.find((t) => t.kieu === 'mau').ma, a = x.xem({ nhom: 'nhan_vat', loai: 'thu', gia_tri: { [mau]: '#010203' } });
  const b = x.xem({ nhom: 'nhan_vat', loai: 'thu', gia_tri: { [mau]: '#030201' } });
  await assert.rejects(new Xuong().xem({ nhom: 'nhan_vat', loai: 'thu', gia_tri: { [mau]: '#0a0b0c' } }), /chưa được cài/i);
  await assert.rejects(a, /Đã dừng/); assert.match((await b).khoa, /^[a-f0-9]{24}$/);
});

const ngu = (n) => new Promise((r) => setTimeout(r, n)), LOAI = { nhom: 'nhan_vat', loai: 'thu' }, MAU = BANG.nhan_vat.loai.thu.truong.filter((t) => t.kieu === 'mau').map((t) => t.ma);
const mau = (m) => ({ ...LOAI, gia_tri: { [MAU[0]]: m } });
/** Xưởng riêng một thư mục, hình giả dựng trong 150 ms và dừng được. */
const cham = (ten, them = {}) => { const x = new Xuong({ thuMuc: path.join(GOC, ten), ve: (tam, anh, th) => new Promise((ok, hong) => { x.lan = (x.lan ?? 0) + 1; const h = setTimeout(() => { writeFileSync(anh, 'a'); ok(); }, 150); th.addEventListener('abort', () => { clearTimeout(h); hong(new Error('x')); }); }), ...them }); return x; };

test('lượt lưu không bị xem thử hay trang khác cắt ngang', async () => {
  const x = cham('luu1'), l = x.luu({ ...mau('#400001'), ten: 'Bền' }); await ngu(20);
  await assert.rejects(x.xem(mau('#400002')), /đang lưu/i);
  const roi = new AbortController(), chung = x.xem(mau('#400001'), roi.signal); roi.abort(); await assert.rejects(chung, /Đã dừng/); // người chờ chung bỏ đi, lượt lưu vẫn chạy
  assert.deepEqual(await x.xem(mau('#400001')), { khoa: x.khoa(docCongThuc(mau('#400001'))) }); assert.ok((await l).ma); assert.equal(x.lan, 1, 'cùng công thức chỉ dựng một lần');
  const thoi = new AbortController(), b = x.luu({ ...mau('#400003'), ten: 'Bỏ dở' }, thoi.signal); await ngu(20); thoi.abort(); await assert.rejects(b, /Đã dừng/); assert.equal(x.danhSach().length, 1); assert.equal(x.hinh, null);
});

test('hình đã có sẵn vẫn dừng lượt xem thử cũ', async () => {
  const x = cham('xem1'); await x.xem(mau('#500001')); const a = x.xem(mau('#500002')); await ngu(20); await x.xem(mau('#500001')); await assert.rejects(a, /Đã dừng/);
});

test('kiểm lại tên và món sau khi dựng hình xong', async () => {
  const x = cham('luu2'); await x.xem(mau('#600002'));
  const a = x.luu({ ...mau('#600001'), ten: 'Trùng' }); await ngu(20); await x.luu({ ...mau('#600002'), ten: 'Trùng' }); await assert.rejects(a, /Đã có/); assert.equal(x.danhSach().length, 1);
  const { ma } = x.danhSach()[0], b = x.luu({ ...mau('#600003'), ma, ten: 'Trùng' }); await ngu(20); x.xoa(ma); await assert.rejects(b, /Không tìm thấy/); assert.ok(!existsSync(x.d(ma)));
  await Promise.allSettled([x.luu({ ...mau('#600002'), ten: 'Đôi' }), x.luu({ ...mau('#600002'), ten: 'đôi' })]); assert.equal(x.danhSach().length, 1);
  await assert.rejects(x.luu({ ...mau('#600002'), ten: 'hổ vằn lửa' }), /có sẵn/);
  const khac = Object.keys(BANG.boi_canh.loai), bc = (await x.luu({ nhom: 'boi_canh', loai: khac[0], ten: 'Nơi A' })).ma; await assert.rejects(x.luu({ nhom: 'boi_canh', loai: khac[1], ma: bc, ten: 'Nơi A' }), /Không đổi được loại/);
});

test('đổi bản app thì không tin ảnh cũ; lỗi dựng hình nói bằng tiếng Việt', async () => {
  const x = cham('ma'), k = x.khoa(docCongThuc(mau('#700001')));
  assert.match(k, /^[a-f0-9]{24}$/); assert.notEqual(k, x.khoa(docCongThuc({ ...LOAI, gia_tri: {} })));
  const { tepMaDung } = await import('../canh_nhanh.mjs'); for (const t of ['phong.py', 'chay_canh.py', 'tuy_chon_nv.json']) assert.ok(tepMaDung().some((f) => f.endsWith(t)), t);
  const py = path.join(GOC, 'py_hong.mjs'); writeFileSync(py, `#!${process.execPath}\nconsole.log('@@NTV {"loi":"RuntimeError: Failed to create GPU context","tai_canh":false}'); process.exit(3);\n`); chmodSync(py, 0o755);
  const cu = process.env.NTV_PYTHON; process.env.NTV_PYTHON = py;
  try { await assert.rejects(new Xuong({ thuMuc: path.join(GOC, 'ma') }).xem(mau('#700002')), (e) => /Bấm Xem thử lại/.test(e.message) && !/GPU|Runtime/.test(e.message)); } finally { process.env.NTV_PYTHON = cu; }
  assert.deepEqual(readdirSync(x.anhThu).filter((f) => f.startsWith('lam_')), []);
});

test('Claude sửa: giữ phần người dùng đã chỉnh', () => {
  const L = BANG.nhan_vat.loai.thu.truong, so = L.find((t) => t.kieu === 'so'), goc = docCongThuc({ ...LOAI, ten: 'Bông', tinh: 'hiền', gia_tri: { [MAU[1]]: '#00ff00', [so.ma]: so.max } });
  const r = docGoiY(JSON.stringify({ loai: 'thu', gia_tri: { [MAU[0]]: '#ffffff', [so.ma]: 'to' } }), goc, true);
  assert.equal(r.gia_tri[MAU[0]], '#ffffff'); assert.equal(r.gia_tri[MAU[1]], '#00ff00'); assert.equal(r.gia_tri[so.ma], so.max); assert.equal(r.ten, 'Bông');
  for (const g of ['null', '[]', '1']) assert.throws(() => docGoiY(`{"loai":"thu","gia_tri":${g}}`, goc, true), /đúng mẫu/);
});

test('claude --help hỏng một lần thì lần sau hỏi lại', async () => {
  const gia = path.join(GOC, 'claude_hut.mjs'), dem = path.join(GOC, 'hut'); writeFileSync(gia, `import { existsSync, writeFileSync } from 'node:fs';\nif (process.argv.includes('--help') && !existsSync(${JSON.stringify(dem)})) { writeFileSync(${JSON.stringify(dem)}, ''); process.exit(1); }\nawait import(${JSON.stringify(new URL('./claude_gia.mjs', import.meta.url).href)});\n`);
  const claude = () => ({ lenh: process.execPath, truoc: [gia] }), x = new Xuong({ thuMuc: path.join(GOC, 'hut_x'), claude }), d = { ...LOAI, mo_ta: 'chú gấu' };
  await assert.rejects(x.goiY(d), (e) => e.constructor.name === 'SaiYeuCau' && /chưa trả lời/.test(e.message)); assert.equal((await x.goiY(d)).loai, 'thu');
  await assert.rejects(x.goiY({ ...d, mo_ta: 'LOI' }), /bấm Để Claude tạo/);
});

test('nhắc tên món riêng khi kể chuyện và khi sửa phim', async () => {
  const x = cham('ten'), luu = async (d) => (await x.luu(d)).ma, gau = await luu({ ...LOAI, ten: 'Gấu Mật' }), pho = await luu({ nhom: 'boi_canh', loai: 'pho', ten: 'Phố Kẹo' }), dem = await luu({ nhom: 'boi_canh', loai: 'rung', ten: 'đêm' }), sua = await luu({ ...LOAI, ten: 'Rừng' });
  const { yc } = docYeuCau({ ...YC, boi_canh: 'tu_chon', prompt: 'Gấu Mật dạo Phố Kẹo trong rừng, ban đêm' }); assert.deepEqual(Object.keys(yc.rieng).sort(), [gau, pho].sort()); assert.ok(!(dem in yc.rieng) && !(sua in yc.rieng));
  const n = loiNhac({ id: 'abc123', ...yc }); assert.match(n, new RegExp(`Bối cảnh:.*"Phố Kẹo" thì bắt buộc dùng '${pho}'`)); assert.match(n, /Nhân vật:.*bắt buộc dùng đúng mã/);
  const h = new HangDoi(); h.keTiep = () => {}; const v = h.tao({ ...YC, nhan_vat: [{ ten: 'ho' }] }); v.trang_thai = 'xong'; writeFileSync(h.d(v.id, 'canh.py'), '# cảnh');
  const s = h.sua(v.id, { yeu_cau: 'Thêm Gấu Mật chạy phía sau, đổi sang Phố Kẹo' }), tep = JSON.parse(readFileSync(h.d(s.id, 'tu_tao.json'), 'utf8'));
  assert.deepEqual(Object.keys(tep).sort(), [gau, pho].sort()); assert.ok(loiNhac(s).includes(`mã '${gau}'`) && /được ưu tiên hơn mục Bối cảnh và Nhân vật/.test(loiNhac(s))); assert.ok(!existsSync(h.d(v.id, 'tu_tao.json')));
  s.trang_thai = 'xong'; await x.luu({ ...mau('#0000ff'), ma: gau, ten: 'Gấu Mật' }); const s2 = h.sua(s.id, { yeu_cau: 'Gấu Mật cười to hơn' }); assert.deepEqual(s2.rieng[gau], tep[gau], 'phim giữ bản nhân vật cũ');
});

test('Windows giữ tệp thoáng qua: vẫn ra hình, vẫn lưu, dọn lỗi không che kết quả', async () => {
  const { default: fs } = await import('node:fs'), { syncBuiltinESMExports } = await import('node:module'), that = { renameSync: fs.renameSync, rmSync: fs.rmSync }, giu = (ma) => Object.assign(new Error(ma), { code: ma }), roi = new Set(), x = cham('giu');
  fs.renameSync = (a, b) => { if (!roi.has(b)) { roi.add(b); throw giu('EPERM'); } return that.renameSync(a, b); };
  fs.rmSync = (f, o) => { if (path.basename(f).startsWith('lam_')) throw giu('EBUSY'); return that.rmSync(f, o); };
  syncBuiltinESMExports();
  try {
    const { ma } = await x.luu({ ...mau('#900001'), ten: 'Lì' }); assert.ok(existsSync(x.d(ma, 'anh.png'))); assert.ok(roi.size >= 3);
    fs.renameSync = (a, b) => { if (b.endsWith('cong_thuc.json')) throw giu('EIO'); return that.renameSync(a, b); }; syncBuiltinESMExports();
    writeFileSync(x.d(ma, 'anh.png'), 'cũ'); await assert.rejects(x.luu({ ...mau('#900002'), ma, ten: 'Lì' }), /EIO/); assert.equal(readFileSync(x.d(ma, 'anh.png'), 'utf8'), 'cũ', 'công thức chưa lưu thì ảnh giữ bản cũ'); assert.equal(x.lay(ma).gia_tri[MAU[0]], '#900001');
  } finally { Object.assign(fs, that); syncBuiltinESMExports(); for (const f of readdirSync(x.anhThu)) if (f.startsWith('lam_')) rmSync(path.join(x.anhThu, f), { recursive: true, force: true, maxRetries: 20, retryDelay: 250 }); }
});

test('hai cửa sổ cùng xem thử hai món: cửa sổ bị chen tự dựng lại sau, không báo "Đã dừng"', async () => {
  const x = cham('haicuaso'), a = new AbortController(), b = new AbortController(), mot = x.xem(mau('#710001'), a.signal); await ngu(20);
  const hai = x.xem(mau('#710002'), b.signal); assert.deepEqual([(await hai).khoa, (await mot).khoa], ['#710002', '#710001'].map((m) => x.khoa(docCongThuc(mau(m)))));
  const c = new AbortController(), ba = x.xem(mau('#710003'), c.signal); await ngu(20); const bon = x.xem(mau('#710004'), b.signal); await ngu(5); c.abort(); await assert.rejects(ba, /Đã dừng/); await bon; assert.equal(x.hinh, null); // trang tự bỏ thì thôi hẳn
});
