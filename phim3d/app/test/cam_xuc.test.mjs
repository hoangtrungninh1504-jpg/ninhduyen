// Cảm xúc cả người và tương tác bằng tay chân: chạm đúng chỗ, không lún, chân không trượt, trên bốn cỡ thân.
import test from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import path from 'node:path';
import { APP, pythonMoiTruong } from '../moi_truong.mjs';

const py = process.env.NTV_PYTHON_BPY || pythonMoiTruong(), co = spawnSync(py, ['-c', 'import numpy']).status === 0;
for (const [phan, ten] of [['tuong_tac', '17 tương tác, nhân vật cao thấp khác nhau: tay chạm đúng, không xuyên'], ['cam_xuc', '31 cảm xúc trên bốn cỡ thân: tay không lún, chân không chìm'], ['chong', 'cảm xúc chồng lên đi, nhảy; trộn và đổi êm']])
  test(ten, { skip: !co && 'máy này chưa có numpy' }, () => {
    const r = spawnSync(py, [path.join(APP, 'test', 'kiem_cam_xuc.py'), phan], { encoding: 'utf8', timeout: 600e3, env: { ...process.env, PYTHONIOENCODING: 'utf-8' } }); assert.equal(r.status, 0, (r.stdout + r.stderr).slice(-1800));
  });
