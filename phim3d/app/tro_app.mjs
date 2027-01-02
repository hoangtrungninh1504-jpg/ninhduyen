// Phần mở, tắt và nâng cấp app: cửa sổ, lối tắt, lấy phim từ bản cũ, cập nhật Claude Code, khung chào.
// server.mjs chỉ gọi vào đây ở vài chỗ, nên sửa phần này không phải đụng tới phần làm phim.
import { mkdirSync, readFileSync } from 'node:fs';
import path from 'node:path';
import { hoi } from './tien_trinh.mjs';
import { timClaude } from './claude.mjs';
import { MOI_TRUONG, envClaude } from './moi_truong.mjs';
import { SaiYeuCau } from './kho.mjs';
import { ghiBen } from './ben_vung.mjs';
import { DemCuaSo } from './cua_so.mjs';
import { gioThuc } from './gio_thuc.mjs';
import { LayBanCu, chonThuMuc, timBanCu } from './ban_cu.mjs';
import { goLoiTat, taoLoiTat, xemLoiTat } from './loi_tat.mjs';

const TEP = path.join(MOI_TRUONG, 'mo_app.json');
const MO_LAI = 'Bấm F5 để tải lại trang rồi làm lại. Vẫn vậy thì tắt app và mở lại.';

/** Câu lỗi kỹ thuật của máy chủ đổi thành câu nói việc cần làm. Câu lạ thì giữ nguyên. */
const CAU = {
  'Từ chối': 'Trang này không phải cửa sổ của app nên app không nhận lệnh. Đóng trang, rồi mở lại app bằng lối tắt hoặc tệp NTVRenderVideoGame.',
  'Cần dữ liệu tệp': `App không nhận được tệp vừa gửi. ${MO_LAI}`,
  'Cần JSON': `App không đọc được yêu cầu vừa gửi. ${MO_LAI}`,
  'JSON không hợp lệ': `App không đọc được yêu cầu vừa gửi. ${MO_LAI}`,
  'Không hỗ trợ': `Bản app đang chạy không có chức năng này. ${MO_LAI}`,
  'Không tìm thấy': `App không thấy thứ bạn vừa mở, có thể nó đã bị xóa. ${MO_LAI}`,
  'Kiểu vẽ không hợp lệ': `Chưa đổi được kiểu vẽ. ${MO_LAI}`,
  'Chưa có ảnh xem thử': 'Claude chưa vẽ bản nháp nào để xem. Chờ thêm một lát, có ảnh thì app tự hiện.',
  'Phim chưa xong': 'Phim này chưa làm xong. Chờ thanh tiến độ chạy hết rồi mở lại.',
  'Đang cài rồi': 'App đang cài rồi. Chờ thanh tiến độ trong Cài đặt chạy hết.',
  'Tệp giọng nói quá lớn': 'Các tệp giọng nói cộng lại quá lớn. Bớt câu thoại có giọng, hoặc dùng tệp ngắn hơn.',
  'Model không hợp lệ.': 'App không có model này. Chọn Tự động ở ô Claude nào viết cảnh rồi bấm lại.',
  'Bối cảnh không hợp lệ.': 'Bối cảnh này không còn trong kho. Chọn lại ở mục Bối cảnh rồi bấm lại.',
  'Chất lượng không hợp lệ.': 'Chọn lại ở mục Độ nét rồi bấm lại.',
  'Độ phân giải không hợp lệ.': 'Chỉ xuất được 1080p, 2K hoặc 4K. Chọn một trong ba rồi bấm lại.',
  'Loại không hợp lệ.': `Loại này không còn trong app. ${MO_LAI}`,
  'App gặp lỗi khi xử lý. Xem cửa sổ đen để biết chi tiết.': 'App gặp lỗi khi xử lý. Bấm lại một lần nữa. Vẫn lỗi thì tắt app, mở lại rồi thử tiếp.',
};
export const deHieu = (x) => (x && typeof x.loi === 'string' && Object.hasOwn(CAU, x.loi) ? { ...x, loi: CAU[x.loi] } : x);

const banSo = (s) => s.match(/\d+\.\d+\.\d+/)?.[0] ?? null;

/** Chạy `claude update` ẩn rồi nói kết quả bằng lời thường. */
export async function capNhatClaude({ tim = timClaude, chayLenh = hoi } = {}) {
  const c = tim(); if (!c) return { tot: false, chu: 'Chưa thấy Claude Code trên máy này. Bấm Cài Claude Code ở danh sách phía trên.' };
  const env = envClaude(), ban = async () => banSo((await chayLenh(c.lenh, [...c.truoc, '--version'], { env, hanGiay: 60 })).ra);
  const cu = await ban(), r = await chayLenh(c.lenh, [...c.truoc, 'update'], { env, hanGiay: 900 }), moi = await ban();
  if (moi && moi !== cu) return { tot: true, chu: `Đã cập nhật Claude Code${cu ? ` từ bản ${cu}` : ''} lên bản ${moi}.` };
  if (r.ma === 0 && moi && /up to date|up-to-date|latest version/i.test(r.ra)) return { tot: true, chu: `Claude Code đang là bản mới nhất (${moi}).` };
  console.error('claude update:', r.loi ?? r.duoi.join(' | '));
  if (/winget/i.test(r.ra)) return { tot: false, chu: 'Claude Code trên máy này được cài bằng winget nên phải cập nhật bằng winget. Mở PowerShell, dán lệnh dưới rồi Enter.', lenh: 'winget upgrade Anthropic.ClaudeCode' };
  if (r.hetGio) return { tot: false, chu: 'Cập nhật lâu quá nên app đã dừng. Kiểm tra mạng rồi bấm Cập nhật lại.' };
  return { tot: false, chu: /ENOTFOUND|ECONN|network|fetch|timed? ?out/i.test(r.duoi.join(' ')) ? 'Không tải được bản mới. Kiểm tra mạng rồi bấm Cập nhật lại.' : `Chưa cập nhật được. Mở cửa sổ lệnh, chạy lệnh dưới để xem lý do.${r.duoi.length ? ` Claude báo: ${r.duoi.slice(-2).join(' ').slice(0, 240)}` : ''}`, lenh: 'claude update' };
}

const docNho = () => { try { return JSON.parse(readFileSync(TEP, 'utf8')); } catch { return {}; } };
/** Cổng lần mở gần nhất của đúng bản này. */
export const congDaDung = () => { const c = docNho().cong; return Number.isInteger(c) && c > 0 && c < 65536 ? c : null; };

export class TroApp {
  constructor(srv, { hang, xuong, am, kho, cover, caiVao, kiem, dau = {}, dem = new DemCuaSo(), capNhat = capNhatClaude, chon = chonThuMuc, tim = timBanCu, loiTat = { xem: xemLoiTat, tao: taoLoiTat, go: goLoiTat } }) {
    Object.assign(this, { srv, hang, xuong, am, kho, caiVao, kiem, dau, lamCapNhat: capNhat, chon, tim, loiTat });
    this.dem = dem; this.banCu = new LayBanCu({ hang, xuong, am, kho, cover }); this.cn = { chay: false, kq: null }; this.dangChon = null;
    srv.on('close', () => clearInterval(this.dem.tim));
  }

  nho() { return this.choGhi ?? docNho(); }
  ghiNho(x) {
    mkdirSync(MOI_TRUONG, { recursive: true }); const moi = { ...this.nho(), ...x }, r = ghiBen(TEP, JSON.stringify(moi)); this.choGhi = moi; // Windows giữ tệp thì ghi xong sau, trong lúc đó đọc bản này
    r.catch((e) => console.error('Chưa ghi được mo_app.json:', e.message)).finally(() => { if (this.choGhi === moi) this.choGhi = null; });
  }

  dangLam() { return !!this.hang.dang || [...this.hang.ds.values()].some((v) => v.trang_thai === 'cho'); }
  /** Còn việc thì máy chủ ẩn không được tự tắt. */
  ban() { return this.dangLam() || this.hang.dangGhep?.size > 0 || this.hang.dangChep?.size > 0 || this.hang.dangXoa?.size > 0 || this.caiVao.chay || this.cn.chay || this.banCu.dang || !!this.dangChon || !!this.xuong.hinh || Object.keys(this.xuong.dang).length > 0 || Object.keys(this.am?.dang ?? {}).length > 0 || !!this.kho?.dangLam.size || !!this.srv?.card?.dang; }

  /** Việc sẽ bị cắt ngang nếu tắt ngay; null khi tắt được luôn. */
  lyDoGiu() {
    return this.dangLam() ? 'App đang làm phim.' : this.hang.dangGhep?.size > 0 ? 'App đang ghép phụ đề, logo.' : this.hang.dangChep?.size > 0 ? 'App đang chép phim sang bản mới.' : this.hang.dangXoa?.size > 0 ? 'App đang xóa phim trong Thùng rác.' : this.banCu.dang ? 'App đang lấy phim từ bản cũ.' : this.cn.chay ? 'App đang cập nhật Claude Code.' : this.caiVao.chay ? 'App đang cài bộ dựng hình.' : this.xuong.hinh?.luu ? 'App đang lưu nhân vật hoặc bối cảnh.' : null;
  }

  trangThai() {
    const n = this.nho();
    return { cua_so: this.dem.so, chay_an: !!process.env.NTV_AN, win: process.platform === 'win32', chao: !n.an_chao, hoi_loi_tat: !n.da_hoi_loi_tat, loi_ke: n.loi_ke ?? '', dang_tat: !!this.srv.dangTat, dang_mo: !!this.dangMo, giu: this.lyDoGiu(), ban_cu: this.banCu.tt, cap_nhat: this.cn };
  }

  /** GET. Trả về true khi đã trả lời. */
  async xem(url, res, json) {
    if (url === '/api/cua-so') { this.dem.noi(res, this.dau); return true; }
    if (url === '/api/song') { this.dem.vang = gioThuc(); return false; } // có người đang mở lại app: đừng tắt lúc này
    if (url === '/api/mo-app') { json(this.trangThai()); return true; }
    if (url === '/api/loi-tat') { try { json(await this.loiTat.xem()); } catch (e) { console.error('Xem lối tắt lỗi:', e.message); json({ duoc: true, nen: null, start: null }); } return true; }
    return false;
  }

  /** POST, thân đã đọc xong. Trả về true khi đã trả lời. */
  async lam(url, d, json) {
    // Đang thay chương trình claude thì việc cần tới Claude phải chờ, không thì hỏng giữa chừng.
    if (this.cn.chay && (url === '/api/viec' || url === '/api/tu-tao/goi-y' || /^\/api\/viec\/[a-z0-9]+\/(sua|lam-lai)$/.test(url))) throw new SaiYeuCau('App đang cập nhật Claude Code. Chờ khoảng một phút rồi bấm lại, những gì bạn đã gõ vẫn còn.');
    if (url === '/api/tat') {
      const giu = this.lyDoGiu();
      if (giu && d.chac !== true) { json({ loi: `${giu} Bấm Tắt app rồi xác nhận nếu vẫn muốn tắt.`, dang_lam: true }, 409); return true; }
      this.srv.dangTat = true; json(null); this.dem.phat('event: tat\ndata: {}\n\n'); setTimeout(() => this.srv.tat?.(), 200); return true;
    }
    if (url === '/api/mo-app/kiem') { await this.kiem(); json(null); return true; }
    if (url === '/api/mo-app/nho') { this.ghiNho({ ...(d.an_chao === true && { an_chao: true }), ...(d.da_hoi_loi_tat === true && { da_hoi_loi_tat: true }), ...(typeof d.loi_ke === 'string' && { loi_ke: d.loi_ke.slice(0, 6000) }) }); json(null); return true; }
    if (url === '/api/loi-tat') { const r = await this.loiTat.tao({ nen: d.nen === true, start: d.start === true }); this.ghiNho({ da_hoi_loi_tat: true }); json(r); return true; }
    if (url === '/api/loi-tat/go') { json(await this.loiTat.go()); return true; }
    if (url === '/api/claude/cap-nhat') {
      if (this.cn.chay) throw new SaiYeuCau('App đang cập nhật Claude Code rồi. Chờ khoảng một phút.');
      if (this.dangLam() || this.xuong.dang.goi_y) throw new SaiYeuCau('Claude đang có việc. Chờ làm xong phim, hoặc hủy phim đang làm, rồi bấm Cập nhật.');
      this.cn = { chay: true, kq: null };
      this.lamCapNhat().catch((e) => { console.error('Cập nhật Claude lỗi:', e); return { tot: false, chu: 'Chưa cập nhật được. Tắt app, mở lại rồi bấm Cập nhật lần nữa.' }; })
        .then(async (kq) => { this.hang.help = null; this.xuong.help = null; await this.kiem(); this.cn = { chay: false, kq }; }); // cờ của bản mới có thể khác nên hỏi lại
      json(null, 202); return true;
    }
    if (url === '/api/ban-cu/tim') { json({ ds: await this.tim() }); return true; }
    if (url === '/api/ban-cu/chon') {
      if (this.dangChon) throw new SaiYeuCau('Hộp chọn thư mục đang mở. Tìm nó trên thanh tác vụ hoặc phía sau các cửa sổ khác.');
      this.dangChon = this.chon(); try { json({ thu_muc: await this.dangChon }); } finally { this.dangChon = null; } return true;
    }
    if (url === '/api/ban-cu/xem') { json(await this.banCu.xem(d.thu_muc)); return true; }
    if (url === '/api/ban-cu/lay') { await this.banCu.batDau(d.thu_muc); json(null, 202); return true; }
    if (url === '/api/ban-cu/dung') { this.banCu.dung(); json(null); return true; }
    return false;
  }
}
