// Chỗ nối giữa các phần: hàng đợi với ổ đầy, sửa nhiều lần, cảnh lỗi khi Claude vắng, tắt app lúc ghép; bộ dựng hình với phim nhiều đoạn.
import test, { after } from 'node:test';
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { chmodSync, cpSync, existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const T = path.dirname(fileURLToPath(import.meta.url)), GOC = mkdtempSync(path.join(tmpdir(), 'ntv chỗ nối ')), PY_THAT = process.env.NTV_PYTHON;
Object.assign(process.env, { NTV_DU_AN: path.join(GOC, 'du_an'), NTV_TU_TAO: path.join(GOC, 'tu_tao'), NTV_KHO_AM: path.join(GOC, 'kho_am'), NTV_KHO_TN: path.join(GOC, 'kho_tn'), NTV_MOI_TRUONG: path.join(GOC, 'mt'), NTV_CLAUDE: path.join(T, 'claude_gia.mjs'), NTV_PYTHON: path.join(T, 've_gia.mjs'), PHIM_MAY_VE: 'CYCLES', NTV_KIEU_VE: 'ky' });
chmodSync(process.env.NTV_PYTHON, 0o755);
const { HangDoi } = await import('../viec.mjs'), { ThuVien } = await import('../thu_vien.mjs'), { loiNhac } = await import('../kho.mjs'), { TroApp } = await import('../tro_app.mjs'), { hoi } = await import('../tien_trinh.mjs');
const YC = { prompt: 'Hổ chạy trong rừng', boi_canh: 'rung', chat_luong: 'nhap', dai: 2, nhan_vat: [{ ten: 'ho' }], loi_thoai: [] };
const h = new HangDoi(), D = process.env.NTV_DU_AN; let so = 0;
after(async () => { await h.tat(); try { rmSync(GOC, { recursive: true, force: true, maxRetries: 5, retryDelay: 100 }); } catch { /* Windows còn giữ tệp tạm */ } });
const cho = async (f, noi) => { for (let i = 0; i < 500; i++) { const x = await f(); if (x) return x; await new Promise((r) => setTimeout(r, 30)); } throw new Error(`Chờ quá lâu: ${noi}`); };
const nghi = (id) => cho(() => !h.dang && !['cho', 'claude', 'render'].includes(h.ds.get(id).trang_thai) && h.ds.get(id), id);
const them = (doi = {}, tep = {}) => { const id = `choNoi`.toLowerCase() + String(++so).padStart(3, '0'), v = { ...YC, id, tieu_de: id, nhom: id, ban: 1, hieu_ung: 'vua', trang_thai: 'xong', buoc: 'Xong', canh_xong: true, tao_luc: so, xep_luc: so, ...doi }; mkdirSync(h.d(id)); for (const [t, x] of Object.entries({ 'canh.py': '# cảnh\n', 'phim.mp4': 'x', 'viec.json': JSON.stringify(v), ...tep })) if (x !== null) writeFileSync(h.d(id, t), x); h.ds.set(id, v); return v; };
const dung = (f) => { const k = h.keTiep; h.keTiep = () => {}; try { return f(); } finally { h.keTiep = k; } };
const oDay = (f) => { const l = h.luu; h.luu = () => { throw Object.assign(new Error('ENOSPC'), { code: 'ENOSPC' }); }; try { return f(); } finally { h.luu = l; } };
const PC = JSON.stringify({ cu: [{ tu: 0, den: 1, anh: .5, ai: [] }, { tu: 1, den: 2, anh: 1.5, ai: [] }], loi: [] });

test('ổ đầy lúc bấm Vẽ phim, Vẽ lại, gửi sửa: trả lại như cũ, bấm lại được', () => dung(() => {
  const a = them({ trang_thai: 'duyet', buoc: 'chờ xem' }), b = them({}, { 'phim.mp4': null }), c = them({ trang_thai: 'duyet', buoc: 'chờ xem' }, { 'phan_canh.json': PC }), tv = new ThuVien(h);
  oDay(() => { assert.throws(() => h.ve(a.id), /đã đầy/); assert.throws(() => tv.veLai(b.id), /đã đầy/); assert.throws(() => h.sua(c.id, { yeu_cau: 'khác', cu: 1 }), /đã đầy/); assert.throws(() => h.sua(c.id, { hieu_ung: 'nhe' }), /đã đầy/); });
  assert.deepEqual([a.trang_thai, a.da_duyet, b.trang_thai, b.ve_lai, c.trang_thai, c.buoc, c.yeu_cau, c.hieu_ung], ['duyet', undefined, 'xong', undefined, 'duyet', 'chờ xem', undefined, 'vua']); assert.ok(existsSync(h.d(c.id, 'phan_canh.json')) && !existsSync(h.d(c.id, 'truoc_sua')));
  h.ve(a.id); tv.veLai(b.id); assert.deepEqual([a.trang_thai, b.trang_thai], ['cho', 'cho']); for (const v of [a, b]) h.huy(v.id);
}));

test('sửa tiếp ở bảng phân cảnh: khoảng giây, độ dài của lần sửa trước không dính lại; bỏ lần sửa thì trả đủ', () => dung(() => {
  const v = them({ trang_thai: 'duyet', dai: 3, dai_cu: 2, tu: .5, den: 1, canh_nguyen: true, yeu_cau: 'cũ' }, { 'phan_canh.json': PC });
  h.sua(v.id, { yeu_cau: 'đổi cả phim sang hoàng hôn' }); assert.deepEqual([v.tu, v.den, v.dai_cu, v.canh_nguyen], [undefined, undefined, undefined, undefined]); const p = loiNhac(v); assert.match(p, /hoàng hôn/); assert.doesNotMatch(p, /Chỉ sửa từ giây|Độ dài phim đổi/);
  h.huy(v.id); assert.deepEqual([v.trang_thai, v.tu, v.den, v.dai_cu, v.canh_nguyen, v.yeu_cau], ['duyet', .5, 1, 2, true, 'cũ']);
  const w = them({ trang_thai: 'duyet' }, { 'phan_canh.json': PC }); h.sua(w.id, { yeu_cau: 'x', tu: .5, den: 1, dai: 3 }); assert.equal(w.den, 1);
  w.truoc_sua = JSON.parse(JSON.stringify(w.truoc_sua)); h.huy(w.id); assert.deepEqual([w.trang_thai, w.tu, w.den, w.dai, w.dai_cu, w.yeu_cau], ['duyet', undefined, undefined, 2, undefined, undefined], 'mở lại app rồi mới bỏ lần sửa');
}));

test('phim cũ chưa có mức hiệu ứng là không có hiệu ứng; đổi mức không cần viết lời; phim đã duyệt thì vẽ luôn', () => dung(() => {
  const v = them({ hieu_ung: undefined }), a = h.sua(v.id, { am_thanh: { giong: false, tu_dong: true } }), b = h.sua(v.id, { hieu_ung: 'vua' }); assert.deepEqual([a.hieu_ung, b.hieu_ung, h.banDep(v.id, {}).hieu_ung], ['tat', 'vua', 'tat']); assert.ok(b.canh_xong);
  const d = them({ duyet: true, da_duyet: 'abc' }); assert.equal(h.sua(d.id, { hieu_ung: 'nhe' }).da_duyet, 'abc'); assert.equal(h.sua(d.id, { yeu_cau: 'x' }).da_duyet, undefined, 'cảnh sẽ đổi thì phải duyệt lại');
  for (const x of h.ds.values()) if (x.trang_thai === 'cho') h.huy(x.id);
}));

test('cảnh lỗi mà Claude đang vắng: bấm Làm lại vẫn gửi đúng lỗi cho Claude, không viết phim khác', async () => {
  const v = them({}), tim = h.timClaude; writeFileSync(h.d(v.id, 'canh.py'), '# LOI\n'); h.timClaude = () => null; const b = h.banDep(v.id, {}); h.keTiep(); assert.equal((await nghi(b.id)).trang_thai, 'loi'); assert.match(b.loi_canh.cau, /NameError/); assert.ok(!('loi_canh' in h.danhSach().find((x) => x.id === b.id)));
  h.timClaude = tim; h.lamLai(b.id); assert.equal((await nghi(b.id)).trang_thai, 'xong', b.loi); assert.equal(b.loi_canh, undefined);
  const goi = readFileSync(path.join(D, 'goi.jsonl'), 'utf8').trim().split('\n').map((x) => JSON.parse(x).p).filter((p) => p.includes(b.id)); assert.equal(goi.length, 1); assert.match(goi[0], /<loi>[\s\S]*NameError/);
});

test('đang ghép phụ đề, logo: app không tự tắt, bấm tắt được báo, tắt thì dừng cả tiến trình', async () => {
  const k = new HangDoi({ thuMuc: path.join(GOC, 'k2') }), v = { ...YC, id: 'ghepngan1', trang_thai: 'xong' }; k.ds.set(v.id, v);
  const tro = Object.assign(Object.create(TroApp.prototype), { hang: k, caiVao: {}, cn: {}, banCu: {}, xuong: { dang: {} } }); assert.deepEqual([tro.ban(), tro.lyDoGiu()], [false, null]);
  let pid; const viec = k.viecNgan(v, async (chay) => { const p = chay(process.execPath, ['-e', 'setTimeout(() => {}, 60000)']); pid = [...k.ngan][0].pid; return p; }); viec.catch(() => {});
  assert.equal(tro.ban(), true); assert.match(tro.lyDoGiu(), /đang ghép/); const t0 = Date.now(); await k.tat(); assert.ok(Date.now() - t0 < 4000); await assert.rejects(viec, /đang tắt/); assert.throws(() => process.kill(pid, 0), 'ffmpeg đã dừng');
});

test('khung Blender vẽ dở: đổi tệp kèm cảnh thì bỏ khung cũ, không đổi gì thì làm tiếp', async () => {
  const v = h.tao({ ...YC, prompt: 'CHAM' }), khung = () => { try { return readdirSync(h.d(v.id, 'phim')).filter((f) => /^f_/.test(f)).length; } catch { return 0; } }; const ve = () => readFileSync(h.d(v.id, 've.log'), 'utf8').trim().split('\n').length;
  await cho(() => khung() >= 5, 'vài khung'); h.huy(v.id); await nghi(v.id); h.lamLai(v.id); await cho(() => v.trang_thai === 'render' && khung() >= 10, 'vẽ tiếp'); h.huy(v.id); await nghi(v.id); assert.ok(ve() < 40);
  writeFileSync(h.d(v.id, 'am_thanh.json'), '{"giong":true,"mon":{}}'); const n = ve(); h.lamLai(v.id); assert.equal((await nghi(v.id)).trang_thai, 'xong'); assert.equal(ve() - n, 48, 'vẽ lại từ khung đầu');
});

test('câu báo gọi đúng tên nút trên trang Cài đặt', () => {
  const A = path.join(T, '..'), nut = 'Cài phần còn thiếu'; assert.ok(readFileSync(path.join(A, 'web', 'js', 'cai_dat.js'), 'utf8').includes(`nut('${nut}'`));
  for (const f of [...readdirSync(A).filter((x) => x.endsWith('.mjs')).map((x) => path.join(A, x)), path.join(A, '..', 'nguon', 'phim.py')]) for (const d of readFileSync(f, 'utf8').split('\n')) if (!/^\s*(\/\/|\*|\/\*)/.test(d)) assert.doesNotMatch(d, /[Bb]ấm Cài đặt/, `${path.basename(f)}: ${d.slice(0, 120)}`);
});

/* ── Bộ dựng hình thật ── */
const coBpy = PY_THAT && existsSync(PY_THAT) && (await hoi(PY_THAT, ['-c', 'import bpy, scipy'], { hanGiay: 90 })).ma === 0, canPy = coBpy ? { timeout: 240000 } : { skip: 'máy chưa có bpy' };
const py = (ma, env = {}) => new Promise((ok, hong) => { const c = spawn(PY_THAT, ['-'], { env: { ...process.env, ...env }, cwd: GOC }), ra = [], loi = []; c.stdout.on('data', (b) => ra.push(b)); c.stderr.on('data', (b) => loi.push(b)); c.on('close', (m) => { const s = Buffer.concat(ra).toString(), x = s.split('\n').find((d) => d.startsWith('KQ ')); m === 0 && x ? ok(JSON.parse(x.slice(3))) : hong(new Error(`${s.slice(-800)}\n${Buffer.concat(loi).toString().slice(-3000)}`)); }); c.stdin.end(`import sys, json\nsys.path[:0] = [${JSON.stringify(path.join(T, '..', '..', 'nguon'))}, ${JSON.stringify(path.join(T, '..'))}]\n${ma}`); });

test('phim nhiều đoạn: tiếng một lần không đứt ở ranh giới, nhạc nối tới lúc nhạc mới bắt đầu', canPy, async () => {
  const x = await py(`import phim
def kh(lop): return dict(lop=lop, tao={}, mon={}, ten={})
q = phim.gop_ke_hoach([(0, 96, kh([dict(kieu='nhac', ten='a', t=0., den=4., mo=True), dict(kieu='am', ten='no', t=3.7, den=4., mo=True), dict(kieu='am', ten='phanh_gap', t=3., den=3.5), dict(kieu='am', ten='coi', t=3., den=3.8, mo=False)])), (96, 120, kh([dict(kieu='nhac', ten='b', t=2.5, den=5., mo=True)]))])
print('KQ', json.dumps([l['den'] for l in q['lop']]))`);
  assert.deepEqual(x, [6.5, 9, 3.5, 3.8, 9]);
});

test('hòa giữa hai cú: máy cũ và máy mới giữ hiệu ứng hành động trong cả phần hòa; đường xe khớp xe thật ở phần chạy lố', canPy, async () => {
  const x = await py(`import phim, may_quay, bpy
def lam(pha):
    p = phim.Phim('phong', 5); n = p.them('ho', s=20, toc_do=13); pha(n); p.may_theo(n, tu=0); p.may_theo(n, lech=(-3.5, -7, 1.8), tu=3); p.chuyen(3, 'hoa', trong=1.2); p.hoan_tat(); return p, n
def gt(o, k, i, f): return next(c for b in o.animation_data.action.layers[0].strips[0].channelbags for c in b.fcurves if c.data_path == k and c.array_index == i).evaluate(f)
p, n = lam(lambda n: n.tang_toc(2.0)); a, b = p.may; tc = [[gt(o.data, 'lens', 0, f) for f in (60, 72, 78, 84)] for o in (a, b)]
p, n = lam(lambda n: n.nhay(2.6)); a, b = p.may; dz = [[gt(o, 'delta_location', 2, f) for f in (66, 72, 76, 82)] for o in (a, b)]; nh = [n.vet[f]['nhac'] for f in (66, 72, 76, 82)]
p = phim.Phim('phong', 4); n = p.them('ho', s=20, toc_do=12); p.cham_lai(3.3, .8, .3); p.quay('ngang_mat', n, tu=0); p._dau_duoi = 14; p.hoan_tat(); v = may_quay.vet(p, n); lech = max((n._vi_tri(f/24)[0]-phim.Vector(v[[f]][0][0])).length for f in range(90, 110))
print('KQ', json.dumps(dict(tc=tc, dz=dz, nh=nh, lech=lech)))`);
  for (let i = 0; i < 4; i++) { assert.ok(Math.abs(x.tc[0][i] - x.tc[1][i]) < .05, `tiêu cự ${JSON.stringify(x.tc)}`); assert.ok(x.nh[i] < .05 || (x.dz[0][i] > .2 * x.nh[i] && x.dz[1][i] > .2 * x.nh[i]), `độ nhấc ${JSON.stringify([x.dz, x.nh])}`); }
  assert.ok(x.tc[0][2] < 31, 'đang bứt tốc thì góc phải rộng'); assert.ok(x.nh.some((n) => n > .3)); assert.ok(x.lech < .01, `lệch ${x.lech} m`);
});

test('cảnh dùng random dựng lại ra đúng một hình; bảng phân cảnh cho biết kiểu chuyển và nơi', canPy, async () => {
  const d = path.join(GOC, 'ngau'); mkdirSync(d); writeFileSync(path.join(d, 'canh.py'), "from phim import Phim, Doan\nimport random\nS = random.uniform(30, 60)\ndef mot(p):\n    n = p.them('dom_dom', s=random.uniform(30, 60)); p.may_theo(n, tu=0); p.may_theo(n, lech=(-3, -6, 2), tu=1); p.chuyen(1, 'sao', trong=.4)\ndef hai(p):\n    n = p.them('dom_dom', s=S); p.may_theo(n, tu=0)\ndef tao(): return [Doan('phong', 2, mot), Doan('phong', 1, hai, vao='son')]\n");
  const x = await py(`import os, chay_canh
def lam(thu):
    p = chay_canh.nap(${JSON.stringify(path.join(d, 'canh.py'))}, 3); ra = {}
    for i in thu: q = p.mo(i); ra[i] = q.nv[0].s0
    return ra, p.phan_canh()['cu']
a, cu = lam([0, 1]); b, _ = lam([1, 0])
print('KQ', json.dumps(dict(a=[a[0], a[1]], b=[b[0], b[1]], cu=[[c.get('vao'), c.get('boi_canh')] for c in cu])))`);
  assert.deepEqual(x.a, x.b); assert.notEqual(x.a[0], x.a[1]); assert.deepEqual(x.cu, [[null, 'phong'], ['sao', 'phong'], ['son', 'phong']]);
});

test('cọc chắn trước mặt vẫn được nhắc sau khi lọc nhanh', canPy, async () => {
  const x = await py(`import phim, bpy
def lam(coc):
    p = phim.Phim('phong', 2); n = p.them('ho', s=20, toc_do=0)
    if coc:
        P, h = p.duong(20); bpy.ops.mesh.primitive_cylinder_add(radius=.25, depth=8, location=(P.x+3.1*.75, P.y-2.6-7*.55, 2)); bpy.context.object.name = 'CocTieu'
    p.may_theo(n, lech=(3.5, -9, 1.8), nhin=(0, -.3, 1.9), tu=0); p.hoan_tat(); return [s for s in p.nhac_hu if 'chắn' in s]
print('KQ', json.dumps([lam(False), lam(True)]))`);
  assert.deepEqual(x[0], []); assert.equal(x[1].length, 1); assert.match(x[1][0], /cọc tiêu/);
});

test('tên món có biểu tượng cảm xúc vẫn được nhận khi lời kể không gõ biểu tượng', async () => {
  const { TN, RIENG, tnNhacTen, monNhacTen } = await import('../kho.mjs');
  const mon = [['ha_zzzzz1', 'Biển hội chợ 🎪'], ['ha_zzzzz2', 'Cờ 🇻🇳 đỏ'], ['ha_zzzzz3', '🎁'], ['ha_zzzzz4', 'Hộp 👍🏽'], ['ha_zzzzz5', 'Biển số 5']];
  try {
    for (const [ma, ten] of mon) TN.set(ma, { ma, nhom: 'hinh_anh', ten, rong: 1, cao: 1 });
    const goi = (s) => tnNhacTen(s).map((c) => c.ma.at(-1)).sort().join('');
    assert.equal(goi('Hổ chạy qua Biển hội chợ, vẫy cờ đỏ.'), '12');
    assert.equal(goi('Hổ chạy qua biển hội chợ 🎪 rồi dừng'), '1');
    assert.equal(goi('Tặng 🎁 cho Tê'), '3');
    assert.equal(goi('Tê thấy Hộp rơi'), '4'); assert.equal(goi('một cái hộp rơi'), '');
    assert.equal(goi('Đi biển hội chợ_cũ, biển số 55'), '');
    RIENG.set('nv_zzzzz1', { ma: 'nv_zzzzz1', nhom: 'nhan_vat', ten: 'Gấu Mật 🐻' });
    assert.deepEqual(monNhacTen('gấu mật ăn kem').map((c) => c.ma), ['nv_zzzzz1']);
  } finally { for (const [ma] of mon) TN.delete(ma); RIENG.delete('nv_zzzzz1'); }
});
