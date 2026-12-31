// Nhân vật tự chớp mắt, liếc, gật đầu; bối cảnh tự chuyển động; số liệu gửi máy vẽ nhanh gọn.
import test from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import path from 'node:path';
import { APP, pythonMoiTruong } from '../moi_truong.mjs';

const py = process.env.NTV_PYTHON_BPY || pythonMoiTruong(), coBpy = spawnSync(py, ['-c', 'import bpy']).status === 0;
test('mắt, đầu, miệng tự sống nhưng luôn theo nút cảnh đã đặt; xe nền không nhảy, ván cầu không mất', { skip: !coBpy && 'máy này chưa có bộ dựng hình (đặt NTV_PYTHON_BPY)' }, () => {
  const r = spawnSync(py, [path.join(APP, 'test', 'kiem_tu_song.py')], { encoding: 'utf8', timeout: 300e3 }); assert.equal(r.status, 0, r.stderr.slice(-900));
});
