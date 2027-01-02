// Tạo nhân vật theo lời tả và ảnh mẫu, thư mục phong cách trong kho.
import test, { after, before } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const T = path.dirname(fileURLToPath(import.meta.url)), GOC = mkdtempSync(path.join(tmpdir(), 'ntv nặn ')), GHI = path.join(GOC, 'goi.jsonl');
Object.assign(process.env, { NTV_DU_AN: path.join(GOC, 'd'), NTV_TU_TAO: path.join(GOC, 't'), NTV_KHO_AM: path.join(GOC, 'a'), NTV_KHO_TN: path.join(GOC, 'k'), NTV_COVER: path.join(GOC, 'c'), NTV_MOI_TRUONG: path.join(GOC, 'm'), NTV_CLAUDE: path.join(T, 'claude_gia.mjs'), NTV_GOI_NAN: GHI });
let pw; try { pw = createRequire(import.meta.url)('playwright'); } catch { /* không có */ }
const { Xuong, docCongThuc } = await import('../tu_tao.mjs'), { docAnhMau, docKhoi, docNan, docNanXe, docTep } = await import('../nan_mau.mjs'), { taoServer, moCong } = await import('../server.mjs');
const PNG = Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==', 'base64'), ANH = `data:image/png;base64,${PNG.toString('base64')}`;
const moi = (ten) => new Xuong({ thuMuc: path.join(GOC, ten), ve: async (tam, anh) => { assert.ok(existsSync(path.join(tam, 'tu_tao.json'))); writeFileSync(anh, PNG); } }), cacLan = () => (existsSync(GHI) ? readFileSync(GHI, 'utf8').trim().split('\n').map((x) => JSON.parse(x)) : []), xoaGhi = () => rmSync(GHI, { force: true });
after(() => { try { rmSync(GOC, { recursive: true, force: true, maxRetries: 20, retryDelay: 250 }); } catch { /* Windows còn giữ tệp tạm */ } });

test('công thức nặn: trường lạ, số quá khoảng, khớp bịa đều bị bỏ hay đưa về khoảng', () => {
  const n = docNan({ than: [{ hinh: 'cau', tam: [0, 0, 99], co: [9, .1, .1], mau: 'red', hoa: 9 }, { hinh: 'x' }, { hinh: 'nang', tu: [0, 0], den: [0, 0, 1] }, null], duoi: [[1, 2]], mat: { z: 'x', co: 1 }, xuong: { hong: NaN, co: .6, la: 1 } });
  assert.deepEqual(n, { xuong: { co: .6 }, than: [{ hinh: 'cau', tam: [0, 0, 2], co: [.8, .1, .1], hoa: .15 }], mat: { co: .2 } });
  for (const x of [null, 1, [], {}, { than: [] }, { than: [{ hinh: 'cau', tam: [0, 0, 0], co: [1, 1, 1], khoet: true }] }]) assert.equal(docNan(x), null);
  assert.deepEqual(docKhoi([{ hinh: 'non', co: [1, 1, 1], diem: [0, 0, 1], khop: 'constructor' }, { hinh: 'non', co: [.1, .1, .1], diem: [0, 0, 1], sang: 99 }]), [{ hinh: 'non', co: [.1, .1, .1], khop: 'dau', diem: [0, 0, 1], sang: 5 }]);
  assert.throws(() => docCongThuc({ nhom: 'nhan_vat', loai: 'nan_mau' }), /chưa có hình nặn/);
  assert.throws(() => docAnhMau(['data:image/png;base64,AAAA']), /không đọc được/); assert.throws(() => docAnhMau(Array(9).fill(ANH)), /tối đa 8/); assert.equal(docAnhMau([`data:application/pdf;base64,${Buffer.from('%PDF-1.7 x').toString('base64')}`])[0].duoi, 'pdf'); assert.throws(() => docAnhMau([`data:application/pdf;base64,${Buffer.from('MZ khong phai').toString('base64')}`]), /không đọc được/); assert.equal(docAnhMau([ANH])[0].duoi, 'png');
});

test('xe nặn: kiểm công thức, Claude trả xe thì thành nhân vật xe, chỉnh tiếp vẫn là xe', async () => {
  assert.equal(docNanXe({ than: [] }), null); const n = docNanXe({ than: [{ hinh: 'cau', tam: [0, 0, .4], co: [.2, .4, .1] }], banh: { r: 9, x: 'a', mau: '#ABCDEF' }, khoi: [{ hinh: 'non', co: [.1, .1, .1], diem: [0, 0, .5], khop: 'ham' }, { hinh: 'non', co: [.1, .1, .1], diem: [0, 0, .5], khop: 'la' }] });
  assert.deepEqual(n.banh, { r: .26, mau: '#abcdef' }); assert.deepEqual(n.khoi.map((q) => q.khop), ['ham', undefined]);
  const x = moi('t4'), r = await x.theoAnh({ mo_ta: 'NAN_XE tê giác' }); assert.equal(r.loai, 'xe'); assert.equal(r.gia_tri.kieu, 'quai_thu'); assert.ok(r.nan_xe.than.length && !r.nan); const { ma } = await x.luu({ ...r, ten: 'Tê Thép' }); assert.ok(moi('t4').lay(ma).nan_xe); assert.equal((await x.theoAnh({ mo_ta: 'NAN_XE to hơn', cu: r })).loai, 'xe');
});

test('không chọn thư mục thì chỉ theo lời và ảnh; chọn thư mục thì theo phong cách thư mục đó', async () => {
  xoaGhi(); const x = moi('t1'), r = await x.theoAnh({ anh: [ANH, ANH], mo_ta: 'quái vật đá' }); let ds = cacLan();
  assert.equal(ds.length, 3, 'nặn rồi so và sửa hai vòng'); assert.deepEqual(ds[0].anh, ['mau_1.png', 'mau_2.png']); assert.ok(ds[1].anh.includes('ban_dung.png')); assert.ok(ds[0].ts.join(' ').includes('Read(./anh/**)'));
  for (const l of ds) { assert.match(l.p, /không theo phong cách quen thuộc nào của app/); assert.doesNotMatch(l.p, /Hoạt hình NTV|bóng mịn/); assert.match(l.p, /quái vật đá/); }
  assert.equal(r.nan.than.length, 2); assert.equal(r.nan.than[1].mau, '#00ff00', 'lấy bản đã sửa'); assert.equal(r.khoi.length, 1); assert.equal(r.gia_tri.cao, 6); assert.ok(!r.phong_cach && !/[<>]/.test(r.ten)); assert.deepEqual(r.goi_phong_cach, { ten: 'Đất nung', ta: 'nhám, màu gạch' });
  xoaGhi(); const { ma: pc } = await x.luuPhongCach({ ten: 'Băng giá', ta: 'thân băng trong, góc cạnh' }), b = await x.theoAnh({ mo_ta: 'con cú', phong_cach: pc }); ds = cacLan(); assert.match(ds[0].p, /thư mục “Băng giá”.*thân băng trong/); assert.doesNotMatch(ds[0].p, /không chọn thư mục nào/); assert.equal(b.phong_cach, pc);
  xoaGhi(); await x.theoAnh({ mo_ta: 'sừng to hơn', cu: b, phong_cach: pc }); ds = cacLan(); assert.equal(ds.length, 1, 'chỉnh theo lời: một lượt'); assert.match(ds[0].p, /ĐÂY LÀ LẦN SỬA/);
  await assert.rejects(x.theoAnh({}), /tả vài chữ hoặc thêm ảnh/); await assert.rejects(x.theoAnh({ mo_ta: 'x', phong_cach: 'pc_khong0' }), /Không tìm thấy thư mục/);
  assert.ok((await x.theoAnh({ mo_ta: 'NAN_RAC' })).nan); await assert.rejects(x.theoAnh({ mo_ta: 'NAN_HU' }), /chưa trả về đúng mẫu/); assert.deepEqual(readdirSync(x.anhThu).filter((f) => f.startsWith('lam_')), [], 'dọn thư mục tạm');
});

test('mã lưới lạ, khớp sai kiểu trong tệp 3D đều bị bỏ', () => {
  for (const l of [undefined, '../../x', 'ABC', 'a'.repeat(25), 5]) assert.equal(docTep({ luoi: l, xuong: {} }), null); assert.deepEqual(docTep({ luoi: 'a'.repeat(24), xoay: 9999, xuong: { hong: [0, 'x'], co: [0, 9], la: 1 }, mieng: { rong: 1 } }), { luoi: 'a'.repeat(24), xoay: 360, xuong: { co: [0, 2] } });
});

test('thư mục phong cách: lưu, đổi, chuyển nhân vật, mở lại app còn nguyên; xóa thư mục không mất nhân vật', async () => {
  const x = moi('t2'), { ma: pc } = await x.luuPhongCach({ ten: 'Gỗ', ta: 'vân gỗ' }), r = await x.theoAnh({ mo_ta: 'cú', phong_cach: pc }), { ma } = await x.luu({ ...r, ten: 'Cú Gỗ' });
  await assert.rejects(x.luuPhongCach({ ten: 'gỗ' }), /Đã có thư mục/); await assert.rejects(x.luuPhongCach({ ma: 'dat_nan', ten: 'x' }), /có sẵn/); await assert.rejects(x.xoaPhongCach('dat_nan'), /Không xóa được/); await x.luuPhongCach({ ma: pc, ten: 'Gỗ sồi', ta: 'vân gỗ' });
  const y = moi('t2'); assert.equal(y.lay(ma).phong_cach, pc); assert.ok(y.lay(ma).nan.than.length); assert.equal(y.dsPhongCach().at(-1).ten, 'Gỗ sồi'); await y.chuyen(ma, 'dat_nan'); assert.equal(moi('t2').lay(ma).phong_cach, 'dat_nan'); await y.chuyen(ma, pc); await y.xoaPhongCach(pc);
  const z = moi('t2'); assert.equal(z.lay(ma).phong_cach, undefined); assert.equal(z.lay(ma).ten, 'Cú Gỗ'); assert.ok(!z.dsPhongCach().some((q) => q.ma === pc));
});

test('trong app: thêm ảnh, để Claude tạo, lưu, thấy trong kho đúng thư mục; màn hẹp không tràn', { skip: pw ? false : 'không có playwright' }, async () => {
  const xg = moi('t3'), srv = taoServer({ xemMoiTruong: async () => ({ muc: [], san: true }), xuong: xg }), u = `http://127.0.0.1:${(await moCong(srv, 41000 + (process.pid % 15000))).cong}`, b = await pw.chromium.launch(), p = await (await b.newContext({ viewport: { width: 1366, height: 800 }, reducedMotion: 'reduce' })).newPage(), hong = []; p.on('pageerror', (e) => hong.push(e.message));
  try {
    await p.goto(`${u}/#kho/nhan_vat`); await p.waitForSelector('#kho-nut'); await p.goto(`${u}/#kho`); await p.waitForSelector('.tm-the'); assert.match(await p.textContent('#kho-than'), /Hoạt hình NTV.*Quái vật dữ.*Đất nặn/s); await p.goto(`${u}/#kho/chua/nhan_vat`);
    await p.click('#kho-nut button:has-text("Tạo nhân vật")'); await p.waitForSelector('#nan-ta'); assert.equal(await p.inputValue('#nan-pc'), '', 'mặc định không chọn thư mục'); assert.match(await p.textContent('#to'), /chỉ theo lời tả và ảnh mẫu/);
    await p.click('#to button:has-text("Để Claude tạo")'); assert.match(await p.textContent('#to .loi'), /tả vài chữ hoặc thêm ảnh/);
    await p.setInputFiles('#to input[type=file]', { name: 'a.png', mimeType: 'image/png', buffer: PNG }); await p.waitForSelector('.nan-o'); await p.fill('#nan-ta', 'cục đất biết đi'); if (process.env.NTV_ANH) await p.screenshot({ path: path.join(process.env.NTV_ANH, 'nan_hop.png') });
    await p.click('#to button:has-text("Để Claude tạo")'); await p.waitForSelector('#to button:has-text("Chỉnh theo lời")', { timeout: 60000 }); await p.click('#to button:has-text("thành thư mục")'); await p.waitForFunction(() => document.querySelector('#nan-pc').value.startsWith('pc_')); await p.click('#to button:has-text("Lưu vào kho")'); await p.waitForFunction(() => !document.querySelector('#to').open);
    await p.goto(`${u}/#kho`); await p.click('.tm-the a:has-text("Đất nung")'); await p.click('.tm-hang-muc a:has-text("Nhân vật")'); await p.waitForSelector('#kho-than .mon'); assert.equal(await p.locator('#kho-than .mon').count(), 1); await p.setViewportSize({ width: 420, height: 800 }); assert.ok(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth), 'màn hẹp tràn ngang'); await p.setViewportSize({ width: 1366, height: 800 }); if (process.env.NTV_ANH) await p.screenshot({ path: path.join(process.env.NTV_ANH, 'nan_kho.png') });
    await p.goto(`${u}/#kho/keo_deo/nhan_vat`); await p.waitForFunction(() => /Chưa có nhân vật/.test(document.querySelector('#kho-than').textContent)); await p.click('#kho-nut button:has-text("Tạo nhân vật")'); assert.equal(await p.inputValue('#nan-pc'), 'keo_deo', 'tạo trong thư mục thì theo thư mục'); assert.deepEqual(hong, []);
  } finally { await b.close(); await srv.hang.tat(); srv.close(); srv.closeAllConnections?.(); }
});

test('kho ba tầng: thư mục, sáu mục, rồi món; món có sẵn gộp một thư mục; thêm, chuyển, xóa thư mục với mọi loại món; mở lại app còn nguyên', { skip: pw ? false : 'không có playwright', timeout: 120e3 }, async () => {
  const xg = moi('t5'), { KhoTaiNguyen } = await import('../kho_tai_nguyen.mjs'), { ma: pc } = await xg.luuPhongCach({ ten: 'Gỗ', ta: 'vân gỗ' });
  for (const m of ['../x', 'zz_aaaaaa', 5, null]) assert.throws(() => xg.chuyen(m, pc), /Không tìm thấy món/); assert.throws(() => xg.chuyen('ha_aaaaaa', 'pc_khong0'), /Không tìm thấy thư mục/);
  await Promise.all(['ha_aaaaaa', 'dv_bbbbbb', 'am_cccccc', 'dt_dddddd', 'bc_eeeeee'].map((m) => xg.chuyen(m, pc))); assert.equal(Object.keys(moi('t5').xep).length, 5, 'ghi dồn dập vẫn đủ'); await xg.chuyen(['ha_aaaaaa', 'dv_bbbbbb'], null); assert.deepEqual(Object.keys(moi('t5').xep).sort(), ['am_cccccc', 'bc_eeeeee', 'dt_dddddd']);
  const srv = taoServer({ xemMoiTruong: async () => ({ muc: [], san: true }), xuong: xg }), u = `http://127.0.0.1:${(await moCong(srv, 41200 + (process.pid % 15000))).cong}`, b = await pw.chromium.launch(), p = await (await b.newContext({ viewport: { width: 1366, height: 800 }, reducedMotion: 'reduce' })).newPage(), hong = []; p.on('pageerror', (e) => hong.push(e.message));
  try {
    const KHO = await (await fetch(`${u}/api/kho`)).json(), san = KHO.mau.filter((x) => x.nhom === 'nhan_vat').length + KHO.thu.length + KHO.xe.length;
    await p.goto(`${u}/#kho`); await p.click('.tm-the a:has-text("Hoạt hình NTV")'); await p.waitForSelector('.tm-hang-muc'); assert.deepEqual(await p.$$eval('.tm-hang-muc b', (l) => l.map((x) => x.textContent)), ['Nhân vật', 'Bối cảnh', 'Đồ vật 3D', 'Động tác', 'Ảnh', 'Âm thanh']); assert.equal(await p.locator('#kho-than .mon').count(), 0, 'vào thư mục chưa bày món');
    await p.click('.tm-hang-muc a:has-text("Nhân vật")'); await p.waitForSelector('#kho-than .mon'); assert.match(await p.textContent('#tm-ta'), new RegExp(`^${san} món`), 'mọi nhân vật có sẵn nằm trong một thư mục'); await p.goBack(); await p.waitForSelector('.tm-hang-muc'); await p.goBack(); await p.waitForSelector('.tm-the');
    await p.goto(`${u}/#kho/${pc}/hinh_anh`); const anh = async (ten) => { const c = await p.evaluate((n) => { const v = document.createElement('canvas'); v.width = 80 + n; v.height = 60; const g = v.getContext('2d'); g.fillStyle = `hsl(${n * 40} 80% 50%)`; g.fillRect(0, 0, 200, 60); return v.toDataURL('image/png').split(',')[1]; }, ten.length); await p.setInputFiles('#tep', { name: `${ten}.png`, mimeType: 'image/png', buffer: Buffer.from(c, 'base64') }); };
    await p.waitForSelector('#tep', { state: 'attached' }); await anh('Cửa gỗ'); await p.waitForFunction(() => document.querySelectorAll('#kho-than .mon').length === 1, null, { timeout: 30000 }); await anh('Sàn gỗ lim'); await p.waitForFunction(() => document.querySelectorAll('#kho-than .mon').length === 2, null, { timeout: 30000 }); assert.equal(Object.keys(xg.xep).filter((m) => m.startsWith('ha_')).length, 2, 'thêm ở đâu vào đúng thư mục đó');
    await p.click('#tm-phu button:has-text("Chọn nhiều")'); await p.click('#kho-thanh button:has-text("Chọn tất cả")'); await p.click('#kho-thanh button:has-text("Chuyển thư mục")'); await p.selectOption('#hop select', 'dat_nan'); await p.click('#hop button:has-text("Chuyển")'); await p.waitForFunction(() => /Chưa có ảnh/.test(document.querySelector('#kho-than').textContent)); await p.goto(`${u}/#kho/dat_nan`); await p.waitForFunction(() => /Ảnh\s*2\s*món/.test(document.querySelector('.tm-hang-muc')?.textContent ?? ''));
    await p.goto(`${u}/#kho/${pc}`); await p.click('#tm-phu button:has-text("Xóa thư mục")'); await p.click('#hop button:has-text("Xóa thư mục")'); await p.waitForFunction(() => location.hash === '#kho'); assert.equal(Object.values(moi('t5').xep).includes(pc), false); for (const w of [420, 1366]) { await p.setViewportSize({ width: w, height: 800 }); for (const h of ['#kho', '#kho/ntv', '#kho/ntv/nhan_vat']) { await p.goto(`${u}/${h}`); await p.waitForTimeout(250); assert.ok(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth), `${h} tràn ở ${w}`); } } assert.deepEqual(hong, []);
  } finally { await b.close(); await srv.hang.tat(); srv.close(); srv.closeAllConnections?.(); }
});
