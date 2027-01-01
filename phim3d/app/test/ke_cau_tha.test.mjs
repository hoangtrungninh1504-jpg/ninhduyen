// Người gõ lời kể cẩu thả: không dấu, dán truyện quá dài. App phải nhận đúng nhân vật, nơi của người dùng, và không lẳng lặng cắt chữ.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

test('gọi tên nhân vật, nơi của mình bằng chữ không dấu vẫn nhận ra', async () => {
  const { RIENG, monNhacTen } = await import('../kho.mjs');
  const rieng = [['nv_kct1', 'nhan_vat', 'Mèo Bông'], ['bc_kct2', 'boi_canh', 'Biển hội chợ'], ['nv_kct3', 'nhan_vat', 'Bông'], ['nv_kct4', 'nhan_vat', 'Bà Đào']];
  try {
    for (const [ma, nhom, ten] of rieng) RIENG.set(ma, { ma, nhom, ten });
    const nv = (s) => monNhacTen(s).map((c) => c.ten).sort();
    for (const s of ['meo bong di choi bien hoi cho', 'MEO BONG DI CHOI BIEN HOI CHO', 'Mèo bong đi chơi biển hội chợ', 'mèo bông đi chơi biển hội chợ'.normalize('NFD')]) assert.deepEqual(nv(s), ['Biển hội chợ', 'Mèo Bông'], s);
    assert.deepEqual(nv('meo nam ngu bong nhien thuc day'), []); assert.deepEqual(nv('ba dao ban hoa'), ['Bà Đào']);
    assert.deepEqual(nv('Hổ đào được ba đảo vàng'), []); // có dấu mà khác dấu là chữ khác
  } finally { for (const [ma] of rieng) RIENG.delete(ma); }
});

test('dán quá dài thì báo chứ không lẳng lặng cắt: ô kể và ô thoại nhận dư, nút gửi đếm theo chữ đã ghép dấu', () => {
  const js = readFileSync(fileURLToPath(new URL('../web/js/lam_phim.js', import.meta.url)), 'utf8');
  for (const [o, so] of [["id: 'loi-ke'", /maxlength: keNhieuNhat\(\) \+ 200000,/], ['name: `noi-${i}`', /maxlength: 4000,/]]) { const i = js.indexOf(o); assert.ok(i > 0, o); assert.match(js.slice(i, i + 200), so, o); } // dư ra nhiều, chỉ để trang khỏi đơ
  const than = js.slice(js.indexOf('function quaMuc()'), js.indexOf('/* ── Cảnh mẫu ── */')), ham = (S, dai = 15) => new Function('S', 'KHO', 'gioiHan', 'laDai', 'yeuCau', 'keNhieuNhat', 'daiPhim', `${than}; return quaMuc();`)({ dai, thoai: [], ke: '', ...S }, { dai: { canh: 30 } }, (d) => (d > 30 ? { thoai: 100, ke: 40000 } : { thoai: 12, ke: 6000 }), (d) => d > 30, () => ({ loi_thoai: S.thoai ?? [] }), () => 40000, String);
  assert.equal(ham({ ke: 'ế'.repeat(5000).normalize('NFD') }), ''); assert.match(ham({ ke: 'a'.repeat(6001) }), /6000 chữ cái, đang có 6001/); assert.match(ham({ ke: 'a'.repeat(45000) }, 60), /40000 chữ cái, đang có 45000/);
  assert.match(ham({ ke: 'a', thoai: [{ loi: 'chào' }, { loi: 'b'.repeat(602) }] }), /Câu thoại 2 .*400 chữ cái, đang có 602/); assert.equal(ham({ ke: 'a', thoai: [{ loi: 'b'.repeat(400) }] }), '');
});

test('lời kể nhiều biểu tượng cảm xúc: tên phim không kết thúc bằng nửa biểu tượng', async () => {
  const { tieuDe } = await import('../kho.mjs');
  for (const d of ['', 'a', 'Hổ ']) assert.ok(tieuDe(d + '😂'.repeat(60)).isWellFormed(), d);
  assert.equal(tieuDe('hi'), 'hi');
});
