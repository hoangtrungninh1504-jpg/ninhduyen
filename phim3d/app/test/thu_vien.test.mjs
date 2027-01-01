import test, { after, before } from 'node:test';
import assert from 'node:assert/strict';
import http from 'node:http';
import { chmodSync, existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, truncateSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const T = path.dirname(fileURLToPath(import.meta.url)), GOC = mkdtempSync(path.join(tmpdir(), "ntv thư viện 50% d'"));
Object.assign(process.env, { NTV_DU_AN: path.join(GOC, 'du_an'), NTV_TU_TAO: path.join(GOC, 'tu_tao'), NTV_CLAUDE: path.join(T, 'claude_gia.mjs'), NTV_PYTHON: path.join(T, 've_gia.mjs'), PHIM_MAY_VE: 'CYCLES', NTV_KIEU_VE: 'ky', NTV_TRINH_DUYET: path.join(GOC, 'khong_co') });
chmodSync(process.env.NTV_PYTHON, 0o755);
const { taoServer, moCong } = await import('../server.mjs');
const { HangDoi } = await import('../viec.mjs');
const { ThuVien, docDoan, tenTai } = await import('../thu_vien.mjs');
const { loiNhac } = await import('../kho.mjs');
const { timFfmpeg } = await import('../moi_truong.mjs');
const { hoi } = await import('../tien_trinh.mjs');

let srv, cong; const daMo = [];
const YC = { prompt: 'Hổ chạy trong rừng', boi_canh: 'rung', chat_luong: 'nhap', dai: 2, nhan_vat: [{ ten: 'ho' }], loi_thoai: [] };
const goi = (duong, than) => new Promise((ok, hong) => {
  const q = http.request({ host: '127.0.0.1', port: cong, path: duong, method: than === undefined ? 'GET' : 'POST', headers: { host: `127.0.0.1:${cong}`, ...(than === undefined ? {} : { 'content-type': 'application/json' }) } }, (s) => { const b = []; s.on('data', (c) => b.push(c)).on('end', () => { const t = Buffer.concat(b); let j; try { j = JSON.parse(t); } catch { /* không phải JSON */ } ok({ ma: s.statusCode, dau: s.headers, t, j }); }); });
  q.on('error', hong); q.end(than === undefined ? undefined : JSON.stringify(than));
});
const cho = async (f, noi) => { for (let i = 0; i < 500; i++) { const x = await f(); if (x) return x; await new Promise((r) => setTimeout(r, 40)); } throw new Error(`Chờ quá lâu: ${noi}`); };
const viec = (id) => srv.hang.ds.get(id);
const toi = (id, ...tt) => cho(() => { const v = viec(id); if (tt.includes(v.trang_thai)) return v; if (v.trang_thai === 'loi') throw new Error(`${id} lỗi: ${v.loi}`); return null; }, `${id} tới ${tt}`);
const tao = async (doi = {}) => { const r = await goi('/api/viec', { ...YC, ...doi }); assert.equal(r.ma, 201, r.t.toString()); return r.j.id; };
const lam = async (id, l, than = {}, ma = 201) => { const r = await goi(`/api/viec/${id}/${l}`, than); assert.equal(r.ma, ma, r.t.toString()); return r.j; };
const claudeGoi = () => readFileSync(path.join(process.env.NTV_DU_AN, 'goi.jsonl'), 'utf8').trim().split('\n').length;
const doc = (h, id) => JSON.parse(readFileSync(h.d(id, 'viec.json'), 'utf8'));
/** Phim cũ ghi thẳng ra đĩa như app đời trước để lại. */
const ghi = (d, v) => { mkdirSync(path.join(d, v.id), { recursive: true }); writeFileSync(path.join(d, v.id, 'viec.json'), JSON.stringify({ ...YC, trang_thai: 'xong', xong_luc: v.tao_luc, tieu_de: YC.prompt, ...v })); };
const ff = async (...ts) => { const r = await hoi(timFfmpeg(), ['-y', '-nostdin', '-loglevel', 'error', ...ts], { hanGiay: 60 }); assert.equal(r.ma, 0, r.duoi.join('\n')); return r.ra; };

before(async () => { srv = taoServer({ xemMoiTruong: async () => ({ muc: [], san: true }), moThuMuc: async (d) => { daMo.push(d); } }); cong = (await moCong(srv, 20000 + ((process.pid + 7000) % 20000))).cong; });
after(async () => { await srv.hang.tat(); srv.close(); srv.closeAllConnections?.(); try { rmSync(GOC, { recursive: true, force: true, maxRetries: 5 }); } catch { /* Windows còn giữ tệp tạm */ } });

test('sửa và xuất: cùng một phim, tên không đổi, có số bản và tên tải về', async () => {
  const a = await tao(); await toi(a, 'xong'); await lam(a, 'doi-ten', { ten: 'Hổ: đua xe' }, 200);
  const { id: b } = await lam(a, 'sua', { yeu_cau: 'gầm to hơn' }); await toi(b, 'xong');
  const { id: c } = await lam(b, 'ban-dep'); await toi(c, 'xong');
  assert.deepEqual([a, b, c].map((x) => [viec(x).nhom, viec(x).ban, !!viec(x).xuat, viec(x).tieu_de]), [[a, 1, false, 'Hổ: đua xe'], [a, 2, false, 'Hổ: đua xe'], [a, 2, true, 'Hổ: đua xe']]);
  assert.match(decodeURIComponent((await goi(`/api/viec/${c}/tai`)).dau['content-disposition']), /UTF-8''Hổ  đua xe - ban 2 - 1080p\.mp4$/);
  assert.equal(tenTai(viec(a)), 'Hổ  đua xe - ban 1 - nhap.mp4');
  await lam(c, 'doi-ten', { ten: 'Tên mới' }, 200); assert.ok([a, b, c].every((x) => doc(srv.hang, x).tieu_de === 'Tên mới'), 'đổi tên cho cả phim');
  const { id: e } = await lam(a, 'sua', { yeu_cau: 'x' }); assert.equal(viec(e).ban, 3, 'sửa từ bản cũ vẫn ra số mới'); await toi(e, 'xong');
});

test('phim cũ tự suy nhóm, số bản và tên; gốc đã xóa thì lấy bản cũ nhất còn lại', async () => {
  const d = path.join(GOC, 'cu'), P = '2026010100000', sua = (t, x) => `${t} (sửa: ${x})`;
  ghi(d, { id: `${P}1a`, tao_luc: 1, phien: 'p1' }); ghi(d, { id: `${P}2a`, tao_luc: 2, phien: 'p1', goc: `${P}1a`, yeu_cau: 'x', tieu_de: sua(YC.prompt, 'x') }); ghi(d, { id: `${P}3a`, tao_luc: 3, phien: 'p1', goc: `${P}2a`, chat_luong: 'dep', canh_xong: true, tieu_de: `${sua(YC.prompt, 'x')} (1080p)` });
  // gốc 1b đã xóa, còn hai bản cùng gốc; bản 4b nối từ 3b cũng đã xóa nhưng cùng phiên
  ghi(d, { id: `${P}2b`, tao_luc: 2, phien: 'p2', prompt: 'Sói', goc: `${P}1b`, yeu_cau: 'x', tieu_de: sua('Sói đi chợ', 'x') }); ghi(d, { id: `${P}5b`, tao_luc: 5, phien: 'p2', prompt: 'Sói', goc: `${P}1b`, yeu_cau: 'z', tieu_de: sua('Sói đi chợ', 'z') }); ghi(d, { id: `${P}6b`, tao_luc: 6, phien: 'p2', prompt: 'Sói', goc: `${P}4b`, yeu_cau: 'y', tieu_de: 'Sói đi chợ (sửa: y…' });
  ghi(d, { id: `${P}1c`, tao_luc: 1, tieu_de: 'Tê (sửa: xe)' }); ghi(d, { id: `${P}1d`, tao_luc: 1, goc: `${P}2d` }); ghi(d, { id: `${P}2d`, tao_luc: 2, goc: `${P}1d` });
  const h = new HangDoi({ thuMuc: d }), x = (i) => { const v = doc(h, P + i); return [v.nhom, v.ban, v.xuat ?? false, v.tieu_de]; };
  assert.deepEqual(['1a', '2a', '3a'].map(x), [[`${P}1a`, 1, false, YC.prompt], [`${P}1a`, 2, false, YC.prompt], [`${P}1a`, 2, true, YC.prompt]]);
  assert.deepEqual(['2b', '5b', '6b'].map(x), [1, 2, 3].map((n) => [`${P}1b`, n, false, 'Sói đi chợ']));
  assert.equal(x('1c')[3], 'Tê (sửa: xe)', 'tên người dùng tự đặt cho phim gốc giữ nguyên');
  const truoc = readFileSync(h.d(`${P}3a`, 'viec.json'), 'utf8'); new HangDoi({ thuMuc: d }); assert.equal(readFileSync(h.d(`${P}3a`, 'viec.json'), 'utf8'), truoc, 'mở lại không suy lần nữa');
  await new ThuVien(h).xoaTep(`${P}1a`); const h2 = new HangDoi({ thuMuc: d }); assert.deepEqual(h2.danhSach().filter((v) => v.nhom === `${P}1a`).map((v) => v.ban).sort(), [2, 2], 'xóa gốc thì các bản còn lại vẫn một nhóm');
});

test('Thùng rác: ẩn, hoàn tác, xóa hẳn; phim chờ thành hủy; không sửa, không làm lại phim trong thùng', async () => {
  const lau = await tao({ prompt: 'LAM_LAU' }), a = await tao(); await cho(() => viec(lau).trang_thai === 'claude', 'đang chạy');
  assert.equal((await goi('/api/thu-vien/bo', { ids: [a, lau] })).ma, 400); assert.ok(!viec(a).xoa_luc, 'một phim không bỏ được thì không phim nào bị bỏ');
  assert.deepEqual((await goi('/api/thu-vien/bo', { ids: [a] })).j.ids, [a]); assert.equal(viec(a).trang_thai, 'huy'); assert.ok(doc(srv.hang, a).xoa_luc);
  viec(a).trang_thai = 'cho'; await lam(lau, 'huy', {}, 200); await toi(lau, 'huy'); await new Promise((r) => setTimeout(r, 200)); assert.equal(viec(a).trang_thai, 'cho', 'hàng đợi bỏ qua phim trong thùng'); viec(a).trang_thai = 'huy';
  assert.ok(!(await goi('/api/trang-thai')).j.viec.some((v) => v.id === a)); assert.ok((await goi('/api/thu-vien')).j.thung_rac.some((v) => v.id === a));
  for (const [l, t] of [['lam-lai', {}], ['sua', { yeu_cau: 'x' }], ['ban-dep', {}], ['ve-lai', {}], ['dat-bia', { giay: 0 }]]) { const r = await goi(`/api/viec/${a}/${l}`, t); assert.equal(r.ma, 400, l); assert.match(r.j.loi, /Thùng rác/, l); }
  assert.deepEqual((await goi('/api/thu-vien/khoi-phuc', { ids: [a] })).j.ids, [a]); await lam(a, 'lam-lai', {}, 200); await toi(a, 'xong');
  assert.equal((await goi('/api/thu-vien/xoa-han', { ids: [a] })).ma, 400, 'chưa ở Thùng rác thì không xóa hẳn'); assert.ok(existsSync(srv.hang.d(a, 'phim.mp4')));
  const { id: b } = await lam(a, 'sua', { yeu_cau: 'x' }); await toi(b, 'xong');
  assert.deepEqual((await goi('/api/thu-vien/bo', { ids: [b], ca_nhom: true })).j.ids.sort(), [a, b].sort(), 'xóa cả phim');
  assert.equal((await goi('/api/thu-vien/xoa-han', { ids: [a, b] })).ma, 200); assert.ok(!existsSync(srv.hang.d(a)) && !existsSync(srv.hang.d(b)) && existsSync(process.env.NTV_DU_AN));
  for (const ids of [undefined, [], ['..'], ['../../x'], 'abc', [null], [{}]]) assert.ok([400, 404].includes((await goi('/api/thu-vien/bo', { ids })).ma), JSON.stringify(ids));
});

test('Thùng rác quá 30 ngày thì dọn, nhưng đồng hồ máy nhảy không làm mất phim', async () => {
  const d = path.join(GOC, 'don'), nay = Date.now(), N = 86400e3; ghi(d, { id: 'quahan', tao_luc: 1, xoa_luc: nay - 31 * N }); ghi(d, { id: 'conhan', tao_luc: 1, xoa_luc: nay - 20 * N }); ghi(d, { id: 'binhthuong', tao_luc: 1 }); ghi(d, { id: 'saikieu', tao_luc: 1, xoa_luc: '1' }); ghi(d, { id: 'giosai', tao_luc: nay - N, xoa_luc: nay - 4000 * N }); ghi(d, { id: 'tuonglai', tao_luc: 1, xoa_luc: nay + 90 * N }); mkdirSync(path.join(d, 'thu-muc-la'));
  const h = new HangDoi({ thuMuc: d }), t = new ThuVien(h); assert.equal(h.ds.size, 6, 'lần đầu chỉ đánh dấu'); assert.ok(doc(h, 'giosai').xoa_luc >= nay && doc(h, 'tuonglai').xoa_luc < nay + N, 'giờ vô lý thì tính lại từ hôm nay');
  assert.equal(await t.donRac(nay + 400 * N), 1); assert.ok(!h.ds.has('quahan') && existsSync(h.d('conhan')) && existsSync(h.d('giosai')), 'đồng hồ nhảy xa: chỉ phim đã đánh dấu từ trước bị dọn');
  await t.donRac(nay + 2 * N); assert.ok(!doc(h, 'conhan').sap_don, 'đồng hồ đúng lại thì bỏ dấu'); assert.equal(h.ds.size, 5);
});

test('ghi đĩa lỗi giữa chừng: bộ nhớ và đĩa vẫn khớp, không phim nào mất', () => {
  const d = path.join(GOC, 'loighi'); for (const id of ['phimmot', 'phimhai', 'phimba']) ghi(d, { id, tao_luc: 1 });
  const h = new HangDoi({ thuMuc: d }), t = new ThuVien(h), luu = h.luu.bind(h), khop = () => { for (const v of h.ds.values()) assert.equal(!!v.xoa_luc, !!doc(h, v.id).xoa_luc, v.id); }; h.keTiep = () => {};
  h.luu = (v) => { if (v.id === 'phimhai') throw new Error('EPERM'); luu(v); };
  assert.throws(() => t.bo({ ids: ['phimmot', 'phimhai', 'phimba'] })); khop(); assert.ok([...h.ds.values()].every((v) => !v.xoa_luc));
  h.luu = luu; t.bo({ ids: ['phimhai'] }); h.luu = () => { throw new Error('EPERM'); }; assert.throws(() => t.khoiPhuc({ ids: ['phimhai'] })); khop(); h.luu = luu; assert.deepEqual(t.khoiPhuc({ ids: ['phimhai'] }), ['phimhai']); khop();
});

test('Hoàn tác trả phim đang chờ về hàng chờ; tập ghép xong mà chưa kịp ghi vẫn là xong; viec.json thiếu tên không chặn app', async () => {
  const lau = await tao({ prompt: 'LAM_LAU' }), a = await tao(); await cho(() => viec(lau).trang_thai === 'claude', 'đang chạy'); assert.match((await goi('/api/thu-vien/bo', { ids: [lau] })).j.loi, /LAM_LAU.*Dừng vẽ/);
  await goi('/api/thu-vien/bo', { ids: [a] }); await goi('/api/thu-vien/khoi-phuc', { ids: [a], hoan_tac: true }); assert.equal(doc(srv.hang, a).trang_thai, 'cho'); await lam(lau, 'huy', {}, 200); await toi(a, 'xong');
  const d = path.join(GOC, 'la'); ghi(d, { id: 'tapghep', tao_luc: 1, trang_thai: 'render', ghep: [], nhom: 'tapghep', ban: 1 }); writeFileSync(path.join(d, 'tapghep', 'phim.mp4'), 'x'); ghi(d, { id: 'thieuten', tao_luc: 1, goc: 'khongcon', tieu_de: undefined });
  ghi(d, { id: 'gocphim', tao_luc: 1, tieu_de: 'Đại chiến ở Sa Pa' }); ghi(d, { id: 'banhai', tao_luc: 2, goc: 'gocphim', yeu_cau: 'x', tieu_de: `${YC.prompt} (1080p) (sửa: gầm to)` });
  const h = new HangDoi({ thuMuc: d }); assert.equal(h.ds.get('tapghep').trang_thai, 'xong'); assert.equal(h.ds.get('thieuten').tieu_de, YC.prompt); assert.deepEqual([h.ds.get('gocphim').tieu_de, h.ds.get('banhai').tieu_de, h.ds.get('banhai').tieu_de_cu], ['Đại chiến ở Sa Pa', 'Đại chiến ở Sa Pa', `${YC.prompt} (1080p) (sửa: gầm to)`]);
});

test('gửi gần nghìn mã phim một lần; tên có emoji vẫn tải được; dữ liệu sai kiểu không gây lỗi 500', async () => {
  const a = await tao(); await toi(a, 'xong'); assert.equal(a.length, 20); const nhieu = Array(3000).fill(a);
  assert.equal((await goi('/api/thu-vien/bo', { ids: nhieu })).ma, 200); assert.equal((await goi('/api/thu-vien/khoi-phuc', { ids: nhieu })).ma, 200); assert.equal((await goi('/api/thu-vien/sao', { ids: Array(20001).fill(a), sao: true })).ma, 400);
  for (const ten of [`${'a'.repeat(99)}😀 đuôi`, `a${'😀'.repeat(60)}`, 'a\ud83d', '\ude00b']) { await lam(a, 'doi-ten', { ten }, 200); assert.equal((await goi(`/api/viec/${a}/tai`)).ma, 200, ten); }
  for (const [u, t] of [['thu-vien/sao', null], ['thu-vien/bo', { ids: [{ toString: 1 }] }], [`viec/${a}/dat-bia`, null], [`viec/${a}/doi-ten`, null], [`viec/${a}/doi-ten`, { ten: { toString: 1 } }], [`viec/${a}/sua`, { yeu_cau: { toString: 1 } }], ['thu-vien/ghep', { ids: [a, a], chuyen: 'mo', ten: { toString: 1 } }]]) assert.ok((await goi(`/api/${u}`, t)).ma < 500, `${u} ${JSON.stringify(t)}`);
});

test('sửa một đoạn: kiểm khoảng, lời nhắc, đổi độ dài, mặc định là nháp', async () => {
  const v = { dai: 6 };
  assert.deepEqual(docDoan({}, v), {}); assert.deepEqual(docDoan({ tu: '', den: null, dai: '6' }, v), {}); assert.deepEqual(docDoan({ tu: '1,5', den: 3 }, v), { tu: 1.5, den: 3 }); assert.deepEqual(docDoan({ tu: 4 }, v), { tu: 4, den: 6 }); assert.deepEqual(docDoan({ den: 2 }, v), { tu: 0, den: 2 }); assert.deepEqual(docDoan({ tu: 0, den: 6 }, v), {}, 'cả phim');
  assert.deepEqual(docDoan({ tu: 6, den: 8, dai: 8 }, v), { dai: 8, dai_cu: 6, tu: 6, den: 8 }, 'thêm đoạn cuối');
  for (const x of [{ tu: -1 }, { tu: 'x' }, { tu: 3, den: 3 }, { tu: 4, den: 2 }, { den: 7 }, { tu: 6 }, { tu: NaN }, { tu: Infinity }, { tu: [1] }, { tu: {} }, { tu: '1e1' }, { dai: 1 }, { dai: 90000 }, { dai: 2.5 }, { dai: '2; rm' }]) assert.throws(() => docDoan(x, v), /./, JSON.stringify(x));
  const a = await tao({ dai: 3, chat_luong: 'dep' }); await toi(a, 'xong'); assert.equal((await goi(`/api/viec/${a}/sua`, { yeu_cau: 'x', tu: 5 })).ma, 400);
  const { id: b } = await lam(a, 'sua', { yeu_cau: 'gầm', tu: 1, den: 2, dai: 4 }), n = loiNhac(viec(b)); await toi(b, 'xong');
  assert.equal(viec(b).chat_luong, 'nhap'); assert.equal(viec(b).khung, 96); assert.ok(n.includes('Chỉ sửa từ giây 1 đến giây 2') && n.includes('từ 3 thành 4 giây') && n.includes('đúng 4 giây'));
  writeFileSync(srv.hang.d(b, 'canh.py'), '# khác bản Claude giả sắp viết\n'); const { id: c } = await lam(b, 'sua', { yeu_cau: 'y', chat_luong: 'dep' }); await toi(c, 'xong'); assert.equal(viec(c).chat_luong, 'dep'); assert.ok(!/Chỉ sửa từ|Độ dài phim đổi/.test(loiNhac(viec(c))), 'khoảng của lần trước không dính sang');
});

test('mất tệp: vẽ lại không gọi Claude, kể cả khi cảnh lỗi; dung lượng; mở thư mục; dấu sao', async () => {
  const a = await tao(); await toi(a, 'xong'); assert.equal((await goi(`/api/viec/${a}/ve-lai`, {})).ma, 400, 'còn tệp');
  let t = (await goi('/api/thu-vien')).j; assert.ok(t.dung_luong[a] > 0 && !t.mat_tep.includes(a));
  truncateSync(srv.hang.d(a, 'phim.mp4')); assert.ok((await goi('/api/thu-vien')).j.mat_tep.includes(a), 'tệp rỗng cũng là mất'); rmSync(srv.hang.d(a, 'phim.mp4')); assert.ok((await goi('/api/thu-vien')).j.mat_tep.includes(a));
  const n = claudeGoi(); await lam(a, 've-lai', {}, 200); await toi(a, 'xong'); assert.ok(existsSync(srv.hang.d(a, 'phim.mp4'))); assert.ok(!(await goi('/api/thu-vien')).j.mat_tep.includes(a));
  rmSync(srv.hang.d(a, 'phim.mp4')); writeFileSync(srv.hang.d(a, 'canh.py'), '# LOI\n'); await lam(a, 've-lai', {}, 200); assert.equal((await toi(a, 'loi', 'xong')).trang_thai, 'loi'); assert.equal(claudeGoi(), n);
  writeFileSync(srv.hang.d(a, 'canh.py'), '# LOI cảnh gốc\n'); await lam(a, 'lam-lai', {}, 200); await toi(a, 'xong'); assert.equal(readFileSync(srv.hang.d(a, 'canh_goc.py'), 'utf8'), '# LOI cảnh gốc\n', 'làm lại thì Claude được sửa, cảnh gốc vẫn còn bản lưu');
  writeFileSync(srv.hang.d(a, 'bia.png'), 'bìa tự chọn'); viec(a).bia_luc = 1; rmSync(srv.hang.d(a, 'phim.mp4')); await lam(a, 've-lai', {}, 200); await toi(a, 'xong'); assert.equal(readFileSync(srv.hang.d(a, 'bia.png'), 'utf8'), 'bìa tự chọn');
  const b = await tao(); await toi(b, 'xong'); rmSync(srv.hang.d(b, 'phim.mp4')); rmSync(srv.hang.d(b, 'canh.py')); assert.match((await goi(`/api/viec/${b}/ve-lai`, {})).j.loi, /cảnh/);
  await lam(b, 'mo-thu-muc', {}, 200); assert.deepEqual(daMo, [srv.hang.d(b)]); assert.equal((await goi('/api/viec/khongcophim/mo-thu-muc', {})).ma, 404); assert.equal((await goi('/api/viec/..%2f../mo-thu-muc', {})).ma, 404); assert.equal(daMo.length, 1);
  const { id: c } = await lam(a, 'sua', { yeu_cau: 'x' }); await toi(c, 'xong'); await goi('/api/thu-vien/sao', { ids: [c], sao: true }); assert.ok(viec(a).sao && viec(c).sao); await goi('/api/thu-vien/sao', { ids: [a], sao: false }); assert.ok(!viec(a).sao && !doc(srv.hang, c).sao);
});

/** Phim thật do ffmpeg tạo: một màu, có hoặc không có tiếng. */
const phimThat = async (id, { mau, dai, co = '320x180', tieng, daiTieng = dai, them = {} }) => {
  ghi(process.env.NTV_DU_AN, { id, tao_luc: Date.now(), dai, nhom: id, ban: 1, tieu_de: `Phim ${id}`, ...them }); srv.hang.ds.set(id, doc(srv.hang, id));
  await ff('-f', 'lavfi', '-i', `color=${mau}:s=${co}:r=24:d=${dai}`, ...(tieng ? ['-f', 'lavfi', '-i', `sine=440:r=24000:d=${daiTieng}`, '-c:a', 'aac'] : []), '-c:v', 'libx264', '-pix_fmt', 'yuv420p', srv.hang.d(id, 'phim.mp4'));
};
/** Màu trung bình của từng khung, và mức tiếng của từng nửa giây. */
const soi = async (f) => {
  const h = path.join(GOC, 'hinh.raw'), a = path.join(GOC, 'tieng.raw'); await ff('-i', f, '-map', '0:v', '-vf', 'scale=1:1:flags=area,format=rgb24', '-f', 'rawvideo', h, '-map', '0:a', '-ac', '1', '-ar', '8000', '-f', 's16le', a);
  const b = readFileSync(h), s = readFileSync(a), am = []; for (let i = 0; i + 8000 <= s.length; i += 8000) { let m = 0; for (let k = i; k < i + 8000; k += 2) m = Math.max(m, Math.abs(s.readInt16LE(k))); am.push(m); }
  return { khung: Array.from({ length: b.length / 3 }, (_, i) => [...b.subarray(i * 3, i * 3 + 3)]), am, giayTieng: s.length / 16000 };
};

test('ghép phim: đúng thứ tự, đúng số khung, phim câm có rãnh im, khác cỡ vẫn ghép được', async () => {
  await phimThat('gheph1', { mau: 'red', dai: 2, tieng: true, daiTieng: 1.2 }); await phimThat('gheph2', { mau: 'lime', dai: 2, co: '640x360' }); await phimThat('gheph3', { mau: 'blue', dai: 3, tieng: true, daiTieng: 5 });
  const ghep = async (ids, chuyen) => { const r = await goi('/api/thu-vien/ghep', { ids, chuyen, ten: 'Tập 1' }); assert.equal(r.ma, 201, r.t.toString()); const v = await toi(r.j.id, 'xong', 'loi'); assert.equal(v.trang_thai, 'xong', v.loi); assert.ok(!existsSync(srv.hang.d(v.id, 'ghep')), 'dọn tệp tạm'); return [v, await soi(srv.hang.d(v.id, 'phim.mp4'))]; };
  const mau = ([r, g, b]) => (r > 200 ? 'đỏ' : g > 200 ? 'lục' : b > 200 ? 'lam' : 'tối');
  const [v, x] = await ghep(['gheph3', 'gheph2', 'gheph1'], 'thang'); assert.equal(v.dai, 7); assert.equal(v.khung, 168); assert.equal(x.khung.length, 168);
  assert.deepEqual([0, 71, 72, 119, 120, 167].map((i) => mau(x.khung[i])), ['lam', 'lam', 'lục', 'lục', 'đỏ', 'đỏ']);
  assert.match((await hoi(timFfmpeg(), ['-hide_banner', '-nostdin', '-i', srv.hang.d(v.id, 'phim.mp4')])).ra, /Video: h264.*yuv420p\(tv, bt709[,)].*24 fps/, 'đủ thẻ màu, 24 hình một giây');
  assert.ok(Math.abs(x.giayTieng - 7) < .1, `tiếng dài ${x.giayTieng}`); assert.ok(x.am.slice(0, 5).every((m) => m > 1000) && x.am.slice(7, 9).every((m) => m < 50) && x.am[10] > 1000 && x.am[13] < 50, x.am.join());
  const [, y] = await ghep(['gheph1', 'gheph2', 'gheph1'], 'mo'); assert.equal(y.khung.length, 144); assert.deepEqual([0, 24, 47, 48, 72, 95, 96, 143].map((i) => mau(y.khung[i])), ['đỏ', 'đỏ', 'tối', 'tối', 'lục', 'tối', 'tối', 'đỏ'], 'mờ ở chỗ nối, đầu và cuối tập giữ nguyên');
  const [, z] = await ghep([v.id, 'gheph2'], 'thang'); assert.equal(z.khung.length, 216, 'ghép tiếp một tập đã ghép');
  assert.equal((await goi(`/api/viec/${v.id}/sua`, { yeu_cau: 'x' })).ma, 400);
  rmSync(srv.hang.d(v.id, 'phim.mp4')); await lam(v.id, 've-lai', {}, 200); await toi(v.id, 'xong'); assert.ok(existsSync(srv.hang.d(v.id, 'phim.mp4')), 'tập mất tệp thì ghép lại');
});

test('ghép phim dọc có màn logo: giữ khung dọc, đủ độ dài thật; khác khung thì ra khung ngang', async () => {
  const logo = { goc: 'phai', mo_dau: true, ket: true }; await phimThat('ghepdoc1', { mau: 'red', dai: 4.4166, co: '360x640', tieng: true, them: { dai: 2, ti_le: 'doc', logo, mo_dau_s: 1.2 } }); await phimThat('ghepdoc2', { mau: 'lime', dai: 2, co: '360x640', them: { ti_le: 'doc' } });
  const ghep = async (ids) => { const r = await goi('/api/thu-vien/ghep', { ids, chuyen: 'thang' }); assert.equal(r.ma, 201, r.t.toString()); const v = await toi(r.j.id, 'xong'), t = (await hoi(timFfmpeg(), ['-hide_banner', '-nostdin', '-i', srv.hang.d(v.id, 'phim.mp4')])).ra; return [v, /, (\d+x\d+)[ ,]/.exec(t)[1], (await soi(srv.hang.d(v.id, 'phim.mp4'))).khung]; };
  const [v, co, k] = await ghep(['ghepdoc1', 'ghepdoc2']); assert.deepEqual([v.ti_le, co, k.length, v.tong], ['doc', '360x640', 154, 154]); assert.ok(Math.abs(v.dai - 154 / 24) < .01, `${v.dai}`); assert.ok(k[105][0] > 200 && k[106][1] > 200, 'phim có logo chạy tới khung cuối');
  const [n, c2] = await ghep(['ghepdoc2', 'gheph2']); assert.deepEqual([n.ti_le, c2], ['ngang', '640x360']);
  // tập ghép từ bản app trước ghi sai độ dài: vẽ lại thì đo lại
  viec(v.id).dai = 4; viec(v.id).ghep[0].dai = 2; delete viec(v.id).ti_le; rmSync(srv.hang.d(v.id, 'phim.mp4')); await lam(v.id, 've-lai', {}, 200); const l = await toi(v.id, 'xong'); assert.deepEqual([l.tong, l.ti_le], [154, 'doc']);
});

test('ghép phim: từ chối yêu cầu sai, tệp hỏng thì báo tên phim', async () => {
  const thu = async (than, re) => { const r = await goi('/api/thu-vien/ghep', than); assert.ok([400, 404].includes(r.ma), JSON.stringify(than)); assert.match(r.j.loi, re); };
  await thu({ ids: ['gheph1'], chuyen: 'mo' }, /hai phim/); await thu({ ids: ['gheph1', 'gheph2'], chuyen: 'x;y' }, /không hợp lệ/); await thu({ ids: ['gheph1', '../x'], chuyen: 'mo' }, /Không tìm thấy/); await thu({ ids: Array(41).fill('gheph1'), chuyen: 'mo' }, /tối đa/);
  await phimThat('ghephong', { mau: 'red', dai: 2 }); writeFileSync(srv.hang.d('ghephong', 'phim.mp4'), 'hỏng'); const r = await goi('/api/thu-vien/ghep', { ids: ['gheph1', 'ghephong'], chuyen: 'thang' }), v = await toi(r.j.id, 'loi', 'xong');
  assert.match(v.loi, /Phim ghephong/); assert.ok(!existsSync(srv.hang.d(v.id, 'ghep')) && !existsSync(srv.hang.d(v.id, 'phim.mp4')));
});

test('lấy khung làm bìa: đúng khung đang dừng', async () => {
  const f = srv.hang.d('gheph1', 'phim.mp4'); // khung k sáng dần theo k
  await ff('-f', 'lavfi', '-i', 'nullsrc=s=64x36:r=24:d=2', '-vf', "geq=lum='40+N*4':cb=128:cr=128", '-c:v', 'libx264', '-qp', '0', '-pix_fmt', 'yuv420p', f);
  const sang = async (...t) => { const h = path.join(GOC, 's.raw'); await ff(...t, '-frames:v', '1', '-vf', 'scale=1:1,format=gray', '-f', 'rawvideo', h); return readFileSync(h)[0]; }; let truoc = -1;
  for (const k of [0, 1, 17, 47]) { await lam('gheph1', 'dat-bia', { giay: (k + .5) / 24 }, 200); const co = await sang('-i', srv.hang.d('gheph1', 'bia.png')), dung = (24 + k * 4) * 255 / 219; assert.ok(Math.abs(co - dung) < 2.5, `khung ${k}: ${co}, cần ${dung}`); assert.ok(co > truoc); truoc = co; }
  assert.ok(viec('gheph1').bia_luc); for (const giay of [-1, 99, '1', null, undefined]) assert.equal((await goi('/api/viec/gheph1/dat-bia', { giay })).ma, 400); assert.ok(!readdirSync(srv.hang.d('gheph1')).some((x) => /^bia_/.test(x)), 'không để lại tệp tạm');
});

test('phim.mp4 bị cụt: thư viện nhận ra, Vẽ lại bỏ tệp cụt; bản chưa chữ còn lành thì chỉ ghép lại', async () => {
  const { mp4Cut } = await import('../khoi_phuc.mjs'), mau = path.join(GOC, 'mau.mp4');
  for (const co of [[], ['-movflags', '+faststart']]) {
    assert.equal((await hoi(timFfmpeg(), ['-y', '-loglevel', 'error', '-f', 'lavfi', '-i', 'testsrc=s=160x90:r=24:d=2', ...co, '-pix_fmt', 'yuv420p', mau])).ma, 0); assert.equal(mp4Cut(mau), false);
    const b = readFileSync(mau), f = path.join(GOC, 'cut.mp4'); for (const n of [4, 20, 500, b.length >> 1, b.length - 3]) { writeFileSync(f, b.subarray(0, n)); assert.equal(mp4Cut(f), n > 8, `${co} ${n}`); }
  }
  writeFileSync(path.join(GOC, 'la.mp4'), '0123456789'); assert.equal(mp4Cut(path.join(GOC, 'la.mp4')), false, 'không phải mp4 thì không kết luận'); assert.equal(mp4Cut(path.join(GOC, 'khong.mp4')), false);
  const a = await tao(); await toi(a, 'xong'); const f = srv.hang.d(a, 'phim.mp4'), s = srv.hang.d(a, 'phim_sach.mp4'), tot = readFileSync(mau), mat = async () => (await goi('/api/thu-vien')).j.mat_tep.includes(a), veLog = () => readFileSync(srv.hang.d(a, 've.log'), 'utf8').length;
  writeFileSync(f, tot); assert.equal(await mat(), false); writeFileSync(f, tot.subarray(0, tot.length >> 1)); assert.equal(await mat(), true);
  writeFileSync(s, tot); const n = veLog(); await lam(a, 've-lai', {}, 200); await toi(a, 'xong'); assert.equal(await mat(), false); assert.equal(veLog(), n, 'còn bản chưa chữ thì không vẽ lại'); assert.equal(mp4Cut(f), false);
  writeFileSync(f, tot.subarray(0, 900)); writeFileSync(s, tot.subarray(0, 900)); await lam(a, 've-lai', {}, 200); await toi(a, 'xong'); assert.equal(await mat(), false); assert.equal(mp4Cut(f), false);
});
