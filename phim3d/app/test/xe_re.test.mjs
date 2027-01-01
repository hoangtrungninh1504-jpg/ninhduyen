// Xe chạy ngược, lùi, quay đầu, rẽ, tấp lề, drift, húc vui: lệnh khớp tài liệu, chuyển động đúng ở rừng và phố (khi máy có bpy).
import test from 'node:test';
import assert from 'node:assert/strict';
import { mkdtempSync, readFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { hoi } from '../tien_trinh.mjs';

const T = path.dirname(fileURLToPath(import.meta.url)), PY = process.env.NTV_PYTHON_THAT ?? process.env.NTV_PYTHON, doc = (...f) => readFileSync(path.join(T, '..', '..', ...f), 'utf8');

test('tài liệu cho Claude có đủ lệnh lái xe, chỗ rẽ, đồ rơi; gói tải có đủ tệp', () => {
  const h = doc('app', 'HUONG_DAN_CLAUDE.md'), m = doc('nguon', 'lai_xe.py');
  for (const k of ['lui', 'quay_dau', 're', 'tap_le', 'drift', 'va']) { assert.match(m, new RegExp(`^    def ${k}\\(s, `, 'm')); assert.match(h, new RegExp(`\`(?:nv|a)\\.${k}\\(`), k); }
  assert.match(h, /nguoc=True/); assert.ok(!/\| chạy lùi, quay đầu/.test(h)); assert.ok(!/CHO_RE/.test(h));
  const g = doc('dong_goi.py'); for (const f of ['lai_xe', 'cho_re', 'do_roi']) assert.ok(g.includes(`"nguon/${f}.py"`), f);
});

test('chuyển động đúng ở phố và rừng', { timeout: 600000, skip: !PY || /\.mjs$/.test(PY) ? 'đặt NTV_PYTHON_THAT trỏ tới Python có bpy để chạy bài này' : false }, async () => {
  const kho = process.env.NTV_KHO_DEM ?? mkdtempSync(path.join(tmpdir(), 'ntv xe ')), env = { ...process.env, NTV_KHO_DEM: kho, PYTHONDONTWRITEBYTECODE: '1' };
  try {
    const ds = await Promise.all(['pho', 'rung'].map((b) => hoi(PY, [path.join(T, 'kiem_xe_re.py'), b], { hanGiay: 560, env })));
    for (const r of ds) { assert.equal(r.ma, 0, r.duoi.join('\n')); assert.deepEqual(JSON.parse(r.ra.trim().split('\n').at(-1)).loi, []); }
    const ra = (await hoi(PY, ['-c', "import sys; sys.path.insert(0, sys.argv[1]); import cho_re, do_roi; print(' '.join(f\"{l}:{c['s']:.0f}:{'trai' if c['phia'] > 0 else 'phai'}\" for l in ('pho', 'rung') for c in cho_re.ds(l))); print(' '.join(do_roi.KIEU))", path.join(T, '..', '..', 'nguon')], { env })).ra.trim().split('\n'), h = doc('app', 'HUONG_DAN_CLAUDE.md');
    const bang = Object.fromEntries([...h.matchAll(/^- Chỗ rẽ ở (phố|rừng): trái (.*?); phải (.*?)\./gm)].map((x) => [x[1] === 'phố' ? 'pho' : 'rung', { trai: x[2], phai: x[3] }]));
    const co = {}; for (const x of ra.at(-2).split(' ')) { const [l, s, b] = x.split(':'); ((co[l] ??= { trai: [], phai: [] })[b]).push(+s); } for (const l of ['pho', 'rung']) for (const b of ['trai', 'phai']) assert.deepEqual(bang[l][b].split(', ').map(Number), co[l][b].sort((a, z) => a - z), `${l} ${b}`);
    for (const k of ra.at(-1).split(' ')) assert.match(h, new RegExp(`\`roi\`:.*\\b${k}\\b`), k);
  } finally { if (!process.env.NTV_KHO_DEM) rmSync(kho, { recursive: true, force: true, maxRetries: 10, retryDelay: 250 }); }
});
