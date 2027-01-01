// Người gõ lời kể cẩu thả: không dấu. App phải nhận đúng nhân vật, nơi của người dùng.
import test from 'node:test';
import assert from 'node:assert/strict';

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
