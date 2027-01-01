// Diễn viên lên xe, ngồi lái, ngồi sau, xuống xe: tay bám vành lái, đi cùng thân xe, không thủng trần; mọi xe biết nói.
import test from 'node:test';
import assert from 'node:assert/strict';
import { spawn, spawnSync } from 'node:child_process';
import { readFileSync } from 'node:fs';
import path from 'node:path';
import { APP, pythonMoiTruong } from '../moi_truong.mjs';

const py = process.env.NTV_PYTHON || process.env.NTV_PYTHON_BPY || pythonMoiTruong(), co = spawnSync(py, ['-c', 'import bpy, skimage']).status === 0, bo = { skip: !co && 'máy này chưa có bpy (đặt NTV_PYTHON)' };
const chay = (...xe) => new Promise((xong) => { let ra = ''; const p = spawn(py, [path.join(APP, 'test', 'kiem_len_xe.py'), ...xe], { env: { ...process.env, PYTHONUTF8: '1' } }); p.stdout.on('data', (d) => { ra += d; }); p.stderr.on('data', (d) => { ra += d; }); p.on('close', (ma) => xong({ ma, ra })); });
const NHOM = [['dom_dom', 'lam_lam', 'bac_buyt'], ['cuu_hoa', 'ben_ut', 'gio']];

test('hướng dẫn nói tới lệnh lên xe', () => { const s = readFileSync(path.join(APP, 'DIEN_VIEN.md'), 'utf8'); for (const k of ['len_xe(', 'xuong_xe(', "'ben'"]) assert.ok(s.includes(k), k); });
test('ngồi trên chắn bùn sau của mọi xe thú, bám xe khi chạy và nhảy, xuống xe êm', { ...bo, timeout: 600e3 }, async () => {
  const { ma, ra } = await chay('--thu'); assert.equal(ma, 0, ra.slice(-2500)); const d = JSON.parse(ra.trim().split('\n').at(-1));
  for (const k of ['ho', 'soi', 'te', 'sau']) { assert.ok(d[`lech_ghe_${k}`] < .01, `${k}: lệch ghế`); assert.ok((d[`lun_${k}`] ?? 0) < .06, `${k}: người lún vào mình thú ${d[`lun_${k}`]} m`); assert.ok(d[`nhanh_nhat_${k}`] < 16, `${k}: nhảy cóc`); assert.ok(d[`cao_cuoi_${k}`] < .02, `${k}: xuống xe còn lơ lửng`); }
});
for (const nhom of [...NHOM, []]) {
  test(nhom.length ? `lái được ${nhom.join(', ')}` : 'báo lỗi dễ hiểu khi hết chỗ, sai chỗ, bốn chân, xe thú', { ...bo, timeout: 600e3 }, async () => {
    const { ma, ra } = await chay(...(nhom.length ? nhom : ['--loi'])); assert.equal(ma, 0, ra.slice(-2500)); const d = JSON.parse(ra.trim().split('\n').at(-1));
    for (const k of nhom) {
      if (`tay_xa_${k}` in d) assert.ok(d[`tay_xa_${k}`] < .06, `${k}: tay cách vành lái ${d[`tay_xa_${k}`]} m`);
      assert.ok(d[`lech_ghe_${k}`] < .01, `${k}: lệch ghế`); assert.ok((d[`qua_tran_${k}`] ?? 0) < .05, `${k}: thủng trần ${d[`qua_tran_${k}`]} m`);
      assert.ok(d[`nhanh_nhat_${k}`] < 16, `${k}: nhảy cóc`); assert.ok(d[`cao_cuoi_${k}`] < .02 && d[`xa_dich_${k}`] < .15, `${k}: xuống xe xong đứng sai chỗ`);
    }
    if (!nhom.length) { assert.match(d.loi.het_cho, /đang có người/); assert.match(d.loi.cho_la, /các chỗ/); assert.match(d.loi.bon_chan, /hai tay hai chân/); assert.match(d.loi.xe_thu, /không có chỗ 'lai'/); assert.match(d.loi.dang_ngoi, /xuong_xe/); assert.match(d.loi.chua_ngoi, /không ngồi/); }
  });
}
