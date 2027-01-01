import test, { after } from 'node:test';
import assert from 'node:assert/strict';
import http from 'node:http';
import { spawnSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { chmodSync, existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import zlib from 'node:zlib';
import { fileURLToPath } from 'node:url';

const T = path.dirname(fileURLToPath(import.meta.url)), GOC = mkdtempSync(path.join(tmpdir(), 'ntv kho tn '));
Object.assign(process.env, { NTV_DU_AN: path.join(GOC, 'du_an'), NTV_TU_TAO: path.join(GOC, 'tu_tao'), NTV_KHO_TN: path.join(GOC, 'kho_tn'), NTV_MOI_TRUONG: path.join(GOC, 'mt'), NTV_CLAUDE: path.join(T, 'claude_gia.mjs'), NTV_PYTHON: path.join(T, 've_gia.mjs'), PHIM_MAY_VE: 'CYCLES', NTV_KIEU_VE: 'ky', NTV_TRINH_DUYET: path.join(GOC, 'khong_co') });
chmodSync(process.env.NTV_PYTHON, 0o755);
const { KhoTaiNguyen, coPng, docChinh, docZip, nganAmThanh, nganLogo, npzLanh, thamSoAnh } = await import('../kho_tai_nguyen.mjs');
const { Xuong } = await import('../tu_tao.mjs'), { AN, TN, docYeuCau, loiNhac } = await import('../kho.mjs'), { HangDoi } = await import('../viec.mjs'), { khoaCanh } = await import('../canh_nhanh.mjs'), { taoServer, moCong } = await import('../server.mjs');
const { timFfmpeg } = await import('../moi_truong.mjs');
const FF = !spawnSync(timFfmpeg(), ['-version']).error; // máy không có ffmpeg thì bỏ các bài đọc ảnh
after(() => { try { rmSync(GOC, { recursive: true, force: true, maxRetries: 20, retryDelay: 250 }); } catch { /* Windows còn giữ tệp tạm */ } });

/* ── đồ nghề ── */
const crc = (b) => zlib.crc32(b);
function zip(ds, { nen = false, co = 0, khai } = {}) {
  const ra = [], ml = []; let vt = 0;
  for (const [ten, b] of ds) {
    const t = Buffer.from(ten), d = nen ? zlib.deflateRawSync(b) : b, h = Buffer.alloc(30), c = Buffer.alloc(46);
    h.writeUInt32LE(0x04034b50, 0); h.writeUInt16LE(co, 6); h.writeUInt16LE(nen ? 8 : 0, 8); h.writeUInt32LE(crc(b), 14); h.writeUInt32LE(d.length, 18); h.writeUInt32LE(b.length, 22); h.writeUInt16LE(t.length, 26);
    c.writeUInt32LE(0x02014b50, 0); c.writeUInt16LE(co, 8); c.writeUInt16LE(nen ? 8 : 0, 10); c.writeUInt32LE(crc(b), 16); c.writeUInt32LE(d.length, 20); c.writeUInt32LE(khai ?? b.length, 24); c.writeUInt16LE(t.length, 28); c.writeUInt32LE(vt, 42);
    ra.push(h, t, d); ml.push(c, t); vt += 30 + t.length + d.length;
  }
  const m = Buffer.concat(ml), e = Buffer.alloc(22); e.writeUInt32LE(0x06054b50, 0); e.writeUInt16LE(ds.length, 8); e.writeUInt16LE(ds.length, 10); e.writeUInt32LE(m.length, 12); e.writeUInt32LE(vt, 16);
  return Buffer.concat([...ra, m, e]);
}
const npy = (descr, shape, than) => { const t = `{'descr': '${descr}', 'fortran_order': False, 'shape': (${shape}), }`.padEnd(117) + '\n', d = Buffer.alloc(10); d.write('\x93NUMPY', 'latin1'); d[6] = 1; d.writeUInt16LE(t.length, 8); return Buffer.concat([d, Buffer.from(t), than]); };
const NPZ = zip([['v.npy', npy('<f4', '3, 3', Buffer.alloc(36))], ['f.npy', npy('<i4', '1, 3', Buffer.alloc(12))]]);
const khuc = (l, d) => { const t = Buffer.from(l, 'latin1'), a = Buffer.alloc(4), c = Buffer.alloc(4); a.writeUInt32BE(d.length); c.writeUInt32BE(crc(Buffer.concat([t, d]))); return Buffer.concat([a, t, d, c]); };
function png(r, c, mau = [200, 60, 60, 255]) { const h = Buffer.alloc(13); h.writeUInt32BE(r, 0); h.writeUInt32BE(c, 4); h.set([8, 6, 0, 0, 0], 8); const d = Buffer.alloc((r * 4 + 1) * c); for (let y = 0; y < c; y++) for (let x = 0; x < r; x++) d.set(mau, y * (r * 4 + 1) + 1 + x * 4); return Buffer.concat([Buffer.from('\x89PNG\r\n\x1a\n', 'latin1'), khuc('IHDR', h), khuc('IDAT', zlib.deflateSync(d)), khuc('IEND', Buffer.alloc(0))]); }
let stt = 0, xem = null; const lenh = [];
/** Bộ đọc mô hình giả: ghi đúng các tệp do_vat.py phải ghi. */
const dungGia = async (ts) => { lenh.push(ts); if (ts[0] === 'nhap') { writeFileSync(path.join(ts[2], 'luoi.npz'), NPZ); writeFileSync(path.join(ts[2], 'anh.png'), png(64, 48)); writeFileSync(path.join(ts[2], 'thong_tin.json'), JSON.stringify({ goc: [2, .6, .9], tam_giac: 1200, nhac: 'Đã giảm bớt chi tiết.' })); xem?.(ts); } return { goc: [2, .6, .9], tam_giac: 1200 }; };
const xuongMoi = (d = `x${++stt}`) => new Xuong({ thuMuc: path.join(GOC, d), ve: async (_, anh) => writeFileSync(anh, png(32, 18)) });
const khoMoi = ({ d = `k${++stt}`, xuong = xuongMoi() } = {}) => new KhoTaiNguyen({ thuMuc: path.join(GOC, d), xuong, dungDoVat: dungGia });
const luong = async function* (b) { yield b.subarray(0, b.length >> 1); yield b.subarray(b.length >> 1); };
const nhap = (k, ten, b, them = {}) => k.nhap(luong(b), { ten, vanThem: true, ...them });   // các bài thử dùng chung một tệp nên bỏ qua bước báo trùng, trừ bài riêng về trùng
const GLB = (j = { asset: { version: '2.0' } }) => { let t = JSON.stringify(j); t = t.padEnd(Math.ceil(t.length / 4) * 4); const h = Buffer.alloc(20); h.write('glTF', 0); h.writeUInt32LE(2, 4); h.writeUInt32LE(20 + t.length, 8); h.writeUInt32LE(t.length, 12); h.write('JSON', 16); return Buffer.concat([h, Buffer.from(t)]); };
const YC = { prompt: 'Hổ chạy', boi_canh: 'rung', chat_luong: 'nhap', dai: 2, nhan_vat: [{ ten: 'ho' }], loi_thoai: [] };
const mon = (k, ma) => k.tomTat().mon.find((x) => x.ma === ma);

test('nhập đồ vật: tên từ tệp, cỡ, chỉnh, mở lại vẫn còn, không để lại rác', async () => {
  const k = khoMoi({ d: 'mo_lai' }), r = await nhap(k, 'C:\\tải về\\ghe_da-cu.glb', GLB()), ma = r.mon[0];
  assert.match(ma, /^dv_[a-f0-9]{6}$/); assert.equal(r.nhac, 'Đã giảm bớt chi tiết.');
  assert.deepEqual([mon(k, ma).ten, mon(k, ma).kich, mon(k, ma).muc, mon(k, ma).nguon], ['Ghe da cu', [2, .6, .9], 'do_vat', 'rieng']);
  assert.deepEqual(readdirSync(k.d(ma)).sort(), ['anh.png', 'goc.glb', 'luoi.npz', 'tn.json']); assert.ok(!readdirSync(k.goc).some((f) => f.startsWith('tam_')));
  await k.sua(ma, { ten: 'Ghế đá', chinh: { co: 2, xoay: -90, mau: '#FF0000', la: 1 } });
  assert.deepEqual(mon(k, ma).chinh, { co: 2, xoay: 270, lat: [0, 0], mau: '#ff0000' }); assert.equal(lenh.at(-1)[0], 'anh'); assert.match(lenh.at(-1)[1], /tam_[a-f0-9]{8}$/, 'chụp ở chỗ riêng, không ghi thẳng vào kho');
  await assert.rejects(k.sua(ma, { ten: ' ' }), /không được để trống/); await assert.rejects(k.sua('dv_000000', {}), /Không tìm thấy/);
  const m = khoMoi({ d: 'mo_lai' }); assert.equal(mon(m, ma).ten, 'Ghế đá'); assert.deepEqual(TN.get(ma).chinh, { co: 2, xoay: 270, lat: [0, 0], mau: '#ff0000' });
  assert.equal(mon(m, (await nhap(m, 'Ghế đá.stl', Buffer.from('solid'))).mon[0]).ten, 'Ghế đá 2');
  await m.sua(ma, { chinh: { co: 20 } }); await m.sua(ma, { chinh: { co: 1e9 } }); assert.equal(mon(m, ma).chinh.co, 20);
  assert.deepEqual(docChinh({ co: 1e9, xoay: NaN, mau: 'đỏ' }), { co: 20, xoay: 0, lat: [0, 0], mau: null });
  // lật: đổi chỗ các cạnh, giữ nguyên khi chỉ chỉnh thứ khác, giá trị lạ thì bỏ qua
  await m.sua(ma, { chinh: { co: 1, lat: [90, 0] } }); assert.deepEqual(mon(m, ma).kich, [2, .9, .6]); await m.sua(ma, { chinh: { lat: [90, 270] } }); assert.deepEqual(mon(m, ma).kich, [.6, .9, 2]); await m.sua(ma, { chinh: { co: 2, lat: [45, 0] } }); assert.deepEqual([mon(m, ma).chinh.lat, mon(m, ma).kich], [[90, 270], [1.2, 1.8, 4]]);
});

test('tệp lạ và tệp hỏng bị từ chối bằng câu dễ hiểu', async () => {
  const k = khoMoi();
  for (const [ten, b, loi] of [['a.blend', 'x', /\.glb/], ['a.exe', 'x', /chưa nhận loại/], ['a', 'x', /chưa nhận loại/], ['a.glb', '', /rỗng/], ['a.zip', 'x', /nén này bị hỏng/], ['a.ntv', 'x', /\.ntv này bị hỏng/], ['a.png', 'chữ', /Không đọc được ảnh/], ['a.heic', '\0\0\0\x18ftypheic', /HEIC/]]) await assert.rejects(nhap(k, ten, Buffer.from(b)), (e) => e.constructor.name === 'SaiYeuCau' && loi.test(e.message), ten);
  assert.equal(k.ds.size, 0); assert.deepEqual(readdirSync(k.goc), []);
  await assert.rejects(k.nhap((async function* () { yield Buffer.alloc(150e6); yield Buffer.alloc(150e6); })(), { ten: 'a.glb' }), (e) => e.ma === 413);
});

test('tệp nén: chọn đúng mô hình, không thoát thư mục, không nở lớn', async () => {
  const k = khoMoi(), z = zip([['xe/doc.txt', Buffer.from('a')], ['xe/m.gltf', Buffer.from(JSON.stringify({ buffers: [{ uri: 'tep/m.bin' }] }))], ['xe/tep/m.bin', Buffer.from('b')], ['../../thoat.txt', Buffer.from('c')], ['/goc.txt', Buffer.from('c')], ['xe/m.obj', Buffer.from('v')], ['anh/da.png', Buffer.from('p')]], { nen: true });
  let kem; xem = (ts) => { kem = readdirSync(path.dirname(ts[1]), { recursive: true }).sort(); };
  const { mon: [ma] } = await nhap(k, 'Xe đẩy.zip', z); assert.equal(mon(k, ma).ten, 'Xe đẩy'); assert.match(lenh.at(-1)[1], /m\.gltf$/); assert.ok(existsSync(k.d(ma, 'goc.zip')));
  xem = null; assert.deepEqual(kem, ['m.gltf', 'tep', path.join('tep', 'm.bin'), 'textures', path.join('textures', 'da.png')].sort());
  assert.ok(!existsSync(path.join(GOC, 'thoat.txt')) && !existsSync(path.join(k.goc, 'thoat.txt')));
  await assert.rejects(nhap(k, 'a.zip', zip([['a.txt', Buffer.from('x')]])), /không có mô hình/);
  assert.throws(() => docZip(zip([['a.glb', Buffer.from('x')]], { co: 1 })), /mật khẩu/); assert.throws(() => docZip(zip([['a', Buffer.from('x')]], { khai: 3e9 })), (e) => e.ma === 413);
  const no = zip([['a.glb', Buffer.alloc(5e6)]], { nen: true, khai: 10 }); assert.throws(() => docZip(no)[0].lay(), /bị hỏng/, 'khai nhỏ mà nở to');
});

test('lưới từ máy khác: chỉ nhận mảng số', async () => {
  const thu = (b) => { const f = path.join(GOC, 'l.npz'); writeFileSync(f, b); return npzLanh(f); };
  assert.ok(await thu(NPZ)); assert.ok(await thu(zip([['v.npy', npy('<f4', '3, 3', Buffer.alloc(36))]], { nen: true })));
  assert.ok(!await thu(zip([['v.npy', npy('|O', '1,', Buffer.alloc(9))]]))); assert.ok(!await thu(zip([['v.npy', npy('<f4', '9, 9', Buffer.alloc(36))]]))); assert.ok(!await thu(zip([['v.txt', Buffer.from('a')]]))); assert.ok(!await thu(Buffer.from('x'))); assert.ok(!await thu(zip([])));
});

test('xóa vào thùng rác, hoàn tác, xóa hẳn, tự dọn sau 30 ngày; món có sẵn thì ẩn', async () => {
  const x = xuongMoi(), k = khoMoi({ d: 'rac', xuong: x }), dv = (await nhap(k, 'Thùng gỗ.glb', GLB())).mon[0], gau = (await x.luu({ nhom: 'nhan_vat', loai: 'thu', ten: 'Gấu Mật' })).ma;
  await k.xoa({ ma: [dv, gau, 'ho'] });
  let t = k.tomTat(); assert.deepEqual(t.rac.map((r) => r.ma).sort(), [dv, gau].sort()); assert.equal(t.rac[0].con_ngay, 30); assert.ok(t.mon.find((m) => m.ma === 'ho').an); assert.ok(!t.mon.some((m) => m.ma === dv || m.ma === gau));
  assert.ok(!existsSync(k.d(dv)) && !existsSync(x.d(gau)) && existsSync(k.anhRac(gau))); assert.ok(!TN.has(dv)); assert.deepEqual(x.danhSach(), []); assert.ok(existsSync(path.join(T, '..', '..', 'anh', 'ho.png')), 'không xóa tệp của app');
  // Tắt app mở lại: thùng rác và món ẩn vẫn nhớ.
  const k2 = khoMoi({ d: 'rac', xuong: x }); assert.equal(k2.rac.size, 2); assert.ok(AN.has('ho'));
  await x.luu({ nhom: 'nhan_vat', loai: 'thu', ten: 'gấu mật' });
  await k2.khoiPhuc({ ma: [gau, dv, 'ho'] }); assert.equal(AN.size, 0); assert.equal(k2.rac.size, 0); assert.equal(x.lay(gau).ten, 'Gấu Mật 2'); assert.equal(JSON.parse(readFileSync(x.d(gau, 'cong_thuc.json'), 'utf8')).ten, 'Gấu Mật 2'); assert.equal(TN.get(dv).ten, 'Thùng gỗ'); assert.ok(!existsSync(k2.d(dv, 'rac.json')));
  await assert.rejects(k2.xoa({ ma: k2.dsSan().filter((c) => c.muc === 'boi_canh').map((c) => c.ma) }), /giữ lại ít nhất một bối cảnh/); assert.equal(AN.size, 0); await assert.rejects(k2.xoa({ ma: ['dv_000000'] }), /Không tìm thấy/); await assert.rejects(k2.xoa({ ma: ['../x'] }), /Không tìm thấy/); await assert.rejects(k2.xoa({}), /Chưa chọn/);
  await k2.xoa({ ma: [dv, gau] }); await k2.xoaHan({ ma: [gau] }); assert.ok(!existsSync(k2.r(gau))); await assert.rejects(k2.khoiPhuc({ ma: [gau] }), /Không tìm thấy/);
  const f = k2.r(dv, 'rac.json'), r = JSON.parse(readFileSync(f, 'utf8')); writeFileSync(f, JSON.stringify({ ...r, xoa_luc: Date.now() - 31 * 86400e3 }));
  const k3 = khoMoi({ d: 'rac', xuong: x }); assert.equal(k3.tomTat().rac.length, 0, 'quá hạn thì thôi hiện ngay'); await k3.donRac(); assert.equal(k3.rac.size, 0); assert.ok(!existsSync(k2.r(dv)));
});

test('phim: lấy theo tên hoặc theo lựa chọn, chép vào phim, xóa trong kho không hỏng phim cũ', async () => {
  const k = khoMoi(), ma = async (ten) => (await nhap(k, `${ten}.glb`, GLB())).mon[0], ghe = await ma('Ghế'), da = await ma('Ghế đá'), bong = await ma('Bóng bay');
  const co = (prompt, them = {}) => Object.keys(docYeuCau({ ...YC, prompt, ...them }).yc.tai_nguyen ?? {}).sort();
  assert.deepEqual(co('Hổ chạy qua ghế đá'), [da]); assert.deepEqual(co('Hổ ngồi ghế gỗ'), []); assert.deepEqual(co('Hổ cạnh Ghế và BÓNG BAY'), [ghe, bong].sort()); assert.deepEqual(co('có “ghế” nhỏ'), [ghe]); assert.deepEqual(co('Hổ chạy', { tai_nguyen: [bong] }), [bong]);
  assert.throws(() => co('x', { tai_nguyen: ['dv_000000'] }), /không còn trong kho/); assert.throws(() => co('x', { tai_nguyen: Array.from({ length: 9 }, (_, i) => `dv_00000${i}`) }), /tối đa 8/);
  await k.sua(da, { chinh: { co: 2, xoay: 90 } });
  const h = new HangDoi(); h.keTiep = () => {}; const v = h.tao({ ...YC, prompt: 'Hổ chạy qua ghế đá', tai_nguyen: [bong] }), luu = JSON.parse(readFileSync(h.d(v.id, 'tai_nguyen.json'), 'utf8'));
  assert.deepEqual(luu[da], { ma: da, nhom: 'do_vat', ten: 'Ghế đá', chinh: { co: 2, xoay: 90, lat: [0, 0], mau: null }, goc: [2, .6, .9], kich: [1.2, 4, 1.8], tep: `${da}.npz` }); assert.ok(readFileSync(h.d(v.id, `${da}.npz`)).equals(NPZ)); assert.ok(!JSON.stringify(luu).includes(GOC), 'không lộ đường dẫn');
  const n = loiNhac(v); assert.match(n, new RegExp(`"Ghế đá": mã '${da}', ngang 1,2 m, dài 4 m, cao 1,8 m\\n`)); assert.match(n, new RegExp(`mã '${bong}'.*bắt buộc phải thấy`)); assert.match(n, /p\.do_vat\('dv_\w+', s, ngang, cao=0, co=1, xoay=0, theo=None\)/); assert.ok(!n.includes('p.tam_anh('));
  const canh = h.d(v.id, 'canh.py'); writeFileSync(canh, '# cảnh'); const k1 = khoaCanh(canh, 2); writeFileSync(h.d(v.id, `${da}.npz`), 'khác'); assert.notEqual(khoaCanh(canh, 2), k1, 'đổi món thì dựng lại cảnh'); writeFileSync(h.d(v.id, `${da}.npz`), NPZ);
  await k.xoa({ ma: [da, bong] }); v.trang_thai = 'xong';
  const s = h.sua(v.id, { yeu_cau: 'thêm Ghế bên trái' }); assert.deepEqual(Object.keys(s.tai_nguyen).sort(), [ghe, da, bong].sort()); for (const m of [ghe, da, bong]) assert.ok(existsSync(h.d(s.id, `${m}.npz`))); assert.ok(!JSON.stringify(s.tai_nguyen).includes('chon')); assert.ok(!(ghe in v.tai_nguyen));
  assert.ok(existsSync(h.d(h.banDep(v.id, {}).id, 'tai_nguyen.json')));
  const n0 = readdirSync(h.goc).length; rmSync(k.d(ghe, 'luoi.npz')); assert.throws(() => h.tao({ ...YC, tai_nguyen: [ghe] }), /không còn trong kho/); assert.equal(readdirSync(h.goc).length, n0, 'không để lại thư mục dở');
  assert.ok(!existsSync(h.d(h.tao(YC).id, 'tai_nguyen.json')), 'phim không dùng món nào thì như cũ');
});

test('xóa khi app đang chụp lại ảnh: Hoàn tác vẫn được, ảnh cũ không đè ảnh mới', async () => {
  const d = `k${++stt}`, xuong = xuongMoi(); let mo; const cho = () => new Promise((r) => { mo = r; }), dung = async (ts) => { if (ts[0] !== 'anh') return dungGia(ts); await cho(); mkdirSync(ts[1], { recursive: true }); writeFileSync(path.join(ts[1], 'anh.png'), png(9, 9)); return {}; };
  const k = new KhoTaiNguyen({ thuMuc: path.join(GOC, d), xuong, dungDoVat: dung }), [ma] = (await nhap(k, 'Thùng.glb', GLB())).mon, doi = async () => { while (!mo) await new Promise((r) => setTimeout(r, 5)); };
  const p = k.sua(ma, { chinh: { mau: '#ff0030' } }); await doi(); await k.xoa({ ma: [ma] }); mo(); await p;
  assert.ok(!existsSync(k.d(ma)), 'món đã xóa không sống lại'); await k.khoiPhuc({ ma: [ma] }); assert.equal(mon(k, ma).chinh.mau, '#ff0030'); assert.equal(k.rac.size, 0);
  // chỉnh tiếp trong lúc đang chụp: ảnh của lần chỉnh cũ bị bỏ
  mo = null; const q = k.sua(ma, { chinh: { co: 2 } }); await doi(); const m1 = mo; mo = null; const r = k.sua(ma, { chinh: { co: 3 } }); await doi(); m1(); await q; assert.equal(coPng(k.d(ma, 'anh.png')).rong, 64); mo(); await r; assert.equal(coPng(k.d(ma, 'anh.png')).rong, 9);
  // vỏ rỗng do bản app cũ để lại: vẫn khôi phục được, mở app thì dọn
  await k.xoa({ ma: [ma] }); mkdirSync(k.d(ma)); writeFileSync(k.d(ma, 'anh.png'), ''); await k.khoiPhuc({ ma: [ma] }); assert.ok(mon(k, ma));
  await k.xoa({ ma: [ma] }); mkdirSync(k.d(ma)); writeFileSync(k.d(ma, 'anh.png'), ''); const k2 = khoMoi({ d, xuong }); assert.ok(!existsSync(k2.d(ma))); await k2.khoiPhuc({ ma: [ma] }); assert.ok(mon(k2, ma)); assert.deepEqual(readdirSync(k2.goc).filter((f) => f.startsWith('tam_')), []);
});

test('mất thẻ thùng rác (đĩa đầy lúc xóa): mở lại app vẫn thấy món và khôi phục được', async () => {
  const k = khoMoi({ d: 'mat_the' }), [ma] = (await nhap(k, 'Thùng.glb', GLB())).mon; await k.xoa({ ma: [ma] }); writeFileSync(k.r(ma, 'rac.json'), '');
  const m = khoMoi({ d: 'mat_the' }), r = m.tomTat().rac[0]; assert.deepEqual([r.ma, r.ten, r.con_ngay], [ma, 'Thùng', 30]); await m.khoiPhuc({ ma: [ma] }); assert.equal(mon(m, ma).ten, 'Thùng');
});

test('gói nén có tệp phụ lạ vẫn thêm được mô hình', async () => {
  const k = khoMoi(), z = (ds) => nhap(k, 'Thùng.zip', zip(ds));
  assert.equal((await z([['a', Buffer.from('x')], ['a/thung.glb', GLB()]])).mon.length, 1); assert.equal((await z([['thung.glb', GLB()], [`${'ả'.repeat(130)}.txt`, Buffer.from('x')], [`${'ả'.repeat(130)}.png`, Buffer.from('x')]])).mon.length, 1);
  assert.equal((await z([['a.png', Buffer.from('x')], ['a.png/thung.glb', GLB()]])).mon.length, 1);
  // Linux đếm tên theo byte (tối đa 255), Windows đếm theo chữ nên tên này vẫn hợp lệ ở đó.
  if (process.platform !== 'win32') await assert.rejects(z([[`${'ả'.repeat(130)}.glb`, GLB()]]), (e) => e.constructor.name === 'SaiYeuCau' && /quá dài/.test(e.message));
});

test('thêm lại đúng món đã có thì báo, bấm Vẫn thêm mới thêm', { skip: !FF }, async () => {
  const x = xuongMoi(), k = khoMoi({ xuong: x }), v = { vanThem: false }, g = png(60, 40), [ha] = (await nhap(k, 'Gỗ.png', g, v)).mon, [dv] = (await nhap(k, 'Thùng.glb', GLB(), v)).mon, gau = (await x.luu({ nhom: 'nhan_vat', loai: 'thu', ten: 'Gấu Mật' })).ma, n = () => k.tomTat().mon.filter((c) => c.nguon === 'rieng').length;
  assert.deepEqual(await nhap(k, 'khac.png', g, v), { mon: [], nhac: '', trung: [{ i: 0, ma: ha, ten: 'Gỗ' }] }); assert.equal((await nhap(k, 'a.glb', GLB(), v)).trung[0].ma, dv); assert.equal(n(), 3);
  const goi = readFileSync(k.goi(/([a-f0-9]{24})/.exec((await k.xuat({ ma: [ha, dv, gau] })).tep)[1]).tep), r = await nhap(k, 'k.ntv', goi, v); assert.deepEqual([r.mon, r.trung.map((t) => t.ma), n()], [[], [ha, dv, gau], 3]);
  assert.equal(mon(k, (await nhap(k, 'k.ntv', goi, { vanThem: [0] })).mon[0]).ten, 'Gỗ 2'); assert.equal(n(), 4); assert.ok(!('dau' in mon(k, ha)));
  // máy khác: nhận gói rồi thêm chính tệp gốc cũng biết là đã có; xóa rồi thì thêm lại bình thường
  const m = khoMoi(), ra = await nhap(m, 'k.ntv', goi, v); assert.equal(ra.mon.length, 3); assert.equal((await nhap(m, 'k.ntv', goi, v)).trung.length, 3); assert.equal((await nhap(m, 'Gỗ.png', g, v)).trung.length, 1); await m.xoa({ ma: [ra.mon[0]] }); assert.equal((await nhap(m, 'Gỗ.png', g, v)).mon.length, 1);
});

test('tên không dấu vẫn nhận ra khi kể có dấu', async () => {
  const k = khoMoi(), them = async (t) => (await nhap(k, t, GLB())).mon[0], xe = await them('Xe_nuoc_mia.glb'), cho = await them('cho.glb'), dua = await them('Cây dừa.glb'), co = (prompt) => Object.keys(docYeuCau({ ...YC, prompt }).yc.tai_nguyen ?? {}).sort();
  for (const s of ['Bên đường có xe nước mía', 'có Xe Nước Mía ở đó', 'xe nuoc mia']) assert.deepEqual(co(s), [xe], s);
  assert.deepEqual(co('Cho hổ chạy, chó sủa'), [cho]); assert.deepEqual(co('Chó sủa cho vui'), []); assert.deepEqual(co('có “chó” và Chó'), [cho]); assert.deepEqual(co('cay dua'), [dua]); assert.deepEqual(co('Đêm 𝒳 cây dừa'), [dua]);
  assert.deepEqual(co('cây dứa to'), []); assert.deepEqual(co('Hổ mệt quá nên ngồi nghỉ dưới cay dua'), [], 'người gõ có dấu thì chữ không dấu không phải gõ tắt');
  const dua2 = await them('Cây dứa.glb'); assert.deepEqual(co('ho ngoi duoi cay dua'), [], 'bỏ dấu thì trùng tên món khác: không đoán'); assert.deepEqual(co('hổ ngồi dưới cây dứa'), [dua2]);
  const ghe = await them('Ghế.glb'); assert.deepEqual(co('ho ngoi len ghe'), []); assert.deepEqual(co('Hổ ngồi lên “ghế”'), [ghe]);
});

test('tắt app khi đang đọc mô hình: dừng việc và dọn tệp tạm', async () => {
  const k = khoMoi(), t = k.chayDoVat; delete k.dungDoVat; let tam, dung; k.dungDoVat = (ts, th) => k.voiTam((d) => { tam = d; const s = k.gopDung(th); return new Promise((_, r) => { dung = s; s.addEventListener('abort', () => setTimeout(() => r(new Error('dừng')), 30)); }); }); assert.ok(t);
  const p = nhap(k, 'a.glb', GLB()).catch((e) => e); while (!tam) await new Promise((r) => setTimeout(r, 5)); assert.ok(existsSync(tam)); await k.dung(); assert.ok(dung.aborted); assert.ok((await p) instanceof Error); assert.deepEqual(readdirSync(k.goc), []);
});

test('món ẩn: Claude không tự chọn, chọn đích danh vẫn dùng được', async () => {
  const k = khoMoi(), nhac = (x) => loiNhac({ id: 'abc123', ...docYeuCau({ ...YC, ...x }).yc });
  assert.doesNotMatch(nhac({}), /đã ẩn/); await k.xoa({ ma: ['ho', 'gio', 'rung'] });
  const n = nhac({ nhan_vat: [], boi_canh: 'tu_chon' }); assert.match(n, /đã ẩn, không tự chọn.*'ho' \(Hổ Vằn Lửa\), 'gio'/); assert.match(n, /Bối cảnh: bạn tự chọn 'pho' \(thành phố\) hoặc một bối cảnh mẫu/); assert.doesNotMatch(n, /bạn tự chọn 'rung'/); assert.match(n, /Bối cảnh người dùng đã ẩn, không tự chọn.*: 'rung' \(đường rừng\)\n/);
  assert.match(nhac({}), /p\.them\('ho'/); assert.doesNotMatch(nhac({}), /'ho' \(Hổ/); await k.khoiPhuc({ ma: ['ho', 'gio', 'rung'] });
  // Mẫu mau_... cũng ẩn được: bỏ khỏi danh sách gợi ý và nói rõ là đã ẩn.
  const mau = () => nhac({ nhan_vat: [], boi_canh: 'tu_chon' }); assert.match(mau(), /- 'mau_vit' Vịt con/); assert.equal(k.tomTat().mon.find((c) => c.ma === 'mau_vit').an, false);
  await k.xoa({ ma: ['mau_vit', 'mau_pho_tet'] }); assert.doesNotMatch(mau(), /- 'mau_(vit|pho_tet)'/); assert.match(mau(), /Bối cảnh người dùng đã ẩn, không tự chọn.*'mau_pho_tet' \(/); assert.match(mau(), /đã ẩn, không tự chọn.*'mau_vit' \(Vịt con\)/); assert.equal(k.tomTat().mon.find((c) => c.ma === 'mau_vit').an, true); await k.khoiPhuc({ ma: ['mau_vit', 'mau_pho_tet'] });
  // Ẩn hết bối cảnh mẫu thì không hứa mẫu nào ở bên dưới; nơi người dùng chọn đích danh thì không bị kể là đã ẩn.
  const het = k.dsSan().filter((c) => c.muc === 'boi_canh' && c.ma !== 'pho').map((c) => c.ma); await k.xoa({ ma: het });
  assert.match(mau(), /Bối cảnh: bạn tự chọn 'pho' \(thành phố\) cho hợp câu chuyện/); assert.doesNotMatch(mau(), /bối cảnh mẫu bên dưới|Bối cảnh mẫu, dùng/);
  assert.match(mau(), /Bối cảnh người dùng đã ẩn.*'mau_pho_tet'/); const chon = nhac({ boi_canh: 'rung', boi_canh_them: ['pho'] }); assert.doesNotMatch(chon, /đã ẩn.*'rung'/); await k.khoiPhuc({ ma: het });
});

test('hình ảnh: chuẩn hóa, giữ nền trong, giới hạn cỡ', { skip: !FF }, async () => {
  const k = khoMoi(), { mon: [ma] } = await nhap(k, 'biển_hiệu.PNG', png(3000, 1000, [0, 200, 0, 90]));
  assert.deepEqual([mon(k, ma).ten, mon(k, ma).rong, mon(k, ma).cao], ['Biển hiệu', 2048, 683]); assert.equal(readFileSync(k.d(ma, 'goc.png'))[25], 6, 'còn nền trong'); assert.equal(coPng(k.d(ma, 'anh.png')).rong, 640);
  for (const duoi of ['jpg', 'bmp', 'gif', 'tiff']) { const f = path.join(GOC, `a.${duoi}`), g = path.join(GOC, 'a.png'); writeFileSync(g, png(100, 50)); assert.equal(spawnSync(timFfmpeg(), ['-y', '-loglevel', 'error', '-i', g, '-frames:v', '1', f]).status, 0); const { mon: [m] } = await nhap(k, `Ảnh ${duoi}.${duoi}`, readFileSync(f)); assert.deepEqual([mon(k, m).rong, mon(k, m).cao], [100, 50], duoi); }
  await assert.rejects(nhap(k, 'a.png', png(8, 8)), /nhỏ quá/); await assert.rejects(nhap(k, 'a.png', png(50, 50).subarray(0, 60)), /bị hỏng/);
  assert.ok(thamSoAnh('gif', 'a', 'b', 1).join(' ').includes('-protocol_whitelist file'));
  const v = docYeuCau({ ...YC, prompt: 'Có biển hiệu bên đường' }).yc, n = loiNhac({ id: 'abc123', ...v }); assert.match(n, new RegExp(`Hình ảnh "Biển hiệu": mã '${ma}', 2048x683 điểm, rộng gấp 3 lần cao`)); assert.match(n, /p\.tam_anh\('ha_\w+', s, ngang, rong\)/); assert.equal(v.tai_nguyen[ma].tep, `${ma}.png`);
});

test('chia sẻ: xuất nhiều món, nhập ở máy khác; gói xấu bị chặn', { skip: !FF }, async () => {
  const x = xuongMoi(), a = khoMoi({ xuong: x }), dv = (await nhap(a, 'Ghế đá.glb', GLB())).mon[0], ha = (await nhap(a, 'Biển.png', png(300, 200))).mon[0], gau = (await x.luu({ nhom: 'nhan_vat', loai: 'thu', ten: 'Gấu Mật', tinh: 'hiền' })).ma;
  await a.sua(dv, { chinh: { co: 3 } }); await assert.rejects(a.xuat({ ma: ['ho'] }), /máy nào cài app cũng có/);
  const khoa = /goi\/([a-f0-9]{24})\.ntv$/.exec((await a.xuat({ ma: [dv, ha, gau, 'ho'] })).tep)[1], goi = readFileSync(a.goi(khoa).tep); assert.equal(a.goi(khoa).ten, 'Kho NTV 3 món.ntv'); assert.ok(!goi.includes(GOC));
  const y = xuongMoi(), b = khoMoi({ xuong: y }), r = await nhap(b, 'kho.ntv', goi); assert.equal(r.mon.length, 3); assert.equal(r.nhac, '');
  const [d2, h2, g2] = r.mon.map((m) => mon(b, m)); assert.deepEqual([d2.ten, d2.chinh.co, d2.kich], ['Ghế đá', 3, [6, 1.8, 2.7]]); assert.deepEqual([h2.ten, h2.rong], ['Biển', 300]); assert.equal(g2.ten, 'Gấu Mật'); assert.equal(y.danhSach()[0].tinh, 'hiền'); assert.ok(y.danhSach()[0].anh);
  assert.equal(mon(b, (await nhap(b, 'kho.ntv', goi)).mon[0]).ten, 'Ghế đá 2', 'nhập lại thì thêm bản mới, không đè');
  // Sửa mục lục rồi đóng gói lại như kẻ xấu.
  const n = goi.readUInt32LE(8), ml = () => JSON.parse(goi.toString('utf8', 12, 12 + n)), than = goi.subarray(12 + n), dong = (j, t = than) => { const m = Buffer.from(JSON.stringify(j)), d = Buffer.alloc(4); d.writeUInt32LE(m.length); return Buffer.concat([goi.subarray(0, 8), d, m, t]); }, c = khoMoi();
  const hong = async (doi, loi = /bị hỏng/) => { const j = ml(); j.mon = [j.mon[0]]; const t = than.subarray(0, j.mon[0].tep.reduce((s, e) => s + e.dai, 0)); const t2 = doi(j, t) ?? t; await assert.rejects(nhap(c, 'x.ntv', dong(j, t2)), loi); assert.equal(c.ds.size, 0); };
  await hong((j) => { j.mon[0].tep[0].ten = '../../../thoat.npz'; }); await hong((j) => { j.mon[0].tep[0].dai = 1e12; }); await hong((j) => { j.mon[0].tep[0].dai = -1; }); await hong((j) => { j.mon[0].tep = 'x'; }); await hong((j) => { j.mon[0].the.ten = ''; });
  await hong((j) => { j.mon[0].muc = '__proto__'; }, /Cập nhật app/); await hong((j) => { j.ban = 2; }, /mới hơn/); await hong((_, t) => { const u = Buffer.from(t); u[50] ^= 1; return u; });
  await hong((j) => { const o = zip([['v.npy', npy('|O', '1,', Buffer.alloc(9))]]), e = j.mon[0].tep[0]; e.dai = o.length; e.sha256 = createHash('sha256').update(o).digest('hex'); return Buffer.concat([o, than.subarray(ml().mon[0].tep[0].dai, ml().mon[0].tep[0].dai + ml().mon[0].tep[1].dai)]); });
  await assert.rejects(nhap(c, 'x.ntv', goi.subarray(0, goi.length - 5)), /bị hỏng/); await assert.rejects(nhap(c, 'x.ntv', goi.subarray(0, 40)), /bị hỏng/);
  const j = ml(); j.mon[1].tep[0].sha256 = 'x'; const m = await nhap(c, 'x.ntv', dong(j)); assert.equal(m.mon.length, 2); assert.match(m.nhac, /1 món bị hỏng/);
  assert.deepEqual(readdirSync(c.goc).filter((f) => f.startsWith('tam_')), []);
});

test('chỗ cắm: âm thanh và logo thành một mục, xóa và khôi phục được', async () => {
  const goc = path.join(GOC, 'am'); mkdirSync(path.join(goc, 'am_ab12cd'), { recursive: true }); writeFileSync(path.join(goc, 'am_ab12cd', 'am.wav'), 'RIFF'); writeFileSync(path.join(goc, 'am_ab12cd', 'am.json'), JSON.stringify({ ma: 'am_ab12cd', ten: 'Còi tàu', loai: 'tieng_dong', luc: 5 }));
  const am = { ds: new Map([['am_ab12cd', { ma: 'am_ab12cd', ten: 'Còi tàu', loai: 'tieng_dong', dai: 1, luc: 5 }]]), d: (...t) => path.join(goc, ...t), danhSach() { return [...this.ds.values()]; }, dangKy() { this.dem = (this.dem ?? 0) + 1; } };
  const lg = { tepLogo: () => path.join(GOC, 'lg', 'logo.png'), tepCai: () => path.join(GOC, 'lg', 'logo.json') }; mkdirSync(path.join(GOC, 'lg')); writeFileSync(lg.tepLogo(), png(20, 20)); writeFileSync(lg.tepCai(), '{}');
  const k = khoMoi().cam(nganAmThanh(am, { docWav: (f) => (readFileSync(f, 'latin1').startsWith('RIFF') ? { dai: 1 } : null) })).cam(nganLogo(lg));
  assert.deepEqual(k.tomTat().muc.map((m) => m.ma), ['nhan_vat', 'boi_canh', 'do_vat', 'hinh_anh', 'dong_tac', 'am_thanh', 'logo']);
  await k.xoa({ ma: ['am_ab12cd', 'logo'] }); assert.equal(am.ds.size, 0); assert.ok(!existsSync(lg.tepLogo())); assert.equal(k.tomTat().rac.length, 2);
  await k.khoiPhuc({ ma: ['am_ab12cd', 'logo'] }); assert.equal(am.ds.get('am_ab12cd').ten, 'Còi tàu'); assert.ok(am.dem >= 2 && existsSync(lg.tepLogo()) && existsSync(lg.tepCai())); assert.equal(k.rac.size, 0);
  const khoa = /([a-f0-9]{24})/.exec((await k.xuat({ ma: ['am_ab12cd'] })).tep)[1]; assert.equal(mon(k, (await nhap(k, 'a.ntv', readFileSync(k.goi(khoa).tep))).mon[0]).ten, 'Còi tàu 2');
  await assert.rejects(k.xuat({ ma: ['logo'] }), /không xuất chung/);
});

test('máy chủ: nhập, sửa, xóa, khôi phục, xuất và tải qua trang web', async () => {
  const xuong = xuongMoi(), kho = khoMoi({ xuong }), srv = taoServer({ xuong, kho, xemMoiTruong: async () => ({ muc: [], san: true }) }), { cong } = await moCong(srv, 21000 + (process.pid % 20000));
  const goi = (duong, than, dau = {}) => new Promise((ok, hong) => { const q = http.request({ host: '127.0.0.1', port: cong, path: duong, method: than === undefined ? 'GET' : 'POST', headers: { host: `127.0.0.1:${cong}`, 'content-type': Buffer.isBuffer(than) ? 'application/octet-stream' : 'application/json', ...dau } }, (s) => { const b = []; s.on('data', (c) => b.push(c)).on('end', () => { const t = Buffer.concat(b); let j; try { j = JSON.parse(t); } catch { /* tệp */ } ok({ ma: s.statusCode, dau: s.headers, t, j }); }); }); q.on('error', hong); q.end(than === undefined ? undefined : Buffer.isBuffer(than) ? than : JSON.stringify(than)); });
  try {
    const r = await goi('/api/kho-tn/nhap', GLB(), { 'x-ten-tep': encodeURIComponent('Cột đèn.glb') }), ma = r.j.mon[0]; assert.equal(r.ma, 201);
    assert.equal((await goi('/api/kho-tn/nhap', {})).ma, 415); assert.equal((await goi('/api/kho-tn/nhap', GLB(), { 'x-ten-tep': 'a.exe' })).ma, 400); assert.equal((await goi('/api/kho-tn/nhap', GLB(), { 'x-ten-tep': 'a.glb', origin: 'http://xau.vn' })).ma, 403);
    assert.equal((await goi(`/api/kho-tn/${ma}/sua`, { chinh: { co: 2 } })).ma, 200); const m = (await goi('/api/kho-tn')).j.mon.find((c) => c.ma === ma); assert.deepEqual([m.ten, m.kich], ['Cột đèn', [4, 1.2, 1.8]]);
    assert.equal((await goi(m.anh)).dau['content-type'], 'image/png'); assert.ok((await goi(`/api/kho-tn/${ma}/luoi`)).t.equals(NPZ)); assert.equal((await goi('/api/kho-tn/dv_000000/luoi')).ma, 404);
    const x = await goi('/api/kho-tn/xuat', { ma: [ma] }), g = await goi(x.j.tep); assert.equal(g.t.toString('latin1', 0, 7), 'NTVKHO1'); assert.match(g.dau['content-disposition'], /C%E1%BB%99t%20%C4%91%C3%A8n\.ntv/);
    assert.equal((await goi('/api/kho-tn/xoa', { ma: [ma, 'soi'] })).ma, 200); let t = (await goi('/api/kho-tn')).j; assert.equal(t.rac[0].ma, ma); assert.equal((await goi(t.rac[0].anh)).ma, 200); assert.ok((await goi('/api/kho')).j.thu.find((c) => c.ma === 'soi').an);
    assert.equal((await goi('/api/kho-tn/khoi-phuc', { ma: [ma, 'soi'] })).ma, 200); t = (await goi('/api/kho-tn')).j; assert.equal(t.rac.length, 0); assert.ok(t.mon.some((c) => c.ma === ma) && !t.mon.some((c) => c.an));
    const gau = (await xuong.luu({ nhom: 'nhan_vat', loai: 'thu', ten: 'Gấu' })).ma; assert.equal((await goi(`/api/tu-tao/${gau}/xoa`, {})).ma, 200); assert.equal((await goi('/api/kho-tn')).j.rac[0].ma, gau, 'nút Xóa cũ cũng vào thùng rác'); assert.equal((await goi(`/api/tu-tao/${gau}/xoa`, {})).ma, 404);
    assert.equal((await goi('/api/kho-tn/xoa-han', { ma: [gau] })).ma, 200); assert.equal((await goi('/anh-tn/..%2f..%2fx.png')).ma, 404);
    const v = await goi('/api/viec', { ...YC, tai_nguyen: [ma] }); assert.equal(v.ma, 201); assert.ok(existsSync(path.join(process.env.NTV_DU_AN, v.j.id, `${ma}.npz`)));
  } finally { await srv.hang.tat(); srv.close(); srv.closeAllConnections?.(); }
});
