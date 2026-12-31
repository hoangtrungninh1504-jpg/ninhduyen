// Hàng đợi: mỗi lần một việc. Claude viết canh.py, sau đó app tự render; dừng giữa chừng thì làm tiếp được.
import { createHash, randomBytes } from 'node:crypto';
import { copyFileSync, cpSync, existsSync, mkdirSync, openSync, readSync, closeSync, fstatSync, readFileSync, readdirSync, renameSync, rmSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { chay, doiTen } from './tien_trinh.mjs';
import { docHelp, docSuKien, giaiThichLoi, khongCoModel, thamSoClaude, timClaude } from './claude.mjs';
import { APP, DU_AN, PHIM3D, coNhanh, envClaude, envDung, kieuVe, mayVe, pythonMoiTruong, thieuNhanh, thuMayVe, timFfmpeg } from './moi_truong.mjs';
import { chuanBiCanh } from './canh_nhanh.mjs';
import { laHetDia, veNhanh } from './ve_nhanh.mjs';
import { CHAT_LUONG, SaiYeuCau, TI_LE, chonModel, coHinh, docModel, docSua, docTen, docYeuCau, loiNhac, monNhacTen, tenCoDuoi, tenCua, tieuDe } from './kho.mjs';
import { docCachDat, hoanThien, layLogo, lechKet, lechMoDau, lenhMotKhung, nhoCachDat, tepLogo, vietSrt, xepPhuDe } from './hau_ky.mjs';

export const MA = /^[a-z0-9]{6,40}$/;
const DANG = new Set(['claude', 'render']);
const FPS = 24;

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

export class HangDoi {
  constructor({ thuMuc = DU_AN, claude = timClaude } = {}) {
    this.goc = thuMuc; this.timClaude = claude; this.ds = new Map(); this.dang = null; this.help = null; this.tatHan = false; this.dangGhep = new Set();
    mkdirSync(thuMuc, { recursive: true });
    for (const id of readdirSync(thuMuc)) {
      if (!MA.test(id)) continue;
      try {
        const v = JSON.parse(readFileSync(path.join(thuMuc, id, 'viec.json'), 'utf8'));
        if (v.id !== id) continue;
        if (DANG.has(v.trang_thai)) Object.assign(v, { trang_thai: 'gian_doan', buoc: 'App đã tắt khi đang làm. Bấm Làm tiếp để chạy tiếp từ chỗ dở.' });
        this.ds.set(id, v);
      } catch { /* thư mục lạ hoặc hỏng: bỏ qua, không xóa */ }
    }
  }

  d(id, ...ten) { return path.join(this.goc, id, ...ten); }

  luu(v) {
    const f = this.d(v.id, 'viec.json');
    writeFileSync(`${f}.tam`, JSON.stringify(v, null, 1)); renameSync(`${f}.tam`, f);
  }

  lay(id) { const v = MA.test(id) && this.ds.get(id); if (!v) throw Object.assign(new SaiYeuCau('Không tìm thấy phim này.'), { ma: 404 }); return v; }

  danhSach() {
    const cho = [...this.ds.values()].filter((v) => v.trang_thai === 'cho').sort((a, b) => a.xep_luc - b.xep_luc).map((v) => v.id);
    return [...this.ds.values()].sort((a, b) => b.tao_luc - a.tao_luc).map(({ phien, canh_xong, dau_goc, rieng, ve_xong, truoc_sua, ...v }) => ({ ...v, cho_thu: cho.indexOf(v.id) + 1 || undefined, co_canh: existsSync(this.d(v.id, 'canh.py')), co_bia: this.bia(v.id) !== null, co_phan_canh: existsSync(this.d(v.id, 'cu_01.png')), co_srt: existsSync(this.d(v.id, 'phim.srt')) }));
  }

  bia(id) { return ['bia.png', 'xem_thu.png'].map((f) => this.d(id, f)).find((f) => existsSync(f)) ?? null; }

  them(v, chuanBi) {
    const n = new Date(), hai = (x) => String(x).padStart(2, '0');
    v.id = `${n.getFullYear()}${hai(n.getMonth() + 1)}${hai(n.getDate())}${hai(n.getHours())}${hai(n.getMinutes())}${hai(n.getSeconds())}${randomBytes(3).toString('hex')}`;
    Object.assign(v, { trang_thai: 'cho', buoc: 'Đang chờ tới lượt', tao_luc: Date.now(), xep_luc: Date.now() });
    mkdirSync(this.d(v.id), { recursive: true });
    chuanBi(v);
    this.luu(v); this.ds.set(v.id, v); this.keTiep();
    return v;
  }

  tao(d) {
    const { yc, giong } = docYeuCau(d), dat = d.logo === undefined ? null : docCachDat(d.logo), l = layLogo();
    if (d.logo !== undefined && l) nhoCachDat(dat);
    if (dat && l) yc.logo = { ...dat, sang: l.sang };
    return this.them({ ...yc, tieu_de: tieuDe(yc.prompt) }, (v) => { if (yc.logo) copyFileSync(tepLogo(), this.d(v.id, 'logo.png')); for (const g of giong) writeFileSync(this.d(v.id, g.tep), g.b); if (yc.rieng) writeFileSync(this.d(v.id, 'tu_tao.json'), JSON.stringify(yc.rieng)); });
  }

  /** Bản mới nối tiếp từ cảnh đã có; bản cũ giữ nguyên trong thư viện. */
  noiTiep(id, doi) {
    const c = this.lay(id);
    if (['cho', 'claude'].includes(c.trang_thai)) throw new SaiYeuCau('Chờ Claude viết xong cảnh này đã.');
    if (!existsSync(this.d(id, 'canh.py'))) throw new SaiYeuCau('Phim này chưa có cảnh để dùng lại.');
    const { prompt, boi_canh, dai, nhan_vat, loi_thoai, phien, model, model_that, rieng, ti_le, kieu_quay, phu_de, logo, duyet } = c;
    return this.them({ prompt, boi_canh, dai, nhan_vat, loi_thoai, phien, model, model_that, rieng, ti_le, kieu_quay, phu_de: phu_de ?? true, logo, duyet, chat_luong: c.chat_luong, goc: id, dau_goc: this.dauVanTay(this.d(id, 'canh.py')), ...doi }, (v) => {
      for (const f of ['canh.py', 'xem_thu.png', 'tu_tao.json', 'logo.png', ...loi_thoai.map((t) => t.tep).filter(Boolean)]) if (existsSync(this.d(id, f))) copyFileSync(this.d(id, f), this.d(v.id, f));
      if (doi.rieng) writeFileSync(this.d(v.id, 'tu_tao.json'), JSON.stringify(doi.rieng));
    });
  }

  sua(id, d) {
    const c = this.lay(id), yeu_cau = this.suaCu(c, d?.cu) + docSua(d?.yeu_cau), chu = d?.cu === undefined ? yeu_cau : `cú ${d.cu}, ${docSua(d.yeu_cau)}`, model = d?.model === undefined ? {} : { model: docModel(d.model) };
    // Món tự tạo được nhắc tên trong lời sửa thì chép thêm vào phim; món phim đã có giữ nguyên bản cũ.
    const cu = this.lay(id).rieng ?? {}, moi = monNhacTen(yeu_cau).filter((c) => !Object.hasOwn(cu, c.ma)), rieng = moi.length ? { rieng: { ...cu, ...Object.fromEntries(moi.map((c) => [c.ma, c])) } } : {};
    if (c.trang_thai === 'duyet') { // chưa vẽ phim: sửa ngay trong việc này, không đẻ thêm bản mới
      this.giuBanDuyet(c);
      if (rieng.rieng) writeFileSync(this.d(id, 'tu_tao.json'), JSON.stringify(rieng.rieng));
      Object.assign(c, { yeu_cau, ...rieng, ...model, canh_xong: false, dau_goc: this.dauVanTay(this.d(id, 'canh.py')), trang_thai: 'cho', buoc: 'Đang chờ tới lượt', xep_luc: Date.now() });
      this.luu(c); this.keTiep(); return c;
    }
    return this.noiTiep(id, { yeu_cau, ...rieng, tieu_de: tenCoDuoi(this.lay(id).tieu_de.replace(/ \(sửa.*$/, ''), `(sửa: ${tieuDe(chu).slice(0, 34).replace(/…?$/, chu.length > 34 ? '…' : '')})`), ...model, ...(Object.hasOwn(CHAT_LUONG, d?.chat_luong) ? { chat_luong: d.chat_luong } : {}) });
  }

  /* Sửa cảnh đang chờ duyệt rồi đổi ý, hoặc Claude lỗi: quay lại đúng bảng phân cảnh trước đó. */
  tepDuyet(d) { return readdirSync(d).filter((f) => ['canh.py', 'tu_tao.json', 'phan_canh.json', 'phan_canh_tho.json'].includes(f) || /^cu_\d\d\.png$/.test(f)); }
  giuBanDuyet(v) {
    const d = this.d(v.id), g = this.d(v.id, 'truoc_sua'); rmSync(g, { recursive: true, force: true }); mkdirSync(g);
    for (const f of this.tepDuyet(d)) cpSync(path.join(d, f), path.join(g, f));
    v.truoc_sua = { yeu_cau: v.yeu_cau, rieng: v.rieng, model: v.model, dau_goc: v.dau_goc, ghi_chu: v.ghi_chu };
  }
  boBanDuyet(v) { v.truoc_sua = undefined; rmSync(this.d(v.id, 'truoc_sua'), { recursive: true, force: true }); }
  traBanDuyet(v, buoc) {
    const d = this.d(v.id), g = this.d(v.id, 'truoc_sua'); if (!v.truoc_sua || !existsSync(path.join(g, 'canh.py'))) return false;
    for (const f of this.tepDuyet(d)) rmSync(path.join(d, f), { force: true });
    for (const f of this.tepDuyet(g)) cpSync(path.join(g, f), path.join(d, f));
    Object.assign(v, v.truoc_sua, { trang_thai: 'duyet', buoc, canh_xong: true, loi: undefined, con_lai: undefined, cu_luc: Date.now() }); this.boBanDuyet(v); return true;
  }

  /** Lời dẫn khi chỉ sửa một cú máy trong bảng phân cảnh. */
  suaCu(v, cu) {
    if (cu === undefined) return '';
    const c = this.docPhanCanh(v.id)?.cu[cu - 1]; if (!Number.isInteger(cu) || !c) throw new SaiYeuCau('Không tìm thấy cú máy này.');
    return `Chỉ sửa cú máy số ${cu}, từ giây ${c.tu.toFixed(1)} đến giây ${c.den.toFixed(1)}. Giữ nguyên các cú khác, lời thoại và độ dài phim, trừ khi điều dưới đây bắt buộc phải đổi theo. `;
  }

  /** Người dùng đã xem bảng phân cảnh và ưng. */
  ve(id) {
    const v = this.lay(id); if (v.trang_thai !== 'duyet') throw new SaiYeuCau('Phim này không chờ duyệt.');
    Object.assign(v, { da_duyet: this.dauVanTay(this.d(id, 'canh.py')), trang_thai: 'cho', buoc: 'Đang chờ tới lượt', xep_luc: Date.now() });
    this.luu(v); this.keTiep(); return v;
  }

  banDep(id, d) {
    const v = this.lay(id), cl = d?.chat_luong ?? 'dep', tl = d?.ti_le ?? v.ti_le ?? 'ngang';
    if (!Object.hasOwn(CHAT_LUONG, cl) || cl === 'nhap') throw new SaiYeuCau('Độ phân giải không hợp lệ.');
    if (typeof tl !== 'string' || !Object.hasOwn(TI_LE, tl)) throw new SaiYeuCau('Khung hình không hợp lệ.');
    const khac = tl !== (v.ti_le ?? 'ngang');
    return this.noiTiep(id, { chat_luong: cl, ti_le: tl, duyet: false, canh_xong: true, ghi_chu: v.ghi_chu, tieu_de: tenCoDuoi(v.tieu_de.replace(/ \((?:bản đẹp|1080p|2K|4K)(?:, \p{L}+)?\)$/u, ''), `(${CHAT_LUONG[cl].ten}${khac ? `, ${{ ngang: 'ngang', doc: 'dọc', vuong: 'vuông' }[tl]}` : ''})`) });
  }

  lamLai(id) {
    const v = this.lay(id);
    if (!['loi', 'huy', 'gian_doan'].includes(v.trang_thai)) throw new SaiYeuCau('Phim này không cần làm lại.');
    Object.assign(v, { trang_thai: 'cho', buoc: 'Đang chờ tới lượt', xep_luc: Date.now(), loi: undefined, con_lai: undefined });
    this.luu(v); this.keTiep(); return v;
  }

  huy(id) {
    const v = this.lay(id);
    if (v.trang_thai === 'cho') { if (!this.traBanDuyet(v, 'Đã bỏ lần sửa. Đây là bảng phân cảnh trước đó.')) Object.assign(v, { trang_thai: 'huy', buoc: 'Đã hủy' }); this.luu(v); }
    else if (this.dang?.v === v) { this.dang.huy = true; v.buoc = 'Đang dừng'; this.dang.t?.huy(); }
    else throw new SaiYeuCau('Phim này không chạy.');
    return v;
  }

  doiTen(id, ten) { const v = this.lay(id); v.tieu_de = docTen(ten); this.luu(v); return v; }

  xoa(id) {
    const v = this.lay(id);
    if (this.dang?.v === v || this.dangGhep.has(id)) throw new SaiYeuCau('Phim đang được làm, hãy hủy trước khi xóa.');
    rmSync(this.d(id), { recursive: true, force: true, maxRetries: 5, retryDelay: 200 });
    this.ds.delete(id);
  }

  kichBan(id) {
    const v = this.lay(id), f = this.d(id, 'canh.py');
    if (!existsSync(f)) throw Object.assign(new SaiYeuCau('Claude chưa viết xong cảnh này.'), { ma: 404 });
    return { ma: readFileSync(f, 'utf8'), ghi_chu: v.ghi_chu ?? '', prompt: v.prompt, yeu_cau: v.yeu_cau ?? '' };
  }

  keTiep() {
    if (this.dang || this.tatHan) return;
    const v = [...this.ds.values()].filter((x) => x.trang_thai === 'cho').sort((a, b) => a.xep_luc - b.xep_luc)[0];
    if (!v) return;
    const lan = this.dang = { v, huy: false, t: null };
    this.lam(v, lan).then(
      (kq) => { this.boBanDuyet(v); Object.assign(v, kq === 'duyet' ? { trang_thai: 'duyet', buoc: 'Bảng phân cảnh đã sẵn sàng, chờ bạn xem.' } : { trang_thai: 'xong', buoc: 'Xong', xong_luc: Date.now(), con_lai: undefined }); },
      (e) => {
        if (this.tatHan) Object.assign(v, { trang_thai: 'gian_doan', buoc: 'App đã tắt khi đang làm. Bấm Làm tiếp để chạy tiếp từ chỗ dở.' });
        else if (this.traBanDuyet(v, lan.huy ? 'Đã bỏ lần sửa. Đây là bảng phân cảnh trước đó.' : `Chưa sửa được: ${e.message.slice(0, 300)} Bảng phân cảnh trước đó vẫn còn.`)) { /* chờ duyệt như cũ */ }
        else if (lan.huy) Object.assign(v, { trang_thai: 'huy', buoc: 'Đã hủy' });
        else Object.assign(v, { trang_thai: 'loi', buoc: 'Có lỗi', loi: e.message });
        v.con_lai = undefined;
      },
    ).then(() => { this.luu(v); }).catch((e) => console.error('Không ghi được trạng thái:', e.message)).finally(() => { this.dang = null; this.keTiep(); });
  }

  /** Chạy một tiến trình thuộc việc đang làm để nút Hủy dừng được nó. */
  async chayCho(lan, ...ts) {
    if (lan.huy || this.tatHan) throw new Error('Đã hủy');
    lan.t = chay(...ts);
    const kq = await lan.t.xong; lan.t = null;
    if (lan.huy || this.tatHan) throw new Error('Đã hủy');
    return kq;
  }

  async lam(v, lan) {
    v.bat_dau = Date.now();
    if (!existsSync(pythonMoiTruong())) throw new Error('Bộ dựng hình chưa được cài. Mở mục Cài đặt, bấm Cài đặt rồi quay lại bấm Làm lại.');
    if (!v.canh_xong) await this.vietCanh(v, lan);
    // Cảnh vừa sửa thì phải duyệt lại; bản xuất lại từ phim cũ không cần.
    const lam = async () => { if (v.duyet && v.da_duyet !== this.dauVanTay(this.d(v.id, 'canh.py'))) { await this.bangPhanCanh(v, lan); return 'duyet'; } await this.veNeuCan(v, lan); await this.hauKy(v, lan); };
    try { return await lam(); } catch (e) {
      if (!e.taiCanh || lan.huy || this.tatHan) throw e;
      v.canh_xong = false;                        // cảnh có lỗi: nhờ Claude sửa đúng một lần
      await this.vietCanh(v, lan, e.message);
      return lam();
    }
  }

  /** Vẽ xong thì ghi dấu ngay: hủy hay tắt app lúc ghép phụ đề không được mất phim, có khi đã vẽ hàng giờ. */
  async veNeuCan(v, lan) {
    const phim = this.d(v.id, 'phim.mp4'), sach = this.d(v.id, 'phim_sach.mp4'), dau = [this.dauVanTay(this.d(v.id, 'canh.py')), this.dauVanTay(this.d(v.id, 'tu_tao.json')), (process.env.NTV_DO_PHAN_GIAI ?? coHinh(v).join('x')), v.dai, kieuVe()].join(' ');
    if (v.ve_xong === dau) {
      if (existsSync(sach)) await doiTen(sach, phim); // bản chưa chữ là gốc, ghép lại từ đầu
      if (existsSync(phim)) { v.trang_thai = 'render'; return; }
    }
    v.ve_xong = undefined; await this.render(v, lan); v.ve_xong = dau; this.luu(v);
  }

  async vietCanh(v, lan, loi) {
    Object.assign(v, { trang_thai: 'claude', buoc: loi ? 'Cảnh có lỗi, đang nhờ Claude sửa' : 'Đang gọi Claude', khung: undefined, tong: undefined });
    this.luu(v);
    const c = this.timClaude();
    if (!c) throw new Error('Chưa thấy Claude Code trên máy này. Mở mục Cài đặt để xem cách cài.');
    if (!this.help) {
      const a = new AbortController(); lan.t = { huy: () => a.abort() };
      try { this.help = await docHelp(c, { env: envClaude(), tinHieu: a.signal }); } finally { lan.t = null; }
      if (lan.huy || this.tatHan) throw new Error('Đã hủy');
    }
    const canh = this.d(v.id, 'canh.py'), dauCu = loi ? this.dauVanTay(canh) : v.dau_goc;
    const chon = chonModel(v, { loi, truoc: v.model_dung });
    v.model_dung = chon.model; v.model_vi = chon.vi;
    const goi = async (phien, model = v.model_dung) => {
      let kq = null, moi = null, ts;
      try { ts = thamSoClaude(v.id, { phien, help: this.help, model }); } catch (e) { this.help = null; throw e; } // cập nhật Claude xong thì lần sau hỏi lại
      const r = await this.chayCho(lan, c.lenh, [...c.truoc, ...ts], {
        cwd: PHIM3D, env: envClaude(), vao: loiNhac(v, { loi }), hanGiay: 3600,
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
    let { r, kq, moi } = await goi(v.phien);
    // Phiên cũ có thể đã bị dọn khỏi máy: cảnh vẫn còn trong tệp nên mở phiên mới làm tiếp.
    if (v.phien && !(kq && !kq.loi) && /no conversation found|session id/i.test(`${kq?.chu ?? ''} ${r.duoi.join(' ')}`)) ({ r, kq, moi } = await goi(null));
    // Tự động mà tài khoản không có model đó: dùng model đặt sẵn trên máy, không bắt người dùng làm lại.
    if (v.model === 'tu_dong' && kq?.loi && khongCoModel(kq.chu)) { v.model_dung = 'mac_dinh'; v.model_vi = 'tài khoản chưa có model phù hợp nên dùng model đặt trên máy'; ({ r, kq, moi } = await goi(v.dau_goc ? v.phien : null)); }
    if (moi) v.phien = moi;
    if (r.hetGio) throw new Error('Claude làm quá một giờ chưa xong nên app đã dừng. Thử rút gọn yêu cầu rồi bấm Làm lại.');
    if (!kq || kq.loi || r.ma !== 0) throw new Error(giaiThichLoi(kq?.chu || r.loi || r.duoi.filter((d) => !d.startsWith('{')).slice(-3).join(' ')));
    v.ghi_chu = kq.chu.slice(0, 3000);
    if (!existsSync(canh)) throw new Error(`Claude chưa viết được cảnh. Claude trả lời: ${v.ghi_chu.slice(0, 500)}`);
    if (dauCu && this.dauVanTay(canh) === dauCu) throw new Error(`Claude chưa sửa gì trong cảnh. Claude trả lời: ${v.ghi_chu.slice(0, 500)}`);
    v.canh_xong = true;
    this.luu(v);
  }

  dauVanTay(f) { try { return createHash('sha256').update(readFileSync(f)).digest('hex'); } catch { return null; } }

  /** Máy vẽ nhanh trước; không chạy được thì nói rõ lý do rồi dựng bằng Blender. Lỗi nằm trong cảnh thì để Claude sửa. */
  async render(v, lan) {
    const q = process.env.NTV_DO_PHAN_GIAI?.split('x').map(Number) ?? coHinh(v);
    for (const f of ['phim_sach.mp4', 'phim.srt', 'phan_canh_tho.json']) rmSync(this.d(v.id, f), { force: true }); // của lượt vẽ trước
    v.nhac_ve = undefined; v.card = undefined; v.giay_dung = undefined;
    if (coNhanh()) {
      try { return await this.renderNhanh(v, lan, q); } catch (e) {
        if (e.taiCanh || lan.huy || this.tatHan) throw e;
        if (e.hetDia || laHetDia(e.message)) throw e.hetDia ? e : new Error('Ổ đĩa đã đầy nên không làm tiếp được. Dọn bớt chỗ trống rồi bấm Làm lại.');
        console.error('Máy vẽ nhanh lỗi:', e.message);
        v.nhac_ve = `Máy vẽ nhanh không chạy được nên app chuyển sang Blender, sẽ lâu hơn nhiều. Lý do: ${e.message.slice(0, 400)}`;
      }
    } else if (kieuVe() === 'nhanh') v.nhac_ve = `${thieuNhanh()} nên app dùng Blender, sẽ lâu hơn nhiều.`;
    if (!mayVe()) { Object.assign(v, { trang_thai: 'render', buoc: 'Đang thử Blender bằng card đồ họa', khung: 0, tong: v.dai * FPS }); await thuMayVe((...ts) => this.chayCho(lan, ...ts)); }
    return this.renderKy(v, lan, q);
  }

  async renderNhanh(v, lan, [rong, cao]) {
    const canh = this.d(v.id, 'canh.py'), tong = Math.round(v.dai * FPS), tam = this.d(v.id, 'phim.mp4'), t0 = Date.now();
    Object.assign(v, { trang_thai: 'render', buoc: 'Đang dựng nhân vật và bối cảnh', tong, khung: 0, may: 'NHANH', con_lai: undefined });
    this.luu(v);
    let tDung = 0; const c = await chuanBiCanh({ canh, dai: v.dai, rong, cao, chayPy: (...ts) => this.chayCho(lan, ...ts), bao: (e) => { if (lan.huy) return; if (e.buoc === 'xuat') v.buoc = 'Đang chuyển cảnh sang máy vẽ nhanh'; else if (e.xuat > 0) v.buoc = `Đang chuyển cảnh sang máy vẽ nhanh, ${Math.round(e.xuat * 100)}%`; } })
      .catch((e) => { if (!e.taiCanh) e.message = `Không chuyển được cảnh: ${e.message}`; throw e; });
    if (lan.huy || this.tatHan) throw new Error('Đã hủy');
    if (c.phanCanh) writeFileSync(this.d(v.id, 'phan_canh_tho.json'), JSON.stringify(c.phanCanh));
    v.buoc = 'Đang mở máy vẽ nhanh'; tDung = Date.now() - t0;
    const dung = new AbortController(), moc = []; lan.t = { huy: () => dung.abort() };
    try {
      const r = await veNhanh({
        thuMucCanh: c.thuMuc, tepRa: tam, rong, cao, tong, tieng: c.tieng, ffmpeg: timFfmpeg(), tinHieu: dung.signal,
        baoMay: (m) => { v.card = m.phanMem ? 'bộ xử lý (chưa dùng được card đồ họa)' : m.mayVe; },
        baoKhung: (n) => {
          if (lan.huy) return;
          if (n === 1) { v.giay_dung = Math.round((Date.now() - t0) / 1000); moc.length = 0; } // vẽ lại từ đầu thì đo lại từ đầu
          v.khung = n; moc.push([Date.now(), n]);
          const g = moc.length > 1 ? (moc.at(-1)[0] - moc[0][0]) / 1000 / (n - 1) : null;
          if (g) { v.giay_khung = +g.toFixed(3); v.con_lai = Math.round(g * (tong - n)); }
          v.buoc = n < tong ? 'Đang vẽ từng khung hình' : 'Đang ghép video';
        },
      });
      Object.assign(v, { giay_lam: Math.round((Date.now() - t0) / 1000), phan_mem: r.phanMem,
        // số đo từng chặng, để biết chậm ở đâu khi người dùng gửi viec.json
        do_ve: { dung_canh_s: +(tDung / 1000).toFixed(1), canh_co_san: c.coSan, ve_s: +r.giayVe.toFixed(1), ms_moi_khung: r.soDo.msMoiKhung, cho_card_ms: r.soDo.choCard, doc_ms: r.soDo.docMs, js_ms: r.soDo.cpuMoiKhung, tam_giac: r.soDo.tamGiacTB, tam_giac_bong: r.soDo.tamGiacBongTB, lenh_ve: r.soDo.lenhVe, nap_ms: r.soDo.nap_ms, che_do_nhe: r.soDo.nhe, msaa: r.soDo.msaa, bo_nho_mb: r.soDo.boNhoMB, ma_hoa: r.maHoa, trinh_duyet: r.trinhDuyet } });
    } finally { lan.t = null; }
    v.con_lai = undefined; v.buoc = 'Đang ghép video';
    rmSync(this.d(v.id, 'phim'), { recursive: true, force: true }); rmSync(this.d(v.id, 'khung.txt'), { force: true });
  }

  /* ── Bảng phân cảnh, hậu kỳ, ảnh bìa ── */

  docPhanCanh(id) { try { const x = JSON.parse(readFileSync(this.d(id, 'phan_canh.json'), 'utf8')); return Array.isArray(x.cu) && Array.isArray(x.loi) ? x : null; } catch { return null; } }

  /** Số liệu thô từ bộ dựng hình -> phan_canh.json: câu nói bằng tệp giọng thì lấy chữ từ ô lời thoại. */
  ghiPhanCanh(v) {
    let x; try { x = JSON.parse(readFileSync(this.d(v.id, 'phan_canh_tho.json'), 'utf8')); } catch { return null; }
    const ten = (m) => { try { return m.split(' trên ').map((k) => tenCua(k, v)).join(' trên '); } catch { return m; } };
    const loi = (x.loi ?? []).map(({ tep, ...l }) => ({ ...l, ai: ten(l.ai), chu: l.chu ?? v.loi_thoai.find((t) => t.tep && t.tep === path.basename(String(tep)))?.loi ?? '' }));
    const cu = (x.cu ?? []).map((c) => ({ ...c, ai: c.ai.map(ten), loi: loi.filter((l) => l.chu && l.tu < c.den - .05 && l.den > c.tu + .05 && (l.tu >= c.tu - .05 || c.tu === 0 || l.den - c.tu > .6)).map((l) => ({ ai: l.ai, chu: l.chu, noi: l.tu < c.tu - .05 })) }));
    const r = { cu, loi, bia: x.bia }; writeFileSync(this.d(v.id, 'phan_canh.json'), JSON.stringify(r)); return r;
  }

  phanCanh(id) {
    const v = this.lay(id), x = this.docPhanCanh(id); if (!x || !x.cu.length) throw Object.assign(new SaiYeuCau('Phim này chưa có bảng phân cảnh.'), { ma: 404 });
    return { cu: x.cu, luc: v.cu_luc ?? 0, ti_le: v.ti_le ?? 'ngang', cho_duyet: v.trang_thai === 'duyet' };
  }

  /** Vẽ mỗi cú máy một ảnh trước khi vẽ cả phim. */
  async bangPhanCanh(v, lan) {
    Object.assign(v, { trang_thai: 'render', buoc: 'Đang dựng bảng phân cảnh', khung: undefined, tong: undefined, con_lai: undefined, nhac_ve: undefined }); this.luu(v);
    const canh = this.d(v.id, 'canh.py'), [rong, cao] = coHinh({ ...v, chat_luong: 'nhap' });
    this.xoaAnhCu(v.id); rmSync(this.d(v.id, 'phan_canh_tho.json'), { force: true });
    let xong = false;
    if (coNhanh()) try {
      const c = await chuanBiCanh({ canh, dai: v.dai, rong, cao, chayPy: (...ts) => this.chayCho(lan, ...ts) }), dung = new AbortController();
      if (!c.phanCanh?.cu.length) throw new Error('không đọc được danh sách cú máy');
      writeFileSync(this.d(v.id, 'phan_canh_tho.json'), JSON.stringify(c.phanCanh)); if (lan.huy || this.tatHan) throw new Error('Đã hủy');
      const ds = c.phanCanh.cu.map((x) => Math.round(x.anh * FPS)); lan.t = { huy: () => dung.abort() };
      try { await veNhanh({ thuMucCanh: c.thuMuc, tepRa: this.d(v.id, 'cu_%02d.png'), rong, cao, anhTai: ds, ffmpeg: timFfmpeg(), tinHieu: dung.signal, baoKhung: (n) => { v.buoc = `Đang vẽ bảng phân cảnh, ${n}/${ds.length} ảnh`; } }); } finally { lan.t = null; }
      xong = true;
    } catch (e) { if (e.taiCanh || lan.huy || this.tatHan) throw e; console.error('Bảng phân cảnh bằng máy vẽ nhanh lỗi:', e.message); }
    if (!xong) {
      let loi = null; const r = await this.chayCho(lan, pythonMoiTruong(), [path.join(APP, 'chay_canh.py'), 'bang', canh, String(rong), String(cao), String(v.dai)], { cwd: this.d(v.id), env: envDung(), hanGiay: 3600, dong: (d) => { if (d.startsWith('@@NTV ')) try { const e = JSON.parse(d.slice(6)); if (e.loi) loi = e; } catch { /* dòng lạ */ } } });
      if (r.ma !== 0) throw Object.assign(new Error(loi?.loi ?? `Không dựng được bảng phân cảnh: ${r.loi ?? r.duoi.slice(-2).join(' ')}`), { taiCanh: loi?.tai_canh === true });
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
      if (v.logo || (v.phu_de && this.cauPhuDe(v, x).length)) v.nhac_hau = `${lan.huy ? 'Bạn đã dừng lúc phim vẽ xong' : 'Phim đã vẽ xong'} nên phim xem được, nhưng chưa có phụ đề, logo. Bấm “Phụ đề, logo” để ghép.`; await this.ghiSrt(v);
    }
    v.giay_hau = +((Date.now() - t0) / 1000).toFixed(1);
  }

  cauPhuDe(v, x = this.docPhanCanh(v.id)) { const [rong, cao] = process.env.NTV_DO_PHAN_GIAI?.split('x').map(Number) ?? coHinh(v); return x ? xepPhuDe(x.loi, { dai: v.dai, rong, cao, cat: x.cu.map((c) => c.tu) }) : []; }
  ghiSrt(v, cong = 0, cau = this.cauPhuDe(v)) { if (cau.length) writeFileSync(this.d(v.id, 'phim.srt'), vietSrt(cau, cong)); else rmSync(this.d(v.id, 'phim.srt'), { force: true }); }

  /** phim_sach.mp4 (chưa chữ, chưa logo) + lựa chọn trong v -> phim.mp4, phim.srt. */
  async ghepLop(v, chayFf) {
    const phim = this.d(v.id, 'phim.mp4'), sach = this.d(v.id, 'phim_sach.mp4'), tam = this.d(v.id, 'phim_ghep.mp4'), [rong, cao] = process.env.NTV_DO_PHAN_GIAI?.split('x').map(Number) ?? coHinh(v), x = this.docPhanCanh(v.id);
    const cau = this.cauPhuDe(v, x), logo = v.logo && existsSync(this.d(v.id, 'logo.png')) ? v.logo : null, lech = lechMoDau(logo);
    const ghiXong = (cong) => { this.ghiSrt(v, cong, cau); v.mo_dau_s = cong || undefined; v.phim_luc = Date.now(); };
    v.nhac_hau = undefined;
    if (!logo && !(v.phu_de && cau.length)) { if (existsSync(sach)) await doiTen(sach, phim); return ghiXong(0); }
    const goc = existsSync(sach) ? sach : phim;
    try {
      const r = await hoanThien({ goc, ra: tam, tam: this.d(v.id), rong, cao, dai: v.dai, phuDe: v.phu_de ? cau : [], logo, anhLogo: this.d(v.id, 'logo.png'), ffmpeg: timFfmpeg(), chayFf }); v.nhac_hau = r.nhac ?? undefined; v.thieu_logo = r.boLogo || undefined;
      if (goc === phim) await doiTen(phim, sach);
      await doiTen(tam, phim); ghiXong(r.boLogo ? 0 : lech);
    } catch (e) { rmSync(tam, { force: true }); if (!existsSync(phim) && existsSync(sach)) renameSync(sach, phim); if (goc === phim) ghiXong(0); throw e; }
  }

  /** Việc ngắn trên phim đã xong, chạy ngoài hàng đợi; mỗi phim một việc một lúc. */
  async viecNgan(v, f) {
    if (v.trang_thai !== 'xong') throw new SaiYeuCau('Phim chưa xong.');
    if (this.dangGhep.has(v.id)) throw new SaiYeuCau('Phim này đang được ghép, chờ một chút.');
    this.dangGhep.add(v.id); try { return await f((...ts) => chay(...ts).xong); } finally { this.dangGhep.delete(v.id); }
  }

  /** Bật tắt phụ đề, logo trên phim đã xong mà không vẽ lại. */
  hoanThienLai(id, d) {
    const v = this.lay(id), cu = { phu_de: v.phu_de, logo: v.logo, mo_dau_s: v.mo_dau_s, nhac_hau: v.nhac_hau }, dat = docCachDat(d?.logo), l = layLogo();
    return this.viecNgan(v, async (chayFf) => {
      if (d.phu_de === true && !this.docPhanCanh(id)?.loi.some((x) => x.chu)) throw new SaiYeuCau('Phim này không có lời thoại dạng chữ nên không có phụ đề.');
      if (dat && !l && !existsSync(this.d(id, 'logo.png'))) throw new SaiYeuCau('Chưa có logo. Hãy chọn ảnh logo trước.');
      if (dat && l) copyFileSync(tepLogo(), this.d(id, 'logo.png'));
      Object.assign(v, { phu_de: d.phu_de === true, logo: dat ? { ...dat, sang: l?.sang ?? v.logo?.sang ?? false } : undefined });
      try { await this.ghepLop(v, chayFf); } catch (e) { console.error('Ghép lại lỗi:', e.message); Object.assign(v, cu); throw new SaiYeuCau('Chưa ghép được. Phim cũ vẫn còn nguyên, hãy thử lại.'); } finally { this.luu(v); }
    });
  }

  /** Lấy khung ở giây đang xem làm ảnh bìa. Ưu tiên bản chưa có chữ và logo. */
  datBia(id, giay) {
    const v = this.lay(id), t = Number(giay); if (typeof giay !== 'number' || !Number.isFinite(t) || t < 0 || t > v.dai + 10) throw new SaiYeuCau('Giây chọn ảnh bìa không hợp lệ.');
    return this.viecNgan(v, async (chayFf) => {
      // Phim chạy hết thì trình xem đứng ở đúng lúc hết phim, nơi không còn khung nào: lùi về khung cuối.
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
    // Chỉ dùng lại khung cũ khi cảnh, cỡ hình và kiểu dựng không đổi.
    const dau = [this.dauVanTay(canh), q.join('x'), v.may].join(' '), tepDau = this.d(v.id, 'khung.txt');
    if (!existsSync(tepDau) || readFileSync(tepDau, 'utf8') !== dau) { rmSync(kho, { recursive: true, force: true }); writeFileSync(tepDau, dau); }
    mkdirSync(kho, { recursive: true });
    const khung = () => readdirSync(kho).filter((f) => /^f_\d{4}\.png$/.test(f));
    for (const f of khung()) if (!anhDu(path.join(kho, f))) rmSync(path.join(kho, f), { force: true });
    v.khung = khung().length;
    const moc = [];
    let loi = null, taiCanh = false, dangGhep = false;
    const dem = setInterval(() => {
      try {
        const n = khung().length;
        if (n > v.khung) { v.khung = n; moc.push([Date.now(), n]); const g = giayKhung(moc); if (g) { v.giay_khung = +g.toFixed(2); v.con_lai = Math.round(g * (tong - n)); } }
        if (n >= tong && !dangGhep) { dangGhep = true; v.buoc = 'Đang ghép video'; v.con_lai = undefined; }
      } catch { /* thư mục đang đổi */ }
    }, 400);
    try {
      const r = await this.chayCho(lan, pythonMoiTruong(), [path.join(APP, 'chay_canh.py'), 'xuat', canh, ...q.map(String), String(v.dai)], {
        cwd: this.d(v.id), env: envDung(),
        dong: (d) => {
          if (!d.startsWith('@@NTV ')) return;
          let e; try { e = JSON.parse(d.slice(6)); } catch { return; }
          if (e.loi) { loi = e.loi; taiCanh = e.tai_canh === true; }
          if (e.buoc === 'render' && !lan.huy) v.buoc = 'Đang vẽ từng khung hình';
        },
      });
      if (r.ma !== 0) throw Object.assign(new Error(loi && taiCanh ? loi : `Không dựng được phim: ${loi ?? r.loi ?? r.duoi.slice(-3).join(' ')}`), { taiCanh });
    } finally { clearInterval(dem); }
    const ds = khung().sort();
    v.khung = ds.length;
    if (ds.length < tong || !existsSync(this.d(v.id, 'phim.mp4'))) throw new Error(`Mới dựng được ${ds.length}/${tong} khung. Bấm Làm lại để dựng nốt.`);
    copyFileSync(path.join(kho, ds[ds.length >> 1]), this.d(v.id, 'bia.png'));
    rmSync(kho, { recursive: true, force: true }); rmSync(tepDau, { force: true });
  }

  async tat() { this.tatHan = true; const x = this.dang; if (!x) return; x.t?.huy(); for (let i = 0; i < 40 && this.dang; i++) await new Promise((r) => setTimeout(r, 100)); }
}
