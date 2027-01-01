// Mục Card đồ họa trong Cài đặt: đang vẽ bằng gì, chọn card, đo tốc độ rồi nói bằng số phút.
import { api } from './api.js';
import { $, bao, baoGio, el, ic, lam, lau, nang, nut } from './chung.js';
import { KHO, TT, lenh } from './trang_thai.js';

const goi = (viec, d = {}) => api.goi(`/api/card/${viec}`, d);
let D = null, hen = null, khoa = '', lan = 0;

export function phanCard() { khoa = ''; clearTimeout(hen); setTimeout(hoiCard); return el('section', { id: 'cd-card' }, el('h2', {}, 'Card đồ họa'), el('p', { class: 'mo' }, 'Đang xem máy có card nào')); }
export function roiCard() { clearTimeout(hen); lan++; }
async function hoiCard() {
  clearTimeout(hen); const l = ++lan, cu = D?.viec; let loi = null; try { const r = await api.goi('/api/card'); if (l !== lan) return; D = r; } catch (e) { if (l !== lan) return; loi = e.message; }
  if (cu && D && !D.viec) { await lenh(async () => {}).catch(() => {}); if (l !== lan) return; if (!D.loi) bao(cu.kieu === 'do' ? 'Đã đo xong' : `Phim sau vẽ bằng ${D.chon?.ten ?? 'card trình duyệt tự chọn'}`); } // tên card ở trên trang lấy từ lượt kiểm tra máy
  ve(loi); hen = setTimeout(hoiCard, D?.viec ? 700 : 8000);
}
const phut = (s) => (s < 60 ? 'dưới 1 phút' : s < 5400 ? `khoảng ${Math.round(s / 60)} phút` : `khoảng ${lau(s)}`);

function ve(loi) {
  const o = $('#cd-card'); if (!o) return; const mt = TT.moi_truong, k = JSON.stringify([D, loi, mt?.card, mt?.phan_mem, mt?.kieu_ve]);
  const t = $('#card-thanh'); if (t && D?.viec?.phan != null) { t.style.setProperty('--p', D.viec.phan * 100); t.setAttribute('aria-valuenow', Math.round(D.viec.phan * 100)); } if (k === khoa) return;
  const cauTruc = (s) => JSON.stringify([...JSON.parse(s || '[]')].map((x) => (x?.viec ? { ...x, viec: { ...x.viec, phan: x.viec.phan != null } } : x))); if (khoa && cauTruc(k) === cauTruc(khoa)) { khoa = k; return; } khoa = k; // chỉ tiến độ nhích thì không dựng lại, kẻo mất chỗ đang đứng
  if (!D) return o.replaceChildren(el('h2', {}, 'Card đồ họa'), el('p', { class: 'loi-khoi' }, loi), nut('Thử lại', hoiCard));
  const nay = document.activeElement?.closest?.('#cd-card') && document.activeElement.value, v = D.viec, chon = D.chon?.ma ?? 'tu_dong', ky = mt?.kieu_ve === 'ky';
  const dang = mt?.phan_mem ? 'bộ xử lý' : mt?.card, hang = (ma, ten, ta) => el('li', { class: 'card-o' }, el('label', {}, el('input', { type: 'radio', name: 'card', value: ma, checked: chon === ma, disabled: !!v, class: 'can-mang', onchange: () => lam(async () => { try { await goi('chon', { ma }); } finally { khoa = ''; await hoiCard(); } }) }), el('span', {}, ten, ta && el('small', {}, ta))));
  const c = D.toc, muc = c && Object.entries(KHO.chat_luong).filter(([m]) => c.uoc[m]);
  o.replaceChildren(...[el('h2', {}, 'Card đồ họa'), el('p', {}, ky ? 'Bạn đang chọn cách vẽ chi tiết, lựa chọn ở đây chỉ áp dụng cho cách vẽ nhanh.' : dang ? ['Đang vẽ bằng ', el('b', {}, dang), '.'] : 'Chưa biết trình duyệt vẽ bằng card nào.'),
    mt?.phan_mem && chon !== 'cpu' && el('p', { class: 'loi-khoi cach' }, 'Trình duyệt chưa dùng được card nên vẽ chậm hơn nhiều. Cập nhật trình điều khiển card, rồi bấm Kiểm tra lại ở đầu trang.'), D.chon?.mat && el('p', { class: 'loi-khoi cach' }, `Không thấy ${D.chon.ten} trên máy nữa. App đang để trình duyệt tự chọn.`),
    el('fieldset', { class: 'cach' }, el('legend', { class: 'an' }, 'Vẽ bằng'), el('ul', { class: 'card-ds' }, hang('tu_dong', 'Tự động', 'Trình duyệt tự chọn card mạnh'), D.ds.map((x) => hang(x.ma, x.ten, [x.hang, x.bo_nho >= 2 ** 28 && `${nang(x.bo_nho * 1e9 / 2 ** 30)} bộ nhớ riêng`, x.hong && 'lần trước chưa chuyển sang được'].filter(Boolean).join(', '))), hang('cpu', 'Bộ xử lý', 'Chậm nhất, dùng khi card bị lỗi'))),
    !D.ds.length && el('p', { class: 'mo nho' }, 'App không đọc được danh sách card trên máy này. Chế độ Tự động vẫn dùng card nếu có.'),
    D.ds.length > 1 && el('p', { class: 'mo nho' }, 'Chọn xong, app mở thử rồi đọc tên card trình duyệt thật sự dùng. Không chuyển được thì app nói rõ và giữ lựa chọn cũ.'),
    D.loi && el('p', { class: 'loi-khoi cach', role: 'alert' }, D.loi), D.win && D.ds.some((x) => x.hong) && !v && el('details', {}, el('summary', {}, 'Tự chọn trong Windows'), el('p', {}, 'Mở Cài đặt của Windows, vào Màn hình, Đồ họa. Thêm Microsoft Edge (hoặc Chrome), bấm Tùy chọn, chọn Hiệu suất cao. Sau đó chọn Tự động ở trên rồi bấm Kiểm tra lại ở đầu trang. Cách này đổi luôn card cho trình duyệt bạn dùng hằng ngày.')),
    el('h3', { class: 'card-h3' }, 'Tốc độ của máy'), v ? el('div', { class: 'card-viec', role: 'status' }, el('p', {}, v.buoc), v.phan != null ? el('div', { class: 'thanh', id: 'card-thanh', role: 'progressbar', 'aria-label': v.buoc, 'aria-valuemin': 0, 'aria-valuemax': 100, style: { '--p': v.phan * 100 } }, el('i')) : el('div', { class: 'go' }), nut('Dừng', () => lam(async () => { await goi('dung'); await hoiCard(); }), { kieu: 'can-mang' }))
      : [c ? [el('p', { class: 'card-lon' }, 'Phim 15 giây, 1080p: ', el('b', {}, phut(c.uoc.dep)), '.'), el('ul', { class: 'card-toc' }, muc.map(([m, q]) => el('li', { class: c.nen === m ? 'nen' : '' }, el('span', {}, q.ten), c.nen === m && el('em', {}, ic('v'), 'Nên dùng'), el('b', {}, phut(c.uoc[m]))))), el('p', { class: 'mo nho' }, `Đo ${baoGio(c.luc).toLowerCase()} bằng ${c.phan_mem ? 'bộ xử lý' : c.may}. Đây là giờ vẽ ước chừng cho phim 15 giây, chưa tính lúc Claude viết cảnh. 2K và 4K suy ra từ 1080p.${c.nen === 'nhap' ? ' Máy này nên làm bản nháp trước, phim nào ưng mới xuất nét.' : ''}`)] : el('p', { class: 'mo' }, 'App vẽ một cảnh mẫu chừng một hai phút rồi cho biết phim của bạn mất bao lâu, nên chọn độ nét nào.'),
        nut(c ? 'Đo lại' : 'Đo tốc độ', () => lam(async () => { await goi('do'); await hoiCard(); }), { kieu: `${c ? '' : 'chinh '}can-mang`, id: 'card-do' })],
    el('p', { class: 'mo nho cach' }, 'Card hết bộ nhớ hoặc bị lỗi giữa phim thì app tự vẽ nhẹ hơn, cùng lắm chuyển sang bộ xử lý, và ghi rõ dưới phim đó.')].flat(9).filter(Boolean));
  if (nay) $(`#cd-card input[value="${nay}"]`)?.focus({ preventScroll: true });
}
