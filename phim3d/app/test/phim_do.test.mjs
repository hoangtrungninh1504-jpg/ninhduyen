// App bị tắt giữa chừng: mở lại thì trang chính nhắc phim đang dở, bấm Làm tiếp là phim đó chạy trước các phim còn chờ.
import test from 'node:test';
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';

const GOC = mkdtempSync(path.join(tmpdir(), 'ntv dở '));
Object.assign(process.env, { NTV_DU_AN: path.join(GOC, 'du_an'), NTV_TU_TAO: path.join(GOC, 'tu_tao'), NTV_KHO_AM: path.join(GOC, 'kho_am'), NTV_KHO_TN: path.join(GOC, 'kho_tn'), NTV_MOI_TRUONG: path.join(GOC, 'mt') });
const { taoServer, moCong } = await import('../server.mjs');
let pw; try { pw = createRequire(import.meta.url)('playwright'); } catch { /* không có */ }
const ID = (n) => `2026010100000${n}abcdef`;
const phim = (n, them) => { const d = path.join(process.env.NTV_DU_AN, ID(n)); mkdirSync(d, { recursive: true }); writeFileSync(path.join(d, 'viec.json'), JSON.stringify({ id: ID(n), tieu_de: `Phim số ${n}`, prompt: 'Hổ dạo', boi_canh: 'rung', dai: 6, chat_luong: 'nhap', nhan_vat: [], loi_thoai: [], tao_luc: n, xep_luc: n, nhom: ID(n), ban: 1, ...them })); return d; };

test('mở lại app: trang chính nhắc phim dở; Để sau thì thôi nhắc; Làm tiếp thì chen trước phim chờ', { skip: pw ? false : 'cần Playwright' }, async () => {
  writeFileSync(path.join(phim(1, { trang_thai: 'render', canh_xong: true }), 'canh.py'), '# cảnh\n'); phim(2, { trang_thai: 'claude' }); phim(3, { trang_thai: 'cho' }); phim(4, { trang_thai: 'huy' });
  const srv = taoServer({ xemMoiTruong: async () => ({ muc: [], san: true }), xemGiong: async () => ({ co: true }) }), hang = srv.hang; hang.keTiep = () => {}; // không cho chạy thật
  const u = `http://127.0.0.1:${(await moCong(srv, 30000 + (process.pid % 9000))).cong}`, b = await pw.chromium.launch();
  try {
    const c = await b.newContext({ viewport: { width: 1366, height: 768 } }), p = await c.newPage(); p.setDefaultTimeout(15000); await p.goto(u); const o = p.locator('#phim-do'); await o.waitFor({ state: 'visible' });
    assert.match(await o.textContent(), /Phim “Phim số 2” đang làm dở.*viết lại cảnh từ đầu.*Xem cả 2 phim dở/); assert.ok(await o.evaluate((n) => { const r = n.getBoundingClientRect(); return r.bottom <= innerHeight; }), 'thấy ngay, không phải cuộn');
    if (process.env.NTV_CHUP) { await p.screenshot({ path: path.join(process.env.NTV_CHUP, 'phim_do.png') }); await p.setViewportSize({ width: 390, height: 844 }); await o.scrollIntoViewIfNeeded(); await p.screenshot({ path: path.join(process.env.NTV_CHUP, 'phim_do_hep.png') }); assert.ok(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth)); await p.setViewportSize({ width: 1366, height: 768 }); }
    await o.locator('text=Để sau').click(); await o.waitFor({ state: 'hidden' }); await p.reload(); await p.waitForSelector('#loi-ke'); await p.waitForTimeout(500); assert.ok(await o.isHidden(), 'tải lại trang vẫn thôi nhắc');
    const q = await (await b.newContext()).newPage(); q.setDefaultTimeout(15000); await q.goto(u); const o2 = q.locator('#phim-do'); await o2.waitFor({ state: 'visible' }); await o2.locator('text=Làm lại').click(); await q.waitForURL(/#dang-ve/);
    const cho = hang.danhSach((v) => v.trang_thai === 'cho').map((v) => v.id); assert.equal(cho.length, 2); assert.ok(hang.lay(ID(2)).xep_luc < hang.lay(ID(3)).xep_luc, 'phim dở đứng trước phim chờ');
    hang.lamLai(ID(4)); assert.ok(hang.lay(ID(4)).xep_luc > hang.lay(ID(3)).xep_luc, 'phim người dùng tự hủy thì xếp cuối như cũ');
  } finally { await b.close(); await hang.tat(); srv.close(); srv.closeAllConnections(); rmSync(GOC, { recursive: true, force: true, maxRetries: 20, retryDelay: 250 }); }
});
