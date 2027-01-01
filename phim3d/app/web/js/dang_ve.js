// Trang Đang vẽ phim: một phim từ lúc chờ tới lượt cho tới khi xong, lỗi hoặc dừng. Cập nhật tại chỗ, chỉ dựng lại khi đổi giai đoạn.
import { api } from './api.js';
import { $, $$, bao, daiPhim, docTo, el, giay, hoi, icPhat, itDong, keGon, khoiTrong, lam, lau, nut, nutHinh, svg } from './chung.js';
import { TT, dangLam, daXem, docLoi, giaiDoan, dsBoiCanh, dsNhanVat, layBC, layNV, layViec, lenh, capNhat as hoiMay, tenNet, tachGio, tenPhim, tiLe, uocViet } from './trang_thai.js';
import { S, dienForm, tuPhim } from './lam_phim.js';
import { khungThay, moChieu, xemKichBan } from './phong_chieu.js';
import { boVaoRac } from './thu_vien.js';
import { lamBuoc } from './cai_dat.js';

export const TEN = 'Đang vẽ phim';
let goc = null, idNay = '', khoa = '', bang = null, khoaBang = '', dsChuong = null, cuNay = -1, chuongTruoc = -2, xeO = 0, xeChay = 0, henKhung = null, hGiay = null, mocDoc = null;   // mocDoc: [mã phim, mốc 25, 50, 75% đã đọc to]
const HINH_CU = new Map();   // mã phim -> Map(số cú -> canvas chụp từ khung đang vẽ)

export function dung(k, id) { goc = k; idNay = id; khoa = ''; bang = null; khoaBang = ''; cuNay = -1; xeO = 0; capNhat(); if (id && !layViec(id)) hoiMay(); clearInterval(hGiay); hGiay = setInterval(() => { if (!TT.mat) capChu(viec()); }, 1000); }
/** Ảnh xem thử Claude đang soi: { khoa: phim, lượt làm và chương; luc, lan, hinh }. Giữ ảnh cũ tới khi ảnh mới tải xong trọn vẹn. */
let xemNay = null, xemTai = '';
export function roi() { boBanDau(); clearInterval(hGiay); clearTimeout(henKhung); henKhung = null; cancelAnimationFrame(xeChay); goc = null; khoa = ''; }
const viec = () => layViec(idNay) ?? (idNay ? null : dangLam() ?? [...TT.viec].sort((a, b) => b.tao_luc - a.tao_luc)[0]);

export function capNhat(loai) {
  if (!goc || loai === 'kho') return; const v = viec();
  if (!v) { if (khoa !== 'trong') { khoa = 'trong'; goc.replaceChildren(el('div', { class: 'trang' }, khoiTrong('hinh/nv-dom_dom.webp', idNay ? 'Không thấy phim này' : 'Chưa có phim nào đang vẽ', idNay ? 'Có thể phim đã bị xóa.' : 'Kể một câu là máy bắt đầu làm.', el('a', { class: 'nut chinh', href: '#lam-phim' }, 'Kể chuyện mới')))); } return; }
  if (!idNay) idNay = v.id; // khóa vào phim này, để phim xong thì trang không tự nhảy sang phim khác
  const gd = giaiDoan(v), k = [v.id, gd, v.trang_thai, v.loi, v.nhac_ve, JSON.stringify(v.da_thay ?? '')].join('|');
  taiBang(v, gd);
  if (k !== khoa) { const doiPhim = !khoa.startsWith(v.id); khoa = k; dungKhung(v, gd, doiPhim); }
  capChu(v); capTienDo(v, gd); capCho(v); capBanDau(v, gd);
  if (gd === 'xong') daXem(v.id);
}

/* ── Bảng cú máy: có sẵn khi phim qua bước duyệt, hoặc khi máy chủ ghi xong danh sách cú trước lúc vẽ ── */
async function taiBang(v, gd) {
  if (v.chuong) return taiChuong(v);
  const co = v.co_phan_canh || v.co_cu, kb = co ? `${v.id}|${v.cu_luc ?? 0}|${v.co_phan_canh ? 1 : 0}|${gd === 'xong'}` : '';
  if (!co || kb === khoaBang) return; khoaBang = kb;
  try { const b = await api.phanCanh(v.id); if (khoaBang !== kb || !goc) return; if (!b.cu?.length) return; bang = { ...b, coHinh: !!v.co_phan_canh }; khoa = ''; capNhat(); } catch { /* phim không có bảng: dải hiện bốn chặng */ }
}

/* Phim dài: dải dưới là các chương thay cho các cú máy, có hình của chương nào đã vẽ. */
async function taiChuong(v) {
  const kb = `${v.id}|${v.chuong.luc ?? 0}|${v.chuong.xong}`; if (!v.chuong.tong || kb === khoaBang) return; khoaBang = kb;
  try { const b = await api.danY(v.id); if (khoaBang !== kb || !goc) return; dsChuong = { id: v.id, ds: b.chuong }; khoa = ''; capNhat(); } catch { /* chưa có dàn ý */ }
}
const chuongCua = (v) => (v.chuong && dsChuong?.id === v.id ? dsChuong.ds : null);

const CHU = { cho: 'Đang chờ tới lượt', viet: 'Claude đang viết cảnh', dung: 'Đang dựng cảnh', ve: 'Đang vẽ phim', ghep: 'Đang ghép tiếng', duyet: 'Chờ bạn xem phân cảnh', xong: 'Phim xong rồi', loi: 'Chưa làm được phim', huy: 'Đã dừng vẽ', gian_doan: 'Phim đang dở' };
const CHANG = [['Claude viết cảnh', 'viet'], ['Dựng cảnh', 'dung'], ['Vẽ từng hình', 've'], ['Ghép tiếng', 'ghep']];
const xeCua = (v) => { const n = v.nhan_vat?.[0], x = n && layNV(n.ten, v), m = x?.dung && x.hinh; return m || 'hinh/nv-ho.webp'; };

/** Nơi của phim khi Claude chưa viết cảnh và người dùng để Claude chọn: chỉ nhận khi lời kể nói rõ đúng một nơi, còn lại để trống chứ không vẽ bừa. */
const noiNho = new Map();
export function noiTrongKe(ke) {
  const s = String(ke ?? '').slice(0, 4000).normalize('NFC').toLowerCase(), k = `${s.length}|${s}`; if (noiNho.has(k)) return noiNho.get(k);
  const ten = dsBoiCanh().filter((x) => s.includes(x.ten.normalize('NFC').toLowerCase())).sort((a, b) => b.ten.length - a.ten.length), rieng = ten.filter((x) => !['rung', 'pho'].includes(x.ma)), co = [/(?<!\p{L})rừng(?!\p{L})/u.test(s) && 'rung', /(?<!\p{L})(phố|ngã tư)(?!\p{L})/u.test(s) && 'pho'].filter(Boolean);
  const khac = /(?<!\p{L})(đêm|tối|tuyết|biển|đảo|sa mạc|hoàng hôn|trăng|noel|giáng sinh|tết|halloween)(?!\p{L})/u.test(s), r = rieng.length ? (rieng.length === 1 ? rieng[0].ma : null) : co.length === 1 && !khac ? co[0] : null;
  if (noiNho.size > 200) noiNho.clear(); noiNho.set(k, r); return r;
}
/** Nơi của cú thứ cu trong so cú. Cảnh Claude đã viết nói đúng nhất, rồi tới nơi người dùng chọn, rồi lời kể. */
function noiCua(v, cu, so) {
  const noi = v.noi_canh?.length ? v.noi_canh : v.boi_canh && v.boi_canh !== 'tu_chon' ? [v.boi_canh, ...(v.boi_canh_them ?? [])] : null;
  return noi ? noi[Math.min(noi.length - 1, Math.floor(cu * noi.length / so))] : noiTrongKe(v.prompt);
}
const nenTrong = () => el('div', { class: 'day nen-trong', style: { position: 'absolute', inset: 0, background: 'linear-gradient(#cfe3f7 0 58%, #e9e2cf 58%)' } });
/** Mã hoặc tên nhân vật -> hình đứng được trong cảnh phác. Phân cảnh ghi tên, dàn ý ghi mã. */
const vaiPhac = (ds, v) => { const kho = dsNhanVat({ caAn: true }), co = new Set(); return ds.flatMap((m) => String(m).split(' trên ')).map((m) => kho.find((x) => x.ma === m || x.ten === m) ?? layNV(m, v)).filter((x) => x.dung && !co.has(x.ma) && co.add(x.ma)).slice(0, 3); };
/** Cảnh phác khi chưa có ảnh thật. o.noi, o.vai: nơi và nhân vật của đúng chương hay cú đó; không có thì lấy của phim, phim nhiều nơi thì cú thứ cu trong so cú lấy nơi ứng với chỗ của nó. */
function lopPhac(v, { noi, vai, cu = 0, so = 1 } = {}) {
  const bc = layBC(noi ?? noiCua(v, cu, so))?.hinh, ds = vaiPhac(vai ?? (v.nhan_vat ?? []).map((n) => n.ten), v), n = ds.length;
  return el('div', { class: 'lop-hinh' }, bc ? el('img', { class: 'day', src: bc, alt: '' }) : nenTrong(), ds.map((x, i) => el('img', { class: `nv${!x.xe && i < n - 1 || !x.xe && n === 1 ? ' lat' : ''}`, src: x.hinh, alt: '', style: { left: `${n === 1 ? 50 : n === 2 ? [30, 70][i] : [22, 50, 78][i]}%`, ...(x.dv ? { width: 'auto', height: '88%' } : { width: n > 2 ? '34%' : null }) } })));
}
const phacChuong = (c) => ({ noi: c.noi, vai: c.vai });
const lopAnh = (src, v, o) => { const l = el('div', { class: 'lop-hinh' }), i = el('img', { class: 'day', src, alt: '', loading: 'lazy', onerror: () => l.replaceWith(lopPhac(v, o)) }); l.append(i); return l; };
function lopCanvas(c) { const m = el('canvas', { width: c.width, height: c.height }); m.getContext('2d').drawImage(c, 0, 0); return el('div', { class: 'lop-hinh' }, m); }
/** Hình của cú i: ảnh từ máy chủ, không có thì khung đã chụp lúc vẽ qua, không nữa thì cảnh phác. */
function lopCu(v, i) {
  const q = bang?.cu[i], o = { noi: q?.boi_canh, vai: q?.ai?.length ? q.ai : undefined, cu: i, so: bang?.cu.length ?? 1 }; if (bang?.coHinh) return lopAnh(api.uCu(v, i, bang.luc), v, o);
  const c = HINH_CU.get(v.id)?.get(i); return c ? lopCanvas(c) : lopPhac(v, o);
}

/** Hình riêng cho từng chặng khi chưa biết các cú máy: trang lời kể, bối cảnh trống, nhân vật trong bối cảnh, sóng âm. */
function lopChang(v, i) {
  if (i === 0) return el('div', { class: 'lop-hinh trang-ke' }, el('p', {}, keGon(v.prompt)));
  if (i === 3) return el('div', { class: 'lop-hinh song-am' }, Array.from({ length: 34 }, (_, k) => el('i', { style: { '--c': Math.round(18 + Math.abs(Math.sin(k * .9) * Math.cos(k * .37 + 1)) * 72) } })));
  return lopPhac(v, { vai: i === 1 ? [] : undefined });
}

/** Phim đã tới chặng nào trong bốn chặng, kể cả khi lỗi hay dừng giữa chừng. */
const changCua = (v, gd) => ({ viet: 0, dung: 1, ve: 2, ghep: 3, xong: 4, duyet: 1 })[gd] ?? (gd === 'cho' ? -1 : v.khung > 0 && v.tong ? 2 : v.co_canh ? 1 : 0);

function dungKhung(v, gd, doiPhim) {
  const f = document.activeElement, dung_ = !doiPhim && goc.contains(f) && f.closest('.loi-ke-ben,.kh') ? f.dataset.k ?? f.tagName : '';
  cuNay = -1; chuongTruoc = -2; clearTimeout(henKhung); henKhung = null;
  const dang = ['cho', 'viet', 'dung', 've', 'ghep'].includes(gd), l = gd === 'loi' ? docLoi(v) : null, chu = el('div', { class: 'loi-ke-ben' });
  const coCanh = (gd !== 'loi' || v.chuong) && v.co_canh ? 'Làm tiếp' : 'Làm lại';
  const giu = v.ghep ? 'Các phim gốc vẫn còn nguyên. Lúc khác bấm Làm lại là ghép lại, không tốn lượt Claude.' : v.co_canh ? 'Lời kể và phần đã làm vẫn được giữ. Lúc khác bấm Làm tiếp là chạy tiếp.' : 'Lời kể vẫn được giữ. Lúc khác bấm Làm lại, Claude viết lại từ đầu.';
  const chay = (f, chuBao) => (e) => lam(async () => { await lenh(f); if (chuBao) bao(chuBao); }, e.currentTarget);
  const lamLai = nut(coCanh, chay(() => api.lamLai(v.id)), { kieu: ['dang_nhap', 'chua_cai', 'model'].includes(l?.ma) ? 'can-mang' : 'chinh can-mang' });
  const suaKe = !v.ghep && nut('Sửa lời kể', () => dienForm(tuPhim(v)));
  const NUT = {
    duyet: [el('a', { class: 'nut chinh', href: `#phan-canh/${v.id}` }, 'Xem phân cảnh'), nut('Vẽ cả phim', chay(() => api.vePhim(v.id)), { kieu: 'can-mang' })],
    xong: [nut('Xem phim', () => moChieu(v.id), { kieu: 'chinh' }), el('a', { class: 'nut', href: '#lam-phim' }, 'Kể chuyện mới'), (v.co_phan_canh || bang) && el('a', { class: 'nut', href: `#phan-canh/${v.id}` }, 'Sửa phân cảnh')],
    loi: [l?.ma === 'dang_nhap' && nut('Đăng nhập Claude', () => lamBuoc({ viec: 'dang-nhap' }), { kieu: 'chinh' }), l?.ma === 'chua_cai' && el('a', { class: 'nut chinh', href: '#cai-dat' }, 'Mở Cài đặt'), l?.ma === 'model' && nut('Để app tự chọn Claude', () => { S.model = 'tu_dong'; dienForm({ ...tuPhim(v), model: 'tu_dong' }); }, { kieu: 'chinh' }), lamLai, suaKe],
    huy: [lamLai, suaKe], gian_doan: [lamLai, suaKe],
  };
  chu.append(el('h1', { tabindex: -1 }, v.ghep && gd === 'ghep' ? 'Đang ghép phim' : CHU[gd]), el('p', { class: 'so-lon ten-phim' }, tenPhim(v)), el('p', { class: 'so-lon', id: 've-so' }), el('p', { class: 'mo nho', id: 've-phu' }),
    l ? el('div', { class: 'khung-loi', role: 'alert' }, l.cau) : '', khungThay(v) ?? '',
    el('div', { class: 'hang' }, dang ? [el('a', { class: 'nut chinh', href: '#lam-phim', 'data-k': 'ke' }, el('span', {}, 'Kể chuyện khác', el('span', { class: 'rong' }, ' trong lúc chờ'))), nut(gd === 'cho' ? 'Bỏ khỏi hàng chờ' : 'Dừng vẽ', () => hoi({ ten: gd === 'cho' ? 'Bỏ phim này khỏi hàng chờ?' : 'Dừng vẽ phim này?', than: el('p', {}, giu), nut: gd === 'cho' ? 'Bỏ khỏi hàng chờ' : 'Dừng vẽ', dong: { cho: 'Để nguyên', viet: 'Để Claude viết tiếp' }[gd] ?? 'Vẽ tiếp', xau: true, lam: () => lenh(() => api.huy(v.id)) }), { kieu: 'can-mang', 'data-k': 'dung' })] : [...(NUT[gd] ?? []), !dang && v.co_canh && ['loi', 'huy', 'gian_doan'].includes(gd) && nut('Lời kể và ghi chú', () => xemKichBan(v)), ['loi', 'huy', 'gian_doan'].includes(gd) && nut('Xóa', () => boVaoRac([v.id], `Đã bỏ “${tenPhim(v)}” vào Thùng rác`).then(() => { location.hash = '#thu-vien'; }), { kieu: 'can-mang' })]),
    l?.chiTiet ? el('details', {}, el('summary', {}, 'Chi tiết để gửi người hỗ trợ'), el('p', { tabindex: 0 }, l.chiTiet)) : '',
    el('ul', { class: 'cho-ds', id: 've-cho', 'aria-label': 'Phim đang chờ' }));

  const phac = !['xong', 'duyet'].includes(gd), chNay = chuongCua(v)?.[Math.max(0, (v.chuong.nay ?? 1) - 1)], lop = () => (gd === 'xong' ? (v.co_bia ? lopAnh(api.uBia(v), v) : lopPhac(v)) : bang ? lopCu(v, 0) : v.co_bia && (gd === 'duyet' || v.goc) ? lopAnh(api.uBia(v), v) : lopPhac(v, chNay && phacChuong(chNay)));
  const kh = el(gd === 'xong' ? 'button' : 'div', { class: 'kh lon', id: 've-hinh', style: { '--q': '0%' }, ...(gd === 'xong' ? { type: 'button', 'aria-label': 'Xem phim', onclick: () => moChieu(v.id) } : { role: 'img', 'aria-label': 'Khung hình của phim' }) }, lop(), phac && el('div', { class: 'phac' }, lop()), phac && el('div', { class: 'net-ve', hidden: true }), gd === 'xong' && el('span', { class: 'phat vat' }, icPhat()));
  const dai = el('ol', { class: 'dai-cu', id: 've-dai' });
  if (v.ghep) dai.append(...v.ghep.map((g, i) => el('li', { class: 'ocu', style: { '--g': g.dai } }, el('div', { class: 'kh' }, layViec(g.id)?.co_bia ? lopAnh(api.uBia(layViec(g.id)), v) : lopPhac(v)), el('div', { class: 'nhan' }, el('span', {}, `${i + 1}. ${g.ten}`)))));
  else if (chuongCua(v)) dai.append(...chuongCua(v).map((c, i) => el('li', { class: `ocu${c.xong ? '' : ' cho'}`, style: { '--g': c.dai / 6 }, title: c.viec }, el('div', { class: 'kh' }, c.co_cu ? lopAnh(api.uCu({ id: c.id }, 0, v.chuong.luc), v, phacChuong(c)) : lopPhac(v, phacChuong(c))), el('div', { class: 'nhan' }, el('span', {}, `${i + 1}. ${c.ten}`), el('span', {}, giay(c.dai))))));
  else if (bang) dai.append(...bang.cu.map((c, i) => el('li', { class: 'ocu cho', style: { '--g': Math.max(.5, c.den - c.tu) } }, el('div', { class: 'kh' }, lopCu(v, i)), el('div', { class: 'nhan' }, el('span', {}, i + 1), el('span', {}, giay(c.den - c.tu))))));
  else dai.append(...CHANG.map(([t], i) => el('li', { class: 'ocu cho', style: { '--g': 1 } }, el('div', { class: 'kh' }, lopChang(v, i)), el('div', { class: 'nhan' }, el('span', {}, `${i + 1}. ${t}`)))));
  goc.replaceChildren(el('div', { class: `ve${tiLe(v) < 1 ? ' dung-doc' : ''}`, style: { '--r': tiLe(v) } }, svg('svg', { class: 'bang', viewBox: '0 0 800 640', preserveAspectRatio: 'xMidYMid slice', 'aria-hidden': 'true' }, svg('path', { d: 'M-20 120H200L520 440L1100 -140' })), el('div', { class: 'giua' }, chu, kh),
    el('div', { class: 'duoi-ve' }, dai, el('div', { class: `lo${['viet', 'dung', 'ghep'].includes(gd) ? ' dang-lam' : ''}`, id: 've-lo', role: 'progressbar', 'aria-label': 'Tiến độ làm phim', 'aria-valuemin': 0, 'aria-valuemax': 100 }, svg('svg', { 'aria-hidden': 'true' }, svg('path', { class: 'nen-lo' }), svg('path', { class: 'da' }), svg('path', { class: 'vach' })), el('img', { class: 'xe', alt: '', src: xeCua(v) })))));
  // Đổi giai đoạn thì dựng lại cả màn: người đang đứng ở nút nào vẫn ở nút đó, nút không còn thì về tiêu đề.
  veLo(); if (!doiPhim) docTo(CHU[gd]); if (doiPhim || dung_) (dung_ && !$('dialog[open]') && $(`[data-k="${dung_}"]`, goc) || $('h1', goc)).focus({ preventScroll: true });
}

/* ── Chữ bên trái ── */
const tenModel = (v) => { const m = /^claude-([a-z]+)-(\d+)(?:-(\d{1,2}))?(?!\d)/.exec(v.model_that ?? ''); return m ? `${m[1][0].toUpperCase()}${m[1].slice(1)} ${m[2]}${m[3] ? `.${m[3]}` : ''}` : v.model_that; };
/** Âm trong kho phim này dùng: đã dựng thì kể đúng âm có trong phim, trước đó là các âm được chọn hoặc gọi đúng tên. */
export const amPhim = (v) => Object.entries(v.am_thanh?.mon ?? {}).filter(([m, x]) => (v.am_dung ? v.am_dung.includes(m) : !x.gan)).map(([, x]) => x.ten);
/** Dòng nhỏ dưới tiến độ: ai viết cảnh, âm nào, vẽ bằng gì, máy vẽ có gì cần biết. */
function capPhu(v, gd) {
  const o = $('#ve-phu'), am = amPhim(v), ve = ['dung', 've', 'ghep'].includes(gd);
  const chu = [tenModel(v) && v.co_canh && `Cảnh viết bằng ${tenModel(v)}${v.model_vi ? ` (${v.model_vi})` : ''}.`, am.length && `${v.am_dung ? 'Âm lấy từ kho' : 'Âm sẽ lấy từ kho'}: ${am.join(', ')}.`, ve && (v.nhac_ve || v.card && `Vẽ bằng ${v.card}.`)].filter(Boolean).join(' ');
  if (o.textContent !== chu) o.textContent = chu;
}
function capChu(v) {
  const o = $('#ve-so'); if (!o || !v) return; const gd = giaiDoan(v), da = v.bat_dau ? Math.max(0, (Date.now() - v.bat_dau) / 1000) : 0, d = [];
  capPhu(v, gd);
  if (v.chuong && ['viet', 'dung', 've', 'ghep'].includes(gd)) {
    const c = v.chuong, cung = c.dang?.length > 1 ? c.dang : null; d.push((v.buoc ?? '').replace(/đang chuyển cảnh sang máy vẽ nhanh/i, 'Đang chuẩn bị nhân vật và bối cảnh'), ...(cung ? cung.map((x) => `Chương ${x.so} “${x.ten}”: ${x.viet ? x.buoc || 'Đang gọi Claude' : x.buoc || 'Chờ tới lượt vẽ'}`) : [c.ten && c.nay ? `“${c.ten}”` : '']), c.tong ? `Đã xong ${c.xong} trên ${c.tong} chương${v.con_lai ? `, còn khoảng ${lau(v.con_lai > 600 ? Math.round(v.con_lai / 300) * 300 : v.con_lai)}` : `, đã làm ${lau(da)}`}` : `Đã làm ${lau(da)}`);
  } else {
  if (gd === 'cho') { const truoc = Math.max(0, (v.cho_thu ?? 1) - 1) + (TT.viec.some((x) => ['claude', 'render'].includes(x.trang_thai)) ? 1 : 0); d.push(truoc ? `Còn ${truoc} phim phía trước` : 'Sắp tới lượt', 'Tới lượt thì app tự làm, bạn không cần chờ ở đây.'); }
  if (gd === 'viet') { const u = uocViet(); d.push(v.buoc && !/^Đang gọi/.test(v.buoc) ? v.buoc : 'Đang gửi lời kể cho Claude', `Đã làm ${lau(da)}${u && u > da ? `, thường mất ${lau(u > 90 ? Math.round(u / 60) * 60 : u)}` : ''}`); }
  if (gd === 'dung') d.push((v.buoc ?? '').replace(/^Đang chuyển cảnh sang máy vẽ nhanh/, 'Đang chuẩn bị nhân vật và bối cảnh') || 'Đang chuẩn bị nhân vật và bối cảnh', `Đã làm ${lau(da)}`);
  if (gd === 've') { const i = cuTai(v)[0]; d.push(v.con_lai ? `Còn khoảng ${lau(v.con_lai)}` : 'Đang ước thời gian', bang ? `Đang vẽ cú ${i + 1} trên ${bang.cu.length}` : `Đã vẽ ${Math.floor(v.khung / v.tong * 100)}% phim`); }
  if (gd === 'ghep') d.push(...(v.ghep ? [v.buoc, v.con_lai ? `Còn khoảng ${lau(v.con_lai)}` : ''] : [v.buoc || 'Đang ghép giọng, nhạc và tiếng động vào phim', `Đã làm ${lau(da)}`]));
  }
  if (gd === 'duyet') d.push(v.sua_hong ? v.buoc : `${bang ? `${bang.cu.length} cảnh quay ngắn (cú máy). ` : ''}Xem qua từng cú, ưng thì bấm Vẽ cả phim.`);
  if (gd === 'xong') d.push(`${daiPhim(v.dai)}, ${tenNet(v)}. Đã cất vào Thư viện.`, v.giay_cho || v.giay_lam ? `${v.giay_cho ? 'Làm' : 'Vẽ'} trong ${lau(v.giay_cho || v.giay_lam)}.` : '', tachGio(v));
  if (gd === 'huy') d.push(v.chuong?.xong ? `${v.chuong.xong} trên ${v.chuong.tong} chương đã xong vẫn còn. Bấm Làm tiếp là chạy tiếp.` : v.ghep ? 'Các phim gốc vẫn còn nguyên. Bấm Làm lại để ghép lại.' : v.co_canh ? 'Lời kể và phần đã làm vẫn còn. Bấm Làm tiếp là chạy tiếp.' : 'Lời kể vẫn còn. Bấm Làm lại, Claude viết lại từ đầu.'); if (gd === 'gian_doan') d.push(v.ghep ? 'App đã tắt khi đang ghép. Bấm Làm lại để ghép lại.' : v.co_canh ? 'App đã tắt khi đang làm. Bấm Làm tiếp để chạy tiếp từ chỗ dở.' : 'App đã tắt khi Claude chưa viết xong. Bấm Làm lại để viết lại.');
  if (TT.mat) { d.length = 0; d.push('Mất kết nối, chưa biết phim đang tới đâu.'); }
  const c = d.filter(Boolean); if (o.dataset.c === c.join('\n')) return; o.dataset.c = c.join('\n'); o.classList.toggle('con-lai', gd === 've' && !TT.mat); o.replaceChildren(...c.flatMap((x, i) => (i ? [el('br'), x] : [el('b', {}, x)])));
}
function capCho(v) {
  const o = $('#ve-cho'); if (!o) return; const ds = TT.viec.filter((x) => x.id !== v.id && ['cho', 'claude', 'render'].includes(x.trang_thai)).sort((a, b) => (a.cho_thu ?? 0) - (b.cho_thu ?? 0)).slice(0, 3), k = ds.map((x) => x.id + x.trang_thai).join();
  if (o.dataset.k === k) return; o.dataset.k = k;
  o.replaceChildren(...ds.map((x) => el('li', {}, el('span', {}, x.trang_thai === 'cho' ? 'Chờ:' : 'Đang làm:'), el('a', { href: `#dang-ve/${x.id}` }, tenPhim(x)), x.trang_thai === 'cho' && nutHinh('dong', `Bỏ ${tenPhim(x)} khỏi hàng chờ`, () => lam(() => lenh(() => api.huy(x.id)))))));
}

/* ── Tiến độ: cú nào đang vẽ, vệt chéo tới đâu, xe tới đâu ── */
function cuTai(v) {
  if (!bang) return [0, 0]; const t = (v.khung ?? 0) / 24, i = Math.max(0, bang.cu.findIndex((c) => t < c.den - .01)), k = bang.cu.findIndex((c) => t < c.den - .01) < 0 ? bang.cu.length - 1 : i, c = bang.cu[k];
  return [k, Math.min(1, Math.max(0, (t - c.tu) / Math.max(.1, c.den - c.tu)))];
}
function capTienDo(v, gd) {
  const kh = $('#ve-hinh'); if (!kh || TT.mat) return; const xongVe = ['ghep', 'xong'].includes(gd);
  const phan = v.tong ? (v.khung ?? 0) / v.tong : 0, [i, q] = gd === 've' ? cuTai(v) : [0, 0], tq = gd === 've' ? (bang ? q : phan) : xongVe ? 1 : 0, chang = changCua(v, gd), dangChay = ['viet', 'dung', 've', 'ghep'].includes(gd);
  if (bang && gd === 've' && i !== cuNay) { // sang cú mới: thay hình, đưa vệt chéo về đầu mà không chạy ngược
    kh.classList.add('dat'); $$('.lop-hinh', kh).forEach((l) => l.replaceWith(lopCu(v, i))); kh.style.setProperty('--q', '0%'); void kh.offsetWidth; requestAnimationFrame(() => requestAnimationFrame(() => kh.classList.remove('dat')));
    const dai = $('#ve-dai'), o = $$('.ocu', dai)[i]; if (o) dai.scrollTo({ left: o.offsetLeft - (dai.clientWidth - o.offsetWidth) / 2, behavior: itDong() || cuNay < 0 ? 'auto' : 'smooth' }); if (cuNay >= 0) thayODai(v, cuNay);
  }
  cuNay = i; kh.style.setProperty('--q', `${(tq * 100).toFixed(1)}%`); const n = $('.net-ve', kh); if (n) n.hidden = gd !== 've';
  const nayCh = v.chuong && dangChay ? (v.chuong.nay ?? 0) - 1 : -1, cung = new Set((dangChay && v.chuong?.dang || []).map((x) => x.so - 1)); // phim dài có thể đang làm vài chương cùng lúc
  if (chuongCua(v)) { if (nayCh !== chuongTruoc) { chuongTruoc = nayCh; const o = $$('#ve-dai .ocu')[nayCh]; if (o) $('#ve-dai').scrollTo({ left: o.offsetLeft - ($('#ve-dai').clientWidth - o.offsetWidth) / 2, behavior: 'auto' }); } $$('#ve-dai .ocu').forEach((o, k) => { o.classList.toggle('nay', k === nayCh || cung.has(k)); if (k === nayCh) o.setAttribute('aria-current', 'step'); else o.removeAttribute('aria-current'); }); }
  else if (!v.ghep) $$('#ve-dai .ocu').forEach((o, k) => { const c = bang ? (gd === 've' ? k : xongVe || gd === 'duyet' ? -1 : 99) : k, m = bang ? i : chang; const cho = bang ? gd !== 've' ? c === 99 : k > i : dangChay ? k > m : k >= m, nay = bang ? ['dung', 've'].includes(gd) && k === i : dangChay && k === m; if (nay) o.setAttribute('aria-current', 'step'); else o.removeAttribute('aria-current'); o.className = `ocu${cho ? ' cho' : ''}${nay ? ' nay' : ''}`; });
  const da = v.bat_dau ? (Date.now() - v.bat_dau) / 1000 : 0, u = uocViet() ?? 120;
  // Một thang cho cả lượt làm nên xe không chạy lùi: viết và dựng nằm ở 5% đầu, còn lại theo số khung đã vẽ. Lỗi, dừng, chờ duyệt thì xe đứng ở chỗ đã tới.
  const t = (v.ghep || v.chuong) && gd !== 'xong' ? phan : xongVe ? 1 : gd === 'viet' ? .04 * (1 - Math.exp(-da / u)) : chang === 2 ? .05 + .95 * phan : chang === 1 ? .05 : 0;
  chayXe(t); $('#ve-lo').setAttribute('aria-valuenow', Math.round(t * 100)); const pt = Math.round(t * 100); $('#ve-lo').setAttribute('aria-valuetext', `${CHU[gd]}, ${pt}%${gd === 've' && v.con_lai ? `, còn khoảng ${lau(v.con_lai)}` : ''}`);
  if (gd === 've') { const moc = [.75, .5, .25].find((m) => phan >= m) ?? 0; if (mocDoc?.[0] === v.id && moc > mocDoc[1]) docTo(`Đã vẽ ${moc * 100}%${v.con_lai ? `, còn khoảng ${lau(v.con_lai)}` : ''}`); if (mocDoc?.[0] !== v.id || moc !== mocDoc[1]) mocDoc = [v.id, moc]; }
  if (gd === 've' && v.co_khung_nay && !henKhung) layKhung(v);
  if (gd === 'viet') layXem(v);
}
function thayODai(v, i) { if (bang?.coHinh) return; const o = $$('#ve-dai .ocu')[i]; if (o && HINH_CU.get(v.id)?.has(i)) $('.lop-hinh', o)?.replaceWith(lopCu(v, i)); }

/* Bản xem trước: phim của bản cảnh đầu tiên, xem được trong lúc Claude chỉnh tiếp. Tải trọn về trang rồi mới hiện, nên máy chủ thay phim lúc nào cũng không làm đứt đoạn đang xem. */
let banDau = null, banDauTai = '';   // { khoa: phim và lúc xong, o: khung trình phát, phim: thẻ video, url }
function boBanDau() { if (!banDau) return; banDau.phim.pause(); banDau.o.remove(); URL.revokeObjectURL(banDau.url); banDau = null; const kh = $('#ve-hinh'); if (kh) kh.hidden = false; }
async function capBanDau(v, gd) {
  const kh = $('#ve-hinh'), k = `${v.id}|${v.ban_dau?.luc ?? 0}`, dang = ['viet', 'dung', 've', 'ghep'].includes(gd); if (!kh) return;
  if (banDau && !banDau.khoa.startsWith(`${v.id}|`)) boBanDau();
  if (banDau && !dang && (gd !== 'xong' || !banDau.dangChay)) return boBanDau();   // phim chính đã xong: đang xem dở thì để xem hết
  if (banDau) { // trang vừa dựng lại: đưa đúng trình phát cũ về chỗ, không tạo mới để phim khỏi quay về đầu
    if (banDau.o.parentElement !== kh.parentElement) { const chay = banDau.dangChay; kh.before(banDau.o); if (chay) banDau.phim.play().catch(() => {}); } kh.hidden = true;
    $('p span', banDau.o).textContent = gd === 'xong' ? 'Bản chỉnh đã xong. Dừng bản này lại là thấy phim mới.' : 'Bản xem trước, Claude còn đang chỉnh'; const n = $('button', banDau.o); if (n) n.hidden = gd === 'xong'; return;
  }
  if (!v.ban_dau?.luc || !dang || banDauTai === k) return; banDauTai = k;
  try {
    const r = await fetch(api.uBanDau(v)); if (!r.ok) return; const url = URL.createObjectURL(new Blob([await r.arrayBuffer()], { type: 'video/mp4' })), m = layViec(v.id);
    if (!goc || v.id !== idNay || banDau || `${m?.id}|${m?.ban_dau?.luc ?? 0}` !== k) return URL.revokeObjectURL(url);
    const phim = el('video', { src: url, controls: true, playsinline: true, preload: 'auto', 'aria-label': 'Bản xem trước của phim' });
    const o = el('div', { class: 'kh lon ban-dau' }, phim, el('p', {}, el('span', {}, 'Bản xem trước, Claude còn đang chỉnh'), nut('Giữ bản này', () => hoi({ ten: 'Giữ bản xem trước làm phim?', than: el('p', {}, 'Claude dừng chỉnh và phim là đúng bản bạn vừa xem. Sau này vẫn bấm Sửa phim được.'), nut: 'Giữ bản này', lam: () => lenh(() => api.giuBanDau(v.id)) }), { kieu: 'can-mang' })));
    banDau = { khoa: k, o, phim, url, dangChay: false }; phim.onplay = () => { banDau && (banDau.dangChay = true); }; phim.onpause = () => { if (banDau?.phim === phim && phim.isConnected) { banDau.dangChay = false; capNhat(); } };
    docTo('Đã có bản xem trước'); capNhat();
  } catch { /* lần hỏi sau thử lại */ } finally { if (banDauTai === k && !banDau) banDauTai = ''; }
}

/* Lúc Claude viết: tấm ảnh các cú máy Claude vừa dựng để soi, kèm số bản nháp. */
const khoaXem = (v) => [v.id, v.bat_dau ?? 0, v.chuong?.nay ?? 0].join('|');
async function layXem(v) {
  const k = khoaXem(v), x = v.xem_nay; if (xemNay && xemNay.khoa !== k) { xemNay = null; gaXem(null); } if (xemNay) gaXem(xemNay);
  const kt = x && `${k}|${x.luc}`; if (!x || xemTai === kt || xemNay?.luc === x.luc) return; xemTai = kt;
  try {
    // Ảnh cụt đuôi trình duyệt vẫn coi là tải xong, nên tự xem đủ tệp rồi mới thay ảnh đang có.
    const r = await fetch(api.uXemNay(v)), b = new Uint8Array(await r.arrayBuffer()); if (!r.ok || String.fromCharCode(...b.slice(-8, -4)) !== 'IEND') return;
    const anh = new Image(); anh.alt = ''; anh.src = await new Promise((ok, hong) => { const f = new FileReader(); f.onload = () => ok(f.result); f.onerror = hong; f.readAsDataURL(new Blob([b], { type: 'image/png' })); }); await anh.decode();
    const m = layViec(v.id); if (!m || khoaXem(m) !== k || xemTai !== kt) return; xemNay = { khoa: k, luc: x.luc, lan: x.lan, hinh: anh, ti_le: m.ti_le }; if (goc && v.id === idNay && giaiDoan(m) === 'viet') gaXem(xemNay);
  } catch { /* hỏng hay đang đổi: giữ ảnh cũ, lần hỏi sau thử lại */ } finally { if (xemTai === kt) xemTai = ''; }
}
/** Xếp lại tấm ghép của Claude (mỗi hàng một cú) thành lưới vừa khung w x h, giữ thứ tự và giữ các ảnh của một cú cạnh nhau. Tấm không đúng cỡ ô quen thuộc thì null. */
export function luoiVua(W, H, tiLe_, w, h) {
  const LE = 6, [a, b] = { doc: [270, 480], vuong: [480, 480] }[tiLe_] ?? [480, 270], cot = (W + LE) / (a + LE), hang = (H + LE) / (b + LE); if (!Number.isInteger(cot) || !Number.isInteger(hang)) return null;
  const n = cot * hang, buoc = tiLe_ === 'doc' && cot % 2 === 0 ? cot / 2 : cot, to = (c) => Math.min(w / (c * (a + LE) - LE), h / (Math.ceil(n / c) * (b + LE) - LE)); let c = cot; for (let k = buoc; k <= n; k += buoc) if (to(k) > to(c) * 1.02) c = k;
  return { LE, a, b, cot, n, c, hang: Math.ceil(n / c) };
}
function xepXem(hinh, tiLe_, w, h) {
  const g = luoiVua(hinh.naturalWidth, hinh.naturalHeight, tiLe_, w, h); if (!g || g.c === g.cot) return hinh;
  const o = el('canvas', { width: g.c * (g.a + g.LE) - g.LE, height: g.hang * (g.b + g.LE) - g.LE }), k = o.getContext('2d'); k.fillStyle = '#fff'; k.fillRect(0, 0, o.width, o.height);
  for (let i = 0; i < g.n; i++) k.drawImage(hinh, (i % g.cot) * (g.a + g.LE), Math.floor(i / g.cot) * (g.b + g.LE), g.a, g.b, (i % g.c) * (g.a + g.LE), Math.floor(i / g.c) * (g.b + g.LE), g.a, g.b);
  return o;
}
function gaXem(x) {
  const kh = $('#ve-hinh'); if (!kh) return; const cu = $('.xem-nay', kh); if (x && cu?.dataset.luc === String(x.luc)) return; cu?.remove(); kh.setAttribute('aria-label', x ? `Bản nháp thứ ${x.lan}, Claude còn đang chỉnh` : 'Khung hình của phim'); if (!x) return;
  const p = el('p', { title: 'Claude còn đang chỉnh' }, kh.clientWidth < 330 ? `Bản nháp thứ ${x.lan}` : `Bản nháp thứ ${x.lan}, Claude còn đang chỉnh`), o = el('div', { class: 'xem-nay', 'data-luc': x.luc }, p); kh.append(o); // khung hẹp của phim dọc: câu ngắn để vừa một dòng, chừa chỗ cho hình
  p.before(xepXem(x.hinh, x.ti_le, kh.clientWidth, kh.clientHeight - p.offsetHeight));
}

/* Khung đang vẽ, máy chủ đổi ảnh mỗi 1,5 giây. Giữ lại một khung cho mỗi cú để dải cú máy có hình thật dù chưa có bảng phân cảnh. */
function layKhung(v) {
  const id = v.id, anh = new Image(); henKhung = -1;
  const tiep = (cho) => { henKhung = setTimeout(() => { henKhung = null; const m = layViec(id); if (goc && m && id === idNay && giaiDoan(m) === 've') layKhung(m); }, cho); };
  anh.onload = () => {
    const kh = $('#ve-hinh'); if (!goc || id !== idNay || !kh) return void (henKhung = null);
    const c = el('canvas', { width: anh.naturalWidth, height: anh.naturalHeight }); c.getContext('2d').drawImage(anh, 0, 0);
    $$('.lop-hinh', kh).forEach((l) => l.replaceWith(lopCanvas(c)));
    if (bang) { const m = HINH_CU.get(id) ?? HINH_CU.set(id, new Map()).get(id), i = cuTai(v)[0]; m.set(i, c); thayODai(v, i); } tiep(1500);
  };
  anh.onerror = () => tiep(3000); anh.src = api.uKhungNay(v);
}

/* ── Con đường ── */
function duongLo(w, h, ds) { // đường ngang gãy 45 độ như vệt trắng trong logo
  const y1 = h * .24 + 6, y2 = y1 + 15; let d = `M0 ${y1}`;
  for (let i = 1; i < ds.length; i++) { const y = i % 2 ? y2 : y1, y0 = i % 2 ? y1 : y2, g = (ds[i - 1] + ds[i]) / 2, l = Math.abs(y - y0) / 2; d += `H${g - l}L${g + l} ${y}`; }
  return `${d}H${w}`;
}
function veLo() { const l = $('#ve-lo'), w = l?.offsetWidth; if (!w) return; const d = duongLo(w, 170, [.02, .2, .4, .6, .8, .98].map((t) => t * w)); $$('path', l).forEach((p) => p.setAttribute('d', d)); datXe(xeO); }
function datXe(t) {
  const l = $('#ve-lo'); if (!l) return; const p = $('.da', l), L = p.getTotalLength(), v = (.03 + .94 * t) * L, a = p.getPointAtLength(v), b = p.getPointAtLength(Math.min(L, v + 3)), g = Math.atan2(b.y - a.y, b.x - a.x) * 180 / Math.PI;
  $('.xe', l).style.transform = `translate(${a.x - 29}px,${a.y - 46}px) rotate(${g * .55}deg) scaleX(-1)`; p.style.strokeDasharray = `${t >= 1 ? L : v} ${L}`; xeO = t;
}
function chayXe(den) {
  cancelAnimationFrame(xeChay); const tu = xeO; if (itDong() || den < tu || Math.abs(den - tu) < .0005) return datXe(den);
  const t0 = performance.now(); (function f(t) { const k = Math.min(1, Math.max(0, (t - t0) / 1000)); datXe(tu + (den - tu) * k); if (k < 1 && goc) xeChay = requestAnimationFrame(f); })(t0);
}
addEventListener('resize', () => goc && veLo());
