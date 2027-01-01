// Người đứng trên vỉa hè, bãi cỏ; cổ áo lúc cúi đầu; lộn người. Cần Python có bpy (NTV_PYTHON), không có thì bỏ qua.
import test from 'node:test';
import assert from 'node:assert/strict';
import { execFile } from 'node:child_process';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const T = path.dirname(fileURLToPath(import.meta.url)), PY = process.env.NTV_PYTHON || 'python3';
const chay = (...a) => new Promise((r) => execFile(PY, a, { maxBuffer: 1 << 26, env: { ...process.env, PYTHONUTF8: '1' } }, (e, ra, loi) => r({ ma: e ? e.code ?? 1 : 0, ra, loi })));
const can = (await chay('-c', 'import bpy, skimage, scipy')).ma === 0 ? {} : { skip: 'máy không có bpy' };

test('đứng vỉa hè, bãi cỏ không lún chân, bước lên ôm cũng không; cúi đầu thì mặt không lún vào vai khi tính bóng tối; lộn xong đứng yên', can, async () => {
  const r = await chay(path.join(T, 'kiem_dat_co.py')); assert.equal(r.ma, 0, r.loi.slice(-1500)); const k = JSON.parse(r.ra.trim().split('\n').at(-1));
  for (const t of ['via_he', 'buoc_len_via_he', 'long_duong', 'bai_co']) assert.ok(Math.abs(k[t]) < .04, `${t}: đất cao hơn chân ${k[t]} m`);
  assert.ok(k.dau_lech_khi_cui < .02, `đầu lệch ${k.dau_lech_khi_cui} m so với cổ`);
  assert.ok(k.nga_sau_khi_lon < 30, `lộn xong còn ngả ${k.nga_sau_khi_lon} độ`);
});
