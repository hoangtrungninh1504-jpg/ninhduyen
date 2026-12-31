import test, { after } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const T = path.dirname(fileURLToPath(import.meta.url)), GOC = mkdtempSync(path.join(tmpdir(), 'ntv tu tao '));
Object.assign(process.env, { NTV_DU_AN: path.join(GOC, 'du_an'), NTV_TU_TAO: path.join(GOC, 'tu_tao'), NTV_MOI_TRUONG: path.join(GOC, 'mt'), NTV_CLAUDE: path.join(T, 'claude_gia.mjs'), NTV_PYTHON: path.join(GOC, 'chua_co'), NTV_KIEU_VE: 'ky' });
const { BANG, Xuong, canhThu, docCongThuc } = await import('../tu_tao.mjs'), { docYeuCau, loiNhac } = await import('../kho.mjs'), { HangDoi } = await import('../viec.mjs');
after(() => rmSync(GOC, { recursive: true, force: true }));
let ve = 0;
const moi = () => new Xuong({ ve: async (tam, anh) => { ve++; assert.ok(existsSync(path.join(tam, 'tu_tao.json'))); writeFileSync(anh, 'anh'); } });
const YC = { prompt: 'Chạy trong rừng', boi_canh: 'rung', chat_luong: 'nhap', dai: 2, nhan_vat: [], loi_thoai: [] };

test('bảng tùy chọn đúng khuôn, mẫu sẵn hợp lệ', () => {
  for (const [nhom, b] of Object.entries(BANG)) for (const [loai, l] of Object.entries(b.loai)) {
    assert.ok(l.ten && l.truong.length && l.mau_san.length >= 6, loai);
    assert.equal(new Set(l.truong.map((t) => t.ma)).size, l.truong.length);
    const co = new Map(l.truong.map((t) => [t.ma, t]));
    for (const t of l.truong) { assert.ok(t.ten && t.nhom && t.mac_dinh !== undefined, t.ma); assert.deepEqual(docCongThuc({ nhom, loai, gia_tri: { [t.ma]: t.mac_dinh } }).gia_tri[t.ma], t.mac_dinh, `mặc định ${t.ma}`); }
    for (const m of l.mau_san) for (const [k, v] of Object.entries(m.gia_tri)) { assert.ok(co.has(k), `${m.ten}: ${k}`); assert.deepEqual(docCongThuc({ nhom, loai, gia_tri: { [k]: v } }).gia_tri[k], v, `${m.ten}: ${k}`); }
  }
});

test('công thức xấu bị đưa về an toàn', () => {
  for (const l of ['__proto__', 'constructor', 'x', null]) assert.throws(() => docCongThuc({ nhom: 'nhan_vat', loai: l }));
  assert.throws(() => docCongThuc({ nhom: 'toString', loai: 'thu' }));
  const xau = Object.fromEntries(BANG.nhan_vat.loai.thu.truong.map((t) => [t.ma, { so: 1e9, mau: 'red;', chon: 'constructor', bat: 'x', chu: '`<script>`'.repeat(50) }[t.kieu]]));
  const c = docCongThuc({ nhom: 'nhan_vat', loai: 'thu', ten: '<b>A\n</b>', gia_tri: { ...xau, la: 1 } });
  assert.ok(!('la' in c.gia_tri) && !/[<>\n]/.test(c.ten));
  for (const t of BANG.nhan_vat.loai.thu.truong) if (t.kieu === 'so') assert.equal(c.gia_tri[t.ma], t.max); else if (t.kieu !== 'chu') assert.equal(c.gia_tri[t.ma], t.mac_dinh);
  assert.match(canhThu(c), /nv_xem000/);
});

test('lưu, mở lại app, dùng trong phim, xóa mà phim cũ vẫn giữ', async () => {
  const x = moi(), { ma } = await x.luu({ nhom: 'nhan_vat', loai: 'thu', ten: 'Gấu Mật', tinh: 'ham ăn' });
  assert.match(ma, /^nv_[a-z0-9]{6}$/); assert.ok(existsSync(x.d(ma, 'anh.png')));
  await assert.rejects(x.luu({ nhom: 'nhan_vat', loai: 'xe', ten: 'gấu mật' }), /Đã có/);
  await assert.rejects(x.luu({ nhom: 'nhan_vat', loai: 'xe', ten: ' ' }), /đặt tên/);
  const bc = (await x.luu({ nhom: 'boi_canh', loai: 'pho', ten: 'Phố Kẹo' })).ma, xe = (await x.luu({ nhom: 'nhan_vat', loai: 'xe', ten: 'Bí Ngô' })).ma;
  const lan = ve; await x.luu({ ma, nhom: 'nhan_vat', loai: 'thu', ten: 'Gấu Mật Ong' }); assert.equal(ve, lan, 'không đổi dáng thì dùng lại ảnh');
  const y = moi(); assert.equal(y.danhSach().length, 3); assert.equal(y.lay(ma).ten, 'Gấu Mật Ong');
  const { yc } = docYeuCau({ ...YC, boi_canh: bc, nhan_vat: [{ ten: xe, cuoi: ma }], loi_thoai: [{ ai: ma, loi: 'Ngon!' }] });
  const n = loiNhac({ id: 'abc123', ...yc });
  assert.ok(n.includes(`p.them(('${ma}', '${xe}')`) && n.includes(`'${bc}' (Phố Kẹo)`) && n.includes(`Phim('${bc}'`) && !n.includes('undefined'), n);
  assert.throws(() => docYeuCau({ ...YC, nhan_vat: [{ ten: ma, cuoi: 'ho' }] })); assert.throws(() => docYeuCau({ ...YC, boi_canh: ma })); assert.throws(() => docYeuCau({ ...YC, nhan_vat: [{ ten: bc }] }));
  const ke = docYeuCau({ ...YC, boi_canh: 'tu_chon', prompt: 'gấu mật ong dạo phố kẹo.' }).yc; assert.deepEqual(Object.keys(ke.rieng).sort(), [bc, ma].sort());
  assert.equal(docYeuCau({ ...YC, prompt: 'bí ngôi sao' }).yc.rieng, undefined);
  const h = new HangDoi(); h.keTiep = () => {}; const v = h.tao({ ...YC, nhan_vat: [{ ten: ma }] });
  assert.equal(JSON.parse(readFileSync(h.d(v.id, 'tu_tao.json'), 'utf8'))[ma].ten, 'Gấu Mật Ong'); assert.ok(!('rieng' in h.danhSach()[0]));
  y.xoa(ma); assert.ok(loiNhac(v).includes('Gấu Mật Ong')); assert.throws(() => docYeuCau({ ...YC, nhan_vat: [{ ten: ma }] })); assert.throws(() => y.xoa('nv_khongc'));
});

test('Claude gợi ý: điền đủ bảng, lỗi nói dễ hiểu', async () => {
  const x = moi(), d = { nhom: 'nhan_vat', loai: 'xe', mo_ta: 'chú gấu' };
  const r = await x.goiY(d); assert.equal(r.loai, 'thu'); assert.equal(r.loi_nhan, 'Chưa có cánh.'); assert.ok(!/[<>]/.test(r.ten)); assert.equal(Object.keys(r.gia_tri).length, BANG.nhan_vat.loai.thu.truong.length);
  await assert.rejects(x.goiY({ ...d, mo_ta: 'RAC' }), /đúng mẫu/); await assert.rejects(x.goiY({ ...d, mo_ta: 'LOI' }), /chưa đăng nhập/); await assert.rejects(x.goiY({ ...d, mo_ta: '' }), /tả/);
});

test('chưa cài bộ dựng hình thì báo rõ; bấm lại thì việc cũ dừng', async () => {
  const x = new Xuong({ ve: (tam, anh, th) => new Promise((ok, hong) => { const h = setTimeout(() => { writeFileSync(anh, 'a'); ok(); }, 300); th.addEventListener('abort', () => { clearTimeout(h); hong(new Error('x')); }); }) });
  const mau = BANG.nhan_vat.loai.thu.truong.find((t) => t.kieu === 'mau').ma, a = x.xem({ nhom: 'nhan_vat', loai: 'thu', gia_tri: { [mau]: '#010203' } });
  const b = x.xem({ nhom: 'nhan_vat', loai: 'thu', gia_tri: { [mau]: '#030201' } });
  await assert.rejects(new Xuong().xem({ nhom: 'nhan_vat', loai: 'thu', gia_tri: { [mau]: '#0a0b0c' } }), /chưa được cài/i);
  await assert.rejects(a, /Đã dừng/); assert.match((await b).khoa, /^[a-f0-9]{24}$/);
});
