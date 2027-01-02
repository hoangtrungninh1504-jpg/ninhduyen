// App chết đột ngột: claude, python, ffmpeg do app mở dừng theo, kể cả cháu chắt; claude người dùng tự mở thì không bị đụng. Chạy tiến trình thật trên cả Windows và Linux.
import test, { after } from 'node:test';
import assert from 'node:assert/strict';
import { execFileSync, spawn } from 'node:child_process';
import { chmodSync, copyFileSync, existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const T = path.dirname(fileURLToPath(import.meta.url)), APP = path.dirname(T), GOC = mkdtempSync(path.join(tmpdir(), 'Phim hoạt hình của Thủy ')), WIN = process.platform === 'win32', PY = process.env.NTV_PY_THAT || process.env.NTV_PYTHON || '';
const can = { skip: !['win32', 'linux'].includes(process.platform) ? 'chỉ Windows và Linux' : WIN && !PY && 'chưa có Python', timeout: 90000 };
const ngu = (ms) => new Promise((r) => { setTimeout(r, ms); }), cho = async (f, noi, giay = 20) => { for (const het = Date.now() + giay * 1000; Date.now() < het; await ngu(50)) { const x = await f(); if (x) return x; } throw new Error(`Chờ quá lâu: ${noi}`); };
const song = (p) => { try { process.kill(p, 0); } catch { return false; } if (WIN) return true; try { return !/^State:\s+Z/m.test(readFileSync(`/proc/${p}/status`, 'utf8')); } catch { return false; } };
const pids = new Set(), doc = (f) => (existsSync(f) ? readFileSync(f, 'utf8').trim().split('\n').filter(Boolean).map((d) => { const [ten, p] = d.split(' '); pids.add(+p); return [ten, +p]; }) : []);
// Windows dùng lại số tiến trình rất nhanh: chỉ dọn số nào dòng lệnh đúng là đồ của bài này, kẻo tắt nhầm tiến trình của bài kiểm khác.
const cuaBai = (p) => { if (!WIN) return true; try { const d = execFileSync(path.join(process.env.SystemRoot, 'System32', 'WindowsPowerShell', 'v1.0', 'powershell.exe'), ['-NoProfile', '-NonInteractive', '-Command', `(Get-CimInstance Win32_Process -Filter 'ProcessId=${Number(p)}').CommandLine`], { encoding: 'utf8', timeout: 30e3 }); return [GOC, APP, 'setInterval(() => {}, 1000)'].some((x) => d.includes(x)); } catch { return false; } };
after(async () => { for (const p of pids) if (song(p) && cuaBai(p)) try { process.kill(p, 'SIGKILL'); } catch { /* đã dừng */ } await ngu(300); rmSync(GOC, { recursive: true, force: true, maxRetries: 10, retryDelay: 200 }); });

/* claude giả: tự ghi số tiến trình, mở một lệnh thường và một lệnh tách riêng như Claude Code vẫn làm, rồi ngồi chờ mãi. */
const CLAUDE = path.join(GOC, 'claude.mjs'); writeFileSync(CLAUDE, `import { spawn } from 'node:child_process'; import { appendFileSync } from 'node:fs';
const [so, ten, sau] = process.argv.slice(2), ghi = (t) => appendFileSync(so, t + ' ' + process.pid + '\\n'); ghi(ten);
if (Number(sau) > 0) for (const tach of [false, true]) spawn(process.execPath, [process.argv[1], so, ten + (tach ? '_tach' : '_thuong'), Number(sau) - 1], { stdio: 'ignore', detached: tach, windowsHide: true }).unref();
process.on('SIGTERM', () => {}); setInterval(() => {}, 1000);\n`);
/* app giả: dùng đúng canh_con.mjs và chay() của app, chép vào thư mục có dấu cách và dấu tiếng Việt. */
const CHEP = path.join(GOC, 'Ứng dụng làm phim'); mkdirSync(CHEP); for (const f of ['canh_con.mjs', 'canh_con.py', 'canh_con_linux.mjs', 'gio_thuc.mjs', 'tien_trinh.mjs']) copyFileSync(path.join(APP, f), path.join(CHEP, f));
const APPGIA = path.join(GOC, 'app.mjs'); writeFileSync(APPGIA, `const { batCanh } = await import(${JSON.stringify(pathToFileURL(path.join(CHEP, 'canh_con.mjs')).href)}), { chay } = await import(${JSON.stringify(pathToFileURL(path.join(CHEP, 'tien_trinh.mjs')).href)});
const [so, n, mt] = process.argv.slice(2); console.log('SOT', await batCanh({ thuMuc: mt, python: () => ${JSON.stringify(PY)} })); await new Promise((r) => setTimeout(r, 1500));
for (let i = 0; i < Number(n); i++) chay(process.execPath, [${JSON.stringify(CLAUDE)}, so, 'c' + i, '2']); setInterval(() => {}, 1000);\n`);
const moApp = (so, n, mt) => { const c = spawn(process.execPath, [APPGIA, so, String(n), mt], { stdio: ['ignore', 'pipe', 'inherit'] }); pids.add(c.pid); c.nk = ''; c.stdout.on('data', (b) => { c.nk += b; }); c.het = new Promise((r) => { c.on('exit', r); }); return c; };

test('app bị dừng đột ngột khi đang mở bốn claude: tất cả cùng cháu chắt dừng theo, claude người dùng tự mở còn nguyên', can, async () => {
  const so = path.join(GOC, 'so1'), rieng = path.join(GOC, 'rieng'), nd = spawn(process.execPath, [CLAUDE, rieng, 'nguoi_dung', '1'], { stdio: 'ignore', detached: true }); nd.unref(); await cho(() => doc(rieng).length === 3, 'claude của người dùng');
  const a = moApp(so, 4, path.join(GOC, 'mt1')); await cho(() => doc(so).length === 28, 'bốn claude, mỗi cái bảy tiến trình'); await ngu(500); assert.ok(doc(so).every(([, p]) => song(p)), 'app còn sống thì không dừng gì');
  const so2 = path.join(GOC, 'so1b'), b = moApp(so2, 1, path.join(GOC, 'mt1 bản khác')); await cho(() => doc(so2).length === 7, 'bản app ở thư mục khác');
  a.kill('SIGKILL'); await a.het; await cho(() => doc(so).every(([, p]) => !song(p)), 'dừng hết').catch((e) => { throw new Error(`${e.message}; còn: ${doc(so).filter(([, p]) => song(p)).map(([t]) => t)}`); });
  await ngu(1000); assert.ok(doc(so2).every(([, p]) => song(p)), 'bản app ở thư mục khác vẫn làm việc'); b.kill('SIGKILL'); await b.het; await cho(() => doc(so2).every(([, p]) => !song(p)), 'bản kia chết thì của nó cũng dừng');
  assert.ok(doc(rieng).every(([, p]) => song(p)), 'không đụng claude của người dùng');
});

test('claude xong thì thôi canh: số tiến trình đó về sau là của chương trình khác cũng không sao', { ...can, skip: can.skip || (!WIN && 'Linux dừng theo dấu, không theo số') }, async () => {
  const so = path.join(GOC, 'so2'), la = spawn(process.execPath, [CLAUDE, so, 'la', '0'], { stdio: 'ignore', detached: true }); await cho(() => doc(so).length === 1, 'chương trình lạ');
  const cha = spawn(process.execPath, ['-e', 'setInterval(() => {}, 1000)'], { stdio: 'ignore' }); pids.add(cha.pid); // app khác, không phải cha của chương trình lạ
  const c = spawn(PY, [path.join(APP, 'canh_con.py'), String(cha.pid)], { stdio: ['pipe', 'pipe', 'inherit'] }); await new Promise((r) => { c.stdout.once('data', r); }); c.stdin.write(`${la.pid}\n`); await ngu(500); c.stdin.end(); await new Promise((r) => { c.on('exit', r); }); await ngu(500); assert.ok(song(la.pid), 'không phải con của app thì không gom');
});

test('người canh cũng bị dừng ngang: mở lại app thì dọn đúng của thư mục này, không đụng bản app chép sang chỗ khác', { ...can, skip: can.skip || (WIN && 'Windows tự dừng cả nhóm khi người canh thoát, không có gì sót') }, async () => {
  const { BIEN, timTheoDau } = await import('../canh_con.mjs'), mt = path.join(GOC, 'mt3'), mtChep = path.join(GOC, 'mt3 chep'), so = path.join(GOC, 'so3'), soChep = path.join(GOC, 'so3c'), a = moApp(so, 1, mt); await cho(() => doc(so).length === 7, 'claude của app');
  mkdirSync(mtChep); writeFileSync(path.join(mtChep, 'dau_app.txt'), readFileSync(path.join(mt, 'dau_app.txt'))); const b = moApp(soChep, 1, mtChep); await cho(() => doc(soChep).length === 7, 'claude của bản chép');
  const dau = new RegExp(`${BIEN}=([a-f0-9]{32})`).exec(readFileSync(`/proc/${doc(so)[0][1]}/environ`, 'latin1'))[1], canh = readFileSync(`/proc/${a.pid}/task/${a.pid}/children`, 'utf8').trim().split(' ').map(Number).find((p) => readFileSync(`/proc/${p}/cmdline`, 'utf8').includes('canh_con_linux')); assert.ok(canh);
  process.kill(canh, 'SIGKILL'); a.kill('SIGKILL'); await a.het; await ngu(600); assert.equal(timTheoDau(dau).length, 7, 'không còn ai canh nên còn sót');
  const c = moApp(path.join(GOC, 'so3b'), 0, mt); await cho(() => /SOT \d/.test(c.nk), 'mở lại'); assert.match(c.nk, /SOT 7/); assert.ok(doc(so).every(([, p]) => !song(p))); assert.ok(doc(soChep).every(([, p]) => song(p)), 'bản chép không bị đụng'); for (const x of [b, c]) { x.kill('SIGKILL'); await x.het; }
});

/** Cửa sổ app do app thật mở. Windows: Edge thật, tìm theo thư mục hồ sơ. Linux: trình duyệt giả tự ghi số tiến trình. */
const TD = path.join(GOC, 'trinh_duyet'), SO_TD = path.join(GOC, 'so_td'), HO_SO = path.join(GOC, 'cua so');
const cuaSo = () => { if (!WIN) return doc(SO_TD).map(([, p]) => p); const ra = execFileSync(path.join(process.env.SystemRoot, 'System32', 'WindowsPowerShell', 'v1.0', 'powershell.exe'), ['-NoProfile', '-NonInteractive', '-Command', "Get-CimInstance Win32_Process -Filter \"Name='msedge.exe'\" | Where-Object { $_.CommandLine -like '*--app=*' -and $_.CommandLine -like '*cua so*' -and $_.CommandLine -notlike '*--type=*' } | ForEach-Object { $_.ProcessId }"], { encoding: 'utf8' }); const ds = ra.split(/\s+/).filter(Boolean).map(Number); for (const p of ds) pids.add(p); return ds; };
test('app thật: đang viết cảnh thì chết ngang, claude dừng theo; cửa sổ app và cửa sổ đăng nhập Claude không bị dừng nhầm', can, async () => {
  const so = path.join(GOC, 'so4'), gia = path.join(GOC, 'claude_treo.mjs'), t = (x) => path.join(GOC, 'that', x), cong = 20000 + (process.pid % 11000) + 400;
  writeFileSync(gia, `if (process.argv.includes('login')) { process.argv.splice(2, Infinity, ${JSON.stringify(path.join(GOC, 'so_dn'))}, 'dang_nhap', '0'); await import(${JSON.stringify(pathToFileURL(CLAUDE).href)}); } else if (!process.argv.includes('--help') && !process.argv.includes('--version')) { process.argv.splice(2, Infinity, ${JSON.stringify(so)}, 'viet', '1'); await import(${JSON.stringify(pathToFileURL(CLAUDE).href)}); } else await import(${JSON.stringify(pathToFileURL(path.join(T, 'claude_gia.mjs')).href)});\n`);
  writeFileSync(CLAUDE, readFileSync(CLAUDE, 'utf8').replace('process.argv[1], so', `${JSON.stringify(CLAUDE)}, so`));
  const env = { ...process.env, NTV_CUA_SO: HO_SO }; delete env.NTV_KHONG_MO; delete env.NTV_TRINH_DUYET;
  if (!WIN) { // cửa sổ lệnh giả, trình duyệt giả
    const bin = path.join(GOC, 'bin'), x = path.join(bin, 'x-terminal-emulator'); mkdirSync(bin); writeFileSync(x, '#!/bin/sh\nshift\nexec "$@"\n'); writeFileSync(TD, `#!/bin/sh\necho "cua_so $$" >> '${SO_TD}'\nexec sleep 300\n`); for (const f of [x, TD]) chmodSync(f, 0o755);
    Object.assign(env, { PATH: `${bin}:${process.env.PATH}`, NTV_TRINH_DUYET: TD });
  }
  const a = spawn(process.execPath, [path.join(APP, 'server.mjs')], { env: { ...env, NTV_CONG: String(cong), NTV_DU_AN: t('du_an'), NTV_TU_TAO: t('tu_tao'), NTV_KHO_AM: t('am'), NTV_KHO_TN: t('tn'), NTV_COVER: t('cover'), NTV_MOI_TRUONG: t('mt'), NTV_CLAUDE: gia, ...(PY ? { NTV_PYTHON: PY } : {}) }, stdio: ['ignore', 'pipe', 'pipe'] }); pids.add(a.pid); let nk = ''; for (const s of [a.stdout, a.stderr]) s.on('data', (b) => { nk += b; });
  const u = await cho(() => /đang chạy tại (http:\/\/127\.0\.0\.1:\d+)/.exec(nk)?.[1], 'app mở').catch((e) => { throw new Error(`${e.message}\n${nk}`); });
  await cho(() => cuaSo().length, 'cửa sổ app', 30); assert.ok((await fetch(`${u}/api/claude/dang-nhap`, { method: 'POST', headers: { 'content-type': 'application/json' }, body: '{}' })).ok); const DN = path.join(GOC, 'so_dn'); await cho(() => doc(DN).length, 'cửa sổ đăng nhập');
  const r = await fetch(`${u}/api/viec`, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ prompt: 'Hổ đi chơi', boi_canh: 'rung', chat_luong: 'nhap', dai: 10, nhan_vat: [{ ten: 'ho' }], loi_thoai: [] }) }); assert.ok(r.ok, await r.text());
  await cho(() => doc(so).length >= 3, 'claude đang viết', 40).catch((e) => { throw new Error(`${e.message}\n${nk}`); }); const het = new Promise((x) => { a.on('exit', x); }); a.kill('SIGKILL'); await het; await cho(() => doc(so).every(([, p]) => !song(p)), 'claude dừng theo app').catch((e) => { throw new Error(`${e.message}; còn: ${doc(so).filter(([, p]) => song(p)).map(([x]) => x)}`); });
  await ngu(1000); assert.ok(doc(DN).every(([, p]) => song(p)), 'người dùng đang đăng nhập thì để yên'); assert.ok(cuaSo().some(song), 'cửa sổ app còn đó để nói app đã tắt');
});
