// Hộp Sửa phim trên trang thật: ô độ dài gõ sai hay bỏ trống không được làm nút đứng im, cũng không gửi lời nhờ vô nghĩa cho Claude.
import test from 'node:test';
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { khiConMo } from './ci/tuyen.mjs';

const GOC = mkdtempSync(path.join(tmpdir(), 'ntv sửa '));
Object.assign(process.env, { NTV_DU_AN: path.join(GOC, 'du_an'), NTV_TU_TAO: path.join(GOC, 'tu_tao'), NTV_KHO_AM: path.join(GOC, 'kho_am'), NTV_KHO_TN: path.join(GOC, 'kho_tn'), NTV_MOI_TRUONG: path.join(GOC, 'mt') });
const { taoServer, moCong } = await import('../server.mjs');
let pw; try { pw = createRequire(import.meta.url)('playwright'); } catch { /* không có */ }

test('sửa phim: bỏ trống ô độ dài là giữ nguyên độ dài; số sai trong phần đã gập thì mở ra cho thấy', { skip: pw ? false : 'cần Playwright' }, async () => {
  const id = '20260101000000abcdef', d = path.join(process.env.NTV_DU_AN, id); mkdirSync(d, { recursive: true }); writeFileSync(path.join(d, 'canh.py'), '# cảnh\n'); writeFileSync(path.join(d, 'phim.mp4'), 'x');
  writeFileSync(path.join(d, 'viec.json'), JSON.stringify({ id, tieu_de: 'Hổ dạo', prompt: 'Hổ dạo', boi_canh: 'rung', trang_thai: 'xong', dai: 6, chat_luong: 'nhap', nhan_vat: [], loi_thoai: [], tao_luc: 1, xong_luc: 2, nhom: id, ban: 1 }));
  const srv = taoServer({ xemMoiTruong: async () => ({ muc: [], san: true }), xemGiong: async () => ({ co: true }) }), u = `http://127.0.0.1:${(await moCong(srv, 30000 + (process.pid % 9000))).cong}`, b = await pw.chromium.launch(), gui = [];
  try {
    const p = await b.newPage(); p.setDefaultTimeout(15000); await p.route('**/api/viec/*/sua', (r) => { gui.push(r.request().postDataJSON()); return r.fulfill({ status: 400, json: { loi: 'thử' } }); });
    await p.goto(`${u}/#thu-vien`); await p.click('.phim .bia'); await p.click('#chieu >> text=Sửa phim'); const o = p.locator('#hop input[type=number]'), gap = p.locator('#hop summary', { hasText: 'Tùy chọn thêm' }), lam = p.locator('#hop button.chinh');
    await gap.click(); await o.fill(''); await lam.click(); await p.waitForSelector('#hop .loi:visible');
    assert.match(await p.textContent('#hop .loi'), /Viết điều bạn muốn sửa/); assert.equal(gui.length, 0, 'không nhờ Claude đổi phim thành 0 giây');
    await p.fill('#hop textarea', 'cho Hổ cười'); await lam.click(); await p.waitForSelector('#hop .loi:text("thử")'); assert.deepEqual([gui[0].yeu_cau, gui[0].dai], ['cho Hổ cười', undefined]);
    await o.fill('1'); await gap.click(); assert.ok(!await o.isVisible()); await lam.click(); await o.waitFor({ state: 'visible' }); assert.equal(gui.length, 1); assert.ok(await o.evaluate((n) => n === document.activeElement), 'đứng ngay ở ô sai');
    // bấm đúp nút thùng rác: lệnh thứ hai không bỏ thêm phim nào nên không được báo là hai lần
    const q = await b.newPage(); q.setDefaultTimeout(15000); await q.goto(`${u}/#thu-vien`); await q.locator('.phim button[aria-label^="Xóa phim"]').evaluate((n) => { n.click(); n.click(); });
    await q.waitForSelector('text=Hoàn tác'); await q.waitForTimeout(600); assert.match(await q.textContent('body'), /Đã bỏ “Hổ dạo” vào Thùng rác/); assert.doesNotMatch(await q.textContent('body'), /2 lần liền/); await q.click('text=Hoàn tác'); await q.waitForSelector('.phim .bia');
    // như trên, nhưng câu trả lời của lệnh thừa về trước câu của lệnh thật
    let lanBo = 0; await q.route('**/api/thu-vien/bo', khiConMo(async (r) => { const t = ++lanBo, x = await r.fetch(); if (t === 1) await new Promise((k) => setTimeout(k, 700)); await r.fulfill({ response: x }); }));
    await q.waitForSelector('text=Hoàn tác', { state: 'detached' }); await q.locator('.phim button[aria-label^="Xóa phim"]').evaluate((n) => { n.click(); n.click(); });
    await q.waitForSelector('text=Hoàn tác'); await q.waitForTimeout(1300); assert.equal(lanBo, 2); assert.match(await q.textContent('body'), /Đã bỏ “Hổ dạo” vào Thùng rác/); assert.doesNotMatch(await q.textContent('body'), /2 lần liền/);
  } finally { await b.close(); await srv.hang.tat(); srv.close(); srv.closeAllConnections(); rmSync(GOC, { recursive: true, force: true, maxRetries: 20, retryDelay: 250 }); }
});
