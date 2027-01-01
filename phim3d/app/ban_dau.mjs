// Bản đầu: cảnh đầu tiên dựng được thì vẽ luôn thành phim xem được, trong lúc Claude soi ảnh và chỉnh tiếp.
// Claude xong mà cảnh không đổi so với bản đầu thì dùng luôn phim đã vẽ; đổi rồi thì app vẽ bản chỉnh thay vào.
import { copyFileSync, existsSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { MOI_TRUONG, coNhanh, timFfmpeg } from './moi_truong.mjs';
import { giuCanh, khoaCanh } from './canh_nhanh.mjs';
import { veNhanh } from './ve_nhanh.mjs';
import { KHOA } from './khoa_nang.mjs';
import { hoanThien, xepPhuDe } from './hau_ky.mjs';
import { chay, doiTen } from './tien_trinh.mjs';
import { THU, XE } from './kho.mjs';
import { MAU } from './mau_san.mjs';

/** xem_thu.mjs ghi tệp này sau khi vẽ xong ảnh cho Claude: bản cảnh nào vừa dựng được. */
export const TEP_CANH = '.xem_thu.canh', TEP_MA = '.xem_thu.canh.py';
const FPS = 24, TEN_KHOA = /^[a-f0-9]{24}(\.thieu\.[a-f0-9]{8})?$/, SACH = 'ban_dau_sach.mp4', XEM = 'ban_dau.mp4', CHU = 'ban_dau_chu.mp4', MA_CANH = 'ban_dau.py';
/** Claude viết xong mà bản đầu chưa vẽ được chừng này thì bỏ, vẽ thẳng bản chỉnh cho nhanh. */
const DANG_CHO = .4;

/** Phim nào có bản đầu: cảnh ngắn, máy vẽ nhanh chạy được, người dùng không đòi duyệt bảng phân cảnh trước khi vẽ. */
export const coBanDau = (v) => !v.cha && !v.chuong && !v.duyet && coNhanh();

/** Bản đầu đã đủ người như lời kể chưa: Claude kê ở đầu tệp "# ĐỦ: hổ = ho; 3 chiếc xe = bac_buyt, cuu_hoa, gio", app đếm trên cảnh đã dựng.
 *  Claude hay kê cả đồ vật, nơi chốn (đèn lồng = dv_denlog): những mã đó chỉ cần có gọi trong cảnh.
 *  nguoi: them.json, mỗi đoạn một danh sách, mỗi nhân vật là các tên gọi của nó. Trả về câu nói rõ còn thiếu gì, hoặc null khi đủ. */
export function thieuNguoi(ma, nguoi, v) {
  const gon = (x) => String(x).normalize('NFC').trim().toLowerCase(), chu = new Set([...ma.normalize('NFC').split('\n').filter((x) => !/^\s*#/.test(x)).join('\n').matchAll(/(['"])([^'"\n]{1,60})\1/g)].map((m) => gon(m[2]))), dem = (m) => Math.max(0, ...(nguoi ?? []).map((d) => d.filter((n) => n.some((x) => gon(x) === gon(m))).length));
  const chon = (v.nhan_vat ?? []).flatMap((n) => [n.ten, n.cuoi]).filter((m) => m && !dem(m)); if (chon.length) return `thiếu ${chon[0]}`;
  const laNguoi = (m) => laMa(m, v), d = /^#\s*ĐỦ\s*:\s*(.+)$/mu.exec(ma.normalize('NFC')); if (!d) return 'chưa kê đủ người';
  for (const muc of d[1].split(';')) {
    const [ke, ds] = muc.split('='); if (!ke.trim()) continue; const cac = [...new Set((ds ?? '').split(',').map((x) => x.trim().replace(/^['"]|['"]$/g, '')).filter(Boolean))], so = soKe(ke);
    if (!cac.length) return `thiếu ${ke.trim()}`; const sai = cac.find((x) => !dem(x) && (laNguoi(x) || !chu.has(gon(x)))); if (sai) return `thiếu ${sai} (${ke.trim()})`;
    if (!cac.some(laNguoi) && !cac.some(dem)) continue; // cả mục là đồ vật hay nơi chốn: có gọi trong cảnh là được
    const co = cac.reduce((n, x) => n + dem(x), 0); if (co < so) return `${ke.trim()} mới có ${co}`;
  }
  return null;
}
/** Mã này chắc chắn là nhân vật (xe, thú, người, con vật có trong kho). */
const laMa = (m, v) => Object.hasOwn(THU, m) || Object.hasOwn(XE, m) || MAU.get(m)?.nhom === 'nhan_vat' || v.rieng?.[m]?.nhom === 'nhan_vat';
const SO = { hai: 2, ba: 3, bốn: 4, năm: 5, sáu: 6, bảy: 7, tám: 8, chín: 9, mười: 10 }, soKe = (ke) => { const w = ke.trim().toLowerCase().split(/\s+/); return w.length < 2 ? 1 : /^\d+$/.test(w[0]) ? +w[0] : SO[w[0]] ?? 1; };

export class BanDau {
  /** h: hàng đợi; lan: lượt làm đang chạy, để nút Hủy dừng được cả phần này. */
  constructor(h, v, lan) { Object.assign(this, { h, v, lan, tu: Date.now(), khoa: null, hua: null, dung: new AbortController(), kq: null }); this.co = h.coHinh(v.chat_luong === 'nhap' ? v : { ...v, chat_luong: 'nhap', nhap_net: undefined }); }
  d(ten) { return this.h.d(this.v.id, ten); }

  bat() {
    if (this.v.ban_dau?.luc && existsSync(this.d(XEM))) return this; // làm tiếp sau khi gián đoạn: bản đầu lần trước vẫn xem được
    this.v.ban_dau = undefined; this.don(); rmSync(this.d(TEP_CANH), { force: true });
    this.nhip = setInterval(() => this.xem(), 300); return this;
  }
  xem() {
    let x; try { x = JSON.parse(readFileSync(this.d(TEP_CANH), 'utf8')); } catch { return; } // chưa có, hoặc đang ghi
    if (!TEN_KHOA.test(x?.canh ?? '') || x.canh === this.boQua) return;
    let ma; try { ma = readFileSync(this.d(TEP_MA), 'utf8'); } catch { return; }
    let nguoi; try { nguoi = JSON.parse(readFileSync(path.join(MOI_TRUONG, 'canh_nhanh', x.canh, 'them.json'), 'utf8')).nhan_vat; } catch { return; }
    const thieu = thieuNguoi(ma, nguoi, this.v); if (thieu) { this.boQua = x.canh; console.log(`Chưa cho xem trước bản này: ${thieu}.`); return; } // chờ bản sau
    clearInterval(this.nhip); if (this.lan.huy || this.h.tatHan) return; this.ma = ma;
    this.khoa = x.canh; const phu = this.lan.phu = { lan: { huy: false, t: { huy: () => this.dung.abort() } } };
    this.hua = phu.hua = this.ve().catch((e) => { this.v.ban_dau = undefined; this.don(); if (!this.dung.signal.aborted) console.error('Chưa vẽ được bản đầu:', e.message); }); // hỏng bản đầu thì phim vẫn làm như thường
  }

  async ve() {
    const { h, v } = this, [rong, cao] = this.co, goc = path.join(MOI_TRUONG, 'canh_nhanh', this.khoa), them = JSON.parse(readFileSync(path.join(goc, 'them.json'), 'utf8')), tong = Math.round(v.dai * FPS), tinHieu = this.dung.signal, t0 = Date.now();
    const thoi = giuCanh(goc), bd = v.ban_dau = { khung: 0, tong }; let t1 = 0; writeFileSync(this.d(MA_CANH), this.ma);
    try {
      const r = await KHOA.giu('vẽ bản đầu của phim', () => veNhanh({ thuMucCanh: goc, tepRa: this.d(SACH), rong, cao, tong, tieng: them.tieng.map(([g, f]) => [g, path.join(goc, path.basename(f))]), ffmpeg: timFfmpeg(), tinHieu, baoKhung: (n) => { if (n === 1) t1 = Date.now(); bd.khung = n; } }), { loai: 'phim', tinHieu });
      this.kq = { r, them, giay: Math.round((Date.now() - t0) / 1000), giayKhung: +((Date.now() - t1) / 1000 / Math.max(1, tong - 1)).toFixed(3) };
      // Phụ đề in vào một tệp khác: bản sạch còn dùng lại khi Claude không đổi gì.
      const cau = v.phu_de && them.phan_canh ? xepPhuDe(h.doiPhanCanh(v, them.phan_canh).loi, { dai: v.dai, rong, cao, cat: them.phan_canh.cu.map((c) => c.tu) }) : [];
      let xem = SACH;
      if (cau.length) try {
        await hoanThien({ goc: this.d(SACH), ra: this.d(CHU), tam: this.d(''), rong, cao, dai: v.dai, phuDe: cau, logo: null, ffmpeg: timFfmpeg(), tinHieu, chayFf: (l, ts, o) => chay(l, ts, { ...o, tinHieu }).xong }); xem = CHU;
      } catch (e) { if (tinHieu.aborted) throw e; console.error('Bản đầu chưa in được phụ đề:', e.message); }
      if (xem === CHU) await doiTen(this.d(CHU), this.d(XEM)); else copyFileSync(this.d(SACH), this.d(XEM));
      Object.assign(bd, { luc: Date.now(), sau_s: Math.round((Date.now() - (v.bat_dau ?? t0)) / 1000) }); v.ban_dau_s = bd.sau_s; h.luu(v);
    } finally { thoi(); }
  }

  /** Claude viết xong. Cảnh vẫn là bản đầu thì lấy phim đã vẽ làm phim chính; không thì trả false để app vẽ bản chỉnh. */
  async ket() {
    clearInterval(this.nhip); const { v, h } = this; if (!this.hua) return false;
    const [r, c] = this.co, k = Math.max(1, 1080 / Math.min(r, c)); // cùng cỡ với chuanBiCanh
    let nhu = false; try { nhu = v.chat_luong === 'nhap' && khoaCanh(h.d(v.id, 'canh.py'), v.dai, Math.round(c * k), Math.round(r * k)) === this.khoa; } catch { /* vẽ lại cho chắc */ }
    if (!nhu && !v.ban_dau?.luc && (v.ban_dau?.khung ?? 0) < (v.ban_dau?.tong ?? 1) * DANG_CHO) this.dung.abort();
    else if (!v.ban_dau?.luc) { Object.assign(v, { trang_thai: 'render', buoc: nhu ? 'Đang vẽ từng khung hình' : 'Đang vẽ nốt bản đầu để bạn xem trước', khung: v.ban_dau?.khung ?? 0, tong: v.ban_dau?.tong }); const k = setInterval(() => { v.khung = v.ban_dau?.khung ?? v.khung; }, 300); try { await this.hua; } finally { clearInterval(k); } }
    await this.hua; this.lan.phu = undefined;
    if (!nhu || !this.kq || !existsSync(this.d(SACH))) return false;
    rmSync(this.d('phim.mp4'), { force: true }); await doiTen(this.d(SACH), this.d('phim.mp4')); return this.kq;
  }
  /** Người dùng giữ bản đầu, hoặc Claude chỉnh hỏng: đưa cảnh của bản đầu về làm cảnh chính. Trả về số đo để dùng luôn phim đã vẽ; {} thì phải vẽ lại. Chưa xem được thì null. */
  async nhan() {
    const { v } = this; if (!tepBanDau(this.h, v) || !existsSync(this.d(MA_CANH))) return null; await this.hua; this.lan.phu = undefined;
    copyFileSync(this.d(MA_CANH), this.d('canh.py')); if (v.chat_luong !== 'nhap' || !this.kq || !existsSync(this.d(SACH))) return {};
    rmSync(this.d('phim.mp4'), { force: true }); await doiTen(this.d(SACH), this.d('phim.mp4')); return this.kq;
  }
  /** Lỗi hay hủy giữa chừng: dừng phần đang vẽ, giữ bản đầu nếu đã xem được. */
  async bo() { clearInterval(this.nhip); this.dung.abort(); await this.hua; this.lan.phu = undefined; }
  don() { donBanDau(this.h, this.v); }
}

/** Phim chính đã xong thì bỏ bản đầu. Windows đang mở tệp để xem thì để đó, lần làm sau dọn. */
export function donBanDau(h, v) { for (const f of [SACH, XEM, CHU, MA_CANH]) try { rmSync(h.d(v.id, f), { force: true }); } catch { /* đang được xem */ } }
/** Tệp bản đầu xem được lúc này, hoặc null. */
export const tepBanDau = (h, v) => { const f = h.d(v.id, XEM); return v.ban_dau?.luc && existsSync(f) ? f : null; };
