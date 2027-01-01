// Câu trả lời của Claude chỉ kể việc có thật trong cảnh; trang ghi đúng tổng thời gian người dùng chờ.
import test from 'node:test';
import assert from 'node:assert/strict';
import { mkdtempSync, readFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';

process.env.NTV_DU_AN = path.join(mkdtempSync(path.join(tmpdir(), 'ntv ghi chu ')), 'du_an');
const { keQua } = await import('../claude.mjs'), { tinhCho } = await import('../viec.mjs'), { docYeuCau, loiNhac } = await import('../kho.mjs');

test('việc kể mà cảnh không có lệnh nào làm thì bị nêu ra, việc có thật thì không', () => {
  const canh = '"""Bé Na mở quà"""\n# CÚ 1 | 0-3 | cận | đứng | ông bà trao quà, pháo hoa\nna.noi(1, "pháo hoa kìa, bắt tay nào")\np.do_vat("dv_hopqua", 0, 0)\n';
  assert.deepEqual(keQua('Bé Na được ông bà trao quà rồi mở hộp quà. Cả nhà xem pháo hoa!', canh), ['trao, tặng đồ', 'mở quà', 'pháo hoa'], 'chữ trong chú thích, lời thoại không phải là bằng chứng');
  assert.deepEqual(keQua('Ông trao quà cho bé. Hai bạn bắt tay, pháo hoa nổ.', "p.tuong_tac('dua_nhan', 1, ong, na)\np.tuong_tac('bat_tay', 3, a, b)\np.hieu_ung(4, 'phao_hoa')"), []);
  assert.deepEqual(keQua('Ông bà mang hộp quà tới trao cho bé.', "p.do_vat('dv_hopqua', .42, 0, cao=.7, theo=ong)"), [], 'quà gắn theo người đi tới trao cũng là có thật');
  assert.deepEqual(keQua('Phim chưa có cảnh mở quà. App không có pháo hoa nên dùng pháo giấy.', canh), []);
  assert.deepEqual(keQua('Hổ bắt tay vào việc, hai xe trao đổi vài câu, gấu mở hộp số.', ''), []);
  assert.deepEqual(keQua('Hổ chạy qua rừng, tuyết rơi trắng trời.', ''), []); assert.deepEqual(keQua(undefined, undefined), []);
});

test('lời nhắc buộc chỉ kể việc có trong bảng cú và trong cảnh', () => {
  const { yc } = docYeuCau({ prompt: 'Ông bà trao quà cho bé, bé mở quà', boi_canh: 'tu_chon', dai: 15, chat_luong: 'nhap', nhan_vat: [] }); assert.match(loiNhac({ id: 'abc123', ...yc }), /Chỉ kể việc có trong bảng cú máy, có lệnh làm thật trong canh\.py/);
});

test('thời gian chờ: gồm chờ lượt, Claude viết, vẽ; không tính lúc chờ người dùng duyệt', () => {
  const v = { xep_luc: 1000, giay_lam: 102 }; tinhCho(v, false, 365000); assert.equal(v.giay_cho, 364); assert.equal(v.giay_truoc, undefined);
  const d = { xep_luc: 0 }; tinhCho(d, true, 60000); assert.equal(d.giay_cho, undefined); d.xep_luc = 3600000; tinhCho(d, false, 3630000); assert.equal(d.giay_cho, 90, 'một giờ ngồi duyệt không tính');
  const t = { xep_luc: 5, cho_tu: 7200000 }; tinhCho(t, false, 7230000); assert.equal(t.giay_cho, 30, 'làm tiếp phim dở thì tính từ lúc bấm'); assert.equal(t.cho_tu, undefined);
  const doc = (f) => readFileSync(new URL(`../web/js/${f}`, import.meta.url), 'utf8'); assert.match(doc('phong_chieu.js'), /v\.giay_cho \? 'làm trong' : 'vẽ trong'/); assert.match(doc('dang_ve.js'), /v\.giay_cho \? 'Làm' : 'Vẽ'/);
});
