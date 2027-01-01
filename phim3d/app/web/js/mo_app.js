// Mở và tắt app, giữ lời kể trên máy, lối tắt, cập nhật Claude Code, lấy phim từ bản cũ. Các phần cài đặt ở đây được trang Cài đặt gọi vào.
import { api } from './api.js';
import { $, bao, congTac, el, hoi, lam, nut, truong } from './chung.js';
import { DANG, TT, phat, taiKho, tenPhim, thoiHoi } from './trang_thai.js';
import { nhanKe } from './lam_phim.js';
import { chepLenh } from './cai_dat.js';

/** Trạng thái mở app của máy chủ: chao, hoi_loi_tat, win, chay_an, giu, ban_cu, cap_nhat. null khi chưa hỏi xong. */
export let MO = null;
const layMo = async () => { try { MO = await api.moApp(); } catch { /* trang_thai.js đã báo mất kết nối */ } };

/* ── Cửa sổ đang mở: giữ một luồng nối dài để app chạy ẩn biết lúc nào không còn ai dùng ── */
const luong = new EventSource('/api/cua-so');
function hienDaTat() {
  if (luong.readyState === EventSource.CLOSED) return; // lệnh tắt và tin của máy chủ cùng gọi tới đây
  luong.close(); thoiHoi(); for (const d of document.querySelectorAll('dialog[open]')) d.close();
  document.body.replaceChildren(el('main', { class: 'da-tat', role: 'alert' }, el('img', { src: 'logo.png', alt: '', width: 72, height: 72 }), el('h1', {}, 'App đã tắt'), el('p', { class: 'mo' }, 'Bạn có thể đóng cửa sổ này. Muốn dùng lại thì mở lối tắt hoặc tệp NTVRenderVideoGame.')));
  close(); // chỉ có tác dụng với cửa sổ do app mở
}
luong.addEventListener('tat', hienDaTat);

export async function hoiTat() {
  await layMo(); const ds = TT.viec.filter((v) => DANG.has(v.trang_thai));
  const chu = ds.length ? `${ds.length === 1 ? `Phim “${tenPhim(ds[0])}”` : `${ds.length} phim`} chưa làm xong. Tắt bây giờ thì phim dừng lại, lần sau mở app bấm Làm tiếp.` : MO?.giu ? `${MO.giu} Tắt bây giờ thì việc đó bị dừng giữa chừng.` : 'Phim và lời kể đang viết vẫn được giữ.';
  hoi({ ten: ds.length ? 'Đang làm phim, vẫn tắt app?' : 'Tắt app?', than: [el('p', {}, chu), ds.length > 0 && MO?.chay_an && el('p', { class: 'mo cach' }, 'Muốn phim làm xong thì chỉ cần đóng cửa sổ này. App làm nốt rồi tự tắt.')], nut: 'Tắt app', dong: 'Dùng tiếp', xau: true, lam: async () => { await api.tatApp(true); hienDaTat(); } });
}

/* ── Lời kể đang viết: lưu cả trên máy, vì lần sau app có thể mở ở cổng khác hay trình duyệt khác ── */
export const nhoKe = (ke) => { if (!MO || MO.loi_ke === ke) return; MO.loi_ke = ke; api.nhoApp({ loi_ke: ke }).catch(() => { MO.loi_ke = null; }); };
layMo().then(() => { if (MO?.loi_ke) nhanKe(MO.loi_ke); phat('trang-thai'); });
export const thoiChao = () => lam(async () => { await api.nhoApp({ an_chao: true }); MO.chao = false; phat('trang-thai'); });

/* ── Lối tắt (Windows) ── */
export function hoiLoiTat() {
  const x = { nen: true, start: true };
  hoi({ ten: 'Tạo lối tắt mở app?', than: [el('p', { class: 'mo' }, 'Lần sau bấm đúp vào biểu tượng NTV là mở được app, không phải tìm lại thư mục.'), congTac('Trên màn hình nền', '', true, (c) => { x.nen = c; }), congTac('Trong menu Start', '', true, (c) => { x.start = c; })], nut: 'Tạo lối tắt', lam: async () => {
    if (!x.nen && !x.start) throw new Error('Chọn ít nhất một chỗ.'); veLoiTat(await api.taoLoiTat(x)); await layMo(); phat('trang-thai'); bao('Đã tạo lối tắt');
  } });
}
function veLoiTat(r) {
  const o = $('#cd-loi-tat'); if (!o) return; o.hidden = !r.duoc; if (!r.duoc) return;
  const co = [r.nen === 'day' && 'màn hình nền', r.start === 'day' && 'menu Start'].filter(Boolean), cu = r.nen === 'ban_khac' || r.start === 'ban_khac';
  o.replaceChildren(el('h2', {}, 'Lối tắt'), el('p', { class: 'mo' }, `${co.length ? `Đã có lối tắt trên ${co.join(' và ')}.` : 'Chưa có lối tắt mở bản này.'}${cu ? ' Lối tắt đang có mở một bản khác; tạo lại để nó mở bản này.' : ''} Chuyển thư mục app đi chỗ khác thì tạo lại.`),
    el('div', { class: 'nut-hang' }, nut(co.length || cu ? 'Tạo lại lối tắt' : 'Tạo lối tắt', hoiLoiTat, { kieu: 'can-mang' }), ...(co.length ? [nut('Gỡ lối tắt', () => lam(async () => { veLoiTat(await api.goLoiTat()); bao('Đã gỡ lối tắt'); }), { kieu: 'xau can-mang' })] : [])));
}

/* ── Cập nhật Claude Code ── */
let khoaCn = '';
function veCapNhat() {
  const o = $('#cd-cn'), c = MO.cap_nhat, k = JSON.stringify(c); if (k === khoaCn) return; khoaCn = k;
  o.replaceChildren(el('h2', {}, 'Cập nhật Claude Code'), el('p', { class: 'mo' }, 'Bản mới viết cảnh tốt hơn và có thêm loại Claude để chọn. Không ảnh hưởng tới phim đã làm.'),
    nut(c.chay ? 'Đang cập nhật' : 'Cập nhật', () => lam(async () => { await api.capNhatClaude(); await capPhanApp(); }), { kieu: 'can-mang', disabled: c.chay }),
    el('div', { role: 'status' }, c.chay ? [el('div', { class: 'go' }), el('p', { class: 'mo nho' }, 'Đang tải và cài bản mới, thường mất một hai phút.')] : c.kq && el('p', { class: c.kq.tot ? 'cach' : 'loi-khoi cach' }, c.kq.chu), c.kq?.lenh && chepLenh(c.kq.lenh)));
}

/* ── Lấy phim từ bản cũ ── */
let khoaCu = '', dangLay = false;
function dungBanCu() {
  const o = el('input', { class: 'o', type: 'text', maxlength: 1000, placeholder: 'Ví dụ: D:\\NTV cũ', onkeydown: (e) => { if (e.key === 'Enter') { e.preventDefault(); nLay.click(); } } }), loi = el('p', { class: 'loi', role: 'alert', hidden: true }), ds = el('ul', { class: 'cu-ds' });
  const baoLoi = (t) => { loi.textContent = t; loi.hidden = false; };
  const viec = async (n, chu, f) => { const cu = n.textContent; loi.hidden = true; n.disabled = true; n.textContent = chu; try { await f(); } catch (e) { baoLoi(e.message); } finally { n.disabled = false; n.textContent = cu; } };
  const xem = async (thu_muc) => {
    const r = await api.banCu('xem', { thu_muc }), co = [r.phim && `${r.phim} phim`, r.mon && `${r.mon} nhân vật, bối cảnh tự tạo`, r.cover && `${r.cover} video mẫu ở mục Cover`, r.cong_thuc && `${r.cong_thuc} công thức cover`, r.logo && 'logo của bạn', r.tep_kho && `${r.tep_kho} tệp trong kho đi kèm`].filter(Boolean), san = r.da_co.phim + r.da_co.mon + r.da_co.cover;
    if (!co.length) return baoLoi(r.hong ? `${r.hong} mục trong bản cũ không đọc được nên không lấy được. Hãy giữ lại bản cũ.` : san ? 'Bản này đã có đủ phim và món tự tạo của bản cũ, không cần lấy nữa.' : 'Bản cũ chưa có phim hay món tự tạo nào để lấy.');
    if (!r.du_cho) baoLoi(`Ổ đĩa có thể không đủ chỗ: cần khoảng ${r.nang}, đang trống ${r.trong}. Dọn bớt ổ đĩa rồi bấm lại. Nếu lần trước đã lấy dở thì cứ bấm Lấy phim.`);
    hoi({ ten: 'Lấy phim từ bản cũ?', than: [el('p', {}, `Sẽ chép ${co.join(', ')} (${r.nang}) từ:`), el('p', { class: 'dan' }, r.thu_muc), el('p', { class: 'mo cach' }, `${san ? `${san} mục đã có sẵn thì giữ nguyên. ` : ''}Bản cũ không bị xóa hay sửa gì.`), r.hong > 0 && el('p', { class: 'loi' }, `${r.hong} mục không đọc được sẽ bị bỏ qua. Hãy giữ lại bản cũ.`)], nut: 'Lấy phim', lam: async () => { await api.banCu('lay', { thu_muc: r.thu_muc }); dangLay = true; loi.hidden = true; await capPhanApp(); } });
  };
  const nTim = nut('Tự tìm bản cũ', () => viec(nTim, 'Đang tìm', async () => {
    const r = await api.banCu('tim'); if (!r.ds.length) throw new Error(MO?.win ? 'Không tự tìm thấy bản cũ. Bấm Chọn thư mục, hoặc dán đường dẫn vào ô.' : 'Không tự tìm thấy bản cũ. Dán đường dẫn thư mục của bản cũ vào ô.');
    ds.replaceChildren(...r.ds.map((x) => el('li', { class: 'viec-can' }, el('div', {}, el('b', { class: 'dan' }, x.thu_muc), el('p', {}, `${x.phim} phim, ${x.mon} món tự tạo${x.cover ? `, ${x.cover} video mẫu Cover` : ''}`)), nut('Lấy từ đây', () => viec(nLay, 'Đang xem', () => xem(x.thu_muc))))));
  }), { kieu: 'can-mang' });
  const nChon = nut('Chọn thư mục', () => viec(nChon, 'Đang mở hộp chọn', async () => { const { thu_muc } = await api.banCu('chon'); if (thu_muc) { o.value = thu_muc; await xem(thu_muc); } }), { kieu: 'can-mang' }), nLay = nut('Lấy phim', () => viec(nLay, 'Đang xem', () => xem(o.value)), { kieu: 'chinh can-mang' });
  return el('section', { id: 'ban-cu' }, el('h2', { tabindex: -1 }, 'Lấy phim từ bản cũ'), el('p', { class: 'mo' }, 'Vừa đổi sang bản app mới? App chép phim, nhân vật và bối cảnh tự tạo từ thư mục bản cũ sang. Không xóa, không ghi đè gì.'), el('div', { class: 'nut-hang cach' }, nTim, MO?.win && nChon), ds, el('div', { class: 'cu-o' }, truong('Hoặc dán đường dẫn thư mục của bản cũ', o), nLay), loi, el('div', { id: 'cu-tien', role: 'status' }));
}
function veBanCu() {
  const b = MO.ban_cu, k = JSON.stringify(b);
  if (dangLay && !b.chay) { lam(taiKho); if (b.xong) bao(b.loi || b.xong.dung || b.xong.hong ? 'Chưa lấy được hết phim, xem chi tiết trong Cài đặt.' : 'Đã lấy xong, xem trong Thư viện.', { xau: !!b.loi }); } dangLay = b.chay;
  if (k === khoaCu) return; khoaCu = k; for (const n of document.querySelectorAll('#ban-cu .nut')) n.disabled = b.chay;
  $('#cu-tien').replaceChildren(...(b.chay ? [el('p', {}, b.buoc), b.phan == null ? el('div', { class: 'go' }) : el('div', { class: 'thanh', role: 'progressbar', 'aria-label': 'Tiến độ lấy phim', 'aria-valuemin': 0, 'aria-valuemax': 100, 'aria-valuenow': Math.round(b.phan * 100), style: { '--p': b.phan * 100 } }, el('i')), el('p', { class: 'mo nho' }, b.chu ?? ''), nut('Dừng', () => lam(() => api.banCu('dung')), { disabled: b.buoc === 'Đang dừng' })] : [b.loi && el('p', { class: 'loi-khoi' }, b.loi), b.xong && el('p', {}, b.chu)].filter(Boolean)));
}

/** Các phần cuối trang Cài đặt. */
export function dungPhanApp() {
  khoaCn = khoaCu = ''; api.xemLoiTat().then(veLoiTat, () => {}); setTimeout(capPhanApp);
  return [el('section', { id: 'cd-cn' }), el('section', { id: 'cd-loi-tat', hidden: true }), dungBanCu(), el('section', {}, el('h2', {}, 'Tắt app'), el('p', { class: 'mo' }, MO?.chay_an ? 'Đóng cửa sổ là đủ: app tự tắt sau khoảng một phút, còn đang làm phim thì làm xong mới tắt. Bấm nút này để tắt ngay.' : 'Dừng mọi việc và tắt app.'), nut('Tắt app', hoiTat, { kieu: 'xau can-mang', hinh: 'tat' }))];
}
export async function capPhanApp() { await layMo(); if (MO && $('#cd-cn')) { veCapNhat(); veBanCu(); } }
