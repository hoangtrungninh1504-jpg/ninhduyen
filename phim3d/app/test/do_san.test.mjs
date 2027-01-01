// Kho đồ vật 3D có sẵn: đủ món, lưới và ảnh hợp lệ, gọn, đứng vững trên đất, dựng lại ra đúng hình đã cất.
import test, { after, before } from 'node:test';
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import { existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { hoi } from '../tien_trinh.mjs';

const T = path.dirname(fileURLToPath(import.meta.url)), D = path.join(T, '..', '..', 'do_san'), ds = JSON.parse(readFileSync(path.join(D, 'do_san.json'), 'utf8')), PY = process.env.NTV_PY_THAT || process.env.NTV_PYTHON;
const co = async (ma) => !!PY && (await hoi(PY, ['-c', ma], { hanGiay: 90 }).catch(() => ({ ma: 1 }))).ma === 0, coNp = await co('import numpy'), coBpy = coNp && await co('import bpy, scipy, skimage');
const kiem = async (...ts) => { const r = await hoi(PY, [path.join(T, 'kiem_do_san.py'), D, ...ts], { hanGiay: 300 }); assert.equal(r.ma, 0, r.duoi.join('\n')); return JSON.parse(r.ra.trim().split('\n').at(-1)); };

// Nạp app và đặt before, after TRƯỚC bài đầu tiên: nạp sau thì bộ chạy bài của Node có lúc kết thúc khi các bài sau còn chờ.
const GOC = mkdtempSync(path.join(tmpdir(), 'ntv đồ sẵn ')); Object.assign(process.env, { NTV_DU_AN: path.join(GOC, 'du_an'), NTV_TU_TAO: path.join(GOC, 'tu_tao'), NTV_KHO_AM: path.join(GOC, 'kho_am'), NTV_KHO_TN: path.join(GOC, 'kho_tn'), NTV_MOI_TRUONG: path.join(GOC, 'mt') });
const { doSanNhacTen, nhacDoSan } = await import('../do_san.mjs'), { AN, docYeuCau, loiNhac } = await import('../kho.mjs'), { taoServer, moCong } = await import('../server.mjs'), { nhacDanY } = await import('../phim_dai.mjs'), { khoaCanh } = await import('../canh_nhanh.mjs');
let pw; try { pw = createRequire(import.meta.url)('playwright'); } catch { /* không có */ }
let srv, u; before(async () => { srv = taoServer({ xemMoiTruong: async () => ({ muc: [], san: true }), xemGiong: async () => ({ co: true }) }); u = `http://127.0.0.1:${(await moCong(srv, 26000 + (process.pid % 15000))).cong}`; });
after(async () => { await srv.hang.tat(); srv.close(); srv.closeAllConnections?.(); rmSync(GOC, { recursive: true, force: true, maxRetries: 20, retryDelay: 250 }); });
const goi = async (d, than) => { const r = await fetch(u + d, than === undefined ? {} : { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(than) }); return { ma: r.status, kieu: r.headers.get('content-type'), b: Buffer.from(await r.arrayBuffer()) }; }, j = async (...x) => JSON.parse((await goi(...x)).b);
const YC = { prompt: 'Hổ đi chơi', boi_canh: 'rung', chat_luong: 'nhap', dai: 10, nhan_vat: [], loi_thoai: [], phu_de: false };

test('đủ từ 40 món, mỗi món một lưới một ảnh, cả kho dưới 10 MB, không tệp thừa', () => {
  assert.ok(ds.length >= 40, `${ds.length} món`); assert.deepEqual(readdirSync(D).sort(), ['do_san.json', ...ds.flatMap((x) => [`${x.ma}.npz`, `${x.ma}.webp`])].sort()); let tong = 0;
  for (const x of ds) { assert.match(x.ma, /^dv_[a-z0-9]{6}$/); assert.ok(x.ten && x.ngan && x.tinh && x.kich.length === 3, x.ma); const b = readFileSync(path.join(D, `${x.ma}.webp`)); assert.deepEqual([b.toString('latin1', 0, 4), b.toString('latin1', 8, 12)], ['RIFF', 'WEBP'], x.ma); assert.ok(b.length > 800 && b.length < 60e3, `${x.ma}: ảnh ${b.length} byte`); }
  for (const f of readdirSync(D)) tong += statSync(path.join(D, f)).size; assert.ok(tong < 10e6, `${tong} byte`);
});
test('lưới từng món hợp lệ, đúng cỡ đã ghi, đứng vững trên mặt đất', { skip: coNp ? false : 'chưa có Python kèm numpy' }, async () => { const r = await kiem(); assert.deepEqual(r.loi, []); assert.equal(r.so, ds.length); });
test('dựng lại từ do_san.py ra đúng hình đã cất', { skip: coBpy ? false : 'chưa có bpy' }, async () => { assert.deepEqual((await kiem('lai')).loi, []); });

test('lời kể nhắc món nào thì nhận ra món đó: tên, cách gọi khác, gõ không dấu; không nhận nhầm', () => {
  const t = (s, an) => doSanNhacTen(s, an).map((x) => x.ten).sort(); assert.deepEqual(t('Bé Na tìm thấy rương kho báu cạnh đống lửa trại, rồi cắt bánh kem.'), ['Bánh sinh nhật', 'Rương kho báu', 'Đống lửa trại'].sort());
  assert.deepEqual(t('be na choi cau truot roi an dua hau'), ['Cầu trượt', 'Quả dưa hấu']); assert.deepEqual(t('Hổ leo lên cây thông Noel'), ['Cây thông Noel']); assert.deepEqual(t('Cô giáo bàn chuyện với cây bút'), []); assert.deepEqual(t('chơi cầu trượt', new Set(['dv_cautrt'])), []);
});

test('Claude có đủ danh sách món, biết món được nhắc; món đã ẩn thì không có; món tự tay chọn thì bắt buộc và được chép vào phim', async () => {
  const n = loiNhac({ id: 'abc123', ...docYeuCau({ ...YC, prompt: 'Hổ mở rương kho báu' }).yc }); for (const x of ds) assert.ok(n.includes(`'${x.ma}' ${x.ten}`), x.ma); assert.match(n, /Câu chuyện có nhắc: 'dv_ruongk' Rương kho báu\./); assert.ok(nhacDoSan(new Set()).length < 5000, `${nhacDoSan(new Set()).length}`);
  const { yc } = docYeuCau({ ...YC, tai_nguyen: ['dv_leutri'] }); assert.deepEqual([yc.tai_nguyen.dv_leutri.chon, yc.tai_nguyen.dv_leutri.tep, yc.tai_nguyen.dv_leutri.kich], [true, 'dv_leutri.npz', ds.find((x) => x.ma === 'dv_leutri').kich]); assert.match(loiNhac({ id: 'abc123', ...yc }), /"Lều cắm trại": mã 'dv_leutri'.*bắt buộc/); assert.equal(docYeuCau({ ...YC, prompt: 'Hổ mở rương kho báu' }).yc.tai_nguyen, undefined);
  assert.match(nhacDanY({ dai: 40, prompt: 'x', chuyen_canh: 'cat' }, { tu: 0, den: 40, dy: { chuong: [], mach: [] }, khuc: 1, nhieu: 1 }), /ĐỒ VẬT CÓ SẴN.*xích đu/);
  await goi('/api/kho-tn/xoa', { ma: ['dv_leutri'] }); assert.ok(AN.has('dv_leutri')); assert.ok(!nhacDoSan(AN).includes('dv_leutri')); const k = (await j('/api/kho-tn')).mon.find((x) => x.ma === 'dv_leutri'); assert.equal(k.an, true); await goi('/api/kho-tn/khoi-phuc', { ma: ['dv_leutri'] }); assert.ok(!AN.has('dv_leutri'));
});

test('trang lấy được ảnh và lưới từng món; mã lạ, đường dẫn lạ thì không', async () => {
  const mon = (await j('/api/kho-tn')).mon.filter((x) => x.muc === 'do_vat'); assert.equal(mon.length, ds.length); assert.ok(mon.every((x) => x.nguon === 'san' && x.ngan && x.tinh));
  const a = await goi(mon[0].anh); assert.deepEqual([a.ma, a.kieu], [200, 'image/webp']); assert.ok(a.b.equals(readFileSync(path.join(D, `${mon[0].ma}.webp`)))); assert.ok((await goi(`/api/kho-tn/${mon[0].ma}/luoi`)).b.equals(readFileSync(path.join(D, `${mon[0].ma}.npz`))));
  for (const x of ['/do-san/dv_khongc.webp', '/do-san/do_san.json', '/do-san/..%2fapp%2fkho.webp', `/do-san/${mon[0].ma}.npz`]) assert.equal((await goi(x)).ma, 404, x);
  assert.equal(khoaCanh(path.join(D, 'do_san.json'), 5).length, 24);
});

test('trang Làm phim và Kho: tìm, chọn món có sẵn, quá tám món thì báo; lọc theo ngăn', { skip: pw ? false : 'cần Playwright' }, async () => {
  const b = await pw.chromium.launch(), p = await b.newPage({ viewport: { width: 1280, height: 860 } }), hong = [], chup = (t) => process.env.NTV_ANH && p.screenshot({ path: path.join(process.env.NTV_ANH, `${t}.png`) }); p.on('pageerror', (e) => hong.push(e.message));
  try {
    await p.goto(u); await p.waitForSelector('#loi-ke'); await p.evaluate(async () => { const { oTaiNguyen } = await import('/js/tuy_chon.js'), { moTo } = await import('/js/chung.js'), { taiKho } = await import('/js/trang_thai.js'); await taiKho(); window.chonThu = []; moTo({ ten: 'Đồ vật', than: [oTaiNguyen(window.chonThu, () => {})], chan: [], khiDong: () => {} }); });
    assert.equal(await p.locator('#to details').count(), new Set(ds.map((x) => x.ngan)).size); assert.equal(await p.locator('#to details[open]').count(), 0); await p.fill('#to [name=tim-do]', 'rương'); assert.equal(await p.locator('#to .chon:visible').count(), 1); await p.click('#to .chon:visible'); assert.deepEqual(await p.evaluate(() => window.chonThu), ['dv_ruongk']); await chup('do_tim');
    await p.fill('#to [name=tim-do]', 'khongcomonnay'); assert.match(await p.textContent('#to .tn-kho [role=status]'), /Không có đồ vật nào khớp/); await p.fill('#to [name=tim-do]', ''); await p.click('#to summary:has-text("Tiệc")'); for (let i = 0; i < 8; i++) await p.locator('#to details[open] .chon').nth(i).click(); assert.equal(await p.evaluate(() => window.chonThu.length), 8); await p.waitForSelector('text=tối đa 8 đồ vật'); assert.match(await p.textContent('#to summary:has-text("Tiệc")'), /đã chọn 7/); await p.waitForTimeout(500); await chup('do_chon');
    await p.goto(`${u}/#kho/do_vat`); await p.reload(); await p.waitForSelector('#kho-than .mon'); assert.equal(await p.locator('#kho-than .mon').count(), ds.length); await p.waitForTimeout(600); await chup('do_kho'); await p.selectOption('#kho-than .am-loc select', 'Âm nhạc'); assert.equal(await p.locator('#kho-than .mon').count(), ds.filter((x) => x.ngan === 'Âm nhạc').length); await p.click('#kho-than .mon-xem'); await p.waitForSelector('#hop >> text=Đưa vào phim'); assert.equal(await p.locator('#hop input[type=range]').count(), 0, 'món có sẵn không chỉnh cỡ'); assert.deepEqual(hong, []);
  } finally { await b.close(); }
});

test('trang Phân cảnh: đặt thêm đồ vật vào một cú thì gửi đúng mã, app chép món vào phim và buộc Claude đặt', { skip: pw ? false : 'cần Playwright' }, async () => {
  const id = '20260101000000abcdef', d = path.join(process.env.NTV_DU_AN, id); mkdirSync(d, { recursive: true }); for (const f of ['canh.py', 'phim.mp4']) writeFileSync(path.join(d, f), 'x'); for (const f of ['cu_01.png', 'cu_02.png']) writeFileSync(path.join(d, f), readFileSync(path.join(T, '..', 'web', 'hinh', 'bc-rung.jpg')));
  writeFileSync(path.join(d, 'phan_canh.json'), JSON.stringify({ cu: [[0, 3], [3, 6]].map(([tu, den], i) => ({ tu, den, anh: tu + 1.5, co: 'Toàn cảnh', may: 'Máy đứng yên', ai: ['Hổ Vằn Lửa'], boi_canh: 'rung', ten_noi: 'đường rừng', ...(i ? { vao: 'cat' } : {}), loi: [] })), loi: [], bia: 1.5 }));
  writeFileSync(path.join(d, 'viec.json'), JSON.stringify({ id, tieu_de: 'Hổ dạo', prompt: 'Hổ dạo', boi_canh: 'rung', trang_thai: 'xong', dai: 6, chat_luong: 'nhap', nhan_vat: [{ ten: 'ho' }], loi_thoai: [], tao_luc: 1, xong_luc: 2, nhom: id, ban: 1 }));
  const b = await pw.chromium.launch(), keTiep = srv.hang.keTiep; let s2; srv.hang.keTiep = () => {};
  try {
    s2 = taoServer({ xemMoiTruong: async () => ({ muc: [], san: true }), xemGiong: async () => ({ co: true }) }); s2.hang.keTiep = () => {}; const u2 = `http://127.0.0.1:${(await moCong(s2, 27000 + (process.pid % 15000))).cong}`, p = await b.newPage({ viewport: { width: 1366, height: 768 } }), hong = []; p.setDefaultTimeout(15000); p.on('pageerror', (e) => hong.push(e.message));
    await p.goto(`${u2}/#phan-canh/${id}`); await p.waitForSelector('#cuon .cu').catch(async () => assert.fail(`trang: ${(await p.textContent('#app, main')).slice(0, 300)}; ${hong}`)); await p.click('[aria-label="Đặt đồ vật vào cú 1"]'); await p.fill('#to [name=tim-do]', 'lều cắm'); await p.click('#to .chon:visible'); await p.click('#to .to-chan .nut'); await p.waitForSelector('#sua .mon-cu li:has-text("Lều cắm trại")'); if (process.env.NTV_ANH) { await p.waitForTimeout(400); await p.screenshot({ path: path.join(process.env.NTV_ANH, 'do_phan_canh.png') }); }
    await p.click('[aria-label="Đặt đồ vật vào cú 1"]'); await p.fill('#to [name=tim-do]', 'rương'); await p.click('#to .chon:visible'); await p.click('#to .to-chan .nut'); await p.click('[aria-label="Bỏ Rương kho báu khỏi cú 1"]'); assert.equal(await p.locator('#sua .mon-cu li').count(), 1); assert.match(await p.textContent('#pc-chu'), /Đã sửa 1 chỗ/);
    const [q] = await Promise.all([p.waitForRequest((r) => r.url().endsWith('/sua')), p.click('#pc-ve')]), g = q.postDataJSON(), r = await (await q.response()).json(); assert.deepEqual(g.tai_nguyen, ['dv_leutri']); assert.match(g.yeu_cau, /Cú 1: đặt thêm vào cú này, thấy rõ trong hình: Lều cắm trại \('dv_leutri'\)/);
    let v; for (let i = 0; i < 200 && !(v = s2.hang.ds.get(r.id))?.tai_nguyen; i++) await new Promise((k) => setTimeout(k, 50)); assert.equal(v.tai_nguyen.dv_leutri.chon, true); for (let i = 0; i < 100 && !existsSync(path.join(process.env.NTV_DU_AN, r.id, 'dv_leutri.npz')); i++) await new Promise((k) => setTimeout(k, 50)); assert.ok(existsSync(path.join(process.env.NTV_DU_AN, r.id, 'dv_leutri.npz'))); assert.deepEqual(hong, []);
  } finally { await b.close(); srv.hang.keTiep = keTiep; if (s2) { await s2.hang.tat(); s2.close(); s2.closeAllConnections?.(); } }
});

test('cảnh gọi thẳng p.do_vat với mã có sẵn, không cần khai trước; mã sai thì báo rõ', { skip: coBpy && existsSync(path.join(T, '..', '..', '.kho_dem')) ? false : 'chưa có bpy hoặc kho dựng sẵn' }, async () => {
  const d = path.join(GOC, 'canh'), chay = async (ma) => { mkdirSync(d, { recursive: true }); writeFileSync(path.join(d, 'canh.py'), `from phim import Phim\ndef tao():\n    p = Phim('rung', giay=2); x = p.them('dom_dom', s=50, lan=-1.6, toc_do=10); q = p.do_vat('${ma}', 72, 2, xoay=180); p.may_theo(x, lech=(2, -6, 2), nhin=(0, 0, .8)); return p\n`); return hoi(PY, [path.join(T, '..', 'chay_canh.py'), 'nhanh', path.join(d, 'canh.py'), '320', '180', '2', path.join(d, 'ra')], { hanGiay: 200 }); };
  const r = await chay('dv_ruongk'); assert.equal(r.ma, 0, r.duoi.join('\n')); const nang = () => statSync(path.join(d, 'ra', 'canh.bin')).size, to = nang(), r2 = await chay('dv_tangda'); assert.equal(r2.ma, 0, r2.duoi.join('\n')); assert.ok(to - nang() > 100e3, `cảnh có rương ${to} byte, có tảng đá ${nang()} byte`); const h = await chay('dv_abcxyz'); assert.notEqual(h.ma, 0); assert.match(h.ra, /không có đồ vật 'dv_abcxyz'/);
});

test('đặt bên đường rừng: đứng trên đất, không đứng trên đỉnh cọc tiêu, không chạm rào; trên xe: nằm chạm mặt xe, chồng được', { skip: coBpy && existsSync(path.join(T, '..', '..', '.kho_dem')) ? false : 'chưa có bpy hoặc kho dựng sẵn' }, async () => {
  const r = await hoi(PY, [path.join(T, 'kiem_dat_do.py')], { hanGiay: 300 }); assert.equal(r.ma, 0, r.duoi.join('\n')); const k = JSON.parse(r.ra.trim().split('\n').at(-1)); assert.deepEqual(k.loi, []); assert.equal(k.so, 15);
});

test('diễn viên cầm, nhặt, ném, bắt, đá, đặt, thả đồ vật: tay khít, chân trúng bóng, ô che đầu, ba lô bám lưng cả khi nhảy; gọi sai thì báo rõ', { skip: coBpy && existsSync(path.join(T, '..', '..', '.kho_dem')) ? false : 'chưa có bpy hoặc kho dựng sẵn' }, async () => {
  const r = await hoi(PY, [path.join(T, 'kiem_do_cam.py')], { hanGiay: 300 }); assert.equal(r.ma, 0, r.duoi.join('\n')); const k = JSON.parse(r.ra.trim().split('\n').at(-1)); assert.deepEqual(k.loi, []); assert.ok(k.so >= 5);
});

for (const noi of ['rung', 'mau_dao_dua']) test(`đồ vật tự lăn, nảy, bay, trôi, rơi ở ${noi}: không chìm, không lơ lửng, không xuyên rào`, { skip: coBpy && existsSync(path.join(T, '..', '..', '.kho_dem')) ? false : 'chưa có bpy hoặc kho dựng sẵn' }, async () => {
  const r = await hoi(PY, [path.join(T, 'kiem_tu_lan.py'), noi], { hanGiay: 300 }); assert.equal(r.ma, 0, r.duoi.join('\n')); const k = JSON.parse(r.ra.trim().split('\n').at(-1)); assert.deepEqual(k.loi, []); assert.equal(k.so, noi === 'rung' ? 9 : 1);
});
