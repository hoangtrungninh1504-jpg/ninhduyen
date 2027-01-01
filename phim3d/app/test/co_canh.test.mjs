// Thứ tự cỡ cảnh: đại cảnh, toàn, trung, cận, đặc tả luôn gần dần, loại nhân vật nào cũng vậy.
import test from 'node:test';
import assert from 'node:assert/strict';
import { spawn, spawnSync } from 'node:child_process';
import path from 'node:path';
import { APP, pythonMoiTruong } from '../moi_truong.mjs';

const py = process.env.NTV_PYTHON_BPY || process.env.NTV_PYTHON || pythonMoiTruong(), coBpy = spawnSync(py, ['-c', 'import bpy']).status === 0;
for (const kho of ['ngang', 'doc']) test(`đầu nhân vật to dần từ đại cảnh tới đặc tả, khung ${kho}`, { skip: !coBpy && 'máy này chưa có bộ dựng hình', timeout: 1200e3 }, async () => {
  const c = spawn(py, [path.join(APP, 'test', 'kiem_co_canh.py'), kho], { windowsHide: true, env: { ...process.env, PYTHONUTF8: '1' } }); let ra = ''; for (const l of [c.stdout, c.stderr]) l.on('data', (b) => { ra += b; });
  const ma = await new Promise((r) => { c.on('error', () => r(-1)); c.on('close', r); }); assert.equal(ma, 0, ra.slice(-3500)); assert.match(ra, /TẤT CẢ ĐẠT/);
});
