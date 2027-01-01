// Việc đời thường có đồ đi kèm (vẽ, câu cá, đọc sách...) và động tác thú bốn chân. Cần Python có bpy (NTV_PYTHON), không có thì bỏ qua.
import test from 'node:test';
import assert from 'node:assert/strict';
import { execFile } from 'node:child_process';
import { mkdtempSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const T = path.dirname(fileURLToPath(import.meta.url)), PY = process.env.NTV_PYTHON || 'python3';
const chay = (...a) => new Promise((r) => execFile(PY, a, { maxBuffer: 1 << 26, env: { ...process.env, PYTHONUTF8: '1' } }, (e, ra, loi) => r({ ma: e ? e.code ?? 1 : 0, ra, loi })));
const can = (await chay('-c', 'import bpy, skimage, scipy')).ma === 0 ? {} : { skip: 'máy không có bpy' };

for (const [phan, ten, it] of [['nguoi', '13 việc của người trên năm vóc dáng: lặp êm, chân không trượt, đồ trong tay, hiện và cất đúng lúc', 39], ['thu', 'thú bốn chân giơ chân, cọ đầu, dụi, ngủ, ăn', 15], ['goi', 'tên có dấu, không dấu; gọi sai thân thì nói rõ; hai việc liền nhau', 1]])
  test(ten, can, async () => {
    const d = mkdtempSync(path.join(tmpdir(), 'ntv doi thuong ')), r = await chay(path.join(T, 'kiem_doi_thuong.py'), phan, d); rmSync(d, { recursive: true, force: true, maxRetries: 20, retryDelay: 250 });
    assert.equal(r.ma, 0, r.loi.slice(-1500)); const k = JSON.parse(r.ra.trim().split('\n').at(-1)); assert.deepEqual(k.loi, []); assert.equal(k.so, it);
  });
