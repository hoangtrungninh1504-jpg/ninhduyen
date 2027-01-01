// Trang Làm phim, hàng nút Chọn từ kho: thấy ngay không cần cuộn, chọn rồi hiện thẻ nhỏ có nút bỏ, gửi đúng món đã chọn, gợi ý món khớp lời kể, chọn được nhạc khi kho còn trống.
import test, { after, before } from 'node:test';
import assert from 'node:assert/strict';
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { tmpdir } from 'node:os';
import path from 'node:path';

const GOC = mkdtempSync(path.join(tmpdir(), 'ntv chọn kho ')); Object.assign(process.env, { NTV_DU_AN: path.join(GOC, 'd'), NTV_TU_TAO: path.join(GOC, 't'), NTV_KHO_AM: path.join(GOC, 'a'), NTV_KHO_TN: path.join(GOC, 'k'), NTV_COVER: path.join(GOC, 'c'), NTV_MOI_TRUONG: path.join(GOC, 'm') });
let pw; try { pw = createRequire(import.meta.url)('playwright'); } catch { /* không có */ }
const { taoServer, moCong } = await import('../server.mjs'), { KhoAm } = await import('../am_thanh.mjs'), bo = pw ? {} : { skip: 'không có playwright' };
/** Một giây im lặng, WAV 16-bit một kênh. */
const wav = () => { const n = 22050, b = Buffer.alloc(44 + n * 2); b.write('RIFF'); b.writeUInt32LE(36 + n * 2, 4); b.write('WAVEfmt ', 8); b.writeUInt32LE(16, 16); b.writeUInt16LE(1, 20); b.writeUInt16LE(1, 22); b.writeUInt32LE(22050, 24); b.writeUInt32LE(44100, 28); b.writeUInt16LE(2, 32); b.writeUInt16LE(16, 34); b.write('data', 36); b.writeUInt32LE(n * 2, 40); return b; };
const mo = []; let td, san = true;
async function moApp(cong) { const srv = taoServer({ xemMoiTruong: async () => (san ? { muc: [], san: true } : { san: false, muc: ['claude', 'dang_nhap', 'bo'].map((ma) => ({ ma, ok: false, san: false })) }), am: new KhoAm({ taoAm: async (_, ra) => { mkdirSync(path.dirname(ra), { recursive: true }); writeFileSync(ra, wav()); } }) }); mo.push(srv); return `http://127.0.0.1:${(await moCong(srv, cong)).cong}`; }
async function trang(u, width = 1366, height = 650) { const p = await (await td.newContext({ viewport: { width, height }, reducedMotion: 'reduce' })).newPage(); p.loi = []; p.on('pageerror', (e) => p.loi.push(e.message)); await p.goto(u); await p.waitForSelector('#chon-kho .nut'); await p.waitForFunction(() => document.querySelector('#man-ds .man')); await p.waitForTimeout(300); return p; }
before(async () => { if (pw) td = await pw.chromium.launch(); });
after(async () => { await td?.close(); for (const s of mo) { await s.hang.tat(); s.close(); s.closeAllConnections?.(); } try { rmSync(GOC, { recursive: true, force: true, maxRetries: 20, retryDelay: 250 }); } catch { /* Windows còn giữ tệp tạm */ } });
const CONG = 43000 + (process.pid % 15000);

test('hàng nút nằm trọn trong màn, trên nút Làm phim, kể cả khi còn khung 3 bước', bo, async () => {
  for (const s of [true, false]) {
    san = s; const u = await moApp(CONG + (s ? 0 : 5));
    for (const [w, h] of [[1366, 650], [936, 1068], [1920, 950]]) {
      const p = await trang(u, w, h); if (!s) await p.waitForSelector('.chao');
      const k = await p.evaluate(() => { const o = (e) => { const r = e.getBoundingClientRect(); return { t: r.top, b: r.bottom, l: r.left, r: r.right, chu: e.textContent, trung: e.contains(document.elementFromPoint((r.left + r.right) / 2, (r.top + r.bottom) / 2)) }; }; return { nut: [...document.querySelectorAll('#chon-kho .nut')].map(o), ten: o(document.querySelector('#chon-kho-ten')), lam: o(document.querySelector('#lam')), cuon: scrollY, tran: document.documentElement.scrollWidth > innerWidth }; });
      const noi = `${w}x${h}${s ? '' : ', còn 3 bước'}`; assert.deepEqual(k.nut.map((n) => n.chu), ['Chọn nhân vật', 'Chọn bối cảnh', 'Chọn âm thanh và nhạc', 'Chọn đồ vật', 'Chọn động tác'], noi); assert.equal(k.ten.chu, 'Chọn từ kho'); assert.equal(k.cuon, 0); assert.ok(!k.tran, `${noi}: tràn ngang`);
      for (const n of k.nut) { assert.ok(n.t >= 0 && n.b <= h && n.l >= 0 && n.r <= w, `${noi}: “${n.chu}” ở ngoài màn`); assert.ok(n.trung, `${noi}: “${n.chu}” bị che`); assert.ok(n.b <= k.lam.t, `${noi}: nút phải nằm trên Làm phim`); }
      assert.ok(k.lam.b <= h, `${noi}: nút Làm phim ở ngoài màn`); assert.deepEqual(p.loi, []); await p.context().close();
    }
  }
  san = true;
});

test('chọn từ từng ngăn: hiện thẻ nhỏ, đếm đúng, bỏ được, gửi đúng món', bo, async () => {
  const u = await moApp(CONG + 10), p = await trang(u), S = () => p.evaluate(async () => { const { S: s } = await import('/js/lam_phim.js'); return { nv: s.nv.map((n) => n.ten), bc: s.bc, am: s.am, tn: s.tn }; }), xong = async (k) => { await p.click('#to .to-chan .nut'); await p.waitForFunction((x) => document.activeElement?.dataset.chon === x, k, { timeout: 5000 }); /* đóng tờ thì về đúng nút */ };
  for (const [k, ma] of [['nv', 'ho'], ['bc', 'pho'], ['dt', 'ds_nhay_len']]) { await p.click(`[data-chon=${k}]`); await p.click(`#to .chon:has(input[value=${ma}])`); await xong(k); }
  await p.click('[data-chon=dv]'); await p.click('#to input[name=dv] >> nth=0'); await xong('dv');
  await p.click('[data-chon=am]'); assert.match(await p.textContent('#to .to-than>:first-child'), /^Nhạc và tiếng/, 'nhạc ở đầu ngăn, trên lời thoại');
  await p.click('#to .am-kho .nghe >> nth=0'); await p.waitForSelector('#to .am-kho li.chay'); assert.equal((await S()).am.length, 0, 'nghe thử không tự chọn');
  await p.click('#to input[name=am-san] >> nth=0'); await p.waitForSelector('#to .am-kho h3'); assert.equal(await p.isChecked('#to .am-kho .giong input >> nth=0'), true); await xong('am');
  const s = await S(); assert.equal(s.nv.length, 2); assert.equal(s.nv[0], 'ho'); assert.deepEqual([s.bc, s.tn, s.am.length], [['pho'], ['ds_nhay_len'], 1]);
  assert.deepEqual(await p.$$eval('#chon-kho .nut', (o) => o.map((n) => n.querySelector('.dem')?.textContent ?? '')), ['2', '1', '1', '', '1']); assert.equal(await p.$eval('#chon-kho', (o) => new Set([...o.children].map((n) => n.offsetTop)).size), 1, 'có số đếm vẫn một hàng');
  const the = () => p.$$eval('#da-chon li:not(.goi):not(.goi-nhan)', (o) => o.map((l) => l.textContent.trim())); assert.equal((await the()).length, 5); assert.ok((await the()).includes('Hổ Vằn Lửa')); assert.equal(await p.$$eval('#da-chon li img', (o) => o.length), 4, 'có hình nhỏ');
  await p.evaluate(() => scrollTo(0, 0)); const day = await p.evaluate(() => ({ nut: Math.max(...[...document.querySelectorAll('#chon-kho .nut')].map((o) => o.getBoundingClientRect().bottom)), cao: Math.max(...[...document.querySelectorAll('#dien-vien img')].map((o) => o.getBoundingClientRect().height)) })); assert.ok(day.nut <= 650, `chọn nhiều món rồi hàng nút vẫn trong màn, đang ở ${day.nut}`); assert.ok(day.cao <= 150, 'nhân vật dáng người không được che khung hướng dẫn');
  await p.click('#da-chon [aria-label="Bỏ Hổ Vằn Lửa"]'); assert.ok(!(await the()).includes('Hổ Vằn Lửa')); assert.deepEqual((await S()).nv, s.nv.slice(1)); await p.click('#da-chon [aria-label="Bỏ Nhảy lên"]'); assert.deepEqual((await S()).tn, []);
  await p.fill('#loi-ke', 'Đi dạo'); const [q] = await Promise.all([p.waitForRequest((r) => r.url().endsWith('/api/viec') && r.method() === 'POST'), p.click('#lam')]), d = q.postDataJSON(); assert.deepEqual([d.nhan_vat, d.boi_canh, d.am_thanh.chon, d.tai_nguyen], [s.nv.slice(1).map((ten) => ({ ten })), 'pho', s.am, []]); assert.deepEqual(p.loi, []);
});

test('gợi ý món trong kho khớp lời kể; chữ gần giống thì không nhận nhầm', bo, async () => {
  const u = await moApp(CONG + 15), p = await trang(u), tim = (k) => p.evaluate(async (x) => (await import('/js/lam_phim.js')).timGoi(x).map((g) => g.x.ma), k);
  const a = await tim('Hổ rủ gấu lên xe buýt đi qua rừng'); assert.deepEqual([a[0], a[2], a[3]], ['ho', 'bac_buyt', 'rung']); assert.deepEqual(await tim('Họ đứng bên hồ, cầm cúp'), []); assert.deepEqual(await tim('Hổ Vằn Lửa ngủ'), ['ho'], 'đã gọi đúng tên thì không mời con hổ khác');
  await p.fill('#loi-ke', 'Hổ đi chơi'); await p.click('#da-chon .goi button >> nth=0'); assert.equal(await p.$eval('#da-chon li:first-child span', (o) => o.textContent), 'Hổ Vằn Lửa'); assert.deepEqual(p.loi, []);
});
