// Khung hình dọc, vuông; phụ đề, logo, ảnh bìa; bảng phân cảnh. Ghép thật bằng ffmpeg nếu máy có, phần vẽ dùng đồ giả.
import test, { after, before } from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { chmodSync, existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const T = path.dirname(fileURLToPath(import.meta.url)), GOC = mkdtempSync(path.join(tmpdir(), 'ntv hậu 100% kỳ '));
const PY = path.join(GOC, 'py.mjs'), TD = path.join(T, 'trinh_duyet_gia.mjs');
Object.assign(process.env, { NTV_DU_AN: path.join(GOC, 'du_an'), NTV_TU_TAO: path.join(GOC, 'tu_tao'), NTV_KHO_AM: path.join(GOC, 'kho_am'), NTV_KHO_TN: path.join(GOC, 'kho_tn'), NTV_MOI_TRUONG: path.join(GOC, 'mt'), NTV_CLAUDE: path.join(T, 'claude_gia.mjs'), NTV_PYTHON: PY, PHIM_MAY_VE: 'CYCLES', NTV_KIEU_VE: 'nhanh', NTV_TRINH_DUYET: TD });
// Bộ dựng hình giả: cảnh 2 giây, hai cú máy, hai câu nói, câu sau bằng tệp giọng.
writeFileSync(PY, `#!/usr/bin/env node
import { appendFileSync, mkdirSync, writeFileSync } from 'node:fs'; import path from 'node:path';
const [, viec, canh, rong, cao, dai, ra] = process.argv.slice(2); if (viec !== 'nhanh') process.exit(9);
appendFileSync(path.join(path.dirname(canh), 'co.log'), rong + 'x' + cao + '\\n'); mkdirSync(ra, { recursive: true });
writeFileSync(path.join(ra, 'canh.json'), JSON.stringify({ phien_ban: 1, fps: 24, khung: dai * 24, rong: 1, cao: 1, may: {}, dong: [] })); writeFileSync(path.join(ra, 'canh.bin'), Buffer.alloc(16));
writeFileSync(path.join(ra, 'them.json'), JSON.stringify({ tieng: [], nhac: [], phan_canh: { bia: 1.5, cu: [{ tu: 0, den: 1, anh: .5, may: 'Máy chạy theo', co: 'Toàn thân', ai: ['ho'], ke: 'Hổ gầm' }, { tu: 1, den: 2, anh: 1.5, may: 'Máy đứng yên', co: 'Cận cảnh', ai: ['ho'] }], loi: [{ tu: .1, den: .9, ai: 'ho', chu: 'Đứng lại!' }, { tu: 1.1, den: 1.8, ai: 'ho', tep: 'giong_1.wav' }] } }));
`); chmodSync(PY, 0o755); chmodSync(TD, 0o755);
const { tenTai } = await import('../thu_vien.mjs');
const H = await import('../hau_ky.mjs'), { taoServer, moCong } = await import('../server.mjs'), { coHinh, docYeuCau, loiNhac } = await import('../kho.mjs');
const coFf = spawnSync('ffmpeg', ['-hide_banner', '-filters']).stdout?.toString() ?? '', dung = / ass /.test(coFf) && / xfade /.test(coFf);
const LOGO = () => { const f = path.join(GOC, 'l.png'); spawnSync('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'lavfi', '-i', 'color=c=0xff0000:s=200x100', '-frames:v', '1', f]); return readFileSync(f).toString('base64'); };
let srv, goc; const YC = { prompt: 'Hổ chạy trong rừng', boi_canh: 'rung', chat_luong: 'nhap', dai: 2, nhan_vat: [{ ten: 'ho' }], loi_thoai: [] };
const goi = async (d, than) => { const r = await fetch(goc + d, than === undefined ? {} : { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(than) }), b = Buffer.from(await r.arrayBuffer()); let j; try { j = JSON.parse(b); } catch { /* tệp */ } return { ma: r.status, b, j, dau: r.headers }; };
const viec = (id) => srv.hang.ds.get(id);
const toi = async (id, tt) => { for (let i = 0; i < 700; i++) { const v = viec(id); if (v.trang_thai === tt) return v; if (['loi', 'huy'].includes(v.trang_thai)) throw new Error(v.loi ?? v.trang_thai); await new Promise((r) => setTimeout(r, 40)); } throw new Error(`${id} chưa tới ${tt}: ${viec(id).trang_thai} ${viec(id).buoc}`); };
const co = (f) => /, (\d+x\d+)[ ,]/.exec(spawnSync('ffmpeg', ['-hide_banner', '-i', f]).stderr.toString())?.[1], lau = (f) => { const m = /Duration: \d+:(\d+):([\d.]+)/.exec(spawnSync('ffmpeg', ['-hide_banner', '-i', f]).stderr.toString()); return +m[1] * 60 + +m[2]; };
/** Màu trung bình của một ô trong khung ở giây t. */
const mau = (f, t, o) => [...spawnSync('ffmpeg', ['-loglevel', 'error', '-ss', String(t), '-i', f, '-frames:v', '1', '-vf', `crop=${o},scale=1:1:flags=area`, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-']).stdout];

before(async () => { srv = taoServer({ xemMoiTruong: async () => ({ muc: [], san: true }) }); goc = `http://127.0.0.1:${(await moCong(srv, 21000 + (process.pid % 20000))).cong}`; });
after(async () => { await srv.hang.tat(); srv.close(); srv.closeAllConnections?.(); try { rmSync(GOC, { recursive: true, force: true, maxRetries: 20, retryDelay: 250 }); } catch { /* Windows còn giữ tệp tạm */ } });

test('khung hình: cỡ đúng cho ngang, dọc, vuông ở mọi độ phân giải; phim cũ không ghi thì là ngang', () => {
  const c = (chat_luong, ti_le) => coHinh({ chat_luong, ti_le }).slice(0, 2).join('x');
  assert.deepEqual([c('dep'), c('dep', 'ngang'), c('dep', 'doc'), c('dep', 'vuong'), c('2k', 'doc'), c('4k', 'doc'), c('4k', 'vuong'), c('nhap', 'doc'), c('nhap', 'vuong')], ['1920x1080', '1920x1080', '1080x1920', '1080x1080', '1440x2560', '2160x3840', '2160x2160', '360x640', '480x480']);
  assert.throws(() => docYeuCau({ ...YC, ti_le: 'constructor' }), /Khung hình/); assert.throws(() => docYeuCau({ ...YC, kieu_quay: 'x' }), /Kiểu quay/);
  const { yc } = docYeuCau(YC); assert.deepEqual([yc.ti_le, yc.phu_de, yc.duyet, yc.kieu_quay], ['ngang', true, false, 'tu_dong']);
  const p = loiNhac({ ...yc, id: 'abcdef1', ti_le: 'doc', dai: 15, kieu_quay: 'hai_nhanh' }); assert.match(p, /DỌC 9:16/); assert.match(p, /5 đến 8 cú máy cho 15 giây/); assert.match(p, /Hài nhanh/); assert.match(p, /# CÚ 1 \| 0-2\.2/);
});

test('phụ đề: ngắt dòng cân, câu dài chia theo giờ nói, không lấn câu sau, tắt đúng lúc cắt máy', () => {
  assert.deepEqual(H.xuongDong('Đứng lại ngay! Bánh chưng đó là của bà ngoại', 30), ['Đứng lại ngay!', 'Bánh chưng đó là của bà ngoại']); assert.equal(H.xuongDong('a'.repeat(50), 30), null);
  const dai = 'Đứng lại ngay! Bánh chưng đó là của bà ngoại ta gói từ sáng sớm, trả đây mau lên nào các bạn ơi!', ds = H.tachCau({ chu: dai, tu: 1, den: 5, ai: 'ho' }, 24);
  assert.ok(ds.length >= 2); assert.equal(ds[0].tu, 1); assert.ok(Math.abs(ds.at(-1).den - 5) < 1e-9); assert.equal(ds.flatMap((d) => d.dong).join(' '), dai);
  for (const [i, d] of ds.entries()) { assert.ok(d.dong.length <= 2 && d.dong.every((x) => x.length <= 24)); if (i) assert.equal(d.tu, ds[i - 1].den); }
  const kho = { dai: 6, rong: 1080, cao: 1920 }, a = H.xepPhuDe([{ tu: 0, den: 1, ai: 'a', chu: 'Một' }, { tu: 1.1, den: 2, ai: 'b', chu: 'Hai' }], { ...kho, cat: [2.1] });
  assert.ok(a[0].den <= 1.1); assert.equal(a[1].den, 2.1); assert.ok(!a.some((x) => x.dong[0].startsWith('–')));
  assert.ok(H.xepPhuDe([{ tu: 0, den: 2, ai: 'a', chu: 'Một' }, { tu: 1, den: 3, ai: 'b', chu: 'Hai' }], kho).every((x) => x.dong[0].startsWith('– ')), 'hai người nói cùng lúc');
  assert.deepEqual(H.xepPhuDe([{ tu: 7, den: 8, ai: 'a', chu: 'Muộn' }, { tu: 1, den: 2, ai: 'a', chu: '' }], kho), []);
  assert.equal(H.vietSrt([{ tu: 1.5, den: 62.25, dong: ['Ừ', 'ơ'] }], 1.2), '1\r\n00:00:02,700 --> 00:01:03,450\r\nỪ\r\nơ\r\n');
  const ass = H.vietAss([{ tu: 0, den: 1, dong: ['{\\pos(1,1)}Hì', 'hì'] }], { rong: 1920, cao: 1080 }); assert.ok(ass.includes('Dialogue: 0,0:00:00.00,0:00:01.00,Duoi,,0,0,0,,(/pos(1,1))Hì\\Nhì'), 'lời thoại không thành lệnh');
  assert.ok(H.khoChu(1080, 1920).day >= 1920 * .18, 'khung dọc chừa chỗ cho nút của TikTok');
});

test('logo: chỉ nhận PNG thật, nhớ cách đặt, bỏ được', { skip: !dung }, async () => {
  assert.equal((await goi('/api/logo', { png: Buffer.from('<svg/>').toString('base64') })).ma, 400); assert.equal((await goi('/api/kho')).j.logo, null);
  const r = await goi('/api/logo', { png: LOGO(), sang: true }); assert.equal(r.ma, 200, r.b.toString()); assert.deepEqual([r.j.goc, r.j.mo_dau, r.j.sang], ['phai', false, true]);
  assert.equal((await goi('/logo-rieng.png')).dau.get('content-type'), 'image/png');
  await goi('/api/logo', { png: LOGO(), sang: false }); assert.equal((await goi('/api/viec', { ...YC, logo: { goc: '../x' } })).ma, 400);
});

test('khung dọc, phụ đề, logo góc, màn mở đầu và kết: đúng cỡ, đúng giây, bật tắt không vẽ lại', { skip: !dung }, async () => {
  const wav = Buffer.alloc(48); wav.write('RIFF', 0); wav.write('WAVEfmt ', 8); wav.writeUInt32LE(16, 16); wav.writeUInt16LE(1, 20); wav.writeUInt16LE(1, 22); wav.writeUInt16LE(16, 34); wav.write('data', 36);
  const { j } = await goi('/api/viec', { ...YC, ti_le: 'doc', loi_thoai: [{ ai: 'ho', loi: 'Trả bánh đây!', wav: wav.toString('base64') }], logo: { goc: 'trai', mo_dau: true, ket: true } }), id = j.id, v = await toi(id, 'xong'), f = srv.hang.d(id, 'phim.mp4');
  assert.equal(v.nhac_hau, undefined); assert.equal(readFileSync(srv.hang.d(id, 'co.log'), 'utf8').trim(), '1080x1920', 'bộ dựng hình biết khung dọc');
  assert.equal(co(f), '360x640'); assert.ok(Math.abs(lau(f) - 4.4) < .06, `dài ${lau(f)}`); assert.equal(co(srv.hang.d(id, 'phim_sach.mp4')), '360x640');
  const srt = (await goi(`/api/viec/${id}/srt`)); assert.match(srt.dau.get('content-disposition'), /\.srt/); assert.match(srt.b.toString(), /00:00:01,300 --> [\s\S]*Đứng lại!/); assert.match(srt.b.toString(), /Trả bánh đây!/, 'câu có giọng thu sẵn lấy chữ người dùng gõ');
  const g = mau(f, 2, '40:20:22:50'); assert.ok(g[0] > 180 && g[1] < 90, `logo đỏ ở góc trái: ${g}`); const m = mau(f, .9, '60:20:150:310'); assert.ok(m[0] > 200 && m[1] < 40, `màn mở đầu: ${m}`); assert.ok(mau(f, .9, '40:40:5:5').every((x) => x > 245), 'nền trắng');
  const trang = (tep, t) => { const p = spawnSync('ffmpeg', ['-loglevel', 'error', '-ss', String(t), '-i', tep, '-frames:v', '1', '-vf', 'crop=300:60:30:452', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-']).stdout; let n = 0; for (let i = 0; i < p.length; i += 3) if (Math.min(p[i], p[i + 1], p[i + 2]) > 235) n++; return n; };
  assert.ok(trang(f, 1.8) > 150, `có chữ trắng ở phần dưới: ${trang(f, 1.8)}`); assert.equal(trang(srv.hang.d(id, 'phim_sach.mp4'), .6), 0);
  const soLan = readFileSync(srv.hang.d(id, 'co.log'), 'utf8').length;
  assert.equal((await goi(`/api/viec/${id}/hoan-thien`, { phu_de: false, logo: null })).ma, 200); assert.ok(!existsSync(srv.hang.d(id, 'phim_sach.mp4'))); assert.ok(Math.abs(lau(f) - 2) < .05); assert.match(readFileSync(srv.hang.d(id, 'phim.srt'), 'utf8'), /00:00:00,100/);
  assert.equal((await goi(`/api/viec/${id}/hoan-thien`, { phu_de: true, logo: null })).ma, 200); assert.ok(existsSync(srv.hang.d(id, 'phim_sach.mp4'))); assert.ok(Math.abs(lau(f) - 2) < .05); assert.equal(readFileSync(srv.hang.d(id, 'co.log'), 'utf8').length, soLan, 'không dựng lại');
  assert.ok(!readdirSync(srv.hang.d(id)).some((x) => /^hk_|_ghep|_tam/.test(x)), 'dọn tệp tạm');
  // ảnh bìa
  const b0 = readFileSync(srv.hang.d(id, 'bia.png')); assert.equal((await goi(`/api/viec/${id}/bia`, { giay: .1 })).ma, 200); assert.ok(!b0.equals(readFileSync(srv.hang.d(id, 'bia.png')))); assert.equal((await goi(`/api/viec/${id}/bia`, { giay: 'x; rm' })).ma, 400); assert.equal((await goi(`/api/viec/${id}/bia`, { giay: 99 })).ma, 400);
  assert.match((await goi(`/api/viec/${id}/tai-bia`)).dau.get('content-disposition'), /\.png/);
  // xuất khung khác từ cùng cảnh, không gọi Claude, giữ phụ đề
  const r = await goi(`/api/viec/${id}/ban-dep`, { chat_luong: 'dep', ti_le: 'vuong' }); assert.equal(viec(r.j.id).ti_le, 'vuong'); assert.match(tenTai(viec(r.j.id)), / - 1080p vuong\.mp4$/); assert.equal(viec(r.j.id).phu_de, true); assert.equal((await goi(`/api/viec/${r.j.id}/huy`, {})).ma, 200);
  assert.equal((await goi(`/api/viec/${id}/ban-dep`, { chat_luong: 'dep', ti_le: 'x' })).ma, 400);
});

test('bảng phân cảnh: dừng chờ duyệt, sửa riêng một cú tại chỗ, duyệt rồi mới vẽ', { skip: !dung }, async () => {
  const id = (await goi('/api/viec', { ...YC, duyet: true })).j.id, v = await toi(id, 'duyet'); assert.ok(!existsSync(srv.hang.d(id, 'phim.mp4')));
  const b = (await goi(`/api/viec/${id}/phan-canh`)).j; assert.equal(b.cho_duyet, true); assert.deepEqual(b.cu.map((c) => [c.ke, c.ai[0], c.loi.map((l) => l.chu).join()]), [['Hổ gầm', 'Hổ Vằn Lửa', 'Đứng lại!'], [undefined, 'Hổ Vằn Lửa', '']]);
  assert.equal((await goi(`/api/viec/${id}/cu/02`)).dau.get('content-type'), 'image/png'); assert.equal((await goi(`/api/viec/${id}/cu/09`)).ma, 404); assert.equal((await goi(`/api/viec/${id}/cu/..%2f`)).ma, 404); assert.equal(co(srv.hang.d(id, 'cu_01.png')), '640x360');
  assert.equal((await goi(`/api/viec/${id}/sua`, { yeu_cau: 'thấp hơn', cu: 7 })).ma, 400); assert.equal((await goi(`/api/viec/${id}/sua`, { yeu_cau: 'thấp hơn', cu: '1' })).ma, 400);
  const so = srv.hang.ds.size, r = await goi(`/api/viec/${id}/sua`, { yeu_cau: 'máy thấp hơn', cu: 2 }); assert.equal(r.j.id, id, 'sửa tại chỗ'); assert.equal(srv.hang.ds.size, so);
  await toi(id, 'duyet'); const g = readFileSync(path.join(process.env.NTV_DU_AN, 'goi.jsonl'), 'utf8').trim().split('\n').map((l) => JSON.parse(l).p).filter((p) => p.includes(id)); assert.equal(g.length, 2); assert.match(g[1], /Chỉ sửa cú máy số 2, từ giây 1\.0 đến giây 2\.0[\s\S]*máy thấp hơn/);
  assert.equal((await goi(`/api/viec/${id}/ve`, {})).ma, 200); await toi(id, 'xong'); assert.equal((await goi(`/api/viec/${id}/ve`, {})).ma, 400); assert.ok(existsSync(srv.hang.d(id, 'phim.srt'))); assert.equal(v.nhac_hau, undefined);
  writeFileSync(srv.hang.d(id, 'canh.py'), '# khác\n'); // Claude giả luôn viết một nội dung
  const s = await goi(`/api/viec/${id}/sua`, { yeu_cau: 'cười to', cu: 1 }); assert.notEqual(s.j.id, id, 'phim đã xong thì làm bản mới'); await toi(s.j.id, 'duyet');
});

test('phim làm từ bản app cũ: vẫn xem, tải được; không có lời thì báo rõ', { skip: !dung }, async () => {
  const id = '20250101000000abcdef', d = path.join(process.env.NTV_DU_AN, id); mkdirSync(d, { recursive: true }); spawnSync('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'lavfi', '-i', 'testsrc2=s=640x360:r=24:d=2', path.join(d, 'phim.mp4')]); writeFileSync(path.join(d, 'canh.py'), '# cũ\n');
  const v = { id, prompt: 'x', boi_canh: 'rung', chat_luong: 'nhap', dai: 2, nhan_vat: [], loi_thoai: [], tieu_de: 'Cũ', trang_thai: 'xong', tao_luc: 1 }; srv.hang.ds.set(id, v);
  const k = (await goi('/api/trang-thai')).j.viec.find((x) => x.id === id); assert.deepEqual([k.co_phan_canh, k.co_srt], [false, false]); assert.equal((await goi(`/api/viec/${id}/phan-canh`)).ma, 404); assert.equal((await goi(`/api/viec/${id}/srt`)).ma, 404);
  assert.match((await goi(`/api/viec/${id}/hoan-thien`, { phu_de: true, logo: null })).j.loi, /không có lời thoại/); assert.equal((await goi(`/api/viec/${id}/bia`, { giay: 1 })).ma, 200);
  assert.equal((await goi(`/api/viec/${id}/hoan-thien`, { phu_de: false, logo: { goc: 'phai' } })).ma, 200); assert.ok(existsSync(path.join(d, 'phim_sach.mp4')));
});

test('phụ đề không bao giờ có dòng ngược giờ; từ kéo dài được rút cho vừa khung', () => {
  const chu = 'Đứng lại ngay! Bánh chưng đó là của bà ngoại ta gói từ sáng sớm, trả đây mau lên nào các bạn ơi, ta đói lắm rồi!';
  for (const tu of [4.5, 5.3, 5.9]) { const ds = H.xepPhuDe([{ tu, den: 9, ai: 'a', chu }], { dai: 6, rong: 1080, cao: 1920 }); assert.ok(tu > 5.8 || ds.length); for (const d of ds) assert.ok(d.den - d.tu >= .05 && d.den <= 6 && d.dong.length <= 2, JSON.stringify(d)); }
  for (const w of ['GRỪMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMM!', 'hú' + 'ú'.repeat(40), 'x'.repeat(3) + 'abcdef'.repeat(8)]) assert.ok(H.rutTu(w, 22).length <= 22, H.rutTu(w, 22));
  assert.equal(H.rutTu('Nghiêng!', 22), 'Nghiêng!');
});

test('hủy lúc ghép phụ đề: phim đã vẽ vẫn xem được, ghép tiếp được, không vẽ lại', { skip: !dung }, async () => {
  const { HangDoi } = await import('../viec.mjs'), goc_ = HangDoi.prototype.ghepLop, ve_ = HangDoi.prototype.render; let toiGhep, lan = 0; HangDoi.prototype.render = function (...a) { lan++; return ve_.apply(this, a); }; const den = new Promise((r) => { toiGhep = r; });
  HangDoi.prototype.ghepLop = async function (v, chayFf) { toiGhep(v.id); await chayFf(process.execPath, ['-e', 'setTimeout(() => {}, 30000)']); };
  try {
    const id = (await goi('/api/viec', { ...YC, prompt: 'hủy lúc ghép' })).j.id; await den; await goi(`/api/viec/${id}/huy`, {}); const v = await toi(id, 'xong');
    assert.match(v.nhac_hau, /chưa có phụ đề/); assert.equal((await goi(`/api/viec/${id}/tai`)).ma, 200); assert.ok(existsSync(srv.hang.d(id, 'phim.srt')));
    HangDoi.prototype.ghepLop = goc_; const n = lan;
    assert.equal((await goi(`/api/viec/${id}/hoan-thien`, { phu_de: true, logo: null })).ma, 200); assert.ok(existsSync(srv.hang.d(id, 'phim_sach.mp4')));
    Object.assign(viec(id), { trang_thai: 'gian_doan' }); await goi(`/api/viec/${id}/lam-lai`, {}); await toi(id, 'xong'); assert.equal(lan, n, 'tắt app giữa chừng rồi làm tiếp: chỉ ghép lại'); assert.ok(Math.abs(lau(srv.hang.d(id, 'phim.mp4')) - 2) < .05);
    writeFileSync(srv.hang.d(id, 'canh.py'), '# khác\n'); Object.assign(viec(id), { trang_thai: 'gian_doan' }); await goi(`/api/viec/${id}/lam-lai`, {}); await toi(id, 'xong'); assert.ok(lan > n, 'cảnh đổi thì phải vẽ lại');
    // phim chạy hết: khung cuối vẫn lấy được làm ảnh bìa
    for (const logo of [null, { goc: 'phai', mo_dau: true, ket: true }]) { await goi('/api/logo', { png: LOGO() }); await goi(`/api/viec/${id}/hoan-thien`, { phu_de: true, logo }); const l = lau(srv.hang.d(id, 'phim.mp4')); for (const g of [l, l - .04, l - 1.3]) assert.equal((await goi(`/api/viec/${id}/bia`, { giay: g })).ma, 200, `giây ${g}`); }
    // logo hỏng ruột: phụ đề vẫn có
    const b = readFileSync(srv.hang.d(id, 'logo.png')); b.fill(7, 60, b.length - 12); assert.equal((await goi('/api/logo', { png: b.toString('base64') })).ma, 400);
    await goi('/api/logo', { xoa: true }); writeFileSync(srv.hang.d(id, 'logo.png'), b); assert.equal((await goi(`/api/viec/${id}/hoan-thien`, { phu_de: true, logo: { goc: 'phai', mo_dau: true } })).ma, 200);
    assert.match(viec(id).nhac_hau, /Ảnh logo không đọc được/); assert.ok(existsSync(srv.hang.d(id, 'phim_sach.mp4'))); assert.ok(Math.abs(lau(srv.hang.d(id, 'phim.mp4')) - 2) < .05);
  } finally { HangDoi.prototype.ghepLop = goc_; HangDoi.prototype.render = ve_; }
});

test('đang chờ duyệt, sửa rồi hủy thì về lại bảng phân cảnh cũ', { skip: !dung }, async () => {
  const id = (await goi('/api/viec', { ...YC, duyet: true })).j.id; await toi(id, 'duyet'); const f = srv.hang.d(id, 'canh.py'), cu = readFileSync(f, 'utf8');
  await goi(`/api/viec/${id}/sua`, { yeu_cau: 'khác đi', cu: 1 }); writeFileSync(f, '# dở dang'); await goi(`/api/viec/${id}/huy`, {}); await toi(id, 'duyet');
  assert.equal(readFileSync(f, 'utf8'), cu); assert.equal(viec(id).yeu_cau, undefined); assert.ok(existsSync(srv.hang.d(id, 'cu_01.png'))); assert.ok(!existsSync(srv.hang.d(id, 'truoc_sua'))); assert.ok(!viec(id).sua_hong, 'tự bỏ thì không phải lỗi');
  // Claude sửa không được: về bảng cũ kèm dấu báo lỗi, gửi lại hoặc bấm vẽ thì dấu đó mất
  await goi(`/api/viec/${id}/sua`, { yeu_cau: 'CHUA_DANG_NHAP' }); await toi(id, 'duyet'); assert.equal(viec(id).sua_hong, true); assert.match(viec(id).buoc, /^Chưa sửa được: .*trước đó vẫn còn/); assert.doesNotMatch(viec(id).buoc, /Làm lại/); assert.equal(readFileSync(f, 'utf8'), cu);
  // cảnh Claude sửa không chạy được: nói bằng lời thường, không đưa lỗi của mã ra trang
  const bang = srv.hang.bangPhanCanh; srv.hang.bangPhanCanh = async () => { writeFileSync(f, '# cảnh hỏng'); throw Object.assign(new Error('Dòng 9 của canh.py: NameError: x'), { taiCanh: true }); };
  try { await goi(`/api/viec/${id}/sua`, { yeu_cau: 'khác nữa' }); await toi(id, 'duyet'); } finally { srv.hang.bangPhanCanh = bang; } assert.match(viec(id).buoc, /^Chưa sửa được: cảnh Claude sửa chưa chạy được/); assert.doesNotMatch(viec(id).buoc, /canh\.py|Error/); assert.equal(viec(id).sua_hong, true);
  assert.equal((await goi(`/api/viec/${id}/ve`, {})).ma, 200); assert.ok(!viec(id).sua_hong); await toi(id, 'xong');
  // tên bản xuất khác giữ được đuôi phân biệt
  await goi(`/api/viec/${id}/doi-ten`, { ten: 'Hổ Vằn Lửa đòi vượt Bác Buýt trên đường rừng, bị bác nhắc khéo nên ngượng ngùng chạy theo sau' });
  const r = await goi(`/api/viec/${id}/ban-dep`, { chat_luong: 'dep', ti_le: 'doc' }); assert.match(tenTai(viec(r.j.id)), / - 1080p doc\.mp4$/); await goi(`/api/viec/${r.j.id}/huy`, {});
});

test('trình duyệt ngắt giữa chừng thì tệp phim được đóng', { skip: !dung && 'ffmpeg thiếu ass hoặc xfade' }, async () => {
  const id = [...srv.hang.ds.values()].find((v) => v.trang_thai === 'xong').id, f = srv.hang.d(id, 'phim.mp4'); writeFileSync(f, Buffer.alloc(30e6));
  const { readlinkSync } = await import('node:fs'), { dangMo } = await import('./ci/tam_ngung.mjs'), mo = () => process.platform === 'win32' ? dangMo(f) : readdirSync('/proc/self/fd').filter((x) => { try { return readlinkSync(`/proc/self/fd/${x}`) === f; } catch { return false; } }).length;
  for (let i = 0; i < 4; i++) { const a = new AbortController(), r = await fetch(`${goc}/api/viec/${id}/phim`, { signal: a.signal }); await r.body.getReader().read(); if (!i) assert.ok(mo(), 'đang gửi thì tệp phải đang mở'); a.abort(); }
  for (let i = 0; i < 40 && mo(); i++) await new Promise((r) => setTimeout(r, 50)); assert.equal(mo(), 0);
});

test('ghép phụ đề: ổ đầy thì báo đúng và dừng, lỗi khác không lẫn số đo tiến độ; dọn thư mục sót từ lần app bị tắt ngang', async () => {
  const tam = mkdtempSync(path.join(GOC, 'hk ')), g = { goc: { vao: ['-i', 'x'], tieng: null }, ra: path.join(tam, 'ra.mp4'), tam, rong: 64, cao: 36, dai: 1, phuDe: [{ tu: 0, den: 1, dong: ['a'] }], ffmpeg: 'ffmpeg' }, so = ['frame=12', 'bitrate= 90.1kbits/s', 'speed= 215x', 'progress=end'];
  mkdirSync(path.join(tam, 'hk_aB3_z9')); writeFileSync(path.join(tam, 'hk_aB3_z9', 'phong.ttf'), 'x'); mkdirSync(path.join(tam, 'hk_giu_lai')); let n = 0;
  await assert.rejects(H.hoanThien({ ...g, chayFf: async () => { n++; return { ma: 1, duoi: ['[out#0/mp4] Error writing trailer: No space left on device', ...so] }; } }), (e) => e.hetDia === true && /Ổ đĩa đã đầy/.test(e.message)); assert.equal(n, 1, 'không thử bỏ bớt chữ, logo');
  assert.deepEqual(readdirSync(tam), ['hk_giu_lai']); await assert.rejects(H.hoanThien({ ...g, chayFf: async () => ({ ma: 1, duoi: ['Invalid filter', ...so] }) }), /^Error: Invalid filter$/);
});
