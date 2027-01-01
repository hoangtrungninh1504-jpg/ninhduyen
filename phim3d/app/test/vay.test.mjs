// Người mặc váy luôn kín ở mọi động tác: chạy kiem_vay.py chia bốn phần song song.
import test from 'node:test';
import assert from 'node:assert/strict';
import { spawn, spawnSync } from 'node:child_process';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { pythonMoiTruong } from '../moi_truong.mjs';

const DAY = path.dirname(fileURLToPath(import.meta.url)), PY = process.env.NTV_PYTHON || pythonMoiTruong();
const chay = (phan) => new Promise((xong) => { let s = ''; const p = spawn(PY, [path.join(DAY, 'kiem_vay.py'), phan], { env: { ...process.env, PYTHONIOENCODING: 'utf-8', PYTHONUTF8: '1' } }); for (const k of ['stdout', 'stderr']) p[k].on('data', (d) => { s += d; }); p.on('close', (ma) => xong({ ma, s })); p.on('error', (e) => xong({ ma: -1, s: String(e) })); });

test('mọi mẫu mặc váy: váy không lật, đùi không đâm qua váy, luôn có quần trong', { timeout: 2_700_000 }, async () => {
  const loi = (await Promise.all([1, 2, 3, 4].map((i) => chay(`${i}/4`)))).filter((r) => r.ma !== 0).map((r) => r.s.split('\n').filter((d) => /LỖI|XONG|Error/.test(d)).join('\n') || r.s.slice(-1500));
  assert.equal(loi.join('\n'), '');
});

test('động tác bắt từ video có nằm, co gối sát ngực: người mặc váy thì từ chối và nói vì sao, người mặc quần vẫn làm', { timeout: 300_000 }, () => {
  const ma = `import sys, os; sys.path.insert(0, ${JSON.stringify(path.join(DAY, '..', '..', 'nguon'))}); os.chdir(${JSON.stringify(path.join(DAY, 'cover_dong_tac', 'mau_that'))})
from phim import *
p = Phim('phong', giay=8); a = p.dien_vien('be_na', s=100); b = p.dien_vien('ban_bin', s=103)
for f in ('nam_roi_ngoi_day_1.dongtac.json', 'chong_day_1.dongtac.json'):
    try: a.lam(.2, f); print('NHAN', f)
    except ValueError as e: assert 'mặc váy' in str(e) and 'quần' in str(e), e
    b.lam(.2, f)
a.lam(.2, 'nhay_dang_1.dongtac.json'); print('DAT')`;
  const r = spawnSync(PY, ['-c', ma], { encoding: 'utf8', env: { ...process.env, PYTHONIOENCODING: 'utf-8', PYTHONUTF8: '1' } }); assert.equal(r.status, 0, r.stderr.slice(-900)); assert.match(r.stdout, /DAT/); assert.doesNotMatch(r.stdout, /NHAN/);
});
