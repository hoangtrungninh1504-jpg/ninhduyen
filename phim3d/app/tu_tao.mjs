// Xưởng tự tạo: công thức nhân vật và bối cảnh của người dùng, xem thử và nhờ Claude điền giúp. Công thức chỉ là dữ liệu, không có mã.
import { giuThuc } from './giu_thuc.mjs';
import { createHash, randomBytes } from 'node:crypto';
import { copyFileSync, existsSync, mkdirSync, readFileSync, readdirSync, rmSync, statSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { chay, doiTen } from './tien_trinh.mjs';
import { docHelp, docSuKien, giaiThichLoi, khongCoModel, thamSoGoiY, thamSoXemAnh, timClaude } from './claude.mjs';
import { APP, MOI_TRUONG, PHIM3D, coNhanh, envClaude, envDung, pythonMoiTruong, timFfmpeg } from './moi_truong.mjs';
import { KHOA } from './khoa_nang.mjs';
import { chuanBiCanh, docBao, tepMaDung } from './canh_nhanh.mjs';
import { veNhanh } from './ve_nhanh.mjs';
import { BOI_CANH, RIENG, SaiYeuCau, THU, XE, docModel } from './kho.mjs';
import { BANG_DV, laLoaiDV } from './mau_san.mjs';
import { docBen, ghiBen, thayHong } from './ben_vung.mjs';
import { MA_PC, PHONG_CACH, docAnhMau, docKhoi, docNan, docNanXe, docPhongCach, docTep, MA_LUOI, nhacDatKhop, nhacNanMau } from './nan_mau.mjs';

export const TU_TAO = process.env.NTV_TU_TAO || path.join(PHIM3D, 'tu_tao');
const NHOM = { nhan_vat: ['nv_', 'tuy_chon_nv.json'], boi_canh: ['bc_', 'tuy_chon_bc.json'] };
export const BANG = Object.fromEntries(Object.entries(NHOM).map(([k, [, f]]) => [k, JSON.parse(readFileSync(path.join(PHIM3D, 'nguon', f), 'utf8'))]));
Object.assign(BANG.nhan_vat.loai, BANG_DV.loai); // người, thú đi bằng chân, robot, đồ vật sống nằm chung ngăn nhân vật
export const MA_RIENG = /^(nv|bc)_[a-z0-9]{6}$/;
const MA_MON = /^(nv|bc|dv|ha|dt|am)_[a-z0-9]{6}$/;
const NHIEU_MON = 200;
const TEN_CO_SAN = { nhan_vat: [...Object.values(THU), ...Object.values(XE)].map((x) => x.ten), boi_canh: ['Rừng', 'Đường rừng', 'Thành phố', ...Object.values(BOI_CANH)] };
const thuong = (s) => s.toLowerCase();
let dau = null;
/** Dấu vân tay của bộ dựng và máy vẽ: đổi bản app thì ảnh xem thử cũ không còn được tin. */
const dauMa = () => (dau ??= [...tepMaDung(), path.join(APP, 've_nhanh.mjs'), ...readdirSync(path.join(APP, 'web3d')).sort().map((f) => path.join(APP, 'web3d', f)).filter((f) => statSync(f).isFile())]
  .reduce((h, f) => h.update(`${path.basename(f)}\0`).update(readFileSync(f)), createHash('sha256')).digest('hex'));
const CHUA_CAI = () => new SaiYeuCau('Bộ dựng hình chưa được cài. Mở mục Cài đặt rồi bấm Cài phần còn thiếu.');
const DA_DUNG = () => new SaiYeuCau('Đã dừng.'), THAY = Symbol('thay');

const chu = (s, dai) => String(s ?? '').normalize('NFC').replace(/[\u0000-\u001f\u007f<>`]/g, ' ').replace(/\s+/g, ' ').trim().slice(0, dai);

/** Giá trị đúng kiểu, đúng khoảng của một trường; sai kiểu thì undefined. */
function nhanGiaTri(t, v) {
  if (t.kieu === 'so') return typeof v === 'number' && Number.isFinite(v) ? Math.min(t.max, Math.max(t.min, v)) : undefined;
  if (t.kieu === 'chon') return t.chon.some((c) => c.ma === v) ? v : undefined;
  if (t.kieu === 'mau') return typeof v === 'string' && /^#[0-9a-f]{6}$/i.test(v) ? v.toLowerCase() : undefined;
  if (t.kieu === 'bat') return typeof v === 'boolean' ? v : undefined;
  return typeof v === 'string' ? chu(v, t.dai ?? 20) : undefined;
}

/** Đưa mọi giá trị về đúng kiểu, đúng khoảng; thiếu hay sai thì lấy của nen, rồi tới mặc định. Trường lạ bị bỏ. */
export function docCongThuc(d, nen = {}) {
  const bang = typeof d?.nhom === 'string' && Object.hasOwn(BANG, d.nhom) ? BANG[d.nhom] : null;
  if (!bang) throw new SaiYeuCau('Chưa rõ tạo nhân vật hay bối cảnh.');
  if (typeof d.loai !== 'string' || !Object.hasOwn(bang.loai, d.loai)) throw new SaiYeuCau('Loại không hợp lệ.');
  const vao = d.gia_tri && typeof d.gia_tri === 'object' ? d.gia_tri : {}, gia_tri = {};
  const lay = (o, t) => (Object.hasOwn(o, t.ma) ? nhanGiaTri(t, o[t.ma]) : undefined);
  for (const t of bang.loai[d.loai].truong) gia_tri[t.ma] = lay(vao, t) ?? lay(nen, t) ?? t.mac_dinh;
  const tep = d.loai === 'nan_mau' ? docTep(d.tep) : null, nan = d.loai === 'nan_mau' && !tep ? docNan(d.nan) : null; if (d.loai === 'nan_mau' && !nan && !tep) throw new SaiYeuCau('Nhân vật này chưa có hình nặn. Hãy tạo lại từ ảnh mẫu.');
  const nan_xe = d.loai === 'xe' && d.nhom === 'nhan_vat' ? docNanXe(d.nan_xe) : null; if (nan_xe) gia_tri.kieu = 'quai_thu'; // khung, tiếng máy, cỡ theo xe quái thú
  return { nhom: d.nhom, loai: d.loai, ten: chu(d.ten, 40), tinh: chu(d.tinh, 120), gia_tri, ...(tep ? { tep, khoi: docKhoi(d.khoi) } : {}), ...(nan_xe ? { nan_xe } : {}), ...(nan ? { nan, khoi: docKhoi(d.khoi) } : {}), ...(d.nhom === 'nhan_vat' && MA_PC.test(d.phong_cach ?? '') ? { phong_cach: d.phong_cach } : {}) };
}

/** Góc chụp lệch khỏi chính diện (độ): con thân dài phải xoay nhiều mới thấy mình. */
const GOC_CHUP = { bon_chan: 38, bo_sat: 40, ech: 30, ran: 34, ca: 48, con_trung_bo: 40, chim: 24, nhen: 28, chuon_chuon: 42, oc_sen: 56, rua_bien: 40 }, GOC_THAN = { tom: 60, ca_ngua: 66, muc: 10, sua: 10, hai_cau: 24 };
/** Cảnh nhỏ để chụp ảnh xem thử, đi qua đúng đường dựng phim nên ảnh giống hệt trong phim. */
export function canhThu(ct) {
  if (ct.nhom === 'boi_canh') {
    return ct.loai === 'pho'
      ? `from phim import Phim\n\ndef tao():\n    p = Phim('bc_xem000', giay=2)\n    p.them('dom_dom', s=52, lan=-1.7, toc_do=0)\n    p.may_dung(p.ven_duong(28, 1.6, 3.2), p.ven_duong(70, 0, 3.4), 24)\n    return p\n`
      : `from phim import Phim\n\ndef tao():\n    p = Phim('bc_xem000', giay=2)\n    p.them('dom_dom', s=88, lan=-1.7, toc_do=0)\n    p.may_dung(p.ven_duong(62, 1.6, 3), p.ven_duong(100, 0, 3), 24)\n    return p\n`;
  }
  if (laLoaiDV(ct.loai)) {
    const goc = ((GOC_THAN[ct.gia_tri?.than] ?? GOC_CHUP[ct.loai] ?? (ct.gia_tri?.duoi === 'soc' ? 42 : ct.gia_tri?.dang === 'bon_chan' ? 40 : 14)) * Math.PI) / 180;
    return `from phim import Phim\n\ndef tao():\n    p = Phim('phong', giay=2)\n    n = p.dien_vien('nv_xem000', s=100)\n    n.cam_xuc(0, 'cuoi', trong=.05)\n    p.may_khung(n, huong=(${(3.4 * Math.sin(goc)).toFixed(2)}, ${(-3.4 * Math.cos(goc)).toFixed(2)}, .6), tieu_cu=42)\n    return p\n`;
  }
  const may = ct.loai === 'thu' ? 'huong=(4.4, -8.2, .8), tieu_cu=34' : 'huong=(3.4, -8, 1.1), tieu_cu=38';
  return `from phim import Phim\n\ndef tao():\n    p = Phim('phong', giay=2)\n    n = p.them('nv_xem000', s=100, toc_do=0)\n    n.cam_xuc(0, 'cuoi')\n    n.dat(0, nhin_x=.35)\n    n.dat(0, ham=.18)\n    p.may_khung(n, ${may})\n    return p\n`;
}

/** Chi tiết kỹ thuật ra cửa sổ đen, người dùng chỉ thấy việc nên làm. */
function loiDung(chiTiet, taiCongThuc) {
  console.error('Dựng hình xem thử lỗi:', chiTiet);
  return new SaiYeuCau(taiCongThuc ? 'Chưa dựng được hình với các lựa chọn này. Đổi vài lựa chọn hoặc bắt đầu từ một mẫu khác rồi bấm Xem thử.' : 'Chưa dựng được hình. Bấm Xem thử lại. Nếu vẫn lỗi, mở mục Cài đặt rồi bấm Kiểm tra lại.');
}

export class Xuong {
  constructor({ thuMuc = TU_TAO, claude = timClaude, ve } = {}) {
    this.goc = thuMuc; this.timClaude = claude; this.ds = new Map(); this.dang = {}; this.anhThu = path.join(MOI_TRUONG, 'xem_tu_tao'); this.ve = ve ?? ((...t) => this.veAnh(...t)); this.veThat = !ve;
    mkdirSync(thuMuc, { recursive: true });
    for (const ma of readdirSync(thuMuc)) {
      if (!MA_RIENG.test(ma)) continue;
      const f = this.d(ma, 'cong_thuc.json'), k = docBen(f, (c) => c.ma === ma && !!docCongThuc(c)), c = k.du;
      if (c) this.ds.set(ma, { ...docCongThuc(c), ma, luc: c.luc ?? 0 }); // thư mục hỏng: bỏ qua, không xóa
      if (k.cu && !k.giu) thayHong(f, c, k.hong);
    }
    try { this.pc = JSON.parse(readFileSync(path.join(thuMuc, 'phong_cach.json'), 'utf8')).filter((x) => /^pc_[a-z0-9]{6}$/.test(x?.ma)).map((x) => ({ ma: x.ma, ...docPhongCach(x) })); } catch { this.pc = []; }
    try { this.xep = Object.fromEntries(Object.entries(JSON.parse(readFileSync(path.join(thuMuc, 'xep_thu_muc.json'), 'utf8'))).filter(([m, p]) => MA_MON.test(m) && MA_PC.test(p))); } catch { this.xep = {}; } // món nào ở thư mục nào, trừ nhân vật (ghi trong công thức)
    this.donTam(); this.dangKy();
  }

  /* ── Thư mục phong cách ── */
  dsPhongCach() { return [...PHONG_CACH, ...this.pc]; }
  async ghiPC(ds) { await ghiBen(path.join(this.goc, 'phong_cach.json'), JSON.stringify(ds, null, 1)); this.pc = ds; }
  async luuPhongCach(d) {
    const c = docPhongCach(d), cu = d.ma && this.pc.find((x) => x.ma === d.ma); if (d.ma && !cu) throw new SaiYeuCau('Thư mục có sẵn thì không đổi được.');
    if (this.dsPhongCach().some((x) => x.ma !== d.ma && thuong(x.ten) === thuong(c.ten))) throw new SaiYeuCau(`Đã có thư mục “${c.ten}”.`); if (!cu && this.pc.length >= 40) throw new SaiYeuCau('Đã đủ 40 thư mục. Xóa bớt thư mục không dùng.');
    const ma = cu?.ma ?? `pc_${randomBytes(3).toString('hex')}`; await this.ghiPC(cu ? this.pc.map((x) => (x === cu ? { ma, ...c } : x)) : [...this.pc, { ma, ...c }]); return { ma };
  }
  /** Xóa thư mục, món bên trong còn nguyên và về chỗ chưa xếp. */
  async xoaPhongCach(ma) { if (!this.pc.some((x) => x.ma === ma)) throw new SaiYeuCau('Không xóa được thư mục này.'); for (const c of this.ds.values()) if (c.phong_cach === ma) await this.chuyen(c.ma, null); await this.chuyen(Object.keys(this.xep).filter((m) => this.xep[m] === ma), null); await this.ghiPC(this.pc.filter((x) => x.ma !== ma)); }
  /** Chuyển một hay nhiều món, loại nào cũng được, vào thư mục pc; null là chưa xếp. Ghi lần lượt để hai cửa sổ không đè nhau. */
  chuyen(ma, pc) {
    const ds = [...new Set([].concat(ma))]; if (ds.length > 2000 || !ds.every((m) => typeof m === 'string' && MA_MON.test(m))) throw new SaiYeuCau('Không tìm thấy món này.'); if (pc && !this.dsPhongCach().some((x) => x.ma === pc)) throw new SaiYeuCau('Không tìm thấy thư mục này.');
    const r = (this.dangXep ?? Promise.resolve()).then(async () => {
      const nv = ds.filter((m) => m.startsWith('nv_')), khac = ds.filter((m) => !m.startsWith('nv_')); for (const m of nv) this.lay(m);
      for (const m of nv) { const c = { ...this.lay(m) }; if (pc) c.phong_cach = pc; else delete c.phong_cach; await ghiBen(this.d(m, 'cong_thuc.json'), JSON.stringify(c, null, 1)); this.ds.set(m, c); } if (nv.length) this.dangKy();
      if (khac.length) { const x = { ...this.xep }; for (const m of khac) if (pc) x[m] = pc; else delete x[m]; await ghiBen(path.join(this.goc, 'xep_thu_muc.json'), JSON.stringify(x, null, 1)); this.xep = x; }
    }); this.dangXep = r.catch(() => {}); return r;
  }

  d(ma, ...ten) { return path.join(this.goc, ma, ...ten); }
  dangKy() { RIENG.clear(); for (const c of this.ds.values()) RIENG.set(c.ma, c); }
  lay(ma) { const c = this.ds.get(ma); if (!c) throw Object.assign(new SaiYeuCau('Không tìm thấy món này.'), { ma: 404 }); return c; }
  danhSach() { return [...this.ds.values()].sort((a, b) => b.luc - a.luc).map((c) => ({ ...c, anh: existsSync(this.d(c.ma, 'anh.png')), anh_trong: existsSync(this.d(c.ma, 'anh_trong.png')) })); }

  /** Đổi giọng nói không đổi hình nên không phải dựng lại ảnh. */
  khoa(ct) { return createHash('sha256').update(JSON.stringify([dauMa(), canhThu(ct), ct.nhom, ct.loai, { ...ct.gia_tri, giong: undefined }, ...(ct.nan ? [ct.nan, ct.khoi] : []), ...(ct.nan_xe ? [ct.nan_xe] : []), ...(ct.tep ? [ct.tep, ct.khoi] : [])])).digest('hex').slice(0, 24); }
  /** Ảnh nhân vật đã tách nền, đi cặp với ảnh xem thử. Chỉ máy vẽ nhanh làm được. */
  tepTrong(khoa) { return path.join(this.anhThu, `${khoa}.trong.png`); }
  tepThu(khoa) { return /^[a-f0-9]{24}$/.test(khoa) ? path.join(this.anhThu, `${khoa}.png`) : null; }

  /** Mỗi lúc một gợi ý: bấm lại thì việc cũ dừng, việc mới thay chỗ. */
  async mot(loai, tinHieu, f) {
    this.dang[loai]?.abort(THAY);
    const a = this.dang[loai] = new AbortController(), th = AbortSignal.any([a.signal, ...(tinHieu ? [tinHieu] : [])]);
    try { const r = await giuThuc(() => f(th)); if (th.aborted) throw new Error(); return r; } catch (e) { if (th.aborted) throw a.signal.reason === THAY && !tinHieu?.aborted ? new SaiYeuCau('Một cửa sổ khác vừa nhờ Claude việc mới nên lượt này dừng. Bấm lại một lần nữa.') : DA_DUNG(); throw e; } finally { if (this.dang[loai] === a) delete this.dang[loai]; }
  }

  dung() { for (const a of Object.values(this.dang)) a.abort(); this.hinh?.a.abort(); }

  /** Mỗi lúc dựng một hình. Cùng công thức thì chờ chung một lượt; khác thì lượt xem thử cũ dừng, còn lượt đang lưu không bao giờ bị cắt. */
  async xem(d, tinHieu, luu = false) {
    for (;;) try { return await this.xemMot(d, tinHieu, luu); } catch (e) {
      // Trang tự bỏ lượt cũ của nó nên bị thay mà vẫn còn chờ nghĩa là cửa sổ khác đang xem: nhường, rồi tự dựng lại.
      if (!e.biThay || !tinHieu || tinHieu.aborted) throw e;
      while (this.hinh && !tinHieu.aborted) await Promise.race([this.hinh.xong.catch(() => {}), new Promise((r) => tinHieu.addEventListener('abort', r, { once: true }))]);
    }
  }

  async xemMot(d, tinHieu, luu) {
    const ct = docCongThuc(d), khoa = this.khoa(ct), cu = this.hinh;
    if (tinHieu?.aborted) throw DA_DUNG();
    if (cu?.khoa === khoa) return this.choHinh(cu, tinHieu, luu);
    if (cu && !cu.luu) { cu.biThay = true; this.boHinh(cu); }
    if (existsSync(this.tepThu(khoa))) return { khoa };
    if (this.hinh) throw new SaiYeuCau('App đang lưu một món khác. Chờ lưu xong rồi bấm lại.');
    const h = this.hinh = { khoa, a: new AbortController(), cho: 0, luu: false };
    h.xong = this.dungHinh(ct, khoa, h.a.signal).finally(() => { if (this.hinh === h) this.hinh = null; }); h.xong.catch(() => {});
    return this.choHinh(h, tinHieu, luu);
  }

  boHinh(h) { if (this.hinh === h) this.hinh = null; h.a.abort(); }

  /** Chờ một lượt dựng; người cuối cùng thôi chờ (đóng trang, bấm Quay lại) thì lượt đó dừng. */
  async choHinh(h, tinHieu, luu) {
    h.cho++; h.luu ||= luu;
    let thoi; const bo = new Promise((_, hong) => { thoi = () => hong(DA_DUNG()); tinHieu?.addEventListener('abort', thoi, { once: true }); });
    try { await Promise.race([h.xong, bo]); return { khoa: h.khoa }; } catch (e) { throw h.a.signal.aborted ? Object.assign(DA_DUNG(), { biThay: !!h.biThay }) : e; } finally { tinHieu?.removeEventListener('abort', thoi); if (!--h.cho && this.hinh === h) this.boHinh(h); }
  }

  async dungHinh(ct, khoa, th) {
    const tam = path.join(this.anhThu, `lam_${randomBytes(4).toString('hex')}`); mkdirSync(tam, { recursive: true });
    try {
      writeFileSync(path.join(tam, 'canh.py'), canhThu(ct));
      const ma = ct.nhom === 'boi_canh' ? 'bc_xem000' : 'nv_xem000';
      writeFileSync(path.join(tam, 'tu_tao.json'), JSON.stringify({ [ma]: { ...ct, ma } }));
      if (this.veThat && !existsSync(pythonMoiTruong())) throw CHUA_CAI(); // báo ngay, không bắt xếp hàng rồi mới nói
      await KHOA.giu(ct.nhom === 'nhan_vat' ? 'tạo nhân vật' : 'tạo bối cảnh', () => this.ve(tam, path.join(tam, 'xem_thu.png'), th, ct.nhom === 'nhan_vat' ? path.join(tam, 'trong.png') : undefined), { loai: 'xuong', tinHieu: th });
      if (th.aborted) throw DA_DUNG();
      if (existsSync(path.join(tam, 'trong.png'))) await doiTen(path.join(tam, 'trong.png'), this.tepTrong(khoa));
      await doiTen(path.join(tam, 'xem_thu.png'), this.tepThu(khoa)); this.donAnh();
    } finally { try { rmSync(tam, { recursive: true, force: true, maxRetries: 3, retryDelay: 100 }); } catch (e) { console.error('Chưa dọn được thư mục tạm, lần mở sau dọn:', e.message); } }
  }

  async veAnh(tam, anh, th, raTrong) {
    const canh = path.join(tam, 'canh.py'), chayPy = (l, t, c) => chay(l, t, { ...c, tinHieu: th }).xong;
    if (coNhanh()) {
      try {
        const c = await chuanBiCanh({ canh, dai: 2, rong: 640, cao: 360, chayPy, kho: path.join(this.anhThu, 'canh') });
        return void await veNhanh({ thuMucCanh: c.thuMuc, tepRa: anh, rong: 1280, cao: 720, anhTai: 24, raTrong, ffmpeg: timFfmpeg(), tinHieu: th });
      } catch (e) { if (th.aborted) throw e; if (e.taiCanh) throw loiDung(e.message, true); console.error('Máy vẽ nhanh lỗi khi xem thử:', e.message); }
    }
    const [kq, dong] = docBao();
    const r = await chayPy(pythonMoiTruong(), [path.join(APP, 'chay_canh.py'), 'xem', canh, '1', '2'], { cwd: tam, env: envDung(), dong, hanGiay: 900 });
    if (r.ma !== 0 || !existsSync(anh)) {
      if (th.aborted) throw DA_DUNG();
      if (r.hetGio) throw new SaiYeuCau('Dựng hình lâu quá nên app đã dừng. Đóng bớt chương trình nặng rồi bấm Xem thử lại.');
      throw loiDung(kq.loi ?? r.loi ?? r.duoi.slice(-3).join(' '), kq.taiCanh);
    }
  }

  /** Dọn không được thì thôi, không được làm hỏng việc vừa xong. */
  donAnh() {
    try {
      const ds = readdirSync(this.anhThu).filter((f) => /^[a-f0-9]{24}\.png$/.test(f)).map((f) => path.join(this.anhThu, f)).map((f) => [f, statSync(f).mtimeMs]).sort((a, b) => b[1] - a[1]);
      for (const [f] of ds.slice(60)) for (const x of [f, f.replace(/png$/, 'trong.png')]) rmSync(x, { force: true });
    } catch { /* tệp đang bị giữ: lần sau dọn */ }
    this.donTam();
  }

  /** Thư mục dựng dở còn sót từ lần trước (tắt máy giữa chừng, Windows giữ tệp). */
  donTam() {
    let ds = []; try { ds = readdirSync(this.anhThu).filter((f) => f.startsWith('lam_')); } catch { /* chưa có thư mục */ }
    for (const f of ds) try { const d = path.join(this.anhThu, f); if (Date.now() - statSync(d).mtimeMs > 3600e3) rmSync(d, { recursive: true, force: true }); } catch { /* đang bị giữ */ }
  }

  kiemLuu(ct, ma) {
    if (ma) {
      const c = this.lay(ma);
      if (c.nhom !== ct.nhom || c.loai !== ct.loai) throw new SaiYeuCau('Không đổi được loại của món đã lưu. Hãy tạo một món mới.');
    } else if (this.ds.size >= NHIEU_MON) throw new SaiYeuCau(`Kho đã đủ ${NHIEU_MON} món. Xóa bớt món không dùng.`);
    if (TEN_CO_SAN[ct.nhom].some((t) => thuong(t) === thuong(ct.ten))) throw new SaiYeuCau(`“${ct.ten}” trùng tên có sẵn trong app. Chọn tên khác.`);
    if ([...this.ds.values()].some((c) => c.nhom === ct.nhom && c.ma !== ma && thuong(c.ten) === thuong(ct.ten))) throw new SaiYeuCau(`Đã có món tên “${ct.ten}”. Chọn tên khác.`);
  }

  /** Chỉ lưu khi đã dựng ra ảnh, nên món trong kho luôn dùng được khi làm phim. */
  async luu(d, tinHieu) {
    const ct = docCongThuc(d);
    if (!ct.ten) throw new SaiYeuCau('Hãy đặt tên trước khi lưu.');
    this.kiemLuu(ct, d.ma);
    const { khoa } = await this.xem(ct, tinHieu, true);
    // Ghi lần lượt từng món, và kiểm lại vì trong lúc dựng hình kho có thể đã đổi từ trang khác.
    const ghi = (this.dangGhi ?? Promise.resolve()).then(() => { if (tinHieu?.aborted) throw DA_DUNG(); this.kiemLuu(ct, d.ma); return this.ghi(ct, d.ma, khoa); });
    this.dangGhi = ghi.catch(() => {}); return ghi;
  }

  async ghi(ct, maCu, khoa) {
    let ma = maCu; while (!ma) { const m = NHOM[ct.nhom][0] + randomBytes(3).toString('hex'); if (!this.ds.has(m) && !existsSync(this.d(m))) ma = m; }
    const c = { ...ct, ma, luc: Date.now() }, f = this.d(ma, 'cong_thuc.json'), anh = this.d(ma, 'anh.png'); mkdirSync(this.d(ma), { recursive: true });
    copyFileSync(this.tepThu(khoa), `${anh}.tam`); if (ct.tep) copyFileSync(this.tepLuoi(ct.tep.luoi), this.d(ma, 'luoi.npz')); // đi theo món khi chia sẻ
    const trong = this.d(ma, 'anh_trong.png'); if (existsSync(this.tepTrong(khoa))) copyFileSync(this.tepTrong(khoa), trong); else rmSync(trong, { force: true });
    await ghiBen(f, JSON.stringify(c, null, 1));
    this.ds.set(ma, c); this.dangKy();
    try { await doiTen(`${anh}.tam`, anh); } catch (e) { console.error('Chưa thay được ảnh của món vừa lưu:', e.message); }
    return { ma };
  }

  /** Phim đã làm giữ bản chép công thức riêng nên xóa ở đây không hỏng phim cũ. */
  xoa(ma) { this.lay(ma); rmSync(this.d(ma), { recursive: true, force: true, maxRetries: 5, retryDelay: 200 }); this.ds.delete(ma); this.dangKy(); }

  async goiY(d, tinHieu) {
    const goc = docCongThuc(d), ta = String(d.mo_ta ?? '').normalize('NFC').replace(/[\u0000-\u0008\u000b-\u001f\u007f]/g, ' ').trim().slice(0, 2000);
    if (!ta) throw new SaiYeuCau('Hãy tả vài chữ về món bạn muốn tạo.');
    const model = docModel(d.model), c = this.timClaude();
    if (!c) throw new SaiYeuCau('Chưa thấy Claude Code trên máy này. Mở mục Cài đặt để xem cách cài.');
    return this.mot('goi_y', tinHieu, async (th) => {
      this.help ??= await docHelp(c, { env: envClaude(), tinHieu: th });
      const goi = async (m) => {
        let kq = null, ts;
        try { ts = thamSoGoiY({ help: this.help, model: m }); } catch (e) { this.help = null; throw e; } // cập nhật Claude xong thì lần sau hỏi lại
        const r = await chay(c.lenh, [...c.truoc, ...ts], { cwd: PHIM3D, env: envClaude(), vao: nhacGoiY(goc, ta, d.sua === true), hanGiay: 300, tinHieu: th, dong: (x, tu) => { const e = tu === 'ra' && docSuKien(x); if (e?.ketQua) kq = e.ketQua; } }).xong;
        return { r, kq };
      };
      let { r, kq } = await goi(model === 'tu_dong' ? 'claude-sonnet-5-6' : model);
      for (const m of ['claude-sonnet-5-5', 'mac_dinh']) if (model === 'tu_dong' && kq?.loi && khongCoModel(kq.chu)) ({ r, kq } = await goi(m));
      if (th.aborted) throw new Error();
      if (!kq || kq.loi || r.ma !== 0) throw new SaiYeuCau(r.hetGio ? 'Claude trả lời quá lâu. Thử lại sau.' : giaiThichLoi(kq?.chu || r.loi || r.duoi.filter((x) => !x.startsWith('{')).slice(-3).join(' '), 'Để Claude tạo'));
      return docGoiY(kq.chu, goc, d.sua === true);
    });
  }

  /* ── Tệp 3D của người dùng. Lưới cất theo nội dung, không tự xóa: phim cũ còn dùng. ── */
  tepLuoi(ma) { return MA_LUOI.test(ma) ? path.join(this.goc, '_luoi', `${ma}.npz`) : null; }
  async catLuoi(f) { const ma = createHash('sha256').update(readFileSync(f)).digest('hex').slice(0, 24), dich = this.tepLuoi(ma); if (!existsSync(dich)) { mkdirSync(path.dirname(dich), { recursive: true }); copyFileSync(f, `${dich}.tam`); await doiTen(`${dich}.tam`, dich); } return ma; }
  async soiLuoi(ma, ra, th, { xoay = 0, tep } = {}) {
    const r = await chay(pythonMoiTruong(), [path.join(PHIM3D, 'nguon', 'nv_tep.py'), 'soi', this.tepLuoi(ma), ra, String(xoay), ...(tep ? [JSON.stringify(tep)] : [])], { cwd: PHIM3D, env: envDung(), hanGiay: 180, tinHieu: th }).xong;
    if (r.ma !== 0) { if (th?.aborted) throw DA_DUNG(); console.error('Chụp mô hình lỗi:', r.loi ?? r.duoi.slice(-3).join(' ')); throw new SaiYeuCau('Chưa chụp được mô hình này. Hãy thử tệp .glb của cùng mô hình.'); }
    return ['soi_truoc.png', 'soi_trai.png', 'soi_sau.png', 'soi_tren.png'];
  }

  /** Nặn nhân vật theo lời tả và ảnh mẫu. Claude xem ảnh, viết công thức; app dựng; Claude so với ảnh rồi tự sửa. d: { anh, mo_ta, phong_cach, model, cu } (cu: công thức đang chỉnh). */
  async theoAnh(d, tinHieu) {
    const anh = docAnhMau(d?.anh), ta = String(d?.mo_ta ?? '').normalize('NFC').replace(/[\u0000-\u0008\u000b-\u001f\u007f]/g, ' ').trim().slice(0, 2000); const luoi = typeof d?.mo_hinh === 'string' && existsSync(this.tepLuoi(d.mo_hinh) ?? '') ? d.mo_hinh : d?.cu?.tep?.luoi ?? null; if (d?.mo_hinh && !luoi) throw new SaiYeuCau('Không còn tệp 3D này. Hãy thêm lại tệp.'); const nguyen = !!d?.cu?.tep || (!!luoi && d.cach !== 'mau'); // nguyen: dùng đúng hình trong tệp; không thì tệp chỉ để nhìn mà nặn
    if (!anh.length && !ta && !luoi) throw new SaiYeuCau('Hãy tả vài chữ hoặc thêm ảnh mẫu.');
    const pc = d.phong_cach ? this.dsPhongCach().find((x) => x.ma === d.phong_cach) : null; if (d.phong_cach && !pc) throw new SaiYeuCau('Không tìm thấy thư mục này.');
    const model = docModel(d.model), c = this.timClaude(), truong = BANG.nhan_vat.loai.nan_mau.truong, truongXe = BANG.nhan_vat.loai.xe.truong, cuCt = d.cu ? docCongThuc({ ...d.cu, nhom: 'nhan_vat', loai: d.cu.nan_xe ? 'xe' : 'nan_mau' }) : null; if (!c) throw new SaiYeuCau('Chưa thấy Claude Code trên máy này. Mở mục Cài đặt để xem cách cài.');
    return this.mot('goi_y', tinHieu, async (th) => {
      const tam = path.join(this.anhThu, `lam_${randomBytes(4).toString('hex')}`), bao = (buoc) => { this.buocNan = buoc; }; mkdirSync(path.join(tam, 'anh'), { recursive: true });
      try {
        let soi = []; if (luoi) { bao('Đang chụp mô hình từ bốn phía'); soi = await this.soiLuoi(luoi, path.join(tam, 'anh'), th, d?.cu?.tep ? { xoay: d.cu.tep.xoay, tep: { ...d.cu.tep, dang: d.cu.gia_tri?.dang } } : {}); }
        const ten = anh.map((a, i) => { const t = `mau_${i + 1}.${a.duoi}`; writeFileSync(path.join(tam, 'anh', t), a.than); return t; }); this.help ??= await docHelp(c, { env: envClaude(), tinHieu: th });
        const goi = async (m, vao) => {
          let kq = null, ts; try { ts = thamSoXemAnh({ help: this.help, model: m }); } catch (e) { this.help = null; throw e; }
          const r = await chay(c.lenh, [...c.truoc, ...ts], { cwd: tam, env: envClaude(), vao, hanGiay: 900, tinHieu: th, dong: (x, tu) => { const e = tu === 'ra' && docSuKien(x); if (e?.ketQua) kq = e.ketQua; } }).xong; return { r, kq };
        };
        const hoi = async (vao) => {
          let { r, kq } = await goi(model === 'tu_dong' ? 'claude-opus-5-6' : model, vao);
          for (const m of ['claude-opus-5-5', 'mac_dinh']) if (model === 'tu_dong' && kq?.loi && khongCoModel(kq.chu)) ({ r, kq } = await goi(m, vao));
          if (th.aborted) throw new Error(); if (!kq || kq.loi || r.ma !== 0) throw new SaiYeuCau(r.hetGio ? 'Claude trả lời quá lâu. Thử lại sau.' : giaiThichLoi(kq?.chu || r.loi || r.duoi.filter((x) => !x.startsWith('{')).slice(-3).join(' '), 'Để Claude tạo'));
          let j = null; try { j = JSON.parse(kq.chu.slice(kq.chu.indexOf('{'), kq.chu.lastIndexOf('}') + 1)); } catch { /* xử lý ngay dưới */ }
          if (nguyen) { const tep = docTep({ ...j?.tep, luoi }); return j?.tep?.xuong && tep ? { j, ct: docCongThuc({ nhom: 'nhan_vat', loai: 'nan_mau', ten: j.ten, tinh: j.tinh, gia_tri: { ...cuCt?.gia_tri, ...j.gia_tri }, tep, phong_cach: pc?.ma }) } : null; }
          if (docNanXe(j?.nan_xe)) return { j, ct: docCongThuc({ nhom: 'nhan_vat', loai: 'xe', ten: j.ten, tinh: j.tinh, gia_tri: { chu: '', mau_mieng: j.gia_tri?.mau_than, ...j.gia_tri }, nan_xe: j.nan_xe, phong_cach: pc?.ma }, cuCt?.nan_xe ? cuCt.gia_tri : {}) };
          if (!docNan(j?.nan)) return null; return { j, ct: docCongThuc({ nhom: 'nhan_vat', loai: 'nan_mau', ten: j.ten, tinh: j.tinh, gia_tri: j.gia_tri, nan: j.nan, khoi: j.khoi, phong_cach: pc?.ma }, cuCt?.gia_tri ?? {}) };
        };
        const tom = (ct) => ({ ten: ct.ten, tinh: ct.tinh, gia_tri: ct.nan_xe ? Object.fromEntries(['mau_than', 'mau_phu', 'mau_mieng', 'mau_moi', 'mau_mam', 'mau_mat', 'net', 'may', 'chu'].map((k) => [k, ct.gia_tri[k]])) : ct.gia_tri, nan: ct.nan, khoi: ct.khoi, nan_xe: ct.nan_xe }); let tot = null, phong = null, loiNhan = '';
        const chup = async (ct) => { const { khoa } = await this.xem(ct, th); copyFileSync(this.tepThu(khoa), path.join(tam, 'anh', 'ban_dung.png')); if (ct.tep) await this.soiLuoi(luoi, path.join(tam, 'anh'), th, { xoay: ct.tep.xoay ?? 0, tep: { ...ct.tep, dang: ct.gia_tri.dang } }); return khoa; };
        if (cuCt) { bao('Đang dựng bản hiện tại'); tot = { ct: cuCt, khoa: await chup(cuCt) }; }
        const VONG = cuCt ? 1 : 3; let loiTruoc = '';
        for (let i = 0; i < VONG; i++) {
          bao(i || cuCt ? (cuCt ? 'Claude đang chỉnh theo lời bạn' : `Claude đang ${nguyen ? 'soi lại khớp' : `so với ${anh.length || luoi ? 'mẫu' : 'lời tả'}`} và sửa, vòng ${i} trên ${VONG - 1}`) : nguyen ? 'Claude đang xem mô hình và đặt khớp' : anh.length || luoi ? 'Claude đang xem mẫu và nặn hình' : 'Claude đang nặn hình');
          const vao = nguyen ? nhacDatKhop({ soi, anh: ten, ta, cu: tot && { tep: { gia_tri: { cao: tot.ct.gia_tri.cao, dang: tot.ct.gia_tri.dang }, tep: { ...tot.ct.tep, luoi: undefined } }, anh: 'ban_dung.png' } }) + loiTruoc : nhacNanMau({ soi, truong, truongXe, anh: ten, ta, phongCach: pc, cu: tot && { ct: tom(tot.ct), anh: 'ban_dung.png', loi: !!cuCt } }) + loiTruoc;
          let r; try { r = await hoi(vao); } catch (e) { if (th.aborted || !tot || cuCt) throw e; break; } // đã có bản dựng được thì giữ, không để vòng sửa làm mất
          if (!r) { if (tot && !cuCt) break; if (loiTruoc) throw new SaiYeuCau('Claude chưa trả về đúng mẫu. Bấm lại lần nữa.'); loiTruoc = '\n\nLần trước câu trả lời thiếu "nan.than" (hay "tep.xuong") hoặc sai JSON. Trả lời đúng khuôn.'; if (i === VONG - 1) i--; continue; }
          if (!cuCt && tot && r.j.dat === true) break; loiTruoc = '';
          bao('Đang dựng hình'); try { const khoa = await chup(r.ct); tot = { ct: r.ct, khoa }; phong = r.j.phong_cach ?? phong; loiNhan = chu(r.j.loi_nhan, 300) || loiNhan; } catch (e) { if (th.aborted || cuCt || (i === VONG - 1 && !tot)) throw e; if (!tot) loiTruoc = '\n\nBản trước không dựng được hình: kiểm tra các khối thân phải nằm trong khung 0..1 và chạm nhau.'; }
        }
        if (!tot) throw new SaiYeuCau('Claude chưa nặn được hình này. Tả rõ hơn hoặc đổi ảnh rồi bấm lại.');
        return { ...tot.ct, khoa: tot.khoa, loi_nhan: loiNhan, goi_phong_cach: phong && typeof phong === 'object' ? { ten: chu(phong.ten, 30), ta: chu(phong.ta, 400) } : null };
      } finally { this.buocNan = null; try { rmSync(tam, { recursive: true, force: true, maxRetries: 3, retryDelay: 100 }); } catch { /* lần mở sau dọn */ } }
    });
  }
}

/** sua: giữ loại và mọi giá trị Claude không trả về, để phần người dùng đã chỉnh không bị mất. */
export function docGoiY(s, goc, sua = false) {
  let j = null;
  try { j = JSON.parse(s.slice(s.indexOf('{'), s.lastIndexOf('}') + 1)); } catch { /* xử lý ngay dưới */ }
  if (!j || typeof j !== 'object' || typeof j.gia_tri !== 'object' || !j.gia_tri || Array.isArray(j.gia_tri)) throw new SaiYeuCau('Claude chưa trả về đúng mẫu. Bấm lại lần nữa, hoặc tả rõ hơn.');
  const loai = !sua && typeof j.loai === 'string' && Object.hasOwn(BANG[goc.nhom].loai, j.loai) ? j.loai : goc.loai;
  return { ...docCongThuc({ nhom: goc.nhom, loai, ten: j.ten ?? goc.ten, tinh: j.tinh ?? goc.tinh, gia_tri: j.gia_tri }, sua ? goc.gia_tri : {}), loi_nhan: chu(j.loi_nhan, 300) };
}

export function nhacGoiY(ct, ta, sua) {
  const bang = BANG[ct.nhom], mo = (t) => ({ chon: () => `một trong: ${t.chon.map((c) => `"${c.ma}" (${c.ten})`).join(', ')}`, so: () => `số từ ${t.min} đến ${t.max}`, mau: () => 'màu "#rrggbb"', bat: () => 'true hoặc false', chu: () => `chữ, tối đa ${t.dai ?? 20} ký tự` }[t.kieu]());
  const loai = sua ? { [ct.loai]: bang.loai[ct.loai] } : bang.loai;
  return `Bạn giúp người dùng app làm phim hoạt hình 3D tạo ${ct.nhom === 'boi_canh' ? 'một bối cảnh' : 'một nhân vật'} bằng cách điền bảng tùy chọn. Không dùng công cụ nào. Chỉ trả lời đúng một đối tượng JSON, không thêm chữ nào khác:
{"loai": "...", "ten": "tên tiếng Việt ngắn, vui, gốc", "tinh": "${ct.nhom === 'boi_canh' ? 'một câu tả nơi này' : 'tính cách, dưới 12 chữ'}", "gia_tri": {...}, "loi_nhan": "một câu cho người dùng, chỉ khi có điều họ xin mà bảng không làm được"}

Quy tắc:
- Phong cách game 3D tươi sáng, màu hài hòa, nhìn là nhận ra ngay. Điền mọi trường của loại đã chọn, chỉ dùng giá trị trong bảng. Người dùng không xin phụ kiện thì chỉ thêm khi thật hợp, tối đa một món.
- Chỉ tạo hình gốc. Nếu người dùng xin nhân vật, xe, thương hiệu hay địa danh có chủ (phim, game, đồ chơi), hãy làm một thiết kế khác hẳn về màu, chi tiết và tên, chỉ giữ ý chung như loài hay tính cách, và nói rõ trong loi_nhan.
${Object.entries(loai).map(([k, l]) => `\nLOẠI "${k}": ${l.ten}${l.ta ? `. ${l.ta}` : ''}\n${l.truong.map((t) => `- ${t.ma}: ${t.ten}, ${mo(t)}${t.ta ? `. ${t.ta}` : ''}`).join('\n')}`).join('\n')}
${sua ? `\nĐÂY LÀ LẦN SỬA. Giữ nguyên mọi giá trị người dùng không nhắc tới. Bản hiện tại:\n${JSON.stringify({ loai: ct.loai, ten: ct.ten, tinh: ct.tinh, gia_tri: ct.gia_tri })}\n` : ''}
NGƯỜI DÙNG TẢ
<mo_ta>
${ta}
</mo_ta>`;
}
