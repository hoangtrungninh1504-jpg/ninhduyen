// Người mặc váy luôn kín ở mọi động tác: chạy kiem_vay.py chia bốn phần song song.
import test from 'node:test';
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { pythonMoiTruong } from '../moi_truong.mjs';

const DAY = path.dirname(fileURLToPath(import.meta.url)), PY = process.env.NTV_PYTHON || pythonMoiTruong();
const chay = (phan) => new Promise((xong) => { let s = ''; const p = spawn(PY, [path.join(DAY, 'kiem_vay.py'), phan], { env: { ...process.env, PYTHONIOENCODING: 'utf-8', PYTHONUTF8: '1' } }); for (const k of ['stdout', 'stderr']) p[k].on('data', (d) => { s += d; }); p.on('close', (ma) => xong({ ma, s })); p.on('error', (e) => xong({ ma: -1, s: String(e) })); });

test('mọi mẫu mặc váy: váy không lật, đùi không đâm qua váy, luôn có quần trong', { timeout: 1_500_000 }, async () => {
  const loi = (await Promise.all([1, 2, 3, 4].map((i) => chay(`${i}/4`)))).filter((r) => r.ma !== 0).map((r) => r.s.split('\n').filter((d) => /LỖI|XONG|Error/.test(d)).join('\n') || r.s.slice(-1500));
  assert.equal(loi.join('\n'), '');
});
