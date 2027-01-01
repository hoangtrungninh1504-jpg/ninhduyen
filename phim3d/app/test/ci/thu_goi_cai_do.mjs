// Thử cài dở trên gói nhẹ: node app/test/ci/thu_goi_cai_do.mjs <thư mục đã giải nén> [thư mục giữ kết quả] [--bo-ban-sua]
// Ca 1: giết app đúng lúc đang tạo thư mục riêng, mở lại, bấm cài, phải xong. Ca 2: cài được một phần mà mất pip, bấm cài lại, phải xong.
// Ca 3: tệp Blender bị cụt (mất điện lúc chép), app không được báo sẵn sàng, bấm cài là tự vá.
// --bo-ban-sua: gỡ phần dò pip khỏi bản giải nén rồi chờ ca 1 kẹt đúng kiểu cũ; không kẹt nghĩa là phép thử này không bắt được lỗi.
import { spawn, spawnSync } from 'node:child_process';
import { existsSync, mkdirSync, openSync, readFileSync, readdirSync, rmSync, statSync, truncateSync, writeFileSync } from 'node:fs';
import path from 'node:path';

const WIN = process.platform === 'win32', BO = process.argv.includes('--bo-ban-sua'), [goi, dich] = process.argv.slice(2).filter((x) => !x.startsWith('--'));
const G = path.resolve(goi), MT = path.join(G, '.moi_truong'), PY = path.join(MT, ...(WIN ? ['Scripts', 'python.exe'] : ['bin', 'python'])), KHO = path.join(MT, ...(WIN ? ['Lib'] : ['lib', 'python3.13']), 'site-packages');
let U = ''; const CONG = 4690, dau = Date.now(), nhatKy = [], ngu = (ms) => new Promise((r) => { setTimeout(r, ms); });
const ghi = (...s) => { const d = `[${((Date.now() - dau) / 1000).toFixed(0)}s] ${s.join(' ')}`; console.log(d); nhatKy.push(d); };
let app = null;
const giet = async () => { const t = app; app = null; if (!t || t.exitCode !== null) return; const het = new Promise((r) => { t.once('exit', r); }); if (WIN) spawnSync('taskkill.exe', ['/F', '/T', '/PID', String(t.pid)]); else process.kill(-t.pid, 'SIGKILL'); await het; await ngu(1500); };
const xong = async (ma) => { await giet(); if (dich) { mkdirSync(dich, { recursive: true }); writeFileSync(path.join(dich, `cai_do${BO ? '_bo_ban_sua' : ''}.txt`), nhatKy.join('\n')); } process.exit(ma); };
const hong = async (s) => { ghi('HỎNG:', s); console.log(`::error title=NTV cài dở::${String(s).split('\n').join('%0A').slice(0, 3000)}`); await xong(1); };
const trang = () => fetch(`${U}/api/trang-thai`, { signal: AbortSignal.timeout(60000) }).then((r) => r.json());
const coPip = () => spawnSync(PY, ['-c', 'import pip._internal.cli.main'], { encoding: 'utf8' }).status === 0;
const mo = async () => {
  const env = { ...process.env, NTV_CONG: String(CONG), NTV_KHONG_MO: '1' }; for (const k of ['NTV_PYTHON', 'NTV_MOI_TRUONG', 'NTV_BO_CHAY']) delete env[k];
  const f = openSync(path.join(G, 'cai_do.log'), 'a'); app = spawn(process.execPath, ['app/server.mjs'], { cwd: G, env, detached: !WIN, windowsHide: true, stdio: ['ignore', f, f] });
  // Cổng đầu bận thì app sang cổng khác: hỏi đúng cổng app này ghi lại, kẻo bấm nhầm app khác.
  const cong = () => { try { const d = JSON.parse(readFileSync(path.join(MT, 'dang_mo.json'), 'utf8')); return d.pid === app.pid ? d.cong : null; } catch { return null; } };
  for (let i = 0; !(cong() && await fetch((U = `http://127.0.0.1:${cong()}`) + '/api/song').then((r) => r.ok, () => false)); i++) { if (i > 180 || app.exitCode !== null) await hong('App không mở được'); await ngu(500); }
};
const bamCai = async () => { const r = await fetch(`${U}/api/cai-dat`, { method: 'POST', headers: { 'content-type': 'application/json' }, body: '{}' }); if (!r.ok) await hong(`Bấm cài: ${r.status} ${await r.text()}`); };
/** Chờ cài xong; trả về câu báo lỗi, hoặc null khi mọi thứ sẵn sàng. */
const choCai = async () => {
  let buoc = ''; for (const h = Date.now() + 15 * 60000; ;) {
    const { cai, moi_truong: m } = await trang(), b = cai.tien_do?.buoc; if (b && b !== buoc) ghi('  Cài:', buoc = b);
    const giong = /^Chưa tải được giọng đọc/.test(cai.loi ?? ''); if (!cai.chay && giong && m) ghi('  Chưa tải được giọng đọc, không thuộc phép thử này');
    if (!cai.chay && cai.loi && !giong) return cai.loi;
    // Chỉ xét phần ca này thử; máy thử không có Claude Code, giọng đọc là bước cuối và có phép thử riêng.
    if (!cai.chay && m) { const thieu = m.muc.filter((x) => ['python', 'goi', 'ffmpeg'].includes(x.ma) && !x.tot).map((x) => `${x.ten}: ${x.chu}`); return thieu.length ? `Cài xong mà còn thiếu ${thieu.join('; ')}` : null; }
    if (Date.now() > h) return `Cài quá 15 phút, đang ở bước "${buoc}"`; await ngu(1000);
  }
};

if (existsSync(path.join(G, 'bo_chay')) || existsSync(MT)) await hong('cần gói nhẹ vừa giải nén, chưa cài gì');
if (BO) {
  const f = path.join(G, 'app', 'moi_truong.mjs'), cu = readFileSync(f, 'utf8'), moi = cu.replace("\\nimport pip._internal.cli.main", '');
  if (moi === cu) await hong('không thấy phần dò pip để gỡ; sửa lại tệp thử này cho khớp moi_truong.mjs'); writeFileSync(f, moi); ghi('Đã gỡ phần dò pip khỏi bản giải nén');
}

ghi('Ca 1: giết app giữa lúc tạo thư mục riêng');
for (let lan = 1; ; lan++) {
  await mo(); await bamCai();
  for (const h = Date.now() + 10 * 60000; !existsSync(PY);) { const { cai } = await trang(); if (!cai.chay && cai.loi) await hong(`Chưa tới lúc giết đã lỗi: ${cai.loi}`); if (Date.now() > h) await hong('10 phút chưa tạo thư mục riêng'); await ngu(50); }
  await ngu(150 * lan); await giet();
  const chay = spawnSync(PY, ['-c', 'pass']).status === 0, pip = coPip(); ghi(`  Lần ${lan}: python ${chay ? 'chạy được' : 'chưa chạy'}, pip ${pip ? 'đã đủ' : 'chưa có'}`);
  if (chay && !pip) break; // đúng chỗ người dùng bị kẹt
  if (lan >= 6) await hong('Sáu lần không giết trúng lúc tạo thư mục riêng'); rmSync(MT, { recursive: true, force: true, maxRetries: 10, retryDelay: 300 });
}
await mo(); await bamCai(); let loi = await choCai();
if (BO) { if (!/No module named pip/.test(loi ?? '')) await hong(`Đã gỡ bản sửa mà không kẹt vì thiếu pip: ${loi ?? 'cài xong'}`); ghi('ĐẠT: gỡ bản sửa thì kẹt như cũ'); await xong(0); }
if (loi) await hong(`Ca 1 cài lại không xong: ${loi}`); ghi('Ca 1 cài lại tới hết');

ghi('Ca 2: cài được một phần, mất pip'); await giet();
for (const t of readdirSync(KHO)) if (/^(pip|bpy)(-|$)/.test(t)) rmSync(path.join(KHO, t), { recursive: true, force: true, maxRetries: 10, retryDelay: 300 });
if (coPip()) await hong('Chưa bỏ được pip'); await mo(); await bamCai(); loi = await choCai();
if (loi) await hong(`Ca 2 cài lại không xong: ${loi}`); ghi('Ca 2 cài lại tới hết');

ghi('Ca 3: tệp Blender bị cụt'); await giet();
const to = (d) => readdirSync(d, { withFileTypes: true }).flatMap((x) => (x.isDirectory() ? to(path.join(d, x.name)) : [path.join(d, x.name)])), tep = to(path.join(KHO, 'bpy')).map((f) => [statSync(f).size, f]).sort((a, b) => b[0] - a[0])[0];
truncateSync(tep[1], 1000); ghi(`  Cắt cụt ${path.basename(tep[1])}, ${(tep[0] / 1e6).toFixed(0)} MB`); await mo();
const luc = Date.now(); let g = null; while (!g) { g = (await trang()).moi_truong?.muc.find((x) => x.ma === 'goi'); if (Date.now() - luc > 180000) await hong('3 phút chưa kiểm tra máy xong'); await ngu(500); }
ghi(`  App nói sau ${((Date.now() - luc) / 1000).toFixed(0)} giây: ${g.chu}`); if (g.tot) await hong('Tệp Blender cụt mà app vẫn báo sẵn sàng');
await bamCai(); loi = await choCai(); if (loi) await hong(`Ca 3 cài lại không xong: ${loi}`); if (statSync(tep[1]).size !== tep[0]) await hong('Tệp Blender vẫn cụt'); ghi('Ca 3 cài lại tới hết'); ghi('ĐẠT'); await xong(0);
