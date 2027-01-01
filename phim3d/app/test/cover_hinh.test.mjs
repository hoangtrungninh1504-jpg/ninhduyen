// Mổ hình và bảng điểm cover: từng bài tự dựng video có đáp án rồi đo bằng số (kiem_cover_hinh.py). Chạy hai bài một lúc cho nhanh.
import test from 'node:test';
import assert from 'node:assert/strict';
import { spawn, spawnSync } from 'node:child_process';
import { mkdtempSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { pythonMoiTruong, envDung } from '../moi_truong.mjs';

const TEP = path.join(path.dirname(fileURLToPath(import.meta.url)), 'kiem_cover_hinh.py'), PY = process.env.NTV_PYTHON || pythonMoiTruong(), env = { ...envDung(), PYTHONUTF8: '1' };
const thieu = !PY ? 'chưa có python' : spawnSync(PY, ['-c', 'import numpy, scipy, PIL'], { env }).status !== 0 ? 'python thiếu numpy, scipy hoặc pillow' : spawnSync('ffmpeg', ['-version'], { env }).error ? 'máy không có ffmpeg' : false;
const GOC = mkdtempSync(path.join(tmpdir(), 'ntv mổ hình ')); test.after(() => { try { rmSync(GOC, { recursive: true, force: true, maxRetries: 20, retryDelay: 250 }); } catch { /* Windows còn giữ tệp tạm */ } });

test('mổ hình và chấm điểm trên video có đáp án', { skip: thieu, concurrency: 2 }, async (t) => {
  await Promise.all(['cat_thang', 'chuyen_canh', 'khong_cat', 'giong_nhau', 'tep_la', 'chu_hien', 'doc_nhanh', 'tep_hiem', 'bang_diem', 'loi_hoat_anh'].map((bai) => t.test(bai, { timeout: 600000 }, async () => {
    const c = spawn(PY, [TEP, path.join(GOC, bai), bai], { env, windowsHide: true }); let ra = ''; for (const l of [c.stdout, c.stderr]) l.on('data', (b) => { ra += b; });
    const ma = await new Promise((r) => { c.on('error', () => r(-1)); c.on('close', r); }); assert.equal(ma, 0, ra.slice(-3000));
  })));
});
