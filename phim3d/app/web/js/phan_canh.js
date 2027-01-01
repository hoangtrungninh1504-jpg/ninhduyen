// Trang Phân cảnh: xem từng cú máy, sửa tại chỗ, đổi thứ tự. Mọi thay đổi gom thành lời nhờ Claude sửa qua /api/viec/<mã>/sua.
import { api } from './api.js';
import { $, $$, bao, docTo, el, giay, hoi, ic, itDong, khoiTrong, nho, veDau, lam, nut, nutHinh, oChon, oDoan, phutGiay, truong } from './chung.js';
import { DANG, KHO, TT, giaiDoan, layNV, layViec, lenh, monNgan, nhanBan, nhomCua, tenPhim, tiLe } from './trang_thai.js';
import { oMonCu } from './tuy_chon.js';
import { choChep, hoiXuat, khungThay } from './phong_chieu.js';

export const TEN = 'Phân cảnh';
const GOC = ['Toàn cảnh', 'Trung cảnh', 'Cận cảnh', 'Từ trên cao'], QUAY = ['Máy đứng yên', 'Máy chạy theo', 'Lia ngang', 'Đẩy vào', 'Kéo ra', 'Vòng quanh'], VAO = [['', 'Giữ như cũ'], ['Cắt thẳng', 'Cắt thẳng'], ['Mờ dần', 'Mờ dần'], ['Tối dần', 'Tối dần'], ['Quét ngang', 'Quét ngang'], ['Phóng sao', 'Phóng sao']],
  TEN_VAO = { cat: 'Cắt thẳng', hoa: 'Mờ dần', quet: 'Quét ngang', den: 'Tối dần', trang: 'Lóe trắng', tron: 'Vòng tròn', lia: 'Lia nhanh', sao: 'Phóng sao', soc: 'Sọc màu', son: 'Vệt sơn' };
const NHAP = new Map();      // mã phim -> { luc, goc: [...], cu: [...] }: chữ sửa dở còn nguyên khi sang trang khác
const DA_GUI = new Map();    // mã phim đang chờ duyệt -> các cú vừa gửi: Claude sửa không được thì trả lại chữ cho người dùng
/* Nháp cũng ghi vào trình duyệt theo mã phim và lần viết cảnh, tải lại trang vẫn còn. Giữ 8 phim gần nhất. */
let hLuu = null;
function ghiNhap(m = ma()) {
  clearTimeout(hLuu); hLuu = null; const n = NHAP.get(m), ds = Object.entries(nho.doc('phan-canh') ?? {}).filter(([k]) => k !== m), co = !!n && soDoi(n) > 0; if (co) ds.push([m, { luc: n.luc, cu: n.cu }]);
  const ok = nho.ghi('phan-canh', Object.fromEntries(ds.slice(-8))), o = $('#pc-luu'); if (o && khung && m === ma()) o.textContent = ok && co ? 'Đã lưu nháp.' : '';
}
const luu = () => { clearTimeout(hLuu); const m = ma(); hLuu = setTimeout(() => ghiNhap(m), 400); };
addEventListener('pagehide', () => { if (hLuu) ghiNhap(); });
const TEN_GD = { cho: 'Đang chờ tới lượt', viet: 'Claude đang sửa phân cảnh', dung: 'Đang dựng cảnh', ve: 'Đang vẽ cả phim', ghep: 'Đang ghép tiếng vào phim' };
const DUNG = { loi: 'Phim này chưa làm được', huy: 'Phim này đã dừng', gian_doan: 'Phim này đang làm dở' };   // phim không còn chạy mà chưa có bảng phân cảnh
/* Phim dài: mỗi lúc xem một chương. ch là mã chương đang xem (mã phim kèm c0001), ds các chương của phim. */
let ch = '', dsCh = null; const ma = () => ch || id, soCh = () => Number(ch.slice(-4));
let khung = null, id = '', chon = 0, khoa = '', phat = null, dangTai = '', dangGui = false;

const coBang = () => TT.viec.filter((v) => v.trang_thai === 'duyet' || (v.co_phan_canh && v.trang_thai === 'xong') || (v.duyet && DANG.has(v.trang_thai) && v.co_phan_canh)).sort((a, b) => (b.trang_thai === 'duyet') - (a.trang_thai === 'duyet') || b.tao_luc - a.tao_luc);
export function dung(k, noi) { if (hLuu) ghiNhap(); khung = k; const [m, t] = noi.split('@'), c = /^(.+)c\d{4}$/.exec(m); id = c && m.length === 25 ? c[1] : m; ch = c && m.length === 25 ? m : ''; khoa = ''; chon = 0; khung.dataset.giay = t ?? ''; capNhat(); }
export function roi() { if (hLuu) ghiNhap(); dungPhat(); khung = null; }

export function capNhat() {
  if (!khung) return; const ds = coBang(), v = layViec(id) ?? (id ? null : ds[0]); if (v && !id) id = v.id;
  const k = v ? [v.id, ch, v.chuong?.luc, v.trang_thai, v.cu_luc, v.sua_hong, tenPhim(v), ds.length, DANG.has(v.trang_thai) && giaiDoan(v)].join('|') : `trong${ds.length}`;
  if (v && DANG.has(v.trang_thai)) { const b = $('#pc-buoc'); if (b) b.textContent = v.buoc ?? ''; }
  if (k === khoa) return; khoa = k; dungPhat();
  if (v && !v.co_phan_canh && DUNG[v.trang_thai]) return void khung.replaceChildren(el('div', { class: 'trang' }, el('div', { class: 'tren' }, tieuDe(ds, v)), khoiTrong('hinh/nv-ben_ut.webp', DUNG[v.trang_thai], 'Phim dừng trước khi có bảng phân cảnh. Mở phim để xem lý do và làm lại.', el('a', { class: 'nut chinh', href: `#dang-ve/${v.id}` }, 'Mở phim'))));
  if (!v || !(v.co_phan_canh || v.trang_thai === 'duyet' || DANG.has(v.trang_thai))) return void khung.replaceChildren(el('div', { class: 'trang' }, el('div', { class: 'tren' }, tieuDe(ds, v)), khoiTrong('hinh/nv-gio.webp', v ? 'Phim này chưa có bảng phân cảnh' : 'Chưa có phân cảnh nào', v ? 'Phim ghép và phim làm từ bản app cũ thì không có. Bạn vẫn xem và nhờ sửa bằng lời ở Thư viện được.' : 'Làm xong một phim, hoặc bật “Duyệt phân cảnh trước” ở trang Làm phim, thì từng cú máy hiện ở đây.', el('a', { class: 'nut chinh', href: '#lam-phim' }, 'Kể chuyện mới'))));
  if (DANG.has(v.trang_thai)) return void khung.replaceChildren(el('div', { class: 'trang' }, el('div', { class: 'tren' }, tieuDe(ds, v)), khoiTrong('hinh/nv-ben_ut.webp', TEN_GD[giaiDoan(v)] ?? 'Đang làm phim', '', el('p', { class: 'mo', id: 'pc-buoc' }, v.buoc ?? ''), el('div', { class: 'go pc-go' }), el('a', { class: 'nut', href: `#dang-ve/${v.id}` }, 'Xem tiến độ'))));
  tai(v);
}
/** Tiêu đề trang cũng là ô chọn phim: bản mới nhất của 10 phim gần đây, xa hơn thì tìm ở Thư viện. */
function tieuDe(ds, v) {
  const co = new Set(), gan = ds.filter((x) => { const g = nhomCua(x); if (co.has(g)) return false; co.add(g); return true; }).slice(0, 10), khac = v && !gan.includes(v) ? [v, ...gan] : gan;
  const nhan = (x) => { const p = [nhanBan(x), x.trang_thai === 'duyet' && 'chờ duyệt'].filter(Boolean).join(', '); return p ? `${tenPhim(x)} (${p})` : tenPhim(x); };
  const ten = el('span', { class: 'pc-ten' }, v ? tenPhim(v) : gan.length ? 'Chọn phim' : 'Phân cảnh'), tom_ = el('small', { id: 'pc-tom' });
  if (!gan.length || (v && khac.length < 2)) return el('h1', { tabindex: -1 }, ten, tom_);
  return el('h1', { tabindex: -1 }, el('span', { class: 'pc-doi' }, ten, oChon([...(v ? [] : [['', 'Chọn phim']]), ...khac.map((x) => [x.id, nhan(x)]), ['tv', 'Tìm trong Thư viện']], v?.id ?? '', (m) => { location.hash = m === 'tv' ? '#thu-vien' : `#phan-canh/${m}`; }, { 'aria-label': 'Chọn phim khác' })), tom_);
}

/** Phim dài: lấy danh sách chương rồi chọn chương cần xem; giây trong phim đổi thành giây trong chương. */
async function chonChuong(v) {
  if (dsCh?.id !== v.id || dsCh.luc !== v.chuong.luc) dsCh = { id: v.id, luc: v.chuong.luc, ds: (await api.danY(v.id)).chuong };
  if (dsCh.ds.some((c) => c.id === ch)) return; const t = parseFloat(khung?.dataset.giay), c = t >= 0 ? dsCh.ds.findLast((x) => x.tu <= t) ?? dsCh.ds[0] : dsCh.ds[0]; ch = c.id; if (t >= 0 && khung) khung.dataset.giay = String(t - c.tu);
}
async function tai(v) {
  if (v.chuong) { const m = v.id; try { await chonChuong(v); } catch (e) { return void khung?.replaceChildren(el('div', { class: 'trang' }, khoiTrong('hinh/nv-gio.webp', 'Chưa mở được các chương', e.message))); } if (!khung || id !== m) return; khoa = [v.id, ch, v.chuong.luc, ...khoa.split('|').slice(3)].join('|'); }
  const n = NHAP.get(ma()); if (n && n.luc === (v.cu_luc ?? 0)) return dungTrang(v);
  const lan = dangTai = `${ma()}${v.cu_luc}`; let b;
  try { b = await api.phanCanh(ma()); } catch (e) { if (khung && dangTai === lan) khung.replaceChildren(el('div', { class: 'trang' }, khoiTrong('hinh/nv-gio.webp', 'Chưa mở được phân cảnh', e.message, nut('Thử lại', () => { khoa = ''; capNhat(); }, { kieu: 'chinh' })))); return; }
  if (!khung || dangTai !== lan) return;
  const doc = (c, i) => ({ so: i, ten: c.ten, taGoc: c.ke, ta: c.ke || `${c.co}${c.ai?.length ? `: ${c.ai.join(', ')}` : ''}`, loi: (c.loi ?? []).filter((l) => !l.noi).map((l) => ({ ai: l.ai, chu: l.chu })), noi: (c.loi ?? []).filter((l) => l.noi).map((l) => l.chu), co: c.co, may: c.may, vao: '', vaoCu: c.vao, noiDien: c.ten_noi, dai: +(c.den - c.tu).toFixed(1), tu: c.tu });
  NHAP.set(ma(), { luc: v.cu_luc ?? 0, bang: b.luc ?? 0, goc: b.cu.map(doc), cu: b.cu.map(doc), tong: b.cu.at(-1)?.den ?? v.dai });
  const t = parseFloat(khung.dataset.giay); if (t >= 0) { const i = b.cu.findIndex((c) => t < c.den); chon = i < 0 ? b.cu.length - 1 : i; khung.dataset.giay = ''; }
  const cu = nho.doc('phan-canh')?.[ma()]; if (cu && cu.luc === (v.cu_luc ?? 0) && Array.isArray(cu.cu) && cu.cu.length) NHAP.get(ma()).cu = cu.cu;
  if (v.sua_hong && DA_GUI.has(ma())) NHAP.get(ma()).cu = DA_GUI.get(ma()); DA_GUI.delete(ma());
  dungTrang(v); ghiNhap();
}
const N = () => NHAP.get(ma()), phim = () => layViec(id);
const hinh = (c) => (c.so === null ? null : api.uCu({ id: ma() }, c.so, N().bang));
const aiTen = () => { const v = phim(); return [...new Set([...(v.nhan_vat ?? []).flatMap((n) => [n.ten, n.cuoi]).filter(Boolean).map((m) => layNV(m, v).ten), ...N().goc.flatMap((c) => c.loi.map((l) => l.ai))])]; };

function dungTrang(v) {
  const n = N(); chon = Math.min(chon, n.cu.length - 1);
  khung.replaceChildren(el('div', { class: 'trang pc-trang' }, el('div', { class: 'tren' }, tieuDe(coBang(), v), nut('Phát thử', phatThu, { id: 'pc-phat' }), nut('Thêm cú máy', themCu, { hinh: 'them' }), nut('Vẽ cả phim', veCa, { kieu: 'chinh can-mang', id: 'pc-ve' })),
    v.chuong && el('div', { class: 'pc-chuong' }, truong(`Chương, phim có ${dsCh.ds.length} chương`, oChon(dsCh.ds.map((c, i) => [c.id, `${i + 1}. ${c.ten}, từ ${phutGiay(c.tu)}, dài ${giay(c.dai)}`]), ch, (m) => { location.hash = `#phan-canh/${m}`; }))),
    v.sua_hong && el('p', { class: 'loi-khoi pc-hong', role: 'alert' }, v.buoc), khungThay(v, 'loi-nhan'), el('p', { class: 'pc-nhac mo nho', id: 'pc-nhac', hidden: true }, el('span', { id: 'pc-chu' }), el('span', { id: 'pc-luu' }), el('button', { type: 'button', class: 'pc-them', id: 'pc-bo', onclick: boSua }, 'Bỏ các chỗ đã sửa')), el('div', { class: 'pc' }, el('div', { id: 'pc-xem' }), el('form', { class: 'sua', id: 'sua', 'aria-label': 'Sửa cú máy', onsubmit: (e) => e.preventDefault() })), el('div', { class: `cuon${tl() < 1 ? ' dung-doc' : ''}`, id: 'cuon', role: 'group', 'aria-label': 'Các cú máy theo thứ tự' })));
  veHet();
}
function veHet() { veXem(); veSua(); veCuon(); }
/** Tên ngắn dưới dải: máy chủ gửi c.ten thì dùng, chưa có thì lấy vế đầu của câu tả. */
const chuCu = (c, i) => el('p', { title: c.ta }, el('b', {}, `${i + 1}. ${(c.ta === c.taGoc && c.ten) || veDau(c.ta) || 'Cú mới'}`), `${giay(c.dai)}${daDoi(c) ? ', đã sửa' : ''}`);
const tl = () => tiLe(phim());
function veXem() {
  const n = N(), c = n.cu[chon], h = hinh(c), l = c.loi.map((x) => x.chu).filter(Boolean).join(' ') || c.noi?.join(' ');
  $('#pc-xem').replaceChildren(el('div', { class: `pc-xem vat${tl() < 1.5 ? ' hep' : ''}`, style: { '--r': tl() } }, h ? el('img', { src: h, alt: `Hình cú máy ${chon + 1}: ${c.ta}` }) : el('div', { class: 'pc-moi' }, ic('canh'), 'Cú mới, chưa có hình'), el('span', { class: 'so' }, `Cú ${chon + 1}`), l && el('p', { class: 'phu' }, l)));
}
function veCuon() {
  const n = N(), o = $('#cuon');
  o.replaceChildren(...n.cu.map((c, i) => el('button', { type: 'button', class: 'cu', style: { '--g': c.dai }, 'aria-pressed': String(i === chon), 'aria-label': `Cú ${i + 1}, ${c.ta}, ${giay(c.dai)}${daDoi(c) ? ', đã sửa' : ''}`, onclick: () => { dungPhat(); chon = i; veHet(); $$('.cu', o)[i].focus({ preventScroll: true }); if (matchMedia('(max-width:960px)').matches && $('#pc-xem').getBoundingClientRect().top < 56) $('#pc-xem').scrollIntoView({ behavior: itDong() ? 'auto' : 'smooth' }); }, onkeydown: (e) => { const s = { ArrowRight: 1, ArrowLeft: -1 }[e.key]; if (!s) return; e.preventDefault(); chon = Math.max(0, Math.min(n.cu.length - 1, chon + s)); veHet(); $$('.cu', o)[chon].focus(); } }, el('div', { class: 'k' }, hinh(c) && el('img', { src: hinh(c), alt: '' })), chuCu(c, i))));
  const b = $$('.cu', o)[chon]; if (o.scrollWidth > o.clientWidth) o.scrollLeft = b.offsetLeft - o.offsetLeft - (o.clientWidth - b.offsetWidth) / 2;
  tom(); luu();
}
function tom() {
  const n = N(), v = phim(), t = n.cu.reduce((a, c) => a + c.dai, 0), d = soDoi(); $('#pc-tom').textContent = `${n.cu.length} cú máy, ${giay(+t.toFixed(1))}`;
  const moi = daiMoi(); $('#pc-ve').textContent = v.trang_thai === 'duyet' ? (d ? 'Gửi Claude sửa' : 'Vẽ cả phim') : d ? 'Gửi Claude làm bản mới' : 'Xuất nét hơn'; $('#pc-bo').hidden = !d; if (!d) $('#pc-luu').textContent = '';
  const chu = [v.trang_thai === 'duyet' && !d && 'Ưng rồi thì bấm Vẽ cả phim.', d && `Đã sửa ${d} chỗ, chưa gửi. ${v.trang_thai === 'duyet' ? 'Claude sửa xong sẽ cho bạn xem lại.' : 'Phim cũ vẫn được giữ.'}`, moi && `${ch ? 'Chương này' : 'Phim'} sẽ dài ${giay(moi)} thay vì ${giay(+n.tong.toFixed(1))}.`].filter(Boolean).join(' '); $('#pc-chu').textContent = chu; $('#pc-nhac').hidden = !chu;
}
function boSua() { const n = N(), m = ma(), cu = n.cu; n.cu = structuredClone(n.goc); chon = Math.min(chon, n.cu.length - 1); veHet(); ghiNhap(); $('#pc-ve').focus(); bao('Đã bỏ các chỗ đã sửa', { nut: 'Hoàn tác', lam: () => { if (NHAP.get(m) !== n) return; n.cu = cu; ghiNhap(m); if (khung && ma() === m) veHet(); } }); }
const doi = () => { tom(); const c = N().cu[chon], b = $$('#cuon .cu')[chon]; if (b) { b.style.setProperty('--g', c.dai); $('p', b).replaceWith(chuCu(c, chon)); } luu(); };
function veSua() {
  const n = N(), c = n.cu[chon], ai = aiTen(), i = chon; if (!c.loi.length) c.loi.push({ ai: '', chu: '' });
  const g = GOC.includes(c.co) ? GOC : [c.co, ...GOC.filter((x) => x !== 'Từ trên cao')].slice(0, 4), q = QUAY.includes(c.may) ? QUAY : [c.may, ...QUAY], dai = el('output', {}, giay(c.dai)), buoc = (d) => () => { c.dai = Math.max(.5, Math.min(10, +(c.dai + d).toFixed(1))); dai.textContent = giay(c.dai); doi(); };
  const noi = el('div', { class: 'pc-loi' });
  const veLoi = () => noi.replaceChildren(...c.loi.map((l, k) => el('div', { class: 'hai pc-cau' }, oChon([['', 'Không ai'], ...ai.map((x) => [x, x])], l.ai, (v) => { l.ai = v; doi(); }, { 'aria-label': `Ai nói câu ${k + 1}` }), el('input', { class: 'o', value: l.chu, maxlength: 300, placeholder: 'Nói gì?', 'aria-label': `Lời thoại ${k + 1}`, oninput: (e) => { l.chu = e.target.value; if (l.chu && !l.ai && ai.length) { l.ai = ai[0]; $('select', e.target.parentNode).value = l.ai; } veXem(); doi(); } }))));
  veLoi();
  $('#sua').replaceChildren(truong(`Chuyện xảy ra trong cú ${i + 1}${c.noiDien && new Set(n.goc.map((x) => x.noiDien)).size > 1 ? ` (${c.noiDien})` : ''}`, el('textarea', { class: 'o', name: 'ta', maxlength: 600, value: c.ta, oninput: (e) => { c.ta = e.target.value; doi(); } })),
    el('div', { class: 'truong' }, el('span', { class: 'pc-dong' }, 'Lời thoại', c.loi.length < 3 && el('button', { type: 'button', class: 'pc-them', onclick: () => { c.loi.push({ ai: ai[0] ?? '', chu: '' }); veSua(); $('.pc-cau:last-child input').focus(); } }, 'Thêm câu')), noi),
    el('div', { class: 'truong' }, el('span', {}, 'Đặt thêm đồ vật'), oMonCu(c.mon ??= [], doi, { cu: i + 1 })),
    el('fieldset', { class: 'truong' }, el('legend', {}, 'Góc máy'), oDoan('goc-may', g.map((x) => [x, x]), c.co, (v) => { c.co = v; doi(); })),
    el('div', { class: 'hai pc-ba' }, truong('Máy quay', oChon(q.map((x) => [x, x.replace(/^Máy (.)/, (_, a) => a.toUpperCase())]), c.may, (v) => { c.may = v; doi(); })), truong('Vào cú này', oChon(TEN_VAO[c.vaoCu] ? [['', `Giữ như cũ (${TEN_VAO[c.vaoCu]})`], ...VAO.slice(1)] : VAO, c.vao, (v) => { c.vao = v; doi(); }, { disabled: !i })), el('div', { class: 'truong' }, el('span', { id: 'l-dai' }, 'Độ dài'), el('div', { class: 'buoc', role: 'group', 'aria-labelledby': 'l-dai' }, el('button', { type: 'button', 'aria-label': 'Ngắn hơn nửa giây', onclick: buoc(-.5) }, '−'), dai, el('button', { type: 'button', 'aria-label': 'Dài hơn nửa giây', onclick: buoc(.5) }, '+')))),
    el('div', { class: 'nut-hang pc-nut' }, nut('Nhờ Claude sửa cú này', veLai, { kieu: 'can-mang', hinh: 'lai' }), el('span', { class: 'dai' }), nutChu('trai', 'Đưa cú này lên trước', 'Lên trước', () => chuyen(-1), { disabled: !i }), nutChu('phai', 'Đưa cú này ra sau', 'Ra sau', () => chuyen(1), { disabled: i === n.cu.length - 1 }), nutChu('cop', 'Nhân đôi cú này', 'Nhân đôi', nhanDoi), nutChu('xoa', 'Xóa cú này', 'Xóa', xoaCu)),
    el('p', { class: 'mo nho pc-giai' }, phim().trang_thai === 'duyet' ? 'Claude sửa xong sẽ cho bạn xem lại trước khi vẽ.' : ch ? 'Chỉ chương này được làm lại, các chương khác giữ nguyên. Bản cũ vẫn còn.' : 'Cả phim được vẽ lại thành bản mới, bản cũ vẫn còn.'));
}
/** Nút hình có thêm chữ ngắn, chữ chỉ hiện ở màn hẹp. */
const nutChu = (hinh, nhan, chu, lam, tt) => { const b = nutHinh(hinh, nhan, lam, tt); b.append(el('span', { class: 'chu-hep', 'aria-hidden': 'true' }, chu)); return b; };
const chuyen = (s) => { const { cu } = N(), j = chon + s, nhan = s < 0 ? 'Đưa cú này lên trước' : 'Đưa cú này ra sau'; [cu[chon], cu[j]] = [cu[j], cu[chon]]; chon = j; veHet(); const b = $(`#sua [aria-label="${nhan}"]`); (b.disabled ? $('#sua .tron:not([disabled])') : b).focus(); docTo(`Đã đưa tới vị trí ${j + 1}`); };
const nhanDoi = () => { const { cu } = N(), c = cu[chon]; cu.splice(chon + 1, 0, { ...structuredClone(c), nhan: c.so, so: c.so }); chon++; veHet(); $('#sua [aria-label="Nhân đôi cú này"]').focus(); };
function xoaCu() { const { cu } = N(), m = ma(); if (cu.length < 2) return bao('Phim cần ít nhất một cú máy.', { xau: true }); const i = chon, c = cu.splice(i, 1)[0]; veHet(); $('#sua [aria-label="Xóa cú này"]').focus(); bao(`Đã xóa cú ${i + 1}`, { nut: 'Hoàn tác', lam: () => { cu.splice(i, 0, c); if (khung && ma() === m) { chon = i; veHet(); } } }); }
function themCu() { dungPhat(); N().cu.splice(chon + 1, 0, { so: null, ta: '', loi: [], noi: [], co: 'Toàn cảnh', may: 'Máy đứng yên', vao: '', dai: 2 }); chon++; veHet(); $('#sua textarea').focus(); }

/* ── Đổi thay đổi trên trang thành lời nhờ Claude ── */
const loiSach = (c) => c.loi.filter((l) => l.chu.trim()).map((l) => ({ ai: l.ai, chu: l.chu.trim() }));
const gonCau = (t) => t.trim().replace(/[.\s]+$/, '');
function khacNhau(c, n = N()) {
  if (c.so === null || c.nhan !== undefined) return []; const g = n.goc[c.so], d = [];
  if (c.ta.trim() && c.ta.trim() !== g.ta) d.push(`chuyện xảy ra: ${gonCau(c.ta)}`);
  if (JSON.stringify(loiSach(c)) !== JSON.stringify(loiSach(g))) d.push(loiSach(c).length ? `lời thoại đúng từng chữ: ${loiSach(c).map((l) => `${l.ai || 'nhân vật phù hợp'} nói "${l.chu}"`).join('; ')}` : 'bỏ hết lời thoại');
  if (tenMon(c)) d.push(tenMon(c));
  if (c.co !== g.co) d.push(`góc máy ${c.co.toLowerCase()}`); if (c.may !== g.may) d.push(c.may.toLowerCase().replace(/^(?!máy)/, 'máy '));
  if (c.vao) d.push(`vào cú này bằng ${c.vao.toLowerCase()}`); if (Math.abs(c.dai - g.dai) > .05) d.push(`dài ${giay(c.dai)} thay vì ${giay(g.dai)}`); return d;
}
/** Đồ vật vừa thêm ở các cú, để app chép vào phim và Claude buộc phải đặt. */
const monThem = (ds = N().cu) => [...new Set(ds.flatMap((c) => c.mon ?? []))];
const tenMon = (c) => c.mon?.length && `đặt thêm vào cú này, thấy rõ trong hình: ${c.mon.map((m) => `${monNgan('do_vat').find((x) => x.ma === m)?.ten ?? 'đồ vật'} ('${m}')`).join(', ')}`;
const daDoi = (c, n) => c.so === null || c.nhan !== undefined || khacNhau(c, n).length > 0;
const thuTu = (n = N()) => { const { cu } = n, g = cu.filter((c) => c.so !== null && c.nhan === undefined).map((c) => c.so); return g.some((x, i) => i && x < g[i - 1]) ? g : null; };
const boDi = (n = N()) => { const { cu, goc } = n, con = new Set(cu.filter((c) => c.nhan === undefined).map((c) => c.so)); return goc.filter((c) => !con.has(c.so)); };
const soDoi = (n = N()) => n.cu.filter((c) => daDoi(c, n)).length + boDi(n).length + (thuTu(n) ? 1 : 0);
/** Độ dài mới của phim khi các cú cộng lại khác trước; undefined khi vẫn như cũ. Phim chỉ nhận số giây chẵn. */
function daiMoi() { const n = N(), t = n.cu.reduce((a, c) => a + c.dai, 0), { min, canh: max } = KHO.dai, d = Math.max(min, Math.min(max, Math.round(t))); return Math.abs(t - n.tong) > .4 && d !== Math.round(n.tong) ? d : undefined; }
function loiNho() {
  const { cu, goc, tong } = N(), d = [], ta = (c) => [gonCau(c.ta), loiSach(c).length && `lời thoại: ${loiSach(c).map((l) => `${l.ai || 'nhân vật phù hợp'} nói "${l.chu}"`).join('; ')}`, `góc máy ${c.co.toLowerCase()}`, c.may.toLowerCase(), tenMon(c), `dài ${giay(c.dai)}`].filter(Boolean).join(', ');
  const sau = (i) => { const t = cu.slice(0, i).findLast((c) => c.so !== null && c.nhan === undefined); return t ? `ngay sau cú ${t.so + 1}` : 'ở đầu phim'; };
  for (const c of boDi()) d.push(`Bỏ cú ${c.so + 1}.`);
  cu.forEach((c, i) => { if (c.so === null) d.push(`Thêm một cú mới ${sau(i)}: ${ta(c)}.`); else if (c.nhan !== undefined) d.push(`Quay thêm một cú giống cú ${c.nhan + 1}, đặt ${sau(i)}: ${ta(c)}.`); else { const k = khacNhau(c); if (k.length) d.push(`Cú ${c.so + 1}: ${k.join('; ')}.`); } });
  const t = thuTu(); if (t) d.push(`Xếp lại các cú cũ theo thứ tự: ${t.map((x) => x + 1).join(', ')}.`);
  return d.length ? `${d.join('\n')}\nSố cú ở trên tính theo bảng ${goc.length} cú hiện tại. Giữ nguyên phần không nhắc tới và để cả ${ch ? 'chương' : 'phim'} dài ${giay(daiMoi() ?? +tong.toFixed(1))}, cần thì co giãn các cú khác cho vừa.` : '';
}
async function guiSua(d) {
  if (dangGui) return; dangGui = true; const v = phim(), m = ma(), c = ch, n = N(), duyet = v.trang_thai === 'duyet';
  await lam(async () => { const r = await choChep(v, $('#pc-ve'), () => lenh(async () => { const x = await api.suaPhim(id, c ? { ...d, dai: undefined, chuong: soCh(), dai_chuong: d.dai } : d); if (duyet) DA_GUI.set(m, n.cu); return x; })); if (NHAP.get(m) === n) NHAP.delete(m); ghiNhap(m); bao(duyet ? 'Claude đang sửa, xong sẽ cho bạn xem lại' : 'Claude đang làm bản mới, phim cũ vẫn còn'); const t = r.id === v.id ? `#phan-canh/${m}` : `#dang-ve/${r.id}`; if (location.hash === t) { khoa = ''; capNhat(); } else location.hash = t; }, $('#pc-ve')); dangGui = false;
}
function veLai() {
  const c = N().cu[chon]; if (c.so === null || c.nhan !== undefined) return bao('Cú này mới thêm nên phải gửi cả phim. Bấm nút Gửi Claude ở đầu trang.', { xau: true });
  const k = khacNhau(c), khac = soDoi() - (k.length ? 1 : 0), gui = (yc) => { const f = () => guiSua({ cu: c.so + 1, yeu_cau: yc, tai_nguyen: monThem([c]) }); if (khac) hoi({ ten: 'Chỉ gửi cú này?', than: el('p', {}, `Còn ${khac} chỗ khác bạn đã sửa mà chưa gửi. Gửi riêng cú này thì những chỗ đó sẽ mất.`), nut: 'Chỉ gửi cú này', dong: 'Xem lại', lam: f }); else f(); };
  if (k.length) return gui(`${k.join('; ')}.`);
  const o = el('textarea', { class: 'o', maxlength: 1000, required: true, placeholder: 'Ví dụ: cho Hổ chớp mắt rồi mới gầm' });
  hoi({ ten: `Muốn đổi gì ở cú ${chon + 1}?`, than: truong('Nói cho Claude biết', o), nut: 'Nhờ Claude sửa', lam: () => { if (!o.value.trim()) throw new Error('Viết điều bạn muốn đổi trước đã.'); setTimeout(() => gui(o.value.trim())); } }); o.focus();
}
function veCa() {
  const v = phim(), y = loiNho(); if (N().cu.some((c) => c.so === null && !c.ta.trim())) return bao('Cú mới thêm chưa kể chuyện gì xảy ra. Viết một câu cho cú đó trước đã.', { xau: true });
  if (y.length > 4000) return bao('Sửa nhiều quá trong một lần. Gửi bớt một nửa trước, xong gửi tiếp.', { xau: true });
  const mon = monThem(); if (mon.length > 8) return bao('Mỗi lần gửi thêm tối đa 8 đồ vật khác nhau. Bỏ bớt vài món.', { xau: true });
  if (y) return guiSua({ yeu_cau: y, dai: daiMoi(), tai_nguyen: mon });
  if (v.trang_thai === 'duyet') return lam(async () => { await lenh(() => api.vePhim(id)); location.hash = `#dang-ve/${id}`; }, $('#pc-ve'));
  hoiXuat(v, 'Bạn chưa sửa gì ở phân cảnh. Muốn vẽ lại nét hơn hay đổi khung hình?');
}

/* ── Phát thử: chiếu lần lượt hình các cú đúng số giây ── */
function dungPhat() { clearTimeout(phat); phat = null; const b = $('#pc-phat'); if (b) b.textContent = 'Phát thử'; }
function phatThu() {
  if (phat) return dungPhat(); chon = 0; $('#pc-phat').textContent = 'Dừng';
  const buoc = () => { veXem(); $$('#cuon .cu').forEach((b, i) => b.setAttribute('aria-pressed', String(i === chon))); phat = setTimeout(() => { if (!khung) return; if (chon < N().cu.length - 1) { chon++; buoc(); } else { dungPhat(); veSua(); } }, N().cu[chon].dai * 1000); }; buoc();
}
