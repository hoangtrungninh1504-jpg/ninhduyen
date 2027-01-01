// Thú mặc váy luôn kín ở mọi động tác: chạy kiem_vay_thu.py chia bốn phần song song, thêm một lượt kiểm đổi váy sang yếm.
import test from 'node:test';
import assert from 'node:assert/strict';
import { spawn, spawnSync } from 'node:child_process';
import path from 'node:path';
import { APP, pythonMoiTruong } from '../moi_truong.mjs';

const PY = process.env.NTV_PYTHON_BPY || process.env.NTV_PYTHON || pythonMoiTruong(), coBpy = spawnSync(PY, ['-c', 'import bpy']).status === 0;
const chay = (phan) => new Promise((xong) => { let s = ''; const p = spawn(PY, [path.join(APP, 'test', 'kiem_vay_thu.py'), phan], { env: { ...process.env, PYTHONIOENCODING: 'utf-8', PYTHONUTF8: '1' } }); for (const k of ['stdout', 'stderr']) p[k].on('data', (d) => { s += d; }); p.on('close', (ma) => xong({ ma, s })); p.on('error', (e) => xong({ ma: -1, s: String(e) })); });

test('mọi mẫu thú mặc váy và thú tự tạo: váy không lật, không thủng, chân không chọc qua, luôn có quần trong; vóc chưa mặc được thì đổi sang yếm đúng màu và nhắc', { skip: !coBpy && 'máy này chưa có bộ dựng hình (đặt NTV_PYTHON_BPY)', timeout: 2_700_000 }, async () => {
  const loi = (await Promise.all(['1/4', '2/4', '3/4', '4/4', 'doi_ao'].map(chay))).filter((r) => r.ma !== 0).map((r) => r.s.split('\n').filter((d) => /LỖI|XONG|Error/.test(d)).join('\n') || r.s.slice(-1500));
  assert.equal(loi.join('\n'), '');
});
