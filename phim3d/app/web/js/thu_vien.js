// Trang Thư viện: lưới phim, tìm, lọc, dấu sao, chọn nhiều, ghép thành một phim, thùng rác.
import { api } from './api.js';
import { $, $$, bao, baoGio, boDau, conBao, daiPhim, el, hoi, ic, icPhat, khoiTrong, lam, nang, nut, nutHinh, oChon, oDoan, so, truong } from './chung.js';
import { DANG, KHO, TT, TV, cungPhim, layNV, layViec, lenh, matTep, nangPhim, nhanBan, nhomPhim, taiThuVien, tenNet, tenPhim } from './trang_thai.js';
import { moChieu } from './phong_chieu.js';

export const TEN = 'Thư viện';
const MOT_LAN = 40, NHIEU = 12;   // hiện dần 40 phim; quá 12 phim mới chia tháng và lọc theo khung hình
/** Cách lọc: [mã, tên, hàm nhận một nhóm phim]. Ba cách sau chỉ hiện khi có phim như vậy. */
const LOC = [['', 'Tất cả', () => true], ['nhap', 'Bản nháp', (g) => g.ban.every((v) => v.chat_luong === 'nhap')], ['xuat', 'Đã xuất nét', (g) => g.ban.some((v) => v.chat_luong !== 'nhap')], ['sao', 'Có dấu sao', (g) => g.ban.some((v) => v.sao)], ['ghep', 'Phim ghép', (g) => !!g.ban[0].ghep], ['mat', 'Mất tệp video', (g) => g.ban.some(matTep)]];
const XEP = { moi: ['Mới nhất trước', (a, b) => moc(b) - moc(a)], cu: ['Cũ nhất trước', (a, b) => moc(a) - moc(b)], ten: ['Theo tên', (a, b) => tenPhim(a.ban[0]).localeCompare(tenPhim(b.ban[0]), 'vi', { numeric: true })], dai: ['Dài nhất trước', (a, b) => b.ban[0].dai - a.ban[0].dai], nang: ['Nặng nhất trước', (a, b) => nangPhim(b.ban) - nangPhim(a.ban)] };
const moc = (g) => g.ban[0].xong_luc ?? g.ban[0].tao_luc;
let khung = null, tim = '', sap = 'moi', loc = '', tl = '', hien = MOT_LAN, moDo = false, chonNhieu = null, khoa = '';   // chonNhieu: Set mã nhóm, theo thứ tự bấm

export function dung(k) {
  khung = k; khoa = ''; hien = MOT_LAN; chonNhieu = null;
  k.append(el('div', { class: 'trang', id: 'tv-trang' }, el('div', { class: 'tren' }, el('h1', { tabindex: -1 }, 'Thư viện', el('small', { id: 'tv-tom' })), el('label', { class: 'tim' }, el('span', { class: 'an' }, 'Tìm phim'), ic('tim'), el('input', { class: 'o', type: 'search', id: 'tim', placeholder: 'Tìm tên, lời kể', value: tim, oninput: (e) => { tim = e.target.value.trim(); lai(); } })), el('label', { class: 'xep' }, el('span', { class: 'an' }, 'Xếp theo'), oChon(Object.entries(XEP).map(([m, [t]]) => [m, t]), sap, (v) => { sap = v; lai(); })), el('a', { class: 'nut chinh', href: '#lam-phim' }, 'Kể phim mới')),
    el('div', { class: 'tv-loc', id: 'tv-loc' }), el('ul', { class: 'do-dang', id: 'tv-do', 'aria-label': 'Phim chưa xong' }), el('ul', { class: 'phim-ds', id: 'phim-ds' }), el('div', { class: 'tv-them', id: 'tv-them' }), el('details', { class: 'tv-rac', id: 'tv-rac' }, el('summary'), el('div'))));
  capNhat(); taiThuVien();
}
export function roi() { khung = null; chonNhieu = null; }
const lai = () => { hien = MOT_LAN; capNhat(); };
const thangCua = (g) => { const d = new Date(moc(g)), n = new Date(); return d.getFullYear() === n.getFullYear() && d.getMonth() === n.getMonth() ? 'Tháng này' : `Tháng ${d.getMonth() + 1}, ${d.getFullYear()}`; };

/* ── Việc với phim ── */
let vuaBo = null;   // { bao, ids, lan }: những lần bỏ liền nhau dùng chung một Hoàn tác
/** Bỏ phim vào Thùng rác, có Hoàn tác. caNhom: gồm mọi bản của phim. */
export async function boVaoRac(ids, chu, caNhom = false) {
  const nay = document.activeElement?.closest?.('li[data-id]')?.dataset.id, ke = khung && $$('#phim-ds li.phim'), i = ke ? ke.findIndex((x) => x.dataset.id === nay) : -1, sau = i >= 0 && (ke[i + 1] ?? ke[i - 1])?.dataset.id;
  const r = await lenh(() => api.boPhim(ids, caNhom)), gop = vuaBo && conBao(vuaBo.bao) ? vuaBo : { ids: [], lan: 0 }, tat = [...gop.ids, ...r.ids], lan = gop.lan + (r.ids.length ? 1 : 0); // lệnh thừa của bấm đúp có khi trả lời trước lệnh thật
  if (!r.ids.length && gop.lan) return; // bấm đúp: lệnh sau không bỏ thêm phim nào, giữ nguyên lời báo đang hiện
  vuaBo = { ids: tat, lan, bao: bao(lan > 1 ? `Đã bỏ vào Thùng rác ${lan} lần liền` : chu, { nut: 'Hoàn tác', lam: () => lam(async () => { vuaBo = null; await lenh(() => api.layLaiPhim(tat, true)); bao('Phim đã về chỗ cũ'); }) }) };
  if (khung && !$('dialog[open]')) ($(`li[data-id="${sau}"] button`, khung) ?? $('h1', khung)).focus({ preventScroll: true });
}
const layLai = (ds) => lam(async () => { await lenh(() => api.layLaiPhim(ds.map((v) => v.id), false)); bao(`Đã lấy lại “${tenPhim(ds[0])}”`); });
const xoaHan = (ds, ten) => hoi({ ten: 'Xóa hẳn khỏi máy?', than: el('p', {}, `${ten} sẽ mất luôn, không lấy lại được.`), nut: 'Xóa hẳn', dong: 'Giữ lại', xau: true, lam: async (f) => {
  const [giu, ok] = $('.nut-hang', f).children, chu = (x) => { ok.textContent = x ? cauXoa(x) : 'Đang xóa'; }; giu.textContent = 'Đóng'; chu(null); // đóng hộp thì app vẫn xóa nốt, Thùng rác ghi tiến độ
  const nhip = setInterval(async () => { const t = await api.trangThai().catch(() => null); if (t?.dang_xoa && ok.disabled) chu(t.dang_xoa); }, 700);
  try { await api.xoaHanPhim(ds.map((v) => v.id)); } finally { clearInterval(nhip); ok.textContent = 'Xóa hẳn'; giu.textContent = 'Giữ lại'; await taiThuVien(); } bao('Đã xóa hẳn');
} });
const cauXoa = ({ xong, tong }) => (tong > 1 ? `Đang xóa ${Math.min(xong + 1, tong)} trên ${tong}` : 'Đang xóa');
export const datSao = (ids, co) => lam(() => lenh(() => api.sao(ids, co)));
export const veLai = (v) => lam(async () => { await lenh(() => api.veLai(v.id)); location.hash = `#dang-ve/${v.id}`; bao('Đang vẽ lại từ cảnh đã có, không tốn lượt Claude'); });

/* ── Phim chưa xong ── */
const TT_CHU = { cho: 'Đang chờ tới lượt', claude: 'Claude đang viết', render: 'Đang vẽ', duyet: 'Chờ bạn xem phân cảnh', loi: 'Chưa làm được', huy: 'Đã dừng', gian_doan: 'Đang dở' };
const tenDo = (v) => [tenPhim(v), nhanBan(v)].filter(Boolean).join(', ');
const dongDo = (v) => el('li', { class: v.trang_thai === 'loi' ? 'xau' : '', 'data-id': v.id }, el('b', {}, tenDo(v)), el('span', { class: 'mo' }, v.ghep && v.trang_thai === 'render' ? 'Đang ghép' : TT_CHU[v.trang_thai]), el('a', { class: 'nut', href: `#${v.trang_thai === 'duyet' ? 'phan-canh' : 'dang-ve'}/${v.id}` }, 'Mở'), !DANG.has(v.trang_thai) && nutHinh('xoa', `Xóa ${tenDo(v)}`, () => lam(() => boVaoRac([v.id], `Đã bỏ “${tenPhim(v)}” vào Thùng rác`))));
/** Phim lỗi, dừng, dở nhiều quá thì gộp một dòng, để mở Thư viện là thấy phim ngay. */
function veDo(ds) {
  const can = ds.filter((v) => DANG.has(v.trang_thai) || v.trang_thai === 'duyet'), hong = ds.filter((v) => !can.includes(v)); if (hong.length < 3) return ds.map(dongDo);
  return [...can.map(dongDo), el('li', { class: 'gop', 'data-id': 'gop' }, el('b', {}, `${hong.length} phim chưa xong`), el('span', { class: 'mo' }, 'Lỗi, đã dừng hoặc đang dở'), nut(moDo ? 'Thu gọn' : 'Xem', () => { moDo = !moDo; capNhat(); }, { 'aria-expanded': String(moDo) }), nut('Xóa hết', () => lam(() => boVaoRac(hong.map((v) => v.id), `Đã bỏ ${hong.length} phim chưa xong vào Thùng rác`)), { kieu: 'xau can-mang' })), ...(moDo ? hong.map(dongDo) : [])];
}

/* ── Vẽ trang ── */
const chuTim = (g) => boDau(g.ban.flatMap((v) => [tenPhim(v), v.prompt, v.yeu_cau, ...(v.nhan_vat ?? []).flatMap((n) => [n.ten, n.cuoi]).filter(Boolean).map((m) => layNV(m, v).ten)]).join(' '));
export function capNhat(loai) {
  if (!khung) return; const do_ = TT.viec.filter((v) => v.trang_thai !== 'xong'), tat = nhomPhim(), nangHet = Object.values(TV.dung_luong).reduce((a, b) => a + b, 0);
  const k = JSON.stringify([tim, sap, loc, tl, hien, moDo, chonNhieu && [...chonNhieu], nangHet, TV.mat_tep, TV.thung_rac.map((v) => v.id), TT.dang_xoa, do_.map((v) => [v.id, v.trang_thai, v.tieu_de]), tat.map((g) => g.ban.map((v) => [v.id, v.tieu_de, v.bia_luc, v.sao, v.xong_luc]))]);
  if (k === khoa && loai !== 'kho') { for (const g of $$('.phim .gio', khung)) { const v = layViec(g.dataset.v), c = v && baoGio(v.xong_luc ?? v.tao_luc); if (c && g.textContent !== c) g.textContent = c; } return; } // giờ trôi thì chỉ đổi chữ giờ
  khoa = k; const nhieu = tat.length > NHIEU, cach = LOC.filter(([m, , f], i) => i < 3 || m === loc || tat.some(f)); if (!nhieu) tl = ''; if (tat.length < 2) { loc = ''; chonNhieu = null; }
  if (chonNhieu) for (const m of chonNhieu) if (!tat.some((g) => g.nhom === m)) chonNhieu.delete(m);
  const tu = boDau(tim).split(/\s+/).filter(Boolean), hopLoc = LOC.find(([m]) => m === loc)[2], ds = tat.filter((g) => hopLoc(g) && (!tl || g.ban.some((v) => (v.ti_le ?? 'ngang') === tl)) && (!tu.length || ((c) => tu.every((t) => c.includes(t)))(chuTim(g)))).sort(XEP[sap][1]);
  const coLoc = tim || loc || tl, thang = nhieu && sap === 'moi' && !tim; $('#tv-tom').textContent = coLoc ? `${ds.length} phim khớp` : `${tat.length} phim${nangHet ? `, ${nang(nangHet)} trên máy` : ''}`;
  // Nhớ đang đứng ở phim nào, nút nào, để dựng lại lưới mà người dùng bàn phím không bị văng.
  const f = document.activeElement, li = khung.contains(f) ? f.closest('li[data-id]') : null, cho = li && [li.dataset.id, $$('button,a,input', li).indexOf(f)], oLoc = f?.closest?.('#tv-loc') && (f.name ? [f.name, f.value] : ['']);
  $('#tv-loc').hidden = tat.length < 2; $('#tv-loc').replaceChildren(oDoan('tv-loai', cach.map(([m, t]) => [m, t]), loc, (v) => { loc = v; lai(); }), ...(nhieu ? [oDoan('tv-tl', [['', 'Mọi khung'], ['ngang', 'Ngang'], ['doc', 'Dọc'], ['vuong', 'Vuông']], tl, (v) => { tl = v; lai(); })] : []), nut(chonNhieu ? 'Thôi chọn' : 'Chọn nhiều', () => { chonNhieu = chonNhieu ? null : new Set(); capNhat(); }, { id: 'tv-chon' }));
  if (oLoc) (oLoc[0] ? $$('#tv-loc input').find((o) => o.name === oLoc[0] && o.value === oLoc[1]) : $('#tv-chon'))?.focus({ preventScroll: true });
  $('#tv-do').replaceChildren(...veDo(coLoc ? [] : do_));
  let truoc = ''; const con = []; ds.slice(0, hien).forEach((g, i) => { const t = thang ? thangCua(g) : ''; if (t !== truoc) { con.push(el('li', { class: 'thang' }, el('h2', {}, t))); truoc = t; } con.push(the(g, !i && ds.length > 4)); });
  $('#phim-ds').replaceChildren(...(ds.length ? con : [el('li', { class: 'o-trong' }, coLoc ? khoiTrong('hinh/nv-soi.webp', 'Không có phim nào khớp', 'Thử từ ngắn hơn, hoặc bỏ bớt phần lọc.', nut('Xem tất cả', () => { tim = loc = tl = $('#tim').value = ''; lai(); $('#tim').focus(); })) : khoiTrong('hinh/nv-ho.webp', 'Chưa có phim nào', 'Kể một câu là có phim đầu tiên.', el('a', { class: 'nut chinh', href: '#lam-phim' }, 'Kể phim đầu tiên')))]));
  const con_ = ds.length - hien; $('#tv-them').replaceChildren(...(con_ > 0 ? [nut(`Xem thêm ${Math.min(MOT_LAN, con_)} phim`, () => { const cu = hien; hien += MOT_LAN; capNhat(); $$('.phim .bia', khung)[cu]?.focus({ preventScroll: true }); }), el('p', { class: 'mo nho' }, `Còn ${con_} phim cũ hơn`)] : []));
  veRac(); veThanh(ds, tat);
  if (cho) { const m = $(`li[data-id="${cho[0]}"]`, khung); (m && $$('button,a,input', m)[cho[1]] || $('h1', khung)).focus({ preventScroll: true }); }
}
function the({ nhom, ban, dang }, lon) {
  const v = ban[0], hong = matTep(v), sao = ban.some((x) => x.sao), chon = chonNhieu?.has(nhom), doi = () => { if (!chonNhieu.delete(nhom)) chonNhieu.add(nhom); capNhat(); };
  const ta = [`${daiPhim(v.dai)}`, tenNet(v), { doc: 'dọc', vuong: 'vuông' }[v.ti_le], ban.length > 1 && `${ban.length} bản`, sap === 'nang' && nang(nangPhim(ban))].filter(Boolean).join(', ');
  return el('li', { class: `phim${lon ? ' lon' : ''}${chon ? ' da-chon' : ''}`, 'data-id': nhom },
    el('button', { type: 'button', class: 'bia vat trong-clip', 'aria-label': `${chonNhieu ? 'Chọn' : 'Xem'} ${tenPhim(v)}, ${daiPhim(v.dai)}`, 'aria-pressed': chonNhieu ? String(chon) : null, onclick: () => (chonNhieu ? doi() : moChieu(v.id)) }, v.co_bia && el('img', { src: api.uBia(v), alt: '', loading: 'lazy', class: v.ti_le && v.ti_le !== 'ngang' ? 'gon' : '' }), el('span', { class: 'phat vat' }, chonNhieu ? ic('v') : icPhat())),
    !chonNhieu && nutHinh('sao', sao ? `Bỏ dấu sao ${tenPhim(v)}` : `Đánh dấu sao ${tenPhim(v)}`, () => datSao([v.id], !sao), { class: `tron sao${sao ? ' co' : ''}`, 'aria-pressed': String(sao) }),
    el('div', { class: 'duoi' }, el('div', {}, el('h2', { title: tenPhim(v), onclick: () => (chonNhieu ? doi() : moChieu(v.id)) }, tenPhim(v)), el('p', {}, `${ta}. `, el('span', { class: 'gio', 'data-v': v.id }, baoGio(v.xong_luc ?? v.tao_luc))), dang && el('p', { class: 'dang' }, `${nhanBan(dang)} ${dang.trang_thai === 'cho' ? 'đang chờ' : 'đang làm'}`), hong && el('p', { class: 'mat' }, 'Tệp video bị mất hoặc hỏng'), hong && nut('Vẽ lại', () => veLai(v), { kieu: 'can-mang' }), lon && el('p', { class: 'ke-lai' }, v.prompt)),
      chonNhieu ? el('label', { class: 'mon-tick' }, el('input', { type: 'checkbox', checked: chon, 'aria-label': `Chọn ${tenPhim(v)}`, onchange: doi })) : nutHinh('xoa', `Xóa phim ${tenPhim(v)}`, () => lam(() => boVaoRac([v.id], `Đã bỏ “${tenPhim(v)}”${ban.length > 1 ? ` (${ban.length} bản)` : ''} vào Thùng rác`, true)))));
}

/* ── Thùng rác ── */
function veRac() {
  const m = new Map(); for (const v of TV.thung_rac) { const n = `${v.nhom ?? v.id}|${v.xoa_luc}`; (m.get(n) ?? m.set(n, []).get(n)).push(v); } // các bản bỏ cùng lúc đi thành một dòng
  const d = $('#tv-rac'), [s, than] = d.children, xoa = TT.dang_xoa && el('p', { class: 'mo nho', role: 'status' }, `${cauXoa(TT.dang_xoa)} phim.`); d.hidden = !m.size && !xoa; s.textContent = xoa ? `Thùng rác, ${cauXoa(TT.dang_xoa).toLowerCase()}` : `Thùng rác (${m.size}), ${nang(nangPhim(TV.thung_rac))}`; if (!m.size) return than.replaceChildren(...(xoa ? [xoa] : []));
  than.replaceChildren(...(xoa ? [xoa] : []), el('div', { class: 'rac-dau' }, el('p', { class: 'mo nho' }, `Phim nằm đây ${TV.giu_ngay} ngày rồi app tự dọn.`), nut('Dọn sạch', () => xoaHan(TV.thung_rac, 'Mọi phim trong Thùng rác'), { kieu: 'xau can-mang' })),
    el('ul', { class: 'am-ds' }, [...m].map(([ma, ds]) => { const v = ds[0], bia = ds.find((x) => x.co_bia), con = Math.max(0, Math.ceil(TV.giu_ngay - (Date.now() - v.xoa_luc) / 864e5)); return el('li', { 'data-id': ma }, bia ? el('img', { class: 'rac-hinh', src: api.uBia(bia), alt: '', loading: 'lazy' }) : el('span', { class: 'rac-hinh' }, ic('phim')), el('div', { class: 'rac-chu' }, el('b', {}, tenPhim(v)), el('small', { class: 'mo nho' }, `${ds.length > 1 ? `${ds.length} bản, ` : ''}${nang(nangPhim(ds))}, ${con ? `còn giữ ${con} ngày` : 'sắp dọn'}`)), nut('Lấy lại', () => layLai(ds), { kieu: 'can-mang' }), nutHinh('dong', `Xóa hẳn ${tenPhim(v)}`, () => xoaHan(ds, `“${tenPhim(v)}”`))); })));
}

/* ── Chọn nhiều phim ── */
function veThanh(ds, tat) {
  const cu = $('#tv-thanh'), nay = cu?.contains(document.activeElement) && document.activeElement.textContent; cu?.remove(); $('#tv-trang').classList.toggle('co-thanh', !!chonNhieu); if (!chonNhieu) return;
  const c = [...chonNhieu].map((m) => tat.find((g) => g.nhom === m)), n = c.length, an = c.filter((g) => !ds.includes(g)).length, sao = n > 0 && c.every((g) => g.ban.some((v) => v.sao)), ids = c.map((g) => g.ban[0].id), thoi = () => { chonNhieu = null; capNhat(); };
  $('#tv-trang').append(el('div', { class: 'kho-thanh', id: 'tv-thanh' }, el('b', { role: 'status' }, n ? `Đã chọn ${n} phim${an ? `, ${an} phim không hiện vì đang lọc` : ''}${n > 40 ? '. Mỗi lần ghép tối đa 40 phim' : ''}` : 'Bấm vào phim để chọn'), nut(`Chọn cả ${ds.length} phim`, () => { for (const g of ds) chonNhieu.add(g.nhom); capNhat(); }), nut(sao ? 'Bỏ dấu sao' : 'Đánh dấu sao', () => datSao(ids, !sao), { kieu: 'can-mang', disabled: !n }),
    nut('Xóa', () => lam(async () => { await boVaoRac(ids, `Đã bỏ ${n} phim vào Thùng rác`, true); thoi(); }), { kieu: 'xau can-mang', disabled: !n }), nut('Ghép thành một phim', () => hoiGhep(c, thoi), { kieu: 'chinh can-mang', disabled: n < 2 || n > 40 })));
  if (nay) ($$('#tv-thanh button').find((b) => b.textContent === nay && !b.disabled) ?? $('#tv-chon')).focus();
}
function hoiGhep(chon, xong) {
  const muc = chon.map((g) => ({ g, v: g.ban.find((v) => !matTep(v)) ?? g.ban[0] })), ds = el('ol', { class: 'ghep-ds' }), tong = el('p', { class: 'mo nho cach', role: 'status' }), ten = el('input', { class: 'o', type: 'text', maxlength: 120, value: `Tập phim: ${tenPhim(chon[0].ban[0])}`.slice(0, 120) }); let chuyen = 'thang';
  const doi = (i, j) => { [muc[i], muc[j]] = [muc[j], muc[i]]; ve(); const b = $$('.tron', ds.children[j]); (b[j < i ? 0 : 1].disabled ? b[j < i ? 1 : 0] : b[j < i ? 0 : 1]).focus(); };
  const ve = () => {
    ds.replaceChildren(...muc.map((m, i) => el('li', {}, el('div', {}, el('b', {}, tenPhim(m.v)), m.g.ban.length > 1 ? oChon(m.g.ban.map((v) => [v.id, `${nhanBan(v)}${v.xuat ? '' : `, ${tenNet(v)}`}, ${daiPhim(v.dai)}`]), m.v.id, (id) => { m.v = m.g.ban.find((v) => v.id === id); ve(); $('select', ds.children[i]).focus(); }, { 'aria-label': `Bản dùng của ${tenPhim(m.v)}` }) : el('small', { class: 'mo nho khoi' }, `${tenNet(m.v)}, ${so(m.v.dai)} giây`)), nutHinh('len', `Đưa ${tenPhim(m.v)} lên trước`, () => doi(i, i - 1), { disabled: !i }), nutHinh('xuong', `Đưa ${tenPhim(m.v)} xuống sau`, () => doi(i, i + 1), { disabled: i === muc.length - 1 }))));
    const cao = Math.max(...muc.map((m) => KHO.chat_luong[m.v.chat_luong].cao)); const khung = new Set(muc.map((m) => m.v.ti_le ?? 'ngang')), dai = muc.reduce((n, m) => n + m.v.dai + (m.v.mo_dau_s ?? 0) + (m.v.logo?.ket && !m.v.thieu_logo ? 1.2 : 0), 0);
    tong.textContent = `Phim ghép dài ${daiPhim(+dai.toFixed(1))}, hình ${cao}p, khung ${khung.size > 1 ? 'ngang' : { doc: 'dọc', vuong: 'vuông' }[[...khung][0]] ?? 'ngang'}.${khung.size > 1 ? ' Các phim khác khung hình nên phim dọc, vuông sẽ có dải đen hai bên. Muốn giữ khung dọc thì chỉ ghép các phim dọc.' : ''} Không tốn lượt Claude, các phim gốc giữ nguyên.`;
  }; ve();
  hoi({ ten: `Ghép ${muc.length} phim thành một`, than: [truong('Tên phim', ten), el('div', { class: 'truong' }, el('span', {}, 'Thứ tự chiếu'), ds), el('fieldset', { class: 'truong' }, el('legend', {}, 'Chuyển giữa hai phim'), oDoan('ghep-chuyen', [['thang', 'Cắt thẳng'], ['mo', 'Mờ dần']], chuyen, (m) => { chuyen = m; })), tong], nut: 'Ghép phim', lam: async () => { const r = await lenh(() => api.ghep({ ids: muc.map((m) => m.v.id), chuyen, ten: ten.value })); xong(); location.hash = `#dang-ve/${r.id}`; } });
}
