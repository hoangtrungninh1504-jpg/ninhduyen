// Việc nặng với ổ đĩa không được làm đứng máy chủ: đang chép phim dài, xóa nhiều phim, gom tệp hỗ trợ thì trang vẫn được trả lời và phim vẫn vẽ.
// Không đo bằng đồng hồ: các lệnh chép, xóa bị giữ lại ở một cái cổng, trong lúc đó hỏi máy chủ; lệnh chạy một mạch thì không đi qua cổng nên bài thử hỏng ngay.
import test, { after, before } from 'node:test';
import assert from 'node:assert/strict';
import fs, { existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs';
import { syncBuiltinESMExports } from 'node:module';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const T = path.dirname(fileURLToPath(import.meta.url)), GOC = mkdtempSync(path.join(tmpdir(), 'ntv không đứng '));
Object.assign(process.env, { NTV_DU_AN: path.join(GOC, 'du_an'), NTV_TU_TAO: path.join(GOC, 'tu_tao'), NTV_KHO_AM: path.join(GOC, 'kho_am'), NTV_KHO_TN: path.join(GOC, 'kho_tn'), NTV_MOI_TRUONG: path.join(GOC, 'mt'), NTV_CLAUDE: path.join(T, 'claude_gia.mjs'), NTV_PYTHON: path.join(T, 've_gia.mjs'), PHIM_MAY_VE: 'CYCLES', NTV_KIEU_VE: 'ky', NTV_TRINH_DUYET: path.join(GOC, 'khong_co'), NTV_KHONG_MO: '1' });
const { taoServer, moCong } = await import('../server.mjs'), { HangDoi } = await import('../viec.mjs');
const ngu = (ms) => new Promise((r) => setTimeout(r, ms)), cho = async (f, noi) => { for (let i = 0; i < 1000; i++) { const x = await f(); if (x) return x; await ngu(10); } throw new Error(`Chờ quá lâu: ${noi}`); };
let srv, goc; const daLam = [];
const goi = async (d, than) => { const r = await fetch(goc + d, than === undefined ? {} : { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(than) }), chu = await r.text(); let j; try { j = JSON.parse(chu); } catch { /* tệp */ } return { ma: r.status, j, chu, dau: r.headers }; };
const tt = async () => (await goi('/api/trang-thai?nhe=1')).j;
before(async () => {
  srv = taoServer({ xemMoiTruong: async () => ({ muc: [], san: true }), xemGiong: async () => ({ co: false }) }); goc = `http://127.0.0.1:${(await moCong(srv, 27000 + (process.pid % 15000))).cong}`;
  srv.hang.lam = async (v) => { daLam.push([v.id, existsSync(srv.hang.d(v.id)) ? liet(srv.hang.d(v.id)) : null]); throw new Error('không vẽ thật'); };
});
after(async () => { await srv.hang.tat(); srv.close(); srv.closeAllConnections?.(); try { rmSync(GOC, { recursive: true, force: true, maxRetries: 20, retryDelay: 250 }); } catch { /* Windows còn giữ tệp tạm */ } });

/** Thay hàm của node:fs/promises trong lúc chạy f. */
const thay = async (moi, f) => { const P = fs.promises, cu = Object.fromEntries(Object.keys(moi).map((k) => [k, P[k]])); Object.assign(P, Object.fromEntries(Object.entries(moi).map(([k, x]) => [k, x(cu[k])]))); syncBuiltinESMExports(); try { return await f(); } finally { Object.assign(P, cu); syncBuiltinESMExports(); } };
/** Cổng giữ các lệnh khớp loc; mo() thì cho đi hết. cho: số lệnh đang đứng chờ. */
const cong = (loc = () => true) => { let mo; const c = { cho: 0, xong: new Promise((r) => { mo = r; }), boc: (that) => async (...x) => { if (loc(...x)) { c.cho++; await c.xong; } return that(...x); } }; c.mo = mo; return c; };
const liet = (d) => readdirSync(d, { recursive: true }).map((x) => String(x).replaceAll('\\', '/')).sort(), anh = (d) => Object.fromEntries(liet(d).filter((x) => fs.statSync(path.join(d, x)).isFile()).map((x) => [x, readFileSync(path.join(d, x), 'latin1')]));
let so = 0;
/** Phim dài đã xong, n chương, ghi thẳng ra đĩa rồi đưa vào kho. */
function phimDai(n = 3, doi = {}) {
  const id = `20260102${String(++so).padStart(6, '0')}abcdef`, d = srv.hang.d(id), v = { id, tieu_de: `Phim ${so}`, prompt: 'Hổ đi chơi', boi_canh: 'rung', chat_luong: 'nhap', dai: n * 20, nhan_vat: [], loi_thoai: [], model: 'tu_dong', hieu_ung: 'vua', phu_de: false, trang_thai: 'xong', buoc: 'Xong', canh_xong: true, nhom: id, ban: 1, tao_luc: so, xong_luc: so, chuong: { tong: n, xong: n }, ...doi };
  mkdirSync(d, { recursive: true }); writeFileSync(path.join(d, 'phim.mp4'), 'phim');
  writeFileSync(path.join(d, 'dan_y.json'), JSON.stringify({ mach: [], den: n * 20, chuong: Array.from({ length: n }, (_, i) => ({ ma: i + 1, ten: `C${i + 1}`, dai: 20, noi: 'rung', nhan_vat: [{ ten: 'ho' }], viec: 'x', ket: '', vao: 'cat', nhac: '', thoai: [], mon: [] })) }));
  for (let i = 1; i <= n; i++) { const c = path.join(d, `chuong_${String(i).padStart(4, '0')}`); mkdirSync(path.join(c, 'giong_doc'), { recursive: true }); for (const f of ['canh.py', 'chuong.json', 'ke_hoach.json', 'phan_canh.json', 'cu_01.jpg', 'cuoi.jpg', 'phim.mp4', 'giong_doc/a.wav']) writeFileSync(path.join(c, f), `${f} ${i}`); writeFileSync(path.join(c, 'viec.json'), JSON.stringify({ canh_xong: true, hau_xong: true, ve_xong: 'x' })); }
  writeFileSync(path.join(d, 'viec.json'), JSON.stringify(v)); srv.hang.ds.set(id, v); return id;
}
const thuMuc = () => readdirSync(srv.hang.goc).filter((x) => /^20\d{12}[0-9a-f]{6}$/.test(x)).sort(), ranh = () => cho(() => !srv.hang.dang, 'hàng đợi rảnh');

test('sửa, xuất phim dài: đang chép thì trang vẫn được trả lời, phim mới chưa vào hàng đợi; bấm đúp chỉ ra một bản', async () => {
  const id = phimDai(), truoc = thuMuc(), c = cong((a) => /chuong_0002.canh\.py$/.test(a)); let hai;
  await thay({ copyFile: c.boc }, async () => {
    const gui = () => goi(`/api/viec/${id}/sua`, { yeu_cau: 'chậm lại', chuong: 2 }); hai = [gui(), gui()]; await cho(() => c.cho, 'đang chép dở chương 2');
    const t = await tt(); assert.equal(t.dang_chep[id], 33, 'trang biết đã chép tới đâu'); assert.ok(!t.viec.some((v) => v.id !== id && v.nhom === id)); assert.equal(srv.hang.dang, null); assert.equal(daLam.length, 0);
    assert.match((await goi(`/api/viec/${id}/sua`, { yeu_cau: 'gầm to' })).j.loi, /đang chép phim này/); assert.ok(srv.tro.ban(), 'app chạy ẩn không được tự tắt'); assert.match(srv.tro.lyDoGiu(), /chép phim/);
    assert.equal((await goi(`/api/viec/${id}/doi-ten`, { ten: 'Tên mới' })).ma, 200);
    // mở app lại giữa chừng: bản chép dở không phải là phim
    const moi = thuMuc().filter((x) => !truoc.includes(x)); assert.equal(moi.length, 1); assert.ok(!existsSync(srv.hang.d(moi[0], 'viec.json'))); c.mo(); hai = await Promise.all(hai);
  });
  assert.deepEqual(hai.map((r) => r.ma), [201, 201]); assert.equal(hai[0].j.id, hai[1].j.id); assert.equal(thuMuc().length, truoc.length + 1); await ranh();
  const m = hai[0].j.id, [[lam, tep]] = daLam; assert.equal(lam, m); for (let i = 1; i <= 3; i++) for (const f of ['canh.py', 'viec.json', 'phan_canh.json', 'phim.mp4', 'giong_doc/a.wav']) assert.ok(tep.includes(`chuong_000${i}/${f}`), `bắt đầu làm khi chưa đủ tệp: ${i} ${f}`);
  assert.equal(srv.hang.ds.get(m).tieu_de, 'Tên mới'); await cho(() => !existsSync(srv.hang.d(m, 'dang_chep')), 'bỏ dấu đang chép'); assert.equal(fs.statSync(srv.hang.d(`${m}c0001`, 'phim.mp4')).ino, fs.statSync(srv.hang.d(`${id}c0001`, 'phim.mp4')).ino, 'dùng chung hình đã vẽ');
});

test('ổ đầy, hay app tắt giữa lúc chép: không để lại phim dở, phim gốc còn nguyên', async () => {
  const id = phimDai(), truoc = thuMuc(), cu = anh(srv.hang.d(id)); let n = 0;
  const r = await thay({ copyFile: (that) => async (...x) => { if (++n > 9) throw Object.assign(new Error('ENOSPC: no space left'), { code: 'ENOSPC' }); return that(...x); } }, () => goi(`/api/viec/${id}/ban-dep`, { chat_luong: 'dep' }));
  assert.equal(r.ma, 400); assert.match(r.j.loi, /Ổ đĩa đã đầy/); assert.deepEqual(thuMuc(), truoc); assert.deepEqual(anh(srv.hang.d(id)), cu); assert.equal(srv.hang.dangChep.size, 0);
  // Windows giữ tệp một lát thì chờ rồi chép tiếp
  n = 0; const q = await thay({ copyFile: (that) => async (...x) => { if (++n === 2) throw Object.assign(new Error('EBUSY'), { code: 'EBUSY' }); return that(...x); } }, () => goi(`/api/viec/${id}/ban-dep`, { chat_luong: 'dep' })); assert.equal(q.ma, 201, q.chu); await ranh();
  // app tắt ngang: thư mục chép dở còn lại trên đĩa, mở lại thì không hiện và được dọn; thư mục lạ, phim có tệp thì không đụng tới
  const d = path.join(GOC, 'tat_ngang'), ma = (x) => `2026010300000${x}abcdef`; for (const [x, f] of [[1, ['dang_chep', 'dan_y.json']], [2, ['dang_chep', 'phim.mp4']], [3, ['ghi chú.txt']]]) { mkdirSync(path.join(d, ma(x), 'chuong_0001'), { recursive: true }); for (const t of f) writeFileSync(path.join(d, ma(x), t), 'x'); }
  const h = new HangDoi({ thuMuc: d }); assert.ok(!h.ds.has(ma(1))); await cho(() => !existsSync(path.join(d, ma(1))), 'dọn bản chép dở'); assert.ok(existsSync(path.join(d, ma(2), 'phim.mp4')) && existsSync(path.join(d, ma(3), 'ghi chú.txt')));
});

test('đóng app lúc đang chép: thôi chép và dọn ngay', async () => {
  const id = phimDai(), truoc = thuMuc(), c = cong((a) => /chuong_0002.canh\.py$/.test(a)), h = srv.hang;
  await thay({ copyFile: c.boc }, async () => { const r = h.banDep(id, {}).then(() => 'xong', (e) => e.message); await cho(() => c.cho, 'đang chép'); const t = h.tat(); c.mo(); assert.match(await r, /đang tắt/); await t; }); h.tatHan = false; assert.deepEqual(thuMuc(), truoc);
});

test('sửa phim dài đang chờ duyệt: giữ bảng cũ bằng cách chép dần; đang chép thì không vẽ, không sửa chồng, bỏ vào Thùng rác thì thôi sửa', async () => {
  const id = phimDai(3, { trang_thai: 'duyet', buoc: 'chờ xem', duyet: true }), h = srv.hang, v = h.ds.get(id); let c = cong((a) => /chuong_0002.canh\.py$/.test(a)); const gui = () => goi(`/api/viec/${id}/sua`, { yeu_cau: 'gầm to', chuong: 2 });
  await thay({ copyFile: c.boc }, async () => { const r = gui(); await cho(() => c.cho, 'đang chép'); assert.equal((await tt()).dang_chep[id], 33); assert.match((await goi(`/api/viec/${id}/ve`, {})).j.loi, /đang chép/); assert.equal((await goi('/api/thu-vien/bo', { ids: [id] })).ma, 200); c.mo(); assert.equal((await r).ma, 400); });
  assert.ok(!existsSync(h.d(id, 'truoc_sua'))); assert.equal(v.trang_thai, 'duyet'); assert.equal(v.yeu_cau, undefined); await goi('/api/thu-vien/khoi-phuc', { ids: [id] });
  const r = await gui(); assert.equal(r.ma, 201, r.chu); assert.equal(r.j.id, id); await ranh(); assert.equal(v.trang_thai, 'duyet', 'làm hỏng thì về bảng cũ'); assert.equal(v.sua_hong, true); assert.equal(readFileSync(h.d(`${id}c0002`, 'canh.py'), 'utf8'), 'canh.py 2'); assert.ok(!existsSync(h.d(id, 'truoc_sua')));
});

const rac = (...doi) => doi.map((x) => phimDai(2, { xoa_luc: Date.now(), ...x })), trongRac = async () => (await goi('/api/thu-vien')).j.thung_rac.map((v) => v.id).sort(), xoaHan = (ids) => goi('/api/thu-vien/xoa-han', { ids });
test('dọn sạch Thùng rác: xóa từng phim, trang vẫn được trả lời và biết tới đâu; phim đang xóa không hiện, không lấy lại được; bấm đúp không hỏng', async () => {
  const [a, b, d, giu] = rac({}, {}, {}, {}), h = srv.hang, c = cong((f) => f === h.d(b, 'phim.mp4')), truoc = (await tt()).thu_vien;
  await thay({ rm: c.boc }, async () => {
    const r = xoaHan([a, b, d]); await cho(() => c.cho, 'đang xóa phim thứ hai'); const t = await tt(); assert.deepEqual(t.dang_xoa, { xong: 1, tong: 3 }); assert.notEqual(t.thu_vien, truoc, 'trang biết để tải lại'); assert.ok(!existsSync(h.d(a)));
    assert.deepEqual(await trongRac(), [giu]); assert.ok(srv.tro.ban()); for (const id of [b, d]) { const k = await goi('/api/thu-vien/khoi-phuc', { ids: [id] }); assert.equal(k.ma, 400); assert.match(k.j.loi, /đang được xóa hẳn/); assert.equal((await goi(`/api/viec/${id}/bia`)).ma, 404); }
    const lai = xoaHan([a, b, d].slice(1)); await ngu(20); c.mo(); assert.deepEqual([(await r).ma, (await lai).ma], [200, 200]);
  });
  for (const id of [a, b, d]) assert.ok(!existsSync(h.d(id)) && !h.ds.has(id)); assert.equal((await tt()).dang_xoa, null); assert.ok(existsSync(h.d(giu, 'phim.mp4'))); assert.equal((await xoaHan([giu])).ma, 200);
});

test('xóa hẳn: tệp đang mở ở chương trình khác thì phim đó về lại Thùng rác còn nguyên, phim khác vẫn xóa; phim đang được chép thì chờ', async () => {
  const [a, b] = rac({}, {}), h = srv.hang, cu = anh(h.d(a)), ban = (that) => async (f, ...x) => { if (f === h.d(a, 'phim.mp4')) throw Object.assign(new Error('EBUSY'), { code: 'EBUSY' }); return that(f, ...x); };
  const r = await thay({ rm: ban }, () => xoaHan([a, b])); assert.equal(r.ma, 400); assert.match(r.j.loi, /Còn 1 phim chưa xóa được/); assert.deepEqual(await trongRac(), [a]); assert.deepEqual(anh(h.d(a)), cu); assert.ok(!existsSync(h.d(b))); assert.equal(h.dangXoa.size, 0);
  assert.equal((await goi('/api/thu-vien/khoi-phuc', { ids: [a] })).ma, 200); const c = cong((f) => /chuong_0002.canh\.py$/.test(f));
  await thay({ copyFile: c.boc }, async () => { const s = goi(`/api/viec/${a}/sua`, { yeu_cau: 'x', chuong: 1 }); await cho(() => c.cho, 'đang chép'); assert.equal((await goi('/api/thu-vien/bo', { ids: [a] })).ma, 200); assert.match((await xoaHan([a])).j.loi, /đang chép phim này/); c.mo(); const m = await s; assert.equal(m.ma, 201); await ranh(); assert.ok(existsSync(h.d(m.j.id, 'viec.json')) && !h.ds.get(m.j.id).xoa_luc); });
  assert.ok(existsSync(h.d(a, 'phim.mp4')));
});

test('mở app: dọn phim quá hạn trong Thùng rác không làm chậm lúc mở', async () => {
  const { ThuVien } = await import('../thu_vien.mjs'), N = 86400e3, [a, b] = rac({ tao_luc: 1, xoa_luc: Date.now() - 40 * N, sap_don: Date.now() - 2 * N }, { tao_luc: 1, xoa_luc: Date.now() - 40 * N }), h = new HangDoi(), c = cong((f) => f === h.d(a, 'phim.mp4'));
  await thay({ rm: c.boc }, async () => { const t = new ThuVien(h); await cho(() => c.cho, 'đang dọn'); assert.ok(existsSync(h.d(a, 'phim.mp4'))); assert.throws(() => t.khoiPhuc({ ids: [a] }), /đang được xóa hẳn/); assert.ok(!(await t.tongQuan()).thung_rac.some((v) => v.id === a)); c.mo(); await cho(() => !h.dangXoa.size, 'dọn xong'); });
  assert.ok(!existsSync(h.d(a)) && !h.ds.has(a)); assert.ok(h.ds.get(b).sap_don, 'lần đầu thấy quá hạn chỉ đánh dấu'); srv.hang.ds.delete(a);
});

test('tệp hỗ trợ: kho nhiều phim vẫn gom nhanh, trong lúc gom trang vẫn được trả lời; che riêng tư giống hệt làm một mạch', async () => {
  const { cheRiengTu, cheRiengTuDan } = await import('../ho_tro.mjs'), { ghi, moNhatKy, dongNhatKy } = await import('../nhat_ky.mjs'), cho_ = [], ids = [];
  const VAN = 'hổ sói tê giác sấu chạy nhảy gầm cười khóc rừng phố đêm ngày trăng sao mưa nắng to nhỏ nhanh chậm vui buồn bạn mẹ con đường xe bánh lửa khói cầu sông núi biển'.split(' '); let x = 7;
  const cau = (n) => Array.from({ length: n }, () => VAN[(x = (x * 48271) % 2147483647) % VAN.length]).join(' '), BI = 'Chú Cuội bay về cung trăng';
  for (let i = 0; i < 60; i++) { const id = phimDai(1, { prompt: `${BI}. ${cau(6)}` }); ids.push(id); writeFileSync(srv.hang.d(id, 'canh.py'), Array.from({ length: 200 }, () => `n.noi(1, "${cau(7)}")`).join('\n')); }
  moNhatKy({ thuMuc: path.join(GOC, 'nk'), batConsole: false }); let r;
  try {
    for (let i = 0; i < 100; i++) ghi('LỖI', `Lỗi ${i}: ${cau(300)} ${i % 9 ? '' : `${BI} ${cau(3)}`}`); let xong = false, dap = 0; // mỗi lượt của vòng sự kiện là một lần máy chủ rảnh tay
    const q = goi('/api/ho-tro').then((y) => { xong = true; return y; }); while (!xong) { await goi('/api/song'); if (!xong) dap++; } r = await q; cho_.push(dap);
  } finally { dongNhatKy(); for (const id of ids) srv.hang.ds.delete(id); }
  assert.equal(r.ma, 200); assert.match(r.chu, /Lỗi 99/); assert.ok(!r.chu.includes('Cuội')); assert.ok(cho_[0] >= 5, `mới trả lời được ${cho_[0]} câu hỏi trong lúc gom`);
  const s = `Bông gặp đã ẩn ở rừng, Lan_x và Lan: "${BI}"\nClaude trả lời: ${BI}\nbông Bông (Bông)`, tc = { nha: '/home/lan', app: '/opt/ntv', ten: ['Lan'], rieng: ['Bông', 'đã ẩn', 'rừng', BI, 'Cuội'] };
  assert.equal(await cheRiengTuDan(s, tc), cheRiengTu(s, tc)); assert.equal(cheRiengTu(s, tc), '[đã ẩn] gặp [đã ẩn] ở [đã ẩn], <tên>_x và <tên>: "[[đã ẩn]]"\nClaude trả lời: [[đã ẩn]]\nbông [đã ẩn] ([đã ẩn])'); // đúng như bản làm một mạch trước đây
});

test('mục Cover gọi sửa mà không chờ: phim dài vẫn cho biết mã ngay, chép hỏng thì không thành lỗi lạ', async () => {
  const id = phimDai(), h = srv.hang, la = []; const nghe = (e) => la.push(e); process.on('unhandledRejection', nghe);
  try {
    const r = h.sua(id, { yeu_cau: 'gầm to', chuong: 1 }); assert.match(r.id, /^20\d{12}[0-9a-f]{6}$/); assert.equal(h.sua(id, { yeu_cau: 'gầm to', chuong: 1 }).id, r.id); assert.equal((await r).id, r.id); await ranh();
    await thay({ copyFile: () => async () => { throw Object.assign(new Error('ENOSPC'), { code: 'ENOSPC' }); } }, async () => { h.sua(id, { yeu_cau: 'khác', chuong: 1 }); await cho(() => !h.dangChep.size, 'chép hỏng'); await ngu(20); }); assert.deepEqual(la, []);
  } finally { process.off('unhandledRejection', nghe); }
});

/** Phim dài đang chờ duyệt vừa được gửi sửa: có bản trước nằm trong truoc_sua, Claude đã kịp viết lại vài chương. Hàng đợi bị giữ để phim đứng ở trạng thái chờ. */
async function vuaSua(n = 4) {
  await ranh(); const id = phimDai(n, { trang_thai: 'duyet', duyet: true, yeu_cau: 'cũ' }), d = srv.hang.d(id), cu = con(d); srv.hang.dang = { v: {} };
  await srv.hang.sua(id, { yeu_cau: 'Thêm mèo' }); assert.equal(srv.hang.ds.get(id).trang_thai, 'cho'); for (const f of ['chuong_0001/canh.py', 'chuong_0002/canh.py', 'dan_y.json']) writeFileSync(path.join(d, f), 'bản mới'); writeFileSync(path.join(d, 'chuong_0001', 'cu_02.jpg'), 'thừa'); return { id, d, cu };
}
const nhaHang = () => { srv.hang.dang = null; }, con = (d) => { const x = anh(d); delete x['viec.json']; delete x['viec.json.cu']; return x; };

test('phim dài vừa gửi sửa rồi hủy: trả lại bảng trước dần dần, trang vẫn được trả lời, bấm đúp không hỏng, không vẽ chen vào', async () => {
  const { id, d, cu } = await vuaSua(), c = cong(), lam = daLam.length;
  await thay({ rename: (that) => async (a, b) => (String(a).includes('truoc_sua') ? c.boc(that)(a, b) : that(a, b)) }, async () => {
    const h1 = goi(`/api/viec/${id}/huy`, {}), h2 = goi(`/api/viec/${id}/huy`, {}); await cho(() => c.cho > 0, 'đang trả'); nhaHang(); srv.hang.keTiep();
    const t = await tt(), v = t.viec.find((x) => x.id === id); assert.match(v.buoc, /Đang trả lại/); assert.deepEqual(t.dang_chep, {}, 'không báo nhầm là đang chép phim'); assert.equal(daLam.length, lam, 'chưa trả xong thì chưa được vẽ'); c.mo(); assert.deepEqual([(await h1).ma, (await h2).ma], [200, 200]);
  });
  const v = srv.hang.ds.get(id); assert.deepEqual([v.trang_thai, v.yeu_cau, v.truoc_sua], ['duyet', 'cũ', undefined]); assert.deepEqual(con(d), cu, 'đúng từng tệp như trước khi sửa, không thừa'); assert.ok(!existsSync(path.join(d, 'truoc_sua')));
});

test('Claude sửa phim dài bị lỗi: cũng trả lại dần', async () => {
  const { id, d, cu } = await vuaSua(), c = cong();
  await thay({ rename: (that) => async (a, b) => (String(a).includes('truoc_sua') ? c.boc(that)(a, b) : that(a, b)) }, async () => { nhaHang(); srv.hang.keTiep(); await cho(() => c.cho > 0, 'đang trả'); assert.equal((await goi('/api/song')).ma, 200); c.mo(); await ranh(); });
  const v = srv.hang.ds.get(id); assert.equal(v.trang_thai, 'duyet'); assert.match(v.buoc, /Chưa sửa được/); assert.deepEqual(con(d), cu);
});

test('app tắt ngang giữa lúc trả bảng phân cảnh cũ: lần sau trả nốt, phần đã trả không bị coi là thừa mà xóa', async () => {
  const { id, d, cu } = await vuaSua(), ds = srv.hang.canTra(srv.hang.ds.get(id)); assert.ok(ds.includes('dan_y.json')); nhaHang(); srv.hang.ds.delete(id);
  for (const f of ['dan_y.json', 'chuong_0001/canh.py', 'chuong_0003/chuong.json']) fs.renameSync(path.join(d, 'truoc_sua', f), path.join(d, f));
  const h = new HangDoi(), v = h.ds.get(id); h.dang = { v: {} }; assert.equal(v.trang_thai, 'cho'); await h.huy(id); assert.equal(v.trang_thai, 'duyet'); assert.deepEqual(con(d), cu);
});

test('duyệt phim dài: đọc mọi chương dần dần, bấm đúp chung một kết quả, dấu đúng như đọc một mạch', async () => {
  await ranh(); srv.hang.dang = { v: {} }; const id = phimDai(5, { trang_thai: 'duyet', duyet: true }), v = srv.hang.ds.get(id), dau = srv.hang.dauCanh(v), c = cong((f) => String(f).endsWith('canh.py'));
  await thay({ readFile: c.boc }, async () => { const a = goi(`/api/viec/${id}/ve`, {}), b = goi(`/api/viec/${id}/ve`, {}); await cho(() => c.cho > 0, 'đang đọc'); assert.equal((await goi('/api/song')).ma, 200); assert.equal(v.trang_thai, 'duyet'); assert.ok((await goi(`/api/viec/${id}/sua`, { yeu_cau: 'khác' })).ma >= 400, 'đang duyệt thì không sửa chồng'); c.mo(); assert.deepEqual([(await a).ma, (await b).ma], [200, 200]); });
  assert.deepEqual([v.trang_thai, v.da_duyet], ['cho', dau]); v.trang_thai = 'huy'; nhaHang();
});

/* ── Kho tài nguyên ── */
function doVat(ma, ten, byte = 10) { const d = srv.kho.d(ma); mkdirSync(d, { recursive: true }); writeFileSync(path.join(d, 'tn.json'), JSON.stringify({ ma, muc: 'do_vat', ten, luc: 1, dau: [], goc: [1, 1, 1], chinh: {}, tam_giac: 1 })); writeFileSync(path.join(d, 'luoi.npz'), Buffer.alloc(byte, 7)); srv.kho.docMon(ma); srv.kho.dangKy(); return ma; }
const racKho = async () => (await goi('/api/kho-tn')).j.rac.map((x) => x.ma);

test('kho tài nguyên: xóa hẳn món nặng thì trang vẫn được trả lời; khôi phục đúng món đang xóa thì báo không còn', async () => {
  const ma = doVat('dv_aaaaaa', 'Bàn nặng'); assert.equal((await goi('/api/kho-tn/xoa', { ma: [ma] })).ma, 200); assert.deepEqual(await racKho(), [ma]); const c = cong((f) => String(f).includes('thung_rac'));
  await thay({ rm: c.boc }, async () => { const x = goi('/api/kho-tn/xoa-han', { ma: [ma] }); await cho(() => c.cho > 0, 'đang xóa'); assert.equal((await goi('/api/kho-tn')).ma, 200); const k = goi('/api/kho-tn/khoi-phuc', { ma: [ma] }); c.mo(); assert.equal((await x).ma, 200); assert.equal((await k).ma, 404); });
  assert.ok(!existsSync(srv.kho.r(ma))); assert.deepEqual(await racKho(), []);
});

test('kho tài nguyên: món quá hạn trong thùng rác thôi hiện ngay, xóa dần ở phía sau; món còn hạn ở lại', async () => {
  const [a, b] = [doVat('dv_bbbbbb', 'Ghế cũ'), doVat('dv_cccccc', 'Ghế mới')]; await goi('/api/kho-tn/xoa', { ma: [a, b] }); srv.kho.rac.get(a).xoa_luc = Date.now() - 31 * 86400e3; const c = cong((f) => String(f).includes(a));
  await thay({ rm: c.boc }, async () => { assert.deepEqual(await racKho(), [b]); await cho(() => c.cho > 0, 'đang dọn'); assert.deepEqual(await racKho(), [b]); assert.equal(c.cho, 1, 'không dọn chồng'); c.mo(); await srv.kho.dangDon; }); assert.ok(!existsSync(srv.kho.r(a))); assert.ok(existsSync(srv.kho.r(b)));
});

test('kho tài nguyên: xuất gói nặng, trong lúc xuất trang vẫn được trả lời, gói đúng từng byte; ổ đầy thì không để lại tệp dở', async () => {
  const ma = doVat('dv_dddddd', 'Tủ nặng', 60e6); let xong = false, lan = 0; const x = goi('/api/kho-tn/xuat', { ma: [ma] }).then((r) => { xong = true; return r; }); while (!xong) { assert.equal((await goi('/api/song')).ma, 200); if (!xong) lan++; } assert.ok(lan >= 3, `chỉ trả lời được ${lan} lần`);
  const { ma: m, j } = await x; assert.equal(m, 201); const r = await fetch(goc + j.tep), b = Buffer.from(await r.arrayBuffer()), n = b.readUInt32LE(8), ml = JSON.parse(b.toString('utf8', 12, 12 + n)); assert.equal(ml.mon[0].tep[0].dai, 60e6); assert.equal(b.length, 12 + n + 60e6); assert.ok(b.subarray(12 + n).equals(Buffer.alloc(60e6, 7)));
  const goiCu = readdirSync(path.join(process.env.NTV_MOI_TRUONG, 'xuat_ntv')).length; await thay({ open: (that) => async (f, ...t) => { const h = await that(f, ...t); if (String(f).endsWith('.ntv')) h.writeFile = async () => { throw Object.assign(new Error('đầy'), { code: 'ENOSPC' }); }; return h; } }, async () => { const l = await goi('/api/kho-tn/xuat', { ma: [ma] }); assert.ok(l.ma >= 400); assert.match(l.j.loi, /đầy|chỗ/); });
  assert.equal(readdirSync(path.join(process.env.NTV_MOI_TRUONG, 'xuat_ntv')).length, goiCu);
});
