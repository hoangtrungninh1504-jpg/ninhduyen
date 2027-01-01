// Cánh cửa xe mở, đóng mà có người đứng cạnh: không cánh nào quét xuyên qua ai; xe chạy khi người vừa xuống còn sát cửa thì app nhắc.
import test from 'node:test';
import assert from 'node:assert/strict';
import { spawn, spawnSync } from 'node:child_process';
import path from 'node:path';
import { APP, pythonMoiTruong } from '../moi_truong.mjs';

const py = process.env.NTV_PYTHON || process.env.NTV_PYTHON_BPY || pythonMoiTruong(), co = spawnSync(py, ['-c', 'import bpy, skimage']).status === 0;
const chay = (...xe) => new Promise((xong) => { let ra = ''; const p = spawn(py, [path.join(APP, 'test', 'kiem_cua_canh.py'), ...xe], { env: { ...process.env, PYTHONUTF8: '1' } }); for (const s of [p.stdout, p.stderr]) s.on('data', (d) => { ra += d; }); p.on('close', (ma) => xong([ma, ra.slice(-2500)])); });
for (const nhom of [['canh_sat'], ['cuu_hoa'], ['lam_lam', 'may_xuc'], ['ben_ut'], ['cuu_thuong', 'bac_buyt']])
  test(`có người đứng cạnh cửa ${nhom.join(', ')}: người lùi ra hoặc cửa chờ, cánh không xuyên qua ai`, { skip: !co && 'máy này chưa có bpy (đặt NTV_PYTHON)', timeout: 600e3 }, async () => { const [ma, ra] = await chay(...nhom); assert.equal(ma, 0, ra); });
