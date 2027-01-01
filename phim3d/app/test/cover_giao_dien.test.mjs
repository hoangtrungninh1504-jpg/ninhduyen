// Bấm thử trang Cover video trong trình duyệt thật, máy chủ Cover là bản giả (cover_gia.mjs). Máy không có Playwright hoặc ffmpeg thì bỏ qua.
import test, { after, before } from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { createRequire } from 'node:module';
import { moGia } from './cover_gia.mjs';
import { khiConMo } from './ci/tuyen.mjs';

let pw; try { pw = createRequire(import.meta.url)('playwright'); } catch { /* không có */ }
const can = { ...(pw && !spawnSync('ffmpeg', ['-version']).error ? {} : { skip: 'cần Playwright và ffmpeg' }), concurrency: 3, timeout: 180000 }, MOT = { timeout: 60000 }; // mở hết các trang một lúc thì máy bận tới mức trang 8 giây chưa nạp xong: chạy ba bài một, mỗi bài vẫn có hạn 60 giây
let g, b, lau = 0; const loi = [];
before(async () => { if (can.skip) return; [g, b] = await Promise.all([moGia({ nhanh: 8 }), pw.chromium.launch()]); });
after(async () => { await b?.close(); await g?.dong(); });
const mo = async (u = '#cover', rong = 1366, cao = 768) => { const c = await b.newContext({ viewport: { width: rong, height: cao } }), p = await c.newPage(); p.setDefaultTimeout(8000); p.on('pageerror', (e) => loi.push(String(e))); const t0 = Date.now(); await p.goto(`${g.goc}/${u}`); lau = Math.max(lau, Date.now() - t0); return p; };
const nhan = (duoi, tu = 0) => g.nhan.slice(tu).filter(([x]) => x.endsWith(duoi)), cho = async (f, noi) => { for (let i = 0; i < 200; i++) { if (await f()) return; await new Promise((r) => setTimeout(r, 50)); } assert.fail(noi); };

test('cover', can, async (t) => {
  /** Giả như video dài 187 giây cho tới khi trang đổi đoạn. */
  const videoDai = (p) => p.route(/\/api\/cover\/mau\w+$/, khiConMo(async (r) => { const x = await (await r.fetch()).json(); if (x.trang_thai === 'xong' && x.doan?.den > 18.5) Object.assign(x, { doan: { tu: 0, den: 187 } }); await r.fulfill({ json: x }); }));
  g.them('maumoi1');
  await Promise.all([
    t.test('trọn luồng: nạp, trả lời, mổ, chọn, gán vai, viết, sửa, vẽ, so hai phim', MOT, async () => {
      const p = await mo(); await p.setInputFiles('#cv-tep', g.video); await p.waitForSelector('text=Video này của ai?'); const ma = p.url().split('/').at(-1); assert.match(ma, /^[a-z0-9]+$/); assert.equal(nhan(`${ma}/cua-toi`).length, 0, 'chưa trả lời thì chưa mổ');
      await p.click('text=Của tôi, hoặc tôi được phép dùng'); await p.waitForSelector('.cv-mo li.dang .thanh[aria-valuenow]'); assert.deepEqual(nhan(`${ma}/cua-toi`)[0][1], { cua_toi: true });
      await p.waitForSelector('.cv-tg'); assert.equal(await p.locator('.h-hinh button').count(), 8); assert.equal(await p.locator('.cv-loi textarea').count(), 6);
      await p.click('.h-hinh button:nth-child(4)'); await p.waitForSelector('.cv-cu h2:has-text("Cú 4")');
      await p.click('#cv-bat-dau'); await p.click('.cv-muc:has-text("Cách edit")'); assert.equal(await p.isChecked('.cv-muc:has-text("Toàn bộ") input'), false, 'bỏ một mục thì hết là toàn bộ');
      await p.click('.cv-muc:has-text("Viết thêm kịch bản")'); await p.click('.cv-thanh .chinh'); await p.waitForSelector('#bao.xau'); await p.fill('#cv-yeu-cau', 'Thêm đoạn chuột xin lỗi'); await p.click('.cv-thanh .chinh');
      await p.click('.cv-vai >> nth=0 >> button'); await p.waitForSelector('#to[open]'); await p.fill('#to input[type=search]', 'soi'); await p.click('#to .chon >> nth=0'); await p.waitForSelector('.cv-vai:has-text("Sói Khói"):has-text("Bạn chọn")');
      await p.click('text=Tùy chọn thêm'); await p.check('.ct:has-text("Dùng giọng nói") input'); await p.uncheck('.ct:has-text("Phụ đề") input'); await p.click('text=Nhờ Claude viết kịch bản'); await p.waitForSelector('text=Claude đang viết kịch bản'); assert.deepEqual(nhan(`${ma}/viet`)[0][1], { chon: ['noi_dung', 'kich_ban', 'viet_them'], yeu_cau: 'Thêm đoạn chuột xin lỗi', vai: { n1: 'soi', n2: 'te' }, noi: { b1: 'pho', b2: 'rung' }, them: 5, phu_de: false, ti_le: 'ngang', chat_luong: 'nhap', hieu_ung: 'vua', model: 'tu_dong', tieng_goc: true, nhac_goc: false });
      await p.waitForSelector('.cv-kb>li'); await p.fill('.cv-kb>li:nth-child(2) textarea', 'Sói gãi đầu'); await p.click('[aria-label="Xóa cú 8"]'); await p.click('[aria-label="Đưa cú 1 ra sau"]'); await p.click('text=Vẽ phim'); await p.waitForURL(/#dang-ve\//);
      const kb = nhan(`${ma}/kich-ban`).at(-1)[1]; assert.equal(kb.cu.length, 7); assert.equal(kb.cu[0].ta, 'Sói gãi đầu'); assert.equal(kb.cu[1].dai, 2.358, 'không làm tròn khi người dùng không đổi'); assert.deepEqual(kb.cu.map((c) => c.so), [1, 2, 3, 4, 5, 6, 7]);
      const n = g.nhan.findIndex(([x]) => x.endsWith(`${ma}/ve`)); assert.ok(n > g.nhan.findLastIndex(([x]) => x.endsWith(`${ma}/kich-ban`)), 'lưu xong mới vẽ');
      await p.goto(`${g.goc}/#cover/${ma}@so`); await p.waitForSelector('.cv-lech button'); await p.context().close();
    }),
    t.test('so hai phim: bấm chỗ lệch thì cả hai nhảy tới giây đó, chạy cùng nhịp', MOT, async () => {
      const p = await mo('#cover/mauxong1@so'); await p.waitForFunction(() => [...document.querySelectorAll('.cv-hai video')].filter((v) => v.readyState > 1).length === 2); const gio = () => p.$$eval('.cv-hai video', (v) => v.map((x) => x.currentTime));
      await p.click('.cv-lech li:nth-child(3) button'); await cho(async () => (await gio()).every((x) => Math.abs(x - 11.4) < .1), 'nhảy tới giây lệch'); await p.waitForSelector('.cv-lech li:nth-child(3).nay');
      await p.click('.cv-dk .nghe'); await cho(async () => (await gio())[0] > 12.4, 'đang chạy'); const [x, y] = await gio(); assert.ok(Math.abs(x - y) < .25, `lệch ${x - y}`); await p.click('.cv-dk .nghe'); assert.ok(await p.$$eval('.cv-hai video', (v) => v.every((o) => o.paused)));
      await p.check('[name=cv-tieng][value=goc]'); assert.deepEqual(await p.$$eval('.cv-hai video', (v) => v.map((o) => o.muted)), [false, true]); await p.context().close();
    }),
    t.test('người nói: đổi tên, thêm, gộp; danh sách chọn ở từng câu theo kịp', MOT, async () => {
      const p = await mo('#cover/mauxong1@goc'), o = '.cv-nguoi li'; await p.click('.cv-nguoi summary'); const n = await p.locator(o).count(); await p.fill(`${o}:nth-child(2) input`, 'Gấu Mập'); await p.keyboard.press('Tab'); await p.waitForSelector('.cv-loi li:nth-child(1) option:has-text("Gấu Mập")', { state: 'attached' });
      await p.waitForSelector('.cv-nguoi[open]'); if (n < 4) { await p.click('text=Thêm người nói'); await cho(async () => await p.locator(o).count() === n + 1, 'thêm người'); }
      const m = await p.locator(o).count(); await p.selectOption(`${o}:nth-child(${m}) select`, { index: 1 }); await p.click('#hop .chinh'); await cho(async () => await p.locator(o).count() === m - 1, 'gộp người'); assert.equal(nhan('mauxong1/nguoi').at(-1)[1].viec, 'gop'); if (process.env.NTV_CHUP) await p.screenshot({ path: process.env.NTV_CHUP, fullPage: true }); await p.context().close();
    }),
    t.test('công thức: lưu, dùng lại, xóa; xóa video; tệp lạ bị từ chối', MOT, async () => {
      const p = await mo(); await p.setInputFiles('#cv-tep', { name: 'a.txt', mimeType: 'text/plain', buffer: Buffer.from('x') }); await p.waitForSelector('.cv-nap-loi:has-text("không phải video")'); await p.setInputFiles('#cv-tep', { name: 'hong.mp4', mimeType: 'video/mp4', buffer: Buffer.from('x') }); await p.waitForSelector('.cv-nap-loi:has-text("không đọc được")');
      await p.click('[data-ma=maumo1] a'); await p.click('text=Lưu cách edit thành công thức'); await p.fill('#hop input', 'Nhịp nhanh'); await p.click('#hop .chinh'); await cho(() => nhan('cong-thuc/luu').length, 'lưu công thức'); await p.waitForSelector('#hop', { state: 'hidden' });
      await p.click('[aria-label="Về danh sách video"]'); const o = p.locator('.cv-ct li', { hasText: 'Nhịp nhanh' }); await o.locator('.nut').click(); await p.waitForSelector('text=Bạn muốn lấy gì'); assert.equal(await p.isChecked('.cv-muc:has-text("Cách edit") input'), true); await p.waitForSelector('text=Chuyện mới kể gì?');
      await p.click('[aria-label="Về danh sách video"]'); await o.locator('.tron').click(); await p.click('#hop .xau'); await o.waitFor({ state: 'detached' }); await p.click('[data-ma=mauloi1] .tron'); await p.click('#hop .xau'); await p.waitForSelector('[data-ma=mauloi1]', { state: 'detached' }); await p.context().close();
    }),
    t.test('đoạn cover: quá ngắn thì khóa nút, đổi thì gửi và phân tích lại; so hai phim cộng đầu đoạn', MOT, async () => {
      const p = await mo('#cover/maumo1@goc'), tu = '[aria-label="Đoạn cover bắt đầu lúc"]', den = '[aria-label="Đoạn cover hết lúc"]', nDoi = p.locator('.cv-doan .can-mang'); await p.fill(tu, '0:18'); await p.keyboard.press('Tab'); await p.waitForSelector('.cv-doan .xau'); assert.ok(await nDoi.isDisabled());
      await p.fill(tu, '0:04,2'); await p.fill(den, '0:12'); await p.keyboard.press('Tab'); await nDoi.click(); await cho(() => nhan('maumo1/doan').length, 'gửi đoạn'); assert.deepEqual(nhan('maumo1/doan')[0][1], { tu: 4.2, den: 12 }); await p.waitForFunction((s) => document.querySelector(s)?.value === '0:04,2', tu);
      const k = await mo('#kho'); await k.route('**/api/cover/mauxong1', khiConMo(async (r) => { const x = await (await r.fetch()).json(); await r.fulfill({ json: { ...x, doan: { tu: 5, den: 15 } } }); })); await k.goto(`${g.goc}/#cover/mauxong1@so`); await k.click('.cv-lech li:nth-child(2) button'); await cho(async () => { const [a, c] = await k.$$eval('.cv-hai video', (v) => v.map((x) => x.currentTime)); return Math.abs(a - 12.4) < .1 && Math.abs(c - 7.4) < .1; }, 'gốc ở giây 12,4, phim ở 7,4'); await p.context().close(); await k.context().close();
    }),
    t.test('so hai phim: bấm chỗ lệch khi video còn đang nạp thì nạp xong vẫn đứng ở giây đó', MOT, async () => {
      const p = await mo('#kho'); let tha; const giu = new Promise((r) => { tha = r; }); await p.route(/\/(video|phim)(\?|$)/, async (r) => { await giu; await r.continue(); });
      await p.route('**/api/cover/mauxong1', khiConMo(async (r) => { const x = await (await r.fetch()).json(); await r.fulfill({ json: { ...x, doan: { tu: 5, den: 15 } } }); })); await p.goto(`${g.goc}/#cover/mauxong1@so`); await p.click('.cv-lech li:nth-child(2) button'); tha();
      await p.waitForFunction(() => [...document.querySelectorAll('.cv-hai video')].every((v) => v.readyState > 1 && !v.seeking)); const [a, c] = await p.$$eval('.cv-hai video', (v) => v.map((x) => x.currentTime)); assert.ok(Math.abs(a - 12.4) < .1 && Math.abs(c - 7.4) < .1, `gốc ${a}, phim ${c}`); await p.context().close();
    }),
    t.test('phim chờ duyệt: dẫn sang bảng phân cảnh, vẫn thấy điểm tạm', MOT, async () => {
      const p = await mo('#kho'); await p.route('**/api/thu-vien', khiConMo(async (r) => { const x = await (await r.fetch()).json(); for (const v of x.viec) if (v.id.endsWith('cover1')) v.trang_thai = 'duyet'; await r.fulfill({ json: x }); })); await p.route('**/api/cover/mauxong1', khiConMo(async (r) => { const x = await (await r.fetch()).json(); x.cham.chua_do = true; await r.fulfill({ json: x }); }));
      await p.reload(); await p.goto(`${g.goc}/#cover/mauxong1@so`); await p.waitForSelector('a[href^="#phan-canh/"]:has-text("Xem phân cảnh")'); await p.waitForSelector('text=Mới chấm trên bảng phân cảnh'); assert.equal(await p.locator('.cv-lech button').count(), 0); await p.context().close();
    }),
    t.test('mổ xong: có câu chỉ đường, thanh nút luôn nằm trong màn ở mọi cỡ', MOT, async () => {
      for (const [w, h] of [[1366, 650], [936, 1068], [1920, 950], [390, 800]]) for (const dai of [false, true]) {
        const p = await mo('#kho', w, h); if (dai) await videoDai(p); await p.goto(`${g.goc}/#cover/maumoi1@goc`); await p.waitForSelector('#cv-bat-dau'); assert.match(await p.textContent('.cv-duong'), /^Mổ xong\. Bấm một lần, app tự viết kịch bản/); await p.waitForTimeout(200);
        const thay = () => p.evaluate(() => ['.cv-duong>p', '#cv-bat-dau', '#cv-luon'].map((s) => { const r = document.querySelector(s).getBoundingClientRect(), e = document.querySelector(s); return [s, r.top >= 0 && r.bottom <= innerHeight && r.width > 0 && e.contains(document.elementFromPoint((r.left + r.right) / 2, (r.top + r.bottom) / 2))]; }));
        for (const [s, c] of await thay()) assert.ok(c, `${w}x${h}${dai ? ', video dài' : ''}: không thấy ${s}`); assert.equal(await p.locator('#cv-thu').count(), dai ? 1 : 0);
        await p.evaluate(() => scrollTo(0, 900)); for (const [s, c] of (await thay()).slice(1)) assert.ok(c, `${w}x${h}: cuộn xuống thì mất ${s}`); assert.ok(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth)); await p.context().close();
      }
    }),
    t.test('Cover luôn ra phim: nút ở đầu trang, một lần bấm là tới phim; vai thiếu gợi ý thì app chọn giúp', MOT, async () => {
      const ma = g.them('mauluon1', (v) => { v.phan_tich.nguoi[1].goi_y = null; }), p = await mo(`#cover/${ma}@goc`, 1366, 650); await p.waitForSelector('#cv-ra-phim'); const r = await p.locator('#cv-ra-phim').boundingBox(); assert.ok(r.y + r.height < 400, `nút phải ở đầu trang, đang ở ${r.y}`);
      await p.evaluate(() => { window.daBao = false; new MutationObserver(() => { if (document.body.textContent.includes('viết xong app sẽ vẽ phim luôn')) window.daBao = true; }).observe(document.body, { childList: true, subtree: true, characterData: true }); }); await p.click('#cv-ra-phim'); await p.waitForFunction(() => window.daBao); await cho(() => nhan(`${ma}/viet`).length, 'gửi viết'); const d = nhan(`${ma}/viet`); assert.equal(d.length, 1); assert.equal(d[0][1].ve_luon, true); assert.ok(d[0][1].vai.n2 && d[0][1].vai.n2 !== d[0][1].vai.n1, 'vai thiếu được chọn giúp, không trùng người');
      await p.waitForFunction(() => location.hash.endsWith('@so'), null, { timeout: 20000 }); await p.waitForSelector('.cv-cham', { timeout: 30000 }); assert.equal(nhan(`${ma}/ve`).length, 0, 'không phải bấm Vẽ'); await p.context().close();
    }),
    t.test('câu báo không đè lên thanh nút của Cover ở màn thấp, màn hẹp', MOT, async () => {
      for (const [w, h] of [[1366, 650], [1000, 590], [960, 500], [800, 600], [700, 500]]) for (const buoc of ['goc', 'chon', 'vai']) {
        const p = await mo(`#cover/maumoi1@${buoc}`, w, h); await p.waitForSelector('.cv-thanh .nut.chinh'); await p.evaluate(async () => { const m = await import('/js/chung.js'); m.bao('Còn 2 chỗ Claude chưa gợi ý được. Chọn giúp rồi bấm Nhờ Claude viết kịch bản.', { xau: true }); });
        for (const y of [0, 99999]) { await p.evaluate((k) => scrollTo(0, k), y); await p.waitForTimeout(350); const che = await p.evaluate(() => { const b = document.querySelector('#bao').getBoundingClientRect(); return [...document.querySelectorAll('.cv-thanh .nut,.cv-di .nut')].filter((e) => { const r = e.getBoundingClientRect(); return e.closest('.cv-thanh') && r.left < b.right && r.right > b.left && r.top < b.bottom && r.bottom > b.top; }).map((e) => e.textContent); }); assert.deepEqual(che, [], `${buoc} ${w}x${h} cuộn ${y}`); }
        await p.context().close();
      }
    }),
    t.test('làm luôn theo gợi ý: cover toàn bộ, đúng vai gợi ý, dừng ở kịch bản chờ duyệt', MOT, async () => {
      const ma = g.them('maunhanh1'), p = await mo(`#cover/${ma}@goc`); await p.click('#cv-luon'); await p.waitForSelector('.cv-kb>li'); const d = nhan(`${ma}/viet`); assert.equal(d.length, 1); assert.deepEqual([d[0][1].chon, d[0][1].vai, d[0][1].noi], [['noi_dung', 'kich_ban', 'cach_edit', 'toan_bo'], { n1: 'ho', n2: 'te' }, { b1: 'pho', b2: 'rung' }]); assert.equal(nhan(`${ma}/ve`).length, 0, 'chưa vẽ khi người dùng chưa duyệt');
      const k = g.them('mauthieu1', (v) => { v.phan_tich.nguoi[1].goi_y = null; }); await p.goto(`${g.goc}/#cover/${k}@goc`); await p.click('#cv-luon'); await p.waitForSelector('.cv-vai'); await p.waitForSelector('#bao:has-text("Còn 1 chỗ")'); assert.equal(nhan(`${k}/viet`).length, 0); await p.context().close();
    }),
    t.test('động tác bắt được: cất vào Kho, cất lại thì báo đã có', MOT, async () => {
      const DT = [{ tep: '1.dongtac.json', tu: 1, den: 4.2, tin: .9, vai: 'n1' }], ma = g.them('maucat1', (v) => { v.dong_tac = DT; v.dong_tac_dang = false; }), p = await mo('#kho'), gui = []; let co = false;
      await p.route('**/dong-tac/1.dongtac.json', (r) => r.fulfill({ contentType: 'application/json', body: '{"khuon":1}' })); await p.route('**/api/kho-tn/nhap', (r) => { gui.push([decodeURIComponent(r.request().headers()['x-ten-tep']), r.request().postData()]); r.fulfill({ json: co ? { mon: [], nhac: '', trung: [{ i: 0, ma: 'a', ten: 'x' }] } : { mon: ['a'], nhac: '', trung: [] } }); co = true; });
      await p.goto(`${g.goc}/#cover/${ma}@goc`); const n = p.locator('[aria-label="Cất động tác 1 vào Kho"]'); await n.click(); await p.waitForSelector('#bao:has-text("Đã cất vào Kho")'); assert.match(gui[0][0], /\.dongtac\.json$/); const d = JSON.parse(gui[0][1]); assert.equal(d.khuon, 1); assert.match(d.ten, / 1, /, 'tên món nói rõ là của ai, video nào'); await cho(() => n.isEnabled(), 'nút mở lại'); await n.click(); await p.waitForSelector('#bao:has-text("đã có trong Kho")'); await p.context().close();
    }),
    t.test('đã làm thử đoạn đầu: có nút Làm cả video, giữ cách cover và lời dặn, xong thì viết luôn', MOT, async () => {
      const ma = g.them('mauca1', (v) => { v.doan = { tu: 0, den: 14.9 }; }), p = await mo(`#cover/${ma}@goc`); await p.waitForSelector('#cv-luon'); assert.equal(await p.locator('#cv-ca').count(), 0, 'chưa có kịch bản thì chưa mời');
      await p.goto(`${g.goc}/#cover/${ma}@chon`); await p.fill('#cv-yeu-cau', 'nói thật ít'); await p.goto(`${g.goc}/#cover/${ma}@goc`); await p.click('#cv-luon'); await p.waitForSelector('.cv-kb>li'); await p.goto(`${g.goc}/#cover/${ma}@goc`); await p.click('#cv-ca'); assert.equal(nhan(`${ma}/doan`).length, 0, 'phải hỏi lại trước khi bỏ kịch bản'); await p.click('dialog[open] button:has-text("Làm cả video")');
      await cho(() => nhan(`${ma}/doan`).length, 'gửi cả đoạn'); assert.deepEqual(nhan(`${ma}/doan`)[0][1], { tu: 0, den: 18.6 }); await cho(() => nhan(`${ma}/viet`).length === 2, 'mổ xong thì viết luôn'); assert.equal(nhan(`${ma}/viet`)[1][1].yeu_cau, 'nói thật ít'); await p.waitForSelector('.cv-kb>li', { timeout: 60000 }); await p.goto(`${g.goc}/#cover/${ma}@goc`); await p.waitForSelector('.cv-duong'); assert.equal(await p.locator('#cv-ca').count(), 0, 'đã là cả video thì thôi mời'); await p.context().close();
    }),
    t.test('xóa cú rồi sang màn khác, bấm Hoàn tác: cú trở lại và được lưu', MOT, async () => {
      const ma = g.them('mauhoan1'), p = await mo(`#cover/${ma}@goc`); await p.click('#cv-luon'); await p.waitForSelector('.cv-kb>li'); const n = await p.locator('.cv-kb>li').count(), ke = await p.locator('.cv-kb>li textarea').first().inputValue(); await p.click('[aria-label="Xóa cú 1"]'); await p.evaluate((h) => { location.hash = h; }, `#cover/${ma}@goc`); await p.waitForSelector('.cv-duong');
      await p.click('#bao button:has-text("Hoàn tác")'); await p.waitForSelector('#bao:has-text("trở lại")'); const c = nhan(`${ma}/kich-ban`).at(-1)[1].cu; assert.equal(c.length, n); assert.equal(c[0].ta, ke); await p.goto(`${g.goc}/#cover/${ma}@kich-ban`); await p.waitForSelector('.cv-kb>li'); assert.equal(await p.locator('.cv-kb>li').count(), n); await p.context().close();
    }),
    t.test('viết dở mà app tắt: nói còn mấy phần, bấm Viết tiếp thì viết nốt', MOT, async () => {
      const ma = g.them('mautiep1', (v) => { v.lua_chon = { chon: ['toan_bo'], vai: { n1: 'ho', n2: 'te' }, noi: { b1: 'pho', b2: 'rung' } }; v.kb = { trang_thai: 'loi', loi: 'App bị tắt lúc Claude đang viết.', tiep: { xong: 2, tong: 5 } }; v.phim = 'phimcu'; }), p = await mo(`#cover/${ma}`); await p.waitForSelector('text=Đã viết xong 2 trên 5 phần'); await p.click('#cv-viet-tiep'); await p.waitForSelector('.cv-kb>li'); assert.equal(nhan(`${ma}/viet-tiep`).length, 1); assert.equal(nhan(`${ma}/viet`).length, 0); await p.context().close();
    }),
    t.test('video trên 30 giây: mời làm thử 15 giây đầu, mổ lại đoạn đó xong thì viết luôn', MOT, async () => {
      const ma = g.them('maudai1'), p = await mo('#kho'); await videoDai(p); await p.goto(`${g.goc}/#cover/${ma}@goc`); await p.click('#cv-thu'); await cho(() => nhan(`${ma}/doan`).length, 'gửi đoạn thử'); const { tu, den } = nhan(`${ma}/doan`)[0][1]; assert.equal(tu, 0); assert.ok(den >= 10 && den <= 18, `dài ${den}`);
      await p.waitForSelector('.cv-kb>li', { timeout: 60000 }); assert.equal(nhan(`${ma}/viet`).length, 1); await p.goto(`${g.goc}/#cover/${ma}@goc`); await p.click('.cv-doan .nut:has-text("Lấy cả video")'); assert.equal(await p.inputValue('[aria-label="Đoạn cover hết lúc"]'), '0:18,6'); await p.context().close();
    }),
    t.test('khẩu hiệu hiện suốt video: một dòng, một ô trong kịch bản, sửa một lần đổi hết; chữ khác thì giữ riêng', MOT, async () => {
      const ma = g.them('mauchu1', (v) => { v.kb = structuredClone(g.video_mau('mauxong1').kb); v.kb.cu.forEach((c, i) => { c.chu = i === 7 ? 'Hết' : 'Kẹo ngon mỗi ngày'; }); }), p = await mo('#kho');
      await p.route(`**/api/cover/${ma}`, khiConMo(async (r) => { const x = await (await r.fetch()).json(); x.hinh.cu.forEach((c, i) => { c.chu = i === 3 ? [] : [{ tu: c.tu, den: c.den, noi_dung: i === 2 ? 'KẸO NGON, MỖI NGÀY!' : 'Kẹo ngon mỗi ngày' }]; }); await r.fulfill({ json: x }); }));
      await p.goto(`${g.goc}/#cover/${ma}@goc`); await p.waitForSelector('.h-chu span'); assert.equal(await p.locator('.h-chu span').count(), 1); assert.equal(await p.locator('.cv-ke li:has-text("Hiện suốt video")').count(), 1); assert.equal(await p.locator('.cv-ke li:has-text("ngon mỗi ngày")').count(), 1);
      await p.goto(`${g.goc}/#cover/${ma}@kich-ban`); await p.waitForSelector('.cv-kb-chu'); assert.deepEqual(await p.$$eval('.cv-kb-chu span', (o) => o.map((x) => x.textContent)), ['Chữ trên hình, từ cú 1 tới cú 7', 'Chữ trên hình']); await p.fill('.cv-kb-chu input >> nth=0', 'Kẹo mới'); await cho(() => nhan(`${ma}/kich-ban`).length, 'lưu chữ'); assert.deepEqual(nhan(`${ma}/kich-ban`).at(-1)[1].cu.map((c) => c.chu), [...Array(7).fill('Kẹo mới'), 'Hết']);
      const { gopChu } = await p.evaluate(async () => { const m = await import('/js/cover.js'); return { gopChu: [m.gopChu([{ tu: 0, den: 2, noi_dung: 'A một' }, { tu: 2, den: 4, noi_dung: 'B hai' }, { tu: 20, den: 22, noi_dung: 'A một' }]).length, m.gopChu([]).length] }; }); assert.deepEqual(gopChu, [3, 0]); await p.context().close();
    }),
    t.test('màn 390: không trang nào tràn ngang', MOT, async () => { await Promise.all(['', '/mauxong1@goc', '/maumo1@chon', '/mauxong1@vai', '/mauxong1@kich-ban', '/mauxong1@so'].map(async (u) => { const p = await mo(`#cover${u}`, 390, 844); await p.waitForSelector('.cv-tren,#cv-nap'); assert.ok(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth), u); await p.context().close(); })); }),
  ]); t.diagnostic(`trang nạp chậm nhất ${lau} ms`);
  await t.test('lời thoại: sửa chữ và mốc giây tự lưu, mốc sai bị trả lại', MOT, async () => {
      const p = await mo('#cover/mauxong1@goc'), o = '.cv-loi li:nth-child(1)'; await p.fill(`${o} textarea`, 'Cà rốt đâu?'); await p.fill(`${o} [aria-label="Câu 1 hết lúc"]`, '0:02,4'); await p.keyboard.press('Tab'); await cho(() => nhan('mauxong1/loi').at(-1)?.[1].loi[0].den === 2.4, 'lưu mốc giây'); await p.waitForSelector('#cv-luu:has-text("Đã lưu")');
      const d = nhan('mauxong1/loi').at(-1)[1].loi; assert.deepEqual(d[0], { tu: .5, den: 2.4, chu: 'Cà rốt đâu?', nguoi: 'n1' }); assert.equal(d.length, 6); await p.click('.h-hinh button:nth-child(5)'); await p.click('text=Thêm câu ở chỗ đang xem'); await p.keyboard.type('Suỵt!'); await cho(() => { const l = nhan('mauxong1/loi').at(-1)[1].loi; return l.length === 7 && l[4].chu === 'Suỵt!'; }, 'lưu câu mới, đủ chữ'); assert.equal(nhan('mauxong1/loi').at(-1)[1].loi[4].chu, 'Suỵt!');
      await p.fill(`${o} [aria-label="Câu 1 hết lúc"]`, '0:00,1'); await p.keyboard.press('Tab'); await p.waitForSelector('#bao.xau'); assert.equal(await p.inputValue(`${o} [aria-label="Câu 1 hết lúc"]`), '0:02,4'); await p.context().close();
  }); // chạy riêng: bài người nói sửa cùng video ở cửa sổ khác thì trang này vẽ lại giữa lúc gõ
  await t.test('Claude đang viết kịch bản thì dừng được, về lại gán vai', MOT, async () => {
      const p = await mo('#cover/maumo1@vai'); await p.route('**/maumo1/viet', (r) => r.continue({ postData: JSON.stringify({ ...r.request().postDataJSON(), yeu_cau: 'GIU' }) })); /* viết mãi tới khi bấm Dừng */ await p.click('text=Nhờ Claude viết kịch bản'); await p.waitForSelector('h2:has-text("Claude đang viết kịch bản")'); await p.click('.trong .nut:has-text("Dừng")'); await p.waitForSelector('text=Ai đóng vai ai?'); assert.equal(nhan('maumo1/huy').length, 1); await p.context().close();
  }); // chạy riêng: bài đổi đoạn cũng dùng maumo1, chạy cùng lúc thì trang rời màn đang viết
  // chạy riêng sau cùng: bài này cũng sửa lời của đúng video các bài trên đang dùng
  await t.test('sửa lời, sửa kịch bản rồi bấm sang trang khác hay video khác ngay: lưu đúng video đang sửa, không mất', MOT, async () => {
    const p = await mo('#cover/mauxong1@goc'), sang = (o, chu, den) => p.evaluate(([o, chu, den]) => { const x = document.querySelector(o); x.value = chu; x.dispatchEvent(new Event('input', { bubbles: true })); location.hash = den; }, [o, chu, den]), co = (duoi, chu) => nhan(duoi).some((x) => JSON.stringify(x[1]).includes(chu));
    await p.waitForSelector('.cv-loi textarea'); await sang('.cv-loi textarea', 'Sửa rồi về danh sách', '#cover'); await cho(() => co('mauxong1/loi', 'Sửa rồi về danh sách'), 'lưu lời khi về danh sách');
    await p.goto(`${g.goc}/#cover/mauxong1@goc`); await p.waitForSelector('.cv-loi textarea'); await sang('.cv-loi textarea', 'Sửa rồi mở video khác', '#cover/maumo1@goc'); await cho(() => co('mauxong1/loi', 'Sửa rồi mở video khác'), 'lưu lời khi mở video khác'); assert.ok(!co('maumo1/loi', 'Sửa rồi'), 'không ghi đè lời của video khác');
    await p.goto(`${g.goc}/#cover/mauxong1@kich-ban`); await p.waitForSelector('.cv-kb textarea'); await sang('.cv-kb textarea', 'Chuyện sửa vội', '#cover/maumo1@goc'); await cho(() => co('mauxong1/kich-ban', 'Chuyện sửa vội'), 'lưu kịch bản khi mở video khác'); assert.ok(!co('maumo1/kich-ban', 'Chuyện')); await p.context().close();
  });
  assert.deepEqual(loi, []);
  await t.test('bộ công cụ chưa tải: tải, tạm dừng, tải tiếp; máy chủ chưa có Cover thì nói rõ', MOT, async () => {
    const p = await mo('#cai-dat'); let cc = { trang_thai: 'chua', byte: 2e9, da_tai: 0, toc_do: 0, phan: [{ ten: 'Nghe lời', ta: 'x', byte: 2e9, da_tai: 0, xong: false }] };
    await p.route('**/api/cover', (r) => r.fulfill({ json: { cong_cu: cc, gioi_han: { byte: 1e9, giay: 600 }, video: [], cong_thuc: [] } })); await p.route('**/cong-cu/*', (r) => { const tai = r.request().url().endsWith('tai'); cc = { ...cc, trang_thai: tai ? 'dang' : 'dung', da_tai: 5e8, toc_do: 1e7 }; r.fulfill({ json: { ok: true } }); });
    await p.goto(`${g.goc}/#cover`); await p.waitForSelector('text=Tải bộ mổ video, 2 GB'); assert.equal(await p.locator('#cv-tep').count(), 0); await p.click('.cv-nap .nut:has-text("Tải về")'); await p.waitForSelector('#cv-cc-so:has-text("500 MB trên 2 GB, còn khoảng 2 phút 30 giây")'); if (process.env.CHUP) await p.screenshot({ path: `${process.env.CHUP}/pc-cc.png` });
    cc = { ...cc, buoc: 'Đã tải xong một phần, đang giải nén' }; await p.waitForSelector('#cv-cc-so:has-text("Đã tải xong một phần, đang giải nén, 500 MB trên 2 GB")'); assert.doesNotMatch(await p.textContent('#cv-cc-so'), /còn khoảng/, 'đang giải nén thì số giây còn lại là số cũ');
    await p.click('.cv-nap .nut:has-text("Tạm dừng")'); await p.waitForSelector('text=Đã tạm dừng tải'); await p.click('.cv-nap .nut:has-text("Tải tiếp")'); await p.waitForSelector('text=Đang tải bộ mổ video');
    cc = { ...cc, trang_thai: 'dung', nap_duoc: true, phan: [{ ...cc.phan[0], ma: 'nghe' }] }; await p.waitForSelector('#cv-bo'); assert.equal(await p.locator('#cv-tep').count(), 1, 'thiếu công cụ vẫn nạp được'); const [q] = await Promise.all([p.waitForRequest('**/cong-cu/tai'), p.click('[aria-label="Chỉ tải phần Nghe lời"]')]); assert.deepEqual(q.postDataJSON(), { phan: ['nghe'] }); if (process.env.CHUP) await p.screenshot({ path: `${process.env.CHUP}/pc-cc2.png` });
    await p.unroute('**/api/cover'); await p.route('**/api/cover', (r) => r.fulfill({ status: 404, json: { loi: 'Không tìm thấy' } })); await p.goto(`${g.goc}/#kho`); await p.reload(); await p.goto(`${g.goc}/#cover`); await p.waitForSelector('text=Bản app này chưa có phần Cover video'); await p.context().close();
  });
});
