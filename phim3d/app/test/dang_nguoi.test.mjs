// Các lỗi dáng người từng gặp: đồ cầm tay che mặt lúc hát, tóc dài văng ra trước, dựa tường tay lơ lửng. Ôm khi đội mũ: om_mu.test.mjs.
import test from 'node:test';
import assert from 'node:assert/strict';
import { execFile, spawnSync } from 'node:child_process';
import path from 'node:path';
import { APP, pythonMoiTruong } from '../moi_truong.mjs';

const py = process.env.NTV_PYTHON_BPY || pythonMoiTruong(), co = spawnSync(py, ['-c', 'import bpy']).status === 0;
const BAI = [[['hat'], 'hát khi cầm đồ khác micro: đồ không che mặt'], [['toc', 0, 2], 'mọi kiểu tóc dài khi ngồi, cúi, nhảy: không văng ra trước mặt (1/2)'], [['toc', 1, 2], 'mọi kiểu tóc dài (2/2)'], [['o'], 'cầm ô: ô đứng che đầu, không quét qua mặt'], [['o_thu'], 'thú, robot hai chân khai đồ cầm tay: có đồ thật, ô che trên đầu'], [['dua'], 'dựa tường: tay trên hông, lưng và hông chạm tường, tóc không chui vào tường'], [['toi'], 'tới chỗ làm chung: giây 0 đứng sẵn, không đi xuyên người, ô cụp từ từ'], [['nhac'], 'nhắc người viết cảnh: dời chỗ đứng, chỗ ôm đã có người, không kịp đứng dậy; cảnh bình thường thì im'], [['tranh'], 'tới ôm: vòng qua người thứ ba, con vật, đồ vật; đang ngồi thì đứng dậy rồi mới ôm'], [['cong'], 'cõng: áp lưng, chân không đạp, xong đứng riêng ra']];
test('dáng người', { concurrency: 3, skip: !co && 'máy này chưa có bộ dựng hình' }, (cha) => Promise.all(BAI.map(([ts, ten]) => cha.test(ten, () => new Promise((xong, hong) => {
  execFile(py, [path.join(APP, 'test', 'kiem_dang_nguoi.py'), ...ts.map(String)], { timeout: 2700e3, maxBuffer: 1 << 26, env: { ...process.env, PYTHONIOENCODING: 'utf-8' } }, (e, ra, loi) => { try { assert.ok(!e, (ra + loi).slice(-1800)); xong(); } catch (x) { hong(x); } });
})))));
