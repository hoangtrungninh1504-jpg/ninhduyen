// Thử app thật trên máy CI: node app/test/ci/thu_may.mjs <bpy|khung|phim|eevee|chep|mo> [thư mục]
// Mọi đường dẫn tính theo chỗ đặt tệp này, nên chạy từ bản chép ở thư mục khác thì thử đúng bản chép đó.
import { spawn, spawnSync, execFileSync } from 'node:child_process';
import { copyFileSync, existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, statSync } from 'node:fs';
import { cp } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const CI = path.dirname(fileURLToPath(import.meta.url)), PHIM3D = path.resolve(CI, '../../..'), WIN = process.platform === 'win32';
const [buoc, dich] = process.argv.slice(2);
const TAM = mkdtempSync(path.join(tmpdir(), 'ntv thử '));
process.env.NTV_DU_AN ??= path.join(TAM, 'du_an');
process.env.NTV_MOI_TRUONG ??= path.join(TAM, 'moi_truong');
process.env.NTV_DO_PHAN_GIAI = '320x180x2';
const DAI = .125, KHUNG = 3;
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
  async phim() {   // đúng hàm app dùng khi dựng phim cho người xem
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
  async eevee() { console.log('Kiểu dựng app sẽ chọn trên máy này:', await thuMayVe()); },
  async chep() {   // chép như người dùng giải nén vào thư mục có dấu
    if (!dich) hong('thiếu thư mục đích');
    await cp(PHIM3D, dich, { recursive: true, filter: (f) => !['du_an', '.moi_truong', '__pycache__'].includes(path.basename(f)) });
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
