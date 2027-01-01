// Đồ cầm sẵn trong tay không tự hiện, tự mất giữa cảnh.
import test from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { pythonMoiTruong } from '../moi_truong.mjs';

test('đồ cầm sẵn: giữ suốt cảnh hoặc cất suốt cảnh, gậy luôn trong tay', { timeout: 400_000 }, () => {
  const r = spawnSync(process.env.NTV_PYTHON || pythonMoiTruong(), [path.join(path.dirname(fileURLToPath(import.meta.url)), 'kiem_cam_do.py')], { encoding: 'utf8', env: { ...process.env, PYTHONIOENCODING: 'utf-8', PYTHONUTF8: '1' } });
  assert.equal(r.status, 0, (r.stdout + r.stderr).split('\n').filter((d) => /LỖI|XONG|Error/.test(d)).join('\n'));
});
