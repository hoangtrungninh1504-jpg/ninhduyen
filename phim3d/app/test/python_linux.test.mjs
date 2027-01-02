// Gói nhẹ trên Linux chưa có Python 3.13, chưa có Node: app tự lấy bản dùng riêng, không cần quyền quản trị. Không cần mạng: máy chủ giả.
import test from 'node:test';
import assert from 'node:assert/strict';
import http from 'node:http';
import { execFile, execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { chmodSync, cpSync, existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, symlinkSync, utimesSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';

const LINUX = process.platform === 'linux', T = mkdtempSync(path.join(tmpdir(), 'ntv_pl_')); process.env.NTV_MOI_TRUONG = path.join(T, 'mt');
const { PY_LINUX, PY_WIN, taiPython, APP, THUONG_MAT } = await import('../moi_truong.mjs'); test.after(() => rmSync(T, { recursive: true, force: true }));
/** Gói giả: python3.13 là một tệp lệnh nhỏ. */
function goi(ten, lenh) {
  const d = path.join(T, ten), b = path.join(d, 'python', 'bin'); mkdirSync(b, { recursive: true }); writeFileSync(path.join(b, 'python3.13'), `#!/bin/sh\n${lenh}\n`); chmodSync(path.join(b, 'python3.13'), 0o755);
  execFileSync('tar', ['-czf', path.join(d, 'x.tgz'), '-C', d, 'python']); const than = readFileSync(path.join(d, 'x.tgz')); return { than, co: than.length, ma: createHash('sha256').update(than).digest('hex') };
}
async function may(xuLy, viec) { const s = http.createServer(xuLy); await new Promise((r) => s.listen(0, '127.0.0.1', r)); try { return await viec(`http://127.0.0.1:${s.address().port}`); } finally { s.closeAllConnections(); s.close(); } }
const sot = (d) => readdirSync(d).filter((t) => /tam_/.test(t));

test('nguồn Python ghim đúng bản, đúng nơi phát hành, có mã SHA-256', () => {
  assert.match(PY_LINUX.url, /^https:\/\/github\.com\/astral-sh\/python-build-standalone\/releases\/download\/\d{8}\/cpython-3\.13\.\d+%2B\d{8}-x86_64-unknown-linux-gnu-/); assert.match(PY_LINUX.ma, /^[0-9a-f]{64}$/); assert.ok(PY_LINUX.url.includes(PY_LINUX.ban)); assert.ok(THUONG_MAT['Tải Python 3.13']);
  assert.match(PY_WIN.url, /^https:\/\/github\.com\/astral-sh\/python-build-standalone\/releases\/download\/\d{8}\/cpython-3\.13\.\d+%2B\d{8}-x86_64-pc-windows-msvc-/); assert.match(PY_WIN.ma, /^[0-9a-f]{64}$/); assert.ok(PY_WIN.url.includes(PY_WIN.ban)); assert.notEqual(PY_WIN.ma, PY_LINUX.ma);
});

// Máy người dùng từng kẹt: winget nói "đã có, không có bản mới" mà không đâu có python 3.13 chạy được. App phải tự tải bản riêng.
test('Windows: tải thật bản Python riêng, tạo được môi trường có pip', { skip: process.platform !== 'win32' && 'chỉ cho Windows', timeout: 600e3 }, async () => {
  const dich = path.join(T, 'nơi có dấu cách', 'python313'), py = await taiPython({ dich }); assert.equal(py, path.join(dich, 'python.exe')); assert.match(execFileSync(py, ['-c', 'import sys,ssl,sqlite3,ctypes;print(sys.version)']).toString(), /^3\.13\./);
  const mt = path.join(T, 'mt_win'); execFileSync(py, ['-m', 'venv', mt]); assert.match(execFileSync(path.join(mt, 'Scripts', 'python.exe'), ['-m', 'pip', '--version']).toString(), /^pip /); assert.deepEqual(sot(path.dirname(dich)), []);
});

test('tải Python: đúng thì dùng được; sai mã, hỏng, đứng mạng, bấm dừng thì báo rõ, không để lại rác, bản cũ còn nguyên', { skip: !LINUX && 'chỉ cho Linux' }, async () => {
  const tot = goi('tot', 'echo "PY 3 13 18"'), hong = goi('hong', 'echo "thieu thu vien" >&2; exit 127'), cha = path.join(T, 'noi co dau cach'), dich = path.join(cha, 'python313'); let lan = 0, kieu = 'tot'; const g = { tot, hong };
  mkdirSync(path.join(cha, 'py_tam_cucucu'), { recursive: true }); utimesSync(path.join(cha, 'py_tam_cucucu'), 1, 1);
  await may((q, r) => { lan++; if (kieu === 'loi') { r.writeHead(503); return r.end(); } if (kieu === 'loi_mot_lan' && lan === 1) return r.destroy(); if (kieu === 'dung') { r.write('x'); return; } r.end((g[kieu] ?? tot).than); }, async (url) => {
    const bao = [], chay = (them = {}, k = {}) => { lan = 0; return taiPython({ nguon: { url, ma: tot.ma, co: tot.co, ...them }, dich, choMs: 400, bao: (b) => bao.push(b), ...k }); };
    kieu = 'loi_mot_lan'; const py = await chay(); assert.equal(py, path.join(dich, 'bin', 'python3.13')); assert.equal(execFileSync(py).toString(), 'PY 3 13 18\n'); assert.equal(lan, 2, 'đứt mạng một lần thì tự tải lại'); assert.ok(bao.some((b) => b.phan === 1)); assert.deepEqual(sot(cha), [], 'dọn cả rác của lần trước');
    kieu = 'tot'; await assert.rejects(chay({ ma: '0'.repeat(64) }), /không đúng mã kiểm tra/);
    kieu = 'loi'; await assert.rejects(chay(), /Kiểm tra mạng.*503/s); assert.equal(lan, 3);
    kieu = 'dung'; await assert.rejects(chay(), /mạng đứng quá lâu/);
    kieu = 'hong'; await assert.rejects(chay({ ma: hong.ma, co: hong.co }), /không chạy được trên máy này.*thieu thu vien/s);
    kieu = 'dung'; let huy; const p = chay({}, { choMs: 20000, giuViec: (t) => { huy = t.huy; } }); setTimeout(() => huy(), 150); const t0 = Date.now(); await assert.rejects(p, /Đã dừng cài đặt/); assert.ok(Date.now() - t0 < 5000);
    assert.equal(execFileSync(py).toString(), 'PY 3 13 18\n', 'bản đang dùng không bị đụng'); assert.deepEqual(sot(cha), []);
  });
});

test('chay.sh: có Node đủ mới thì không tải gì; chưa có thì hoặc quá cũ thì tải, sai mã thì không chạy và không để lại rác', { skip: !LINUX && 'chỉ cho Linux' }, async () => {
  const g = path.join(T, 'app có dấu'), bin = path.join(T, 'bin'), mt = path.join(g, '.moi_truong'); mkdirSync(path.join(g, 'app'), { recursive: true }); mkdirSync(bin); cpSync(path.join(APP, 'chay.sh'), path.join(g, 'app', 'chay.sh')); writeFileSync(path.join(g, 'app', 'server.mjs'), 'console.log("MO APP")');
  writeFileSync(path.join(bin, 'node'), '#!/bin/sh\nexit 1\n'); chmodSync(path.join(bin, 'node'), 0o755); const cu = `${bin}:${process.env.PATH}`; // như Ubuntu 22.04: node có sẵn nhưng quá cũ
  const chay = (env) => new Promise((x) => execFile('sh', [path.join(g, 'app', 'chay.sh')], { env: { ...process.env, NTV_MOI_TRUONG: mt, ...env }, encoding: 'utf8' }, (e, ra) => x({ ma: e?.code ?? 0, ra })));
  let lan = 0; await may((q, r) => { lan++; r.end('khong phai node'); }, async (url) => {
    const co = await chay({ PATH: `${path.dirname(process.execPath)}:${process.env.PATH}`, NTV_NODE_NGUON: url }); assert.match(co.ra, /MO APP/); assert.equal(lan, 0);
    const sai = await chay({ PATH: cu, NTV_NODE_NGUON: url, NO_PROXY: '127.0.0.1', no_proxy: '127.0.0.1' }); assert.equal(sai.ma, 1); assert.equal(lan, 1); assert.match(sai.ra, /không đúng mã kiểm tra/); assert.ok(!existsSync(path.join(mt, 'node'))); assert.deepEqual(sot(mt), []);
  });
  mkdirSync(path.join(mt, 'node', 'bin'), { recursive: true }); symlinkSync(process.execPath, path.join(mt, 'node', 'bin', 'node')); const nho = await chay({ PATH: cu, NTV_NODE_NGUON: 'http://127.0.0.1:1' }); assert.match(nho.ra, /MO APP/, 'lần sau dùng lại bản đã tải');
});
