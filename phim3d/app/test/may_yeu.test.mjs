// Máy yếu, ổ cứng chậm: chậm không được báo thành thiếu, màn đầu hiện trước khi đọc xong thư viện, nút bấm phải đổi ngay.
import test, { after } from 'node:test';
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import { chmodSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const T = path.dirname(fileURLToPath(import.meta.url)), GOC = mkdtempSync(path.join(tmpdir(), 'ntv máy yếu ')), CHAM = path.join(GOC, 'cham.mjs'), ngu = (ms) => new Promise((r) => setTimeout(r, ms));
writeFileSync(CHAM, '#!/usr/bin/env node\nsetTimeout(() => {}, 20000);\n'); chmodSync(CHAM, 0o755);
Object.assign(process.env, { NTV_DU_AN: path.join(GOC, 'du_an'), NTV_TU_TAO: path.join(GOC, 'tt'), NTV_KHO_AM: path.join(GOC, 'am'), NTV_KHO_TN: path.join(GOC, 'tn'), NTV_COVER: path.join(GOC, 'cover'), NTV_MOI_TRUONG: path.join(GOC, 'mt'), NTV_CLAUDE: CHAM, NTV_PYTHON: CHAM, NTV_TRINH_DUYET: path.join(T, 'trinh_duyet_gia.mjs'), NTV_CHO_MAY: '1' });
const M = await import('../moi_truong.mjs'), { taoServer, moCong } = await import('../server.mjs');
after(() => { try { rmSync(GOC, { recursive: true, force: true, maxRetries: 20, retryDelay: 250 }); } catch { /* Windows còn giữ tệp */ } });

test('Claude và bộ dựng hình trả lời quá chậm: nói máy chậm, không đòi cài lại thứ đã có', async () => {
  const m = await M.kiemTra(), lay = (k) => m.muc.find((x) => x.ma === k); for (const k of ['claude', 'goi']) { assert.equal(lay(k).tot, true, k); assert.match(lay(k).chu, /Máy đang chậm/, k); assert.ok(!lay(k).nut && !lay(k).cachLam, k); }
});

test('Kiểm tra lại và đổi cách vẽ: báo đang kiểm tra ngay, không bắt chờ xem xong máy', async () => {
  let tha; const giu = new Promise((r) => { tha = r; }); let lan = 0; const srv = taoServer({ xemMoiTruong: async () => { if (lan++) await giu; return { muc: [], san: true, kieu_ve: 'nhanh' }; }, xemGiong: async () => ({ co: true }), thuLai: () => giu }), u = `http://127.0.0.1:${(await moCong(srv, 30000 + (process.pid % 9000))).cong}`;
  const goi = async (d, x) => (await fetch(u + d, x && { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(x) })).json();
  try {
    await goi('/api/trang-thai'); for (let i = 0; i < 50 && !(await goi('/api/trang-thai')).moi_truong; i++) await ngu(20); assert.equal((await goi('/api/trang-thai')).dang_kiem, false);
    await goi('/api/kiem-tra', {}); assert.equal((await goi('/api/trang-thai')).dang_kiem, true, 'nút đổi chữ ngay');
    const t = Date.now(); await goi('/api/kieu-ve', { kieu: 'ky' }); assert.ok(Date.now() - t < 1000); assert.equal((await goi('/api/trang-thai')).moi_truong.kieu_ve, 'ky', 'nút không nhảy về chỗ cũ');
    tha(); for (let i = 0; i < 100 && (await goi('/api/trang-thai')).dang_kiem; i++) await ngu(20); assert.equal((await goi('/api/trang-thai')).dang_kiem, false);
  } finally { tha(); await srv.hang.tat(); srv.close(); srv.closeAllConnections(); }
});

let pw; try { pw = createRequire(import.meta.url)('playwright'); } catch { /* không có */ }
test('thư viện đọc lâu: màn Làm phim vẫn hiện trước; trang Thư viện thì báo đang đọc', { skip: pw ? false : 'cần Playwright' }, async () => {
  const srv = taoServer({ xemMoiTruong: async () => ({ muc: [], san: true }), xemGiong: async () => ({ co: true }) }), u = `http://127.0.0.1:${(await moCong(srv, 39000 + (process.pid % 9000))).cong}`, b = await pw.chromium.launch();
  try { for (const [h, co] of [['', '#loi-ke'], ['#thu-vien', 'text=App đang đọc phim và kho trên máy']]) { const p = await b.newPage(); let tha; const giu = new Promise((r) => { tha = r; }); await p.route('**/api/thu-vien', async (r) => { await giu; await r.continue(); }); await p.goto(`${u}/${h}`); await p.waitForSelector(co, { timeout: 5000 }); tha(); if (h) await p.waitForSelector('#phim-ds', { timeout: 5000 }); await p.close(); } } finally { await b.close(); await srv.hang.tat(); srv.close(); srv.closeAllConnections(); }
});
