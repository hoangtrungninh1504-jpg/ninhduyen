// Diễn viên lên xe, ngồi lái, ngồi sau, xuống xe: tay bám vành lái, đi cùng thân xe, không thủng trần; mọi xe biết nói.
import test from 'node:test';
import assert from 'node:assert/strict';
import { spawn, spawnSync } from 'node:child_process';
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { XE, docYeuCau } from '../kho.mjs';
import { APP, pythonMoiTruong, timFfmpeg } from '../moi_truong.mjs';
import { timTrinhDuyet } from '../ve_nhanh.mjs';

const py = process.env.NTV_PYTHON || process.env.NTV_PYTHON_BPY || pythonMoiTruong(), co = spawnSync(py, ['-c', 'import bpy, skimage']).status === 0, bo = { skip: !co && 'máy này chưa có bpy (đặt NTV_PYTHON)' };
const chay = (...xe) => new Promise((xong) => { let ra = ''; const p = spawn(py, [path.join(APP, 'test', 'kiem_len_xe.py'), ...xe], { env: { ...process.env, PYTHONUTF8: '1' } }); p.stdout.on('data', (d) => { ra += d; }); p.stderr.on('data', (d) => { ra += d; }); p.on('close', (ma) => xong({ ma, ra })); });
const NHOM = [['dom_dom', 'lam_lam', 'bac_buyt'], ['cuu_hoa', 'ben_ut', 'gio'], ['xe_may', 'xe_dap', 'canh_sat', 'cuu_thuong'], ['may_xuc', 'tau_hoa', 'may_bay', 'thuyen'], ['quai_thu', 'quai_buyt', 'quai_ham_doc', 'quai_cop', 'quai_bac_do']];

const MOI = ['xe_may', 'xe_dap', 'canh_sat', 'cuu_thuong', 'may_xuc', 'tau_hoa', 'may_bay', 'thuyen', 'quai_thu', 'quai_buyt', 'quai_ham_doc', 'quai_cop', 'quai_bac_do'];
test('xe mới có tên, ảnh, giọng, chọn được trong xưởng, có trong hướng dẫn', () => {
  const doc = (f) => readFileSync(path.join(APP, f), 'utf8'), kieu = JSON.parse(doc('../nguon/tuy_chon_nv.json')).loai.xe.truong.find((t) => t.ma === 'kieu').chon.map((c) => c.ma);
  for (const m of MOI) { assert.ok(XE[m]?.ten && XE[m].tinh, m); assert.ok(kieu.includes(m), m); assert.ok(readFileSync(path.join(APP, '../anh', `${m}.png`)).length > 2e4, m); assert.ok(doc('HUONG_DAN_CLAUDE.md').includes(`\`${m}\` ${XE[m].ten}`), m); assert.match(doc('../nguon/giong_noi.py'), new RegExp(`'${m}': dict\\(ten='${XE[m].ten}'`)); }
  assert.deepEqual(docYeuCau({ prompt: 'x', boi_canh: 'pho', chat_luong: 'nhap', dai: 12, nhan_vat: [{ ten: 'tau_hoa' }], loi_thoai: [] }).yc.nhan_vat.map((n) => n.ten), ['tau_hoa']);
});
test('xe mới dựng đúng cỡ, bánh chạm đất, đủ mặt, nút riêng chạy, đổi màu đội mũ trong xưởng được', { ...bo, timeout: 600e3 }, () => {
  const r = spawnSync(py, [path.join(APP, 'test', 'kiem_xe_moi.py'), ...MOI], { encoding: 'utf8', env: { ...process.env, PYTHONUTF8: '1', NTV_KHO_DEM: 'tat' } }); assert.equal(r.status, 0, (r.stdout + r.stderr).slice(-2500));
});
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
      assert.ok(d[`chan_coc_${k}`] < .12, `${k}: lúc sắp nhảy lên, bàn chân nhảy cóc ${d[`chan_coc_${k}`]} m trong một khung`);
      assert.ok(d[`may_rung_${k}`] < .006, `${k}: đỗ nổ máy mà thân xe giật từng khung ${d[`may_rung_${k}`]} m`);
      assert.ok(d[`nhun_${k}`] > .08, `${k}: chạm đất khựng cứng, không nhún gối (${d[`nhun_${k}`]} phần cỡ người)`);
      if (['may_bay', 'thuyen', 'tau_hoa'].includes(k)) assert.ok(d[`xuyen_vo_${k}`] < (k === 'tau_hoa' ? .06 : .08), `${k}: lên xuống xe người chui xuyên vỏ ${d[`xuyen_vo_${k}`]}`);
    }
    if (!nhom.length) { assert.match(d.loi.het_cho, /đang có người/); assert.match(d.loi.cho_la, /các chỗ/); assert.match(d.loi.bon_chan, /hai tay hai chân/); assert.match(d.loi.xe_thu, /không có chỗ 'lai'/); assert.match(d.loi.dang_ngoi, /xuong_xe/); assert.match(d.loi.chua_ngoi, /không ngồi/); }
  });
}
test('lên, xuống toa sau tàu hỏa không xuyên vách toa', { ...bo, timeout: 300e3 }, () => {
  const r = spawnSync(py, [path.join(APP, 'test', 'kiem_xuyen_toa.py')], { encoding: 'utf8', env: { ...process.env, PYTHONUTF8: '1' } }); assert.equal(r.status, 0, (r.stdout + r.stderr).slice(-1500));
});
test('nhắc "đâm vào nhau": không nhắc nhầm lúc lên, xuống, đứng cạnh xe; đâm thật thì vẫn nhắc', { ...bo, timeout: 300e3 }, () => {
  const r = spawnSync(py, [path.join(APP, 'test', 'kiem_dam_xe.py')], { encoding: 'utf8', env: { ...process.env, PYTHONUTF8: '1' } }); assert.equal(r.status, 0, (r.stdout + r.stderr).slice(-1500));
  const { can_nguoi, dung_trong, len_xe_khac, ...nham } = JSON.parse(r.stdout.trim().split('\n').at(-1));
  assert.ok(can_nguoi && dung_trong && len_xe_khac, 'đâm thật mà không nhắc'); assert.ok(Object.keys(nham).length >= 15); assert.deepEqual(Object.entries(nham).filter(([, n]) => n), [], 'nhắc nhầm');
});
test('nhiều người lên, xuống một cửa không đứng chồng nhau; đứng sai bên cửa thì nhắc rõ', { ...bo, timeout: 600e3 }, () => {
  const r = spawnSync(py, [path.join(APP, 'test', 'kiem_cua_xe.py')], { encoding: 'utf8', env: { ...process.env, PYTHONUTF8: '1' } }); assert.equal(r.status, 0, (r.stdout + r.stderr).slice(-2500));
});

const trinhDuyet = co ? timTrinhDuyet() : null, duXem = co && trinhDuyet && timFfmpeg();
test('xe đang chạy: câu nhắc sai bên cửa hiện ra thật ở xem_thu.mjs; đúng bên, hay xe đỗ thì tự vòng, không nhắc; phim nhiều đoạn ghi đúng đoạn', { skip: !duXem && 'thiếu bpy, trình duyệt hoặc ffmpeg', timeout: 900e3 }, async () => {
  const goc = mkdtempSync(path.join(tmpdir(), 'ntv_nhac_')), env = { ...process.env, PYTHONUTF8: '1', NTV_DU_AN: goc, NTV_PYTHON: py, NTV_TRINH_DUYET: trinhDuyet };
  const xem = (id, dai, than) => new Promise((xong) => {
    const d = path.join(goc, id); mkdirSync(d, { recursive: true }); writeFileSync(path.join(d, 'viec.json'), JSON.stringify({ dai, ti_le: 'ngang' })); writeFileSync(path.join(d, 'canh.py'), `from phim import Phim, Doan\n${than}\n`);
    let ra = ''; const p = spawn(process.execPath, [path.join(APP, 'xem_thu.mjs'), id, '1'], { env }); p.stdout.on('data', (x) => { ra += x; }); p.stderr.on('data', (x) => { ra += x; }); p.on('close', (ma) => xong({ ma, ra, loi: ra.split('\n').filter((l) => /^CẢNH BÁO:.*đi xuyên qua thân/.test(l)) })); });
  const len = (xe, ngang, toc = 3) => `xe = p.them('${xe}', s=100, lan=0, toc_do=${toc}); a = p.dien_vien('anh_tuan', s=100, ngang=${ngang}); a.len_xe(.3, xe, 'lai'); p.quay('ngang_mat', xe, tu=0)`;
  const mot = (xe, ngang, toc) => `def tao():\n    p = Phim('phong', giay=6)\n    ${len(xe, ngang, toc)}\n    return p`;
  try {
    const [may, dung, vong, hai] = await Promise.all([xem('nhacmot01', 6, mot('xe_may', -1.5)), xem('nhachai02', 6, mot('xe_may', 1.5, 0)), xem('nhacvong4', 6, mot('xe_may', -1.5, 0)),
      xem('nhacba003', 8, `def a(p): x = p.them('gio', s=50, toc_do=0); p.quay('ngang_mat', x, tu=0)\ndef b(p): ${len('gio', -3)}\ndef tao(): return [Doan('pho', 2, a), Doan('phong', 6, b)]`)]);
    for (const r of [may, dung, vong, hai]) assert.equal(r.ma, 0, r.ra.slice(-2000));
    assert.equal(may.loi.length, 1, may.ra); assert.match(may.loi[0], /cửa chỗ đó ở bên trái/); assert.equal(dung.loi.length, 0, dung.ra); assert.equal(vong.loi.length, 0, vong.ra); assert.equal(hai.loi.length, 1, hai.ra); assert.match(hai.loi[0], /Đoạn 2: /);
  } finally { rmSync(goc, { recursive: true, force: true }); }
});
for (const nhom of [['canh_sat'], ['cuu_thuong', 'may_xuc', 'lam_lam'], ['bac_buyt', 'ben_ut'], ['cuu_hoa']])
  test(`cửa ${nhom.join(', ')}: mở trước khi người tới, xe chạy thì đóng kín, không quét qua người; không ai lên thì cửa không tách rời`, { ...bo, timeout: 300e3 }, () => {
    const r = spawnSync(py, [path.join(APP, 'test', 'kiem_cua_mo.py'), ...nhom], { encoding: 'utf8', env: { ...process.env, PYTHONUTF8: '1' } }); assert.equal(r.status, 0, (r.stdout + r.stderr).slice(-2500));
  });
test('cửa xe ở khúc cua gắt và đoạn dốc: vẫn mở đóng đúng, không chạm người', { ...bo, timeout: 600e3 }, async () => {
  const mot = (noi, xe) => new Promise((xong) => { let ra = ''; const p = spawn(py, [path.join(APP, 'test', 'kiem_cua_mo.py'), noi, xe], { env: { ...process.env, PYTHONUTF8: '1' } }); for (const s of [p.stdout, p.stderr]) s.on('data', (d) => { ra += d; }); p.on('close', (ma) => xong([ma, `${noi} ${xe}: ${ra.slice(-1200)}`])); });
  for (const xe of ['canh_sat', 'bac_buyt', 'ben_ut']) for (const [ma, ra] of await Promise.all([mot('--cong', xe), mot('--doc', xe)])) assert.equal(ma, 0, ra);
});
