// Những gì màn Đang vẽ, Phân cảnh và Kho cần ở máy chủ: tệp giao diện, danh sách cú trước khi vẽ, ảnh khung đang vẽ, mã lỗi, tên cú, giọng của phim cũ, mở thư mục.
import test, { after, before } from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { chmodSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const T = path.dirname(fileURLToPath(import.meta.url)), GOC = mkdtempSync(path.join(tmpdir(), 'ntv giao diện ')), PY = path.join(GOC, 'py.mjs'), TD = path.join(T, 'trinh_duyet_gia.mjs');
Object.assign(process.env, { NTV_DU_AN: path.join(GOC, 'du_an'), NTV_TU_TAO: path.join(GOC, 'tu_tao'), NTV_KHO_AM: path.join(GOC, 'kho_am'), NTV_KHO_TN: path.join(GOC, 'kho_tn'), NTV_MOI_TRUONG: path.join(GOC, 'mt'), NTV_CLAUDE: path.join(T, 'claude_gia.mjs'), NTV_PYTHON: PY, PHIM_MAY_VE: 'CYCLES', NTV_KIEU_VE: 'nhanh', NTV_TRINH_DUYET: TD });
// Bộ dựng hình giả: hai cú máy; cảnh có chữ LOI thì báo lỗi trong cảnh, HONG_MAY thì hỏng vì máy. Đường Blender ghi từng khung như thật.
writeFileSync(PY, `#!/usr/bin/env node
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs'; import path from 'node:path';
const [, viec, canh, rong, cao, , ra] = process.argv.slice(2), d = path.dirname(canh), ma = readFileSync(canh, 'utf8'), bao = (x) => console.log('@@NTV ' + JSON.stringify(x)), dai = Number(viec === 'nhanh' ? process.argv[7] : ra);
if (ma.includes('LOI')) { bao({ loi: 'Dòng 3 của canh.py: NameError: x', tai_canh: true }); process.exit(3); }
if (process.env.THU_HONG_MAY) { console.error('RuntimeError: out of memory'); process.exit(1); }
const pc = { bia: 1.5, cu: [{ tu: 0, den: 1, anh: .5, may: 'Máy chạy theo', co: 'Toàn thân', ai: ['ho'], ke: 'Hổ đuổi theo Đom Đóm giữa phố' }, { tu: 1, den: 2, anh: 1.5, may: 'Máy đứng yên', co: 'Cận cảnh', ai: ['ho'] }], loi: [] };
if (viec === 'nhanh') {
  mkdirSync(ra, { recursive: true }); writeFileSync(path.join(ra, 'canh.json'), JSON.stringify({ phien_ban: 1, fps: 24, khung: 48, rong: 1, cao: 1, may: {}, dong: [] })); writeFileSync(path.join(ra, 'canh.bin'), Buffer.alloc(16));
  writeFileSync(path.join(ra, 'them.json'), JSON.stringify({ tieng: [], nhac: [], phan_canh: pc })); process.exit(0);
}
writeFileSync(path.join(d, 'phan_canh_tho.json'), JSON.stringify(pc)); bao({ buoc: 'render' }); mkdirSync(path.join(d, 'phim'), { recursive: true });
const png = Buffer.concat([Buffer.alloc(60, 7), Buffer.from([0, 0, 0, 0]), Buffer.from('IEND'), Buffer.alloc(4)]);
for (let i = 1; i <= 48; i++) { writeFileSync(path.join(d, 'phim', 'f_' + String(i).padStart(4, '0') + '.png'), png); await new Promise((r) => setTimeout(r, 40)); }
writeFileSync(path.join(d, 'phim.mp4'), 'x');
`); chmodSync(PY, 0o755); chmodSync(TD, 0o755);
const { taoServer, moCong, tepWeb } = await import('../server.mjs'), { HangDoi, tenCu } = await import('../viec.mjs'), { giaiThichLoi, maLoi } = await import('../claude.mjs'), { pngNho } = await import('../anh_nho.mjs');
const coFf = spawnSync('ffmpeg', ['-version']).status === 0, can = coFf ? {} : { skip: 'máy không có ffmpeg' };
let srv, goc; const mo = [], YC = { prompt: 'Hổ chạy trong rừng', boi_canh: 'rung', chat_luong: 'nhap', dai: 2, nhan_vat: [{ ten: 'ho' }], loi_thoai: [], phu_de: false };
const goi = async (d, than) => { const r = await fetch(goc + d, than === undefined ? {} : { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(than) }), b = Buffer.from(await r.arrayBuffer()); let j; try { j = JSON.parse(b); } catch { /* tệp */ } return { ma: r.status, b, j, kieu: r.headers.get('content-type') }; };
const viec = (id) => srv.hang.ds.get(id), xem = async (id) => (await goi('/api/trang-thai')).j.viec.find((v) => v.id === id);
const cho = async (f, noi) => { for (let i = 0; i < 700; i++) { const x = await f(); if (x) return x; await new Promise((r) => setTimeout(r, 30)); } throw new Error(`Chờ quá lâu: ${noi}`); };
const toi = (id, ...tt) => cho(() => tt.includes(viec(id).trang_thai) && viec(id), `${id} tới ${tt}`), tao = async (d = {}) => { const r = await goi('/api/viec', { ...YC, ...d }); assert.equal(r.ma, 201, r.b.toString()); return r.j.id; };
const voi = async (env, f) => { Object.assign(process.env, env); try { return await f(); } finally { for (const k of Object.keys(env)) delete process.env[k]; } };

before(async () => { srv = taoServer({ xemMoiTruong: async () => ({ muc: [], san: true }), moThuMuc: async (d) => { mo.push(d); } }); goc = `http://127.0.0.1:${(await moCong(srv, 22000 + (process.pid % 20000))).cong}`; });
after(async () => { await srv.hang.tat(); srv.close(); srv.closeAllConnections?.(); try { rmSync(GOC, { recursive: true, force: true, maxRetries: 20, retryDelay: 250 }); } catch { /* Windows còn giữ tệp tạm */ } });

test('tệp giao diện: đúng ba thư mục, tên phẳng, đúng loại; đường dẫn lạ không khớp', async () => {
  assert.deepEqual([tepWeb('/css/chung.css'), tepWeb('/js/api.js'), tepWeb('/hinh/nv-ho.webp'), tepWeb('/hinh/bc-rung.jpg')].map((x) => [path.basename(path.dirname(x[0])), path.basename(x[0]), x[1]]), [['css', 'chung.css', 'text/css; charset=utf-8'], ['js', 'api.js', 'text/javascript; charset=utf-8'], ['hinh', 'nv-ho.webp', 'image/webp'], ['hinh', 'bc-rung.jpg', 'image/jpeg']]);
  for (const x of ['/js/../server.mjs', '/js/..%2fserver.mjs', '/js/a/b.js', '/js/api.js.map', '/js/.a.js', '/js/API.js', '/js/a\\b.js', '/hinh/a.svg', '/web/api.js', '/js/api.js\n']) assert.equal(tepWeb(x), null, x);
  assert.equal((await goi('/js/khong_co.js')).ma, 404);
});

test('tên cú máy: hai đến bốn chữ, không cắt đôi tên riêng, không bỏ lửng', () => {
  assert.deepEqual(['Hổ đuổi theo Đom Đóm giữa phố', 'Hổ gầm, lao tới đuổi Đom Đóm', 'Lam Lam chạy cạnh Bác Buýt, hỏi đường', 'Sấu liếc quanh rồi thì thầm', 'Hổ phanh gấp, ngơ ngác'].map((ke) => tenCu({ ke })), ['Hổ đuổi', 'Hổ gầm', 'Lam Lam chạy', 'Sấu liếc quanh', 'Hổ phanh gấp']);
  assert.equal(tenCu({ co: 'Cận cảnh', ai: ['Hổ Vằn Lửa'] }), 'Cận cảnh Hổ Vằn Lửa'); assert.equal(tenCu({ ke: '…', co: 'Cảnh trống', ai: [] }), 'Cảnh trống');
});

test('mã lỗi của Claude đi đúng cặp với câu giải thích', () => {
  for (const [chu, ma, cau] of [['Not logged in · Please run /login', 'dang_nhap', /chưa đăng nhập/], ['Claude usage limit reached|1700000000', 'het_luot', /giới hạn/], ['issue with the selected model. It may not exist', 'model', /model/], ['API Error: 529 overloaded', 'mang', /quá tải/], ['fetch failed ENOTFOUND', 'mang', /mạng/], ['boom', 'dung', /dừng giữa chừng: boom/]]) { assert.equal(maLoi(chu), ma); assert.match(giaiThichLoi(chu), cau); }
});

test('ảnh nhỏ của khung: PNG đúng cỡ, đúng chiều, khung ghép từ nhiều khúc', can, async () => {
  const w = 1280, h = 720, b = Buffer.alloc(w * h * 4, 255); for (let i = 0; i < w * h; i++) { b[i * 4] = i < w * h / 2 ? 250 : 10; b[i * 4 + 1] = 90; b[i * 4 + 2] = 30; }
  const giai = async (lat) => { const f = path.join(GOC, 'n.png'), p = await pngNho([b.subarray(0, 1001), b.subarray(1001)], w, h, lat); writeFileSync(f, p); assert.deepEqual([p.readUInt32BE(16), p.readUInt32BE(20)], [640, 360]); return spawnSync('ffmpeg', ['-loglevel', 'error', '-i', f, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], { maxBuffer: 1e8 }).stdout; };
  assert.deepEqual([...(await giai(false)).subarray(0, 3)], [250, 90, 30]); assert.deepEqual([...(await giai(true)).subarray(0, 3)], [10, 90, 30]);
});

test('đang vẽ bằng máy vẽ nhanh: có danh sách cú và ảnh khung từ sớm, xong thì ảnh khung hết', can, async () => {
  await voi({ NTV_GIA: 'cham' }, async () => {
    const id = await tao(); const v = await cho(async () => { const x = await xem(id); return x.co_khung_nay && x; }, 'ảnh khung đang vẽ');
    assert.equal(v.trang_thai, 'render'); assert.equal(v.co_cu, true); assert.ok(!v.co_phan_canh, 'chưa có ảnh cú'); assert.ok(v.giay_viet >= 0);
    const pc = (await goi(`/api/viec/${id}/phan-canh`)).j; assert.deepEqual(pc.cu.map((c) => c.ten), ['Hổ đuổi', 'Cận cảnh Hổ Vằn Lửa']);
    const a = await goi(`/api/viec/${id}/khung-nay`); assert.deepEqual([a.ma, a.kieu, a.b.toString('latin1', 1, 4)], [200, 'image/png', 'PNG']);
    assert.equal((await goi('/api/viec/khongco123/khung-nay')).ma, 404);
    await toi(id, 'xong', 'loi'); assert.equal(viec(id).trang_thai, 'xong', viec(id).loi); assert.equal((await goi(`/api/viec/${id}/khung-nay`)).ma, 404); assert.equal((await xem(id)).co_khung_nay, undefined);
  });
});

test('hủy lúc đang vẽ: trạng thái đúng, ảnh khung hết, làm lại không gọi Claude nữa', can, async () => {
  const id = await voi({ NTV_GIA: 'cham' }, async () => { const id = await tao(); await cho(async () => (await xem(id)).co_khung_nay, 'ảnh khung'); await goi(`/api/viec/${id}/huy`, {}); await toi(id, 'huy'); return id; });
  assert.equal((await goi(`/api/viec/${id}/khung-nay`)).ma, 404); const v = await xem(id); assert.deepEqual([v.ma_loi, v.con_lai, v.co_canh, v.co_cu], [undefined, undefined, true, true]);
  const dem = () => readFileSync(path.join(process.env.NTV_DU_AN, 'goi.jsonl'), 'utf8').split(id).length, n = dem(); await goi(`/api/viec/${id}/lam-lai`, {}); await toi(id, 'xong', 'loi'); assert.equal(viec(id).trang_thai, 'xong'); assert.equal(dem(), n);
});

test('đường Blender cũng có danh sách cú và ảnh khung', async () => {
  await voi({ NTV_KIEU_VE: 'ky' }, async () => {
    const id = await tao(); await cho(async () => (await xem(id)).co_khung_nay, 'ảnh khung Blender'); assert.equal((await xem(id)).co_cu, true);
    assert.equal((await goi(`/api/viec/${id}/khung-nay`)).b.toString('latin1', 64, 68), 'IEND'); await toi(id, 'xong', 'loi'); assert.equal((await goi(`/api/viec/${id}/khung-nay`)).ma, 404);
  }); process.env.NTV_KIEU_VE = 'nhanh';
});

test('phim lỗi: mã lỗi, câu gốc; làm lại thì xóa dấu lỗi', async () => {
  const id = await tao({ prompt: 'CHUA_DANG_NHAP' }), v = await toi(id, 'loi'); assert.deepEqual([v.ma_loi, v.loi_ky_thuat, v.giay_viet], ['dang_nhap', 'Not logged in · Please run /login', undefined]); assert.match(v.loi, /chưa đăng nhập/);
  await goi(`/api/viec/${id}/lam-lai`, {}); assert.deepEqual([viec(id).loi, viec(id).ma_loi, viec(id).loi_ky_thuat], [undefined, undefined, undefined]); await toi(id, 'loi');
  assert.equal((await toi(await tao({ prompt: 'KHONG_VIET' }), 'loi')).ma_loi, 'khac');
  process.env.NTV_KIEU_VE = 'ky'; const canh = await toi(await tao({ prompt: 'x' }), 'xong', 'loi'); writeFileSync(srv.hang.d(canh.id, 'canh.py'), '# LOI'); rmSync(srv.hang.d(canh.id, 'phim.mp4')); await goi(`/api/viec/${canh.id}/ve-lai`, {});
  const c = await toi(canh.id, 'loi'); assert.equal(c.ma_loi, 'canh'); assert.match(c.loi_ky_thuat, /NameError/);
  await voi({ THU_HONG_MAY: '1' }, async () => { const m = await toi(await tao({ prompt: 'y' }), 'loi'); assert.equal(m.ma_loi, 've'); assert.match(m.loi_ky_thuat, /out of memory/); assert.doesNotMatch(m.loi, /memory|Error/); });
  process.env.NTV_KIEU_VE = 'nhanh';
  const tim = srv.hang.timClaude; srv.hang.timClaude = () => null; try { assert.equal((await toi(await tao(), 'loi')).ma_loi, 'chua_cai'); } finally { srv.hang.timClaude = tim; }
  await voi({ NTV_THU_TRONG_GB: '0.1' }, async () => assert.equal((await toi(await tao(), 'loi')).ma_loi, 'het_dia'));
});

test('tắt ngang lúc đang vẽ: mở lại là phim dở, không còn số giây hay ảnh khung cũ', () => {
  const id = '20260101000000abcdef', d = path.join(process.env.NTV_DU_AN, id); mkdirSync(d, { recursive: true }); writeFileSync(path.join(d, 'canh.py'), '#');
  writeFileSync(path.join(d, 'viec.json'), JSON.stringify({ id, tieu_de: 'x', prompt: 'x', trang_thai: 'render', may: 'NHANH', khung: 9, tong: 48, con_lai: 77, co_cu: true, dai: 2, chat_luong: 'nhap', nhan_vat: [], loi_thoai: [], tao_luc: 1, xep_luc: 1 }));
  const v = new HangDoi().danhSach().find((x) => x.id === id); assert.deepEqual([v.trang_thai, v.con_lai, v.co_khung_nay, v.co_cu], ['gian_doan', undefined, undefined, true]); rmSync(d, { recursive: true });
});

test('dùng lại giọng thu của phim cũ; tệp lạ bị từ chối', async () => {
  const w = Buffer.alloc(48, 1); w.write('RIFF', 0); w.write('WAVEfmt ', 8); w.writeUInt32LE(16, 16); w.writeUInt16LE(1, 20); w.writeUInt16LE(1, 22); w.writeUInt16LE(16, 34); w.write('data', 36);
  const a = await tao({ loi_thoai: [{ ai: 'ho', loi: 'Một' }, { ai: 'ho', loi: 'Hai', wav: w.toString('base64') }] }), tep = viec(a).loi_thoai[1].tep;
  const b = await tao({ loi_thoai: [{ ai: 'ho', loi: 'Ba', tu_phim: a, tep }] }); assert.deepEqual(readFileSync(srv.hang.d(b, 'giong_1.wav')), w); assert.ok(!('tu_phim' in viec(b).loi_thoai[0]));
  for (const x of [{ tu_phim: a, tep: '../viec.json' }, { tu_phim: a, tep: 'giong_9.wav' }, { tu_phim: '../x', tep }]) assert.ok((await goi('/api/viec', { ...YC, loi_thoai: [{ ai: 'ho', loi: 'x', ...x }] })).ma >= 400);
  for (const id of [a, b]) await toi(id, 'xong', 'loi');
});

test('mở thư mục: cả kho phim hoặc một phim theo mã, không nhận đường dẫn', async () => {
  const id = await tao(); assert.equal((await goi('/api/kho')).j.mo_thu_muc, true); mo.length = 0;
  assert.equal((await goi('/api/mo-thu-muc', {})).ma, 200); await goi('/api/mo-thu-muc', { id }); await goi(`/api/viec/${id}/mo-thu-muc`, {}); assert.deepEqual(mo, [srv.hang.goc, srv.hang.d(id), srv.hang.d(id)]);
  assert.equal((await goi('/api/mo-thu-muc', { id: '../..' })).ma, 404); assert.equal(mo.length, 3); await toi(id, 'xong', 'loi');
});

test('nhân vật tự tạo có ảnh tách nền; lưu lại mà không tách được thì bỏ ảnh cũ; bối cảnh thì không có', async () => {
  let tach = true; const cu = srv.xuong.ve, PNG = Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==', 'base64');
  srv.xuong.ve = async (_, anh, __, raTrong) => { writeFileSync(anh, PNG); if (raTrong && tach) writeFileSync(raTrong, PNG); };
  try {
    const luu = async (d) => { const r = await goi('/api/tu-tao/luu', d); assert.equal(r.ma, 201, r.b.toString()); return r.j.ma; }, nv = { nhom: 'nhan_vat', loai: 'thu', ten: 'Gấu Tách' }, a = await luu(nv), b = await luu({ nhom: 'boi_canh', loai: 'rung', ten: 'Rừng Thử' });
    const mon = async (ma) => [(await goi('/api/kho')).j.rieng.find((x) => x.ma === ma).anh_trong, (await goi('/api/kho-tn')).j.mon.find((x) => x.ma === ma).anh_trong];
    assert.deepEqual(await mon(a), [true, `/anh-rieng/${a}.trong.png`]); assert.deepEqual(await mon(b), [false, undefined]); assert.deepEqual((await goi(`/anh-rieng/${a}.trong.png`)).b, PNG);
    tach = false; const doi = Object.entries(srv.xuong.lay(a).gia_tri).find(([, v]) => typeof v === 'boolean'); await luu({ ...nv, ma: a, gia_tri: { [doi[0]]: !doi[1] } }); assert.deepEqual(await mon(a), [false, undefined]);
  } finally { srv.xuong.ve = cu; }
});

test('giao diện: mọi tệp trang nhắc tới đều được phục vụ, gói tải kèm đủ, nút xóa phim không gọi đường xóa hẳn', async () => {
  const W = path.join(T, '..', 'web'), doc = (...x) => readFileSync(path.join(W, ...x), 'utf8'), js = readdirSync(path.join(W, 'js')), css = readdirSync(path.join(W, 'css')), goiTai = readFileSync(path.join(T, '..', '..', 'dong_goi.py'), 'utf8');
  const tep = new Set(['/', '/logo.png', ...[...(doc('index.html') + doc('dang_mo.html')).matchAll(/(?:src|href)="([^"#]+)"/g)].map((m) => `/${m[1]}`), ...js.flatMap((f) => [...doc('js', f).matchAll(/from '\.\/([a-z_]+\.js)'/g)].map((m) => `/js/${m[1]}`)), ...js.flatMap((f) => [...doc('js', f).matchAll(/'(hinh\/[a-z0-9_-]+\.(?:webp|jpg))'/g)].map((m) => `/${m[1]}`)), ...css.flatMap((f) => [...doc('css', f).matchAll(/url\(\.\.\/([^)]+)\)/g)].map((m) => `/${m[1]}`))]);
  assert.ok(tep.size > 40); for (const x of tep) assert.equal((await goi(x)).ma, 200, x);
  for (const f of js) assert.ok(tep.has(`/js/${f}`), `${f} không ai dùng`);
  for (const [d, ds] of [['js', js], ['css', css]]) for (const f of ds) assert.ok(new RegExp(`app/web/${d}/\\{t\\}[^\\n]*"${f.split('.')[0]}"`).test(goiTai), f);
  const { j: kho } = await goi('/api/kho'); for (const m of [...kho.thu, ...kho.xe]) assert.equal((await goi(`/hinh/nv-${m.ma}.webp`)).ma, 200, m.ma); for (const m of Object.keys(kho.hieu_ung)) assert.equal((await goi(`/hinh/hu-${m}.jpg`)).ma, 200, m);
  assert.doesNotMatch(doc('js', 'api.js'), /viec\/\$\{id\}\/xoa/);
});

test('trang Phân cảnh: phim lỗi, đã dừng hay dở dang mà chưa có bảng thì nói đúng lý do, không đổ cho bản app cũ', () => {
  const ma = readFileSync(path.join(T, '../web/js/phan_canh.js'), 'utf8'), m = /const DUNG = \{(.*?)\};/.exec(ma)[1];
  for (const t of ['loi', 'huy', 'gian_doan']) assert.match(m, new RegExp(`\\b${t}: '`));
  assert.ok(ma.indexOf('DUNG[v.trang_thai]') < ma.indexOf('Phim này chưa có bảng phân cảnh'), 'phải xét trạng thái trước câu nói về phim cũ');
});

test('Thư viện: bấm tên phim cũng mở phim; màn hẹp: chữ trên màn chiếu chừa chỗ cho nhân vật đứng bên phải', () => {
  const doc = (f) => readFileSync(path.join(T, '../web', f), 'utf8');
  assert.match(doc('js/thu_vien.js'), /el\('h2', \{ title: tenPhim\(v\), onclick: \(\) => \(chonNhieu \? doi\(\) : moChieu\(v\.id\)\) \}/);
  assert.match(doc('css/man_hep.css'), /\.man \.ten\{padding:34px 74px 10px 14px\}/);
});

test('ảnh các xe có sẵn: webp có nền trong, đủ nét, không nặng', () => {
  for (const t of ['dom_dom', 'lam_lam', 'bac_buyt', 'cuu_hoa', 'ben_ut', 'gio', 'xe_may', 'xe_dap', 'canh_sat', 'cuu_thuong', 'may_xuc', 'tau_hoa', 'may_bay', 'thuyen']) {
    const b = readFileSync(path.join(T, '../web/hinh', `nv-${t}.webp`)); assert.equal(b.toString('latin1', 0, 4) + b.toString('latin1', 8, 16), 'RIFFWEBPVP8X', t);
    assert.ok(b[20] & 0x10, `${t} phải có nền trong`); assert.ok(b.readUIntLE(24, 3) + 1 >= (/^xe_/.test(t) ? 300 : 400) && b.readUIntLE(24, 3) + 1 <= 560, t); assert.ok(b.length < 70e3, t);
  }
});

test('thả tệp ở ngăn nào cũng vào đúng kho; câu báo lỗi gọi đúng tên ô có thật trên trang', async () => {
  const doc = (f) => readFileSync(path.join(T, '../web/js', f), 'utf8'), m = /const laAm = (.+);\r?\n/.exec(doc('kho.js')); assert.ok(m, 'kho.js có laAm');
  const laAm = new Function(`return ${m[1]}`)();
  for (const [ten, ngan, la] of [['Nhạc vui.MP3', 'do_vat', true], ['còi.wma', 'nhan_vat', true], ['quay.mp4', 'am_thanh', true], ['Biển.png', 'am_thanh', false], ['Xe.glb', 'am_thanh', false], ['gói.ntv', 'am_thanh', false], ['ghi chú.docx', 'do_vat', false]]) assert.equal(laAm(ten, ngan), la, ten);
  const { giaiThichLoi } = await import('../claude.mjs'), o = /ô “([^”]+)”/.exec(giaiThichLoi('model not found', 'Để Claude tạo'))[1]; assert.ok(doc('tuy_chon.js').includes(`'${o}'`), o);
});
