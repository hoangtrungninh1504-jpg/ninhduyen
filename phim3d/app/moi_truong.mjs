// Kiểm tra và cài những thứ app cần: Node, Claude Code, Python 3.13, bpy cùng thư viện, ffmpeg, kiểu dựng hình.
import { existsSync, mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { spawn } from 'node:child_process';
import { homedir } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { chay, hoi } from './tien_trinh.mjs';
import { timClaude } from './claude.mjs';

export const APP = path.dirname(fileURLToPath(import.meta.url));
export const PHIM3D = path.dirname(APP);
export const DU_AN = process.env.NTV_DU_AN || path.join(PHIM3D, 'du_an');
export const MOI_TRUONG = process.env.NTV_MOI_TRUONG || path.join(PHIM3D, '.moi_truong');
const WIN = process.platform === 'win32';
// Bản đóng gói có sẵn Python, bpy, ffmpeg trong bo_chay/ nên người dùng không phải cài gì.
const BO_CHAY = process.env.NTV_BO_CHAY || path.join(PHIM3D, 'bo_chay');
const PY_KEM = path.join(BO_CHAY, 'python', ...(WIN ? ['python.exe'] : ['bin', 'python3']));
const FF_KEM = path.join(BO_CHAY, 'ffmpeg');
const CONG_CU = path.join(MOI_TRUONG, 'cong_cu');
const TEP_MAY_VE = path.join(MOI_TRUONG, 'may_ve.json');
export const GOI = ['bpy==5.3.1', 'numpy', 'scipy', 'scikit-image', 'pillow'];

export const pythonMoiTruong = () => process.env.NTV_PYTHON || (existsSync(PY_KEM) ? PY_KEM : WIN ? path.join(MOI_TRUONG, 'Scripts', 'python.exe') : path.join(MOI_TRUONG, 'bin', 'python'));

export function mayVe() {
  if (['EEVEE', 'CYCLES'].includes(process.env.PHIM_MAY_VE)) return process.env.PHIM_MAY_VE;
  try { return JSON.parse(readFileSync(TEP_MAY_VE, 'utf8')).may === 'EEVEE' ? 'EEVEE' : 'CYCLES'; } catch { return null; }
}

/** Windows gọi biến là Path hoặc PATH; để cả hai thì tiến trình con nhận nhầm. */
export function themPath(env, ...thuMuc) {
  const e = { ...env }, khoa = Object.keys(e).filter((k) => k.toUpperCase() === 'PATH');
  const cu = khoa.map((k) => e[k]).find(Boolean) ?? '';
  for (const k of khoa) delete e[k];
  e.PATH = [...thuMuc, cu].filter(Boolean).join(path.delimiter);
  return e;
}

/** Môi trường cho Python dựng hình. PYTHONHASHSEED cố định: phim.py dùng hash(tên) cho nhịp xóc của xe,
 *  để ngẫu nhiên thì render tiếp sau khi gián đoạn sẽ bị giật ở chỗ nối. */
export function envDung() {
  const e = themPath(process.env, ...[FF_KEM, CONG_CU].filter((d) => existsSync(d)));
  for (const k of ['PYTHONPATH', 'PYTHONHOME', 'PYTHONSTARTUP']) delete e[k];
  return { ...e, PHIM_MAY_VE: mayVe() ?? 'CYCLES', PYTHONUTF8: '1', PYTHONIOENCODING: 'utf-8', PYTHONUNBUFFERED: '1', PYTHONHASHSEED: '0', PYTHONDONTWRITEBYTECODE: '1' };
}

/** Môi trường cho Claude: lệnh `node` xem thử phải thấy, và ảnh xem thử được phép chạy lâu. */
export function envClaude() {
  const e = themPath(process.env, path.dirname(process.execPath));
  for (const k of Object.keys(e)) if (/^(CLAUDECODE|CLAUDE_CODE_ENTRYPOINT)$/.test(k)) delete e[k];
  return { ...e, BASH_DEFAULT_TIMEOUT_MS: '900000', BASH_MAX_TIMEOUT_MS: '1200000' };
}

async function timPython() {
  const nha = homedir(), la = process.env.LOCALAPPDATA, pf = process.env.ProgramFiles;
  const ung = WIN
    ? [['py', '-3.13'], ...[la && path.join(la, 'Programs', 'Python', 'Python313', 'python.exe'), pf && path.join(pf, 'Python313', 'python.exe')].filter((f) => f && existsSync(f)).map((f) => [f]), ['python3.13'], ['python']]
    : [['python3.13'], ['/usr/local/bin/python3.13'], [path.join(nha, '.local', 'bin', 'python3.13')], ['python3']];
  for (const [lenh, ...truoc] of ung) {
    const r = await hoi(lenh, [...truoc, '-c', 'import sys;print("PY",*sys.version_info[:3])']);
    const m = r.ma === 0 && r.ra.match(/PY (\d+) (\d+) (\d+)/);
    if (m && m[1] === '3' && m[2] === '13') return { lenh, truoc, ban: `${m[1]}.${m[2]}.${m[3]}` };
  }
  return null;
}

const KIEM_GOI = 'import importlib.metadata as m\nfor g in ("bpy","numpy","scipy","scikit-image","pillow"):\n  try: print("GOI",g,m.version(g))\n  except Exception: print("GOI",g,"-")';

async function kiemClaude() {
  const c = timClaude();
  const caiDat = { ten: 'Claude Code', ma: 'claude' };
  if (!c) return { ...caiDat, tot: false, nut: { viec: 'cai', chu: 'Cài Claude Code' }, chu: 'Chưa thấy Claude Code trên máy này.', cachLam: WIN
    ? { buoc: 'Mở PowerShell (bấm phím Windows, gõ PowerShell, Enter), dán lệnh dưới rồi Enter. Cài xong gõ claude để đăng nhập, sau đó bấm Kiểm tra lại.', lenh: 'irm https://claude.ai/install.ps1 | iex' }
    : { buoc: 'Mở Terminal, dán lệnh dưới rồi Enter. Cài xong gõ claude để đăng nhập, sau đó bấm Kiểm tra lại.', lenh: 'curl -fsSL https://claude.ai/install.sh | bash' } };
  const v = await hoi(c.lenh, [...c.truoc, '--version'], { env: envClaude() });
  const ban = v.ra.match(/\d+\.\d+\.\d+/)?.[0];
  if (v.ma !== 0 || !ban) return { ...caiDat, tot: false, chu: 'Có Claude Code nhưng không chạy được.', cachLam: { buoc: 'Mở cửa sổ lệnh, chạy lệnh dưới xem báo lỗi gì, hoặc cài lại Claude Code.', lenh: 'claude --version' } };
  const s = await hoi(c.lenh, [...c.truoc, 'auth', 'status'], { env: envClaude() });
  let vao = null;
  try { vao = JSON.parse(s.ra.slice(s.ra.indexOf('{'), s.ra.lastIndexOf('}') + 1)).loggedIn; } catch { /* bản cũ không có lệnh này */ }
  if (vao === false) return { ...caiDat, tot: false, nut: { viec: 'dang-nhap', chu: 'Đăng nhập Claude' }, chu: `Đã cài bản ${ban} nhưng chưa đăng nhập.`, cachLam: { buoc: 'Mở cửa sổ lệnh, chạy lệnh dưới, đăng nhập trên trang web vừa mở, rồi quay lại bấm Kiểm tra lại.', lenh: 'claude auth login' } };
  return { ...caiDat, tot: true, chu: vao ? `Bản ${ban}, đã đăng nhập.` : `Bản ${ban}. Bản này không cho kiểm tra đăng nhập; nếu chưa đăng nhập app sẽ báo khi làm phim.` };
}

async function coFfmpeg() {
  const r = await hoi('ffmpeg', ['-version'], { env: envDung() });
  return r.ma === 0 ? (r.ra.match(/ffmpeg version (\S+)/)?.[1] ?? 'có') : null;
}

/** Danh sách mục cho màn hình Cài đặt. */
export async function kiemTra() {
  const py = pythonMoiTruong();
  const [claude, goi, ff] = await Promise.all([kiemClaude(), existsSync(py) ? hoi(py, ['-c', KIEM_GOI], { env: envDung(), hanGiay: 60 }) : null, coFfmpeg()]);
  const co = Object.fromEntries([...(goi?.ra ?? '').matchAll(/^GOI (\S+) (\S+)$/gm)].map((m) => [m[1], m[2]]));
  const thieu = GOI.filter((g) => { const [t, b] = g.split('=='); return !co[t] || co[t] === '-' || (b && co[t] !== b); });
  const python = thieu.length === 0 ? { ban: '3.13' } : await timPython();
  const node = process.versions.node, may = mayVe();
  const muc = [
    { ma: 'node', ten: 'Node.js', tot: Number(node.split('.')[0]) >= 18, chu: `Bản ${node}.` },
    claude,
    python ? { ma: 'python', ten: 'Python 3.13', tot: true, chu: python.ban === '3.13' ? 'Đã có trong bộ dựng hình.' : `Bản ${python.ban}.` }
      : { ma: 'python', ten: 'Python 3.13', tot: false, tuCai: WIN, chu: 'Chưa có đúng bản 3.13. Bộ dựng hình chỉ chạy với bản này.', cachLam: { buoc: WIN ? 'Bấm Cài đặt để app tự cài bằng winget. Không được thì tải bản 3.13 tại python.org.' : 'Cài Python 3.13 từ python.org hoặc bằng lệnh dưới, rồi bấm Kiểm tra lại.', lenh: WIN ? 'winget install -e --id Python.Python.3.13' : 'sudo apt install python3.13 python3.13-venv', link: 'https://www.python.org/downloads/' } },
    { ma: 'goi', ten: 'Bộ dựng hình Blender', tot: thieu.length === 0, tuCai: true, chu: thieu.length === 0 ? `Blender ${co.bpy} và các thư viện đã sẵn sàng.` : existsSync(py) ? `Còn thiếu: ${thieu.map((g) => g.split('==')[0]).join(', ')}. Bấm Cài đặt để tải thêm.` : 'Chưa cài. Bấm Cài đặt để tải, khoảng 250 đến 450 MB, chỉ một lần.' },
    { ma: 'ffmpeg', ten: 'Ghép video (ffmpeg)', tot: !!ff, tuCai: true, chu: ff ? 'Đã sẵn sàng.' : 'Chưa có. Bấm Cài đặt để app tải bản dùng riêng.' },
    { ma: 'may_ve', ten: 'Kiểu dựng hình', tot: !!may, tuCai: true, chu: may === 'EEVEE' ? 'Đang dùng EEVEE: dựng bằng card đồ họa, nhanh.' : may === 'CYCLES' ? 'Đang dùng CYCLES: dựng bằng bộ xử lý (CPU), chậm hơn EEVEE nhưng máy nào cũng chạy.' : 'Chưa thử card đồ họa. Bấm Cài đặt để app thử một lần.' },
  ];
  return { muc, san: muc.every((m) => m.tot), may, win: WIN };
}

/** Cài mọi mục tự cài được. bao({buoc, phan, chu}) để hiện tiến độ; phan 0..1 hoặc null khi không đo được. */
export async function caiDat(bao, giuViec) {
  const goi = async (lenh, ts, tc = {}) => {
    const t = chay(lenh, ts, tc); giuViec(t);
    return t.xong;
  };
  const loi = (chu, kq) => new Error(chu + (kq?.duoi?.length ? `\nChi tiết: ${kq.duoi.slice(-4).join(' | ')}` : kq?.loi ? `\nChi tiết: ${kq.loi}` : ''));
  const py = pythonMoiTruong();
  mkdirSync(MOI_TRUONG, { recursive: true });
  bao({ buoc: 'Tìm Python 3.13', phan: null });
  if (!existsSync(py) || (await hoi(py, ['-c', 'import sys;sys.exit(sys.version_info[:2]!=(3,13))'])).ma !== 0) {
    let p = await timPython();
    if (!p && WIN) {
      bao({ buoc: 'Đang cài Python 3.13 bằng winget', phan: null });
      const r = await goi('winget', ['install', '-e', '--id', 'Python.Python.3.13', '--scope', 'user', '--accept-source-agreements', '--accept-package-agreements', '--disable-interactivity']);
      p = await timPython();
      if (!p) throw loi('Không tự cài được Python 3.13. Tải bản 3.13 tại python.org, cài xong bấm Cài đặt lại.', r);
    }
    if (!p) throw new Error('Máy chưa có Python 3.13. Cài theo hướng dẫn ở mục Python 3.13 rồi bấm Cài đặt lại.');
    bao({ buoc: 'Tạo thư mục riêng cho bộ dựng hình', phan: null });
    const r = await goi(p.lenh, [...p.truoc, '-m', 'venv', MOI_TRUONG]);
    if (r.ma !== 0) throw loi('Không tạo được môi trường Python.', r);
  }
  const pip = async (nhan, ds) => {
    let tong = 0;
    const r = await goi(py, ['-m', 'pip', 'install', '--disable-pip-version-check', '--no-input', '--progress-bar', 'raw', ...ds], {
      env: envDung(),
      dong: (d) => {
        const tai = d.match(/^\s*Downloading (\S+?)-\d\S* \(([\d.]+ \w+)\)/), tien = d.match(/^Progress (\d+) of (\d+)/);
        if (tai) bao({ buoc: nhan, chu: `Đang tải ${tai[1]} (${tai[2]})`, phan: 0 });
        else if (tien && +tien[2]) { const p = Math.floor((+tien[1] / +tien[2]) * 100); if (p !== tong) { tong = p; bao({ buoc: nhan, phan: p / 100 }); } }
        else if (d.startsWith('Installing collected')) bao({ buoc: nhan, chu: 'Đã tải xong, đang giải nén vào máy', phan: null });
      },
    });
    if (r.ma !== 0) throw loi('Tải thư viện không thành công. Kiểm tra mạng và dung lượng đĩa (cần khoảng 3 GB) rồi bấm Cài đặt lại.', r);
  };
  const duGoi = (await hoi(py, ['-c', KIEM_GOI], { env: envDung(), hanGiay: 60 })).ra, thieu = GOI.some((g) => { const [t, b] = g.split('=='); return !new RegExp(`^GOI ${t} ${b ?? '\\d'}`, 'm').test(duGoi); });
  if (thieu) bao({ buoc: 'Cài bộ dựng hình Blender', chu: 'Bước này lâu nhất, khoảng 250 đến 450 MB.', phan: null });
  if (thieu) await pip('Cài bộ dựng hình Blender', GOI);
  bao({ buoc: 'Mở thử bộ dựng hình', phan: null });
  const thu = await goi(py, ['-c', 'import bpy;print("BPY_DUOC")'], { env: envDung(), hanGiay: 180 });
  if (thu.ma !== 0) throw loi(WIN ? 'Đã tải Blender nhưng không mở được. Thường do thiếu Microsoft Visual C++ Redistributable: tải tại https://aka.ms/vs/17/release/vc_redist.x64.exe, cài xong bấm Cài đặt lại.' : 'Đã tải Blender nhưng không mở được.', thu);
  if (!(await coFfmpeg())) {
    bao({ buoc: 'Cài phần ghép video', phan: null });
    await pip('Cài phần ghép video', ['imageio-ffmpeg']);
    mkdirSync(CONG_CU, { recursive: true });
    const dich = path.join(CONG_CU, WIN ? 'ffmpeg.exe' : 'ffmpeg');
    const r = await goi(py, ['-c', 'import sys,shutil,os,imageio_ffmpeg as f\nshutil.copyfile(f.get_ffmpeg_exe(),sys.argv[1]);os.chmod(sys.argv[1],0o755)', dich], { env: envDung() });
    if (r.ma !== 0 || !(await coFfmpeg())) throw loi('Không cài được ffmpeg.', r);
  }
  if (!mayVe()) {
    bao({ buoc: 'Thử dựng hình bằng card đồ họa', phan: null });
    await thuMayVe(goi);
  }
  bao({ buoc: 'Xong', phan: 1 });
}

/** EEVEE có thể làm sập cả tiến trình khi thiếu card đồ họa nên phải thử ở tiến trình con. */
export async function thuMayVe(goi = (l, t, c) => chay(l, t, c).xong) {
  const anh = path.join(MOI_TRUONG, 'thu_eevee.png');
  let duoc = false;
  const r = await goi(pythonMoiTruong(), [path.join(APP, 'thu_eevee.py'), anh], { env: { ...envDung(), PHIM_MAY_VE: 'EEVEE' }, hanGiay: 240, dong: (d) => { if (d.trim() === 'EEVEE_DUOC') duoc = true; } });
  rmSync(anh, { force: true });
  mkdirSync(MOI_TRUONG, { recursive: true });
  const may = duoc && r.ma === 0 ? 'EEVEE' : 'CYCLES';
  writeFileSync(TEP_MAY_VE, JSON.stringify({ may, luc: new Date().toISOString() }));
  return may;
}

/** Mở một cửa sổ lệnh thật để người dùng thấy và tự làm: cài bằng bộ cài chính thức, hoặc đăng nhập trong trình duyệt. */
export function moCuaSoClaude(viec) {
  let lenh;
  if (viec === 'cai') lenh = WIN ? ['powershell.exe', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-NoExit', '-Command', 'irm https://claude.ai/install.ps1 | iex'] : ['bash', '-c', 'curl -fsSL https://claude.ai/install.sh | bash; echo; read -p "Xong. Nhấn Enter để đóng."'];
  else {
    const c = timClaude();
    if (!c) throw new Error('Chưa cài Claude Code.');
    lenh = [c.lenh, ...c.truoc, 'auth', 'login'];
  }
  // detached trên Windows cho tiến trình một cửa sổ lệnh riêng.
  const [l, ...ts] = WIN ? lenh : ['x-terminal-emulator', '-e', ...lenh];
  return new Promise((xong, hong) => {
    const con = spawn(l, ts, { cwd: homedir(), env: envClaude(), detached: true, stdio: 'ignore', windowsHide: false });
    con.once('error', () => hong(new Error('Không mở được cửa sổ lệnh. Hãy làm theo lệnh ghi bên dưới.')));
    con.once('spawn', () => { con.unref(); xong(); });
  });
}
