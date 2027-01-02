// Kiểm tra và cài những thứ app cần: Node, Claude Code, Python 3.13, bpy cùng thư viện, ffmpeg, kiểu dựng hình.
import { createHash } from 'node:crypto';
import { closeSync, existsSync, mkdirSync, mkdtempSync, openSync, readFileSync, readdirSync, rmSync, statSync, writeFileSync, writeSync } from 'node:fs';
import { spawn } from 'node:child_process';
import { homedir } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { chay, doiTen, heThong, hoi } from './tien_trinh.mjs';
import { timClaude } from './claude.mjs';
import { canTrong } from './o_dia.mjs';
import { ghiBen } from './ben_vung.mjs';
import { WEB3D, dsTrinhDuyet, tenTrinhDuyet, thuTrinhDuyet, timTrinhDuyet } from './ve_nhanh.mjs';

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
const TEP_CAI_DO = path.join(MOI_TRUONG, 'cai_do.txt'); // có tệp này là bộ dựng hình đang cài dở, hoặc cài xong mà chưa mở được
const TEP_MAY_VE = path.join(MOI_TRUONG, 'may_ve.json');
const TEP_CAI_DAT = path.join(MOI_TRUONG, 'cai_dat.json'), TEP_MAY_NHANH = path.join(MOI_TRUONG, 'may_nhanh.json');
export const GOI = ['bpy==5.3.1', 'numpy', 'scipy', 'scikit-image', 'pillow'];

// Giọng đọc tiếng Việt: bản đầy đủ có sẵn trong bo_chay/, bản nhẹ tải về .moi_truong/ khi bấm Cài đặt.
const GIONG_TAI = path.join(MOI_TRUONG, 'giong'), GIONG_ANH_TAI = path.join(MOI_TRUONG, 'giong_anh'), HE_GIONG = WIN ? 'windows' : process.platform === 'linux' && process.arch === 'x64' ? 'linux' : null;
/** Tệp bộ giọng phải có, dùng chung với giong_noi.py. */
const GIONG_CAN = (() => { try { const c = JSON.parse(readFileSync(path.join(PHIM3D, 'nguon', 'giong_can.json'), 'utf8')); const chung = [...c[WIN ? 'windows' : 'linux'], ...c.chung]; return { vi: chung, en: [...chung.filter((t) => !t.startsWith(c.chung[0])), ...c.anh] }; } catch (e) { console.error('Không đọc được danh sách tệp giọng đọc:', e.message); return null; } })();
const duGiong = (d, nn = 'vi') => !!GIONG_CAN && GIONG_CAN[nn].every((t) => { try { return statSync(path.join(d, t)).size > 0; } catch { return false; } });
/** Thư mục giọng đọc dùng được; thiếu tệp nào cũng coi như chưa có, để nút Cài đặt tải lại. */
export const thuMucGiong = () => [process.env.NTV_GIONG, path.join(BO_CHAY, 'giong'), GIONG_TAI].find((d) => d && duGiong(d)) ?? null;
/** Bộ giọng tiếng Anh: bản đầy đủ nằm chung bo_chay/giong, bản nhẹ tải riêng khi người dùng chọn làm phim tiếng Anh. */
export const thuMucGiongAnh = () => [process.env.NTV_GIONG_ANH, process.env.NTV_GIONG, path.join(BO_CHAY, 'giong'), GIONG_ANH_TAI].find((d) => d && duGiong(d, 'en')) ?? null;
export const taiDuocGiong = () => !!HE_GIONG;

export const pythonMoiTruong = () => process.env.NTV_PYTHON || (existsSync(PY_KEM) ? PY_KEM : WIN ? path.join(MOI_TRUONG, 'Scripts', 'python.exe') : path.join(MOI_TRUONG, 'bin', 'python'));

export function mayVe() {
  if (['EEVEE', 'CYCLES'].includes(process.env.PHIM_MAY_VE)) return process.env.PHIM_MAY_VE;
  try { return JSON.parse(readFileSync(TEP_MAY_VE, 'utf8')).may === 'EEVEE' ? 'EEVEE' : 'CYCLES'; } catch { return null; }
}

/** Kiểu vẽ người dùng chọn: 'nhanh' (card đồ họa vẽ qua trình duyệt ẩn, mặc định) hoặc 'ky' (Blender, chậm). */
export function kieuVe() {
  if (['nhanh', 'ky'].includes(process.env.NTV_KIEU_VE)) return process.env.NTV_KIEU_VE;
  try { return JSON.parse(readFileSync(TEP_CAI_DAT, 'utf8')).kieu_ve === 'ky' ? 'ky' : 'nhanh'; } catch { return 'nhanh'; }
}
export async function datKieuVe(k) {
  await ghiCaiDat({ kieu_ve: k });
}
const docCaiDat = () => { try { const x = JSON.parse(readFileSync(TEP_CAI_DAT, 'utf8')); return x && typeof x === 'object' ? x : {}; } catch { return {}; } };
async function ghiCaiDat(doi) { mkdirSync(MOI_TRUONG, { recursive: true }); await ghiBen(TEP_CAI_DAT, JSON.stringify({ ...docCaiDat(), ...doi })); }
/** Phim dài: số chương người dùng cho Claude viết cùng lúc, 1 đến 5. Máy ít bộ nhớ thì app dùng ít hơn (luongTheoRam trong phim_song.mjs). */
export const LUONG = { it: 1, nhieu: 5, mac_dinh: 3 };
const laLuong = (n) => Number.isInteger(n) && n >= LUONG.it && n <= LUONG.nhieu;
export function soLuong() { const e = Number(process.env.NTV_SO_LUONG), n = docCaiDat().so_luong; return laLuong(e) ? e : laLuong(n) ? n : LUONG.mac_dinh; }
export async function datSoLuong(n) { if (!laLuong(n)) return false; await ghiCaiDat({ so_luong: n }); return true; }
/** Vì sao máy này không vẽ nhanh được; null khi đủ mọi thứ. */
export function thieuNhanh() {
  if (!existsSync(path.join(WEB3D, 've.html')) || !existsSync(path.join(PHIM3D, 'nguon', 'xuat_nhanh.py'))) return 'Bộ cài thiếu phần máy vẽ nhanh';
  return timTrinhDuyet() ? null : 'Không thấy Microsoft Edge hay Google Chrome trên máy';
}
export const coNhanh = () => kieuVe() === 'nhanh' && thieuNhanh() === null;

/** Card mà máy vẽ nhanh dùng. Thử lần lượt như veNhanh: trình duyệt đầu hỏng thì tới cái thứ hai.
 *  Nhớ lại theo tệp trình duyệt; { lai: true } để thử lại. */
export async function mayNhanh({ lai = false } = {}) {
  const C = await import('./card.mjs'), cach = await C.cachVe(), ds = C.xepTrinhDuyet(dsTrinhDuyet(), cach).slice(0, 2); if (!ds.length) return null;
  const dau = (cach ? `${cach.chon.ma}:${cach.chon.kieu ?? ''}:${cach.mat ? 'mat' : ''}|` : '') + ds.map((f) => { try { return `${f}|${statSync(f).mtimeMs}`; } catch { return f; } }).join('|');
  if (!lai) try { const c = JSON.parse(readFileSync(TEP_MAY_NHANH, 'utf8')); if (c.dau === dau) return c; } catch { /* chưa thử */ }
  let loi = null;
  for (const tep of ds) {
    let r; try { r = await thuTrinhDuyet({ trinhDuyet: tep, cach }); } catch (e) { loi ??= { trinh_duyet: tenTrinhDuyet(tep), loi: e.message }; continue; }
    const c = { dau, trinh_duyet: tenTrinhDuyet(tep), may: r.mayVe, phan_mem: r.phanMem, ...(cach?.cpu ? { chon_cpu: true } : {}) };
    mkdirSync(MOI_TRUONG, { recursive: true }); writeFileSync(TEP_MAY_NHANH, JSON.stringify(c));
    return c;
  }
  return loi;
}

export function timFfmpeg() {
  const kem = process.env.PHIM_FFMPEG;
  if (kem && existsSync(kem) && !statSync(kem).isDirectory()) return kem;
  for (const d of [kem, ...envDung().PATH.split(path.delimiter)]) { const f = d && path.isAbsolute(d) && path.join(d, WIN ? 'ffmpeg.exe' : 'ffmpeg'); if (f && existsSync(f)) return f; }
  return 'ffmpeg';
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
  const g = thuMucGiong(); if (g) e.NTV_GIONG = g; const a = thuMucGiongAnh(); if (a) e.NTV_GIONG_ANH = a;
  return { ...e, PHIM_MAY_VE: mayVe() ?? 'CYCLES', PYTHONUTF8: '1', PYTHONIOENCODING: 'utf-8', PYTHONUNBUFFERED: '1', PYTHONHASHSEED: '0', PYTHONDONTWRITEBYTECODE: '1', NTV_CHA: String(process.pid) };
}

/** Môi trường cho Claude: lệnh `node` xem thử phải thấy, và ảnh xem thử được phép chạy lâu. */
export function envClaude() {
  const e = themPath(process.env, path.dirname(process.execPath));
  for (const k of Object.keys(e)) if (/^(CLAUDECODE|CLAUDE_CODE_ENTRYPOINT)$/.test(k)) delete e[k];
  // Claude lỡ gõ cd vào thư mục phim thì các quyền './...' tính theo chỗ mới, và chính canh.py bị từ chối ghi: về lại thư mục app sau mỗi lệnh.
  return { ...e, BASH_DEFAULT_TIMEOUT_MS: '900000', BASH_MAX_TIMEOUT_MS: '1200000', CLAUDE_BASH_MAINTAIN_PROJECT_WORKING_DIR: '1' };
}

/** Python 3.13 cho Linux chưa có bản này (Ubuntu 22.04, 24.04...): bản dựng sẵn của dự án python-build-standalone, chạy thẳng từ thư mục, không cần quyền quản trị.
 *  Giấy phép PSF của Python, mã dựng MPL 2.0. Người dùng tải thẳng từ nơi phát hành; mã SHA-256 lấy từ tệp SHA256SUMS của đúng bản này. Chỉ x86_64 với glibc vì bộ dựng hình Blender cũng chỉ có bản đó. */
export const PY_LINUX = { ban: '3.13.18', url: 'https://github.com/astral-sh/python-build-standalone/releases/download/20261215/cpython-3.13.18%2B20261215-x86_64-unknown-linux-gnu-install_only_stripped.tar.gz', ma: 'ff74eb4cbfedf13968cb04545b4626bbcd1c05bf976f7dbaa625cb5143ef44b7', co: 31647691 };
/** Cùng nguồn đó cho Windows: winget hay báo "đã có, không có bản mới" khi máy còn dấu vết một bản Python cài dở, đã xóa hoặc nằm chỗ lạ, thế là kẹt. Bản riêng này không đụng tới Python của máy. */
export const PY_WIN = { ban: '3.13.18', url: 'https://github.com/astral-sh/python-build-standalone/releases/download/20261215/cpython-3.13.18%2B20261215-x86_64-pc-windows-msvc-install_only_stripped.tar.gz', ma: '8eeb270d51cc9cd544cb6c314719f170b251859b61016ec7915494d016ef5932', co: 22419587 };
const PY_CHAY = WIN ? ['python.exe'] : ['bin', 'python3.13'], PY_RIENG = path.join(MOI_TRUONG, 'python313'), PY_RIENG_CHAY = path.join(PY_RIENG, ...PY_CHAY);
const TAR = WIN && existsSync(path.join(process.env.SystemRoot ?? 'C:\\Windows', 'System32', 'tar.exe')) ? path.join(process.env.SystemRoot ?? 'C:\\Windows', 'System32', 'tar.exe') : 'tar';      // tar của Git đứng trước trong PATH hiểu nhầm ổ đĩa C:
const coPyLinux = () => process.platform === 'linux' && process.arch === 'x64' && !!process.report?.getReport().header.glibcVersionRuntime;

/** Tải, đối chiếu mã, giải nén vào `dich`. Chỉ đổi tên sang chỗ thật khi đã chạy thử được, nên hỏng giữa chừng không để lại bản dở. Trả về đường dẫn python3.13. */
export async function taiPython({ nguon = WIN ? PY_WIN : PY_LINUX, dich = PY_RIENG, bao = () => {}, giuViec = () => {}, choMs = 60000 } = {}) {
  const cha = path.dirname(dich), nhan = 'Tải Python 3.13'; mkdirSync(cha, { recursive: true });
  for (const t of readdirSync(cha)) if (/^py_tam_\w{6}$/.test(t) && Date.now() - statSync(path.join(cha, t)).mtimeMs > 3600e3) rmSync(path.join(cha, t), { recursive: true, force: true }); // lần trước bị tắt ngang
  const tam = mkdtempSync(path.join(cha, 'py_tam_')), goi = path.join(tam, 'python.tar.gz'), dung = new AbortController();
  giuViec({ huy: () => dung.abort() });
  try {
    let hong;
    for (let lan = 1; lan <= 3; lan++) {
      let f, hen; const cho = () => { clearTimeout(hen); hen = setTimeout(() => dungLan.abort(), choMs); }, dungLan = new AbortController(), huy = () => dungLan.abort(); dung.signal.addEventListener('abort', huy, { once: true });
      try {
        bao({ buoc: nhan, chu: `Khoảng ${Math.round(nguon.co / 1e6)} MB, để trong thư mục của app.`, phan: 0 }); cho();
        const r = await fetch(nguon.url, { signal: dungLan.signal }); if (!r.ok) throw new Error(`máy chủ trả lời ${r.status}`);
        const bam = createHash('sha256'); let co = 0, truoc = -1; f = openSync(goi, 'w');
        for await (const b of r.body) { cho(); writeSync(f, b); bam.update(b); co += b.length; if (co > nguon.co * 1.1) throw new Error('tệp tải về to bất thường'); const p = Math.min(100, Math.floor((co / nguon.co) * 100)); if (p !== truoc) { truoc = p; bao({ buoc: nhan, phan: p / 100 }); } }
        if (bam.digest('hex') !== nguon.ma) throw new Error('tệp tải về không đúng mã kiểm tra');
        hong = null; break;
      } catch (e) { hong = e; if (dung.signal.aborted) throw new Error('Đã dừng cài đặt.'); if (e.code === 'ENOSPC') throw new Error('Ổ đĩa đã đầy khi tải Python 3.13. Xóa bớt tệp rồi bấm Cài phần còn thiếu lần nữa.'); if (lan < 3) await new Promise((x) => setTimeout(x, Math.min(choMs, 1500 * lan))); } finally { clearTimeout(hen); dung.signal.removeEventListener('abort', huy); if (f !== undefined) closeSync(f); }
    }
    if (hong) throw new Error(`Không tải được Python 3.13. Kiểm tra mạng rồi bấm Cài phần còn thiếu lần nữa.\nChi tiết: ${hong.name === 'AbortError' ? 'mạng đứng quá lâu' : hong.cause?.message ?? hong.message}`);
    bao({ buoc: nhan, chu: 'Đã tải xong, đang giải nén', phan: null });
    const t = chay(TAR, ['-xzf', 'python.tar.gz', '--no-same-owner'], { cwd: tam, hanGiay: 300 }); giuViec(t); const g = await t.xong, py = path.join(tam, 'python', ...PY_CHAY);
    if (g.ma !== 0) throw new Error(`Không giải nén được Python 3.13.\nChi tiết: ${g.loi ?? g.duoi.slice(-2).join(' | ')}`);
    const thu = await hoi(py, ['-c', THU_PY], { hanGiay: 60 }); if (!/PY 3 13 /.test(thu.ra)) throw new Error(`Python 3.13 vừa tải không chạy được trên máy này.\nChi tiết: ${thu.loi ?? thu.duoi.slice(-2).join(' | ')}`);
    rmSync(dich, { recursive: true, force: true }); await doiTen(path.join(tam, 'python'), dich); return path.join(dich, ...PY_CHAY);
  } finally { rmSync(tam, { recursive: true, force: true }); }
}

/** Ubuntu tách ensurepip ra gói python3.13-venv: có python3.13 mà thiếu nó thì không tạo được môi trường, coi như chưa có. */
const THU_PY = `import sys${WIN ? '' : ',ensurepip'};print("PY",*sys.version_info[:3])`;

async function timPython() {
  const nha = homedir(), la = process.env.LOCALAPPDATA, pf = process.env.ProgramFiles;
  const ung = WIN
    ? [...(existsSync(PY_RIENG_CHAY) ? [[PY_RIENG_CHAY]] : []), ['py', '-3.13'], ...[la && path.join(la, 'Programs', 'Python', 'Python313', 'python.exe'), pf && path.join(pf, 'Python313', 'python.exe')].filter((f) => f && existsSync(f)).map((f) => [f]), ['python3.13'], ['python']]
    : [['python3.13'], ...(existsSync(PY_RIENG_CHAY) ? [[PY_RIENG_CHAY]] : []), ['/usr/local/bin/python3.13'], [path.join(nha, '.local', 'bin', 'python3.13')], ['python3']];
  for (const [lenh, ...truoc] of ung) {
    const r = await hoi(lenh, [...truoc, '-c', THU_PY]);
    const m = r.ma === 0 && r.ra.match(/PY (\d+) (\d+) (\d+)/);
    if (m && m[1] === '3' && m[2] === '13') return { lenh, truoc, ban: `${m[1]}.${m[2]}.${m[3]}` };
  }
  return null;
}

/** Ổ cứng chậm, trình diệt virus quét lần đầu: lệnh đầu tiên có thể mất cả phút. Quá giờ nghĩa là máy chậm, không phải thiếu. */
const CHO_MAY = Number(process.env.NTV_CHO_MAY) || 120, MAY_CHAM = 'Máy đang chậm nên chưa kiểm tra xong, cứ dùng bình thường hoặc lát nữa bấm Kiểm tra lại.';
/** Gói Python trong thư mục riêng có đủ tệp, đúng cỡ như pip đã ghi không: máy tắt ngang lúc cài thì tên gói đã có mà tệp cụt hay thiếu.
 *  soat: so cả nội dung tệp, lâu hơn. bo: quên các gói hỏng để pip chép lại. Bản đầy đủ đã lược bớt tệp nên không xem được kiểu này. */
const XEM_TEP = `import importlib.metadata as m,sys,os,shutil,hashlib,base64,csv
def hong(d):
  r=d.read_text("RECORD")
  if not r: return True
  for f,ma,co in csv.reader(r.splitlines()):
    if f.startswith("..") or not co: continue
    p=d.locate_file(f)
    try:
      if os.stat(p).st_size!=int(co): return True
      if "soat" in sys.argv and ma:
        k,h=ma.split("=",1)
        with open(p,"rb") as t: x=hashlib.file_digest(t,k).digest()
        if base64.urlsafe_b64encode(x).decode().rstrip("=")!=h: return True
    except OSError: return True
  return False
H=[d for d in m.distributions() if os.path.realpath(d.locate_file("")).startswith(os.path.realpath(sys.prefix)) and hong(d)]
for d in H:
  print("HONG",d._path.name.split("-")[0].replace("_","-"))
  if "bo" in sys.argv: shutil.rmtree(d._path)
`;
const KIEM_GOI = 'import importlib.metadata as m\nfor g in ("bpy","numpy","scipy","scikit-image","pillow"):\n  try: print("GOI",g,m.version(g))\n  except Exception: print("GOI",g,"-")';
const laRieng = (py) => py.startsWith(MOI_TRUONG + path.sep);

async function kiemClaude() {
  const c = timClaude();
  const caiDat = { ten: 'Claude Code', ma: 'claude' };
  if (!c) return { ...caiDat, tot: false, nut: { viec: 'cai', chu: 'Cài Claude Code' }, chu: 'Chưa thấy Claude Code trên máy này.', cachLam: WIN
    ? { buoc: 'Mở PowerShell (bấm phím Windows, gõ PowerShell, Enter), dán lệnh dưới rồi Enter. Cài xong gõ claude để đăng nhập, sau đó bấm Kiểm tra lại.', lenh: 'irm https://claude.ai/install.ps1 | iex' }
    : { buoc: 'Mở Terminal, dán lệnh dưới rồi Enter. Cài xong gõ claude để đăng nhập, sau đó bấm Kiểm tra lại.', lenh: 'curl -fsSL https://claude.ai/install.sh | bash' } };
  const v = await hoi(c.lenh, [...c.truoc, '--version'], { env: envClaude(), hanGiay: CHO_MAY });
  if (v.hetGio) return { ...caiDat, tot: true, chu: `Đã có trên máy. ${MAY_CHAM}` };
  const ban = v.ra.match(/\d+\.\d+\.\d+/)?.[0];
  if (v.ma !== 0 || !ban) return { ...caiDat, tot: false, chu: 'Có Claude Code nhưng không chạy được.', cachLam: { buoc: 'Mở cửa sổ lệnh, chạy lệnh dưới xem báo lỗi gì, hoặc cài lại Claude Code.', lenh: 'claude --version' } };
  const s = await hoi(c.lenh, [...c.truoc, 'auth', 'status'], { env: envClaude(), hanGiay: CHO_MAY });
  let vao = null;
  try { vao = JSON.parse(s.ra.slice(s.ra.indexOf('{'), s.ra.lastIndexOf('}') + 1)).loggedIn; } catch { /* bản cũ không có lệnh này */ }
  if (vao === false) return { ...caiDat, tot: false, nut: { viec: 'dang-nhap', chu: 'Đăng nhập Claude' }, chu: `Đã cài bản ${ban} nhưng chưa đăng nhập.`, cachLam: { buoc: 'Mở cửa sổ lệnh, chạy lệnh dưới, đăng nhập trên trang web vừa mở, rồi quay lại bấm Kiểm tra lại.', lenh: 'claude auth login' } };
  return { ...caiDat, tot: true, chu: vao ? `Bản ${ban}, đã đăng nhập.` : `Bản ${ban}. Bản này không cho kiểm tra đăng nhập; nếu chưa đăng nhập app sẽ báo khi làm phim.` };
}

async function coFfmpeg() {
  const r = await hoi('ffmpeg', ['-version'], { env: envDung(), hanGiay: CHO_MAY }); if (r.hetGio) return 'có'; // mở được mà chậm thì vẫn là có
  return r.ma === 0 ? (r.ra.match(/ffmpeg version (\S+)/)?.[1] ?? 'có') : null;
}

/** Danh sách mục cho màn hình Cài đặt. */
export async function kiemTra() {
  const py = pythonMoiTruong();
  const [claude, goi, ff] = await Promise.all([kiemClaude(), existsSync(py) ? hoi(py, ['-c', laRieng(py) ? `${XEM_TEP}${KIEM_GOI}` : KIEM_GOI], { env: envDung(), hanGiay: CHO_MAY }) : null, coFfmpeg()]);
  const co = Object.fromEntries([...(goi?.ra ?? '').matchAll(/^GOI (\S+) (\S+)$/gm)].map((m) => [m[1], m[2]]));
  const thieu = goi?.hetGio ? [] : GOI.filter((g) => { const [t, b] = g.split('=='); return !co[t] || co[t] === '-' || (b && co[t] !== b); });
  for (const [, t] of (goi?.ra ?? '').matchAll(/^HONG (\S+)$/gm)) if (t !== 'pip' && !thieu.some((g) => g.split('==')[0] === t)) thieu.push(t);
  const caiDo = laRieng(py) && thieu.length === 0 && existsSync(TEP_CAI_DO);
  const python = thieu.length === 0 ? { ban: '3.13' } : await timPython();
  const node = process.versions.node, may = mayVe(), kieu = kieuVe(), thieuGi = thieuNhanh(), nhanh = thieuGi ? null : await mayNhanh();
  const duocNhanh = !!nhanh && !nhanh.loi, cu = may === 'EEVEE' ? 'Blender EEVEE trên card đồ họa' : may === 'CYCLES' ? 'Blender Cycles trên bộ xử lý (CPU)' : 'Blender';
  const chuVe = kieu === 'ky' ? `Đang vẽ chi tiết: ${cu}. Rất chậm, phim 15 giây có thể mất hàng chục phút tới vài giờ.`
    : duocNhanh ? `Đang dùng máy vẽ nhanh qua ${nhanh.trinh_duyet}. ${nhanh.chon_cpu ? 'Đang vẽ bằng bộ xử lý như bạn chọn ở mục Card đồ họa.' : nhanh.phan_mem ? 'Trình duyệt chưa dùng được card đồ họa nên đang vẽ bằng bộ xử lý, sẽ chậm hơn nhiều. Cập nhật trình điều khiển card rồi bấm Kiểm tra lại.' : `Card đồ họa: ${nhanh.may}.`}`
      : `Máy vẽ nhanh chưa chạy được: ${nhanh?.loi ?? `${thieuGi}.`} App sẽ dùng ${cu}, chậm hơn nhiều.`;
  const muc = [
    { ma: 'node', ten: 'Node.js', tot: Number(node.split('.')[0]) >= 18, chu: `Bản ${node}.` },
    claude,
    python ? { ma: 'python', ten: 'Python 3.13', tot: true, chu: python.ban === '3.13' ? 'Đã có trong bộ dựng hình.' : `Bản ${python.ban}.` }
      : { ma: 'python', ten: 'Python 3.13', tot: false, tuCai: WIN || coPyLinux(), chu: 'Chưa có đúng bản 3.13. Bộ dựng hình chỉ chạy với bản này.', cachLam: { buoc: WIN ? 'Bấm Cài phần còn thiếu để app tự tải bản dùng riêng, không đụng tới Python của máy. Không được thì tải bản 3.13 tại python.org.' : coPyLinux() ? 'Bấm Cài phần còn thiếu để app tự tải bản dùng riêng, khoảng 30 MB, không cần mật khẩu quản trị.' : 'Cài Python 3.13 từ python.org hoặc bằng lệnh dưới, rồi bấm Kiểm tra lại.', lenh: WIN ? 'winget install -e --id Python.Python.3.13' : 'sudo apt install python3.13 python3.13-venv', link: 'https://www.python.org/downloads/' } },
    { ma: 'goi', ten: 'Bộ dựng hình Blender', tot: thieu.length === 0 && !caiDo, tuCai: true, chu: caiDo ? 'Lần cài trước chưa xong. Bấm Cài phần còn thiếu để làm nốt, app không tải lại từ đầu.' : goi?.hetGio ? MAY_CHAM : thieu.length === 0 ? `Blender ${co.bpy} và các thư viện đã sẵn sàng.` : existsSync(py) ? `Còn thiếu: ${thieu.map((g) => g.split('==')[0]).join(', ')}. Bấm Cài phần còn thiếu để tải thêm.` : 'Chưa cài. Bấm Cài phần còn thiếu để tải, khoảng 250 đến 450 MB, chỉ một lần.' },
    { ma: 'ffmpeg', ten: 'Ghép video (ffmpeg)', tot: !!ff, tuCai: true, chu: ff ? 'Đã sẵn sàng.' : 'Chưa có. Bấm Cài phần còn thiếu để app tải bản dùng riêng.' },
    { ma: 'may_ve', ten: 'Kiểu vẽ', tot: true, chu: chuVe },
    thuMucGiong() ? { ma: 'giong', ten: 'Giọng đọc tiếng Việt', tot: true, chu: 'Đã sẵn sàng, đọc ngay trên máy này.' }
      : { ma: 'giong', ten: 'Giọng đọc tiếng Việt', tot: false, tuCai: !!HE_GIONG, chu: HE_GIONG ? 'Chưa có, nhân vật chỉ mấp máy miệng. Bấm Cài phần còn thiếu để tải, khoảng 85 MB. Không có vẫn làm phim được.' : 'Máy này chưa dùng được giọng đọc. Vẫn làm phim được, nhân vật chỉ mấp máy miệng.' },
  ];
  return { muc, san: muc.every((m) => m.tot || m.ma === 'giong'), may, kieu_ve: kieu, ve_nhanh: duocNhanh, card: duocNhanh ? nhanh.may : null, phan_mem: !!nhanh?.phan_mem, win: WIN };
}

/** Cài mọi mục tự cài được. bao({buoc, phan, chu}) để hiện tiến độ; phan 0..1 hoặc null khi không đo được. */
/** Bước cài không đo được phần trăm: nói trước thường mất bao lâu, để người dùng không tưởng app treo. */
export const THUONG_MAT = {
  'Đang cài Python 3.13 bằng winget': 'Thường mất một đến ba phút.', 'Tạo thư mục riêng cho bộ dựng hình': 'Thường mất khoảng một phút.', 'Cài bộ dựng hình Blender': 'Thường mất vài phút, tùy mạng và ổ đĩa.',
  'Tải Python 3.13': 'Thường mất dưới một phút, tùy mạng.', 'Mở thử bộ dựng hình': 'Thường mất dưới một phút.', 'Cài phần ghép video': 'Thường mất dưới một phút.', 'Thử máy vẽ nhanh bằng card đồ họa': 'Thường mất dưới một phút.', 'Thử Blender bằng card đồ họa': 'Có máy mất vài phút.', 'Tải giọng đọc tiếng Việt': 'Thường mất một đến ba phút, tùy mạng.', 'Tải giọng đọc tiếng Anh': 'Thường mất một đến ba phút, tùy mạng.',
};
/** Gắn giờ bắt đầu cho từng chặng cài; cùng chặng thì giữ giờ cũ. */
export function gioBuoc(t, cu, nay = Date.now()) { const chang = (x) => `${x?.buoc}|${x?.phan == null ? x?.chu ?? '' : 'phan'}`; return { ...t, tu: cu?.tu && chang(cu) === chang(t) ? cu.tu : nay, ...(THUONG_MAT[t.buoc] ? { thuong: THUONG_MAT[t.buoc] } : {}) }; }

export async function caiDat(bao, giuViec) {
  const goi = async (lenh, ts, tc = {}) => {
    const t = chay(lenh, ts, tc); giuViec(t);
    return t.xong;
  };
  const loi = (chu, kq) => new Error(chu + (kq?.duoi?.length ? `\nChi tiết: ${kq.duoi.slice(-4).join(' | ')}` : kq?.loi ? `\nChi tiết: ${kq.loi}` : ''));
  const py = pythonMoiTruong(), duCho = () => canTrong(3, MOI_TRUONG, 'cài bộ dựng hình', 'bấm Cài phần còn thiếu lần nữa');
  if (!existsSync(py)) duCho();
  mkdirSync(MOI_TRUONG, { recursive: true });
  bao({ buoc: 'Tìm Python 3.13', phan: null });
  // Lần trước tắt app giữa lúc tạo thư mục riêng thì python đã có mà pip chưa: không làm lại bước này là kẹt mãi.
  const rieng = laRieng(py), xem = existsSync(py) ? await hoi(py, ['-c', `import sys\nif sys.version_info[:2]!=(3,13): sys.exit(1)${rieng ? '\nimport pip._internal.cli.main' : ''}`], { hanGiay: CHO_MAY }) : null;
  if (!xem || (xem.ma !== 0 && !xem.hetGio)) {
    let p = await timPython();
    let hongTai;
    if (!p && WIN && process.arch === 'x64') try { p = { lenh: await taiPython({ bao, giuViec }), truoc: [] }; } catch (e) { if (/Đã dừng|Ổ đĩa đã đầy/.test(e.message)) throw e; hongTai = e; }
    if (!p && WIN) {
      bao({ buoc: 'Đang cài Python 3.13 bằng winget', phan: null });
      const r = await goi('winget', ['install', '-e', '--id', 'Python.Python.3.13', '--scope', 'user', '--accept-source-agreements', '--accept-package-agreements', '--disable-interactivity']);
      p = await timPython();
      if (!p) throw hongTai ? new Error(`${hongTai.message}\nCách khác: tải bản 3.13 tại python.org, cài xong bấm Cài phần còn thiếu lần nữa.`) : loi('Không tự cài được Python 3.13. Tải bản 3.13 tại python.org, cài xong bấm Cài phần còn thiếu lần nữa.', r);
    }
    if (!p && coPyLinux()) p = { lenh: await taiPython({ bao, giuViec }), truoc: [] };
    if (!p) throw new Error('Máy chưa có Python 3.13. Cài theo hướng dẫn ở mục Python 3.13 rồi bấm Cài phần còn thiếu lần nữa.');
    bao({ buoc: 'Tạo thư mục riêng cho bộ dựng hình', phan: null });
    const kho = path.join(MOI_TRUONG, ...(WIN ? ['Lib'] : ['lib', 'python3.13']), 'site-packages'); // pip chép dở thì venv không tự vá được, phải bỏ trước
    if (existsSync(kho)) for (const t of readdirSync(kho)) if (/^pip(-|$)/.test(t)) rmSync(path.join(kho, t), { recursive: true, force: true });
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
    if (r.ma !== 0) throw loi('Tải thư viện không thành công. Kiểm tra mạng và dung lượng đĩa (cần khoảng 3 GB) rồi bấm Cài phần còn thiếu lần nữa.', r);
  };
  // bo: gói cài dở thì quên đi để pip chép lại. Trả về true khi có gói hỏng.
  const boHong = async (...them) => rieng && /^HONG /m.test((await hoi(py, ['-c', XEM_TEP, 'bo', ...them], { env: envDung(), hanGiay: 480 })).ra);
  const coHong = await boHong(), duGoi = (await hoi(py, ['-c', KIEM_GOI], { env: envDung(), hanGiay: 60 })).ra, thieu = coHong || GOI.some((g) => { const [t, b] = g.split('=='); return !new RegExp(`^GOI ${t} ${b ?? '\\d'}`, 'm').test(duGoi); });
  if (thieu) { duCho(); if (rieng) writeFileSync(TEP_CAI_DO, ''); }
  if (thieu) bao({ buoc: 'Cài bộ dựng hình Blender', chu: 'Bước này lâu nhất, khoảng 250 đến 450 MB.', phan: null });
  if (thieu) await pip('Cài bộ dựng hình Blender', GOI);
  bao({ buoc: 'Mở thử bộ dựng hình', phan: null });
  const moThu = () => goi(py, ['-c', 'import bpy;print("BPY_DUOC")'], { env: envDung(), hanGiay: 480 });
  let thu = await moThu();
  if (!thu.hetGio && thu.ma !== 0 && await boHong('soat')) { await pip('Cài bộ dựng hình Blender', GOI); bao({ buoc: 'Mở thử bộ dựng hình', phan: null }); thu = await moThu(); } // mất điện lúc cài: tệp đủ cỡ mà ruột hỏng
  if (thu.hetGio) throw new Error('Đã tải Blender nhưng máy mở quá lâu, thường do ổ đĩa chậm hoặc trình diệt virus đang quét. Chờ vài phút rồi bấm Cài phần còn thiếu lần nữa, app không tải lại từ đầu.');
  if (thu.ma !== 0) throw loi(WIN ? 'Đã tải Blender nhưng không mở được. Thường do thiếu Microsoft Visual C++ Redistributable: tải tại https://aka.ms/vs/17/release/vc_redist.x64.exe, cài xong bấm Cài phần còn thiếu lần nữa.' : 'Đã tải Blender nhưng không mở được.', thu);
  rmSync(TEP_CAI_DO, { force: true });
  if (!(await coFfmpeg())) {
    bao({ buoc: 'Cài phần ghép video', phan: null });
    await pip('Cài phần ghép video', ['imageio-ffmpeg']);
    mkdirSync(CONG_CU, { recursive: true });
    const dich = path.join(CONG_CU, WIN ? 'ffmpeg.exe' : 'ffmpeg');
    const r = await goi(py, ['-c', 'import sys,shutil,os,imageio_ffmpeg as f\nshutil.copyfile(f.get_ffmpeg_exe(),sys.argv[1]);os.chmod(sys.argv[1],0o755)', dich], { env: envDung() });
    if (r.ma !== 0 || !(await coFfmpeg())) throw loi('Không cài được ffmpeg.', r);
  }
  bao({ buoc: 'Thử máy vẽ nhanh bằng card đồ họa', phan: null });
  const nhanh = thieuNhanh() ? null : await mayNhanh({ lai: true });
  if (!mayVe() && (!nhanh || nhanh.loi || kieuVe() === 'ky')) {
    bao({ buoc: 'Thử Blender bằng card đồ họa', phan: null });
    await thuMayVe(goi);
  }
  if (!thuMucGiong() && HE_GIONG) {
    bao({ buoc: 'Tải giọng đọc tiếng Việt', chu: 'Khoảng 85 MB.', phan: null });
    const r = await goi(py, [path.join(APP, 'tai_giong.py'), HE_GIONG, GIONG_TAI], { env: envDung(), hanGiay: 1800 });
    if (r.ma !== 0 || !thuMucGiong()) throw loi('Chưa tải được giọng đọc tiếng Việt. App vẫn làm phim được, nhân vật chỉ mấp máy miệng. Kiểm tra mạng rồi bấm Cài phần còn thiếu lần nữa.', r);
  }
  bao({ buoc: 'Xong', phan: 1 });
}

/** Tải riêng giọng tiếng Anh, khi người dùng bấm nút ở trang Làm phim. */
export async function taiGiongAnh(bao, giuViec) {
  if (thuMucGiongAnh()) return bao({ buoc: 'Xong', phan: 1 });
  const py = pythonMoiTruong(); if (!HE_GIONG) throw new Error('Máy này chưa dùng được giọng đọc. Phim tiếng Anh vẫn làm được, có phụ đề.'); if (!existsSync(py)) throw new Error('Cần cài bộ dựng hình trước. Mở mục Cài đặt rồi bấm Cài phần còn thiếu.');
  const buoc = 'Tải giọng đọc tiếng Anh'; canTrong(.3, MOI_TRUONG, 'tải giọng đọc tiếng Anh', 'bấm tải lại'); bao({ buoc, chu: 'Khoảng 65 MB.', phan: null });
  const t = chay(py, [path.join(APP, 'tai_giong.py'), 'anh', HE_GIONG, GIONG_ANH_TAI, ...[thuMucGiong()].filter(Boolean)], { env: envDung(), hanGiay: 1800 }); giuViec(t); const r = await t.xong;
  if (r.ma !== 0 || !thuMucGiongAnh()) { const m = /https?:\/\/([^/\s]+)/.exec(r.duoi.join(' '))?.[1]; console.error('Tải giọng tiếng Anh lỗi:', r.loi ?? r.duoi.slice(-4).join(' | ')); throw new Error(`Chưa tải được giọng đọc tiếng Anh từ ${m ?? 'huggingface.co'}. Kiểm tra mạng rồi bấm tải lại. Phim tiếng Anh vẫn làm được: có phụ đề, nhân vật mấp máy miệng.`); }
  bao({ buoc: 'Xong', phan: 1 });
}

/** EEVEE có thể làm sập cả tiến trình khi thiếu card đồ họa nên phải thử ở tiến trình con. */
export async function thuMayVe(goi = (l, t, c) => chay(l, t, c).xong) {
  const anh = path.join(MOI_TRUONG, 'thu_eevee.png');
  let duoc = false;
  const r = await goi(pythonMoiTruong(), [path.join(APP, 'thu_eevee.py'), anh], { env: { ...envDung(), PHIM_MAY_VE: 'EEVEE' }, hanGiay: 240, dong: (d) => { if (d.trim() === 'EEVEE_DUOC') duoc = true; } });
  rmSync(anh, { force: true });
  mkdirSync(MOI_TRUONG, { recursive: true });
  const may = duoc && r.ma === 0 ? 'EEVEE' : 'CYCLES'; if (r.hetGio) return may; // quá giờ vì máy chậm thì không ghi nhớ, lần sau thử lại
  writeFileSync(TEP_MAY_VE, JSON.stringify({ may, luc: new Date().toISOString() }));
  return may;
}

/** Tham số cho cmd.exe mở lệnh trong cửa sổ mới. Mọi phần nằm trong ngoặc kép nên dấu &, | trong đường dẫn hay lệnh không bị cmd hiểu nhầm. */
export const lenhCuaSo = (ten, lenh) => ['/d', '/s', '/c', `"start "${ten}" ${lenh.map((x) => `"${x}"`).join(' ')}"`];

/** Mở một cửa sổ lệnh thật để người dùng thấy và tự làm: cài bằng bộ cài chính thức, hoặc đăng nhập trong trình duyệt. */
export function moCuaSoClaude(viec) {
  let lenh;
  if (viec === 'cai') lenh = WIN ? [heThong('WindowsPowerShell', 'v1.0', 'powershell.exe'), '-NoProfile', '-NoExit', '-Command', 'irm https://claude.ai/install.ps1 | iex'] : ['bash', '-c', 'curl -fsSL https://claude.ai/install.sh | bash; echo; read -p "Xong. Nhấn Enter để đóng."'];
  else {
    const c = timClaude();
    if (!c) throw new Error('Chưa cài Claude Code.');
    lenh = [c.lenh, ...c.truoc, 'auth', 'login'];
  }
  // Trên Windows, detached làm tiến trình không có cửa sổ nào cả; chỉ lệnh start của cmd mới mở cửa sổ thật.
  const [l, ts] = WIN ? [heThong('cmd.exe'), lenhCuaSo(viec === 'cai' ? 'Cài Claude Code' : 'Đăng nhập Claude', lenh)] : ['x-terminal-emulator', ['-e', ...lenh]];
  const env = envClaude(); if (WIN) for (const k of Object.keys(env)) if (/^PSModulePath$/i.test(k)) delete env[k]; // thừa hưởng từ PowerShell 7 thì PowerShell có sẵn thiếu lệnh
  return new Promise((xong, hong) => {
    const con = spawn(l, ts, { cwd: homedir(), env, detached: !WIN, windowsVerbatimArguments: WIN, stdio: 'ignore', windowsHide: true });
    con.once('error', () => hong(new Error('Không mở được cửa sổ lệnh. Hãy làm theo lệnh ghi bên dưới.')));
    con.once('spawn', () => { con.unref(); xong(); });
  });
}
