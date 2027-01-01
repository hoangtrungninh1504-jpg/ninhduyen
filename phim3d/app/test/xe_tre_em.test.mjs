// Trẻ em, thú thấp, robot lái xe đạp, xe tay ga: mông trên yên, tay tới ghi đông, chân theo bàn đạp cả vòng; xe người lớn lái giữ nguyên.
import test from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import path from 'node:path';
import { APP, pythonMoiTruong } from '../moi_truong.mjs';

const py = process.env.NTV_PYTHON || process.env.NTV_PYTHON_BPY || pythonMoiTruong(), co = spawnSync(py, ['-c', 'import bpy, skimage']).status === 0;
test('người lái thấp bé ngồi vừa xe hai bánh', { skip: !co && 'máy này chưa có bpy (đặt NTV_PYTHON)', timeout: 600e3 }, () => {
  const r = spawnSync(py, [path.join(APP, 'test', 'kiem_xe_tre_em.py')], { encoding: 'utf8', maxBuffer: 1 << 26, env: { ...process.env, PYTHONUTF8: '1' } }); assert.equal(r.status, 0, (r.stdout + r.stderr).slice(-2500));
  const d = JSON.parse(r.stdout.trim().split('\n').at(-1)), loi = [], han = { tay: .005, chan: .012, yen: .005, mong: .01, mui_yen: 0 };
  for (const k of ['xe_dap', 'xe_may']) { assert.equal(d[`nguoi_lon_${k}`], 0, `${k}: người lớn lái mà xe bị đổi`); assert.equal(d[`xe_trong_${k}`], 0, `${k}: xe không người lái bị đổi`); }
  let dem = 0; for (const [k, v] of Object.entries(d)) { const h = han[k.split(' ')[0]]; if (h === undefined) continue; dem += 1; if (v > h) loi.push(`${k}: ${v} m`); }
  assert.equal(dem, 8 * 7 + 7 * 2); assert.deepEqual(loi, []);
});
