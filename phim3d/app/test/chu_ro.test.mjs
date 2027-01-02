// Chữ phải đọc được: không trang nào, nền sáng hay tối, có chữ trùng màu với thứ thật sự nằm dưới nó.
// Người dùng từng gặp màn Đang vẽ chữ trắng trên nền trắng vì hai tệp kiểu cùng đặt tên lớp .bang.
import test, { after } from 'node:test';
import assert from 'node:assert/strict';
import { mkdirSync, mkdtempSync, rmSync } from 'node:fs';
import { createRequire } from 'node:module';
import { tmpdir } from 'node:os';
import path from 'node:path';

const GOC = mkdtempSync(path.join(tmpdir(), 'ntv_chu_')); Object.assign(process.env, { NTV_DU_AN: path.join(GOC, 'd'), NTV_TU_TAO: path.join(GOC, 't'), NTV_KHO_AM: path.join(GOC, 'a'), NTV_KHO_TN: path.join(GOC, 'k'), NTV_COVER: path.join(GOC, 'c'), NTV_MOI_TRUONG: path.join(GOC, 'm') });
let pw; try { pw = createRequire(import.meta.url)('playwright'); } catch { /* không có */ }
const { taoServer, moCong } = await import('../server.mjs');
after(() => { try { rmSync(GOC, { recursive: true, force: true, maxRetries: 20, retryDelay: 250 }); } catch { /* Windows còn giữ tệp tạm */ } });

/** Chạy trong trang: mọi chữ đang thấy mà tương phản với lớp nền ngay dưới nó không tới 2,5. Chữ đè lên ảnh, lên dải chuyển màu thì bỏ qua. */
const quet = () => {
  const so = (c) => { const m = c.match(/[\d.]+/g)?.map(Number); return m ? [m[0], m[1], m[2], m[3] ?? 1] : [0, 0, 0, 0]; }, sang = ([r, g, b]) => { const f = (x) => { x /= 255; return x <= .03928 ? x / 12.92 : ((x + .055) / 1.055) ** 2.4; }; return .2126 * f(r) + .7152 * f(g) + .0722 * f(b); }, ra = [];
  for (const e of document.querySelectorAll('body *')) {
    const s = getComputedStyle(e), r = e.getBoundingClientRect(), chu = [...e.childNodes].filter((n) => n.nodeType === 3).map((n) => n.data.trim()).join(' ').trim() || (/^(INPUT|TEXTAREA)$/.test(e.tagName) && !/^(checkbox|radio|range|color|file)$/.test(e.type) ? e.value || e.placeholder : ''); if (!chu || r.width < 4 || r.height < 4 || s.visibility === 'hidden' || +s.opacity < .3 || r.bottom < 0 || r.top > innerHeight) continue;
    const x = Math.min(innerWidth - 2, Math.max(1, r.left + Math.min(r.width / 2, 40))), y = Math.min(innerHeight - 2, Math.max(1, r.top + r.height / 2)), ds = document.elementsFromPoint(x, y), i = ds.indexOf(e); if (i < 0) continue;
    const lop = []; let anh = false; for (const q of ds.slice(i)) { const k = getComputedStyle(q); if (/^(IMG|VIDEO|CANVAS)$/.test(q.tagName) || k.backgroundImage !== 'none') { anh = true; break; } const c = so(k.backgroundColor); if (c[3] > 0) lop.push(c); if (c[3] >= 1) break; } if (anh) continue;
    let n = [255, 255, 255]; for (const c of lop.reverse()) n = [0, 1, 2].map((j) => c[j] * c[3] + n[j] * (1 - c[3])); const a = sang(so(s.color)), b = sang(n), t = (Math.max(a, b) + .05) / (Math.min(a, b) + .05); if (t < 2.5) ra.push(`“${chu.slice(0, 40)}” chữ ${s.color} trên nền ${n.map(Math.round)}`);
  }
  return [...new Set(ra)];
};

test('mọi trang, mọi chặng của màn Đang vẽ, nền sáng và nền tối: không chữ nào chìm vào nền', { skip: pw ? false : 'không có playwright', timeout: 240e3 }, async () => {
  const srv = taoServer({ xemMoiTruong: async () => ({ muc: [], san: true }) }), chang = { viet: { trang_thai: 'claude', buoc: 'Claude đang viết' }, ve: { trang_thai: 'render', buoc: 'Đang vẽ từng khung hình', khung: 60, tong: 240, con_lai: 90 }, ghep: { trang_thai: 'ghep', buoc: 'Đang ghép video', khung: 240, tong: 240 }, cho: { trang_thai: 'cho' }, loi: { trang_thai: 'loi', loi: 'Mất mạng giữa chừng' }, huy: { trang_thai: 'huy' } }, ds = [];
  for (const [k, x] of Object.entries(chang)) { const id = `20260101000000${k}00`; ds.push(id); mkdirSync(srv.hang.d(id), { recursive: true }); srv.hang.ds.set(id, { id, prompt: 'Hổ đi chơi', tieu_de: 'Hổ đi chơi', boi_canh: 'rung', nhan_vat: [], loi_thoai: [], chat_luong: 'nhap', ti_le: 'ngang', dai: 10, tao_luc: Date.now(), xep_luc: 1, bat_dau: Date.now() - 5000, ...x }); }
  const u = `http://127.0.0.1:${(await moCong(srv, 40000 + (process.pid % 15000))).cong}`, b = await pw.chromium.launch(), trang = ['lam-phim', 'phan-canh', 'cover', 'thu-vien', 'cai-dat', 'kho', 'kho/ntv', 'kho/dat_nan', 'kho/dat_nan/nhan_vat', ...['nhan_vat', 'boi_canh', 'do_vat', 'dong_tac', 'hinh_anh', 'am_thanh', 'logo', 'rac'].map((k) => `kho/${k}`), ...ds.map((id) => `dang-ve/${id}`)], loi = [];
  try {
    await Promise.all(['sang', 'toi'].map(async (nen) => {
      const p = await (await b.newContext({ viewport: { width: 1366, height: 900 }, reducedMotion: 'reduce' })).newPage(); await p.addInitScript((n) => localStorage.setItem('ntv-nen', n), nen); let n = 0;
      for (const t of trang) { await p.goto('about:blank'); await p.goto(`${u}/#${t}`); await p.waitForSelector('#noi-dung > *'); await p.waitForTimeout(350); n += await p.evaluate(() => document.querySelector('#noi-dung').textContent.trim().length); for (const x of await p.evaluate(quet)) loi.push(`${nen} #${t}: ${x}`); }
      assert.ok(n > 1000, 'trang có chữ để soi');
    })); assert.deepEqual(loi, []);
  } finally { for (const id of ds) srv.hang.ds.delete(id); await b.close(); await srv.hang.tat(); srv.close(); srv.closeAllConnections?.(); }
});
