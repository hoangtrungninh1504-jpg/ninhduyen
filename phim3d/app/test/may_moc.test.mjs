// Robot, quái vật, người ngoài hành tinh, đồ vật sống: mọi mẫu dựng được, đúng hợp đồng khớp, trọng số, nút mặt; nhãn, chữ, khối ghép.
import test from 'node:test';
import assert from 'node:assert/strict';
import { spawn, spawnSync } from 'node:child_process';
import path from 'node:path';
import { APP, pythonMoiTruong } from '../moi_truong.mjs';

const py = process.env.NTV_PYTHON_BPY || pythonMoiTruong(), coBpy = spawnSync(py, ['-c', 'import bpy']).status === 0, N = 3;
test('mọi mẫu máy móc, quái vật, đồ vật đúng hợp đồng', { skip: !coBpy && 'máy này chưa có bộ dựng hình (đặt NTV_PYTHON_BPY)', timeout: 400e3 }, async () => {
  await Promise.all(Array.from({ length: N }, (_, i) => new Promise((ok, hong) => {
    const p = spawn(py, [path.join(APP, 'test', 'kiem_may_moc.py'), String(i), String(N)], { env: { ...process.env, PYTHONUTF8: '1' } }); let loi = ''; p.stderr.on('data', (d) => { loi += d; });
    p.on('error', hong); p.on('close', (ma) => { try { assert.equal(ma, 0, loi.slice(-1200)); ok(); } catch (e) { hong(e); } });
  })));
});
