// Các lỗi dáng người từng gặp: đồ cầm tay che mặt lúc hát, tóc dài văng ra trước, dựa tường tay lơ lửng, vành mũ cấn đầu lúc ôm.
import test from 'node:test';
import assert from 'node:assert/strict';
import { execFile, spawnSync } from 'node:child_process';
import path from 'node:path';
import { APP, pythonMoiTruong } from '../moi_truong.mjs';

const py = process.env.NTV_PYTHON_BPY || pythonMoiTruong(), co = spawnSync(py, ['-c', 'import bpy']).status === 0;
const BAI = [[['hat'], 'hát khi cầm đồ khác micro: đồ không che mặt'], [['toc', 0, 2], 'mọi kiểu tóc dài khi ngồi, cúi, nhảy: không văng ra trước mặt (1/2)'], [['toc', 1, 2], 'mọi kiểu tóc dài (2/2)'], [['o'], 'cầm ô: ô đứng che đầu, không quét qua mặt'], [['hai_mu', 0, 2], 'hai người đội mũ ôm nhau: tay vòng ra lưng (1/2)'], [['hai_mu', 1, 2], 'hai người đội mũ ôm nhau (2/2)'], [['dua'], 'dựa tường: tay trên hông, lưng và hông chạm tường, tóc không chui vào tường'], [['cong'], 'cõng: áp lưng, chân không đạp, xong đứng riêng ra'], [['mu', 0, 2], 'ôm khi đội mũ: mũ không cấn đầu, vẫn ôm thật (1/2)'], [['mu', 1, 2], 'ôm khi đội mũ (2/2)']];
test('dáng người', { concurrency: 3, skip: !co && 'máy này chưa có bộ dựng hình' }, (cha) => Promise.all(BAI.map(([ts, ten]) => cha.test(ten, () => new Promise((xong, hong) => {
  execFile(py, [path.join(APP, 'test', 'kiem_dang_nguoi.py'), ...ts.map(String)], { timeout: 1200e3, maxBuffer: 1 << 26, env: { ...process.env, PYTHONIOENCODING: 'utf-8' } }, (e, ra, loi) => { try { assert.ok(!e, (ra + loi).slice(-1800)); xong(); } catch (x) { hong(x); } });
})))));
