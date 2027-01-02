// Xe quái vật mặc định to gấp 2 đến 3 lần xe thường mà không xuyên cây, đèn; máy quay tự lùi; co thu nhỏ được.
import test from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import path from 'node:path';
import { APP, pythonMoiTruong } from '../moi_truong.mjs';

const py = process.env.NTV_PYTHON || process.env.NTV_PYTHON_BPY || pythonMoiTruong(), co = spawnSync(py, ['-c', 'import bpy, skimage']).status === 0;
test('luật cỡ quái vật ở phố và rừng', { skip: !co && 'máy này chưa có bpy (đặt NTV_PYTHON)', timeout: 900e3 }, () => {
  const r = spawnSync(py, [path.join(APP, 'test', 'kiem_co_quai.py'), 'pho', 'rung'], { encoding: 'utf8', env: { ...process.env, PYTHONUTF8: '1' } }); assert.equal(r.status, 0, (r.stdout + r.stderr).slice(-2500));
});
