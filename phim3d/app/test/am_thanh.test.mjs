import test, { after, before } from 'node:test';
import assert from 'node:assert/strict';
import http from 'node:http';
import { copyFileSync, existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs';
import { spawnSync } from 'node:child_process';
import { Readable } from 'node:stream';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const T = path.dirname(fileURLToPath(import.meta.url)), GOC = mkdtempSync(path.join(tmpdir(), 'ntv am thanh '));
Object.assign(process.env, { NTV_DU_AN: path.join(GOC, 'du_an'), NTV_TU_TAO: path.join(GOC, 'tu_tao'), NTV_KHO_AM: path.join(GOC, 'kho_am'), NTV_MOI_TRUONG: path.join(GOC, 'mt'), NTV_BO_CHAY: path.join(GOC, 'bo_chay'), NTV_CLAUDE: path.join(T, 'claude_gia.mjs'), NTV_PYTHON: path.join(GOC, 'chua_co'), NTV_KIEU_VE: 'ky' });
delete process.env.NTV_GIONG;
const { BANG_AM, KhoAm, catLang, chepAm, doanLoai, docCongThucAm, docGoiYAm, docWav, kiemGiong, nhacTaoAm } = await import('../am_thanh.mjs');
const { AM, amGoiTen, amNhacTen, docAm, docYeuCau, loiNhac } = await import('../kho.mjs'), { HangDoi } = await import('../viec.mjs'), { taoServer, moCong } = await import('../server.mjs');
const { chuanBiCanh, khoaCanh } = await import('../canh_nhanh.mjs'), { timFfmpeg } = await import('../moi_truong.mjs');
const FF = timFfmpeg(), coFf = spawnSync(FF, ['-version']).status === 0, coBang = Object.keys(BANG_AM.loai).length > 0;
const YC = { prompt: 'Hổ chạy trong rừng', boi_canh: 'rung', chat_luong: 'nhap', dai: 2, nhan_vat: [{ ten: 'ho' }], loi_thoai: [] };

const wav = (giay = 1, hz = 48000, kenh = 2) => { const n = Math.round(giay * hz) * kenh * 2, b = Buffer.alloc(44 + n); b.write('RIFF', 0); b.writeUInt32LE(36 + n, 4); b.write('WAVEfmt ', 8); b.writeUInt32LE(16, 16); b.writeUInt16LE(1, 20); b.writeUInt16LE(kenh, 22); b.writeUInt32LE(hz, 24); b.writeUInt32LE(hz * kenh * 2, 28); b.writeUInt16LE(kenh * 2, 32); b.writeUInt16LE(16, 34); b.write('data', 36); b.writeUInt32LE(n, 40); for (let i = 44; i < b.length; i += 2) b.writeInt16LE(Math.round(Math.sin(i / 40) * 9000), i); return b; };
/** Bộ giọng giả đủ tệp theo đúng danh sách app kiểm. */
const CAN = JSON.parse(readFileSync(path.join(T, '..', '..', 'nguon', 'giong_can.json'), 'utf8'));
const giongGia = (d) => { for (const t of [...CAN.chung, ...CAN.windows, ...CAN.linux]) { mkdirSync(path.dirname(path.join(d, t)), { recursive: true }); writeFileSync(path.join(d, t), 'x'); } };
const luong = (b) => Readable.from([b.subarray(0, 100), b.subarray(100)]);
let soKho = 0; const moi = (them = {}) => new KhoAm({ thuMuc: path.join(GOC, `kho${++soKho}`), taoAm: async (vao, ra) => { JSON.parse(readFileSync(vao, 'utf8')); writeFileSync(ra, wav(.5)); }, ...them });
/** Đặt thẳng một âm vào kho, không qua ffmpeg. */
const dat = (k, ten, loai = 'tieng_dong', giay = 1) => k.voiTam((tam) => { writeFileSync(path.join(tam, 'am.wav'), wav(giay)); return k.catVao(tam, { ten, loai }); });
after(() => { try { rmSync(GOC, { recursive: true, force: true, maxRetries: 20, retryDelay: 250 }); } catch { /* Windows còn giữ tệp tạm */ } });

test('nhập mọi định dạng thành wav 48 kHz, tên lấy từ tên tệp, mở lại app vẫn còn', { skip: !coFf && 'máy không có ffmpeg' }, async () => {
  const k = moi(), nguon = path.join(GOC, 'nguon.wav'); writeFileSync(nguon, wav(1, 22050, 1));
  assert.ok(!existsSync(k.goc), 'chưa có âm thì chưa tạo thư mục');
  for (const [duoi, ts] of [['mp3', ['-c:a', 'libmp3lame']], ['wav', []], ['m4a', ['-c:a', 'aac']], ['ogg', ['-c:a', 'libvorbis']], ['flac', []]]) {
    const f = path.join(GOC, `x.${duoi}`), r = spawnSync(FF, ['-y', '-loglevel', 'error', '-i', nguon, ...ts, f]); if (r.status !== 0) { console.log(`ffmpeg này không ghi được ${duoi}`); continue; }
    const c = await k.nhap(luong(readFileSync(f)), { ten: `C:\\nhạc\\Còi tàu ${duoi}.lừa.${duoi}` }), w = docWav(k.d(c.ma, 'am.wav'));
    assert.deepEqual([w.ma, w.hz, w.kenh, w.bit, w.dau], [1, 48000, 2, 16, 44], duoi); assert.ok(Math.abs(c.dai - 1) < .1, `${duoi} dài ${c.dai}`); assert.equal(c.ten, `Còi tàu ${duoi}.lừa`); assert.equal(c.loai, 'tieng_dong');
  }
  const trung = await k.nhap(luong(wav()), { ten: 'còi tàu wav.lừa.wav', loai: 'nhac' }); assert.equal(trung.ten, 'còi tàu wav.lừa 2'); assert.equal(trung.loai, 'nhac');
  assert.equal(new KhoAm({ thuMuc: k.goc }).danhSach().length, k.danhSach().length); assert.ok(k.tomTat().byte > 1e5);
  assert.deepEqual(readdirSync(k.goc).filter((f) => f.startsWith('tam_')), []);
});

test('tệp lạ bị từ chối bằng lời dễ hiểu, không để lại rác', { skip: !coFf && 'máy không có ffmpeg' }, async () => {
  const k = moi(), bi = path.join(GOC, 'bi_mat.wav'); writeFileSync(bi, wav());
  const xau = [['ảnh đổi tên', readFileSync(path.join(T, '..', 'web', 'logo.png'))], ['rác', Buffer.from('không phải âm thanh'.repeat(50))],
    ['danh sách phát trỏ tới tệp khác', Buffer.from(`#EXTM3U\n#EXT-X-TARGETDURATION:9\n#EXTINF:9,\nfile://${bi}\n#EXT-X-ENDLIST\n`)], ['danh sách ghép', Buffer.from(`ffconcat version 1.0\nfile '${bi}'\n`)], ['đường mạng', Buffer.from('#EXTM3U\n#EXT-X-TARGETDURATION:9\n#EXTINF:9,\nhttp://127.0.0.1:9/a.ts\n#EXT-X-ENDLIST\n')], ['wav cụt', wav().subarray(0, 30)]];
  for (const [ten, b] of xau) await assert.rejects(k.nhap(luong(b), { ten: 'a.mp3' }), (e) => { assert.equal(e.constructor.name, 'SaiYeuCau', ten); assert.match(e.message, /Không đọc được tệp này|không có tiếng/, ten); return true; });
  await assert.rejects(k.nhap(Readable.from([]), { ten: 'a.mp3' }), /rỗng/); await assert.rejects(k.nhap(luong(wav()), { loai: '__proto__' }), /Loại/);
  await assert.rejects(k.nhap(luong(wav(602, 8000, 1)), { ten: 'dài.wav' }), /10 phút/);
  await assert.rejects(k.nhap((async function* () { yield wav(); throw new Error('đứt'); })(), { ten: 'a.wav' }), /Đã dừng/);
  await assert.rejects(k.nhap((async function* () { const b = Buffer.alloc(8 << 20); for (let i = 0; i < 14; i++) yield b; })(), { ten: 'to.wav' }), (e) => /100 MB/.test(e.message) && e.ma === 413);
  assert.equal(k.danhSach().length, 0); assert.deepEqual(readdirSync(k.goc), []);
});

test('đổi tên, đổi loại, xóa; tên trùng bị chặn', async () => {
  const k = moi(), a = await dat(k, 'Mưa'), b = await dat(k, 'Gió');
  await k.sua(a.ma, { ten: ' Mưa  <rừng>\n' }); assert.equal(k.lay(a.ma).ten, 'Mưa rừng'); await k.sua(a.ma, { loai: 'moi_truong' }); assert.equal(AM.get(a.ma).loai, 'moi_truong');
  await assert.rejects(k.sua(b.ma, { ten: 'mưa rừng' }), /đã có/); await assert.rejects(k.sua(b.ma, { ten: ' ' }), /đặt tên/); await assert.rejects(k.sua(b.ma, { loai: 'constructor' }), /Loại/); await assert.rejects(k.sua('am_khong1', { ten: 'x' }), /Không tìm thấy/);
  assert.equal(new KhoAm({ thuMuc: k.goc }).lay(a.ma).ten, 'Mưa rừng'); k.dangKy(); k.xoa(a.ma); assert.ok(!AM.has(a.ma) && !existsSync(k.d(a.ma)));
  writeFileSync(k.d(b.ma, 'am.wav'), 'hỏng'); assert.equal(new KhoAm({ thuMuc: k.goc }).danhSach().length, 0, 'âm hỏng thì bỏ qua'); assert.ok(existsSync(k.d(b.ma)), 'nhưng không xóa');
});

test('gọi tên âm trong lời kể', async () => {
  const k = moi(); for (const t of ['Mưa', 'Mưa rừng', 'boing', 'coi_tau-01', 'Tiếng còi tàu', 'mua']) await dat(k, t);
  const co = (s) => amNhacTen(s).map((c) => c.ten).sort();
  assert.deepEqual(co('Hổ chạy, kèm tiếng còi tàu và tiếng boing'), ['Tiếng còi tàu', 'boing'].sort()); assert.deepEqual(co('có Mưa rừng rơi'), ['Mưa rừng']); assert.deepEqual(co('bác đi mua bánh dưới mưa'), []);
  assert.deepEqual(co('dùng coi_tau-01.wav với "boing" và mua.mp3'), ['boing', 'coi_tau-01', 'mua']); assert.deepEqual(co('coi_tau-012 boingg'), []);
});

test('gọi tên âm: không dấu, tên tệp lạ, nhiều âm một câu, tên trùng nhân vật hay con số', () => {
  const thu = (kho, ke, can, gan = []) => { AM.clear(); kho.forEach((ten, i) => AM.set(`m${i}`, { ma: `m${i}`, ten })); const g = amGoiTen(ke); assert.deepEqual([g.dung.map((c) => c.ten).sort(), g.gan.map((c) => c.ten)], [[...can].sort(), gan], ke); return g; };
  for (const [kho, ke] of [['mua_rung', 'thêm âm mưa rừng trong kho'], ['mua_rung', 'thêm âm mua rung trong kho'], ['bai hat sinh nhat', 'mở bài hát sinh nhật trong kho'], ['Kèn của bé', 'them am ken cua be'], ['Nhac Vui (final) 2024-01', 'dùng bài Nhac Vui'], ['Hòa bình', 'có hoà bình'], ['Còi xe', 'có còi  xe'], ['bip-bip', 'kêu bíp bíp'],
    ['boom', 'Có 2 xe chạy, thêm boom.opus lúc nổ'], ['Kèn của bé', 'thêm tệp Kèn  của bé.mp3'], ['Tiếng gà', 'thêm âm "gà" trong kho'], ['01', 'dùng 01.mp3 nhé'], ['Mưa', 'thêm âm trong kho: mưa']]) thu([kho], ke, [kho]);
  const K = ['Mưa', 'sấm', 'gió']; for (const ke of ['lấy các âm mưa, sấm, gió trong kho', 'kèm tiếng mưa, sấm và gió']) thu(K, ke, K); thu(K, 'thêm âm mưa và sấm trong kho', ['Mưa', 'sấm']);
  thu(['Hổ', 'Mưa'], 'Hổ và Lam Lam chào nhau trong rừng, có tiếng mưa và Hổ chạy', ['Mưa']); thu(['Hổ', 'Mưa'], 'Hổ chạy, thêm âm Mưa trong kho', ['Mưa']); thu(['2'], 'Có 2 xe chạy, nhạc 2 giây', []); thu(['Tiếng gà', 'mùa'], 'con gà chạy dưới mưa', []); thu(['Nhac Vui (final) 2024-01'], 'kèm nhạc vui', []);
  thu(['mua', 'Mưa'], 'dùng mua.mp3', ['mua']); thu(['Mưa', 'mua_rung'], 'thêm âm mưa rừng trong kho', ['mua_rung']); thu(['Mưa', 'Tiếng mưa rừng'], 'thêm âm mưa rừng trong kho', ['Tiếng mưa rừng']); assert.deepEqual(thu(['mua xuan tuoi'], 'thêm bài mùa xuân trong kho', [], ['mua xuan tuoi']).thieu, ['mùa xuân']); assert.deepEqual(thu(['còi tàu'], 'lấy còi tàu, kèn của bé trong kho', ['còi tàu']).thieu, ['kèn của bé']);
  // Người gõ có dấu: chữ không dấu là viết đúng như vậy, không phải gõ tắt. Người gõ không dấu cả bài thì vẫn nhận.
  thu(['Còi xe'], 'Bạn ngồi coi xe cộ chạy qua', []); thu(['Ve kêu'], 'mẹ bảo bé về kêu anh ra ăn cơm', []); thu(['Ve kêu'], 'trưa hè có ve kêu', ['Ve kêu']); thu(['Còi xe'], 'hai xe bam coi xe inh oi', ['Còi xe']); thu(['ve_keu'], 'trưa hè có tiếng ve kêu', ['ve_keu']);
});

test('nhập tệp: cắt khoảng lặng đầu, đoán loại, không chẻ đôi biểu tượng, nhận WMA', { skip: !coFf && 'máy không có ffmpeg' }, async () => {
  const k = moi(), f = path.join(GOC, 'lang.wav'), n = Buffer.concat([wav(4)]); n.fill(0, 44, 44 + 1.5 * 192000); n.fill(0, 44 + 3 * 192000); writeFileSync(f, n);
  const c = await k.nhap(luong(n), { ten: `${'a'.repeat(59)}😀b.mp3` }); assert.ok(Math.abs(c.dai - 1.6) < .03, `dài ${c.dai}`); assert.ok(!/[\ud800-\udfff]/.test(c.ten)); const w = readFileSync(k.d(c.ma, 'am.wav')); let dau = 44; while (Math.abs(w.readInt16LE(dau)) < 500) dau += 2; assert.ok((dau - 44) / 192000 < .025, 'tiếng vang ngay từ đầu');
  await catLang(f); assert.ok(Math.abs(docWav(f).dai - 1.6) < .03); await catLang(f); assert.ok(Math.abs(docWav(f).dai - 1.6) < .03);
  for (const [ten, dai, loai] of [['Nhac Vui (final) 2024-01', 20, 'nhac'], ['bài hát', 12, 'nhac'], ['cửa kêu', 2, 'tieng_dong'], ['song bien', 40, 'moi_truong'], ['my song', 9, 'nhac'], ['tiếng còi dài', 15, 'tieng_dong'], ['abc', 45, 'nhac']]) assert.equal(doanLoai(ten, dai), loai, ten);
  const m = path.join(GOC, 'x.wma'); if (spawnSync(FF, ['-y', '-loglevel', 'error', '-i', f, m]).status === 0) assert.equal((await k.nhap(luong(readFileSync(m)), { ten: 'x.wma' })).ten, 'x'); else console.log('ffmpeg này không ghi được wma');
});

test('phim: chép âm vào thư mục phim, lời nhắc nói rõ mã và độ dài, phim cũ không đổi', async () => {
  const k = moi(), coi = await dat(k, 'Còi tàu xa', 'tieng_dong', 1.25), nhac = await dat(k, 'Nhạc dài', 'nhac', 100), noi = await dat(k, 'Lời bé Na', 'giong');
  const h = new HangDoi({ thuMuc: path.join(GOC, 'phim1') }); h.keTiep = () => {};
  const cu = h.tao(YC); assert.equal(cu.am_thanh, undefined); assert.ok(!existsSync(h.d(cu.id, 'am_thanh.json')), 'không nhắc tới âm thanh thì y như trước');
  const v = h.tao({ ...YC, prompt: 'Hổ chạy, có còi tàu xa và tiếng nổ', am_thanh: { giong: true, tu_dong: false, chon: [nhac.ma, noi.ma] } }), j = JSON.parse(readFileSync(h.d(v.id, 'am_thanh.json'), 'utf8'));
  assert.deepEqual([j.giong, j.tu_dong], [true, false]); assert.deepEqual(Object.keys(j.mon).sort(), [coi.ma, nhac.ma, noi.ma].sort()); assert.deepEqual(j.mon[coi.ma], { ten: 'Còi tàu xa', loai: 'tieng_dong', dai: 1.25, tep: `${coi.ma}.wav`, goi: true });
  assert.equal(j.mon[nhac.ma].dai, 90); assert.equal(docWav(h.d(v.id, `${nhac.ma}.wav`)).dai, 90, 'nhạc dài chỉ chép đoạn đầu');
  const n = loiNhac(v); assert.ok(n.includes(`"Còi tàu xa" (Tiếng động, dài 1.25 giây): mã '${coi.ma}', p.am('${coi.ma}', giây)`), n); assert.ok(n.includes(`p.nhac('${nhac.ma}'). Người dùng tự tay chọn`) && n.includes(`noi_theo_tieng(giây, '${noi.ma}.wav')`) && n.includes('p.tao_am') && n.includes('Giọng đọc: BẬT') && n.includes('Tiếng tự động: TẮT') && !n.includes('undefined'));
  assert.throws(() => h.tao({ ...YC, am_thanh: { chon: ['am_khong1'] } }), /không còn trong kho/); assert.throws(() => h.tao({ ...YC, am_thanh: { chon: Array.from({ length: 13 }, (_, i) => `am_${i}`) } }), /tối đa 12/);
  assert.equal(docAm(null, 'x'), undefined);
  // Sửa phim: giữ âm cũ kể cả khi kho đã xóa, thêm được âm mới.
  v.trang_thai = 'xong'; writeFileSync(h.d(v.id, 'canh.py'), '# cảnh'); k.xoa(coi.ma); const gio = await dat(k, 'Gió hú', 'moi_truong');
  const s = h.sua(v.id, { yeu_cau: 'thêm Gió hú lúc đầu', am_thanh: { giong: true, tu_dong: false, chon: [] } }); assert.deepEqual(Object.keys(s.am_thanh.mon).sort(), [coi.ma, nhac.ma, noi.ma, gio.ma].sort()); for (const m of Object.values(s.am_thanh.mon)) assert.ok(existsSync(h.d(s.id, m.tep))); assert.ok(!s.am_thanh.mon[nhac.ma].chon); assert.ok(!s.canh_nguyen);
  const d = h.sua(v.id, { yeu_cau: '', am_thanh: { giong: true, tu_dong: true, chon: [] } }); assert.equal(d.canh_xong, true, 'chỉ đổi tiếng tự động thì không gọi Claude'); assert.equal(d.tieu_de, h.lay(v.id).tieu_de, 'tên giữ nguyên, chỉ thêm số bản'); assert.ok(d.ban > (h.lay(v.id).ban ?? 1)); assert.equal(JSON.parse(readFileSync(h.d(d.id, 'am_thanh.json'), 'utf8')).tu_dong, true);
  assert.throws(() => h.sua(v.id, { yeu_cau: ' ', am_thanh: { giong: true, tu_dong: false, chon: [] } }), /điều bạn muốn sửa/);
  const c = h.sua(v.id, { yeu_cau: '', am_thanh: { giong: true, tu_dong: false, chon: [gio.ma] } }); assert.ok(!c.canh_xong && /Thêm các âm/.test(c.yeu_cau));
  const b = h.banDep(v.id, {}); assert.ok(existsSync(h.d(b.id, 'am_thanh.json')) && existsSync(h.d(b.id, `${coi.ma}.wav`)));
  // Phim làm từ bản app chưa có âm thanh.
  cu.trang_thai = 'xong'; writeFileSync(h.d(cu.id, 'canh.py'), '# cảnh'); assert.equal(h.sua(cu.id, { yeu_cau: 'cười to hơn', am_thanh: { giong: false, tu_dong: false, chon: [] } }).am_thanh, undefined); assert.equal(h.banDep(cu.id, {}).am_thanh, undefined);
  const bat = h.sua(cu.id, { yeu_cau: '', am_thanh: { giong: true, tu_dong: false, chon: [] } }); assert.ok(!bat.canh_xong && bat.canh_nguyen && /Giọng đọc vừa được bật/.test(bat.yeu_cau));
  // Chép hỏng giữa chừng thì không để lại phim mồ côi.
  const so = readdirSync(h.goc).length; writeFileSync(k.d(gio.ma, 'am.wav'), 'hỏng'); assert.throws(() => h.tao({ ...YC, am_thanh: { chon: [gio.ma] } }), /bị hỏng/); assert.equal(readdirSync(h.goc).length, so);
});

test('khóa cảnh đổi theo âm thanh; tiếng được cất cùng cảnh', async () => {
  const d = path.join(GOC, 'canh1'), kho = path.join(GOC, 'kho_canh'), canh = path.join(d, 'canh.py'); mkdirSync(d); writeFileSync(canh, '# cảnh');
  const k0 = khoaCanh(canh, 2), khac = [k0], them = (f, x) => { writeFileSync(path.join(d, f), x); const k = khoaCanh(canh, 2); assert.ok(!khac.includes(k), f); khac.push(k); };
  writeFileSync(path.join(d, 'tieng_phim.wav'), 'a'); assert.equal(khoaCanh(canh, 2), k0, 'tiếng dựng ra không tính'); them('am_thanh.json', '{"giong":true}'); them('am_ab12cd.wav', 'a'); them('am_ab12cd.wav', 'b');
  giongGia(path.join(GOC, 'bo_chay', 'giong')); assert.ok(!khac.includes(khoaCanh(canh, 2)), 'cài thêm giọng thì dựng lại');
  const chayPy = async (_, ts) => { const ra = ts.at(-1), t = path.join(d, 'tieng_phim.wav'); writeFileSync(t, 'đúng bản này'); writeFileSync(path.join(ra, 'canh.bin'), Buffer.alloc(16)); writeFileSync(path.join(ra, 'canh.json'), '{"khung":48}'); writeFileSync(path.join(ra, 'them.json'), JSON.stringify({ tieng: [[0, t]], nhac: [] })); return { ma: 0, duoi: [] }; };
  const g = { canh, dai: 2, rong: 640, cao: 360, kho, chayPy }, a = await chuanBiCanh(g); writeFileSync(path.join(d, 'tieng_phim.wav'), 'bản khác'); const b = await chuanBiCanh(g);
  assert.ok(!a.coSan && b.coSan); assert.equal(readFileSync(b.tieng[0][1], 'utf8'), 'đúng bản này');
  // Bộ đọc hỏng một lần: bản thiếu tiếng chỉ dùng cho lần đó, lần sau phải dựng lại và có tiếng.
  let lan = 0; writeFileSync(canh, '# cảnh khác'); const hong = async (l, ts) => { const r = await chayPy(l, ts); if (!lan++) { const f = path.join(ts.at(-1), 'them.json'); writeFileSync(path.join(d, 'tieng_phim.wav'), 'thiếu lời'); writeFileSync(f, JSON.stringify({ ...JSON.parse(readFileSync(f, 'utf8')), thieu_tieng: true, nhac_am: ['không đọc được câu "a", câu này chỉ mấp máy miệng'] })); } return r; };
  const h1 = await chuanBiCanh({ ...g, chayPy: hong }), h2 = await chuanBiCanh({ ...g, chayPy: hong }), h3 = await chuanBiCanh({ ...g, chayPy: hong }); assert.equal(readFileSync(h1.tieng[0][1], 'utf8'), 'thiếu lời'); assert.equal(h1.nhacAm.length, 1); assert.deepEqual([h2.coSan, h2.nhacAm.length, h3.coSan, lan], [false, 0, true, 2]); assert.equal(readFileSync(h3.tieng[0][1], 'utf8'), 'đúng bản này');
});

test('chép đoạn đầu của âm dài đúng độ dài, đúng dữ liệu', () => {
  const a = path.join(GOC, 'dai.wav'), b = path.join(GOC, 'ngan.wav'); writeFileSync(a, wav(5)); assert.equal(chepAm(a, b, 2), 2);
  const w = docWav(b); assert.equal(w.dai, 2); assert.ok(readFileSync(b).subarray(44).equals(readFileSync(a).subarray(44, 44 + w.n))); assert.equal(readFileSync(b).readUInt32LE(4), readFileSync(b).length - 8);
  assert.throws(() => chepAm(path.join(GOC, 'khong_co'), b), /bị hỏng/);
});

test('phim dài giữ đủ bản nhạc; kéo dài phim cũ thì lấy lại bản đủ trong kho; sửa tại chỗ không làm hỏng tệp', async () => {
  const k = moi(); mkdirSync(k.goc, { recursive: true }); const m = await k.voiTam((tam) => { writeFileSync(path.join(tam, 'am.wav'), wav(150, 8000, 1)); return k.catVao(tam, { ten: 'Bài dài', loai: 'nhac' }); }), h = new HangDoi({ thuMuc: path.join(GOC, 'phim_dai_am') }); h.keTiep = () => {};
  const tao = (dai) => h.tao({ ...YC, dai, am_thanh: { giong: false, tu_dong: false, chon: [m.ma] } }), dai = (v) => docWav(h.d(v.id, `${m.ma}.wav`)).dai, a = tao(20), b = await tao(300); assert.deepEqual([dai(a), dai(b)], [90, 150]);
  writeFileSync(h.d(a.id, 'canh.py'), '#'); a.trang_thai = 'xong'; const c = await h.sua(a.id, { yeu_cau: 'dài ra', dai: 140 }); assert.deepEqual([dai(c), c.am_thanh.mon[m.ma].dai], [140, 140]);
  c.trang_thai = 'duyet'; h.ghiAm(c, c.id); c.dai = 20; h.ghiAm(c, c.id); assert.equal(dai(c), 140);
});

test('bảng tạo âm đúng khuôn; công thức xấu bị đưa về an toàn', { skip: !coBang && 'chưa có tuy_chon_am.json' }, () => {
  for (const [loai, l] of Object.entries(BANG_AM.loai)) {
    assert.ok(l.ten, loai); if (loai === 'tu_do') continue; assert.ok(l.truong.length && l.mau_san.length, loai);
    const co = new Set(l.truong.map((t) => t.ma)); for (const t of l.truong) assert.deepEqual(docCongThucAm({ loai, gia_tri: { [t.ma]: t.mac_dinh } }).gia_tri[t.ma], t.mac_dinh, `${loai}.${t.ma}`);
    for (const m of l.mau_san) for (const [k, v] of Object.entries(m.gia_tri)) { assert.ok(co.has(k), `${m.ten}: ${k}`); assert.deepEqual(docCongThucAm({ loai, gia_tri: { [k]: v } }).gia_tri[k], v, `${m.ten}: ${k}`); }
  }
  for (const l of ['__proto__', 'constructor', null]) assert.throws(() => docCongThucAm({ loai: l }));
  const c = docCongThucAm({ loai: 'tu_do', gia_tri: { lop: [...Array(20)].map(() => ({ f: Infinity, to: 1e99, __proto__: { x: 1 }, chu: 'x'.repeat(99), 'a b': 1 })) } }); assert.equal(c.gia_tri.lop.length, 12); assert.deepEqual(c.gia_tri.lop[0], { to: 1e5 }); assert.throws(() => docCongThucAm({ loai: 'tu_do', gia_tri: { lop: 'x' } }), /Tả lại/);
});

test('tạo âm: nghe thử, lưu, chỉnh lại; Claude gợi ý', { skip: !coBang && 'chưa có tuy_chon_am.json' }, async () => {
  let lan = 0; const k = moi({ taoAm: async (vao, ra) => { lan++; writeFileSync(ra, wav(.5 + lan / 10)); } }), L = Object.keys(BANG_AM.loai).find((l) => l !== 'tu_do'), so = BANG_AM.loai[L].truong.find((t) => t.kieu === 'so');
  const r = await k.xem({ loai: L }); assert.match(r.khoa, /^[a-f0-9]{24}$/); assert.ok(existsSync(k.tepThu(r.khoa))); await k.xem({ loai: L }); assert.equal(lan, 1, 'cùng công thức thì dùng lại');
  const c = await k.luu({ loai: L, ten: 'Âm A' }); assert.equal(lan, 1); assert.equal(c.loai, L); await assert.rejects(k.luu({ loai: L, ten: 'âm a' }), /đã có/); await assert.rejects(k.luu({ loai: L, ten: '' }), /đặt tên/);
  const s = await k.luu({ ma: c.ma, loai: L, ten: 'Âm B', gia_tri: { [so.ma]: so.max === so.mac_dinh ? so.min : so.max } }); assert.equal(s.ma, c.ma); assert.equal(s.dai, .7); assert.equal(k.danhSach().length, 1); assert.ok(new KhoAm({ thuMuc: k.goc }).lay(c.ma).cong_thuc);
  const g = await k.goiY({ mo_ta: 'còi tàu' }); assert.equal(g.loai, 'tieng_dong'); assert.ok(!/[<>]/.test(g.ten)); assert.equal(g.loi_nhan, 'Chưa có tiếng hát.'); assert.ok(!('la_lam' in g.gia_tri));
  const t = await k.goiY({ mo_ta: 'GHEP' }); assert.equal(t.ngan, 'moi_truong'); assert.equal((await k.luu({ ...t, ten: 'Đĩa bay' })).loai, 'moi_truong');
  await assert.rejects(k.goiY({ mo_ta: 'RAC' }), /đúng mẫu/); await assert.rejects(k.goiY({ mo_ta: 'LOI' }), /chưa đăng nhập.*bấm Để Claude tạo/); await assert.rejects(k.goiY({ mo_ta: '' }), /tả/); assert.throws(() => docGoiYAm('{"loai":"tu_do","gia_tri":{}}'), /đúng mẫu/);
  assert.ok(nhacTaoAm('x', docCongThucAm({ loai: L })).includes('LẦN SỬA')); await assert.rejects(new KhoAm({ thuMuc: k.goc }).xem({ loai: L, gia_tri: { [so.ma]: (so.min + so.max) / 2 } }), /chưa được cài/i);
});

let srv, cong; before(async () => { srv = taoServer({ am: new KhoAm(), xemMoiTruong: async () => ({ muc: [], san: true }), xemGiong: async () => ({ co: false, ly_do: 'Không có giọng.' }) }); srv.hang.keTiep = () => {}; cong = (await moCong(srv, 30000 + (process.pid % 20000))).cong; }); after(() => { srv.close(); srv.closeAllConnections?.(); });
const goi = (duong, { than, dau = {} } = {}) => new Promise((ok, hong) => { const q = http.request({ host: '127.0.0.1', port: cong, path: duong, method: than === undefined ? 'GET' : 'POST', headers: { host: `127.0.0.1:${cong}`, ...(than === undefined ? {} : { 'content-type': Buffer.isBuffer(than) ? 'application/octet-stream' : 'application/json' }), ...dau } }, (s) => { const b = []; s.on('data', (c) => b.push(c)).on('end', () => { const t = Buffer.concat(b); let j; try { j = JSON.parse(t); } catch { /* không phải JSON */ } ok({ ma: s.statusCode, dau: s.headers, t, j }); }); }); q.on('error', hong); q.end(than === undefined ? undefined : Buffer.isBuffer(than) ? than : JSON.stringify(than)); });

test('qua máy chủ: nhập, nghe, sửa, làm phim; không có giọng đọc thì không hứa với Claude', { skip: !coFf && 'máy không có ffmpeg' }, async () => {
  const r = await goi('/api/am-thanh/nhap', { than: wav(), dau: { 'x-ten': encodeURIComponent('Sấm rền.wav'), 'x-loai': 'moi_truong' } }); assert.equal(r.ma, 201, r.t.toString()); assert.equal(r.j.ten, 'Sấm rền'); assert.equal(r.j.loai, 'moi_truong');
  const n = await goi(`/am/${r.j.ma}.wav`, { dau: { range: 'bytes=0-3' } }); assert.deepEqual([n.ma, n.t.toString(), n.dau['content-type']], [206, 'RIFF', 'audio/wav']);
  assert.equal((await goi('/api/am-thanh/nhap', { than: wav(), dau: { 'content-type': 'audio/wav' } })).ma, 415); assert.equal((await goi('/api/am-thanh/nhap', { than: wav(), dau: { origin: 'http://evil.com' } })).ma, 403); assert.equal((await goi('/api/am-thanh/nhap', { than: Buffer.from('x'), dau: { 'x-ten': '%E0%A4%A' } })).ma, 400);
  for (const u of ['/am/../x.wav', '/am/am_zzzzzz.wav', '/am-thu/..%2fa.wav', `/am-thu/${'a'.repeat(24)}.wav`]) assert.equal((await goi(u)).ma, 404, u);
  assert.equal((await goi(`/api/am-thanh/${r.j.ma}/sua`, { than: { ten: 'Sấm to' } })).j.ten, 'Sấm to'); assert.equal((await goi('/api/kho')).j.am.ds[0].ten, 'Sấm to');
  await goi('/api/trang-thai'); await new Promise((x) => setTimeout(x, 50)); assert.deepEqual((await goi('/api/trang-thai')).j.giong, { co: false, ly_do: 'Không có giọng.' });
  const p = await goi('/api/viec', { than: { ...YC, am_thanh: { giong: true, tu_dong: true, chon: [r.j.ma] } } }); assert.equal(p.ma, 201); const v = srv.hang.lay(p.j.id); assert.deepEqual([v.am_thanh.giong, v.am_thanh.tu_dong], [false, true]);
  assert.equal((await goi(`/api/am-thanh/${r.j.ma}/xoa`, { than: {} })).ma, 200); assert.equal((await goi('/api/kho')).j.am.ds.length, 0); assert.ok(existsSync(srv.hang.d(v.id, `${r.j.ma}.wav`)));
});

test('máy chưa có Python hay bộ giọng thì nói lý do', async () => { const g = await kiemGiong(); assert.equal(g.co, false); assert.ok(g.ly_do.length > 20); });

test('giọng đọc: bản đầy đủ hay bản tải về đều được chỉ đúng chỗ cho bộ dựng hình', async () => {
  const { envDung, thuMucGiong } = await import('../moi_truong.mjs'), day = path.join(GOC, 'bo_chay', 'giong'), tai = path.join(GOC, 'mt', 'giong');
  rmSync(day, { recursive: true, force: true, maxRetries: 20, retryDelay: 250 }); assert.equal(thuMucGiong(), null); assert.equal(envDung().NTV_GIONG, undefined);
  for (const d of [tai, day]) { mkdirSync(d, { recursive: true }); writeFileSync(path.join(d, 'piper'), 'x'); writeFileSync(path.join(d, 'piper.exe'), 'x'); assert.notEqual(thuMucGiong(), d, 'mới có piper thì chưa đủ'); giongGia(d); assert.equal(envDung().NTV_GIONG, d); }
  // Bản kèm theo thiếu thư viện thì dùng bản tải về; cả hai thiếu thì coi như chưa có để Cài đặt tải lại.
  for (const [d, con] of [[day, tai], [tai, null]]) { for (const t of ['espeak-ng.dll', 'libespeak-ng.so.1']) writeFileSync(path.join(d, t), ''); assert.equal(thuMucGiong(), con); }
  for (const d of [tai, day]) rmSync(d, { recursive: true, force: true, maxRetries: 20, retryDelay: 250 });
});

test('giọng của nhân vật tự tạo: mã nào cũng có trong bộ giọng, đổi giọng không dựng lại ảnh', async () => {
  const { BANG, Xuong, docCongThuc } = await import('../tu_tao.mjs'), py = readFileSync(path.join(T, '..', '..', 'nguon', 'giong_noi.py'), 'utf8'), x = new Xuong();
  for (const loai of ['thu', 'xe']) {
    const t = BANG.nhan_vat.loai[loai].truong.find((o) => o.ma === 'giong'); assert.equal(t.mac_dinh, 'tu_dong');
    for (const c of t.chon) if (c.ma !== 'tu_dong') assert.match(py, new RegExp(`^    '${c.ma}': dict\\(ten=`, 'm'), c.ma);
    const ct = (giong) => docCongThuc({ nhom: 'nhan_vat', loai, gia_tri: { giong } }); assert.equal(ct('be').gia_tri.giong, 'be'); assert.equal(ct('la').gia_tri.giong, 'tu_dong'); assert.equal(x.khoa(ct('be')), x.khoa(ct('ong')));
  }
});

test('phim thiếu tiếng thì nói cho người dùng, chuyện canh giờ thì không', async () => {
  const { nhacAm } = await import('../viec.mjs');
  assert.equal(nhacAm(undefined), undefined); assert.equal(nhacAm(['câu "a" (giây 1) đã được đọc nhanh hơn 20% cho kịp hết phim; nên bớt chữ']), undefined);
  assert.match(nhacAm(["không phát được âm 'am_a' ở giây 1: tệp hỏng"]), /^Phim thiếu một phần tiếng: không phát được/);
});

test('âm người dùng tự chọn mà cảnh quên: nhờ Claude một lần, vẫn thiếu thì có phim và nói rõ', async () => {
  const k = moi(), mua = await dat(k, 'Mưa'), ken = await dat(k, 'Kèn của bé'), { nhacAm } = await import('../viec.mjs');
  const h = new HangDoi({ thuMuc: path.join(GOC, 'phim_quen') }); h.keTiep = () => {}; const py = process.env.NTV_PYTHON; process.env.NTV_PYTHON = process.execPath;
  try {
    for (const kieu of ['sua_duoc', 'van_quen', 'claude_loi']) {
      const v = h.tao({ ...YC, prompt: 'Hổ chạy, có Kèn của bé', am_thanh: { giong: false, tu_dong: false, chon: [mua.ma] } }), canh = h.d(v.id, 'canh.py'); let hoi = 0, dung = [ken.ma];
      h.vietCanh = async (x, _, loi) => { hoi++; writeFileSync(canh, `# bản ${hoi}`); x.canh_xong = true; if (!loi) return; assert.match(loi, /Mưa/); if (kieu === 'sua_duoc') dung = [ken.ma, mua.ma]; if (kieu === 'claude_loi') throw new Error('hết lượt'); };
      h.render = async (x) => { if (!dung.includes(mua.ma) && !x.da_hoi_am) throw Object.assign(new Error('Cảnh chưa dùng âm "Mưa"'), { taiCanh: true, thieuAm: true }); h.ghiAmDung(x, [], dung); };
      await h.lam(v, {}); assert.equal(hoi, 2, kieu); assert.deepEqual(v.am_dung, dung);
      if (kieu === 'sua_duoc') assert.equal(v.nhac_am, undefined); else assert.match(v.nhac_am, /^Chưa đưa được “Mưa” vào phim/);
      assert.equal(readFileSync(canh, 'utf8'), kieu === 'claude_loi' ? '# bản 1' : '# bản 2');
    }
  } finally { process.env.NTV_PYTHON = py; }
  assert.match(nhacAm(["không phát được âm “a” ở giây 1"], ['Mưa']), /^Phim thiếu một phần tiếng: .*Chưa đưa được “Mưa”/);
});

test('qua máy chủ: hỏi trước tên âm; ổ đĩa đầy thì nói đúng là đầy', async () => {
  const cu = [srv.am.sua, srv.hang.tao], day = () => { throw Object.assign(new Error('ENOSPC: no space left on device, write'), { code: 'ENOSPC' }); };
  AM.clear(); AM.set('am_aaaaaa', { ma: 'am_aaaaaa', ten: 'mua_rung' }); assert.deepEqual((await goi('/api/am-thanh/goi-ten', { than: { ke: 'lấy mưa rừng, trống cơm trong kho' } })).j, { dung: ['mua_rung'], gan: [], thieu: ['trống cơm'] });
  try { srv.am.sua = day; srv.hang.tao = day; for (const [u, than] of [['/api/am-thanh/am_aaaaaa/sua', { ten: 'x' }], ['/api/viec', YC]]) { const r = await goi(u, { than }); assert.equal(r.ma, 500); assert.match(r.j.loi, /^Ổ đĩa đã đầy/); } } finally { [srv.am.sua, srv.hang.tao] = cu; }
});
