// Hàng đợi: mỗi lần một việc. Claude viết canh.py, sau đó app tự render; dừng giữa chừng thì làm tiếp được.
import { createHash, randomBytes } from 'node:crypto';
import { copyFileSync, cpSync, existsSync, lstatSync, mkdirSync, openSync, readSync, closeSync, fstatSync, readFileSync, readdirSync, renameSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { mkdir, readFile, readdir, rename } from 'node:fs/promises';
import path from 'node:path';
import { chay, dangXemThu, doiTen } from './tien_trinh.mjs';
import { docThay, docHelp, docSuKien, dutNgang, giaiThichLoi, keQua, khongCoModel, maLoi, thamSoClaude, timClaude } from './claude.mjs';
import { APP, DU_AN, MOI_TRUONG, PHIM3D, coNhanh, envClaude, envDung, kieuVe, mayVe, pythonMoiTruong, thieuNhanh, thuMayVe, timFfmpeg } from './moi_truong.mjs';
import { chuanBiCanh, giuCanh, khoaCanh } from './canh_nhanh.mjs';
import { laHetDia, veNhanh } from './ve_nhanh.mjs';
import { KHOA, cauCho } from './khoa_nang.mjs';
import { chepAm, chepAmDan } from './am_thanh.mjs';
import { mauTrongCanh } from './mau_san.mjs';
import { AM, BOI_CANH, CHAT_LUONG, HIEU_UNG, canhCoHat, coHat, SaiYeuCau, TI_LE, TN, XE_MOT_CANH, chonModel, coHinh, coTrongKho, docAm, docModel, docSua, docTen, docTn, docYeuCau, gioiHan, laDai, loiNhac, monNhacTen, tenCua, tieuDe } from './kho.mjs';
import { banMoi, caNhom, docDoan, ghepPhim, nhomCua, suyBan, traBia } from './thu_vien.mjs';
import { chac, ghiBen, loiDia } from './ben_vung.mjs';
import { chacDan, chepTep, nhipNghi, xoaDan } from './khong_dung.mjs';
import { CHUONG, duongViec } from './ma_viec.mjs';
import { PhimDai, chepChuong, docDy, khoaSua, maChuong, ngansangDai } from './phim_dai.mjs';
import { cauGianDoan, docPhim } from './khoi_phuc.mjs';
import { BanDau, coBanDau, donBanDau, tepBanDau } from './ban_dau.mjs';
import { nhoVe } from './con_sot.mjs';
import { giuThuc } from './giu_thuc.mjs';
import { quaNgu } from './gio_thuc.mjs';
import { ghiViec } from './nhat_ky.mjs';
import { canTrong } from './o_dia.mjs';
import { docCachDat, hoanThien, layLogo, lechKet, lechMoDau, lenhMotKhung, nhoCachDat, tepLogo, vietSrt, xepPhuDe } from './hau_ky.mjs';

export const MA = /^[a-z0-9]{6,40}$/;
const DANG = new Set(['claude', 'render']);
/** Người dùng chờ bao lâu: từ lúc bấm tới lúc xong, gồm chờ lượt, Claude viết, dựng, vẽ. Không tính lúc phim đứng chờ người dùng duyệt bảng phân cảnh. Làm tiếp phim dở thì tính từ lúc bấm Làm tiếp. */
export function tinhCho(v, duyet, nay = Date.now()) {
  const giay = (v.giay_truoc ?? 0) + Math.max(0, Math.round((nay - Math.max(v.xep_luc ?? nay, v.cho_tu ?? 0)) / 1000)); Object.assign(v, duyet ? { giay_truoc: giay } : { giay_cho: giay, giay_truoc: undefined }); v.cho_tu = undefined;
}
const FPS = 24, DAU_CHEP = 'dang_chep'; // tệp đánh dấu trong thư mục phim đang chép dở
/** Giây mỗi khung, đo từ khung thứ năm: trang vẽ gửi dồn mấy khung đầu một lượt nên tính cả chúng thì "còn vài giây" mà thật ra còn cả chục phút. */
export const nhipVe = (moc) => (moc.length > 6 ? (moc.at(-1)[0] - moc[4][0]) / 1000 / (moc.at(-1)[1] - moc[4][1]) : null);
/** GB phải còn trống để vẽ rồi ghép: bản sạch và bản có chữ cùng nằm trên ổ một lúc, mỗi điểm ảnh mỗi giây chừng nửa byte. */
/** Trang hỏi tình hình mỗi giây, nên lời kể, câu thoại rất dài không gửi kèm: cắt ngắn và ghi cat_dai để trang hỏi bản đủ khi cần. Phim xong chỉ gửi lại khi thư viện đổi nên giữ dài hơn cho ô tìm. */
const catDai = (v) => { const ke = v.trang_thai === 'xong' ? 40000 : 4000, so = v.trang_thai === 'xong' ? 100 : 30; return v.prompt?.length > ke || v.loi_thoai?.length > so ? { prompt: v.prompt?.slice(0, ke), loi_thoai: v.loi_thoai?.slice(0, so), cat_dai: true } : null; };
export const choPhim = (rong, cao, dai) => Math.max(.2, Math.ceil((.1 + rong * cao * .5 * dai * 2 / 2 ** 30) * 10) / 10);

const anhDu = (f) => { // PNG bị cắt ngang khi tắt máy thì không có khối IEND ở cuối
  let h;
  try {
    h = openSync(f, 'r'); const n = fstatSync(h).size; if (n < 60) return false;
    const b = Buffer.alloc(12); readSync(h, b, 0, 12, n - 12); return b.toString('latin1', 4, 8) === 'IEND';
  } catch { return false; } finally { if (h !== undefined) closeSync(h); }
};

/** Giây cho mỗi khung, đo từ các mốc [lúc, số khung đã xong] của lượt này; một nhịp đếm có thể thấy nhiều khung mới. */
export function giayKhung(moc) {
  const m = moc.slice(-13);
  return m.length < 2 ? null : (m.at(-1)[0] - m[0][0]) / 1000 / (m.at(-1)[1] - m[0][1]);
}

/** Lời báo về tiếng cho người dùng: chỉ những gì làm phim thiếu tiếng; chuyện canh giờ câu nói là việc của Claude. */
export const nhacAm = (ds, thieu = []) => {
  const c = (ds ?? []).filter((s) => /không ra tiếng|mấp máy|không phát được|không ghép được/.test(s));
  return [c.length && `Phim thiếu một phần tiếng: ${c.slice(0, 3).join('; ')}.`.slice(0, 500), thieu.length && `Chưa đưa được ${thieu.map((t) => `“${t}”`).join(', ')} vào phim. Bấm Sửa phim và nói rõ muốn nghe âm đó lúc nào.`].filter(Boolean).join(' ') || undefined;
};
/** Ghi nhật ký phần tiếng ở cửa sổ đen; người dùng chỉ thấy lời báo ngắn. */
const nhatKyAm = (d) => { if (d?.startsWith('CHI TIẾT ÂM THANH:')) console.error(d); };

/** Lỗi có mã để trang biết nên mời người dùng làm gì. kyThuat: câu gốc, nằm trong phần chi tiết cho người hỗ trợ. */
const loiMa = (ma, cau, kyThuat) => Object.assign(new Error(cau), { maLoi: ma, kyThuat });
const loiVe = (chiTiet) => { console.error('Dựng phim lỗi:', chiTiet); return loiMa('ve', 'Máy chưa dựng được phim. Đóng bớt chương trình nặng rồi bấm Làm lại. Vẫn lỗi thì vào Cài đặt, tải tệp hỗ trợ và gửi cho người giúp bạn.', chiTiet); };
const maCua = (e) => e.maLoi ?? (e.hetDia || e.code === 'ENOSPC' || laHetDia(e.message) || /^Ổ đĩa đã đầy/.test(e.message) ? 'het_dia' : e.taiCanh ? 'canh' : 'khac');

const BO_CUOI = /^(?:ở|trên|dưới|trong|ngoài|vào|ra|lên|xuống|sang|tới|đến|về|theo|cùng|với|và|rồi|thì|mà|để|cho|của|từ|bằng|qua|giữa|cạnh|bên|như|là|bị|được|đang|rất|một|các|những|không|cả|nhau|khi|lúc)$/iu;
/** Tên hai đến bốn chữ đặt dưới dải cú máy, rút từ câu Claude tả cú đó. */
export function tenCu({ ke, co, ai = [] }) {
  const chu = (ke ?? '').split(/[,.;:!?…(]| rồi | và /u)[0].trim().split(/\s+/).filter(Boolean), ten = chu.slice(0, 4), hoa = (x) => /^\p{Lu}/u.test(x ?? '');
  if (chu.length > 4) { if (hoa(ten[3]) && hoa(chu[4])) ten.pop(); while (ten.length > 2 && BO_CUOI.test(ten.at(-1))) ten.pop(); } // không cắt đôi tên riêng, không bỏ lửng ở một chữ nối
  return ten.join(' ') || [co, ai[0]].filter(Boolean).join(' ');
}

/** Những gì một lần sửa đổi trong viec.json; bỏ lần sửa thì trả lại hết, kể cả thứ trước đó chưa có. */
const KHOA_SUA = ['da_thay', 'yeu_cau', 'rieng', 'model', 'dau_goc', 'ghi_chu', 'am_thanh', 'hieu_ung', 'tai_nguyen', 'dai', 'dai_cu', 'tu', 'den', 'co_cu', 'canh_nguyen', 'loi_canh', 'sua_dai', 'chuong'];

/** Dừng một lượt làm, kể cả phần Claude đang viết trước chương sau. */
const ngat = (lan) => { lan.huy = true; lan.t?.huy(); if (lan.phu) ngat(lan.phu.lan); for (const x of lan.con ?? []) ngat(x); }; // con: các chương của phim dài đang làm cùng lúc

export class HangDoi {
  constructor({ thuMuc = DU_AN, claude = timClaude, nap = true } = {}) {
    this.goc = thuMuc; this.timClaude = claude; this.ds = new Map(); this.dang = null; this.help = null; this.tatHan = false; this.dangGhep = new Set(); this.tienGhep = new Map(); this.dangChep = new Map(); /* mã phim gốc -> { khoa, phan, hua } */ this.dangXoa = new Map(); /* mã phim đang bị xóa hẳn -> lời hứa của lượt xóa */ this.tienXoa = null; /* { xong, tong } */ this.ngan = new Set(); this.anhNay = null; this.noiNho = new Map(); this.banTv = 0; this.moLuc = randomBytes(4).toString('hex');
    mkdirSync(thuMuc, { recursive: true });
    if (nap) { for (const id of readdirSync(thuMuc)) this.napMot(id); this.napXong(); }
  }
  napMot(id) {
    if (!MA.test(id)) return;
    try {
      const v = docPhim(path.join(this.goc, id), id);
      if (!v) return this.donDoDang(id);
      if (DANG.has(v.trang_thai)) Object.assign(v, { buoc: cauGianDoan(v), trang_thai: 'gian_doan', con_lai: undefined });
      this.ds.set(id, v);
    } catch { /* thư mục lạ hoặc hỏng: bỏ qua, không xóa */ }
  }
  napXong() { try { suyBan(this); } catch (e) { console.error('Không suy được số bản:', e); } }
  /** Lúc mở app, với nap: false: đọc từng phim và nhường giữa chừng. Chưa đọc xong thì chưa ai được dùng hàng đợi này. */
  async napDan(nhuong, bao = () => {}) { const ds = readdirSync(this.goc); for (let i = 0; i < ds.length; i++) { this.napMot(ds[i]); bao(i + 1, ds.length); await nhuong(); } this.napXong(); return this; }

  /** App tắt ngang lúc đang chép sang bản mới: bỏ thư mục chép dở, phim gốc không đụng tới. Còn chút gì giống phim thật thì để nguyên. */
  donDoDang(id) {
    if (!existsSync(this.d(id, DAU_CHEP)) || ['viec.json', 'viec.json.cu', 'phim.mp4'].some((f) => existsSync(this.d(id, f)))) return;
    xoaDan(this.d(id)).then(() => console.log(`Đã dọn bản chép dở ${id}.`), (e) => console.error(`Chưa dọn được bản chép dở ${id}:`, e.message));
  }

  /** Thư mục của một phim, hoặc của một chương trong phim dài. */
  duong(id) { return duongViec(id); }
  d(id, ...ten) { return path.join(this.goc, duongViec(id), ...ten); }
  coHinh(v) { return process.env.NTV_DO_PHAN_GIAI?.split('x').map(Number) ?? coHinh(v); }
  /** Bản nháp mới nên vẽ 1280x720 không: chỉ khi phim nháp gần nhất vẽ bằng card thật và đủ nhanh để phim 15 giây vẫn vẽ xong trong khoảng một phút. */
  nhapNet() {
    const v = [...this.ds.values()].filter((x) => x.trang_thai === 'xong' && x.may === 'NHANH' && x.chat_luong === 'nhap' && x.giay_khung).sort((a, b) => b.xong_luc - a.xong_luc)[0];
    return !!v && v.phan_mem === false && v.giay_khung <= (v.nhap_net ? .2 : .05);
  }
  /** Đã có cảnh để vẽ: canh.py của phim ngắn, dàn ý của phim dài. */
  coCanh(id) { return existsSync(this.d(id, 'canh.py')) || existsSync(this.d(id, 'dan_y.json')); }

  luu(v) {
    if (this.dangXoa.has(v.id)) return Promise.resolve(); // thư mục đang biến mất, đừng ghi lại vào đó
    this.banTv++; ghiViec(v);
    const x = ghiBen(this.d(v.id, 'viec.json'), JSON.stringify(v, null, 1));
    x.catch((e) => console.error(`Phim ${v.id}: chưa ghi được viec.json:`, e.message)); return x;
  }

  /** Đổi trạng thái rồi ghi. Ổ đầy thì trả lại như cũ để người dùng dọn chỗ xong bấm lại được. */
  doiVaGhi(v, doi, them = () => {}) {
    const cu = { ...v }; Object.assign(v, doi);
    try { them(); return this.luu(v); } catch (e) { for (const k of Object.keys(v)) if (!(k in cu)) delete v[k]; Object.assign(v, cu); throw loiDia(e); }
  }

  /** Đổi khi thư viện có thể đã đổi, để trang chỉ tải lại lúc cần. */
  phienThuVien() { return `${this.moLuc}-${this.banTv}-${this.ds.size - this.dangXoa.size}`; }

  /** Phim đang bị xóa hẳn thì coi như không còn, trừ chính việc xóa (caDangXoa). */
  lay(id, caDangXoa = false) { const v = typeof id === 'string' && MA.test(id) && this.ds.get(id); if (!v || (!caDangXoa && this.dangXoa.has(id))) throw Object.assign(new SaiYeuCau('Không tìm thấy phim này.'), { ma: 404 }); return v; }

  /** Mã các nơi trong canh.py của phim ngắn, theo thứ tự; nhớ theo giờ ghi tệp vì trang hỏi mỗi giây. */
  noiCanh(id) {
    const f = this.d(id, 'canh.py'); let t; try { t = statSync(f).mtimeMs; } catch { return undefined; } const cu = this.noiNho.get(id); if (cu?.t === t) return cu.noi;
    let ma = ''; try { ma = readFileSync(f, 'utf8').replace(/^\s*#.*$/gm, ''); } catch { return undefined; }
    const noi = [...ma.matchAll(/\b(?:Phim|Doan)\(\s*(?:bc\s*=\s*)?(['"])([a-z]\w*)\1/g)].map((m) => m[2]), r = noi.length ? noi : undefined; this.noiNho.set(id, { t, noi: r }); return r;
  }

  /** Ảnh xem_dai.png Claude đang soi: { luc, lan, than }. Chỉ trong lúc Claude viết, chỉ ảnh dựng ở lượt này, và phải là tệp PNG thường đã ghi đủ. coThan: đọc cả ruột ảnh. */
  xemNay(v, coThan = false) {
    if (v?.trang_thai !== 'claude') return null; let id = v.id;
    if (v.chuong) { const k = `${v.id}|${v.chuong.nay}|${v.chuong.luc}`; if (!v.chuong.nay) return null; if (this.xemChuong?.k !== k) { const c = docDy(this, v.id)?.chuong[v.chuong.nay - 1]; this.xemChuong = { k, id: c && maChuong(v.id, c.ma) }; } id = this.xemChuong.id; if (!id) return null; }
    const f = this.d(id, 'xem_dai.png'); let h = null;
    try {
      const t = lstatSync(f); if (!t.isFile() || t.size < 60 || t.size > 40e6 || t.mtimeMs < (v.bat_dau ?? 0) - 2000) return null;
      let than = null; const dau = Buffer.alloc(8), cuoi = Buffer.alloc(12); if (coThan) { than = readFileSync(f); than.copy(dau, 0, 0, 8); than.copy(cuoi, 0, than.length - 12); } else { h = openSync(f, 'r'); readSync(h, dau, 0, 8, 0); readSync(h, cuoi, 0, 12, t.size - 12); }
      if (dau.toString('latin1') !== '\x89PNG\r\n\x1a\n' || cuoi.toString('latin1', 4, 8) !== 'IEND') return null; // đang ghi dở
      let lan = 1; try { lan = Math.max(1, Number(JSON.parse(readFileSync(this.d(id, '.xem_thu.lan'), 'utf8')).dai) || 1); } catch { /* không đếm được */ }
      return { luc: Math.round(t.mtimeMs), lan, ...(than ? { than } : {}) };
    } catch { return null; } finally { if (h !== null) closeSync(h); }
  }

  danhSach(loc = () => true) {
    const cho = [...this.ds.values()].filter((v) => v.trang_thai === 'cho').sort((a, b) => a.xep_luc - b.xep_luc).map((v) => v.id);
    return [...this.ds.values()].filter((v) => !v.xoa_luc && !this.dangXoa.has(v.id) && loc(v)).sort((a, b) => b.tao_luc - a.tao_luc).map(({ phien, canh_xong, dau_goc, rieng, da_hoi_am, da_hoi_hat, ve_xong, hau_xong, truoc_sua, loi_canh, sua_dai, tieng_xong, ...v }) => ({ ...v, ...catDai(v), noi_canh: v.chuong ? undefined : this.noiCanh(v.id), cho_thu: cho.indexOf(v.id) + 1 || undefined, co_canh: this.coCanh(v.id), co_bia: this.bia(v.id) !== null, co_phan_canh: v.chuong ? existsSync(this.d(v.id, 'phan_canh.json')) : existsSync(this.d(v.id, 'cu_01.png')), co_srt: existsSync(this.d(v.id, 'phim.srt')), co_khung_nay: this.anhNay?.id === v.id || undefined, xem_nay: this.xemNay(v) ?? undefined }));
  }

  bia(id) { return ['bia.png', 'xem_thu.png'].map((f) => this.d(id, f)).find((f) => existsSync(f)) ?? null; }

  datMa(v) {
    const n = new Date(), hai = (x) => String(x).padStart(2, '0');
    v.id = `${n.getFullYear()}${hai(n.getMonth() + 1)}${hai(n.getDate())}${hai(n.getHours())}${hai(n.getMinutes())}${hai(n.getSeconds())}${randomBytes(3).toString('hex')}`;
    Object.assign(v, { trang_thai: 'cho', buoc: 'Đang chờ tới lượt', tao_luc: Date.now(), xep_luc: Date.now(), nhom: nhomCua(v), ban: v.ban ?? 1 });
    mkdirSync(this.d(v.id), { recursive: true });
  }
  them(v, chuanBi) {
    this.datMa(v);
    try { chuanBi(v); chac(...readdirSync(this.d(v.id)).map((f) => this.d(v.id, f))); this.luu(v); } catch (e) { rmSync(this.d(v.id), { recursive: true, force: true, maxRetries: 5, retryDelay: 200 }); throw loiDia(e); } // không để lại thư mục thừa
    this.ds.set(v.id, v); this.keTiep();
    return v;
  }

  /** Như them() cho phim nhiều tệp: chuanBi chép dần, trong lúc đó máy chủ vẫn trả lời. Phim chỉ vào hàng đợi khi đã đủ tệp; chép hỏng thì không để lại gì. */
  async themDan(v, chuanBi) {
    try {
      this.datMa(v); writeFileSync(this.d(v.id, DAU_CHEP), ''); await chuanBi(v); await chacDan(...(await readdir(this.d(v.id))).map((f) => this.d(v.id, f)));
      if (this.tatHan) throw new Error('App đang tắt'); Object.assign(v, { tao_luc: Date.now(), xep_luc: Date.now() }); await this.luu(v); // viec.json ghi sau cùng: có nó nghĩa là đã đủ tệp
    } catch (e) { await xoaDan(this.d(v.id)).catch((x) => console.error('Chưa dọn được bản chép dở, lần mở sau dọn:', x.message)); throw loiDia(e); }
    this.ds.set(v.id, v); this.keTiep(); xoaDan(this.d(v.id, DAU_CHEP)).catch(() => {}); return v;
  }

  /** Chép phim id sang chỗ khác, mỗi phim một lần một lúc. Bấm đúp cùng một yêu cầu (khoa giống nhau) thì cả hai nhận chung một kết quả. */
  chepMotLan(id, khoa, f) {
    const cu = this.dangChep.get(id); if (cu?.khoa === khoa) return cu.hua; this.khongChep(id);
    const m = { khoa, phan: 0 }; this.dangChep.set(id, m);
    m.hua = f((p) => { if (this.tatHan) throw new Error('App đang tắt'); m.phan = Math.round(p * 100); }).finally(() => { this.dangChep.delete(id); this.keTiep(); }); m.hua.catch(() => {}); return m.hua; // nơi gọi không chờ thì lỗi đừng thành lỗi lạ của cả app
  }
  khongChep(id) { if (this.dangChep.has(id)) throw new SaiYeuCau('App đang chép phim này. Chờ chép xong rồi bấm lại.'); }

  /** Chép âm từ kho (hoặc từ phim gốc) vào thư mục phim và ghi am_thanh.json, để phim không hỏng khi kho đổi. */
  ghiAm(v, goc) {
    if (!v.am_thanh) return; for (const x of this.canAm(v, goc)) x.m.dai = +chepAm(...x.chep).toFixed(2);
    writeFileSync(this.d(v.id, 'am_thanh.json'), JSON.stringify(v.am_thanh));
  }
  async ghiAmDan(v, goc) {
    if (!v.am_thanh) return; for (const x of this.canAm(v, goc)) x.m.dai = +(await chepAmDan(...x.chep)).toFixed(2);
    writeFileSync(this.d(v.id, 'am_thanh.json'), JSON.stringify(v.am_thanh));
  }
  /** Những âm phải chép: { m, chep: [từ đâu, tới đâu, số giây cần] }. */
  * canAm(v, goc) {
    for (const [ma, m] of Object.entries(v.am_thanh.mon)) {
      const cu = goc && existsSync(this.d(goc, m.tep)) ? this.d(goc, m.tep) : null, a = AM.get(ma), kho = a?.duong, can = Math.max(90, v.dai);
      const tu = m.chon || (m.dai >= 90 && m.dai < can && a?.dai > m.dai + 1) ? kho ?? cu : cu ?? kho; // vừa chọn lại, hoặc bản trong phim gốc bị cắt ngắn hơn phim này cần, thì lấy trong kho
      if (!tu) throw new SaiYeuCau(`Âm “${m.ten}” không còn trong kho.`);
      if (tu === this.d(v.id, m.tep)) continue; // sửa ngay trong phim đang chờ duyệt: tệp đã nằm đúng chỗ
      yield { m, chep: [tu, this.d(v.id, m.tep), can] };
    }
  }

  /** Chép đồ vật, hình ảnh vào thư mục phim và ghi tai_nguyen.json, để phim không hỏng khi kho đổi. Bản của phim gốc được ưu tiên, trừ món vừa chọn lại. */
  ghiTn(v, goc) {
    if (!v.tai_nguyen) return; for (const x of this.canTn(v, goc)) copyFileSync(...x);
    writeFileSync(this.d(v.id, 'tai_nguyen.json'), JSON.stringify(v.tai_nguyen));
  }
  async ghiTnDan(v, goc) {
    if (!v.tai_nguyen) return; for (const x of this.canTn(v, goc)) await chepTep(...x);
    writeFileSync(this.d(v.id, 'tai_nguyen.json'), JSON.stringify(v.tai_nguyen));
  }
  * canTn(v, goc) {
    for (const [ma, m] of Object.entries(v.tai_nguyen)) {
      if (!m.tep) continue; // động tác có sẵn của app: không có tệp kèm
      const cu = goc && existsSync(this.d(goc, m.tep)) ? this.d(goc, m.tep) : null, c = TN.get(ma)?.duong, kho = c && existsSync(c) ? c : null, tu = m.chon ? kho ?? cu : cu ?? kho;
      if (!tu) throw new SaiYeuCau(`“${m.ten}” không còn trong kho. Bỏ chọn món đó rồi làm lại.`);
      yield [tu, this.d(v.id, m.tep)];
    }
  }

  /** Phim ngắn trả về phim ngay, phim dài trả về lời hứa. danY: phim cover dài đã có sẵn dàn ý chia theo chỗ cắt của mẫu; keToi: lời kể do app tự lập (bảng dựng cover) được dài hơn lời người dùng gõ; chuanBi: đặt thêm tệp vào thư mục phim trước khi tới lượt (phim dài thì được chờ). */
  tao(d, { danY, chuanBi, keToi } = {}) {
    const { yc, giong } = docYeuCau(danY ? d : this.layGiongCu(d), { cover: !!danY, keToi }), dat = d.logo === undefined ? null : docCachDat(d.logo), l = layLogo();
    if (d.logo !== undefined && l) nhoCachDat(dat);
    if (dat && l) yc.logo = { ...dat, sang: l.sang };
    if (yc.chat_luong === 'nhap' && this.nhapNet()) yc.nhap_net = true;
    const nhieu = laDai(yc.dai), moi = { ...yc, tieu_de: tieuDe(yc.prompt), ...(nhieu ? { chuong: { tong: 0, xong: 0 } } : {}) }, ghi = (v) => { this.ghiHieuUng(v); if (yc.logo) copyFileSync(tepLogo(), this.d(v.id, 'logo.png')); for (const g of giong) writeFileSync(this.d(v.id, g.tep), g.b); if (yc.rieng) writeFileSync(this.d(v.id, 'tu_tao.json'), JSON.stringify(yc.rieng)); if (danY) writeFileSync(this.d(v.id, 'dan_y.json'), JSON.stringify(danY)); };
    if (nhieu) return this.themDan(moi, async (v) => { await this.ghiAmDan(v); await this.ghiTnDan(v); ghi(v); await chuanBi?.(v); }); // nhạc của phim dài có thể nặng cả trăm MB
    return this.them(moi, (v) => { this.ghiAm(v); this.ghiTn(v); ghi(v); chuanBi?.(v); });
  }

  /** Dùng lại lời kể của phim cũ: { tu_phim, tep } thay cho wav thì lấy tệp giọng ngay trong phim đó. */
  layGiongCu(d) {
    if (!Array.isArray(d?.loi_thoai)) return d;
    return { ...d, loi_thoai: d.loi_thoai.slice(0, gioiHan(Number(d.dai)).thoai + 1).map((t) => {
      if (!t?.tu_phim || t.wav) return t;
      const v = this.lay(t.tu_phim); if (!v.loi_thoai.some((x) => x.tep && x.tep === t.tep) || !existsSync(this.d(v.id, t.tep))) throw new SaiYeuCau('Tệp giọng nói của phim cũ không còn. Chọn lại tệp giọng cho câu đó.');
      return { ...t, wav: readFileSync(this.d(v.id, t.tep)).toString('base64') };
    }) };
  }

  /** Chép công thức các mẫu mau_... mà cảnh dùng vào phim, để sau này chỉnh mẫu thì phim cũ giữ nguyên hình. */
  ghiMau(v) {
    const mau = mauTrongCanh(readFileSync(this.d(v.id, 'canh.py'), 'utf8')); if (!Object.keys(mau).length) return;
    v.rieng = { ...mau, ...v.rieng }; writeFileSync(this.d(v.id, 'tu_tao.json'), JSON.stringify(v.rieng));
  }

  ghiHieuUng(v) { writeFileSync(this.d(v.id, 'hieu_ung.json'), JSON.stringify({ muc: v.hieu_ung })); }

  /** Bản mới nối tiếp từ cảnh đã có; bản cũ giữ nguyên trong thư viện. Phim dài có hàng trăm chương nên chép dần và trả về lời hứa; phim ngắn trả về phim ngay. */
  noiTiep(id, doi) {
    const c = this.lay(id);
    if (c.xoa_luc) throw new SaiYeuCau('Phim đang ở Thùng rác. Khôi phục rồi làm tiếp.');
    if (['cho', 'claude'].includes(c.trang_thai)) throw new SaiYeuCau('Chờ Claude viết xong cảnh này đã.');
    if (!this.coCanh(id)) throw new SaiYeuCau('Phim này chưa có cảnh để dùng lại.');
    const { prompt, boi_canh, boi_canh_them, chuyen_canh, dai, nhan_vat, loi_thoai, phien, model, model_that, rieng, am_thanh, tai_nguyen, ti_le, kieu_quay, phu_de, logo, duyet } = c, thanhDai = !c.chuong && laDai(doi.dai ?? dai), nhieu = c.chuong || thanhDai, nhap_net = (c.chat_luong === 'nhap' ? c.nhap_net : (doi.chat_luong ?? c.chat_luong) === 'nhap' && this.nhapNet()) || undefined;
    const moi = { prompt, boi_canh, boi_canh_them, chuyen_canh, dai, nhan_vat, loi_thoai, phien, model, model_that, rieng, hieu_ung: c.hieu_ung ?? 'tat', ti_le, kieu_quay, phu_de: phu_de ?? true, logo, duyet, ...(am_thanh ? { am_thanh: docAm(null, '', am_thanh) } : {}), ...(tai_nguyen ? { tai_nguyen: docTn(null, '', tai_nguyen) } : {}), chat_luong: c.chat_luong, nhap_net, tieu_de: c.tieu_de, sao: c.sao, nhom: nhomCua(c), ban: banMoi(this, c), goc: id, dau_goc: this.dauVanTay(this.d(id, 'canh.py')), ...(nhieu ? { chuong: { tong: c.chuong?.tong ?? 1, xong: 0 }, ...(doi.yeu_cau ? { sua_dai: { khoa: khoaSua() } } : {}) } : {}), ...doi };
    const kem = [...(nhieu ? [] : ['canh.py']), 'xem_thu.png', 'tu_tao.json', 'logo.png', ...loi_thoai.map((t) => t.tep).filter(Boolean), ...readdirSync(this.d(id)).filter((f) => f.endsWith('.dongtac.json'))].filter((f) => existsSync(this.d(id, f))), cuoi = (v) => { if (doi.rieng) writeFileSync(this.d(v.id, 'tu_tao.json'), JSON.stringify(doi.rieng)); this.ghiHieuUng(v); };
    if (!nhieu) return this.them(moi, (v) => { this.ghiAm(v, id); this.ghiTn(v, id); for (const f of kem) copyFileSync(this.d(id, f), this.d(v.id, f)); cuoi(v); });
    const hua = this.chepMotLan(id, JSON.stringify([doi, doi.sua_dai && { ...doi.sua_dai, khoa: 0 }], (k, x) => (k === 'sua_dai' ? undefined : x)), (bao) => this.themDan(moi, async (v) => {
      if (c.chuong) await chepChuong(this, c, v, bao); else ngansangDai(this, c, v);
      await this.ghiAmDan(v, id); await this.ghiTnDan(v, id); for (const f of kem) await chepTep(this.d(id, f), this.d(v.id, f)); cuoi(v); bao(1);
      Object.assign(v, { tieu_de: c.tieu_de, sao: c.sao, ...(doi.ban ? {} : { ban: banMoi(this, c) }) }); // trong lúc chép, phim gốc có thể đã được đổi tên hay có thêm bản khác
    }));
    hua.id ??= moi.id; return hua; // mã đã đặt ngay từ đầu, cho nơi gọi không chờ (mục Cover)
  }

  sua(id, d) {
    const v0 = this.lay(id), cuAm = v0.am_thanh, bat = d?.am_thanh && typeof d.am_thanh === 'object' ? d.am_thanh : null, chon = bat && Array.isArray(bat.chon) && bat.chon.length > 0;
    const doi = (k) => !!bat && (bat[k] === true) !== (cuAm?.[k] === true), batGiong = doi('giong') && bat.giong === true, trong = d?.yeu_cau === undefined || d.yeu_cau === null || (typeof d.yeu_cau === 'string' && !d.yeu_cau.trim());
    const cuHu = v0.hieu_ung ?? 'tat', muc = d?.hieu_ung ?? cuHu, doiHu = muc !== cuHu; if (muc !== 'tat' && !(typeof muc === 'string' && Object.hasOwn(HIEU_UNG, muc))) throw new SaiYeuCau('Mức hiệu ứng không hợp lệ.');
    // Chỉ tắt giọng, đổi mức hiệu ứng hay bật tắt tiếng tự động: cảnh không đổi, dựng lại là đủ, không tốn lượt Claude.
    const chonTn = Array.isArray(d?.tai_nguyen) && d.tai_nguyen.length > 0, chiTieng = trong && !chon && !chonTn && !batGiong && (doi('giong') || doi('tu_dong') || doiHu);
    const tuViet = [chonTn && 'Thêm các đồ vật, hình ảnh người dùng vừa chọn vào chỗ hợp nhất, thấy rõ trong hình.', chon && 'Thêm các âm người dùng vừa chọn vào chỗ hợp nhất.', batGiong && 'Giọng đọc vừa được bật: xem lại giờ các câu nói để không ai nói chồng và câu cuối xong trước khi hết phim.'].filter(Boolean).join(' ');
    const suaDai = this.docSuaDai(v0, d), vCu = suaDai?.chuong ? { id: suaDai.id } : v0; // phim dài: chỉ rõ chương thì chỉ chương đó phải làm lại
    const yeu_cau = trong && (chiTieng || tuViet) ? tuViet && `${tuViet} Giữ nguyên mọi thứ khác.` : this.suaCu(vCu, d?.cu) + docSua(d?.yeu_cau), model = d?.model === undefined ? {} : { model: docModel(d.model) };
    // Món tự tạo được nhắc tên trong lời sửa thì chép thêm vào phim; món phim đã có giữ nguyên bản cũ.
    const cu = this.lay(id).rieng ?? {}, moi = monNhacTen(yeu_cau).filter((c) => !Object.hasOwn(cu, c.ma)), rieng = moi.length ? { rieng: { ...cu, ...Object.fromEntries(moi.map((c) => [c.ma, c])) } } : {};
    const am = docAm(bat, yeu_cau, cuAm), coTieng = am && (cuAm || am.giong || am.tu_dong || Object.keys(am.mon).length) ? { am_thanh: am } : {};
    const tn = docTn(d?.tai_nguyen, yeu_cau, v0.tai_nguyen), taiNguyen = tn ? { tai_nguyen: tn } : {};
    const hieuUng = { hieu_ung: muc === 'tat' && !chiTieng ? 'vua' : muc };
    if (v0.trang_thai === 'duyet') { // chưa vẽ phim: sửa ngay trong việc này, không đẻ thêm bản mới. Phim dài phải chép giữ nhiều chương nên trả về lời hứa.
      if (chiTieng) this.khongChep(id);
      if (chiTieng) {
        const ghi = () => { this.ghiAm(v0, id); this.ghiHieuUng(v0); };
        try { this.doiVaGhi(v0, { sua_hong: undefined, ...(am ? { am_thanh: am } : {}), ...hieuUng }, ghi); } catch (e) { try { if (!v0.am_thanh) rmSync(this.d(id, 'am_thanh.json'), { force: true }); ghi(); } catch { /* ổ vẫn đầy */ } throw e; }
        return v0;
      }
      const doan = suaDai?.dai ?? docDoan(d, v0), buocCu = v0.buoc, hongCu = v0.sua_hong, lam = () => {
      Object.assign(v0, { sua_hong: undefined, ...(v0.chuong ? { sua_dai: { ...suaDai?.gui, khoa: khoaSua() } } : {}), tu: undefined, den: undefined, dai_cu: undefined, canh_nguyen: undefined, loi_canh: undefined, yeu_cau, ...rieng, ...coTieng, ...taiNguyen, ...hieuUng, ...doan, ...model, canh_xong: false, ...(doi('giong') || doi('tu_dong') ? { canh_nguyen: true } : {}), dau_goc: this.dauVanTay(this.d(id, 'canh.py')), trang_thai: 'cho', buoc: 'Đang chờ tới lượt', xep_luc: Date.now() });
      try {
        if (rieng.rieng) writeFileSync(this.d(id, 'tu_tao.json'), JSON.stringify(rieng.rieng));
        this.ghiAm(v0, id); this.ghiTn(v0, id); this.ghiHieuUng(v0); this.luu(v0);
      } catch (e) { this.traBanDuyet(v0, buocCu, hongCu); throw loiDia(e); }
      this.keTiep(); return v0; };
      if (v0.chuong) return Object.assign(this.chepMotLan(id, JSON.stringify([yeu_cau, d]), async (bao) => {
        try { await this.giuBanDuyetDan(v0, bao); if (v0.trang_thai !== 'duyet' || v0.xoa_luc) throw new SaiYeuCau('Phim vừa được đổi ở chỗ khác nên chưa sửa. Mở lại phim rồi gửi lần nữa.'); } catch (e) { v0.truoc_sua = undefined; await xoaDan(this.d(id, 'truoc_sua')).catch(() => {}); throw loiDia(e); }
        return lam();
      }), { id });
      try { this.giuBanDuyet(v0); } catch (e) { throw loiDia(e); } return lam();
    }
    // canh_nguyen: chỉ đổi tiếng thì Claude được phép giữ nguyên cảnh.
    return this.noiTiep(id, { ...(chiTieng ? { canh_xong: true, ghi_chu: v0.ghi_chu, da_duyet: v0.da_duyet } : { yeu_cau }), da_thay: v0.da_thay, ...(doi('giong') || doi('tu_dong') ? { canh_nguyen: true } : {}), ...rieng, ...coTieng, ...taiNguyen, ...hieuUng, ...(chiTieng ? {} : suaDai ? { ...suaDai.dai, sua_dai: { ...suaDai.gui, khoa: khoaSua() } } : docDoan(d, v0)), ...model, chat_luong: Object.hasOwn(CHAT_LUONG, d?.chat_luong) ? d.chat_luong : chiTieng ? v0.chat_luong : 'nhap' });
  }

  /** Yêu cầu sửa chỉ rõ một chương (từ trang Phân cảnh): { id, chuong, gui, dai }. */
  docSuaDai(v, d) {
    if (d?.chuong === undefined) return null; const c = docDy(this, v.id)?.chuong.find((x) => x.ma === d.chuong); if (!c) throw new SaiYeuCau('Không tìm thấy chương này.');
    const moi = d.dai_chuong ?? c.dai; if (moi !== c.dai && (!Number.isInteger(moi) || !Number.isInteger(c.dai) || moi < 2 || laDai(moi))) throw new SaiYeuCau('Mỗi chương dài từ 2 đến 30 giây.');
    return { id: `${v.id}c${String(c.ma).padStart(4, '0')}`, chuong: c.ma, gui: { chuong: c.ma, ...(moi !== c.dai ? { dai_chuong: moi } : {}) }, dai: moi !== c.dai ? { dai: v.dai - c.dai + moi } : {} };
  }

  /* Sửa cảnh đang chờ duyệt rồi đổi ý, hoặc Claude lỗi: quay lại đúng bảng phân cảnh trước đó. */
  tepDuyet(d) {
    const chuong = readdirSync(d).filter((f) => /^chuong_\d{4}$/.test(f)).flatMap((c) => readdirSync(path.join(d, c), { withFileTypes: true }).filter(this.canGiu).map((x) => `${c}/${x.name}`));
    return [...chuong, ...this.tepDuyetNgan(d)];
  }
  canGiu(x) { return x.isFile() && !/^phim\.mp4$|\.(tam|cu|hong)$/.test(x.name); } // tệp nhỏ của một chương
  tepDuyetNgan(d) { return readdirSync(d).filter((f) => ['canh.py', 'dan_y.json', 'tu_tao.json', 'am_thanh.json', 'tai_nguyen.json', 'hieu_ung.json', 'phan_canh.json', 'phan_canh_tho.json'].includes(f) || /^cu_\d\d\.png$/.test(f)); }
  giuBanDuyet(v) {
    const d = this.d(v.id), g = this.d(v.id, 'truoc_sua'); rmSync(g, { recursive: true, force: true }); mkdirSync(g);
    for (const f of this.tepDuyetNgan(d)) cpSync(path.join(d, f), path.join(g, f));
    v.truoc_sua = Object.fromEntries(KHOA_SUA.map((k) => [k, v[k]]));
  }
  /** Như trên cho phim dài: hàng trăm chương, mỗi chương cả chục tệp nên chép dần. */
  async giuBanDuyetDan(v, bao) {
    const d = this.d(v.id), g = this.d(v.id, 'truoc_sua'); await xoaDan(g); await mkdir(g); const ds = (await readdir(d)).filter((f) => /^chuong_\d{4}$/.test(f));
    for (const [i, c] of ds.entries()) { bao(i / ds.length); await mkdir(path.join(g, c)); for (const x of await readdir(path.join(d, c), { withFileTypes: true })) if (this.canGiu(x)) await chepTep(path.join(d, c, x.name), path.join(g, c, x.name)); }
    for (const f of this.tepDuyetNgan(d)) await chepTep(path.join(d, f), path.join(g, f));
    v.truoc_sua = Object.fromEntries(KHOA_SUA.map((k) => [k, v[k]]));
  }
  async boBanDuyetDan(v) { v.truoc_sua = undefined; await xoaDan(this.d(v.id, 'truoc_sua')).catch((e) => console.error(`Phim ${v.id}: chưa dọn được bản trước khi sửa, lần sửa sau dọn:`, e.message)); }
  boBanDuyet(v) { v.truoc_sua = undefined; rmSync(this.d(v.id, 'truoc_sua'), { recursive: true, force: true }); }
  /** hong: trả về vì Claude sửa không được, để trang nói rõ lý do thay vì báo như đã sửa xong. */
  traBanDuyet(v, buoc, hong) {
    const d = this.d(v.id), g = this.d(v.id, 'truoc_sua'), co = this.canTra(v); if (!co) return false; // chuyển chứ không chép: ổ đang đầy vẫn trả lại được
    for (const f of co) try { mkdirSync(path.dirname(path.join(d, f)), { recursive: true }); renameSync(path.join(g, f), path.join(d, f)); } catch { if (existsSync(path.join(g, f))) cpSync(path.join(g, f), path.join(d, f)); } // không còn ở đây: lần trước đã chuyển xong
    for (const f of this.tepDuyet(d)) if (!co.includes(f)) rmSync(path.join(d, f), { force: true });
    this.veBanCu(v, buoc, hong); this.boBanDuyet(v); return true;
  }
  veBanCu(v, buoc, hong) { Object.assign(v, Object.fromEntries(KHOA_SUA.map((k) => [k, v.truoc_sua[k]])), { trang_thai: 'duyet', buoc, canh_xong: true, loi: undefined, ma_loi: undefined, loi_ky_thuat: undefined, con_lai: undefined, sua_hong: hong, cu_luc: Date.now() }); }
  /** Những tệp phải trả về, hoặc null khi không có bản trước. Ghi lại danh sách trước khi chuyển: app tắt giữa chừng thì lần sau vẫn biết tệp nào đã trả, không coi là tệp thừa mà xóa. */
  canTra(v) {
    const g = this.d(v.id, 'truoc_sua'), so = path.join(g, 'dang_tra.json'); if (!v.truoc_sua) return null;
    try { const ds = JSON.parse(readFileSync(so, 'utf8')); if (Array.isArray(ds) && ds.length) return ds; } catch { /* chưa trả lần nào */ }
    if (!['canh.py', 'dan_y.json'].some((f) => existsSync(path.join(g, f)))) return null;
    const ds = this.tepDuyet(g); try { writeFileSync(so, JSON.stringify(ds)); } catch { try { rmSync(so, { force: true }); } catch { /* ổ đầy: vẫn trả được, chỉ là không nhớ nếu tắt ngang */ } } return ds;
  }
  /** Như traBanDuyet, làm dần: phim dài có hàng nghìn tệp nhỏ. Phim ngắn thì đi đường cũ. */
  async traBanDuyetDan(v, buoc, hong) {
    if (!v.chuong) return this.traBanDuyet(v, buoc, hong);
    const d = this.d(v.id), g = this.d(v.id, 'truoc_sua'), co = this.canTra(v), nghi = nhipNghi(); if (!co) return false; const giu = new Set(co);
    for (const c of new Set(co.map((f) => path.dirname(f)))) await mkdir(path.join(d, c), { recursive: true });
    for (const f of co) try { await rename(path.join(g, f), path.join(d, f)); } catch { if (existsSync(path.join(g, f))) await chepTep(path.join(g, f), path.join(d, f)); }
    for (const f of this.tepDuyet(d)) { await nghi(); if (!giu.has(f)) rmSync(path.join(d, f), { force: true }); }
    this.veBanCu(v, buoc, hong); await this.boBanDuyetDan(v); return true;
  }

  /** Lời dẫn khi chỉ sửa một cú máy trong bảng phân cảnh. */
  suaCu(v, cu) {
    if (cu === undefined) return '';
    const c = this.docPhanCanh(v.id)?.cu[cu - 1], ten = CHUONG.test(v.id) ? 'chương' : 'phim'; if (!Number.isInteger(cu) || !c) throw new SaiYeuCau('Không tìm thấy cú máy này.');
    return `Chỉ sửa cú máy số ${cu}, từ giây ${c.tu.toFixed(1)} đến giây ${c.den.toFixed(1)}. Giữ nguyên các cú khác, lời thoại và độ dài ${ten}, trừ khi điều dưới đây bắt buộc phải đổi theo. `;
  }

  /** Người dùng đã xem bảng phân cảnh và ưng. Phim dài phải đọc mọi chương nên trả về lời hứa. */
  ve(id) {
    const v = this.lay(id); if (v.trang_thai !== 'duyet') throw new SaiYeuCau('Phim này không chờ duyệt.'); if (!v.chuong) this.khongChep(id); // phim dài: bấm đúp thì chepMotLan cho cả hai chung một kết quả
    const lam = (dau) => { if (v.trang_thai !== 'duyet' || v.xoa_luc) throw new SaiYeuCau('Phim này không chờ duyệt.'); this.doiVaGhi(v, { sua_hong: undefined, da_duyet: dau, trang_thai: 'cho', buoc: 'Đang chờ tới lượt', xep_luc: Date.now() }); this.keTiep(); return v; };
    return v.chuong ? this.chepMotLan(id, 've', async () => lam(await new PhimDai(this, v).dauCanhDan())) : lam(this.dauCanh(v));
  }

  banDep(id, d) {
    const v = this.lay(id), cl = d?.chat_luong ?? 'dep', tl = d?.ti_le ?? v.ti_le ?? 'ngang';
    if (!Object.hasOwn(CHAT_LUONG, cl) || cl === 'nhap') throw new SaiYeuCau('Độ phân giải không hợp lệ.');
    if (typeof tl !== 'string' || !Object.hasOwn(TI_LE, tl)) throw new SaiYeuCau('Khung hình không hợp lệ.');
    return this.noiTiep(id, { chat_luong: cl, ti_le: tl, duyet: false, canh_xong: true, hieu_ung: v.hieu_ung ?? 'tat', ghi_chu: v.ghi_chu, da_thay: v.da_thay, xuat: true, ban: v.ban ?? 1 });
  }

  lamLai(id) {
    const v = this.lay(id);
    if (v.xoa_luc) throw new SaiYeuCau('Phim đang ở Thùng rác. Khôi phục rồi làm tiếp.');
    if (!['loi', 'huy', 'gian_doan'].includes(v.trang_thai)) throw new SaiYeuCau('Phim này không cần làm lại.');
    // Vẽ lại mà cảnh lỗi thì lần này Claude được sửa cảnh: giữ một bản cảnh gốc. Dừng dở thì vẫn chỉ vẽ lại.
    const suaCanh = v.ve_lai && v.trang_thai === 'loi'; if (suaCanh && existsSync(this.d(id, 'canh.py'))) copyFileSync(this.d(id, 'canh.py'), this.d(id, 'canh_goc.py'));
    // Phim đang làm dở mà app bị tắt thì làm nốt trước các phim còn chờ.
    const xep_luc = v.trang_thai === 'gian_doan' ? Math.min(Date.now(), ...[...this.ds.values()].filter((x) => x.trang_thai === 'cho').map((x) => x.xep_luc - 1)) : Date.now();
    this.doiVaGhi(v, { trang_thai: 'cho', buoc: 'Đang chờ tới lượt', xep_luc, cho_tu: Date.now(), loi: undefined, ma_loi: undefined, loi_ky_thuat: undefined, con_lai: undefined, ve_lai: suaCanh ? undefined : v.ve_lai },
      () => { if (!v.hieu_ung) { v.hieu_ung = v.canh_xong ? 'tat' : 'vua'; this.ghiHieuUng(v); } }); // phim cũ đã viết xong cảnh thì không tự thêm hiệu ứng
    this.keTiep(); return v;
  }

  huy(id) {
    const v = this.lay(id);
    if (v.trang_thai === 'cho' && v.chuong && v.truoc_sua) { v.buoc = 'Đang trả lại bảng phân cảnh trước đó'; return this.chepMotLan(id, 'tra', async () => { if (!await this.traBanDuyetDan(v, 'Đã bỏ lần sửa. Đây là bảng phân cảnh trước đó.')) Object.assign(v, { trang_thai: 'huy', buoc: 'Đã hủy' }); await this.luu(v); return v; }); }
    if (v.trang_thai === 'cho') { if (!this.traBanDuyet(v, 'Đã bỏ lần sửa. Đây là bảng phân cảnh trước đó.')) Object.assign(v, { trang_thai: 'huy', buoc: 'Đã hủy' }); this.luu(v); }
    else if (this.dang?.v === v) { v.buoc = 'Đang dừng'; ngat(this.dang); }
    else throw new SaiYeuCau('Phim này không chạy.');
    return v;
  }

  doiTen(id, ten) { const v = this.lay(id), t = docTen(ten); for (const x of caNhom(this, v)) { x.tieu_de = t; this.luu(x); } return v; }

  khongBan(id) { if (this.dang?.v.id === id || this.dangGhep.has(id)) throw new SaiYeuCau('Phim đang được làm, hãy hủy trước khi xóa.'); this.khongChep(id); }

  /** Xóa cả thư mục phim, không qua Thùng rác. Trả về lời hứa; trong lúc xóa phim không hiện, không mở, không vẽ được. */
  xoa(id) {
    this.lay(id); this.khongBan(id); const hua = this.xoaThuMuc(id).finally(() => this.dangXoa.delete(id)); this.dangXoa.set(id, hua); return hua;
  }
  async xoaThuMuc(id) { await xoaDan(this.d(id)); this.ds.delete(id); }

  kichBan(id) {
    const v = this.lay(id), f = this.d(id, 'canh.py');
    if (v.chuong) { const p = new PhimDai(this, v), ds = p.dy.chuong; return (async () => ({ ma: (await Promise.all(ds.map(async (c, i) => `# ════ Chương ${i + 1}: ${c.ten} ════\n${await readFile(this.d(p.id(i), 'canh.py'), 'utf8').catch(() => '# chưa viết\n')}`))).join('\n'), ghi_chu: ds.map((c, i) => `${i + 1}. ${c.ten} (${c.dai} giây): ${c.viec}${c.lan_sua?.length ? ` Đã sửa: ${c.lan_sua.join('; ')}.` : ''}`).join('\n'), prompt: v.prompt, loi_thoai: v.loi_thoai, yeu_cau: v.yeu_cau ?? '' }))(); }
    if (!existsSync(f)) throw Object.assign(new SaiYeuCau('Claude chưa viết xong cảnh này.'), { ma: 404 });
    const ma = readFileSync(f, 'utf8'); return { ma, ghi_chu: v.ghi_chu ?? '', ghi_ngo: keQua(v.ghi_chu, ma), prompt: v.prompt, yeu_cau: v.yeu_cau ?? '' };
  }

  keTiep() {
    if (this.dang || this.tatHan) return;
    const v = [...this.ds.values()].filter((x) => x.trang_thai === 'cho' && !x.xoa_luc && !this.dangChep.has(x.id) && !this.dangXoa.has(x.id)).sort((a, b) => a.xep_luc - b.xep_luc)[0];
    if (!v) return;
    const lan = this.dang = { v, huy: false, t: null };
    giuThuc(() => this.lam(v, lan)).then(
      async (kq) => { await this.boBanDuyetDan(v); traBia(this, v); tinhCho(v, kq === 'duyet'); Object.assign(v, kq === 'duyet' ? { trang_thai: 'duyet', buoc: 'Bảng phân cảnh đã sẵn sàng, chờ bạn xem.', con_lai: undefined } : { ve_lai: undefined, trang_thai: 'xong', buoc: 'Xong', xong_luc: Date.now(), con_lai: undefined }); },
      async (e) => {
        if (e.taiCanh) console.error(`Phim ${v.id}: ${e.message}`);
        if (this.tatHan) Object.assign(v, { buoc: cauGianDoan(v), trang_thai: 'gian_doan' });
        else if (await this.traBanDuyetDan(v, lan.huy ? 'Đã bỏ lần sửa. Đây là bảng phân cảnh trước đó.' : `Chưa sửa được: ${e.taiCanh ? 'cảnh Claude sửa chưa chạy được, dù đã tự sửa thêm một lần. Gửi lại, hoặc nói cách khác.' : e.message.slice(0, 300).replaceAll('bấm Làm lại', 'gửi sửa lại')} Bảng phân cảnh trước đó vẫn còn.`, !lan.huy || undefined)) { /* chờ duyệt như cũ */ }
        else if (lan.huy) Object.assign(v, { trang_thai: 'huy', buoc: 'Đã hủy' });
        else Object.assign(v, { trang_thai: 'loi', buoc: 'Có lỗi', loi: e.message, ma_loi: maCua(e), loi_ky_thuat: (e.kyThuat ?? e.message).slice(0, 4000) });
        v.con_lai = undefined;
      },
    ).then(() => this.luu(v)).catch((e) => console.error('Không ghi được trạng thái:', e.message)).finally(() => { this.dang = null; this.keTiep(); });
  }

  /** Chạy một tiến trình thuộc việc đang làm để nút Hủy dừng được nó. */
  async chayCho(lan, ...ts) {
    if (lan.huy || this.tatHan) throw new Error('Đã hủy');
    lan.t = chay(...ts); const quen = nhoVe(lan.t.pid, ts[1]);
    const kq = await lan.t.xong; lan.t = null; quen();
    if (lan.huy || this.tatHan) throw new Error('Đã hủy');
    return kq;
  }

  async lam(v, lan) {
    v.bat_dau = Date.now(); v.hau_xong = undefined;
    if (v.ghep) return ghepPhim(this, v, lan);
    if (!existsSync(pythonMoiTruong())) throw loiMa('chua_cai', 'Bộ dựng hình chưa được cài. Mở mục Cài đặt, bấm Cài phần còn thiếu rồi quay lại bấm Làm lại.');
    return v.chuong ? new PhimDai(this, v).lam(lan) : this.lamMot(v, lan);
  }

  /** Viết rồi vẽ một cảnh: cả phim ngắn, hoặc một chương của phim dài (v.cha). */
  async lamMot(v, lan) {
    if (v.cha || v.canh_xong || !coBanDau(v)) return this.lamCanh(v, lan);
    const bd = new BanDau(this, v, lan).bat();
    try { return await this.lamCanh(v, lan, bd); } catch (e) {
      await bd.bo(); const giu = lan.giu; if (lan.huy && !giu && !this.tatHan) { v.ban_dau = undefined; donBanDau(this, v); } if (this.tatHan || lan.huy && !giu || e.hetDia) throw e;
      const kq = await bd.nhan(); if (!kq) throw e;
      // Người dùng bấm Giữ bản này, hoặc Claude chỉnh hỏng: phim là bản đầu, nói rõ vì sao.
      Object.assign(lan, { huy: false, t: null, giu: false }); Object.assign(v, { canh_xong: true, loi_canh: undefined, da_thay: undefined, ghi_chu: giu ? 'Đây là bản xem trước bạn đã chọn giữ, Claude chưa chỉnh thêm. Muốn đổi gì thì bấm Sửa phim.' : `Claude chưa chỉnh xong nên phim này là bản xem trước. Bấm Sửa phim để chỉnh tiếp. Lý do: ${e.message.slice(0, 300)}` });
      this.ghiMau(v); this.dungPhimBanDau(v, kq); await this.veNeuCan(v, lan); await this.hauKy(v, lan); v.ban_dau = undefined; donBanDau(this, v);
    }
  }
  /** Người dùng ưng bản đầu: dừng Claude (hay bản chỉnh đang vẽ) và lấy bản đó làm phim. */
  giuBanDau(id) {
    const v = this.lay(id), lan = this.dang?.v === v ? this.dang : null; if (!lan || lan.giu || !tepBanDau(this, v)) throw new SaiYeuCau('Bản xem trước không còn, phim đã sang bước khác.');
    lan.giu = true; v.buoc = 'Đang giữ bản xem trước'; ngat(lan); return v;
  }

  async lamCanh(v, lan, bd) {
    if (!v.canh_xong) {
      await this.vietLuot(v, lan, v.loi_canh?.cau); // lần trước nhờ sửa cảnh lỗi mà Claude không chạy được: vẫn phải nói lại lỗi
      const kq = await bd?.ket(); if (lan.huy || this.tatHan) throw new Error('Đã hủy'); if (kq && !(kq.them.am_quen && !v.da_hoi_am)) this.dungPhimBanDau(v, kq); // Claude không đổi gì thêm thì bản đầu chính là phim
    }
    // Cảnh vừa sửa thì phải duyệt lại; bản xuất lại từ phim cũ không cần.
    const lam = async () => { if (v.duyet && v.da_duyet !== this.dauVanTay(this.d(v.id, 'canh.py'))) { await this.bangPhanCanh(v, lan); return 'duyet'; } const san = await this.veNeuCan(v, lan); await (v.cha ? v.phim.xongChuong(v, lan, san === 'san') : this.hauKy(v, lan)); if (!v.cha) { v.ban_dau = undefined; donBanDau(this, v); } };
    try { return await lam(); } catch (e) {
      if (!e.taiCanh || v.ve_lai || lan.huy || this.tatHan) throw e;
      const canh = this.d(v.id, 'canh.py'), cu = e.thieuAm ? readFileSync(canh) : null, ghiChu = v.ghi_chu, daThay = v.da_thay;
      v.canh_xong = false; v.da_hoi_am = true; v.loi_canh = { cau: e.message, dau: this.dauVanTay(canh) };    // cảnh có lỗi hoặc quên âm: nhờ Claude sửa đúng một lần
      try { await this.vietLuot(v, lan, e.message); return await lam(); } catch (e2) {
        if (!cu || lan.huy || this.tatHan || e2.hetDia) throw e2;
        // Cảnh cũ vẫn chạy được, chỉ thiếu âm: làm phim với cảnh đó rồi nói rõ, không để người dùng mất phim.
        console.error('Claude chưa thêm được âm:', e2.message); writeFileSync(canh, cu); v.canh_xong = true; v.loi_canh = undefined; v.ghi_chu = ghiChu; v.da_thay = daThay;
        return lam();
      }
    }
  }

  /** Phim của bản đầu đã nằm ở phim.mp4: ghi số đo như vừa vẽ xong để các bước sau không vẽ lại. */
  dungPhimBanDau(v, { r, them, giay, giayKhung }) {
    if (!r) return; for (const f of ['phim_sach.mp4', 'phim.srt']) rmSync(this.d(v.id, f), { force: true });
    writeFileSync(this.d(v.id, 'phan_canh_tho.json'), JSON.stringify(them.phan_canh ?? { cu: [], loi: [] })); v.nhac_ve = r.baoCard || undefined; this.ghiAmDung(v, them.nhac_am, them.am_kho); const tong = Math.round(v.dai * FPS);
    Object.assign(v, { may: 'NHANH', card: r.phanMem ? 'bộ xử lý' : r.mayVe, phan_mem: r.phanMem, giay_khung: giayKhung, giay_lam: giay, khung: tong, tong, do_ve: { ban_dau: true, ve_s: +r.giayVe.toFixed(1), ms_moi_khung: r.soDo.msMoiKhung, nap_ms: r.soDo.nap_ms, so_trinh_duyet: r.soDo.so_trinh_duyet, ma_hoa: r.maHoa, trinh_duyet: r.trinhDuyet }, ve_xong: this.dauVe(v) }); this.luu(v);
  }

  /** Các âm lấy từ kho thật sự có trong phim, và lời báo cho những âm đáng lẽ phải có. */
  ghiAmDung(v, nhac, dung) {
    const mon = Object.entries(v.am_thanh?.mon ?? {}); v.am_dung = dung;
    v.nhac_am = nhacAm(nhac, dung ? mon.filter(([m, x]) => (x.chon || x.goi) && !dung.includes(m)).map(([, x]) => x.ten) : []);
  }

  /** Vẽ xong thì ghi dấu ngay: hủy hay tắt app lúc ghép phụ đề không được mất phim, có khi đã vẽ hàng giờ. */
  async veNeuCan(v, lan) {
    const phim = this.d(v.id, 'phim.mp4'), sach = this.d(v.id, 'phim_sach.mp4'), dau = this.dauVe(v);
    if (v.ve_xong === dau) {
      if (existsSync(sach)) await doiTen(sach, phim); // bản chưa chữ là gốc, ghép lại từ đầu
      if (existsSync(phim)) { v.trang_thai = 'render'; return; }
    }
    if (v.cha && await v.phim.laySan(v, dau)) { v.ve_xong = dau; return 'san'; }
    if (v.cha) rmSync(phim, { force: true }); // tệp có thể đang dùng chung với bản trước: bỏ tên này, không ghi đè lên
    v.ve_xong = undefined; await this.render(v, lan); v.ve_xong = this.dauVe(v); this.luu(v);
  }
  /** Mọi thứ quyết định hình đã vẽ. Hai chương cùng dấu thì dùng chung được. */
  dauVe(v) { return [this.dauVanTay(this.d(v.id, 'canh.py')), ...['tu_tao.json', 'am_thanh.json', 'tai_nguyen.json', 'hieu_ung.json'].map((f) => this.dauVanTay(this.d(v.id, f))), (process.env.NTV_DO_PHAN_GIAI ?? coHinh(v).join('x')), v.dai, kieuVe(), ...(v.cha ? [v.ranh] : [])].join(' '); }
  /** Dấu của cảnh đang có, để biết bảng phân cảnh người dùng duyệt còn đúng không. */
  dauCanh(v) { return v.chuong ? new PhimDai(this, v).dauCanh() : this.dauVanTay(this.d(v.id, 'canh.py')); }

  /** Đọc các cờ của Claude Code trên máy một lần cho mỗi lần mở app. */
  async hoiHelp(c, lan) {
    if (this.help) return; const a = new AbortController(); lan.t = { huy: () => a.abort() };
    try { this.help = await docHelp(c, { env: envClaude(), tinHieu: a.signal }); } finally { lan.t = null; }
    if (lan.huy || this.tatHan) throw new Error('Đã hủy');
  }

  /** Phim dài đang viết nhiều chương cùng lúc thì chờ tới suất của chương này. */
  vietLuot(v, lan, loi) { return v.cha && v.phim.song ? v.phim.luotViet(v, lan, () => this.vietCanh(v, lan, loi)) : this.vietCanh(v, lan, loi); }

  async vietCanh(v, lan, loi) {
    canTrong(1, [this.goc, MOI_TRUONG], 'làm phim', 'bấm Làm lại');
    Object.assign(v, { trang_thai: 'claude', buoc: loi ? 'Cảnh có lỗi, đang nhờ Claude sửa' : 'Đang gọi Claude', khung: undefined, tong: undefined, co_cu: undefined });
    this.luu(v); const t0 = Date.now();
    const c = this.timClaude();
    if (!c) throw loiMa('chua_cai', 'Chưa thấy Claude Code trên máy này. Mở mục Cài đặt để xem cách cài.');
    await this.hoiHelp(c, lan);
    const canh = this.d(v.id, 'canh.py'), dauCu = loi ? v.loi_canh?.dau ?? this.dauVanTay(canh) : v.dau_goc;
    const chon = chonModel(v, { loi });
    v.model_dung = chon.model; v.model_vi = chon.vi;
    let thieu, thieuHat = false; const goi = async (phien, model = v.model_dung) => {
      let kq = null, moi = null, ts;
      try { ts = thamSoClaude(v.id, { phien, help: this.help, model }); } catch (e) { this.help = null; throw Object.assign(e, { maLoi: 'chua_cai' }); } // cập nhật Claude xong thì lần sau hỏi lại
      const r = await this.chayCho(lan, c.lenh, [...c.truoc, ...ts], {
        cwd: PHIM3D, env: envClaude(), vao: loiNhac(v, { loi, thieu, thieuHat }), hanGiay: 3600, tamDung: () => dangXemThu(this.d(v.id)), // giờ app vẽ ảnh xem thử không tính vào hạn của Claude
        dong: (d, tu) => {
          const e = tu === 'ra' && docSuKien(d);
          if (!e) return;
          if (e.phien) v.phien = moi = e.phien; // giữ ngay, để hủy rồi làm lại vẫn tiếp tục cùng phiên
          if (e.model) v.model_that = e.model;
          if (e.buoc && !lan.huy) v.buoc = e.buoc;
          if (e.ketQua) kq = e.ketQua;
        },
      });
      return { r, kq, moi };
    };
    let { r, kq, moi } = await quaNgu(() => goi(v.phien), dutNgang, { dung: () => lan.huy || this.tatHan });
    // Phiên cũ có thể đã bị dọn khỏi máy: cảnh vẫn còn trong tệp nên mở phiên mới làm tiếp.
    if (v.phien && !(kq && !kq.loi) && /no conversation found|session id/i.test(`${kq?.chu ?? ''} ${r.duoi.join(' ')}`)) ({ r, kq, moi } = await goi(null));
    // Tự động mà tài khoản không có model đó: dùng model đặt sẵn trên máy, không bắt người dùng làm lại.
    for (const m of [v.model_dung.replace(/-5-6$/, '-5-5'), 'mac_dinh']) {
      if (v.model !== 'tu_dong' || !kq?.loi || !khongCoModel(kq.chu)) break;
      v.model_dung = m; v.model_vi = m === 'mac_dinh' ? 'tài khoản chưa có model phù hợp nên dùng model đặt trên máy' : 'tài khoản chưa có bản 5.6 nên dùng bản 5.5'; ({ r, kq, moi } = await goi(v.dau_goc ? v.phien : null));
    }
    if (moi) v.phien = moi;
    if (r.hetGio) throw new Error('Claude làm quá một giờ chưa xong (không tính lúc app dựng ảnh xem thử) nên app đã dừng. Thử rút gọn yêu cầu rồi bấm Làm lại.');
    if (!kq || kq.loi || r.ma !== 0) { const chu = kq?.chu || r.loi || r.duoi.filter((d) => !d.startsWith('{')).slice(-3).join(' '); throw loiMa(maLoi(chu), giaiThichLoi(chu), chu || 'không rõ lý do'); }
    const nhan = (chu) => { const tl = docThay(chu); v.ghi_chu = tl.chu.slice(0, 3000); v.da_thay = tl.thay.length ? tl.thay.map((t) => (!t.bot && coTrongKho(t.goc).co ? { ...t, bot: true } : t)) : undefined; }; // kho có mà Claude ghi là thay, là bỏ: đó là bớt, không phải app chưa có
    nhan(kq.chu);
    // Kể đích danh mà kho có thì phải có đủ: nhờ Claude thêm đúng một lần. Nhờ không được thì giữ bản vừa viết và nói rõ.
    thieu = !loi && !v.yeu_cau && existsSync(canh) ? (v.da_thay ?? []).filter((t) => { const k = coTrongKho(t.goc); return t.bot && k.co && !(k.so > XE_MOT_CANH); }) : [];
    if (thieu.length) {
      const truoc = readFileSync(canh), ghi = v.ghi_chu, thay = v.da_thay; v.buoc = `Claude đang thêm cho đủ: ${thieu.map((t) => t.goc).join(', ')}`.slice(0, 160); this.luu(v);
      const l = await goi(v.phien); if (l.kq && !l.kq.loi && l.r.ma === 0 && existsSync(canh)) nhan(l.kq.chu); else { if (lan.huy || this.tatHan) throw new Error('Đã hủy'); console.error('Claude chưa thêm được cho đủ người:', l.kq?.chu ?? l.r.loi ?? ''); writeFileSync(canh, truoc); v.ghi_chu = ghi; v.da_thay = thay; }
    }
    // Kể có hát mà cảnh chỉ nói: nhờ Claude đổi sang lệnh hát, đúng một lần.
    thieu = undefined; thieuHat = !loi && v.da_hoi_hat !== (v.yeu_cau || 'ke') && existsSync(canh) && coHat(v.yeu_cau || v.prompt) && !canhCoHat(readFileSync(canh, 'utf8'));
    if (thieuHat) {
      const truoc = readFileSync(canh), ghi = v.ghi_chu, thay = v.da_thay; v.da_hoi_hat = v.yeu_cau || 'ke'; v.buoc = 'Claude đang đổi lời nói thành bài hát'; this.luu(v);
      const l = await goi(v.phien); if (l.kq && !l.kq.loi && l.r.ma === 0 && existsSync(canh)) nhan(l.kq.chu); else { if (lan.huy || this.tatHan) throw new Error('Đã hủy'); console.error('Claude chưa thêm được bài hát:', l.kq?.chu ?? l.r.loi ?? ''); writeFileSync(canh, truoc); v.ghi_chu = ghi; v.da_thay = thay; }
    }
    if (!existsSync(canh)) throw new Error(`Claude chưa viết được cảnh. Claude trả lời: ${v.ghi_chu.slice(0, 500)}`);
    if (dauCu && (loi || !v.canh_nguyen) && this.dauVanTay(canh) === dauCu) throw new Error(`Claude chưa sửa gì trong cảnh. Claude trả lời: ${v.ghi_chu.slice(0, 500)}`);
    this.ghiMau(v); chac(canh); v.canh_xong = true; v.loi_canh = undefined; v.giay_viet = (loi ? v.giay_viet ?? 0 : 0) + Math.round((Date.now() - t0) / 1000);
    this.luu(v);
  }

  async dauVanTayDan(f) { try { return createHash('sha256').update(await readFile(f)).digest('hex'); } catch { return null; } }
  dauVanTay(f) { try { return createHash('sha256').update(readFileSync(f)).digest('hex'); } catch { return null; } }

  /** Đổi dòng trạng thái theo tin của bộ dựng hình. */
  baoDung(v, lan) {
    return (e) => {
      nhatKyAm(e.dong); if (lan.huy) return;
      if (e.so_doan) v.buoc = `Đang dựng đoạn ${e.doan} trên ${e.so_doan}`; else if (e.buoc === 'xuat') v.buoc = 'Đang chuyển cảnh sang máy vẽ nhanh'; else if (e.xuat > 0) v.buoc = `Đang chuyển cảnh sang máy vẽ nhanh, ${Math.round(e.xuat * 100)}%`;
    };
  }

  /** Máy ít bộ nhớ: chờ xưởng hay mô hình 3D làm xong mới vẽ, và giữ chỗ tới khi vẽ xong. Hủy được cả lúc đang chờ. */
  giuMay(v, lan, f) { return v.cha && v.phim.song ? v.phim.luotVe(v, lan, () => this.giuMayThat(v, lan, f)) : this.giuMayThat(v, lan, f); }
  async giuMayThat(v, lan, f) {
    const a = new AbortController(), t = lan.t = { huy: () => a.abort() };
    try { return await KHOA.giu(`vẽ phim “${v.tieu_de || 'Phim'}”`, () => { if (lan.t === t) lan.t = null; if (lan.huy || this.tatHan) throw new Error('Đã hủy'); return f(); }, { loai: 'phim', tinHieu: a.signal, khiCho: (ten) => Object.assign(v, { trang_thai: 'render', khung: 0, con_lai: undefined, buoc: cauCho(ten) }) }); } catch (e) { throw a.signal.aborted ? new Error('Đã hủy') : e; } finally { if (lan.t === t) lan.t = null; }
  }
  render(v, lan) { return this.giuMay(v, lan, () => this.renderThat(v, lan)); }
  /** Máy vẽ nhanh trước; không chạy được thì nói rõ lý do rồi dựng bằng Blender. Lỗi nằm trong cảnh thì để Claude sửa. */
  async renderThat(v, lan) {
    const q = this.coHinh(v);
    for (const f of ['phim_sach.mp4', 'phim.srt', 'phan_canh_tho.json']) rmSync(this.d(v.id, f), { force: true }); // của lượt vẽ trước
    v.nhac_ve = undefined; v.nhac_am = undefined; v.am_dung = undefined; v.card = undefined; v.giay_dung = undefined;
    if (coNhanh()) {
      try { return await this.renderNhanh(v, lan, q); } catch (e) {
        if (e.taiCanh || lan.huy || this.tatHan) throw e;
        if (e.hetDia || laHetDia(e.message)) throw e.hetDia ? e : new Error('Ổ đĩa đã đầy nên không làm tiếp được. Dọn bớt chỗ trống rồi bấm Làm lại.');
        console.error('Máy vẽ nhanh lỗi:', e.message);
        v.nhac_ve = `Máy vẽ nhanh không chạy được nên app chuyển sang Blender, sẽ lâu hơn nhiều. Lý do: ${e.message.slice(0, 400)}`;
      }
    } else if (kieuVe() === 'nhanh') v.nhac_ve = `${thieuNhanh()} nên app dùng Blender, sẽ lâu hơn nhiều.`;
    if (!mayVe()) { Object.assign(v, { trang_thai: 'render', buoc: 'Đang thử Blender bằng card đồ họa', khung: 0, tong: v.dai * FPS }); await thuMayVe((...ts) => this.chayCho(lan, ...ts)); }
    if (v.nhap_net && !v.cha) { v.nhap_net = undefined; return this.renderKy(v, lan, this.coHinh(v)); } // Blender chậm hơn nhiều: về cỡ nháp thường
    return this.renderKy(v, lan, q);
  }

  async renderNhanh(v, lan, [rong, cao]) {
    const canh = this.d(v.id, 'canh.py'), tong = Math.round(v.dai * FPS), tam = this.d(v.id, 'phim.mp4'), t0 = Date.now();
    Object.assign(v, { trang_thai: 'render', buoc: 'Đang dựng nhân vật và bối cảnh', tong, khung: 0, may: 'NHANH', con_lai: undefined });
    this.luu(v);
    canTrong(choPhim(rong, cao, v.dai), [this.goc], `vẽ phim ${rong}x${cao}`, 'bấm Làm lại'); // biết thiếu chỗ thì nói ngay, đừng để vẽ nửa giờ rồi mới hỏng
    let tDung = 0; const c = await chuanBiCanh({ canh, dai: v.dai, rong, cao, chayPy: (...ts) => this.chayCho(lan, ...ts), bao: this.baoDung(v, lan) })
      .catch((e) => { if (!e.taiCanh) e.message = `Không chuyển được cảnh: ${e.message}`; throw e; });
    if (lan.huy || this.tatHan) throw new Error('Đã hủy');
    if (c.amQuen && !v.da_hoi_am) throw Object.assign(new Error(c.amQuen), { taiCanh: true, thieuAm: true });
    this.ghiAmDung(v, c.nhacAm, c.amKho);
    if (c.phanCanh) { writeFileSync(this.d(v.id, 'phan_canh_tho.json'), JSON.stringify(c.phanCanh)); this.ghiPhanCanh(v); }
    tDung = Date.now() - t0; const thoi = giuCanh(c.thuMuc);
    try { if (v.cha) await v.phim.vietTruoc(v, lan, c, [rong, cao]); } catch (e) { thoi(); throw e; }
    if (lan.huy || this.tatHan) { thoi(); throw new Error('Đã hủy'); } v.buoc = 'Đang mở máy vẽ nhanh';
    const dung = new AbortController(), moc = [], may = lan.t = { huy: () => dung.abort() };
    try {
      const r = await veNhanh({
        thuMucCanh: c.thuMuc, tepRa: tam, rong, cao, tong, tieng: c.tieng, ffmpeg: timFfmpeg(), tinHieu: dung.signal,
        baoMay: (m) => { v.card = m.phanMem ? 'bộ xử lý' : m.mayVe; },
        baoAnh: (than) => { if (lan.t === may) this.anhNay = { id: v.cha ?? v.id, than }; },
        baoKhung: (n) => {
          if (lan.huy) return;
          if (n === 1) { v.giay_dung = Math.round((Date.now() - t0) / 1000); moc.length = 0; } // vẽ lại từ đầu thì đo lại từ đầu
          v.khung = n; moc.push([Date.now(), n]);
          const g = nhipVe(moc);
          if (g) { v.giay_khung = +g.toFixed(3); v.con_lai = Math.round(g * (tong - n)); }
          v.buoc = n < tong ? 'Đang vẽ từng khung hình' : 'Đang ghép video';
        },
      });
      if (r.soDo.matHieuUng) v.nhac_ve = `Card đồ họa không vẽ được phần hiệu ứng nên phim này không có khói lửa, chữ nổi. Cập nhật trình điều khiển card rồi bấm Làm lại. Lý do: ${r.soDo.matHieuUng}`;
      if (r.baoCard) v.nhac_ve = [v.nhac_ve, r.baoCard].filter(Boolean).join(' '); // phải bớt chi tiết hay đổi sang bộ xử lý thì nói rõ
      Object.assign(v, { giay_lam: Math.round((Date.now() - t0) / 1000), phan_mem: r.phanMem,
        // số đo từng chặng, để biết chậm ở đâu khi người dùng gửi viec.json
        do_ve: { dung_canh_s: +(tDung / 1000).toFixed(1), canh_co_san: c.coSan, ve_s: +r.giayVe.toFixed(1), ms_moi_khung: r.soDo.msMoiKhung, cho_card_ms: r.soDo.choCard, doc_ms: r.soDo.docMs, js_ms: r.soDo.cpuMoiKhung, tam_giac: r.soDo.tamGiacTB, tam_giac_bong: r.soDo.tamGiacBongTB, lenh_ve: r.soDo.lenhVe, nap_ms: r.soDo.nap_ms, che_do_nhe: r.soDo.nhe, muc_ve: r.muc || undefined, msaa: r.soDo.msaa, bo_nho_mb: r.soDo.boNhoMB, ma_hoa: r.maHoa, trinh_duyet: r.trinhDuyet } });
    } finally { thoi(); lan.t = null; this.anhNay = null; }
    v.con_lai = undefined; v.buoc = 'Đang ghép video';
    rmSync(this.d(v.id, 'phim'), { recursive: true, force: true }); rmSync(this.d(v.id, 'khung.txt'), { force: true });
  }

  /* ── Bảng phân cảnh, hậu kỳ, ảnh bìa ── */

  docPhanCanh(id) { try { const x = JSON.parse(readFileSync(this.d(id, 'phan_canh.json'), 'utf8')); return Array.isArray(x.cu) && Array.isArray(x.loi) ? x : null; } catch { return null; } }

  /** Số liệu thô từ bộ dựng hình -> phan_canh.json: câu nói bằng tệp giọng thì lấy chữ từ ô lời thoại. */
  ghiPhanCanh(v) {
    let x; try { x = JSON.parse(readFileSync(this.d(v.id, 'phan_canh_tho.json'), 'utf8')); } catch { return null; }
    const r = this.doiPhanCanh(v, x); writeFileSync(this.d(v.id, 'phan_canh.json'), JSON.stringify(r)); if (r.cu.length) Object.assign(v, { co_cu: true, cu_luc: Date.now() }); return r;
  }
  doiPhanCanh(v, x) {
    const ten = (m) => { try { return m.split(' trên ').map((k) => tenCua(k, v)).join(' trên '); } catch { return m; } };
    const loi = (x.loi ?? []).map(({ tep, ...l }) => ({ ...l, ai: ten(l.ai), chu: l.chu ?? v.loi_thoai.find((t) => t.tep && t.tep === path.basename(String(tep)))?.loi ?? '' }));
    const cu = (x.cu ?? []).map((c) => ({ ...c, ai: c.ai.map(ten), ...(c.boi_canh ? { ten_noi: v.rieng?.[c.boi_canh]?.ten ?? BOI_CANH[c.boi_canh] } : {}), loi: loi.filter((l) => l.chu && l.tu < c.den - .05 && l.den > c.tu + .05 && (l.tu >= c.tu - .05 || c.tu === 0 || l.den - c.tu > .6)).map((l) => ({ ai: l.ai, chu: l.chu, noi: l.tu < c.tu - .05 })) }));
    return { cu, loi, bia: x.bia };
  }

  /** Phim chứa mã này: chính nó, hoặc phim dài có chương đó. */
  layCha(id) { const m = CHUONG.exec(id); return this.lay(m ? m[1] : id); }
  tepCu(id, so) { this.layCha(id); return this.d(id, `cu_${so}.${CHUONG.test(id) ? 'jpg' : 'png'}`); }
  /** Các chương của phim dài, để trang vẽ dải chương và mở bảng phân cảnh từng chương. */
  danY(id) { const v = this.lay(id); if (!v.chuong) throw Object.assign(new SaiYeuCau('Phim này không chia chương.'), { ma: 404 }); return new PhimDai(this, v).danhSach(); }

  phanCanh(id) {
    const v = this.layCha(id), x = this.docPhanCanh(id); if (!x || !x.cu.length) throw Object.assign(new SaiYeuCau('Phim này chưa có bảng phân cảnh.'), { ma: 404 });
    return { cu: x.cu.map((c) => ({ ...c, ten: tenCu(c) })), luc: v.cu_luc ?? 0, ti_le: v.ti_le ?? 'ngang', cho_duyet: v.trang_thai === 'duyet' };
  }

  /** Vẽ mỗi cú máy một ảnh trước khi vẽ cả phim. */
  bangPhanCanh(v, lan) { return this.giuMay(v, lan, () => this.bangThat(v, lan)); }
  async bangThat(v, lan) {
    Object.assign(v, { trang_thai: 'render', buoc: 'Đang dựng bảng phân cảnh', khung: undefined, tong: undefined, con_lai: undefined, nhac_ve: undefined }); this.luu(v);
    const canh = this.d(v.id, 'canh.py'), [rong, cao] = coHinh({ ...v, chat_luong: 'nhap', nhap_net: undefined });
    this.xoaAnhCu(v.id); rmSync(this.d(v.id, 'phan_canh_tho.json'), { force: true });
    let xong = false;
    if (coNhanh()) try {
      const c = await chuanBiCanh({ canh, dai: v.dai, rong, cao, chayPy: (...ts) => this.chayCho(lan, ...ts), bao: this.baoDung(v, lan) }), dung = new AbortController();
      if (c.amQuen && !v.da_hoi_am) throw Object.assign(new Error(c.amQuen), { taiCanh: true, thieuAm: true });
      if (!c.phanCanh?.cu.length) throw new Error('không đọc được danh sách cú máy');
      writeFileSync(this.d(v.id, 'phan_canh_tho.json'), JSON.stringify(c.phanCanh)); if (lan.huy || this.tatHan) throw new Error('Đã hủy');
      const ds = c.phanCanh.cu.map((x) => Math.round(x.anh * FPS)); lan.t = { huy: () => dung.abort() };
      try { await veNhanh({ thuMucCanh: c.thuMuc, tepRa: this.d(v.id, 'cu_%02d.png'), rong, cao, anhTai: ds, ffmpeg: timFfmpeg(), tinHieu: dung.signal, baoKhung: (n) => { v.buoc = `Đang vẽ bảng phân cảnh, ${n}/${ds.length} ảnh`; } }); } finally { lan.t = null; }
      xong = true;
    } catch (e) { if (e.taiCanh || lan.huy || this.tatHan) throw e; console.error('Bảng phân cảnh bằng máy vẽ nhanh lỗi:', e.message); }
    if (!xong) {
      let loi = null; const r = await this.chayCho(lan, pythonMoiTruong(), [path.join(APP, 'chay_canh.py'), 'bang', canh, String(rong), String(cao), String(v.dai)], { cwd: this.d(v.id), env: { ...envDung(), NTV_DOI_AM: v.da_hoi_am ? '0' : '1' }, hanGiay: 3600, dong: (d) => {
        nhatKyAm(d); if (d.startsWith('@@NTV ')) try { const e = JSON.parse(d.slice(6)); if (e.loi) loi = e; if (e.so_doan && !lan.huy) v.buoc = `Đang vẽ bảng phân cảnh, đoạn ${e.doan} trên ${e.so_doan}`; } catch { /* dòng lạ */ }
      } });
      if (r.ma !== 0) throw loi?.tai_canh === true ? Object.assign(new Error(loi.loi), { taiCanh: true, thieuAm: loi.thieu_am === true }) : loiVe(loi?.loi ?? r.loi ?? r.duoi.slice(-3).join(' '));
    }
    if (lan.huy || this.tatHan) throw new Error('Đã hủy');
    if (!this.ghiPhanCanh(v)?.cu.length) throw new Error('Không lập được bảng phân cảnh. Bấm Làm lại.');
    v.cu_luc = Date.now();
  }

  xoaAnhCu(id) { for (const f of readdirSync(this.d(id))) if (/^cu_\d\d\.png$/.test(f)) rmSync(this.d(id, f), { force: true }); }

  /** Sau khi vẽ xong: ảnh từng cú, ảnh bìa, rồi phụ đề và logo. Hỏng khâu nào thì phim vẫn xem được, chỉ nhắc một câu. */
  async hauKy(v, lan) {
    v.nhac_hau = undefined; v.con_lai = undefined; v.mo_dau_s = undefined; v.buoc = 'Đang ghép phụ đề và ảnh bìa';
    const x = this.ghiPhanCanh(v), phim = this.d(v.id, 'phim.mp4'), chayFf = (...ts) => this.chayCho(lan, ...ts), t0 = Date.now();
    try {
      if (x) {
        this.xoaAnhCu(v.id);
        for (const [i, c] of x.cu.slice(0, 99).entries()) if ((await chayFf(timFfmpeg(), lenhMotKhung(phim, c.anh, this.d(v.id, `cu_${String(i + 1).padStart(2, '0')}.png`), 640), { hanGiay: 60 })).ma !== 0) break;
        v.cu_luc = Date.now();
      }
      const co = existsSync(this.d(v.id, 'bia.png')), b = x || !co ? await chayFf(timFfmpeg(), lenhMotKhung(phim, x?.bia ?? v.dai / 2, this.d(v.id, 'bia.png')), { hanGiay: 60 }) : null; // ảnh bìa hỏng thì thư viện dùng ảnh xem thử
      if (b?.ma === 0) v.bia_luc = Date.now();
      await this.ghepLop(v, chayFf);
    } catch (e) {
      if (this.tatHan) throw e;
      if (!lan.huy) console.error('Hậu kỳ lỗi:', e.message);
      rmSync(this.d(v.id, 'phim_ghep.mp4'), { force: true }); if (existsSync(this.d(v.id, 'phim_sach.mp4')) && !existsSync(phim)) await doiTen(this.d(v.id, 'phim_sach.mp4'), phim);
      if (!existsSync(phim)) throw e;
      v.phim_luc = Date.now();
      if (v.logo || (v.phu_de && this.cauPhuDe(v, x).length)) v.nhac_hau = `${lan.huy ? 'Bạn đã dừng lúc phim vẽ xong' : 'Phim đã vẽ xong'} nên phim xem được, nhưng chưa có phụ đề, logo${e.hetDia ? ' vì ổ đĩa đã đầy. Dọn bớt chỗ trống rồi bấm' : '. Bấm'} “Phụ đề và logo” để ghép.`; await this.ghiSrt(v);
    }
    v.giay_hau = +((Date.now() - t0) / 1000).toFixed(1); v.hau_xong = true; if (!v.cha) v.chang = this.tachGio(v); this.luu(v);
  }

  /** Mỗi chặng hết bao nhiêu giây: viet (Claude nghĩ và viết), xem (chờ app dựng ảnh xem thử), dung, ve, ghep; dau: bản xem trước có sau bao lâu. */
  tachGio(v) {
    let xem = 0; try { xem = Math.min(v.giay_viet ?? 0, JSON.parse(readFileSync(this.d(v.id, '.xem_thu.lan'), 'utf8')).giay ?? 0); } catch { /* Claude không xem thử lần nào */ }
    const t = (x) => Math.max(0, Math.round(x ?? 0)), dung = v.do_ve?.dung_canh_s ?? 0; return { viet: t((v.giay_viet ?? 0) - xem), xem: t(xem), dung: t(dung), ve: t((v.giay_lam ?? 0) - dung), ghep: t(v.giay_hau), ...(v.ban_dau_s ? { dau: v.ban_dau_s } : {}) };
  }

  cauPhuDe(v, x = this.docPhanCanh(v.id)) { const [rong, cao] = this.coHinh(v); return x ? xepPhuDe(x.loi, { dai: v.dai, rong, cao, cat: x.cu.map((c) => c.tu) }) : []; }
  ghiSrt(v, cong = 0, cau = this.cauPhuDe(v)) { if (cau.length) writeFileSync(this.d(v.id, 'phim.srt'), vietSrt(cau, cong)); else rmSync(this.d(v.id, 'phim.srt'), { force: true }); }

  /** phim_sach.mp4 (chưa chữ, chưa logo) + lựa chọn trong v -> phim.mp4, phim.srt. */
  async ghepLop(v, chayFf) {
    if (v.chuong) return new PhimDai(this, v).ghepLop(chayFf);
    const phim = this.d(v.id, 'phim.mp4'), sach = this.d(v.id, 'phim_sach.mp4'), tam = this.d(v.id, 'phim_ghep.mp4'), [rong, cao] = this.coHinh(v), x = this.docPhanCanh(v.id);
    const cau = this.cauPhuDe(v, x), logo = v.logo && existsSync(this.d(v.id, 'logo.png')) ? v.logo : null, lech = lechMoDau(logo);
    const ghiXong = (cong) => { this.ghiSrt(v, cong, cau); v.mo_dau_s = cong || undefined; v.phim_luc = Date.now(); };
    v.nhac_hau = undefined;
    if (!logo && !(v.phu_de && cau.length)) { if (existsSync(sach)) await doiTen(sach, phim); return ghiXong(0); }
    const goc = existsSync(sach) ? sach : phim, tong = v.dai * FPS + lech * FPS, trongHang = v.trang_thai !== 'xong';
    const coTien = (l, ts, o) => chayFf(l, ['-progress', 'pipe:1', ...ts], { ...o, dong: (d) => { const m = /^frame=\s*(\d+)/.exec(d); if (!m) return; const p = Math.min(99, Math.floor(+m[1] / tong * 100)); if (trongHang) v.buoc = `Đang ghép phụ đề và logo, ${p}%`; else this.tienGhep.set(v.id, p); } });
    try {
      const r = await hoanThien({ goc, ra: tam, tam: this.d(v.id), rong, cao, dai: v.dai, phuDe: v.phu_de ? cau : [], logo, anhLogo: this.d(v.id, 'logo.png'), ffmpeg: timFfmpeg(), chayFf: coTien }); v.nhac_hau = r.nhac ?? undefined; v.thieu_logo = r.boLogo || undefined;
      if (goc === phim) await doiTen(phim, sach);
      await doiTen(tam, phim); ghiXong(r.boLogo ? 0 : lech);
    } catch (e) { rmSync(tam, { force: true }); if (!existsSync(phim) && existsSync(sach)) renameSync(sach, phim); if (goc === phim) ghiXong(0); throw e; } finally { this.tienGhep.delete(v.id); }
  }

  /** Việc ngắn trên phim đã xong, chạy ngoài hàng đợi; mỗi phim một việc một lúc. */
  async viecNgan(v, f) {
    if (v.trang_thai !== 'xong') throw new SaiYeuCau('Phim chưa xong.');
    if (this.dangGhep.has(v.id)) throw new SaiYeuCau('Phim này đang được ghép, chờ một chút.');
    const chayNgan = async (...ts) => { if (this.tatHan) throw new Error('App đang tắt'); const t = chay(...ts); this.ngan.add(t); try { const r = await t.xong; if (this.tatHan) throw new Error('App đang tắt'); return r; } finally { this.ngan.delete(t); } };
    this.dangGhep.add(v.id); try { return await f(chayNgan); } finally { this.dangGhep.delete(v.id); }
  }

  /** Bật tắt phụ đề, logo trên phim đã xong mà không vẽ lại. */
  hoanThienLai(id, d) {
    const v = this.lay(id), cu = { phu_de: v.phu_de, logo: v.logo, mo_dau_s: v.mo_dau_s, nhac_hau: v.nhac_hau }, dat = docCachDat(d?.logo), l = layLogo();
    return this.viecNgan(v, async (chayFf) => {
      if (d.phu_de === true && !this.docPhanCanh(id)?.loi.some((x) => x.chu)) throw new SaiYeuCau('Phim này không có lời thoại dạng chữ nên không có phụ đề.');
      if (dat && !l && !existsSync(this.d(id, 'logo.png'))) throw new SaiYeuCau('Chưa có logo. Hãy chọn ảnh logo trước.');
      if (dat && l) copyFileSync(tepLogo(), this.d(id, 'logo.png'));
      Object.assign(v, { phu_de: d.phu_de === true, logo: dat ? { ...dat, sang: l?.sang ?? v.logo?.sang ?? false } : undefined });
      try { await this.ghepLop(v, chayFf); } catch (e) { console.error('Ghép lại lỗi:', e.message); Object.assign(v, cu); throw new SaiYeuCau(e.hetDia ? 'Ổ đĩa đã đầy nên chưa ghép được. Phim cũ vẫn còn nguyên, dọn bớt chỗ trống rồi thử lại.' : 'Chưa ghép được. Phim cũ vẫn còn nguyên, hãy thử lại.'); } finally { this.luu(v); }
    });
  }

  /** Lấy khung ở giây đang xem làm ảnh bìa. Ưu tiên bản chưa có chữ và logo. */
  datBia(id, giay) {
    const v = this.lay(id), t = Number(giay); if (typeof giay !== 'number' || !Number.isFinite(t) || t < 0 || t > v.dai + 10) throw new SaiYeuCau('Giây chọn ảnh bìa không hợp lệ.');
    return this.viecNgan(v, async (chayFf) => {
      // Phim chạy hết thì trình xem đứng ở đúng lúc hết phim, nơi không còn khung nào: lùi về khung cuối.
      if (v.chuong && t >= (v.mo_dau_s ?? 0) && t - (v.mo_dau_s ?? 0) < v.dai) {
        const tam = this.d(id, 'bia_tam.png'), r = await chayFf(timFfmpeg(), new PhimDai(this, v).lenhAnh(t - (v.mo_dau_s ?? 0), tam), { hanGiay: 60 });
        if (r.ma === 0 && anhDu(tam)) { await doiTen(tam, this.d(id, 'bia.png')); v.bia_luc = Date.now(); this.luu(v); return; }
      }
      const trong = t - (v.mo_dau_s ?? 0), sach = this.d(id, 'phim_sach.mp4'), ket = existsSync(sach) && !v.thieu_logo ? lechKet(v.logo) : 0, het = v.dai + (v.mo_dau_s ?? 0) + ket - 1.5 / FPS, dungSach = existsSync(sach) && trong >= 0 && (trong < v.dai || !ket), tam = this.d(id, 'bia_tam.png');
      const r = await chayFf(timFfmpeg(), dungSach ? lenhMotKhung(sach, Math.min(trong, v.dai - 1.5 / FPS), tam) : lenhMotKhung(this.d(id, 'phim.mp4'), Math.min(t, het), tam), { hanGiay: 60 });
      if (r.ma !== 0 || !anhDu(tam)) { rmSync(tam, { force: true }); throw new SaiYeuCau('Không lấy được khung này. Kéo tới chỗ khác rồi thử lại.'); }
      await doiTen(tam, this.d(id, 'bia.png')); v.bia_luc = Date.now(); this.luu(v);
    });
  }

  async renderKy(v, lan, q) {
    const canh = this.d(v.id, 'canh.py'), kho = this.d(v.id, 'phim'), tong = v.dai * FPS;
    Object.assign(v, { trang_thai: 'render', buoc: 'Đang dựng nhân vật và bối cảnh', tong, khung: 0, may: mayVe() ?? 'CYCLES' });
    this.luu(v);
    // Chỉ dùng lại khung cũ khi mọi thứ quyết định hình và tiếng không đổi: cảnh, tệp kèm, giọng đọc (miệng khớp theo giọng), mã dựng hình, cỡ hình, máy vẽ.
    const dau = [khoaCanh(canh, v.dai, q[1], q[0]), q.join('x'), v.may].join(' '), tepDau = this.d(v.id, 'khung.txt');
    if (!existsSync(tepDau) || readFileSync(tepDau, 'utf8') !== dau) { await xoaDan(kho); writeFileSync(tepDau, dau); }
    mkdirSync(kho, { recursive: true });
    const khung = () => readdirSync(kho).filter((f) => /^f_\d{4}\.png$/.test(f));
    for (const f of khung()) if (!anhDu(path.join(kho, f))) rmSync(path.join(kho, f), { force: true });
    v.khung = khung().length;
    const moc = [];
    let loi = null, taiCanh = false, thieuAm = false, dangGhep = false;
    const dem = setInterval(() => {
      try {
        const ds = khung(), n = ds.length;
        if (n > v.khung) { const tep = path.join(kho, ds.sort()[Math.max(0, n - 2)]); if (anhDu(tep)) this.anhNay = { id: v.cha ?? v.id, tep }; // khung cuối có thể đang ghi dở
          v.khung = n; moc.push([Date.now(), n]); const g = giayKhung(moc); if (g) { v.giay_khung = +g.toFixed(2); v.con_lai = Math.round(g * (tong - n)); } }
        if (n >= tong && !dangGhep) { dangGhep = true; v.buoc = 'Đang ghép video'; v.con_lai = undefined; }
      } catch { /* thư mục đang đổi */ }
    }, 400);
    try {
      const r = await this.chayCho(lan, pythonMoiTruong(), [path.join(APP, 'chay_canh.py'), 'xuat', canh, ...q.map(String), String(v.dai)], {
        cwd: this.d(v.id), env: { ...envDung(), NTV_DOI_AM: v.da_hoi_am ? '0' : '1' },
        dong: (d) => {
          nhatKyAm(d);
          if (d.startsWith('Đang dán chữ') && !lan.huy) v.buoc = d.slice(0, 80);
          if (!d.startsWith('@@NTV ')) return;
          let e; try { e = JSON.parse(d.slice(6)); } catch { return; }
          if (e.loi) { loi = e.loi; taiCanh = e.tai_canh === true; thieuAm = e.thieu_am === true; }
          if (e.buoc === 'xong') { this.ghiAmDung(v, e.nhac_am, e.am_kho); if (e.mat_hieu_ung) v.nhac_ve = [v.nhac_ve, 'Phim vẽ bằng Blender không có khói lửa, biểu tượng nổi.'].filter(Boolean).join(' '); }
          if (e.so_doan && !lan.huy) v.buoc = `Đang vẽ từng khung hình, đoạn ${e.doan} trên ${e.so_doan}`;
          else if (['render', 'phan_canh'].includes(e.buoc) && !lan.huy) { if (e.buoc === 'render') v.buoc = 'Đang vẽ từng khung hình'; try { this.ghiPhanCanh(v); } catch (x) { console.error('Chưa ghi được bảng phân cảnh:', x.message); } }
        },
      });
      if (r.ma !== 0) throw loi && taiCanh ? Object.assign(new Error(loi), { taiCanh, thieuAm }) : loiVe(loi ?? r.loi ?? r.duoi.slice(-3).join(' '));
    } finally { clearInterval(dem); this.anhNay = null; }
    const ds = khung().sort();
    v.khung = ds.length;
    if (ds.length < tong || !existsSync(this.d(v.id, 'phim.mp4'))) throw new Error(`Mới dựng được ${ds.length}/${tong} khung. Bấm Làm lại để dựng nốt.`);
    chac(this.d(v.id, 'phim.mp4')); // rồi mới được xóa khung
    copyFileSync(path.join(kho, ds[ds.length >> 1]), this.d(v.id, 'bia.png'));
    await xoaDan(kho); rmSync(tepDau, { force: true }); // mấy trăm tệp ảnh
  }

  async tat() { this.tatHan = true; this.dang?.t?.huy(); if (this.dang?.phu) ngat(this.dang.phu.lan); for (const x of this.dang?.con ?? []) ngat(x); for (const t of this.ngan) t.huy(); for (let i = 0; i < 40 && (this.dang || this.dangGhep.size || this.dangChep.size || this.dangXoa.size); i++) await new Promise((r) => setTimeout(r, 100)); }
}
