// Nhảy múa, bắt nhịp, ca hát.
import test from 'node:test';
import assert from 'node:assert/strict';
import { execFile, spawnSync } from 'node:child_process';
import path from 'node:path';
import { APP, pythonMoiTruong } from '../moi_truong.mjs';

const py = process.env.NTV_PYTHON_BPY || process.env.NTV_PYTHON || pythonMoiTruong(), co = spawnSync(py, ['-c', 'import numpy, scipy']).status === 0;
const BAI = [['nhay', 'mọi điệu: chân trụ không trượt, không giật, lặp khép, cặp đôi nắm tay'], ['nhac', 'bắt nhịp đúng tốc độ và phách đầu, bám nhạc nhanh dần'], ['hat', 'nhép miệng theo lời, tự hát đúng nốt'], ['tach', 'bài hát có nhạc nền to: chỉ nhép chỗ có người hát']];
test('nhảy múa, ca hát', { concurrency: 4, skip: !co && 'máy này chưa có numpy, scipy' }, (cha) => Promise.all(BAI.map(([ma, ten]) => cha.test(ten, (t) => new Promise((xong, hong) => {
  execFile(py, [path.join(APP, 'test', 'kiem_nhay_hat.py'), ma], { encoding: 'utf8', timeout: 300e3, env: { ...process.env, PYTHONIOENCODING: 'utf-8' } }, (loi, ra, ghi) => { t.diagnostic(ra.trim()); try { assert.equal(loi, null, ghi.slice(-900)); xong(); } catch (e) { hong(e); } });
})))));

const bpy = co && spawnSync(py, ['-c', 'import bpy']).status === 0;
test('giọng con vật đúng loài, đổi tên vẫn đúng', { skip: !bpy && 'máy này chưa có bpy' }, (t) => {
  const r = spawnSync(py, [path.join(APP, 'test', 'kiem_giong_con_vat.py')], { encoding: 'utf8', timeout: 600e3, env: { ...process.env, PYTHONIOENCODING: 'utf-8' } });
  t.diagnostic((r.stdout || '').trim().slice(-900)); assert.equal(r.status, 0, (r.stderr || '').slice(-900));
});
