// Trang Làm phim, hàng nút Chọn từ kho: thấy ngay không cần cuộn, chọn rồi hiện thẻ nhỏ có nút bỏ, gửi đúng món đã chọn, gợi ý món khớp lời kể, chọn được nhạc khi kho còn trống.
import test, { after, before } from 'node:test';
import assert from 'node:assert/strict';
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const GOC = mkdtempSync(path.join(tmpdir(), 'ntv chọn kho ')); Object.assign(process.env, { NTV_DU_AN: path.join(GOC, 'd'), NTV_TU_TAO: path.join(GOC, 't'), NTV_KHO_AM: path.join(GOC, 'a'), NTV_KHO_TN: path.join(GOC, 'k'), NTV_COVER: path.join(GOC, 'c'), NTV_MOI_TRUONG: path.join(GOC, 'm') });
let pw; try { pw = createRequire(import.meta.url)('playwright'); } catch { /* không có */ }
const { taoServer, moCong } = await import('../server.mjs'), { KhoAm } = await import('../am_thanh.mjs'), bo = pw ? {} : { skip: 'không có playwright' };
/** Một giây im lặng, WAV 16-bit một kênh. */
const wav = () => { const n = 22050, b = Buffer.alloc(44 + n * 2); b.write('RIFF'); b.writeUInt32LE(36 + n * 2, 4); b.write('WAVEfmt ', 8); b.writeUInt32LE(16, 16); b.writeUInt16LE(1, 20); b.writeUInt16LE(1, 22); b.writeUInt32LE(22050, 24); b.writeUInt32LE(44100, 28); b.writeUInt16LE(2, 32); b.writeUInt16LE(16, 34); b.write('data', 36); b.writeUInt32LE(n * 2, 40); return b; };
const mo = []; let td, san = true, cham = 0;
async function moApp(cong) { const srv = taoServer({ xemMoiTruong: async () => (san ? { muc: [], san: true } : { san: false, muc: ['claude', 'dang_nhap', 'bo'].map((ma) => ({ ma, ok: false, san: false })) }), am: new KhoAm({ taoAm: async (_, ra) => { if (cham) await new Promise((r) => setTimeout(r, Math.abs(cham))); if (cham < 0) throw new Error('máy bận'); mkdirSync(path.dirname(ra), { recursive: true }); writeFileSync(ra, wav()); } }) }); mo.push(srv); return `http://127.0.0.1:${(await moCong(srv, cong)).cong}`; }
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
  await p.click('[data-chon=dv]'); await p.click('#to summary:has-text("Đồ vật biết nói")'); await p.click('#to input[name=dv] >> nth=0'); assert.match(await p.textContent('#to summary:has-text("Đồ vật biết nói")'), /đã chọn 1/); await xong('dv');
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

test('chọn nhạc có sẵn rồi bấm Làm phim ngay: chờ nhạc vào phim mới gửi; không tạo được nhạc thì nói ra, không gửi thiếu', bo, async () => {
  const u = await moApp(CONG + 12), p = await trang(u), chonRoiGui = async (k) => { await p.fill('#loi-ke', 'Cả nhà nhảy múa'); await p.click('[data-chon=am]'); await p.click(`#to input[name=am-san] >> nth=${k}`); await p.click('#to .to-chan .nut'); await p.click('#lam'); };
  const goi = []; p.on('request', (r) => { if (r.url().endsWith('/api/viec') && r.method() === 'POST') goi.push(r.postDataJSON()); });
  try {
    cham = 1500; await chonRoiGui(0); assert.match(await p.textContent('#lam'), /Đang đưa nhạc vào phim/); assert.equal(goi.length, 0); await p.waitForFunction(() => location.hash.startsWith('#dang-ve')); assert.equal(goi.length, 1); assert.equal(goi[0].am_thanh.chon.length, 1, 'phim có đúng bản nhạc vừa chọn');
    await p.evaluate(() => { location.hash = '#lam-phim'; }); await p.waitForSelector('#loi-ke'); await p.waitForTimeout(300); assert.equal(await p.evaluate(async () => (await import('/js/lam_phim.js')).S.am.length), 0, 'nhạc của phim trước không lẫn sang phim sau');
    cham = -1500; await chonRoiGui(1); await p.waitForSelector('#loi-loi:not([hidden])'); assert.match(await p.textContent('#loi-loi'), /Chưa đưa được .* vào phim/); assert.equal(goi.length, 1); assert.equal(await p.isEnabled('#lam'), true);
    await p.click('#lam'); await p.waitForFunction(() => location.hash.startsWith('#dang-ve')); assert.deepEqual([goi.length, goi[1].am_thanh.chon], [2, []]); assert.deepEqual(p.loi, []);
  } finally { cham = 0; }
});

test('gợi ý món trong kho khớp lời kể; chữ gần giống thì không nhận nhầm', bo, async () => {
  const u = await moApp(CONG + 15), p = await trang(u), tim = (k) => p.evaluate(async (x) => (await import('/js/lam_phim.js')).timGoi(x).map((g) => g.x.ma), k);
  const a = await tim('Hổ rủ gấu lên xe buýt đi qua rừng'); assert.deepEqual([a[0], a[2], a[3]], ['ho', 'bac_buyt', 'rung']); assert.deepEqual(await tim('Họ đứng bên hồ, cầm cúp'), []); assert.deepEqual(await tim('Hổ Vằn Lửa ngủ'), ['ho'], 'đã gọi đúng tên thì không mời con hổ khác');
  await p.fill('#loi-ke', 'Hổ đi chơi'); await p.click('#da-chon .goi button >> nth=0'); assert.equal(await p.$eval('#da-chon li:first-child span', (o) => o.textContent), 'Hổ Vằn Lửa'); assert.deepEqual(p.loi, []);
});

const baMon = (p) => p.evaluate(async () => { const { S: s } = await import('/js/lam_phim.js'); return [s.nv.map((n) => n.ten), s.bc, s.am, s.tn]; }), the = (p) => p.$$eval('#da-chon li:not(.goi):not(.goi-nhan)', (o) => o.map((l) => l.querySelector('span:not(.dt-hinh)').textContent));
const layMau = (p) => p.evaluate(() => [...document.querySelectorAll('.mau')].find((b) => b.textContent.includes('Rượt đuổi trên phố')).click());

test('cảnh mẫu chọn sẵn ai thì hiện rõ thành thẻ có ghi cảnh mẫu, bỏ được', bo, async () => {
  const p = await trang(await moApp(CONG + 20)); await layMau(p); assert.deepEqual(await the(p), ['Hổ Vằn Lửa', 'Bến Út', await p.evaluate(async () => (await import('/js/trang_thai.js')).layBC('pho').ten)]); assert.equal(await p.$$eval('#da-chon .tu-mau', (o) => o.length), 3);
  await p.click('#da-chon [aria-label="Bỏ Bến Út"]'); assert.deepEqual((await baMon(p))[0], ['ho']); assert.deepEqual(p.loi, []);
});

test('lấy cảnh mẫu rồi kể chuyện khác: món của cảnh mẫu được bỏ, món tự chọn ở lại, có báo và lấy lại được; sửa vài chữ thì giữ nguyên', bo, async () => {
  const p = await trang(await moApp(CONG + 25)); await layMau(p); const ke = await p.inputValue('#loi-ke');
  await p.fill('#loi-ke', ke.replace('ổ bánh mì', 'cây kem')); await p.waitForTimeout(1600); assert.deepEqual((await baMon(p)).slice(0, 2), [['ho', 'ben_ut'], ['pho']]);
  await p.click('[data-chon=nv]'); await p.click('#to .chon:has(input[value=mau_gau_nau])'); await p.click('#to .to-chan .nut');
  await p.fill('#loi-ke', 'Gấu nâu lái xe đua ra bãi cát xem mặt trời lặn'); await p.waitForFunction(() => /Bạn kể chuyện khác/.test(document.querySelector('#bao').textContent)); assert.match(await p.textContent('#bao'), /đã bỏ Hổ Vằn Lửa, Bến Út, .+ của cảnh mẫu và đặt lại phim dài 15 giây/);
  assert.deepEqual((await baMon(p)).slice(0, 2), [['mau_gau_nau'], []]); await p.click('#bao button:has-text("Giữ lại")'); assert.deepEqual((await baMon(p)).slice(0, 2), [['ho', 'ben_ut', 'mau_gau_nau'], ['pho']]);
  // gõ xong bấm Làm phim ngay: không kịp chờ vẫn phải bỏ
  await p.evaluate(async () => { const { dienForm } = await import('/js/lam_phim.js'); dienForm({ ke: '' }, { hoiTruoc: false }); }); await layMau(p);
  const [q] = await Promise.all([p.waitForRequest((r) => r.url().endsWith('/api/viec') && r.method() === 'POST'), p.evaluate(() => { const o = document.querySelector('#loi-ke'); o.value = 'Hổ rủ mèo đi câu cá bên suối'; o.dispatchEvent(new Event('input')); document.querySelector('#lam').click(); })]), d = q.postDataJSON();
  assert.deepEqual([d.nhan_vat, d.boi_canh], [[{ ten: 'ho' }], 'tu_chon'], 'hổ có trong lời kể mới nên ở lại'); assert.deepEqual(p.loi, []);
});

test('kể chuyện khác rồi bấm Làm phim bằng chuột thật: cú bấm đầu đã gửi, câu báo không đè lên nút, ở bốn cỡ màn, kể cả nhấn chậm', bo, async () => {
  const u = await moApp(CONG + 35), truot = []; let gui = 0;
  for (const [w, h] of [[1366, 650], [1920, 950], [936, 1068], [390, 800]]) for (const [ngung, giu] of [[0, 90], [1100, 90], [2000, 90], [0, 400]]) { // giu: nhấn bao lâu mới nhả, có người nhấn chậm
    const p = await trang(u, w, h); await layMau(p); await p.route('**/api/viec', (r) => (r.request().method() === 'POST' ? (gui++, r.fulfill({ status: 400, contentType: 'application/json', body: '{"loi":"thử"}' })) : r.continue()));
    await p.click('#loi-ke'); await p.keyboard.press('ControlOrMeta+A'); await p.keyboard.type('Gấu nâu lái xe đua ra bãi cát xem mặt trời lặn cùng bạn thỏ', { delay: 12 }); await p.waitForTimeout(ngung);
    await p.locator('#lam').scrollIntoViewIfNeeded(); const o = await p.locator('#lam').boundingBox(), x = o.x + o.width / 2, y = o.y + o.height / 2; gui = 0; const de = await p.evaluate(([a, b]) => !document.elementFromPoint(a, b)?.closest('#lam'), [x, y]);
    await p.mouse.move(x, y); await p.mouse.down(); await p.waitForTimeout(giu); await p.mouse.up(); await p.waitForTimeout(700); if (de || gui !== 1) truot.push(`${w}x${h} ngừng ${ngung} ms, nhấn ${giu} ms: ${de ? 'nút bị đè' : ''} gửi ${gui}`); assert.deepEqual(p.loi, []); await p.close();
  }
  assert.deepEqual(truot, []);
});

test('màn 1366x650: đã chọn món và có gợi ý thì nút Làm phim vẫn nằm trong màn, không đè lên gì', bo, async () => {
  for (const s of [true, false]) {
    san = s; const p = await trang(await moApp(CONG + (s ? 40 : 45))); if (!s) await p.waitForSelector('.chao'); await layMau(p); await p.fill('#loi-ke', 'Hổ Vằn Lửa đuổi theo Bến Út qua ba con phố chỉ để xin một ổ bánh mì, gấu đi xe buýt tới chia đôi ổ bánh cho cả hai bạn cùng ăn.');
    for (const chao of [false, true]) {
      if (chao) await p.evaluate(() => { if (!document.querySelector('.chao')) { const o = document.createElement('div'); o.className = 'chao vat'; document.querySelector('#man-ds').append(o); } });
      await p.waitForSelector('#da-chon .goi'); await p.evaluate(() => scrollTo(0, 0)); await p.waitForTimeout(700); const k = await p.evaluate(() => { const o = (e) => e.getBoundingClientRect(), l = o(document.querySelector('#lam')), n = [...document.querySelectorAll('#chon-kho .nut')].map((e) => o(e).bottom), c = document.querySelector('.chao')?.lastElementChild; return { lam: l.bottom, tren: l.top, nut: Math.max(...n), chao: c ? o(c).bottom : 0, ke: o(document.querySelector('#ke')).top }; });
      assert.ok(k.lam <= 650, `nút Làm phim ở ${k.lam}`); assert.ok(k.nut <= k.tren); assert.ok(k.chao <= k.ke, `ô kể đè lên khung hướng dẫn: ${k.chao} và ${k.ke}`);
    }
    assert.deepEqual(p.loi, []); await p.context().close();
  }
  san = true;
});

test('gửi phim xong thì phim sau không giữ ngầm nhân vật, bối cảnh, âm, đồ vật; mở lại app cũng không', bo, async () => {
  const u = await moApp(CONG + 30), p = await trang(u); await layMau(p); await p.click('[data-chon=dt]'); await p.click('#to .chon:has(input[value=ds_nhay_len])'); await p.click('#to .to-chan .nut');
  await Promise.all([p.waitForResponse((r) => r.url().endsWith('/api/viec') && r.request().method() === 'POST'), p.click('#lam')]); await p.waitForFunction(() => location.hash.startsWith('#dang-ve')); await p.waitForTimeout(700);
  assert.deepEqual(await baMon(p), [[], [], [], []]); await p.goto(`${u}/?lai=1`); await p.waitForSelector('#chon-kho .nut'); assert.deepEqual(await baMon(p), [[], [], [], []]); assert.equal(await p.inputValue('#loi-ke'), '');
});

test('bản nháp của bản app cũ lấy từ cảnh mẫu rồi kể chuyện khác: nhận ra và bỏ khi sửa lời kể', bo, async () => {
  const u = await moApp(CONG + 35), p = await trang(u); await p.evaluate(() => { localStorage.setItem('ntv-nhap', JSON.stringify({ ke: 'Gấu lái xe ra biển', nv: [{ ten: 'ho', cuoi: null }, { ten: 'ben_ut', cuoi: null }], bc: ['pho'], dai: 12 })); });
  await p.goto(`${u}/?lai=1`); await p.waitForSelector('#da-chon .tu-mau'); assert.equal((await the(p)).length, 3, 'thấy rõ ba món đang chọn'); await p.fill('#loi-ke', 'Gấu lái xe ra biển chơi'); await p.waitForFunction(() => /Bạn kể chuyện khác/.test(document.querySelector('#bao').textContent)); assert.deepEqual((await baMon(p)).slice(0, 2), [[], []]);
});

test('độ dài do cảnh mẫu đặt: kể chuyện khác hay gửi phim xong thì về số cũ; người dùng đã tự đổi thì giữ', bo, async () => {
  const p = await trang(await moApp(CONG + 50)), dai = () => p.evaluate(async () => (await import('/js/lam_phim.js')).S.dai), dat = (n) => p.evaluate(async (x) => { const m = await import('/js/lam_phim.js'); m.S.dai = x; m.luu(); }, n), ke = async (t) => { await p.fill('#loi-ke', t); await p.waitForTimeout(1500); };
  await dat(40); await layMau(p); assert.equal(await dai(), 12); await p.click('#da-chon [aria-label="Bỏ Hổ Vằn Lửa"]'); await p.click('#da-chon [aria-label="Bỏ Bến Út"]'); await p.click('#da-chon .tron'); await ke('Cô giáo dắt cả lớp đi thăm vườn'); assert.equal(await dai(), 40, 'đã tự bỏ hết món vẫn trả độ dài'); assert.match(await p.textContent('#bao'), /đặt lại phim dài 40 giây/);
  await layMau(p); await dat(60); await ke('Mèo con học bơi cùng vịt con'); assert.equal(await dai(), 60, 'người dùng tự đổi thì giữ');
  await layMau(p); await p.click('.mau >> nth=2'); assert.equal(await dai(), 15); await Promise.all([p.waitForResponse((r) => r.url().endsWith('/api/viec') && r.request().method() === 'POST'), p.click('#lam')]); await p.waitForFunction(() => location.hash.startsWith('#dang-ve')); await p.waitForTimeout(600); assert.equal(await dai(), 60, 'lấy hai mẫu liền vẫn nhớ số của người dùng'); assert.deepEqual(p.loi, []);
});

test('tìm robot thì chỉ ra robot, không kéo theo quái vật cùng ngăn; tìm theo tên ngăn vẫn được', bo, async () => {
  const p = await trang(await moApp(CONG + 55)); await p.click('[data-chon=nv]'); const tim = async (q) => { await p.fill('#to input[name=tim]', q); return p.$$eval('#to .chon:not([hidden])', (o) => o.map((x) => [x.querySelector('b').textContent, x.dataset.tim])); };
  const r = await tim('robot'); assert.ok(r.length >= 5); for (const [ten, t] of r) assert.match(`${ten} ${t}`, /robot/i, ten); assert.ok(!r.some(([t]) => t === 'Bông Xù')); assert.ok((await tim('quái vật')).some(([t]) => t === 'Bông Xù')); assert.ok((await tim('khách vũ trụ')).length >= 5); assert.equal((await tim('zzzz')).length, 0); assert.ok((await tim('')).length > 200);
  const k = await p.evaluate(async () => { const t = await import('/js/trang_thai.js'), d = t.monNgan('nhan_vat'), f = (q) => t.timMon(d, q).map((x) => x.ten); return [f('robot').includes('Bông Xù'), f('robot').length, f('khách vũ trụ').length, t.timMon(t.monNgan('dong_tac'), 'dau hong').length]; }); assert.equal(k[0], false); assert.ok(k[1] >= 5 && k[2] >= 5 && k[3] >= 1, k.join()); assert.deepEqual(p.loi, []);
});

test('đồ vật có sẵn: lời kể nhắc thì mời thêm, một ô tìm cho cả ngăn, quá tám món thì báo', bo, async () => {
  const p = await trang(await moApp(CONG + 60)), tim = (k) => p.evaluate(async (x) => (await import('/js/lam_phim.js')).timGoi(x).map((g) => g.x.ma), k), co = ['dv_banhkm', 'dv_ngtuyt', 'dv_biendg'];
  assert.deepEqual((await tim('Bé đắp người tuyết cạnh biển dừng lại')).filter((m) => co.includes(m)).sort(), ['dv_biendg', 'dv_ngtuyt']); assert.ok(!(await tim('Bé đắp người tuyết cạnh biển dừng lại')).some((m) => !m.startsWith('dv_') && /tuyet|bien/.test(m)), 'không mời nơi có tuyết, có biển');
  await p.fill('#loi-ke', 'Hổ mang bánh kem tới'); await p.click('#da-chon .goi button:has-text("Bánh sinh nhật")'); assert.deepEqual((await baMon(p))[3], ['dv_banhkm']); assert.deepEqual(await the(p), ['Bánh sinh nhật']);
  await p.click('[data-chon=dv]'); assert.equal(await p.locator('#to input[type=search]').count(), 1); await p.fill('#to input[type=search]', 'cà phê'); await p.waitForSelector('#to .chon:visible:has-text("Ông Cà Phê Sáng")'); await p.fill('#to input[type=search]', 'rương'); await p.click('#to .chon:visible'); await p.click('#to .to-chan .nut'); assert.deepEqual((await baMon(p))[3], ['dv_banhkm', 'dv_ruongk']); assert.equal(await p.textContent('[data-chon=dv] .dem'), '2');
  assert.deepEqual(await p.evaluate(async () => { const { duaVao, S } = await import('/js/lam_phim.js'), { monNgan } = await import('/js/trang_thai.js'); const r = monNgan('do_vat').slice(0, 12).map((x) => duaVao(x)); return [S.tn.length, r.includes(false)]; }), [8, true]); assert.deepEqual(p.loi, []);
});

test('ô tìm: khớp từ đầu tiếng, gõ có dấu thì so có dấu; gõ không dấu hay gõ dở vẫn ra; mọi ô tìm cùng một cách', bo, async () => {
  const p = await trang(await moApp(CONG + 65)); await p.click('[data-chon=dv]'); const tim = async (q) => { await p.fill('#to [name=tim-do]', q); return p.$$eval('#to .chon:not([hidden]) b', (o) => o.map((x) => x.textContent)); };
  const a = await tim('ấm trà'); assert.ok(a.includes('Ấm trà')); for (const x of ['Lều cắm trại', 'Cọc tiêu giao thông', 'Cây nấm đỏ']) assert.ok(!a.includes(x), `“ấm trà” không được ra ${x}`); assert.ok(!(await tim('lều')).includes('Chuối Lêu Nghêu')); assert.ok((await tim('leu')).includes('Lều cắm trại')); assert.ok((await tim('bánh si')).includes('Bánh sinh nhật')); assert.ok((await tim('BÁNH')).includes('Bánh sinh nhật')); assert.ok((await tim('(')).length > 50, 'chỉ gõ dấu câu thì coi như chưa gõ');
  const k = await p.evaluate(async () => { const t = await import('/js/trang_thai.js'), f = (q) => t.timMon(t.monNgan('do_vat'), q).map((x) => x.ten); return [f('ấm trà'), f('am tra'), f('lều')]; }); assert.ok(k[0].includes('Ấm trà') && !k[0].includes('Lều cắm trại') && k[1].includes('Ấm trà') && !k[1].includes('Lều cắm trại') && k[2].includes('Lều cắm trại')); assert.deepEqual(p.loi, []);
});

test('dán 40 câu thoại vào phim 15 giây: câu chưa vào nằm lại ở ô dán, đặt phim dài hơn thì thêm nốt được, không mất câu nào', bo, async () => {
  const p = await trang(await moApp(CONG + 70)), thoai = () => p.evaluate(async () => (await import('/js/lam_phim.js')).S.thoai.map((c) => c.loi)), bai = Array.from({ length: 40 }, (_, i) => `Câu số ${i + 1}`);
  await p.click('[data-chon=am]'); await p.click('#dan-nhieu summary'); await p.fill('#dan-cau', bai.join('\n\n')); await p.click('#dan-nhieu .nut'); const a = await thoai(), con = (await p.inputValue('#dan-cau')).split('\n'); assert.ok(a.length > 0 && a.length < 40); assert.deepEqual([...a, ...con], bai); assert.match(await p.textContent('#bao'), new RegExp(`Còn ${con.length} câu nằm lại`)); assert.ok(await p.$eval('#dan-nhieu', (o) => o.open));
  await p.click('#dan-nhieu .nut'); assert.deepEqual([...await thoai(), ...(await p.inputValue('#dan-cau')).split('\n')], bai, 'bấm lại lúc đã đầy cũng không mất'); await p.evaluate(async () => { (await import('/js/lam_phim.js')).S.dai = 120; }); await p.click('#dan-nhieu .nut'); assert.deepEqual(await thoai(), bai); assert.equal(await p.inputValue('#dan-cau'), ''); assert.deepEqual(p.loi, []);
});

test('ngăn Nhân vật: chọn liền mấy người, thẻ vừa bấm vẫn nằm nguyên dưới con trỏ', bo, async () => {
  const p = await trang(await moApp(CONG + 75)); await p.click('[data-chon=nv]'); await p.evaluate(() => { document.querySelector('#to .to-than').scrollTop = 900; }); await p.waitForTimeout(600);
  for (let i = 0; i < 4; i++) { const o = await p.evaluate((k) => { const t = document.querySelector('#to .to-than').getBoundingClientRect(), d = [...document.querySelectorAll('#to .chon')].filter((c) => { const r = c.getBoundingClientRect(); return r.top > t.top + 60 && r.bottom < t.bottom - 20 && !c.querySelector('input').checked; })[k % 3], r = d.getBoundingClientRect(); return { ma: d.querySelector('input').value, x: r.left + r.width / 2, y: r.top + r.height / 2 }; }, i); await p.mouse.click(o.x, o.y); await p.waitForTimeout(120); assert.equal(await p.evaluate(([x, y]) => document.elementFromPoint(x, y)?.closest('.chon')?.querySelector('input').value, [o.x, o.y]), o.ma, `lần ${i + 1}`); }
  assert.equal((await baMon(p))[0].length, 4); assert.deepEqual(p.loi, []);
});

test('khung hướng dẫn: nhân vật trang trí không đè chữ, Tab không đi vào cảnh mẫu bị che; thanh kéo nào cũng có tên', bo, async () => {
  san = false; const u = await moApp(CONG + 80);
  for (const [w, h] of [[1366, 650], [1920, 950], [936, 1068]]) {
    const p = await trang(u, w, h); await p.waitForSelector('.chao'); await p.evaluate(async () => { const m = await import('/js/lam_phim.js'), { monNgan } = await import('/js/trang_thai.js'); for (const ma of ['bac_buyt', 'ban_bin', 'dv_ca_phe']) m.duaVao(monNgan('nhan_vat').find((x) => x.ma === ma)); m.capNhat('kho'); }); await p.waitForTimeout(700);
    const k = await p.evaluate(() => { const c = [...document.querySelectorAll('.chao h2,.chao li,.chao .nut,.chao a')].map((e) => { const g = document.createRange(); g.selectNodeContents(e); return g.getBoundingClientRect(); }), n = [...document.querySelectorAll('#dien-vien img')].filter((e) => e.offsetParent !== null).map((e) => e.getBoundingClientRect()); return { de: n.some((a) => c.some((b) => a.left < b.right && a.right > b.left && a.top < b.bottom && a.bottom > b.top)), tab: [...document.querySelectorAll('#man-ds .man')].find((e) => e.dataset.x === '0').tabIndex }; });
    assert.equal(k.de, false, `${w}x${h}: nhân vật đè lên chữ`); assert.equal(k.tab, -1); await p.context().close();
  }
  san = true; const { readFileSync, readdirSync } = await import('node:fs'), W = path.join(path.dirname(fileURLToPath(import.meta.url)), '..', 'web', 'js'); for (const f of readdirSync(W)) for (const m of readFileSync(path.join(W, f), 'utf8').matchAll(/type: 'range'(.{0,260})/g)) assert.match(m[1], /'aria-label'/, `${f}: thanh kéo chưa có tên`);
});

test('câu báo không đè lên nút ở đáy màn; sang trang khác thì câu đã đọc được cất, câu có Hoàn tác và câu vừa hiện thì còn', bo, async () => {
  const u = await moApp(CONG + 90), p = await td.newPage({ viewport: { width: 936, height: 700 } }); await p.goto(new URL('/#thu-vien', u).href); await p.waitForSelector('#noi-dung h1');
  const bao = (chu, o = {}) => p.evaluate(async ([c, x]) => { const m = await import('/js/chung.js'); m.bao(c, x.nut ? { nut: x.nut, lam() {} } : {}); }, [chu, o]), cho = (t) => p.waitForTimeout(t), sang = (t) => p.evaluate((h) => { location.hash = h; }, t);
  const nam = () => p.evaluate(() => { const b = document.querySelector('#bao'), o = b.getBoundingClientRect(); return b.hidden ? 'ẩn' : o.top > innerHeight / 2 ? 'đáy' : 'trên'; });
  await bao('Đã lưu'); await cho(500); assert.equal(await nam(), 'đáy', 'đáy trống thì vẫn ở đáy');
  await cho(700); await sang('#cai-dat'); await cho(300); assert.equal(await nam(), 'ẩn', 'câu đã đọc không theo sang trang khác');
  await bao('Đã xóa', { nut: 'Hoàn tác' }); await cho(1200); await sang('#thu-vien'); await cho(300); assert.notEqual(await nam(), 'ẩn', 'câu có Hoàn tác phải còn để bấm');
  await bao('Vừa xong'); await sang('#cai-dat'); await cho(300); assert.notEqual(await nam(), 'ẩn', 'câu vừa hiện cùng lúc chuyển trang phải còn');
  await sang('#thu-vien'); await cho(300); await p.evaluate(() => { const n = document.createElement('button'); n.textContent = 'Xem kịch bản'; n.style.cssText = 'position:fixed;left:50%;bottom:72px;height:44px;transform:translateX(-50%)'; document.querySelector('#noi-dung').append(n); });
  await bao('Đã chép lời kể'); await cho(500); assert.ok(await p.evaluate(() => { const a = document.querySelector('#bao').getBoundingClientRect(), n = [...document.querySelectorAll('#noi-dung button')].at(-1).getBoundingClientRect(); return !document.querySelector('#bao').hidden && a.top > 60 && a.bottom <= n.top; }), 'đáy có nút thì nhích lên trên nút'); await p.click('text=Xem kịch bản', { timeout: 2000 });
});

test('app tự bỏ món của cảnh mẫu thì nút Làm phim không dời chỗ; câu báo trong hộp kho không che nút Xong, bấm chuột thật được', bo, async () => {
  const u = await moApp(CONG + 95), doi = [];
  for (const [w, h] of [[1366, 650], [1920, 950], [1100, 800], [936, 1068], [390, 800]]) for (const ke of ['Gấu nâu lái xe đua ra bãi cát xem mặt trời lặn', 'Chiều nay trời mưa to lắm mọi người ơi']) {
    const p = await trang(u, w, h), cho = () => p.evaluate(() => Math.round(document.querySelector('#lam').getBoundingClientRect().top + scrollY)); await layMau(p); await p.click('#loi-ke'); await p.keyboard.press('ControlOrMeta+A'); await p.keyboard.type(ke, { delay: 5 });
    await p.waitForTimeout(600); const a = await cho(); await p.waitForFunction(() => /Bạn kể chuyện khác/.test(document.querySelector('#bao').textContent)); await p.waitForTimeout(150); const b = await cho(); if (a !== b) doi.push(`${w}x${h} “${ke}”: ${a} thành ${b}`); await p.context().close();
  }
  assert.deepEqual(doi, []);
  for (const [w, h] of [[936, 1068], [1100, 800], [1366, 650], [390, 800]]) for (const ngan of ['nv', 'dv']) {
    const p = await trang(u, w, h); await p.click(`#chon-kho [data-chon=${ngan}]`); await p.waitForSelector('#to[open]'); await p.waitForTimeout(500);
    await p.evaluate(async () => { const m = await import('/js/chung.js'); m.bao('Bạn kể chuyện khác nên app đã bỏ Hổ Vằn Lửa, Bác Buýt, Phố xá đông vui của cảnh mẫu và đặt lại phim dài 15 giây.', { nut: 'Giữ lại', lam() {} }); }); await p.waitForFunction(() => !document.querySelector('#bao').hidden); await p.waitForTimeout(450);
    const o = await p.locator('#to .to-chan .nut').boundingBox(), de = await p.evaluate(([x, y, r, b]) => { const c = document.querySelector('#bao').getBoundingClientRect(); return !document.querySelector('#bao').hidden && !(c.bottom <= y || c.top >= b || c.right <= x || c.left >= r); }, [o.x, o.y, o.x + o.width, o.y + o.height]); assert.equal(de, false, `${w}x${h} ${ngan}: câu báo che nút Xong`);
    await p.mouse.click(o.x + o.width / 2, o.y + o.height / 2); await p.waitForFunction(() => !document.querySelector('#to').open, null, { timeout: 2000 }); await p.context().close();
  }
});
