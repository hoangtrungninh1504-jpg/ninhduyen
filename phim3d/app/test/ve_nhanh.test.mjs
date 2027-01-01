// Máy vẽ nhanh với trình duyệt giả và ffmpeg thật: thứ tự khung, chiều hình, tiếng, lỗi, hủy, và đường lùi về Blender.
import test, { after } from 'node:test';
import assert from 'node:assert/strict';
import http from 'node:http';
import { spawn, spawnSync } from 'node:child_process';
import { chmodSync, existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, statSync, symlinkSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { loiTat } from './ci/tam_ngung.mjs';

const T = path.dirname(fileURLToPath(import.meta.url)), GOC = mkdtempSync(path.join(tmpdir(), 'ntv nhanh ')), GIA = path.join(T, 'trinh_duyet_gia.mjs');
const LOG = path.join(GOC, 'trinh_duyet.jsonl'), WEB = path.join(GOC, 'web3d'), CANH = path.join(GOC, 'canh %d {x}');
Object.assign(process.env, { NTV_DU_AN: path.join(GOC, 'du_an'), NTV_TU_TAO: path.join(GOC, 'tu_tao'), NTV_KHO_TN: path.join(GOC, 'kho_tn'), NTV_MOI_TRUONG: path.join(GOC, 'mt'), NTV_CLAUDE: path.join(T, 'claude_gia.mjs'), NTV_PYTHON: path.join(T, 've_gia.mjs'), PHIM_MAY_VE: 'CYCLES', NTV_TRINH_DUYET: GIA, NTV_WEB3D: WEB, NTV_GIA_LOG: LOG, NTV_DO_PHAN_GIAI: '32x18x1' });
delete process.env.NTV_KIEU_VE;
for (const d of [WEB, CANH]) mkdirSync(d); writeFileSync(path.join(WEB, 've.html'), '<!DOCTYPE html><html><head></head><body></body></html>');
chmodSync(process.env.NTV_PYTHON, 0o755);
const V = await import('../ve_nhanh.mjs'), { hoi, doiTen } = await import('../tien_trinh.mjs'), M = await import('../moi_truong.mjs'), { HangDoi } = await import('../viec.mjs'), { khoaCanh, chuanBiCanh } = await import('../canh_nhanh.mjs');
const coFf = (await hoi('ffmpeg', ['-version'])).ma === 0, can = coFf ? {} : { skip: 'máy không có ffmpeg' };
const canhJson = (khung) => ({ phien_ban: 1, fps: 24, khung, rong: 1, cao: 1, may: { vi_tri: 0, quat: 0, fov_doc: 0 }, dong: [] });
writeFileSync(path.join(CANH, 'canh.json'), JSON.stringify(canhJson(48))); writeFileSync(path.join(CANH, 'canh.bin'), Buffer.alloc(64));
const ve = (them = {}) => V.veNhanh({ thuMucCanh: CANH, tepRa: path.join(GOC, 'ra.mp4'), rong: 64, cao: 36, tong: 48, ...them });
// Windows không chạy thẳng tệp .mjs giả: tiến trình con cũng cần lớp vỏ của bài thử.
const VO = process.platform === 'win32' || process.env.NTV_THU_VO ? ['--import', pathToFileURL(path.join(T, 'ci', 'vo_mjs.mjs')).href] : [];
const gia = async (k, f) => { process.env.NTV_GIA = k; try { return await f(); } finally { delete process.env.NTV_GIA; } };
const cho = async (f, noi) => { for (let i = 0; i < 400; i++) { if (await f()) return; await new Promise((r) => setTimeout(r, 40)); } throw new Error(`Chờ quá lâu: ${noi}`); };
const nhatKy = () => readFileSync(LOG, 'utf8').trim().split('\n').map((l) => JSON.parse(l)), song = (pid) => { try { process.kill(pid, 0); return true; } catch { return false; } };
/** Lần mở cuối: tiến trình đã tắt và hồ sơ tạm đã xóa. */
const sach = async () => { const x = nhatKy().at(-1), hs = x.ts.find((a) => a.startsWith('--user-data-dir=')).slice(16); assert.ok(x.coHoSo); await cho(() => !song(x.pid), 'trình duyệt tắt'); assert.ok(!existsSync(hs), 'xóa hồ sơ tạm'); assert.ok(!existsSync(path.join(GOC, 'ra_tam.mp4'))); };
after(() => { setTimeout(() => process.exit(1), 30000).unref(); /* sót máy chủ vẽ thì thoát, không treo lượt kiểm */ try { rmSync(GOC, { recursive: true, force: true, maxRetries: 20, retryDelay: 250 }); } catch { /* Windows còn giữ tệp tạm */ } });

test('đủ khung, đúng thứ tự, đúng chiều, có tiếng; trình duyệt tắt và hồ sơ được xóa', can, async () => {
  const wav = path.join(GOC, 'a.wav'); assert.equal((await hoi('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'lavfi', '-i', 'sine=d=0.5', wav])).ma, 0);
  const n = [], r = await ve({ tieng: [[.5, wav], [1.2, wav]], baoKhung: (k, t) => n.push([k, t]) });
  assert.deepEqual([r.mayVe, r.phanMem, r.maHoa], ['AMD Radeon 780M Graphics', false, 'libx264']);
  assert.deepEqual(n, Array.from({ length: 48 }, (_, i) => [i + 1, 48]));
  const tho = path.join(GOC, 'tho.rgb'); await hoi('ffmpeg', ['-y', '-loglevel', 'error', '-i', path.join(GOC, 'ra.mp4'), '-pix_fmt', 'rgb24', '-f', 'rawvideo', tho]);
  const b = readFileSync(tho), co = 64 * 36 * 3; assert.equal(b.length, co * 48);
  const o = (k, x, y) => [...b.subarray(k * co + (y * 64 + x) * 3, k * co + (y * 64 + x) * 3 + 3)];
  for (const k of [0, 13, 30, 47]) assert.ok(Math.abs(o(k, 32, 4)[0] - k * 255 / 48) < 12, `khung ${k}: ${o(k, 32, 4)}`);
  assert.ok(o(9, 32, 4)[1] > 150 && o(9, 32, 32)[2] > 150, 'dòng dưới gửi trước phải nằm dưới');
  const tt = (await hoi('ffmpeg', ['-i', path.join(GOC, 'ra.mp4')])).duoi.join('\n'); assert.match(tt, /Audio: aac/); assert.match(tt, /bt709/); assert.match(tt, /Duration: 00:00:02\.0/);
  await sach();
});

test('chụp một khung ra PNG đúng khung cần', can, async () => {
  const f = path.join(GOC, 'anh.png'); await ve({ tepRa: f, anhTai: 24 });
  const b = readFileSync(f); assert.deepEqual([b.readUInt32BE(16), b.readUInt32BE(20)], [64, 36]);
  const tho = path.join(GOC, 'a.rgb'); await hoi('ffmpeg', ['-y', '-loglevel', 'error', '-i', f, '-pix_fmt', 'rgb24', '-f', 'rawvideo', tho]); assert.ok(Math.abs(readFileSync(tho)[0] - 127.5) < 3);
});

test('mọi kiểu hỏng đều báo rõ và dọn sạch', can, async () => {
  for (const [k, re, them] of [['chet', /tự đóng \(mã 7\).*thiếu thư viện/], ['trang_sap', /Trang vẽ bị sập/], ['im', /không mở được trang vẽ/, { hanMoMs: 600 }], ['khong_webgl', /WebGL2/], ['loi_trang', /TypeError: hỏng/], ['ngan', /dài 100 byte/], ['dung_som', /dừng sớm ở khung 4\/48/], ['dung', /đứng ở khung 4\/48/, { hanKhungMs: 700 }]]) {
    await gia(k, () => assert.rejects(ve(them), re, k)); await sach();
  }
  await assert.rejects(ve({ ffmpeg: path.join(GOC, 'khong_co') }), /Ghép video dừng/); await sach();
  await assert.rejects(ve({ tong: 47 }), /48 khung, phim cần 47/);
});

test('chưa gửi khung nào nhưng trang còn báo nhịp thì không bị coi là treo', can, async () => {
  const n = []; await gia('nhip', () => ve({ hanKhungMs: 1500, baoKhung: (x) => n.push(x) })); assert.equal(n.length, 48); await sach();
});

test('card bị ngắt hoặc trình duyệt sập giữa phim: mở lại một lần rồi vẽ đủ từ đầu', can, async () => {
  for (const k of ['mat_card', 'sap']) {
    process.env.NTV_GIA_CO = path.join(GOC, `co_${k}`); const truoc = nhatKy().length, n = [];
    const r = await gia(k, () => ve({ baoKhung: (x) => n.push(x) })); assert.equal(r.maHoa, 'libx264'); assert.equal(nhatKy().length, truoc + 2, k);
    assert.deepEqual(n.slice(-48), Array.from({ length: 48 }, (_, i) => i + 1)); await sach();
  }
});

test('vẽ bằng bộ xử lý: nhiều trình duyệt vẽ xen kẽ ra đúng từng byte như một cái; một cái sập thì chỉ nó vẽ lại khung của nó; hủy thì tắt hết', can, async () => {
  const f = (t) => path.join(GOC, t), mo = (tu) => nhatKy().slice(tu), ds = (x) => new URL(x.ts.at(-1)).searchParams.get('ds')?.split(',').map(Number); let truoc = nhatKy().length;
  await ve({ tepRa: f('mot.mp4') }); assert.equal(nhatKy().length, truoc + 1, 'card thật thì vẫn một trình duyệt'); const mot = readFileSync(f('mot.mp4')); truoc++;
  const n = [], r = await ve({ tepRa: f('bon.mp4'), soMay: 4, baoKhung: (x) => n.push(x) }); assert.equal(r.soDo.so_trinh_duyet, 4); assert.ok(readFileSync(f('bon.mp4')).equals(mot)); assert.deepEqual(n, Array.from({ length: 48 }, (_, i) => i + 1));
  assert.deepEqual(mo(truoc).map(ds).sort((a, b) => a[0] - b[0]).map((x) => [x.length, ...x.slice(0, 2)]), [0, 1, 2, 3].map((k) => [12, k, k + 4])); await Promise.all(mo(truoc).map((x) => cho(() => !song(x.pid), 'tắt đủ bốn cái')));
  truoc = nhatKy().length; process.env.NTV_GIA_CO = f('co_nhieu'); await gia('sap', () => ve({ tepRa: f('sap.mp4'), soMay: 4 })); assert.ok(readFileSync(f('sap.mp4')).equals(mot), 'sập giữa khung mà phim vẫn đúng từng byte');
  const lai = mo(truoc); assert.equal(lai.length, 5, 'chỉ mở lại một cái'); assert.equal(ds(lai[4]).length, 9, 'ba khung đã xong không vẽ lại'); assert.equal(new Set(ds(lai[4]).map((k) => k % 4)).size, 1);
  truoc = nhatKy().length; await gia('sap_mai', () => ve({ tepRa: f('mai.mp4'), soMay: 4 })); assert.ok(readFileSync(f('mai.mp4')).equals(mot), 'sập mãi thì vẽ lại bằng một trình duyệt'); assert.equal(ds(mo(truoc).at(-1)), undefined); await Promise.all(mo(truoc).map((x) => cho(() => !song(x.pid), 'sập mãi cũng không sót cái nào')));
  truoc = nhatKy().length; const h = new AbortController(); setTimeout(() => h.abort(), 700); await assert.rejects(gia('cham', () => ve({ tepRa: f('huy.mp4'), soMay: 4, tinHieu: h.signal })), /Đã hủy/); await Promise.all(mo(truoc).map((x) => cho(() => !song(x.pid), 'hủy thì tắt hết'))); assert.ok(!existsSync(f('huy_tam.mp4')));
  await ve({ tepRa: f('a_%02d.png'), anhTai: [1, 5, 9, 20, 30, 40, 47] }); await ve({ tepRa: f('b_%02d.png'), anhTai: [1, 5, 9, 20, 30, 40, 47], soMay: 3 }); for (let i = 1; i < 8; i++) assert.ok(readFileSync(f(`a_0${i}.png`)).equals(readFileSync(f(`b_0${i}.png`))), `ảnh ${i}`);
  assert.deepEqual([[4, 12], [16, 12], [4, 4], [4, 2], [4, .5], [1, 12]].map(([nhan, trong]) => V.soTrinhDuyetCpu({ nhan, trong, moi: 1 })), [4, 6, 2, 1, 1, 1], 'máy 8 GB đang trống 4 GB chỉ mở hai cái');
});

/** Windows dùng lại số tiến trình rất nhanh: số còn sống chưa chắc là trình duyệt giả. Xem dòng lệnh rồi mới tính là sót và mới được tắt, kẻo tắt nhầm tiến trình của bài kiểm khác. */
const laTrinhDuyetGia = (pid) => {
  const d = process.platform === 'win32' ? spawnSync(path.join(process.env.SystemRoot, 'System32', 'WindowsPowerShell', 'v1.0', 'powershell.exe'), ['-NoProfile', '-Command', `(Get-CimInstance Win32_Process -Filter 'ProcessId=${Number(pid)}').CommandLine`], { encoding: 'utf8', timeout: 60e3 }) : null;
  if (d) { assert.equal(d.status, 0, `không hỏi được Windows về tiến trình ${pid}: ${d.stderr}`); return d.stdout.includes('trinh_duyet_gia.mjs'); }
  try { return readFileSync(`/proc/${pid}/cmdline`, 'utf8').includes('trinh_duyet_gia.mjs'); } catch { return false; }
};

test('nhiều trình duyệt sập sát nhau: cái đang mở lại lúc phần khác hỏng hẳn cũng phải tắt, không chạy ngầm', can, async () => {
  const truoc = existsSync(LOG) ? nhatKy().length : 0, ra = path.join(GOC, 'lech.mp4');
  try { for (let i = 0; i < 24; i++) { process.env.NTV_GIA_LECH = String(i % 8 * 100 + 50); await gia('sap_lech', () => ve({ tepRa: ra, soMay: 4 })); assert.ok(statSync(ra).size > 500, `lượt ${i}`); } } finally { delete process.env.NTV_GIA_LECH; }
  const mo = nhatKy().slice(truoc); assert.ok(mo.length >= 24 * 5, `chỉ mở ${mo.length} trình duyệt, chưa dựng đúng cảnh sập`); await new Promise((r) => setTimeout(r, 1500));
  const sot = mo.filter((x) => song(x.pid) && laTrinhDuyetGia(x.pid)); for (const x of sot) process.kill(x.pid, 'SIGKILL'); assert.equal(sot.length, 0, `sót ${sot.length} trong ${mo.length} trình duyệt`);
});

test('độ dài lẻ: đủ khung, tiếng không làm phim dài hay ngắn đi', can, async () => {
  const wav = path.join(GOC, 'dai.wav'), d = path.join(GOC, 'le'); mkdirSync(d); await hoi('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'lavfi', '-i', 'sine=r=44100:d=9', wav]); writeFileSync(path.join(d, 'canh.bin'), Buffer.alloc(64));
  for (const tong of [1, 7, 61, 175]) {
    writeFileSync(path.join(d, 'canh.json'), JSON.stringify(canhJson(tong))); const f = path.join(d, 'x.mp4'); await ve({ thuMucCanh: d, tong, tepRa: f, tieng: [[0, wav], [1 / 3, wav]] });
    const r = await hoi('ffmpeg', ['-nostdin', '-loglevel', 'error', '-i', f, '-map', '0:v', '-f', 'framecrc', '-']); assert.equal(r.ra.split('\n').filter((l) => /^\d/.test(l)).length, tong);
  }
});

test('đổi tên chờ được khi Windows đang giữ tệp; dọn sót không tự giết mình; tham số đo máy', async () => {
  let k = 0; await doiTen('a', 'b', { doi: () => { if (++k < 4) throw Object.assign(new Error('x'), { code: 'EPERM' }); } }); assert.equal(k, 4);
  await assert.rejects(doiTen('a', 'b', { doi: () => { k++; throw Object.assign(new Error('x'), { code: 'ENOENT' }); } })); assert.equal(k, 5);
  const l = V.lenhDonSot('C:\\Users\\Thủy\\AppData\\Local\\Temp\\ntv_ve_aB3dE9'); assert.match(l, /ProcessId -ne \$PID -and .*\*ntv_ve_aB3dE9\*/); assert.equal(V.lenhDonSot("C:\\x\\ntv_ve_a'; rm"), null); assert.equal(V.lenhDonSot('C:\\Users\\a'), null);
  assert.deepEqual(['msaa=2&kv=0', 'mt=0', '', 'viec=1', 'ao=0&x=1'].map((s) => V.themVe(s)), ['&msaa=2&kv=0', '&mt=0', '', '', '']);
});

test('hồ sơ tạm của app đã tắt ngang được dọn, của app đang chạy thì giữ', async () => {
  const g = mkdtempSync(path.join(GOC, 'tam ')), tao = (t, chu) => { const f = path.join(g, t); mkdirSync(f); if (chu) writeFileSync(path.join(f, 'ntv_chu.txt'), String(chu)); return f; };
  const p = spawn(process.execPath, ['-e', '0']); await new Promise((r) => p.on('close', r));
  const cu = tao('ntv_ve_aaaaaa', p.pid), dang = tao('ntv_ve_bbbbbb', process.pid), moi = tao('ntv_ve_cccccc'), la = tao('khac_dddddd', p.pid);
  const ngam = process.platform === 'linux' ? spawn(process.execPath, ['-e', 'setInterval(()=>{},1e3)', '--', `--user-data-dir=${cu}`]) : null, het = ngam && new Promise((r) => ngam.on('close', r)); if (ngam) await new Promise((r) => ngam.on('spawn', r));
  await V.donHoSoCu(g); await het; assert.deepEqual([cu, dang, moi, la].map((f) => existsSync(f)), [false, true, true, true]);
});

test('hủy giữa chừng', can, async () => {
  const ac = new AbortController();
  await gia('cham', () => assert.rejects(ve({ tinHieu: ac.signal, baoKhung: (n) => { if (n === 6) ac.abort(); } }), (e) => e.huy === true)); await sach();
});

test('máy chủ riêng chỉ nhận đúng mã, đúng Host, đúng Origin', can, async () => {
  const truoc = nhatKy().length, ac = new AbortController(), chay = gia('dung', () => ve({ tinHieu: ac.signal }).catch((e) => e));
  await cho(() => nhatKy().length > truoc, 'mở trình duyệt'); const url = new URL(nhatKy().at(-1).ts.at(-1)), ma = url.searchParams.get('viec');
  assert.equal(url.hostname, '127.0.0.1'); assert.ok(ma.length >= 32);
  const goi = (d, headers, method = 'GET') => new Promise((r, h) => http.request({ host: '127.0.0.1', port: url.port, path: d, method, headers }, (s) => { s.resume(); r(s.statusCode); }).on('error', h).end());
  assert.equal(await goi('/canh.json', {}), 403); assert.equal(await goi('/canh.json', { 'x-viec': 'sai' }), 403); assert.equal(await goi('/canh.json', { 'x-viec': ma }), 200); assert.equal(await goi('/canh.json', { cookie: `a=1; ntv=${ma}` }), 200);
  assert.equal(await goi('/canh.json', { 'x-viec': ma, host: 'evil.com' }), 403); assert.equal(await goi('/xong', { 'x-viec': ma, origin: 'http://evil.com' }, 'POST'), 403);
  for (const u of ['/../server.mjs', '/%2e%2e/a', '/..%2f..%2fetc/passwd', '/C:%5Cx', '/.env']) assert.equal(await goi(u, { 'x-viec': ma }), 404, u);
  ac.abort(); assert.equal((await chay).huy, true);
  writeFileSync(path.join(GOC, 'ngoai.txt'), 'x'); if (loiTat(path.join(GOC, 'ngoai.txt'), path.join(WEB, 'lien.js'))) { assert.equal(V.tepTrong(WEB, '/lien.js'), null); }
  assert.equal(path.basename(V.tepTrong(WEB, '/ve.html')), 've.html');
});

test('tìm trình duyệt, tên card, tham số mở trình duyệt', () => {
  const co = (...ds) => (f) => ds.includes(f), env = { 'ProgramFiles(x86)': 'C:\\Program Files (x86)', ProgramFiles: 'C:\\Program Files', LOCALAPPDATA: 'C:\\Users\\a\\AppData\\Local' };
  const ed = 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe', ed2 = 'C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe', ch = 'C:\\Users\\a\\AppData\\Local\\Google\\Chrome\\Application\\chrome.exe', br = 'C:\\Program Files\\BraveSoftware\\Brave-Browser\\Application\\brave.exe';
  assert.deepEqual(V.dsTrinhDuyet({ nen: 'win32', env, co: co(ed2, ed, ch, br) }), [ed, ed2, ch, br]);
  assert.equal(V.timTrinhDuyet({ nen: 'win32', env, co: co(br) }), br); assert.equal(V.timTrinhDuyet({ nen: 'win32', env, co: () => false }), null);
  assert.equal(V.timTrinhDuyet({ nen: 'linux', env: { PATH: '.:/x', HOME: '/h' }, co: co('/x/google-chrome', '/usr/bin/microsoft-edge', './chromium') }), '/x/google-chrome');
  { const d = path.join(GOC, 'ten'); mkdirSync(d); writeFileSync(path.join(d, 'google-chrome'), ''); if (process.platform !== 'win32') { symlinkSync(path.join(d, 'google-chrome'), path.join(d, 'google-chrome-stable')); writeFileSync(path.join(d, 'chromium'), ''); assert.deepEqual(V.dsTrinhDuyet({ nen: 'linux', env: { PATH: d, HOME: '/h' }, co: (f) => f.startsWith(d) && existsSync(f) }), [path.join(d, 'google-chrome'), path.join(d, 'chromium')], 'chính hãng trước, bỏ tên trùng'); } }
  assert.deepEqual(V.dsTrinhDuyet({ nen: 'win32', env: { ...env, NTV_TRINH_DUYET: 'D:\\t.exe' }, co: co(ed) }), []);
  assert.equal(V.tenTrinhDuyet(ed), 'Microsoft Edge');
  assert.equal(V.tenCard('ANGLE (Intel, Intel(R) Iris(R) Xe Graphics (0x00009A49) Direct3D11 vs_5_0 ps_5_0, D3D11)'), 'Intel(R) Iris(R) Xe Graphics');
  assert.equal(V.tenCard('ANGLE (NVIDIA, NVIDIA GeForce RTX 4060 (0x2882) Direct3D11 vs_5_0 ps_5_0, D3D11-31.0.15.1)'), 'NVIDIA GeForce RTX 4060'); assert.equal(V.tenCard('ANGLE (AMD, AMD Radeon Graphics (radeonsi, phoenix), OpenGL 4.6)'), 'AMD Radeon Graphics (radeonsi, phoenix)');
  assert.ok(V.laPhanMem('ANGLE (Google, Vulkan 1.3.0 (SwiftShader Device (Subzero) (0x0000C0DE)), SwiftShader driver)') && V.laPhanMem('ANGLE (Microsoft, Microsoft Basic Render Driver (0x8C) Direct3D11)') && !V.laPhanMem('AMD Radeon 780M Graphics'));
  const w = V.thamSoTrinhDuyet({ tep: ed, hoSo: 'C:\\t', url: 'u', nen: 'win32', goc: false }); assert.ok(w.includes('--use-angle=d3d11') && w.includes('--edge-skip-compat-layer-relaunch') && w.includes('--headless=new') && !w.includes('--no-sandbox') && w.at(-1) === 'u');
  assert.ok(!V.thamSoTrinhDuyet({ tep: '/usr/bin/chromium', hoSo: '/t', url: 'u', nen: 'linux', goc: false }).includes('--no-sandbox'));
});

test('bộ mã hóa của card chỉ dùng khi thử thật được', can, async () => {
  assert.equal((await V.chonMaHoa({ ffmpeg: 'ffmpeg', rong: 1920, cao: 1080 }))[1], 'libx264');
  // ffmpeg giả: "mã hóa" xong nhưng tệp ra là rác, app phải bỏ qua.
  {
    const cham = path.join(GOC, 'ff_cham.mjs'), ac = new AbortController(), t0 = Date.now(); writeFileSync(cham, `#!${process.execPath}\nsetTimeout(() => {}, 20000);\n`, { mode: 0o755 }); setTimeout(() => ac.abort(), 200);
    await assert.rejects(ve({ ffmpeg: cham, rong: 3840, cao: 2160, tinHieu: ac.signal }), (e) => e.huy === true); assert.ok(Date.now() - t0 < 5000, 'hủy được lúc đang thử bộ mã hóa');
  }
  { const f = path.join(GOC, 'ff_gia.mjs'); writeFileSync(f, `#!${process.execPath}\nimport { writeFileSync } from 'node:fs'; const t = process.argv.at(-1); if (t.endsWith('.mp4')) writeFileSync(t, Buffer.alloc(5000));\n`); chmodSync(f, 0o755); assert.equal((await V.chonMaHoa({ ffmpeg: f, rong: 64, cao: 36, nen: 'win32', epThu: true }))[1], 'libx264'); }
});

/* Cả hàng đợi: cần nguon/xuat_nhanh.py vì app kiểm tệp đó trước khi chọn máy vẽ nhanh. */
const coXuat = existsSync(path.join(M.PHIM3D, 'nguon', 'xuat_nhanh.py')), hangCan = coFf && coXuat ? {} : { skip: 'thiếu ffmpeg hoặc nguon/xuat_nhanh.py' };
const viec = (h, id, ma = '# cảnh\n', them = {}) => { const v = { id, dai: 2, chat_luong: 'nhap', trang_thai: 'cho', canh_xong: true, xep_luc: 1, tao_luc: 1, nhan_vat: [], loi_thoai: [], prompt: 'x', boi_canh: 'rung', tieu_de: 'x', ...them }; mkdirSync(h.d(id), { recursive: true }); writeFileSync(h.d(id, 'canh.py'), ma); h.ds.set(id, v); return v; };
const ketThuc = async (h, v) => { h.keTiep(); await cho(() => ['xong', 'loi', 'huy'].includes(v.trang_thai) && !h.dang, `việc ${v.id}: ${v.buoc}`); return v; };
const lanDung = (h, id) => { try { return readFileSync(h.d(id, 'nhanh.log'), 'utf8').trim().split('\n').length; } catch { return 0; } };

test('hàng đợi dùng máy vẽ nhanh mặc định, bản đẹp dùng lại cảnh đã dựng', hangCan, async () => {
  const h = new HangDoi(), v = await ketThuc(h, viec(h, 'nhanh0001'));
  assert.equal(v.trang_thai, 'xong', v.loi); assert.deepEqual([v.may, v.khung, v.card, v.nhac_ve], ['NHANH', 48, 'AMD Radeon 780M Graphics', undefined]);
  assert.ok(statSync(h.d(v.id, 'phim.mp4')).size > 1000 && readFileSync(h.d(v.id, 'bia.png')).length > 60); assert.equal(lanDung(h, v.id), 1);
  const d = await ketThuc(h, viec(h, 'nhanh0002')); assert.equal(d.trang_thai, 'xong'); assert.equal(lanDung(h, d.id), 0, 'cảnh giống nhau không dựng lại');
  assert.notEqual(khoaCanh(h.d(v.id, 'canh.py'), 2), khoaCanh(h.d(v.id, 'canh.py'), 3));
  for (let i = 3; i < 8; i++) await ketThuc(h, viec(h, `nhanh000${i}`, `# cảnh ${i}\n`)); assert.ok(readdirSync(path.join(process.env.NTV_MOI_TRUONG, 'canh_nhanh')).length <= 3, 'kho cảnh có giới hạn');
});

test('máy vẽ nhanh hỏng thì nói lý do và dựng bằng Blender; lỗi trong cảnh thì không lùi', hangCan, async () => {
  const h = new HangDoi(), v = await gia('khong_webgl', () => ketThuc(h, viec(h, 'lui00001', '# lùi\n')));
  assert.equal(v.trang_thai, 'xong', v.loi); assert.equal(v.may, 'CYCLES'); assert.match(v.nhac_ve, /chuyển sang Blender.*WebGL2/);
  await assert.rejects(h.render(viec(h, 'lui00002', '# LOI\n'), { huy: false }), (e) => e.taiCanh === true && /Dòng 3/.test(e.message)); assert.ok(!existsSync(h.d('lui00002', 've.log')));
  M.datKieuVe('ky'); try { const k = await ketThuc(h, viec(h, 'lui00003')); assert.deepEqual([k.may, k.nhac_ve], ['CYCLES', undefined]); } finally { M.datKieuVe('nhanh'); }
});

test('ổ đĩa đầy thì báo rõ, không dựng lại bằng Blender', hangCan, async () => {
  const f = path.join(GOC, 'ff_day.mjs'); writeFileSync(f, `#!${process.execPath}\nlet n = 0; const het = () => { console.error('Error writing trailer: No space left on device'); process.exit(228); };\nprocess.stdin.on('data', (b) => { n += b.length; if (n >= 20000) het(); }).on('end', het);\n`, { mode: 0o755 });
  const cu = process.env.PHIM_FFMPEG; process.env.PHIM_FFMPEG = f;
  try { const h = new HangDoi(), v = await ketThuc(h, viec(h, 'diaday01', '# đầy\n')); assert.equal(v.trang_thai, 'loi'); assert.match(v.loi, /Ổ đĩa đã đầy/); assert.ok(!existsSync(h.d(v.id, 've.log'))); } finally { if (cu === undefined) delete process.env.PHIM_FFMPEG; else process.env.PHIM_FFMPEG = cu; }
});

test('xuất nét: thiếu chỗ thì báo trước khi vẽ, đủ chỗ rồi bấm Làm lại là xong; giờ còn lại không tính mấy khung đầu gửi dồn', hangCan, async () => {
  const { nhipVe, choPhim } = await import('../viec.mjs'); assert.ok(choPhim(3840, 2160, 60) >= .5 && choPhim(3840, 2160, 60) < 2 && choPhim(640, 360, 4) === .2);
  const moc = [0, 5, 10, 15, 2000, 4000].map((t, i) => [t, i + 1]); assert.equal(nhipVe(moc), null, 'chưa đủ khung thì chưa nói'); moc.push([6000, 7], [8000, 8]); assert.equal(nhipVe(moc), 2);
  const h = new HangDoi(), v = viec(h, 'xuatnet1', '# nét\n', { chat_luong: '4k' }), dem = () => (existsSync(LOG) ? nhatKy().length : 0), x = dem(), pg = process.env.NTV_DO_PHAN_GIAI; process.env.NTV_THU_TRONG_GB = '0.1'; delete process.env.NTV_DO_PHAN_GIAI;
  try { await ketThuc(h, v); } finally { process.env.NTV_DO_PHAN_GIAI = pg; delete process.env.NTV_THU_TRONG_GB; }
  assert.equal(v.trang_thai, 'loi'); assert.equal(v.ma_loi, 'het_dia'); assert.match(v.loi, /còn 0,1 GB.*0,\d GB để vẽ phim 3840x2160.*Làm lại/s); assert.equal(dem(), x, 'chưa mở trình duyệt'); assert.equal(lanDung(h, v.id), 0, 'chưa dựng cảnh');
  h.lamLai(v.id); await cho(() => v.trang_thai === 'xong', 'làm lại');
});

test('kho cảnh: tệp cụt sau khi mất điện thì dựng lại, hai lượt cùng lúc không phá nhau', hangCan, async () => {
  const h = new HangDoi(), v = viec(h, 'khocanh1', '# kho\n'), g = { canh: h.d(v.id, 'canh.py'), dai: 2, rong: 640, cao: 360 };
  const [a, b] = await Promise.all([chuanBiCanh(g), chuanBiCanh(g)]); assert.equal(a.thuMuc, b.thuMuc); assert.ok(existsSync(path.join(a.thuMuc, 'canh.bin')));
  assert.equal((await chuanBiCanh(g)).coSan, true); writeFileSync(path.join(a.thuMuc, 'canh.json'), ''); assert.equal((await chuanBiCanh(g)).coSan, false); assert.equal((await chuanBiCanh(g)).coSan, true);
});

test('hủy khi máy vẽ nhanh đang chạy thì không lùi về Blender', hangCan, async () => {
  const h = new HangDoi(), v = viec(h, 'huy000001', '# hủy\n');
  await gia('cham', async () => { h.keTiep(); await cho(() => v.khung >= 4, 'vài khung'); h.huy(v.id); await cho(() => v.trang_thai === 'huy', 'hủy'); }); assert.ok(!existsSync(h.d(v.id, 've.log')) && !existsSync(h.d(v.id, 'phim.mp4')));
});

test('xem thử của Claude dùng máy vẽ nhanh', hangCan, async () => {
  const h = new HangDoi(), v = viec(h, 'xemthu01', '# xem\n'); h.luu(v);
  const r = await hoi(process.execPath, [...VO, path.join(T, '..', 'xem_thu.mjs'), v.id, '1.5']); assert.equal(r.ma, 0, r.duoi.join('\n')); assert.match(r.ra, /CẢNH BÁO: thử nhắc/); assert.ok(readFileSync(h.d(v.id, 'xem_thu.png')).length > 100);
  await hoi(process.execPath, [...VO, path.join(T, '..', 'xem_thu.mjs'), v.id, '0.5']); assert.equal(lanDung(h, v.id), 1, 'xem giây khác không dựng lại');
  writeFileSync(h.d(v.id, 'canh.py'), '# LOI\n'); const l = await hoi(process.execPath, [...VO, path.join(T, '..', 'xem_thu.mjs'), v.id, '1']); assert.equal(l.ma, 2); assert.match(l.ra, /LỖI: Dòng 3/);
});

test('xem thử: nhiều giây một lần, lệnh trùng xếp hàng, báo giờ thật, nhắc khi xem quá nhiều bản', hangCan, async () => {
  const h = new HangDoi(), v = viec(h, 'xemthu02', '# xem nhiều\n'), xem = (...ts) => hoi(process.execPath, [...VO, path.join(T, '..', 'xem_thu.mjs'), v.id, ...ts]), K = h.d(v.id, '.xem_thu.khoa'); h.luu(v);
  const co = (f) => { const b = readFileSync(h.d(v.id, f)); return [b.readUInt32BE(16), b.readUInt32BE(20)]; };
  // hai lệnh cùng lúc: cảnh chỉ dựng một lần, cả hai đều có ảnh
  const [a, b] = await Promise.all([xem('1.5'), xem('0.5', '1')]); for (const r of [a, b]) { assert.equal(r.ma, 0, r.duoi.join('\n')); assert.match(r.ra, /GIỜ THẬT: Bắt tay \(A, B\): giây 1\.0 đến 2\.0/); }
  assert.equal(lanDung(h, v.id), 1, 'lệnh trùng không dựng đôi'); assert.ok(!existsSync(K), 'xong thì gỡ khóa');
  const r = await xem('0', '0.5', '1', '1', '1.5', '2'); assert.match(r.ra, /5 ảnh soi kỹ.*3 cột.*giây 0, 0\.5, 1, 1\.5, 2/); assert.deepEqual(co('xem_thu.png'), [3 * 640 + 12, 2 * 360 + 6]); assert.equal(lanDung(h, v.id), 1);
  for (const ts of [['1', 'x'], ['0', '1', '1.1', '1.2', '1.3', '1.4', '1.5'], ['99'], ['dai', '-1']]) assert.equal((await xem(...ts)).ma, 2, ts.join(' '));
  // lệnh trước chết ngang để lại khóa: không được chờ mãi
  const chet = spawn(process.execPath, ['-e', '']); await new Promise((x) => chet.on('close', x)); writeFileSync(K, String(chet.pid)); assert.equal((await xem('1')).ma, 0); assert.ok(!existsSync(K));
  // đếm theo bản cảnh khác nhau, xem lại cùng bản không tính
  assert.doesNotMatch((await xem('1')).ra, /bản cảnh thứ/); for (let i = 2; i <= 6; i++) { writeFileSync(h.d(v.id, 'canh.py'), `# xem nhiều ${i}\n`); const q = await xem('1'); assert.equal(/bản cảnh thứ 6/.test(q.ra), i === 6, `bản ${i}`); }
  const dai = () => JSON.parse(readFileSync(h.d(v.id, '.xem_thu.lan'), 'utf8')).dai; assert.equal(dai(), undefined); writeFileSync(h.d(v.id, 'canh.py'), '# CÓ CÚ 7\n'); const e = await xem('dai'); assert.equal(e.ma, 0, e.duoi.join('\n')); assert.equal(dai(), 7); writeFileSync(h.d(v.id, 'canh.py'), '# xem nhiều 8\n'); await xem('1'); assert.equal(dai(), 7, 'ảnh xem_dai.png vẫn là của bản 7');
});

test('Cài đặt cho biết kiểu vẽ và card, không gọi EEVEE là nhanh', hangCan, async () => {
  const t = await M.mayNhanh({ lai: true }); assert.deepEqual([t.may, t.phan_mem], ['AMD Radeon 780M Graphics', false]);
  // Trình duyệt đầu hỏng thì thử cái thứ hai, giống lúc vẽ thật.
  if (process.platform !== 'win32') {
    const bin = path.join(GOC, 'bin'), bin2 = path.join(GOC, 'bin2'), cu = { PATH: process.env.PATH, t: process.env.NTV_TRINH_DUYET }; mkdirSync(bin); mkdirSync(bin2);
    writeFileSync(path.join(bin, 'google-chrome'), '#!/bin/sh\nexit 7\n', { mode: 0o755 }); writeFileSync(path.join(bin2, 'google-chrome'), `#!/bin/sh\nexec '${process.execPath}' '${GIA}' "$@"\n`, { mode: 0o755 });
    delete process.env.NTV_TRINH_DUYET; process.env.PATH = `${bin}:${bin2}:${cu.PATH}`; // cùng tên, đứng đầu: máy thử có thể cài sẵn Chromium thật
    try { assert.equal((await M.mayNhanh({ lai: true })).may, 'AMD Radeon 780M Graphics'); } finally { process.env.PATH = cu.PATH; process.env.NTV_TRINH_DUYET = cu.t; }
  }
  const xem = async () => (await M.kiemTra()).muc.find((m) => m.ma === 'may_ve').chu; assert.match(await xem(), /máy vẽ nhanh.*AMD Radeon 780M/);
  process.env.PHIM_MAY_VE = 'EEVEE'; M.datKieuVe('ky'); try { const c = await xem(); assert.match(c, /EEVEE.*Rất chậm/); } finally { process.env.PHIM_MAY_VE = 'CYCLES'; M.datKieuVe('nhanh'); }
});
