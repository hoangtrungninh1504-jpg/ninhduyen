// Con vật có tay chân: công thức, trọng số khớp, lưới kín, miệng mở, gập khớp không rách.
import test from 'node:test';
import assert from 'node:assert/strict';
import { spawn, spawnSync } from 'node:child_process';
import { readFileSync } from 'node:fs';
import path from 'node:path';
import { APP, PHIM3D, pythonMoiTruong } from '../moi_truong.mjs';

test('bảng tuỳ chọn con vật: đủ loại, đủ mẫu, giá trị nằm trong khoảng', () => {
  const B = JSON.parse(readFileSync(path.join(PHIM3D, 'nguon', 'tuy_chon_con_vat.json'), 'utf8')).loai, mau = Object.values(B).flatMap((l) => l.mau_san);
  assert.ok(Object.keys(B).length >= 7); assert.ok(mau.length >= 24); assert.equal(new Set(mau.map((m) => m.ten)).size, mau.length); assert.equal(new Set(mau.map((m) => m.ma)).size, mau.length);
  for (const [k, l] of Object.entries(B)) {
    const ma = l.truong.map((t) => t.ma); assert.equal(new Set(ma).size, ma.length, `${k}: trường trùng`);
    const dung = (t, v) => (t.kieu === 'chon' ? t.chon.some((c) => c.ma === v) : t.kieu === 'so' ? v >= t.min && v <= t.max : t.kieu === 'mau' ? /^#[0-9a-f]{6}$/i.test(v) : t.kieu === 'bat' ? typeof v === 'boolean' : typeof v === 'string');
    for (const t of l.truong) { assert.ok(t.ten && t.nhom, `${k}.${t.ma} thiếu tên`); assert.ok(dung(t, t.mac_dinh), `${k}.${t.ma} mặc định sai`); }
    for (const m of l.mau_san) for (const t of l.truong) assert.ok(dung(t, m.gia_tri[t.ma]), `${m.ten}: ${t.ma}`);
  }
});

const py = process.env.NTV_PYTHON_BPY || process.env.NTV_PYTHON || pythonMoiTruong(), coBpy = spawnSync(py, ['-c', 'import bpy']).status === 0;
const chayTep = (tep, ...ts) => new Promise((x) => { const p = spawn(py, [path.join(APP, 'test', tep), ...ts]); let s = ''; for (const o of [p.stdout, p.stderr]) o.on('data', (d) => { s += d; }); p.on('close', (ma) => x([ma, s])); }), chay = (...ts) => chayTep('kiem_con_vat.py', ...ts);
test('dựng mỗi loại một con: khớp đủ, trọng số đúng, miệng mở, gập khớp không rách, công thức hỏng vẫn dựng được', { skip: !coBpy && 'máy này chưa có bộ dựng hình (đặt NTV_PYTHON_BPY)', timeout: 300e3 }, async () => {
  const [ma, s] = await chay('nhanh'); assert.equal(ma, 0, s.slice(-900));
});
test('vẹt, dơi vỗ cánh thì cánh đập thật, lượn thì giang cánh', { skip: !coBpy && 'máy này chưa có bộ dựng hình (đặt NTV_PYTHON_BPY)', timeout: 300e3 }, async () => {
  const [ma, s] = await chayTep('kiem_dap_canh.py'); assert.equal(ma, 0, s.slice(-900));
});
test('lộn người xong không giật, không xoay thừa: cua, ốc, thú, chim, đồ vật', { skip: !coBpy && 'máy này chưa có bộ dựng hình (đặt NTV_PYTHON_BPY)', timeout: 300e3 }, async () => {
  const [ma, s] = await chayTep('kiem_lon_giat.py'); assert.equal(ma, 0, s.slice(-900));
});
test('nhào lộn, nhảy xa, vồ xong thì đứng lại chỗ vừa tới: người, thú, chim, bốn chân, nhện, rắn, đồ vật; qua mép vỉa hè không lún', { skip: !coBpy && 'máy này chưa có bộ dựng hình (đặt NTV_PYTHON_BPY)', timeout: 600e3 }, async () => {
  const [ma, s] = await chayTep('kiem_dung_cho_moi.py'); assert.equal(ma, 0, s.slice(-1500));
});
test('thu mình: mọi con bốn chân đều đứng đất bằng cả bốn chân, mõm không lún, đầu thấp hẳn, mắt nhắm, nơi nào cũng cúi như nhau', { skip: !coBpy && 'máy này chưa có bộ dựng hình (đặt NTV_PYTHON_BPY)', timeout: 600e3 }, async () => {
  for (const [ma, s] of await Promise.all([1, 2, 3].map((i) => chayTep('kiem_ho_chan.py', `${i}/3`)))) assert.equal(ma, 0, s.slice(-900));
});
test('ngồi bệt, ngã, nằm, lăn: thú hai chân, robot, đồ vật chạm đất bằng thân, đuôi và tay không chui xuống; bốn chân ngồi, nằm thì đuôi nằm trên đất', { skip: !coBpy && 'máy này chưa có bộ dựng hình (đặt NTV_PYTHON_BPY)', timeout: 600e3 }, async () => {
  for (const [ma, s] of await Promise.all([['hai', '1/2'], ['hai', '2/2'], ['bon']].map((t) => chayTep('kiem_cham_san.py', ...t)))) assert.equal(ma, 0, s.slice(-900));
});
// NTV_KIEM_HET=1: thêm mọi mẫu và mọi lựa chọn, mất chừng mười phút.
test('mọi mẫu, mọi lựa chọn trong bảng', { skip: !(coBpy && process.env.NTV_KIEM_HET) && 'chỉ chạy khi đặt NTV_KIEM_HET=1' }, async () => {
  for (const [k, n] of [['mau', 4], ['chon', 4]]) for (const [ma, s] of await Promise.all([...Array(n).keys()].map((i) => chay(k, `${i}`, `${n}`)))) assert.equal(ma, 0, s.slice(-1500));
});
