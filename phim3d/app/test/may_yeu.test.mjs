// Máy yếu, ổ cứng chậm: chậm không được báo thành thiếu, màn đầu hiện trước khi đọc xong thư viện, nút bấm phải đổi ngay.
import test, { after } from 'node:test';
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import { spawnSync } from 'node:child_process';
import { chmodSync, mkdirSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs';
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

test('ghép phụ đề trên phim đã xong: có phần trăm trong lúc chờ', { skip: spawnSync('ffmpeg', ['-version']).status === 0 ? false : 'không có ffmpeg' }, async () => {
  const id = '20260101000000mayyeu', d = path.join(process.env.NTV_DU_AN, id); mkdirSync(d, { recursive: true }); assert.equal(spawnSync('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'lavfi', '-i', 'testsrc2=s=1920x1080:r=24:d=12', '-preset', 'ultrafast', '-pix_fmt', 'yuv420p', path.join(d, 'phim.mp4')]).status, 0);
  writeFileSync(path.join(d, 'phan_canh.json'), JSON.stringify({ bia: 1, cu: [{ tu: 0, den: 12, anh: 1, ai: [], loi: [] }], loi: [{ tu: 1, den: 3, ai: 'Hổ', chu: 'Xin chào' }] })); writeFileSync(path.join(d, 'viec.json'), JSON.stringify({ id, tieu_de: 'x', prompt: 'x', trang_thai: 'xong', dai: 12, chat_luong: 'dep', nhan_vat: [], loi_thoai: [], tao_luc: 1, xong_luc: 2, xep_luc: 1 }));
  const srv = taoServer({ xemMoiTruong: async () => ({ muc: [], san: true }), xemGiong: async () => ({ co: true }) }), u = `http://127.0.0.1:${(await moCong(srv, 48000 + (process.pid % 9000))).cong}`, thay = [];
  try {
    let xong = false; const lam = fetch(`${u}/api/viec/${id}/hoan-thien`, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ phu_de: true, logo: null }) }).then((r) => { xong = true; return r; });
    while (!xong) { const p = (await (await fetch(`${u}/api/trang-thai?nhe=1`)).json()).dang_ghep[id]; if (p !== undefined) thay.push(p); await ngu(50); }
    assert.equal((await lam).status, 200); assert.ok(thay.some((p) => p > 0 && p < 100), `phần trăm: ${thay}`); assert.deepEqual((await (await fetch(`${u}/api/trang-thai`)).json()).dang_ghep, {});
  } finally { await srv.hang.tat(); srv.close(); srv.closeAllConnections(); }
});
