// Trang Cài đặt: máy còn thiếu gì, cài và đăng nhập, model, cách vẽ, thông báo. Hàm lamBuoc dùng chung cho khung chào ở trang Làm phim.
import { api } from './api.js';
import { $, bao, congTac, el, ic, lam, nho, nut, oDoan } from './chung.js';
import { KHO, TT, conThieu, lenh, chuCai } from './trang_thai.js';
import { S } from './lam_phim.js';
import { MO, capPhanApp, dungPhanApp } from './mo_app.js';
import { oModel, oSoLuong } from './tuy_chon.js';
import { phanCongCu } from './cong_cu.js';
import { phanCard, roiCard } from './card.js';

export const TEN = 'Cài đặt';
let khung = null, khoa = '', hoiLai = null, nhipApp = null;

/** Mở cửa sổ cài hoặc đăng nhập Claude rồi tự xem lại mỗi 8 giây, tối đa 15 phút, để người dùng không phải bấm Kiểm tra lại. */
export async function lamBuoc(b) {
  if (b.viec === 'bo') { await lam(() => lenh(() => api.caiDat())); location.hash = '#cai-dat'; return; }
  await lam(async () => {
    try { await api.moClaude(b.viec); } catch (e) { location.hash = '#cai-dat'; throw e; }
    bao(b.viec === 'cai' ? 'Làm theo cửa sổ vừa mở. Cài xong app tự nhận ra.' : 'Đăng nhập ở cửa sổ vừa mở. Xong app tự nhận ra.'); clearInterval(hoiLai); const het = Date.now() + 900e3;
    hoiLai = setInterval(async () => { const c = TT.moi_truong?.muc?.find((m) => m.ma === 'claude'); if (c?.tot || Date.now() > het) { clearInterval(hoiLai); if (c?.tot) bao('Claude đã sẵn sàng'); return; } if (!TT.dang_kiem) await lenh(() => api.kiemMay()).catch(() => {}); }, 8000);
  });
}

export function dung(k, muc) {
  khung = k; khoa = '';
  k.append(el('div', { class: 'trang cd' }, el('div', { class: 'tren' }, el('h1', { tabindex: -1 }, 'Cài đặt')), el('div', { id: 'cd-may' }), el('section', {}, el('h2', {}, 'Làm phim'), oModel(S.model, (m) => { S.model = m; nho.ghi('nhap', { ...(nho.doc('nhap') ?? {}), model: m }); bao('Phim sau sẽ dùng lựa chọn này'); }), el('div', { id: 'cd-so' })), el('section', { id: 'cd-ve' }), phanCard(), phanCongCu(),
    el('section', {}, el('h2', {}, 'Thông báo'), congTac('Báo trên máy khi phim xong', 'Kể cả lúc bạn đang ở cửa sổ khác', nho.doc('bao-may') === true && globalThis.Notification?.permission === 'granted', async (c) => { if (c) { const p = await globalThis.Notification?.requestPermission?.(); if (p !== 'granted') { $('#bao-may').checked = false; return bao('Trình duyệt đang chặn thông báo. Bấm biểu tượng ổ khóa cạnh địa chỉ để cho phép.', { xau: true }); } } nho.ghi('bao-may', c); }, { id: 'bao-may' })),
    el('section', {}, el('h2', {}, 'Nơi cất phim'), nut('Mở thư mục phim', () => lam(() => api.moThuMuc()), { kieu: 'can-mang', hinh: 'muc' })), dungPhanApp(),
    el('section', {}, el('h2', {}, 'Cần giúp đỡ?'), el('p', { class: 'mo' }, 'Lưu tệp hỗ trợ về máy rồi tự gửi cho người đang giúp bạn. Trong tệp có thông tin máy và nhật ký lỗi, không có lời kể, tên phim, tên người dùng. App không tự gửi đi đâu.'), nut('Lưu tệp hỗ trợ', (e) => luuHoTro(e.currentTarget), { kieu: 'can-mang', hinh: 'xuat' }), el('p', { class: 'mo nho cach' }, KHO.phien_ban.chu))));
  capNhat(); nhipApp = setInterval(capPhanApp, 1500);
  const m = muc === 'ban-cu' && $('#ban-cu'); if (m) setTimeout(() => { m.scrollIntoView({ block: 'start' }); $('h2', m).focus({ preventScroll: true }); });
}
/** Gom xong mới lưu về máy, để lúc chờ nút nói rõ đang làm và có lỗi thì báo được. */
const luuHoTro = (n) => lam(async () => {
  const chu = n.lastChild; chu.textContent = 'Đang gom tệp'; n.setAttribute('aria-busy', 'true');
  try { const { ten, blob } = await api.hoTro(), u = URL.createObjectURL(blob), a = el('a', { href: u, download: ten, hidden: true }); document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(u), 60e3); bao('Đã lưu tệp hỗ trợ, xem trong thư mục Tải xuống'); } finally { chu.textContent = 'Lưu tệp hỗ trợ'; n.removeAttribute('aria-busy'); }
}, n);
export function roi() { khung = null; roiCard(); clearInterval(nhipApp); }

const TEN_DE = { node: 'Phần chạy app', claude: 'Claude Code', python: 'Bộ chạy hình', goi: 'Bộ dựng hình 3D', ffmpeg: 'Bộ ghép phim' };
const dongXong = (m) => el('li', {}, ic('v'), TEN_DE[m.ma] ?? m.ten, el('span', {}, m.chu));
export function chepLenh(l) { return el('div', { class: 'lenh' }, el('code', {}, l), nut('Chép', async () => { try { await navigator.clipboard.writeText(l); bao('Đã chép lệnh'); } catch { bao('Không chép được. Bôi đen dòng lệnh rồi bấm Ctrl + C.', { xau: true }); } }, { hinh: 'cop' })); }
const cachLam = (m) => m.cachLam && el('details', {}, el('summary', {}, 'Tự làm bằng tay'), el('p', {}, m.cachLam.buoc), m.cachLam.lenh && chepLenh(m.cachLam.lenh), m.cachLam.link && el('p', {}, el('a', { href: m.cachLam.link, target: '_blank', rel: 'noreferrer' }, 'Mở trang tải')));

export function capNhat(loai) {
  if (!khung || loai === 'kho') return; if (TT.so_luong && !$('#cd-luong')) $('#cd-so').append(oSoLuong(TT.so_luong, (n) => lam(async () => { await lenh(() => api.soLuong(n)); bao('Dùng từ phim dài kế tiếp'); }))); const mt = TT.moi_truong, c = TT.cai, k = JSON.stringify([mt, c.chay, c.loi, TT.dang_kiem, c.tien_do?.buoc, c.tien_do?.phan != null]);
  const tk = $('#cd-tien .thanh'); if (tk && c.tien_do?.phan != null) { tk.style.setProperty('--p', c.tien_do.phan * 100); tk.setAttribute('aria-valuenow', Math.round(c.tien_do.phan * 100)); } const pt = $('#cd-pt'); if (pt && c.chay) pt.textContent = chuCai(c.tien_do);
  if (k === khoa) return; khoa = k; const o = $('#cd-may');
  if (!mt) { o.replaceChildren(el('section', {}, el('h2', {}, 'Đang xem máy đã đủ chưa'), el('div', { class: 'go' }))); return; }
  const thieu = conThieu(), claude = thieu.find((m) => m.ma === 'claude'), khac = thieu.filter((m) => m.ma !== 'claude'), tuCai = khac.filter((m) => m.tuCai), tay = khac.filter((m) => !m.tuCai), xong = mt.muc.filter((m) => m.tot && m.ma !== 'may_ve'), so = (claude ? 1 : 0) + (tuCai.length ? 1 : 0) + tay.length;
  const kiem = nut(TT.dang_kiem ? 'Đang kiểm tra' : 'Kiểm tra lại', () => lam(() => lenh(() => api.kiemTra())), { hinh: 'lai', disabled: TT.dang_kiem, kieu: 'can-mang' });
  const card = mt.card && el('li', { class: mt.phan_mem ? 'nhe' : '' }, ic(mt.phan_mem ? 'canh_bao' : 'v'), 'Card đồ họa', el('span', {}, mt.phan_mem ? 'Chưa dùng được, đang vẽ bằng bộ xử lý' : `${mt.card}, vẽ nhanh`));
  const giong = TT.giong && !mt.muc.some((m) => m.ma === 'giong' && m.tot) && el('li', { class: TT.giong.co ? '' : 'nhe' }, ic(TT.giong.co ? 'v' : 'canh_bao'), 'Giọng đọc tiếng Việt', el('span', {}, TT.giong.co ? 'Dùng được' : TT.giong.ly_do));
  const hang = (ten, chu, ...nuts) => el('div', { class: 'viec-can' }, el('div', {}, el('b', {}, ten), el('p', {}, chu), nuts.slice(1)), nuts[0]);
  o.replaceChildren(...[c.chay && el('section', { id: 'cd-tien' }, el('h2', {}, 'Đang cài'), el('p', {}, c.tien_do?.buoc ?? 'Đang chuẩn bị'), c.tien_do?.phan != null ? el('div', { class: 'thanh', role: 'progressbar', 'aria-label': 'Tiến độ cài', 'aria-valuemin': 0, 'aria-valuemax': 100, style: { '--p': c.tien_do.phan * 100 } }, el('i')) : el('div', { class: 'go' }), el('p', { class: 'nho', id: 'cd-pt' }, chuCai(c.tien_do)), el('p', { class: 'mo nho' }, MO?.chay_an ? 'Đừng tắt app trong lúc cài.' : 'Đừng đóng cửa sổ đen của app trong lúc cài.')),
    c.loi && !c.chay && el('p', { class: 'loi-khoi', role: 'alert' }, c.loi.split('\n')[0], c.loi.includes('\n') && el('details', {}, el('summary', {}, 'Chi tiết để gửi người hỗ trợ'), el('p', { class: 'dan nho' }, c.loi.split('\n').slice(1).join('\n')))),
    so > 0 && !(c.chay && so === 1 && tuCai.length) && el('section', {}, el('h2', {}, `Còn ${so} việc cần bạn làm`), claude && hang('Claude Code', claude.chu, claude.nut && nut(claude.nut.chu, () => lamBuoc({ viec: claude.nut.viec }), { kieu: 'chinh can-mang' }), cachLam(claude)), tuCai.length > 0 && !c.chay && hang('Bộ dựng hình', `Còn thiếu ${tuCai.length} phần. Bấm nút, app tự tải nốt, khoảng 250 đến 450 MB, chỉ một lần.`, nut('Cài phần còn thiếu', () => lamBuoc({ viec: 'bo' }), { kieu: 'chinh can-mang' }), tuCai.map(cachLam)), tay.map((m) => hang(m.ten, m.chu, null, cachLam(m)))),
    el('section', {}, el('div', { class: 'cd-dau' }, el('h2', {}, mt.loi ?? (so ? 'Phần đã xong' : 'Máy đã sẵn sàng')), kiem), el('ul', {}, xong.map(dongXong), card, giong))].filter(Boolean));
  const mv = mt.muc.find((m) => m.ma === 'may_ve');
  $('#cd-ve').replaceChildren(el('fieldset', {}, el('legend', {}, el('h2', {}, 'Cách vẽ')), oDoan('cachve', [['nhanh', 'Nhanh, dùng card đồ họa'], ['ky', 'Chi tiết, rất chậm']], mt.kieu_ve === 'ky' ? 'ky' : 'nhanh', (kv) => lam(async () => { await lenh(() => api.kieuVe(kv)); bao(kv === 'ky' ? 'Phim sau vẽ chi tiết, lâu hơn nhiều' : 'Phim sau vẽ nhanh'); }))), el('p', { class: 'mo nho cach' }, mt.kieu_ve !== 'ky' && mt.ve_nhanh === false ? mv?.chu : 'Vẽ chi tiết lâu gấp nhiều lần và không có khói lửa, biểu tượng nổi.'));
}
