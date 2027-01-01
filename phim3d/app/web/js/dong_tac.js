// Động tác trong Kho: hình chuyển động nhỏ (16 dáng xếp 4 x 4 trong một ảnh), chọn người mẫu để xem thử, danh sách động tác đã đưa vào phim.
import { api } from './api.js';
import { bao, el, ic, lau, nut, nutHinh, oChon, truong } from './chung.js';
import { TN, monNgan, taiKho } from './trang_thai.js';

/** Thứ tự các nhóm khi lọc. Nhãn của món có sẵn nằm ở x.tinh. */
export const NHOM = ['hang_ngay', 'di_lai', 'ban_tay', 'nhay_mua', 'cam_xuc', 'do_vat', 'hai_nguoi', 'con_vat'];
export const layDT = (ma) => monNgan('dong_tac').find((x) => x.ma === ma);

/** Hình một động tác. Đứng yên ở dáng đại diện, chạy khi trỏ vào thẻ; chay: chạy ngay. */
export const hinhDT = (x, { chay = false, chu = '' } = {}) => el('span', { class: `dt-hinh${chay ? ' chay' : ''}`, style: { '--x': (x.khung ?? 0) % 4, '--y': Math.floor((x.khung ?? 0) / 4), '--giay': `${x.giay ?? 3}s` } }, x.hinh ? el('span', {}, el('img', { src: x.hinh, alt: chu, loading: 'lazy' })) : ic('chay'));

const daThu = new Set();
/** Động tác mới thêm chưa có hình thì nhờ máy vẽ ngầm, mỗi món một lần; không vẽ được thì hộp xem nói vì sao. */
export async function veConThieu() {
  for (const x of monNgan('dong_tac').filter((m) => m.nguon === 'rieng' && !m.hinh && !daThu.has(m.ma))) { daThu.add(x.ma); try { await api.tnSua(x.ma, { nhan_vat: Object.keys(TN.nguoi_mau)[0] }); await taiKho(); } catch (e) { console.warn(e.message); } }
}

/** Phần đầu hộp xem một động tác: hình đang chạy, nút dừng, chọn người mẫu. */
export function xemDT(x) {
  const khung = el('div', { class: 'xem-hinh dt' }), tin = el('p', { class: 'mo nho', role: 'status' }), rieng = x.nguon === 'rieng'; let dem = null;
  const ve = () => {
    const h = hinhDT(x, { chay: !matchMedia('(prefers-reduced-motion: reduce)').matches, chu: x.ten }), n = nutHinh('tam_dung', 'Dừng hình', () => doi()); const doi = (c = !h.classList.contains('chay')) => { h.classList.toggle('chay', c); n.setAttribute('aria-label', c ? 'Dừng hình' : 'Chạy hình'); n.title = c ? 'Dừng hình' : 'Chạy hình'; n.replaceChildren(ic(c ? 'tam_dung' : 'phat')); };
    khung.replaceChildren(h, x.hinh ? n : ''); if (x.hinh) doi(h.classList.contains('chay'));
  };
  const xem = async (ai) => {
    daThu.add(x.ma); clearInterval(dem); const t0 = Date.now(), noi = () => { tin.textContent = `Đang vẽ ${TN.nguoi_mau[ai]} làm động tác này, đã ${lau((Date.now() - t0) / 1000)}. Máy yếu có thể mất vài phút.`; }; tin.className = 'mo nho'; noi(); dem = setInterval(noi, 1000); o.disabled = true;
    try { await api.tnSua(x.ma, { nhan_vat: ai }); await taiKho(); Object.assign(x, layDT(x.ma)); ve(); tin.textContent = ''; } catch (e) { tin.textContent = e.message; tin.className = 'loi'; } finally { clearInterval(dem); o.disabled = false; }
  };
  const ai = x.mau ?? Object.keys(TN.nguoi_mau)[0], o = oChon(Object.entries(TN.nguoi_mau), ai, () => {}), t = el('div', { class: 'dt-thu' }, truong('Xem thử trên', o), nut('Xem thử', () => xem(o.value), { hinh: 'phat' }));
  ve(); if (rieng && !x.hinh) setTimeout(() => xem(ai));
  return [khung, el('p', { class: 'mo' }, x.tinh), rieng ? [t, tin] : ''];
}

/** Trong tờ Nhân vật của trang Làm phim: các động tác đã lấy từ kho, bỏ được. */
export function oDongTac(chon, doi) {
  const ds = chon.map(layDT).filter(Boolean);
  return ds.length > 0 && el('section', {}, el('h3', {}, 'Động tác lấy từ kho'), el('p', { class: 'mo nho' }, 'Phim chắc chắn có các động tác này. Ai làm thì viết trong lời kể, không viết thì Claude chọn người hợp.'),
    el('ul', { class: 'dan' }, ds.map((x) => el('li', {}, hinhDT(x), el('b', {}, x.ten), nutHinh('dong', `Bỏ động tác ${x.ten}`, () => { chon.splice(chon.indexOf(x.ma), 1); doi(); bao(`Đã bỏ động tác ${x.ten}`); })))));
}
