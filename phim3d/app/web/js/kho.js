// Trang Kho tài nguyên: nhân vật, bối cảnh, đồ vật 3D, động tác, ảnh, âm thanh, logo, thùng rác. Thêm, đổi tên, chỉnh, chia sẻ, bỏ và lấy lại.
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
let khung = null, ngan = 'nhan_vat', q = '', loaiAm = '', loaiNV = '', thuMuc = null, loaiDT = '', loaiDV = '', chonNhieu = null;   // chonNhieu: Set mã khi đang chọn nhiều món
const rac = () => [...TN.rac, ...TN.mon.filter((x) => x.an).map((x) => ({ ...x, anh: (x.muc === 'boi_canh' ? layBC(x.ma) : layNV(x.ma))?.hinh ?? x.anh }))];
const dsNgan = (k) => (k === 'rac' ? rac() : monNgan(k));
const CAC = [...NGAN, ['rac', 'Thùng rác', 'xoa', '']];

export function dung(k, m) {
  khung = k; chonNhieu = null; q = ''; if (m && CAC.some(([x]) => x === m)) ngan = m; else if (!CAC.some(([x]) => x === ngan)) ngan = 'nhan_vat';
  const tep = el('input', { type: 'file', id: 'tep', multiple: true, class: 'an', tabindex: -1, 'aria-label': 'Chọn tệp để thêm vào kho', onchange: () => { const ds = [...tep.files]; tep.value = ''; napTep(ds); } });
  k.append(el('div', { class: 'trang', id: 'kho-trang', ondragover: (e) => { if ([...e.dataTransfer.types].includes('Files')) { e.preventDefault(); $('#kho-trang').classList.add('keo'); } }, ondragleave: (e) => { if (!$('#kho-trang').contains(e.relatedTarget)) $('#kho-trang').classList.remove('keo'); }, ondrop: (e) => { e.preventDefault(); $('#kho-trang').classList.remove('keo'); napTep([...e.dataTransfer.files]); } },
    el('div', { class: 'tren' }, el('h1', { tabindex: -1 }, 'Kho tài nguyên'), el('label', { class: 'tim' }, el('span', { class: 'an' }, 'Tìm trong kho'), ic('tim'), el('input', { class: 'o', type: 'search', id: 'tim-kho', placeholder: 'Tìm trong kho', oninput: (e) => { q = e.target.value.trim(); veThan(); } })), el('span', { id: 'kho-nut', class: 'kho-nut' }), tep),
    el('div', { class: 'kho' }, el('div', { class: 'ngan', id: 'ngan', role: 'tablist', 'aria-label': 'Loại tài nguyên', 'aria-orientation': 'vertical' }), el('div', { id: 'kho-than', role: 'tabpanel', tabindex: -1 })), el('p', { class: 'kho-tha' }, 'Thả tệp vào đây để thêm vào kho')));
  ve();
}
export function roi() { khung = null; tatNghe(); }
export function capNhat(loai) { if (khung && loai === 'kho') ve(); }

function ve() { veNgan(); veThan(); if (ngan === 'dong_tac') veConThieu(); }
function doiNgan(k) { ngan = k; q = ''; chonNhieu = null; $('#tim-kho').value = ''; $$('.nap-ds li.xau').forEach((l) => l.remove()); history.replaceState(null, '', `#kho/${k}`); tatNghe(); ve(); $(`#ng-${k}`).focus(); }
function veNgan() {
  const c = CAC;
  $('#ngan').replaceChildren(...c.map(([k, t, i]) => el('button', { type: 'button', role: 'tab', id: `ng-${k}`, 'aria-controls': 'kho-than', 'aria-selected': String(k === ngan), tabindex: k === ngan ? 0 : -1, onclick: () => doiNgan(k), onkeydown: (e) => { const n = c.length, j = c.findIndex(([x]) => x === ngan), m = { ArrowDown: j + 1, ArrowRight: j + 1, ArrowUp: j - 1, ArrowLeft: j - 1, Home: 0, End: n - 1 }[e.key]; if (m === undefined) return; e.preventDefault(); doiNgan(c[(m + n) % n][0]); } }, ic(i), t, el('span', {}, dsNgan(k).length))));
  $('#kho-than').setAttribute('aria-labelledby', `ng-${ngan}`);
  const dn = $('#ngan'), nay = $(`#ng-${ngan}`); if (dn.scrollWidth > dn.clientWidth) dn.scrollLeft = nay.offsetLeft - dn.offsetLeft - (dn.clientWidth - nay.offsetWidth) / 2; // màn hẹp: ngăn đang mở luôn nằm trong màn
  const co = dsNgan(ngan).length, chu = NGAN.find(([k]) => k === ngan)?.[3], o = $('#kho-nut');
  if (chonNhieu) return o.replaceChildren(nut('Thôi chọn', () => { chonNhieu = null; ve(); }));
  o.replaceChildren(...[(ngan === 'dong_tac' ? dsNgan(ngan).filter((x) => !sanCo(x)).length : co) > 1 && ngan !== 'logo' && nut('Chọn nhiều', () => { chonNhieu = new Set(); ve(); }), ngan === 'rac' ? nut('Dọn sạch thùng rác', donRac, { kieu: 'xau', disabled: !TN.rac.length }) : ngan === 'am_thanh' && KHO.am.tao_duoc ? [nut('Tạo âm', () => moXuong({ nhom: 'am' })), nut('Thêm tệp âm', chonTep, { kieu: 'chinh', hinh: 'them' })] : nut(chu, them, { kieu: 'chinh', hinh: 'them' })].flat().filter(Boolean));
}
const chonTep = () => { const t = $('#tep'); t.accept = ngan === 'am_thanh' ? 'audio/*,video/*,.ntv' : ngan === 'do_vat' ? '.glb,.gltf,.fbx,.obj,.ply,.stl,.zip,.ntv' : ngan === 'dong_tac' ? '.json,.ntv' : ngan === 'logo' ? 'image/png,image/jpeg,image/webp' : 'image/*,.ntv'; t.multiple = ngan !== 'logo'; t.click(); };
function them() { if (ngan === 'nhan_vat') return moNan({ phong_cach: thuMuc || '' }); if ( ngan === 'boi_canh') return moXuong({ nhom: ngan }); chonTep(); }

/* ── Thân ── */
const tinhMon = (x) => x.tinh || { do_vat: x.kich ? `${so(x.kich[0])} × ${so(x.kich[1])} × ${so(x.kich[2])} m` : 'Đồ vật 3D', hinh_anh: x.rong ? `${x.rong} × ${x.cao}` : 'Ảnh của bạn', am_thanh: `${KHO.am.loai[x.loai]}, ${so(x.dai ?? 0, 1)} giây`, logo: 'Đang dùng', boi_canh: { san: 'Có sẵn', mau: 'Có sẵn', rieng: 'Của bạn' }[x.nguon] }[x.muc] || '';
const tick = (x) => chonNhieu && el('label', { class: 'mon-tick' }, el('input', { type: 'checkbox', checked: chonNhieu.has(x.ma), 'aria-label': `Chọn ${x.ten}`, onchange: (e) => { if (e.target.checked) chonNhieu.add(x.ma); else chonNhieu.delete(x.ma); veThanh(); } }));
const sanCo = (x) => x.nguon === 'san' || x.nguon === 'mau'; // món có sẵn chỉ ẩn, không bao giờ mất
const nBo = (x) => (chonNhieu ? tick(x) : x.muc === 'dong_tac' && sanCo(x) ? '' : nutHinh(sanCo(x) ? 'an' : 'xoa', `${sanCo(x) ? 'Ẩn' : 'Bỏ'} ${x.ten}`, () => boMon([x])));
const nXem = (x, ...con) => el('button', { type: 'button', class: 'mon-xem', 'aria-label': `Xem ${x.ten}`, onclick: () => (chonNhieu ? (chonNhieu.has(x.ma) ? chonNhieu.delete(x.ma) : chonNhieu.add(x.ma), veThan()) : xemMon(x)) }, con);
const sap = () => Array.from({ length: 160 }, (_, i) => i);
function veThan() {
  const o = $('#kho-than'), am = ngan === 'am_thanh', nv = ngan === 'nhan_vat', dt = ngan === 'dong_tac', ds = timMon(dsNgan(ngan), q).filter((x) => (am ? !loaiAm || x.loai === loaiAm : dt ? (!chonNhieu || !sanCo(x)) && (!loaiDT || (loaiDT === 'rieng' ? !sanCo(x) : x.loai === loaiDT)) : ngan === 'do_vat' ? !loaiDV || (loaiDV === 'rieng' ? !sanCo(x) : x.ngan === loaiDV) : !nv || ((thuMuc === null || x.pc === thuMuc) && (!loaiNV || (loaiNV === 'rieng' ? x.nguon === 'rieng' : x.ngan === loaiNV))))); tatNghe();
  if (!ds.length) { const T = { rac: ['Thùng rác trống', 'Món nào bỏ đi sẽ nằm ở đây 30 ngày, lấy lại lúc nào cũng được.'], do_vat: ['Chưa có đồ vật nào', 'Thêm tệp GLB, FBX, OBJ, STL từ máy, rồi gọi tên nó trong lời kể.'], dong_tac: ['Chưa có động tác nào của bạn', 'Lấy động tác từ video ở mục Cover, rồi thả tệp .dongtac.json vào đây.'], hinh_anh: ['Chưa có ảnh nào', 'Thêm ảnh để dựng thành biển quảng cáo, băng rôn trong phim.'], am_thanh: ['Chưa có âm nào', 'Thêm nhạc, tiếng động từ máy, rồi gọi tên trong lời kể.'], logo: ['Chưa có logo', 'Chọn một lần, phim nào cũng đóng logo được.'] }[ngan] ?? ['Ngăn này trống', 'Các món đã ẩn nằm trong Thùng rác.'];
    o.replaceChildren(khoiTrong(ngan === 'rac' ? 'hinh/nv-te.webp' : 'hinh/nv-dom_dom.webp', ...(q || am && loaiAm || nv && loaiNV || dt && loaiDT && loaiDT !== 'rieng' ? ['Không tìm thấy', 'Thử một từ ngắn hơn, hoặc chọn nhóm khác.'] : nv && thuMuc !== null ? ['Thư mục này còn trống', 'Bấm Tạo nhân vật để tạo nhân vật theo phong cách của thư mục.'] : T))); if (am && loaiAm) o.prepend(locAm()); if (nv) { if (loaiNV) o.prepend(locNV()); o.prepend(hangPC()); } if (dt && !chonNhieu) o.prepend(locDT()); if (ngan === 'do_vat') o.prepend(locDV()); return veThanh(); }
  let l;
  if (ngan === 'nhan_vat') l = el('ul', { class: 'ke-ds' }, ds.map((x) => el('li', { class: 'mon' }, nXem(x, el('div', { class: 'dung' }, el('img', { src: x.hinh ?? HINH_DU, alt: '', loading: 'lazy', class: x.dung ? '' : 'vuong' }))), el('div', { class: 'duoi' }, el('div', {}, el('b', {}, x.ten), el('small', { title: x.tinh }, veDau(x.tinh) || (x.nguon === 'rieng' ? 'Của bạn' : ''))), nBo(x)))));
  else if (ngan === 'am_thanh') l = el('ul', { class: 'am-ds' }, ds.map((x, n) => el('li', {}, nutNghe(api.uAm(x), x.ten), el('div', { class: 't' }, el('b', {}, x.ten), el('small', { class: 'mo nho' }, tinhMon(x))), el('div', { class: 'song', 'aria-hidden': 'true' }, sap().map((i) => el('i', { style: { '--c': Math.round(18 + Math.abs(Math.sin(i * .9 * (1 + n * .31)) * Math.cos(i * .37 + 1 + n)) * 72) } }))), chonNhieu ? tick(x) : [nutHinh('but', `Sửa ${x.ten}`, () => xemMon(x)), nBo(x)])));
  else if (ngan === 'rac') l = el('ul', { class: 'am-ds' }, ds.map((x) => el('li', {}, (x.anh ?? x.hinh) ? el('img', { class: 'rac-hinh', src: x.anh ?? x.hinh, alt: '' }) : el('span', { class: 'rac-hinh' }, ic(NGAN.find(([k]) => k === x.muc)?.[2] ?? 'kho')), el('div', { class: 'rac-chu' }, el('b', {}, x.ten), el('small', { class: 'mo nho' }, `${NGAN.find(([k]) => k === x.muc)?.[1] ?? 'Món'}, ${x.an ? 'có sẵn, đang ẩn' : `bỏ ${baoGio(x.xoa_luc).toLowerCase()}, còn giữ ${x.con_ngay} ngày`}`)), chonNhieu ? tick(x) : [nut('Lấy lại', () => layLai([x])), !x.an && nutHinh('dong', `Xóa hẳn ${x.ten}`, () => xoaHan([x]))])));
  else l = el('ul', { class: `ke-ds anh-ds${dt ? ' dt-ds' : ''}` }, ds.map((x) => el('li', { class: 'mon' }, nXem(x, dt ? hinhDT(x) : el('div', { class: `anh vat${ngan === 'logo' ? ' logo-o' : ngan === 'do_vat' ? ' vat3d' : ''}` }, x.hinh ? el('img', { src: x.hinh, alt: '', loading: 'lazy' }) : ic('nui'))), el('div', { class: 'duoi' }, el('div', {}, el('b', {}, x.ten), el('small', { title: tinhMon(x) }, ngan === 'boi_canh' ? veDau(tinhMon(x)) : tinhMon(x))), nBo(x)))));
  o.replaceChildren(...(am ? [locAm(), l] : nv ? [hangPC(), locNV(), l] : dt && !chonNhieu ? [locDT(), l] : ngan === 'do_vat' ? [locDV(), l] : [l])); veThanh();
}
/** Hàng thư mục phong cách. thuMuc: null là tất cả, '' là nhân vật chưa xếp vào thư mục nào. */
const hangPC = () => {
  const ds = dsNgan('nhan_vat'), dem = (k) => ds.filter((x) => x.pc === k).length, pc = KHO.phong_cach ?? [], chua = dem(''), nay = pc.find((x) => x.ma === thuMuc), o = (k, ten, n) => el('li', {}, el('button', { type: 'button', 'aria-pressed': String(thuMuc === k), onclick: () => { thuMuc = k; loaiNV = ''; veThan(); $('#kho-than .pc-ds [aria-pressed=true]')?.focus(); } }, ic('kho'), ten, el('small', {}, n)));
  if (thuMuc && !nay) thuMuc = null;
  return el('div', {}, el('ul', { class: 'pc-ds', 'aria-label': 'Thư mục phong cách' }, o(null, 'Tất cả', ds.length), (chua > 0 || thuMuc === '') && o('', 'Chưa xếp thư mục', chua), pc.map((x) => o(x.ma, x.ten, dem(x.ma))), el('li', {}, el('button', { type: 'button', onclick: () => hoiThuMuc({}, (ma) => { thuMuc = ma; veThan(); }) }, ic('them'), 'Thư mục mới'))),
    nay && el('div', { class: 'pc-ta' }, el('p', { class: 'mo' }, nay.ta || 'Chưa tả phong cách.'), !nay.san && [nut('Sửa thư mục', () => hoiThuMuc(nay), { hinh: 'but' }), nut('Xóa thư mục', () => hoi({ ten: `Xóa thư mục ${nay.ten}?`, than: el('p', {}, 'Nhân vật bên trong vẫn còn, chuyển về Chưa xếp thư mục.'), nut: 'Xóa thư mục', dong: 'Giữ lại', xau: true, lam: async () => { await api.phongCach({ xoa: nay.ma }); thuMuc = null; await taiKho(); bao('Đã xóa thư mục'); } }), { hinh: 'xoa' })]));
};
/** Ô lọc nhân vật theo ngăn: người, thú, xe... */
const locNV = () => { const ds = dsNgan('nhan_vat').filter((x) => thuMuc === null || x.pc === thuMuc), dem = (f) => ds.filter(f).length; return el('div', { class: 'am-loc' }, truong('Nhóm nhân vật', oChon([['', `Tất cả (${ds.length})`], ...(ds.some((x) => x.nguon === 'rieng') || loaiNV === 'rieng' ? [['rieng', `Của bạn (${dem((x) => x.nguon === 'rieng')})`]] : []), ...nganNV(ds).map((k) => [k, `${k} (${dem((x) => x.ngan === k)})`])], loaiNV, (m) => { loaiNV = m; veThan(); $('#kho-than .am-loc select')?.focus(); }))); };
/** Ô lọc động tác theo nhóm. */
const locDV = () => { const ds = dsNgan('do_vat'), cua = ds.filter((x) => !sanCo(x)).length, nhom = [...new Set(ds.filter(sanCo).map((x) => x.ngan))]; return el('div', { class: 'am-loc' }, truong('Nhóm đồ vật', oChon([['', `Tất cả (${ds.length})`], ['rieng', `Của bạn (${cua})`], ...nhom.map((k) => [k, `${k} (${ds.filter((x) => x.ngan === k).length})`])], loaiDV, (m) => { loaiDV = m; veThan(); $('#kho-than .am-loc select')?.focus(); }))); };
const locDT = () => { const ds = dsNgan('dong_tac'), cua = ds.filter((x) => !sanCo(x)).length, nhom = NHOM.map((k) => [k, ds.filter((x) => x.loai === k)]).filter(([, d]) => d.length); return el('div', { class: 'am-loc' }, truong('Nhóm động tác', oChon([['', `Tất cả (${ds.length})`], ['rieng', `Của bạn (${cua})`], ...nhom.map(([k, d]) => [k, `${d[0].tinh} (${d.length})`])], loaiDT, (m) => { loaiDT = m; veThan(); $('#kho-than .am-loc select')?.focus(); }))); };
/** Hàng lọc theo nhóm âm, kèm dung lượng kho. */
const locAm = () => el('div', { class: 'am-loc' }, oDoan('loai-am', [['', 'Tất cả'], ...Object.entries(KHO.am.loai).filter(([m]) => m === loaiAm || KHO.am.ds.some((x) => x.loai === m))], loaiAm, (m) => { loaiAm = m; veThan(); $(`[name=loai-am][value="${m}"]`).focus(); }), el('p', { class: 'mo nho' }, `${KHO.am.ds.length} âm, ${nang(KHO.am.byte)} trên máy`));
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
