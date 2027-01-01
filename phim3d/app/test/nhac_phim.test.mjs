// Nhạc phim thiếu nhi.
import test from 'node:test';
import assert from 'node:assert/strict';
import { execFile, spawnSync } from 'node:child_process';
import path from 'node:path';
import { APP, pythonMoiTruong } from '../moi_truong.mjs';

const py = process.env.NTV_PYTHON_BPY || process.env.NTV_PYTHON || pythonMoiTruong(), co = spawnSync(py, ['-c', 'import numpy, scipy']).status === 0;
const BAI = [['phim', 'cả bản theo bảng thời gian: đúng giây, đủ to, không vỡ'], ['nhac_ly', 'giai điệu hợp hòa âm, bảng sai thì báo'], ['kho', 'sáu bài trong kho nhạc: mọi lựa chọn, lặp liền']];
test('nhạc phim thiếu nhi', { concurrency: 3, skip: !co && 'máy này chưa có numpy, scipy' }, (cha) => Promise.all(BAI.map(([ma, ten]) => cha.test(ten, (t) => new Promise((xong, hong) => {
  execFile(py, [path.join(APP, 'test', 'kiem_nhac_phim.py'), ma], { encoding: 'utf8', timeout: 300e3, env: { ...process.env, PYTHONIOENCODING: 'utf-8' } }, (loi, ra, ghi) => { t.diagnostic(ra.trim()); try { assert.equal(loi, null, ghi.slice(-900)); xong(); } catch (e) { hong(e); } });
})))));
