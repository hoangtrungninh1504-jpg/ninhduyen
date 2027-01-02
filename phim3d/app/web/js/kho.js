// Trang Kho tài nguyên: màn đầu là các thư mục, mở thư mục ra là sáu mục (nhân vật, bối cảnh, đồ vật 3D, động tác, ảnh, âm thanh), mở mục ra mới tới món. Logo và thùng rác dùng chung cho cả kho. Thêm, đổi tên, chỉnh, chia sẻ, bỏ và lấy lại.
import { api } from './api.js';
import { $, $$, bao, baoGio, congTac, el, hoi, ic, keo, khoiTrong, lam, lau, nang, nut, nutHinh, nutNghe, oChon, oDoan, so, tatNghe, truong, veDau } from './chung.js';
import { TT, cauCho, HINH_DU, KHO, NGAN, TN, layBC, layNV, monNgan, nganNV, taiKho, timMon } from './trang_thai.js';
import { S, dienForm, duaVao, luu } from './lam_phim.js';
import { chonTepLogo } from './tuy_chon.js';
import { moXuong } from './xuong.js';
import { hoiThuMuc, moNan } from './nan.js';
import { NHOM, hinhDT, veConThieu, xemDT } from './dong_tac.js';
import { hoiTach } from './tach_giong.js';

export const TEN = 'Kho tài nguyên';
/* mo: thư mục đang mở. null là màn đầu, 'chua' là món chưa xếp, 'rac' và 'logo' là hai chỗ dùng chung, còn lại là mã thư mục.
   ngan: mục đang mở trong thư mục; null là đang xem sáu mục của thư mục. */
let khung = null, mo = null, ngan = null, q = '', loaiAm = '', loaiNV = '', loaiDT = '', loaiDV = '', chonNhieu = null;   // chonNhieu: Set mã khi đang chọn nhiều món
const CAC = NGAN.filter(([k]) => k !== 'logo'), CHUNG = ['rac', 'logo'], laNgan = (k) => CAC.some(([x]) => x === k);
const rac = () => [...TN.rac, ...TN.mon.filter((x) => x.an).map((x) => ({ ...x, anh: (x.muc === 'boi_canh' ? layBC(x.ma) : layNV(x.ma))?.hinh ?? x.anh }))];
const dsTM = () => KHO.phong_cach ?? [], tmNay = () => dsTM().find((x) => x.ma === mo);
/** Thư mục của một món: món có sẵn của app nằm hết trong Hoạt hình NTV, món của người dùng chưa xếp thì là 'chua'. */
const tmCua = (x) => { const m = sanCo(x) ? 'ntv' : x.muc === 'nhan_vat' ? x.pc : x.phong_cach; return dsTM().some((y) => y.ma === m) ? m : 'chua'; };
const tenTM = (m) => (m === 'chua' ? 'Chưa xếp thư mục' : m === 'rac' ? 'Thùng rác' : m === 'logo' ? 'Logo' : dsTM().find((x) => x.ma === m)?.ten ?? '');
const dsNgan = (k) => (k === 'rac' ? rac() : k === 'logo' ? monNgan(k) : monNgan(k).filter((x) => tmCua(x) === mo));
const diaChi = (m, k) => `#kho${m ? `/${m}${k ? `/${k}` : ''}` : ''}`;

export function dung(k, m) {
  khung = k; chonNhieu = null; q = ''; loaiNV = loaiDT = loaiDV = loaiAm = ''; const n = location.hash.split('/')[2];
  if (laNgan(m)) { ngan = m; mo = 'ntv'; if (!dsNgan(m).length) mo = 'chua'; history.replaceState(null, '', diaChi(mo, ngan)); } // lối tắt từ trang khác chỉ nêu loại: mở thẳng thư mục đang có loại đó
  else if (CHUNG.includes(m)) mo = ngan = m;
  else { mo = m === 'chua' || dsTM().some((x) => x.ma === m) ? m : null; ngan = mo && laNgan(n) ? n : null; }
  const tep = el('input', { type: 'file', id: 'tep', multiple: true, class: 'an', tabindex: -1, 'aria-label': 'Chọn tệp để thêm vào kho', onchange: () => { const ds = [...tep.files]; tep.value = ''; napTep(ds); } });
  k.append(el('div', { class: 'trang', id: 'kho-trang', ondragover: (e) => { if ([...e.dataTransfer.types].includes('Files')) { e.preventDefault(); $('#kho-trang').classList.add('keo'); } }, ondragleave: (e) => { if (!$('#kho-trang').contains(e.relatedTarget)) $('#kho-trang').classList.remove('keo'); }, ondrop: (e) => { e.preventDefault(); $('#kho-trang').classList.remove('keo'); napTep([...e.dataTransfer.files]); } },
    el('div', { class: 'tren' }, el('div', { class: 'tm-dau', id: 'tm-dau' }), el('label', { class: 'tim' }, el('span', { class: 'an' }, 'Tìm trong kho'), ic('tim'), el('input', { class: 'o', type: 'search', id: 'tim-kho', placeholder: !mo ? 'Tìm trong cả kho' : laNgan(ngan) ? 'Tìm trong mục này' : CHUNG.includes(mo) ? 'Tìm' : 'Tìm trong thư mục', oninput: (e) => { q = e.target.value.trim(); veThan(); } })), el('span', { id: 'kho-nut', class: 'kho-nut' }), tep),
    el('div', { id: 'tm-ta' }), el('div', { class: 'kho' }, el('div', { id: 'kho-than', tabindex: -1 })), el('p', { class: 'kho-tha' }, 'Thả tệp vào đây để thêm vào kho')));
  ve();
}
export function roi() { khung = null; tatNghe(); }
export function capNhat(loai) { if (khung && loai === 'kho') { if (mo && mo !== 'chua' && !CHUNG.includes(mo) && !tmNay()) { location.hash = '#kho'; return; } ve(); } }

function ve() { veDauTM(); veNut(); veThan(); if (ngan === 'dong_tac') veConThieu(); }
/** Đầu trang: đường dẫn bấm được từng tầng; ở tầng sáu mục có thêm câu tả phong cách, nút sửa xóa với thư mục tự tạo. */
function veDauTM() {
  const o = $('#tm-dau'), coTro = o.contains(document.activeElement), muc = laNgan(ngan) && tenMuc(ngan), x = !muc && tmNay(), ten = muc || (mo ? tenTM(mo) : 'Kho tài nguyên'), ve = (href, chu) => el('li', {}, el('a', { href }, chu), ic('phai'));
  o.replaceChildren(...[mo && el('nav', { 'aria-label': 'Đường dẫn' }, el('ol', { class: 'tm-duong' }, ve('#kho', 'Kho tài nguyên'), muc && ve(diaChi(mo), tenTM(mo)))), el('h1', { tabindex: -1 }, ten)].filter(Boolean)); if (coTro) $('h1', o).focus();
  $('#tm-ta').replaceChildren(...(x ? [el('div', { class: 'tm-ta' }, el('p', { class: 'mo' }, x.ma === 'ntv' ? `Mọi món có sẵn của app. ${x.ta}` : x.ta || 'Chưa tả phong cách.'), !x.san && [nut('Sửa', () => hoiThuMuc(x), { hinh: 'but' }), nut('Xóa', () => xoaTM(x), { hinh: 'xoa', kieu: 'xau' })])] : mo === 'chua' && !muc ? [el('div', { class: 'tm-ta' }, el('p', { class: 'mo' }, 'Món của bạn chưa nằm trong thư mục nào.'))] : []));
}
const xoaTM = (x) => hoi({ ten: `Xóa thư mục ${x.ten}?`, than: el('p', {}, 'Món bên trong vẫn còn, chuyển về Chưa xếp thư mục.'), nut: 'Xóa thư mục', dong: 'Giữ lại', xau: true, lam: async () => { await api.phongCach({ xoa: x.ma }); location.hash = '#kho'; await taiKho(); bao('Đã xóa thư mục'); } });
const tenMuc = (k) => NGAN.find(([x]) => x === k)?.[1];
/** Nút ở góc phải đầu trang, tùy tầng đang xem. */
function veNut() {
  const o = $('#kho-nut');
  if (!mo) return o.replaceChildren(nut('Logo', () => { location.hash = '#kho/logo'; }, { hinh: 'logo' }), nut(`Thùng rác (${rac().length})`, () => { location.hash = '#kho/rac'; }, { hinh: 'xoa' }));
  if (chonNhieu) return o.replaceChildren(nut('Thôi chọn', () => { chonNhieu = null; ve(); }));
  if (!ngan) return o.replaceChildren();
  const co = dsNgan(ngan).length;
  o.replaceChildren(...[(ngan === 'dong_tac' ? dsNgan(ngan).filter((x) => !sanCo(x)).length : co) > 1 && ngan !== 'logo' && nut('Chọn nhiều', () => { chonNhieu = new Set(); ve(); }), ngan === 'rac' ? nut('Dọn sạch thùng rác', donRac, { kieu: 'xau', disabled: !TN.rac.length }) : nutThem()].flat().filter(Boolean));
}
/** Nút tạo, thêm của ngăn đang mở. */
const nutThem = () => (ngan === 'am_thanh' && KHO.am.tao_duoc ? [nut('Tạo âm', () => moXuong({ nhom: 'am' })), nut('Thêm tệp âm', chonTep, { kieu: 'chinh', hinh: 'them' })] : [nut(NGAN.find(([k]) => k === ngan)?.[3], them, { kieu: 'chinh', hinh: 'them' })]);
const chonTep = () => { const t = $('#tep'); t.accept = ngan === 'am_thanh' ? 'audio/*,video/*,.ntv' : ngan === 'do_vat' ? '.glb,.gltf,.fbx,.obj,.ply,.stl,.zip,.ntv' : ngan === 'dong_tac' ? '.json,.ntv' : ngan === 'logo' ? 'image/png,image/jpeg,image/webp' : 'image/*,.ntv'; t.multiple = ngan !== 'logo'; t.click(); };
function them() { if (ngan === 'nhan_vat') return moNan({ phong_cach: tmNay()?.ma ?? '' }); if (ngan === 'boi_canh') return moXuong({ nhom: ngan }); chonTep(); }

/* ── Thân ── */
const tinhMon = (x) => x.tinh || { do_vat: x.kich ? `${so(x.kich[0])} × ${so(x.kich[1])} × ${so(x.kich[2])} m` : 'Đồ vật 3D', hinh_anh: x.rong ? `${x.rong} × ${x.cao}` : 'Ảnh của bạn', am_thanh: `${KHO.am.loai[x.loai]}, ${so(x.dai ?? 0, 1)} giây`, logo: 'Đang dùng', boi_canh: { san: 'Có sẵn', mau: 'Có sẵn', rieng: 'Của bạn' }[x.nguon] }[x.muc] || '';
const tick = (x) => chonNhieu && el('label', { class: 'mon-tick' }, el('input', { type: 'checkbox', checked: chonNhieu.has(x.ma), 'aria-label': `Chọn ${x.ten}`, onchange: (e) => { if (e.target.checked) chonNhieu.add(x.ma); else chonNhieu.delete(x.ma); veThanh(); } }));
const sanCo = (x) => x.nguon === 'san' || x.nguon === 'mau'; // món có sẵn chỉ ẩn, không bao giờ mất
const nBo = (x) => (chonNhieu ? tick(x) : x.muc === 'dong_tac' && sanCo(x) ? '' : nutHinh(sanCo(x) ? 'an' : 'xoa', `${sanCo(x) ? 'Ẩn' : 'Bỏ'} ${x.ten}`, () => boMon([x])));
const nXem = (x, ...con) => el('button', { type: 'button', class: 'mon-xem', 'aria-label': `Xem ${x.ten}`, onclick: () => (chonNhieu ? (chonNhieu.has(x.ma) ? chonNhieu.delete(x.ma) : chonNhieu.add(x.ma), veThan()) : xemMon(x)) }, con);
const sap = () => Array.from({ length: 160 }, (_, i) => i);
function veThan() {
  if (!mo) return veMoiTM(); if (!ngan) return veMuc(); const o = $('#kho-than'), am = ngan === 'am_thanh', nv = ngan === 'nhan_vat', dt = ngan === 'dong_tac', ds = timMon(dsNgan(ngan), q).filter((x) => (am ? !loaiAm || x.loai === loaiAm : dt ? (!chonNhieu || !sanCo(x)) && (!loaiDT || (loaiDT === 'rieng' ? !sanCo(x) : x.loai === loaiDT)) : ngan === 'do_vat' ? !loaiDV || (loaiDV === 'rieng' ? !sanCo(x) : x.ngan === loaiDV) : !nv || (!loaiNV || (loaiNV === 'rieng' ? x.nguon === 'rieng' : x.ngan === loaiNV)))); tatNghe();
  const loc = am ? locAm : nv && (loaiNV || dsNgan(ngan).length > 10) ? locNV : dt && !chonNhieu ? locDT : ngan === 'do_vat' && (loaiDV || dsNgan(ngan).length > 10) ? locDV : null, coLoc = loc && dsNgan(ngan).length;
  if (!ds.length) {
    const t = tmNay(), rong = !dsNgan(ngan).length, T = { rac: ['Thùng rác trống', 'Món nào bỏ đi sẽ nằm ở đây 30 ngày, lấy lại lúc nào cũng được.'], logo: ['Chưa có logo', 'Chọn một lần, phim nào cũng đóng logo được.'], nhan_vat: ['Chưa có nhân vật', t ? `Tả vài chữ hoặc thêm ảnh mẫu, Claude sẽ tạo theo phong cách ${t.ten}.` : 'Tả vài chữ hoặc thêm ảnh mẫu, Claude sẽ tạo cho bạn.'], boi_canh: ['Chưa có bối cảnh', 'Tạo nơi câu chuyện diễn ra, như khu rừng, con phố.'], do_vat: ['Chưa có đồ vật', 'Thêm tệp GLB, FBX, OBJ, STL từ máy, rồi gọi tên nó trong lời kể.'], dong_tac: ['Chưa có động tác', 'Lấy động tác từ video ở mục Cover, rồi thêm tệp .dongtac.json vào đây.'], hinh_anh: ['Chưa có ảnh', 'Thêm ảnh để dựng thành biển quảng cáo, băng rôn trong phim.'], am_thanh: ['Chưa có âm thanh', 'Thêm nhạc, tiếng động từ máy, rồi gọi tên trong lời kể.'] }[ngan];
    o.replaceChildren(...[coLoc && loc(), rong ? khoiTrong(ngan === 'rac' ? 'hinh/nv-te.webp' : 'hinh/nv-dom_dom.webp', T[0], T[1], ngan !== 'rac' && el('div', { class: 'tm-moi-nut' }, nutThem())) : khoiTrong('hinh/nv-dom_dom.webp', 'Không tìm thấy', 'Thử một từ ngắn hơn, hoặc chọn nhóm khác.')].filter(Boolean)); return veThanh();
  }
  o.replaceChildren(...[coLoc && loc(), veDS(ngan, ds)].filter(Boolean)); veThanh();
}
/** Danh sách món của một ngăn. ghi(x): dòng chữ nhỏ thay cho tính cách, dùng khi tìm trong mọi thư mục. */
function veDS(ngan, ds, ghi) {
  const dt = ngan === 'dong_tac';
  let l;
  if (ngan === 'nhan_vat') l = el('ul', { class: 'ke-ds' }, ds.map((x) => el('li', { class: 'mon' }, nXem(x, el('div', { class: 'dung' }, el('img', { src: x.hinh ?? HINH_DU, alt: '', loading: 'lazy', class: x.dung ? '' : 'vuong' }))), el('div', { class: 'duoi' }, el('div', {}, el('b', {}, x.ten), el('small', { title: x.tinh }, ghi?.(x) ?? (veDau(x.tinh) || (x.nguon === 'rieng' ? 'Của bạn' : '')))), nBo(x)))));
  else if (ngan === 'am_thanh') l = el('ul', { class: 'am-ds' }, ds.map((x, n) => el('li', {}, nutNghe(api.uAm(x), x.ten), el('div', { class: 't' }, el('b', {}, x.ten), el('small', { class: 'mo nho' }, ghi?.(x) ?? tinhMon(x))), el('div', { class: 'song', 'aria-hidden': 'true' }, sap().map((i) => el('i', { style: { '--c': Math.round(18 + Math.abs(Math.sin(i * .9 * (1 + n * .31)) * Math.cos(i * .37 + 1 + n)) * 72) } }))), chonNhieu ? tick(x) : [nutHinh('but', `Sửa ${x.ten}`, () => xemMon(x)), nBo(x)])));
  else if (ngan === 'rac') l = el('ul', { class: 'am-ds' }, ds.map((x) => el('li', {}, (x.anh ?? x.hinh) ? el('img', { class: 'rac-hinh', src: x.anh ?? x.hinh, alt: '' }) : el('span', { class: 'rac-hinh' }, ic(NGAN.find(([k]) => k === x.muc)?.[2] ?? 'kho')), el('div', { class: 'rac-chu' }, el('b', {}, x.ten), el('small', { class: 'mo nho' }, `${NGAN.find(([k]) => k === x.muc)?.[1] ?? 'Món'}, ${x.an ? 'có sẵn, đang ẩn' : `bỏ ${baoGio(x.xoa_luc).toLowerCase()}, còn giữ ${x.con_ngay} ngày`}`)), chonNhieu ? tick(x) : [nut('Lấy lại', () => layLai([x])), !x.an && nutHinh('dong', `Xóa hẳn ${x.ten}`, () => xoaHan([x]))])));
  else l = el('ul', { class: `ke-ds anh-ds${dt ? ' dt-ds' : ''}` }, ds.map((x) => el('li', { class: 'mon' }, nXem(x, dt ? hinhDT(x) : el('div', { class: `anh vat${ngan === 'logo' ? ' logo-o' : ngan === 'do_vat' ? ' vat3d' : ''}` }, x.hinh ? el('img', { src: x.hinh, alt: '', loading: 'lazy' }) : ic('nui'))), el('div', { class: 'duoi' }, el('div', {}, el('b', {}, x.ten), el('small', { title: tinhMon(x) }, ghi?.(x) ?? (ngan === 'boi_canh' ? veDau(tinhMon(x)) : tinhMon(x)))), nBo(x)))));
  return l;
}

/* ── Màn đầu: các thư mục ── */
const CHU_DEM = { nhan_vat: 'nhân vật', boi_canh: 'bối cảnh', do_vat: 'đồ vật', dong_tac: 'động tác', hinh_anh: 'ảnh', am_thanh: 'âm thanh' };
/** Hình bìa: lấy mỗi nhóm một món cho bìa đủ kiểu, nhân vật trước, rồi đồ vật, ảnh, bối cảnh. */
function hinhBia(mon, n) {
  const co = ['nhan_vat', 'do_vat', 'hinh_anh', 'boi_canh', 'dong_tac'].flatMap((k) => mon[k] ?? []).filter((x) => x.hinh), nhom = new Map(); for (const x of co) { const k = `${x.muc} ${x.ngan ?? x.loai ?? ''}`; (nhom.get(k) ?? nhom.set(k, []).get(k)).push(x); }
  const ds = [...nhom.values()].map((d, i) => (d.length > 8 ? [...d.slice(i), ...d.slice(0, i)] : d)), ra = []; for (let i = 0; ra.length < Math.min(n, co.length); i++) for (const d of ds) if (d[i] && ra.length < n) ra.push(d[i]); return ra;
}
const SONG = [22, 40, 64, 34, 78, 52, 96, 70, 44, 84, 58, 100, 66, 38, 74, 48, 90, 56, 30, 62, 42, 26];
const hinhO = (x) => (x.muc === 'dong_tac' ? hinhDT(x) : el('img', { src: x.hinh, alt: '', class: x.dung ? 'tm-dung' : x.muc === 'do_vat' ? 'tm-o tm-vat' : 'tm-o' }));
/** Một thẻ thư mục. bia: các hình bìa, hoặc một phần tử thay cho hình; rỗng thì vẽ kiểu nhẹ. */
const the = ({ href, ten, dem, bia, lop = '', hinh }) => el('li', { class: `tm-the ${lop}${bia ? '' : ' tm-rong'}`.trim() }, el('a', { href }, el('span', { class: 'tm-bia', 'aria-hidden': 'true' }, bia || el('span', { class: 'tm-trong' }, hinh ? ic(hinh) : 'Chưa có món nào')), el('span', { class: 'tm-chu' }, el('b', {}, ten), el('small', {}, dem))));
const song = () => el('span', { class: 'tm-song' }, SONG.map((c) => el('i', { style: { '--c': c } })));
function theTM(m, mon) {
  const lon = m === 'ntv', bia = hinhBia(mon, lon ? 4 : 3), dem = CAC.filter(([k]) => mon[k]?.length).map(([k]) => `${mon[k].length} ${CHU_DEM[k]}`).join(', ');
  return the({ href: diaChi(m), ten: tenTM(m), dem: dem || 'Bấm để tạo món đầu tiên', lop: lon ? 'tm-lon' : '', bia: bia.length ? bia.map(hinhO) : mon.am_thanh?.length ? song() : null });
}
/** Trong một thư mục: sáu mục con, mục rỗng vẫn hiện để biết chỗ mà thêm. */
function veMuc() {
  const o = $('#kho-than'); tatNghe(); veThanh(); if (q) return veTim(o);
  o.replaceChildren(el('ul', { class: 'tm-luoi tm-muc' }, CAC.map(([k, ten, hinh]) => {
    const ds = dsNgan(k), bia = k === 'am_thanh' ? [] : hinhBia({ [k]: ds }, k === 'boi_canh' || k === 'hinh_anh' ? 2 : 3);
    return the({ href: diaChi(mo, k), ten, dem: ds.length ? `${ds.length} món` : 'Chưa có món nào', hinh, bia: !ds.length ? null : bia.length ? bia.map(hinhO) : k === 'am_thanh' ? song() : el('span', { class: 'tm-trong' }, ic(hinh)) });
  })));
}
/** Thẻ lớn cho thư mục có món và thư mục người dùng tự tạo; phong cách có sẵn còn rỗng thì gom thành hàng gợi ý ở dưới. */
function veMoiTM() {
  const o = $('#kho-than'); tatNghe(); veThanh(); if (q) return veTim(o);
  const xep = {}; for (const [k] of CAC) for (const x of monNgan(k)) ((xep[tmCua(x)] ??= {})[k] ??= []).push(x);
  const hien = dsTM().filter((x) => x.ma !== 'ntv' && (!x.san || xep[x.ma])).sort((a, b) => !!a.san - !!b.san), goi = dsTM().filter((x) => x.ma !== 'ntv' && x.san && !xep[x.ma]);
  o.replaceChildren(el('ul', { class: 'tm-luoi' }, theTM('ntv', xep.ntv ?? {}), hien.map((x) => theTM(x.ma, xep[x.ma] ?? {})), xep.chua && theTM('chua', xep.chua),
    el('li', { class: 'tm-the tm-moi' }, el('button', { type: 'button', onclick: () => hoiThuMuc({}, (ma) => { location.hash = diaChi(ma); }) }, ic('them'), el('b', {}, 'Thư mục mới'), el('small', {}, 'Đặt tên và tả phong cách 3D bạn muốn')))),
  ...(goi.length ? [el('h2', { class: 'tm-goi-dau' }, 'Phong cách gợi ý'), el('ul', { class: 'tm-goi' }, goi.map((x) => el('li', {}, el('a', { href: diaChi(x.ma) }, el('b', {}, x.ten), el('small', {}, x.ta)))))] : []));
}
/** Tìm trong cả kho hay cả thư mục đang mở: gom theo loại. Tìm cả kho thì dưới tên món ghi thư mục của nó. */
function veTim(o) {
  const ra = CAC.map(([k, ten]) => [k, ten, timMon(mo ? dsNgan(k) : monNgan(k), q)]).filter(([, , d]) => d.length);
  o.replaceChildren(...(ra.length ? ra.map(([k, ten, d]) => el('section', { class: 'tm-tim' }, el('h2', {}, `${ten} (${d.length})`), veDS(k, d, mo ? undefined : (x) => tenTM(tmCua(x))))) : [khoiTrong('hinh/nv-dom_dom.webp', 'Không tìm thấy', 'Thử một từ ngắn hơn.')]));
}
/** Ô lọc nhân vật theo ngăn: người, thú, xe... */
const locNV = () => { const ds = dsNgan('nhan_vat'), dem = (f) => ds.filter(f).length; return el('div', { class: 'am-loc' }, truong('Nhóm nhân vật', oChon([['', `Tất cả (${ds.length})`], ...(ds.some((x) => x.nguon === 'rieng') || loaiNV === 'rieng' ? [['rieng', `Của bạn (${dem((x) => x.nguon === 'rieng')})`]] : []), ...nganNV(ds).map((k) => [k, `${k} (${dem((x) => x.ngan === k)})`])], loaiNV, (m) => { loaiNV = m; veThan(); $('#kho-than .am-loc select')?.focus(); }))); };
/** Ô lọc động tác theo nhóm. */
const locDV = () => { const ds = dsNgan('do_vat'), cua = ds.filter((x) => !sanCo(x)).length, nhom = [...new Set(ds.filter(sanCo).map((x) => x.ngan))]; return el('div', { class: 'am-loc' }, truong('Nhóm đồ vật', oChon([['', `Tất cả (${ds.length})`], ['rieng', `Của bạn (${cua})`], ...nhom.map((k) => [k, `${k} (${ds.filter((x) => x.ngan === k).length})`])], loaiDV, (m) => { loaiDV = m; veThan(); $('#kho-than .am-loc select')?.focus(); }))); };
const locDT = () => { const ds = dsNgan('dong_tac'), cua = ds.filter((x) => !sanCo(x)).length, nhom = NHOM.map((k) => [k, ds.filter((x) => x.loai === k)]).filter(([, d]) => d.length); return el('div', { class: 'am-loc' }, truong('Nhóm động tác', oChon([['', `Tất cả (${ds.length})`], ['rieng', `Của bạn (${cua})`], ...nhom.map(([k, d]) => [k, `${d[0].tinh} (${d.length})`])], loaiDT, (m) => { loaiDT = m; veThan(); $('#kho-than .am-loc select')?.focus(); }))); };
/** Hàng lọc theo nhóm âm, kèm dung lượng kho. */
const locAm = () => el('div', { class: 'am-loc' }, oDoan('loai-am', [['', 'Tất cả'], ...Object.entries(KHO.am.loai).filter(([m]) => m === loaiAm || KHO.am.ds.some((x) => x.loai === m))], loaiAm, (m) => { loaiAm = m; veThan(); $(`[name=loai-am][value="${m}"]`).focus(); }), el('p', { class: 'mo nho' }, `Cả kho: ${KHO.am.ds.length} âm, ${nang(KHO.am.byte)} trên máy`));
/** Thanh dưới khi chọn nhiều món. */
function veThanh() {
  $('#kho-thanh')?.remove(); $('#kho-trang').classList.toggle('co-thanh', !!chonNhieu); if (!chonNhieu) return; const ds = dsNgan(ngan).filter((x) => chonNhieu.has(x.ma)), n = ds.length, an = ds.filter(sanCo).length;
  $('#kho-trang').append(el('div', { class: 'kho-thanh', id: 'kho-thanh' }, el('b', { role: 'status' }, n ? `Đã chọn ${n} món` : 'Bấm vào món để chọn'), nut('Chọn tất cả', () => { for (const x of timMon(dsNgan(ngan), q)) if (ngan !== 'dong_tac' || !sanCo(x)) chonNhieu.add(x.ma); veThan(); }), ngan === 'rac' ? [nut('Lấy lại', () => layLai(ds), { kieu: 'chinh', disabled: !n }), nut('Xóa hẳn', () => xoaHan(ds.filter((x) => !x.an)), { kieu: 'xau', disabled: !ds.some((x) => !x.an) })] : [nut('Xuất tệp chia sẻ', () => xuatTep(ds), { disabled: !n || an > 0, title: an ? 'Món có sẵn thì máy nào cũng có' : null }), nut(n && an === n ? 'Ẩn' : an ? 'Ẩn hoặc bỏ' : 'Bỏ vào thùng rác', () => boMon(ds), { kieu: 'xau', disabled: !n })]));
}
const xongChon = () => { chonNhieu = null; };

/* ── Việc với món ── */
const boMon = (ds) => lam(async () => {
  const x = ds[0], ma = ds.map((d) => d.ma);
  if (x.muc === 'logo') return hoi({ ten: 'Bỏ logo này?', than: el('p', {}, 'Phim đã làm vẫn giữ logo cũ. Muốn dùng lại thì chọn ảnh logo lần nữa.'), nut: 'Bỏ logo', dong: 'Giữ lại', xau: true, lam: async () => { await api.logo({ xoa: true }); await taiKho(); bao('Đã bỏ logo'); } });
  const vt = $$('#kho-than .mon,#kho-than li').findIndex((l) => l.contains(document.activeElement)); await api.tnXoa(ma); S.nv = S.nv.filter((n) => !ma.includes(n.ten)); S.bc = S.bc.filter((m) => !ma.includes(m)); luu(); xongChon(); await taiKho();
  ($$('#kho-than li .tron')[Math.max(0, vt)] ?? $('#kho-than')).focus?.();
  const an = ds.filter(sanCo).length; bao(ds.length > 1 ? (an === ds.length ? `Đã ẩn ${an} món` : an ? `Đã ẩn ${an} món, bỏ ${ds.length - an} món vào thùng rác` : `Đã bỏ ${ds.length} món vào thùng rác`) : x.nguon === 'rieng' ? `Đã bỏ ${x.ten} vào thùng rác` : `Đã ẩn ${x.ten}`, { nut: 'Hoàn tác', lam: () => layLai(ds) });
});
const layLai = (ds) => lam(async () => { await api.tnKhoiPhuc(ds.map((x) => x.ma)); xongChon(); await taiKho(); bao(ds.length > 1 ? `Đã lấy lại ${ds.length} món` : `${ds[0].ten} đã về chỗ cũ`); });
const xoaHan = (ds) => hoi({ ten: ds.length > 1 ? `Xóa hẳn ${ds.length} món?` : `Xóa hẳn ${ds[0].ten}?`, than: el('p', {}, 'Phim đã làm vẫn giữ nguyên. Xóa hẳn rồi không lấy lại được.'), nut: 'Xóa hẳn', dong: 'Giữ lại', xau: true, lam: async () => { await api.tnXoaHan(ds.map((x) => x.ma)); xongChon(); await taiKho(); bao('Đã xóa hẳn'); } });
const donRac = () => xoaHan(TN.rac);
const xuatTep = (ds) => lam(async () => { const r = await api.tnXuat(ds.map((x) => x.ma)), a = el('a', { href: r.tep, download: '' }); document.body.append(a); a.click(); a.remove(); bao('Đã xuất tệp .ntv. Gửi tệp này cho người khác, họ thả vào Kho là dùng được.'); });

/** Thả tệp ở ngăn nào cũng được: nhạc tự vào ngăn Âm thanh, hình và đồ vật tự vào ngăn của nó. */
const laAm = (ten, ngan) => /\.(mp3|wav|m4a|ogg|flac|wma|aac|opus)$/i.test(ten) || (ngan === 'am_thanh' && !/\.(ntv|glb|gltf|fbx|obj|ply|stl|zip|png|jpe?g|webp|heic|heif|avif)$/i.test(ten));
async function napTep(ds) {
  if (!ds.length) return;
  if (ngan === 'logo') return lam(async () => { await chonTepLogo(ds[0]); bao('Đã lưu logo. Phim sau sẽ dùng logo này.'); });
  const o = el('ul', { class: 'nap-ds' }), xong = [], trung = []; let nhac = '', baiHat = null; $('#kho-than').before(o); $('.kho').classList.add('dang-nap');
  for (const t of ds) {
    const chu = el('span', {}, `Đang thêm ${t.name}`), tk = el('div', { class: 'thanh', role: 'progressbar', 'aria-label': `Đang thêm ${t.name}`, 'aria-valuemin': 0, 'aria-valuemax': 100 }, el('i')), l = el('li', {}, chu, tk), amT = laAm(t.name, ngan); o.append(l);
    let dem = null; const phan = (p) => { tk.style.setProperty('--p', p * 100); tk.setAttribute('aria-valuenow', Math.round(p * 100)); if (p === 1 && !dem) { const t0 = Date.now(); tk.className = 'go'; dem = setInterval(() => { const w = TT.cho_nang?.find((c) => c.loai === 'mo_hinh'); chu.textContent = w ? `${t.name}: ${cauCho(w.cho)}` : `Đang chuyển đổi ${t.name}, đã ${lau((Date.now() - t0) / 1000)}. Tệp nặng có thể mất vài phút.`; }, 1000); chu.textContent = `Đang chuyển đổi ${t.name}`; } };
    try { const max = amT ? KHO.am.nang_nhat : TN.gioi_han.mb * 1048576; if (t.size > max) throw new Error(`Tệp này nặng hơn ${Math.round(max / 1048576)} MB. Hãy dùng bản nhẹ hơn.`); const r = amT ? await api.amNhap(t, ngan === 'am_thanh' ? loaiAm : '', phan) : await api.tnNhap(t, phan); l.remove(); if (r.trung?.length) trung.push({ t, ds: r.trung }); else { xong.push(r.ten ?? t.name); if (amT && r.loai === 'nhac') baiHat = r; } if (r.nhac) nhac = r.nhac; else if (amT && ngan !== 'am_thanh') nhac = `Đã thêm ${(r.ten ?? t.name).replace(/\.[^.]+$/, '')} vào ngăn Âm thanh`; await taiKho(); }
    catch (e) { l.className = 'xau'; tk.remove(); chu.textContent = `${t.name}: ${e.message}`; l.append(nutHinh('dong', 'Ẩn dòng này', () => { l.remove(); if (!o.children.length) o.remove(); })); } finally { clearInterval(dem); }
  }
  if (!o.children.length) o.remove(); $('.kho')?.classList.toggle('dang-nap', !!$('.nap-ds')); if (nhac) bao(nhac); else if (xong.length) bao(xong.length === 1 ? `Đã thêm ${xong[0].replace(/(\.dongtac)?\.[^.]+$/, '')} vào kho` : `Đã thêm ${xong.length} tệp vào kho`);
  if (baiHat && !trung.length) hoiTach(baiHat.ten);
  if (trung.length) { const ten = trung.flatMap((x) => x.ds.map((m) => m.ten)); hoi({ ten: ten.length > 1 ? `${ten.length} món đã có trong kho` : 'Món này đã có trong kho', than: el('p', {}, `${ten.slice(0, 6).join(', ')}${ten.length > 6 ? '...' : ''}. App chưa thêm lần nữa.`), nut: 'Vẫn thêm', dong: 'Thôi', lam: async () => { for (const x of trung) await api.tnNhap(x.t, undefined, x.ds.map((m) => m.i)); await taiKho(); bao('Đã thêm vào kho'); } }); }
}

/** Hộp xem một món: đưa vào phim, đổi tên, chỉnh, chia sẻ, bỏ. */
function xemMon(x) {
  const rieng = x.nguon === 'rieng', nv = x.muc === 'nhan_vat', bc = x.muc === 'boi_canh', dt = x.muc === 'dong_tac', h = $('#hop');
  const ten = el('input', { class: 'o', type: 'text', maxlength: x.muc === 'am_thanh' ? 60 : 40, value: x.ten }), chinh = x.chinh ? { co: 1, xoay: 0, lat: [0, 0], ...structuredClone(x.chinh) } : null; let loai = x.loai, doiChinh = false;
  const luuMon = async () => {
    const t = ten.value.trim(); if (!t) throw new Error('Hãy nhập tên.'); const doiTen = t !== x.ten, doiLoai = loai !== x.loai; if (!doiTen && !doiChinh && !doiLoai) return;
    if (x.muc === 'am_thanh') await api.amSua(x.ma, { ...(doiTen ? { ten: t } : {}), ...(doiLoai ? { loai } : {}) });
    else await api.tnSua(x.ma, { ...(doiTen ? { ten: t } : {}), ...(doiChinh ? { chinh } : {}) });
    Object.assign(x, { ten: t, loai }); doiChinh = false; await taiKho(); bao('Đã lưu');
  };
  /** Việc khác trong hộp cũng lưu tên và nét vừa chỉnh trước; lưu không được thì hộp vẫn mở. */
  const luuRoi = (f) => (e) => lam(async () => { await luuMon(); await f(); }, e.currentTarget);
  const vaoPhim = () => { h.close(); if (!duaVao(x)) return; dienForm({ ...S }, { hoiTruoc: false }); bao(dt ? `Đã đưa động tác ${x.ten} vào phim. Viết ai làm động tác này trong lời kể.` : `Đã đưa ${x.ten} vào phim`); };
  const ct = rieng && (nv || bc) ? KHO.rieng.find((c) => c.ma === x.ma) : null, mau = (KHO.mau ?? []).find((c) => c.ma === x.ma);
  const iMau = el('input', { type: 'color', value: chinh?.mau ?? '#2d61e0', 'aria-label': 'Màu phủ', oninput: () => { chinh.mau = iMau.value; doiChinh = true; } }), oMau = chinh && el('div', { class: 'chinh-mau' }, congTac('Phủ một màu', 'Tắt thì giữ màu gốc của món', !!chinh.mau, (c) => { chinh.mau = c ? iMau.value : null; iMau.hidden = !c; doiChinh = true; }), iMau); iMau.hidden = !chinh?.mau;
  const kich = el('p', { class: 'mo nho' }), veKich = () => { if (!x.goc) return; const k = chinh.co; kich.textContent = `Trong phim: ngang ${so(x.goc[0] * k)} m, dài ${so(x.goc[1] * k)} m, cao ${so(x.goc[2] * k)} m. Xe trong phim dài chừng 4 m.`; };
  const thuc = [dt ? xemDT(x) : x.muc !== 'am_thanh' ? el('div', { class: `xem-hinh${nv ? ' nv' : x.muc === 'do_vat' ? ' ca-mon' : ''}` }, x.hinh ? el('img', { src: x.hinh, alt: x.ten }) : ic('kho')) : el('div', { class: 'xem-am' }, nutNghe(api.uAm(x), x.ten), el('span', { class: 'mo' }, tinhMon(x))), !dt && x.tinh && el('p', { class: 'mo' }, x.tinh),
    rieng && x.muc !== 'logo' ? [truong('Tên', ten), el('p', { class: 'mo nho' }, 'Viết đúng tên này trong lời kể thì phim dùng món này.')] : '',
    rieng && nv && truong('Thư mục phong cách', oChon([['', 'Chưa xếp thư mục'], ...(KHO.phong_cach ?? []).map((y) => [y.ma, y.ten])], x.pc, (v) => lam(async () => { await api.phongCach({ chuyen: x.ma, vao: v }); await taiKho(); bao('Đã chuyển thư mục'); }))),
    rieng && x.muc === 'am_thanh' && truong('Loại', oChon(Object.entries(KHO.am.loai), x.loai, (v) => { loai = v; })),
    chinh && x.muc === 'do_vat' && [el('label', { class: 'truong' }, el('span', {}, 'Cỡ'), keo(el('input', { type: 'range', 'aria-label': 'Cỡ', min: -2, max: 2, step: .02, value: Math.log10(chinh.co), oninput: (e) => { chinh.co = +(10 ** +e.target.value).toPrecision(3); doiChinh = true; keo(e.target); veKich(); } }))), kich, el('div', { class: 'hai' }, truong('Xoay', oChon([0, 45, 90, 135, 180, 225, 270, 315].concat([0, 45, 90, 135, 180, 225, 270, 315].includes(chinh.xoay) ? [] : [chinh.xoay]).map((g) => [String(g), `${g} độ`]), String(chinh.xoay), (v) => { chinh.xoay = +v; doiChinh = true; })), truong('Dựng lại cho đứng', oChon([['0,0', 'Giữ nguyên'], ['90,0', 'Ngả ra sau'], ['270,0', 'Ngả ra trước'], ['0,90', 'Nghiêng trái'], ['0,270', 'Nghiêng phải'], ['180,0', 'Lộn ngược']], chinh.lat.join(), (v) => { chinh.lat = v.split(',').map(Number); doiChinh = true; }))), oMau],
    el('div', { class: 'nut-hang xem-nut' }, x.muc !== 'logo' && nut('Đưa vào phim', luuRoi(vaoPhim), { hinh: 'them_vao' }), ct && nut('Chỉnh hình', () => { h.close(); if (ct.nan || ct.nan_xe || ct.tep) return moNan({ ct: { ...ct, ten: ten.value.trim() || x.ten }, hinhCu: x.hinh }); moXuong({ ...ct, ten: ten.value.trim() || x.ten, nhom: x.muc, hinhCu: x.hinh }); }, { hinh: 'but' }), (ct && !ct.nan && !ct.nan_xe && !ct.tep || mau) && nut('Tạo bản khác', () => { h.close(); moXuong({ ...(ct ?? mau), ma: undefined, ten: '', nhom: x.muc, hinhCu: x.hinh }); }, { hinh: 'cop' }), x.muc === 'am_thanh' && x.cong_thuc && [nut('Chỉnh âm', () => { h.close(); moXuong({ ...x.cong_thuc, ma: x.ma, ten: ten.value.trim() || x.ten, ngan: x.loai, nhom: 'am' }); }, { hinh: 'but' }), nut('Tạo bản khác', () => { h.close(); moXuong({ ...x.cong_thuc, ten: '', ngan: x.loai, nhom: 'am' }); }, { hinh: 'cop' })], rieng && x.muc !== 'logo' && nut('Chia sẻ', luuRoi(() => xuatTep([x])), { hinh: 'xuat' }), x.muc === 'logo' && nut('Đổi logo', () => { h.close(); chonTep(); }, { hinh: 'lai' }), (rieng || !dt) && nut(rieng ? 'Bỏ vào thùng rác' : 'Ẩn món này', () => { h.close(); boMon([x]); }, { kieu: 'xau', hinh: rieng ? 'xoa' : 'an' }))];
  if (chinh) veKich();
  hoi({ ten: x.ten, than: thuc, nut: rieng && x.muc !== 'logo' ? 'Lưu' : undefined, dong: 'Đóng', lam: luuMon });
}
