// Các ô chọn dùng ở nhiều nơi: model, logo, âm trong kho, đồ vật và ảnh. Trang Làm phim, hộp Sửa phim, hộp Phụ đề và logo cùng dùng.
import { api } from './api.js';
import { $, $$, bao, boDau, congTac, docLogo, dongTo, el, ic, moTo, nut, nutHinh, nutNghe, oChon, so, truong } from './chung.js';
import { KHO, dsAm, monNgan, taiKho } from './trang_thai.js';

export const oModel = (v, doi) => {
  const nhom = new Map(), ds = []; // giữ thứ tự của máy chủ, gom theo nhóm Opus, Sonnet...
  for (const [ma, x] of Object.entries(KHO.model)) { if (!x.nhom) ds.push([ma, x.ten]); else if (nhom.has(x.nhom)) nhom.get(x.nhom).ds.push([ma, x.ten]); else { const g = { nhom: x.nhom, ds: [[ma, x.ten]] }; nhom.set(x.nhom, g); ds.push(g); } }
  const ta = el('p', { class: 'mo nho' }), ve = (m) => { ta.textContent = KHO.model[m]?.ta ?? ''; }, o = oChon(ds, v, (m) => { ve(m); doi(m); }, { 'aria-label': 'Claude nào viết cảnh' }); ve(v);
  return el('div', { class: 'truong' }, el('span', {}, 'Claude nào viết cảnh'), o, ta);
};

export const chonTepLogo = async (tep) => { const d = await docLogo(tep), l = await api.logo(d); await taiKho(); return l; };
/** x = { goc, mo_dau, ket }; doi() gọi sau mỗi lần đổi. */
export function oLogo(x, doi) {
  const o = el('div', { class: 'o-logo' });
  const ve = () => {
    const l = KHO.logo, f = el('input', { type: 'file', accept: 'image/png,image/jpeg,image/webp', 'aria-label': l ? 'Đổi ảnh logo' : 'Chọn ảnh logo', onchange: async () => { const t = f.files[0]; if (!t) return; try { const moi = !KHO.logo; await chonTepLogo(t); if (moi) x.goc = 'phai'; ve(); doi(); } catch (e) { bao(e.message, { xau: true }); } } });
    o.replaceChildren(el('div', { class: 'logo-hang' }, l && el('img', { src: api.uLogo(l), alt: 'Logo của bạn', class: l.sang ? 'toi' : '' }), el('label', { class: 'nut tep-nut' }, ic(l ? 'lai' : 'them'), l ? 'Đổi logo' : 'Chọn ảnh logo', f), l && nut('Bỏ logo', async () => { try { await api.logo({ xoa: true }); await taiKho(); ve(); doi(); } catch (e) { bao(e.message, { xau: true }); } }, { kieu: 'xau' })),
      ...(l ? [truong('Chỗ đặt logo', oChon([['phai', 'Góc trên bên phải'], ['trai', 'Góc trên bên trái'], ['khong', 'Không để ở góc']], x.goc, (v) => { x.goc = v; doi(); })),
        congTac('Mở đầu bằng logo', 'Màn logo ngắn trước khi vào phim', x.mo_dau, (v) => { x.mo_dau = v; doi(); }), congTac('Kết phim bằng logo', '', x.ket, (v) => { x.ket = v; doi(); })]
        : [el('p', { class: 'mo nho' }, 'Chọn một lần, phim sau tự dùng lại.')]));
  };
  ve(); return o;
}
export const cachLogo = () => (KHO.logo ? { goc: KHO.logo.goc ?? 'phai', mo_dau: !!KHO.logo.mo_dau, ket: !!KHO.logo.ket } : undefined);

/** Danh sách âm trong kho, chọn nhiều, nghe được. chon là mảng mã, sửa tại chỗ. */
export function oAmKho(chon, doi, { nhieu = 12 } = {}) {
  const ds = dsAm(); if (!ds.length) return el('p', { class: 'mo nho' }, 'Kho chưa có âm nào. Thêm nhạc, tiếng động ở trang Kho tài nguyên.');
  return el('ul', { class: 'giong-ds' }, ds.map((x) => el('li', { class: 'giong' }, el('label', {}, el('input', { type: 'checkbox', checked: chon.includes(x.ma), onchange: (e) => { if (!e.target.checked) chon.splice(chon.indexOf(x.ma), 1); else if (chon.length >= nhieu) { e.target.checked = false; return bao(`Mỗi lần chọn tối đa ${nhieu} âm.`, { xau: true }); } else chon.push(x.ma); doi(); } }), el('span', {}, x.ten, el('small', { class: 'mo nho khoi' }, `${KHO.am.loai[x.loai]}, ${so(x.dai, 0)} giây`))), nutNghe(api.uAm(x), x.ten))));
}

/** Đồ vật 3D và ảnh để đặt vào phim: món của người dùng ở trên, kho có sẵn chia ngăn gập lại ở dưới. Gõ tìm thì ngăn nào có món khớp tự mở. */
export function oTaiNguyen(chon, doi, { nhieu = 8, khac = [], anh = true } = {}) { // khac: [[tên nhóm, lời nói thêm, [thẻ]]], những nhóm khác nằm chung ô tìm
  const ds = [...monNgan('do_vat'), ...(anh ? monNgan('hinh_anh') : [])]; if (!ds.length && !khac.length) return null;
  const the = (x) => oThe({ kieu: 'checkbox', ten: 'tn', ma: x.ma, chon: chon.includes(x.ma), hinh: x.hinh, chu: x.ten, tim: `${x.tinh ?? ''} ${x.ngan ?? ''}`, dau: '✓', doi: (o) => { if (!o.checked) chon.splice(chon.indexOf(x.ma), 1); else if (chon.length >= nhieu) { o.checked = false; return bao(anh ? `Mỗi phim chọn tối đa ${nhieu} đồ vật và ảnh.` : `Mỗi cú máy đặt tối đa ${nhieu} đồ vật.`, { xau: true }); } else chon.push(x.ma); dem(); doi(); } });
  const cua = ds.filter((x) => x.nguon !== 'san'), san = ds.filter((x) => x.nguon === 'san');
  const ngan = [...new Set(san.map((x) => x.ngan))].map((t) => { const l = san.filter((x) => x.ngan === t), so_ = el('span', {}); return { l, so_, chon: () => l.filter((x) => chon.includes(x.ma)).length, o: el('details', { open: l.some((x) => chon.includes(x.ma)) }, el('summary', {}, `${t} `, so_), el('div', { class: 'luoi' }, l.map(the))) }; });
  for (const [t, ta, l] of khac) { const so_ = el('span', {}), dem_ = () => l.filter((x) => $('input', x).checked).length; ngan.push({ l, so_, chon: dem_, o: el('details', { open: dem_() > 0, onchange: () => dem() }, el('summary', {}, `${t} `, so_), ta && el('p', { class: 'mo nho' }, ta), el('div', { class: 'luoi nv' }, l)) }); }
  const dem = () => { for (const g of ngan) { const n = g.chon(); g.so_.textContent = n ? `(${g.l.length} món, đã chọn ${n})` : `(${g.l.length} món)`; } }; dem();
  const khong = el('p', { class: 'mo', role: 'status' }), cu = new Map();
  const loc = (e) => {
    const q = boDau(e.target.value.trim()); let n = 0;
    for (const g of ngan) { if (q && !cu.has(g)) cu.set(g, g.o.open); let k = 0; for (const t of $$('.chon', g.o)) { t.hidden = !boDau(`${$('b', t).textContent} ${t.dataset.tim}`).includes(q); if (!t.hidden) k++; } g.o.hidden = !k; n += k; if (q) g.o.open = k > 0; else if (cu.has(g)) { g.o.open = cu.get(g); cu.delete(g); } }
    khong.textContent = n ? '' : 'Không có đồ vật nào khớp. Thử một từ ngắn hơn.';
  };
  return el('div', { class: 'tn-kho' }, cua.length > 0 && el('div', { class: 'luoi' }, cua.map(the)), ngan.length > 0 && [el('label', { class: 'tim' }, el('span', { class: 'an' }, 'Tìm trong kho đồ vật có sẵn'), ic('tim'), el('input', { class: 'o', type: 'search', name: 'tim-do', placeholder: `Tìm trong ${ngan.reduce((a, g) => a + g.l.length, 0)} đồ vật có sẵn`, oninput: loc })), ngan.map((g) => g.o), khong]);
}
/** Đồ vật của một cú máy: món đã chọn thành thẻ nhỏ có nút bỏ, nút thêm mở tờ chọn từ kho. chon là mảng mã, sửa tại chỗ. */
export function oMonCu(chon, doi, { cu, nhieu = 4 } = {}) {
  const o = el('div', { class: 'mon-cu' }), ve = () => o.replaceChildren(...[chon.length > 0 && el('ul', { class: 'da-chon', 'aria-label': `Đồ vật trong cú ${cu}` }, chon.map((m) => { const x = monNgan('do_vat').find((y) => y.ma === m), ten = x?.ten ?? 'Món đã ẩn'; return el('li', {}, x?.hinh && el('img', { src: x.hinh, alt: '' }), el('span', {}, ten), nutHinh('dong', `Bỏ ${ten} khỏi cú ${cu}`, () => { chon.splice(chon.indexOf(m), 1); ve(); doi(); $('.pc-them', o)?.focus(); })); })),
    chon.length < nhieu && el('button', { type: 'button', class: 'pc-them', 'aria-label': `Đặt đồ vật vào cú ${cu}`, onclick: () => moTo({ ten: `Đồ vật trong cú ${cu}`, than: [el('p', { class: 'mo' }, 'Claude sẽ đặt món bạn chọn vào cú máy này.'), oTaiNguyen(chon, () => {}, { nhieu, anh: false })], chan: [nut('Xong', () => dongTo(), { kieu: 'chinh' })], khiDong: () => { ve(); doi(); $('.pc-them', o)?.focus(); } }) }, 'Đặt đồ vật')].filter(Boolean)); ve(); return o;
}
/** Ô tìm theo tên đặt trên các nhóm thẻ. Tờ dựng lại sau mỗi lần chọn nên chữ đang tìm giữ ở TIM; mở tờ thì xóa. */
export const TIM = { q: '' };
export function oTim(nhan, nhom) {
  const co = nhom.filter(Boolean), trong = el('p', { class: 'mo', role: 'status' });
  const loc = () => { // tên nhóm (data-nhom) gộp nhiều loại nên chỉ xét khi không thẻ nào khớp tên hay loại của chính nó
    const q = boDau(TIM.q.trim()), the = co.flatMap((g) => $$('.chon', g)), khop = (t) => boDau(`${$('b', t).textContent} ${t.dataset.tim ?? ''}`).includes(q), nhom = !the.some(khop); let n = 0; for (const g of co) { let k = 0; for (const t of $$('.chon', g)) { t.hidden = !(nhom ? boDau(t.dataset.nhom ?? '').includes(q) : khop(t)); if (!t.hidden) k++; } g.hidden = !k; n += k; } trong.textContent = n ? '' : 'Không có tên nào khớp. Thử một từ ngắn hơn.'; };
  const o = el('label', { class: 'tim' }, el('span', { class: 'an' }, nhan), ic('tim'), el('input', { class: 'o', type: 'search', name: 'tim', value: TIM.q, placeholder: nhan, oninput: (e) => { TIM.q = e.target.value; loc(); } })); loc();
  return [o, ...co, trong];
}
/** Thẻ có hình, chọn được. */
export const oThe = ({ kieu = 'radio', ten, ma, chon, hinh, chu, ta, dau = '', doi, lopHinh = '', trong, tim, nhom }) => el('label', { class: 'chon', 'data-tim': tim, 'data-nhom': nhom }, el('input', { type: kieu, name: ten, value: ma, checked: chon, onchange: (e) => doi(e.target) }), el('span', { class: `k vat ${lopHinh}` }, hinh ? el('img', { src: hinh, alt: '', loading: 'lazy' }) : trong, el('i', { class: 'dau-tich' }, dau)), el('b', {}, chu), ta && el('small', {}, ta));
