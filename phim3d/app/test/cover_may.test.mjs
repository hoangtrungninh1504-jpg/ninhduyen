// Máy quay của phim cover theo đúng cỡ mặt và chuyển động đo từ video mẫu (p.quay mat=, may=).
import test from 'node:test';
import assert from 'node:assert/strict';
import { spawn, spawnSync } from 'node:child_process';
import path from 'node:path';
import { APP, pythonMoiTruong } from '../moi_truong.mjs';

const py = process.env.NTV_PYTHON_BPY || process.env.NTV_PYTHON || pythonMoiTruong(), coBpy = spawnSync(py, ['-c', 'import bpy']).status === 0;
for (const [ten, tep] of [['cỡ mặt, lia, ngẩng, phóng, xoay đúng số đo', 'kiem_cover_may.py'], ['người nhảy, đi, xoay thì máy không trôi theo', 'kiem_cover_dung_yen.py']]) for (const kho of ['ngang', 'doc']) test(`${ten}, khung ${kho}`, { skip: !coBpy && 'máy này chưa có bộ dựng hình', timeout: 600e3 }, async () => {
  const c = spawn(py, [path.join(APP, 'test', tep), kho], { windowsHide: true, env: { ...process.env, PYTHONUTF8: '1' } }); let ra = ''; for (const l of [c.stdout, c.stderr]) l.on('data', (b) => { ra += b; });
  const ma = await new Promise((r) => { c.on('error', () => r(-1)); c.on('close', r); }); assert.equal(ma, 0, ra.slice(-2500));
});
