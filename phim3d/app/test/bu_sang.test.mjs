// Đèn bù của đường vẽ Blender: chỉ rọi nhân vật, theo đúng máy quay, vẽ xong gỡ sạch.
import test from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import path from 'node:path';
import { APP, pythonMoiTruong } from '../moi_truong.mjs';

const py = process.env.NTV_PYTHON_BPY || pythonMoiTruong(), coBpy = spawnSync(py, ['-c', 'import bpy, PIL']).status === 0;
test('đèn bù khi vẽ bằng Blender: mặt ngược nắng sáng lên, nền giữ nguyên, không để lại gì', { skip: !coBpy && 'máy này chưa có bộ dựng hình' }, () => {
  const r = spawnSync(py, [path.join(APP, 'test', 'kiem_bu_sang.py')], { encoding: 'utf8', timeout: 600e3, env: { ...process.env, PYTHONIOENCODING: 'utf-8' } }); assert.equal(r.status, 0, (r.stdout + r.stderr).slice(-1800));
});
