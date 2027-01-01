// Ngăn Động tác của Kho: bảng có sẵn khớp với mã và đủ hình, thêm tệp *.dongtac.json, đổi tên, bỏ, chia sẻ, xem thử trên nhân vật, đưa vào phim.
import test, { after } from 'node:test';
import assert from 'node:assert/strict';
import { execFileSync, spawnSync } from 'node:child_process';
import { existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { Readable } from 'node:stream';

const GOC = mkdtempSync(path.join(tmpdir(), 'ntv động tác '));
Object.assign(process.env, { NTV_DU_AN: path.join(GOC, 'du_an'), NTV_TU_TAO: path.join(GOC, 'tu_tao'), NTV_KHO_AM: path.join(GOC, 'kho_am'), NTV_KHO_TN: path.join(GOC, 'kho_tn'), NTV_MOI_TRUONG: path.join(GOC, 'mt') });
const APP = path.resolve(import.meta.dirname, '..'), PY = process.env.NTV_PYTHON || 'python3', coBpy = spawnSync(PY, ['-c', 'import bpy, scipy']).status === 0;
const D = await import('../dong_tac_kho.mjs'), { KhoTaiNguyen } = await import('../kho_tai_nguyen.mjs'), { TN, docTn, docYeuCau, loiNhac, tnNhacTen } = await import('../kho.mjs'), { HangDoi } = await import('../viec.mjs');
after(() => rmSync(GOC, { recursive: true, force: true }));

/** Người đứng vẫy tay, 33 khớp, hệ app. */
const DANG = [[0, -.1, .62], ...Array.from({ length: 6 }, (_, i) => [i < 3 ? .03 : -.03, -.09, .66]), [.08, 0, .64], [-.08, 0, .64], [.03, -.09, .57], [-.03, -.09, .57], [.18, 0, .45], [-.18, 0, .45], [.22, 0, .2], [-.4, 0, .6], [.22, 0, -.05], [-.45, 0, .85], [.23, 0, -.12], [-.47, 0, .92], [.22, -.03, -.13], [-.45, -.03, .93], [.2, -.05, -.1], [-.42, -.04, .9], [.1, 0, 0], [-.1, 0, 0], [.1, 0, -.42], [-.1, 0, -.42], [.1, 0, -.82], [-.1, 0, -.82], [.1, .05, -.87], [-.1, .05, -.87], [.1, -.15, -.88], [-.1, -.15, -.88]];
const tepMau = (n = 48, them = {}) => ({ loai: 'ntv_dong_tac', phien_ban: 1, ten: 'Vẫy kiểu Tí', fps: 24, he_truc: 'app', khop: Array.from({ length: n }, (_, k) => DANG.map(([x, y, z], i) => [+(x + ([16, 18, 20, 22].includes(i) ? .12 * Math.sin(k / 3) : 0)).toFixed(4), y, z, 1])), lap: true, ...them });
const luong = (x) => Readable.from([Buffer.from(typeof x === 'string' ? x : JSON.stringify(x))]), sai = (x, r) => assert.rejects(x, (e) => r.test(e.message) || assert.fail(e.message));
const veGia = async ({ tam }) => { writeFileSync(path.join(tam, 'anh.png'), 'x'); return 2; }, kho = (ten, o = {}) => new KhoTaiNguyen({ thuMuc: path.join(GOC, ten), veDongTac: veGia, ...o });

test('bảng động tác có sẵn: đủ nhóm, không trùng, đủ hình, cả ngăn không quá 4 MB', () => {
  const ds = [...D.DT_SAN.values()]; assert.ok(ds.length >= 120, `mới có ${ds.length}`); assert.equal(new Set(ds.map((x) => x.ma)).size, ds.length);
  for (const k of Object.keys(D.NHOM_DT)) assert.ok(ds.some((x) => x.nhom === k), k);
  const co = new Set(readdirSync(path.join(APP, 'web', 'hinh')).filter((f) => f.startsWith('dt-'))); let nang = 0;
  for (const x of ds) { const f = D.hinhSan(x.ma); assert.match(f, /^hinh\/[a-z0-9_-]+\.webp$/); assert.ok(co.delete(path.basename(f)), `thiếu hình ${x.ma}`); nang += statSync(path.join(APP, 'web', f)).size; assert.ok(x.ten && x.giay > 0 && x.khung >= 0 && x.khung < 16, x.ma); }
  assert.deepEqual([...co], [], 'hình thừa'); assert.ok(nang < 4e6, `${nang} byte`);
});

test('mọi động tác trong thư viện đều có trong bảng, mọi dòng của bảng đều có thật', { skip: !coBpy && 'máy này chưa có bộ dựng hình' }, () => {
  const r = JSON.parse(execFileSync(PY, ['-c', "import sys,json; sys.path.insert(0,sys.argv[1]); import dong_tac as D, nhay_mua as N, tuong_tac as T, cam_xuc_than as C; print(json.dumps(dict(lam=[d for v in D.TEN.values() for d in v], nhay=list(N.DIEU), tuong_tac=list(T.TUONG_TAC), dien=list(C.CAM_XUC))))", path.join(APP, '..', 'nguon')], { maxBuffer: 1 << 24 }).toString().trim().split('\n').at(-1));
  r.di = r.lam; const ds = [...D.DT_SAN.values()]; for (const x of ds) assert.ok(r[x.goi].includes(x.goc), `${x.ma}: không có ${x.goi} ${x.goc}`);
  // Không đưa vào kho: dáng cơ bản của mặt, điệu chỉ nhảy theo cặp (đã có ở nhóm Hai người), cưỡi (cần con vật đi kèm).
  const bo = new Set(['binh_thuong', 'khieu_vu_doi', 'van_xo_doi', 'cuoi']), thieu = [...new Set([...r.lam.map((t) => ['lam', t]), ...r.nhay.map((t) => ['nhay', t]), ...r.dien.map((t) => ['dien', t]), ...r.tuong_tac.map((t) => ['tuong_tac', t])].filter(([g, t]) => !bo.has(t) && !ds.some((x) => x.goc === t && (x.goi === g || (g === 'lam' && x.goi === 'di')))).map(([, t]) => t))];
  assert.deepEqual(thieu, [], 'vẽ thêm bằng node app/test/anh_dong_tac.mjs');
});

test('thêm tệp, từ chối tệp sai bằng lời dễ hiểu, báo trùng, chỉ giữ trường đã biết', async () => {
  const k = kho('a'), r = await k.nhap(luong(tepMau(48, { nguon: 'C:\\Users\\ai_do\\phim.mp4', la: { x: 1 } })), { ten: 'x.dongtac.json' }); assert.match(r.mon[0], /^dt_[a-f0-9]{6}$/);
  const m = k.tomTat().mon.find((x) => x.ma === r.mon[0]); assert.deepEqual([m.muc, m.ten, m.nguon, m.tinh, m.anh], ['dong_tac', 'Vẫy kiểu Tí', 'rieng', '2 giây', null]);
  const t = readFileSync(k.d(m.ma, 'dong_tac.json'), 'utf8'); assert.ok(!/ai_do|"la"/.test(t)); assert.equal(JSON.parse(t).khop.length, 48);
  assert.deepEqual((await k.nhap(luong(tepMau(48, { nguon: 'C:\\Users\\ai_do\\phim.mp4', la: { x: 1 } })), { ten: 'y.dongtac.json' })).trung.map((x) => x.ma), [m.ma]);
  assert.equal(k.ds.size, 1);
  const ten = (await k.nhap(luong(tepMau(30, { ten: '' })), { ten: 'dieu_cua_be.dongtac.json' })).mon[0]; assert.equal(k.ds.get(ten).ten, 'Dieu cua be');
  for (const [x, l] of [['{"a":', /bị hỏng/], [{ a: 1 }, /không phải động tác/], [tepMau(48, { phien_ban: 2 }), /bản app mới hơn/], [tepMau(1), /ngắn quá/], [tepMau(7201), /dài hơn 5 phút/], [tepMau(48, { fps: 30 }), /bị hỏng/], [tepMau(5, { khop: Array.from({ length: 5 }, () => Array(33).fill(null)) }), /thấy rõ người/], [tepMau(5, { goc: [[0, 0, 0]] }), /bị hỏng/], ['', /rỗng/]]) await sai(k.nhap(luong(x), { ten: 'a.dongtac.json' }), l);
  assert.deepEqual(readdirSync(k.goc).filter((f) => f.startsWith('tam_')), []);
});

test('ngón tay, nét mặt, cú máy, quãng nửa người đi theo tệp; phần thêm sai khuôn thì chỉ bỏ phần đó', () => {
  const ngon = { T: Array(4).fill([.1, .2, .3, .4, .5, 1]), P: [null, ...Array(3).fill([1, 1, 1, 1, 1, .9])] }, net_mat = { nut: ['cuoi', 'nham_mat'], gia_tri: [[.5, 0], null, [1, .2], [0, 0]] }, them = { ngon, net_mat, bat_dau: 3.5, cu: [{ tu: 3.5, den: 3.6 }], nua_tren: [{ tu: 3.5, den: 3.55 }] };
  const { d } = D.docDongTac(tepMau(4, them)); for (const k of Object.keys(them)) assert.deepEqual(d[k], them[k], k);
  const x = D.docDongTac(tepMau(4, { ngon: { T: 'x', la: [] }, net_mat: { nut: ['<b>'], gia_tri: [] }, cu: 5 })).d; assert.ok(x && !x.ngon && !x.net_mat && !x.cu);
  // Trường nào bộ đọc Python dùng thì bộ lọc phải giữ: thêm trường mới vào định dạng mà quên ở đây là trượt.
  const doc = new Set([...readFileSync(path.join(APP, '..', 'nguon', 'dong_tac_ngoai.py'), 'utf8').matchAll(/\b(?:tep|j)(?:\.get\('(\w+)'|\['(\w+)'\])/g)].map((m) => m[1] ?? m[2])), loc = readFileSync(path.join(APP, 'dong_tac_kho.mjs'), 'utf8'); assert.ok(doc.size > 10); for (const k of doc) assert.ok(new RegExp(`j\\.${k}\\b`).test(loc), `bộ lọc chưa biết trường ${k}`);
});

test('xem thử, đổi tên, bỏ rồi lấy lại, mở lại app, chia sẻ sang máy khác', async () => {
  const goi = [], k = kho('b', { veDongTac: async (x) => { goi.push(x.nguoi); return veGia(x); } }), [ma] = (await k.nhap(luong(tepMau()), { ten: 'a.dongtac.json' })).mon;
  await Promise.all([k.sua(ma, { nhan_vat: 'be_na' }), k.sua(ma, { nhan_vat: 'be_na' })]); assert.deepEqual(goi, ['be_na']); await k.sua(ma, { nhan_vat: 'ong_noi' }); assert.equal(k.ds.get(ma).mau, 'ong_noi'); assert.match(k.tomTat().mon.find((x) => x.ma === ma).anh, /^\/anh-tn\/dt_/);
  await sai(k.sua(ma, { nhan_vat: '../x' }), /Chọn người khác/); await sai(k.sua(ma, { nhan_vat: 'constructor' }), /Chọn người khác/);
  await k.sua(ma, { ten: 'Chào kiểu Tí' }); await k.xoa({ ma: [ma] }); assert.ok(!TN.has(ma)); assert.equal(k.tomTat().rac[0].muc, 'dong_tac'); await k.khoiPhuc({ ma: [ma] }); assert.equal(TN.get(ma).ten, 'Chào kiểu Tí');
  assert.equal(kho('b').ds.get(ma).mau, 'ong_noi'); await sai(k.xoa({ ma: ['ds_vay'] }), /Không tìm thấy/);
  // bỏ món đúng lúc đang vẽ: hình vẽ xong không dựng lại thư mục của nó
  let tha; const cham = kho('c', { veDongTac: async (x) => { await new Promise((r) => { tha = r; }); return veGia(x); } }), [m2] = (await cham.nhap(luong(tepMau()), { ten: 'a.dongtac.json' })).mon, dang = cham.sua(m2, { nhan_vat: 'be_na' }); while (!tha) await new Promise((r) => setTimeout(r, 5)); await cham.xoa({ ma: [m2] }); tha(); await dang; assert.ok(!existsSync(cham.d(m2)));
  const n = kho('d'); rmSync(k.d(ma, 'anh.png')); const g = k.goi(/goi\/(\w+)\.ntv/.exec((await k.xuat({ ma: [ma] })).tep)[1]), r = await n.nhap(Readable.from([readFileSync(g.tep)]), { ten: 'x.ntv' }); assert.equal(n.ds.get(r.mon[0]).ten, 'Chào kiểu Tí'); assert.equal(n.ds.get(r.mon[0]).dai, 2);
});

test('đưa vào phim: lời nhắc gọi đúng động tác, tệp đi theo phim, tên động tác có sẵn không bắt nhầm từ thường', async () => {
  const k = kho('e'), [ma] = (await k.nhap(luong(tepMau()), { ten: 'a.dongtac.json' })).mon;
  assert.deepEqual(tnNhacTen('Bé Na ngồi, vẫy tay rồi đi vui').map((x) => x.ma), []); assert.deepEqual(tnNhacTen('Bé Na làm điệu vẫy kiểu tí giữa phố').map((x) => x.ma), [ma]);
  const d = { prompt: 'Bé Na gặp bạn rồi làm Vẫy kiểu Tí', boi_canh: 'pho', chat_luong: 'nhap', dai: 8, tai_nguyen: ['ds_ok', 'ds_tt_om', 'ds_nhay_hip_hop', 'ds_cx_buon', 'ds_di_vui'] }, { yc } = docYeuCau(d), l = loiNhac({ id: 'abc123', ...yc });
  for (const c of ["nv.lam(t, 'ok')", "p.tuong_tac('om', t, a, b)", "p.nhay('hip_hop', [nv]", "nv.dien(t, 'buon'", "kieu='đi vui'", `nv.lam(t, '${ma}.dongtac.json')`, 'app/DIEN_VIEN.md']) assert.ok(l.includes(c), c);
  assert.equal(l.match(/bắt buộc phải có và thấy rõ/g).length, 5); assert.ok(!/undefined|null/.test(l.slice(l.indexOf('Động tác người dùng'), l.indexOf('CÂU CHUYỆN'))));
  const h = new HangDoi({ thuMuc: path.join(GOC, 'du_an') }), v = { id: 'abc123', ...yc }; mkdirSync(h.d(v.id), { recursive: true }); h.ghiTn(v);
  assert.deepEqual(JSON.parse(readFileSync(h.d(v.id, `${ma}.dongtac.json`), 'utf8')).ten, 'Vẫy kiểu Tí'); assert.equal(Object.keys(JSON.parse(readFileSync(h.d(v.id, 'tai_nguyen.json'), 'utf8'))).length, 6);
  await k.xoa({ ma: [ma] }); assert.ok(docTn(null, '', yc.tai_nguyen)[ma], 'phim cũ vẫn sửa được sau khi món bị bỏ'); assert.throws(() => docYeuCau({ ...d, tai_nguyen: ['ds_khong_co'] }), /không còn trong kho/);
});

test('tệp thật chạy qua bộ dựng cảnh và bộ lọc an toàn trên mọi nhân vật mẫu', { skip: !coBpy && 'máy này chưa có bộ dựng hình', timeout: 600e3 }, async () => {
  await Promise.all(Object.keys(D.NGUOI_MAU).map(async (ai) => {
    const d = path.join(GOC, `canh_${ai}`); mkdirSync(d); writeFileSync(path.join(d, 'dt_abc123.dongtac.json'), JSON.stringify(tepMau())); const x = D.xemCuaToi('dt_abc123', 2, ai); writeFileSync(path.join(d, 'canh.py'), x.canh);
    const { chay } = await import('../tien_trinh.mjs'), r = await chay(PY, [path.join(APP, 'chay_canh.py'), 'nhanh', path.join(d, 'canh.py'), '320', '320', String(x.dai), path.join(d, 'ra')], { cwd: d, env: process.env, hanGiay: 500 }).xong;
    assert.equal(r.ma, 0, `${ai}: ${r.duoi.join('\n').slice(-600)}`); assert.ok(Math.max(...x.khung[0]) < JSON.parse(readFileSync(path.join(d, 'ra', 'canh.json'), 'utf8')).khung); assert.equal(new Set(x.khung[0]).size, 16);
  }));
});
