// Kho đồ vật 3D có sẵn: đủ món, lưới và ảnh hợp lệ, gọn, đứng vững trên đất, dựng lại ra đúng hình đã cất.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, readdirSync, statSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { hoi } from '../tien_trinh.mjs';

const T = path.dirname(fileURLToPath(import.meta.url)), D = path.join(T, '..', '..', 'do_san'), ds = JSON.parse(readFileSync(path.join(D, 'do_san.json'), 'utf8')), PY = process.env.NTV_PY_THAT || process.env.NTV_PYTHON;
const co = async (ma) => !!PY && (await hoi(PY, ['-c', ma], { hanGiay: 90 }).catch(() => ({ ma: 1 }))).ma === 0, coNp = await co('import numpy'), coBpy = coNp && await co('import bpy, scipy, skimage');
const kiem = async (...ts) => { const r = await hoi(PY, [path.join(T, 'kiem_do_san.py'), D, ...ts], { hanGiay: 300 }); assert.equal(r.ma, 0, r.duoi.join('\n')); return JSON.parse(r.ra.trim().split('\n').at(-1)); };

test('đủ từ 40 món, mỗi món một lưới một ảnh, cả kho dưới 10 MB, không tệp thừa', () => {
  assert.ok(ds.length >= 40, `${ds.length} món`); assert.deepEqual(readdirSync(D).sort(), ['do_san.json', ...ds.flatMap((x) => [`${x.ma}.npz`, `${x.ma}.webp`])].sort()); let tong = 0;
  for (const x of ds) { assert.match(x.ma, /^dv_[a-z0-9]{6}$/); assert.ok(x.ten && x.ngan && x.tinh && x.kich.length === 3, x.ma); const b = readFileSync(path.join(D, `${x.ma}.webp`)); assert.deepEqual([b.toString('latin1', 0, 4), b.toString('latin1', 8, 12)], ['RIFF', 'WEBP'], x.ma); assert.ok(b.length > 800 && b.length < 60e3, `${x.ma}: ảnh ${b.length} byte`); }
  for (const f of readdirSync(D)) tong += statSync(path.join(D, f)).size; assert.ok(tong < 10e6, `${tong} byte`);
});
test('lưới từng món hợp lệ, đúng cỡ đã ghi, đứng vững trên mặt đất', { skip: coNp ? false : 'chưa có Python kèm numpy' }, async () => { const r = await kiem(); assert.deepEqual(r.loi, []); assert.equal(r.so, ds.length); });
test('dựng lại từ do_san.py ra đúng hình đã cất', { skip: coBpy ? false : 'chưa có bpy' }, async () => { assert.deepEqual((await kiem('lai')).loi, []); });
