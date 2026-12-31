// Nhân vật có tay chân: da theo xương, bước chân, tự kiểm. Cần Python có bpy (NTV_PYTHON), không có thì bỏ qua.
import test from 'node:test';
import assert from 'node:assert/strict';
import { execFile } from 'node:child_process';
import { mkdtempSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const T = path.dirname(fileURLToPath(import.meta.url)), PY = process.env.NTV_PYTHON || 'python3';
const chay = (...a) => new Promise((r) => execFile(PY, a, { maxBuffer: 1 << 26, env: { ...process.env, PYTHONUTF8: '1' } }, (e, ra, loi) => r({ ma: e ? e.code ?? 1 : 0, ra, loi })));
const can = (await chay('-c', 'import bpy, skimage, scipy')).ma === 0 ? {} : { skip: 'máy không có bpy' };

test('da theo xương trùng Blender, chân không trượt, xương không giãn, xuất đủ cho máy vẽ nhanh', can, async () => {
  const d = mkdtempSync(path.join(tmpdir(), 'ntv dong tac ')), r = await chay(path.join(T, 'kiem_dien_vien.py'), d); rmSync(d, { recursive: true, force: true, maxRetries: 20, retryDelay: 250 });
  assert.equal(r.ma, 0, r.loi.slice(-1500)); const k = JSON.parse(r.ra.trim().split('\n').at(-1));
  assert.ok(k.lech_blender < 1e-3, `lệch Blender ${k.lech_blender} m`); assert.equal(k.so_co_xuong, 6); assert.deepEqual([k.trong_so_sai, k.chi_so_vuot, k.ma_tran_hong], [0, 0, 0]);
  for (const [t, v] of Object.entries(k)) {
    if (t.startsWith('gian_')) assert.ok(v < 1e-6, `${t} ${v}`);
    if (t.startsWith('truot_')) assert.ok(v < .01, `${t} ${v}`);
    if (t.startsWith('chim_')) assert.ok(v < .005, `${t} ${v}`);
    if (t.startsWith('giat_')) assert.ok(v < .08, `${t} ${v}`);
    if (t.startsWith('xuyen_')) assert.ok(v < .02, `${t} ${v}`);
  }
});

test('mọi tên nhân vật, động tác, cảm xúc, điệu nhảy trong DIEN_VIEN.md đều có thật', can, async () => {
  const r = await chay(path.join(T, 'kiem_tai_lieu_dv.py')); assert.equal(r.ma, 0, r.loi.slice(-1500));
  const k = JSON.parse(r.ra.trim().split('\n').at(-1)); assert.deepEqual(k.loi, []); assert.ok(k.so['nhân vật mã'] + k.so['nhân vật tên'] > 100); assert.ok(k.so['động tác'] >= 30);
});

for (const phan of ['mau', 'chung', 'tep']) test(`diễn viên ghép: ${{ mau: 'đủ loại thân đi và diễn', chung: 'nhảy theo nhạc, đội hình, làm chung', tep: 'tệp động tác 33 khớp, tệp hỏng báo rõ' }[phan]}`, can, async () => {
  const d = mkdtempSync(path.join(tmpdir(), 'ntv ghep ')), r = await chay(path.join(T, 'kiem_ghep.py'), phan, d); rmSync(d, { recursive: true, force: true, maxRetries: 20, retryDelay: 250 });
  assert.equal(r.ma, 0, r.loi.slice(-1500)); assert.deepEqual(JSON.parse(r.ra.trim().split('\n').at(-1)).loi, []);
});
