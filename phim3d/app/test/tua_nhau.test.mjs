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
test('gọi sai thì báo lỗi dễ hiểu, có gợi ý', bo, async () => {
  const { ma, ra } = await chay('--loi'); assert.equal(ma, 0, ra.slice(-2500)); const d = JSON.parse(ra.trim().split('\n').at(-1));
  assert.match(d.kieu, /ý bạn là/); assert.match(d.mot_con, /2 tới 5/); assert.match(d.chua_nam, /không nằm suốt/); assert.match(d.dang, /ngửa, nghiêng, sấp, ngồi/); assert.match(d.tua_lai, /đang tựa/); assert.match(d.cho, /chân, hông, bụng/); assert.match(d.to_qua, /co=/);
});
});
test('hướng dẫn có lệnh tựa nhau, nằm, đi trên mình', () => { const s = readFileSync(path.join(APP, 'DIEN_VIEN.md'), 'utf8'); for (const k of ['tua_nhau(', 'di_tren(', '.nam(', "'dua_vai'", "'goi_dau'", "'gac_len'"]) assert.ok(s.includes(k), k); });
