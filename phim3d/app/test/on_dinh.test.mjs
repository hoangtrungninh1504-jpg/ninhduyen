// Độ ổn định: phim không mất khi tệp hỏng, ổ đĩa sắp đầy, nhật ký, tệp hỗ trợ, trang nhẹ khi có nhiều phim.
import test, { after, before } from 'node:test';
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import http from 'node:http';
import { chmodSync, existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, statSync, utimesSync, writeFileSync } from 'node:fs';
import { homedir, tmpdir, userInfo } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const T = path.dirname(fileURLToPath(import.meta.url)), GOC = mkdtempSync(path.join(tmpdir(), 'ntv ổn ')), MT = path.join(GOC, 'mt'), WIN = process.platform === 'win32';
Object.assign(process.env, { NTV_DU_AN: path.join(GOC, 'du_an'), NTV_TU_TAO: path.join(GOC, 'tu_tao'), NTV_MOI_TRUONG: MT, NTV_CLAUDE: path.join(T, 'claude_gia.mjs'), NTV_PYTHON: path.join(T, 've_gia.mjs'), PHIM_MAY_VE: 'CYCLES', NTV_KIEU_VE: 'ky', NTV_TRINH_DUYET: path.join(GOC, 'khong_co') });
chmodSync(process.env.NTV_PYTHON, 0o755);
const { taoServer, moCong } = await import('../server.mjs'), { HangDoi } = await import('../viec.mjs'), { Xuong } = await import('../tu_tao.mjs'), { hoi, chay: chayLenh } = await import('../tien_trinh.mjs');
const YC = { prompt: 'Hổ chạy trong rừng', boi_canh: 'rung', chat_luong: 'nhap', dai: 2, nhan_vat: [{ ten: 'ho' }], loi_thoai: [] };
const cho = async (f, noi) => { for (let i = 0; i < 400; i++) { const x = await f(); if (x) return x; await new Promise((r) => setTimeout(r, 30)); } throw new Error(`Chờ quá lâu: ${noi}`); };
const giu = (ma) => Object.assign(new Error(ma), { code: ma });
/** Thay vài hàm của node:fs trong lúc chạy f. */
const thayFs = async (moi, f) => { const { default: fs } = await import('node:fs'), { syncBuiltinESMExports } = await import('node:module'), cu = Object.fromEntries(Object.keys(moi).map((k) => [k, fs[k]])); Object.assign(fs, moi); syncBuiltinESMExports(); try { return await f(cu); } finally { Object.assign(fs, cu); syncBuiltinESMExports(); } };
let so = 0; const maMoi = () => `20260101${String(++so).padStart(6, '0')}abcdef`;
/** Một kho phim riêng; mỗi phim gồm viec.json và các tệp kèm. */
const kho = (ten) => {
  const d = path.join(GOC, ten); mkdirSync(d, { recursive: true });
  return { d, them(doi = {}, tep = {}) { const id = maMoi(); mkdirSync(path.join(d, id)); writeFileSync(path.join(d, id, 'viec.json'), JSON.stringify({ ...YC, id, tieu_de: `Phim ${id}`, trang_thai: 'xong', buoc: 'Xong', canh_xong: true, tao_luc: so, xong_luc: so, ...doi })); for (const [t, x] of Object.entries({ 'canh.py': '# cảnh\n', 'phim.mp4': '0123456789', ...tep })) if (x !== null) writeFileSync(path.join(d, id, t), x); return id; }, f: (id, ...t) => path.join(d, id, ...t) };
};
/** Claude giả viết cảnh vào NTV_DU_AN, nên trỏ nó tới kho đang thử. */
const DA = process.env.NTV_DU_AN, trongKho = async (k, f) => { process.env.NTV_DU_AN = k.d; try { return await f(); } finally { process.env.NTV_DU_AN = DA; } };
let srv, cong;
const goi = (duong, { than, dau = {} } = {}) => new Promise((ok, hong) => {
  const q = http.request({ host: '127.0.0.1', port: cong, path: duong, method: than === undefined ? 'GET' : 'POST', headers: { host: `127.0.0.1:${cong}`, ...(than === undefined ? {} : { 'content-type': 'application/json' }), ...dau } }, (s) => { const b = []; s.on('data', (c) => b.push(c)).on('end', () => { const t = Buffer.concat(b); let j; try { j = JSON.parse(t); } catch { /* không phải JSON */ } ok({ ma: s.statusCode, dau: s.headers, t, j }); }); });
  q.on('error', hong); q.end(than === undefined ? undefined : JSON.stringify(than));
});
before(async () => { srv = taoServer({ xemMoiTruong: async () => ({ muc: [{ ma: 'claude', ten: 'Claude Code', tot: true, chu: 'Bản 2' }], san: true }), cai: async () => {} }); cong = (await moCong(srv, 21000 + (process.pid % 20000))).cong; });
after(async () => { await srv.hang.tat(); srv.close(); srv.closeAllConnections?.(); try { rmSync(GOC, { recursive: true, force: true, maxRetries: 5, retryDelay: 100 }); } catch { /* Windows còn giữ tệp tạm */ } });
const xongViec = (h, id) => cho(() => ['xong', 'loi'].includes(h.ds.get(id).trang_thai) && !h.dang && h.ds.get(id), `việc ${id}`);

test('viec.json hỏng: lấy bản .cu, giữ tệp hỏng để xem lại', async () => {
  const k = kho('cu'), h = new HangDoi({ thuMuc: k.d }), v = h.tao(YC); await trongKho(k, () => xongViec(h, v.id)); h.doiTen(v.id, 'Tên mới');
  assert.ok(existsSync(k.f(v.id, 'viec.json.cu'))); assert.ok(!existsSync(k.f(v.id, 'viec.json.tam')));
  for (const hong of ['', '\0\0\0\0', '{"id":"', 'null', '[]', '{"id":"khac"}']) {
    writeFileSync(k.f(v.id, 'viec.json'), hong);
    const x = new HangDoi({ thuMuc: k.d }).ds.get(v.id); assert.equal(x?.trang_thai, 'xong', JSON.stringify(hong)); assert.equal(x.prompt, YC.prompt);
    assert.equal(JSON.parse(readFileSync(k.f(v.id, 'viec.json'), 'utf8')).id, v.id, 'ghi lại tệp lành'); assert.equal(readFileSync(k.f(v.id, 'viec.json.hong'), 'utf8'), hong);
  }
});

test('phim vừa xong thì hỏng tệp: bản .cu còn ghi đang vẽ, phim vẫn nằm trong Thư viện', async () => {
  const k = kho('vua_xong'), h = new HangDoi({ thuMuc: k.d }), v = h.tao(YC); await trongKho(k, () => xongViec(h, v.id));
  assert.equal(JSON.parse(readFileSync(k.f(v.id, 'viec.json.cu'), 'utf8')).trang_thai, 'render'); writeFileSync(k.f(v.id, 'viec.json'), '');
  const x = new HangDoi({ thuMuc: k.d }).ds.get(v.id); assert.equal(x.trang_thai, 'xong'); assert.ok(x.xong_luc > 0);
  // Phim cũ còn đó từ lượt trước, lượt này chưa vẽ xong: không được coi là xong.
  const id = k.them({ trang_thai: 'render', bat_dau: Date.now() + 60e3 }); assert.equal(new HangDoi({ thuMuc: k.d }).ds.get(id).trang_thai, 'gian_doan');
});

test('hỏng cả hai tệp mà còn phim.mp4: dựng mục "Phim khôi phục", xem, sửa, xuất lại được', async () => {
  const k = kho('khoi_phuc'), wav = Buffer.alloc(60), id = k.them({}, { 'canh.py': "from phim import Phim\ndef tao():\n    p = Phim('rung', giay=7)\n    return p\n", 'giong_1.wav': wav });
  for (const f of ['viec.json', 'viec.json.cu']) writeFileSync(k.f(id, f), '{hỏng');
  const khongPhim = k.them({}, { 'phim.mp4': null }), rong = k.them({}, { 'phim.mp4': '' }), matHan = k.them(); writeFileSync(k.f(khongPhim, 'viec.json'), ''); writeFileSync(k.f(rong, 'viec.json'), ''); rmSync(k.f(matHan, 'viec.json'));
  mkdirSync(path.join(k.d, 'phimcuatoi')); writeFileSync(path.join(k.d, 'phimcuatoi', 'phim.mp4'), 'x');
  const h = new HangDoi({ thuMuc: k.d }), v = h.ds.get(id); h.keTiep = () => {};
  assert.deepEqual([...h.ds.keys()].sort(), [id, matHan].sort()); assert.ok(existsSync(k.f(khongPhim, 'canh.py')), 'không xóa thứ không dựng lại được');
  assert.deepEqual([v.tieu_de, v.trang_thai, v.dai, v.chat_luong], ['Phim khôi phục', 'xong', 7, 'nhap']);
  assert.equal(h.danhSach().length, 2); assert.equal(new HangDoi({ thuMuc: k.d }).ds.get(id).tao_luc, v.tao_luc);
  const s = h.sua(id, { yeu_cau: 'gầm to hơn' }); assert.equal(s.dai, 7); assert.ok(existsSync(k.f(s.id, 'giong_1.wav')), 'giọng nói đi theo bản sửa'); h.banDep(id, { chat_luong: 'dep' });
});

test('mp4 thật: đọc được độ dài và cỡ hình', async (t) => {
  if ((await hoi('ffmpeg', ['-version'])).ma !== 0) return t.skip('máy không có ffmpeg');
  const k = kho('mp4'), id = k.them({}, { 'canh.py': null }); writeFileSync(k.f(id, 'viec.json'), '');
  assert.equal((await hoi('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'lavfi', '-i', 'color=s=1920x1080:r=24:d=5', '-f', 'lavfi', '-i', 'anullsrc', '-t', '5', '-pix_fmt', 'yuv420p', '-preset', 'ultrafast', '-movflags', '+faststart', k.f(id, 'phim.mp4')])).ma, 0);
  const v = new HangDoi({ thuMuc: k.d }).ds.get(id); assert.deepEqual([v.dai, v.chat_luong], [5, 'dep']);
});

test('dựng lại phim mất viec.json: giữ khung dọc, độ dài cảnh, tiếng, hiệu ứng', async (t) => {
  if ((await hoi('ffmpeg', ['-version'])).ma !== 0) return t.skip('máy không có ffmpeg');
  const k = kho('dung_lai'), am = { giong: true, tu_dong: true, mon: {} }, id = k.them({}, { 'canh.py': "p = Phim('phong', 2)\n", 'am_thanh.json': JSON.stringify(am), 'hieu_ung.json': '{"muc":"nhe"}' }), hai = k.them({}, { 'canh.py': "def tao(): return [Doan('rung', 1, a), Doan('pho', 1.0, b, vao='son')]\n" });
  for (const x of [id, hai]) { writeFileSync(k.f(x, 'viec.json'), ''); assert.equal((await hoi('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'lavfi', '-i', 'color=s=360x640:r=24:d=4.4', '-pix_fmt', 'yuv420p', '-preset', 'ultrafast', k.f(x, 'phim.mp4')])).ma, 0); }
  const h = new HangDoi({ thuMuc: k.d }), v = h.ds.get(id); assert.deepEqual([v.dai, v.ti_le, v.chat_luong, v.am_thanh, v.hieu_ung], [2, 'doc', 'nhap', am, 'nhe']); assert.equal(h.ds.get(hai).dai, 2, 'nhiều đoạn thì cộng lại');
});

test('Windows giữ tệp thoáng qua lúc ghi viec.json: chờ rồi ghi đúng bản mới nhất', async () => {
  const k = kho('giu'), h = new HangDoi({ thuMuc: k.d }); h.keTiep = () => {}; const v = h.tao(YC), f = k.f(v.id, 'viec.json'); let n = 3;
  await thayFs({ renameSync: (a, b) => { if (b === f && n-- > 0) throw giu('EPERM'); return cu(a, b); } }, async (c) => { cu = c.renameSync; h.doiTen(v.id, 'Một'); h.doiTen(v.id, 'Hai'); await cho(() => JSON.parse(readFileSync(f, 'utf8')).tieu_de === 'Hai', 'ghi xong'); });
  assert.ok(n < 0); assert.ok(!existsSync(`${f}.tam`));
}); let cu;

test('Windows giữ tệp lúc mở app: không coi tệp đang bị giữ là tệp hỏng', async () => {
  const k = kho('khoa'), id = k.them({ tieu_de: 'Tốt' }), f = k.f(id, 'viec.json'); writeFileSync(`${f}.cu`, JSON.stringify({ ...JSON.parse(readFileSync(f, 'utf8')), tieu_de: 'Cũ' }));
  const mo = (lan) => thayFs({ readFileSync: (a, ...b) => { if (a === f && lan-- > 0) throw giu('EBUSY'); return doc(a, ...b); } }, async (c) => { doc = c.readFileSync; return new HangDoi({ thuMuc: k.d }).ds.get(id).tieu_de; });
  assert.equal(await mo(2), 'Tốt');
  // Bản .cu thiếu số bản nên phần gom bản muốn ghi lại lúc mở app: phải chừa phim đang bị giữ ra.
  writeFileSync(`${f}.cu`, JSON.stringify({ ...JSON.parse(readFileSync(f, 'utf8')), tieu_de: 'Cũ', nhom: undefined, ban: undefined })); assert.equal(await mo(1e9), 'Cũ'); assert.equal(JSON.parse(readFileSync(f, 'utf8')).tieu_de, 'Tốt', 'không đè tệp chỉ bị khóa'); assert.ok(!existsSync(`${f}.hong`));
}); let doc;

test('cong_thuc.json của mục Tự tạo cũng có bản .cu', async () => {
  const d = path.join(GOC, 'tt'), x = new Xuong({ thuMuc: d, ve: async (_, anh) => writeFileSync(anh, 'png') }), mon = { nhom: 'nhan_vat', loai: 'thu', gia_tri: {} };
  const { ma } = await x.luu({ ...mon, ten: 'Bông' }); await x.luu({ ...mon, ma, ten: 'Bông', tinh: 'vui' }); assert.ok(existsSync(x.d(ma, 'cong_thuc.json.cu')));
  writeFileSync(x.d(ma, 'cong_thuc.json'), '\0\0'); const y = new Xuong({ thuMuc: d }); assert.equal(y.lay(ma).ten, 'Bông'); assert.equal(JSON.parse(readFileSync(y.d(ma, 'cong_thuc.json'), 'utf8')).ma, ma);
});

test('ổ đĩa dưới 1 GB: không gọi Claude, nói rõ còn bao nhiêu; dưới 3 GB: không cài', async () => {
  const k = kho('dia'), h = new HangDoi({ thuMuc: k.d }), nk = path.join(k.d, 'goi.jsonl'), dem = () => (existsSync(nk) ? readFileSync(nk, 'utf8').split('\n').length : 0), truoc = dem();
  process.env.NTV_THU_TRONG_GB = '0.49';
  try {
    const v = h.tao(YC); await xongViec(h, v.id); assert.equal(v.trang_thai, 'loi'); assert.match(v.loi, /còn 0,4 GB.*1 GB.*Làm lại/s); assert.equal(dem(), truoc, 'chưa gọi Claude');
    const { caiDat } = await import('../moi_truong.mjs'), py = process.env.NTV_PYTHON; process.env.NTV_PYTHON = path.join(GOC, 'chua_co'); process.env.NTV_THU_TRONG_GB = '2.9'; let chay = 0;
    try { await assert.rejects(caiDat(() => {}, () => chay++), /còn 2,9 GB.*3 GB.*bấm Cài phần còn thiếu/s); } finally { process.env.NTV_PYTHON = py; } assert.equal(chay, 0);
    process.env.NTV_THU_TRONG_GB = '1.1'; h.lamLai(v.id); await trongKho(k, () => xongViec(h, v.id)); assert.equal(v.trang_thai, 'xong', v.loi); assert.equal(dem(), 2);
  } finally { delete process.env.NTV_THU_TRONG_GB; }
  const { canTrong, trongGB } = await import('../o_dia.mjs'); assert.ok(trongGB(path.join(GOC, 'chua', 'co')) > 0); await thayFs({ statfsSync: () => { throw giu('ENOSYS'); } }, async () => { assert.equal(trongGB(GOC), null); canTrong(1e9, GOC, 'thử', 'thử lại'); }); // không đo được thì không chặn
  assert.throws(() => canTrong(1e9, GOC, 'thử', 'thử lại'), /cần ít nhất/);
});

test('hết chỗ lúc ghi thông tin phim thì báo bằng tiếng Việt, tệp cũ còn nguyên', async () => {
  const k = kho('day'), h = new HangDoi({ thuMuc: k.d }); h.keTiep = () => {}; const v = h.tao(YC), f = k.f(v.id, 'viec.json'), truoc = readFileSync(f, 'utf8');
  await thayFs({ fsyncSync: () => { throw giu('ENOSPC'); } }, async () => assert.throws(() => h.doiTen(v.id, 'x'), /Ổ đĩa đã đầy/)); assert.equal(readFileSync(f, 'utf8'), truoc);
});

test('mất điện ngay sau khi xong: phim, cảnh, giọng nói đã xuống đĩa trước khi ghi là xong', async () => {
  const k = kho('fsync'), h = new HangDoi({ thuMuc: k.d }), wav = Buffer.alloc(48); wav.write('RIFF', 0); wav.write('WAVEfmt ', 8); wav.writeUInt32LE(16, 16); wav.writeUInt16LE(1, 20); wav.writeUInt16LE(1, 22); wav.writeUInt16LE(16, 34); wav.write('data', 36);
  const mo = new Map(), xong = []; let v;
  await thayFs({ openSync: (f, ...x) => { const n = c.openSync(f, ...x); mo.set(n, path.basename(String(f))); return n; }, fsyncSync: (n) => { xong.push(mo.get(n)); return c.fsyncSync(n); } }, async (goc) => { c = goc; v = h.tao({ ...YC, loi_thoai: [{ loi: 'x', wav: wav.toString('base64') }] }); await trongKho(k, () => xongViec(h, v.id)); });
  assert.equal(v.trang_thai, 'xong', v.loi); const o = (t) => xong.indexOf(t); assert.ok(o('giong_1.wav') >= 0 && o('giong_1.wav') < o('viec.json.tam')); assert.ok(o('canh.py') > 0); assert.ok(o('phim.mp4') > o('canh.py') && o('phim.mp4') < xong.lastIndexOf('viec.json.tam'), xong.join());
  const id = k.them({ trang_thai: 'render', bat_dau: 1 }, { 'phim.mp4': Buffer.alloc(5000) }); assert.equal(new HangDoi({ thuMuc: k.d }).ds.get(id).trang_thai, 'gian_doan', 'phim toàn byte 0 không phải phim');
}); let c;

test('ổ đầy lúc bấm Làm lại hay tạo phim: dọn chỗ xong bấm lại là chạy, không để thư mục thừa', async () => {
  const k = kho('day2'), id = k.them({ trang_thai: 'loi', loi: 'cũ' }), h = new HangDoi({ thuMuc: k.d }), truoc = readdirSync(k.d).length; h.keTiep = () => {};
  await thayFs({ fsyncSync: () => { throw giu('ENOSPC'); } }, async () => { assert.throws(() => h.lamLai(id), /đã đầy/); assert.throws(() => h.tao(YC), /đã đầy/); });
  assert.deepEqual([h.ds.get(id).trang_thai, h.ds.get(id).loi], ['loi', 'cũ']); assert.equal(readdirSync(k.d).length, truoc); h.lamLai(id); assert.equal(h.ds.get(id).trang_thai, 'cho');
});

test('tệp lành bị giữ lúc mở app thì không dựng "Phim khôi phục" đè lên', async () => {
  const k = kho('khoa2'), a = k.them(), b = k.them(); writeFileSync(`${k.f(b, 'viec.json')}.cu`, readFileSync(k.f(b, 'viec.json'))); writeFileSync(k.f(b, 'viec.json'), '{hỏng');
  const mo = await thayFs({ readFileSync: (f, ...x) => { if (f === k.f(a, 'viec.json') || f === `${k.f(b, 'viec.json')}.cu`) throw giu('EBUSY'); return doc(f, ...x); } }, async (goc) => { doc = goc.readFileSync; return new HangDoi({ thuMuc: k.d }); });
  assert.equal(mo.ds.size, 0); const h = new HangDoi({ thuMuc: k.d }); assert.deepEqual([a, b].map((i) => h.ds.get(i).tieu_de), [`Phim ${a}`, `Phim ${b}`]);
});

test('dọn khung của phim đã hủy quá 24 giờ, không đụng thứ khác', async () => {
  const { donKhungHuy } = await import('../o_dia.mjs'), k = kho('don'), cu = Date.now() - 25 * 3600e3;
  const tao = (tt, luc, them = {}) => { const id = k.them({ trang_thai: tt, nhom: `don${luc}${tt}`, ban: 1 }, { 'khung.txt': 'x', ...them }), d = k.f(id, 'phim'); mkdirSync(path.join(d, 'dan'), { recursive: true }); for (const f of ['f_0001.png', 'f_0002.png', 'cua_toi.png', 'dan/f_0001.png', 'duoi_0_000.png', 'doan_0.json', 'tam_ve.png']) writeFileSync(path.join(d, f), 'x'); for (const f of [d, k.f(id, 'viec.json')]) utimesSync(f, new Date(luc), new Date(luc)); return id; };
  const a = tao('huy', cu), b = tao('huy', Date.now() - 3600e3), c = tao('gian_doan', cu), e = tao('loi', cu), x = tao('huy', cu), h = new HangDoi({ thuMuc: k.d }); h.ds.get(x).trang_thai = 'cho';
  await donKhungHuy(h); const co = (id) => readdirSync(k.f(id, 'phim')).sort();
  assert.deepEqual(co(a), ['cua_toi.png']); assert.ok(!existsSync(k.f(a, 'khung.txt')) && existsSync(k.f(a, 'canh.py')) && existsSync(k.f(a, 'viec.json')));
  for (const id of [b, c, e, x]) assert.equal(co(id).length, 7, h.ds.get(id).trang_thai);
});

test('câu "Làm tiếp" nói đúng việc sẽ xảy ra', () => {
  const k = kho('cau'), cau = (doi) => { const id = k.them(doi, { 'phim.mp4': null }); return new HangDoi({ thuMuc: k.d }).ds.get(id).buoc; };
  assert.match(cau({ trang_thai: 'render', may: 'NHANH' }), /vẽ lại từ đầu/); assert.match(cau({ trang_thai: 'render', may: 'CYCLES' }), /chỗ dở/); assert.doesNotMatch(cau({ trang_thai: 'claude', may: 'NHANH' }), /vẽ lại|chỗ dở/);
});

test('ảnh có ETag: chưa đổi thì 304, đổi thì gửi lại; phim vẫn tua được', async () => {
  const v = srv.hang.tao(YC); await xongViec(srv.hang, v.id); const u = `/api/viec/${v.id}/bia`;
  for (const d of [u, '/logo.png', '/anh/ho.png', '/js/app.js']) { const a = await goi(d); assert.ok(a.dau.etag, d); const b = await goi(d, { dau: { 'if-none-match': a.dau.etag } }); assert.deepEqual([b.ma, b.t.length, b.dau.etag], [304, 0, a.dau.etag], d); }
  const e = (await goi(u)).dau.etag; writeFileSync(srv.hang.d(v.id, 'bia.png'), 'ảnh mới dài hơn'); const m = await goi(u, { dau: { 'if-none-match': e } }); assert.equal(m.ma, 200); assert.notEqual(m.dau.etag, e);
  assert.equal((await goi(`/api/viec/${v.id}/phim`, { dau: { range: 'bytes=1-2', 'if-none-match': '*' } })).ma, 206);
});

test('300 phim: trạng thái mỗi giây chỉ có việc chưa xong; phiên bản thư viện đổi khi thư viện đổi', async () => {
  const k = kho('nhieu'); for (let i = 0; i < 300; i++) k.them({ prompt: 'x'.repeat(500) }); const do_ = k.them({ trang_thai: 'huy' });
  const h = new HangDoi({ thuMuc: k.d }), s = taoServer({ hang: h, xemMoiTruong: async () => ({ muc: [], san: true }) }), cu = [srv, cong]; h.keTiep = () => {};
  try {
    cong = (await moCong(s, 42000 + (process.pid % 10000))).cong;
    const nhe = async () => (await goi('/api/trang-thai?nhe=1')).j, a = await goi('/api/trang-thai?nhe=1'); assert.deepEqual(a.j.viec.map((v) => v.id), [do_]); assert.ok(a.t.length < 3000, `${a.t.length} byte`); assert.ok(a.j.cai && 'moi_truong' in a.j);
    const tv = (await goi('/api/thu-vien')).j; assert.equal(tv.viec.length, 300); assert.ok(tv.viec.every((v) => v.trang_thai === 'xong')); assert.equal(tv.phien_ban, a.j.thu_vien); assert.equal((await nhe()).thu_vien, a.j.thu_vien, 'không đổi thì giữ số');
    const id = tv.viec[0].id; await goi(`/api/viec/${id}/doi-ten`, { than: { ten: 'Mới' } }); const b = await nhe(); assert.notEqual(b.thu_vien, a.j.thu_vien); await goi(`/api/viec/${id}/xoa`, { than: {} }); assert.notEqual((await nhe()).thu_vien, b.thu_vien);
    assert.equal((await goi('/api/trang-thai')).j.viec.length, 300, 'đường cũ vẫn trả đủ');
    assert.notEqual(new HangDoi({ thuMuc: k.d }).phienThuVien(), h.phienThuVien(), 'mở lại app thì trang tải lại thư viện');
  } finally { s.close(); s.closeAllConnections(); [srv, cong] = cu; }
});

test('nhật ký: xoay ba tệp, không bao giờ ném lỗi', async () => {
  const { moNhatKy, ghi, dongNhatKy, docNhatKy } = await import('../nhat_ky.mjs'), d = path.join(GOC, 'nk');
  moNhatKy({ thuMuc: d, gioi: 2000, batConsole: false }); for (let i = 0; i < 100; i++) ghi('THỬ', `dòng ${i} ${'x'.repeat(80)}`);
  assert.deepEqual(readdirSync(d).sort(), ['ntv.1.log', 'ntv.2.log', 'ntv.log']); for (const f of readdirSync(d)) assert.ok(statSync(path.join(d, f)).size <= 2000, f);
  assert.match(docNhatKy(1500), /dòng 99 /); assert.ok(docNhatKy(1500).length <= 1500); ghi('THỬ', { toString() { throw new Error('x'); } }, new Error('có vết')); assert.match(docNhatKy(), /có vết/);
  rmSync(d, { recursive: true }); ghi('THỬ', 'mất thư mục'); dongNhatKy(); ghi('THỬ', 'đã đóng'); assert.ok(!existsSync(path.join(d, 'ntv.1.log')));
});

test('tệp hỗ trợ: đủ thông tin máy, không có lời kể, tên người, đường dẫn nhà, mã bí mật', async () => {
  const { anTrich, cheRiengTu } = await import('../ho_tro.mjs'), { moNhatKy, dongNhatKy, ghiViec } = await import('../nhat_ky.mjs');
  const che = (s, tc = {}) => cheRiengTu(s, { nha: 'C:\\Users\\Thủy Trần', ten: ['Thủy Trần', 'MAY-CUA-THUY'], app: 'D:\\Phim của Thủy\\NTV', ...tc });
  for (const s of ['C:\\Users\\Thủy Trần\\x', 'C:\\\\Users\\\\Thủy Trần\\\\x', 'c:/users/thủy trần/x', 'file:///C:/Users/Th%E1%BB%A7y%20Tr%E1%BA%A7n/x', 'C:\\Users\\THUY~1\\AppData\\x', '/home/thuy/x', '/Users/thuy/x', 'D:\\Phim của Thủy\\NTV\\app\\x', 'chào Thủy Trần ở MAY-CUA-THUY x']) { const r = che(s); assert.doesNotMatch(r, /th[uủ]y|th%e1/i, `${s} -> ${r}`); assert.match(r, /x$/); }
  assert.doesNotMatch(che('thư a.b@c.vn khóa sk-ant-abc123456789 Bearer abcdefgh12345678'), /a\.b@|abc123456789|abcdefgh1/);
  assert.equal(che('Claude chưa sửa gì trong cảnh. Claude trả lời: Hổ gặp bạn'), 'Claude chưa sửa gì trong cảnh. Claude trả lời: [đã ẩn]'); assert.match(che('Claude dừng giữa chừng: API Error 500'), /API Error 500/); assert.doesNotMatch(che('Claude dừng giữa chừng: Con hổ buồn'), /hổ/);
  assert.equal(che('n.noi(1, "Chào bạn Bông nhé") Bông Bôngx', { rieng: ['Chào bạn Bông nhé', 'Bông'] }), 'n.noi(1, "[đã ẩn]") [đã ẩn] Bôngx');
  assert.equal(anTrich(`noi(1, "Tạm biệt nhé") ở 'rung' lỗi 'Xe Bé'`), `noi(1, "[đã ẩn]") ở 'rung' lỗi '[đã ẩn]'`);
  // Những đường từng làm lọt chữ: lời Claude nhiều dòng, lời thoại không dấu, nháy bị cắt hoặc bắt cặp nhầm, tên thư mục trong file://, tên trùng một phần.
  assert.equal(che('a Claude dừng giữa chừng: x\n    Hổ lạc mẹ\n    Ho di choi\n2026 b'), 'a Claude dừng giữa chừng: [đã ẩn]\n2026 b');
  for (const x of [`đang là 'Chao ban Bong nhe'`, `'${'Hổ Bông buồn '.repeat(20)}`, `can't find 'Hổ Bông'`, `'Nó bảo "đi" rồi \\'Bông ơi\\' thật buồn'`]) assert.doesNotMatch(anTrich(x), /Bông|Bong/, x); assert.equal(anTrich("KeyError: 'kieu' ở 'rung'"), "KeyError: 'kieu' ở 'rung'");
  for (const dang of ['NFC', 'NFD']) { const u = new URL('file:///D:/x'); u.pathname = `/D:/${'Phim của Lan, Minh & Bé'.normalize(dang)}/NTV/app/x`; assert.equal(che(u.href, { app: 'D:\\Phim của Lan, Minh & Bé\\NTV' }), 'file:<thư mục app>/app/x', dang); }
  assert.equal(che('phim_lan lan_2 rung_lan', { ten: ['Lan'], rieng: ['rung'] }), 'phim_<tên> <tên>_2 rung_<tên>', 'tên người dính gạch dưới vẫn bị che');
  assert.equal(che('Lan Anh và Lan, lan_x', { ten: ['Lan Anh'], rieng: ['Lan', 'lan'] }), '<tên> và [đã ẩn], lan_x'); assert.equal(che('Thủy Trần đi chơi xa', { rieng: ['Thủy Trần đi chơi xa'] }), '[đã ẩn]');
  assert.doesNotMatch(che(`http://lan:matkhau@proxy:80 github_pat_${'a'.repeat(30)} AIza${'b'.repeat(35)} eyJ${'c'.repeat(20)}.eyJ${'d'.repeat(20)}.x nguyễn.lan@gmail.com`), /matkhau|a{9}|b{9}|c{9}|d{9}|nguy/);
  moNhatKy({ thuMuc: path.join(GOC, 'nk2') });
  const BI = 'Chú Cuội đi tìm cây đa bí mật'; let r;
  try {
    const v = srv.hang.tao({ ...YC, prompt: `${BI}. Rồi về nhà.`, loi_thoai: [{ loi: 'Trăng ơi trăng' }] }); await xongViec(srv.hang, v.id); writeFileSync(srv.hang.d(v.id, 'canh.py'), 'n.noi(1, "Ối giời ơi cuội")\n');
    console.error('Lỗi thử:', new Error(`${BI} ở ${path.join(homedir(), 'abc')} của ${userInfo().username} | Trăng ơi trăng | Ối giời ơi cuội | ${GOC}`)); ghiViec({ id: 'x', trang_thai: 'loi', dai: 2, chat_luong: 'nhap', loi: 'Claude dừng giữa chừng: Một\n\nHai con hổ nhỏ' }); console.error('Phim đã xóa: noi(1, "Lời của phim đã xóa")'); await cho(async () => (await goi('/api/trang-thai?nhe=1')).j.moi_truong, 'kiểm máy'); r = await goi('/api/ho-tro');
  } finally { dongNhatKy(); }
  const s = r.t.toString(); assert.equal(r.ma, 200); assert.match(r.dau['content-disposition'], /^attachment; filename="ntv-ho-tro-[\d-]+\.txt"$/); assert.match(s, /Lỗi thử/); assert.match(s, /Claude Code/); assert.match(s, /Phiên bản/); assert.match(s, /trống/);
  for (const x of ['Cuội', 'cây đa', 'về nhà', 'Trăng ơi', 'giời ơi', YC.prompt, homedir(), '11111111-2222', 'Lời của phim', 'hổ nhỏ']) assert.ok(!s.includes(x), `còn sót: ${x}`); assert.doesNotMatch(s, new RegExp(`(?<![\\p{L}\\p{N}])${userInfo().username.replace(/\W/g, '\\$&')}(?![\\p{L}\\p{N}])`, 'iu'));
  assert.equal((await goi('/api/ho-tro', { dau: { 'sec-fetch-site': 'cross-site' } })).ma, 403);
});

test('phiên bản: đọc phien_ban.json do dong_goi.py ghi', async (t) => {
  const { docPhienBan } = await import('../ho_tro.mjs'), d = path.join(GOC, 'ban'); mkdirSync(d); assert.match(docPhienBan(d).chu, /mã nguồn/);
  writeFileSync(path.join(d, 'phien_ban.json'), '{hỏng'); assert.match(docPhienBan(d).chu, /mã nguồn/); writeFileSync(path.join(d, 'phien_ban.json'), JSON.stringify({ ban: '2026.12.31', ngay: '2026-12-31', commit: 'abc1234' })); assert.equal(docPhienBan(d).chu, 'Bản 2026.12.31, đóng gói ngày 31/12/2026, mã abc1234');
  assert.ok((await goi('/api/kho')).j.phien_ban.chu);
  const py = await timPy(); if (!py) return t.skip('máy không có Python');
  const zip = path.join(GOC, 'g.zip'), r = await hoi(py, [path.join(T, '..', '..', 'dong_goi.py'), '--ra', zip], { hanGiay: 100, env: { ...process.env, PYTHONUTF8: '1' } }); assert.equal(r.ma, 0, r.ra);
  const j = JSON.parse((await hoi(py, ['-c', 'import sys,zipfile;print(zipfile.ZipFile(sys.argv[1]).read("NTVRenderVideoGame/phien_ban.json").decode())', zip])).ra); assert.match(j.ngay, /^\d{4}-\d\d-\d\d$/); assert.ok(j.ban); assert.match(j.commit, /^([0-9a-f]{7}\+?)?$/);
});
const timPy = async () => { for (const l of ['python3.13', 'python3', 'python']) if ((await hoi(l, ['--version'])).ma === 0) return l; return null; };

test('giữ máy thức: mở khi vẽ, thôi khi xong, tự thôi khi app chết', async (t) => {
  const { giuThuc } = await import('../giu_thuc.mjs'), py = await timPy(); if (!py) return t.skip('máy không có Python');
  const song = (p) => { try { process.kill(p, 0); return true; } catch { return false; } }; let pid;
  const ma = await giuThuc(async () => { pid = giuThuc.pid; assert.ok(pid); return 7; }, { nen: 'win32', python: py }); assert.equal(ma, 7); await cho(() => !song(pid), 'thôi giữ');
  await assert.rejects(giuThuc(async () => { pid = giuThuc.pid; throw new Error('hỏng'); }, { nen: 'win32', python: py }), /hỏng/); await cho(() => !song(pid), 'thôi giữ khi lỗi');
  assert.equal(await giuThuc(async () => 1, { nen: 'win32', python: path.join(GOC, 'khong_co') }), 1, 'không mở được thì vẫn vẽ'); await giuThuc(async () => assert.equal(giuThuc.pid, null), { nen: 'linux', python: py });
  const con = spawn(process.execPath, ['--input-type=module', '-e', `import { giuThuc } from ${JSON.stringify(new URL('../giu_thuc.mjs', import.meta.url).href)}; giuThuc(() => new Promise((r) => { console.log(giuThuc.pid); setTimeout(r, 60000); }), { nen: 'win32', python: ${JSON.stringify(py)} });`], { stdio: ['ignore', 'pipe', 'inherit'] });
  pid = Number(await new Promise((r) => con.stdout.once('data', (b) => r(b.toString())))); assert.ok(song(pid)); await new Promise((r) => setTimeout(r, 400)); assert.ok(song(pid), 'còn giữ khi app sống'); con.kill('SIGKILL'); await cho(() => !song(pid), 'tự thôi khi app chết');
});

// Hỏi thẳng Windows: danh sách chương trình đang giữ máy thức phải có python khi đang vẽ (lệnh này cần quyền quản trị, máy CI có).
test('Windows ghi nhận app giữ máy thức lúc vẽ, vẽ xong thì thôi', { skip: !WIN && 'lệnh powercfg chỉ có trên Windows' }, async (t) => {
  const { giuThuc } = await import('../giu_thuc.mjs'), py = await timPy(); if (!py) return t.skip('máy không có Python');
  const xem = async () => { const r = await hoi(path.join(process.env.SystemRoot, 'System32', 'powercfg.exe'), ['/requests']); return r.ma === 0 ? r.ra : null; }, truoc = await xem(); if (truoc === null) return t.diagnostic('POWERCFG: thiếu quyền quản trị, chưa hỏi được Windows');
  const g = await hoi(py, [fileURLToPath(new URL('../giu_thuc.py', import.meta.url)), '--noi']); assert.match(g.ra, /^GIU 1 MAN [01]$/m, g.duoi.join(' ')); t.diagnostic(g.ra);
  await giuThuc(() => cho(async () => /python/i.test(await xem()), 'Windows ghi nhận'), { python: py }); await cho(async () => !/python/i.test(await xem()), 'Windows thôi ghi nhận'); t.diagnostic('POWERCFG: Windows ghi nhận python giữ máy thức rồi thôi');
});

test('cài đặt: mọi bước không có phần trăm đều nói thường mất bao lâu; cùng chặng thì đồng hồ chạy tiếp, sang chặng mới thì đếm lại', async () => {
  const { THUONG_MAT, gioBuoc } = await import('../moi_truong.mjs'), ma = readFileSync(new URL('../moi_truong.mjs', import.meta.url), 'utf8');
  for (const [, b] of ma.matchAll(/bao\(\{ buoc: '([^']+)'/g)) assert.ok(THUONG_MAT[b] || ['Tìm Python 3.13', 'Xong'].includes(b), b);
  const a = gioBuoc({ buoc: 'Mở thử bộ dựng hình', phan: null }, null, 1000); assert.deepEqual([a.tu, a.thuong], [1000, THUONG_MAT['Mở thử bộ dựng hình']]);
  assert.equal(gioBuoc({ buoc: 'Mở thử bộ dựng hình', phan: null }, a, 9000).tu, 1000); assert.equal(gioBuoc({ buoc: 'Xong', phan: 1 }, a, 9000).tu, 9000);
  const t = gioBuoc({ buoc: 'x', phan: .1 }, null, 1), g = gioBuoc({ buoc: 'x', chu: 'đang giải nén', phan: null }, gioBuoc({ buoc: 'x', phan: .9 }, t, 50), 70); assert.equal(g.tu, 70);
});

// Trên Windows lấy Python 3.13 đầy đủ của máy (bản đi kèm app không có venv); trên máy kiểm là bản do setup-python cài.
const PY313 = (WIN ? [process.env.pythonLocation && path.join(process.env.pythonLocation, 'python.exe')] : [process.env.NTV_PYTHON_BPY, '/usr/bin/python3.13', '/usr/local/bin/python3.13']).find((f) => f && existsSync(f));
const RIENG = WIN ? { py: ['Scripts', 'python.exe'], site: ['Lib', 'site-packages'] } : { py: ['bin', 'python'], site: ['lib', 'python3.13', 'site-packages'] }; // thư mục riêng app tạo khi cài bản nhẹ
test('Windows: tắt app giữa lúc tạo thư mục riêng, lần cài sau dựng lại pip rồi mới tải', { skip: !WIN ? 'bài của Windows, Linux có bài riêng ngay dưới' : !PY313 && 'chưa có Python 3.13 đầy đủ' }, async () => {
  const d = path.join(GOC, 'cài dở win'), mt = path.join(d, 'mt'), pip = path.join(mt, ...RIENG.site, 'pip'); let r = await hoi(PY313, ['-m', 'venv', '--without-pip', mt], { hanGiay: 90 }); assert.equal(r.ma, 0, r.duoi.join('\n'));
  mkdirSync(pip, { recursive: true }); writeFileSync(path.join(pip, '__init__.py'), ''); // pip mới chép được một tệp
  const env = { ...process.env, NTV_MOI_TRUONG: mt, NTV_BO_CHAY: path.join(d, 'khong_co'), NTV_TRINH_DUYET: path.join(d, 'khong_co.exe'), PIP_NO_INDEX: '1', PATH: `${path.dirname(PY313)};${process.env.PATH}` }; delete env.NTV_PYTHON;
  r = await hoi(process.execPath, ['--input-type=module', '-e', `const { caiDat } = await import(${JSON.stringify(new URL('../moi_truong.mjs', import.meta.url).href)}); await caiDat(() => {}, () => {}).catch((e) => console.log(e.message));`], { env, hanGiay: 180 });
  assert.match(r.ra, /Tải thư viện không thành công/); r = await hoi(path.join(mt, ...RIENG.py), ['-m', 'pip', '--version'], { hanGiay: 60 }); assert.equal(r.ma, 0, r.duoi.join('\n'));
});

test('tắt app giữa lúc tạo thư mục riêng: lần cài sau làm lại bước đó, không kẹt vì thiếu pip', { skip: WIN && 'Python giả là tệp sh' }, async () => {
  const d = path.join(GOC, 'cài dở'), mt = path.join(d, 'mt'), sh = (f, x) => { mkdirSync(path.dirname(f), { recursive: true }); writeFileSync(f, `#!/bin/sh\n${x}\n`); chmodSync(f, 0o755); };
  sh(path.join(mt, 'bin', 'python'), 'case "$*" in *pip*) echo "No module named pip" >&2; exit 1;; esac; exit 0'); // đúng bản 3.13 nhưng chưa có pip
  sh(path.join(d, 'bin', 'python3.13'), `case "$*" in *"-m venv"*) echo "$*" > "${d}/da_tao"; exit 1;; esac; echo PY 3 13 1`);
  mkdirSync(path.join(mt, 'lib', 'python3.13', 'site-packages', 'pip'), { recursive: true });
  const env = { ...process.env, NTV_MOI_TRUONG: mt, PATH: `${path.join(d, 'bin')}:${process.env.PATH}` }; delete env.NTV_PYTHON;
  const r = await hoi(process.execPath, ['--input-type=module', '-e', `const { caiDat } = await import(${JSON.stringify(new URL('../moi_truong.mjs', import.meta.url).href)}); await caiDat(() => {}, () => {}).catch((e) => console.log(e.message));`], { env, hanGiay: 60 });
  assert.match(r.ra, /Không tạo được môi trường Python/); assert.ok(existsSync(path.join(d, 'da_tao'))); assert.ok(!existsSync(path.join(mt, 'lib', 'python3.13', 'site-packages', 'pip')), 'phần pip chép dở phải bỏ');
});

test('máy tắt ngang lúc cài bộ dựng hình: tệp cụt, thiếu hay hỏng ruột thì không báo sẵn sàng, bấm cài là tự chép lại', { skip: !PY313 && 'chưa có Python 3.13 đầy đủ' }, async () => {
  const mt = path.join(GOC, 'gói cụt'), site = path.join(mt, ...RIENG.site); let r = await hoi(PY313, ['-m', 'venv', '--without-pip', mt], { hanGiay: 60 }); assert.equal(r.ma, 0);
  // pip giả: chép lại gói nào chưa có dist-info, giống pip thật bỏ qua gói đã có tên.
  mkdirSync(path.join(site, 'pip', '_internal', 'cli'), { recursive: true }); for (const t of ['__init__.py', '_internal/__init__.py', '_internal/cli/__init__.py', '_internal/cli/main.py']) writeFileSync(path.join(site, 'pip', t), '');
  writeFileSync(path.join(site, 'pip', '__main__.py'), `import os,hashlib,base64
S=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for g,b in (("bpy","5.3.1"),("numpy","2.0"),("scipy","1.0"),("scikit_image","1.0"),("pillow","1.0")):
  d=f"{S}/{g}-{b}.dist-info"
  if os.path.isdir(d): continue
  t=b"x = 1 # du\\n"; open(f"{S}/{g}.py","wb").write(t); os.mkdir(d); open(d+"/METADATA","w").write(f"Name: {g}\\nVersion: {b}\\n")
  open(d+"/RECORD","w").write(f"{g}.py,sha256={base64.urlsafe_b64encode(hashlib.sha256(t).digest()).decode().rstrip('=')},{len(t)}\\n{g}-{b}.dist-info/RECORD,,\\n")
`);
  r = await hoi(path.join(mt, ...RIENG.py), ['-m', 'pip'], {}); assert.equal(r.ma, 0, r.duoi.join('\n'));
  const env = { ...process.env, NTV_MOI_TRUONG: mt, ...(WIN ? { NTV_BO_CHAY: path.join(GOC, 'khong_co'), NTV_GIONG: path.join(T, '..', '..', 'bo_chay', 'giong'), NTV_TRINH_DUYET: path.join(GOC, 'khong_co.exe') } : {}), HTTPS_PROXY: 'http://127.0.0.1:9', https_proxy: 'http://127.0.0.1:9' }; delete env.NTV_PYTHON;
  const chay = async (lam) => { const ra = []; await chayLenh(process.execPath, ['--input-type=module', '-e', `const m = await import(${JSON.stringify(new URL('../moi_truong.mjs', import.meta.url).href)}); ${lam}`], { env, hanGiay: 120, dong: (d, luong) => { if (luong === 'ra') ra.push(d); } }).xong; return ra.join('\n'); }; // chỉ lời app trả, không lẫn cảnh báo của node
  const xem = () => chay('const g = (await m.kiemTra()).muc.find((x) => x.ma === "goi"); console.log(g.tot, g.chu);'), cai = () => chay('await m.caiDat(() => {}, () => {}).catch((e) => console.log(e.message));');
  const bpy = path.join(site, 'bpy.py'), du = readFileSync(bpy, 'utf8'); assert.match(await xem(), /^true/);
  for (const [ten, lam] of [['cụt', () => writeFileSync(bpy, 'x = ')], ['mất', () => rmSync(bpy)], ['chưa có danh sách tệp', () => { rmSync(path.join(site, 'bpy-5.3.1.dist-info', 'RECORD')); writeFileSync(bpy, 'x = '); }]]) {
    lam(); assert.match(await xem(), /^false .*bpy/, ten); assert.doesNotMatch(await cai(), /Blender/, ten); assert.equal(readFileSync(bpy, 'utf8'), du, ten); assert.match(await xem(), /^true/, ten);
  }
  const do_ = path.join(mt, 'cai_do.txt'); assert.ok(!existsSync(do_), 'cài xong thì hết dấu cài dở');
  writeFileSync(bpy, '('.repeat(du.length)); writeFileSync(do_, ''); assert.match(await xem(), /^false .*chưa xong/); assert.doesNotMatch(await cai(), /Blender/); assert.equal(readFileSync(bpy, 'utf8'), du, 'đủ cỡ mà hỏng ruột'); assert.match(await xem(), /^true/);
  // Cài đủ tệp mà mở không được (Windows thiếu thư viện của Microsoft): không được nói là sẵn sàng.
  rmSync(path.join(site, 'bpy-5.3.1.dist-info'), { recursive: true }); const pip = path.join(site, 'pip', '__main__.py'); writeFileSync(pip, readFileSync(pip, 'utf8').replace('x = 1 # du', 'import khong_co')); assert.match(await cai(), /Blender nhưng không mở được/); assert.match(await xem(), /^false .*chưa xong/);
});
