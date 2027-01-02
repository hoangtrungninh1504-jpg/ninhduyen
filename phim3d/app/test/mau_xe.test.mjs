// Kể xe màu gì thì ra xe màu đó: mọi xe biết nói, xe mẫu, xe bánh lớn của thú.
import test from 'node:test';
import assert from 'node:assert/strict';
import { spawn, spawnSync } from 'node:child_process';
import { readFileSync } from 'node:fs';
import path from 'node:path';
import { APP, pythonMoiTruong } from '../moi_truong.mjs';

const py = process.env.NTV_PYTHON || process.env.NTV_PYTHON_BPY || pythonMoiTruong(), co = spawnSync(py, ['-c', 'import bpy, skimage']).status === 0, bo = { skip: !co && 'máy này chưa có bpy (đặt NTV_PYTHON)', timeout: 600e3 };
const chay = (...xe) => new Promise((xong) => { let ra = ''; const p = spawn(py, [path.join(APP, 'test', 'kiem_mau_xe.py'), ...xe], { env: { ...process.env, PYTHONUTF8: '1' } }); for (const s of [p.stdout, p.stderr]) s.on('data', (d) => { ra += d; }); p.on('close', (ma) => xong({ ma, ra })); });

for (const nhom of [['bac_buyt', 'dom_dom', 'lam_lam', 'cuu_hoa', 'ben_ut', 'gio'], ['xe_may', 'xe_dap', 'canh_sat', 'cuu_thuong', 'may_xuc', 'tau_hoa', 'may_bay', 'thuyen'], ['quai_thu', 'quai_buyt', 'quai_ham_doc', 'quai_cop', 'quai_bac_do'], ['ho', 'soi', 'te', 'sau']])
  test(`đổi màu ${nhom.join(', ')}`, bo, async () => { const { ma, ra } = await chay(...nhom); assert.equal(ma, 0, ra.slice(-2000)); assert.deepEqual(JSON.parse(ra.trim().split('\n').findLast((d) => d.startsWith('{'))).loi, []); });

test('hướng dẫn chỉ Claude sơn xe đúng màu, phim dài giữ một màu qua các chương', () => {
  const doc = (f) => readFileSync(path.join(APP, f), 'utf8'), hd = doc('HUONG_DAN_CLAUDE.md'), dong = hd.split(/\r?\n/).find((d) => d.startsWith('**Màu xe**'));
  assert.match(dong, /p\.them\('bac_buyt', s=40, mau='#2f6fd6'\)/); for (const m of ['đỏ', 'vàng', 'xanh lá', 'xanh dương', 'trắng', 'đen']) assert.match(dong, new RegExp(`${m} \`#[0-9a-f]{6}\``), m);
  assert.match(doc('phim_dai.mjs'), /mau='#\.\.\.' vào p\.them/);
});

test('chớp mắt không lộ vệt đen trên mí, phần khác của xe vẫn có bóng', bo, () => {
  const r = spawnSync(py, [path.join(APP, 'test', 'kiem_mi_mat.py')], { encoding: 'utf8', env: { ...process.env, PYTHONUTF8: '1' } }); assert.equal(r.status, 0, (r.stdout + r.stderr).slice(-1500));
});
