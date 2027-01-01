// Ôm khi đội mũ: vành mũ không cấn vào đầu người kia, mà hai người vẫn ôm vòng tay. Tách khỏi dang_nguoi.test.mjs vì chạy lâu.
import test from 'node:test';
import assert from 'node:assert/strict';
import { execFile, spawnSync } from 'node:child_process';
import path from 'node:path';
import { APP, pythonMoiTruong } from '../moi_truong.mjs';

const py = process.env.NTV_PYTHON_BPY || pythonMoiTruong(), co = spawnSync(py, ['-c', 'import bpy']).status === 0;
const BAI = [[['mu', 0, 4], 'ôm khi một người đội mũ: mũ không cấn đầu, vẫn ôm thật (1/4)'], [['mu', 1, 4], 'ôm khi một người đội mũ: mũ không cấn đầu, vẫn ôm thật (2/4)'], [['mu', 2, 4], 'ôm khi một người đội mũ: mũ không cấn đầu, vẫn ôm thật (3/4)'], [['mu', 3, 4], 'ôm khi một người đội mũ: mũ không cấn đầu, vẫn ôm thật (4/4)'], [['hai_mu', 0, 3], 'hai người đội mũ ôm nhau: tay vòng ra lưng (1/3)'], [['hai_mu', 1, 3], 'hai người đội mũ ôm nhau: tay vòng ra lưng (2/3)'], [['hai_mu', 2, 3], 'hai người đội mũ ôm nhau: tay vòng ra lưng (3/3)']];
test('ôm khi đội mũ', { concurrency: 3, skip: !co && 'máy này chưa có bộ dựng hình' }, (cha) => Promise.all(BAI.map(([ts, ten]) => cha.test(ten, () => new Promise((xong, hong) => {
  execFile(py, [path.join(APP, 'test', 'kiem_dang_nguoi.py'), ...ts.map(String)], { timeout: 1200e3, maxBuffer: 1 << 26, env: { ...process.env, PYTHONIOENCODING: 'utf-8' } }, (e, ra, loi) => { try { assert.ok(!e, (ra + loi).slice(-1800)); xong(); } catch (x) { hong(x); } });
})))));
