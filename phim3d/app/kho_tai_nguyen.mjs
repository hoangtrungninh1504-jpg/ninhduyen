// Kho tài nguyên: nhân vật, bối cảnh, đồ vật 3D, hình ảnh. Thêm từ tệp ngoài, chỉnh, xóa vào thùng rác, khôi phục, chia sẻ bằng tệp .ntv.
// Mọi thứ nằm trên máy này. Mỗi loại là một "ngăn"; loại mới (âm thanh, logo) chỉ cần kho.cam(ngăn) là có đủ danh sách, xóa, khôi phục, chia sẻ.
//
// Một ngăn: { ma, ten, mau (biểu thức khớp mã), danhSach(), d(ma, ...tên tệp), quen(ma), nap(ma, tenTrong), the (tên tệp thẻ .json), tep (các tệp khác được chia sẻ),
//             docThe(thẻ, ma, tenTrong) -> thẻ sạch để ghi khi nhập, kiemTep(tên, đường dẫn)?, sua(ma, d) -> việc làm thêm sau khi lưu?, chepDi(ma, đích)?, chepVe(nguồn, ma)? }
//
// API (server.mjs), lỗi trả về { loi }:
//   Động tác (muc 'dong_tac'): món có sẵn mã ds_..., món của người dùng mã dt_xxxxxx thêm từ tệp *.dongtac.json; anh là 16 dáng xếp 4 x 4, giay là số giây một lượt, khung là dáng đại diện.
//   GET  /api/kho-tn                      { muc: [{ ma, ten }], mon: [{ ma, muc, loai, ten, tinh, nguon: 'san'|'rieng', an, anh, luc,
//                                           đồ vật: goc, kich [ngang, dài, cao] mét, chinh { co, xoay, lat, mau }, tam_giac; hình ảnh: rong, cao }], rac: [... xoa_luc, con_ngay], gioi_han }
//   POST /api/kho-tn/nhap                 thân là tệp, đầu x-ten-tep (mã hóa URI) -> { mon: [mã], nhac, trung: [{ i, ma, ten }] }
//                                         trung: món thứ i trong tệp đã có trong kho nên chưa thêm; gửi lại kèm đầu x-van-them: 0,2 để vẫn thêm đúng các món đó
//   POST /api/kho-tn/{xoa|khoi-phuc|xoa-han|xuat}   { ma: [...] }; xuat -> { tep } để tải
//   POST /api/kho-tn/<mã>/sua             { ten?, chinh?, nhan_vat? (động tác: vẽ hình xem thử trên nhân vật mẫu này, vẽ xong mới trả lời) };   GET /api/kho-tn/<mã>/luoi
import { KHOA } from './khoa_nang.mjs';
import { chepTep, xoaDan } from './khong_dung.mjs';
import { createHash, randomBytes } from 'node:crypto';
import { closeSync, copyFileSync, createReadStream, existsSync, fstatSync, mkdirSync, openSync, readFileSync, readSync, readdirSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { copyFile, cp, mkdir, open, readFile, rename, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { promisify } from 'node:util';
import zlib from 'node:zlib';
import { chay, doiTen } from './tien_trinh.mjs';
import { MOI_TRUONG, PHIM3D, coNhanh, envDung, pythonMoiTruong, timFfmpeg } from './moi_truong.mjs';
import { AN, BOI_CANH, SaiYeuCau, THU, TN, XE, kichLat } from './kho.mjs';
import { MAU } from './mau_san.mjs';
import { docCongThuc } from './tu_tao.mjs';
import { chuanBiCanh } from './canh_nhanh.mjs';
import { NGUOI_MAU, docDongTac, dsSanDT, thamSoGhep, theSan, xemCuaToi } from './dong_tac_kho.mjs';
import { veNhanh } from './ve_nhanh.mjs';
import { DO_SAN, dsDoSan, tepDoSan, theDoSan } from './do_san.mjs';

export const KHO_TN = process.env.NTV_KHO_TN || path.join(PHIM3D, 'kho_tn');
export const NANG_NHAT = 200 * 1024 * 1024, NGAY_GIU = 30;
const NHIEU_MON = 500, NHIEU_GOI = 100, GIU_GOC = 60 * 1024 * 1024, CANH_ANH = 2048, NGAY = 86400e3;
const DUOI_3D = ['glb', 'gltf', 'fbx', 'obj', 'ply', 'stl'], DUOI_ANH = ['png', 'jpg', 'jpeg', 'webp', 'bmp', 'gif', 'tif', 'tiff'];
const HIEU = Buffer.from('NTVKHO1\n', 'latin1');
const DA_DUNG = () => new SaiYeuCau('Đã dừng.'), HET_DIA = () => Object.assign(new SaiYeuCau('Ổ đĩa đã đầy. Dọn bớt chỗ trống rồi thử lại.'), { code: 'ENOSPC' }), dayDia = (e) => (e?.code === 'ENOSPC' ? HET_DIA() : e);
const QUA_NANG = () => Object.assign(new SaiYeuCau('Tệp này nặng hơn 200 MB. Hãy dùng bản nhẹ hơn.'), { ma: 413 });
const HONG_NTV = () => new SaiYeuCau('Tệp .ntv này bị hỏng hoặc không phải của app. Hãy xin người gửi xuất lại.');
const thuong = (s) => s.normalize('NFC').toLowerCase();
const chu = (s, dai) => String(s ?? '').normalize('NFC').replace(/[\u0000-\u001f\u007f<>`"]/g, ' ').replace(/\s+/g, ' ').trim().slice(0, dai).trim();
const so = (x, a, b) => (typeof x === 'number' && Number.isFinite(x) ? Math.min(b, Math.max(a, x)) : undefined);
const soGon = (x) => +x.toFixed(3);
const laVat = (x) => !!x && typeof x === 'object' && !Array.isArray(x);

/** Tệp hay gặp mà app chưa đọc được: nói rõ bước tiếp theo. */
const QUA_GLB = 'Mở tệp bằng phần mềm đã tạo ra nó, bấm Xuất (Export), chọn kiểu GLB rồi thêm tệp đó.', LUU_JPG = 'Mở ảnh trên máy, lưu lại thành JPG rồi thêm lại.', GIAI_NEN = 'Giải nén tệp này rồi thêm các tệp bên trong.';
export const CACH = { blend: 'App không mở được tệp Blender. Trong Blender, bấm File, Export, glTF 2.0 để lưu thành .glb rồi thêm tệp đó.',
  ...Object.fromEntries(['skp', 'max', 'ma', 'mb', 'c4d', '3ds', 'dae', '3mf', 'step', 'stp', 'usd', 'usdz', 'dwg', 'dxf'].map((k) => [k, `App chưa đọc được tệp .${k}. ${QUA_GLB}`])),
  heic: `Ảnh iPhone (HEIC) app chưa đọc được. ${LUU_JPG}`, heif: `Ảnh iPhone (HEIF) app chưa đọc được. ${LUU_JPG}`, ...Object.fromEntries(['avif', 'svg', 'psd', 'ai', 'pdf'].map((k) => [k, `App chưa đọc được tệp .${k}. ${LUU_JPG}`])),
  ...Object.fromEntries(['rar', '7z', 'tar', 'gz'].map((k) => [k, GIAI_NEN])) };

/** Cỡ, xoay, lật, màu người dùng chỉnh cho một đồ vật; thiếu hay sai thì giữ của nen. */
export function docChinh(d, nen = {}) {
  const v = laVat(d) ? d : {}, x = so(v.xoay, -1e6, 1e6);
  return { co: soGon(so(v.co, .05, 20) ?? nen.co ?? 1), xoay: x === undefined ? nen.xoay ?? 0 : soGon(((x % 360) + 360) % 360),
    lat: Array.isArray(v.lat) && v.lat.length === 2 && v.lat.every((g) => [0, 90, 180, 270].includes(g)) ? [...v.lat] : [...(nen.lat ?? [0, 0])],
    mau: v.mau === null ? null : typeof v.mau === 'string' && /^#[0-9a-f]{6}$/i.test(v.mau) ? v.mau.toLowerCase() : nen.mau ?? null };
}
/** Bộ dựng không nhận món rộng hơn 60 mét, nên cỡ dừng ở đó để số đo trong app khớp với phim. */
const vuaCo = (goc, c) => ({ ...c, co: Math.max(.001, soGon(Math.min(c.co, 60 / Math.max(...goc, .001)))) });
const nhan3 = (g, co) => g.map((x) => soGon(x * co));
const tenTuTep = (s) => { const t = chu(String(s ?? '').replace(/^.*[\\/]/, '').replace(/\.[a-z0-9]{1,5}$/i, '').replace(/[_-]+/g, ' '), 60); return t ? t[0].toUpperCase() + t.slice(1) : ''; };
const docJson = (f) => JSON.parse(readFileSync(f, 'utf8'));
const xoaHet = (f) => rmSync(f, { recursive: true, force: true, maxRetries: 5, retryDelay: 100 }); // chỉ cho vỏ rỗng lúc mở app; việc khác dùng xoaDan để trang không đứng
/** Ghi ra tệp .tam rồi mới đổi tên: đĩa đầy giữa chừng thì tệp cũ còn nguyên và không để lại tệp dở. */
const ghiJson = async (f, x) => { try { writeFileSync(`${f}.tam`, JSON.stringify(x, null, 1)); await doiTen(`${f}.tam`, f); } catch (e) { try { rmSync(`${f}.tam`, { force: true }); } catch { /* đang bị giữ */ } throw e; } };
const bam = async (f) => { const b = createHash('sha256'); for await (const k of createReadStream(f, { highWaterMark: 1 << 20 })) b.update(k); return b.digest('hex'); };
const laBam = (x) => typeof x === 'string' && /^[a-f0-9]{64}$/.test(x), docDau = (d) => (Array.isArray(d) ? [...new Set(d.filter(laBam))].slice(0, 6) : []);
/** Chuyển cả thư mục. Khác ổ đĩa thì chép đủ rồi mới xóa bản cũ. */
async function chuyen(tu, den) {
  await mkdir(path.dirname(den), { recursive: true }); await xoaDan(den);
  try { await doiTen(tu, den); } catch (e) {
    if (e.code !== 'EXDEV') throw e;
    const tam = `${den}.tam`; await xoaDan(tam); await cp(tu, tam, { recursive: true }); await rename(tam, den); await xoaDan(tu);
  }
}

/* ── Đọc tệp lạ ── */
/** Cỡ ảnh PNG, hoặc null khi không phải PNG lành. */
export function coPng(f) {
  try { const b = Buffer.alloc(24), h = openSync(f, 'r'); try { readSync(h, b, 0, 24, 0); } finally { closeSync(h); } return b.toString('latin1', 0, 8) === '\x89PNG\r\n\x1a\n' && b.toString('latin1', 12, 16) === 'IHDR' ? { rong: b.readUInt32BE(16), cao: b.readUInt32BE(20) } : null; } catch { return null; }
}
/** Loại ảnh theo nội dung, không tin đuôi tệp. */
function loaiAnh(f) {
  const b = Buffer.alloc(16), h = openSync(f, 'r'); try { readSync(h, b, 0, 16, 0); } finally { closeSync(h); }
  const s = b.toString('latin1');
  if (s.startsWith('\x89PNG\r\n\x1a\n')) return 'png_pipe';
  if (s.startsWith('\xff\xd8\xff')) return 'jpeg_pipe';
  if (s.startsWith('RIFF') && s.slice(8, 12) === 'WEBP') return 'webp_pipe';
  if (/^GIF8[79]a/.test(s)) return 'gif';
  if (s.startsWith('BM')) return 'bmp_pipe';
  if (s.startsWith('II*\0') || s.startsWith('MM\0*')) return 'tiff_pipe';
  return /^....ftyp(heic|heix|mif1|avif)/s.test(s) ? 'la' : null;
}
/** ffmpeg chỉ được đọc đúng một tệp trên máy, đúng loại đã nhận ra, có giới hạn số điểm ảnh. */
export const thamSoAnh = (kieu, vao, ra, canh) => ['-hide_banner', '-nostdin', '-y', '-loglevel', 'error', '-protocol_whitelist', 'file', '-max_pixels', '150000000', '-f', kieu, '-i', vao, '-map', '0:v:0', '-frames:v', '1', '-map_metadata', '-1',
  '-vf', `scale=w='min(${canh},iw)':h='min(${canh},ih)':force_original_aspect_ratio=decrease:flags=lanczos,format=${/jpeg|bmp/.test(kieu) ? 'rgb24' : 'rgba'}`, '-c:v', 'png', '-update', '1', '-f', 'image2', ra];

const moNen = promisify(zlib.inflateRaw);
/** Mở tệp .zip: trả về [{ ten, dai, lay(), layDan() }]; layDan giải nén ở luồng khác nên trang không đứng với tệp nặng. Chặn tệp có mật khẩu, đường dẫn thoát ra ngoài và tệp nén nở quá lớn. */
export function docZip(b, { toiDa = 3 * NANG_NHAT, nhieu = 4000 } = {}) {
  const HONG = () => new SaiYeuCau('Tệp nén này bị hỏng. Hãy tải lại rồi thêm lần nữa.');
  let e = -1; for (let i = b.length - 22; i >= Math.max(0, b.length - 65557); i--) if (b.readUInt32LE(i) === 0x06054b50) { e = i; break; }
  if (e < 0) throw HONG();
  const n = b.readUInt16LE(e + 10), ra = []; let p = b.readUInt32LE(e + 16), tong = 0;
  if (n > nhieu) throw new SaiYeuCau('Tệp nén có quá nhiều tệp bên trong. Chỉ nén một món rồi thêm lại.');
  try {
    for (let i = 0; i < n; i++) {
      if (b.readUInt32LE(p) !== 0x02014b50) throw HONG();
      const co = b.readUInt16LE(p + 8), kieu = b.readUInt16LE(p + 10), nen = b.readUInt32LE(p + 20), dai = b.readUInt32LE(p + 24), dt = b.readUInt16LE(p + 28), tai = b.readUInt32LE(p + 42), ten = b.toString('utf8', p + 46, p + 46 + dt).replace(/\\/g, '/');
      p += 46 + dt + b.readUInt16LE(p + 30) + b.readUInt16LE(p + 32);
      if (ten.endsWith('/') || /(^|\/)(__MACOSX|\.)/.test(ten)) continue;
      if (co & 1) throw new SaiYeuCau('Tệp nén này có mật khẩu. Giải nén rồi thêm tệp bên trong.');
      if ((tong += dai) > toiDa) throw QUA_NANG();
      const d = () => { if (b.readUInt32LE(tai) !== 0x04034b50) throw HONG(); const a = tai + 30 + b.readUInt16LE(tai + 26) + b.readUInt16LE(tai + 28); return b.subarray(a, a + nen); }, toi = { maxOutputLength: Math.max(1, dai) }, dung = (x) => { if (!x || x.length !== dai) throw HONG(); return x; };
      ra.push({ ten, dai, lay: () => { const k = d(); let x; try { x = kieu === 0 ? k : kieu === 8 ? zlib.inflateRawSync(k, toi) : null; } catch { x = null; } return dung(x); },
        layDan: async () => { const k = d(); return dung(kieu === 0 ? k : kieu === 8 ? await moNen(k, toi).catch(() => null) : null); } });
    }
  } catch (x) { throw x instanceof SaiYeuCau ? x : HONG(); }
  return ra;
}

/** luoi.npz từ máy khác: chỉ gồm mảng số thật sự đủ dài, không có dữ liệu chạy được (pickle), không nở quá lớn. */
export async function npzLanh(f) {
  try {
    const ds = docZip(await readFile(f), { toiDa: NANG_NHAT, nhieu: 40 }), lanh = async ({ ten, layDan }) => {
      if (!/^[A-Za-z0-9_]{1,40}\.npy$/.test(ten)) return false;
      const x = await layDan(); if (x.toString('latin1', 0, 6) !== '\x93NUMPY') return false;
      const v1 = x[6] === 1, n = v1 ? x.readUInt16LE(8) : x.readUInt32LE(8), dau = (v1 ? 10 : 12) + n, t = x.toString('latin1', v1 ? 10 : 12, dau);
      const k = /'descr':\s*'([<>|=]?)([bifuUS])(\d+)'/.exec(t), s = /'shape':\s*\(([\d,\s]*)\)/.exec(t); if (!k || !s) return false;
      const dai = s[1].split(',').map((y) => y.trim()).filter(Boolean).reduce((a, y) => a * +y, 1) * +k[3] * (k[2] === 'U' ? 4 : 1);
      return x.length - dau === dai;
    };
    if (!ds.length) return false; for (const x of ds) if (!await lanh(x)) return false; return true;
  } catch { return false; }
}

/* ── Các ngăn ── */
/** Ngăn của Xưởng tự tạo. Ghi thẳng vào kho của Xưởng để trang Tự tạo và phim thấy ngay. */
export const nganTuTao = (xuong, nhom, ten) => ({
  ma: nhom, ten, mau: nhom === 'nhan_vat' ? /^nv_[a-z0-9]{6}$/ : /^bc_[a-z0-9]{6}$/, the: 'cong_thuc.json', tep: nhom === 'nhan_vat' ? ['anh.png', 'luoi.npz'] : ['anh.png'], ...(nhom === 'nhan_vat' ? { khongBuoc: ['luoi.npz'], kiemTep: (t, f) => t !== 'luoi.npz' || npzLanh(f) } : {}),
  danhSach: () => xuong.danhSach().filter((c) => c.nhom === nhom).map((c) => ({ ma: c.ma, loai: c.loai, ten: c.ten, tinh: c.tinh, luc: c.luc, anh: c.anh ? `/anh-rieng/${c.ma}.png` : null, anh_trong: c.anh_trong ? `/anh-rieng/${c.ma}.trong.png` : undefined })),
  d: (...t) => xuong.d(...t),
  quen(ma) { xuong.ds.delete(ma); xuong.dangKy(); },
  docThe(t, ma, tenTrong) { const c = docCongThuc(t); if (c.nhom !== nhom || !c.ten) throw HONG_NTV(); return { ...c, ten: tenTrong(c.ten, 40), ma, luc: Date.now() }; },
  /** Món y hệt đã có trong kho: cùng tên, cùng công thức. */
  trung(t) { const c = docCongThuc(t), k = JSON.stringify([c.loai, c.ten, c.gia_tri, c.nan, c.khoi, c.nan_xe, c.tep]); return xuong.danhSach().find((x) => x.nhom === nhom && JSON.stringify([x.loai, x.ten, x.gia_tri, x.nan, x.khoi, x.nan_xe, x.tep]) === k); },
  async nap(ma, tenTrong) {
    const c = docJson(xuong.d(ma, 'cong_thuc.json')), ct = { ...docCongThuc(c), ma, luc: c.luc ?? 0 }; ct.ten = tenTrong(ct.ten, 40); if (ct.tep && await xuong.catLuoi(xuong.d(ma, 'luoi.npz')).catch(() => null) !== ct.tep.luoi) throw HONG_NTV();
    xuong.kiemLuu(ct); if (ct.ten !== c.ten) await ghiJson(xuong.d(ma, 'cong_thuc.json'), ct); xuong.ds.set(ma, ct); xuong.dangKy();
  },
  async sua(ma, d) {
    const ten = chu(d.ten, 40); if (!ten) throw new SaiYeuCau('Tên không được để trống.');
    const c = { ...xuong.lay(ma), ten }; xuong.kiemLuu(c, ma); await ghiJson(xuong.d(ma, 'cong_thuc.json'), c); xuong.ds.set(ma, c); xuong.dangKy();
  },
});

/** Ngăn âm thanh cho KhoAm (am_thanh.mjs). docCongThucAm: bộ kiểm công thức của kho âm, thiếu thì âm nhập vào không giữ công thức. */
export const nganAmThanh = (am, { docCongThucAm, docWav, loai = ['tieng_dong', 'moi_truong', 'nhac', 'giong'] } = {}) => {
  const the = (c, ma) => { let cong_thuc; try { cong_thuc = c.cong_thuc && docCongThucAm?.(c.cong_thuc); } catch { /* bảng đã đổi: âm vẫn nghe được */ } return { ma, ten: chu(c.ten, 60), loai: loai.includes(c.loai) ? c.loai : 'tieng_dong', luc: Number(c.luc) || Date.now(), ...(cong_thuc ? { cong_thuc } : {}) }; };
  return {
    ma: 'am_thanh', ten: 'Âm thanh', mau: /^am_[a-z0-9]{6}$/, the: 'am.json', tep: ['am.wav'],
    danhSach: () => am.danhSach().map((c) => ({ ma: c.ma, loai: c.loai, ten: c.ten, dai: c.dai, luc: c.luc, anh: null, tieng: `/am/${c.ma}.wav` })),
    d: (...t) => am.d(...t), quen(ma) { am.ds.delete(ma); am.dangKy(); },
    docThe(t, ma, tenTrong) { const c = the(t, ma); if (!c.ten) throw HONG_NTV(); return { ...c, ten: tenTrong(c.ten, 60), luc: Date.now() }; },
    kiemTep: (_, f) => !!docWav?.(f),
    nap(ma, tenTrong) { const w = docWav?.(am.d(ma, 'am.wav')); if (!w) throw new SaiYeuCau('Âm này bị hỏng.'); const c = the(docJson(am.d(ma, 'am.json')), ma); am.ds.set(ma, { ...c, ten: tenTrong(c.ten, 60), dai: +w.dai.toFixed(2), byte: statSync(am.d(ma, 'am.wav')).size }); am.dangKy(); },
    ...(typeof am.sua === 'function' ? { sua: (ma, d) => am.sua(ma, { ten: d.ten }) } : {}),
  };
};

/** Ngăn logo: app chỉ có một logo (tệp ảnh và tệp cài đặt), nên không nằm trong gói chia sẻ. */
export const nganLogo = ({ tepLogo, tepCai }) => {
  const TEP = () => [[tepLogo(), 'anh.png'], [tepCai(), 'logo.json']];
  return {
    ma: 'logo', ten: 'Logo', mau: /^logo$/, the: null, tep: [], d: (_, t = '') => (t === 'anh.png' ? tepLogo() : path.dirname(tepLogo())), quen() {},
    danhSach: () => (existsSync(tepLogo()) ? [{ ma: 'logo', ten: 'Logo của bạn', luc: statSync(tepLogo()).mtimeMs, anh: '/logo-rieng.png' }] : []),
    chepDi(_, dich) { for (const [f, t] of TEP()) if (existsSync(f)) copyFileSync(f, path.join(dich, t)); for (const [f] of TEP()) rmSync(f, { force: true }); },
    chepVe(tu) { if (existsSync(tepLogo())) throw new SaiYeuCau('App đang có logo khác. Xóa logo đó trước rồi khôi phục.'); mkdirSync(path.dirname(tepLogo()), { recursive: true }); for (const [f, t] of TEP().reverse()) if (existsSync(path.join(tu, t))) copyFileSync(path.join(tu, t), f); },
  };
};

export class KhoTaiNguyen {
  constructor({ thuMuc = KHO_TN, xuong, dungDoVat, veDongTac, don = true } = {}) {
    this.goc = thuMuc; this.xuong = xuong; this.ds = new Map(); this.rac = new Map(); this.ngan = new Map(); this.goiXuat = new Map(); this.doi = Promise.resolve(); this.mayDung = Promise.resolve(); this.tatHan = new AbortController(); this.dangLam = new Set();
    this.dungDoVat = dungDoVat ?? ((...t) => this.chayDoVat(...t)); this.veDongTac = veDongTac ?? ((...t) => this.chayDongTac(...t)); this.dangVe = new Map();
    AN.clear(); try { for (const m of docJson(path.join(thuMuc, 'an.json'))) if (this.san(m)) AN.add(m); } catch { /* chưa ẩn món nào */ }
    this.napLai();
    if (xuong) { this.cam(nganTuTao(xuong, 'nhan_vat', 'Nhân vật')); this.cam(nganTuTao(xuong, 'boi_canh', 'Bối cảnh')); }
    this.cam(this.nganNhap('do_vat', 'Đồ vật 3D', 'dv')); this.cam(this.nganNhap('hinh_anh', 'Hình ảnh', 'ha')); this.cam(this.nganNhap('dong_tac', 'Động tác', 'dt'));
    if (don) this.donRac().catch((e) => console.error('Chưa dọn được thùng rác của kho:', e.message));
  }

  /** Đọc món và thùng rác từ ổ đĩa; gọi lại sau khi lấy kho từ bản cũ. */
  napLai() {
    const thuMuc = this.goc;
    for (const ma of existsSync(thuMuc) ? readdirSync(thuMuc) : []) { // kho chỉ được tạo khi có món đầu tiên
      if (/^tam_[a-f0-9]{8}$/.test(ma)) { try { if (Date.now() - statSync(this.d(ma)).mtimeMs > 3600e3) xoaHet(this.d(ma)); } catch { /* đang bị giữ: lần sau dọn */ } continue; }
      if (/^(dv|ha|dt)_[a-z0-9]{6}$/.test(ma)) try { if (this.laVo(this.d(ma))) xoaHet(this.d(ma)); else this.docMon(ma); } catch { /* thư mục hỏng: bỏ qua, không xóa */ }
    }
    for (const ma of existsSync(this.r()) ? readdirSync(this.r()) : []) {
      if (!/^[a-z]{2,8}(_[a-z0-9]{6})?$/.test(ma)) continue;
      try { const x = this.docRac(ma); if (x) this.rac.set(ma, x); } catch { /* bỏ qua, không xóa */ }
    }
    this.dangKy();
  }

  /** Thư mục chỉ còn ảnh nhỏ, không có thẻ hay dữ liệu: vỏ rỗng, dọn được. */
  laVo(thuMuc) { return readdirSync(thuMuc).every((f) => ['anh.png', 'anh_moi.png', 'anh_trong.png'].includes(f)); }
  /** Thẻ của món trong thùng rác. Lúc xóa mà đĩa đầy thì không ghi được thẻ này: dựng lại từ thẻ của chính món đó. */
  docRac(ma) {
    try { const x = docJson(this.r(ma, 'rac.json')); if (typeof x.muc === 'string' && x.mon?.ma === ma && Number.isFinite(x.xoa_luc)) return x; } catch { /* thiếu hoặc dở */ }
    const muc = { dv: 'do_vat', ha: 'hinh_anh', dt: 'dong_tac', nv: 'nhan_vat', bc: 'boi_canh', am: 'am_thanh' }[ma.slice(0, 2)], the = ['tn.json', 'cong_thuc.json', 'am.json'].find((f) => existsSync(this.r(ma, f)));
    if (!muc || !the) return null;
    const ten = chu(docJson(this.r(ma, the)).ten, 60); return ten ? { muc, mon: { ma, ten }, xoa_luc: Math.min(Date.now(), statSync(this.r(ma)).ctimeMs) } : null;
  }

  d(ma, ...ten) { return path.join(this.goc, ma, ...ten); }
  r(...ten) { return path.join(this.goc, 'thung_rac', ...ten); }
  /** Thêm một loại tài nguyên vào kho. */
  cam(ngan) { this.ngan.set(ngan.ma, ngan); return this; }
  nganCua(ma) { return typeof ma === 'string' ? [...this.ngan.values()].find((n) => n.mau.test(ma) && n.danhSach().some((c) => c.ma === ma)) : undefined; }
  lanLuot(f) { const r = this.doi.then(f).catch((e) => { throw dayDia(e); }); this.doi = r.catch(() => {}); return r; }

  /* Món có sẵn của app */
  san(m) { return typeof m !== 'string' ? null : Object.hasOwn(THU, m) || Object.hasOwn(XE, m) ? 'nhan_vat' : ['rung', 'pho'].includes(m) ? 'boi_canh' : DO_SAN.has(m) ? 'do_vat' : MAU.get(m)?.nhom ?? null; }
  dsSan() {
    const m = (ma, muc, loai, x) => ({ ma, muc, loai, ten: x.ten, tinh: x.tinh ?? '', nguon: 'san', an: AN.has(ma), anh: existsSync(path.join(PHIM3D, 'anh', `${tepAnh(ma)}.png`)) ? `/anh/${tepAnh(ma)}.png` : null, luc: 0 }), tepAnh = (ma) => (BOI_CANH[ma] ? `${ma}_1` : ma);
    return [...Object.entries(THU).map(([k, x]) => m(k, 'nhan_vat', 'thu', x)), ...Object.entries(XE).map(([k, x]) => m(k, 'nhan_vat', 'xe', x)), ...['rung', 'pho'].map((k) => m(k, 'boi_canh', k, { ten: BOI_CANH[k][0].toUpperCase() + BOI_CANH[k].slice(1) })), ...[...MAU.values()].map((x) => m(x.ma, x.nhom, x.loai, x)), ...dsDoSan(AN)];
  }
  kiemAn(moi) {
    for (const [muc, ten] of [['nhan_vat', 'nhân vật'], ['boi_canh', 'bối cảnh']]) if (this.dsSan().filter((c) => c.muc === muc).every((c) => moi.has(c.ma))) throw new SaiYeuCau(`Cần giữ lại ít nhất một ${ten} có sẵn để app làm được phim.`);
  }
  async ghiAn(moi) { // ghi xong mới đổi, để đĩa đầy không làm hai nơi khác nhau
    this.kiemAn(moi); mkdirSync(this.goc, { recursive: true }); await ghiJson(path.join(this.goc, 'an.json'), [...moi]); AN.clear(); for (const m of moi) AN.add(m);
  }

  /* Đồ vật và hình ảnh */
  docMon(ma, thuMuc = this.d(ma)) { this.ds.set(ma, this.docTheTn(docJson(path.join(thuMuc, 'tn.json')), ma, thuMuc)); }
  docTheTn(t, ma, thuMuc) {
    const vat = ma.startsWith('dv_'), dong = ma.startsWith('dt_'), ten = chu(t?.ten, 60); if (!ten || t.ma !== ma) throw new Error('thẻ hỏng');
    const c = { ma, muc: vat ? 'do_vat' : dong ? 'dong_tac' : 'hinh_anh', ten, luc: Number(t.luc) || 0, dau: docDau(t.dau) };
    if (dong) { if (!existsSync(path.join(thuMuc, 'dong_tac.json'))) throw new Error('thiếu động tác'); return { ...c, ...this.theDT(t) }; }
    if (!vat) { const k = coPng(path.join(thuMuc, 'goc.png')); if (!k) throw new Error('ảnh hỏng'); return { ...c, ...k }; }
    if (!existsSync(path.join(thuMuc, 'luoi.npz'))) throw new Error('thiếu lưới');
    const goc = this.docGoc(t.goc); return { ...c, goc, chinh: vuaCo(goc, docChinh(t.chinh)), tam_giac: Math.round(so(t.tam_giac, 0, 1e8) ?? 0) };
  }
  docGoc(g) { if (!Array.isArray(g) || g.length !== 3 || !g.every((x) => typeof x === 'number' && x >= 0 && x < 1e4)) throw new Error('cỡ hỏng'); return g.map(soGon); }
  /** Phần riêng của thẻ động tác: số giây thật, lặp được không, hình xem thử đang đứng trên ai và một lượt dài bao lâu. */
  theDT(t) { return { dai: so(t.dai, 0, 300) ?? 0, lap: t.lap === true, mau: Object.hasOwn(NGUOI_MAU, t.mau) ? t.mau : null, giay: so(t.giay, .1, 10) ?? 3 }; }
  dangKy() {
    TN.clear(); for (const c of [...theSan(), ...theDoSan()]) TN.set(c.ma, c);
    for (const c of this.ds.values()) TN.set(c.ma, { ...c, nhom: c.muc, duong: this.d(c.ma, { do_vat: 'luoi.npz', dong_tac: 'dong_tac.json' }[c.muc] ?? 'goc.png'), ...(c.muc === 'dong_tac' ? { goi: 'tep', giay: c.dai } : {}) });
  }
  trungTen(muc, ten, tru) { return this.ngan.get(muc).danhSach().some((c) => c.ma !== tru && thuong(c.ten) === thuong(ten)); }
  tenTrong(muc, ten, dai = 60) { const san = this.dsSan().filter((c) => c.muc === muc && !MAU.has(c.ma) && !DO_SAN.has(c.ma)).map((c) => thuong(c.ten)); let t = ten.slice(0, dai), i = 2; while (this.trungTen(muc, t) || san.includes(thuong(t))) t = `${ten.slice(0, dai - 5).trim()} ${i++}`; return t; }

  tenCho(ngan) { return (ten, dai) => this.tenTrong(ngan.ma, ten, dai); }

  nganNhap(ma, ten, dau) {
    const vat = dau === 'dv', dong = dau === 'dt';
    return {
      ma, ten, mau: new RegExp(`^${dau}_[a-z0-9]{6}$`), the: 'tn.json', tep: vat ? ['luoi.npz', 'anh.png'] : dong ? ['dong_tac.json', 'anh.png'] : ['goc.png'], d: (...t) => this.d(...t),
      danhSach: () => [...this.ds.values()].filter((c) => c.muc === ma).map(({ dau: _, ...c }) => ({ ...c, ...(vat ? { kich: nhan3(kichLat(c.goc, c.chinh.lat), c.chinh.co) } : {}), anh: this.lanAnh(c.ma), ...(dong ? { khung: 6, tinh: `${String(+c.dai.toFixed(1)).replace('.', ',')} giây`, dang_ve: this.dangVe.has(c.ma) || undefined } : {}) })),
      quen: (m) => { this.ds.delete(m); this.dangKy(); },
      nap: async (m, tenTrong) => { this.kiemCho(); const t = docJson(this.d(m, 'tn.json')), moi = tenTrong(chu(t.ten, 60), 60); if (moi !== t.ten) await ghiJson(this.d(m, 'tn.json'), { ...t, ten: moi }); this.docMon(m); this.dangKy(); },
      docThe: (t, m, tenTrong) => { const n = chu(t?.ten, 60); if (!n) throw HONG_NTV(); return { ma: m, muc: ma, ten: tenTrong(n, 60), luc: Date.now(), dau: docDau(t.dau), ...(vat ? { goc: this.docGoc(t.goc), chinh: docChinh(t.chinh), tam_giac: Math.round(so(t.tam_giac, 0, 1e8) ?? 0) } : dong ? this.theDT(t) : {}) }; },
      kiemTep: (t, f) => (dong ? t !== 'dong_tac.json' || !!this.docTepDT(f).d : t !== 'luoi.npz' || npzLanh(f)),
      sua: (m, d, th) => this.suaTn(m, d, th),
    };
  }
  /** Đường dẫn ảnh nhỏ kèm lần chụp, để trình duyệt không giữ hình cũ sau khi lật, tô màu. */
  lanAnh(ma) { try { return `/anh-tn/${ma}.png?l=${Math.round(statSync(this.d(ma, 'anh.png')).mtimeMs)}`; } catch { return null; } }
  /** Món trong kho có cùng nội dung: trùng dấu của tệp gốc, hoặc trùng tệp chính (f là tệp chính của ngăn). */
  async timTrung(ngan, dau, dai) {
    const ds = ngan.danhSach(), co = ds.find((c) => this.ds.get(c.ma)?.dau.some((x) => dau.includes(x))); if (co || dai === undefined || !ngan.tep.length) return co;
    for (const c of ds) { const f = ngan.d(c.ma, ngan.tep[0]); try { if (statSync(f).size === dai && dau.includes(await bam(f))) return c; } catch { /* món vừa bị bỏ */ } }
  }
  kiemCho() { if (this.ds.size >= NHIEU_MON) throw new SaiYeuCau(`Kho đã đủ ${NHIEU_MON} món. Xóa bớt món không dùng.`); }

  async suaTn(ma, d, th) {
    const cu = this.ds.get(ma), c = { ...cu };
    if (d.ten !== undefined) { c.ten = chu(d.ten, 60); if (!c.ten) throw new SaiYeuCau('Tên không được để trống.'); if (this.trungTen(c.muc, c.ten, ma)) throw new SaiYeuCau(`Đã có món tên “${c.ten}”. Chọn tên khác.`); }
    if (d.chinh !== undefined && c.muc === 'do_vat') c.chinh = vuaCo(c.goc, docChinh(d.chinh, cu.chinh));
    if (d.nhan_vat !== undefined && c.muc === 'dong_tac' && (typeof d.nhan_vat !== 'string' || !Object.hasOwn(NGUOI_MAU, d.nhan_vat))) throw new SaiYeuCau('Nhân vật này chưa làm mẫu được. Chọn người khác.');
    await ghiJson(this.d(ma, 'tn.json'), c); this.ds.set(ma, c); this.dangKy();
    if (d.nhan_vat !== undefined && c.muc === 'dong_tac') return () => this.xemDongTac(ma, d.nhan_vat);
    // Ảnh nhỏ chụp lại theo màu và hướng mới; chụp không được thì giữ ảnh cũ, món vẫn dùng đúng như đã chỉnh.
    if (JSON.stringify(c.chinh) !== JSON.stringify(cu.chinh)) return () => this.chupLai(ma, c, th).catch((e) => { if (!this.tatHan.signal.aborted) console.error('Chưa chụp lại được ảnh món:', e.message); });
  }
  /** Chụp trong thư mục tạm rồi mới đưa ảnh vào kho, và chỉ khi món còn đó, chưa chỉnh khác đi: món vừa bị xóa thì thư mục của nó không được sống lại. */
  chupLai(ma, c, th) {
    return this.voiTam(async (tam) => {
      await chepTep(this.d(ma, 'luoi.npz'), path.join(tam, 'luoi.npz')); writeFileSync(path.join(tam, 'tn.json'), JSON.stringify({ chinh: c.chinh }));
      await this.dungDoVat(['anh', tam], th);
      await this.lanLuot(async () => { if (existsSync(path.join(tam, 'anh.png')) && JSON.stringify(this.ds.get(ma)?.chinh) === JSON.stringify(c.chinh)) await doiTen(path.join(tam, 'anh.png'), this.d(ma, 'anh.png')); });
    });
  }

  /* Động tác */
  docTepDT(f) { try { return docDongTac(docJson(f)); } catch { return docDongTac({ loai: 'ntv_dong_tac', phien_ban: 1 }); } }
  /** Vẽ hình xem thử trên một nhân vật mẫu. Hai trang cùng xin một hình thì chờ chung; đóng trang thì vẫn vẽ nốt để lần sau có sẵn. */
  xemDongTac(ma, nguoi) {
    const dang = this.dangVe.get(ma); if (dang?.nguoi === nguoi) return dang.xong;
    const xong = (dang ? dang.xong.catch(() => {}) : Promise.resolve()).then(() => this.voiTam(async (tam) => {
      const c = this.ds.get(ma); if (!c) throw this.khong();
      copyFileSync(this.d(ma, 'dong_tac.json'), path.join(tam, `${ma}.dongtac.json`));
      const giay = await this.veDongTac({ tam, ma, dai: c.dai, nguoi }, this.gopDung());
      await this.lanLuot(async () => {
        const nay = this.ds.get(ma); if (!nay || !existsSync(path.join(tam, 'anh.png'))) return; // món vừa bị bỏ: không dựng lại thư mục của nó
        await doiTen(path.join(tam, 'anh.png'), this.d(ma, 'anh.png')); const moi = { ...nay, mau: nguoi, giay }; await ghiJson(this.d(ma, 'tn.json'), moi); this.ds.set(ma, moi); this.dangKy();
      });
    })).finally(() => { if (this.dangVe.get(ma)?.xong === xong) this.dangVe.delete(ma); });
    this.dangVe.set(ma, { nguoi, xong }); xong.catch(() => {}); return xong;
  }
  /** Dựng cảnh, chụp 16 dáng, ghép thành tam/anh.png. Trả về số giây một lượt. Mỗi lúc một việc dựng, chung hàng với đồ vật. */
  chayDongTac({ tam, ma, dai, nguoi }, tinHieu) {
    const r = this.mayDung.then(async () => {
      if (tinHieu.aborted) throw DA_DUNG();
      if (!existsSync(pythonMoiTruong())) throw new SaiYeuCau('Bộ dựng hình chưa được cài nên chưa xem thử được. Mở mục Cài đặt rồi bấm Cài phần còn thiếu. Động tác vẫn nằm trong kho.');
      if (!coNhanh()) throw new SaiYeuCau('Máy này chưa vẽ nhanh được nên không có hình xem thử. Động tác vẫn đưa vào phim được.');
      const x = xemCuaToi(ma, dai, nguoi), [khung, giay] = x.khung; writeFileSync(path.join(tam, 'canh.py'), x.canh);
      try {
        const c = await chuanBiCanh({ canh: path.join(tam, 'canh.py'), dai: x.dai, rong: 320, cao: 320, kho: path.join(MOI_TRUONG, 'xem_dong_tac'), chayPy: (l, t, o) => chay(l, t, { ...o, hanGiay: 600, tinHieu }).xong });
        await veNhanh({ thuMucCanh: c.thuMuc, tepRa: path.join(tam, 'k_%02d.png'), rong: 320, cao: 320, tong: 1, anhTai: khung, ffmpeg: timFfmpeg(), tinHieu });
      } catch (e) {
        if (tinHieu.aborted) throw DA_DUNG(); console.error('Xem thử động tác lỗi:', e.message);
        throw new SaiYeuCau(e.taiCanh ? 'Nhân vật này không làm được động tác đó. Chọn người khác để xem thử.' : 'Chưa vẽ được hình xem thử. Bấm Xem thử lại. Động tác vẫn đưa vào phim được.');
      }
      const dau = readdirSync(tam).filter((f) => /^k_\d+\.png$/.test(f)).sort()[0], g = await chay(timFfmpeg(), thamSoGhep(+/\d+/.exec(dau)[0], 'anh.png', 240), { cwd: tam, env: envDung(), hanGiay: 60, tinHieu }).xong;
      if (g.ma !== 0) { console.error('Ghép hình xem thử lỗi:', g.duoi.join(' ').slice(0, 300)); throw new SaiYeuCau('Chưa ghép được hình xem thử. Bấm Xem thử lại.'); }
      return giay;
    });
    this.mayDung = r.catch(() => {}); return r;
  }
  async nhapDongTac(vao, tam, ten, dau) {
    if (statSync(vao).size > 60e6) throw new SaiYeuCau('Tệp động tác này nặng quá. Cắt ngắn đoạn video rồi lấy lại.');
    const r = this.docTepDT(vao), mon = path.join(tam, 'mon'); if (r.loi) throw new SaiYeuCau(r.loi);
    mkdirSync(mon); writeFileSync(path.join(mon, 'dong_tac.json'), JSON.stringify(r.d));
    return { mon: [await this.cat(mon, this.ngan.get('dong_tac'), { ten: chu(r.d.ten, 60) || tenTuTep(ten.replace(/(\.dongtac)?\.json$/i, '')) || 'Động tác mới', dau, dai: r.giay, lap: r.d.lap })], nhac: '' };
  }

  /** Tín hiệu dừng chung cho lệnh của người dùng và lúc tắt app. */
  gopDung(th) {
    const a = new AbortController(), dung = () => a.abort(); for (const s of [th, this.tatHan.signal]) if (s?.aborted) dung(); else s?.addEventListener('abort', dung, { once: true });
    return a.signal;
  }
  /** Tắt app: dừng mọi việc đang đọc tệp, chờ dọn xong tệp tạm (nhiều nhất vài giây). */
  async dung({ cho = 5000 } = {}) {
    this.tatHan.abort(); let hen; const het = new Promise((r) => { hen = setTimeout(r, cho); });
    await Promise.race([(async () => { while (this.dangLam.size) await Promise.allSettled([...this.dangLam]); await this.doi; })(), het]); clearTimeout(hen);
  }

  /** Mỗi lúc một lượt dựng, vì dựng hình ăn nhiều bộ nhớ. Trả về tin ở dòng cuối của do_vat.py. */
  chayDoVat(ts, th) {
    const r = this.mayDung.then(() => this.voiTam(async (tam) => { // tệp tạm của Blender nằm trong tam, nên bị dừng ngang vẫn dọn sạch
      const tinHieu = this.gopDung(th); if (tinHieu?.aborted) throw DA_DUNG();
      if (!existsSync(pythonMoiTruong())) throw new SaiYeuCau('Bộ dựng hình chưa được cài. Mở mục Cài đặt rồi bấm Cài phần còn thiếu.');
      let loi = null, tin = {};
      const k = await KHOA.giu('đọc mô hình 3D', () => chay(pythonMoiTruong(), [path.join(PHIM3D, 'nguon', 'do_vat.py'), ...ts], { cwd: this.goc, env: { ...envDung(), TMPDIR: tam, TEMP: tam, TMP: tam }, hanGiay: 600, tinHieu, dong: (s) => { if (s.startsWith('@@NTV ')) try { const e = JSON.parse(s.slice(6)); loi = e.loi ?? loi; tin = e.tin ?? tin; } catch { /* dòng nhật ký */ } } }).xong, { loai: 'mo_hinh', tinHieu }).catch((e) => { throw tinHieu?.aborted ? DA_DUNG() : e; });
      if (tinHieu?.aborted) throw DA_DUNG();
      if (k.ma === 0 && !loi) return tin;
      console.error('Bộ đọc mô hình lỗi:', loi ?? k.loi ?? k.duoi.slice(-5).join(' | '));
      throw new SaiYeuCau(k.hetGio ? 'Mô hình này nặng quá, đọc mãi chưa xong. Hãy dùng bản nhẹ hơn.' : loi ? chu(loi, 300) : 'Không đọc được mô hình này. Hãy thử tệp .glb của cùng mô hình.');
    }));
    this.mayDung = r.catch(() => {}); return r;
  }

  /* Danh sách cho trang web */
  tomTat() {
    this.donRac().catch((e) => console.error('Chưa dọn được thùng rác của kho:', e.message));
    const mon = [...this.dsSan(), ...dsSanDT(), ...[...this.ngan.values()].flatMap((n) => n.danhSach().map((c) => ({ ...c, muc: n.ma, nguon: 'rieng', an: false })).sort((a, b) => b.luc - a.luc))];
    const rac = [...this.rac.values()].filter((x) => this.ngan.has(x.muc) && !this.quaHan(x)).sort((a, b) => b.xoa_luc - a.xoa_luc).map((x) => ({ ...x.mon, muc: x.muc, nguon: 'rieng', anh: existsSync(this.r(x.mon.ma, 'anh.png')) ? `/anh-rac/${x.mon.ma}.png` : null, tieng: undefined, anh_trong: undefined, xoa_luc: x.xoa_luc, con_ngay: Math.max(1, Math.ceil(NGAY_GIU - (Date.now() - x.xoa_luc) / NGAY)) }));
    return { muc: [...this.ngan.values()].map(({ ma, ten }) => ({ ma, ten })), mon, rac, gioi_han: { mb: NANG_NHAT / 1048576, duoi: [...DUOI_3D, 'zip', ...DUOI_ANH, 'dongtac.json', 'ntv'], cach: CACH }, nguoi_mau: NGUOI_MAU };
  }
  anh(ma) { return this.ds.has(ma) ? this.d(ma, 'anh.png') : null; }
  anhRac(ma) { return this.rac.has(ma) ? this.r(ma, 'anh.png') : null; }
  luoi(ma) { return this.ds.get(ma)?.muc === 'do_vat' ? this.d(ma, 'luoi.npz') : tepDoSan(ma, 'npz'); }

  docDs(d) {
    const ds = Array.isArray(d?.ma) ? [...new Set(d.ma)] : [];
    if (!ds.length || ds.length > NHIEU_MON || !ds.every((m) => typeof m === 'string')) throw new SaiYeuCau('Chưa chọn món nào.');
    return ds;
  }
  khong() { return Object.assign(new SaiYeuCau('Không tìm thấy món này. Có thể nó đã được xóa ở trang khác.'), { ma: 404 }); }

  /** Món riêng vào thùng rác, món có sẵn thì ẩn. */
  xoa(d) {
    return this.lanLuot(async () => {
      const ds = this.docDs(d), an = ds.filter((m) => this.san(m)), rieng = ds.filter((m) => !this.san(m)).map((m) => [m, this.nganCua(m)]);
      if (rieng.some(([, n]) => !n)) throw this.khong();
      const moiAn = new Set([...AN, ...an]); if (an.length) this.kiemAn(moiAn);
      for (const [ma, n] of rieng) {
        const { anh: _, ...mon } = n.danhSach().find((c) => c.ma === ma), x = { muc: n.ma, mon, xoa_luc: Date.now() };
        if (n.chepDi) { await xoaDan(this.r(ma)); mkdirSync(this.r(ma), { recursive: true }); writeFileSync(this.r(ma, 'rac.json'), JSON.stringify(x)); n.chepDi(ma, this.r(ma)); }
        else {
          // Đĩa đầy là lúc cần xóa nhất: thiếu chỗ ghi thẻ thì vẫn chuyển, lần mở sau docRac dựng lại thẻ.
          try { await ghiJson(n.d(ma, 'rac.json'), x); } catch (e) { if (e.code !== 'ENOSPC') throw e; rmSync(n.d(ma, 'rac.json'), { force: true }); }
          try { await chuyen(n.d(ma), this.r(ma)); } catch (e) { if (e.code === 'ENOSPC') throw Object.assign(new SaiYeuCau('Ổ đĩa đã đầy nên chưa xóa được. Mở Thùng rác, bấm Dọn sạch thùng rác rồi xóa lại.'), { code: 'ENOSPC' }); throw e; }
        }
        this.rac.set(ma, x); n.quen(ma);
      }
      if (an.length) await this.ghiAn(moiAn);
    });
  }

  khoiPhuc(d) {
    return this.lanLuot(async () => {
      const ds = this.docDs(d), hien = ds.filter((m) => this.san(m)), rac = ds.filter((m) => !this.san(m));
      if (rac.some((m) => !this.rac.has(m) || !this.ngan.has(this.rac.get(m).muc))) throw this.khong();
      if (hien.length) await this.ghiAn(new Set([...AN].filter((m) => !hien.includes(m))));
      for (const ma of rac) {
        const n = this.ngan.get(this.rac.get(ma).muc);
        if (n.chepVe) { n.chepVe(this.r(ma), ma); await xoaDan(this.r(ma)); this.rac.delete(ma); continue; }
        if (n.danhSach().some((c) => c.ma === ma) || existsSync(n.d(ma, n.the))) throw new SaiYeuCau('Món này đang có trong kho rồi.');
        await chuyen(this.r(ma), n.d(ma));
        try { await n.nap(ma, this.tenCho(n)); } catch (e) { await chuyen(n.d(ma), this.r(ma)); if (e instanceof SaiYeuCau || e.code === 'ENOSPC') throw e; console.error('Khôi phục lỗi:', e); throw new SaiYeuCau('Món này bị hỏng nên không khôi phục được.'); }
        this.rac.delete(ma); rmSync(n.d(ma, 'rac.json'), { force: true });
      }
    });
  }

  xoaHan(d) {
    return this.lanLuot(async () => { const ds = this.docDs(d); if (ds.some((m) => !this.rac.has(m))) throw this.khong(); for (const m of ds) { await xoaDan(this.r(m)); this.rac.delete(m); } });
  }
  quaHan(x) { return Date.now() - x.xoa_luc > NGAY_GIU * NGAY; }
  /** Xóa dần món để trong thùng quá hạn. Xếp chung hàng với khôi phục, xóa: tới lượt thì xem lại món đó còn trong thùng không. */
  async donRac() {
    if (this.dangDon || ![...this.rac.values()].some((x) => this.quaHan(x))) return this.dangDon;
    return (this.dangDon = this.lanLuot(async () => { for (const [ma, x] of [...this.rac]) if (this.rac.get(ma) === x && this.quaHan(x)) try { await xoaDan(this.r(ma)); this.rac.delete(ma); } catch { /* đang bị giữ: lần sau dọn */ } }).finally(() => { this.dangDon = null; }));
  }

  async sua(ma, d, th) {
    const sau = await this.lanLuot(async () => { const n = this.nganCua(ma); if (!n) throw this.khong(); if (!n.sua) throw new SaiYeuCau('Món này không sửa được ở đây.'); return n.sua(ma, laVat(d) ? d : {}, th); });
    if (typeof sau === 'function') await sau();
  }

  /* Thêm từ tệp */
  voiTam(f) {
    const r = (async () => {
      const tam = this.d(`tam_${randomBytes(4).toString('hex')}`);
      try { mkdirSync(tam, { recursive: true }); return await f(tam); } catch (e) { throw dayDia(e); } finally { await xoaDan(tam).catch(() => { /* đang bị giữ: lần mở sau dọn */ }); }
    })(), giu = r.catch(() => {}).finally(() => this.dangLam.delete(giu)); this.dangLam.add(giu); return r;
  }
  maMoi(ngan) { const dau = ngan.mau.source.slice(1, 4); let ma; do { ma = dau + randomBytes(3).toString('hex'); } while (existsSync(ngan.d(ma)) || this.rac.has(ma)); return ma; }
  /** Thư mục đã đủ tệp thì mới đổi tên vào kho: hoặc có đủ món, hoặc không có gì. */
  async cat(tam, ngan, the) {
    return this.lanLuot(async () => {
      const ma = this.maMoi(ngan), t = ngan.docThe(the, ma, this.tenCho(ngan));
      writeFileSync(path.join(tam, ngan.the), JSON.stringify(t, null, 1)); await chuyen(tam, ngan.d(ma));
      try { await ngan.nap(ma, this.tenCho(ngan)); } catch (e) { await xoaDan(ngan.d(ma)); throw e; } return ma;
    });
  }

  async doiAnh(vao, ra, canh, th, kieu = loaiAnh(vao)) {
    const tinHieu = this.gopDung(th); if (!kieu || kieu === 'la') throw new SaiYeuCau(kieu ? `Ảnh HEIC hoặc AVIF app chưa đọc được. ${LUU_JPG}` : 'Không đọc được ảnh này. Hãy dùng ảnh PNG, JPG, WEBP, BMP, GIF hoặc TIFF.');
    const r = await chay(timFfmpeg(), thamSoAnh(kieu, vao, ra, canh), { env: envDung(), hanGiay: 60, tinHieu }).xong, noi = r.duoi.join(' ');
    if (tinHieu?.aborted) throw DA_DUNG();
    if (/no space left/i.test(noi)) throw HET_DIA();
    if (r.loi) { console.error('Không chạy được ffmpeg:', r.loi); throw new SaiYeuCau('App chưa có phần đọc ảnh. Mở mục Cài đặt rồi bấm Cài phần còn thiếu.'); }
    const k = r.ma === 0 ? coPng(ra) : null; if (!k) { console.error('Không đọc được ảnh:', noi.slice(0, 400)); throw new SaiYeuCau('Ảnh này bị hỏng hoặc quá lớn. Hãy dùng ảnh khác.'); }
    return k;
  }

  /** luong: dữ liệu nhị phân, đọc từng khúc. Tên tệp chỉ dùng để đặt tên món và xem đuôi, không bao giờ thành đường dẫn. */
  async nhap(luong, { ten = '', tinHieu: th, vanThem = false } = {}) {
    const tinHieu = this.gopDung(th);
    const duoi = (/\.([a-z0-9]{1,5})$/i.exec(ten)?.[1] ?? '').toLowerCase();
    if (Object.hasOwn(CACH, duoi) && !['heic', 'heif', 'avif'].includes(duoi)) throw new SaiYeuCau(CACH[duoi]);   // ảnh đuôi .heic có khi thật ra là JPG: xem nội dung đã
    if (![...DUOI_3D, ...DUOI_ANH, 'zip', 'ntv', 'json', 'heic', 'heif', 'avif'].includes(duoi)) throw new SaiYeuCau('App chưa nhận loại tệp này. Đồ vật: GLB, GLTF, FBX, OBJ, PLY, STL hoặc ZIP. Hình ảnh: PNG, JPG, WEBP. Động tác: tệp .dongtac.json.');
    return this.voiTam(async (tam) => {
      const vao = path.join(tam, 'vao'), ghi = await open(vao, 'w'), b = createHash('sha256'); let n = 0;
      try { for await (const c of luong) { if ((n += c.length) > NANG_NHAT) throw QUA_NANG(); b.update(c); await ghi.writeFile(c); } }
      catch (e) { if (e instanceof SaiYeuCau || e.code === 'ENOSPC') throw e; console.error('Nhận tệp bị ngắt:', e.message); throw DA_DUNG(); } finally { await ghi.close(); }
      if (tinHieu?.aborted) throw DA_DUNG();
      if (!n) throw new SaiYeuCau('Tệp này rỗng.');
      if (duoi === 'ntv') return this.nhapGoi(vao, tam, tinHieu, vanThem);
      this.kiemCho(); const vat = DUOI_3D.includes(duoi) || duoi === 'zip', dong = duoi === 'json', dau = [b.digest('hex')], co = !vanThem && await this.timTrung(this.ngan.get(vat ? 'do_vat' : dong ? 'dong_tac' : 'hinh_anh'), dau);
      if (co) return { mon: [], nhac: '', trung: [{ i: 0, ma: co.ma, ten: co.ten }] };
      if (dong) return this.nhapDongTac(vao, tam, ten, dau);
      if (!vat && !loaiAnh(vao) && Object.hasOwn(CACH, duoi)) throw new SaiYeuCau(CACH[duoi]);
      return vat ? this.nhapDoVat(vao, tam, duoi, ten, dau, tinHieu) : this.nhapAnh(vao, tam, ten, dau, tinHieu);
    });
  }

  async nhapAnh(vao, tam, ten, dau, tinHieu) {
    const mon = path.join(tam, 'mon'); mkdirSync(mon);
    const k = await this.doiAnh(vao, path.join(mon, 'goc.png'), CANH_ANH, tinHieu);
    if (Math.max(k.rong, k.cao) > 12 * Math.min(k.rong, k.cao)) throw new SaiYeuCau('Ảnh này dài và mảnh quá nên không dựng thành biển được. Cắt bớt rồi thêm lại.');
    if (Math.min(k.rong, k.cao) < 16) throw new SaiYeuCau('Ảnh này nhỏ quá, lên phim sẽ vỡ. Hãy dùng ảnh lớn hơn.');
    await this.doiAnh(path.join(mon, 'goc.png'), path.join(mon, 'anh.png'), 640, tinHieu);
    return { mon: [await this.cat(mon, this.ngan.get('hinh_anh'), { ten: tenTuTep(ten) || 'Ảnh mới', dau })], nhac: Math.max(k.rong, k.cao) < 400 ? 'Ảnh hơi nhỏ, dựng thành biển lớn có thể bị mờ.' : '' };
  }

  /** Tệp 3D để tạo nhân vật: đọc như đồ vật nhưng giữ nhiều chi tiết hơn, không thêm vào ngăn Đồ vật. Trả về mã lưới. */
  async nhapMau(luong, xuong, { ten = '', tinHieu: th } = {}) {
    const tinHieu = this.gopDung(th), duoi = (/\.([a-z0-9]{1,5})$/i.exec(ten)?.[1] ?? '').toLowerCase(); if (Object.hasOwn(CACH, duoi)) throw new SaiYeuCau(CACH[duoi]); if (![...DUOI_3D, 'zip'].includes(duoi)) throw new SaiYeuCau('Tệp 3D cần là GLB, GLTF, FBX, OBJ, PLY, STL hoặc ZIP.');
    return this.voiTam(async (tam) => {
      const vao = path.join(tam, 'vao'), ghi = await open(vao, 'w'); let n = 0; try { for await (const c of luong) { if ((n += c.length) > NANG_NHAT) throw QUA_NANG(); await ghi.writeFile(c); } } catch (e) { if (e instanceof SaiYeuCau || e.code === 'ENOSPC') throw e; throw DA_DUNG(); } finally { await ghi.close(); }
      if (tinHieu?.aborted) throw DA_DUNG(); if (!n) throw new SaiYeuCau('Tệp này rỗng.'); const { mon, tin } = await this.docMoHinh(vao, tam, duoi, tinHieu, 'nhap_nv');
      return { mo_hinh: await xuong.catLuoi(path.join(mon, 'luoi.npz')), tam_giac: tin.tam_giac, anh: `data:image/png;base64,${readFileSync(path.join(mon, 'anh.png')).toString('base64')}`, nhac: '' };
    });
  }

  async nhapDoVat(vao, tam, duoi0, ten, dau, tinHieu) {
    const { mon, tin, goc, tep, duoi } = await this.docMoHinh(vao, tam, duoi0, tinHieu);
    const nguon = existsSync(vao) ? vao : tep; if (statSync(nguon).size <= GIU_GOC) await chepTep(nguon, path.join(mon, nguon === vao ? 'goc.zip' : `goc.${duoi}`)); // giữ để bản app sau đọc lại được đẹp hơn
    return { mon: [await this.cat(mon, this.ngan.get('do_vat'), { ten: tenTuTep(ten) || 'Đồ vật mới', dau, goc, tam_giac: tin.tam_giac })], nhac: chu([].concat(tin.nhac ?? []).join(' '), 400) };
  }

  async docMoHinh(vao, tam, duoi, tinHieu, lenh = 'nhap') {
    const kho = path.join(tam, 'tep'), mon = path.join(tam, 'mon'); mkdirSync(kho); mkdirSync(mon);
    let tep = path.join(kho, `goc.${duoi}`);
    if (duoi === 'zip') {
      const ds = docZip(await readFile(vao)).filter((x) => x.ten.split('/').every((s) => s && !/^\.+$|[<>:"|?*\x00-\x1f]|[. ]$|^(con|prn|aux|nul|com\d|lpt\d)(\.|$)/i.test(s)));
      const dm = (x) => (/\.([a-z0-9]+)$/i.exec(x.ten)?.[1] ?? '').toLowerCase();
      const chinh = DUOI_3D.map((k) => ds.filter((x) => dm(x) === k).sort((a, b) => b.dai - a.dai)[0]).find(Boolean);
      if (!chinh) throw new SaiYeuCau('Trong tệp nén không có mô hình 3D nào app đọc được. Cần tệp GLB, GLTF, FBX, OBJ, PLY hoặc STL.');
      // Chỉ lấy mô hình và các tệp nó cần. Tệp phụ ghi không được (tên quá dài, trùng tên với thư mục) thì bỏ qua.
      const noi = (x) => path.join(kho, ...x.ten.split('/')), BO_QUA = ['EEXIST', 'ENOTDIR', 'EISDIR', 'ENAMETOOLONG', 'ENOENT', 'EINVAL', 'EPERM'], ghi = async (x) => { await mkdir(path.dirname(noi(x)), { recursive: true }); await writeFile(noi(x), await x.layDan()); };
      tep = noi(chinh); try { await ghi(chinh); } catch (e) { throw BO_QUA.includes(e.code) ? new SaiYeuCau('Tên tệp hoặc thư mục trong gói nén quá dài. Giải nén rồi thêm tệp mô hình bên trong.') : e; }
      const laAnh = (x) => /\.(png|jpe?g|webp|bmp|tga|tiff?)$/i.test(x.ten), goi = dm(chinh) === 'gltf' ? await readFile(tep, 'utf8') : '', nhac = (x) => { const c = path.posix.basename(x.ten); return goi.includes(c) || goi.includes(encodeURIComponent(c)) || goi.includes(encodeURI(c)); };
      const cha = path.dirname(tep), anh = path.join(cha, 'textures'), thuTep = async (f) => { try { await f(); } catch (e) { if (!BO_QUA.includes(e.code)) throw e; } };
      for (const x of ds) if (x !== chinh && !DUOI_3D.includes(dm(x)) && (laAnh(x) || ['mtl', 'bin'].includes(dm(x)) || nhac(x)) && noi(x).startsWith(kho + path.sep)) await thuTep(() => ghi(x));
      // Nhiều trang tải mô hình để ảnh bề mặt ở thư mục khác. Bộ đọc chỉ nhìn trong thư mục của mô hình, nên chép ảnh về đó.
      for (const x of ds) if (laAnh(x)) { const f = noi(x), g = path.join(anh, path.basename(f)); if (!f.startsWith(cha + path.sep) && existsSync(f) && !existsSync(g)) await thuTep(async () => { await mkdir(anh, { recursive: true }); await copyFile(f, g); }); }
      duoi = dm(chinh);
    } else await doiTen(vao, tep);
    await this.dungDoVat([lenh, tep, mon], tinHieu); let goc, tin;
    try { tin = docJson(path.join(mon, 'thong_tin.json')); goc = this.docGoc(tin.goc); if (!existsSync(path.join(mon, 'luoi.npz'))) throw 0; } catch { throw new SaiYeuCau('Không đọc được mô hình này. Hãy thử tệp .glb của cùng mô hình.'); }
    rmSync(path.join(mon, 'thong_tin.json'), { force: true }); return { mon, tin, goc, tep, duoi };
  }

  /* Chia sẻ. Tệp .ntv: 8 byte hiệu, 4 byte độ dài, mục lục JSON, rồi nội dung các tệp nối nhau. Không có đường dẫn, không nén, nên không thoát thư mục hay nở lớn được. */
  /** Đọc hai lượt (lượt đầu lấy cỡ và dấu cho mục lục) để không phải giữ cả gói trong bộ nhớ. Xếp hàng với xóa, sửa để món không đổi giữa hai lượt. */
  async xuat(d) {
    const ds = this.docDs(d), rieng = ds.filter((m) => !this.san(m)); if (!rieng.length) throw new SaiYeuCau('Món có sẵn thì máy nào cài app cũng có. Hãy chọn món bạn tự thêm.');
    if (rieng.length > NHIEU_GOI) throw new SaiYeuCau(`Mỗi lần xuất tối đa ${NHIEU_GOI} món.`);
    return this.lanLuot(async () => {
      let tong = 0; const noi = [], mon = rieng.map((ma) => {
        const n = this.nganCua(ma); if (!n) throw this.khong(); if (!n.the) throw new SaiYeuCau(`${n.ten} không xuất chung được. Bỏ chọn rồi xuất lại.`);
        return { muc: n.ma, the: docJson(n.d(ma, n.the)), tep: n.tep.filter((t) => existsSync(n.d(ma, t))).map((t) => { const f = n.d(ma, t), x = { ten: t, dai: statSync(f).size }; if ((tong += x.dai) > NANG_NHAT - 4e6) throw new SaiYeuCau('Các món này nặng quá để gói chung. Chọn ít món hơn rồi xuất làm nhiều lần.'); noi.push([f, x]); return x; }) };
      });
      for (const [f, x] of noi) x.sha256 = await bam(f);
      const kho = path.join(MOI_TRUONG, 'xuat_ntv'), khoa = randomBytes(12).toString('hex'), ml = Buffer.from(JSON.stringify({ ban: 1, mon })), dai = Buffer.alloc(4); dai.writeUInt32LE(ml.length);
      mkdirSync(kho, { recursive: true }); for (const f of readdirSync(kho)) try { if (Date.now() - statSync(path.join(kho, f)).mtimeMs > 3600e3) { rmSync(path.join(kho, f), { force: true }); this.goiXuat.delete(f.slice(0, 24)); } } catch { /* đang tải: lần sau dọn */ }
      const ra = path.join(kho, `${khoa}.ntv`), g = await open(ra, 'w');
      try { await g.writeFile(Buffer.concat([HIEU, dai, ml])); for (const [f, x] of noi) { let n = 0; for await (const k of createReadStream(f, { highWaterMark: 1 << 20 })) { n += k.length; await g.writeFile(k); } if (n !== x.dai) throw new SaiYeuCau('Có món vừa thay đổi trong lúc xuất. Bấm xuất lại.'); } await g.close(); } catch (e) { await g.close().catch(() => {}); await xoaDan(ra); throw e.code === 'ENOSPC' ? HET_DIA() : e; }
      this.goiXuat.set(khoa, rieng.length === 1 ? mon[0].the.ten : `Kho NTV ${rieng.length} món`);
      return { tep: `/api/kho-tn/goi/${khoa}.ntv` };
    });
  }
  goi(khoa) { const ten = this.goiXuat.get(khoa); return ten ? { tep: path.join(MOI_TRUONG, 'xuat_ntv', `${khoa}.ntv`), ten: `${ten}.ntv` } : null; }

  async nhapGoi(vao, tam, tinHieu, vanThem) {
    const h = openSync(vao, 'r'); let ml, vt;
    try {
      const co = fstatSync(h).size, dau = Buffer.alloc(12); if (readSync(h, dau, 0, 12, 0) < 12 || !dau.subarray(0, 8).equals(HIEU)) throw HONG_NTV();
      const n = dau.readUInt32LE(8); if (n > 4e6 || 12 + n > co) throw HONG_NTV();
      const b = Buffer.alloc(n); readSync(h, b, 0, n, 12); try { ml = JSON.parse(b.toString('utf8')); } catch { throw HONG_NTV(); }
      if (!laVat(ml) || !Array.isArray(ml.mon) || !ml.mon.length || ml.mon.length > NHIEU_GOI) throw HONG_NTV();
      if (ml.ban !== 1) throw new SaiYeuCau('Tệp này do bản app mới hơn tạo ra. Cập nhật app rồi thêm lại.');
      vt = 12 + n; for (const m of ml.mon) for (const t of (Array.isArray(m?.tep) ? m.tep : [null])) { if (!laVat(t) || !Number.isInteger(t.dai) || t.dai < 0 || t.dai > NANG_NHAT) throw HONG_NTV(); t.tai = vt; vt += t.dai; }
      if (vt !== co) throw HONG_NTV();
    } finally { closeSync(h); }
    const ra = [], trung = []; let hong = 0, la = 0, loi = null;
    for (const [i, m] of ml.mon.entries()) {
      if (tinHieu?.aborted) break;
      if (Array.isArray(vanThem) && !vanThem.includes(i)) continue;
      const n = typeof m.muc === 'string' ? this.ngan.get(m.muc) : null; if (!n?.the) { la++; continue; }
      const dauGoi = [...docDau(m.the?.dau), ...m.tep.filter((x) => x.ten === n.tep[0] && laBam(x.sha256)).map((x) => x.sha256)]; let co = null;
      if (!vanThem) try { co = n.trung ? n.trung(m.the) : await this.timTrung(n, dauGoi, m.tep.find((x) => x.ten === n.tep[0])?.dai); } catch { /* thẻ hỏng: bước dưới báo */ }
      if (co) { trung.push({ i, ma: co.ma, ten: co.ten }); continue; }
      const noi = path.join(tam, `mon_${i}`); mkdirSync(noi);
      try {
        for (const t of m.tep) {
          if (!n.tep.includes(t.ten) || existsSync(path.join(noi, t.ten))) throw HONG_NTV();
          const f = path.join(noi, t.ten), b = createHash('sha256'), g = await open(f, 'w');
          try { if (t.dai) for await (const k of createReadStream(vao, { start: t.tai, end: t.tai + t.dai - 1 })) { b.update(k); await g.writeFile(k); } } finally { await g.close(); }
          if (b.digest('hex') !== t.sha256) throw HONG_NTV();
          // Ảnh được vẽ lại từ đầu bằng ffmpeg, nên không mang theo gì lạ từ máy khác.
          if (t.ten.endsWith('.png')) { await this.doiAnh(f, `${f}.moi.png`, CANH_ANH, tinHieu, 'png_pipe'); await doiTen(`${f}.moi.png`, f); }
          else if (n.kiemTep && !await n.kiemTep(t.ten, f)) throw HONG_NTV();
        }
        if (n.tep.some((t) => t !== 'anh.png' && !n.khongBuoc?.includes(t) && !existsSync(path.join(noi, t)))) throw HONG_NTV();
        if (n.ma === 'hinh_anh') await this.doiAnh(path.join(noi, 'goc.png'), path.join(noi, 'anh.png'), 640, tinHieu);
        const the = laVat(m.the) ? { ...m.the, dau: dauGoi } : {};
        if (n.ma === 'do_vat') { // số đo lấy từ chính lưới, không tin thẻ; lưới sai thì bị loại ngay, không đợi tới lúc làm phim
          const tin = await this.dungDoVat(['kiem', noi], tinHieu); Object.assign(the, { goc: tin.goc, tam_giac: tin.tam_giac });
          if (!existsSync(path.join(noi, 'anh.png'))) { writeFileSync(path.join(noi, 'tn.json'), JSON.stringify({ chinh: docChinh(the.chinh) })); await this.dungDoVat(['anh', noi], tinHieu); }
        }
        if (['do_vat', 'hinh_anh', 'dong_tac'].includes(n.ma)) this.kiemCho();
        if (n.ma === 'dong_tac') { const r = this.docTepDT(path.join(noi, 'dong_tac.json')); Object.assign(the, { dai: r.giay, lap: r.d.lap }); writeFileSync(path.join(noi, 'dong_tac.json'), JSON.stringify(r.d)); } // thẻ theo đúng tệp, tệp chỉ giữ trường đã biết
        ra.push(await this.cat(noi, n, the));
      } catch (e) { if (e.code === 'ENOSPC') throw e; hong++; loi = e; if (!(e instanceof SaiYeuCau)) console.error('Món trong gói không dùng được:', e.message); }
    }
    if (tinHieu?.aborted && !ra.length) throw DA_DUNG();
    if (!ra.length && (!trung.length || hong)) throw la && !hong ? new SaiYeuCau('Bản app này chưa dùng được các món trong tệp. Cập nhật app rồi thêm lại.') : loi instanceof SaiYeuCau ? loi : HONG_NTV();
    return { mon: ra, nhac: [hong && `${hong} món bị hỏng nên app bỏ qua.`, la && `${la} món thuộc loại bản app này chưa có.`].filter(Boolean).join(' '), trung };
  }
}
