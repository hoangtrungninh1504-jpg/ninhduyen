// Mục Card đồ họa: chọn card phải kiểm bằng tên card trình duyệt thật sự dùng; card thiếu bộ nhớ hay hỏng thì giảm mức, báo rõ; đo tốc độ; trang Cài đặt.
import test, { after } from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { createRequire } from 'node:module';
import { chmodSync, existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const T = path.dirname(fileURLToPath(import.meta.url)), GOC = mkdtempSync(path.join(tmpdir(), 'ntv card ')), GIA = path.join(T, 'trinh_duyet_gia.mjs'), LOG = path.join(GOC, 'log.jsonl'), WEB = path.join(GOC, 'web3d'), CANH = path.join(GOC, 'canh'), MT = path.join(GOC, 'mt'), PY = process.env.NTV_PYTHON ?? 'python3';
Object.assign(process.env, { NTV_DU_AN: path.join(GOC, 'du_an'), NTV_TU_TAO: path.join(GOC, 'tt'), NTV_KHO_AM: path.join(GOC, 'am'), NTV_KHO_TN: path.join(GOC, 'tn'), NTV_COVER: path.join(GOC, 'cover'), NTV_MOI_TRUONG: MT, NTV_PYTHON: path.join(T, 've_gia.mjs'), NTV_CLAUDE: path.join(T, 'claude_gia.mjs'), NTV_TRINH_DUYET: GIA, NTV_WEB3D: WEB, NTV_GIA_LOG: LOG });
for (const d of [WEB, CANH, MT]) mkdirSync(d); writeFileSync(path.join(WEB, 've.html'), '<!DOCTYPE html><html><head></head><body></body></html>'); chmodSync(process.env.NTV_PYTHON, 0o755);
writeFileSync(path.join(CANH, 'canh.json'), JSON.stringify({ phien_ban: 1, fps: 24, khung: 48, rong: 1, cao: 1, may: {}, dong: [] })); writeFileSync(path.join(CANH, 'canh.bin'), Buffer.alloc(64));
const C = await import('../card.mjs'), V = await import('../ve_nhanh.mjs'), { taoServer, moCong } = await import('../server.mjs');
const coFf = spawnSync('ffmpeg', ['-version']).status === 0, can = { skip: coFf ? false : 'máy không có ffmpeg' }, tep = path.join(MT, 'card.json'), doc = () => JSON.parse(readFileSync(tep, 'utf8')), dat = (x) => writeFileSync(tep, JSON.stringify(x));
const INTEL = { ma: '8086_9a49_1', ten: 'Intel(R) Iris(R) Xe Graphics', hang: 0x8086, thiet_bi: 0x9a49, bo_nho: 134217728, luid: [0, 70001] }, NV = { ma: '10de_2504_1', ten: 'NVIDIA GeForce RTX 3060', hang: 0x10de, thiet_bi: 0x2504, bo_nho: 12 * 2 ** 30, luid: [-1, 4000000001] };
const CHUOI = { [INTEL.ma]: 'ANGLE (Intel, Intel(R) Iris(R) Xe Graphics (0x00009A49) Direct3D11 vs_5_0 ps_5_0, D3D11)', [NV.ma]: 'ANGLE (NVIDIA, NVIDIA GeForce RTX 3060 (0x00002504) Direct3D11 vs_5_0 ps_5_0, D3D11)', cpu: 'ANGLE (Google, Vulkan 1.3.0 (SwiftShader Device (Subzero) (0x0000C0DE)), SwiftShader driver)' };
const nhatKy = () => (existsSync(LOG) ? readFileSync(LOG, 'utf8').trim().split('\n').map((l) => JSON.parse(l)) : []), gia = async (k, f) => { process.env.NTV_GIA = k; try { return await f(); } finally { delete process.env.NTV_GIA; } };
const ve = (them = {}) => V.veNhanh({ thuMucCanh: CANH, tepRa: path.join(GOC, 'ra.mp4'), rong: 64, cao: 36, tong: 48, ...them });
after(() => { try { rmSync(GOC, { recursive: true, force: true, maxRetries: 20, retryDelay: 250 }); } catch { /* Windows còn giữ tệp */ } });

test('nhận ra card: ưu tiên mã thiết bị, không có thì so tên', () => {
  assert.ok(C.laCard(CHUOI[NV.ma], NV) && !C.laCard(CHUOI[NV.ma], INTEL) && C.laCard(CHUOI[INTEL.ma], INTEL) && !C.laCard(CHUOI.cpu, NV) && !C.laCard('', NV));
  assert.ok(C.laCard('ANGLE (NVIDIA Corporation, NVIDIA GeForce RTX 3060/PCIe/SSE2, OpenGL 4.5.0)', NV) && !C.laCard('ANGLE (NVIDIA Corporation, NVIDIA GeForce RTX 4070/PCIe/SSE2, OpenGL 4.5.0)', NV));
});

test('tham số mở trình duyệt: LUID có dấu, bỏ tham số trái ý, địa chỉ luôn ở cuối', () => {
  const ts = (k, c) => V.thamSoTrinhDuyet({ tep: 'msedge.exe', hoSo: 'h', url: 'http://u', nen: 'win32', goc: false, cach: k && C.raThamSo(k, c) }), l = ts('luid', NV), p = ts('cpu'), t = ts('tiet_kiem', INTEL);
  assert.ok(l.includes('--use-adapter-luid=-1,4000000001') && l.includes('--use-angle=d3d11') && !l.includes('--force_high_performance_gpu')); assert.ok(p.includes('--use-angle=swiftshader') && !p.includes('--use-angle=d3d11')); assert.ok(t.includes('--force_low_power_gpu') && !t.includes('--force_high_performance_gpu'));
  for (const x of [l, p, t]) assert.equal(x.at(-1), 'http://u'); assert.deepEqual(ts(null), ts('manh', NV)); assert.deepEqual(C.cacCach(NV, { nen: 'win32' }).map((x) => x.kieu), ['luid', 'manh', 'tiet_kiem']);
  assert.deepEqual(C.raThamSo('prime', { pci: '0000:01:00.0' }).env, { DRI_PRIME: 'pci-0000_01_00_0' });
});

/** Trình duyệt giả có hai card: nghe: những cách nó chịu nghe; mặc định vẽ bằng Intel. */
const may = (nghe, ds = [INTEL, NV]) => new C.Card({ nen: 'win32', ds: async () => ds, trinhDuyet: () => ['edge', 'chrome'], mo: async ({ trinhDuyet, cach }) => {
  const t = (cach.them ?? []).join(); let c = INTEL.ma; if (trinhDuyet === 'edge' && nghe.includes('hong_edge')) throw new Error('không mở được');
  if (/swiftshader/.test(t)) c = 'cpu'; else if (/luid/.test(t) && nghe.includes('luid')) c = ds.find((x) => t.endsWith(x.luid.join())).ma; else if (!t && nghe.includes('manh')) c = NV.ma; return { chuoi: CHUOI[c], mayVe: V.tenCard(CHUOI[c]), phanMem: c === 'cpu' };
} });
const chonXong = async (m, ma) => { await m.chon(ma); await m.viec?.xong; return m.xem(); };

test('chọn card: chỉ nhớ cách đã làm trình duyệt đổi card thật; không được thì nói rõ và giữ lựa chọn cũ', async () => {
  rmSync(tep, { force: true }); let x = await chonXong(may(['luid']), NV.ma); assert.deepEqual([x.chon.ma, x.loi, doc().chon.kieu, doc().chon.trinh_duyet], [NV.ma, null, 'luid', 'edge']);
  x = await chonXong(may(['manh', 'hong_edge']), NV.ma); assert.deepEqual([doc().chon.kieu, doc().chon.trinh_duyet], ['manh', 'chrome']);
  await chonXong(may([]), 'cpu'); assert.equal(doc().chon.ma, 'cpu');
  x = await chonXong(may([]), NV.ma); assert.match(x.loi, /Chưa chuyển được sang NVIDIA GeForce RTX 3060.*vẫn vẽ bằng Intel/); assert.equal(x.chon.ma, 'cpu', 'giữ lựa chọn cũ'); assert.ok(x.ds.find((c) => c.ma === NV.ma).hong);
  await assert.rejects(may([]).chon('../x'), /Không thấy card/); x = await chonXong(may([]), 'tu_dong'); assert.equal(x.chon, null);
  const ban = new C.Card({ hang: { dang: {} }, ds: async () => [NV], trinhDuyet: () => ['edge'], mo: async () => ({}) }); await assert.rejects(ban.chon(NV.ma), /đang làm phim/);
});

test('card thiếu bộ nhớ: vẽ nhẹ dần tới khi được, báo lời thường, lần sau bắt đầu luôn ở mức đó', can, async () => {
  rmSync(tep, { force: true }); let n = nhatKy().length, r = await gia('het_nho', () => ve()); assert.deepEqual([r.muc, nhatKy().length - n], [2, 3]); assert.match(r.baoCard, /không đủ bộ nhớ.*mức nhẹ.*độ nét thấp hơn/);
  n = nhatKy().length; r = await gia('het_nho', () => ve()); assert.deepEqual([r.muc, nhatKy().length - n], [2, 1], 'không hỏng lại'); assert.match(r.baoCard, /không đủ bộ nhớ/);
  r = await ve({ rong: 32, cao: 18 }); assert.deepEqual([r.muc, r.baoCard], [0, ''], 'cỡ nhỏ hơn thì vẽ đủ chi tiết');
});

test('card hỏng hẳn: chuyển sang bộ xử lý thay vì bỏ phim; chọn bộ xử lý thì vẽ thẳng, không báo lỗi', can, async () => {
  rmSync(tep, { force: true }); const r = await gia('card_hong', () => ve()); assert.equal(r.phanMem, true); assert.match(r.baoCard, /Card đồ họa bị lỗi.*bộ xử lý/); assert.ok(nhatKy().at(-1).ts.includes('--use-angle=swiftshader'));
  dat({ chon: { ma: 'cpu', ten: 'bộ xử lý', kieu: 'cpu' } }); const n = nhatKy().length, c = await gia('card_hong', () => ve()); assert.deepEqual([c.phanMem, c.baoCard], [true, '']); const mo = nhatKy().slice(n); assert.equal(mo.length, c.soDo.so_trinh_duyet ?? 1, 'không lần nào hỏng phải mở lại'); assert.ok(mo.every((x) => x.ts.includes('--use-angle=swiftshader'))); rmSync(tep);
});

test('card đã chọn nay không còn: vẽ bằng card khác và nói rõ', can, async () => {
  dat({ chon: { ma: 'ffff_1_1', ten: 'Card Cũ', kieu: 'luid' } }); const r = await ve(); assert.match(r.baoCard, /Không thấy card Card Cũ.*AMD Radeon 780M/); rmSync(tep);
});

test('ước thời gian và độ nét nên dùng', () => {
  const d = (nho, lon, them = {}) => ({ dung: 30, mo: 5, nho: { diem: 640 * 360, khung: nho }, lon: { diem: 1920 * 1080, khung: lon }, ...them });
  assert.equal(C.uocGiay(d(.01, .05), 1920, 1080), 35 + 360 * .05); assert.ok(C.uocGiay(d(.01, .05), 3840, 2160) >= 35 + 360 * .2 - 1e-6); assert.ok(C.uocGiay(d(.05, .04), 1280, 720) > 0);
  assert.equal(C.nenDung(d(.01, .05)).nen, '4k'); assert.equal(C.nenDung(d(.1, .6)).nen, 'dep'); assert.equal(C.nenDung(d(.57, 1.14, { phan_mem: true })).nen, 'nhap');
});

test('đo tốc độ: dừng sớm khi đủ số liệu, ghi lại; có phim bắt đầu thì thôi', async () => {
  rmSync(tep, { force: true }); const hang = {}, ve2 = (cham, sau) => async ({ rong, baoMay, baoKhung, tinHieu }) => { baoMay({ mayVe: 'RTX', phanMem: false }); for (let i = 1; i <= 40; i++) { if (tinHieu.aborted) throw new Error('Đã hủy'); await new Promise((r) => setTimeout(r, rong > 700 ? cham * 2 : cham)); baoKhung(i); sau?.(i); } return { muc: 0 }; };
  const moi = (v) => new C.Card({ hang, ds: async () => [], ve: v, dungCanh: async () => ({ thuMuc: GOC, coSan: false }) }); writeFileSync(path.join(WEB, 've.js'), '');
  let m = moi(ve2(5)); m.doToc(); await m.viec.xong; let x = await m.xem(); assert.equal(x.loi, null); assert.ok(x.toc.lon.khung > x.toc.nho.khung && x.toc.uoc.dep > 0 && x.toc.nen); assert.equal(x.toc.may, 'RTX');
  rmSync(tep); m = moi(ve2(5, (i) => { if (i === 5) hang.dang = {}; })); m.doToc(); await m.viec.xong; x = await m.xem(); assert.match(x.loi, /Có phim bắt đầu làm/); assert.equal(x.toc, null);
});

test('liệt kê card của máy này: chạy được, đúng dạng', { skip: spawnSync(PY, ['-c', '1']).status === 0 ? false : 'không có python' }, () => {
  const r = spawnSync(PY, [path.join(T, '..', 'do_card.py')], { encoding: 'utf8' }); assert.equal(r.status, 0, r.stderr); const ds = JSON.parse(/^@@CARD (.*)$/m.exec(r.stdout)[1]); console.log('Card của máy thử:', JSON.stringify(ds));
  if (process.platform === 'win32') assert.ok(ds.length, 'Windows luôn có ít nhất card cơ bản'); for (const c of ds) { assert.ok(c.ten && Number.isInteger(c.hang) && Number.isInteger(c.thiet_bi)); if (process.platform === 'win32') assert.ok(c.luid.length === 2 && c.luid.every(Number.isInteger)); }
});

let pw; try { pw = createRequire(import.meta.url)('playwright'); } catch { /* không có */ }
test('trang Cài đặt: chọn card, đo, báo lỗi, màn hẹp không tràn', { skip: pw ? false : 'cần Playwright' }, async () => {
  const srv = taoServer({ xemMoiTruong: async () => ({ muc: [], san: true, card: 'NVIDIA GeForce RTX 3060', ve_nhanh: true, kieu_ve: 'nhanh' }), xemGiong: async () => ({ co: true }) }), u = `http://127.0.0.1:${(await moCong(srv, 27000 + (process.pid % 9000))).cong}`, b = await pw.chromium.launch(), gui = [], loi = [];
  let d = { win: true, ds: [INTEL, NV].map(({ ma, ten, bo_nho, hang }) => ({ ma, ten, hang: hang === 0x10de ? 'NVIDIA' : 'Intel', bo_nho })), chon: null, yeu: false, toc: null, viec: null, loi: null };
  try { await Promise.all([['sang', 1366], ['toi', 1366], ['sang', 390]].map(async ([nen, w]) => {
    const c = await b.newContext({ viewport: { width: w, height: 900 } }); await c.addInitScript((n) => localStorage.setItem('ntv-nen', n), nen); const p = await c.newPage(); p.setDefaultTimeout(10000); p.on('pageerror', (e) => loi.push(String(e))); let x = structuredClone(d);
    await p.route('**/api/card', (r) => r.fulfill({ json: x })); await p.route('**/api/card/*', (r) => { const v = r.request().url().split('/').at(-1); gui.push([v, r.request().postDataJSON()]); if (v === 'chon') x = { ...x, loi: 'Chưa chuyển được sang NVIDIA GeForce RTX 3060: đã thử mọi cách nhưng trình duyệt vẫn vẽ bằng Intel(R) Iris(R) Xe Graphics. App giữ lựa chọn cũ.', ds: x.ds.map((y) => (y.ma === NV.ma ? { ...y, hong: true } : y)) }; else x = { ...x, loi: null, viec: { kieu: 'do', buoc: 'Đang vẽ thử 1080p', phan: .6 } }; r.fulfill({ status: 202, json: { ok: true } }); });
    const chup = async (t) => { if (process.env.CHUP) await p.locator('#cd-card').screenshot({ path: `${process.env.CHUP}/card-${nen}-${w}-${t}.png` }); assert.ok(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth), `tràn ${w}`); };
    await p.goto(`${u}/#cai-dat`); await p.waitForSelector('#cd-card >> text=NVIDIA GeForce RTX 3060, >> visible=true').catch(() => {}); await p.waitForSelector('.card-o >> nth=3'); await chup('dau');
    await p.click(`.card-o:has-text("RTX 3060")`); await p.waitForSelector('#cd-card .loi-khoi:has-text("Chưa chuyển được")'); assert.ok(await p.isChecked('#cd-card input[value=tu_dong]'), 'giữ lựa chọn cũ'); await p.click('text=Tự chọn trong Windows'); await chup('loi');
    await p.click('#card-do'); await p.waitForSelector('#card-thanh'); await chup('do'); x = { ...x, viec: null, toc: { luc: Date.now(), may: NV.ten, phan_mem: false, uoc: { nhap: 40, dep: 130, '2k': 220, '4k': 460 }, nen: '2k' } }; await p.waitForSelector('.card-lon:has-text("khoảng 2 phút")'); assert.match(await p.textContent('.card-toc .nen'), /2K.*Nên dùng/); await chup('xong'); await c.close();
  })); } finally { await b.close(); await srv.hang.tat(); srv.close(); srv.closeAllConnections(); }
  assert.deepEqual(loi, []); assert.ok(gui.some(([v, x]) => v === 'chon' && x.ma === NV.ma) && gui.some(([v]) => v === 'do'));
});
