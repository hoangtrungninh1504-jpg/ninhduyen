// Ôm khi đội mũ: vành mũ không cấn vào đầu người kia, và vẫn là ôm thật. Hạn 45 phút chỉ để chống treo.
import test from 'node:test';
import assert from 'node:assert/strict';
import { execFile, spawnSync } from 'node:child_process';
import path from 'node:path';
import { APP, pythonMoiTruong } from '../moi_truong.mjs';

const py = process.env.NTV_PYTHON_BPY || pythonMoiTruong(), co = spawnSync(py, ['-c', 'import bpy']).status === 0;
const MU = 12, HAI = 7;      // mỗi loại mũ trong kiem_dang_nguoi.py một phần, đủ mọi cặp
const BAI = [...Array.from({ length: MU }, (_, i) => [['mu', i, MU], `ôm khi đội mũ: mũ không cấn đầu, vẫn ôm thật (${i + 1}/${MU})`]),
  ...Array.from({ length: HAI }, (_, i) => [['hai_mu', i, HAI], `hai người đội mũ ôm nhau: tay vòng ra lưng (${i + 1}/${HAI})`]),
  ...Array.from({ length: 5 }, (_, i) => [['om_be', i, 5], `người lớn đội mũ ôm trẻ em: ôm thật, không nắm tay (${i + 1}/5)`])];
test('ôm khi đội mũ', { concurrency: 3, skip: !co && 'máy này chưa có bộ dựng hình' }, (cha) => Promise.all(BAI.map(([ts, ten]) => cha.test(ten, () => new Promise((xong, hong) => {
  execFile(py, [path.join(APP, 'test', 'kiem_dang_nguoi.py'), ...ts.map(String)], { timeout: 2700e3, maxBuffer: 1 << 26, env: { ...process.env, PYTHONIOENCODING: 'utf-8' } }, (e, ra, loi) => { try { assert.ok(!e, (ra + loi).slice(-1800)); xong(); } catch (x) { hong(x); } });
})))));
