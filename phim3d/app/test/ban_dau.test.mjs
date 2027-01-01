// Bản đầu: cảnh đầu tiên dựng được thì vẽ luôn cho người dùng xem, Claude chỉnh xong thì thay; không đổi gì thì không dựng, không vẽ lại.
import test, { after } from 'node:test';
import assert from 'node:assert/strict';
import { chmodSync, existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const T = path.dirname(fileURLToPath(import.meta.url)), GOC = mkdtempSync(path.join(tmpdir(), 'ntv dau ')), WEB = path.join(GOC, 'web3d'), LOG = path.join(GOC, 'trinh_duyet.jsonl');
Object.assign(process.env, { NTV_DU_AN: path.join(GOC, 'du_an'), NTV_TU_TAO: path.join(GOC, 'tu_tao'), NTV_KHO_AM: path.join(GOC, 'kho_am'), NTV_KHO_TN: path.join(GOC, 'kho_tn'), NTV_MOI_TRUONG: path.join(GOC, 'mt'), NTV_CLAUDE: path.join(T, 'claude_ban_dau_gia.mjs'), NTV_PYTHON: path.join(T, 've_gia.mjs'), PHIM_MAY_VE: 'CYCLES', NTV_TRINH_DUYET: path.join(T, 'trinh_duyet_gia.mjs'), NTV_WEB3D: WEB, NTV_GIA_LOG: LOG, NTV_DO_PHAN_GIAI: '64x36' });
delete process.env.NTV_KIEU_VE; mkdirSync(WEB); writeFileSync(path.join(WEB, 've.html'), '<!DOCTYPE html><html><head></head><body></body></html>'); chmodSync(process.env.NTV_PYTHON, 0o755);
const { HangDoi } = await import('../viec.mjs'), { thieuNguoi } = await import('../ban_dau.mjs'), { hoi } = await import('../tien_trinh.mjs'), can = (await hoi('ffmpeg', ['-version'])).ma === 0 ? {} : { skip: 'máy không có ffmpeg' };
const h = new HangDoi(), cho = async (f, noi) => { for (let i = 0; i < 600; i++) { const x = await f(); if (x) return x; await new Promise((r) => setTimeout(r, 40)); } throw new Error(`Chờ quá lâu: ${noi}`); };
after(async () => { await h.tat(); try { rmSync(GOC, { recursive: true, force: true, maxRetries: 20, retryDelay: 250 }); } catch { /* Windows còn giữ tệp */ } });
const tao = (ke, them = {}) => h.tao({ prompt: ke, boi_canh: 'pho', chat_luong: 'nhap', dai: 2, nhan_vat: [{ ten: 'ho' }], loi_thoai: [], ...them }), het = (v) => cho(() => ['xong', 'loi', 'huy', 'duyet'].includes(v.trang_thai) && !h.dang, `${v.trang_thai} ${v.buoc}`);
const lanDung = (v) => readFileSync(h.d(v.id, 'nhanh.log'), 'utf8').trim().split('\n').length;
/** Ghi lại lần đầu thấy bản đầu xem được lúc Claude còn viết. */
const theo = (v) => { const t = { thay: null }, k = setInterval(() => { if (v.ban_dau?.luc && !t.thay) t.thay = { tt: v.trang_thai, co: existsSync(h.d(v.id, 'ban_dau.mp4')) && statSync(h.d(v.id, 'ban_dau.mp4')).size }; if (['xong', 'loi'].includes(v.trang_thai)) clearInterval(k); }, 10); return t; };

test('Claude không đổi gì sau lần xem: bản đầu chính là phim, cảnh chỉ dựng một lần', can, async () => {
  const v = tao('GIU'), t = theo(v); await het(v); assert.equal(v.trang_thai, 'xong', v.loi); assert.equal(lanDung(v), 1, 'kể cả cảnh dùng nhân vật, bối cảnh mẫu');
  assert.ok(v.do_ve.ban_dau, 'dùng lại phim đã vẽ'); assert.deepEqual([v.khung, v.tong, v.may, v.ban_dau], [48, 48, 'NHANH', undefined]); assert.ok(statSync(h.d(v.id, 'phim.mp4')).size > 500); assert.ok(t.thay?.co > 500 || v.ban_dau_s >= 0); assert.ok(!existsSync(h.d(v.id, 'ban_dau.mp4')) && !existsSync(h.d(v.id, 'ban_dau_sach.mp4')));
});

test('Claude chỉnh tiếp: người dùng xem được bản đầu lúc Claude còn viết, rồi phim là bản chỉnh', can, async () => {
  const v = tao('DOI'), t = theo(v); await het(v); assert.equal(v.trang_thai, 'xong', v.loi); assert.ok(v.chang.xem >= 1 && v.chang.viet >= 0 && v.chang.ve >= 0, JSON.stringify(v.chang)); assert.equal(v.chang.dau, v.ban_dau_s || undefined); assert.equal(t.thay?.tt, 'claude'); assert.ok(t.thay.co > 500);
  assert.equal(lanDung(v), 2); assert.equal(v.do_ve.ban_dau, undefined, 'phim cuối là bản chỉnh'); assert.match(readFileSync(h.d(v.id, 'canh.py'), 'utf8'), /bản chỉnh/); assert.ok(!existsSync(h.d(v.id, 'ban_dau.mp4')));
});

test('Claude hỏng giữa chừng, hoặc chỉnh ra cảnh không chạy được: phim là bản đầu và nói rõ lý do', can, async () => {
  for (const [ke, vi] of [['HONG', /giới hạn sử dụng/], ['CANH_HU', /Dòng 3 của canh\.py/]]) {
    const v = tao(ke); await het(v); assert.equal(v.trang_thai, 'xong', `${ke} ${v.loi}`); assert.match(v.ghi_chu, /bản xem trước/); assert.match(v.ghi_chu, vi); assert.ok(statSync(h.d(v.id, 'phim.mp4')).size > 500);
    assert.doesNotMatch(readFileSync(h.d(v.id, 'canh.py'), 'utf8'), /LOI/); assert.equal(v.ban_dau, undefined); assert.ok(!existsSync(h.d(v.id, 'ban_dau.mp4')));
  }
});

test('bấm Giữ bản này: dừng Claude ngay, phim là đúng bản đang xem; chưa có bản xem trước thì từ chối', can, async () => {
  const v = tao('LAU'); assert.throws(() => h.giuBanDau(v.id), /không còn/); await cho(() => v.ban_dau?.luc, 'bản đầu'); const t0 = Date.now(); h.giuBanDau(v.id); await het(v);
  assert.equal(v.trang_thai, 'xong', v.loi); assert.ok(Date.now() - t0 < 15000); assert.match(v.ghi_chu, /bạn đã chọn giữ/); assert.ok(v.do_ve.ban_dau, 'không vẽ lại'); assert.equal(lanDung(v), 1); assert.throws(() => h.giuBanDau(v.id), /không còn/);
});

test('bản đầu chưa đủ người như lời kể thì không cho xem', can, async () => {
  const v = tao('THIEU'); await het(v); assert.equal(v.trang_thai, 'xong', v.loi); assert.equal(v.ban_dau_s, undefined);
  const X = [['ho'], ['gio'], ['ben_ut'], ['lam_lam', 'soi'], ['cho_dom', 'Chó Đốm']], ma = (d, nguoi = [X]) => thieuNguoi(`"""x"""\n${d}\n`, nguoi, { nhan_vat: [{ ten: 'ho' }] });
  for (const d of ['# ĐỦ: hổ = ho; 3 chiếc xe = gio, ben_ut, lam_lam; chó = Chó Đốm', '# ĐỦ: hổ = ho; sói = soi; ba xe = gio, ben_ut, lam_lam']) assert.equal(ma(d), null);
  assert.equal(ma('# ĐỦ: hổ = ho; 3 bé gái = be_na', [[['ho'], ['be_na', 'Na'], ['be_na', 'Mai'], ['be_na', 'Lan']]]), null, 'cùng mẫu gọi bằng vòng lặp'); assert.equal(ma('# ĐỦ: hổ = ho; 3 xe = gio, ben_ut, lam_lam', [X.slice(0, 2), X.slice(2)]), null, 'chia nhiều đoạn');
  // Ca thật: Claude kê cả đồ vật và nơi chốn; chúng không nằm trong danh sách nhân vật nhưng có gọi trong cảnh.
  const vat = (than) => thieuNguoi(`# ĐỦ: hổ = ho; đèn lồng Trung thu = dv_denlog; rừng đêm = mau_dem_trang\n${than}\n`, [X], {}); assert.equal(vat("p = Phim('mau_dem_trang'); p.do_vat('dv_denlog', 3, 5)"), null); assert.match(vat("p = Phim('mau_dem_trang')"), /thiếu dv_denlog/);
  assert.match(thieuNguoi("# ĐỦ: hổ = ho; rùa = mau_gau_nau\nx = 'mau_gau_nau'\n", [X], {}), /thiếu mau_gau_nau/, 'nhân vật thì phải có thật trong cảnh đã dựng, chỉ có chữ trong mã là chưa đủ');
  for (const [d, r] of [['', /chưa kê/], ['# ĐỦ: hổ = ho; 3 chiếc xe = gio, ben_ut', /mới có 2/], ['# ĐỦ: hổ = ho; máy xúc = may_xuc', /thiếu may_xuc/], ['# ĐỦ: hổ = ho; gấu =', /thiếu gấu/]]) assert.match(ma(d), r);
  assert.match(ma('# ĐỦ: xe = gio', [[['gio']]]), /thiếu ho/, 'người dùng chọn sẵn mà không có');
});

test('đòi duyệt bảng phân cảnh thì không vẽ trước', can, async () => {
  const v = tao('GIU', { duyet: true }); await het(v); assert.ok(!existsSync(h.d(v.id, 'ban_dau.mp4'))); assert.equal(v.ban_dau, undefined);
});

test('hủy lúc đang vẽ bản đầu thì dừng hẳn, không để lại tệp dở', can, async () => {
  const v = tao('GIU'); await cho(() => v.ban_dau, 'bắt đầu vẽ bản đầu'); h.huy(v.id); await het(v); assert.equal(v.trang_thai, 'huy'); assert.ok(!existsSync(h.d(v.id, 'ban_dau_sach_tam.mp4')));
});
