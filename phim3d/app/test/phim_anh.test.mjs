// Phim nói tiếng Anh: lựa chọn đi từ trang Làm phim tới lời nhắc, tệp của phim, bản sửa, bản xuất, từng chương phim dài; phim tiếng Việt không đổi. Có bộ giọng tiếng Anh (NTV_GIONG_ANH) thì đo giọng thật.
import test, { after, before } from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { chmodSync, existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const T = path.dirname(fileURLToPath(import.meta.url)), P3 = path.join(T, '..', '..'), GOC = mkdtempSync(path.join(tmpdir(), 'ntv phim anh ')), PY = process.env.NTV_PYTHON || (process.platform === 'win32' ? 'python' : 'python3'), ANH_THAT = process.env.NTV_GIONG_ANH;
delete process.env.NTV_GIONG_ANH; delete process.env.NTV_GIONG; delete process.env.NTV_SO_LUONG;
Object.assign(process.env, { NTV_DU_AN: path.join(GOC, 'd'), NTV_TU_TAO: path.join(GOC, 't'), NTV_KHO_AM: path.join(GOC, 'a'), NTV_KHO_TN: path.join(GOC, 'k'), NTV_COVER: path.join(GOC, 'c'), NTV_MOI_TRUONG: path.join(GOC, 'm'), NTV_BO_CHAY: path.join(GOC, 'bo'), NTV_CLAUDE: path.join(T, 'claude_gia.mjs'), NTV_PYTHON: path.join(T, 've_gia.mjs'), PHIM_MAY_VE: 'CYCLES', NTV_KIEU_VE: 'ky' });
chmodSync(process.env.NTV_PYTHON, 0o755);
let pw; try { pw = createRequire(import.meta.url)('playwright'); } catch { /* không có */ }
const { taoServer, moCong } = await import('../server.mjs'), { docAm, docYeuCau, giayNoi, loiNhac, nhacAnh, tiengAnh } = await import('../kho.mjs'), { nhacVai } = await import('../phim_song.mjs'), { KhoAm } = await import('../am_thanh.mjs'), M = await import('../moi_truong.mjs');
const YC = { prompt: 'Hổ hát và chạy trong rừng', boi_canh: 'rung', chat_luong: 'nhap', dai: 4, nhan_vat: [{ ten: 'ho' }], loi_thoai: [] }, AM = { giong: true, tu_dong: true, chon: [] }, ANH = { ...AM, ngon_ngu: 'en' };
let srv, goc, anh = { co: true, tai_duoc: false }; const caiGoi = [];
const goi = async (d, than) => { const r = await fetch(goc + d, than === undefined ? {} : { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(than) }); return { ma: r.status, j: await r.json().catch(() => null) }; };
const cho = async (f, noi) => { for (let i = 0; i < 700; i++) { const x = await f(); if (x) return x; await new Promise((r) => setTimeout(r, 30)); } throw new Error(`Chờ quá lâu: ${noi}`); };
const viec = (id) => srv.hang.ds.get(id), xong = (id) => cho(() => ['xong', 'loi'].includes(viec(id).trang_thai) && viec(id), `${id} xong`), amCua = (id) => JSON.parse(readFileSync(srv.hang.d(id, 'am_thanh.json'), 'utf8')), nhac = (id) => readFileSync(path.join(process.env.NTV_DU_AN, 'goi.jsonl'), 'utf8').trim().split('\n').map((l) => JSON.parse(l).p).filter((p) => p.includes(id)).at(-1);
before(async () => {
  srv = taoServer({ am: new KhoAm({}), xemMoiTruong: async () => ({ muc: [], san: true }), xemGiong: async () => ({ co: true, ly_do: '', anh }), cai: async () => { caiGoi.push('vi'); }, caiAnh: async (bao) => { caiGoi.push('en'); bao({ buoc: 'Tải giọng đọc tiếng Anh', phan: null }); await new Promise((r) => setTimeout(r, 1500)); anh = { co: true, tai_duoc: false }; } });
  goc = `http://127.0.0.1:${(await moCong(srv, 26000 + (process.pid % 18000))).cong}`; await goi('/api/trang-thai'); await cho(async () => (await goi('/api/trang-thai')).j.giong, 'xem giọng');
});
after(async () => { await srv.hang.tat(); srv.close(); srv.closeAllConnections?.(); try { rmSync(GOC, { recursive: true, force: true, maxRetries: 20, retryDelay: 250 }); } catch { /* Windows còn giữ tệp tạm */ } });

test('không chọn hay chọn tiếng Việt: yêu cầu, lời nhắc, tệp của phim không khác một chữ', () => {
  const y = (am) => ({ ...docYeuCau({ ...YC, am_thanh: am }).yc, id: 'abcdef1' }), cu = y(AM), vi = y({ ...AM, ngon_ngu: 'vi' });
  assert.deepEqual(cu.am_thanh, { giong: true, tu_dong: true, mon: {} }); assert.equal(JSON.stringify(vi), JSON.stringify(cu)); assert.equal(loiNhac(vi), loiNhac(cu));
  assert.doesNotMatch(loiNhac(cu), /TIẾNG ANH|tiếng Anh/); assert.match(loiNhac(cu), /Dùng xong = p\.hat/); assert.equal(nhacAnh(cu), ''); assert.equal(docAm(null, 'x'), undefined);
});

test('chọn tiếng Anh: lời nhắc dặn viết tiếng Anh, giữ câu tự gõ, không hát; mã lạ bị từ chối', () => {
  const v = { ...docYeuCau({ ...YC, am_thanh: ANH, loi_thoai: [{ ai: 'ho', loi: 'Chạy đi nào!' }] }).yc, id: 'abcdef1' }, p = loiNhac(v);
  assert.equal(v.am_thanh.ngon_ngu, 'en'); assert.match(p, /PHIM NÓI TIẾNG ANH/); assert.match(p, /"Chạy đi nào!"/); assert.match(p, /không dùng p\.hat với bai/); assert.doesNotMatch(p, /Dùng xong = p\.hat/); assert.match(p, /trả lời người dùng bằng tiếng Việt/);
  assert.match(nhacVai(v, { chuong: [{ ten: 'A', noi: 'rung', nhan_vat: [{ ten: 'ho' }], viec: 'x', ket: 'y' }] }, { ten: (m) => m }), /PHIM NÓI TIẾNG ANH/);
  for (const x of ['fr', 5, '__proto__', null]) assert.throws(() => docYeuCau({ ...YC, am_thanh: { ...AM, ngon_ngu: x } }), /Ngôn ngữ/);
  assert.equal(docAm({ giong: false, tu_dong: true }, '', v.am_thanh).ngon_ngu, 'en', 'sửa phim không gửi ngôn ngữ thì giữ nguyên'); assert.equal(docAm({ ...AM, ngon_ngu: 'vi' }, '', v.am_thanh).ngon_ngu, undefined);
});

const CAU = ['Hey! Wait for me, you crazy little kitten!', 'Beautiful adventure, tiger... I\'m 42!', 'Everyone jumped, something wanted rules.', 'Hổ, wait!', 'Chạy đi bạn ơi!', 'Bác Hổ ơi, okay nhé!', 'Café time!', '...', 'Grrr — lion & giant', 'Anh em ta đi thôi'];
test('ước giờ nói: máy chủ, trang web và Python đếm tiếng giống nhau', () => {
  assert.deepEqual(tiengAnh('beautiful!'), ['beau', 'ti', 'ful!']); assert.equal(giayNoi(CAU[4], true), giayNoi(CAU[4]), 'câu tiếng Việt trong phim tiếng Anh tính như tiếng Việt'); assert.ok(giayNoi(CAU[1], true) > giayNoi(CAU[1]) + .8);
  const web = readFileSync(path.join(T, '..', 'web', 'js', 'trang_thai.js'), 'utf8'), a = web.indexOf('const CHU_VIET'), b = web.indexOf('/** Phim dài hơn một cảnh'), giayThoai = new Function(`${web.slice(a, b).replace('export const giayThoai', 'const giayThoai')};return giayThoai`)();
  for (const c of CAU) assert.ok(Math.abs(giayThoai([{ loi: c }], true) - giayNoi(c, true)) < 1e-9, c);
  const r = spawnSync(PY, ['-c', `import sys, json; sys.path.insert(0, sys.argv[1]); import giong_noi as G
print(json.dumps([0 if G.cau_viet(c) else sum(any(x.isalnum() for x in t) for w in c.split() for t in G.tieng_anh(w))/4.6+sum(w[-1] in ',.!?…:;' for w in c.split())*.28+.1 for c in json.load(sys.stdin)]))`, path.join(P3, 'nguon')], { encoding: 'utf8', input: JSON.stringify(CAU), env: { ...process.env, PYTHONUTF8: '1' } });
  if (/No module named/.test(r.stderr)) return; JSON.parse(r.stdout).forEach((x, i) => assert.ok(Math.abs((x || giayNoi(CAU[i])) - giayNoi(CAU[i], true)) < 1e-6, CAU[i]));
});

test('lựa chọn đi theo phim: làm mới, sửa lời, chỉ đổi tiếng, xuất nét; chưa có giọng Anh thì không hứa có tiếng', async () => {
  const id = (await goi('/api/viec', { ...YC, am_thanh: ANH })).j.id, v = await xong(id); assert.equal(v.trang_thai, 'xong', v.loi); assert.deepEqual(amCua(id), { giong: true, tu_dong: true, mon: {}, ngon_ngu: 'en' }); assert.match(nhac(id), /PHIM NÓI TIẾNG ANH/); assert.doesNotMatch(nhac(id), /chưa có ai hát thật/, 'không đòi Claude thêm p.hat');
  const sua = (await goi(`/api/viec/${id}/sua`, { yeu_cau: 'cho hổ cười', am_thanh: AM })).j.id; await xong(sua); assert.equal(amCua(sua).ngon_ngu, 'en'); assert.match(nhac(sua), /PHIM NÓI TIẾNG ANH/);
  const tieng = (await goi(`/api/viec/${id}/sua`, { am_thanh: { ...AM, tu_dong: false } })).j.id; await xong(tieng); assert.deepEqual(amCua(tieng), { giong: true, tu_dong: false, mon: {}, ngon_ngu: 'en' });
  const net = (await goi(`/api/viec/${id}/ban-dep`, { chat_luong: 'dep' })).j.id; await xong(net); assert.equal(amCua(net).ngon_ngu, 'en');
  anh = { co: false, tai_duoc: true }; await goi('/api/kiem-tra', {}); await cho(async () => (await goi('/api/trang-thai')).j.giong?.anh.co === false, 'biết chưa có giọng Anh');
  const im = (await goi('/api/viec', { ...YC, am_thanh: ANH })).j.id, viet = (await goi('/api/viec', { ...YC, am_thanh: AM })).j.id; await xong(im); await xong(viet); assert.equal(amCua(im).giong, false); assert.equal(viec(im).phu_de, true); assert.deepEqual(amCua(viet), { giong: true, tu_dong: true, mon: {} });
});

test('phim dài: dàn ý và từng chương đều tiếng Anh', async () => {
  anh = { co: true, tai_duoc: false }; await goi('/api/kiem-tra', {}); await cho(async () => (await goi('/api/trang-thai')).j.giong?.anh.co, 'có giọng Anh');
  const id = (await goi('/api/viec', { ...YC, prompt: 'Hổ đi chơi', dai: 40, am_thanh: ANH })).j.id, c = `${id}c0001`; await cho(() => existsSync(srv.hang.d(c, 'am_thanh.json')) && nhac(c), 'chương 1 được viết');
  assert.equal(amCua(c).ngon_ngu, 'en'); assert.match(nhac(c), /PHIM NÓI TIẾNG ANH/); const dy = readFileSync(path.join(process.env.NTV_DU_AN, 'goi.jsonl'), 'utf8').split('\n').filter((l) => l.includes('dan_y>')).at(-1); assert.match(dy, /PHIM NÓI TIẾNG ANH/); assert.match(dy, /không chương nào có hát/);
  await srv.hang.huy(id);
});

test('bộ giọng tiếng Anh: chỉ nhận khi đủ tệp, báo cho Python, không lẫn với giọng Việt; có ghi công', () => {
  const c = JSON.parse(readFileSync(path.join(P3, 'nguon', 'giong_can.json'), 'utf8')), he = c[process.platform === 'win32' ? 'windows' : 'linux'], d = path.join(GOC, 'm', 'giong_anh'), dat = (ds) => { for (const t of ds) { mkdirSync(path.dirname(path.join(d, t)), { recursive: true }); writeFileSync(path.join(d, t), 'x'); } };
  assert.equal(M.thuMucGiongAnh(), null); dat([...he, ...c.chung.filter((t) => !t.startsWith(c.chung[0]))]); assert.equal(M.thuMucGiongAnh(), null, 'thiếu mô hình tiếng Anh'); dat(c.anh); assert.equal(M.thuMucGiongAnh(), d); assert.equal(M.thuMucGiong(), null); assert.deepEqual([M.envDung().NTV_GIONG_ANH, M.envDung().NTV_GIONG], [d, undefined]);
  const tai = readFileSync(path.join(T, '..', 'tai_giong.py'), 'utf8'), doc = readFileSync(path.join(P3, 'DOC_TRUOC.txt'), 'utf8'); for (const x of [tai, doc]) assert.match(x, /ljspeech-medium[\s\S]*phạm vi công cộng/); assert.ok(c.anh.every((t) => readFileSync(path.join(P3, 'dong_goi.py'), 'utf8').includes(`"${t}"`)));
});

test('trang Làm phim: chọn tiếng Anh, nhớ sau khi tải lại trang, chưa có giọng thì nói rõ và tải được, gửi đúng', pw ? {} : { skip: 'không có playwright' }, async () => {
  const td = await pw.chromium.launch(); try {
    anh = { co: false, tai_duoc: true }; await goi('/api/kiem-tra', {}); await cho(async () => (await goi('/api/trang-thai')).j.giong?.anh.co === false, 'chưa có giọng Anh');
    const p = await (await td.newContext({ viewport: { width: 1366, height: 768 }, reducedMotion: 'reduce' })).newPage(), loi = []; p.on('pageerror', (e) => loi.push(e.message)); const bang = () => p.locator('#bang [data-yt=am]').textContent();
    await p.goto(goc); await p.waitForSelector('#bang [data-yt=am]'); assert.match(await bang(), /Nói tiếng Việt/); await p.click('#chon-kho [data-chon=am]'); assert.equal(await p.locator('#giong-anh').textContent(), '');
    await p.locator('input[name=ngon_ngu][value=en]').check({ force: true }); assert.match(await bang(), /Nói tiếng Anh/); assert.match(await bang(), /Không đọc lời/); assert.match(await p.locator('#o-chon').textContent(), /chưa hát được tiếng Anh/); assert.match(await p.locator('#giong-anh').textContent(), /Máy chưa có giọng đọc tiếng Anh/);
    if (process.env.NTV_ANH_CHUP) await p.screenshot({ path: path.join(process.env.NTV_ANH_CHUP, 'trang_chua_co_giong.png') });
    await p.waitForTimeout(700); await p.reload(); await p.waitForSelector('#bang [data-yt=am]'); assert.match(await bang(), /Nói tiếng Anh/); await p.click('#chon-kho [data-chon=am]');
    await p.locator('#giong-anh button').click(); await p.waitForSelector('#anh-td'); await p.waitForFunction(() => document.querySelector('#giong-anh')?.textContent === '', null, { timeout: 15000 }); assert.deepEqual(caiGoi, ['en']); assert.match(await bang(), /Nói thành tiếng/); assert.match(await p.locator('#o-chon').textContent(), /Tiếng Anh, miệng khớp theo lời/);
    if (process.env.NTV_ANH_CHUP) await p.screenshot({ path: path.join(process.env.NTV_ANH_CHUP, 'trang_da_co_giong.png') });
    await p.fill('#loi-ke', 'Hổ chào mèo'); const gui = p.waitForRequest((r) => r.url().endsWith('/api/viec') && r.method() === 'POST'); await p.click('#lam'); assert.deepEqual((await gui).postDataJSON().am_thanh, { giong: true, tu_dong: true, chon: [], ngon_ngu: 'en' }); assert.deepEqual(loi, []);
  } finally { await td.close(); }
});

test('giọng thật: mỗi loài, tuổi, giới một cao độ; không có giọng Anh thì báo, không sập', () => {
  const r = spawnSync(PY, [path.join(T, 'kiem_giong_anh.py')], { encoding: 'utf8', cwd: GOC, env: { ...process.env, ...(ANH_THAT ? { NTV_GIONG_ANH: ANH_THAT } : {}), NTV_KHO_DEM: 'tat', PYTHONUTF8: '1' } });
  if (/No module named/.test(r.stderr)) return; assert.equal(r.status, 0, r.stdout + r.stderr); console.log(r.stdout.trim());
});
