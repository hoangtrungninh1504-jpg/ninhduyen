// Lớp duy nhất gọi máy chủ. Trang không tự fetch, không tự ghép đường dẫn /api hay ảnh.
export class LoiMang extends Error {}

/** Tên tệp để gửi trong đầu thư; tên có chữ hỏng thì chữa trước, không thì trình duyệt báo lỗi. */
const tenDau = (tep) => encodeURIComponent([...(tep.name.normalize('NFC').toWellFormed?.() ?? tep.name)].slice(-120).join(''));

class Api {
  async goi(duong, than, tinHieu) {
    let r;
    try { r = await fetch(duong, than === undefined ? { signal: tinHieu } : { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(than), signal: tinHieu }); }
    catch (e) { if (e.name === 'AbortError') throw e; throw new LoiMang('App đã dừng. Mở lại tệp NTVRenderVideoGame rồi thử lại.'); }
    const d = await r.json().catch(() => ({}));
    if (!r.ok) throw Object.assign(new Error(d.loi ?? 'App gặp lỗi. Bấm lại một lần nữa.'), { ma: r.status });
    return d;
  }
  /** Gửi nguyên tệp, có tiến độ 0..1. dau: các đầu thư thêm. */
  guiTep(duong, tep, dau, baoPhan) {
    return new Promise((ok, hong) => {
      const q = new XMLHttpRequest(); q.open('POST', duong); q.responseType = 'json'; q.setRequestHeader('content-type', 'application/octet-stream');
      for (const [k, v] of Object.entries(dau)) q.setRequestHeader(k, v);
      q.upload.onprogress = (e) => e.lengthComputable && baoPhan?.(e.loaded / e.total);
      q.onerror = () => hong(new LoiMang('Không gửi được tệp. App có thể đã dừng, hoặc tệp quá nặng.'));
      q.onload = () => (q.status < 300 ? ok(q.response ?? {}) : hong(new Error(q.response?.loi ?? 'Không thêm được tệp này.'))); q.send(tep);
    });
  }

  /* Trạng thái và kho */
  /** Phim đã xong nằm trong thuVien(), để máy có hàng trăm phim không phải gửi lại cả danh sách mỗi giây. */
  trangThai() { return this.goi('/api/trang-thai?nhe=1'); }
  thuVien() { return this.goi('/api/thu-vien'); }
  kho() { return this.goi('/api/kho'); }
  khoTn() { return this.goi('/api/kho-tn'); }

  /** Số chương phim dài Claude viết cùng lúc, 1 đến 5. */
  soLuong(so) { return this.goi('/api/so-luong', { so }); }

  /* Phim */
  taoPhim(d) { return this.goi('/api/viec', d); }
  giuBanDau(id) { return this.goi(`/api/viec/${id}/giu-ban-dau`, {}); }   // dừng chỉnh, lấy bản xem trước làm phim
  huy(id) { return this.goi(`/api/viec/${id}/huy`, {}); }
  lamLai(id) { return this.goi(`/api/viec/${id}/lam-lai`, {}); }
  veLai(id) { return this.goi(`/api/viec/${id}/ve-lai`, {}); }
  doiTenPhim(id, ten) { return this.goi(`/api/viec/${id}/doi-ten`, { ten }); }
  suaPhim(id, d) { return this.goi(`/api/viec/${id}/sua`, d); }
  xuat(id, chat_luong, ti_le) { return this.goi(`/api/viec/${id}/ban-dep`, { chat_luong, ti_le }); }
  vePhim(id) { return this.goi(`/api/viec/${id}/ve`, {}); }
  datBia(id, giay) { return this.goi(`/api/viec/${id}/bia`, { giay }); }
  hoanThien(id, d) { return this.goi(`/api/viec/${id}/hoan-thien`, d); }
  phanCanh(id) { return this.goi(`/api/viec/${id}/phan-canh`); }
  danY(id) { return this.goi(`/api/viec/${id}/dan-y`); }          // các chương của phim dài
  kichBan(id) { return this.goi(`/api/viec/${id}/kich-ban`); }

  /* Thư viện: bỏ vào thùng rác thì lấy lại được, xoaHanPhim thì không */
  boPhim(ids, ca_nhom) { return this.goi('/api/thu-vien/bo', { ids, ca_nhom }); }
  layLaiPhim(ids, hoan_tac) { return this.goi('/api/thu-vien/khoi-phuc', { ids, hoan_tac }); }
  xoaHanPhim(ids) { return this.goi('/api/thu-vien/xoa-han', { ids }); }
  sao(ids, sao) { return this.goi('/api/thu-vien/sao', { ids, sao }); }
  ghep(d) { return this.goi('/api/thu-vien/ghep', d); }

  /* Kho tài nguyên */
  tnXoa(ma) { return this.goi('/api/kho-tn/xoa', { ma }); }
  tnKhoiPhuc(ma) { return this.goi('/api/kho-tn/khoi-phuc', { ma }); }
  tnXoaHan(ma) { return this.goi('/api/kho-tn/xoa-han', { ma }); }
  tnXuat(ma) { return this.goi('/api/kho-tn/xuat', { ma }); }
  tnSua(ma, d) { return this.goi(`/api/kho-tn/${ma}/sua`, d); }
  /** vanThem: số thứ tự các món trùng vẫn muốn thêm. */
  tnNhap(tep, p, vanThem) { return this.guiTep('/api/kho-tn/nhap', tep, { 'x-ten-tep': tenDau(tep), ...(vanThem ? { 'x-van-them': vanThem.join() } : {}) }, p); }
  /* Tự tạo nhân vật, bối cảnh; tạo âm. viec: xem | goi-y | luu */
  /** Tệp 3D để tạo nhân vật -> { mo_hinh, anh, tam_giac }. */
  async moHinh(f, th) { const r = await fetch('/api/tu-tao/mo-hinh', { method: 'POST', headers: { 'content-type': 'application/octet-stream', 'x-ten-tep': encodeURIComponent(f.name) }, body: f, signal: th }), j = await r.json().catch(() => null); if (!r.ok) throw new Error(j?.loi ?? 'Chưa gửi được tệp. Thử lại lần nữa.'); return j; }
  /** Thư mục phong cách: { ten, ta, ma? } để lưu, { xoa: ma }, { chuyen: mã món hay danh sách mã, vao: mã thư mục hoặc '' }. */
  phongCach(d) { return this.goi('/api/tu-tao/phong-cach', d); }
  tuTao(viec, d, th) { return this.goi(`/api/tu-tao/${viec}`, d, th); }
  amThanh(viec, d, th) { return this.goi(`/api/am-thanh/${viec}`, d, th); }
  amGoiTen(ke, th) { return this.goi('/api/am-thanh/goi-ten', { ke }, th); }
  amSua(ma, d) { return this.goi(`/api/am-thanh/${ma}/sua`, d); }
  amNhap(tep, loai, p) { return this.guiTep('/api/am-thanh/nhap', tep, { 'x-ten': tenDau(tep), ...(loai ? { 'x-loai': loai } : {}) }, p); }
  logo(d) { return this.goi('/api/logo', d); }

  /* Máy */
  kiemTra() { return this.goi('/api/kiem-tra', {}); }
  caiDat() { return this.goi('/api/cai-dat', {}); }
  taiGiongAnh() { return this.goi('/api/cai-dat', { phan: 'giong_anh' }); }
  kieuVe(kieu) { return this.goi('/api/kieu-ve', { kieu }); }
  moClaude(viec) { return this.goi(`/api/claude/${viec}`, {}); }
  capNhatClaude() { return this.goi('/api/claude/cap-nhat', {}); }

  /* Mở, tắt app, lối tắt, phim của bản cũ */
  moApp() { return this.goi('/api/mo-app'); }
  kiemMay() { return this.goi('/api/mo-app/kiem', {}); }          // chờ xem máy xong mới trả lời
  async nhoApp(d) { const r = await fetch('/api/mo-app/nho', { method: 'POST', keepalive: true, headers: { 'content-type': 'application/json' }, body: JSON.stringify(d) }); if (!r.ok) throw new Error('Chưa ghi nhớ được. Bấm lại một lần nữa.'); } // gửi được cả lúc trang đang đóng
  tatApp(chac) { return this.goi('/api/tat', { chac }); }
  xemLoiTat() { return this.goi('/api/loi-tat'); }
  taoLoiTat(d) { return this.goi('/api/loi-tat', d); }
  goLoiTat() { return this.goi('/api/loi-tat/go', {}); }
  banCu(viec, d = {}) { return this.goi(`/api/ban-cu/${viec}`, d); }   // tim | chon | xem | lay | dung
  /** Tệp hỗ trợ: { ten, blob }. Máy nhiều phim phải gom vài giây. */
  async hoTro() {
    let r; try { r = await fetch('/api/ho-tro'); if (r.ok) return { ten: /filename="([^"]+)"/.exec(r.headers.get('content-disposition') ?? '')?.[1] ?? 'ntv-ho-tro.txt', blob: await r.blob() }; } catch { throw new LoiMang('App đã dừng. Mở lại tệp NTVRenderVideoGame rồi thử lại.'); }
    throw new Error((await r.json().catch(() => ({}))).loi ?? 'Chưa gom được tệp hỗ trợ. Bấm lại một lần nữa.');
  }
  moThuMuc(id) { return this.goi('/api/mo-thu-muc', id ? { id } : {}); }

  /* Đường dẫn ảnh, phim, tiếng */
  uBia(v) { return `/api/viec/${v.id}/bia?l=${v.bia_luc ?? v.xong_luc ?? 0}`; }
  uPhim(v) { return `/api/viec/${v.id}/phim?l=${v.phim_luc ?? v.xong_luc ?? 0}`; }
  uTai(v, gi = 'tai') { return `/api/viec/${v.id}/${gi}`; }        // tai | tai-bia | srt
  uCu(v, i, luc = 0) { return `/api/viec/${v.id}/cu/${String(i + 1).padStart(2, '0')}?l=${luc}`; }
  uXemNay(v) { return `/api/viec/${v.id}/xem-nay?l=${v.xem_nay?.luc ?? 0}`; }   // ảnh Claude đang soi
  uBanDau(v) { return `/api/viec/${v.id}/ban-dau?l=${v.ban_dau?.luc ?? 0}`; }   // phim của bản xem trước
  uKhungNay(v) { return `/api/viec/${v.id}/khung-nay?k=${v.khung ?? 0}`; }
  uAm(x) { return x.tieng ?? `/am/${x.ma}.wav?l=${x.luc ?? 0}`; }
  uAnhThu(k) { return `/anh-thu/${k}.png`; }
  uAmThu(k) { return `/am-thu/${k}.wav`; }
  uLogo(l) { return `/logo-rieng.png?l=${l?.luc ?? 0}`; }
}
export const api = new Api();
