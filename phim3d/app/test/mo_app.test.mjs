// Mở, tắt và nâng cấp app: cửa sổ riêng, tự tắt, lối tắt, lấy phim bản cũ, cập nhật Claude Code, câu lỗi dễ hiểu.
import test, { after, before } from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { EventEmitter } from 'node:events';
import { createHash } from 'node:crypto';
import { cpSync, existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, statSync, symlinkSync, writeFileSync } from 'node:fs';
import * as fsp from 'node:fs/promises';
import http from 'node:http';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const T = path.dirname(fileURLToPath(import.meta.url)), PHIM3D = path.resolve(T, '../..'), GOC = mkdtempSync(path.join(tmpdir(), 'ntv mở '));
Object.assign(process.env, { NTV_DU_AN: path.join(GOC, 'moi', 'du_an'), NTV_TU_TAO: path.join(GOC, 'moi', 'tu_tao'), NTV_KHO_AM: path.join(GOC, 'moi', 'kho_am'), NTV_KHO_TN: path.join(GOC, 'moi', 'kho_tn'), NTV_COVER: path.join(GOC, 'moi', 'cover'), NTV_MOI_TRUONG: path.join(GOC, 'moi', 'mt'), NTV_CLAUDE: path.join(T, 'claude_gia.mjs'), NTV_TRINH_DUYET: path.join(GOC, 'khong_co') });
const { taoServer, moCong } = await import('../server.mjs');
const { canhVang, hoSoCuaSo, moCuaSo, thamSoCuaSo } = await import('../cua_so.mjs');
const { trongThuMucTam } = await import('../mo_app.mjs');
const { LayBanCu, banCuDangMo, docThuMuc, lapKeHoach, suaViec, timBanCu } = await import('../ban_cu.mjs');
const { capNhatClaude, deHieu } = await import('../tro_app.mjs');
const { lnkRong, xemLnk } = await import('../loi_tat.mjs');
const { HangDoi } = await import('../viec.mjs'), { BANG, Xuong } = await import('../tu_tao.mjs');

const ngu = (ms) => new Promise((r) => { setTimeout(r, ms); });
const cho = async (f, noi) => { for (let i = 0; i < 300; i++) { const x = await f(); if (x) return x; await ngu(20); } throw new Error(`Chờ quá lâu: ${noi}`); };
let srv, U;
const goi = async (duong, than, them = {}) => { const r = await fetch(U + duong, than === undefined ? them : { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(than), ...them }); return { ma: r.status, j: await r.json().catch(() => null) }; };
before(async () => { srv = taoServer({ xemMoiTruong: async () => ({ muc: [], san: true }) }); U = `http://127.0.0.1:${(await moCong(srv, 21000 + (process.pid % 20000))).cong}`; });
after(async () => { await srv.hang.tat(); srv.close(); srv.closeAllConnections(); try { rmSync(GOC, { recursive: true, force: true, maxRetries: 20, retryDelay: 250 }); } catch { /* Windows còn giữ tệp tạm */ } });

/* ── Tệp .bat và chữ đi kèm ── */
test('bat: đủ tệp chữ, có dấu, không gọi gì đáng ngờ, mọi nhãn đều có thật', () => {
  const bat = readFileSync(path.join(PHIM3D, 'NTVRenderVideoGame.bat'), 'latin1');
  const chu = [...bat.matchAll(/chu_mo\\(\w+\.txt)/g)].map((m) => m[1]); assert.ok(chu.length >= 5);
  for (const f of [...chu, 'giai_nen.txt']) assert.match(readFileSync(path.join(PHIM3D, 'app', 'chu_mo', f), 'utf8'), /[ạảấầẩậắằặẹẻẽếềểệỉịọỏốồổộớờởợụủứừửựỳỷỹ]/, f);
  const nhan = new Set([...bat.matchAll(/^:(\w+)/gm)].map((m) => m[1])); for (const m of bat.matchAll(/\bgoto (\w+)/g)) assert.ok(nhan.has(m[1]), m[1]);
  assert.doesNotMatch(bat, /powershell|mshta|wscript|cscript|certutil|\breg\b|runas|EnableDelayedExpansion/i);
  assert.match(bat, /DisableDelayedExpansion/); assert.doesNotMatch(bat, /^set [^"]/m, 'set phải có ngoặc kép để chịu được dấu & trong đường dẫn');
  const s = readFileSync(path.join(PHIM3D, 'app', 'powershell.mjs'), 'utf8') + readFileSync(path.join(PHIM3D, 'app', 'loi_tat.mjs'), 'utf8'); assert.doesNotMatch(s, /EncodedCommand|ExecutionPolicy|WindowStyle|DownloadString|Invoke-Expression/i);
});

test('cửa sổ cài và đăng nhập Claude mở bằng start, mọi phần trong ngoặc kép', async () => {
  const { lenhCuaSo } = await import('../moi_truong.mjs'); assert.deepEqual(lenhCuaSo('Cài', ['C:\\a & b\\p.exe', '-Command', 'irm x | iex']), ['/d', '/s', '/c', '"start "Cài" "C:\\a & b\\p.exe" "-Command" "irm x | iex""']);
  assert.doesNotMatch(readFileSync(path.join(T, '..', 'moi_truong.mjs'), 'utf8'), /ExecutionPolicy/);
});

test('mở qua thư mục liên kết vẫn chạy', () => {
  const lk = path.join(GOC, 'lien ket'); symlinkSync(PHIM3D, lk, 'junction'); const r = spawnSync(process.execPath, [path.join(lk, 'app', 'mo_app.mjs')], { env: { ...process.env, NTV_MOI_TRUONG: path.join(GOC, 'tep2', 'x') , NTV_KHONG_MO: '1', NTV_DU_AN: path.join(PHIM3D, 'app', 'server.mjs', 'x') }, encoding: 'utf8', timeout: 20000 }); rmSync(lk);
  assert.equal(r.status, 1, 'máy chủ phải chạy tới chỗ hỏng cố ý'); assert.match(r.stdout, /dừng ngay khi mở/);
});

test('mở từ thư mục tạm thì nhận ra', () => {
  mkdirSync(path.join(GOC, 'a')); assert.ok(trongThuMucTam(path.join(GOC, 'a'), GOC)); assert.ok(!trongThuMucTam(path.join(path.dirname(GOC), 'b'), GOC)); assert.ok(!trongThuMucTam(GOC, GOC));
});

test('mo_app chạy máy chủ ẩn, báo mở xong rồi thoát; tắt được qua app', async () => {
  const cong = String(41000 + (process.pid % 9000)), mt = path.join(GOC, 'mt2'), env = { ...process.env, NTV_KHONG_MO: '1', NTV_CONG: cong, NTV_MOI_TRUONG: mt, NTV_DU_AN: path.join(GOC, 'da2'), NTV_TU_TAO: path.join(GOC, 'tt2') };
  const chay = () => spawnSync(process.execPath, [path.join(PHIM3D, 'app', 'mo_app.mjs')], { env, encoding: 'utf8', timeout: 30000 });
  const r = chay(); assert.equal(r.status, 0, r.stdout + r.stderr); assert.match(r.stdout, /Đang mở/);
  // Cổng xin có thể đang bận vì bài kiểm khác chạy cùng lúc, app sẽ tự sang cổng khác: đọc cổng thật trong nhật ký.
  const cho_ = () => [...readFileSync(path.join(mt, 'app.log'), 'utf8').matchAll(/đang chạy tại (http:\/\/[\d.]+:\d+)/g)].at(-1)?.[1];
  let u = cho_(); const t = await (await fetch(`${u}/api/mo-app`)).json(); assert.equal(t.chay_an, true);
  assert.match(readFileSync(path.join(mt, 'app.log'), 'utf8'), /đang chạy tại/);
  env.NTV_CONG = String(+cong + 1); const l2 = chay(); assert.equal(l2.status, 0); assert.equal(cho_(), u, 'mở lại phải nhận ra bản đang chạy ở cổng khác'); assert.match(readFileSync(path.join(mt, 'app.log'), 'utf8'), /đang mở sẵn/); env.NTV_CONG = cong;
  const h = await fetch(`${u}/api/tat`, { method: 'POST', headers: { 'content-type': 'application/json' }, body: '{}' }); assert.equal(h.status, 200);
  const nhanh = chay(); assert.equal(nhanh.status, 0, nhanh.stdout); await new Promise((r) => setTimeout(r, 100)); /* để kết nối cũ kịp đóng */ u = cho_(); assert.equal((await (await fetch(`${u}/api/mo-app`)).json()).dang_tat, false, 'tắt rồi mở lại ngay thì có máy chủ mới'); await fetch(`${u}/api/tat`, { method: 'POST', headers: { 'content-type': 'application/json' }, body: '{}' });
  await cho(() => fetch(`${u}/api/song`).then(() => false, () => true), 'máy chủ tắt hẳn');
  writeFileSync(path.join(GOC, 'tep'), 'x'); env.NTV_DU_AN = path.join(GOC, 'tep', 'con'); const l = chay(); assert.equal(l.status, 1); assert.match(l.stdout, /dừng ngay khi mở/);
  env.NTV_MOI_TRUONG = path.join(GOC, 'tep', 'con'); const k = chay(); assert.equal(k.status, 2); assert.match(k.stdout, /không ghi được/);
});

/* ── Cửa sổ ── */
test('cửa sổ riêng: thử từng trình duyệt rồi mới tới trình duyệt mặc định, không mở dư', async () => {
  process.env.NTV_CUA_SO = path.join(GOC, 'cs'); delete process.env.NTV_KHONG_MO;
  const thu = async (kieu, truoc = 0) => { const goiRa = []; let so = truoc;
    const chayTep = (tep, ts) => { goiRa.push(path.basename(tep)); const e = new EventEmitter(); e.unref = () => {}; const k = kieu[path.basename(tep)] ?? kieu.khac; setTimeout(() => { if (k === 'mo') so++; else if (k === 'loi') e.emit('error', new Error('x')); else if (k === 'thoat') e.emit('exit', 5); else if (k === 'nhuong') { e.emit('exit', 0); setTimeout(() => { so++; }, 30); } }, 5); return e; };
    return [await moCuaSo('http://127.0.0.1:1', async () => (truoc === null ? null : so), { ds: ['/a/msedge.exe', '/a/chrome.exe'], chayTep, cho: 300, nhip: 5 }), goiRa]; };
  assert.deepEqual(await thu({ 'msedge.exe': 'mo' }), [true, ['msedge.exe']]);
  assert.deepEqual(await thu({ 'msedge.exe': 'nhuong' }), [true, ['msedge.exe']], 'trình duyệt đang mở sẵn nhận lời rồi thoát 0');
  assert.deepEqual(await thu({ 'msedge.exe': 'thoat', 'chrome.exe': 'mo' }), [true, ['msedge.exe', 'chrome.exe']]);
  const [duoc, ds] = await thu({ 'msedge.exe': 'loi', 'chrome.exe': 'im', khac: 'mo' }); assert.ok(duoc); assert.equal(ds.length, 3);
  assert.equal((await thu({ khac: 'loi' }))[0], false);
  assert.deepEqual(await thu({ khac: 'im' }, null), [true, ['msedge.exe']], 'bản cũ không đếm được cửa sổ thì chỉ mở một lần');
  const ts = thamSoCuaSo({ tep: 'C:\\x\\msedge.exe', hoSo: 'C:\\h s', url: 'http://127.0.0.1:4173', lanDau: true, nen: 'win32', goc: false }); assert.ok(ts.includes('--app=http://127.0.0.1:4173') && !ts.includes('--no-sandbox'));
  assert.notEqual(hoSoCuaSo('C:\\msedge.exe'), hoSoCuaSo('C:\\chrome.exe'));
});

test('máy chủ ẩn tự tắt khi hết cửa sổ và hết việc, tải lại trang thì không', async () => {
  let nay = 0, ban = false, tat = 0; const dem = { so: 1, tungCo: true, vang: 0 }, bo = canhVang({ dem, ban: () => ban, tat: () => tat++, cho: 60, choDau: 300, nhip: 2, nay: () => nay });
  const toi = async (t) => { nay = t; await ngu(20); };
  await toi(1000); assert.equal(tat, 0, 'còn cửa sổ'); dem.so = 0; dem.vang = 1000; await toi(1050); assert.equal(tat, 0, 'vừa đóng');
  ban = true; await toi(5000); assert.equal(tat, 0, 'đang làm phim'); ban = false; await toi(5050); assert.equal(tat, 0, 'vừa xong phim'); await toi(5061); assert.equal(tat, 1); bo();
  const d2 = { so: 0, tungCo: false, vang: 0 }; let t2 = 0; const b2 = canhVang({ dem: d2, ban: () => false, tat: () => t2++, cho: 60, choDau: 300, nhip: 2, nay: () => nay }); nay = 200; await ngu(20); assert.equal(t2, 0, 'chưa từng có cửa sổ thì chờ lâu hơn'); nay = 301; await ngu(20); assert.equal(t2, 1); b2();
});

test('đếm cửa sổ qua luồng nối dài', async () => {
  const mo = () => new Promise((r) => { const q = http.get(`${U}/api/cua-so`, (s) => { s.on('error', () => {}); s.once('data', () => r({ q, s })); }); q.on('error', () => {}); });
  const a = await mo(), b = await mo(); assert.equal((await goi('/api/mo-app')).j.cua_so, 2); assert.match(a.s.headers['content-security-policy'], /default-src 'none'/);
  a.q.destroy(); await cho(() => srv.tro.dem.so === 1, 'đóng một'); b.q.destroy(); await cho(() => srv.tro.dem.so === 0, 'đóng hết');
  assert.equal((await fetch(`${U}/api/cua-so`, { headers: { 'sec-fetch-site': 'cross-site' } })).status, 403);
});

test('tắt app: đang làm phim thì phải xác nhận', async () => {
  let tat = 0; srv.tat = () => { tat++; }; srv.hang.dang = { v: {} };
  const r = await goi('/api/tat', {}); assert.equal(r.ma, 409); assert.equal(r.j.dang_lam, true); await ngu(250); assert.equal(tat, 0);
  assert.equal((await goi('/api/tat', { chac: true })).ma, 200); srv.hang.dang = null; await cho(() => tat === 1, 'tắt');
  assert.equal((await goi('/api/tat', {})).ma, 200); await cho(() => tat === 2, 'tắt khi rảnh'); delete srv.tat;
});

test('câu lỗi nói việc cần làm', async () => {
  const thu = async (r, re) => { const x = await r; assert.match((await x.json()).loi, re); };
  await thu(fetch(`${U}/api/viec`, { method: 'POST', body: '{}' }), /F5/); await thu(fetch(`${U}/api/viec`, { method: 'PUT' }), /F5/); await thu(fetch(`${U}/khong-co`), /tải lại trang/);
  await thu(fetch(`${U}/api/song`, { headers: { 'sec-fetch-site': 'cross-site' } }), /mở lại app/); await thu(fetch(`${U}/api/viec`, { method: 'POST', headers: { 'content-type': 'application/json' }, body: '{x' }), /F5/);
  assert.equal((await fetch(`${U}/api/viec`, { method: 'POST', headers: { 'content-type': 'application/json' }, body: 'null' })).status, 400);
  assert.deepEqual(deHieu({ loi: 'câu lạ' }), { loi: 'câu lạ' }); assert.equal(deHieu(null), null); assert.deepEqual(deHieu({ loi: 'constructor' }), { loi: 'constructor' });
  // Mọi câu ngắn ngủn trong máy chủ đều phải có câu thay.
  for (const [, c] of readFileSync(path.join(T, '..', 'server.mjs'), 'utf8').matchAll(/loi: '([^']+)'/g)) assert.ok(deHieu({ loi: c }).loi.length > 40, c);
});

/* ── Cập nhật Claude Code ── */
test('cập nhật Claude Code: nói đúng kết quả', async () => {
  const thu = (ban, up) => { let i = 0; return capNhatClaude({ tim: () => ({ lenh: 'c', truoc: [] }), chayLenh: async (l, ts) => (ts[0] === '--version' ? { ma: 0, ra: `${ban[i++]} (Claude Code)`, duoi: [] } : { ma: 0, ra: '', duoi: [], ...up }) }); };
  assert.deepEqual(await thu(['2.1.0', '2.2.0'], {}), { tot: true, chu: 'Đã cập nhật Claude Code từ bản 2.1.0 lên bản 2.2.0.' });
  assert.match((await thu(['2.2.0', '2.2.0'], { ra: 'Claude Code is up to date (2.2.0)' })).chu, /mới nhất \(2\.2\.0\)/);
  const w = await thu(['2.1.0', '2.1.0'], { ra: 'Claude is managed by winget.' }); assert.equal(w.tot, false); assert.match(w.lenh, /winget upgrade/);
  assert.match((await thu(['2.1.0', '2.1.0'], { ma: 1, duoi: ['getaddrinfo ENOTFOUND'] })).chu, /Kiểm tra mạng/); assert.equal((await thu(['2.1.0', '2.1.0'], { ma: 1, duoi: ['lạ'] })).lenh, 'claude update');
  assert.equal((await capNhatClaude({ tim: () => null })).tot, false);
});

test('đang cập nhật thì chưa nhận phim mới; đang làm phim thì chưa cập nhật; xong thì hỏi lại cờ', async () => {
  let xong; srv.tro.lamCapNhat = () => new Promise((r) => { xong = r; }); srv.hang.help = 'cũ';
  srv.hang.dang = { v: {} }; assert.equal((await goi('/api/claude/cap-nhat', {})).ma, 400); srv.hang.dang = null;
  assert.equal((await goi('/api/claude/cap-nhat', {})).ma, 202); const r = await goi('/api/viec', { prompt: 'x' }); assert.equal(r.ma, 400); assert.match(r.j.loi, /vẫn còn/); assert.equal((await goi('/api/claude/cap-nhat', {})).ma, 400); assert.ok(srv.tro.ban());
  xong({ tot: true, chu: 'ok' }); const m = await cho(async () => { const { j } = await goi('/api/mo-app'); return !j.cap_nhat.chay && j; }, 'cập nhật xong'); assert.equal(m.cap_nhat.kq.chu, 'ok'); assert.equal(srv.hang.help, null);
});

test('khung chào nhớ đã ẩn; tạo lối tắt chỉ khi được bảo', async () => {
  const nhan = []; srv.tro.loiTat = { xem: async () => ({ duoc: true }), tao: async (x) => { nhan.push(x); return { duoc: true }; }, go: async () => ({}) };
  let m = (await goi('/api/mo-app')).j; assert.ok(m.chao && m.hoi_loi_tat); assert.equal(nhan.length, 0);
  await goi('/api/mo-app/nho', { an_chao: true, la: 1 }); await goi('/api/loi-tat', { nen: true, start: 'x' }); assert.deepEqual(nhan, [{ nen: true, start: false }]);
  m = (await goi('/api/mo-app')).j; assert.ok(!m.chao && !m.hoi_loi_tat); assert.deepEqual(JSON.parse(readFileSync(path.join(process.env.NTV_MOI_TRUONG, 'mo_app.json'))), { an_chao: true, da_hoi_loi_tat: true });
});

test('tệp lối tắt rỗng đúng khuôn, nhận ra lối tắt của ai; biểu tượng đủ cỡ', () => {
  assert.equal(lnkRong().length, 76); const f = path.join(GOC, 'x.lnk'), ghi = (s) => writeFileSync(f, Buffer.concat([lnkRong(), Buffer.from(s, 'utf16le')]));
  assert.equal(xemLnk(f), null); ghi(path.join('/app cũ', 'app', 'web', 'logo.ico')); assert.equal(xemLnk(f, '/app cũ'), 'day'); assert.equal(xemLnk(f, '/khác'), 'ban_khac'); ghi('notepad.exe'); assert.equal(xemLnk(f, '/khác'), 'la');
  const b = readFileSync(path.join(T, '..', 'web', 'logo.ico')), n = b.readUInt16LE(4); assert.equal(b.readUInt16LE(2), 1); assert.deepEqual(Array.from({ length: n }, (_, i) => b[6 + i * 16] || 256), [16, 20, 24, 32, 40, 48, 64, 128, 256]);
});

/* ── Lấy phim từ bản cũ ── */
const ID = (n) => `2026010100000${n}abcdef`;
function banCu(ten, soPhim = 3) {
  const d = path.join(GOC, ten); mkdirSync(path.join(d, 'app'), { recursive: true }); writeFileSync(path.join(d, 'app', 'server.mjs'), ''); writeFileSync(path.join(d, 'NTVRenderVideoGame.bat'), '');
  for (let i = 1; i <= soPhim; i++) { const p = path.join(d, 'du_an', ID(i)); mkdirSync(path.join(p, 'phim'), { recursive: true }); writeFileSync(path.join(p, 'viec.json'), JSON.stringify({ id: ID(i), tieu_de: `Phim ${i}`, trang_thai: i === 2 ? 'render' : 'xong', chat_luong: 'nhap', dai: 2, tao_luc: i })); writeFileSync(path.join(p, 'phim.mp4'), `phim số ${i}`.repeat(50)); writeFileSync(path.join(p, 'phim', 'f_0001.png'), 'khung'); writeFileSync(path.join(p, 'canh.py.tam'), 'rác'); }
  const m = BANG.nhan_vat.loai.thu, mon = path.join(d, 'tu_tao', 'nv_abc123'); mkdirSync(mon, { recursive: true }); writeFileSync(path.join(mon, 'cong_thuc.json'), JSON.stringify({ ma: 'nv_abc123', nhom: 'nhan_vat', loai: 'thu', ten: 'Gấu Mật', tinh: '', gia_tri: m.mau_san[0].gia_tri, luc: 5 }));
  mkdirSync(path.join(d, 'kho_am', 'mưa'), { recursive: true }); writeFileSync(path.join(d, 'kho_am', 'mưa', 'to.wav'), 'mưa cũ'); writeFileSync(path.join(d, 'kho_am', 'gió.wav'), 'gió');
  return d;
}
const chup = (d) => Object.fromEntries(readdirSync(d, { recursive: true }).filter((f) => statSync(path.join(d, f)).isFile()).sort().map((f) => [f, `${readFileSync(path.join(d, f), 'latin1')}|${statSync(path.join(d, f)).mtimeMs}`]));
const lay = async (l, d) => { await l.batDau(d); await l.viec; return l.tt; };

test('lấy phim bản cũ qua app: chép đủ, bản cũ nguyên vẹn, hiện ngay, lấy lại thì không trùng', async () => {
  const d = banCu('Phim cũ 100% của Thủy'), truoc = chup(d); mkdirSync(path.join(process.env.NTV_KHO_AM, 'mưa'), { recursive: true }); writeFileSync(path.join(process.env.NTV_KHO_AM, 'mưa', 'to.wav'), 'mưa của tôi');
  const x = (await goi('/api/ban-cu/xem', { thu_muc: `"${path.join(d, 'NTVRenderVideoGame.bat')}"` })).j; assert.deepEqual([x.thu_muc, x.phim, x.mon, x.tep_kho, x.du_cho], [d, 3, 1, 1, true]);
  assert.equal((await goi('/api/ban-cu/lay', { thu_muc: d })).ma, 202);
  const tt = await cho(async () => { const { j } = await goi('/api/mo-app'); return j.ban_cu.xong && j.ban_cu; }, 'chép xong'); assert.equal(tt.loi, null); assert.match(tt.chu, /3 phim, 1 nhân vật.*1 tệp/);
  assert.deepEqual(chup(d), truoc, 'bản cũ không đổi'); const D = process.env.NTV_DU_AN;
  assert.equal(readFileSync(path.join(D, ID(1), 'phim.mp4'), 'utf8'), 'phim số 1'.repeat(50)); assert.ok(existsSync(path.join(D, ID(1), 'phim', 'f_0001.png')) && !existsSync(path.join(D, ID(1), 'canh.py.tam')));
  assert.equal(readFileSync(path.join(process.env.NTV_KHO_AM, 'mưa', 'to.wav'), 'utf8'), 'mưa của tôi', 'không ghi đè'); assert.ok(!readdirSync(D).some((t) => t.startsWith('.lay_')));
  const ds = (await goi('/api/trang-thai')).j.viec; assert.equal(ds.length, 3); assert.equal(ds.find((v) => v.id === ID(2)).trang_thai, 'gian_doan'); assert.ok((await goi('/api/kho')).j.rieng.some((c) => c.ten === 'Gấu Mật'));
  assert.equal(new HangDoi().ds.size, 3, 'mở lại app vẫn thấy');
  const lai = await goi('/api/ban-cu/lay', { thu_muc: d }); assert.equal(lai.ma, 400); assert.match(lai.j.loi, /đã có đủ/);
  srv.xuong.xoa('nv_abc123'); srv.xuong.ds.set('nv_zzzzzz', { ma: 'nv_zzzzzz', nhom: 'nhan_vat', loai: 'thu', ten: 'gấu mật' }); await lay(srv.tro.banCu, d); assert.equal(srv.xuong.lay('nv_abc123').ten, 'Gấu Mật (bản cũ)', 'trùng tên thì thêm chữ, không lẫn hai món');
});

test('mục Cover của bản cũ theo sang: video mẫu, công thức, phim vẫn nối đúng, bỏ nháp, không ghi đè', async () => {
  const d = banCu('cu cover'), C = path.join(d, 'cover'), moi = process.env.NTV_COVER, hang = new HangDoi(), xuong = new Xuong(), { Cover } = await import('../cover.mjs'); mkdirSync(path.join(d, 'app'), { recursive: true }); writeFileSync(path.join(d, 'app', 'server.mjs'), '');
  const tao = (g, ma, them = {}) => { mkdirSync(path.join(g, ma, 'anh'), { recursive: true }); writeFileSync(path.join(g, ma, 'xem.mp4'), 'hình'); writeFileSync(path.join(g, ma, 'anh', 'cu_01.jpg'), 'ảnh'); writeFileSync(path.join(g, ma, 'thong_tin.json'), JSON.stringify({ ma, ten: 'Mẫu cũ', tao_luc: 1, dai: 10, trang_thai: 'xong', kb: { trang_thai: 'chua' }, phim: [], ...them })); };
  tao(C, 'cv_aaaaaaaa', { phim: [{ id: ID(2), nhom: ID(2) }] }); tao(C, 'cv_bbbbbbbb', { trang_thai: 'mo' }); tao(C, 'cv_cccccccc'); tao(moi, 'cv_cccccccc', { ten: 'Của bản này' }); mkdirSync(path.join(C, 'cv_aaaaaaaa', 'tam_ve')); writeFileSync(path.join(C, 'cv_aaaaaaaa', 'tam_ve', 'x.wav'), 'nháp'); mkdirSync(path.join(C, 'cv_dddddddd')); writeFileSync(path.join(C, 'cv_dddddddd', 'thong_tin.json'), '{hỏng');
  writeFileSync(path.join(C, 'cong_thuc.json'), JSON.stringify({ ds: [{ ma: 'ct_1', ten: 'Cũ', cu: [] }, { ma: 'ct_2', ten: 'Trùng', cu: [] }] })); writeFileSync(path.join(moi, 'cong_thuc.json'), JSON.stringify({ ds: [{ ma: 'ct_2', ten: 'Của bản này', cu: [] }] }));
  // Phim 2: bản này chỉ có bản dở, bản cũ đã xong, nên phim lấy về mang mã mới.
  for (const [g, tt] of [[path.join(d, 'du_an'), 'xong'], [process.env.NTV_DU_AN, 'gian_doan']]) { const f = path.join(g, ID(2)); mkdirSync(f, { recursive: true }); let j = { id: ID(2), nhom: ID(2), tao_luc: 1 }; try { j = JSON.parse(readFileSync(path.join(f, 'viec.json'))); } catch { /* chưa có */ } writeFileSync(path.join(f, 'viec.json'), JSON.stringify({ ...j, trang_thai: tt })); if (tt === 'xong') writeFileSync(path.join(f, 'phim.mp4'), 'phim'); }
  const truoc = chup(d), cover = new Cover({ hang, am: null, thuMuc: moi }), l = new LayBanCu({ hang, xuong, cover }); const x = await l.xem(d); assert.deepEqual([x.cover, x.cong_thuc, x.da_co.cover, x.hong], [2, 1, 1, 1]); const tt = await lay(l, d); assert.equal(tt.loi, null); assert.match(tt.chu, /2 video mẫu ở mục Cover, 1 công thức cover/);
  assert.deepEqual(chup(d), truoc, 'bản cũ không đổi'); const a = cover.lay('cv_aaaaaaaa'); assert.notEqual(a.phim[0].id, ID(2)); assert.equal(hang.ds.get(a.phim[0].id).trang_thai, 'xong', 'video mẫu trỏ đúng phim đã lấy về'); assert.equal(cover.lay('cv_bbbbbbbb').trang_thai, 'huy', 'đang mổ dở thì không tự chạy'); assert.equal(cover.lay('cv_cccccccc').ten, 'Của bản này');
  assert.equal(readFileSync(path.join(moi, 'cv_aaaaaaaa', 'anh', 'cu_01.jpg'), 'utf8'), 'ảnh'); assert.ok(!existsSync(path.join(moi, 'cv_aaaaaaaa', 'tam_ve')) && !existsSync(path.join(moi, 'cv_dddddddd'))); assert.deepEqual(cover.congThuc().map((c) => c.ten), ['Của bản này', 'Cũ']);
  await cover.tat(); const mo = new Cover({ hang, am: null, thuMuc: moi }); assert.equal(mo.ds.size, 3, 'mở lại app vẫn thấy'); await mo.tat(); const k = await lapKeHoach(d); assert.ok(!k.muc.some((m) => ['cover', 'cong_thuc'].includes(m.loai))); assert.equal(k.da_co.cover, 3);
  // Bản cũ chỉ dùng mục Cover thì vẫn nhận ra; thư mục bộ công cụ tên cover thì không nhầm là bản cũ.
  const c2 = path.join(GOC, 'chi cover'); tao(path.join(c2, 'cover'), 'cv_eeeeeeee'); assert.throws(() => docThuMuc(c2), /không có phim/); mkdirSync(path.join(c2, 'app')); writeFileSync(path.join(c2, 'app', 'server.mjs'), ''); assert.equal(docThuMuc(path.join(c2, 'cover')), c2); assert.deepEqual((await timBanCu({ goc: [[GOC, 2]] })).filter((y) => y.thu_muc === c2).map((y) => [y.phim, y.cover]), [[0, 1]]);
  rmSync(moi, { recursive: true }); rmSync(c2, { recursive: true }); rmSync(d, { recursive: true });
});

test('logo của bản cũ theo sang, không ghi đè logo của bản này', async () => {
  const d = banCu('Phim cũ có logo'), T2 = process.env.NTV_TU_TAO; writeFileSync(path.join(d, 'tu_tao', 'logo.png'), 'logo cũ'); writeFileSync(path.join(d, 'tu_tao', 'logo.json'), '{"goc":"trai"}');
  const k = await lapKeHoach(d); assert.ok(k.muc.some((m) => m.loai === 'logo')); const tt = await lay(srv.tro.banCu, d); assert.match(tt.chu, /logo của bạn/); assert.equal(readFileSync(path.join(T2, 'logo.png'), 'utf8'), 'logo cũ'); assert.equal(readFileSync(path.join(T2, 'logo.json'), 'utf8'), '{"goc":"trai"}');
  writeFileSync(path.join(T2, 'logo.png'), 'logo mới'); assert.ok(!(await lapKeHoach(d)).muc.some((m) => m.loai === 'logo')); for (const f of ['logo.png', 'logo.json']) rmSync(path.join(T2, f));
});

test('kho âm của bản cũ hiện ngay, không phải mở lại app', async () => {
  const d = banCu('Phim cũ có kho âm'), k = path.join(d, 'kho_am', 'am_abc123'), n = 48000 * 4, b = Buffer.alloc(44 + n); mkdirSync(k, { recursive: true });
  b.write('RIFF', 0); b.writeUInt32LE(36 + n, 4); b.write('WAVEfmt ', 8); b.writeUInt32LE(16, 16); b.writeUInt16LE(1, 20); b.writeUInt16LE(2, 22); b.writeUInt32LE(48000, 24); b.writeUInt32LE(192000, 28); b.writeUInt16LE(4, 32); b.writeUInt16LE(16, 34); b.write('data', 36); b.writeUInt32LE(n, 40);
  writeFileSync(path.join(k, 'am.wav'), b); writeFileSync(path.join(k, 'am.json'), JSON.stringify({ ma: 'am_abc123', ten: 'Còi tàu', loai: 'tieng_dong', dai: 1, luc: 1 }));
  assert.ok(!srv.am.ds.has('am_abc123')); await lay(srv.tro.banCu, d); assert.equal(srv.am.ds.get('am_abc123')?.ten, 'Còi tàu');
});

test('dừng giữa chừng rồi chép tiếp, không chép lại phần đã có', async () => {
  const d = banCu('cu2'); rmSync(process.env.NTV_DU_AN, { recursive: true }); rmSync(process.env.NTV_TU_TAO, { recursive: true }); rmSync(process.env.NTV_KHO_AM, { recursive: true });
  const hang = new HangDoi(), xuong = new Xuong(); let so = 0, dungSau = 3; const l = new LayBanCu({ hang, xuong, chep: async (a, b) => { await fsp.copyFile(a, b); if (++so === dungSau) l.dung(); } });
  let tt = await lay(l, d); assert.ok(tt.xong.dung); assert.match(tt.chu, /lấy tiếp/); assert.equal(tt.xong.phim, 1); assert.deepEqual([...hang.ds.keys()], [ID(1)], 'phim chưa đủ thì chưa hiện');
  dungSau = 4; tt = await lay(l, d); assert.ok(tt.xong.dung); assert.equal(hang.ds.size, 1); assert.ok(readdirSync(process.env.NTV_DU_AN).includes(`.lay_${ID(2)}`)); assert.equal(new HangDoi().ds.size, 1, 'thư mục dở không thành phim');
  dungSau = 0; const truoc = so; tt = await lay(l, d); assert.equal(hang.ds.size, 3); assert.equal(so - truoc, 2 + 3 + 1 + 2, 'tệp đã chép ở lần trước không chép lại');
});

test('hết chỗ, tệp hỏng, ổ đầy giữa chừng: nói rõ và không để lại phim hỏng', async () => {
  const d = banCu('cu3'); rmSync(process.env.NTV_DU_AN, { recursive: true }); writeFileSync(path.join(d, 'du_an', ID(3), 'viec.json'), '{hỏng');
  const hang = new HangDoi(), xuong = new Xuong(); await assert.rejects(new LayBanCu({ hang, xuong, trong: async () => 1e6 }).batDau(d), /không đủ chỗ/); assert.equal(readdirSync(process.env.NTV_DU_AN).length, 0);
  let n = 0; const l = new LayBanCu({ hang, xuong, chep: async (a, b) => { if (++n > 3) throw Object.assign(new Error('đầy'), { code: 'ENOSPC' }); await fsp.copyFile(a, b); } });
  let tt = await lay(l, d); assert.match(tt.loi, /Ổ đĩa đã đầy/); assert.equal(hang.ds.size, 1); l.chep = fsp.copyFile; tt = await lay(l, d); assert.equal(tt.loi, null); assert.equal(hang.ds.size, 2); assert.equal(tt.xong.hong, 1); assert.match(tt.chu, /1 mục không chép được/); assert.equal(l.dang, false);
});

test('bản này chỉ có bản dở mà bản cũ đã xong: lấy thêm bản xong, không ghi đè, không lấy trùng; bản cũ đang chạy thì chưa lấy', async () => {
  const d = banCu('cu5'); rmSync(process.env.NTV_DU_AN, { recursive: true }); const hang = new HangDoi(), xuong = new Xuong(), l = new LayBanCu({ hang, xuong }); await lay(l, d); assert.equal(hang.ds.get(ID(2)).trang_thai, 'gian_doan');
  const f = path.join(d, 'du_an', ID(2), 'viec.json'); writeFileSync(f, JSON.stringify({ ...JSON.parse(readFileSync(f)), trang_thai: 'xong' })); const k = await lapKeHoach(d); assert.deepEqual([k.muc.length, k.da_co.phim], [1, 2]);
  assert.equal((await lay(l, d)).xong.phim, 1); assert.equal(hang.ds.size, 4); assert.equal(hang.ds.get(ID(2)).trang_thai, 'gian_doan', 'bản dở giữ nguyên'); assert.equal(hang.ds.get(k.muc[0].ma).id, k.muc[0].ma); assert.equal(new HangDoi().ds.size, 4); assert.equal((await lapKeHoach(d)).muc.length, 0);
  rmSync(path.join(d, 'du_an', ID(1), 'phim.mp4')); rmSync(path.join(process.env.NTV_DU_AN, ID(1)), { recursive: true }); assert.deepEqual((await lapKeHoach(d)).hong, [ID(1)], 'phim xong mà thiếu video thì không báo là đã lấy');
  const s = http.createServer((q, r) => r.end(JSON.stringify({ dau: createHash('sha256').update(d).digest('hex').slice(0, 16) }))); await new Promise((r) => { s.listen(0, '127.0.0.1', r); });
  assert.equal(await banCuDangMo(d, { tu: s.address().port, so: 1 }), true); assert.equal(await banCuDangMo(`${d}x`, { tu: s.address().port, so: 1 }), false); s.close(); s.closeAllConnections();
  await assert.rejects(new LayBanCu({ hang, xuong, dangMo: async () => true }).batDau(d), /Bản cũ vẫn đang chạy/);
});

test('bản cũ đổi trong lúc chép, rút ổ đĩa, tệp kho hỏng, tệp chính rỗng ruột: không ra phim hỏng, báo đúng', async () => {
  const d = banCu('cu6'); rmSync(process.env.NTV_DU_AN, { recursive: true }); rmSync(process.env.NTV_KHO_AM, { recursive: true, force: true, maxRetries: 20, retryDelay: 250 }); const hang = new HangDoi(), xuong = new Xuong(), p2 = path.join(d, 'du_an', ID(2));
  rmSync(path.join(p2, 'phim.mp4')); let lan = 0;
  const l = new LayBanCu({ hang, xuong, chep: async (a, b) => { if (!lan++) { writeFileSync(path.join(p2, 'phim.mp4'), 'mới xong'); const j = JSON.parse(readFileSync(path.join(p2, 'viec.json'))); writeFileSync(path.join(p2, 'viec.json'), JSON.stringify({ ...j, trang_thai: 'xong' })); } if (a.endsWith('gió.wav')) throw new Error('hỏng'); await fsp.copyFile(a, b); } });
  let tt = await lay(l, d); assert.equal(hang.ds.get(ID(2)).trang_thai, 'xong'); assert.equal(readFileSync(path.join(process.env.NTV_DU_AN, ID(2), 'phim.mp4'), 'utf8'), 'mới xong'); assert.deepEqual([tt.xong.phim, tt.xong.tep_kho, tt.xong.hong], [3, 1, 1], 'tệp kho hỏng không chặn tệp khác');
  writeFileSync(path.join(process.env.NTV_DU_AN, ID(1), 'viec.json'), Buffer.alloc(50)); tt = await lay(l, d); assert.equal(tt.xong.phim, 1, 'bản này hỏng thì lấy thêm'); assert.equal(readFileSync(path.join(process.env.NTV_DU_AN, ID(1), 'viec.json')).length, 50, 'không ghi đè');
  const e = banCu('cu7'); rmSync(process.env.NTV_DU_AN, { recursive: true }); let n = 0; const l2 = new LayBanCu({ hang: new HangDoi(), xuong, chep: async (a, b) => { if (++n === 4) rmSync(e, { recursive: true }); await fsp.copyFile(a, b); } }); tt = await lay(l2, e); assert.match(tt.loi, /Cắm lại/); assert.equal(tt.xong.phim, 1); assert.equal(tt.xong.hong, 0);
});

test('nhận đúng thư mục người dùng chọn', async () => {
  const d = banCu('cu4', 1), sai = (x, re) => assert.throws(() => docThuMuc(x), re);
  assert.equal(docThuMuc(` "${d}" `), d); assert.equal(docThuMuc(path.join(d, 'du_an')), d);
  mkdirSync(path.join(GOC, 'boc')); cpSync(d, path.join(GOC, 'boc', 'NTVRenderVideoGame'), { recursive: true }); assert.equal(docThuMuc(path.join(GOC, 'boc')), path.join(GOC, 'boc', 'NTVRenderVideoGame'));
  sai('', /chọn hoặc dán/); sai('abc', /đầy đủ/); sai(path.join(GOC, 'không có'), /Không thấy/); sai(path.join(GOC, 'moi'), /chính bản đang mở/); mkdirSync(path.join(GOC, 'trống')); sai(path.join(GOC, 'trống'), /không có phim/);
  mkdirSync(path.join(GOC, 'hai')); for (const t of ['a', 'b']) cpSync(d, path.join(GOC, 'hai', t), { recursive: true }); sai(path.join(GOC, 'hai'), /nhiều bản/);
  const ds = await timBanCu({ goc: [[path.join(GOC, 'hai'), 1], [path.join(GOC, 'boc'), 2], [path.join(GOC, 'không có'), 2]] }); assert.equal(ds.length, 3); assert.deepEqual([ds[0].phim, ds[0].mon], [1, 1]);
  assert.equal(suaViec({ trang_thai: 'xong' }).trang_thai, 'xong'); assert.equal(suaViec({ trang_thai: 'cho' }).trang_thai, 'gian_doan'); { const k = await lapKeHoach(d); assert.equal(k.da_co.phim + k.muc.filter((m) => m.loai === 'phim').length, 1); }
});
