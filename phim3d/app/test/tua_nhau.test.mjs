// Nằm, ngồi tựa nhau và con nhỏ đi trên bụng con lớn: chạm thật mà không xuyên, vẫn thở. Đo trên lưới Blender, không dùng phép tính của máy xếp dáng.
import test, { describe } from 'node:test';
import assert from 'node:assert/strict';
import { spawn, spawnSync } from 'node:child_process';
import { readFileSync } from 'node:fs';
import path from 'node:path';
import { APP, pythonMoiTruong } from '../moi_truong.mjs';

const py = process.env.NTV_PYTHON || process.env.NTV_PYTHON_BPY || pythonMoiTruong(), co = spawnSync(py, ['-c', 'import bpy, skimage']).status === 0, bo = { skip: !co && 'máy này chưa có bpy (đặt NTV_PYTHON)', timeout: 600e3 };
const chay = (...t) => new Promise((xong) => { let ra = ''; const p = spawn(py, [path.join(APP, 'test', 'kiem_tua.py'), ...t], { env: { ...process.env, PYTHONUTF8: '1' } }); for (const o of [p.stdout, p.stderr]) o.on('data', (d) => { ra += d; }); p.on('close', (ma) => xong({ ma, ra })); });
const doc = (ra) => Object.assign({}, ...ra.split('\n').filter((d) => d.startsWith('@@')).map((d) => JSON.parse(d.slice(2))));
const CAP = `goi_dau|Heo Hồng|Ếch Thể Thao|Ếch Thể Thao|Ếch Thể Thao
gac_len|Gấu Nâu Bự|Cáo Lém
dua_vai|Hổ Lửa|Hổ Rừng
dua_vai|Ngựa Nâu|Chó Đốm
goi_dau|Heo Hồng|Ếch Cốm
goi_dau|be_bong|Gấu Trúc Non
goi_dau|chi_linh|anh_tuan
goi_dau|Rùa Đủng Đỉnh|Chuột Nhắt Anh Hùng
gac_len|dv_dua_hau|dv_kem
gac_len|Voi Con|Chuột Nhắt Anh Hùng
goi_dau|Voi Xám|Sư Tử Con
gac_len|ong_noi|be_bong
dua_vai|Hươu Cao Ráo|Sói Rừng
gac_len|anh_tuan|Mèo Vàng
dua_vai|rb_tivi|cu_ti
goi_dau|rb_ti_tach|Thỏ Bông
dua_vai|dv_tra_sua|dv_banh_mi
goi_dau|Chó Đốm|Mèo Vàng
gac_len|Cá Sấu Sông|Ếch Cốm
gac_len|Bò Sữa Đồng Cỏ|Cóc Tía
dua_vai|Voi Con|Thỏ Bông
goi_dau|Voi Con|Cún Đốm
goi_dau|Ngựa Nâu|be_na
dua_vai|Gấu Nâu Bự|Heo Hồng|Thỏ Bông|Mèo Vàng|be_bong`.split('\n');

const CHO = `cv_heo|cv_ech>0:bụng|cv_ech>1:vai|cv_ech>0:đầu
Heo Hồng|Ếch Cốm>0:bụng|Ếch Cốm>1:lưng
Gấu Nâu Bự|be_na>0:đùi|Mèo Vàng>1:bụng
anh_tuan|chi_linh>0:vai|cu_ti>0:đùi
Ngựa Nâu|be_na>0:bụng|Cún Đốm>1:ngực
rb_ti_tach|Thỏ Bông>0:ngực
Gấu Trúc Non|be_bong>0:hông|cu_ti>1:đầu
Gấu Nâu Bự|Mèo Vàng>0:bụng|Chuột Nhắt Anh Hùng>0:vai|be_na>0:đùi
ong_noi|be_bong>0:ngực|Cún Đốm>0:chân
Bò Sữa Đồng Cỏ|Ếch Cốm>0:bụng|Cóc Tía>0:đầu
cv_heo|cv_ech4>0:bụng|cv_coc>1:lưng
cv_meo4|cv_ech4>0:lưng
Cá Sấu Sông|Ếch Cốm>0:lưng|Cóc Tía>0:đầu
co_lan|be_na>0:vai|cu_ti>1:đùi|Mèo Vàng>0:chân
dv_dua_hau|dv_kem>0:bụng`.split('\n');
const DANG = `anh_tuan>>ngồi|chi_linh>0:lưng>ngồi|Mèo Vàng>0:đùi
Gấu Nâu Bự>>ngồi|cv_ech>0:lưng>ngồi|be_na>0:vai>ngồi
Heo Hồng|be_na>0:bụng>ngồi|Ếch Cốm>0:đầu>sấp
cv_heo>>nghiêng|cv_ech>0:bụng>ngửa|cv_ech>1:hông>nghiêng
Voi Con>>nghiêng|Thỏ Bông>0:lưng>ngồi|cu_ti>0:bụng>nghiêng
Chó Đốm>>ngồi|cu_ti>0:vai>ngồi
ong_noi>>ngồi|be_bong>0:đùi>ngửa|cu_ti>0:lưng>ngồi
rb_ti_tach>>sấp|rb_tivi>0:lưng>sấp
Gấu Trúc Non>>ngửa|Thỏ Bông>0:bụng>nghiêng
dv_tra_sua>>ngồi|dv_banh_mi>0:lưng>ngồi
co_lan>>ngồi|be_na>0:vai>ngồi|cu_ti>1:vai>ngồi`.split('\n');

describe('đo trên lưới Blender', { concurrency: 3 }, () => {
for (let n = 0; n < 3; n += 1) {
  const ds = CAP.filter((_, i) => i % 3 === n);
  test(`tựa nhau ${n + 1}/3: ${ds.length} nhóm vóc dáng lún dưới 1 cm, hở dưới 2 cm`, bo, async () => {
    const { ma, ra } = await chay('--tua', ...ds); assert.equal(ma, 0, ra.slice(-2500)); const d = doc(ra); assert.equal(Object.keys(d).length, ds.length);
    for (const [k, v] of Object.entries(d)) { assert.ok(v.lun < .01, `${k}: lún ${v.lun} m`); assert.ok(v.ho < .02, `${k}: hở ${v.ho} m`); }
  });
}
for (const ds of [['0', '2'], ['1', '4'], ['3']]) {
  test(`con nhỏ nhảy lên, đi, đứng trên mình con đang nằm thở rồi nhảy xuống (${ds})`, bo, async () => {
    const { ma, ra } = await chay('--tren', ...ds); assert.equal(ma, 0, ra.slice(-2500)); const d = doc(ra); assert.equal(Object.keys(d).length, ds.length);
    for (const [k, v] of Object.entries(d)) { assert.ok(v.lun < .01, `cảnh ${k}: lún ${v.lun} m`); assert.ok(v.ho < .02, `cảnh ${k}: hở ${v.ho} m`); assert.ok(v.tho > .005, `cảnh ${k}: con nằm không thở (${v.tho} m)`); assert.ok(v.nhanh < 7, `cảnh ${k}: nhảy cóc ${v.nhanh} m/giây`); assert.ok(v.cuoi < .03, `cảnh ${k}: xuống rồi mà còn lơ lửng ${v.cuoi} m`); }
  });
}
for (const [ten, NHOM] of [['mỗi con tựa đúng phần thân được chỉ', CHO], ['mỗi con một dáng, dựa lưng, ngồi, nằm lẫn nhau', DANG]]) for (let n = 0; n < 3; n += 1) {
  const ds = NHOM.filter((_, i) => i % 3 === n);
  test(`${ten} ${n + 1}/3: ${ds.length} nhóm`, bo, async () => {
    const { ma, ra } = await chay('--cho', ...ds); assert.equal(ma, 0, ra.slice(-2500)); const d = doc(ra); assert.equal(Object.keys(d).length, ds.length); assert.doesNotMatch(ra, /CẢNH BÁO/);
    for (const [k, v] of Object.entries(d)) { assert.ok(v.lun < .01, `${k}: lún ${v.lun} m`); assert.ok(v.ho < .02, `${k}: hở ${v.ho} m`); assert.ok(v.dung_cho < .02, `${k}: còn cách đúng chỗ tựa ${v.dung_cho} m`); }
  });
}
for (const ds of [['0', '1', '2', '3'], ['4', '5', '6', '7'], ['8']]) {
  test(`con nhỏ nằm hẳn trên mình con lớn (${ds})`, bo, async () => {
    const { ma, ra } = await chay('--len', ...ds); assert.equal(ma, 0, ra.slice(-2500)); const d = doc(ra); assert.equal(Object.keys(d).length, ds.length);
    for (const [k, v] of Object.entries(d)) { assert.ok(v.lun < .01, `cảnh ${k}: lún ${v.lun} m`); assert.ok(v.ho < .02, `cảnh ${k}: hở ${v.ho} m`); assert.ok(v.day > .1, `cảnh ${k}: tuột xuống đất`); if ('nhanh' in v) { assert.ok(v.nhanh < 7, `nhảy cóc ${v.nhanh} m/giây`); assert.ok(v.cuoi < .03, `xuống rồi mà còn lơ lửng ${v.cuoi} m`); } }
  });
}
test('đang nằm tựa: quay đầu, nói, chớp mắt được mà không lún; giật mình thì bật dậy nhanh', bo, async () => {
  const { ma, ra } = await chay('--dau'); assert.equal(ma, 0, ra.slice(-2500)); const d = JSON.parse(ra.trim().split('\n').at(-1));
  assert.ok(d.quay > 12, `đầu chỉ quay ${d.quay} độ`); assert.ok(d.mieng > .15, `miệng không nói ${d.mieng}`); assert.ok(d.chop > .6, `mắt không chớp ${d.chop}`); assert.ok(d.lun < .01, `lún ${d.lun} m`); assert.ok(d.day < 1, `dậy chậm ${d.day} giây`); assert.ok(d.dung > .6, 'dậy rồi chưa đứng thẳng');
});
test('gọi sai thì báo lỗi dễ hiểu, có gợi ý', bo, async () => {
  const { ma, ra } = await chay('--loi'); assert.equal(ma, 0, ra.slice(-2500)); const d = JSON.parse(ra.trim().split('\n').at(-1));
  assert.match(d.kieu, /ý bạn là/); assert.match(d.mot_con, /2 tới 5/); assert.match(d.chua_nam, /không nằm suốt/); assert.match(d.dang, /ngửa, nghiêng, sấp, ngồi/); assert.match(d.tua_lai, /đang tựa/); assert.match(d.cho, /chân, hông, bụng/); assert.match(d.to_qua, /co=/); assert.match(d.tren, /cùng danh sách/); assert.match(d.ngan, /ít nhất/); assert.match(d.phan, /không có chỗ tựa/); assert.match(d.vong, /vòng tròn/); assert.match(d.ngoai, /cùng danh sách/);
});
});
test('hướng dẫn có lệnh tựa nhau, nằm, đi trên mình', () => { const s = readFileSync(path.join(APP, 'DIEN_VIEN.md'), 'utf8'); for (const k of ['tua_nhau(', 'di_tren(', 'nam_tren(', 'trên bụng', '.nam(', "'dua_vai'", "'goi_dau'", "'gac_len'"]) assert.ok(s.includes(k), k); });
