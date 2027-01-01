// Tên kiểu quay phải khớp giữa bộ máy quay, lời nhắc, tài liệu và các mẫu; bảng phân cảnh trong mẫu phải đúng giây.
import test from 'node:test';
import { spawnSync } from 'node:child_process';
import assert from 'node:assert/strict';
import { mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { APP, PHIM3D, pythonMoiTruong } from '../moi_truong.mjs';
import { KIEU_QUAY, loiNhac } from '../kho.mjs';
import { khoaCanh } from '../canh_nhanh.mjs';

const may = readFileSync(path.join(PHIM3D, 'nguon', 'may_quay.py'), 'utf8'), doc = (f) => readFileSync(path.join(APP, f), 'utf8');
const quanh = [...may.slice(may.indexOf('QUANH = {'), may.indexOf('RIENG = (')).matchAll(/^ {4}'(\w+)':/gm)].map((m) => m[1]);
const KIEU = new Set([...quanh, ...[.../^RIENG = \((.*)\)/m.exec(may)[1].matchAll(/'(\w+)'/g)].map((m) => m[1])]);
const mau = readdirSync(path.join(APP, 'mau')).filter((f) => f.endsWith('.py'));

test('kiểu quay trong app trùng phong cách của bộ máy quay', () => {
  const pc = /PHONG_CACH = \{[^\n]*\n(.*)\}/.exec(may)[1];
  assert.deepEqual([...pc.matchAll(/'(\w+)':/g)].map((m) => m[1]).sort(), Object.keys(KIEU_QUAY).sort());
  for (const k of Object.values(KIEU_QUAY)) for (const t of (/Hợp nhất: (.*)/.exec(k.nhac)?.[1] ?? '').split(', ').filter(Boolean)) assert.ok(KIEU.has(t), t);
  const n = loiNhac({ id: 'a'.repeat(8), dai: 12, nhan_vat: [], loi_thoai: [], boi_canh: 'pho', prompt: 'x', ti_le: 'ngang', kieu_quay: 'kich_tinh' });
  assert.match(n, /p\.dao_dien\('kich_tinh'/); assert.match(n, /DAO_DIEN\.md/);
});

test('mọi p.quay trong tài liệu và mẫu dùng kiểu có thật', () => {
  assert.ok(KIEU.size >= 24);
  for (const f of ['HUONG_DAN_CLAUDE.md', 'TRA_CUU.md', ...mau.map((m) => `mau/${m}`)]) for (const [, k] of doc(f).matchAll(/p\.quay\('(\w+)'/g)) assert.ok(KIEU.has(k), `${f}: ${k}`);
});

test('mẫu có bảng phân cảnh khớp giây cắt máy', () => {
  for (const m of mau) {
    // Phim nhiều đoạn: tu trong mỗi hàm tính theo giờ của đoạn, bảng phân cảnh tính theo giờ cả phim.
    const s = doc(`mau/${m}`), doan = [...s.matchAll(/Doan\('\w+', ([\d.]+), (\w+)/g)].map((x) => [+x[1], s.slice(s.indexOf(`def ${x[2]}(p)`)).split(/\n(?=def )/)[0]]), dai = doan.reduce((t, [d]) => t + d, 0);
    let dau = 0; const tu = (doan.length ? doan : [[0, s]]).flatMap(([d, than]) => { const a = dau; dau += d; return [...than.matchAll(/p\.(?:quay|may_theo|may_dung)\(.*?tu=([\d.]+)/g)].map((x) => a + +x[1]); });
    const cu = [...s.matchAll(/^# CÚ \d+ \| ([\d.]+)-([\d.]+) \|/gm)].map((x) => [+x[1], +x[2]]);
    assert.deepEqual(cu.map((c) => c[0]), tu, m); cu.forEach((c, i) => assert.equal(c[1], cu[i + 1]?.[0] ?? (dai || +/giay=([\d.]+)/.exec(s)[1]), m));
  }
});

test('đổi kiểu quay thì dựng lại cảnh', () => {
  const d = mkdtempSync(path.join(tmpdir(), 'ntv_mq_')); mkdirSync(path.join(d, 'x'));
  try {
    const f = path.join(d, 'x', 'canh.py'), k = (q) => { writeFileSync(path.join(d, 'x', 'viec.json'), JSON.stringify({ kieu_quay: q })); return khoaCanh(f, 4); };
    writeFileSync(f, '#'); assert.notEqual(k('dien_anh'), k('kich_tinh')); assert.equal(k('dien_anh'), k('dien_anh'));
  } finally { rmSync(d, { recursive: true, force: true, maxRetries: 20, retryDelay: 250 }); }
});

const py = process.env.NTV_PYTHON_BPY || pythonMoiTruong(), coBpy = spawnSync(py, ['-c', 'import bpy']).status === 0;
test('đường máy đo bằng số: thấy mặt, không đảo hướng, không quất, không cắt mặt', { skip: !coBpy && 'máy này chưa có bộ dựng hình (đặt NTV_PYTHON_BPY)' }, () => {
  const r = spawnSync(py, [path.join(APP, 'test', 'kiem_may_quay.py')], { encoding: 'utf8', timeout: 600e3 }); assert.equal(r.status, 0, r.stdout.split('\n').filter((d) => d.startsWith('HỎNG')).join('\n') || r.stderr.slice(-800));
});
test('tài liệu không đưa sẵn số rung để Claude chép vào cú cận mặt', () => { for (const f of ['HUONG_DAN_CLAUDE.md', 'TRA_CUU.md', 'DIEN_VIEN.md']) assert.doesNotMatch(doc(f), /may_theo\([^)\n]*rung=0?\.\d/, f); });

test('máy đi theo đứng cận mặt người không giật khung', { skip: !coBpy && 'máy này chưa có bộ dựng hình (đặt NTV_PYTHON_BPY)' }, () => {
  const r = spawnSync(py, [path.join(APP, 'test', 'kiem_rung_gan.py')], { encoding: 'utf8', timeout: 300e3 }); assert.equal(r.status, 0, r.stdout.split('\n').filter((d) => d.startsWith('HỎNG')).join('\n') || r.stderr.slice(-800));
});

test('người đang nói bị con khác che mặt: đo đúng phần mặt thấy được và nhắc người viết cảnh', { skip: !coBpy && 'máy này chưa có bộ dựng hình (đặt NTV_PYTHON_BPY)' }, () => {
  const r = spawnSync(py, [path.join(APP, 'test', 'kiem_mat_noi.py')], { encoding: 'utf8', timeout: 300e3 }); assert.equal(r.status, 0, r.stdout.split('\n').filter((d) => d.startsWith('HỎNG')).join('\n') || r.stderr.slice(-800));
});
