// Lúc app đang mở mà kho phim rất lớn hoặc ổ đĩa rất chậm: app vẫn trả lời, lần mở thứ hai chờ đúng, cửa sổ hiện ngay.
import test, { after } from 'node:test';
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import http from 'node:http';
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const T = path.dirname(fileURLToPath(import.meta.url)), APP = path.dirname(T), GOC = mkdtempSync(path.join(tmpdir(), 'ntv đang mở ')), WIN = process.platform === 'win32';
Object.assign(process.env, { NTV_DU_AN: path.join(GOC, 'goc', 'du_an'), NTV_MOI_TRUONG: path.join(GOC, 'goc', 'mt') });
const { HangDoi } = await import('../viec.mjs'), N = await import('../nap_dan.mjs');
const ngu = (ms) => new Promise((r) => { setTimeout(r, ms); });
const cho = async (f, noi, giay = 20) => { for (const het = Date.now() + giay * 1000; Date.now() < het; await ngu(25)) { const x = await f(); if (x) return x; } throw new Error(`Chờ quá lâu: ${noi}`); };
const con = [];
after(async () => { for (const c of con) if (c.exitCode === null) c.kill('SIGKILL'); await ngu(200); try { rmSync(GOC, { recursive: true, force: true, maxRetries: 10, retryDelay: 200 }); } catch { /* Windows còn giữ tệp tạm */ } });

/** Ổ đĩa chậm giả: mỗi lần đọc viec.json kiểu chặn mất NTV_THU_CHAM ms. */
const CHAM = path.join(GOC, 'cham.mjs');
writeFileSync(CHAM, `import fs from 'node:fs'; import { syncBuiltinESMExports } from 'node:module';
const goc = fs.readFileSync, ms = Number(process.env.NTV_THU_CHAM);
fs.readFileSync = (f, ...t) => { if (String(f).endsWith('viec.json')) Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, ms); return goc(f, ...t); }; syncBuiltinESMExports();\n`);
const ID = (n) => `20260101${String(n).padStart(6, '0')}abcdef`;
function kho(ten, so) { for (let i = 0; i < so; i++) { const d = path.join(GOC, ten, 'du_an', ID(i)); mkdirSync(d, { recursive: true }); writeFileSync(path.join(d, 'viec.json'), JSON.stringify({ id: ID(i), tieu_de: `Phim ${i}`, trang_thai: i % 3 ? 'xong' : 'render', nhom: ID(i), ban: 1, chat_luong: 'nhap', dai: 4, tao_luc: i + 1 })); } }
function mo(ten, cong, them = {}) {
  const t = (x) => path.join(GOC, ten, x), env = { ...process.env, NTV_KHONG_MO: '1', NTV_CONG: String(cong), NTV_DU_AN: t('du_an'), NTV_TU_TAO: t('tu_tao'), NTV_KHO_AM: t('kho_am'), NTV_KHO_TN: t('kho_tn'), NTV_COVER: t('cover'), NTV_MOI_TRUONG: t('mt'), NTV_CLAUDE: path.join(T, 'claude_gia.mjs'), NTV_TRINH_DUYET: path.join(GOC, 'khong_co'), NTV_THU_CHAM: '0', ...them };
  for (const [k, x] of Object.entries(env)) if (x === null) delete env[k];
  const c = spawn(process.execPath, ['--import', pathToFileURL(CHAM).href, path.join(APP, 'server.mjs')], { env, stdio: ['ignore', 'pipe', 'pipe'] }); con.push(c); c.nk = '';
  for (const s of [c.stdout, c.stderr]) s.on('data', (b) => { c.nk += b; }); c.het = new Promise((r) => { c.on('exit', (m, s) => { c.ma = m ?? s; r(); }); }); return c;
}
const dangChay = (c) => /đang chạy tại http:\/\/127\.0\.0\.1:(\d+)/.exec(c.nk)?.[1];
/** Hỏi bằng kết nối riêng, để đặt được Host. */
const hoi = (cong, duong, headers = {}) => new Promise((r) => { const q = http.get({ host: '127.0.0.1', port: cong, path: duong, headers, agent: false }, (s) => { let b = ''; s.on('data', (x) => { b += x; }).on('end', () => { let j = null; try { j = JSON.parse(b); } catch { /* không phải JSON */ } r({ ma: s.statusCode, h: s.headers, b, j }); }).on('error', () => r(null)); }); q.on('error', () => r(null)); });
const CONG = 42000 + (process.pid % 9000);

/* ── Trả lời được trong lúc đọc kho; bấm mở hai lần ── */
test('đọc dần ra đúng như đọc một mạch, và có nhường giữa chừng', async () => {
  kho('dan', 40); const thuMuc = path.join(GOC, 'dan', 'du_an'), tien = []; let nhip = 0, xong = false; const dem = () => { nhip++; if (!xong) setImmediate(dem); }; setImmediate(dem);
  const mot = new HangDoi({ thuMuc }), dan = new HangDoi({ thuMuc, nap: false }); assert.equal(dan.ds.size, 0);
  const nhuong = N.taoNhuong(); await dan.napDan(async () => { const h = performance.now() + 4; while (performance.now() < h); await nhuong(); }, (a, b) => tien.push([a, b])); xong = true;
  assert.deepEqual([...dan.ds], [...mot.ds]); assert.equal(dan.ds.get(ID(0)).trang_thai, 'gian_doan'); assert.deepEqual([tien[0], tien.at(-1)], [[1, 40], [40, 40]]); assert.ok(nhip >= 5, `chỉ nhường ${nhip} lần`);
  await N.lamNong([path.join(GOC, 'không có'), thuMuc]); const so = []; await N.chayDan((function* () { for (let i = 0; i < 3; i++) { so.push(i); yield; } })()); assert.deepEqual(so, [0, 1, 2]);
});

test('kho rất lớn: app đang đọc vẫn trả lời, lần mở thứ hai chờ rồi nhường, không báo lỗi', async () => {
  kho('lon', 150); const cong = CONG, a = mo('lon', cong, { NTV_THU_CHAM: '60' });   // đọc hết mất khoảng 9 giây
  const m = await cho(async () => { const r = await hoi(cong, '/api/mo-app'); return r?.j?.dang_nap?.tong && r; }, 'trả lời giữa lúc đọc'); assert.equal(m.j.dang_mo, true); assert.equal(m.j.dang_nap.tong, 150); assert.ok(m.j.dang_nap.xong < 150); assert.ok(!dangChay(a));
  assert.match(m.h['content-security-policy'], /default-src 'none'; script-src 'self'/); assert.equal(m.h['x-frame-options'], 'DENY');
  const b = mo('lon', cong, { NTV_CHO_APP: '2' }), viec = hoi(cong, '/api/trang-thai');   // chịu được tối đa hai câu không trả lời
  for (const [d, h] of [['/api/song', { host: 'xau.example' }], ['/api/mo-app', { host: `xau.example:${cong}` }], ['/api/song', { origin: 'http://xau.example' }], ['/api/trang-thai', { 'sec-fetch-site': 'cross-site' }], ['/', { host: 'xau.example' }]]) assert.equal((await hoi(cong, d, h)).ma, 403, d);
  await b.het; assert.equal(b.ma, 0, b.nk); assert.match(b.nk, /đang đọc kho phim/); assert.match(b.nk, /đang mở sẵn tại/); assert.ok(!dangChay(b));
  assert.equal(dangChay(a), String(cong), 'nhường sau khi app đầu đã mở xong'); assert.equal((await viec).j.viec.length, 150, 'yêu cầu khác được giữ lại rồi trả lời đủ'); assert.equal((await hoi(cong, '/api/mo-app')).j.dang_nap, undefined);
  a.kill(); await a.het;
});

test('app đầu chết giữa lúc đọc kho: lần mở thứ hai tự mở app', async () => {
  kho('chet', 120); const cong = CONG + 30, a = mo('chet', cong, { NTV_THU_CHAM: '60' }); await cho(async () => (await hoi(cong, '/api/mo-app'))?.j?.dang_nap?.tong, 'app đầu đang đọc');
  const b = mo('chet', cong); await cho(() => /đang đọc kho phim/.test(b.nk), 'lần hai đang chờ'); a.kill('SIGKILL'); await a.het;
  await cho(() => dangChay(b) || b.ma !== undefined, 'lần hai thành app'); assert.ok(dangChay(b), b.nk); b.kill(); await b.het;
});

test('app đầu đứng hẳn giữa lúc đọc kho: lần mở thứ hai báo rõ rồi thôi', { skip: WIN && 'Windows không có SIGSTOP' }, async () => {
  kho('dung', 120); const cong = CONG + 60, a = mo('dung', cong, { NTV_THU_CHAM: '60' }); await cho(async () => (await hoi(cong, '/api/mo-app'))?.j?.dang_nap?.tong, 'app đầu đang đọc'); assert.equal(JSON.parse(readFileSync(path.join(GOC, 'dung', 'mt', 'dang_mo.json'))).nap, true);
  const b = mo('dung', cong, { NTV_CHO_APP: '2' }); await cho(() => /đang đọc kho phim/.test(b.nk), 'lần hai đang chờ'); a.kill('SIGSTOP');
  try { await b.het; assert.equal(b.ma, 1, b.nk); assert.match(b.nk, /không trả lời/); assert.ok(!dangChay(b)); } finally { a.kill('SIGCONT'); } a.kill(); await a.het;
});
