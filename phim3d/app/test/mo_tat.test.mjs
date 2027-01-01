// Mở app hai lần cùng lúc, app chết ngang, tiến trình vẽ còn sót: chạy app thật ở tiến trình riêng.
import test, { after } from 'node:test';
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import http from 'node:http';
import { chmodSync, copyFileSync, existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { chayTiep, dungHinh } from './ci/tam_ngung.mjs';

const T = path.dirname(fileURLToPath(import.meta.url)), APP = path.dirname(T), GOC = mkdtempSync(path.join(tmpdir(), 'ntv mở ')), WIN = process.platform === 'win32';
const VO = WIN || process.env.NTV_THU_VO ? ['--import', pathToFileURL(path.join(T, 'ci', 'vo_mjs.mjs')).href] : [];
chmodSync(path.join(T, 've_gia.mjs'), 0o755);
const cho = async (f, noi, lan = 500) => { for (let i = 0; i < lan; i++) { const x = await f(); if (x) return x; await new Promise((r) => setTimeout(r, 30)); } throw new Error(`Chờ quá lâu: ${noi}`); };
const song = (p) => { try { process.kill(p, 0); } catch { return false; } try { return !/^State:\s+Z/m.test(readFileSync(`/proc/${p}/status`, 'utf8')); } catch { return true; } };
const con = [];
after(async () => { for (const c of con) if (c.exitCode === null) c.kill('SIGKILL'); await new Promise((r) => setTimeout(r, 200)); try { rmSync(GOC, { recursive: true, force: true, maxRetries: 10, retryDelay: 200 }); } catch { /* Windows còn giữ tệp tạm */ } });
const env = (ten) => ({ ...process.env, NTV_KHONG_MO: '1', NTV_DU_AN: path.join(GOC, ten, 'du_an'), NTV_TU_TAO: path.join(GOC, ten, 'tu_tao'), NTV_MOI_TRUONG: path.join(GOC, ten, 'mt'), NTV_CLAUDE: path.join(T, 'claude_gia.mjs'), NTV_PYTHON: path.join(T, 've_gia.mjs'), PHIM_MAY_VE: 'CYCLES', NTV_KIEU_VE: 'ky', NTV_TRINH_DUYET: path.join(GOC, 'khong_co') });
function mo(ten, cong, them = {}) {
  const c = spawn(process.execPath, [...VO, path.join(APP, 'server.mjs')], { env: { ...env(ten), NTV_CONG: String(cong), ...them }, stdio: ['ignore', 'pipe', 'pipe'] }); con.push(c); c.nk = '';
  for (const s of [c.stdout, c.stderr]) s.on('data', (b) => { c.nk += b; }); c.het = new Promise((r) => c.on('exit', (m, s) => { c.ma = m ?? s; r(); })); return c;
}
const hoi = async (cong, duong, than) => (await fetch(`http://127.0.0.1:${cong}${duong}`, than === undefined ? {} : { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(than) })).json();
const dangChay = (c) => /đang chạy tại http:\/\/127\.0\.0\.1:(\d+)/.exec(c.nk)?.[1];
const GOC_CONG = Number(process.env.NTV_THU_CONG) || 20000 + (process.pid % 11000); // dưới 32768: từ đó trở lên Linux tự cấp cho các kết nối tạm
/** App phải tránh cổng đang bị giữ và lấy một cổng ngay sau đó. Cổng liền kề có thể tình cờ cũng đang bận nên không đòi đúng số. */
const quaCongBan = (a, cong) => { const c = Number(dangChay(a)); assert.ok(c > cong && c < cong + 20, `cổng ${cong} bị giữ mà app mở ở ${c}\n${a.nk}`); return c; };
/** Cho máy chủ giả giữ một cổng, bắt đầu từ cổng muốn có. Cổng đó có thể đang bị tiến trình khác trên máy dùng, khi ấy lấy cổng kế. Trả về cổng giữ được. */
async function giuCong(sv, tu) { for (let c = tu; ; c++) try { await new Promise((xong, hong) => { sv.once('error', hong); sv.listen(c, '127.0.0.1', () => { sv.off('error', hong); xong(); }); }); return c; } catch (e) { if (e.code !== 'EADDRINUSE' || c >= tu + 20) throw e; } }
const YC = { prompt: 'CHAM', boi_canh: 'rung', chat_luong: 'nhap', dai: 20, nhan_vat: [{ ten: 'ho' }], loi_thoai: [] };

test('mở đôi 10 lần: luôn đúng một app chạy, app kia nhường êm', async () => {
  const lan = await Promise.all([0, 1].map(async (nhom) => { const ra = [];   // hai nhóm song song, mỗi nhóm năm lần mở đôi
    for (let i = 0; i < 5; i++) {
      const ten = `doi${nhom}${i}`, cong = GOC_CONG + nhom * 200 + i * 25, ds = [mo(ten, cong), mo(ten, cong)];
      await cho(() => ds.every((c) => dangChay(c) || c.ma !== undefined), `mở đôi ${ten}`); await new Promise((r) => setTimeout(r, 300));
      const chay = ds.filter((c) => c.ma === undefined), nhuong = ds.filter((c) => c.ma !== undefined); ra.push([chay.length, nhuong.map((c) => c.ma).join(), nhuong.every((c) => /đang mở sẵn/.test(c.nk))]);
      if (chay.length === 1) assert.equal((await hoi(dangChay(chay[0]), '/api/song')).app, 'ntv-render-video-game'); else ra.push(ds.map((c) => c.nk));
      for (const c of chay) c.kill(); await Promise.all(ds.map((c) => c.het));
    } return ra; }));
  assert.deepEqual(lan.flat(), Array(10).fill([1, '0', true]));
});

test('app đang mở ở cổng khác vẫn nhận ra, dù cổng đầu vừa trống', async () => {
  const la = http.createServer((q, s) => s.end('{}')), cong = await giuCong(la, GOC_CONG + 500);
  const a = mo('khac', cong); await cho(() => dangChay(a), 'app đầu'); const c = quaCongBan(a, cong); la.close(); la.closeAllConnections();
  const b = mo('khac', cong); await b.het; assert.equal(b.ma, 0, b.nk); assert.match(b.nk, new RegExp(`đang mở sẵn tại http://127.0.0.1:${c}`)); a.kill(); await a.het;
});

test('app chết ngang: lần mở sau dừng đúng tiến trình vẽ còn sót rồi làm tiếp được', async () => {
  const dat = GOC_CONG + 530, a = mo('sot', dat); await cho(() => dangChay(a), 'mở'); let cong = dangChay(a); /* cổng đặt có thể đang bị tiến trình khác giữ */ const { id } = await hoi(cong, '/api/viec', YC), F = path.join(GOC, 'sot', 'mt', 'dang_ve.json'), khung = () => { try { return readdirSync(path.join(GOC, 'sot', 'du_an', id, 'phim')).length; } catch { return 0; } };
  await cho(() => khung() > 3, 'vẽ vài khung'); const cu = JSON.parse(readFileSync(F, 'utf8')).ds[0].pid; a.kill('SIGKILL'); await a.het; await cho(() => !song(cu), 'tiến trình vẽ dừng theo app');
  {   // Tiến trình sót chỉ còn khi người canh cũng bị dừng ngang (canh_con.test.mjs), nên ở đây tự tạo một cái
    const c = spawn(process.execPath, [path.join(T, 've_gia.mjs'), path.join(APP, 'chay_canh.py'), 'xuat', path.join(GOC, 'sot', 'du_an', id, 'canh.py'), '32', '18', '1', '20'], { stdio: 'ignore', detached: true }); con.push(c);
    writeFileSync(F, JSON.stringify({ ds: [{ pid: c.pid, ma: id }] }));
  }
  const n = khung(); await cho(() => khung() > n + 2, 'tiến trình vẽ sống sót khi app chết');
  const { ds } = JSON.parse(readFileSync(F, 'utf8')); assert.equal(ds.length, 1); assert.equal(ds[0].ma, id); assert.ok(song(ds[0].pid));
  // Mồi: pid còn sống nhưng là phim khác, hoặc không phải chay_canh.py, thì không được đụng; pid lạ không được làm hỏng lần mở.
  const ngu = (...ts) => { const c = spawn(process.execPath, ['-e', 'setTimeout(() => {}, 60000)', ...ts], { stdio: 'ignore', detached: !WIN }); con.push(c); return c; }, m1 = ngu('chay_canh.py', 'xuat', path.join('du_an', '20260101000000ffffff', 'canh.py')), m3 = ngu('chay_canh.py', 'xuat', path.join(GOC, 'ban chep', 'du_an', id, 'canh.py')), m2 = ngu('khac.py', path.join('du_an', id, 'canh.py'));
  writeFileSync(F, JSON.stringify({ ds: [...ds, { pid: m1.pid, ma: id }, { pid: m2.pid, ma: id }, { pid: m3.pid, ma: id }, { pid: -1, ma: id }, { pid: 1, ma: id }, { pid: 0, ma: '.*' }, null] }));
  const b = mo('sot', dat); await cho(() => dangChay(b), 'mở lại'); cong = dangChay(b); assert.ok(!song(ds[0].pid), 'đã dừng'); assert.ok(song(m1.pid) && song(m2.pid) && song(m3.pid), 'không dừng nhầm, kể cả bản app khác có cùng phim'); assert.deepEqual(JSON.parse(readFileSync(F, 'utf8')).ds, []);
  const v = (await hoi(cong, '/api/trang-thai')).viec[0]; assert.equal(v.trang_thai, 'gian_doan'); assert.match(readFileSync(path.join(GOC, 'sot', 'mt', 'nhat_ky', 'ntv.log'), 'utf8'), /tắt ngang/);
  await hoi(cong, `/api/viec/${id}/lam-lai`, {}); await cho(async () => (await hoi(cong, '/api/trang-thai')).viec[0].trang_thai === 'render', 'làm tiếp'); await hoi(cong, `/api/viec/${id}/huy`, {}); await cho(async () => (await hoi(cong, '/api/trang-thai')).viec[0].trang_thai === 'huy', 'hủy'); assert.deepEqual(JSON.parse(readFileSync(F, 'utf8')).ds, []);
  if (!WIN) { b.kill('SIGTERM'); await b.het; assert.equal(b.ma, 0); assert.ok(!existsSync(path.join(GOC, 'sot', 'mt', 'dang_mo.json'))); }
});

test('app đang mở mà bị đứng: báo rõ, không mở app thứ hai', async () => {
  const cong = GOC_CONG + 620, a = mo('dung', cong); await cho(() => dangChay(a), 'mở'); dungHinh(a);
  try { const b = mo('dung', cong, { NTV_CHO_APP: '3' }); await b.het; assert.equal(b.ma, 1, b.nk); assert.match(b.nk, /không trả lời[\s\S]*Đóng cửa sổ/); assert.ok(!dangChay(b)); } finally { chayTiep(a); } a.kill(); await a.het;
});

test('chương trình lạ giữ cổng rồi trả lời nhỏ giọt hoặc ngắt ngang: app vẫn mở ở cổng khác', async () => {
  await Promise.all([(s) => { s.writeHead(200); const h = setInterval(() => s.write('x'), 200); s.on('close', () => clearInterval(h)); }, (s) => { s.writeHead(200, { 'content-length': 100 }); s.write('x'); setTimeout(() => s.destroy(), 100); }].map(async (kieu, i) => {
    const la = http.createServer((q, s) => kieu(s)), cong = await giuCong(la, GOC_CONG + 660 + i * 30);
    try { const a = mo(`la${i}`, cong); await cho(() => dangChay(a) || a.ma !== undefined, `kiểu ${i}`, 700); quaCongBan(a, cong); a.kill(); await a.het; } finally { la.close(); la.closeAllConnections(); }
  }));
});

test('lỗi lạ: ghi nhật ký, app chạy tiếp; lỗi lúc mở thì thoát có báo', async () => {
  const cong = GOC_CONG + 560, nap = path.join(GOC, 'loi_la.mjs'); writeFileSync(nap, "setTimeout(() => { throw new Error('lỗi thử lạ'); }, 1500); setTimeout(() => Promise.reject(new Error('hứa thử hỏng')), 1600);\n");
  const a = mo('la', cong, { NODE_OPTIONS: `--import=${pathToFileURL(nap).href}` }), nk = () => { try { return readFileSync(path.join(GOC, 'la', 'mt', 'nhat_ky', 'ntv.log'), 'utf8'); } catch { return ''; } };
  await cho(() => /hứa thử hỏng/.test(nk()), 'ghi nhật ký'); assert.match(nk(), /lỗi thử lạ[\s\S]*loi_la\.mjs/); assert.equal((await hoi(cong, '/api/song')).app, 'ntv-render-video-game'); assert.equal(a.ma, undefined); a.kill(); await a.het;
  writeFileSync(path.join(GOC, 'tep'), ''); const b = mo('hong', cong + 30, { NTV_DU_AN: path.join(GOC, 'tep', 'x') }); await b.het; assert.equal(b.ma, 1, b.nk); assert.match(b.nk, /ENOTDIR|ENOENT|EEXIST/);
});

test('chay_canh.py tự thoát khi mất tiến trình cha, kể cả lúc Blender giữ khóa Python', async (t) => {
  let py = null; const { hoi: h } = await import('../tien_trinh.mjs'); for (const l of ['python3.13', 'python3', 'python']) if ((await h(l, ['--version'])).ma === 0) { py = l; break; }
  if (!py) return t.skip('máy không có Python');
  const d = path.join(GOC, 'cha'); for (const x of ['app', 'nguon']) mkdirSync(path.join(d, x), { recursive: true });
  for (const f of ['chay_canh.py', 'canh_cha.py']) if (existsSync(path.join(APP, f))) copyFileSync(path.join(APP, f), path.join(d, 'app', f));
  // phim giả: mở cảnh là ngủ trong mã C mà không nhả khóa Python, giống Blender đang vẽ.
  writeFileSync(path.join(d, 'nguon', 'phim.py'), "import ctypes, os, types\nchuyen_canh = types.SimpleNamespace()\nclass Vector: pass\nclass Phim:\n    def __init__(s, bc, giay=4):\n        open('pid', 'w').write(str(os.getpid()))\n        if os.name == 'nt': ctypes.PyDLL('kernel32').Sleep(40000)\n        else: ctypes.PyDLL(None).sleep(40)\n");
  writeFileSync(path.join(d, 'nguon', 'phan_canh.py'), "def theo_doi(p): pass\ndef so_lieu(p, ma, ti_le): return dict(cu=[], loi=[], nhac=[], bia=1)\n");
  const canh = path.join(d, 'canh.py'), PID = path.join(d, 'pid'); writeFileSync(canh, "from phim import Phim\ndef tao():\n    return Phim('rung', giay=2)\n");
  // Windows: Python tách riêng và canh một tiến trình khác, để chắc là nó tự thoát chứ không phải Windows tắt hộ.
  const cha = WIN ? spawn(process.execPath, ['-e', 'setTimeout(() => {}, 60000)'], { stdio: ['ignore', 'pipe', 'pipe'] }) : spawn(process.execPath, ['--input-type=module', '-e', `import { chay } from ${JSON.stringify(new URL('../tien_trinh.mjs', import.meta.url).href)}; import { envDung } from ${JSON.stringify(new URL('../moi_truong.mjs', import.meta.url).href)}; chay(${JSON.stringify(py)}, ${JSON.stringify([path.join(d, 'app', 'chay_canh.py'), 'xuat', canh, '32', '18', '1', '2'])}, { cwd: ${JSON.stringify(d)}, env: envDung(), dong: (x) => console.log(x) });`], { env: env('cha'), stdio: ['ignore', 'pipe', 'pipe'] }); con.push(cha); let nk = ''; for (const s of [cha.stdout, cha.stderr]) s.on('data', (b) => { nk += b; });
  if (WIN) con.push(spawn(py, [path.join(d, 'app', 'chay_canh.py'), 'xuat', canh, '32', '18', '1', '2'], { cwd: d, env: { ...env('cha'), PYTHONUTF8: '1', NTV_CHA: String(cha.pid) }, stdio: 'ignore', detached: true }));
  const pid = await cho(() => existsSync(PID) && Number(readFileSync(PID, 'utf8')), 'python chạy').catch((e) => { throw new Error(`${e.message}\n${nk}`); }); await new Promise((r) => setTimeout(r, 500)); assert.ok(song(pid), 'cha còn sống thì vẫn vẽ');
  cha.kill('SIGKILL'); await cho(() => !song(pid), 'tự thoát', 150);
});
