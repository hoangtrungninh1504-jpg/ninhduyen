// Lúc app đang mở mà kho phim rất lớn hoặc ổ đĩa rất chậm: app vẫn trả lời, lần mở thứ hai chờ đúng, cửa sổ hiện ngay.
import test, { after } from 'node:test';
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import http from 'node:http';
import { chmodSync, existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, utimesSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { chayTiep, dungHinh } from './ci/tam_ngung.mjs';

const T = path.dirname(fileURLToPath(import.meta.url)), APP = path.dirname(T), GOC = mkdtempSync(path.join(tmpdir(), 'ntv đang mở ')), WIN = process.platform === 'win32';
Object.assign(process.env, { NTV_DU_AN: path.join(GOC, 'goc', 'du_an'), NTV_MOI_TRUONG: path.join(GOC, 'goc', 'mt') });
const { HangDoi } = await import('../viec.mjs'), N = await import('../nap_dan.mjs');
const VO = WIN || process.env.NTV_THU_VO ? ['--import', pathToFileURL(path.join(T, 'ci', 'vo_mjs.mjs')).href] : [];
let pw; try { pw = createRequire(import.meta.url)('playwright'); } catch { /* không có */ }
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
function mo(ten, cong, them = {}, tep = 'server.mjs') {
  const t = (x) => path.join(GOC, ten, x), env = { ...process.env, NTV_KHONG_MO: '1', NTV_CONG: String(cong), NTV_DU_AN: t('du_an'), NTV_TU_TAO: t('tu_tao'), NTV_KHO_AM: t('kho_am'), NTV_KHO_TN: t('kho_tn'), NTV_COVER: t('cover'), NTV_MOI_TRUONG: t('mt'), NTV_CLAUDE: path.join(T, 'claude_gia.mjs'), NTV_TRINH_DUYET: path.join(GOC, 'khong_co'), NTV_THU_CHAM: '0', ...them };
  for (const [k, x] of Object.entries(env)) if (x === null) delete env[k];
  const c = spawn(process.execPath, [...VO, '--import', pathToFileURL(CHAM).href, path.join(APP, tep)], { env, stdio: ['ignore', 'pipe', 'pipe'] }); con.push(c); c.nk = '';
  for (const s of [c.stdout, c.stderr]) s.on('data', (b) => { c.nk += b; }); c.het = new Promise((r) => { c.on('exit', (m, s) => { c.ma = m ?? s; r(); }); }); return c;
}
const dangChay = (c) => /đang chạy tại http:\/\/127\.0\.0\.1:(\d+)/.exec(c.nk)?.[1];
/** Hỏi bằng kết nối riêng, để đặt được Host. */
const hoi = (cong, duong, headers = {}) => new Promise((r) => { const q = http.get({ host: '127.0.0.1', port: cong, path: duong, headers, agent: false }, (s) => { let b = ''; s.on('data', (x) => { b += x; }).on('end', () => { let j = null; try { j = JSON.parse(b); } catch { /* không phải JSON */ } r({ ma: s.statusCode, h: s.headers, b, j }); }).on('error', () => r(null)); }); q.on('error', () => r(null)); });
const CONG = 20000 + (process.pid % 11000); // dưới dải cổng Linux (32768) và Windows (49152) tự cấp cho các kết nối tạm
/** Cổng trống đầu tiên từ `tu`: bài kiểm khác chạy song song có thể đang giữ cổng đó, app sẽ mở ở cổng khác và bài này hỏi nhầm chỗ. */
async function congTrong(tu) {
  for (let c = tu; c < tu + 15; c++) {
    const may = http.createServer(), loi = await new Promise((r) => { may.once('error', r); may.listen(c, '127.0.0.1', () => may.close(() => r(null))); });
    if (!loi) return c; console.log(`CỔNG BẬN: ${c} ${loi.code}`);
  }
  throw new Error(`Không có cổng trống từ ${tu}`);
}

/* ── Trả lời được trong lúc đọc kho; bấm mở hai lần ── */
test('đọc dần ra đúng như đọc một mạch, và có nhường giữa chừng', async () => {
  kho('dan', 40); const thuMuc = path.join(GOC, 'dan', 'du_an'), tien = []; let nhip = 0, xong = false; const dem = () => { nhip++; if (!xong) setImmediate(dem); }; setImmediate(dem);
  const mot = new HangDoi({ thuMuc }), dan = new HangDoi({ thuMuc, nap: false }); assert.equal(dan.ds.size, 0);
  const nhuong = N.taoNhuong(); await dan.napDan(async () => { const h = performance.now() + 4; while (performance.now() < h); await nhuong(); }, (a, b) => tien.push([a, b])); xong = true;
  assert.deepEqual([...dan.ds], [...mot.ds]); assert.equal(dan.ds.get(ID(0)).trang_thai, 'gian_doan'); assert.deepEqual([tien[0], tien.at(-1)], [[1, 40], [40, 40]]); assert.ok(nhip >= 5, `chỉ nhường ${nhip} lần`);
  await N.lamNong([path.join(GOC, 'không có'), thuMuc]);
});

test('kho rất lớn: app đang đọc vẫn trả lời, lần mở thứ hai chờ rồi nhường, không báo lỗi', async () => {
  kho('lon', 150); const cong = await congTrong(CONG), a = mo('lon', cong, { NTV_THU_CHAM: '60' });   // đọc hết mất khoảng 9 giây
  const m = await cho(async () => { const r = await hoi(cong, '/api/mo-app'); return r?.j?.dang_nap?.tong && r; }, 'trả lời giữa lúc đọc'); assert.equal(m.j.dang_mo, true); assert.equal(m.j.dang_nap.tong, 150); assert.ok(m.j.dang_nap.xong < 150); assert.ok(!dangChay(a));
  assert.match(m.h['content-security-policy'], /default-src 'none'; script-src 'self'/); assert.equal(m.h['x-frame-options'], 'DENY');
  const b = mo('lon', cong, { NTV_CHO_APP: '2' }), viec = hoi(cong, '/api/trang-thai');   // chịu được tối đa hai câu không trả lời
  for (const [d, h] of [['/api/song', { host: 'xau.example' }], ['/api/mo-app', { host: `xau.example:${cong}` }], ['/api/song', { origin: 'http://xau.example' }], ['/api/trang-thai', { 'sec-fetch-site': 'cross-site' }], ['/', { host: 'xau.example' }]]) assert.equal((await hoi(cong, d, h)).ma, 403, d);
  await b.het; assert.equal(b.ma, 0, b.nk); assert.match(b.nk, /đang đọc kho phim/); assert.match(b.nk, /đang mở sẵn tại/); assert.ok(!dangChay(b));
  assert.equal(dangChay(a), String(cong), 'nhường sau khi app đầu đã mở xong'); assert.equal((await viec).j.viec.length, 150, 'yêu cầu khác được giữ lại rồi trả lời đủ'); assert.equal((await hoi(cong, '/api/mo-app')).j.dang_nap, undefined);
  a.kill(); await a.het;
});

test('app đầu chết giữa lúc đọc kho: lần mở thứ hai tự mở app', async () => {
  kho('chet', 120); const cong = await congTrong(CONG + 30), a = mo('chet', cong, { NTV_THU_CHAM: '60' }); await cho(async () => (await hoi(cong, '/api/mo-app'))?.j?.dang_nap?.tong, 'app đầu đang đọc');
  const b = mo('chet', cong); await cho(() => /đang đọc kho phim/.test(b.nk), 'lần hai đang chờ'); a.kill('SIGKILL'); await a.het;
  await cho(() => dangChay(b) || b.ma !== undefined, 'lần hai thành app'); assert.ok(dangChay(b), b.nk); b.kill(); await b.het;
});

test('app đầu đứng hẳn giữa lúc đọc kho: lần mở thứ hai báo rõ rồi thôi', async () => {
  kho('dung', 120); const cong = await congTrong(CONG + 60), a = mo('dung', cong, { NTV_THU_CHAM: WIN ? '200' : '60' }); await cho(async () => (await hoi(cong, '/api/mo-app'))?.j?.dang_nap?.tong, 'app đầu đang đọc'); assert.equal(JSON.parse(readFileSync(path.join(GOC, 'dung', 'mt', 'dang_mo.json'))).nap, true);
  const b = mo('dung', cong, { NTV_CHO_APP: '2' }); await cho(() => /đang đọc kho phim/.test(b.nk), 'lần hai đang chờ'); dungHinh(a);
  try { await b.het; assert.equal(b.ma, 1, b.nk); assert.match(b.nk, /không trả lời/); assert.ok(!dangChay(b)); } finally { chayTiep(a); } a.kill(); await a.het;
});

/* ── Trang Đang mở app ── */
/** Trình duyệt giả: ghi lại mỗi lần được mở, rồi cư xử như trang Đang mở app: giữ luồng đếm cửa sổ, hỏi tới khi app mở xong thì nối lại. */
const TD = path.join(GOC, 'trinh_duyet.mjs');
writeFileSync(TD, `#!/usr/bin/env node
import { appendFileSync } from 'node:fs';
const u = process.argv.find((a) => a.startsWith('--app=')).slice(6), ghi = (x) => appendFileSync(process.env.NTV_THU_SO, JSON.stringify({ luc: Date.now(), ...x }) + '\\n'); ghi({ mo: u });
const trang = await (await fetch(u)).text(), js = trang.includes('js/dang_mo.js'); ghi({ trang: js ? 'dang_mo' : 'app' });
let a = new AbortController(); const noi = () => { a = new AbortController(); fetch(u + '/api/cua-so', { signal: a.signal }).then(async (r) => { for await (const _ of r.body); }).catch(() => {}); }; noi();
if (js) { for (;;) { const m = await (await fetch(u + '/api/mo-app')).json(); if (!m.dang_nap) break; await new Promise((r) => setTimeout(r, 200)); } a.abort(); await new Promise((r) => setTimeout(r, 1500)); ghi({ trang: (await (await fetch(u)).text()).includes('js/app.js') ? 'app' : 'la' }); noi(); }
setInterval(() => {}, 1000);\n`); chmodSync(TD, 0o755);
const so = (f) => (existsSync(f) ? readFileSync(f, 'utf8').trim().split('\n').map((x) => JSON.parse(x)) : []);

test('cửa sổ mở ngay khi chưa đọc xong kho, chỉ một cái dù bấm mở hai lần; cửa sổ đen chờ tới lúc app mở xong', async () => {
  kho('som', 100); const cong = await congTrong(CONG + 90), SO = path.join(GOC, 'so_som'), them = { NTV_KHONG_MO: null, NTV_TRINH_DUYET: TD, NTV_CUA_SO: path.join(GOC, 'cs'), NTV_THU_SO: SO, NTV_THU_CHAM: '60', NTV_CHO_THU_MUC_TAM: '1', NODE_OPTIONS: [VO[1], pathToFileURL(CHAM).href].filter(Boolean).map((x) => `--import=${x}`).join(' ') /* mo_app mở máy chủ ở tiến trình khác: nó cũng phải chạy được trình duyệt giả .mjs trên Windows */ }, log = () => { try { return readFileSync(path.join(GOC, 'som', 'mt', 'app.log'), 'utf8'); } catch { return ''; } };
  const a = mo('som', cong, them, 'mo_app.mjs'); await cho(() => so(SO).some((x) => x.trang), 'cửa sổ mở'); assert.equal(so(SO)[1].trang, 'dang_mo'); assert.doesNotMatch(log(), /đang chạy tại/, 'kho chưa đọc xong mà cửa sổ đã hiện');
  const m = await cho(async () => { const r = await hoi(cong, '/api/mo-app'); return r.j.cua_so === 1 && r; }, 'đếm được cửa sổ'); assert.ok(m.j.dang_nap); assert.equal(a.ma, undefined);
  const b = mo('som', cong, { ...them, NTV_THU_CHAM: '0' }, 'mo_app.mjs'); await b.het; assert.equal(b.ma, 0, b.nk); assert.equal((await hoi(cong, '/api/mo-app')).j.cua_so, 1);
  await a.het; assert.equal(a.ma, 0, a.nk); assert.match(log(), /đang chạy tại/); assert.ok((await hoi(cong, '/api/mo-app')).j.chay_an);
  // Ngay lúc trang chuyển vào app (giả vờ mất 1,5 giây không nối), bấm mở lần nữa vẫn không ra cửa sổ thứ hai.
  const c = mo('som', cong, { ...them, NTV_THU_CHAM: '0' }, 'mo_app.mjs'); await c.het; assert.equal(c.ma, 0, c.nk);
  await cho(() => so(SO).at(-1).trang === 'app', 'trang vào app'); await cho(async () => { const { j } = await hoi(cong, '/api/mo-app'); return j.cua_so === 1 && !j.dang_mo; }, 'nối lại'); assert.equal(so(SO).filter((x) => x.mo).length, 1, 'đúng một cửa sổ');
  await fetch(`http://127.0.0.1:${cong}/api/tat`, { method: 'POST', headers: { 'content-type': 'application/json' }, body: '{}' }); await cho(async () => !(await hoi(cong, '/api/song')), 'tắt hẳn');
});

test('lúc đang đọc chỉ đưa ra đúng trang Đang mở app và tệp js của nó, cùng đầu bảo mật với app', async () => {
  kho('trang', 80); const cong = await congTrong(CONG + 120), a = mo('trang', cong, { NTV_THU_CHAM: '60' }), t = await cho(() => hoi(cong, '/'), 'trang'); assert.equal(t.ma, 200); assert.match(t.b, /Đang mở app/); assert.match(t.h['content-type'], /text\/html/);
  const js = await hoi(cong, '/js/dang_mo.js'), khac = ['/js/app.js', '/logo.png', '/api/trang-thai', '/dang_mo.html', '/__proto__'].map((d) => { const x = { d, r: null }; x.p = hoi(cong, d).then((r) => { x.r = r; }); return x; });
  assert.match(js.h['content-type'], /javascript/); await hoi(cong, '/api/song'); assert.ok(!dangChay(a), 'vẫn đang đọc'); assert.deepEqual(khac.map((x) => x.r), khac.map(() => null), 'đường khác phải chờ máy chủ thật');
  await cho(() => dangChay(a), 'mở xong'); await Promise.all(khac.map((x) => x.p)); assert.deepEqual(khac.map((x) => x.r.ma), [200, 200, 200, 404, 404]); const that = await hoi(cong, '/'); assert.match(that.b, /js\/app\.js/);
  for (const k of ['content-security-policy', 'x-frame-options', 'x-content-type-options', 'referrer-policy', 'cross-origin-resource-policy']) { assert.ok(t.h[k]); assert.equal(t.h[k], that.h[k], k); assert.equal(js.h[k], that.h[k], k); }
  assert.doesNotMatch(t.b, /<script(?! src="js\/dang_mo\.js")|https?:|\son\w+=/, 'trang không kéo gì từ ngoài, không có mã viết thẳng'); a.kill(); await a.het;
});

test('trình duyệt thật: tự vào app và giữ phần sau dấu #; app chết giữa chừng thì nói rõ, không quay mãi', { skip: !pw && 'không có playwright' }, async () => {
  const td = await pw.chromium.launch(); try {
    kho('that', 80); let cong = await congTrong(CONG + 150); const a = mo('that', cong, { NTV_THU_CHAM: '60' }); await cho(() => hoi(cong, '/api/song'), 'giữ cổng').catch((e) => { throw new Error(`${e.message} ${cong}; app đã thoát: ${con.at(-1).ma}; app nói: ${con.at(-1).nk || '(không nói gì)'}`); }); const p = await td.newPage(), loi = []; p.on('console', (x) => { if (/Content Security/.test(x.text())) loi.push(x.text()); });
    await p.goto(`http://127.0.0.1:${cong}/#cai-dat`); assert.equal(await p.textContent('#ten'), 'Đang mở app'); await p.waitForFunction(() => /Đã đọc \d+ trong 80 phim/.test(document.querySelector('#so').textContent));
    assert.equal((await hoi(cong, '/api/mo-app')).j.cua_so, 1); await p.waitForSelector('#nav a', { timeout: 20000 }); assert.equal(new URL(p.url()).hash, '#cai-dat'); assert.deepEqual(loi, []); await cho(async () => (await hoi(cong, '/api/mo-app')).j.cua_so === 1, 'app vẫn đếm một cửa sổ'); await p.close(); a.kill(); await a.het;
    cong = await congTrong(cong + 20); kho('hong', 120); const b = mo('hong', cong, { NTV_THU_CHAM: '60' }); await cho(() => hoi(cong, '/api/song'), 'giữ cổng').catch((e) => { throw new Error(`${e.message} ${cong}; app đã thoát: ${con.at(-1).ma}; app nói: ${con.at(-1).nk || '(không nói gì)'}`); }); const q = await td.newPage(); await q.goto(`http://127.0.0.1:${cong}/`); await q.waitForFunction(() => /Đã đọc/.test(document.querySelector('#so').textContent)); b.kill('SIGKILL'); await b.het;
    await q.waitForFunction(() => document.querySelector('#ten').textContent === 'App chưa mở được', null, { timeout: 10000 }); assert.equal(await q.isVisible('#thanh'), false); assert.match(await q.textContent('#chu'), /bấm đúp NTVRenderVideoGame/);
  } finally { await td.close(); }
});

test('app bận một quãng dài thì chưa vội mở trình duyệt thứ hai', async () => {
  const { moCuaSo } = await import('../cua_so.mjs'), goi = []; let c = 0; const ban = process.env.NTV_KHONG_MO; delete process.env.NTV_KHONG_MO; process.env.NTV_CUA_SO = path.join(GOC, 'cs2');
  const chayTep = (tep) => { goi.push(path.basename(tep)); setTimeout(() => { Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, 1800); setTimeout(() => { c = 1; }, 60); }, 20); const e = { on: () => e, unref() {} }; return e; };
  try { assert.equal(await moCuaSo('http://127.0.0.1:1', async () => c, { ds: ['/a/msedge', '/a/chrome'], chayTep, cho: 400, nhip: 5 }), true); assert.deepEqual(goi, ['msedge']); } finally { if (ban !== undefined) process.env.NTV_KHONG_MO = ban; }
});

/* ── Dọn lúc mở app, và cửa sổ đen ── */
test('dọn khung cũ có nhường, dừng ngay khi phim được làm lại; thùng rác chỉ dọn khi được gọi', async (t_) => {
  t_.mock.method(console, 'log', () => {}); // chữ in ra giữa chừng làm trình chạy bài thử của Node đọc nhầm kết quả
  const { donKhungHuy } = await import('../o_dia.mjs'), { ThuVien } = await import('../thu_vien.mjs'), thuMuc = path.join(GOC, 'don', 'du_an'), cu = new Date(Date.now() - 3 * 864e5); kho('don', 2);
  const d = path.join(thuMuc, ID(0), 'phim'); mkdirSync(d); for (let i = 1; i <= 3000; i++) writeFileSync(path.join(d, `f_${String(i).padStart(4, '0')}.png`), ''); for (const f of [d, path.join(thuMuc, ID(0), 'viec.json')]) utimesSync(f, cu, cu);
  const h = new HangDoi({ thuMuc }), v = h.ds.get(ID(0)); v.trang_thai = 'huy'; const viec = donKhungHuy(h); let xong = false; viec.then(() => { xong = true; }); await new Promise((r) => { setImmediate(r); }); assert.ok(!xong, 'phải nhường giữa chừng'); v.trang_thai = 'cho'; await viec; assert.ok(existsSync(path.join(d, 'f_3000.png')), 'phim được làm lại thì thôi dọn');
  const r = h.ds.get(ID(1)); Object.assign(r, { xoa_luc: Date.now() - 60 * 864e5, sap_don: Date.now() - 5 * 864e5, tao_luc: 1 }); const t = new ThuVien(h, { don: false }); assert.ok(h.ds.has(ID(1)), 'mở app chưa dọn ngay'); assert.equal(await t.donRac(), 1); assert.ok(!h.ds.has(ID(1)));
});

test('bat: in một dòng trước khi gọi Node lần đầu, vẫn là ASCII và CRLF', () => {
  const b = readFileSync(path.join(APP, '..', 'NTVRenderVideoGame.bat')), s = b.toString('latin1'); assert.ok(b.every((x) => x < 128)); assert.ok(!/[^\r]\n/.test(s));
  const i = s.indexOf('chu_mo\\khoi_dong.txt'); assert.ok(i > s.indexOf('goto giainen') && i < s.indexOf('where node') && i < s.indexOf('"%NODE%" -e')); const c = readFileSync(path.join(APP, 'chu_mo', 'khoi_dong.txt'), 'utf8'); assert.equal(c.trim().split('\n').length, 1); assert.match(c, /khởi động/);
});
