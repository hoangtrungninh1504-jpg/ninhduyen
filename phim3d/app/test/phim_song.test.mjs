// Phim dài viết nhiều chương cùng lúc: đúng số chương người dùng chọn, máy ít bộ nhớ thì tự giảm, hết lượt hay một chương lỗi thì giữ chương đã xong, hủy hay tắt app giữa chừng rồi làm tiếp được.
import test, { after, before, beforeEach } from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { createRequire } from 'node:module';
import { chmodSync, existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const T = path.dirname(fileURLToPath(import.meta.url)), GOC = mkdtempSync(path.join(tmpdir(), 'ntv phim song ')), PY = path.join(GOC, 'py.mjs'), TD = path.join(T, 'trinh_duyet_gia.mjs');
Object.assign(process.env, { NTV_DU_AN: path.join(GOC, 'du_an'), NTV_TU_TAO: path.join(GOC, 'tu_tao'), NTV_KHO_AM: path.join(GOC, 'kho_am'), NTV_KHO_TN: path.join(GOC, 'kho_tn'), NTV_MOI_TRUONG: path.join(GOC, 'mt'), NTV_CLAUDE: path.join(T, 'claude_gia.mjs'), NTV_PYTHON: PY, PHIM_MAY_VE: 'CYCLES', NTV_KIEU_VE: 'nhanh', NTV_TRINH_DUYET: TD, NTV_DO_PHAN_GIAI: '32x18', NTV_KHONG_MO: '1', NTV_RAM_GB: '32', NTV_RAM_TRONG_GB: '20', NTV_GIA_VIET_MS: '1500' });
delete process.env.NTV_SO_LUONG;
// Bộ dựng hình giả, cùng kiểu với phim_dai.test.mjs: mỗi chương hai cú, một câu nói mang số chương.
writeFileSync(PY, `#!/usr/bin/env node
import { spawnSync } from 'node:child_process'; import { appendFileSync, copyFileSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs'; import path from 'node:path';
const [, viec, canh, a, b, dai, ra] = process.argv.slice(2), d = path.dirname(canh), bao = (x) => console.log('@@NTV ' + JSON.stringify(x)), ghi = (f, x) => writeFileSync(f, JSON.stringify(x));
appendFileSync(path.join(process.env.NTV_DU_AN, 'py.log'), viec + ' ' + path.basename(d) + '\\n');
if (viec === 'tieng') { const n = JSON.parse(readFileSync(canh, 'utf8')).chuong.reduce((t, c) => t + c.khung, 0) / 24, r = spawnSync('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=stereo', '-t', String(n), '-c:a', 'aac', a]); bao({ buoc: 'xong', co: true, nhac_am: [], am_kho: [], thieu_tieng: false }); process.exit(r.status); }
if (viec !== 'nhanh') process.exit(9); if (readFileSync(canh, 'utf8').includes('LOI')) { bao({ loi: 'Dòng 3 của canh.py: hỏng', tai_canh: true }); process.exit(3); }
const c = JSON.parse(readFileSync(path.join(d, 'chuong.json'), 'utf8')); mkdirSync(ra, { recursive: true }); mkdirSync(path.join(d, 'giong_doc'), { recursive: true }); writeFileSync(path.join(d, 'giong_doc', 'noi_a.wav'), c.ma);
ghi(path.join(ra, 'canh.json'), { phien_ban: 1, fps: 24, khung: dai * 24, rong: 1, cao: 1, may: {}, dong: [] }); writeFileSync(path.join(ra, 'canh.bin'), Buffer.alloc(16));
ghi(path.join(d, 'ke_hoach.json'), { lop: [{ kieu: 'noi', tep: 'giong_doc/noi_a.wav', t: 1, den: 2 }], tao: {}, mon: {}, ten: {}, cuoi: [{ ten: 'ho', s: 99, lan: 1.5, toc: 12 }] }); copyFileSync(path.join(d, 'ke_hoach.json'), path.join(ra, 'ke_hoach.json'));
ghi(path.join(ra, 'them.json'), { tieng: [], nhac: [], phan_canh: { bia: 1, cu: [{ tu: 0, den: dai / 2, anh: 1, may: 'Máy chạy theo', co: 'Toàn thân', ai: ['ho'], ke: 'Hổ gầm' }, { tu: dai / 2, den: +dai, anh: dai - 1, may: 'Máy đứng yên', co: 'Cận cảnh', ai: ['ho'] }], loi: [{ tu: 1, den: 2, ai: 'ho', chu: 'Chào ' + c.ma.slice(-1) }] } });
`); chmodSync(PY, 0o755); chmodSync(TD, 0o755);
const S = await import('../phim_song.mjs'), M = await import('../moi_truong.mjs'), { taoServer, moCong } = await import('../server.mjs'), { HangDoi } = await import('../viec.mjs'), { KHOA } = await import('../khoa_nang.mjs');
const can = { skip: !/ ass /.test(spawnSync('ffmpeg', ['-hide_banner', '-filters']).stdout?.toString() ?? '') };
let srv, goc; const YC = { prompt: 'Hổ đi chơi', boi_canh: 'tu_chon', chat_luong: 'nhap', dai: 100, nhan_vat: [], loi_thoai: [], phu_de: false };
const goi = async (d, than) => { const r = await fetch(goc + d, than === undefined ? {} : { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(than) }), b = Buffer.from(await r.arrayBuffer()); let j; try { j = JSON.parse(b); } catch { /* tệp */ } return { ma: r.status, j, b }; };
const viec = (id) => srv.hang.ds.get(id), nhatKy = (f) => { try { return readFileSync(path.join(process.env.NTV_DU_AN, f), 'utf8').trim().split('\n').filter(Boolean); } catch { return []; } }, cl = () => nhatKy('goi.jsonl').map((x) => JSON.parse(x));
const cho = async (f, noi) => { for (let i = 0; i < 3000; i++) { const x = await f(); if (x) return x; await new Promise((r) => setTimeout(r, 20)); } throw new Error(`Chờ quá lâu: ${noi}`); };
const het = (id, ...tt) => cho(() => tt.includes(viec(id).trang_thai) && !srv.hang.dang && viec(id), `${id} tới ${tt}`), tao = async (d) => { const r = await goi('/api/viec', { ...YC, ...d }); assert.equal(r.ma, 201, r.b.toString()); return r.j.id; };
const xong = async (id) => { const v = await het(id, 'xong', 'loi', 'huy', 'gian_doan'); assert.equal(v.trang_thai, 'xong', v.loi); return v; };
const soKhung = (f) => Number(spawnSync('ffmpeg', ['-hide_banner', '-loglevel', 'error', '-i', f, '-map', '0:v', '-f', 'framecrc', '-']).stdout.toString().split('\n').filter((l) => /^\d/.test(l)).length);
/** Nhật ký viết của một phim: nhiều nhất mấy chương cùng lúc, và thứ tự các chương được mở. */
const song = (id, tu = 0) => { let n = 0, dinh = 0; const ds = nhatKy('song.jsonl').slice(tu).map((x) => JSON.parse(x)).filter((x) => x.viec.startsWith(id)).sort((a, b) => a.luc - b.luc || a.mo - b.mo); for (const x of ds) dinh = Math.max(dinh, n += x.mo ? 1 : -1); return { dinh, mo: ds.filter((x) => x.mo).map((x) => +x.viec.slice(-4)), pid: ds.map((x) => x.pid) }; };
const conSong = (pid) => { try { process.kill(pid, 0); return true; } catch { return false; } }, daXong = (id, k) => { const d = srv.hang.d(`${id}c${String(k).padStart(4, '0')}`); return existsSync(path.join(d, 'phim.mp4')) && !!JSON.parse(readFileSync(path.join(d, 'viec.json'))).hau_xong; };
const boDau = (id) => { const f = srv.hang.d(id, 'dan_y.json'); writeFileSync(f, readFileSync(f, 'utf8').replace(/ CHUONG_(LAU|HET)| CANH_LOI_MAI/g, '')); };
/** Phim đủ khung, các chương nằm đúng thứ tự dù viết xong lệch nhau. */
const dungPhim = (id, dai = 100) => { assert.equal(soKhung(srv.hang.d(id, 'phim.mp4')), dai * 24); assert.deepEqual(JSON.parse(readFileSync(srv.hang.d(id, 'phan_canh.json'))).loi.map((l) => l.chu), Array.from({ length: dai / 20 }, (_, i) => `Chào ${i + 1}`)); };
const mo = async () => { srv = taoServer({ hang: new HangDoi(), xemMoiTruong: async () => ({ muc: [], san: true }) }); goc = `http://127.0.0.1:${(await moCong(srv, 24000 + (process.pid % 18000))).cong}`; };
const dong = async () => { await srv.hang.tat(); srv.close(); srv.closeAllConnections?.(); };
before(mo); beforeEach(() => { KHOA.gb = 32; process.env.NTV_RAM_TRONG_GB = '20'; }); after(async () => { await dong(); try { rmSync(GOC, { recursive: true, force: true, maxRetries: 20, retryDelay: 250 }); } catch { /* Windows còn giữ tệp tạm */ } });

test('mặc định 3 chương, chọn được 1 tới 5, nhớ qua lần mở sau và không làm mất kiểu vẽ', async () => {
  assert.equal(M.soLuong(), 3); assert.deepEqual((await goi('/api/trang-thai')).j.so_luong, { chon: 3, may: 5, gb: 32 });
  for (const so of [0, 6, 2.5, '3', null, -1]) assert.equal((await goi('/api/so-luong', { so })).ma, 400, String(so)); assert.equal(M.soLuong(), 3);
  await M.datKieuVe('nhanh'); for (const so of [1, 2, 4, 5]) { assert.equal((await goi('/api/so-luong', { so })).ma, 200); assert.equal(M.soLuong(), so); }
  await M.datKieuVe('ky'); assert.equal(M.soLuong(), 5, 'đổi kiểu vẽ không mất số chương'); await M.datKieuVe('nhanh'); await goi('/api/so-luong', { so: 3 }); assert.equal((await goi('/api/trang-thai')).j.so_luong.chon, 3);
});

test('số chương theo bộ nhớ máy, chia khối theo nơi, ước giờ', () => {
  assert.deepEqual([8, 12, 14, 16, 22, 24, 31, 32, 64].map((g) => S.luongTheoRam(g)), [1, 1, 4, 4, 5, 5, 5, 5, 5]); assert.deepEqual([14, 24, 32].map((g) => S.luongTheoRam(g, 3840 * 2160)), [3, 4, 5], 'vẽ 4K thì bớt một');
  const cu = process.env.NTV_RAM_TRONG_GB; process.env.NTV_RAM_TRONG_GB = '6'; try { assert.deepEqual([0, 1, 2].map((k) => S.duRam(k)), [true, true, process.platform === 'darwin'], 'còn 6 GB mà hai chương vừa mở: chưa mở thêm'); } finally { process.env.NTV_RAM_TRONG_GB = cu; }
  const c = (noi, vao, noi_them) => ({ noi, vao, noi_them }), ds = [c('a', 'cat'), c('a', 'cat'), c('a', 'den'), c('b', 'cat', ['a']), c('a', 'cat')]; assert.deepEqual(S.chiaKhoi(ds), [[0, 1], [2], [3, 4]]);
  const k = [[{ viet: 100, ve: 10 }], [{ viet: 100, ve: 10 }], [{ viet: 100, ve: 10 }]]; assert.equal(S.uocSong(k, 1), 310); assert.equal(S.uocSong(k, 3), 130);
});

test('phim 5 chương: viết đúng 3 chương cùng lúc, phim đủ khung và đúng thứ tự, mỗi chương chỉ viết một lần', can, async () => {
  const id = await tao(), thay = new Set(), k = setInterval(() => { const b = viec(id)?.buoc; if (b) thay.add(b); }, 15); let v; try { v = await xong(id); } finally { clearInterval(k); } const s = song(id);
  assert.equal(s.dinh, 3); assert.deepEqual([...s.mo].sort(), [1, 2, 3, 4, 5]); dungPhim(id); assert.equal(v.chuong.xong, 5); assert.equal(v.chuong.dang, undefined); assert.ok([...thay].some((b) => /^Claude đang viết chương 1, 2 và 3/.test(b)), [...thay].join('|'));
  const g = cl().filter((x) => x.p.includes(id) || /<(bang_vai|soi_phim)>/.test(x.p)), viet = g.filter((x) => x.p.includes(`Mã việc: ${id}c`)); assert.equal(g.filter((x) => x.p.includes('<bang_vai>')).length, 1); assert.equal(g.filter((x) => x.p.includes('<soi_phim>')).length, 1);
  assert.ok(viet.every((x) => /BẢNG CHUNG CẢ PHIM/.test(x.p) && /xưng tớ, gọi cậu/.test(x.p))); assert.match(viet.find((x) => x.p.includes(`${id}c0002`)).p, /đang được viết cùng lúc nên chưa có mã/);
});

test('chọn 1 thì viết lần lượt; chọn 5 thì đủ 5', can, async () => {
  for (const so of [1, 5]) { await goi('/api/so-luong', { so }); KHOA.gb = 64; process.env.NTV_VIET_TRUOC = '0'; try { const id = await tao(); await xong(id); assert.equal(song(id).dinh, so); dungPhim(id); } finally { delete process.env.NTV_VIET_TRUOC; await goi('/api/so-luong', { so: 3 }); } }
});

test('máy ít bộ nhớ thì tự giảm; lúc đầy bộ nhớ thì chưa mở thêm chương và nói rõ', can, async () => {
  await goi('/api/so-luong', { so: 5 }); process.env.NTV_VIET_TRUOC = '0'; try { for (const [gb, n] of [[8, 1], [16, 4]]) { KHOA.gb = gb; const id = await tao(); await xong(id); assert.equal(song(id).dinh, n, `máy ${gb} GB`); dungPhim(id); } } finally { delete process.env.NTV_VIET_TRUOC; await goi('/api/so-luong', { so: 3 }); }
  KHOA.gb = 32; process.env.NTV_RAM_TRONG_GB = '1'; if (process.platform === 'darwin') return;
  const id = await tao({ dai: 60 }); await cho(() => /đầy bộ nhớ nên tạm chưa mở thêm/.test(viec(id).buoc), 'câu báo đầy bộ nhớ'); await cho(() => song(id).mo.length, 'chương đầu'); await new Promise((r) => setTimeout(r, 900)); assert.equal(song(id).dinh, 1); process.env.NTV_RAM_TRONG_GB = '20'; await xong(id); dungPhim(id, 60);
});

test('hết lượt Claude ở chương 2: chương đang làm vẫn xong và được giữ, không mở chương mới; làm tiếp chỉ viết phần thiếu', can, async () => {
  const id = await tao({ prompt: 'HAI_HET' }), v = await het(id, 'loi', 'xong'); assert.equal(v.trang_thai, 'loi'); assert.equal(v.ma_loi, 'het_luot', v.loi); assert.ok(daXong(id, 1) && daXong(id, 3)); assert.deepEqual([...song(id).mo].sort(), [1, 3], 'hết lượt thì thôi mở chương 4, 5'); assert.equal(v.chuong.xong, 2);
  const luc = statSync(srv.hang.d(`${id}c0001`, 'phim.mp4')).mtimeMs, n = nhatKy('song.jsonl').length, c = cl().length; boDau(id); assert.equal((await goi(`/api/viec/${id}/lam-lai`, {})).ma, 200); await xong(id); dungPhim(id);
  assert.deepEqual([...song(id, n).mo].sort(), [2, 4, 5]); assert.equal(statSync(srv.hang.d(`${id}c0001`, 'phim.mp4')).mtimeMs, luc, 'chương 1 không vẽ lại'); assert.ok(!cl().slice(c).some((x) => /<(dan_y|bang_vai)>/.test(x.p)), 'dàn ý và bảng chung giữ nguyên');
});

test('một chương lỗi: Claude sửa một lần vẫn hỏng thì báo đúng chương, giữ các chương kia, làm tiếp được', can, async () => {
  const id = await tao({ prompt: 'HONG_HAI' }), v = await het(id, 'loi', 'xong'); assert.match(v.loi, /^Chương 2 \(C2\): Dòng 3/); assert.equal(v.ma_loi, 'canh'); assert.ok(daXong(id, 1) && daXong(id, 3)); assert.ok(!daXong(id, 2));
  const truoc = [1, 2, 3, 4, 5].filter((k) => daXong(id, k)), n = nhatKy('song.jsonl').length; boDau(id); await goi(`/api/viec/${id}/lam-lai`, {}); await xong(id); dungPhim(id); assert.ok(!song(id, n).mo.some((k) => truoc.includes(k)), 'chương đã xong không viết lại');
});

test('hủy lúc ba chương đang viết: mọi tiến trình Claude dừng ngay; làm tiếp ra đủ phim', can, async () => {
  const id = await tao({ prompt: 'HAI_LAU' }); await cho(() => daXong(id, 1) && daXong(id, 3) && viec(id).chuong.dang?.some((x) => x.so === 2 && x.viet), 'chương 1, 3 xong, chương 2 còn viết'); await cho(() => song(id).mo.includes(4) && viec(id).chuong.dang.length >= 2, 'mở thêm chương 4');
  const t0 = Date.now(); assert.equal((await goi(`/api/viec/${id}/huy`, {})).ma, 200); await het(id, 'huy'); assert.ok(Date.now() - t0 < 5000, `${Date.now() - t0} ms`); for (const p of song(id).pid) await cho(() => !conSong(p), 'Claude đã dừng');
  assert.match(viec(id).buoc, /hủy/i); const n = nhatKy('song.jsonl').length, truoc = [1, 2, 3, 4, 5].filter((k) => daXong(id, k)); boDau(id); await goi(`/api/viec/${id}/lam-lai`, {}); await xong(id); dungPhim(id); assert.ok(!song(id, n).mo.some((k) => truoc.includes(k)));
});

test('tắt app lúc đang viết cùng lúc: mở lại thì phim gián đoạn, làm tiếp không viết lại chương đã xong', can, async () => {
  const id = await tao({ prompt: 'HAI_LAU' }); await cho(() => daXong(id, 1), 'chương 1 xong'); const t0 = Date.now(); await dong(); assert.ok(Date.now() - t0 < 6000); for (const p of song(id).pid) await cho(() => !conSong(p), 'Claude đã dừng');
  await mo(); assert.equal(viec(id).trang_thai, 'gian_doan'); const truoc = [1, 2, 3, 4, 5].filter((k) => daXong(id, k)), n = nhatKy('song.jsonl').length; boDau(id); await goi(`/api/viec/${id}/lam-lai`, {}); await xong(id); dungPhim(id); assert.ok(!song(id, n).mo.some((k) => truoc.includes(k)));
});

test('duyệt phân cảnh trước khi vẽ: bảng đủ mọi chương, bấm vẽ không gọi lại Claude', can, async () => {
  const id = await tao({ duyet: true, dai: 60 }), v = await het(id, 'duyet', 'loi'); assert.equal(v.trang_thai, 'duyet', v.loi); assert.equal(song(id).dinh, 3); assert.equal((await goi(`/api/viec/${id}/phan-canh`)).j.cu.length, 6); assert.ok(!daXong(id, 1)); const c = cl().length; await goi(`/api/viec/${id}/ve`, {}); await xong(id); assert.equal(cl().length, c); dungPhim(id, 60);
});

test('lượt soi cả phim: chỉ sửa chương được nêu; sửa hỏng thì giữ bản trước, phim vẫn ra', can, async () => {
  process.env.NTV_GIA_SOI = 'Đổi trò ở giữa chương.'; try {
    const id = await tao({ dai: 60 }); await xong(id); dungPhim(id, 60); assert.deepEqual([...song(id).mo].sort(), [1, 2, 2, 3]); assert.match(readFileSync(srv.hang.d(`${id}c0002`, 'canh.py'), 'utf8'), /bản sửa/); const c = JSON.parse(readFileSync(srv.hang.d(`${id}c0002`, 'viec.json'))); assert.equal(c.sua_soi, undefined); assert.ok(!existsSync(srv.hang.d(`${id}c0002`, 'canh_truoc_soi.py')));
    process.env.NTV_GIA_SOI = 'KHONG_VIET'; const b = await tao({ dai: 60 }); await xong(b); dungPhim(b, 60); assert.doesNotMatch(readFileSync(srv.hang.d(`${b}c0002`, 'canh.py'), 'utf8'), /bản sửa/);
  } finally { delete process.env.NTV_GIA_SOI; }
});

test('màu nhân vật lệch bảng chung thì máy tự thấy; bảng thiếu người, màu sai kiểu thì bắt Claude trả lời lại', () => {
  const ds = [{ nhan_vat: [{ ten: 'gio' }], dien_vien: ['be_na'] }], doc = (vai) => S.docVai(JSON.stringify({ vai }), ds), b = doc([{ ma: 'gio', mau: '#D8262C' }, { ma: 'be_na', doi: { mau_ao: '#3fa7ff', tuoi: 5, la: 1 } }]);
  assert.deepEqual(b.vai.map((x) => [x.ma, x.mau, x.doi]), [['gio', '#d8262c', undefined], ['be_na', undefined, { tuoi: 5, mau_ao: '#3fa7ff' }]].map(([m, a, d]) => [m, a, d && { mau_ao: d.mau_ao, tuoi: d.tuoi }])); assert.throws(() => doc([{ ma: 'gio' }]), /còn thiếu: "be_na"/); assert.throws(() => doc([{ ma: 'gio', mau: 'đỏ' }, { ma: 'be_na' }]), /mã màu/);
  const lech = (ma) => S.lechVai(b, ds[0], ma).map((x) => x.ma); assert.deepEqual(lech("p.them('gio', s=1, mau='#d8262c')\np.dien_vien({'mau': 'be_na', 'mau_ao': '#3fa7ff', 'tuoi': 5}, 1)"), []); assert.deepEqual(lech("p.them('gio', s=1)\np.dien_vien('be_na', 1)"), ['gio', 'be_na']); assert.deepEqual(lech("x = mau_xe\np.them('gio', mau=x)"), [], 'màu qua biến thì không đoán');
});

let pw; try { pw = createRequire(import.meta.url)('playwright'); } catch { /* không có */ }
test('Cài đặt: bấm chọn số chương, máy ít bộ nhớ thì nói rõ; màn Đang vẽ kể từng chương đang làm', { skip: pw ? false : 'cần Playwright' }, async () => {
  const id = '20260101000000song01', v = { id, prompt: 'Hổ', tieu_de: 'Hổ đi chơi', boi_canh: 'rung', nhan_vat: [], loi_thoai: [], chat_luong: 'nhap', ti_le: 'ngang', dai: 60, tao_luc: Date.now(), xep_luc: 1, bat_dau: Date.now() - 5000, trang_thai: 'claude', buoc: 'Claude đang viết chương 1 và 2', chuong: { tong: 3, xong: 0, nay: 1, ten: 'Mở đầu', dang: [{ so: 1, ten: 'Mở đầu', viet: true, buoc: 'Claude đang viết cảnh' }, { so: 2, ten: 'Lên phố', viet: true, buoc: '' }] } };
  const b = await pw.chromium.launch(), p = await b.newPage({ viewport: { width: 1280, height: 860 } }), hong = []; p.on('pageerror', (e) => hong.push(e.message));
  try {
    KHOA.gb = 16; await p.goto(`${goc}/#cai-dat`); await p.waitForSelector('#cd-luong'); assert.equal(await p.$eval('#cd-luong input:checked', (x) => x.value), '3'); assert.doesNotMatch(await p.textContent('#cd-luong'), /Máy có/, 'máy 16 GB chạy đủ 3 chương'); await p.click('#cd-luong label:nth-child(5)'); await cho(() => M.soLuong() === 5, 'lưu 5 chương'); assert.match(await p.textContent('#cd-luong'), /Máy có 16 GB bộ nhớ nên app chỉ chạy tối đa 4 chương cùng lúc/);
    await p.click('#cd-luong label:nth-child(1)'); await cho(() => M.soLuong() === 1, 'lưu lựa chọn'); assert.match(await p.textContent('#cd-luong'), /Viết lần lượt từng chương/); if (process.env.NTV_ANH) { await p.locator('#cd-luong').scrollIntoViewIfNeeded(); await p.screenshot({ path: path.join(process.env.NTV_ANH, 'so_luong.png') }); }
    mkdirSync(srv.hang.d(id), { recursive: true }); srv.hang.ds.set(id, v); await p.goto(`${goc}/#dang-ve/${id}`); await p.waitForFunction(() => /Chương 1 “Mở đầu”: Claude đang viết cảnh/.test(document.querySelector('#ve-so')?.textContent) && /Chương 2 “Lên phố”: Đang gọi Claude/.test(document.querySelector('#ve-so').textContent), null, { timeout: 9000 }); if (process.env.NTV_ANH) await p.screenshot({ path: path.join(process.env.NTV_ANH, 'dang_song.png') }); assert.deepEqual(hong, []);
  } finally { srv.hang.ds.delete(id); await M.datSoLuong(3); await b.close(); }
});
