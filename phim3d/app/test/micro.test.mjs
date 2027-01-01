// Ca sĩ hát đơn giữ micro trước miệng; nhảy vẫn giữ, chỉ cất khi ôm, bắt tay.
import test from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import path from 'node:path';
import { APP, pythonMoiTruong } from '../moi_truong.mjs';

const py = process.env.NTV_PYTHON_BPY || pythonMoiTruong(), coBpy = spawnSync(py, ['-c', 'import bpy']).status === 0;
test('đang hát thì micro luôn ở trước miệng, không biến mất kể cả khi nhảy; bắt tay mới cất', { skip: !coBpy && 'máy này chưa có bộ dựng hình' }, () => {
  const r = spawnSync(py, [path.join(APP, 'test', 'kiem_micro.py')], { encoding: 'utf8', timeout: 600e3, env: { ...process.env, PYTHONIOENCODING: 'utf-8' } }); assert.equal(r.status, 0, (r.stdout + r.stderr).slice(-1800));
});
