// Bắt chuyển động từ video: chạy app/test/cover_dong_tac/kiem.py bằng Python của app.
import test from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { pythonMoiTruong } from '../moi_truong.mjs';

const TEP = path.join(path.dirname(fileURLToPath(import.meta.url)), 'cover_dong_tac', 'kiem.py');
const chay = (py, ...a) => spawnSync(py, a, { encoding: 'utf8', env: { ...process.env, PYTHONUTF8: '1' }, timeout: 300000 });
const PY = [pythonMoiTruong(), 'python3', 'python'].find((p) => chay(p, '-c', 'import numpy, scipy').status === 0);

test('bắt chuyển động: ghép dáng, máy quay, nối người, báo lỗi; có mô hình thì đo cả sai số', { skip: !PY && 'máy không có Python kèm numpy, scipy' }, (t) => {
  const r = chay(PY, TEP);
  for (const d of r.stderr.split('\n').filter((d) => /skipped/.test(d))) t.diagnostic(d);
  assert.equal(r.status, 0, r.stderr.slice(-4000));
});
