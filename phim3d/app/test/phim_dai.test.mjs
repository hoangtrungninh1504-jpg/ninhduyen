// Phim dài: dàn ý, chương, làm tiếp từ chỗ dở, sửa đúng chương, nối lại đủ khung. Phần vẽ, tiếng dùng đồ giả; nối phim bằng ffmpeg thật.
import test, { after, before } from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { chmodSync, existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const T = path.dirname(fileURLToPath(import.meta.url)), GOC = mkdtempSync(path.join(tmpdir(), 'ntv phim dài % ')), PY = path.join(GOC, 'py.mjs'), TD = path.join(T, 'trinh_duyet_gia.mjs');
Object.assign(process.env, { NTV_DU_AN: path.join(GOC, 'du_an'), NTV_TU_TAO: path.join(GOC, 'tu_tao'), NTV_KHO_AM: path.join(GOC, 'kho_am'), NTV_KHO_TN: path.join(GOC, 'kho_tn'), NTV_MOI_TRUONG: path.join(GOC, 'mt'), NTV_CLAUDE: path.join(T, 'claude_gia.mjs'), NTV_PYTHON: PY, PHIM_MAY_VE: 'CYCLES', NTV_KIEU_VE: 'nhanh', NTV_TRINH_DUYET: TD, NTV_DO_PHAN_GIAI: '32x18', NTV_KHONG_MO: '1', NTV_SO_LUONG: '1' }); // bài này giữ nguyên lối viết từng chương một; viết cùng lúc ở phim_song.test.mjs
// Bộ dựng hình giả: mỗi chương hai cú, một câu nói, ghi ke_hoach.json; trộn tiếng thì ra m4a im lặng đúng độ dài.
writeFileSync(PY, `#!/usr/bin/env node
import { spawnSync } from 'node:child_process'; import { appendFileSync, copyFileSync, existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs'; import path from 'node:path'; import { createHash } from 'node:crypto';
const [, viec, canh, a, b, dai, ra] = process.argv.slice(2), d = path.dirname(canh), bao = (x) => console.log('@@NTV ' + JSON.stringify(x)), ghi = (f, x) => writeFileSync(f, JSON.stringify(x));
appendFileSync(path.join(process.env.NTV_DU_AN, 'py.log'), viec + ' ' + path.basename(d) + '\\n');
if (viec === 'tieng') { const v = JSON.parse(readFileSync(canh, 'utf8')); if (!v.chuong.every((c) => existsSync(path.join(c.thu_muc, 'ke_hoach.json')) && JSON.parse(readFileSync(path.join(c.thu_muc, 'ke_hoach.json'), 'utf8')).lop.every((l) => existsSync(path.join(c.thu_muc, l.tep))))) process.exit(5); const n = v.chuong.reduce((t, c) => t + c.khung, 0) / 24; bao({ tieng: .5 }); const r = spawnSync('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=stereo', '-t', String(n), '-c:a', 'aac', a]); bao({ buoc: 'xong', co: true, nhac_am: [], am_kho: [], thieu_tieng: false }); process.exit(r.status); }
if (viec !== 'nhanh') process.exit(9); if (readFileSync(canh, 'utf8').includes('LOI')) { bao({ loi: 'Dòng 3 của canh.py: hỏng', tai_canh: true }); process.exit(3); }
const giong = 'noi_' + createHash('md5').update(readFileSync(canh)).digest('hex').slice(0, 8) + '.wav', c = JSON.parse(readFileSync(path.join(d, 'chuong.json'), 'utf8')); mkdirSync(ra, { recursive: true }); mkdirSync(path.join(d, 'giong_doc'), { recursive: true });
for (const f of [giong, 'noi_nhap.wav']) writeFileSync(path.join(d, 'giong_doc', f), c.ma);
ghi(path.join(ra, 'canh.json'), { phien_ban: 1, fps: 24, khung: dai * 24, rong: 1, cao: 1, may: {}, dong: [] }); writeFileSync(path.join(ra, 'canh.bin'), Buffer.alloc(16));
ghi(path.join(d, 'ke_hoach.json'), { lop: [{ kieu: 'noi', tep: 'giong_doc/' + giong, t: 1, den: 2 }], tao: {}, mon: {}, ten: {}, cuoi: [{ ten: 'ho', s: 99, lan: 1.5, toc: 12 }] }); copyFileSync(path.join(d, 'ke_hoach.json'), path.join(ra, 'ke_hoach.json'));
ghi(path.join(ra, 'them.json'), { tieng: [], nhac: [], phan_canh: { bia: 1, cu: [{ tu: 0, den: dai / 2, anh: 1, may: 'Máy chạy theo', co: 'Toàn thân', ai: ['ho'], ke: 'Hổ gầm' }, { tu: dai / 2, den: +dai, anh: dai - 1, may: 'Máy đứng yên', co: 'Cận cảnh', ai: ['ho'] }], loi: [{ tu: 1, den: 2, ai: 'ho', chu: 'Chào ' + c.ma.slice(-1) }] } });
`); chmodSync(PY, 0o755); chmodSync(TD, 0o755);
const P = await import('../phim_dai.mjs'), { taoServer, moCong } = await import('../server.mjs'), { HangDoi } = await import('../viec.mjs'), { docYeuCau, loiNhac } = await import('../kho.mjs'), { duongViec } = await import('../ma_viec.mjs'), { thamSoClaude } = await import('../claude.mjs'), { docDoan } = await import('../thu_vien.mjs');
const { KHOA } = await import('../khoa_nang.mjs'), { giuCanh, chuanBiCanh } = await import('../canh_nhanh.mjs');
const coFf = spawnSync('ffmpeg', ['-hide_banner', '-filters']).stdout?.toString() ?? '', can = { skip: !/ ass /.test(coFf) };
let srv, goc; const YC = { prompt: 'Hổ đi chơi', boi_canh: 'tu_chon', chat_luong: 'nhap', dai: 50, nhan_vat: [], loi_thoai: [], phu_de: false };
const goi = async (d, than) => { const r = await fetch(goc + d, than === undefined ? {} : { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(than) }), b = Buffer.from(await r.arrayBuffer()); let j; try { j = JSON.parse(b); } catch { /* tệp */ } return { ma: r.status, j, b, h: r.headers }; };
const viec = (id) => srv.hang.ds.get(id), nhatKy = (f) => { try { return readFileSync(path.join(process.env.NTV_DU_AN, f), 'utf8').trim().split('\n'); } catch { return []; } }, dem = () => nhatKy('py.log').filter((x) => x.startsWith('nhanh')).length, cl = () => nhatKy('goi.jsonl').filter(Boolean).map((x) => JSON.parse(x));
const toi = async (id, ...tt) => { for (let i = 0; i < 1500; i++) { const v = viec(id); if (tt.includes(v.trang_thai) && srv.hang.dang?.v !== v) return v; if (['loi', 'huy'].includes(v.trang_thai)) throw new Error(v.loi ?? v.trang_thai); await new Promise((r) => setTimeout(r, 40)); } throw new Error(`chưa tới ${tt}: ${viec(id).buoc}`); };
const tao = async (d) => { const r = await goi('/api/viec', { ...YC, ...d }); assert.equal(r.ma, 201, r.b.toString()); return r.j.id; };
const soKhung = (f) => Number(spawnSync('ffmpeg', ['-hide_banner', '-loglevel', 'error', '-i', f, '-map', '0:v', '-f', 'framecrc', '-']).stdout.toString().split('\n').filter((l) => /^\d/.test(l)).length);
const mo = async () => { srv = taoServer({ hang: new HangDoi(), xemMoiTruong: async () => ({ muc: [], san: true }) }); goc = `http://127.0.0.1:${(await moCong(srv, 24000 + (process.pid % 18000))).cong}`; };
const dong = async () => { await srv.hang.tat(); srv.close(); srv.closeAllConnections?.(); };
before(mo); after(async () => { await dong(); try { rmSync(GOC, { recursive: true, force: true, maxRetries: 20, retryDelay: 250 }); } catch { /* Windows còn giữ tệp tạm */ } });

test('độ dài bất kỳ: phim ngắn giữ như cũ, dài hơn một cảnh thì chia chương', () => {
  const y = (dai, them) => docYeuCau({ ...YC, dai, ...them }).yc; for (const d of [2, 30, 31, 90, 600, 7200]) assert.equal(y(d).dai, d);
  for (const d of [0, 1, 2.5, '2; rm', NaN, 1e9]) assert.throws(() => y(d), /Độ dài/);
  const nv = ['ho', 'soi', 'te', 'sau', 'gio'].map((ten) => ({ ten })); assert.throws(() => y(30, { nhan_vat: nv }), /tối đa 4/); assert.equal(y(31, { nhan_vat: nv }).nhan_vat.length, 5);
  assert.deepEqual([docDoan({ tu: '1:05', den: '1:30,5' }, { dai: 120 }), docDoan({ tu: '1:00:00' }, { dai: 7200 }), docDoan({ dai: 90 }, { dai: 20 })], [{ tu: 65, den: 90.5 }, { tu: 3600, den: 7200 }, { dai: 90, dai_cu: 20 }]);
  assert.equal(duongViec('20260101000000abcdefc0012'), '20260101000000abcdef/chuong_0012'); assert.equal(duongViec('20260101000000abcdef'), '20260101000000abcdef');
  const ts = thamSoClaude('20260101000000abcdefc0012', { help: '--output-format --allowedTools --permission-mode dontAsk' }); assert.ok(ts.includes('Edit(./du_an/20260101000000abcdef/chuong_0012/canh.py)'));
});

test('chia giây cho các chương: luôn đúng tổng, mỗi chương 6 đến 30 giây, chương phải giữ thì không đụng', () => {
  for (const [ds, tong] of [[[20, 20, 20, 20, 20], 90], [[1, 99, 'x'], 60], [[25, 25], 60], [[30, 30, 30], 18], [Array(300).fill(17), 6001]]) { const r = P.chiaDai(ds, tong); assert.equal(r.reduce((a, b) => a + b), tong); assert.ok(r.every((x) => x >= 6 && x <= 30 && Number.isInteger(x)), r.join()); }
  assert.equal(P.chiaDai([20, 20], 61), null); assert.deepEqual(P.chiaDai([20, 10, 20], 55, (i) => i !== 1), [20, 15, 20]); assert.equal(P.chiaDai([20, 20], 45, () => true), null);
});

test('dàn ý của Claude: bắt lỗi nói rõ chỗ sai, bù câu thoại và món bị sót', () => {
  const v = { dai: 40, loi_thoai: [{ loi: 'a' }, { loi: 'b' }, { loi: 'c' }], chuyen_canh: 'cat', am_thanh: { mon: { am_aaaaaa: { ten: 'Còi', loai: 'tieng_dong', chon: true }, am_bbbbbb: { ten: 'Bài', loai: 'nhac', chon: true, tep: 'am_bbbbbb.wav' } } } }, c = (x) => ({ ten: 'x', dai: 20, noi: 'rung', nhan_vat: ['soi+gio'], viec: 'v', vao: 'sao', nhac: 'lạ', thoai: [], mon: ['../x'], ...x }), doc = (...ds) => P.docDanY(`Đây nhé: ${JSON.stringify({ chuong: ds })}`, v, 40);
  const r = doc(c({ thoai: [2, 9] }), c({ thoai: [2, 3] })).chuong; assert.deepEqual([r[0].nhan_vat, r[1].vao, r[0].nhac, r[0].mon], [[{ ten: 'gio', cuoi: 'soi' }], 'cat', '', []]);
  P.lapThieu(r, v); assert.deepEqual(r.map((x) => x.thoai), [[1, 2], [3]]); assert.deepEqual([r[0].mon, r[0].nhac, r[1].nhac], [['am_aaaaaa'], 'am_bbbbbb', 'am_bbbbbb']);
  const dv = doc(c({ nhan_vat: [], dien_vien: ['be_na', 'be_na', 'Mèo Vàng'] }), c()).chuong; assert.deepEqual(dv[0].dien_vien, ['be_na', 'Mèo Vàng']); assert.ok(!('dien_vien' in dv[1])); assert.throws(() => doc(c({ nhan_vat: [] }), c()), /phải có người diễn/);
  const nhac = P.nhacDanY({ dai: 40, prompt: 'x', chuyen_canh: 'cat' }, { tu: 0, den: 40, dy: { chuong: [], mach: [] }, khuc: 1, nhieu: 1 }); assert.match(nhac, /`be_na`/); assert.match(nhac, /Mèo Vàng/); assert.match(nhac, /"dien_vien"/);
  assert.throws(() => doc(c()), /từ 2 đến 6 chương/); assert.throws(() => doc(c(), c({ noi: 'biển' })), /Chương 2: "noi"/); assert.throws(() => doc(c({ nhan_vat: ['rồng'] }), c()), /không có nhân vật "rồng"/); assert.throws(() => doc(c({ nhan_vat: ['gio+soi'] }), c()), /không có/); assert.throws(() => P.docDanY('chịu', v, 40), /JSON/);
});

const PY_THAT = process.env.NTV_PY_THAT; // Python có numpy, scipy, bpy của app
test('tiếng trộn theo chương giống hệt trộn một lần: nhạc, tiếng nền không đứt, tiếng còi vang qua ranh giới', { skip: !PY_THAT }, () => {
  const d = mkdtempSync(path.join(GOC, 'tieng ')), r = spawnSync(PY_THAT, [path.join(T, 'kiem_tieng_dai.py'), d]), x = JSON.parse(r.stdout.toString() || '{}'); assert.equal(r.status, 0, r.stderr.toString().slice(-800));
  assert.equal(x.dai, 27.5); assert.equal(x.dai2, 27.5); assert.ok(x.to > .1); assert.ok(x.lech < .002, `lệch ${x.lech}`);
  assert.ok(x.may_lien > -5, `tiếng máy hụt ${x.may_lien} dB ở chỗ cắt thẳng`); assert.ok(x.may_doi < -15 && x.may_hieu_ung < -15, `${x.may_doi} ${x.may_hieu_ung}`);
});

test('phim 50 giây: dàn ý, từng chương, nối đủ khung, bảng phân cảnh và phụ đề theo giờ cả phim, dọn sạch đồ trung gian', can, async () => {
  const id = await tao({ phu_de: true, am_thanh: { giong: true, tu_dong: true, chon: [] } }), v = await toi(id, 'xong'), d = srv.hang.d(id), dy = JSON.parse(readFileSync(path.join(d, 'dan_y.json'))).chuong;
  assert.equal(dy.length, 3); assert.equal(dy.reduce((n, c) => n + c.dai, 0), 50); assert.equal(soKhung(path.join(d, 'phim.mp4')), 1200); assert.equal(v.chuong.xong, 3); assert.equal(v.khung, 1200);
  assert.match(spawnSync('ffmpeg', ['-hide_banner', '-i', path.join(d, 'phim.mp4')]).stderr.toString(), /Audio: aac/);
  const pc = JSON.parse(readFileSync(path.join(d, 'phan_canh.json'))); assert.equal(pc.cu.length, 6); assert.equal(pc.cu[2].tu, dy[0].dai); assert.equal(pc.cu.at(-1).den, 50); assert.equal(pc.loi[1].tu, dy[0].dai + 1);
  const srt = (await goi(`/api/viec/${id}/srt`)).b.toString(); assert.ok(srt.includes('Chào 1') && srt.includes('Chào 3') && srt.includes(`00:00:${dy[0].dai + 1},000`));
  // lời nhắc của chương sau có dàn ý, phần cuối chương trước, đúng tệp được viết
  const p = cl().filter((x) => x.p.includes(`${id}c0002`))[0].p; for (const x of [/chương 2 trên 3/, /Việc 1/, /Chào 1/, /làn 1\.5, tốc độ 12/, /chuong_0001\/cuoi\.jpg/, new RegExp(`du_an/${id}/chuong_0002/canh\\.py`), /Đừng kết phim/, /đừng gọi p\.nhac/]) assert.match(p, x);
  assert.doesNotMatch(loiNhac({ ...docYeuCau({ ...YC, dai: 10 }).yc, id: 'abcdef1' }), /PHIM DÀI/, 'phim ngắn không đổi lời nhắc');
  // chỉ còn thứ cần giữ
  assert.deepEqual(readdirSync(path.join(d, 'chuong_0002')).filter((f) => !/\.cu$/.test(f)).sort(), ['am_thanh.json', 'canh.py', 'chuong.json', 'cu_01.jpg', 'cu_02.jpg', 'cuoi.jpg', 'giong_doc', 'hieu_ung.json', 'ke_hoach.json', 'phan_canh.json', 'phan_canh_tho.json', 'phim.mp4', 'viec.json']); assert.match(readdirSync(path.join(d, 'chuong_0002', 'giong_doc')).join(), /^noi_[0-9a-f]{8}\.wav$/);
  assert.ok(!readdirSync(d).some((f) => /tam|noi\.txt|tieng_viec|phim_sach/.test(f)));
  // trang web: dải chương, bảng từng chương, ảnh, kịch bản, ảnh bìa
  const ds = (await goi(`/api/viec/${id}/dan-y`)).j.chuong; assert.equal(ds.length, 3); assert.ok(ds.every((c) => c.xong && c.co_cu)); assert.equal((await goi(`/api/viec/${ds[1].id}/phan-canh`)).j.cu[0].tu, 0);
  const a = await goi(`/api/viec/${ds[1].id}/cu/01`); assert.equal(a.h.get('content-type'), 'image/jpeg'); assert.ok(a.b.length > 200); assert.match((await goi(`/api/viec/${id}/kich-ban`)).j.ma, /Chương 3: C3/); assert.equal((await goi(`/api/viec/${id}/bia`, { giay: 49.9 })).ma, 200);
  // đổi phụ đề: ghép lại, không vẽ lại
  const n = dem(), kh = statSync(path.join(d, 'phim.mp4')).mtimeMs; assert.equal((await goi(`/api/viec/${id}/hoan-thien`, { phu_de: false, logo: null })).ma, 200); assert.equal(dem(), n); assert.notEqual(statSync(path.join(d, 'phim.mp4')).mtimeMs, kh); assert.equal(soKhung(path.join(d, 'phim.mp4')), 1200);

  // sửa bằng lời: Claude chỉ ra chương 2, chỉ chương đó viết và vẽ lại; các chương khác dùng chung tệp với bản cũ
  const c0 = cl().length, s = (await goi(`/api/viec/${id}/sua`, { yeu_cau: 'gầm to hơn' })).j.id; await toi(s, 'xong'); const goiMoi = cl().slice(c0).map((x) => x.p);
  assert.equal(goiMoi.length, 2); assert.match(goiMoi[0], /<sua_dan_y>/); assert.match(goiMoi[1], new RegExp(`${s}c0002`)); assert.match(goiMoi[1], /ĐÂY LÀ LẦN SỬA/); assert.equal(dem(), n + 1);
  assert.equal(statSync(srv.hang.d(`${s}c0001`, 'phim.mp4')).ino, statSync(srv.hang.d(`${id}c0001`, 'phim.mp4')).ino, 'không tốn thêm chỗ'); assert.equal(soKhung(srv.hang.d(s, 'phim.mp4')), 1200); assert.ok(existsSync(srv.hang.d(id, 'phim.mp4')));
  // sửa một khoảng, rồi sửa một chương từ trang Phân cảnh có đổi độ dài: không phải hỏi dàn ý
  const c1 = cl().length, k = (await goi(`/api/viec/${s}/sua`, { yeu_cau: 'chậm lại', tu: '0:02', den: 5 })).j.id; await toi(k, 'xong'); assert.equal(cl().length, c1 + 1); assert.match(cl().at(-1).p, /Chỉ sửa từ giây 2 đến giây 5/);
  const q = await goi(`/api/viec/${id}/sua`, { yeu_cau: 'dài thêm', chuong: 3, dai_chuong: dy[2].dai + 4, cu: 1 }); assert.equal(q.ma, 201, q.b.toString()); await toi(q.j.id, 'xong'); assert.equal(viec(q.j.id).dai, 54); assert.equal(soKhung(srv.hang.d(q.j.id, 'phim.mp4')), 54 * 24); assert.match(cl().at(-1).p, /Chỉ sửa cú máy số 1.*độ dài chương/);
  // đổi độ dài cả phim: thêm chương
  const t = (await goi(`/api/viec/${id}/sua`, { yeu_cau: 'THEM một đoạn', dai: 60 })).j.id; await toi(t, 'xong'); const dt = JSON.parse(readFileSync(srv.hang.d(t, 'dan_y.json'))).chuong; assert.deepEqual(dt.map((c) => c.ma), [1, 4, 2, 3]); assert.equal(soKhung(srv.hang.d(t, 'phim.mp4')), 1440);
  // xuất nét hơn: vẽ lại đủ chương, không gọi Claude; ghép phim được
  const c2 = cl().length, x = (await goi(`/api/viec/${id}/ban-dep`, { chat_luong: 'dep' })).j.id; await toi(x, 'xong'); assert.equal(cl().length, c2);
  const g = (await goi('/api/thu-vien/ghep', { ids: [id, s], chuyen: 'mo' })).j.id; await toi(g, 'xong'); assert.equal(viec(g).dai, 100);
});

test('một chương lỗi: chương trước còn nguyên, làm lại chỉ chạy từ chương đó; tắt app giữa chừng thì làm tiếp', can, async () => {
  const id = await tao({ prompt: 'HONG_HAI' }); await assert.rejects(toi(id, 'xong'), /Chương 2 \(C2\): Dòng 3/); assert.equal(viec(id).ma_loi, 'canh'); const n = dem();
  const f = srv.hang.d(id, 'dan_y.json'); writeFileSync(f, readFileSync(f, 'utf8').replace(' CANH_LOI_MAI', '')); await goi(`/api/viec/${id}/lam-lai`, {});
  for (let i = 0; i < 500 && viec(id).chuong.xong < 2; i++) await new Promise((r) => setTimeout(r, 20)); await dong(); assert.equal(viec(id).trang_thai, 'gian_doan'); assert.match(viec(id).buoc, /chương đã xong vẫn còn/);
  await mo(); assert.equal(viec(id).trang_thai, 'gian_doan'); const c = cl().length; await goi(`/api/viec/${id}/lam-lai`, {}); await toi(id, 'xong'); assert.equal(soKhung(srv.hang.d(id, 'phim.mp4')), 1200);
  assert.ok(!cl().slice(c).some((x) => /<dan_y>|c0001|c0002/.test(x.p.split('PHIM DÀI')[0])), 'không lập lại dàn ý, không viết lại chương đã xong'); assert.ok(dem() - n <= 4);
});

test('duyệt phân cảnh: viết và lập bảng mọi chương trước, sửa một chương rồi bỏ thì về bảng cũ, ưng mới vẽ', can, async () => {
  const id = await tao({ duyet: true }); await toi(id, 'duyet'); const m = `${id}c0002`, f = srv.hang.d(m, 'canh.py'), cu = readFileSync(f, 'utf8'); assert.ok(!existsSync(srv.hang.d(m, 'phim.mp4'))); assert.equal((await goi(`/api/viec/${m}/cu/02`)).ma, 200); assert.equal((await goi(`/api/viec/${id}/phan-canh`)).j.cu.length, 6);
  await goi(`/api/viec/${id}/sua`, { yeu_cau: 'CHUA_DANG_NHAP', chuong: 2, cu: 1 }); await toi(id, 'duyet'); assert.equal(viec(id).sua_hong, true); assert.equal(readFileSync(f, 'utf8'), cu); assert.equal(viec(id).sua_dai, undefined);
  const r = await goi(`/api/viec/${id}/sua`, { yeu_cau: 'khác', chuong: 2 }); assert.equal(r.j.id, id); await toi(id, 'duyet'); assert.notEqual(readFileSync(f, 'utf8'), cu); assert.ok(!viec(id).sua_hong);
  assert.equal((await goi(`/api/viec/${id}/ve`, {})).ma, 200); const c = cl().length; await toi(id, 'xong'); assert.equal(cl().length, c); assert.equal(soKhung(srv.hang.d(id, 'phim.mp4')), 1200);
});

test('phim ngắn kéo dài quá một cảnh: cảnh cũ thành chương đầu; dàn ý hỏng thì hỏi lại; phim rất dài lập dàn ý từng khúc', can, async () => {
  const a = await tao({ dai: 10, prompt: 'RAC ngắn' }).catch(() => null); assert.ok(a); await assert.rejects(toi(a, 'xong'), /./, 'bộ dựng giả đòi chuong.json: phim ngắn không có tệp này'); assert.ok(!existsSync(srv.hang.d(a, 'chuong.json')));
  const s = await goi(`/api/viec/${a}/sua`, { yeu_cau: 'THEM', dai: 40 }); assert.equal(s.ma, 201); await toi(s.j.id, 'xong'); const dy = JSON.parse(readFileSync(srv.hang.d(s.j.id, 'dan_y.json'))).chuong; assert.equal(dy.reduce((n, c) => n + c.dai, 0), 40); assert.equal(dy[0].ma, 1); assert.equal(soKhung(srv.hang.d(s.j.id, 'phim.mp4')), 960);
  const id = await tao({ dai: 1500, prompt: 'RAC' }); for (let i = 0; i < 500 && viec(id).trang_thai !== 'render'; i++) await new Promise((r) => setTimeout(r, 20)); const d = JSON.parse(readFileSync(srv.hang.d(id, 'dan_y.json')));
  assert.equal(d.den, 1500); assert.deepEqual(d.mach, ['mạch 1', 'mạch 2', 'mạch 3']); assert.equal(d.chuong.reduce((n, c) => n + c.dai, 0), 1500); assert.deepEqual(d.chuong.map((c) => c.ma), d.chuong.map((_, i) => i + 1)); await goi(`/api/viec/${id}/huy`, {}); await assert.rejects(toi(id, 'xong'));
});

const doiTruoc = async (id) => { for (let i = 0; i < 3000; i++) { const p = srv.hang.dang?.phu; if (p && viec(id).trang_thai === 'render' && /Claude đang viết chương 2/.test(viec(id).buoc)) return p; await new Promise((r) => setTimeout(r, 5)); } throw new Error(`không viết trước: ${viec(id).buoc}`); };
const boDau = (id) => { const f = srv.hang.d(id, 'dan_y.json'); writeFileSync(f, readFileSync(f, 'utf8').replace(/ CHUONG_(LAU|HET)/g, '')); };
const khiGoi = (id) => cl().filter((x) => x.p.includes(`Mã việc: ${id}c`)).map((x) => /Mã việc: \S+c(\d{4})/.exec(x.p)[1]);

test('Claude viết chương sau trong lúc vẽ chương trước: hủy, tắt app, làm lại đều đúng', can, async () => {
  const gb = KHOA.gb; KHOA.gb = 32;
  try {
    const id = await tao({ prompt: 'HAI_LAU' }), p = await doiTruoc(id); assert.equal(p.k, 1); assert.ok(!JSON.parse(readFileSync(srv.hang.d(`${id}c0001`, 'viec.json'))).hau_xong, 'chương 1 chưa vẽ xong mà chương 2 đã viết');
    // khung cuối chương 1 có sẵn trước khi Claude viết chương 2, và lời nhắc chỉ tới nó
    for (let i = 0; i < 300 && khiGoi(id).length < 2; i++) await new Promise((r) => setTimeout(r, 20)); assert.match(cl().at(-1).p, /chuong_0001\/cuoi\.jpg/); assert.match(cl().at(-1).p, /Cú máy cuối/);
    for (let i = 0; i < 1000 && viec(id).chuong.xong < 1; i++) await new Promise((r) => setTimeout(r, 20)); await new Promise((r) => setTimeout(r, 200)); assert.equal(viec(id).trang_thai, 'claude'); assert.match(viec(id).buoc, /^Chương 2 trên 3: (?!.*đang viết chương)/);
    const t0 = Date.now(); assert.equal((await goi(`/api/viec/${id}/huy`, {})).ma, 200); await assert.rejects(toi(id, 'xong'), /huy/); for (let i = 0; i < 200 && srv.hang.dang; i++) await new Promise((r) => setTimeout(r, 20)); assert.ok(Date.now() - t0 < 5000); assert.equal(srv.hang.dang, null); assert.ok(p.xong);
    // tắt app lúc hai việc cùng chạy
    rmSync(srv.hang.d(`${id}c0001`, 'canh.py')); { const f = srv.hang.d(`${id}c0001`, 'viec.json'), x = JSON.parse(readFileSync(f)); x.canh_xong = false; writeFileSync(f, JSON.stringify(x)); }
    await goi(`/api/viec/${id}/lam-lai`, {}); const q = await doiTruoc(id), t1 = Date.now(); await dong(); assert.ok(Date.now() - t1 < 6000); assert.equal(viec(id).trang_thai, 'gian_doan'); assert.ok(q.xong); await mo();
    boDau(id); const n = khiGoi(id).length; await goi(`/api/viec/${id}/lam-lai`, {}); await toi(id, 'xong'); assert.equal(soKhung(srv.hang.d(id, 'phim.mp4')), 1200); assert.deepEqual(khiGoi(id).slice(n), ['0002', '0003'], 'chương 1 không viết lại');
  } finally { KHOA.gb = gb; }
});

test('hết lượt Claude lúc viết trước: chương đang vẽ vẫn xong và được giữ, báo đúng lỗi; máy ít bộ nhớ thì làm lần lượt', can, async () => {
  const gb = KHOA.gb; KHOA.gb = 32;
  try {
    const id = await tao({ prompt: 'HAI_HET' }); await doiTruoc(id); await assert.rejects(toi(id, 'xong'), /giới hạn sử dụng/); assert.equal(viec(id).ma_loi, 'het_luot'); assert.equal(viec(id).chuong.xong, 1); assert.ok(existsSync(srv.hang.d(`${id}c0001`, 'phim.mp4')));
    const n = dem(); boDau(id); await goi(`/api/viec/${id}/lam-lai`, {}); await toi(id, 'xong'); assert.equal(dem() - n, 2); assert.equal(soKhung(srv.hang.d(id, 'phim.mp4')), 1200);
    // dưới 13 GB: không bao giờ làm hai việc; 13 đến 16 GB: chỉ khi vẽ tới 1080p
    const x = new P.PhimDai(srv.hang, viec(id)); KHOA.gb = 14; assert.ok(x.duocVietTruoc(1920, 1080)); assert.ok(!x.duocVietTruoc(3840, 2160)); KHOA.gb = 16; assert.ok(x.duocVietTruoc(3840, 2160)); KHOA.gb = 8; assert.ok(!x.duocVietTruoc(1280, 720));
    const it = await tao({ prompt: 'máy yếu' }); let phu = false; const h = setInterval(() => { phu ||= !!srv.hang.dang?.phu; }, 5); await toi(it, 'xong'); clearInterval(h); assert.equal(phu, false); assert.deepEqual(khiGoi(it), ['0001', '0002', '0003']);
  } finally { KHOA.gb = gb; }
});

test('hai chương cắt thẳng ở cùng một nơi thì giữ tông màu, khác nơi thì thôi', () => {
  const d = path.join(GOC, 'mau'), f = path.join(d, 'chuong_0001', 'canh.py'), hang = { d: (id, t = '') => path.join(d, `chuong_${id.slice(-4)}`, t), duong: duongViec }; mkdirSync(path.dirname(f), { recursive: true });
  const c = (ma, x) => ({ ma, ten: `C${ma}`, dai: 20, noi: 'pho', nhan_vat: [{ ten: 'ho' }], viec: 'v', ket: 'k', vao: 'cat', nhac: '', thoai: [], mon: [], ...x }), nhac = (x) => new P.PhimDai({ ...hang }, { id: '20260101000000abcdef', dai: 40, prompt: 'x', chuyen_canh: 'tu_chon' });
  const phan = (x) => { const p = nhac(); p.doiDy({ chuong: [c(1), c(2, x)], mach: [], den: 40 }); return p.lay(1).phan_dai; };
  writeFileSync(f, "p.mau_sac(6, 'am')\np.mau_sac(0, 'vui')\n# p.mau_sac(9, 'vui')\np.mau_sac(8, 'buon')\n"); assert.equal(P.mauCuoi(f), 'am'); assert.match(phan(), /mở chương bằng đúng p\.mau_sac\(0, 'am'\)/);
  assert.doesNotMatch(phan({ noi: 'rung' }), /Tông màu/); assert.doesNotMatch(phan({ vao: 'den' }), /Tông màu/);
  writeFileSync(f, "p.mau_sac(t1, 'am')\np.mau_sac(0, 'vui')\n"); assert.equal(P.mauCuoi(f), null); assert.doesNotMatch(phan(), /Tông màu/); assert.equal(P.mauCuoi(path.join(d, 'khong_co')), null);
});

test('bản cảnh đang vẽ không bị dọn khi Claude dựng nhiều bản khác để xem thử', async () => {
  const d = path.join(GOC, 'don'), kho = path.join(d, 'kho'), canh = path.join(d, 'canh.py'); mkdirSync(d, { recursive: true }); writeFileSync(path.join(d, 'chuong.json'), '{"ma":"x1"}');
  const ban = (i) => { writeFileSync(canh, `# ${i}`); return chuanBiCanh({ canh, dai: 2, rong: 640, cao: 360, kho }); };
  const a = await ban(0), thoi = giuCanh(a.thuMuc); for (let i = 1; i <= 6; i++) await ban(i); assert.ok(existsSync(path.join(a.thuMuc, 'canh.bin')));
  thoi(); for (let i = 7; i <= 11; i++) await ban(i); assert.ok(!existsSync(a.thuMuc), 'thôi giữ thì dọn như cũ');
});

test('phim dài cắt còn 4 giây: nhận một chương 4 giây, không bắt Claude trả lời ba lần rồi báo lỗi', async () => {
  const P = await import('../phim_dai.mjs'), c = (ma) => ({ ma, ten: `C${ma}`, dai: 20, noi: 'rung', nhan_vat: [{ ten: 'ho' }], viec: 'x', ket: '', vao: 'cat', nhac: '', thoai: [], mon: [] }), dy = { mach: [], chuong: [c(1), c(2)], den: 40 }, v = { dai: 4, loi_thoai: [], chuyen_canh: 'tu_chon' };
  const r = P.docSuaDanY(JSON.stringify({ sua: [{ so: 1, yeu_cau: 'rút còn 4 giây', dai: 4 }], bo: [2] }), v, dy); assert.deepEqual(r.dy.chuong.map((x) => x.dai), [4]); assert.equal(r.sua.get(1).dai_cu, 20);
  assert.throws(() => P.docSuaDanY(JSON.stringify({ sua: [{ so: 1, yeu_cau: 'x', dai: 2 }, { so: 2, yeu_cau: 'x', dai: 2 }] }), v, dy), /mỗi chương chỉ dài 4 đến 30 giây/);
});

test('sửa bằng lời khi có chương ngắn 3 giây: chương giữ nguyên độ dài, dàn ý ghi lại điều đã sửa', () => {
  const c = (ma, dai) => ({ ma, ten: `C${ma}`, dai, noi: 'rung', nhan_vat: [{ ten: 'ho' }], viec: `Việc ${ma}`, ket: 'cũ', vao: 'cat', nhac: '', thoai: [], mon: [] }), dy = { mach: [], chuong: [c(1, 20), c(2, 20), c(3, 3)], den: 43 }, doc = (sua, dai = 43) => P.docSuaDanY(JSON.stringify({ sua }), { dai, loi_thoai: [], chuyen_canh: 'tu_chon' }, dy);
  const a = doc([{ so: 3, yeu_cau: 'gầm to hơn' }]); assert.deepEqual(a.dy.chuong.map((x) => x.dai), [20, 20, 3]); assert.deepEqual([...a.sua.keys()], [3]); assert.deepEqual(a.dy.chuong[2].lan_sua, ['gầm to hơn']);
  const b = doc([{ so: 2, yeu_cau: 'xe nổ lốp', viec: 'Hổ thua', ket: 'xe đứng im' }]).dy.chuong[1]; assert.deepEqual([b.viec, b.ket, b.lan_sua], ['Hổ thua', 'xe đứng im', undefined]); assert.equal(dy.chuong[1].viec, 'Việc 2');
  assert.deepEqual(doc([{ so: 1, yeu_cau: 'dài ra' }], 50).dy.chuong.map((x) => x.dai), [27, 20, 3]); assert.match(P.nhacSuaDanY({ dai: 43, yeu_cau: 'x', loi_thoai: [] }, a.dy), /Sau đó đã sửa: gầm to hơn/);
});

test('nhạc người dùng tự chọn là nhạc của cả phim; tiếng động ngắn không bị coi là nhạc', () => {
  const v = { dai: 60, loi_thoai: [], chuyen_canh: 'tu_chon', am_thanh: { tu_dong: true, mon: { am_aaaaaa: { ten: 'Bài Tết', loai: 'nhac', chon: true, dai: 90, tep: 'a' }, am_bbbbbb: { ten: 'Còi xe', loai: 'tieng_dong', dai: 2 }, am_cccccc: { ten: 'Mưa', loai: 'moi_truong', dai: 60 } } } }, ds = (...n) => n.map((nhac) => ({ nhac, thoai: [], mon: [] }));
  const nhac = (x, mon = v) => { P.lapThieu(x, mon); return x.map((c) => c.nhac); }; assert.deepEqual(nhac(ds('nhac_vui', 'nhac_vui', '', 'nhac_vui')), ['am_aaaaaa', 'am_aaaaaa', '', 'am_aaaaaa']); assert.deepEqual(nhac(ds('', '')), ['am_aaaaaa', 'am_aaaaaa']); assert.deepEqual(nhac(ds('nhac_vui', 'am_aaaaaa')), ['nhac_vui', 'am_aaaaaa'], 'Claude đã dùng thì giữ ý Claude');
  const hai = { ...v, am_thanh: { mon: { am_a: { loai: 'nhac', chon: true }, am_b: { loai: 'nhac', chon: true } } } }; assert.deepEqual(nhac(ds('x', 'x', 'x', 'x'), hai), ['am_a', 'am_a', 'am_b', 'am_b']);
  const p = P.nhacDanY(v, { tu: 0, den: 60, dy: { chuong: [], mach: [] }, khuc: 1, nhieu: 1 }), muc = /NHẠC:.*/.exec(p)[0]; assert.match(muc, /'am_aaaaaa' do người dùng tự tay chọn nên phải là nhạc chính/); assert.doesNotMatch(muc, /am_bbbbbb|am_cccccc/); assert.match(p, /MÓN CỦA NGƯỜI DÙNG.*am_bbbbbb.*am_cccccc/);
});

test('sửa nhiều chương ở bảng phân cảnh rồi hủy giữa chừng: vẽ cả phim vẫn đủ tệp giọng', can, async () => {
  const id = await tao({ dai: 40, duyet: true, am_thanh: { giong: true, tu_dong: true, chon: [] } }); await toi(id, 'duyet'); await goi(`/api/viec/${id}/sua`, { yeu_cau: 'đổi lời thoại', tu: 1, den: 39 });
  for (let i = 0; i < 5000 && !viec(id).buoc.startsWith('Chương 2'); i++) await new Promise((r) => setTimeout(r, 2)); await goi(`/api/viec/${id}/huy`, {}); await toi(id, 'duyet'); assert.equal(readFileSync(srv.hang.d(`${id}c0001`, 'canh.py'), 'utf8'), '# cảnh\n'); assert.ok(!JSON.parse(readFileSync(srv.hang.d(id, 'dan_y.json'))).chuong.some((c) => c.lan_sua));
  await goi(`/api/viec/${id}/ve`, {}); await toi(id, 'xong'); assert.ok(viec(id).co_tieng); // bộ trộn giả thoát với mã 5 khi thiếu tệp giọng
});

test('xóa hẳn bản cũ khi bản sửa còn dở: chương không đổi không phải vẽ lại; ổ không cho dùng chung tệp thì chặn xóa', can, async () => {
  const id = await tao({}); await toi(id, 'xong'); const huyGiua = async () => { const s = (await goi(`/api/viec/${id}/sua`, { yeu_cau: 'LAM_LAU', chuong: 1 })).j.id; for (let i = 0; i < 2000 && viec(s).trang_thai !== 'claude'; i++) await new Promise((r) => setTimeout(r, 5)); await goi(`/api/viec/${s}/huy`, {}); await assert.rejects(toi(s, 'xong')); while (srv.hang.dang) await new Promise((r) => setTimeout(r, 10)); return s; }, xoa = async (...ids) => { assert.equal((await goi('/api/thu-vien/bo', { ids })).ma, 200); return goi('/api/thu-vien/xoa-han', { ids }); };
  const s = await huyGiua(), c = srv.hang.d(`${s}c0002`, 'phim.mp4'); assert.ok(existsSync(c)); assert.deepEqual((await goi(`/api/viec/${s}/dan-y`)).j.chuong.map((x) => x.xong), [false, true, true]);
  rmSync(c); const cam = await xoa(id); assert.equal(cam.ma, 400); assert.match(cam.b.toString(), /đang làm dở/); assert.ok(existsSync(srv.hang.d(id, 'phim.mp4'))); assert.equal((await xoa(s)).ma, 200); await goi('/api/thu-vien/khoi-phuc', { ids: [id] });
  const t = await huyGiua(); assert.equal((await xoa(id)).ma, 200); const f = srv.hang.d(t, 'dan_y.json'); assert.ok(existsSync(f)); viec(t).yeu_cau = 'gầm'; const cf = srv.hang.d(`${t}c0001`, 'viec.json'); writeFileSync(cf, readFileSync(cf, 'utf8').replace('LAM_LAU', 'gầm')); writeFileSync(f, readFileSync(f, 'utf8').replace('LAM_LAU', 'gầm'));
  const n = dem(); await goi(`/api/viec/${t}/lam-lai`, {}); await toi(t, 'xong'); assert.equal(dem() - n, 1); assert.equal(soKhung(srv.hang.d(t, 'phim.mp4')), 1200);
});

test('câu chuyện tả áo, tóc của người: lời nhắc viết từng chương chỉ cách đổi, không bắt dùng y nguyên mẫu trong kho', () => {
  const d = mkdtempSync(path.join(GOC, 'ao ')), hang = { d: (...x) => path.join(d, duongViec(x[0]), ...x.slice(1)), duong: duongViec, ds: new Map() }, id = '20260101000000cccccc', c = (ma) => ({ ma, ten: 'C', dai: 20, noi: 'rung', nhan_vat: [], dien_vien: ['be_na'], viec: 'Bé gái váy vàng đi dạo', ket: '', vao: 'cat', nhac: '', thoai: [], mon: [] });
  mkdirSync(hang.d(id), { recursive: true }); writeFileSync(hang.d(id, 'dan_y.json'), JSON.stringify({ mach: [], chuong: [c(1), c(2)], den: 40 }));
  const p = new P.PhimDai(hang, { id, dai: 40, prompt: 'Bé gái váy vàng đi dạo', loi_thoai: [], nhan_vat: [] }); for (const i of [0, 1]) assert.match(p.lay(i).phan_dai, /be_na[\s\S]*'mau': mã, 'mau_ao'/);
});

test('đang vẽ chương đầu: giờ còn lại tính theo số phút Claude vừa viết thật, không theo con số áng chừng', async () => {
  const d = mkdtempSync(path.join(GOC, 'gio ')), id = '20260101000000dddddd', v = { id, dai: 60, prompt: 'x', loi_thoai: [], nhan_vat: [], chat_luong: 'nhap', ti_le: 'ngang' }; let thay = null;
  const hang = { goc: d, ds: new Map(), d: (...x) => path.join(d, duongViec(x[0]), ...x.slice(1)), duong: duongViec, luu() {}, dauVe: () => 'x', async lamMot(c) { c.giay_viet = 1400; c.con_lai = 60; thay = v.con_lai; throw new Error('đủ rồi'); } };
  mkdirSync(hang.d(id), { recursive: true }); writeFileSync(hang.d(id, 'dan_y.json'), JSON.stringify({ mach: [], den: 60, chuong: [1, 2, 3].map((ma) => ({ ma, ten: 'C', dai: 20, noi: 'rung', nhan_vat: [], viec: 'v', ket: '', vao: 'cat', nhac: '', thoai: [], mon: [] })) }));
  const p = new P.PhimDai(hang, v); p.so = { viet: [], ve: [], dai: [] }; p.da = [{}, {}, {}]; await assert.rejects(p.chayQua({}, false), /đủ rồi/); assert.ok(thay >= 60 + 2 * 1400, `còn ${thay} giây`);
});

test('phim ngắn để Claude tự chọn diễn viên: kéo dài thì dàn ý có đúng nhân vật và nhạc trong cảnh', () => {
  const d = mkdtempSync(path.join(GOC, 'ngan ')), hang = { d: (...x) => path.join(d, duongViec(x[0]), ...x.slice(1)), docPhanCanh: () => null }, a = '20260101000000aaaaaa', b = '20260101000000bbbbbb'; mkdirSync(hang.d(a), { recursive: true }); mkdirSync(hang.d(b), { recursive: true });
  const kq = (ma) => { writeFileSync(hang.d(a, 'canh.py'), ma); P.ngansangDai(hang, { id: a, dai: 20, prompt: 'Đua xe', boi_canh: 'rung', nhan_vat: [], loi_thoai: [] }, { id: b }); return JSON.parse(readFileSync(hang.d(b, 'dan_y.json'))).chuong[0]; };
  const c = kq("# p.them('te')\nx = p.them('ho', s=1)\ny = p.them( ('soi', 'gio'), s=2)\nz = p.them('ho')\np.nhac('nhac_vui')\n"); assert.deepEqual([c.nhan_vat, c.nhac, c.canh], [[{ ten: 'ho' }, { ten: 'gio', cuoi: 'soi' }], 'nhac_vui', undefined]);
  assert.match(kq('for m in DAN: p.them(m)').canh, /DAN/);
  const n = kq("be = p.dien_vien({'mau': 'be_na', 'mau_ao': '#ffd23f'}, s=1)\nx = p.them('bac_buyt', s=9)\n"); assert.deepEqual(n.nhan_vat, [{ ten: 'bac_buyt' }]); assert.match(n.canh ?? '', /be_na/, 'có người đi bộ cùng xe thì chương sau vẫn phải biết người đó là ai, áo màu gì');
});

test('chương dùng bối cảnh mẫu: tắt mở app rồi sửa chương khác thì không vẽ lại nó', can, async () => {
  const id = await tao({ dai: 40, prompt: 'MAU_TET' }); await toi(id, 'xong'); const so = (x) => statSync(srv.hang.d(`${x}c0001`, 'phim.mp4')).ino, goc = so(id); assert.ok(existsSync(srv.hang.d(`${id}c0001`, 'tu_tao.json')));
  await dong(); await mo(); const n = dem(), s = (await goi(`/api/viec/${id}/sua`, { yeu_cau: 'gầm', chuong: 2 })).j.id;
  await toi(s, 'xong'); assert.equal(dem() - n, 1, 'chỉ dựng lại chương 2'); assert.equal(so(s), goc, 'chương 1 phải là đúng hình đã vẽ');
});
