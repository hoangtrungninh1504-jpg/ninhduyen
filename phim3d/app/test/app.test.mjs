import test, { after, before } from 'node:test';
import assert from 'node:assert/strict';
import http from 'node:http';
import { chmodSync, existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { CHAT_LUONG } from '../kho.mjs';

const T = path.dirname(fileURLToPath(import.meta.url)), GOC = mkdtempSync(path.join(tmpdir(), 'ntv phim ')); // có dấu cách như đường dẫn Windows
Object.assign(process.env, { NTV_DU_AN: path.join(GOC, 'du_an'), NTV_TU_TAO: path.join(GOC, 'tu_tao'), NTV_KHO_AM: path.join(GOC, 'kho_am'), NTV_KHO_TN: path.join(GOC, 'kho_tn'), NTV_CLAUDE: path.join(T, 'claude_gia.mjs'), NTV_PYTHON: path.join(T, 've_gia.mjs'), PHIM_MAY_VE: 'CYCLES', NTV_KIEU_VE: 'ky', NTV_TRINH_DUYET: path.join(GOC, 'khong_co') });
chmodSync(process.env.NTV_PYTHON, 0o755);
const { taoServer, moCong, duocPhep } = await import('../server.mjs');
const { HangDoi, giayKhung } = await import('../viec.mjs');
const { giaiCmd, timClaude, thamSoClaude, docSuKien, giaiThichLoi } = await import('../claude.mjs');
const { chonModel, docYeuCau, laWav16, loiNhac } = await import('../kho.mjs');
const { envClaude, themPath } = await import('../moi_truong.mjs');

let srv, cong;
const YC = { prompt: 'Hổ chạy trong rừng', boi_canh: 'rung', chat_luong: 'nhap', dai: 2, nhan_vat: [{ ten: 'ho' }], loi_thoai: [] };
/** Gửi yêu cầu thô để tự đặt Host, Origin và đường dẫn chưa chuẩn hóa. */
const goi = (duong, { than, dau = {}, method } = {}) => new Promise((ok, hong) => {
  const q = http.request({ host: '127.0.0.1', port: cong, path: duong, method: method ?? (than === undefined ? 'GET' : 'POST'), headers: { host: `127.0.0.1:${cong}`, ...(than === undefined ? {} : { 'content-type': 'application/json' }), ...dau } }, (s) => { const b = []; s.on('data', (c) => b.push(c)).on('end', () => { const t = Buffer.concat(b); let j; try { j = JSON.parse(t); } catch { /* không phải JSON */ } ok({ ma: s.statusCode, dau: s.headers, t, j }); }); });
  q.on('error', hong); q.end(than === undefined ? undefined : typeof than === 'string' ? than : JSON.stringify(than));
});
const cho = async (f, noi = 'điều kiện') => { for (let i = 0; i < 300; i++) { const x = await f(); if (x) return x; await new Promise((r) => setTimeout(r, 40)); } throw new Error(`Chờ quá lâu: ${noi}`); };
const viec = (id) => srv.hang.ds.get(id);
const toi = (id, ...tt) => cho(() => tt.includes(viec(id).trang_thai) && viec(id), `${id} tới ${tt}, đang ${viec(id).trang_thai} ${viec(id).loi ?? ''}`);
const tao = async (doi = {}) => { const r = await goi('/api/viec', { than: { ...YC, ...doi } }); assert.equal(r.ma, 201, r.t.toString()); return r.j.id; };
const nhatKy = (id) => readFileSync(path.join(process.env.NTV_DU_AN, 'goi.jsonl'), 'utf8').trim().split('\n').map((l) => JSON.parse(l)).filter((x) => x.p.includes(id));
const wav = (kieu = 1, bit = 16) => { const b = Buffer.alloc(48); b.write('RIFF', 0); b.write('WAVEfmt ', 8); b.writeUInt32LE(16, 16); b.writeUInt16LE(kieu, 20); b.writeUInt16LE(1, 22); b.writeUInt16LE(bit, 34); b.write('data', 36); return b; };

before(async () => { srv = taoServer({ xemMoiTruong: async () => ({ muc: [], san: true }), cai: async () => { throw new Error('thiếu mạng'); } }); cong = (await moCong(srv, 20000 + (process.pid % 20000))).cong; });
after(async () => { await srv.hang.tat(); srv.close(); srv.closeAllConnections?.(); try { rmSync(GOC, { recursive: true, force: true, maxRetries: 20, retryDelay: 250 }); } catch { /* Windows còn giữ tệp tạm */ } });

test('sửa phim: góp ý chung thì cho dựng lại, chỉ một chỗ thì giữ phần còn lại; thoại quá dài thì nhắc cách xếp; quá mức thì báo chứ không cắt', async () => {
  const { docYeuCau: doc, loiNhac: nhac, giayNoi, coHinh } = await import('../kho.mjs'), yc = { prompt: 'x', boi_canh: 'rung', chat_luong: 'nhap', dai: 6, nhan_vat: [{ ten: 'ho' }], loi_thoai: [] }, y = (t) => ({ ...doc({ ...yc, ...t }).yc, id: 'abcdef1' });
  assert.match(nhac({ ...y(), yeu_cau: 'phim nhạt quá' }), /Phân cảnh lại như một đạo diễn/); for (const t of [{ yeu_cau: 'x', tu: 1, den: 2 }, { yeu_cau: 'Chỉ sửa cú máy số 2, từ' }]) assert.doesNotMatch(nhac({ ...y(), ...t }), /Phân cảnh lại như/);
  const cau = { ai: 'ho', loi: 'một hai ba bốn năm sáu bảy tám chín mười, mười một mười hai mười ba.' }; assert.ok(Math.abs(giayNoi(cau.loi) - 4.14) < .05); assert.doesNotMatch(nhac(y({ loi_thoai: [cau] })), /Lời thoại này cần/); assert.match(nhac(y({ loi_thoai: [cau, cau] })), /cần khoảng 9 giây mà cảnh chỉ dài 6 giây/);
  assert.throws(() => doc({ ...yc, prompt: 'a'.repeat(6001) }), /6000 chữ cái, đang có 6001/); assert.throws(() => doc({ ...yc, loi_thoai: Array(15).fill(cau) }), /12 câu thoại, đang có 15/); assert.equal(doc({ ...yc, dai: 40, loi_thoai: Array(15).fill(cau) }).yc.loi_thoai.length, 15);
  assert.deepEqual([coHinh({ chat_luong: 'nhap', nhap_net: true, ti_le: 'doc' }).slice(0, 2), coHinh({ chat_luong: 'nhap' }).slice(0, 2), coHinh({ chat_luong: 'dep', nhap_net: true }).slice(0, 2)], [[720, 1280], [640, 360], [1920, 1080]]);
});

test('bản nháp nét hơn chỉ bật khi phim nháp gần nhất vẽ nhanh bằng card thật', async () => {
  const { HangDoi } = await import('../viec.mjs'), h = Object.create(HangDoi.prototype), v = (t) => { h.ds = new Map([['a', { trang_thai: 'xong', may: 'NHANH', chat_luong: 'nhap', xong_luc: 1, phan_mem: false, giay_khung: .03, ...t }]]); return h.nhapNet(); };
  assert.deepEqual([v(), v({ phan_mem: true }), v({ phan_mem: undefined }), v({ giay_khung: .1 }), v({ nhap_net: true, giay_khung: .1 }), v({ nhap_net: true, giay_khung: .3 }), v({ may: 'CYCLES' })], [true, false, false, false, true, false, false]);
});

test('thứ app không có: lời nhắc đòi Claude ghi ra, app đọc được và giữ theo phim', async () => {
  const { docThay } = await import('../claude.mjs');
  assert.deepEqual(docThay('Rùa bơi.\n\n- **THAY: “thú mỏ vịt” => vịt vàng.**\n`THAY: xe ngựa -> bỏ`\nTHAY: Xe ngựa => xe bò'), { chu: 'Rùa bơi.', thay: [{ goc: 'thú mỏ vịt', dung: 'vịt vàng' }, { goc: 'xe ngựa', dung: '' }] });
  assert.deepEqual(docThay('Tôi thay áo: đỏ => xanh.'), { chu: 'Tôi thay áo: đỏ => xanh.', thay: [] }); assert.deepEqual(docThay(undefined), { chu: '', thay: [] });
  const id = await tao({ prompt: 'CO_THAY thú mỏ vịt ngồi khinh khí cầu' }), v = await toi(id, 'xong', 'loi'), thay = [{ goc: 'thú mỏ vịt', dung: 'vịt vàng' }, { goc: 'khinh khí cầu', dung: '' }];
  assert.equal(v.ghi_chu, 'Hổ chạy qua rừng.'); assert.deepEqual(v.da_thay, thay); assert.match(nhatKy(id)[0].p, /`THAY: thứ trong lời kể => thứ đã dùng`/);
  assert.deepEqual((await goi('/api/trang-thai')).j.viec.find((x) => x.id === id).da_thay, thay, 'trang web nhận được');
  const s = await goi(`/api/viec/${id}/sua`, { than: { yeu_cau: 'nhanh hơn' } }), moi = await toi(s.j.id, 'xong', 'loi');
  assert.match(nhatKy(s.j.id).at(-1).p, /Bản trước đang thay: thú mỏ vịt => vịt vàng; khinh khí cầu => bỏ/); assert.equal(moi.da_thay, undefined, 'bản sửa không còn thay thì thôi báo');
});

test('luồng việc: Claude viết, app dựng, xem và tải được phim', async () => {
  const id = await tao(), v = await toi(id, 'xong', 'loi');
  assert.equal(v.trang_thai, 'xong', v.loi);
  assert.equal(v.khung, 48); assert.equal(v.ghi_chu, 'Hổ chạy qua rừng.');
  assert.ok(!existsSync(srv.hang.d(id, 'phim')), 'dọn khung sau khi ghép');
  const [g] = nhatKy(id);
  assert.ok(g.p.includes('Hổ chạy trong rừng') && !g.ts.join(' ').includes('Hổ'), 'prompt chỉ đi qua stdin');
  const m = await goi(`/api/viec/${id}/phim`, { dau: { range: 'bytes=2-4' } });
  assert.deepEqual([m.ma, m.t.toString(), m.dau['content-range']], [206, '234', 'bytes 2-4/10']);
  assert.equal((await goi(`/api/viec/${id}/phim`, { dau: { range: 'bytes=99-' } })).ma, 416);
  await goi(`/api/viec/${id}/doi-ten`, { than: { ten: 'Hổ: "phá" / rừng' } });
  const t = await goi(`/api/viec/${id}/tai`);
  assert.match(t.dau['content-disposition'], /filename\*=UTF-8''H%E1%BB%95/); assert.doesNotMatch(t.dau['content-disposition'], /%2F|%3A/);
  assert.match((await goi(`/api/viec/${id}/kich-ban`)).j.ma, /cảnh/);
  const ds = (await goi('/api/trang-thai')).j.viec.find((x) => x.id === id);
  assert.ok(ds.co_bia && !('phien' in ds));
});

test('sửa cảnh: bản mới, cùng phiên Claude, giữ phim cũ; phiên mất thì mở phiên mới', async () => {
  const id = await tao(); await toi(id, 'xong');
  const r = await goi(`/api/viec/${id}/sua`, { than: { yeu_cau: 'gầm to hơn' } }); await toi(r.j.id, 'xong');
  const [g] = nhatKy(r.j.id);
  assert.equal(g.ts[g.ts.indexOf('--resume') + 1], '11111111-2222-4333-8444-555555555555');
  assert.ok(g.p.includes('gầm to hơn')); assert.equal(viec(id).trang_thai, 'xong');
  const r2 = await goi(`/api/viec/${id}/sua`, { than: { yeu_cau: 'MAT_PHIEN' } }); await toi(r2.j.id, 'xong');
  assert.deepEqual(nhatKy(r2.j.id).map((x) => x.ts.includes('--resume')), [true, false]);
});

test('chọn model: truyền đúng cờ, ghi lại model đã viết, sửa cảnh đổi được model', async () => {
  const co = (g) => (g.ts.includes('--model') ? g.ts[g.ts.indexOf('--model') + 1] : null);
  const a = await tao({ model: 'claude-opus-5-6' }), v = await toi(a, 'xong');
  assert.equal(co(nhatKy(a)[0]), 'claude-opus-5-6'); assert.equal(v.model_that, 'claude-opus-5-6');
  const r = await goi(`/api/viec/${a}/sua`, { than: { yeu_cau: 'x', model: 'claude-haiku-5-5' } }); await toi(r.j.id, 'xong'); assert.equal(co(nhatKy(r.j.id)[0]), 'claude-haiku-5-5');
  const r2 = await goi(`/api/viec/${a}/sua`, { than: { yeu_cau: 'y' } }); await toi(r2.j.id, 'xong'); assert.equal(co(nhatKy(r2.j.id)[0]), 'claude-opus-5-6', 'không chọn thì giữ model cũ');
  const m = await tao({ model: 'mac_dinh' }); await toi(m, 'xong'); assert.equal(co(nhatKy(m)[0]), null);
  assert.equal((await goi('/api/viec', { than: { ...YC, model: '--x' } })).ma, 400);
  const t = await tao(); await toi(t, 'xong'); assert.equal(co(nhatKy(t)[0]), 'claude-sonnet-5-6', 'tự động: cảnh ngắn một nhân vật');
  const l = await tao({ prompt: 'CANH_LOI' }); await toi(l, 'xong'); assert.deepEqual(nhatKy(l).map(co), ['claude-sonnet-5-6', 'claude-opus-5-6'], 'cảnh lỗi thì lên một bậc');
  const k = await tao({ prompt: 'KHONG_CO_MODEL' }); await toi(k, 'xong'); assert.deepEqual(nhatKy(k).map(co), ['claude-sonnet-5-6', 'claude-sonnet-5-5', null], 'tài khoản không có model thì dùng model của máy');
});

test('tự động chọn model theo độ khó', () => {
  const m = (doi, tc) => chonModel({ model: 'tu_dong', prompt: 'Hổ gầm', dai: 4, nhan_vat: [{ ten: 'ho' }], loi_thoai: [], ...doi }, tc).model;
  assert.equal(m({}), 'claude-sonnet-5-6', 'lời tả ngắn vẫn không dùng model nhẹ nhất'); assert.equal(m({ nhan_vat: [] }), 'claude-sonnet-5-6', 'để Claude tự chọn nhân vật');
  assert.equal(m({ yeu_cau: 'gầm to hơn' }), 'claude-sonnet-5-6'); assert.equal(m({ dai: 15 }), 'claude-opus-5-6');
  assert.equal(m({ dai: 15, nhan_vat: [{ ten: 'ho' }, { ten: 'ben_ut', cuoi: 'te' }] }), 'claude-opus-5-6');
  assert.equal(m({ prompt: 'x'.repeat(700) }), 'claude-opus-5-6'); assert.equal(m({}, { loi: 'x', truoc: 'claude-opus-5-6' }), 'claude-opus-5-6');
});

test('xuất bản đẹp dùng lại cảnh, không gọi Claude', async () => {
  const id = await tao(); await toi(id, 'xong');
  const r = await goi(`/api/viec/${id}/ban-dep`, { than: {} }), v = await toi(r.j.id, 'xong');
  assert.equal(v.chat_luong, 'dep');
  assert.equal((await goi(`/api/viec/${id}/ban-dep`, { than: { chat_luong: 'nhap' } })).ma ?? 400, 400);
  const k4 = await goi(`/api/viec/${id}/ban-dep`, { than: { chat_luong: '4k' } }); assert.equal((await toi(k4.j.id, 'xong')).chat_luong, '4k');
  for (const c of Object.values(CHAT_LUONG).filter((c) => c.ten !== 'Nháp nhanh')) assert.ok(c.cao >= 1080 && c.rong * 9 === c.cao * 16); assert.equal(nhatKy(r.j.id).length, 0);
});

test('mỗi lần một việc; hủy việc đang chờ và đang chạy, rồi làm lại', async () => {
  const a = await tao({ prompt: 'LAM_LAU' }), b = await tao();
  await cho(() => viec(a).buoc === 'Đang dựng một ảnh xem thử', 'bước xem thử');
  assert.equal(viec(b).trang_thai, 'cho');
  assert.equal((await goi(`/api/viec/${a}/xoa`, { than: {} })).ma, 400, 'không xóa việc đang chạy');
  await goi(`/api/viec/${b}/huy`, { than: {} }); assert.equal(viec(b).trang_thai, 'huy');
  await goi(`/api/viec/${a}/huy`, { than: {} }); await toi(a, 'huy');
  await goi(`/api/viec/${b}/lam-lai`, { than: {} }); await toi(b, 'xong');
  assert.equal((await goi(`/api/viec/${b}/lam-lai`, { than: {} })).ma, 400);
});

test('hủy lúc dựng rồi làm lại: không gọi lại Claude, chỉ dựng khung còn thiếu, bỏ khung hỏng', async () => {
  const id = await tao({ prompt: 'CHAM' });
  await cho(() => viec(id).khung >= 5, '5 khung'); await goi(`/api/viec/${id}/huy`, { than: {} }); await toi(id, 'huy');
  const co = readdirSync(srv.hang.d(id, 'phim')).length; assert.ok(co >= 5 && co < 48);
  writeFileSync(srv.hang.d(id, 'phim', 'f_0002.png'), 'dở dang');
  await goi(`/api/viec/${id}/lam-lai`, { than: {} }); await toi(id, 'xong');
  const ve = readFileSync(srv.hang.d(id, 've.log'), 'utf8').trim().split('\n').map(Number);
  // Hủy đúng lúc bản giả vừa ghi ảnh mà chưa kịp ghi nhật ký thì thiếu một dòng, nên cho lệch một.
  assert.ok(ve.length >= 48 && ve.length <= 50, `${ve.length} lần vẽ`); assert.equal(ve.filter((x) => x === 2).length, 2); assert.equal(nhatKy(id).length, 1);
});

test('lỗi: chưa đăng nhập, không viết cảnh, cảnh lỗi được Claude sửa một lần', async () => {
  const a = await tao({ prompt: 'CHUA_DANG_NHAP' }), b = await tao({ prompt: 'KHONG_VIET' }), c = await tao({ prompt: 'CANH_LOI' });
  assert.match((await toi(a, 'loi', 'xong')).loi, /chưa đăng nhập/); assert.match((await toi(b, 'loi', 'xong')).loi, /chưa viết được cảnh/);
  await toi(c, 'xong'); assert.match(nhatKy(c)[1].p, /<loi>\nDòng 3 của canh\.py/);
});

test('mở lại app: việc dở thành gián đoạn, làm tiếp được', async () => {
  const d = path.join(GOC, 'mo_lai'), id = '20260101000000abcdef'; mkdirSync(path.join(d, id), { recursive: true }); mkdirSync(path.join(d, 'thu-muc-la'));
  writeFileSync(path.join(d, id, 'viec.json'), JSON.stringify({ ...YC, id, tieu_de: 'x', trang_thai: 'render', canh_xong: true, tao_luc: 1 })); writeFileSync(path.join(d, id, 'canh.py'), '# cảnh');
  const h = new HangDoi({ thuMuc: d }); assert.equal(h.ds.size, 1); assert.equal(h.ds.get(id).trang_thai, 'gian_doan');
  h.lamLai(id); await cho(() => h.ds.get(id).trang_thai === 'xong', 'làm tiếp');
});

test('xóa đúng thư mục của phim', async () => {
  const id = await tao(); await toi(id, 'xong'); await goi(`/api/viec/${id}/xoa`, { than: {} });
  assert.ok(!existsSync(srv.hang.d(id)) && existsSync(process.env.NTV_DU_AN)); assert.equal((await goi(`/api/viec/${id}/phim`)).ma, 404);
});

test('chặn đường dẫn thoát ra ngoài', async () => {
  for (const u of ['/../server.mjs', '/%2e%2e/server.mjs', '/phong/../../server.mjs', '/phong/..%2f..%2fserver.woff2', '/anh/../../nguon/phim.png', '/anh/..%2fho.png', '/api/viec/../phim', '/api/viec/..%2f..%2fapp/phim', '/api/viec/......../kich-ban', '/app.js/../../server.mjs', '/constructor', '//etc/passwd', '/..\\server.mjs']) assert.equal((await goi(u)).ma, 404, u);
  assert.equal((await goi('/api/viec/..%5C..%5Cx/xoa', { than: {} })).ma, 404);
  assert.throws(() => srv.hang.xoa('..'), /Không tìm thấy/);
});

test('chỉ nhận Host và Origin của chính app', async () => {
  const than = {};
  for (const dau of [{ host: 'evil.com' }, { host: `evil.com:${cong}` }, { host: '127.0.0.1' }, { host: `127.0.0.1:${cong + 1}` }, { origin: 'http://evil.com' }, { origin: 'null' }, { origin: `http://localhost:${cong}` }, { 'sec-fetch-site': 'cross-site' }]) assert.equal((await goi('/api/kiem-tra', { than, dau })).ma, 403, JSON.stringify(dau));
  assert.equal((await goi('/api/kiem-tra', { than, dau: { origin: `http://127.0.0.1:${cong}`, 'sec-fetch-site': 'same-origin' } })).ma, 202);
  assert.ok(duocPhep({ host: 'localhost:4173' }, 4173)); assert.ok(!duocPhep({}, 4173));
  assert.equal((await goi('/api/viec', { than: '{}', dau: { 'content-type': 'text/plain' } })).ma, 415);
  assert.equal((await goi('/api/viec', { than: '{hỏng' })).ma, 400); assert.equal((await goi('/api/viec', { method: 'PUT' })).ma, 405);
  assert.equal(srv.address().address, '127.0.0.1');
});

test('kiểm tra yêu cầu người dùng gửi', () => {
  const sai = (doi, re) => assert.throws(() => docYeuCau({ ...YC, ...doi }), re);
  sai({ prompt: '  ' }, /viết vài dòng/); sai({ dai: 1 }, /Độ dài/); sai({ dai: '2; rm' }, /Độ dài/); sai({ boi_canh: 'constructor' }, /Bối cảnh/); sai({ nhan_vat: [{ ten: '__proto__' }] }, /không có trong kho/);
  sai({ nhan_vat: [{ ten: 'ho' }, { ten: 'gio', cuoi: 'ho' }] }, /hai lần/); sai({ nhan_vat: [{ ten: 'ho', cuoi: 'te' }] }, /ngồi lên xe/); sai({ loi_thoai: [{ ai: 'te', loi: 'x' }] }, /chưa được chọn/);
  sai({ loi_thoai: [{ loi: 'x', wav: Buffer.from('MP3').toString('base64') }] }, /WAV/);
  assert.ok(laWav16(wav()) && !laWav16(wav(3, 32)) && !laWav16(wav(1, 24)) && !laWav16(Buffer.alloc(3)));
  const { yc, giong } = docYeuCau({ ...YC, nhan_vat: [{ ten: 'cuu_hoa', cuoi: 'soi' }], loi_thoai: [{ ai: 'soi', loi: 'Chạy!', wav: wav().toString('base64') }, { loi: '' }] });
  assert.equal(giong.length, 1); assert.equal(yc.loi_thoai.length, 1);
  const p = loiNhac({ ...yc, id: 'abcdef1' }); assert.ok(p.includes("p.them(('soi', 'cuu_hoa'), ...)") && p.includes("noi_theo_tieng(t, 'giong_1.wav')"));
});

const HELP = '  --allowedTools, --allowed-tools <tools...>\n  --output-format <f>\n  --permission-mode <mode> (choices: "dontAsk")\n  --restricted  r\n  --strict-mcp-config  s\n  --tools <t...>\n  -r, --resume [value]';
test('quyền của Claude hẹp, không bao giờ bỏ qua hỏi quyền', () => {
  const t = thamSoClaude('abc123', { help: HELP, phien: '11111111-2222-4333-8444-555555555555' });
  assert.deepEqual(t.slice(0, 4), ['-p', '--output-format', 'stream-json', '--verbose']);
  assert.deepEqual(t.slice(t.indexOf('--allowedTools') + 1, t.indexOf('--resume')), ['Read(./**)', 'Edit(./du_an/abc123/canh.py)', 'Bash(node app/xem_thu.mjs abc123 *)', 'PowerShell(node app/xem_thu.mjs abc123 *)']);
  // quyền './...' chỉ đúng khi lệnh chạy ở thư mục app: Claude gõ cd thì phải được đưa về, không thì canh.py bị từ chối ghi
  assert.equal(envClaude().CLAUDE_BASH_MAINTAIN_PROJECT_WORKING_DIR, '1');
  assert.ok(!t.join(' ').includes('dangerously')); assert.equal(t[t.indexOf('--permission-mode') + 1], 'dontAsk');
  assert.ok(!thamSoClaude('abc123', { help: HELP, phien: '--x; rm' }).includes('--resume'));
  assert.ok(!thamSoClaude('abc123', { help: '--allowedTools x\n--output-format\n--permission-mode m' }).includes('--restricted'), 'bản cũ không có cờ thì không truyền');
  assert.throws(() => thamSoClaude('../x', { help: HELP })); assert.throws(() => thamSoClaude('abc123', { help: '' }), /claude update/);
  for (const f of ['server.mjs', 'viec.mjs', 'claude.mjs', 'moi_truong.mjs', 've_nhanh.mjs', 'canh_nhanh.mjs']) assert.ok(!/dangerously-skip|shell: true/.test(readFileSync(path.join(T, '..', f), 'utf8')), f);
});

test('Claude chỉ mở được phim đang làm trong du_an, không mở phim khác', () => {
  const id = '20270101070104cf1b6e', H = `${HELP}\n  --disallowedTools, --disallowed-tools <tools...>`;
  const cam = (viec) => { const t = thamSoClaude(viec, { help: H }), i = t.indexOf('--disallowedTools'); assert.ok(i > t.indexOf('--allowedTools')); return t.slice(i + 1); };
  // cùng cách so tên của Claude Code: [..] là một chữ trong danh sách, * là phần còn lại của tên thư mục; [^x], [!x] nó không hiểu là "khác x"
  const chan = (ds, ten) => ds.some((l) => { const m = /^Read\(\.\/du_an\/(.*)\/\*\*\)$/.exec(l); return m && new RegExp(`^${m[1].replaceAll('*', '.*')}$`).test(ten); });
  for (const viec of [id, `${id}c0002`]) {
    const ds = cam(viec); assert.ok(!chan(ds, id), 'phim đang làm, cả các chương của nó, vẫn đọc được');
    for (const khac of ['20270101073851945771', '20270101070104cf1b6f', '20270101070104cf1b7e', '20261231235959abcdef', '30270101070104cf1b6e']) assert.ok(chan(ds, khac), khac);
    assert.ok(!/\[[\^!]/.test(ds.join(' '))); assert.ok(ds.every((l) => /^(Read\(\.\/du_an\/.+\/\*\*|(Bash|PowerShell)\(\* .+)\)$/.test(l)), 'không cấm nhầm tài liệu trong app');
    for (const l of ['Bash(* du_an)', 'Bash(* du_an/\\**)', 'Bash(* -r* .)', 'PowerShell(* du_an)']) assert.ok(ds.includes(l), l);
    assert.ok(ds.join(' ').length < 4000, 'dòng lệnh Windows có hạn');
  }
  assert.ok(!thamSoClaude(id, { help: HELP }).includes('--disallowedTools'), 'bản Claude cũ không có cờ thì không truyền');
});

test('Windows: claude.cmd được đổi thành chương trình thật, không qua cmd.exe', () => {
  const NPM = 'C:\\Users\\Ninh Duyên & Co\\AppData\\Roaming\\npm', cmd = `${NPM}\\claude.cmd`, js = `${NPM}\\node_modules\\@anthropic-ai\\claude-code\\cli.js`, exe = `${NPM}\\node_modules\\@anthropic-ai\\claude-code\\bin\\claude.exe`;
  const cu = '@ECHO off\r\nSETLOCAL\r\nIF EXIST "%dp0%\\node.exe" (\r\n  SET "_prog=%dp0%\\node.exe"\r\n) ELSE (\r\n  SET "_prog=node"\r\n)\r\nendLocal & goto #_undefined_# 2>NUL || title %COMSPEC% & "%_prog%"  "%dp0%\\node_modules\\@anthropic-ai\\claude-code\\cli.js" %*\r\n';
  const moi = '@ECHO off\r\n"%dp0%\\node_modules\\@anthropic-ai\\claude-code\\bin\\claude.exe"   %*\r\n', co = (...ds) => (f) => ds.includes(f);
  assert.deepEqual(giaiCmd(cmd, cu, 'C:\\node.exe', co(js, `${NPM}\\node.exe`)), { lenh: 'C:\\node.exe', truoc: [js] });
  assert.deepEqual(giaiCmd(cmd, moi, 'n', co(exe)), { lenh: exe, truoc: [] });
  assert.deepEqual(giaiCmd('C:\\p\\claude.cmd', '@"%~dp0\\global\\5\\cli.js" %*', 'n', co('C:\\p\\global\\5\\cli.js')), { lenh: 'n', truoc: ['C:\\p\\global\\5\\cli.js'] });
  assert.equal(giaiCmd(cmd, 'lạ', 'n', () => false), null);
  const w = { nen: 'win32', nha: 'C:\\Users\\a', node: 'n', doc: () => moi };
  assert.deepEqual(timClaude({ ...w, env: { Path: `.;C:\\x;"${NPM}"` }, co: co(cmd, exe) }), { lenh: exe, truoc: [] });
  assert.deepEqual(timClaude({ ...w, env: {}, co: co('C:\\Users\\a\\.local\\bin\\claude.exe') }), { lenh: 'C:\\Users\\a\\.local\\bin\\claude.exe', truoc: [] });
  assert.equal(timClaude({ ...w, env: { Path: '.' }, co: co('claude.exe', '.\\claude.exe') }), null, 'không chạy claude.exe nằm trong thư mục hiện tại');
  const e = themPath({ Path: 'C:\\a', X: '1' }, 'C:\\b'); assert.deepEqual(Object.keys(e).filter((k) => /^path$/i.test(k)), ['PATH']);
  const bat = readFileSync(path.join(T, '..', '..', 'NTVRenderVideoGame.bat'), 'latin1'); assert.ok(!/[^\r]\n/.test(bat) && !/[^\x00-\x7f]/.test(bat), 'bat phải là CRLF, ASCII');
});

test('đọc luồng stream-json, giải thích lỗi, thời gian còn lại', () => {
  const b = (name, input = {}) => docSuKien(JSON.stringify({ type: 'assistant', message: { content: [{ type: 'tool_use', name, input }] } })).buoc;
  assert.match(b('Read', { file_path: 'C:\\a\\xem_thu.png' }), /soi ảnh/); assert.match(b('Write'), /viết cảnh/); assert.match(b('PowerShell', { command: 'node app/xem_thu.mjs a 1' }), /xem thử/); assert.match(b('Bash', { command: 'ls' }), /xem kho/);
  const thu = (error_status, attempt = 3) => docSuKien(JSON.stringify({ type: 'system', subtype: 'api_retry', attempt, max_retries: 10, error_status })).buoc;
  assert.match(thu(null), /Kiểm tra mạng.*\(lần 3\)/); assert.match(thu(529), /đang bận/); assert.match(thu(429), /giới hạn/); assert.doesNotMatch(thu(400), /mạng/); assert.doesNotMatch(thu(null, 'x'), /lần/);
  assert.equal(docSuKien('không phải JSON'), null); assert.equal(docSuKien('null'), null); assert.equal(docSuKien('{"type":"assistant"}'), null);
  assert.match(giaiThichLoi("You've hit your session limit · resets 3pm"), /giới hạn/); assert.match(giaiThichLoi(''), /không rõ/);
  assert.equal(giayKhung([[0, 1]]), null); assert.equal(giayKhung([[0, 1], [2000, 2], [4000, 3]]), 2); assert.equal(giayKhung([[0, 10], [400, 18]]), 0.05, 'nhiều khung trong một nhịp đếm');
});

test('cổng bận thì sang cổng khác; app đã mở sẵn thì nhận ra', async () => {
  const la = http.createServer((q, s) => s.end('{}')); await new Promise((r) => la.listen(46173, '127.0.0.1', r));
  const s2 = taoServer({ hang: srv.hang, xemMoiTruong: async () => ({}) }); assert.deepEqual(await moCong(s2, 46173), { cong: 46174, coSan: false });
  assert.deepEqual(await moCong(http.createServer(), 46173), { cong: 46174, coSan: true }); la.close(); s2.close(); la.closeAllConnections?.(); s2.closeAllConnections?.();
});

test('cài đặt lỗi thì báo rõ cho người dùng', async () => {
  assert.equal((await goi('/api/cai-dat', { than: {} })).ma, 202);
  await cho(async () => (await goi('/api/trang-thai')).j.cai.loi === 'thiếu mạng', 'báo lỗi cài');
});

test('chay_canh.py từ chối cảnh dùng thứ ngoài bộ công cụ', async (t) => {
  const { hoi } = await import('../tien_trinh.mjs'); let py = null;
  for (const l of ['python3.13', 'python3', 'python']) if ((await hoi(l, ['--version'])).ma === 0) { py = l; break; }
  if (!py) return t.skip('máy không có Python');
  const f = path.join(GOC, 'canh.py'), thu = async (ma) => { writeFileSync(f, ma); return hoi(py, [path.join(T, '..', 'chay_canh.py'), 'kiem', f]); };
  const dau = 'from phim import Phim, Vector\nimport math, random\n';
  assert.equal((await thu(`${dau}def tao():\n    return Phim('rung', giay=2)\n`)).ma, 0);
  for (const [ma, re] of [['import os\ndef tao(): pass', /import os/], ['from phim import *\ndef tao(): pass', /import \*/], ['from phim import subprocess\ndef tao(): pass', /subprocess/], [`${dau}def tao(): open("x")`, /open/], [`${dau}def tao(): return Phim.__init__`, /nội bộ/], [`${dau}def tao(): random._os`, /nội bộ/], [`${dau}def tao(): p.xuat("a")`, /xuat/], [`${dau}x=1`, /Thiếu hàm tao/], ['def tao(:', /cú pháp/]]) {
    const r = await thu(ma); assert.equal(r.ma, 3, ma); assert.match(r.ra, re);
  }
});

test('cả dải cổng quen đều bị hệ điều hành giữ thì vẫn mở được ở cổng khác', async () => {
  const s = http.createServer(), nghe = s.listen.bind(s); let bi = 0;
  s.listen = (c, ...x) => { if (c === 0) return nghe(0, ...x); bi++; setImmediate(() => s.emit('error', Object.assign(new Error('x'), { code: 'EACCES' }))); return s; };
  const r = await moCong(s, 47200); assert.equal(bi, 20); assert.equal(r.coSan, false); assert.equal(r.cong, s.address().port); s.close();
});
