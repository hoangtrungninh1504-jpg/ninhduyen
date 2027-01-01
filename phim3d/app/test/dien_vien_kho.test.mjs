// Diễn viên có tay chân trong Kho, ô chọn Nhân vật, xưởng tự tạo, lời nhắc cho Claude và phim dài.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { BANG_DV, MAU, mauTrongCanh, nhacMau } from '../mau_san.mjs';
import { AN, RIENG, docYeuCau, laDV, loiNhac } from '../kho.mjs';
import { BANG, canhThu, docCongThuc } from '../tu_tao.mjs';
import { layKho } from '../cover.mjs';
import * as P from '../phim_dai.mjs';

const T = path.dirname(fileURLToPath(import.meta.url)), DS = Object.values(BANG_DV.loai).flatMap((l) => l.mau_san);
const yc = (nv, them = {}) => docYeuCau({ prompt: 'Cả nhóm nhảy múa', boi_canh: 'pho', chat_luong: 'nhap', dai: 12, nhan_vat: nv.map((ten) => ({ ten })), loi_thoai: [], ...them }).yc;

test('mỗi diễn viên có sẵn có mã riêng, ngăn và ảnh tách nền không nặng', () => {
  assert.ok(DS.length >= 110); assert.equal(new Set(DS.map((m) => m.ma)).size, DS.length);
  for (const m of DS) {
    assert.match(m.ma, /^[a-z0-9_]{2,40}$/); assert.ok(m.ten && laDV(m.ma), m.ma);
    const b = readFileSync(path.join(T, '../web/hinh', `nv-${m.ma}.webp`)); assert.equal(b.toString('latin1', 0, 4) + b.toString('latin1', 8, 16), 'RIFFWEBPVP8X', m.ma); assert.ok(b[20] & 0x10 && b.length < 90e3, m.ma);
  }
  for (const [k, l] of Object.entries(BANG_DV.loai)) { assert.ok(l.ngan && l.truong.length, k); assert.ok(BANG.nhan_vat.loai[k], k); assert.ok(l.truong.every((t) => ['so', 'chon', 'mau', 'bat', 'chu'].includes(t.kieu)), k); }
  assert.ok(!laDV('ho') && !laDV('mau_tho') && !laDV('dom_dom') && !laDV('__proto__'));
});

test('chọn diễn viên: tới 8 người, đi xe vẫn tối đa 4, lời nhắc bảo Claude gọi p.dien_vien', () => {
  const tam = DS.slice(0, 8).map((m) => m.ma), v = yc(tam); assert.equal(v.nhan_vat.length, 8);
  assert.throws(() => yc(DS.slice(0, 9).map((m) => m.ma)), /tối đa 8/); assert.throws(() => yc(['ho', 'te', 'sau', 'soi', 'gio']), /tối đa 4/); assert.equal(yc(['ho', 'co_lan', 'cv_ga']).nhan_vat.length, 3);
  assert.throws(() => docYeuCau({ prompt: 'x', boi_canh: 'pho', chat_luong: 'nhap', dai: 12, nhan_vat: [{ ten: 'gio', cuoi: 'co_lan' }], loi_thoai: [] }), /ngồi lên xe/);
  const s = loiNhac({ id: 'abc123', ...yc(['co_lan', 'ho']) }); assert.match(s, /Cô giáo Lan: p\.dien_vien\('co_lan'/); assert.match(s, /p\.them\('ho'/); assert.match(s, /DIEN_VIEN\.md/);
  assert.doesNotMatch(nhacMau({ nhan_vat: true, an: AN }), /co_lan|cv_ga/, 'mẫu diễn viên nằm trong DIEN_VIEN.md, không kê lại trong lời nhắc');
});

test('diễn viên tự tạo: công thức đúng bảng, cảnh xem thử và lời nhắc dùng dien_vien, có trong Cover', () => {
  const ct = docCongThuc({ nhom: 'nhan_vat', loai: 'nguoi', ten: 'Bạn Tí', gia_tri: { tuoi: 999, mau_ao: 'đỏ', la: 1 } }); assert.equal(ct.gia_tri.tuoi, 85); assert.match(ct.gia_tri.mau_ao, /^#/); assert.ok(!('la' in ct.gia_tri));
  assert.match(canhThu(ct), /p\.dien_vien\('nv_xem000'/); assert.match(canhThu(ct), /p\.may_khung\(n, huong=\(/, 'máy đo khung bao thật để nhân vật đầy khung mà không cụt râu, chân'); assert.match(canhThu(docCongThuc({ nhom: 'nhan_vat', loai: 'thu', ten: 'x' })), /p\.them\('nv_xem000'/);
  RIENG.set('nv_aaaaaa', { ...ct, ma: 'nv_aaaaaa' });
  try {
    const v = yc(['nv_aaaaaa']); assert.equal(v.rieng.nv_aaaaaa.loai, 'nguoi'); assert.match(loiNhac({ id: 'abc123', ...v }), /mã 'nv_aaaaaa', diễn viên có tay chân/);
    const ma = layKho().nhan_vat.map((n) => n.ma); for (const m of ['nv_aaaaaa', 'co_lan', 'ho']) assert.ok(ma.includes(m), m);
  } finally { RIENG.delete('nv_aaaaaa'); }
  assert.deepEqual(mauTrongCanh("p.dien_vien('co_lan')"), {}, 'mẫu có sẵn không cần chép công thức'); assert.ok(MAU.has('co_lan'));
});

test('phim dài: diễn viên người dùng chọn được ghi đúng ô dien_vien', () => {
  const v = { dai: 40, loi_thoai: [], chuyen_canh: 'cat', nhan_vat: [{ ten: 'co_lan' }, { ten: 'ho' }], prompt: 'x' }, c = { ten: 'x', dai: 20, noi: 'rung', nhan_vat: ['co_lan', 'ho'], viec: 'đi', ket: '', vao: 'cat', nhac: '', thoai: [], mon: [] };
  const d = P.docDanY(JSON.stringify({ mach: [], chuong: [c, { ...c, nhan_vat: [], dien_vien: ['co_lan'] }] }), v, 40).chuong;
  assert.deepEqual(d[0].dien_vien, ['co_lan']); assert.deepEqual(d[0].nhan_vat.map((n) => n.ten), ['ho']); assert.deepEqual(d[1].dien_vien, ['co_lan']);
  assert.match(P.nhacDanY(v, { tu: 0, den: 40, dy: { chuong: [], mach: [] }, khuc: 1, nhieu: 1 }), /"co_lan" \(Cô giáo Lan, có tay chân/);
});

test('ô tìm nhân vật tìm được theo nhóm và tính, không chỉ theo tên', () => {
  const doc = (f) => readFileSync(path.join(T, '../web/js', f), 'utf8');
  assert.match(doc('tuy_chon.js'), /t\.dataset\.tim/); assert.match(doc('lam_phim.js'), /tim: `\$\{x\.tinh\} \$\{x\.kieu \|\| x\.ngan\}`, nhom: x\.ngan/); assert.match(doc('trang_thai.js'), /x\.ngan \?\? ''/);
});

test('lời nhắc: chỉ mở thư mục của chính phim này, chương thì mở cả phim mẹ; đồ vật thường không lấy mẫu có mặt', () => {
  const nhac = (id) => loiNhac({ id, ...yc(['co_lan']) });
  assert.match(nhac('abc123'), /chỉ mở thư mục của chính phim này \(du_an\/abc123\)/); assert.match(nhac('abc123'), /phim khác của người dùng: không đọc/); assert.match(nhac('abc123'), /Ghi và sửa bằng công cụ Write, Edit\./);
  const chuong = nhac('20270101070104cf1b6ec0002'); assert.match(chuong, /chính phim này \(du_an\/20270101070104cf1b6e\)/); assert.match(chuong, /du_an\/20270101070104cf1b6e\/chuong_0002\/canh\.py/);
  const md = readFileSync(path.join(T, '../DIEN_VIEN.md'), 'utf8'); assert.match(md, /Mọi mẫu `dv_` ở dòng trên đều \*\*có mắt, tay, chân\*\*/); assert.match(md, /chỉ dùng khi lời kể cho món đồ ấy nói, đi hoặc có cảm xúc/); assert.match(md, /đặt bằng `p\.do_vat`/); assert.match(md, /'tay_chan': False, 'co_mat': False/);
});
