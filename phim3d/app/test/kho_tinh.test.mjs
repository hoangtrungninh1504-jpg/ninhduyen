// Dựng lại cảnh nhanh nhờ nhớ kết quả tính: kết quả phải giống hệt lúc không nhớ.
import test from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdtempSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { APP, pythonMoiTruong } from '../moi_truong.mjs';

const py = process.env.NTV_PYTHON_BPY || pythonMoiTruong(), coBpy = spawnSync(py, ['-c', 'import bpy']).status === 0, skip = !coBpy && 'máy này chưa có bộ dựng hình (đặt NTV_PYTHON_BPY)';
for (const [phan, ten] of [['kho', 'kho: nhớ đúng, tệp hỏng thì tính lại, nhiều tiến trình cùng ghi, có giới hạn dung lượng'], ['tinh', 'phép tính viết lại cho nhanh ra đúng như cách cũ'], ['canh', 'dựng cảnh thật: không kho, kho trống, kho đầy giống nhau từng byte']]) test(ten, { skip }, () => {
  const tam = mkdtempSync(path.join(tmpdir(), 'ntv kho '));
  try { const r = spawnSync(py, [path.join(APP, 'test', 'kiem_kho_tinh.py'), phan, tam], { encoding: 'utf8', timeout: 900e3, env: { ...process.env, PYTHONDONTWRITEBYTECODE: '1' } }); assert.equal(r.status, 0, r.stdout.slice(-600) + r.stderr.slice(-1500)); assert.match(r.stdout, /TỐT/); }
  finally { rmSync(tam, { recursive: true, force: true, maxRetries: 20, retryDelay: 250 }); }
});

test('hai con cùng mẫu khác màu trong một cảnh đều cất được, nạp lại giống hệt dựng bằng mã', { skip, timeout: 900e3 }, () => {
  const tam = mkdtempSync(path.join(tmpdir(), 'ntv hai con '));
  const chay = (kho) => { const r = spawnSync(py, [path.join(APP, 'test', 'kiem_kho_hai_con.py')], { encoding: 'utf8', timeout: 280e3, maxBuffer: 1 << 26, env: { ...process.env, NTV_KHO_DEM: kho, PYTHONDONTWRITEBYTECODE: '1' } }), ra = r.stdout + r.stderr; assert.equal(r.status, 0, ra.slice(-1500)); assert.doesNotMatch(ra, /chưa cất được/); return ra.split('\n').find((d) => d.startsWith('KQ ')); };
  try { const goc = chay('tat'); assert.ok(goc.length > 1000); assert.equal(chay(tam), goc, 'kho trống'); assert.equal(chay(tam), goc, 'kho đầy'); }
  finally { rmSync(tam, { recursive: true, force: true, maxRetries: 20, retryDelay: 250 }); }
});
