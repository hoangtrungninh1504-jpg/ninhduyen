// Lên xe khi đứng khác bên cửa: tự đi vòng; người cao lên, xuống xe có mui: không thò đầu, thò giày qua vỏ xe.
import test from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import path from 'node:path';
import { APP, pythonMoiTruong } from '../moi_truong.mjs';

const py = process.env.NTV_PYTHON || process.env.NTV_PYTHON_BPY || pythonMoiTruong(), co = spawnSync(py, ['-c', 'import bpy, skimage']).status === 0, bo = { skip: !co && 'máy này chưa có bpy (đặt NTV_PYTHON)', timeout: 900e3 };
const chay = (tep, ...ds) => { const r = spawnSync(py, [path.join(APP, 'test', tep), ...ds], { encoding: 'utf8', maxBuffer: 1 << 26, env: { ...process.env, PYTHONUTF8: '1' } }); assert.equal(r.status, 0, (r.stdout + r.stderr).slice(-2500)); };
for (const nhom of [['dom_dom', 'lam_lam', 'bac_buyt', 'cuu_hoa', 'ben_ut'], ['gio', 'xe_may', 'xe_dap', 'canh_sat', 'cuu_thuong'], ['may_xuc', 'tau_hoa', 'may_bay', 'thuyen']]) test(`đứng bốn phía ${nhom.join(', ')}: tự đi vòng tới cửa, không xuyên xe`, bo, () => chay('kiem_vong_xe.py', ...nhom));
test('nhiều người cùng đi vòng không chồng nhau; bước cuối tới cửa không khuỵu', bo, () => chay('kiem_vong_xe.py', '--nhom'));
for (const nhom of [['lam_lam', 'bac_buyt', 'cuu_hoa', 'ben_ut'], ['canh_sat', 'cuu_thuong', 'may_xuc', 'tau_hoa', 'may_bay', 'thuyen']]) test(`người lớn lên, ngồi, xuống ${nhom.join(', ')}: giữ nguyên cỡ, đầu nằm trong xe, không lọt thì app nhắc`, bo, () => chay('kiem_giu_co.py', ...nhom));
test('người cao lên, xuống xe có mui không thò đầu, thò giày qua vỏ', bo, () => chay('kiem_lot_vo.py'));
