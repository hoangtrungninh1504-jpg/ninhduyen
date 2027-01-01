// Thư viện động tác, cách tự đặt động tác theo nhịp, bộ kiểm và tự sửa.
import test from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import path from 'node:path';
import { APP, pythonMoiTruong } from '../moi_truong.mjs';

const py = process.env.NTV_PYTHON || process.env.NTV_PYTHON_BPY || pythonMoiTruong(), co = spawnSync(py, ['-c', 'import numpy']).status === 0;
test('thư viện động tác sạch lỗi, tự đặt được động tác mới, bộ kiểm bắt và sửa được lỗi', { skip: !co && 'máy này chưa có numpy (đặt NTV_PYTHON)' }, () => {
  const r = spawnSync(py, [path.join(APP, 'test', 'dong_tac_thu.py')], { encoding: 'utf8', timeout: 300e3, env: { ...process.env, PYTHONUTF8: '1' } }); assert.equal(r.status, 0, (r.stdout + r.stderr).slice(-2500));
});

const coBpy = co && spawnSync(py, ['-c', 'import bpy']).status === 0;
test('cử chỉ bàn tay trên nhân vật thật: ngón, cổ tay tới đúng chỗ, tay trái soi gương, không làm được thì báo', { skip: !coBpy && 'máy này chưa có bộ dựng hình' }, () => {
  const r = spawnSync(py, [path.join(APP, 'test', 'kiem_cu_chi.py')], { encoding: 'utf8', timeout: 300e3, env: { ...process.env, PYTHONUTF8: '1' } }); assert.equal(r.status, 0, (r.stdout + r.stderr).slice(-2500));
});
