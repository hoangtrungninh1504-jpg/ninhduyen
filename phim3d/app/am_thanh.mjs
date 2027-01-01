// Kho âm thanh và công cụ tạo âm: nhập tệp ngoài, tạo âm từ công thức, nhờ Claude tả thành công thức. Mọi thứ nằm trên máy này.
import { createHash, randomBytes } from 'node:crypto';
import { closeSync, copyFileSync, existsSync, mkdirSync, openSync, readFileSync, readSync, readdirSync, rmSync, statSync, writeFileSync, writeSync } from 'node:fs';
import { open } from 'node:fs/promises';
import path from 'node:path';
import { chay, doiTen } from './tien_trinh.mjs';
import { docHelp, docSuKien, giaiThichLoi, khongCoModel, thamSoGoiY, timClaude } from './claude.mjs';
import { MOI_TRUONG, PHIM3D, envClaude, envDung, pythonMoiTruong, taiDuocGiong, thuMucGiong, thuMucGiongAnh, timFfmpeg } from './moi_truong.mjs';
import { AM, AM_SAN, LOAI_AM, SaiYeuCau, catChu, docModel } from './kho.mjs';
import { chepTep } from './khong_dung.mjs';

export const KHO_AM = process.env.NTV_KHO_AM || path.join(PHIM3D, 'kho_am');
export const MA_AM = /^am_[a-z0-9]{6}$/;
export const NANG_NHAT = 100 * 1024 * 1024, DAI_NHAT = 600;   // byte và giây cho mỗi tệp nhập vào
const NHIEU_AM = 500, LOP_NHIEU_NHAT = 12, HZ = 48000, DAI_PHIM_DUNG = 90;
const NGUON = path.join(PHIM3D, 'nguon'), MAY_AM = path.join(NGUON, 'am_thanh.py');
/** Bảng tùy chọn của công cụ tạo âm; thiếu hay hỏng thì phần tạo tắt đi, kho vẫn dùng được. */
export const BANG_AM = (() => { try { return JSON.parse(readFileSync(path.join(NGUON, 'tuy_chon_am.json'), 'utf8')); } catch (e) { console.error('Không đọc được bảng tạo âm thanh:', e.message); return { loai: {} }; } })();
for (const [k, l] of Object.entries(BANG_AM.loai)) { const m = (l.mau_san ?? []).filter((x) => x.ma); if (m.length) AM_SAN[k] = m.map(({ ma, ten }) => ({ ma, ten })); }
const DA_DUNG = () => new SaiYeuCau('Đã dừng.'), THAY = Symbol('thay');
const HET_DIA = () => new SaiYeuCau('Ổ đĩa đã đầy. Dọn bớt chỗ trống rồi thử lại.');
const thuong = (s) => s.normalize('NFC').toLowerCase();
const chu = (s, dai) => catChu(String(s ?? '').normalize('NFC').replace(/[\u0000-\u001f\u007f<>`]/g, ' ').replace(/[\ud800-\udbff](?![\udc00-\udfff])|(?<![\ud800-\udbff])[\udc00-\udfff]/g, '').replace(/\s+/g, ' ').trim(), dai).trim();
export const docTenAm = (s) => { const t = chu(s, 60); if (!t) throw new SaiYeuCau('Hãy đặt tên cho âm này.'); return t; };
const docLoai = (l) => { if (typeof l !== 'string' || !Object.hasOwn(LOAI_AM, l)) throw new SaiYeuCau('Loại âm không hợp lệ.'); return l; };

/** Đọc phần đầu tệp WAV: { hz, kenh, bit, dau (chỗ dữ liệu bắt đầu), n (số byte dữ liệu), dai (giây) } hoặc null. */
export function docWav(tep) {
  let h;
  try {
    h = openSync(tep, 'r'); const co = statSync(tep).size, b = Buffer.alloc(24); let r = null;
    if (readSync(h, b, 0, 12, 0) < 12 || b.toString('latin1', 0, 4) !== 'RIFF' || b.toString('latin1', 8, 12) !== 'WAVE') return null;
    for (let i = 12; i + 8 <= co;) {
      const doc = readSync(h, b, 0, 24, i), ten = b.toString('latin1', 0, 4), n = b.readUInt32LE(4);
      if (ten === 'fmt ' && doc === 24) r = { ma: b.readUInt16LE(8), kenh: b.readUInt16LE(10), hz: b.readUInt32LE(12), bit: b.readUInt16LE(22) };
      if (ten === 'data') { if (!r || !r.hz || !r.kenh || !r.bit) return null; const d = Math.min(n, co - i - 8); return { ...r, dau: i + 8, n: d, dai: d / (r.hz * r.kenh * (r.bit / 8)) }; }
      i += 8 + n + (n & 1);
    }
    return null;
  } catch { return null; } finally { if (h !== undefined) closeSync(h); }
}

/** Chép âm vào thư mục phim. Phim dài nhất 30 giây nên bản nhạc dài chỉ cần đoạn đầu, khỏi nhân bản cả trăm MB mỗi lần sửa. */
export function chepAm(tu, den, dai = DAI_PHIM_DUNG) {
  const w = docWav(tu); if (!w) throw new SaiYeuCau('Một âm trong kho bị hỏng. Nghe thử trong mục Âm thanh rồi thêm lại.');
  if (w.dai <= dai + 1) { copyFileSync(tu, den); return w.dai; }
  chepDoan(tu, den, w, 0, Math.floor(dai * w.hz) * w.kenh * (w.bit / 8)); return dai;
}
/** Như chepAm nhưng không làm đứng máy chủ: nhạc của phim dài có thể nặng hàng trăm MB. */
export async function chepAmDan(tu, den, dai = DAI_PHIM_DUNG) {
  const w = docWav(tu); if (!w) throw new SaiYeuCau('Một âm trong kho bị hỏng. Nghe thử trong mục Âm thanh rồi thêm lại.');
  if (w.dai <= dai + 1) { await chepTep(tu, den); return w.dai; }
  const n = Math.floor(dai * w.hz) * w.kenh * (w.bit / 8), d = Buffer.alloc(w.dau), a = await open(tu, 'r');
  try {
    const b = await open(den, 'w');
    try {
      await a.read(d, 0, w.dau, 0); d.writeUInt32LE(w.dau - 8 + n, 4); d.writeUInt32LE(n, w.dau - 4); await b.writeFile(d);
      const k = Buffer.alloc(1 << 20); for (let i = 0; i < n;) { const { bytesRead: m } = await a.read(k, 0, Math.min(k.length, n - i), w.dau + i); if (!m) break; await b.writeFile(k.subarray(0, m)); i += m; }
    } finally { await b.close(); }
  } finally { await a.close(); }
  return dai;
}
function chepDoan(tu, den, w, bo, n) {
  const d = Buffer.alloc(w.dau), a = openSync(tu, 'r');
  try {
    const b = openSync(den, 'w');
    try {
      readSync(a, d, 0, w.dau, 0); d.writeUInt32LE(w.dau - 8 + n, 4); d.writeUInt32LE(n, w.dau - 4); writeSync(b, d);
      const k = Buffer.alloc(1 << 20); for (let i = 0; i < n;) { const m = readSync(a, k, 0, Math.min(k.length, n - i), w.dau + bo + i); if (!m) break; writeSync(b, k, 0, m); i += m; }
    } finally { closeSync(b); }
  } finally { closeSync(a); }
}

/** Cắt khoảng lặng hai đầu ngay trên tệp vừa đổi, để âm đặt ở giây nào thì vang lên đúng giây đó. db: thấp hơn đỉnh bấy nhiêu thì coi là lặng. */
export async function catLang(tep, dbDau = -45, dbCuoi = -55) {
  const w = docWav(tep); if (!w || w.bit !== 16 || w.ma !== 1 || w.dau !== 44) return;
  const khung = w.kenh * 2, o = Math.round(w.hz * .005), n = Math.floor(w.n / khung), dinh = new Uint16Array(Math.ceil(n / o)), h = openSync(tep, 'r');
  try { // đọc từng khúc 5 phần nghìn giây x 1000, để tệp 10 phút không ngốn bộ nhớ
    const b = Buffer.alloc(o * khung * 1000); for (let k = 0; k * o < n; k += 1000) { const doc = readSync(h, b, 0, Math.min(b.length, (n - k * o) * khung), 44 + k * o * khung); for (let i = 0; i + 1 < doc; i += 2) { const v = Math.abs(b.readInt16LE(i)), c = k + Math.floor(i / khung / o); if (v > dinh[c]) dinh[c] = v; } }
  } finally { closeSync(h); }
  const to = dinh.reduce((x, y) => Math.max(x, y), 0); if (to < 30) return;
  const a = Math.max(0, dinh.findIndex((v) => v > to * 10 ** (dbDau / 20)) * o - Math.round(w.hz * .015)), c = Math.min(n, (dinh.findLastIndex((v) => v > to * 10 ** (dbCuoi / 20)) + 1) * o + Math.round(w.hz * .08));
  const dau = a > w.hz * .03 ? a : 0, cuoi = n - c > w.hz * .1 ? c : n; if (!dau && cuoi === n) return;
  chepDoan(tep, `${tep}.cat`, w, dau * khung, (cuoi - dau) * khung); await doiTen(`${tep}.cat`, tep);
}

/** Đoán ngăn trong kho theo tên tệp rồi tới độ dài; người dùng đổi lại được ngay trên dòng vừa thêm. */
export function doanLoai(ten, dai) {
  const k = ` ${ten.normalize('NFD').replace(/\p{M}/gu, '').replace(/đ/gi, 'd').toLowerCase().replace(/[^a-z0-9]+/g, ' ')} `, c = ` ${ten.normalize('NFC').toLowerCase()} `;
  if (/ (giong noi|giong doc|loi thoai|thu am|voice|ghi am) /.test(k)) return 'giong';
  if (/ (nhac|bai hat|music|beat|bgm|remix|melody|soundtrack|instrumental|piano|guitar|karaoke) /.test(k) || / bài /.test(c) || (/ song /.test(k) && !/ (bien|nuoc|vo|xo) /.test(k))) return dai >= 3 ? 'nhac' : 'tieng_dong';
  if (dai >= 8 && / (mua (rung|rao|to|nho|roi|phun|giong)|tieng (mua|gio|suoi|bien|song)|song (bien|vo)|gio thoi|rain|wind|ocean|forest|ambience|ambient|chim hot|dam dong|pho xa) /.test(k)) return 'moi_truong';
  if (dai < 60 && / (tieng|coi|dong co|may no|sfx|sound|engine|horn|noise) /.test(k)) return 'tieng_dong';
  return dai >= 10 ? 'nhac' : 'tieng_dong';
}

/** ffmpeg đọc tệp lạ: chỉ đọc tệp trên máy, chỉ nhận định dạng âm thanh, nên danh sách phát hay đường mạng giấu trong tệp đều bị từ chối. */
export const thamSoNhap = (vao, ra) => ['-hide_banner', '-nostdin', '-y', '-loglevel', 'error', '-protocol_whitelist', 'file', '-format_whitelist', 'mp3,wav,w64,flac,ogg,aac,aiff,mov,matroska,webm,asf,amr', '-i', vao,
  '-map', '0:a:0', '-vn', '-sn', '-dn', '-map_metadata', '-1', '-map_chapters', '-1', '-t', String(DAI_NHAT + 1), '-ac', '2', '-ar', String(HZ), '-c:a', 'pcm_s16le', '-fflags', '+bitexact', '-flags:a', '+bitexact', '-f', 'wav', ra];

function nhanGiaTri(t, v) {
  if (t.kieu === 'so') return typeof v === 'number' && Number.isFinite(v) ? Math.min(t.max, Math.max(t.min, v)) : undefined;
  if (t.kieu === 'chon') return t.chon.some((c) => c.ma === v) ? v : undefined;
  if (t.kieu === 'mau') return typeof v === 'string' && /^#[0-9a-f]{6}$/i.test(v) ? v.toLowerCase() : undefined;
  if (t.kieu === 'bat') return typeof v === 'boolean' ? v : undefined;
  return typeof v === 'string' ? chu(v, t.dai ?? 20) : undefined;
}

/** Lớp tổng hợp do Claude ghép là dữ liệu tự do: chỉ giữ số, chữ ngắn, đúng/sai, danh sách ngắn. Bộ tạo âm tự kiểm nghĩa của từng trường. */
function donLop(x, sau = 0) {
  if (typeof x === 'number') return Number.isFinite(x) ? Math.max(-1e5, Math.min(1e5, x)) : undefined;
  if (typeof x === 'boolean') return x;
  if (typeof x === 'string') return x.length <= 40 ? chu(x, 40) : undefined;
  if (!x || typeof x !== 'object' || sau > 4) return undefined;
  if (Array.isArray(x)) return x.slice(0, 128).map((y) => donLop(y, sau + 1)).filter((y) => y !== undefined);
  return Object.fromEntries(Object.entries(x).slice(0, 32).filter(([k]) => /^[a-z][a-z0-9_]{0,23}$/i.test(k) && k !== 'constructor').map(([k, y]) => [k, donLop(y, sau + 1)]).filter(([, y]) => y !== undefined));
}

/** Đưa công thức về đúng kiểu, đúng khoảng; thiếu hay sai thì lấy của nen, rồi tới mặc định. */
export function docCongThucAm(d, nen = {}) {
  if (typeof d?.loai !== 'string' || !Object.hasOwn(BANG_AM.loai, d.loai)) throw new SaiYeuCau('Chưa rõ muốn tạo loại âm nào.');
  const L = BANG_AM.loai[d.loai], vao = d.gia_tri && typeof d.gia_tri === 'object' && !Array.isArray(d.gia_tri) ? d.gia_tri : {}, gia_tri = {};
  const lay = (o, t) => (Object.hasOwn(o, t.ma) ? nhanGiaTri(t, o[t.ma]) : undefined);
  for (const t of L.truong ?? []) gia_tri[t.ma] = lay(vao, t) ?? lay(nen, t) ?? t.mac_dinh;
  if (d.loai === 'tu_do') {
    const lop = (Array.isArray(vao.lop) ? vao.lop : Array.isArray(nen.lop) ? nen.lop : []).filter((x) => x && typeof x === 'object' && !Array.isArray(x)).slice(0, LOP_NHIEU_NHAT).map((x) => donLop(x));
    if (!lop.length) throw new SaiYeuCau('Âm này chưa có gì để phát. Tả lại rồi bấm Để Claude tạo.');
    const { lop: _, ...khac } = donLop(vao); Object.assign(gia_tri, Object.fromEntries(Object.entries(khac).filter(([k]) => !Object.hasOwn(gia_tri, k))), { lop });
  }
  return { nhom: 'am_thanh', loai: d.loai, ten: chu(d.ten, 60), gia_tri };
}
/** Âm Claude ghép tự do vẫn phải nằm trong một ngăn của kho. */
const nganKho = (ct, ngan) => (Object.hasOwn(LOAI_AM, ct.loai) ? ct.loai : typeof ngan === 'string' && Object.hasOwn(LOAI_AM, ngan) && ngan !== 'giong' ? ngan : 'tieng_dong');

let dau = null;
const dauMay = () => (dau ??= [MAY_AM, path.join(NGUON, 'tuy_chon_am.json')].reduce((h, f) => h.update(existsSync(f) ? readFileSync(f) : ''), createHash('sha256')).digest('hex'));

const LY_DO_GIONG = { thieu: 'Chưa có giọng đọc, nhân vật chỉ mấp máy miệng. Mở mục Cài đặt rồi bấm Cài phần còn thiếu để tải, hoặc thêm tệp giọng nói vào từng câu thoại.', python: 'Cần cài bộ dựng hình trước. Mở mục Cài đặt rồi bấm Cài phần còn thiếu.' };
/** Máy này đọc được tiếng Việt không, và anh: đọc được tiếng Anh không. Trả về { co, ly_do, anh: { co, tai_duoc } }. */
export async function kiemGiong() {
  if (!existsSync(path.join(NGUON, 'giong_noi.py'))) return { co: false, ly_do: LY_DO_GIONG.thieu, anh: { co: false, tai_duoc: false } };
  if (!existsSync(pythonMoiTruong())) return { co: false, ly_do: LY_DO_GIONG.python, anh: { co: false, tai_duoc: false } };
  let co = null, anh = null;
  await chay(pythonMoiTruong(), ['-c', 'import sys; sys.path.insert(0, sys.argv[1]); import giong_noi; print("@@GIONG", int(giong_noi.co_giong()), int(giong_noi.co_giong("en")))', NGUON], { cwd: NGUON, env: envDung(), hanGiay: 120, dong: (d) => { const m = /^@@GIONG ([01]) ([01])$/.exec(d); if (m) [co, anh] = [m[1] === '1', m[2] === '1']; } }).xong
    .then((r) => { if (co === null && r.hetGio) [co, anh] = [!!thuMucGiong(), !!thuMucGiongAnh()]; /* máy chậm chứ không phải thiếu: nhìn tệp giọng là biết */ if (co === null) console.error('Không hỏi được bộ giọng đọc:', r.loi ?? r.duoi.slice(-2).join(' ')); });
  return { ...(co ? { co: true, ly_do: '' } : { co: false, ly_do: LY_DO_GIONG.thieu }), anh: { co: !!anh, tai_duoc: !anh && taiDuocGiong() } };
}

export class KhoAm {
  constructor({ thuMuc = KHO_AM, claude = timClaude, taoAm } = {}) {
    this.goc = thuMuc; this.timClaude = claude; this.ds = new Map(); this.dang = {}; this.thu = path.join(MOI_TRUONG, 'thu_am'); this.taoAm = taoAm ?? ((...t) => this.chayMay(...t)); this.help = null; this.doi = Promise.resolve();
    this.napLai();
  }

  /** Đọc kho từ ổ đĩa; gọi lại sau khi lấy kho từ bản cũ. */
  napLai() {
    const thuMuc = this.goc;
    // Kho chỉ được tạo khi có âm đầu tiên.
    for (const ma of existsSync(thuMuc) ? readdirSync(thuMuc) : []) {
      if (/^tam_[a-f0-9]{8}$/.test(ma)) { try { if (Date.now() - statSync(path.join(thuMuc, ma)).mtimeMs > 3600e3) rmSync(path.join(thuMuc, ma), { recursive: true, force: true }); } catch { /* đang bị giữ: lần sau dọn */ } continue; }
      if (!MA_AM.test(ma)) continue;
      try {
        const c = JSON.parse(readFileSync(this.d(ma, 'am.json'), 'utf8')), w = docWav(this.d(ma, 'am.wav')); if (c.ma !== ma || !w) continue;
        let cong_thuc; try { cong_thuc = c.cong_thuc && docCongThucAm(c.cong_thuc); } catch { /* bảng đã đổi: âm vẫn nghe được, chỉ không chỉnh lại được */ }
        this.ds.set(ma, { ma, ten: docTenAm(c.ten), loai: Object.hasOwn(LOAI_AM, c.loai) ? c.loai : 'tieng_dong', dai: +w.dai.toFixed(2), byte: statSync(this.d(ma, 'am.wav')).size, luc: Number(c.luc) || 0, ...(cong_thuc ? { cong_thuc } : {}) });
      } catch { /* thư mục hỏng: bỏ qua, không xóa */ }
    }
    this.dangKy();
  }

  d(ma, ...ten) { return path.join(this.goc, ma, ...ten); }
  dangKy() { AM.clear(); for (const { ma, ten, loai, dai } of this.ds.values()) AM.set(ma, { ma, ten, loai, dai, duong: this.d(ma, 'am.wav') }); }
  lay(ma) { const c = this.ds.get(ma); if (!c) throw Object.assign(new SaiYeuCau('Không tìm thấy âm này trong kho.'), { ma: 404 }); return c; }
  danhSach() { return [...this.ds.values()].sort((a, b) => b.luc - a.luc); }
  tomTat() { return { ds: this.danhSach(), byte: [...this.ds.values()].reduce((n, c) => n + c.byte, 0), loai: LOAI_AM, bang: BANG_AM, tao_duoc: existsSync(MAY_AM) && Object.keys(BANG_AM.loai).length > 0, nang_nhat: NANG_NHAT }; }
  tepThu(khoa) { return /^[a-f0-9]{24}$/.test(khoa) ? path.join(this.thu, `${khoa}.wav`) : null; }

  kiemTen(ten, tru) { if ([...this.ds.values()].some((c) => c.ma !== tru && thuong(c.ten) === thuong(ten))) throw new SaiYeuCau(`Trong kho đã có âm tên “${ten}”. Chọn tên khác.`); }
  tenTrong(ten) { const co = new Set([...this.ds.values()].map((c) => thuong(c.ten))); let t = ten, i = 2; while (co.has(thuong(t))) t = `${catChu(ten, 55)} ${i++}`; return t; }
  kiemCho() { if (this.ds.size >= NHIEU_AM) throw new SaiYeuCau(`Kho đã đủ ${NHIEU_AM} âm. Xóa bớt âm không dùng.`); }
  /** Ghi vào kho lần lượt từng âm, nên hai trang mở cùng lúc không đặt trùng tên. */
  lanLuot(f) { const r = this.doi.then(f); this.doi = r.catch(() => {}); return r; }

  /** Thư mục tạm nằm ngay trong kho để bước cuối chỉ là đổi tên: hoặc có đủ âm, hoặc không có gì. */
  async voiTam(f) {
    const tam = this.d(`tam_${randomBytes(4).toString('hex')}`); mkdirSync(tam, { recursive: true });
    try { return await f(tam); } catch (e) { throw e.code === 'ENOSPC' ? HET_DIA() : e; } finally { try { rmSync(tam, { recursive: true, force: true, maxRetries: 3, retryDelay: 100 }); } catch { /* đang bị giữ: lần mở sau dọn */ } }
  }

  async catVao(tam, c) {
    const w = docWav(path.join(tam, 'am.wav'));
    let ma; do { ma = `am_${randomBytes(3).toString('hex')}`; } while (this.ds.has(ma) || existsSync(this.d(ma)));
    const m = { ma, ...c, dai: +w.dai.toFixed(2), byte: statSync(path.join(tam, 'am.wav')).size, luc: Date.now() };
    writeFileSync(path.join(tam, 'am.json'), JSON.stringify(m, null, 1)); await doiTen(tam, this.d(ma));
    this.ds.set(ma, m); this.dangKy(); return m;
  }

  /** luong: dữ liệu nhị phân của tệp, đọc từng khúc. Tên tệp chỉ dùng để đặt tên âm, không dùng làm đường dẫn. */
  async nhap(luong, { ten, loai, tinHieu } = {}) {
    if (loai) docLoai(loai); this.kiemCho();
    return this.voiTam(async (tam) => {
      const vao = path.join(tam, 'vao'), ra = path.join(tam, 'am.wav'), ghi = await open(vao, 'w'); let n = 0;
      try {
        for await (const c of luong) {
          if ((n += c.length) > NANG_NHAT) throw Object.assign(new SaiYeuCau('Tệp này nặng hơn 100 MB. Cắt ngắn hoặc lưu thành MP3 rồi thêm lại.'), { ma: 413 });
          await ghi.writeFile(c);
        }
      } catch (e) { if (e instanceof SaiYeuCau || e.code === 'ENOSPC') throw e; console.error('Nhận tệp bị ngắt:', e.message); throw DA_DUNG(); } finally { await ghi.close(); }
      if (tinHieu?.aborted) throw DA_DUNG();
      if (!n) throw new SaiYeuCau('Tệp này rỗng.');
      const r = await this.motFf(() => chay(timFfmpeg(), thamSoNhap(vao, ra), { cwd: tam, env: envDung(), hanGiay: 180, tinHieu }).xong), w = r.ma === 0 ? docWav(ra) : null, noi = r.duoi.join(' ');
      if (tinHieu?.aborted) throw DA_DUNG();
      if (/no space left/i.test(noi)) throw HET_DIA();
      if (r.hetGio) throw new SaiYeuCau('Tệp này đọc lâu quá nên app đã dừng. Lưu lại thành MP3 hoặc WAV rồi thêm lại.');
      if (r.loi) { console.error('Không chạy được ffmpeg:', r.loi); throw new SaiYeuCau('App chưa có phần đọc tệp âm thanh. Mở mục Cài đặt rồi bấm Cài phần còn thiếu.'); }
      if (!w) { console.error('Không đọc được tệp âm thanh:', noi.slice(0, 400)); throw new SaiYeuCau(/matches no streams/i.test(noi) ? 'Tệp này không có tiếng.' : 'Không đọc được tệp này. Hãy dùng tệp MP3, WAV, M4A, OGG hoặc FLAC.'); }
      if (w.dai > DAI_NHAT + .5) throw new SaiYeuCau('Âm này dài hơn 10 phút. Cắt ngắn rồi thêm lại.');
      if (w.dai < .03) throw new SaiYeuCau('Tệp này không có tiếng.');
      rmSync(vao, { force: true });
      const t = chu(String(ten ?? '').replace(/^.*[\\/]/, '').replace(/\.[a-z0-9]{2,5}$/i, ''), 60) || 'Âm mới';
      const l = loai || doanLoai(t, w.dai); if (l === 'nhac' || l === 'moi_truong') await catLang(ra, -60, -65); else await catLang(ra);
      return this.lanLuot(() => { this.kiemCho(); return this.catVao(tam, { ten: this.tenTrong(t), loai: l }); });
    });
  }
  /** Mỗi lúc đổi một tệp, để thêm hai chục tệp không làm máy đứng. */
  motFf(f) { const r = (this.ff ?? Promise.resolve()).then(f); this.ff = r.catch(() => {}); return r; }

  sua(ma, d) {
    return this.lanLuot(async () => {
      const c = this.lay(ma), m = { ...c };
      if (d?.ten !== undefined) { m.ten = docTenAm(d.ten); this.kiemTen(m.ten, ma); }
      if (d?.loai !== undefined) m.loai = docLoai(d.loai);
      return this.ghiThe(m);
    });
  }
  async ghiThe(m) { const f = this.d(m.ma, 'am.json'); try { writeFileSync(`${f}.tam`, JSON.stringify(m, null, 1)); await doiTen(`${f}.tam`, f); } catch (e) { rmSync(`${f}.tam`, { force: true }); throw e; } this.ds.set(m.ma, m); this.dangKy(); return m; }

  /** Phim đã làm giữ bản chép riêng nên xóa ở đây không hỏng phim cũ. */
  xoa(ma) { this.lay(ma); rmSync(this.d(ma), { recursive: true, force: true, maxRetries: 5, retryDelay: 200 }); this.ds.delete(ma); this.dangKy(); }

  /** Mỗi loại việc một lượt: bấm lại thì lượt cũ dừng. */
  async mot(loai, tinHieu, f) {
    this.dang[loai]?.abort(THAY);
    const a = this.dang[loai] = new AbortController(), th = AbortSignal.any([a.signal, ...(tinHieu ? [tinHieu] : [])]);
    try { const r = await f(th); if (th.aborted) throw new Error(); return r; } catch (e) { if (th.aborted) throw a.signal.reason === THAY && !tinHieu?.aborted ? new SaiYeuCau('Một cửa sổ khác vừa tạo âm khác nên lượt này dừng. Bấm lại một lần nữa.') : DA_DUNG(); throw e; } finally { if (this.dang[loai] === a) delete this.dang[loai]; }
  }
  dung() { for (const a of Object.values(this.dang)) a.abort(); }

  khoa(ct) { return createHash('sha256').update(JSON.stringify([dauMay(), ct.loai, ct.gia_tri])).digest('hex').slice(0, 24); }

  async chayMay(vao, ra, th) {
    if (!existsSync(pythonMoiTruong())) throw new SaiYeuCau('Bộ dựng hình chưa được cài. Mở mục Cài đặt rồi bấm Cài phần còn thiếu.');
    if (!existsSync(MAY_AM)) throw new SaiYeuCau('Bản app này chưa có phần tạo âm thanh.');
    const r = await chay(pythonMoiTruong(), [MAY_AM, vao, ra], { cwd: NGUON, env: envDung(), hanGiay: 120, tinHieu: th }).xong;
    if (th.aborted) throw DA_DUNG();
    if (r.ma !== 0) { console.error('Tạo âm thanh lỗi:', r.loi ?? r.duoi.slice(-6).join('\n')); throw /no space left/i.test(r.duoi.join(' ')) ? HET_DIA() : new SaiYeuCau(r.hetGio ? 'Tạo âm lâu quá nên app đã dừng. Chọn thời lượng ngắn hơn rồi bấm Nghe thử lại.' : 'Chưa tạo được âm này. Đổi vài lựa chọn, hoặc bắt đầu từ một mẫu khác rồi bấm Nghe thử lại.'); }
  }

  /** Dựng một âm để nghe thử; cùng công thức thì dùng lại. */
  async xem(d, tinHieu, viec = 'xem') {
    const ct = docCongThucAm(d), khoa = this.khoa(ct), f = this.tepThu(khoa); let w = docWav(f);
    if (!w) await this.mot(viec, tinHieu, async (th) => {
      mkdirSync(this.thu, { recursive: true });
      const goc = path.join(this.thu, `lam_${randomBytes(4).toString('hex')}`);
      try { writeFileSync(`${goc}.json`, JSON.stringify(ct)); await this.taoAm(`${goc}.json`, `${goc}.wav`, th); w = docWav(`${goc}.wav`); if (!w || !w.n) throw new SaiYeuCau('Chưa tạo được âm này. Đổi vài lựa chọn rồi bấm Nghe thử lại.'); await doiTen(`${goc}.wav`, f); } catch (e) { throw e.code === 'ENOSPC' ? HET_DIA() : e; } finally { for (const x of ['.json', '.wav']) rmSync(goc + x, { force: true }); }
      this.donThu(khoa);
    });
    return { khoa, dai: +w.dai.toFixed(2) };
  }
  donThu(giu) {
    try { const ds = readdirSync(this.thu).filter((f) => !f.startsWith(giu)).map((t) => { const f = path.join(this.thu, t); return [f, statSync(f).mtimeMs]; }).sort((a, b) => b[1] - a[1]); ds.forEach(([f, luc], i) => { if (f.endsWith('.wav') && !path.basename(f).startsWith('lam_') ? i >= 30 : Date.now() - luc > 3600e3) rmSync(f, { force: true }); }); } catch { /* đang bị giữ: lần sau dọn */ }
  }

  /** Lưu âm vừa tạo. Có ma: thay âm đó bằng bản mới, phim đã làm không đổi. */
  async luu(d, tinHieu) {
    const ct = docCongThucAm(d), ten = docTenAm(d.ten); if (d.ma) this.lay(d.ma); else this.kiemCho(); this.kiemTen(ten, d.ma);
    const { khoa } = await this.xem(ct, tinHieu, 'luu'), loai = nganKho(ct, d.ngan), cong_thuc = { ...ct, ten };
    return this.lanLuot(async () => {
      if (tinHieu?.aborted) throw DA_DUNG();
      this.kiemTen(ten, d.ma);
      if (!d.ma) { this.kiemCho(); return this.voiTam((tam) => { copyFileSync(this.tepThu(khoa), path.join(tam, 'am.wav')); return this.catVao(tam, { ten, loai, cong_thuc }); }); }
      this.lay(d.ma); const f = this.d(d.ma, 'am.wav'); try { copyFileSync(this.tepThu(khoa), `${f}.tam`); await doiTen(`${f}.tam`, f); } catch (e) { rmSync(`${f}.tam`, { force: true }); throw e.code === 'ENOSPC' ? HET_DIA() : e; }
      return this.ghiThe({ ...this.lay(d.ma), ten, loai, cong_thuc, dai: +docWav(f).dai.toFixed(2), byte: statSync(f).size, luc: Date.now() });
    });
  }

  async goiY(d, tinHieu) {
    let goc = null; if (d?.sua === true) goc = docCongThucAm(d);
    const ta = String(d?.mo_ta ?? '').normalize('NFC').replace(/[\u0000-\u0008\u000b-\u001f\u007f]/g, ' ').trim().slice(0, 2000);
    if (!ta) throw new SaiYeuCau('Hãy tả vài chữ về âm bạn muốn tạo.');
    if (!Object.keys(BANG_AM.loai).length) throw new SaiYeuCau('Bản app này chưa có phần tạo âm thanh.');
    const model = docModel(d.model), c = this.timClaude();
    if (!c) throw new SaiYeuCau('Chưa thấy Claude Code trên máy này. Mở mục Cài đặt để xem cách cài.');
    return this.mot('goi_y', tinHieu, async (th) => {
      this.help ??= await docHelp(c, { env: envClaude(), tinHieu: th });
      const goi = async (m) => {
        let kq = null, ts;
        try { ts = thamSoGoiY({ help: this.help, model: m }); } catch (e) { this.help = null; throw e; }
        const r = await chay(c.lenh, [...c.truoc, ...ts], { cwd: PHIM3D, env: envClaude(), vao: nhacTaoAm(ta, goc), hanGiay: 300, tinHieu: th, dong: (x, tu) => { const e = tu === 'ra' && docSuKien(x); if (e?.ketQua) kq = e.ketQua; } }).xong;
        return { r, kq };
      };
      let { r, kq } = await goi(model === 'tu_dong' ? 'claude-sonnet-5-6' : model);
      if (model === 'tu_dong' && kq?.loi && khongCoModel(kq.chu)) ({ r, kq } = await goi('mac_dinh'));
      if (th.aborted) throw new Error();
      if (!kq || kq.loi || r.ma !== 0) throw new SaiYeuCau(r.hetGio ? 'Claude trả lời quá lâu. Thử lại sau.' : giaiThichLoi(kq?.chu || r.loi || r.duoi.filter((x) => !x.startsWith('{')).slice(-3).join(' '), 'Để Claude tạo'));
      return docGoiYAm(kq.chu, goc);
    });
  }
}

/** goc: bản đang sửa; giá trị Claude không nhắc tới thì giữ nguyên. */
export function docGoiYAm(s, goc) {
  let j = null; const LOI = 'Claude chưa trả về đúng mẫu. Bấm lại lần nữa, hoặc tả rõ hơn.';
  try { j = JSON.parse(s.slice(s.indexOf('{'), s.lastIndexOf('}') + 1)); } catch { /* xử lý ngay dưới */ }
  if (!j || typeof j !== 'object' || typeof j.gia_tri !== 'object' || !j.gia_tri || Array.isArray(j.gia_tri) || typeof j.loai !== 'string' || !Object.hasOwn(BANG_AM.loai, j.loai)) throw new SaiYeuCau(LOI);
  let ct; try { ct = docCongThucAm({ loai: j.loai, ten: j.ten ?? goc?.ten, gia_tri: j.gia_tri }, goc?.loai === j.loai ? goc.gia_tri : {}); } catch { throw new SaiYeuCau(LOI); }
  return { ...ct, ngan: nganKho(ct, j.ngan), loi_nhan: chu(j.loi_nhan, 300) };
}

export function nhacTaoAm(ta, goc) {
  const mo = (t) => ({ chon: () => `một trong: ${t.chon.map((c) => `"${c.ma}" (${c.ten})`).join(', ')}`, so: () => `số từ ${t.min} đến ${t.max}`, bat: () => 'true hoặc false', chu: () => `chữ, tối đa ${t.dai ?? 20} ký tự`, mau: () => 'màu "#rrggbb"' }[t.kieu]());
  return `Bạn giúp người dùng app làm phim hoạt hình tạo một âm thanh bằng cách điền công thức cho bộ tổng hợp âm. Không dùng công cụ nào. Chỉ trả lời đúng một đối tượng JSON, không thêm chữ nào khác:
{"loai": "...", "ten": "tên tiếng Việt ngắn, 2 đến 5 chữ", "ngan": "tieng_dong, moi_truong hoặc nhac", "gia_tri": {...}, "loi_nhan": "một câu cho người dùng, chỉ khi có điều họ xin mà bộ tổng hợp không làm được"}

Quy tắc:
- Âm phải nghe ra ngay là thứ người dùng tả, vui tươi, không chói tai. Loại có sẵn trong bảng làm được thì dùng loại đó; không thì dùng "tu_do" ghép nhiều lớp.
- Không bắt chước giọng người thật, không chép giai điệu, tiếng hiệu của thương hiệu, phim hay game có chủ. Người dùng xin thứ đó thì làm bản gốc khác hẳn và nói rõ trong loi_nhan.
${Object.entries(BANG_AM.loai).map(([k, l]) => `\nLOẠI "${k}": ${l.ten}${l.ta ? `. ${l.ta}` : ''}\n${(l.truong ?? []).map((t) => `- ${t.ma}: ${t.ten}, ${mo(t)}${t.ta ? `. ${t.ta}` : ''}`).join('\n')}${l.huong_dan ? `\n${typeof l.huong_dan === 'string' ? l.huong_dan : JSON.stringify(l.huong_dan)}` : ''}`).join('\n')}
${goc ? `\nĐÂY LÀ LẦN SỬA. Giữ nguyên mọi thứ người dùng không nhắc tới. Người dùng tả một tiếng khác hẳn thì làm mới từ đầu. Bản hiện tại:\n${JSON.stringify({ loai: goc.loai, ten: goc.ten, gia_tri: goc.gia_tri })}\n` : ''}
NGƯỜI DÙNG TẢ ÂM THANH
<mo_ta>
${ta}
</mo_ta>`;
}
