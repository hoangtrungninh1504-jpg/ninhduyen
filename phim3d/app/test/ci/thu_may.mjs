// Thử app thật trên máy CI: node app/test/ci/thu_may.mjs <bpy|khung|phim|nhanh|tu_tao|am_thanh|eevee|chep|mo> [thư mục]
// Mọi đường dẫn tính theo chỗ đặt tệp này, nên chạy từ bản chép ở thư mục khác thì thử đúng bản chép đó.
import { spawn, spawnSync, execFileSync } from 'node:child_process';
import { copyFileSync, existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, statSync, writeFileSync } from 'node:fs';
import { cp } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const CI = path.dirname(fileURLToPath(import.meta.url)), PHIM3D = path.resolve(CI, '../../..'), WIN = process.platform === 'win32';
const [buoc, dich] = process.argv.slice(2);
const TAM = mkdtempSync(path.join(tmpdir(), 'ntv thử '));
process.env.NTV_DU_AN ??= path.join(TAM, 'du_an');
process.env.NTV_TU_TAO ??= path.join(TAM, 'tu_tao');
process.env.NTV_KHO_AM ??= path.join(TAM, 'kho_am');
process.env.NTV_MOI_TRUONG ??= path.join(TAM, 'moi_truong');
process.env.NTV_DO_PHAN_GIAI = '320x180x2';
const DAI = .125, KHUNG = 3;
if (buoc === 'am_thanh') process.env.NTV_CLAUDE = path.join(CI, 'claude_am.mjs');
const { pythonMoiTruong, envDung, thuMayVe } = await import('../../moi_truong.mjs');

const hong = (s) => { console.error(`\n===== HỎNG: ${buoc} =====\n${s}\nnode: ${process.execPath}\npython: ${pythonMoiTruong()}\nthư mục app: ${PHIM3D}`); if (process.env.GITHUB_ACTIONS) console.log(`::error title=NTV ${buoc}::${String(s).split('\n').join('%0A')}`); process.exit(1); };
const python = (...ts) => { const r = spawnSync(pythonMoiTruong(), ts, { env: envDung(), cwd: TAM, stdio: 'inherit', timeout: 900000 }); if (r.status !== 0) hong(`python thoát mã ${r.status} ${r.status > 255 ? `(0x${r.status.toString(16)})` : ''} ${r.signal ?? ''} ${r.error?.message ?? ''}`); };
const laPng = (f) => { const b = readFileSync(f); return b.length > 5000 && b.readUInt32BE(16) === 320 && b.readUInt32BE(20) === 180; };
const laMp4 = (f) => { const b = readFileSync(f); return b.length > 2000 && b.toString('latin1', 4, 8) === 'ftyp' && b.includes('moov'); };
const giu = (f, ten) => { if (!dich) return; mkdirSync(dich, { recursive: true }); copyFileSync(f, path.join(dich, ten)); };

const VIEC = {
  bpy() {
    python('-c', 'import sys; print("Python", sys.version, sys.executable, flush=True); import bpy, numpy, scipy, skimage, PIL; print("bpy", bpy.app.version_string)');
  },
  khung() {   // gọi thẳng chay_canh.py để nhật ký Blender hiện đủ
    const canh = path.join(TAM, 'canh.py'); copyFileSync(path.join(CI, 'canh_thu.py'), canh);
    python(path.join(PHIM3D, 'app', 'chay_canh.py'), 'xuat', canh, '320', '180', '2', String(DAI));
    const f = path.join(TAM, 'phim', 'f_0001.png');
    if (!existsSync(f) || !laPng(f)) hong('f_0001.png không phải ảnh 320x180 hợp lệ');
    giu(f, 'khung.png');
  },
  async phim() {   // đường lùi bằng Blender, đúng hàm app dùng
    process.env.NTV_KIEU_VE = 'ky';
    const { HangDoi } = await import('../../viec.mjs');
    const h = new HangDoi(), v = { id: 'thumayci01', dai: DAI, chat_luong: 'nhap' };
    mkdirSync(h.d(v.id), { recursive: true }); copyFileSync(path.join(CI, 'canh_thu.py'), h.d(v.id, 'canh.py'));
    const t0 = Date.now();
    try { await h.render(v, {}); } catch (e) { hong(e.stack); }
    const mp4 = h.d(v.id, 'phim.mp4');
    if (v.khung !== KHUNG) hong(`cần ${KHUNG} khung, có ${v.khung}`);
    if (!laPng(h.d(v.id, 'bia.png')) || !laMp4(mp4)) hong('ảnh bìa hoặc phim.mp4 không hợp lệ');
    giu(h.d(v.id, 'bia.png'), 'bia.png'); giu(mp4, 'phim.mp4');
    console.log(`Phim ${statSync(mp4).size} byte, ${v.khung} khung, ${v.may}, ${((Date.now() - t0) / 1000).toFixed(1)} giây`);
  },
  async nhanh() {   // máy vẽ nhanh thật: trình duyệt của máy (máy CI không có card nên nó vẽ bằng phần mềm), không được lùi về Blender
    process.env.NTV_KIEU_VE = 'nhanh';
    const { mayNhanh, thieuNhanh, timFfmpeg } = await import('../../moi_truong.mjs'), { hoi, heThong } = await import('../../tien_trinh.mjs'); if (thieuNhanh()) hong(thieuNhanh());
    const hoSo = () => readdirSync(tmpdir()).filter((t) => t.startsWith('ntv_ve_')), cu = new Set(hoSo());
    const may = await mayNhanh({ lai: true }); console.log('Trình duyệt và card:', JSON.stringify(may)); if (may.loi) hong(may.loi);
    const { HangDoi } = await import('../../viec.mjs'), h = new HangDoi(), dai = 1, tong = dai * 24, v = { id: 'thumayci02', dai, chat_luong: 'nhap' };
    mkdirSync(h.d(v.id), { recursive: true });
    const n = 12000, wav = Buffer.alloc(44 + n * 2); wav.write('RIFF', 0); wav.writeUInt32LE(36 + n * 2, 4); wav.write('WAVEfmt ', 8); wav.writeUInt32LE(16, 16); wav.writeUInt16LE(1, 20); wav.writeUInt16LE(1, 22); wav.writeUInt32LE(24000, 24); wav.writeUInt32LE(48000, 28); wav.writeUInt16LE(2, 32); wav.writeUInt16LE(16, 34); wav.write('data', 36); wav.writeUInt32LE(n * 2, 40);
    for (let i = 0; i < n; i++) wav.writeInt16LE(Math.round(9000 * Math.sin(i * .115)), 44 + i * 2);
    writeFileSync(h.d(v.id, 'giong_1.wav'), wav);
    writeFileSync(h.d(v.id, 'canh.py'), readFileSync(path.join(CI, 'canh_thu.py'), 'utf8').replaceAll('.125', String(dai)).replace("    ho.cam_xuc(0, 'cuoi')", "    ho.cam_xuc(0, 'cuoi')\n    ho.noi_theo_tieng(.25, 'giong_1.wav')"));
    const t0 = Date.now(); try { await h.render(v, {}); } catch (e) { hong(e.stack); }
    if (v.may !== 'NHANH') hong(v.nhac_ve);
    const mp4 = h.d(v.id, 'phim.mp4'), bia = h.d(v.id, 'bia.png'); if (v.khung !== tong || !laMp4(mp4) || !laPng(bia)) hong(`phim hoặc ảnh bìa không hợp lệ, ${v.khung}/${tong} khung`);
    giu(bia, 'nhanh.png'); giu(mp4, 'nhanh.mp4'); console.log(`${v.khung} khung, ${v.card}, ${((Date.now() - t0) / 1000).toFixed(1)} giây`, JSON.stringify(v.do_ve));
    // Đọc lại phim: đủ khung, có tiếng, hình có sáng tối thật và có chuyển động.
    const tho = path.join(TAM, 'tho.gray'), r = await hoi(timFfmpeg(), ['-y', '-nostdin', '-loglevel', 'error', '-i', mp4, '-map', '0:v', '-pix_fmt', 'gray', '-f', 'rawvideo', tho, '-map', '0:a', '-f', 'null', '-'], { hanGiay: 60 });
    if (r.ma !== 0) hong(`không đọc lại được phim: ${r.duoi.join(' ')}`);
    const b = readFileSync(tho), co = 320 * 180; if (b.length !== co * tong) hong(`phim có ${b.length / co} khung, cần ${tong}`);
    for (let k = 0; k < tong; k += 6) { let t = 0, t2 = 0; for (let i = k * co; i < (k + 1) * co; i++) { t += b[i]; t2 += b[i] ** 2; } const tb = t / co, lech = Math.sqrt(t2 / co - tb ** 2); console.log(`khung ${k}: sáng ${tb.toFixed(0)}, lệch ${lech.toFixed(0)}`); if (tb < 30 || tb > 235 || lech < 15) hong(`khung ${k} gần như một màu`); }
    let khac = 0; for (let i = 0; i < co; i++) khac += Math.abs(b[i] - b[(tong - 1) * co + i]); if (khac / co < 2) hong('hình đứng yên');
    // Không để lại hồ sơ tạm hay trình duyệt chạy ngầm.
    const sot = hoSo().filter((t) => !cu.has(t)); if (sot.length) hong(`còn sót hồ sơ trình duyệt: ${sot.join(', ')}`);
    if (WIN) { const c = await hoi(heThong('WindowsPowerShell', 'v1.0', 'powershell.exe'), ['-NoProfile', '-NonInteractive', '-Command', "@(Get-CimInstance Win32_Process | Where-Object { $_.ProcessId -ne $PID -and $_.CommandLine -like '*ntv_ve_*' }).Count"], { hanGiay: 60 }); if (c.ma !== 0 || c.ra.trim() !== '0') hong(`còn tiến trình trình duyệt chạy ngầm: ${c.ra} ${c.duoi.join(' ')}`); }
  },
  async tu_tao() {   // tạo thật mỗi loại một món qua Xuong.luu, rồi một phim ngắn có một nhân vật và một bối cảnh; không được lùi về Blender
    process.env.NTV_KIEU_VE = 'nhanh';
    const { thieuNhanh, timFfmpeg } = await import('../../moi_truong.mjs'), { hoi } = await import('../../tien_trinh.mjs'); if (thieuNhanh()) hong(thieuNhanh());
    const { BANG, Xuong } = await import('../../tu_tao.mjs'), { HangDoi } = await import('../../viec.mjs');
    const x = new Xuong(), mon = {}; let so = 0; const giay = (t) => ((Date.now() - t) / 1000).toFixed(1);
    const nhin = async (f, rong, cao, khung, ten) => {   // hình đủ khung và có sáng tối thật
      const tho = path.join(TAM, 'tho.gray'), r = await hoi(timFfmpeg(), ['-y', '-nostdin', '-loglevel', 'error', '-i', f, '-map', '0:v', '-pix_fmt', 'gray', '-f', 'rawvideo', tho], { hanGiay: 60 });
      if (r.ma !== 0) hong(`${ten}: không đọc được: ${r.duoi.join(' ')}`);
      const b = readFileSync(tho), co = rong * cao; if (b.length !== co * khung) hong(`${ten}: có ${b.length / co} khung cỡ ${rong}x${cao}, cần ${khung}`);
      for (const k of new Set([0, khung - 1])) { let t = 0, t2 = 0; for (let i = k * co; i < (k + 1) * co; i++) { t += b[i]; t2 += b[i] ** 2; } const tb = t / co, lech = Math.sqrt(t2 / co - tb ** 2); console.log(`${ten}, khung ${k}: sáng ${tb.toFixed(0)}, lệch ${lech.toFixed(0)}`); if (tb < 15 || tb > 240 || lech < 10) hong(`${ten}: khung ${k} gần như một màu`); }
    };
    for (const [nhom, loai, l] of Object.entries(BANG).flatMap(([n, b]) => Object.entries(b.loai).map((x) => [n, ...x]))) {
      const m = l.mau_san[0], t0 = Date.now(); let ma;
      try { ma = (await x.luu({ nhom, loai, ten: `${m.ten} ${loai}`, tinh: 'thử máy', gia_tri: m.gia_tri })).ma; } catch (e) { hong(`${m.ten}: ${e.stack}`); }
      mon[nhom] ??= ma; so++; const anh = x.d(ma, 'anh.png'); giu(anh, `tu_tao_${loai}.png`);
      if (readFileSync(anh).readUInt32BE(16) !== 1280) hong(`${m.ten}: ảnh không rộng 1280, app đã lùi về Blender (xem dòng "Máy vẽ nhanh lỗi" ở trên)`);
      await nhin(anh, 1280, 720, 1, m.ten); console.log(`Đã tạo ${m.ten} (${loai}, ${ma}) trong ${giay(t0)} giây`);
    }
    if (new Xuong().danhSach().filter((c) => c.anh).length !== so) hong('mở lại app không thấy đủ các món vừa lưu');
    const h = new HangDoi(); h.keTiep = () => {};   // không gọi Claude: tự viết cảnh thay
    const v = h.tao({ prompt: 'Thử món tự tạo', boi_canh: mon.boi_canh, chat_luong: 'nhap', dai: 2, nhan_vat: [{ ten: mon.nhan_vat }], loi_thoai: [] });
    v.dai = 1; h.luu(v);
    writeFileSync(h.d(v.id, 'canh.py'), readFileSync(path.join(CI, 'canh_thu.py'), 'utf8').replaceAll('.125', '1').replace("Phim('rung'", `Phim('${mon.boi_canh}'`).replace("p.them('ho'", `p.them('${mon.nhan_vat}'`));
    for (const ma of Object.values(mon)) x.xoa(ma);   // phim giữ bản chép công thức nên vẫn phải dựng được
    const t0 = Date.now(); try { await h.render(v, {}); } catch (e) { hong(e.stack); }
    if (v.may !== 'NHANH') hong(v.nhac_ve);
    giu(h.d(v.id, 'bia.png'), 'tu_tao_phim.png'); giu(h.d(v.id, 'phim.mp4'), 'tu_tao_phim.mp4');
    await nhin(h.d(v.id, 'phim.mp4'), 320, 180, 24, 'phim'); console.log(`${v.khung} khung trong ${giay(t0)} giây, ${v.card}`);
  },
  async am_thanh() {   // tạo âm, nhập mp3, đọc tiếng Việt, rồi làm phim có đủ thứ tiếng qua hàng đợi, vẽ bằng cả hai cách
    const { thieuNhanh, timFfmpeg } = await import('../../moi_truong.mjs'), { hoi } = await import('../../tien_trinh.mjs'), { KhoAm, docWav, kiemGiong } = await import('../../am_thanh.mjs'), { HangDoi } = await import('../../viec.mjs');
    const ff = async (...ts) => { const r = await hoi(timFfmpeg(), ['-y', '-nostdin', '-loglevel', 'error', ...ts], { hanGiay: 60 }); if (r.ma !== 0) hong(`ffmpeg: ${r.loi ?? r.duoi.join(' ')}`); };
    const giay = (t) => ((Date.now() - t) / 1000).toFixed(1), HZ = 48000;
    /** Trung bình hai kênh ở 48 kHz của phần tiếng trong tệp, kèm đỉnh cao nhất của từng kênh. */
    const nghe = async (f) => { const tho = path.join(TAM, 'tho.f32'); await ff('-i', f, '-map', '0:a:0', '-ac', '2', '-ar', String(HZ), '-f', 'f32le', tho); const b = readFileSync(tho), n = b.length >> 3, x = new Float32Array(n); x.dinh = 0; for (let i = 0; i < n; i++) { const p = b.readFloatLE(i * 8), q = b.readFloatLE(i * 8 + 4); x[i] = (p + q) / 2; x.dinh = Math.max(x.dinh, Math.abs(p), Math.abs(q)); } return x; };
    const to = (x, a = 0, b = x.length) => { let t = 0; for (let i = a; i < b; i++) t += x[i] ** 2; return Math.sqrt(t / Math.max(1, b - a)); };
    /** Biên độ của một tần số trong từng đoạn 20 phần nghìn giây. */
    const tanSo = (x, f) => { const n = HZ / 50, k = 2 * Math.cos(2 * Math.PI * f / HZ), ra = []; for (let i = 0; i + n <= x.length; i += n) { let a = 0, b = 0; for (let j = 0; j < n; j++) { const w = x[i + j] * (.5 - .5 * Math.cos(2 * Math.PI * j / n)), c = w + k * a - b; b = a; a = c; } ra.push(Math.sqrt(Math.max(0, a * a + b * b - k * a * b)) * 4 / n); } return ra; };
    const kho = new KhoAm(); let t0 = Date.now();
    // 1. Tạo âm từ công thức
    const coi = await kho.luu({ loai: 'tieng_dong', gia_tri: { kieu: 'coi_tau' }, ten: 'Còi tàu của tớ' }).catch((e) => hong(`tạo âm: ${e.stack}`)), x = await nghe(kho.d(coi.ma, 'am.wav'));
    if (coi.dai < .3 || to(x) < .02) hong(`âm tạo ra không có tiếng: ${coi.dai} giây, ${to(x)}`); console.log(`Tạo "${coi.ten}" ${coi.dai} giây, mất ${giay(t0)} giây`); giu(kho.d(coi.ma, 'am.wav'), 'am_tao.wav');
    // 2. Nhập tệp mp3 từ ngoài: hai tiếng tít 3300 Hz
    const mp3 = path.join(TAM, 'Kèn của bé.mp3'); await ff('-f', 'lavfi', '-i', 'sine=frequency=3300:duration=0.4:sample_rate=44100', '-c:a', 'libmp3lame', mp3);
    const { createReadStream } = await import('node:fs'), ken = await kho.nhap(createReadStream(mp3), { ten: 'Kèn của bé.mp3' }).catch((e) => hong(`nhập mp3: ${e.stack}`)), w = docWav(kho.d(ken.ma, 'am.wav'));
    if (ken.ten !== 'Kèn của bé' || w.hz !== HZ || w.kenh !== 2 || w.bit !== 16 || Math.abs(ken.dai - .4) > .1) hong(`nhập mp3 sai: ${JSON.stringify([ken, w])}`); console.log(`Nhập "${ken.ten}" ${ken.dai} giây`);
    // 3. Đọc một câu tiếng Việt
    const g = await kiemGiong(); if (!g.co) hong(`không có giọng đọc: ${g.ly_do}`);
    const noi = path.join(TAM, 'câu nói.wav'); t0 = Date.now();
    python('-c', 'import os, sys; os.environ["NTV_KHO_DEM"] = "tat"; sys.path.insert(0, sys.argv[1]); import giong_noi as g; print("Giọng ở", g._thu_muc(), "\\n", "Đọc", round(g.noi("Chào bé, hôm nay trời đẹp quá!", giong="nu", ra=sys.argv[2]), 2), "giây")', path.join(PHIM3D, 'nguon'), noi);
    const y = await nghe(noi); if (y.length < HZ || y.length > 5 * HZ || to(y) < .02) hong(`câu đọc không ổn: ${(y.length / HZ).toFixed(2)} giây, ${to(y)}`); console.log(`Đọc câu tiếng Việt mất ${giay(t0)} giây`); giu(noi, 'giong_doc.wav');
    // 4. Phim qua hàng đợi, đúng đường người dùng đi
    const h = new HangDoi(), lam = async (kieu, cl) => {
      process.env.NTV_KIEU_VE = kieu; process.env.NTV_DO_PHAN_GIAI = kieu === 'ky' ? '96x54x1' : cl ?? '320x180x2'; t0 = Date.now();
      const v = h.tao({ prompt: 'Hổ và Lam Lam chào nhau trong rừng, có nhạc vui, giữa chừng có tiếng Kèn của bé rồi một tiếng chuông lạ.', boi_canh: 'rung', chat_luong: 'nhap', dai: 4, nhan_vat: [{ ten: 'ho' }, { ten: 'lam_lam' }], loi_thoai: [{ ai: 'ho', loi: 'Chào bé Lam Lam!' }, { ai: 'lam_lam', loi: 'Chào bác Hổ ạ!' }], am_thanh: { giong: true, tu_dong: true, chon: [] } });
      while (!['xong', 'loi'].includes(v.trang_thai)) await new Promise((r) => setTimeout(r, 200));
      if (v.trang_thai !== 'xong') hong(`${kieu}: ${v.loi}`); if ((v.may === 'NHANH') !== (kieu === 'nhanh')) hong(v.nhac_ve); if (v.nhac_am) hong(v.nhac_am);
      const f = h.d(v.id, 'phim.mp4'), a = await nghe(f), dai = a.length / HZ, tho = path.join(TAM, 'tho.gray'); await ff('-i', f, '-map', '0:v:0', '-vf', 'scale=16:16', '-pix_fmt', 'gray', '-f', 'rawvideo', tho); const khung = statSync(tho).size / 256;
      if (khung !== 96 || Math.abs(dai - 4) > .06) hong(`${kieu}: phim có ${khung} khung hình, tiếng dài ${dai.toFixed(3)} giây, cần 96 khung và 4 giây`);
      // Hai tiếng làm mốc phải nổi lên đúng giây đặt trong cảnh.
      for (const [ten, f0, luc] of [['Kèn của bé', 3300, 1.62], ['chuông lạ', 5200, 3.55]]) { const m = tanSo(a, f0), dinh = Math.max(...m), dau = m.findIndex((q) => q > dinh * .5) / 50, nen = [...m].sort((p, q) => p - q)[m.length >> 1]; console.log(`${kieu}: ${ten} vang lên ở giây ${dau.toFixed(2)}, cần ${luc}; to gấp ${(dinh / nen).toFixed(0)} lần lúc khác`); if (Math.abs(dau - luc) > .05 || dinh < nen * 8) hong(`${kieu}: ${ten} không đúng chỗ`); }
      // Lúc nói phải to hơn hẳn lúc chỉ có nhạc và tiếng nền.
      const l = (p, q) => 20 * Math.log10(to(a, p * HZ | 0, q * HZ | 0)), tong = [[.35, 1.1], [2.25, 3]].map(([p, q]) => l(p, q)), nen = l(1.42, 1.58); console.log(`${kieu}: lúc nói ${tong.map((q) => q.toFixed(1)).join(' và ')} dB, lúc chỉ có nhạc nền ${nen.toFixed(1)} dB`); if (Math.min(...tong) < nen + 3) hong(`${kieu}: lời nói không nổi trên nhạc`);
      if (a.dinh > .99) hong(`${kieu}: tiếng bị vỡ`);
      giu(f, `co_tieng_${kieu}.mp4`); console.log(`${kieu}: xong trong ${giay(t0)} giây, đỉnh ${a.dinh.toFixed(2)}, ${f}`); return v;
    };
    if (thieuNhanh()) hong(thieuNhanh()); await lam('nhanh', process.env.NTV_THU_CO); await lam('ky');
  },
  async eevee() { console.log('Kiểu dựng app sẽ chọn trên máy này:', await thuMayVe()); },
  async chep() {   // chép như người dùng giải nén vào thư mục có dấu
    if (!dich) hong('thiếu thư mục đích');
    await cp(PHIM3D, dich, { recursive: true, filter: (f) => !['du_an', 'tu_tao', 'kho_am', '.moi_truong', '__pycache__'].includes(path.basename(f)) });
    console.log('Đã chép vào', dich, readdirSync(dich).join(' '));
  },
  async mo() {
    const U = 'http://127.0.0.1:4173/api/song';
    if (await fetch(U).then(() => true, () => false)) hong('cổng 4173 đã có chương trình khác dùng');
    const [l, t] = WIN ? ['cmd.exe', ['/d', '/c', path.join(PHIM3D, 'NTVRenderVideoGame.bat')]] : ['sh', [path.join(PHIM3D, 'app', 'chay.sh')]];
    let nk = '', thoat = null;
    const con = spawn(l, t, { cwd: tmpdir(), env: { ...process.env, NTV_KHONG_MO: '1' }, stdio: ['ignore', 'pipe', 'pipe'], detached: !WIN });
    for (const s of [con.stdout, con.stderr]) s.on('data', (b) => { nk += b; });
    con.on('error', (e) => { thoat = e.message; }).on('exit', (m) => { thoat = `mã ${m}`; });
    let song = null;
    for (let i = 0; i < 60 && !song && thoat === null; i++) {
      await new Promise((r) => setTimeout(r, 500));
      song = await fetch(U, { signal: AbortSignal.timeout(2000) }).then((r) => r.json()).catch(() => null);
    }
    const trang = song && await fetch('http://127.0.0.1:4173/').then((r) => r.status).catch((e) => e.message);
    try { if (WIN) execFileSync('taskkill', ['/pid', String(con.pid), '/T', '/F']); else process.kill(-con.pid); } catch { /* đã thoát */ }
    if (song?.app !== 'ntv-render-video-game' || trang !== 200) hong(`App không trả lời đúng. api: ${JSON.stringify(song)}, trang: ${trang}, tiến trình: ${thoat ?? 'còn chạy'}\n--- cửa sổ app ---\n${nk}`);
    console.log(nk.trim(), '\nApp trả lời:', JSON.stringify(song), 'trang chính:', trang);
  },
};
if (!VIEC[buoc]) hong(`Bước lạ. Chọn: ${Object.keys(VIEC).join(', ')}`);
await VIEC[buoc]();
console.log(`ĐẠT: ${buoc}`);
process.exit(0);
