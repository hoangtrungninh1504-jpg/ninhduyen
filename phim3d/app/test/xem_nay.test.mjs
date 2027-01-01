// Màn Đang vẽ lúc Claude viết: hiện ảnh xem_dai.png Claude đang soi, đổi khi có ảnh mới, không hiện ảnh dở, không mở tệp khác.
import test, { after, before } from 'node:test';
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import { mkdirSync, mkdtempSync, readFileSync, rmSync, symlinkSync, utimesSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { deflateSync, crc32 } from 'node:zlib';

const GOC = mkdtempSync(path.join(tmpdir(), 'ntv xem ')); Object.assign(process.env, { NTV_DU_AN: path.join(GOC, 'du_an'), NTV_TU_TAO: path.join(GOC, 'tu_tao'), NTV_KHO_AM: path.join(GOC, 'kho_am'), NTV_KHO_TN: path.join(GOC, 'kho_tn'), NTV_MOI_TRUONG: path.join(GOC, 'mt') });
const { taoServer, moCong } = await import('../server.mjs'); let pw; try { pw = createRequire(import.meta.url)('playwright'); } catch { /* không có */ }
const crc = crc32 ?? ((b) => { let c = ~0; for (const x of b) { c ^= x; for (let k = 0; k < 8; k++) c = c >>> 1 ^ (c & 1 ? 0xedb88320 : 0); } return ~c >>> 0; });
/** Ảnh một màu, lưới ba cột như xem_dai.png. */
const png = (r, g, b, W = 1452, H = 822) => { const khoi = (t, d) => { const x = Buffer.concat([Buffer.from(t), d]), o = Buffer.alloc(8 + x.length); o.writeUInt32BE(d.length); x.copy(o, 4); o.writeUInt32BE(crc(x), o.length - 4); return o; }, dau = Buffer.alloc(13); dau.writeUInt32BE(W); dau.writeUInt32BE(H, 4); dau[8] = 8; dau[9] = 2; const h = Buffer.alloc(W * 3 + 1); for (let x = 0; x < W; x++) h.set(x % 486 < 480 ? [r, g, b] : [255, 255, 255], x * 3 + 1); return Buffer.concat([Buffer.from('\x89PNG\r\n\x1a\n', 'latin1'), khoi('IHDR', dau), khoi('IDAT', deflateSync(Buffer.concat(Array(H).fill(h)))), khoi('IEND', Buffer.alloc(0))]); };
const DO = png(200, 30, 30), LUC = png(30, 160, 60), LAM = png(30, 60, 200); let srv, u;
before(async () => { srv = taoServer({ xemMoiTruong: async () => ({ muc: [], san: true }), xemGiong: async () => ({ co: true }) }); u = `http://127.0.0.1:${(await moCong(srv, 25000 + (process.pid % 16000))).cong}`; });
after(async () => { await srv.hang.tat(); srv.close(); srv.closeAllConnections?.(); rmSync(GOC, { recursive: true, force: true, maxRetries: 20, retryDelay: 250 }); });
const phim = (id, them) => { const v = { id, prompt: 'Hổ chạy trong rừng', tieu_de: 'Hổ đi chơi', boi_canh: 'rung', nhan_vat: [], loi_thoai: [], chat_luong: 'nhap', ti_le: 'ngang', dai: 10, tao_luc: Date.now(), xep_luc: 1, bat_dau: Date.now() - 5000, trang_thai: 'claude', buoc: 'Claude đang soi ảnh xem thử', ...them }; mkdirSync(srv.hang.d(id), { recursive: true }); srv.hang.ds.set(id, v); return v; };
const ghi = (id, than, lan, giay = 0) => { const f = srv.hang.d(id, 'xem_dai.png'); mkdirSync(path.dirname(f), { recursive: true }); writeFileSync(f, than); const t = new Date(Date.now() + giay * 1000); utimesSync(f, t, t); if (lan) writeFileSync(srv.hang.d(id, '.xem_thu.lan'), JSON.stringify({ lan, dai: lan, ma: 'x', luc: 1 })); };
const lay = async (id) => { const r = await fetch(`${u}/api/viec/${id}/xem-nay`); return [r.status, r.headers.get('content-type'), Buffer.from(await r.arrayBuffer())]; };

test('đường lấy ảnh: chỉ xem_dai.png của đúng phim đang viết; ảnh dở, ảnh lượt trước, lối tắt tới tệp khác đều không trả', async () => {
  const id = '20260101000000xem001', khac = '20260101000000xem002', v = phim(id); phim(khac); assert.equal((await lay(id))[0], 404); ghi(id, DO, 2); const [ma, kieu, b] = await lay(id); assert.deepEqual([ma, kieu, b.equals(DO)], [200, 'image/png', true]); assert.equal((await lay(khac))[0], 404);
  const x = (await (await fetch(`${u}/api/trang-thai?nhe=1`)).json()).viec.find((y) => y.id === id).xem_nay; assert.equal(x.lan, 2); assert.ok(x.luc > 0 && !x.than);
  ghi(id, DO.subarray(0, DO.length - 40)); assert.equal((await lay(id))[0], 404, 'ảnh ghi dở'); assert.equal(srv.hang.xemNay(v), null); ghi(id, Buffer.from('mật khẩu'.repeat(20))); assert.equal((await lay(id))[0], 404, 'không phải ảnh');
  ghi(id, DO, 1, -3600); assert.equal((await lay(id))[0], 404, 'ảnh của lượt trước'); ghi(id, DO, 1); v.trang_thai = 'xong'; assert.equal((await lay(id))[0], 404, 'hết viết thì thôi'); v.trang_thai = 'claude';
  if (process.platform !== 'win32') { const f = srv.hang.d(id, 'xem_dai.png'), bi = path.join(GOC, 'bi_mat.png'); writeFileSync(bi, LUC); rmSync(f); symlinkSync(bi, f); assert.equal((await lay(id))[0], 404, 'lối tắt'); }
  for (const d of [`${id}/xem-nay/..%2fcanh.py`, `..%2f${id}/xem-nay`, `${id}/xem_dai.png`, 'khongco12345/xem-nay', `${id}c0001/xem-nay`]) assert.equal((await fetch(`${u}/api/viec/${d}`)).status, 404, d);
});

test('phim dài: lấy ảnh của chương đang viết, đổi chương thì hết ảnh chương cũ', async () => {
  const id = '20260101000000xem003', v = phim(id, { dai: 40, chuong: { tong: 2, xong: 0, nay: 1, luc: 1 } }), c = (ma) => ({ ma, ten: `C${ma}`, dai: 20, noi: 'rung', nhan_vat: [], viec: 'x', ket: '', vao: 'cat', nhac: '', thoai: [], mon: [] });
  writeFileSync(srv.hang.d(id, 'dan_y.json'), JSON.stringify({ mach: [], den: 40, chuong: [c(1), c(5)] })); ghi(`${id}c0001`, DO, 3); assert.ok((await lay(id))[2].equals(DO)); assert.equal(srv.hang.xemNay(v).lan, 3);
  v.chuong.nay = 2; assert.equal((await lay(id))[0], 404); ghi(`${id}c0005`, LUC, 1); assert.ok((await lay(id))[2].equals(LUC));
});

test('màn Đang vẽ: hiện ảnh kèm số bản nháp, tự đổi, đang ghi dở thì giữ ảnh cũ, sang vẽ thì hết', { skip: pw ? false : 'cần Playwright' }, async () => {
  const id = '20260101000000xem004', v = phim(id), b = await pw.chromium.launch(), p = await b.newPage({ viewport: { width: 1280, height: 860 } }), hong = []; p.on('pageerror', (e) => hong.push(e.message));
  const mau = () => p.evaluate(() => { const i = document.querySelector('.xem-nay img,.xem-nay canvas'); if (!i) return null; if (i.tagName === 'IMG' && (!i.complete || !i.naturalWidth)) return 'vỡ'; const c = document.createElement('canvas'); c.width = c.height = 1; const g = c.getContext('2d'); g.drawImage(i, 0, 0, 9, 9, 0, 0, 1, 1); return [...g.getImageData(0, 0, 1, 1).data].slice(0, 3).join(); }), chu = (n) => p.waitForFunction((n) => document.querySelector('.xem-nay p')?.textContent === `Bản nháp thứ ${n}, Claude còn đang chỉnh`, n, { timeout: 8000 }), nghi = (ms) => p.waitForTimeout(ms);
  try {
    await p.goto(`${u}/#dang-ve/${id}`); await p.waitForSelector('#ve-hinh .lop-hinh'); assert.equal(await mau(), null); ghi(id, DO, 1); await chu(1); assert.equal(await mau(), '200,30,30'); if (process.env.NTV_ANH) await p.screenshot({ path: path.join(process.env.NTV_ANH, 'xem1.png') });
    ghi(id, LUC.subarray(0, 900), 2); await nghi(2500); assert.equal(await mau(), '200,30,30', 'đang ghi dở'); rmSync(srv.hang.d(id, 'xem_dai.png')); await nghi(1500); assert.equal(await mau(), '200,30,30', 'đang dựng ảnh mới'); ghi(id, LUC, 2); await chu(2); assert.equal(await mau(), '30,160,60');
    // Ảnh tới trang bị hỏng giữa đường: vẫn giữ ảnh cũ rồi tự thử lại.
    let lan = 0; await p.route('**/xem-nay*', (r) => (lan++ ? r.continue() : r.fulfill({ contentType: 'image/png', body: LAM.subarray(0, 50) }))); ghi(id, LAM, 3, 2); await chu(3); assert.ok(lan >= 2); assert.equal(await mau(), '30,60,200');
    const anhThat = process.env.NTV_ANH_THAT; if (anhThat) { ghi(id, readFileSync(anhThat), 4, 4); await chu(4); await p.screenshot({ path: path.join(process.env.NTV_ANH, 'xem_that.png') }); await p.setViewportSize({ width: 390, height: 844 }); await nghi(500); await p.screenshot({ path: path.join(process.env.NTV_ANH, 'xem_dt.png') }); }
    // Phim tám cú: tấm ghép 2 cột x 8 hàng được xếp lại thành 4 x 4 cho vừa khung ngang, mỗi ô vẫn đúng màu.
    ghi(id, png(30, 160, 60, 966, 2202), 5, 6); await chu(5); assert.deepEqual(await p.evaluate(() => { const c = document.querySelector('.xem-nay canvas'); return [c.width, c.height, [...c.getContext('2d').getImageData(1500, 900, 1, 1).data].slice(0, 3).join()]; }), [4 * 486 - 6, 4 * 276 - 6, '30,160,60']);
    const { luoi } = await p.evaluate(async () => { const { luoiVua } = await import('/js/dang_ve.js'), g = (...a) => { const x = luoiVua(...a); return x && [x.c, x.hang]; }; return { luoi: [g(966, 2202, 'ngang', 690, 350), g(1452, 822, 'ngang', 690, 350), g(1452, 1650, 'ngang', 690, 350), g(1098, 2910, 'doc', 300, 530), g(480, 270, 'ngang', 690, 350), g(500, 300, 'ngang', 690, 350)] }; }); assert.deepEqual(luoi.slice(0, 3), [[4, 4], [3, 3], [6, 3]]); assert.deepEqual(luoi.slice(4), [[1, 1], null]);
    Object.assign(v, { trang_thai: 'render', buoc: 'Đang vẽ từng khung hình', khung: 5, tong: 240 }); await p.waitForSelector('.xem-nay', { state: 'detached', timeout: 8000 }); assert.deepEqual(hong, []);
  } finally { await b.close(); }
});
