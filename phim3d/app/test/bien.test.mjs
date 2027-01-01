// Biển và bãi cát: số đo trong DIEN_VIEN.md đúng với cảnh, lội nước, vẽ thật ở chế độ nhẹ. Cần Python có bpy (NTV_PYTHON) và trình duyệt, không có thì bỏ qua.
import test from 'node:test';
import assert from 'node:assert/strict';
import { execFile } from 'node:child_process';
import { mkdtempSync, readFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { dsTrinhDuyet, veNhanh } from '../ve_nhanh.mjs';
import { timFfmpeg } from '../moi_truong.mjs';

const T = path.dirname(fileURLToPath(import.meta.url)), PY = process.env.NTV_PYTHON || 'python3', doc = (...a) => readFileSync(path.join(T, '..', ...a), 'utf8');
const goi = (c, a, k = {}) => new Promise((r) => execFile(c, a, { maxBuffer: 1 << 26, env: { ...process.env, PYTHONUTF8: '1' }, ...k }, (e, ra, loi) => r({ ma: e ? e.code ?? 1 : 0, ra, loi })));
const can = (await goi(PY, ['-c', 'import bpy, skimage, scipy'])).ma === 0 ? {} : { skip: 'máy không có bpy' };

test('hướng dẫn nói đúng là hai nơi này có biển', () => {
  const hd = doc('HUONG_DAN_CLAUDE.md'), bc = doc('..', 'nguon', 'tuy_chon_bc.json');
  for (const s of [hd, bc, doc('TRA_CUU.md'), doc('DIEN_VIEN.md')]) assert.doesNotMatch(s, /không có (nước )?biển/i);
  assert.match(hd, /\*\*Biển\*\* nằm bên phải chiều chạy/); assert.match(doc('DIEN_VIEN.md'), /## 7\. Chơi ở bãi biển/);
  const mau = Object.values(JSON.parse(bc).loai).flatMap((l) => l.mau_san).filter((m) => m.gia_tri.bien); assert.deepEqual(mau.map((m) => m.ma).sort(), ['mau_dao_dua', 'mau_pho_bien']); for (const m of mau) assert.match(m.tinh, /biển/i);
});

/** Hình thô rgb của vài khung, vẽ bằng máy vẽ nhanh ở chế độ nhẹ. */
async function ve(d, khung) {
  const cu = process.env.NTV_VE_THEM; process.env.NTV_VE_THEM = 'nhe=1';
  try { await veNhanh({ thuMucCanh: path.join(d, 'c'), tepRa: path.join(d, 'k_%d.png'), rong: 480, cao: 270, anhTai: khung, ffmpeg: timFfmpeg() }); } finally { if (cu === undefined) delete process.env.NTV_VE_THEM; else process.env.NTV_VE_THEM = cu; }
  return Promise.all(khung.map(async (_, i) => { const r = await goi(timFfmpeg(), ['-loglevel', 'error', '-i', path.join(d, `k_${i + 1}.png`), '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], { encoding: 'buffer' }); assert.equal(r.ma, 0, String(r.loi)); return r.ra; }));
}

for (const bc of ['mau_dao_dua', 'mau_pho_bien', 'rung']) test(`${bc}: ${bc === 'rung' ? 'cảnh không biển giữ nguyên' : 'bãi cát, lội nước, sóng chạy'}`, can, async () => {
  const d = mkdtempSync(path.join(tmpdir(), 'ntv bien '));
  try {
    const r = await goi(PY, [path.join(T, 'kiem_bien.py'), bc, d]); assert.equal(r.ma, 0, r.loi.slice(-1500)); assert.deepEqual(JSON.parse(r.ra.trim().split('\n').at(-1)).loi, []);
    if (bc === 'rung' || !dsTrinhDuyet().length) return;
    const [a, b] = await ve(d, [20, 50]); let xanh = 0, doi = 0, bot = 0;
    for (let i = 0; i < a.length; i += 3) { const nuoc = a[i + 2] > a[i] + 45 && a[i + 1] > a[i] + 30; xanh += nuoc; if (nuoc && Math.abs(a[i] - b[i]) + Math.abs(a[i + 1] - b[i + 1]) + Math.abs(a[i + 2] - b[i + 2]) > 24) doi++; if (i > a.length / 3 && Math.min(a[i], a[i + 1], a[i + 2]) > 205) bot++; }
    const n = a.length / 3; assert.ok(xanh > n * .1, `ít nước quá ${xanh / n}`); assert.ok(doi > n * .01, `mặt nước đứng yên ${doi / n}`); assert.ok(bot > n * .002, `không thấy bọt ${bot / n}`);
  } finally { rmSync(d, { recursive: true, force: true, maxRetries: 20, retryDelay: 250 }); }
});
