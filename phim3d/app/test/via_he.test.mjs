// Bước lên, bước xuống vỉa hè, đi dọc mép, ra bãi cỏ: đế giày không chìm quá 2 cm ở bất kỳ khung nào. Cần Python có bpy, không có thì bỏ qua.
import test from 'node:test';
import assert from 'node:assert/strict';
import { execFile, spawnSync } from 'node:child_process';
import path from 'node:path';
import { APP, pythonMoiTruong } from '../moi_truong.mjs';

const py = process.env.NTV_PYTHON_BPY || pythonMoiTruong(), co = spawnSync(py, ['-c', 'import bpy']).status === 0, N = 3;
test('bàn chân qua mép vỉa hè: người, thú hai chân, robot', { concurrency: N, skip: !co && 'máy này chưa có bộ dựng hình' }, (cha) => Promise.all(Array.from({ length: N }, (_, i) => cha.test(`phần ${i + 1}/${N}`, () => new Promise((xong, hong) => {
  execFile(py, [path.join(APP, 'test', 'kiem_via_he.py'), `${i}/${N}`], { timeout: 1200e3, maxBuffer: 1 << 26, env: { ...process.env, PYTHONIOENCODING: 'utf-8' } }, (e, ra, loi) => { try { assert.ok(!e, (ra + loi).slice(-1800)); xong(); } catch (x) { hong(x); } });
})))));
