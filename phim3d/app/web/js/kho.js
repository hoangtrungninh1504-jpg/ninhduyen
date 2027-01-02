// Trang Kho tài nguyên: màn đầu là các thư mục, mở thư mục ra là sáu mục (nhân vật, bối cảnh, đồ vật 3D, động tác, ảnh, âm thanh), mở mục ra mới tới món. Logo và thùng rác dùng chung cho cả kho. Thêm, đổi tên, chỉnh, chia sẻ, bỏ và lấy lại.
import { api } from './api.js';
import { $, $$, bao, baoGio, congTac, el, hoi, ic, keo, khoiTrong, lam, lau, nang, nut, nutHinh, nutNghe, oChon, so, tatNghe, truong, veDau } from './chung.js';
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
let khung = null, mo = null, ngan = null, q = '', nhomLoc = '', xepTheo = '', dangHien = [], chonNhieu = null;   // chonNhieu: Set mã khi đang chọn nhiều món
/* TẠM, chỉ để chụp hai phương án cho người dùng chọn: ?kieu=b là danh mục theo hàng, còn lại là thẻ. Chọn xong thì bỏ dòng này cùng phần của phương án kia. */
const KIEU_B = new URLSearchParams(location.search).get('kieu') === 'b';
const CAC = NGAN.filter(([k]) => k !== 'logo'), CHUNG = ['rac', 'logo'], laNgan = (k) => CAC.some(([x]) => x === k);
const rac = () => [...TN.rac, ...TN.mon.filter((x) => x.an).map((x) => ({ ...x, anh: (x.muc === 'boi_canh' ? layBC(x.ma) : layNV(x.ma))?.hinh ?? x.anh }))];
const dsTM = () => KHO.phong_cach ?? [], tmNay = () => dsTM().find((x) => x.ma === mo);
/** Thư mục của một món: món có sẵn của app nằm hết trong Hoạt hình NTV, món của người dùng chưa xếp thì là 'chua'. */
const tmCua = (x) => { const m = sanCo(x) ? 'ntv' : x.muc === 'nhan_vat' ? x.pc : x.phong_cach; return dsTM().some((y) => y.ma === m) ? m : 'chua'; };
const tenTM = (m) => (m === 'chua' ? 'Chưa xếp thư mục' : m === 'rac' ? 'Thùng rác' : m === 'logo' ? 'Logo' : dsTM().find((x) => x.ma === m)?.ten ?? '');
const dsNgan = (k) => (k === 'rac' ? rac() : k === 'logo' ? monNgan(k) : monNgan(k).filter((x) => tmCua(x) === mo));
const diaChi = (m, k) => `#kho${m ? `/${m}${k ? `/${k}` : ''}` : ''}`;

export function dung(k, m) {
  khung = k; chonNhieu = null; q = ''; nhomLoc = ''; xepTheo = ''; const n = location.hash.split('/')[2];
  if (laNgan(m)) { ngan = m; mo = 'ntv'; if (!dsNgan(m).length) mo = 'chua'; history.replaceState(null, '', diaChi(mo, ngan)); } // lối tắt từ trang khác chỉ nêu loại: mở thẳng thư mục đang có loại đó
  else if (CHUNG.includes(m)) mo = ngan = m;
  else { mo = m === 'chua' || dsTM().some((x) => x.ma === m) ? m : null; ngan = mo && laNgan(n) ? n : null; }
  const tep = el('input', { type: 'file', id: 'tep', multiple: true, class: 'an', tabindex: -1, 'aria-label': 'Chọn tệp để thêm vào kho', onchange: () => { const ds = [...tep.files]; tep.value = ''; napTep(ds); } });
  k.append(el('div', { class: 'trang', id: 'kho-trang', ondragover: (e) => { if ([...e.dataTransfer.types].includes('Files')) { e.preventDefault(); $('#kho-trang').classList.add('keo'); } }, ondragleave: (e) => { if (!$('#kho-trang').contains(e.relatedTarget)) $('#kho-trang').classList.remove('keo'); }, ondrop: (e) => { e.preventDefault(); $('#kho-trang').classList.remove('keo'); napTep([...e.dataTransfer.files]); } },
    el('div', { class: 'tm-thanh' }, el('div', { class: 'tm-dau', id: 'tm-dau' }), el('label', { class: 'tim' }, el('span', { class: 'an' }, 'Tìm trong kho'), ic('tim'), el('input', { class: 'o', type: 'search', id: 'tim-kho', placeholder: !mo ? 'Tìm trong cả kho' : laNgan(ngan) ? 'Tìm trong mục' : CHUNG.includes(mo) ? 'Tìm' : 'Tìm trong thư mục', oninput: (e) => { q = e.target.value.trim(); veThan(); } })), el('div', { id: 'tm-loc' }), el('div', { id: 'tm-xep' }), el('div', { id: 'kho-nut' }), tep),
    el('div', { class: 'tm-phu' }, el('p', { class: 'mo', id: 'tm-ta' }), el('div', { id: 'tm-phu' })), el('div', { class: 'kho' }, el('div', { id: 'kho-than', tabindex: -1 })), el('p', { class: 'kho-tha' }, 'Thả tệp vào đây để thêm vào kho')));
  ve();
}
export function roi() { khung = null; tatNghe(); }
export function capNhat(loai) { if (khung && loai === 'kho') { if (mo && mo !== 'chua' && !CHUNG.includes(mo) && !tmNay()) { location.hash = '#kho'; return; } ve(); } }

function ve() { veDauTM(); veNut(); veThan(); if (ngan === 'dong_tac') veConThieu(); }
/** Thanh đầu trang: đường dẫn bấm được từng tầng ở trên, tên chỗ đang xem ở dưới. Dòng nhạt dưới thanh nói về chỗ đang xem. */
function veDauTM() {
  const o = $('#tm-dau'), coTro = o.contains(document.activeElement), muc = laNgan(ngan) && tenMuc(ngan), x = !muc && tmNay(), ve = (href, chu) => el('li', {}, el('a', { href }, chu), ic('phai'));
  o.replaceChildren(...[mo && el('nav', { 'aria-label': 'Đường dẫn' }, el('ol', { class: 'tm-duong' }, ve('#kho', 'Kho tài nguyên'), muc && ve(diaChi(mo), tenTM(mo)))), el('h1', { tabindex: -1 }, muc || (mo ? tenTM(mo) : 'Kho tài nguyên'))].filter(Boolean)); if (coTro) $('h1', o).focus();
  const mon = CAC.reduce((n, [k]) => n + monNgan(k).length, 0);
  $('#tm-ta').textContent = !mo ? `${dsTM().length} thư mục, ${mon} món` : x ? (x.ma === 'ntv' ? `Mọi món có sẵn của app. ${x.ta}` : x.ta || 'Chưa tả phong cách.') : ngan === 'am_thanh' ? `${dsNgan(ngan).length} món. Cả kho có ${KHO.am.ds.length} âm, ${nang(KHO.am.byte)} trên máy` : muc ? `${dsNgan(ngan).length} món` : mo === 'chua' ? 'Món của bạn chưa nằm trong thư mục nào.' : mo === 'rac' ? 'Món bỏ đi được giữ 30 ngày.' : 'Logo đóng vào phim.';
}
const xoaTM = (x) => hoi({ ten: `Xóa thư mục ${x.ten}?`, than: el('p', {}, 'Món bên trong vẫn còn, chuyển về Chưa xếp thư mục.'), nut: 'Xóa thư mục', dong: 'Giữ lại', xau: true, lam: async () => { await api.phongCach({ xoa: x.ma }); location.hash = '#kho'; await taiKho(); bao('Đã xóa thư mục'); } });
const tenMuc = (k) => NGAN.find(([x]) => x === k)?.[1];
/** Các ô lọc, sắp xếp, nút chính trên thanh, và nút phụ ở dòng dưới. Chỗ của từng thứ cố định ở mọi tầng. */
function veNut() {
  const chinh = $('#kho-nut'), phu = $('#tm-phu'), ds = laNgan(ngan) ? dsNgan(ngan) : [], loc = ds.length ? dsNhom(ds) : [], nho2 = (...a) => { const n = nut(...a); n.classList.add('tm-nho'); return n; };
  const xep = !mo ? [['', 'Thứ tự sẵn'], ['ten', 'Tên A đến Z'], ['nhieu', 'Nhiều món trước']] : ds.length ? [['', 'Thứ tự sẵn'], ['ten', 'Tên A đến Z'], ['moi', 'Mới thêm trước']] : null;
  $('#tm-loc').replaceChildren(...(loc.length ? [oChon([['', 'Tất cả nhóm'], ...loc], nhomLoc, (m) => { nhomLoc = m; veThan(); }, { 'aria-label': 'Lọc theo nhóm' })] : []));
  $('#tm-xep').replaceChildren(...(xep ? [oChon(xep, xepTheo, (m) => { xepTheo = m; veThan(); }, { 'aria-label': 'Sắp xếp' })] : []));
  const them2 = mo === 'rac' ? nut('Dọn sạch', donRac, { kieu: 'xau', disabled: !TN.rac.length }) : !mo ? nut('Thư mục mới', () => hoiThuMuc({}, (ma) => { location.hash = diaChi(ma); }), { kieu: 'chinh', hinh: 'them' }) : ngan ? nutThem().at(-1) : nut('Tạo nhân vật', () => moNan({ phong_cach: tmNay()?.ma ?? '' }), { kieu: 'chinh', hinh: 'them' });
  chinh.replaceChildren(them2);
  const x = !ngan && tmNay(), chonDuoc = (ngan === 'dong_tac' ? ds.filter((y) => !sanCo(y)) : ngan === 'rac' ? rac() : ds).length > 1;
  phu.replaceChildren(...[!mo && nho2('Logo', () => { location.hash = '#kho/logo'; }, { hinh: 'logo' }), !mo && nho2(`Thùng rác (${rac().length})`, () => { location.hash = '#kho/rac'; }, { hinh: 'xoa' }),
    x && !x.san && nho2('Sửa thư mục', () => hoiThuMuc(x), { hinh: 'but' }), x && !x.san && nho2('Xóa thư mục', () => xoaTM(x), { hinh: 'xoa', kieu: 'xau' }),
    ngan === 'am_thanh' && nutThem().length > 1 && nho2('Tạo âm', () => moXuong({ nhom: 'am' }), { hinh: 'them' }), chonNhieu ? nho2('Thôi chọn', () => { chonNhieu = null; ve(); }) : chonDuoc && nho2('Chọn nhiều', () => { chonNhieu = new Set(); ve(); })].filter(Boolean));
}
/** Các nhóm lọc được của mục đang mở, kèm số món. Mục ít món thì khỏi lọc. */
function dsNhom(ds) {
  if (ds.length <= 10 || !['nhan_vat', 'do_vat', 'dong_tac', 'am_thanh'].includes(ngan)) return [];
  const dem = (f) => ds.filter(f).length, cua = dem((x) => !sanCo(x)), nhom = ngan === 'nhan_vat' ? nganNV(ds).map((k) => [k, k]) : ngan === 'do_vat' ? [...new Set(ds.filter(sanCo).map((x) => x.ngan))].map((k) => [k, k]) : ngan === 'dong_tac' ? NHOM.map((k) => [k, ds.find((x) => x.loai === k)?.tinh]) : Object.entries(KHO.am.loai);
  return [cua > 0 && cua < ds.length && ['rieng', `Của bạn (${cua})`], ...nhom.map(([k, ten]) => { const n = dem((x) => (ngan === 'dong_tac' || ngan === 'am_thanh' ? x.loai : x.ngan) === k); return n && [k, `${ten} (${n})`]; })].filter(Boolean);
}
const xepTen = (a, b) => a.ten.localeCompare(b.ten, 'vi');
const sapXep = (ds) => (xepTheo === 'ten' ? [...ds].sort(xepTen) : xepTheo === 'moi' ? [...ds].sort((a, b) => (b.luc ?? 0) - (a.luc ?? 0)) : ds);
/** Nút tạo, thêm của ngăn đang mở. */
const nutThem = () => (ngan === 'am_thanh' && KHO.am.tao_duoc ? [nut('Tạo âm', () => moXuong({ nhom: 'am' })), nut('Thêm tệp âm', chonTep, { kieu: 'chinh', hinh: 'them' })] : [nut(NGAN.find(([k]) => k === ngan)?.[3], them, { kieu: 'chinh', hinh: 'them' })]);
const chonTep = () => { const t = $('#tep'); t.accept = ngan === 'am_thanh' ? 'audio/*,video/*,.ntv' : ngan === 'do_vat' ? '.glb,.gltf,.fbx,.obj,.ply,.stl,.zip,.ntv' : ngan === 'dong_tac' ? '.json,.ntv' : ngan === 'logo' ? 'image/png,image/jpeg,image/webp' : 'image/*,.ntv'; t.multiple = ngan !== 'logo'; t.click(); };
function them() { if (ngan === 'nhan_vat') return moNan({ phong_cach: tmNay()?.ma ?? '' }); if (ngan === 'boi_canh') return moXuong({ nhom: ngan }); chonTep(); }
/** Bấm thêm ngay trên hàng của một mục rỗng: mở mục đó rồi mở luôn chỗ thêm. */
const themVao = (k) => { addEventListener('hashchange', () => setTimeout(them), { once: true }); location.hash = diaChi(mo, k); };

/* ── Thân ── */
const tinhMon = (x) => x.tinh || { do_vat: x.kich ? `${so(x.kich[0])} × ${so(x.kich[1])} × ${so(x.kich[2])} m` : 'Đồ vật 3D', hinh_anh: x.rong ? `${x.rong} × ${x.cao}` : 'Ảnh của bạn', am_thanh: `${KHO.am.loai[x.loai]}, ${so(x.dai ?? 0, 1)} giây`, logo: 'Đang dùng', boi_canh: { san: 'Có sẵn', mau: 'Có sẵn', rieng: 'Của bạn' }[x.nguon] }[x.muc] || '';
const tick = (x) => chonNhieu && el('label', { class: 'mon-tick' }, el('input', { type: 'checkbox', checked: chonNhieu.has(x.ma), 'aria-label': `Chọn ${x.ten}`, onchange: (e) => { if (e.target.checked) chonNhieu.add(x.ma); else chonNhieu.delete(x.ma); veThanh(); } }));
const sanCo = (x) => x.nguon === 'san' || x.nguon === 'mau'; // món có sẵn chỉ ẩn, không bao giờ mất
const nBo = (x) => (chonNhieu ? tick(x) : x.muc === 'dong_tac' && sanCo(x) ? '' : nutHinh(sanCo(x) ? 'an' : 'xoa', `${sanCo(x) ? 'Ẩn' : 'Bỏ'} ${x.ten}`, () => boMon([x])));
const nXem = (x, ...con) => el('button', { type: 'button', class: 'mon-xem', 'aria-label': `Xem ${x.ten}`, onclick: () => (chonNhieu ? (chonNhieu.has(x.ma) ? chonNhieu.delete(x.ma) : chonNhieu.add(x.ma), veThan()) : xemMon(x)) }, con);
const sap = () => Array.from({ length: 160 }, (_, i) => i);
function veThan() {
  if (!mo) return veMoiTM(); if (!ngan) return veMuc(); tatNghe();
  const o = $('#kho-than'), dt = ngan === 'dong_tac', ds = sapXep(timMon(dsNgan(ngan), q).filter((x) => (!chonNhieu || !dt || !sanCo(x)) && (!nhomLoc || (nhomLoc === 'rieng' ? !sanCo(x) : (dt || ngan === 'am_thanh' ? x.loai : x.ngan) === nhomLoc))));
  dangHien = ds;
  if (laNgan(ngan) && ngan !== 'am_thanh') { const tong = dsNgan(ngan).length; $('#tm-ta').textContent = ds.length === tong ? `${tong} món` : `${ds.length} trên ${tong} món`; }
  if (!ds.length) {
    const t = tmNay(), rong = !dsNgan(ngan).length, T = { rac: ['Thùng rác trống', 'Món nào bỏ đi sẽ nằm ở đây 30 ngày, lấy lại lúc nào cũng được.'], logo: ['Chưa có logo', 'Chọn một lần, phim nào cũng đóng logo được.'], nhan_vat: ['Chưa có nhân vật', t ? `Tả vài chữ hoặc thêm ảnh mẫu, Claude sẽ tạo theo phong cách ${t.ten}.` : 'Tả vài chữ hoặc thêm ảnh mẫu, Claude sẽ tạo cho bạn.'], boi_canh: ['Chưa có bối cảnh', 'Tạo nơi câu chuyện diễn ra, như khu rừng, con phố.'], do_vat: ['Chưa có đồ vật', 'Thêm tệp GLB, FBX, OBJ, STL từ máy, rồi gọi tên nó trong lời kể.'], dong_tac: ['Chưa có động tác', 'Lấy động tác từ video ở mục Cover, rồi thêm tệp .dongtac.json vào đây.'], hinh_anh: ['Chưa có ảnh', 'Thêm ảnh để dựng thành biển quảng cáo, băng rôn trong phim.'], am_thanh: ['Chưa có âm thanh', 'Thêm nhạc, tiếng động từ máy, rồi gọi tên trong lời kể.'] }[ngan];
    o.replaceChildren(rong ? khoiTrong(ngan === 'rac' ? 'hinh/nv-te.webp' : 'hinh/nv-dom_dom.webp', T[0], T[1], ngan !== 'rac' && el('div', { class: 'tm-moi-nut' }, nutThem())) : khoiTrong('hinh/nv-dom_dom.webp', 'Không tìm thấy', 'Thử một từ ngắn hơn, hoặc chọn nhóm khác.')); return veThanh();
  }
  o.replaceChildren(veDS(ngan, ds)); veThanh();
}
/** Danh sách món của một ngăn. ghi(x): dòng chữ nhỏ thay cho tính cách, dùng khi tìm trong mọi thư mục. */
function veDS(ngan, ds, ghi) {
  let l;
  if (!['am_thanh', 'rac'].includes(ngan)) l = el('ul', { class: 'tm-luoi tm-mon' }, ds.map((x) => el('li', { class: `mon${chonNhieu?.has(x.ma) ? ' tm-chon' : ''}` }, nXem(x, hinhO(x)), el('div', { class: 'duoi' }, el('div', {}, el('b', {}, x.ten), el('small', { title: x.tinh || tinhMon(x) }, ghi?.(x) ?? (veDau(tinhMon(x)) || (x.nguon === 'rieng' ? 'Của bạn' : '')))), nBo(x)))));
  else if (ngan === 'am_thanh') l = el('ul', { class: 'am-ds' }, ds.map((x, n) => el('li', {}, nutNghe(api.uAm(x), x.ten), el('div', { class: 't' }, el('b', {}, x.ten), el('small', { class: 'mo nho' }, ghi?.(x) ?? tinhMon(x))), el('div', { class: 'song', 'aria-hidden': 'true' }, sap().map((i) => el('i', { style: { '--c': Math.round(18 + Math.abs(Math.sin(i * .9 * (1 + n * .31)) * Math.cos(i * .37 + 1 + n)) * 72) } }))), chonNhieu ? tick(x) : [nutHinh('but', `Sửa ${x.ten}`, () => xemMon(x)), nBo(x)])));
  else l = el('ul', { class: 'am-ds' }, ds.map((x) => el('li', {}, (x.anh ?? x.hinh) ? el('img', { class: 'rac-hinh', src: x.anh ?? x.hinh, alt: '' }) : el('span', { class: 'rac-hinh' }, ic(NGAN.find(([k]) => k === x.muc)?.[2] ?? 'kho')), el('div', { class: 'rac-chu' }, el('b', {}, x.ten), el('small', { class: 'mo nho' }, `${NGAN.find(([k]) => k === x.muc)?.[1] ?? 'Món'}, ${x.an ? 'có sẵn, đang ẩn' : `bỏ ${baoGio(x.xoa_luc).toLowerCase()}, còn giữ ${x.con_ngay} ngày`}`)), chonNhieu ? tick(x) : [nut('Lấy lại', () => layLai([x])), !x.an && nutHinh('dong', `Xóa hẳn ${x.ten}`, () => xoaHan([x]))])));
  return l;
}

/* ── Màn đầu: các thư mục ── */
const CHU_DEM = { nhan_vat: 'nhân vật', boi_canh: 'bối cảnh', do_vat: 'đồ vật', dong_tac: 'động tác', hinh_anh: 'ảnh', am_thanh: 'âm thanh' };
/** Hình bìa: lấy mỗi nhóm một món cho bìa đủ kiểu, nhân vật trước, rồi đồ vật, ảnh, bối cảnh. */
function hinhBia(mon, n) {
  const co = ['nhan_vat', 'do_vat', 'hinh_anh', 'boi_canh', 'dong_tac'].flatMap((k) => mon[k] ?? []).filter((x) => x.hinh), nhom = new Map(); for (const x of co) { const k = `${x.muc} ${x.ngan ?? x.loai ?? ''}`; (nhom.get(k) ?? nhom.set(k, []).get(k)).push(x); }
  const ds = [...nhom.values()].map((d, i) => (d.length > 8 ? [...d.slice(i), ...d.slice(0, i)] : d)), ra = []; for (let i = 0; ra.length < Math.min(n, co.length); i++) for (const d of ds) if (d[i] && ra.length < n) ra.push(d[i]); return ra;
}
/** Một ô hình: mọi món cùng nền, cùng cách cắt, dù là nhân vật tách nền, đồ vật, ảnh hay dáng động tác. */
const hinhO = (x) => el('span', { class: `tm-o${x.muc === 'dong_tac' ? ' tm-dt' : x.muc === 'nhan_vat' || x.muc === 'do_vat' || x.muc === 'logo' ? ' tm-tron' : ''}${x.muc === 'logo' ? ' tm-logo' : x.muc === 'nhan_vat' ? ' tm-nv' : ''}` }, x.muc === 'dong_tac' ? hinhDT(x) : x.hinh || x.muc === 'nhan_vat' ? el('img', { src: x.hinh ?? HINH_DU, alt: '', loading: 'lazy' }) : ic(NGAN.find(([k]) => k === x.muc)?.[2] ?? 'kho'));
const oTrong = (n) => Array.from({ length: Math.max(0, n) }, () => el('span', { class: 'tm-o tm-de' }));
/** Bìa: một ô lớn và ba ô nhỏ, luôn đủ bốn ô. Thư mục rỗng thì chỉ có viền và biểu tượng. */
const veBia = (ds, hinh, ta) => el('span', { class: `tm-bia${ds.length ? '' : ` tm-bia-rong${ta ? ' tm-bia-ta' : ''}`}`, 'aria-hidden': 'true' }, ds.length ? [ds.map(hinhO), oTrong(4 - ds.length)] : [ic(hinh), ta && el('small', {}, ta)]);
const dem = (mon) => CAC.reduce((n, [k]) => n + (mon[k]?.length ?? 0), 0);
const taDem = (mon) => CAC.filter(([k]) => mon[k]?.length).map(([k]) => `${mon[k].length} ${CHU_DEM[k]}`).join(', ') || 'Chưa có món nào';
const soMon = (n) => (n ? [el('strong', {}, n), ' món'] : 'Chưa có món');
/** Âm thanh không có hình: mượn ô có biểu tượng loa. */
const bia = (mon, n) => { const ds = hinhBia(mon, n); return ds.length ? ds : (mon.am_thanh ?? []).slice(0, n); };

/** Trong một thư mục: sáu mục con, mục rỗng vẫn hiện để biết chỗ mà thêm. */
function veMuc() {
  const o = $('#kho-than'); tatNghe(); veThanh(); if (q) return veTim(o); const ds = CAC.map(([k, ten, hinh, them]) => ({ k, ten, hinh, them, mon: dsNgan(k) }));
  if (KIEU_B) return o.replaceChildren(el('ul', { class: 'tm-hang tm-hang-muc' }, ds.map(({ k, ten, hinh, them: chu, mon }) => el('li', { class: mon.length ? '' : 'tm-rong' }, el('a', { href: diaChi(mo, k) }, ic(hinh), el('b', {}, ten), el('span', { class: 'tm-dai', 'aria-hidden': 'true' }, bia({ [k]: mon }, 8).map(hinhO)), el('span', { class: 'tm-so' }, soMon(mon.length)), ic('phai')), !mon.length && nut(chu, () => themVao(k), { hinh: 'them' })))));
  o.replaceChildren(el('ul', { class: 'tm-luoi tm-sau' }, ds.map(({ k, ten, hinh, mon }) => el('li', { class: `tm-the${mon.length ? '' : ' tm-rong'}` }, el('a', { href: diaChi(mo, k) }, veBia(bia({ [k]: mon }, 4), hinh), el('span', { class: 'tm-chu' }, el('b', {}, ten), el('small', {}, soMon(mon.length))))))));
}
/** Màn đầu: Hoạt hình NTV, thư mục tự tạo, thư mục có sẵn đã có món, Chưa xếp, rồi thư mục có sẵn còn rỗng. */
function veMoiTM() {
  const o = $('#kho-than'); tatNghe(); veThanh(); if (q) return veTim(o);
  const xep = {}; for (const [k] of CAC) for (const x of monNgan(k)) ((xep[tmCua(x)] ??= {})[k] ??= []).push(x);
  const bac = (x) => (x.ma === 'ntv' ? 0 : !x.san ? 1 : x.ma === 'chua' ? 3 : x.n ? 2 : 4), ds = [...dsTM(), ...(xep.chua ? [{ ma: 'chua', ten: tenTM('chua'), ta: 'Món của bạn chưa nằm trong thư mục nào.', san: true }] : [])].map((x) => ({ ...x, mon: xep[x.ma] ?? {}, n: dem(xep[x.ma] ?? {}) }));
  ds.sort((a, b) => !a.n - !b.n || (xepTheo === 'ten' ? xepTen(a, b) : xepTheo === 'nhieu' ? b.n - a.n : bac(a) - bac(b)));
  if (KIEU_B) return o.replaceChildren(el('div', { class: 'tm-cot', 'aria-hidden': 'true' }, el('span', {}, 'Thư mục'), el('span', {}), CAC.map(([k]) => el('span', {}, CHU_DEM[k].replace(/^./, (c) => c.toUpperCase())))),
    el('ul', { class: 'tm-hang' }, ds.map((x) => el('li', { class: x.n ? '' : 'tm-rong' }, el('a', { href: diaChi(x.ma), 'aria-label': `${x.ten}, ${taDem(x.mon)}` }, el('span', { class: 'tm-ten' }, el('b', {}, x.ten), el('small', {}, x.ta)), el('span', { class: 'tm-dai' }, bia(x.mon, 8).map(hinhO)), x.n ? CAC.map(([k]) => el('span', { class: `tm-n${x.mon[k] ? '' : ' tm-khong'}` }, x.mon[k]?.length ?? 0)) : el('span', { class: 'tm-chua' }, 'Chưa có món'), el('span', { class: 'tm-tong' }, soMon(x.n)))))));
  o.replaceChildren(el('ul', { class: 'tm-luoi' }, ds.map((x) => el('li', { class: `tm-the${x.n ? '' : ' tm-rong'}` }, el('a', { href: diaChi(x.ma), title: taDem(x.mon) }, veBia(bia(x.mon, 4), 'kho', x.ta), el('span', { class: 'tm-chu' }, el('b', {}, x.ten), el('small', {}, soMon(x.n))))))));
}
/** Tìm trong cả kho hay cả thư mục đang mở: gom theo loại. Tìm cả kho thì dưới tên món ghi thư mục của nó. */
function veTim(o) {
  const ra = CAC.map(([k, ten]) => [k, ten, timMon(mo ? dsNgan(k) : monNgan(k), q)]).filter(([, , d]) => d.length);
  o.replaceChildren(...(ra.length ? ra.map(([k, ten, d]) => el('section', { class: 'tm-tim' }, el('h2', {}, `${ten} (${d.length})`), veDS(k, sapXep(d), mo ? undefined : (x) => tenTM(tmCua(x))))) : [khoiTrong('hinh/nv-dom_dom.webp', 'Không tìm thấy', 'Thử một từ ngắn hơn.')]));
}
/** Thanh dưới khi chọn nhiều món. */
function veThanh() {
  $('#kho-thanh')?.remove(); $('#kho-trang').classList.toggle('co-thanh', !!chonNhieu); if (!chonNhieu) return; const ds = dsNgan(ngan).filter((x) => chonNhieu.has(x.ma)), n = ds.length, an = ds.filter(sanCo).length;
  $('#kho-trang').append(el('div', { class: 'kho-thanh', id: 'kho-thanh' }, el('b', { role: 'status' }, n ? `Đã chọn ${n} món` : 'Bấm vào món để chọn'), nut('Chọn tất cả', () => { for (const x of dangHien) chonNhieu.add(x.ma); veThan(); }), ngan === 'rac' ? [nut('Lấy lại', () => layLai(ds), { kieu: 'chinh', disabled: !n }), nut('Xóa hẳn', () => xoaHan(ds.filter((x) => !x.an)), { kieu: 'xau', disabled: !ds.some((x) => !x.an) })] : [nut('Xuất tệp chia sẻ', () => xuatTep(ds), { disabled: !n || an > 0, title: an ? 'Món có sẵn thì máy nào cũng có' : null }), nut(n && an === n ? 'Ẩn' : an ? 'Ẩn hoặc bỏ' : 'Bỏ vào thùng rác', () => boMon(ds), { kieu: 'xau', disabled: !n })]));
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
    try { const max = amT ? KHO.am.nang_nhat : TN.gioi_han.mb * 1048576; if (t.size > max) throw new Error(`Tệp này nặng hơn ${Math.round(max / 1048576)} MB. Hãy dùng bản nhẹ hơn.`); const r = amT ? await api.amNhap(t, ngan === 'am_thanh' && nhomLoc !== 'rieng' ? nhomLoc : '', phan) : await api.tnNhap(t, phan); l.remove(); if (r.trung?.length) trung.push({ t, ds: r.trung }); else { xong.push(r.ten ?? t.name); if (amT && r.loai === 'nhac') baiHat = r; } if (r.nhac) nhac = r.nhac; else if (amT && ngan !== 'am_thanh') nhac = `Đã thêm ${(r.ten ?? t.name).replace(/\.[^.]+$/, '')} vào ngăn Âm thanh`; await taiKho(); }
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
