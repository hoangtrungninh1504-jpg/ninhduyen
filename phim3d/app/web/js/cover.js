// Trang Cover video: nạp video mẫu, xem app mổ, chọn cover gì, gán vai, duyệt kịch bản, so hai phim. Địa chỉ: #cover, #cover/<mã>, #cover/<mã>@<bước>.
import { api } from './api.js';
import { $, $$, NETNEN, bao, baoGio, congTac, daiPhim, docTo, el, giay, hoaDau, hoi, ic, icDung, icPhat, itDong, keo, khoiTrong, lam, lau, moTo, dongTo, nang, nho, nut, nutHinh, nutNghe, oChon, oDoan, phutGiay, so, svg, tatNghe, truong, boDau } from './chung.js';
import { DANG, HINH_DU, KHO, TT, dsBoiCanh, dsNhanVat, giaiDoan, layBC, layNV, layViec, lenh, matTep, phanTram, timMon } from './trang_thai.js';
import { oModel, oThe } from './tuy_chon.js';
import { S as MAC_DINH } from './lam_phim.js';
import { moChieu } from './phong_chieu.js';

export const TEN = 'Cover video';

/* ── Máy chủ: hợp đồng ở app/test/cover_gia.mjs ── */
const G = '/api/cover', U = (ma, duoi) => `${G}/${ma}/${duoi}`, so2 = (i) => String(i + 1).padStart(2, '0');
const may = {
  tat: () => api.goi(G), mot: (ma) => api.goi(`${G}/${ma}`), lam: (ma, viec, d = {}) => api.goi(U(ma, viec), d),
  congCu: (viec, d = {}) => api.goi(`${G}/cong-cu/${viec}`, d), congThuc: (viec, d) => api.goi(`${G}/cong-thuc/${viec}`, d),
  nap: (tep, phan) => api.guiTep(`${G}/nap`, tep, { 'x-ten-tep': encodeURIComponent([...(tep.name.normalize('NFC').toWellFormed?.() ?? tep.name)].slice(-120).join('')) }, phan),
};
const uCu = (ma, i, k = 1) => U(ma, `cu/${so2(i)}/${k}`);

const BUOC = [['goc', 'Video gốc'], ['chon', 'Cover gì'], ['vai', 'Gán vai'], ['kich-ban', 'Kịch bản'], ['so', 'So hai phim']];
const MUC = [['noi_dung', 'Nội dung', 'Giữ câu chuyện: ai, gặp chuyện gì, kết ra sao. Lời nói và góc máy thì làm mới.', 'nguoi'], ['kich_ban', 'Kịch bản', 'Giữ thứ tự tình tiết và lời thoại từng cảnh.', 'but'], ['cach_edit', 'Cách edit', 'Giữ nhịp cắt, độ gần xa, hướng máy quay và kiểu chuyển cảnh. Chuyện có thể khác hẳn.', 'canh'], ['toan_bo', 'Toàn bộ', 'Lấy cả ba mục trên. Phim ra giống video gốc nhất.', 'cop'], ['viet_them', 'Viết thêm kịch bản', 'Claude thêm đoạn, đổi kết hoặc kể tiếp theo ý bạn.', 'y']];
const BA = ['noi_dung', 'kich_ban', 'cach_edit'];
const CO = ['Đại cảnh', 'Toàn cảnh', 'Trung cảnh', 'Cận cảnh', 'Đặc tả', 'Từ trên cao'], QUAY = ['Ngang tầm mắt', 'Tiến vào mặt', 'Lùi ra xa', 'Vòng quanh', 'Bám phía sau', 'Chạy ngang bên cạnh', 'Hai nhân vật cùng khung', 'Nhìn qua vai', 'Sát mặt đường', 'Từ cao hạ xuống', 'Từ thấp nâng lên', 'Cầm tay, hơi rung', 'Phóng to đột ngột'], VAO = ['Cắt thẳng', 'Mờ dần', 'Tối dần', 'Quét ngang', 'Lóe trắng', 'Lia nhanh'];
/** Mã trong hinh.json thành chữ. Mã lạ thì hiện nguyên chữ của máy chủ. */
const CHU = { toan: 'Toàn cảnh', toan_canh: 'Toàn cảnh', trung: 'Trung cảnh', trung_canh: 'Trung cảnh', can: 'Cận cảnh', can_canh: 'Cận cảnh', dac_ta: 'Đặc tả', yen: 'Máy đứng yên', dung_yen: 'Máy đứng yên', lia: 'Lia ngang', lia_ngang: 'Lia ngang', lia_doc: 'Lia dọc', day_vao: 'Đẩy vào', keo_ra: 'Kéo ra', theo: 'Máy chạy theo', chay_theo: 'Máy chạy theo', rung: 'Máy rung tay', cam_tay: 'Máy rung tay', cat: 'Cắt thẳng', hoa: 'Mờ dần', mo: 'Mờ dần', den: 'Tối dần', trang: 'Lóe trắng', quet: 'Quét ngang' };
const chuCua = (m) => CHU[m] ?? hoaDau(String(m ?? '').replace(/_/g, ' '));
const giayLe = (t) => `${Math.floor(t / 60)}:${(t % 60).toFixed(1).padStart(4, '0').replace('.', ',')}`;
/** Độ dài để đọc: dưới một phút thì lẻ tới phần mười giây, dài hơn thì phút và giây. */
const dai1 = (s) => (s < 60 ? giay(+s.toFixed(1)) : daiPhim(s));
const soGiay = (s) => { const m = /^\s*(?:(\d{1,3}):)?(\d{1,4}(?:[.,]\d{1,3})?)\s*$/.exec(s); return m ? (+m[1] || 0) * 60 + Number(m[2].replace(',', '.')) : NaN; };

let khung = null, ma = '', buoc = '', D = null, ct = null, khoa = '', hen = null, lan = 0, don = [], loiTai = '';   // D: danh sách; ct: chi tiết video đang mở; don: việc dọn khi rời màn
let nap = null;   // { ten, phan, loi }: tệp đang gửi, còn nguyên khi sang trang khác

export function dung(k, tham) { doiMan(); khung = k; const [m, b = ''] = tham.split('@'); if (m !== ma) ct = null; ma = m; buoc = b; khoa = ''; loiTai = ''; if (m ? ct : D) ve(); else veCho(); hoiMay(); }
export function roi() { doiMan(); khung = null; clearTimeout(hen); lan++; }
export function capNhat(loai) { if (!khung) return; if (loai === 'mang' && !TT.mat) hoiMay(); if (ct && nayBuoc() === 'so') ve(); if (loai === 'kho' && ct && nayBuoc() === 'vai') { khoa = ''; ve(); } }
function doiMan() { for (const f of don.splice(0)) f(); tatNghe(); }

const dangMo = (v) => ['cho', 'mo'].includes(v.trang_thai);
/** Hỏi máy chủ, vẽ lại phần đổi, rồi hẹn lần sau: 1 giây khi có việc đang chạy, 5 giây khi rảnh. */
async function hoiMay() {
  clearTimeout(hen); const l = ++lan, m = ma;
  try { const [r, ds] = await Promise.all([m ? may.mot(m) : may.tat(), m && !D && may.tat()]); if (l !== lan || !khung) return; if (ds) D = ds; loiTai = ''; if (m) ct = r; else D = r; }
  catch (e) { if (l !== lan || !khung) return; loiTai = e.ma === 404 && !m ? 'Bản app này chưa có phần Cover video. Cập nhật app rồi mở lại.' : e.message; if (m ? ct?.ma === m : D) { loiTai = ''; } }
  ve();
  const chay = m ? ct && (dangMo(ct) || ct.kich_ban === 'dang' || ct.cham?.trang_thai === 'dang' || ct.dong_tac_dang || ct.ve_luon) : D && (D.cong_cu.trang_thai === 'dang' || D.video.some((v) => dangMo(v) || v.kich_ban === 'dang'));
  hen = setTimeout(hoiMay, chay ? 1000 : 5000);
}
const lamXong = (f, n) => lam(async () => { await f(); await hoiMay(); }, n);
const toi = (m, b) => { const h = `#cover${m ? `/${m}${b ? `@${b}` : ''}` : ''}`; if (location.hash === h) { khoa = ''; ve(); } else location.hash = h; };
/** Màn đang xem: bước ghi trong địa chỉ nếu tới được, không thì bước xa nhất đã có. */
const duoc = (b) => ct.trang_thai === 'xong' && (b === 'kich-ban' ? ct.kich_ban !== 'chua' : b === 'so' ? !!ct.phim : true);
const nayBuoc = () => { if (ct.trang_thai !== 'xong') return ct.trang_thai === 'hoi' ? 'hoi' : 'mo'; if (BUOC.some(([b]) => b === buoc) && duoc(buoc)) return buoc; if (ct.kich_ban === 'loi') return 'kich-ban'; return ct.phim ? 'so' : ct.kich_ban !== 'chua' ? 'kich-ban' : 'goc'; };

const veCho = () => khung.replaceChildren(el('div', { class: 'trang cv-trang' }, el('div', { class: 'tren' }, el('h1', { tabindex: -1 }, TEN)), el('p', { class: 'mo', role: 'status' }, 'Đang mở')));
function ve() {
  if (loiTai) { khoa = ''; doiMan(); return khung.replaceChildren(el('div', { class: 'trang cv-trang' }, el('div', { class: 'tren' }, el('h1', { tabindex: -1 }, TEN)), khoiTrong('hinh/nv-gio.webp', ma ? 'Chưa mở được video này' : 'Chưa mở được trang này', loiTai, el('div', { class: 'cv-giua' }, nut('Thử lại', hoiMay, { kieu: 'chinh' }), ma && el('a', { class: 'nut', href: '#cover' }, 'Về danh sách'))))); }
  if (!ma) return D && veDanhSach(); if (!ct) return;
  const b = nayBuoc(), v = b === 'so' && layViec(ct.phim), k = [ma, b, ct.trang_thai, ct.ten, b === 'goc' && [ct.phan_tich?.nguoi?.map((n) => n.ma + n.ten).join(), ct.dong_tac?.map((d) => d.tep + d.vai).join(), ct.dong_tac_dang, ct.cho_may, ct.loi_viec, ct.doan?.tu, ct.doan?.den], ct.kich_ban, ct.kich_ban_ct?.cho, ct.phim, ct.ve_luon, b === 'kich-ban' && ct.loi_viec, b === 'so' && [v?.trang_thai, ct.cham?.trang_thai, ct.cham?.tong, ct.cham?.chua_do, v?.phim_luc]].join('|');
  if (k !== khoa) {
    khoa = k; doiMan(); const giu = khung.contains(document.activeElement);
    khung.replaceChildren(el('div', { class: 'trang cv-trang', 'data-buoc': b }, dauTrang(b), { hoi: manHoi, mo: manMo, goc: manGoc, chon: manChon, vai: manVai, 'kich-ban': manKichBan, so: manSo }[b]()));
    if (giu) $('h1', khung).focus({ preventScroll: true });
  }
  if ($('#cv-kb-buoc')) $('#cv-kb-buoc').textContent = ct.kich_ban_ct?.buoc ?? '';
  if (b === 'mo') capMo(); if (b === 'so') capSo();
  if (choPhim?.ma === ma && ct.phim && ct.phim !== choPhim.cu) { choPhim = null; if (b === 'kich-ban') return toi(ma, 'so'); }
  if (choThu === ma && !dangMo(ct)) { choThu = ''; if (ct.trang_thai === 'xong' && ct.kich_ban === 'chua') lam(() => lamLuon(chonCu)); }
}
function dauTrang(b) {
  return [el('div', { class: 'tren cv-tren' }, el('a', { class: 'tron', href: '#cover', 'aria-label': 'Về danh sách video', title: 'Về danh sách video' }, ic('trai')), el('h1', { tabindex: -1 }, ct.ten, ct.dai > 0 && el('small', {}, dai1(ct.dai))), nutHinh('but', 'Đổi tên video', hoiTen), nutHinh('xoa', 'Xóa video này', () => hoiXoa(ct, () => toi('')))),
    ct.trang_thai === 'xong' && el('nav', { class: 'cv-buoc', 'aria-label': 'Các bước cover' }, BUOC.map(([m, t], i) => { const mo = duoc(m), trong = [el('i', {}, i + 1), el('span', {}, t)]; return mo ? el('a', { href: `#cover/${ma}@${m}`, 'aria-current': m === b ? 'step' : null }, trong) : el('span', { class: 'khoa', title: m === 'so' ? 'Có sau khi vẽ phim' : 'Có sau khi Claude viết kịch bản' }, trong); }))];
}
function hoiTen() { const o = el('input', { class: 'o', type: 'text', maxlength: 120, value: ct.ten }); hoi({ ten: 'Đổi tên video', than: truong('Tên video', o), nut: 'Lưu tên', lam: async () => { const t = o.value.trim(); if (!t) throw new Error('Tên không được để trống.'); await may.lam(ma, 'doi-ten', { ten: t }); await hoiMay(); } }); o.select(); }
const hoiXoa = (v, xong) => hoi({ ten: 'Xóa video này?', than: el('p', {}, `“${v.ten}” cùng phần đã mổ và kịch bản sẽ mất hẳn. Phim đã vẽ vẫn còn trong Thư viện, công thức đã lưu vẫn còn.`), nut: 'Xóa', dong: 'Giữ lại', xau: true, lam: async () => { await may.lam(v.ma, 'xoa'); boNhap(v.ma); bao('Đã xóa video'); xong(); } });

/* ══ Danh sách: nạp video, video đã nạp, công thức ══ */
const TT_CHU = (v) => (v.trang_thai === 'hoi' ? 'Chờ bạn trả lời một câu' : v.trang_thai === 'cho' ? 'Đang chờ tới lượt' : v.trang_thai === 'mo' ? `Đang mổ ${Math.floor(v.phan * 100)}%` : v.trang_thai === 'loi' ? 'Mổ chưa xong, bấm để xem lý do' : v.trang_thai === 'huy' ? 'Đã dừng, bấm để làm tiếp' : v.diem != null ? `Đã cover, ${Math.round(v.diem)} trên 100 điểm` : v.phim ? 'Đã cover' : v.kich_ban === 'dang' ? 'Claude đang viết kịch bản' : v.kich_ban === 'xong' ? 'Kịch bản chờ bạn duyệt' : v.kich_ban === 'loi' ? 'Chưa viết được kịch bản' : 'Đã mổ xong, chọn cover gì');
function veDanhSach() {
  const c = D.cong_cu, k = JSON.stringify([c.trang_thai, c.nap_duoc, c.phan.map((x) => x.xong), D.video.map((v) => [v.ma, v.ten, v.trang_thai, v.kich_ban, v.phim, v.diem, v.co_bia]), D.cong_thuc]);
  if (k !== khoa) {
    khoa = k; const f = document.activeElement?.id, trang = el('div', { class: 'trang cv-trang', id: 'cv-ds', ondragover: (e) => { if ([...e.dataTransfer.types].includes('Files')) { e.preventDefault(); trang.classList.add('keo'); } }, ondragleave: (e) => { if (!trang.contains(e.relatedTarget)) trang.classList.remove('keo'); }, ondrop: (e) => { e.preventDefault(); trang.classList.remove('keo'); nhanTep([...e.dataTransfer.files]); } },
      el('div', { class: 'tren' }, el('h1', { tabindex: -1 }, TEN)), el('p', { class: 'cv-nhac' }, `Phần này mới có. App nghe lời và đoán người nói có lúc sai, nên bạn xem lại lời và kịch bản trước khi vẽ. Video dài bao nhiêu cũng làm được: app chia thành nhiều chương, tắt đi mở lại vẫn làm tiếp.`), el('section', { class: 'cv-nap vat', id: 'cv-nap' }), c.trang_thai !== 'xong' && c.nap_duoc && el('section', { class: 'cv-nap cv-bo vat', id: 'cv-bo' }),
      D.video.length > 0 && el('section', {}, el('h2', { class: 'cv-h2' }, 'Video đã nạp'), el('ul', { class: 'phim-ds cv-luoi' }, D.video.map(theVideo))),
      D.cong_thuc.length > 0 && el('section', {}, el('h2', { class: 'cv-h2' }, 'Công thức đã lưu'), el('p', { class: 'mo cv-ta' }, 'Cách edit của một video, dùng lại cho chuyện khác mà không phải mổ lại.'), el('ul', { class: 'cv-ct' }, D.cong_thuc.map(theCT))));
    khung.replaceChildren(trang); veNap(); if ($('#cv-bo')) veCongCu($('#cv-bo')); if (f) document.getElementById(f)?.focus({ preventScroll: true });
  }
  if (c.trang_thai !== 'xong') capCongCu();
  for (const v of D.video) if (v.trang_thai === 'mo') { const o = $(`[data-ma="${v.ma}"]`, khung); if (!o) continue; $('.cv-tt', o).textContent = TT_CHU(v); $('.thanh', o)?.style.setProperty('--p', v.phan * 100); }
}
const theVideo = (v) => el('li', { class: 'phim', 'data-ma': v.ma }, el('a', { class: 'bia vat trong-clip', href: `#cover/${v.ma}`, 'aria-label': `Mở ${v.ten}` }, v.co_bia ? el('img', { src: U(v.ma, 'bia'), alt: '', loading: 'lazy' }) : el('span', { class: 'cv-khong' }, ic('phim')), v.dai > 0 && el('span', { class: 'cv-dai-so' }, phutGiay(v.dai))),
  v.trang_thai === 'mo' && el('div', { class: 'thanh', style: { '--p': v.phan * 100 }, 'aria-hidden': 'true' }, el('i')), el('div', { class: 'duoi' }, el('div', {}, el('h3', { title: v.ten }, v.ten), el('p', { class: `cv-tt${v.trang_thai === 'loi' || v.kich_ban === 'loi' ? ' xau' : ''}` }, TT_CHU(v)), el('p', {}, baoGio(v.tao_luc))), nutHinh('xoa', `Xóa ${v.ten}`, () => hoiXoa(v, hoiMay))));
const taCT = (c) => [`${c.so_cu} cú máy`, dai1(c.dai), c.bpm && `nhạc ${Math.round(c.bpm)} nhịp một phút`].filter(Boolean).join(', ');
const theCT = (c) => el('li', {}, c.co_bia ? el('img', { src: `${G}/cong-thuc/${c.ma}/bia`, alt: '', loading: 'lazy' }) : el('span', { class: 'cv-khong' }, ic('canh')), el('div', {}, el('b', {}, c.ten), el('p', { class: 'mo nho' }, taCT(c))),
  nut('Dùng cho phim mới', (e) => lam(async () => { const r = await may.congThuc(`${c.ma}/dung`, {}); toi(r.ma, 'chon'); }, e.currentTarget), { kieu: 'can-mang' }), nutHinh('xoa', `Xóa công thức ${c.ten}`, () => hoi({ ten: 'Xóa công thức này?', than: el('p', {}, `“${c.ten}” sẽ mất hẳn. Video và phim đã làm vẫn còn.`), nut: 'Xóa', dong: 'Giữ lại', xau: true, lam: async () => { await may.congThuc(`${c.ma}/xoa`, {}); await hoiMay(); bao('Đã xóa công thức'); } })));

const napDuoc = () => D.cong_cu.trang_thai === 'xong' || D.cong_cu.nap_duoc === true;
function veNap() {
  const o = $('#cv-nap'); if (!o) return; const gh = D.gioi_han;
  if (!napDuoc()) return veCongCu(o);
  if (nap && !nap.loi) return o.replaceChildren(NETNEN(), el('div', { class: 'cv-nap-chu' }, el('h2', {}, 'Đang đưa video vào app'), el('p', { class: 'cv-gon' }, nap.ten), el('div', { class: 'thanh', id: 'cv-nap-thanh', role: 'progressbar', 'aria-label': 'Đang đưa video vào app', 'aria-valuemin': 0, 'aria-valuemax': 100, style: { '--p': nap.phan * 100 } }, el('i')), el('p', { id: 'cv-nap-so' })));
  const tep = el('input', { type: 'file', id: 'cv-tep', accept: 'video/*,.mp4,.mov,.mkv,.webm,.avi,.m4v', 'aria-label': 'Chọn video trên máy', onchange: () => { const ds = [...tep.files]; tep.value = ''; nhanTep(ds); } });
  o.replaceChildren(NETNEN(), el('div', { class: 'cv-nap-chu' }, el('h2', {}, 'Thả video vào đây'), el('p', {}, 'App xem từng cú máy, nghe lời và nhạc, rồi làm lại thành phim hoạt hình với nhân vật của bạn.'), nap?.loi && el('p', { class: 'cv-nap-loi', role: 'alert' }, nap.loi),
    el('div', { class: 'cv-nap-nut' }, el('label', { class: 'nut to tep-nut can-mang' }, ic('nhap'), 'Chọn video trên máy', tep), el('p', {}, `MP4, MOV, MKV, WEBM. Dài nhất ${lau(gh.giay)}, nặng nhất ${nang(gh.byte)}. Cover cả video hoặc chỉ một đoạn.`))),
    el('div', { class: 'cv-nap-hinh', 'aria-hidden': 'true' }, el('img', { src: 'hinh/nv-ho.webp', alt: '' }), el('img', { src: 'hinh/nv-dom_dom.webp', alt: '' })));
}
async function nhanTep(ds) {
  if (!ds.length) return; if (nap && !nap.loi) return bao('Đang đưa một video vào app. Chờ xong rồi thêm tiếp.', { xau: true });
  if (!napDuoc()) return bao('Tải bộ mổ video trước, xong rồi thả video vào.', { xau: true });
  const t = ds[0], gh = D.gioi_han; if (ds.length > 1) bao('Mỗi lần một video. App lấy video đầu tiên.');
  if (!/^video\//.test(t.type) && !/\.(mp4|mov|mkv|webm|avi|m4v)$/i.test(t.name)) { nap = { loi: `${t.name} không phải video. Hãy chọn tệp MP4, MOV, MKV hoặc WEBM.` }; return veNap(); }
  if (t.size > gh.byte) { nap = { loi: `Video này nặng ${nang(t.size)}, app nhận nhiều nhất ${nang(gh.byte)}. Cắt ngắn hoặc dùng bản nhẹ hơn.` }; return veNap(); }
  nap = { ten: t.name, phan: 0 }; veNap();
  try {
    const r = await may.nap(t, (p) => { nap.phan = p; const o = $('#cv-nap-thanh'); if (!o) return; o.style.setProperty('--p', p * 100); o.setAttribute('aria-valuenow', Math.round(p * 100)); $('#cv-nap-so').textContent = p < 1 ? `${nang(p * t.size)} trên ${nang(t.size)}` : 'Đang đọc video'; });
    nap = null; if (khung && !ma) toi(r.ma); else bao('Đã nạp video', { nut: 'Mở', lam: () => toi(r.ma) });
  } catch (e) { nap = { loi: e.message }; if (khung && !ma) veNap(); else bao(e.message, { xau: true }); }
}

/* ── Bộ công cụ chưa tải ── */
function veCongCu(o) {
  const c = D.cong_cu, dang = c.trang_thai === 'dang', do_ = c.trang_thai === 'dung' || c.trang_thai === 'loi' && c.da_tai > 0, con = c.nap_duoc && !dang && !do_;
  o.replaceChildren(NETNEN(), el('div', { class: 'cv-nap-chu' }, el('h2', {}, dang ? 'Đang tải bộ mổ video' : c.trang_thai === 'loi' ? 'Tải bộ mổ video bị ngắt' : do_ ? 'Đã tạm dừng tải' : con && c.da_tai > 0 ? `Còn thiếu ${nang(c.byte - c.da_tai)} công cụ` : `Tải bộ mổ video, ${nang(c.byte)}`), el('p', {}, dang ? 'Cứ sang trang khác làm việc, app vẫn tải. Tắt app rồi mở lại thì tải tiếp từ chỗ dở.' : do_ ? 'Phần đã tải vẫn được giữ, bấm Tải tiếp là chạy tiếp từ chỗ dở.' : con ? 'Thiếu phần nào thì app bỏ qua việc đó, các việc khác vẫn chạy.' : 'Chỉ tải một lần. Sau đó app tự nghe lời, tách nhạc và xem cú máy ngay trên máy này.'),
    c.loi && el('p', { class: 'cv-nap-loi', role: 'alert' }, c.loi), (dang || do_) && [el('div', { class: 'thanh', id: 'cv-cc', role: 'progressbar', 'aria-label': 'Tiến độ tải', 'aria-valuemin': 0, 'aria-valuemax': 100 }, el('i')), el('p', { id: 'cv-cc-so' })],
    el('div', { class: 'cv-nap-nut' }, dang ? nut('Tạm dừng', (e) => lamXong(() => may.congCu('dung'), e.currentTarget), { kieu: 'to can-mang' }) : nut(do_ ? 'Tải tiếp' : 'Tải về', (e) => lamXong(() => may.congCu('tai'), e.currentTarget), { kieu: 'to can-mang', hinh: 'xuat' }))),
  el('ul', { class: 'cv-phan', id: 'cv-phan', 'aria-label': 'Các phần cần tải' }));
  capCongCu();
}
function capCongCu() {
  const c = D.cong_cu, o = $('#cv-cc'), p = c.byte ? c.da_tai / c.byte : 0;
  if (o) { o.style.setProperty('--p', p * 100); o.setAttribute('aria-valuenow', Math.round(p * 100)); $('#cv-cc-so').textContent = `${c.trang_thai === 'dang' && c.buoc && c.buoc !== 'Đang tải' ? `${c.buoc}, ` : ''}${nang(c.da_tai)} trên ${nang(c.byte)}${c.trang_thai === 'dang' && c.toc_do > 0 && (!c.buoc || c.buoc === 'Đang tải') ? `, còn khoảng ${lau((c.byte - c.da_tai) / c.toc_do)}, chưa tính lúc giải nén` : ''}`; }
  const o2 = $('#cv-phan'); if (!o2 || o2.contains(document.activeElement) && c.trang_thai !== 'dang') return;
  o2.replaceChildren(...c.phan.map((x) => el('li', { class: x.xong ? 'xong' : '' }, x.xong ? ic('v') : el('i'), el('div', {}, el('b', {}, x.ten), el('small', {}, x.ta, !x.xong && x.chon_them && `. ${x.chon_them}`)), el('span', {}, !x.xong && x.da_tai > 0 ? `${Math.floor(x.da_tai / x.byte * 100)}%` : nang(x.byte)), !x.xong && x.ma && c.trang_thai !== 'dang' && nutHinh('xuat', `Chỉ tải phần ${x.ten}`, (e) => lamXong(() => may.congCu('tai', { phan: [x.ma] }), e.currentTarget), { class: 'tron can-mang' }))));
}

/* ══ Hỏi một câu ══ */
function manHoi() {
  const tra = (cua) => (e) => lamXong(() => may.lam(ma, 'cua-toi', { cua_toi: cua }), e.currentTarget), o = (cua, ten, ta) => el('button', { type: 'button', class: 'cv-chon-to vat can-mang', onclick: tra(cua) }, el('b', {}, ten), el('span', {}, ta), ic('phai'));
  return el('div', { class: 'cv-hoi' }, el('div', { class: 'cv-man vat' }, videoGoc()), el('div', {}, el('h2', {}, 'Video này của ai?'), el('p', { class: 'mo' }, 'Trả lời xong là app bắt đầu mổ video.'), el('div', { class: 'cv-hai-nut' }, o(true, 'Của tôi, hoặc tôi được phép dùng', 'Giữ được lời thoại và dùng lại tiếng gốc.'), o(false, 'Của người khác', 'Claude viết lời và tình tiết mới. Không chép nhân vật, nhạc hay logo.'))));
}
const videoGoc = (tt = {}) => { const v = el('video', { src: U(ma, 'video'), poster: ct.co_bia ? U(ma, 'bia') : null, preload: 'metadata', playsInline: true, controls: true, 'aria-label': `Video ${ct.ten}`, ...tt }); don.push(() => { v.pause(); v.removeAttribute('src'); v.load(); }); return v; };

/* ══ Đang mổ: từng bước, ảnh cú máy hiện dần ══ */
function manMo() {
  const hong = ct.trang_thai === 'loi', dung_ = ct.trang_thai === 'huy';
  const nutMo = el('div', { class: 'cv-nap-nut' }, hong || dung_ ? nut(hong ? 'Thử lại' : 'Mổ tiếp', (e) => lamXong(() => may.lam(ma, 'lam-lai'), e.currentTarget), { kieu: 'to can-mang' }) : nut('Dừng', (e) => lamXong(() => may.lam(ma, 'huy'), e.currentTarget), { kieu: 'can-mang' })); // hỏng hay đã dừng thì nút là việc cần làm ngay, để trên danh sách bước
  return el('div', { class: 'cv-mo vat' }, NETNEN(), el('div', { class: 'cv-mo-trai' }, el('h2', { id: 'cv-mo-ten' }, hong ? 'Chưa mổ xong được' : dung_ ? 'Đã dừng mổ' : ct.trang_thai === 'cho' ? 'Đang chờ tới lượt' : 'Đang mổ video'), hong && el('p', { class: 'cv-nap-loi', role: 'alert' }, ct.loi), dung_ && el('p', {}, 'Phần đã mổ vẫn còn. Bấm Mổ tiếp là chạy tiếp từ bước dở.'), ...(hong || dung_ ? [nutMo, el('ol', { id: 'cv-cac' })] : [el('ol', { id: 'cv-cac' }), nutMo])),
  el('div', { class: 'cv-mo-hinh' }, el('div', { class: 'cv-mo-to' }, ct.co_bia && el('img', { id: 'cv-mo-anh', src: U(ma, 'bia'), alt: '' })), el('p', { id: 'cv-mo-chu' })), el('div', { class: 'cv-mo-dai', id: 'cv-mo-dai', 'aria-hidden': 'true' }));
}
function capMo() {
  const ds = ct.cac_buoc ?? []; let i = 0;
  $('#cv-cac').replaceChildren(...ds.map((b) => { i++; const chay = b.trang_thai === 'dang'; return el('li', { class: b.trang_thai, 'aria-current': chay ? 'step' : null }, el('i', {}, b.trang_thai === 'xong' ? ic('v') : b.trang_thai === 'loi' ? '!' : i), el('div', {}, el('b', {}, b.ten), (chay && ct.cho_may || b.chu) && el('small', {}, chay && ct.cho_may || b.chu), chay && (b.phan == null ? el('div', { class: 'go' }) : el('div', { class: 'thanh', role: 'progressbar', 'aria-label': b.ten, 'aria-valuemin': 0, 'aria-valuemax': 100, 'aria-valuenow': Math.round(b.phan * 100), style: { '--p': b.phan * 100 } }, el('i')))), el('span', {}, chay && b.phan != null ? `${Math.round(b.phan * 100)}%` : b.trang_thai === 'bo' ? 'Bỏ qua' : '')); }));
  // Biết giây cắt trước khi có ảnh: ảnh nào chưa có thì gỡ ra, lượt hỏi sau thử lại từ đó.
  const cu = ct.hinh?.cu ?? [], o = $('#cv-mo-dai'), anh = (k) => { const a = el('img', { src: uCu(ma, k), alt: '', style: { '--g': cu[k].den - cu[k].tu }, onload: () => { a.hidden = false; const to = $('#cv-mo-anh'); if (to && k >= +(to.dataset.k ?? -1)) { to.dataset.k = k; to.src = a.src; } if (o.isConnected && o.children.length === k + 1 && k + 1 < cu.length) o.append(anh(k + 1)); }, onerror: () => a.remove() }); a.hidden = true; return a; };
  if (o.children.length < cu.length && !(o.lastChild?.hidden)) o.append(anh(o.children.length));
  const l = ct.tieng?.loi?.at(-1); $('#cv-mo-chu').textContent = l ? `“${l.chu}”` : cu.length ? `Đã thấy ${cu.length} cú máy` : '';
}

/* ══ Kết quả mổ: video, dòng thời gian bốn hàng, lời, nhạc, chữ ══ */
const cuTai = (cu, t) => { const i = cu.findIndex((c) => t < c.den); return i < 0 ? cu.length - 1 : i; };
/** Hai dòng chữ là một: máy đọc mỗi cú một lần nên có thể lệch dấu câu, sót một hai tiếng. */
const cungChu = (a, b) => { const t = (s) => new Set(boDau(s).match(/[\p{L}\p{N}]+/gu) ?? []), A = t(a), B = t(b), chung = [...A].filter((x) => B.has(x)).length; return chung > 0 && chung / (A.size + B.size - chung) >= .7; };
/** Khẩu hiệu nằm suốt video được đọc lại ở từng cú: gộp thành một dòng, từ lúc hiện đầu tới lúc mất hẳn. Chỗ giữa sót vài giây vẫn tính là liền. */
export function gopChu(ds, ho = 6) {
  const ra = []; for (const c of ds) { const cu = ra.findLast((x) => cungChu(x.noi_dung, c.noi_dung) && c.tu - x.den <= ho); if (cu) { cu.den = Math.max(cu.den, c.den); cu.lan++; if (c.noi_dung.split(/\s+/).length > cu.noi_dung.split(/\s+/).length) cu.noi_dung = c.noi_dung; } else ra.push({ ...c, lan: 1 }); } return ra;
}
const chuTrong = () => gopChu((ct.hinh?.cu ?? []).flatMap((c) => c.chu ?? []));
const suot = (c) => c.lan > 1 && c.den - c.tu >= (ct.hinh?.dai ?? ct.dai) * .8;
function manGoc() {
  const cu = ct.hinh?.cu ?? [], loi = ct.tieng?.loi ?? [], nhac = ct.tieng?.nhac ?? [], vd = coVideo() ? videoGoc() : el('video'), oCu = el('div', { class: 'cv-cu', id: 'cv-cu' }); let nay = -1;
  const den = (t, phat = false) => { vd.currentTime = t; if (!coVideo()) return luon(); if (phat) vd.play().catch(() => {}); };
  const tg = dongThoiGian(vd, den), doan = oDoanCover(vd, den, tg), luon = () => { const i = cuTai(cu, vd.currentTime); tg.kim(vd.currentTime); if (i !== nay && cu[i]) { nay = i; tg.cu(i); veCu(oCu, cu[i], i); } }; let h = 0; const nhip = () => { luon(); h = vd.paused ? 0 : requestAnimationFrame(nhip); };
  vd.addEventListener('play', nhip); for (const s of ['pause', 'seeking', 'seeked', 'loadedmetadata']) vd.addEventListener(s, luon); don.push(() => cancelAnimationFrame(h));
  const chu = chuTrong(); luon();
  return [chiDuong(), el('div', { class: 'cv-xem', style: { '--r': coVideo() ? (ct.hinh?.rong || 16) / (ct.hinh?.cao || 9) : 16 / 9 } }, coVideo() ? el('div', { class: 'cv-man vat' }, vd) : el('div', { class: 'cv-man cv-ctm vat' }, ic('canh'), el('h2', {}, 'Làm từ công thức'), el('p', {}, 'Chỉ có nhịp cắt và cách quay, không có hình hay lời của video cũ.')), el('div', { class: 'cv-ben' }, oCu, el('div', { class: 'cv-ben-nut' }, nut('Lưu cách edit thành công thức', hoiCongThuc, { kieu: 'can-mang' })))), tg.o, doan,
    coVideo() && el('div', { class: 'cv-cot' }, el('section', {}, el('div', { class: 'cv-dau' }, el('h2', {}, 'Lời thoại'), el('span', { class: 'mo nho', id: 'cv-luu', role: 'status' }), (ct.chua_nghe || ct.chua_tach && D?.cong_cu?.phan.some((p) => p.ma === 'tach' && p.xong)) && nut('Nghe lại', ngheLai, { kieu: 'can-mang', id: 'cv-nghe-lai' })), ct.tieng?.da_bo?.length > 0 && el('p', { class: 'cv-nhac' }, `App đã bỏ câu nghe như lời bịa của máy: “${ct.tieng.da_bo.slice(0, 3).join('”, “')}”. Trong video có nói thật thì thêm lại.`), oLoi(loi, den, () => vd.currentTime), oNguoi()),
      el('section', {}, el('h2', {}, 'Nhạc'), nhac.length ? el('ul', { class: 'cv-ke' }, nhac.map((n) => el('li', {}, nutGiay(n.tu, den), el('span', {}, `Tới ${giayLe(n.den)}${n.bpm ? `, ${Math.round(n.bpm)} nhịp một phút` : ''}`)))) : el('p', { class: 'mo' }, ct.chua_tach ? 'App chưa tách nhạc khỏi giọng nên chưa chắc có nhạc nền hay không. Vẫn cover được. Muốn tách thì tải phần Tách giọng khỏi nhạc trong Cài đặt.' : 'Không thấy nhịp nhạc rõ.'), ct.tieng?.tep && el('div', { class: 'cv-nghe' }, [['giong', 'Chỉ giọng nói'], ['nhac', 'Chỉ nhạc'], ['khac', 'Tiếng khác']].filter(([m]) => ct.tieng.tep[m]).map(([m, t]) => el('div', {}, nutNghe(U(ma, `tieng/${m}`), t.toLowerCase()), t))),
        el('h2', {}, 'Chữ trên hình'), chu.length ? el('ul', { class: 'cv-ke' }, chu.map((c) => el('li', {}, nutGiay(c.tu, den), el('span', {}, c.noi_dung, c.lan > 1 && el('small', { class: 'mo khoi' }, suot(c) ? 'Hiện suốt video' : `Hiện tới ${giayLe(c.den)}`))))) : el('p', { class: 'mo' }, 'Không thấy tiêu đề hay khẩu hiệu nào. Phụ đề và biển hiệu trong cảnh không tính.'), ...oDongTac())), thanhCover()];
}
/* Mổ xong thì đi đâu tiếp: một câu chỉ đường ở đầu trang, và thanh nút luôn nằm trong màn. */
const THU_GIAY = 15;
/** Đổi đoạn mà app phải xem lại thì mã vai đổi nghĩa, bỏ vai đang chọn; app cắt từ bản đã xem thì vai vẫn đúng người, giữ. */
const boVai = (r) => (r?.giu_vai ? {} : { vai: {}, noi: {} });
/** Đoạn làm thử: chừng 15 giây đầu, dừng ở chỗ cắt gần đó cho khỏi cụt cảnh. */
export const doanThu = (cu) => { const g = cu.map((c) => c.den).filter((t) => t >= 10 && t <= 18).sort((a, b) => Math.abs(a - THU_GIAY) - Math.abs(b - THU_GIAY))[0]; return { tu: 0, den: +(g ?? THU_GIAY).toFixed(2) }; };
const nenThu = () => coVideo() && !!ct.doan && ct.doan.den - ct.doan.tu > (D?.gioi_han?.canh ?? 30) + .05;
function chiDuong() {
  const co = ct.kich_ban !== 'chua', cau = ct.phim ? 'Video này đã có phim cover. Xem ở bước So hai phim, hoặc cover lại kiểu khác.' : co ? 'Claude đã làm tới bước kịch bản. Duyệt xong kịch bản thì vẽ phim.' : 'Bấm một lần, app tự viết kịch bản, tự sửa rồi vẽ ra phim.';
  return el('div', { class: 'cv-duong', role: 'status', 'data-moi': !co }, el('p', {}, el('b', {}, 'Mổ xong. '), cau), !co && el('div', { class: 'cv-di' }, nut('Cover luôn ra phim', (e) => coverLuon(e.currentTarget), { kieu: 'chinh can-mang', id: 'cv-ra-phim' })), co ? moiCa() : nenThu() && el('div', { class: 'cv-thu' }, el('p', {}, `Phim sẽ dài ${daiPhim(Math.round(ct.doan.den - ct.doan.tu))}, phải chờ lâu và tốn nhiều lượt Claude. Nên thử ${THU_GIAY} giây đầu trước, ưng rồi làm cả video.`), nut(`Làm thử ${THU_GIAY} giây đầu`, (e) => lamThu(e.currentTarget), { kieu: 'can-mang', id: 'cv-thu' })));
}
/** Đã làm thử đoạn đầu: chỉ cách làm cả video, giữ nguyên cách cover và lời dặn đã chọn. */
const conThu = () => coVideo() && !!ct.doan && !dangMo(ct) && ct.doan.tu < .05 && ct.doan.den <= 18.05 && Math.min(ct.dai, D?.gioi_han?.phim_giay ?? 30) - ct.doan.den > 2;
const lamCa = () => hoi({ ten: 'Làm cả video?', than: el('p', {}, `App xem cả ${daiPhim(Math.round(Math.min(ct.dai, D?.gioi_han?.phim_giay ?? 30)))} rồi Claude viết kịch bản mới. Phim thử vẫn còn trong Thư viện.`), nut: 'Làm cả video', dong: 'Để sau', lam: async () => {
  const m = ma, x = layNhap(), chon = x.chon; const r = await may.lam(m, 'doan', { tu: 0, den: Math.min(ct.dai, D?.gioi_han?.phim_giay ?? 30) }); choThu = m; chonCu = chon; KB = null; if (m === ma) ghiNhap({ ...x, ...boVai(r) }); await hoiMay(); if (ma === m) toi(m, 'goc'); bao('App đang xem cả video, xong thì Claude viết kịch bản luôn.'); } });
const moiCa = () => conThu() && el('div', { class: 'cv-thu' }, el('p', {}, `Đây là bản thử ${giay(+ct.doan.den.toFixed(1))} đầu. Ưng rồi thì làm cả video.`), nut('Làm cả video', lamCa, { kieu: 'can-mang', id: 'cv-ca' }));
function thanhCover() {
  if (ct.kich_ban !== 'chua') return el('div', { class: 'cv-thanh' }, el('a', { class: 'nut', href: `#cover/${ma}@chon` }, 'Cover lại kiểu khác'), el('a', { class: 'nut chinh', href: `#cover/${ma}@${ct.phim ? 'so' : 'kich-ban'}` }, ct.phim ? 'So hai phim' : 'Xem kịch bản', ic('phai')));
  return el('div', { class: 'cv-thanh' }, el('p', { class: 'mo nho' }, 'Muốn tự duyệt trước khi vẽ thì chọn một trong hai cách này.'), nut('Viết kịch bản cho tôi duyệt', (e) => lam(lamLuon, e.currentTarget), { kieu: 'can-mang', id: 'cv-luon' }), el('a', { class: 'nut chinh', id: 'cv-bat-dau', href: `#cover/${ma}@chon` }, 'Tự chọn từng bước', ic('phai')));
}
const guiViet = async (x, veLuon = false) => { choPhim = veLuon ? { ma, cu: ct.phim } : null; await may.lam(ma, 'viet', { ...(veLuon ? { ve_luon: true } : {}), chon: x.chon, yeu_cau: x.yeu_cau.trim(), vai: x.vai, noi: x.noi, ...guiTc(x) }); KB = null; ct.kich_ban = 'dang'; ct.kich_ban_ct = { trang_thai: 'dang' }; ct.ve_luon = veLuon; toi(ma, 'kich-ban'); hoiMay(); };
/** Cover toàn bộ với vai đang xếp sẵn rồi nhờ Claude viết luôn. Còn vai chưa có ai thì dừng ở bước gán vai cho người dùng chọn. */
async function lamLuon(chon = null, veLuon = false) {
  const m = ma; if (!await luuLoi?.ngay() && luuLoi) return; if (ma !== m) return;
  const x = layNhap(), pt = ct.phan_tich ?? {}; x.chon = Array.isArray(chon) && chon.length ? chon : ['noi_dung', 'kich_ban', 'cach_edit', 'toan_bo']; ghiNhap(x);
  const thieu = (pt.nguoi ?? []).filter((n) => !x.vai[n.ma]).length + (pt.noi ?? []).filter((n) => !x.noi[n.ma]).length; if (thieu) { toi(ma, 'vai'); return bao(`Còn ${thieu} chỗ Claude chưa gợi ý được. Chọn giúp rồi bấm Nhờ Claude viết kịch bản.`, { xau: true }); }
  await guiViet(x, veLuon);
}
/** Một nút làm hết: Claude gợi ý vai, viết kịch bản, app tự chấm, tự sửa rồi vẽ ra phim. Vai hay nơi Claude chưa gợi ý được thì app chọn giúp, không dừng lại hỏi. */
function coverLuon(n) {
  const chay = async () => {
    const x = layNhap(), pt = ct.phan_tich ?? {}, chia = (ds, o, kho) => { const da = new Set(Object.values(o)); for (const y of ds ?? []) if (!o[y.ma]) { const m = kho.find((k) => !da.has(k.ma)) ?? kho[0]; if (m) { o[y.ma] = m.ma; da.add(m.ma); } } };
    chia(pt.nguoi, x.vai, dsNhanVat().filter((k) => k.ngan !== 'Đồ vật sống')); chia(pt.noi, x.noi, dsBoiCanh()); ghiNhap(x); await lamLuon(null, true);
  };
  if (!nenThu()) return lam(chay, n);
  hoi({ ten: 'Cover cả video này?', than: el('p', {}, `Phim sẽ dài ${daiPhim(Math.round(ct.doan.den - ct.doan.tu))}, phải chờ lâu và tốn nhiều lượt Claude. Muốn xem thử trước thì đóng hộp này rồi bấm Làm thử ${THU_GIAY} giây đầu.`), nut: 'Cover cả video', dong: 'Để sau', lam: chay });
}
let choPhim = null;   // vừa bấm Cover luôn: phim mới hiện ra thì sang màn phim
let choThu = '', chonCu = null;   // video đang được mổ lại đoạn thử: xong thì làm luôn
const lamThu = (n) => lamXong(async () => { const m = ma; if (luuLoi && !await luuLoi.ngay()) return; const r = await may.lam(m, 'doan', doanThu(ct.hinh?.cu ?? [])); choThu = m; chonCu = null; KB = null; const x = nho.doc('cover')?.[m]; if (x && m === ma) ghiNhap({ ...x, ...boVai(r) }); bao('App đang xem lại riêng đoạn đầu, xong thì Claude viết kịch bản luôn.'); }, n);
/** Phim dài hơn một cảnh thì nói trước là phải chờ lâu. */
const chuongUoc = (l) => { const c = D?.gioi_han?.canh ?? 30; if (!(l > c)) return ''; const n = Math.max(2, Math.round(l / 22)); return ` Chia chừng ${n} chương, Claude viết mỗi chương vài phút nên khoảng ${lau(n * 270)} mới xong phần viết.`; };
/** Đoạn của video sẽ thành phim. Đổi đoạn thì máy chủ bỏ kịch bản cũ và phân tích lại. */
function oDoanCover(vd, den, tg) {
  const d = ct.doan; if (!d || !coVideo()) return null; const dai = ct.dai, max = Math.min(dai, D?.gioi_han?.phim_giay ?? 30), moi = { tu: d.tu, den: d.den }, ta = el('p', { class: 'mo nho', role: 'status' });
  const cap = () => { iTu.value = giayLe(moi.tu); iDen.value = giayLe(moi.den); tg.doan(moi.tu, moi.den); const l = moi.den - moi.tu, doi = Math.abs(moi.tu - d.tu) > .01 || Math.abs(moi.den - d.den) > .01, sai = l < 2 || l > max + .01; nDoi.disabled = !doi || sai; ta.textContent = sai ? `Đoạn đang dài ${dai1(l)}. Chọn từ 2 giây tới ${dai1(max)}.` : `Phim lấy ${dai1(l)}, từ ${giayLe(moi.tu)} tới ${giayLe(moi.den)}.${chuongUoc(l)}`; ta.classList.toggle('xau', sai); };
  const doc = (k, i) => () => { const t = soGiay(i.value); if (t >= 0 && t <= dai + .05) moi[k] = Math.min(dai, +t.toFixed(2)); else bao('Ghi giờ trong video, ví dụ 0:03,5', { xau: true }); cap(); };
  const o = (ten) => el('input', { class: 'o', type: 'text', inputmode: 'decimal', maxlength: 8, 'aria-label': ten }), iTu = o('Đoạn cover bắt đầu lúc'), iDen = o('Đoạn cover hết lúc'); iTu.onchange = doc('tu', iTu); iDen.onchange = doc('den', iDen);
  const gui = async () => { const r = await may.lam(ma, 'doan', { tu: moi.tu, den: moi.den }); KB = null; const n = nho.doc('cover')?.[ma]; if (n) ghiNhap({ ...n, ...boVai(r) }); await hoiMay(); };
  const nDoi = nut('Đổi đoạn', (e) => (ct.kich_ban === 'chua' ? lam(gui, e.currentTarget) : hoi({ ten: 'Đổi đoạn cover?', than: el('p', {}, 'Kịch bản hiện có sẽ bị bỏ, app phân tích lại đoạn mới. Phim đã vẽ vẫn còn trong Thư viện.'), nut: 'Đổi đoạn', dong: 'Giữ đoạn cũ', xau: true, lam: gui })), { kieu: 'can-mang' });
  const k = el('section', { class: 'cv-doan' }, el('h2', {}, 'Đoạn sẽ cover'), el('div', { class: 'cv-doan-o' }, el('span', {}, 'Từ'), iTu, el('span', {}, 'tới'), iDen, nut('Bắt đầu từ chỗ đang xem', () => { const l = Math.min(max, Math.max(2, moi.den - moi.tu)); moi.tu = +Math.max(0, Math.min(dai - 2, vd.currentTime)).toFixed(2); if (moi.den - moi.tu < 2 || moi.den - moi.tu > max) moi.den = +Math.min(dai, moi.tu + l).toFixed(2); cap(); }), nut('Xem đoạn này', () => den(moi.tu, true)), d.den - d.tu < max - .05 && nut(max >= dai ? 'Lấy cả video' : `Lấy ${daiPhim(max)} đầu`, () => { moi.tu = 0; moi.den = max; cap(); nDoi.focus(); }), nDoi), ta); cap(); return k;
}
/** Gửi tệp động tác đã bắt sang Kho tài nguyên, ngăn Động tác, để dùng cho phim khác. */
async function catDongTac(x, i, ai) {
  const r = await fetch(U(ma, `dong-tac/${encodeURIComponent(x.tep)}`)); if (!r.ok) throw new Error('Không đọc được động tác này. Bấm Bắt lại rồi thử lại.');
  const ten = `${ai.find((n) => n.ma === x.vai)?.ten ?? 'Động tác'} ${i + 1}, ${ct.ten}`.replace(/[\\/:*?"<>|]/g, ' ').slice(0, 56), d = { ...await r.json(), ten }, k = await api.tnNhap(new File([JSON.stringify(d)], `${ten}.dongtac.json`, { type: 'application/json' }));
  bao(k.mon?.length ? 'Đã cất vào Kho, ngăn Động tác' : 'Động tác này đã có trong Kho', { nut: 'Mở Kho', lam: () => { location.hash = '#kho/dong_tac'; } });
}
function oDongTac() {
  const ds = ct.dong_tac, ai = ct.phan_tich?.nguoi ?? [], chon = (x, i, k) => { const q = k === undefined ? null : x.cu[k]; return oChon([['', 'Chưa rõ là ai'], ...ai.map((n) => [n.ma, n.ten])], (q && q.ai !== undefined ? q.ai : x.vai) ?? '', (v) => lamXong(() => may.lam(ma, 'dong-tac-ai', { tep: x.tep, vai: v || null, ...(q ? { canh: k } : {}) })), { 'aria-label': q ? `Động tác ${i + 1}, cảnh từ ${giayLe(q.tu)} là của ai` : `Động tác ${i + 1} là của ai` }); };
  if (!coVideo() || !ds && ct.dong_tac_dang === undefined) return [];
  return [el('h2', {}, 'Động tác'), ds?.length ? el('ul', { class: 'cv-ke' }, ds.map((x, i) => el('li', {}, el('span', {}, `Động tác ${i + 1}, từ ${giayLe(x.tu)} tới ${giayLe(x.den)}${x.xem_lai ? `, ${x.xem_lai}. App chưa dùng, bạn xem rồi chọn là của ai` : x.de_lan ? ', có chỗ dễ lẫn với người khác, bạn xem lại từng cảnh' : x.tin < .6 ? ', chưa chắc' : ''}`), ai.length > 0 && chon(x, i), el('a', { class: 'tron cv-cuoi', href: U(ma, `dong-tac/${encodeURIComponent(x.tep)}`), download: '', 'aria-label': `Tải động tác ${i + 1}`, title: 'Tải về' }, ic('xuat')), nut('Cất vào Kho', (e) => lamXong(() => catDongTac(x, i, ai), e.currentTarget), { 'aria-label': `Cất động tác ${i + 1} vào Kho` }), ai.length > 1 && x.cu?.length > 1 && el('details', { class: 'cv-tung-canh' }, el('summary', {}, 'Từng cảnh là của ai'), el('ul', {}, x.cu.map((q, k) => el('li', {}, el('span', {}, `Từ ${giayLe(q.tu)} tới ${giayLe(q.den)}`), chon(x, i, k)))))))) : el('p', { class: 'mo' }, ct.dong_tac_dang ? ct.cho_may ?? 'App đang theo tay chân nhân vật.' : 'Chưa bắt chuyển động nào.'), ct.loi_viec && !ct.dong_tac_dang && el('p', { class: 'loi-khoi cv-cach', role: 'alert' }, ct.loi_viec), ct.dong_tac_dang ? el('div', { class: 'go' }) : nut(ds?.length ? 'Bắt lại' : 'Bắt chuyển động', (e) => lam(async () => { await may.lam(ma, 'dong-tac'); bao('App đang bắt chuyển động, xong sẽ hiện ở đây'); await hoiMay(); }, e.currentTarget), { kieu: 'can-mang' })];
}
/** Mục làm từ công thức chỉ có số liệu, không có video hay ảnh cú. */
const coVideo = () => ct.nguon !== 'cong_thuc' && !(ct.hinh?.cu?.length && ct.hinh.cu.every((c) => c.anh?.length === 0)), coAnh = (i) => coVideo() && (ct.hinh?.cu?.[i]?.anh?.length ?? 1) > 0;
const nutGiay = (t, den) => el('button', { type: 'button', class: 'cv-giay', 'aria-label': `Tới ${giayLe(t)}`, onclick: () => den(t) }, giayLe(t));
function veCu(o, c, i) {
  const m = c.may ?? {}; o.replaceChildren(...[el('h2', {}, `Cú ${i + 1}`, el('small', {}, giay(+(c.den - c.tu).toFixed(1)))), c.ta && el('p', { class: 'mo' }, c.ta), el('dl', {}, [c.co_canh && ['Độ gần xa', chuCua(c.co_canh)], m.kieu && ['Máy quay', chuCua(m.kieu)], ['Vào cú này', i ? chuCua(c.chuyen) : 'Mở đầu'], c.so_nguoi != null && ['Trong hình', c.so_nguoi ? `${c.so_nguoi} nhân vật` : 'Không có ai']].filter(Boolean).map(([a, b]) => el('div', {}, el('dt', {}, a), el('dd', {}, b)))), c.mau?.length > 0 && el('div', { class: 'cv-mau', role: 'img', 'aria-label': 'Màu chính của cú máy' }, c.mau.slice(0, 5).map((x) => el('i', { style: { background: /^#[\da-f]{3,8}$/i.test(x) ? x : 'transparent' } })))].filter(Boolean));
}
/** Bốn hàng cùng một thước giây: cú máy, lời, nhạc, chữ. Trả về { o, kim(giây), cu(số) }. */
function dongThoiGian(vd, den) {
  const dai = ct.hinh?.dai ?? ct.dai, cu = ct.hinh?.cu ?? [], T = ct.tieng ?? {}, pt = (t) => `${Math.max(0, Math.min(100, t / dai * 100))}%`, khoi = (a, b) => ({ left: pt(a), width: `calc(${pt(b - a)} - 2px)` }), kim = el('i', { class: 'cv-kim' }), moA = el('i', { class: 'cv-ngoai' }), moB = el('i', { class: 'cv-ngoai' }), al = T.am_luong ?? [], W = 1000, H = 40;
  const dinh = Math.max(.001, ...al), b = Math.max(1, Math.ceil(al.length / 400)), diem = []; for (let i = 0; i < al.length; i += b) diem.push([i * .1 / dai * W, Math.max(...al.slice(i, i + b)) / dinh * H * .92]);
  const song = diem.length > 1 && svg('svg', { viewBox: `0 0 ${W} ${H}`, preserveAspectRatio: 'none', 'aria-hidden': 'true' }, svg('path', { d: `M0 ${H}${diem.map(([x, y]) => `L${x.toFixed(1)} ${(H - y).toFixed(1)}`).join('')}L${diem.at(-1)[0].toFixed(1)} ${H}z` }));
  const oCu = cu.map((c, i) => el('button', { type: 'button', style: khoi(c.tu, c.den), 'aria-label': [`Cú ${i + 1}`, giayLe(c.tu), chuCua(c.co_canh)].filter(Boolean).join(', '), onclick: (e) => { e.stopPropagation(); den(c.tu + .01); } }, coAnh(i) && el('img', { src: uCu(ma, i), alt: '', loading: 'lazy' }), el('b', {}, i + 1)));
  const hang = (lop, ...con) => el('div', { class: `cv-hang h-${lop}` }, con), buocV = [1, 2, 5, 10, 15, 30, 60, 120, 300].find((x) => dai / x <= 12) ?? 600, vach = Array.from({ length: Math.floor(dai / buocV) + 1 }, (_, i) => i * buocV);
  const trong = el('div', { class: 'cv-trong', style: { '--rong': `${Math.round(Math.max(dai * 26, cu.length * 58))}px` }, onclick: (e) => { const r = trong.getBoundingClientRect(); den(Math.max(0, Math.min(dai - .05, (e.clientX - r.left) / r.width * dai))); } },
    hang('thuoc', vach.map((t) => el('span', { style: { left: pt(t) } }, phutGiay(t)))), hang('hinh', oCu), hang('loi', (T.loi ?? []).map((l) => el('span', { style: khoi(l.tu, l.den), title: l.chu }, l.chu))), hang('nhac', song, (T.nhac ?? []).flatMap((n) => n.nhip ?? []).map((t) => el('u', { style: { left: pt(t) } }))), hang('chu', chuTrong().map((c) => el('span', { style: khoi(c.tu, c.den), title: c.noi_dung }, c.noi_dung))), moA, moB, kim);
  const cuon = el('div', { class: 'cv-cuon', tabindex: 0, role: 'group', 'aria-label': 'Dòng thời gian, phím trái phải để tua', onkeydown: (e) => { const d = { ArrowLeft: -1, ArrowRight: 1 }[e.key]; if (!d) return; e.preventDefault(); den(Math.max(0, Math.min(dai - .05, vd.currentTime + d))); } }, trong);
  return { o: el('div', { class: `cv-tg${coVideo() ? '' : ' chi-hinh'}` }, el('div', { class: 'cv-nhan', 'aria-hidden': 'true' }, ['', 'Hình', 'Lời', 'Tiếng', 'Chữ'].map((t) => el('span', {}, t))), cuon),
    doan: (a, b) => { moA.style.left = 0; moA.style.width = pt(a); moB.style.left = pt(b); moB.style.right = 0; },
    kim: (t) => { kim.style.left = pt(t); const x = t / dai * trong.offsetWidth, w = cuon.clientWidth; if (w && trong.offsetWidth > w && (x < cuon.scrollLeft + 20 || x > cuon.scrollLeft + w - 40)) cuon.scrollLeft = x - w * .25; },
    cu: (i) => oCu.forEach((o, k) => o.setAttribute('aria-pressed', String(k === i))) };
}
const daiGoc = () => (ct.doan ? ct.doan.den - ct.doan.tu : ct.dai);
/** Danh sách lời sửa được cả chữ, người nói và mốc giây. Tự lưu. */
let luuLoi = null;   // lời đang gõ dở phải lưu xong rồi mới làm việc khác đụng tới lời
function oLoi(goc, den, luc) {
  const ds = goc.map((l) => ({ ...l })), m = ma, c = ct, o = el('ul', { class: 'cv-loi' }), nguoi = ct.phan_tich?.nguoi ?? [], luu = tuLuu(() => may.lam(m, 'loi', { loi: ds.filter((l) => l.chu.trim()).map(({ tu, den: d, chu, nguoi: n }) => ({ tu, den: d, chu: chu.trim(), nguoi: n ?? null })) }).then(() => { for (const y of new Set([c, ct])) if (y?.ma === m && y.tieng) y.tieng.loi = ds.map((l) => ({ ...l })); }), '#cv-luu'); luuLoi = luu;
  const oMoc = (l, k, ten) => { const i = el('input', { class: 'o', type: 'text', inputmode: 'decimal', maxlength: 8, value: giayLe(l[k]), 'aria-label': ten, onchange: () => { const t = soGiay(i.value), sai = !(t >= 0) || t > ct.dai + .05 || (k === 'tu' ? t >= l.den : t <= l.tu); if (sai) { bao(k === 'tu' ? 'Lúc bắt đầu phải trước lúc hết câu. Ví dụ: 0:03,5' : 'Lúc hết câu phải sau lúc bắt đầu và nằm trong video.', { xau: true }); } else { l[k] = +t.toFixed(2); luu(); } i.value = giayLe(l[k]); } }); return i; };
  const veDs = () => o.replaceChildren(...(ds.length ? ds.map((l, i) => el('li', { class: l.tin < .6 ? 'ngo' : '' }, el('button', { type: 'button', class: 'nghe vat trong-clip', 'aria-label': `Nghe câu ${i + 1}`, onclick: () => den(l.tu, true) }, icPhat()), el('div', { class: 'cv-moc' }, oMoc(l, 'tu', `Câu ${i + 1} bắt đầu lúc`), el('span', {}, 'tới'), oMoc(l, 'den', `Câu ${i + 1} hết lúc`)), nguoi.length ? oChon([['', 'Chưa rõ ai nói'], ...nguoi.map((n) => [n.ma, n.ten])], nguoi.some((n) => n.ma === l.nguoi) ? l.nguoi : '', (v) => { l.nguoi = v || null; luu(); }, { 'aria-label': `Ai nói câu ${i + 1}` }) : el('span'), nutHinh('xoa', `Bỏ câu ${i + 1}`, () => { const x = ds.splice(i, 1)[0]; veDs(); luu(); bao('Đã bỏ một câu', { nut: 'Hoàn tác', lam: () => { ds.splice(i, 0, x); veDs(); luu(); } }); }),
    oChuCao({ value: l.chu, maxlength: 400, 'aria-label': `Lời câu ${i + 1}`, oninput: (e) => { l.chu = e.target.value; luu(); } }), l.tin < .6 && el('p', { class: 'cv-ngo' }, 'App nghe chưa rõ câu này, nghe lại rồi sửa giúp.'))) : [el('li', { class: 'mo cv-khong-loi' }, ct.cac_buoc?.find((b) => b.ma === 'loi')?.trang_thai === 'bo' ? 'App chưa nghe được lời của video này. Bạn gõ lời vào đây được.' : 'App không nghe thấy lời nói nào.')]));
  const them = () => { const tu = +Math.max(0, Math.min(ct.dai - .5, luc())).toFixed(2), l = { tu, den: +Math.min(ct.dai, tu + 2).toFixed(2), chu: '', nguoi: null }, k = ds.findIndex((x) => x.tu > tu), i = k < 0 ? ds.length : k; ds.splice(i, 0, l); veDs(); $('textarea', o.children[i]).focus(); };
  veDs(); return el('div', {}, o, nut('Thêm câu ở chỗ đang xem', them, { hinh: 'them', class: 'nut cv-cach' }));
}
/** Số người và ai là ai chỉ là máy đoán: cho đổi tên, thêm, gộp. Tách một người thì thêm người mới rồi chọn lại ở từng câu. */
let moNguoi = false;
function oNguoi() {
  const ds = ct.phan_tich?.nguoi ?? [], guiNguoi = async (d) => { if (!await luuLoi?.ngay()) return; await may.lam(ma, 'nguoi', d); }, gui = (d, n) => lamXong(() => guiNguoi(d), n);
  return el('details', { class: 'cv-tc cv-nguoi', open: moNguoi, ontoggle: (e) => { moNguoi = e.target.open; } }, el('summary', {}, `Người nói và vai (${ds.length})`), el('p', { class: 'mo nho' }, 'App chỉ đoán có mấy người. Một người bị tách làm hai thì gộp lại. Hai người bị nhập làm một thì thêm người mới, rồi chọn lại ở từng câu.'),
    el('ul', {}, ds.map((n) => el('li', {}, el('input', { class: 'o', type: 'text', maxlength: 40, value: n.ten, 'aria-label': `Tên của ${n.ten}`, onchange: (e) => { const t = e.target.value.trim(); if (!t) { e.target.value = n.ten; return bao('Tên không được để trống.', { xau: true }); } gui({ viec: 'ten', ma: n.ma, ten: t }); } }),
      ds.length > 1 && oChon([['', 'Gộp vào'], ...ds.filter((k) => k !== n).map((k) => [k.ma, k.ten])], '', (v) => v && hoi({ ten: `Gộp ${n.ten} vào ${ds.find((k) => k.ma === v).ten}?`, than: el('p', {}, `Mọi câu của hai người thành của một người.${ct.kich_ban === 'chua' ? '' : ' Kịch bản hiện có sẽ bị bỏ, phim đã vẽ vẫn còn.'}`), nut: 'Gộp', dong: 'Để nguyên', lam: async () => { await guiNguoi({ viec: 'gop', ma: n.ma, vao: v }); await hoiMay(); } }), { 'aria-label': `Gộp ${n.ten} vào người khác` })))),
    ds.length < ((ct.doan?.den ?? 0) - (ct.doan?.tu ?? 0) > (D?.gioi_han?.canh ?? 30) ? D?.gioi_han?.vai?.[1] ?? 12 : D?.gioi_han?.vai?.[0] ?? 8) && nut('Thêm người nói', (e) => gui({ viec: 'them' }, e.currentTarget), { hinh: 'them', class: 'nut' }));
}
/** Ô chữ tự cao theo chữ. */
const oChuCao = (tt) => { const o = el('textarea', { class: 'o cv-chu', rows: 1, ...tt }), cao = () => { if (!o.isConnected) return; o.style.height = '0'; o.style.height = `${o.scrollHeight + 2}px`; }; o.addEventListener('input', cao); const r = new ResizeObserver(cao); r.observe(o); return o; };
/** Gom các lần sửa liền nhau thành một lần lưu; rời màn thì lưu ngay phần còn lại. Lúc gui chạy thì ma, ct, KB có thể đã là của video khác, nên gui phải giữ bản của mình. */
function tuLuu(gui, cho) {
  let h = null, dang = Promise.resolve(true); const noi = (t) => { const o = $(cho); if (o) o.textContent = t; };
  const chay = () => { h = null; noi('Đang lưu'); return (dang = dang.then(gui).then(() => { if (!h) noi('Đã lưu'); return true; }, (e) => { noi('Chưa lưu được'); bao(e.message, { xau: true }); return false; })); };
  const f = () => { clearTimeout(h); h = setTimeout(chay, 600); }; f.ngay = () => { if (h) { clearTimeout(h); return chay(); } return dang; }; don.push(() => { if (h) { clearTimeout(h); chay(); } }); return f;
}
function ngheLai(e) {
  const n = e.currentTarget, gui = async () => { if (await luuLoi?.ngay()) await may.lam(ma, 'nghe-lai'); }; if (!ct.tieng?.loi?.length && ct.kich_ban === 'chua') return lamXong(gui, n);
  hoi({ ten: 'Nghe lại video này?', than: el('p', {}, 'Lời bạn đã gõ và kịch bản hiện có sẽ được thay bằng bản mới. Phim đã vẽ vẫn còn trong Thư viện.'), nut: 'Nghe lại', dong: 'Giữ như cũ', lam: async () => { await gui(); await hoiMay(); } });
}
function hoiCongThuc() { const o = el('input', { class: 'o', type: 'text', maxlength: 80, value: `Cách edit: ${ct.ten}`.slice(0, 80) }); hoi({ ten: 'Lưu thành công thức', than: [el('p', { class: 'mo' }, 'Giữ nhịp cắt, độ gần xa, hướng máy và kiểu chuyển cảnh để làm phim khác. Không giữ hình, lời hay nhạc của video.'), truong('Tên công thức', o)], nut: 'Lưu công thức', lam: async () => { const t = o.value.trim(); if (!t) throw new Error('Hãy đặt tên cho công thức.'); await may.congThuc('luu', { ma, ten: t }); bao('Đã lưu công thức, xem ở trang Cover video'); } }); o.select(); }

/* ══ Chọn cover gì ══ */
/** Lựa chọn đang dở nhớ trên trình duyệt theo mã video, 12 video gần nhất. */
/** Video nói thứ tiếng mà máy chưa có giọng đọc. */
const khongDoc = () => { const t = ct.tieng_phim ?? ct.tieng?.ngon_ngu; return !!t && !!D?.doc_duoc && !D.doc_duoc.includes(t); };
const layNhap = () => { const n = nho.doc('cover')?.[ma], s = ct.lua_chon ?? {}, pt = ct.phan_tich ?? {}, co = new Set(dsNhanVat().map((x) => x.ma)), cb = new Set(dsBoiCanh().map((x) => x.ma)), gan = (ds, a, b, c) => Object.fromEntries((ds ?? []).map((x) => [x.ma, [a?.[x.ma], b?.[x.ma], x.goi_y].find((m) => c.has(m)) ?? ''])); const tc = { tieng: ct.tieng_phim ?? ct.tieng?.ngon_ngu ?? 'vi', them: 5, tieng_goc: ct.cua_toi === true && !!ct.co_giong && khongDoc(), nhac_goc: false, phu_de: MAC_DINH.phu_de, ti_le: ct.hinh?.cao > ct.hinh?.rong ? 'doc' : ct.hinh?.cao && ct.hinh.cao === ct.hinh.rong ? 'vuong' : 'ngang', chat_luong: MAC_DINH.chat_luong, hieu_ung: MAC_DINH.hieu_ung, model: MAC_DINH.model }; for (const k of Object.keys(tc)) tc[k] = n?.tc?.[k] ?? s[k] ?? tc[k]; return { tc, chon: n?.chon ?? s.chon ?? ['toan_bo', ...BA], yeu_cau: n?.yeu_cau ?? s.yeu_cau ?? '', vai: gan(pt.nguoi, n?.vai, s.vai, co), noi: gan(pt.noi, n?.noi, s.noi, cb) }; };
const ghiNhap = (x) => nho.ghi('cover', Object.fromEntries([...Object.entries(nho.doc('cover') ?? {}).filter(([k]) => k !== ma), [ma, x]].slice(-12))), boNhap = (m) => nho.ghi('cover', Object.fromEntries(Object.entries(nho.doc('cover') ?? {}).filter(([k]) => k !== m)));
function manChon() {
  const x = layNhap(), S = new Set(x.chon), oYc = el('div', { class: 'cv-yc' }), chan = el('p', { class: 'mo nho', role: 'status' }), nTiep = nut('Gán vai', () => { if (S.has('viet_them') && !x.yeu_cau.trim()) { $('#cv-yeu-cau').focus(); return bao('Viết điều bạn muốn thêm vào kịch bản trước đã.', { xau: true }); } toi(ma, 'vai'); }, { kieu: 'chinh' });
  const oThem = () => { const s = el('output', {}, `${x.tc.them} giây`), i = keo(el('input', { type: 'range', min: 0, max: 20, step: 1, value: x.tc.them, 'aria-label': 'Phim dài thêm bao nhiêu giây', oninput: () => { x.tc.them = +i.value; s.textContent = `${i.value} giây`; keo(i); ghiNhap(x); } })); return el('label', { class: 'truong cv-them' }, el('span', {}, 'Phim dài thêm ', s), i); };
  const chuYc = () => (S.has('viet_them') ? ['Bạn muốn thêm gì?', 'Ví dụ: thêm một đoạn Sói quay lại xin lỗi, kết vui hơn'] : S.has('cach_edit') && !S.has('noi_dung') && !S.has('kich_ban') ? ['Chuyện mới kể gì?', 'Để trống thì Claude tự nghĩ chuyện'] : ['Dặn riêng Claude điều gì không?', 'Ví dụ: không in chữ lớn trên hình, nói thật ít. Để trống cũng được']);
  const o = MUC.map(([m, t, ta, h]) => { const i = el('input', { type: 'checkbox', checked: S.has(m), onchange: () => { if (m === 'toan_bo') for (const k of [m, ...BA]) if (i.checked) S.add(k); else S.delete(k); else { if (i.checked) S.add(m); else S.delete(m); if (BA.every((k) => S.has(k))) S.add('toan_bo'); else S.delete('toan_bo'); } cap(); } }); return [m, i, el('label', { class: `cv-muc vat${m === 'viet_them' ? ' rieng' : ''}` }, i, ic(h), el('span', {}, el('b', {}, t), el('span', {}, m === 'kich_ban' && ct.cua_toi === false ? 'Giữ khung tình tiết từng cảnh. Lời thoại thì Claude viết mới.' : ta)))]; });
  let cu = null; const cap = () => { for (const [m, i] of o) i.checked = S.has(m); x.chon = MUC.map(([m]) => m).filter((m) => S.has(m)); ghiNhap(x); nTiep.disabled = !S.size; chan.textContent = S.size ? '' : 'Chọn ít nhất một mục.'; const c = chuYc(); if (c?.[0] === cu) return; cu = c?.[0]; oYc.replaceChildren(...(c ? [truong(c[0], el('textarea', { class: 'o', id: 'cv-yeu-cau', maxlength: 3000, placeholder: c[1], value: x.yeu_cau, oninput: (e) => { x.yeu_cau = e.target.value; ghiNhap(x); } })), S.has('viet_them') && oThem()].filter(Boolean) : [])); }; cap();
  return [el('h2', { class: 'cv-h2' }, 'Bạn muốn lấy gì từ video này?'), el('p', { class: 'mo cv-ta' }, 'Chọn một hay nhiều mục.'), ct.cua_toi === false && el('p', { class: 'cv-nhac' }, 'Video của người khác nên Claude viết lời và tình tiết mới, không chép nhân vật, nhạc hay logo.'), el('div', { class: 'cv-muc-ds' }, o.map(([, , l]) => l)), oYc, el('div', { class: 'cv-thanh' }, chan, nTiep)];
}

/* ══ Gán vai ══ */
function manVai() {
  const x = layNhap(), pt = ct.phan_tich ?? {}, nguoi = pt.nguoi ?? [], noi = pt.noi ?? [], nhac = el('p', { class: 'mo nho', role: 'status' }), nViet = nut(ct.kich_ban === 'xong' ? 'Viết lại kịch bản' : 'Nhờ Claude viết kịch bản', () => gui(), { kieu: 'chinh can-mang' });
  const cap = () => { ghiNhap(x); const thieu = nguoi.filter((n) => !x.vai[n.ma]).length + noi.filter((n) => !x.noi[n.ma]).length, m = Object.values(x.vai).filter(Boolean), trung = m.find((v, i) => m.indexOf(v) !== i); nViet.disabled = thieu > 0; nhac.textContent = thieu ? `Còn ${thieu} chỗ chưa chọn.` : trung ? `${layNV(trung).ten} đang đóng hơn một vai.` : ''; };
  const guiThat = () => guiViet(x);
  const gui = () => { if (!x.chon.length) return toi(ma, 'chon'); if (ct.kich_ban === 'xong') return hoi({ ten: 'Viết lại kịch bản?', than: el('p', {}, 'Claude viết kịch bản mới, thay bản đang có cùng các chỗ bạn đã sửa. Tốn thêm lượt Claude.'), nut: 'Viết lại', dong: 'Giữ bản cũ', lam: guiThat }); lam(guiThat, nViet); };
  /** Thẻ một vai: ảnh trong video, mũi tên, nhân vật hay bối cảnh thay vào. */
  const the = (n, bc) => { const kho = bc ? x.noi : x.vai, o = el('li', { class: 'cv-vai vat' }), veThe = () => { const m = kho[n.ma], c = m && (bc ? layBC(m) : layNV(m)), ten = bc ? 'bối cảnh' : 'nhân vật';
    o.replaceChildren(el('div', { class: 'cv-doi' }, coVideo() && n.so_cu !== 0 ? el('img', { class: 'goc', src: U(ma, `${bc ? 'noi' : 'nguoi'}/${n.ma}`), alt: `${n.ten} trong video`, loading: 'lazy' }) : el('span', { class: 'cv-khong' }, ic(bc ? 'nui' : 'nguoi')), ic('phai'), el('button', { type: 'button', class: `cv-thay${bc ? ' bc' : ''}`, 'aria-label': c ? `Đổi ${ten} cho ${n.ten}, đang là ${c.ten}` : `Chọn ${ten} cho ${n.ten}`, onclick: () => chonKho(n, bc, m, (v) => { kho[n.ma] = v; veThe(); cap(); $('button', o).focus(); }) }, c ? el('img', { src: c.hinh ?? HINH_DU, alt: '' }) : ic('them'))),
      el('div', { class: 'cv-vai-chu' }, el('div', {}, el('b', {}, n.ten), el('small', {}, [n.ta, n.so_cu && `có trong ${n.so_cu} cú`].filter(Boolean).join(', '))), el('div', {}, el('b', {}, c?.ten ?? 'Chưa chọn'), el('small', {}, m && m === n.goi_y ? `Claude gợi ý: ${n.ly_do}` : m ? 'Bạn chọn' : 'Bấm ô bên trên để chọn')))); }; veThe(); return o; };
  cap(); return [el('h2', { class: 'cv-h2' }, 'Ai đóng vai ai?'), el('p', { class: 'mo cv-ta' }, 'Claude đã xếp sẵn. Bấm vào nhân vật hay bối cảnh để đổi.'), nguoi.length ? el('ul', { class: 'cv-vai-ds' }, nguoi.map((n) => the(n, false))) : el('p', { class: 'mo' }, 'App không thấy nhân vật nào trong video. Claude sẽ tự chọn nhân vật hợp chuyện.'), noi.length > 0 && [el('h2', { class: 'cv-h2' }, 'Diễn ra ở đâu?'), el('ul', { class: 'cv-vai-ds' }, noi.map((n) => the(n, true)))], khongDoc() && el('p', { class: 'cv-nhac' }, `Video nói ${(D.tieng[ct.tieng_phim ?? ct.tieng.ngon_ngu] ?? 'một thứ tiếng lạ').replace(/^T/, 't')}, máy chưa có giọng đọc tiếng này. ${ct.cua_toi === true && ct.co_giong ? 'App sẽ dùng giọng nói trong video gốc, lời và phụ đề giữ đúng tiếng đó. Muốn đổi thì mở Tùy chọn thêm.' : 'Phim có lời và phụ đề đúng tiếng đó nhưng nhân vật chỉ mấp máy miệng. Muốn nghe tiếng thì mở Tùy chọn thêm, chọn tiếng khác.'}`), oTuyChon(x), el('div', { class: 'cv-thanh' }, nhac, nViet)];
}
/** Chỉ gửi những gì dùng được cho video này. */
const guiTc = ({ tc, chon }) => { const { them, tieng_goc, nhac_goc, tieng, ...k } = tc, cua = ct.cua_toi === true, g = cua && ct.co_giong && tieng_goc; return { ...k, ...(g ? {} : { tieng }), ...(chon.includes('viet_them') ? { them } : {}), ...(cua && ct.co_giong ? { tieng_goc: g } : {}), ...(cua && ct.co_nhac ? { nhac_goc } : {}) }; };
function oTuyChon(x) {
  const t = x.tc, cua = ct.cua_toi === true, muc = (o) => Object.entries(o).map(([m, c]) => [m, c.ten]), dat = (k) => (v) => { t[k] = v; ghiNhap(x); cap(); }, tieng = { ...(D?.tieng ?? { vi: 'Tiếng Việt' }) }; tieng[t.tieng] ??= t.tieng;
  const taT = el('p', { class: 'mo nho' }), oT = el('div', {}, truong('Nhân vật nói tiếng', oChon(Object.entries(tieng), t.tieng, dat('tieng'))), taT), cap = () => { oT.hidden = cua && ct.co_giong && t.tieng_goc; taT.textContent = D?.doc_duoc && !D.doc_duoc.includes(t.tieng) ? 'Máy chưa có giọng đọc tiếng này, phim chỉ có phụ đề.' : 'Giọng do máy tạo. Khi đăng phim phải ghi rõ điều này.'; }; cap();
  return el('details', { class: 'cv-tc' }, el('summary', {}, 'Tùy chọn thêm'), cua && ct.co_giong && congTac('Dùng giọng nói trong video gốc', 'Nhân vật khớp miệng theo giọng gốc. Tên người nói trong video vẫn giữ nguyên', t.tieng_goc, dat('tieng_goc')), cua && ct.co_nhac && congTac('Dùng nhạc trong video gốc', '', t.nhac_goc, dat('nhac_goc')), congTac('Phụ đề', 'In lời thoại lên phim', t.phu_de, dat('phu_de')), coVideo() && congTac('Diễn theo động tác của mẫu', D?.cong_cu?.phan?.some((p) => p.ma === 'dong_tac' && p.xong) === false ? 'Cần tải phần Bắt chuyển động người trong Cài đặt' : 'Vai do diễn viên có tay chân đóng thì làm đúng động tác của người trong video', t.dong_tac !== false, dat('dong_tac')),
    el('div', { class: 'cv-tc-o' }, oT, truong('Khung hình', oChon(muc(KHO.ti_le), t.ti_le, dat('ti_le'))), truong('Độ nét', oChon(muc(KHO.chat_luong), t.chat_luong, dat('chat_luong'))), truong('Hiệu ứng', oChon(muc(KHO.hieu_ung), t.hieu_ung, dat('hieu_ung'))), oModel(t.model, dat('model'))));
}
function chonKho(n, bc, nay, xong) {
  const ds = bc ? dsBoiCanh() : dsNhanVat(), o = el('div', { class: `luoi${bc ? '' : ' nv'}` }); ds.sort((a, b) => (b.ma === n.goi_y) - (a.ma === n.goi_y));
  const veO = (q = '') => { const c = timMon(ds, q); o.replaceChildren(...(c.length ? c.map((x) => { const t = oThe({ ten: 'cv-kho', ma: x.ma, chon: x.ma === nay, hinh: x.hinh ?? HINH_DU, chu: x.ten, ta: x.ma === n.goi_y ? 'Claude gợi ý' : '', dau: '✓', doi: () => {} }); t.addEventListener('click', (e) => { if (e.target.tagName === 'INPUT' && e.detail) { dongTo(); xong(x.ma); } }); t.addEventListener('keydown', (e) => { if (e.key === 'Enter') { e.preventDefault(); dongTo(); xong(x.ma); } }); return t; }) : [el('p', { class: 'mo' }, 'Không tìm thấy. Thử một từ ngắn hơn.')])); }; veO();
  moTo({ ten: bc ? `Bối cảnh cho ${n.ten}` : `Ai đóng vai ${n.ten}?`, than: [el('label', { class: 'tim cv-tim' }, el('span', { class: 'an' }, 'Tìm trong kho'), ic('tim'), el('input', { class: 'o', type: 'search', placeholder: 'Tìm trong kho', oninput: (e) => veO(e.target.value) })), o], chan: [el('a', { href: `#kho/${bc ? 'boi_canh' : 'nhan_vat'}` }, bc ? 'Tạo bối cảnh mới trong Kho' : 'Tạo nhân vật mới trong Kho')] });
}

/* ══ Kịch bản và bảng phân cảnh ══ */
let KB = null;   // { ma, tieu_de, cu }: bản đang sửa của video đang mở
function manKichBan() {
  const k = ct.kich_ban_ct ?? {};
  if (ct.kich_ban === 'dang') return khoiTrong('hinh/nv-ben_ut.webp', k.cho ? 'Đang chờ tới lượt' : 'Claude đang viết kịch bản', k.cho ? 'Claude đang viết cho một video khác, xong thì tới kịch bản này. Bạn cứ sang trang khác.' : `Thường mất vài phút, video dài thì lâu hơn. Bạn cứ sang trang khác, ${ct.ve_luon ? 'viết xong app sẽ vẽ phim luôn.' : 'xong thì kịch bản nằm ở đây.'}`, el('p', { id: 'cv-kb-buoc', role: 'status' }), el('div', { class: 'go cv-go' }), el('div', { class: 'cv-giua' }, nut('Dừng', (e) => lam(async () => { const m = ma; await may.lam(m, 'huy', { viec: 'viet' }); await hoiMay(); if (ma === m) toi(m, ct.kich_ban === 'chua' ? 'vai' : 'kich-ban'); }, e.currentTarget), { kieu: 'can-mang' })));
  if (ct.kich_ban === 'loi') return khoiTrong('hinh/nv-gio.webp', 'Chưa viết được kịch bản', [k.loi, k.tiep?.xong > 0 && `Đã viết xong ${k.tiep.xong}${k.tiep.tong ? ` trên ${k.tiep.tong}` : ''} phần, các phần đó vẫn còn.`].filter(Boolean).join(' '), el('div', { class: 'cv-giua' }, k.tiep && nut(k.tiep.xong > 0 ? 'Viết tiếp' : 'Viết lại', (e) => lam(async () => { const m = ma; await may.lam(m, 'viet-tiep'); await hoiMay(); if (ma === m) toi(m, 'kich-ban'); }, e.currentTarget), { kieu: 'chinh can-mang', id: 'cv-viet-tiep' }), el('a', { class: k.tiep ? 'nut' : 'nut chinh', href: `#cover/${ma}@vai` }, 'Quay lại gán vai')));
  const nhac = [k.nhac].flat().filter(Boolean); if (KB?.ma !== ma) KB = { ma, tieu_de: k.tieu_de ?? '', cu: structuredClone(k.cu ?? []) };
  const m = ma, kb = KB, guiKb = () => may.lam(m, 'kich-ban', { tieu_de: kb.tieu_de.trim(), cu: kb.cu.map((c, i) => ({ ...c, so: i + 1, loi: c.loi.filter((l) => l.chu.trim()) })) }), luu = tuLuu(guiKb, '#cv-luu'), ds = el('ol', { class: 'cv-kb' }), tong = el('p', { class: 'cv-tong' }), nhap = layNhap(), ai = [...new Set([...Object.values(nhap.vai), ...KB.cu.flatMap((c) => c.loi.map((l) => l.ai))])].filter(Boolean).map((m) => [m, layNV(m).ten]), noi = [...new Set([...Object.values(nhap.noi), ...KB.cu.map((c) => c.noi)])].filter(Boolean).map((m) => [m, layBC(m)?.ten ?? m]);
  const cap = () => { const t = KB.cu.reduce((a, c) => a + c.dai, 0); tong.replaceChildren(el('b', {}, `${KB.cu.length} cú máy, ${dai1(t)}`), Math.abs(t - daiGoc()) > .5 ? ` Đoạn gốc dài ${dai1(daiGoc())}.` : ''); }, doi = () => { cap(); luu(); };
  /** Cú cuối của dãy cú liền nhau cùng một dòng chữ, tính từ cú i; cú không đứng đầu dãy thì null. */
  const dayChu = (i) => { const g = (k) => KB.cu[k]?.chu, giong = (a, b) => !!g(a) && !!g(b) && cungChu(g(a), g(b)); if (giong(i - 1, i)) return null; let k = i; while (giong(k, k + 1)) k++; return k; };
  const co = (a, v) => [...new Set([v, ...a])].filter(Boolean).map((t) => [t, t]);
  const chuyen = (i, d) => { const a = KB.cu; [a[i], a[i + d]] = [a[i + d], a[i]]; veDs(); doi(); const b = $$('.cv-kb-nut .tron', ds.children[i + d]); (b[d < 0 ? 0 : 1].disabled ? b[d < 0 ? 1 : 0] : b[d < 0 ? 0 : 1]).focus(); docTo(`Đã đưa tới vị trí ${i + d + 1}`); };
  const oChuCu = (i) => { const c = KB.cu[i], k = c.chu ? dayChu(i) : null; return k !== null && el('label', { class: 'cv-kb-chu' }, el('span', {}, k > i ? `Chữ trên hình, từ cú ${i + 1} tới cú ${k + 1}` : 'Chữ trên hình'), el('input', { class: 'o', type: 'text', maxlength: 120, value: c.chu, oninput: (e) => { for (let j = i; j <= k; j++) KB.cu[j].chu = e.target.value; doi(); } })); };
  const hang = (c, i) => { const oL = el('div', { class: 'cv-kb-loi' }), dai = el('output', {}, giay(c.dai)), b = (d) => () => { c.dai = Math.max(.5, Math.min(20, +(c.dai + d).toFixed(1))); dai.textContent = giay(c.dai); doi(); };
    const veL = () => oL.replaceChildren(...c.loi.map((l, j) => el('div', { class: 'cv-cau' }, l.ai && layNV(l.ai).hinh && el('img', { src: layNV(l.ai).hinh, alt: '' }), oChon([...(l.ai ? [] : [['', 'Chọn người nói']]), ...ai], l.ai ?? '', (v) => { l.ai = v; veL(); doi(); }, { 'aria-label': `Ai nói câu ${j + 1} của cú ${i + 1}` }), oChuCao({ value: l.chu, maxlength: 300, placeholder: 'Nói gì?', 'aria-label': `Lời câu ${j + 1} của cú ${i + 1}`, oninput: (e) => { l.chu = e.target.value; doi(); } }), nutHinh('dong', `Bỏ câu ${j + 1} của cú ${i + 1}`, () => { c.loi.splice(j, 1); veL(); doi(); }))), ...(c.loi.length < 4 ? [el('button', { type: 'button', class: 'pc-them', onclick: () => { c.loi.push({ ai: ai[0]?.[0] ?? '', chu: '' }); veL(); $$('textarea', oL).at(-1).focus(); } }, 'Thêm lời thoại')] : [])); veL();
    const theo = c.goc != null && c.goc >= 1 && c.goc <= (ct.hinh?.cu?.length ?? 0), anh = theo && coAnh(c.goc - 1);
    return el('li', {}, el('div', { class: 'cv-kb-anh' }, anh ? el('img', { src: uCu(ma, c.goc - 1), alt: `Cú ${c.goc} của video gốc`, loading: 'lazy' }) : el('span', { class: 'cv-khong' }, ic('canh')), el('b', {}, i + 1), el('small', {}, theo ? `Theo cú ${c.goc} của gốc` : 'Cú mới')),
      el('div', { class: 'cv-kb-than' }, oChuCao({ value: c.ta, maxlength: 600, placeholder: 'Chuyện gì xảy ra trong cú này?', 'aria-label': `Chuyện trong cú ${i + 1}`, oninput: (e) => { c.ta = e.target.value; doi(); } }), oL,
        el('div', { class: 'cv-kb-may' }, oChon(co(CO, c.co), c.co, (v) => { c.co = v; doi(); }, { 'aria-label': `Độ gần xa cú ${i + 1}` }), oChon(co(QUAY, c.may), c.may, (v) => { c.may = v; doi(); }, { 'aria-label': `Máy quay cú ${i + 1}` }), oChon(co(VAO, c.vao), c.vao, (v) => { c.vao = v; doi(); }, { 'aria-label': `Cách vào cú ${i + 1}`, disabled: !i }), noi.length > 1 && oChon(noi, c.noi, (v) => { c.noi = v; doi(); }, { 'aria-label': `Nơi diễn ra cú ${i + 1}` }), el('div', { class: 'buoc', role: 'group', 'aria-label': `Độ dài cú ${i + 1}` }, el('button', { type: 'button', 'aria-label': 'Ngắn hơn', onclick: b(-.2) }, '−'), dai, el('button', { type: 'button', 'aria-label': 'Dài hơn', onclick: b(.2) }, '+'))), oChuCu(i)),
      el('div', { class: 'cv-kb-nut' }, nutHinh('len', `Đưa cú ${i + 1} lên trước`, () => chuyen(i, -1), { disabled: !i }), nutHinh('xuong', `Đưa cú ${i + 1} ra sau`, () => chuyen(i, 1), { disabled: i === KB.cu.length - 1 }), nutHinh('them', `Thêm một cú sau cú ${i + 1}`, () => { KB.cu.splice(i + 1, 0, { goc: null, dai: 2, ta: '', co: 'Trung cảnh', may: 'Ngang tầm mắt', vao: 'Cắt thẳng', noi: c.noi, loi: [], chu: '' }); veDs(); doi(); $('textarea', ds.children[i + 1]).focus(); }),
        nutHinh('xoa', `Xóa cú ${i + 1}`, () => { if (KB.cu.length < 2) return bao('Phim cần ít nhất một cú máy.', { xau: true }); const x = KB.cu.splice(i, 1)[0], kb = KB; veDs(); doi(); ($$('.cv-kb-nut', ds)[Math.min(i, KB.cu.length - 1)].lastChild).focus(); bao(`Đã xóa cú ${i + 1}`, { nut: 'Hoàn tác', lam: () => { if (KB !== kb) return bao('Kịch bản đã đổi, không đưa cú này về được nữa.', { xau: true }); kb.cu.splice(i, 0, x); if (ds.isConnected) { veDs(); doi(); } else lam(async () => { await guiKb(); if (ma === m && nayBuoc() === 'kich-ban') ve(); bao(`Đã đưa cú ${i + 1} trở lại`); }); } }); }))); };
  const veDs = () => { ds.replaceChildren(...KB.cu.map(hang)); }; veDs(); cap();
  const nVe = nut(ct.phim ? 'Vẽ bản mới' : 'Vẽ phim', () => { const i = KB.cu.findIndex((c) => !c.ta.trim()), n = KB.cu.findIndex((c) => c.loi.some((l) => l.chu.trim() && !l.ai)); if (i >= 0 || n >= 0) { const j = i >= 0 ? i : n; ds.children[j].scrollIntoView({ block: 'center', behavior: itDong() ? 'auto' : 'smooth' }); $(i >= 0 ? 'textarea' : '.cv-cau select', ds.children[j]).focus({ preventScroll: true }); return bao(i >= 0 ? `Cú ${j + 1} chưa kể chuyện gì xảy ra.` : `Cú ${j + 1} có câu chưa chọn người nói.`, { xau: true }); } lam(async () => { if (!await luu.ngay()) return; const cu = nVe.textContent; nVe.textContent = 'Đang đọc lời thoại'; let r; try { r = await lenh(() => may.lam(ma, 've')); while (r?.cho) { await new Promise((q) => setTimeout(q, 2000)); const c = await may.mot(ma); if (c.dang_ve) { nVe.textContent = c.cho_may ? 'Đang chờ máy rảnh' : c.dong_tac_dang ? 'Đang bắt động tác' : 'Đang đọc lời thoại'; nVe.title = c.cho_may ?? ''; continue; } if (c.loi_viec) throw new Error(c.loi_viec); r = { id: c.phim }; } } finally { nVe.textContent = cu; } location.hash = `#dang-ve/${r.id}`; bao('Đang vẽ. Xong thì vào Cover video để so hai phim.'); }, nVe); }, { kieu: 'chinh can-mang' });
  return [el('div', { class: 'cv-dau' }, truong('Tên phim', el('input', { class: 'o', type: 'text', maxlength: 120, value: KB.tieu_de, oninput: (e) => { KB.tieu_de = e.target.value; luu(); } })), el('span', { class: 'mo nho', id: 'cv-luu', role: 'status' })), ct.loi_viec && !ct.dang_ve && el('p', { class: 'loi-khoi cv-cach', role: 'alert' }, `Chưa vẽ được: ${ct.loi_viec}`), nhac.length > 0 && el('div', { class: 'cv-nhac cv-cach' }, nhac.map((t) => el('p', {}, t))), ds, el('p', { class: 'mo nho' }, `Đọc lại lời của từng nhân vật rồi hãy vẽ. Máy nghe và viết có lúc sai.${chuongUoc(KB.cu.reduce((a, c) => a + c.dai, 0))}`), el('div', { class: 'cv-thanh' }, tong, nVe)];
}

/* ══ So hai phim ══ */
const NHAN_DIEM = (d, muc = []) => (d >= 85 && !muc.some((m) => m.diem < 50) ? 'Rất giống video gốc' : d >= 70 ? 'Khá giống video gốc' : d >= 50 ? 'Giống một phần' : 'Còn khác nhiều');
function manSo() {
  const v = layViec(ct.phim), ve_ = v && DANG.has(v.trang_thai), giua = (hinh, ten, ta, ...n) => khoiTrong(hinh, ten, ta, el('div', { class: 'cv-giua' }, n));
  if (!v) return giua('hinh/nv-soi.webp', 'Không thấy phim đã vẽ', 'Phim có thể đang nằm trong Thùng rác của Thư viện. Lấy lại, hoặc vẽ lại từ kịch bản.', el('a', { class: 'nut chinh', href: `#cover/${ma}@kich-ban` }, 'Mở kịch bản'), el('a', { class: 'nut', href: '#thu-vien' }, 'Mở Thư viện'));
  if (ve_) return khoiTrong('hinh/nv-ben_ut.webp', 'Đang vẽ phim', '', el('p', { class: 'mo', id: 'cv-ve-so' }), el('div', { class: 'thanh cv-go', id: 'cv-ve-thanh' }, el('i')), el('a', { class: 'nut', href: `#dang-ve/${v.id}` }, 'Xem đang vẽ'));
  if (v.trang_thai === 'duyet') return [ct.ve_luon ? giua('hinh/nv-ben_ut.webp', 'App đang so phân cảnh với video gốc', 'Chỗ nào lệch thì app nhờ Claude sửa, xong là vẽ phim luôn. Bạn không phải bấm gì.') : giua('hinh/nv-ho.webp', 'Bảng phân cảnh chờ bạn duyệt', 'Xem hình từng cú máy. Ưng rồi thì bấm Vẽ cả phim ở trang đó.', el('a', { class: 'nut chinh', href: `#phan-canh/${v.id}` }, 'Xem phân cảnh')), ct.cham?.trang_thai && ct.cham.trang_thai !== 'chua' && khoiCham()];
  if (v.trang_thai !== 'xong' || matTep(v)) return giua('hinh/nv-gio.webp', v.trang_thai === 'xong' ? 'Tệp phim không còn trên máy' : 'Phim chưa vẽ xong', 'Mở phim để xem lý do và làm tiếp.', el('a', { class: 'nut chinh', href: v.trang_thai === 'xong' ? '#thu-vien' : `#dang-ve/${v.id}` }, v.trang_thai === 'xong' ? 'Mở Thư viện' : 'Mở phim'));
  const coA = coVideo(), A = coA ? videoGoc({ controls: false, preload: 'auto', muted: true }) : el('video'), B = el('video', { src: api.uPhim(v), playsInline: true, preload: 'auto', 'aria-label': 'Phim của bạn' }); don.push(() => { B.pause(); B.removeAttribute('src'); B.load(); });
  // Mọi giây ở đây tính theo phim, từ 0. Video gốc cộng thêm đầu đoạn cover, phim cộng thêm phần logo mở đầu.
  const lA = ct.doan?.tu ?? 0, lB = v.mo_dau_s ?? 0, dB = v.dai, dA = coA ? daiGoc() : dB, dai = Math.max(dA, dB), [M, P] = dB >= dA ? [B, A] : [A, B], lM = M === A ? lA : lB, lP = P === A ? lA : lB, dP = Math.min(dA, dB), lech = ct.cham?.lech ?? [];
  const nay = () => Math.max(0, M.currentTime - lM), nP = el('button', { type: 'button', class: 'nghe vat trong-clip', 'aria-label': 'Phát', onclick: () => batTat() }), gio = el('time'), t = el('input', { type: 'range', min: 0, max: dai, step: .01, value: 0, 'aria-label': 'Vị trí trong hai phim', oninput: () => nhay(+t.value) });
  let daNhay = false; const nhay = (x) => { daNhay = true; M.currentTime = lM + Math.min(x, dai - .02); P.currentTime = lP + Math.min(x, dP - .02); cap(); };
  const dung_ = () => { M.pause(); P.pause(); };
  const batTat = () => { if (!M.paused) return dung_(); if (M.ended || nay() >= dai - .05) nhay(0); else P.currentTime = lP + Math.min(nay(), dP - .02); M.play().catch(() => bao('Không phát được phim này.', { xau: true })); if (coA && nay() < dP - .05) P.play().catch(() => {}); };
  const kc = khoiCham((l) => { dung_(); nhay(l.tu); }), oLech = $$('.cv-lech li', kc);
  const cap = () => { const x = nay(); if (!M.paused && x >= dai - .02) dung_(); if (document.activeElement !== t || !M.paused) t.value = x; keo(t); gio.textContent = `${phutGiay(x)} / ${phutGiay(dai)}`; t.setAttribute('aria-valuetext', `${Math.floor(x)} trên ${Math.floor(dai)} giây`); if (M.paused || x >= dP - .02) { if (!P.paused) P.pause(); } else if (coA && !P.seeking && Math.abs(P.currentTime - lP - x) > .12) P.currentTime = lP + x;
    const k = String(M.paused); if (nP.dataset.k !== k) { nP.dataset.k = k; nP.replaceChildren(M.paused ? icPhat() : icDung()); nP.setAttribute('aria-label', M.paused ? 'Phát' : 'Dừng'); } oLech.forEach((o, i) => o.classList.toggle('nay', x >= lech[i].tu - .03 && x < Math.max(lech[i].den, lech[i].tu + .5))); };
  for (const s of ['play', 'pause', 'timeupdate', 'seeked', 'loadedmetadata', 'ended']) M.addEventListener(s, cap); for (const o of [A, B]) { const l = o === A ? lA : lB; if (l) o.addEventListener('loadedmetadata', () => { if (!daNhay) o.currentTime = l; }, { once: true }); o.addEventListener('click', batTat); } cap();
  const doc = v.ti_le === 'doc' || ct.hinh?.cao > ct.hinh?.rong;
  return [moiCa(), el('div', { class: 'cv-dinh' }, el('div', { class: `cv-hai${doc ? ' doc' : ''}${coA ? '' : ' mot'}` }, coA && el('figure', {}, el('figcaption', {}, 'Video gốc'), A), el('figure', {}, el('figcaption', {}, 'Phim của bạn'), B)),
    el('div', { class: 'cv-dk' }, nP, el('div', { class: 'cv-truot' }, t, el('div', { class: 'cv-dau-lech', 'aria-hidden': 'true' }, lech.map((l) => el('i', { class: l.nang >= 3 ? 'nang' : '', style: { '--x': l.tu / dai } })))), gio, coA && oDoan('cv-tieng', [['goc', 'Tiếng gốc'], ['moi', 'Tiếng phim mới']], 'moi', (m) => { A.muted = m !== 'goc'; B.muted = m === 'goc'; }), oChon([['0.25', 'Chậm 4 lần'], ['0.5', 'Chậm 2 lần'], ['1', 'Bình thường']], '1', (m) => { for (const o of [A, B]) o.playbackRate = o.defaultPlaybackRate = +m; }, { 'aria-label': 'Tốc độ chiếu' }))),
    kc, ct.cham?.may_doc && el('p', { class: 'cv-nhac cv-cach' }, 'Tiếng nói trong phim do máy tạo. Khi đăng phim, hãy ghi rõ điều này.'), el('div', { class: 'cv-thanh' }, nut('Lưu cách edit thành công thức', hoiCongThuc, { kieu: 'can-mang' }), el('a', { class: 'nut', href: `#cover/${ma}@kich-ban` }, 'Sửa kịch bản'), nut('Xem và tải phim', () => { dung_(); moChieu(v.id, false); }, { kieu: 'chinh' }))];
}
/** Bảng điểm và chỗ lệch. khiBam: có hai phim để nhảy tới; không có thì danh sách chỉ để đọc. */
function khoiCham(khiBam) {
  const c = ct.cham ?? {}, lech = c.lech ?? [], cham = (chu, kieu) => nut(chu, (e) => lamXong(() => may.lam(ma, 'cham'), e.currentTarget), { kieu: `${kieu} can-mang`, hinh: 'lai' });
  if (c.trang_thai !== 'xong') return el('div', { class: 'cv-cot cv-cham' }, el('section', {}, el('h2', {}, 'Bảng điểm'), c.nhac && el('p', { class: 'cv-nhac' }, c.nhac), c.trang_thai === 'dang' ? [el('p', { class: 'mo', role: 'status' }, 'App đang so từng cú máy của hai phim.'), el('div', { class: 'go cv-go' })] : [el('p', { class: 'mo cv-ta' }, c.loi ?? 'App so nhịp cắt, góc máy, động tác và lời của hai phim rồi chỉ ra chỗ lệch.'), cham(c.trang_thai === 'loi' ? 'Chấm lại' : 'Chấm điểm', 'chinh')]));
  const trong = (l) => [el('span', { class: 'cv-giay' }, giayLe(l.tu)), el('span', {}, el('b', {}, l.ten), el('small', {}, l.ta)), l.nang >= 3 && el('i', {}, 'Lệch nhiều')];
  const nSua = lech.length > 0 && nut('Nhờ Claude sửa chỗ lệch', () => hoi({ ten: `Nhờ Claude sửa ${lech.length} chỗ lệch?`, than: el('p', {}, 'Claude chỉnh cảnh cho sát video gốc hơn rồi app vẽ lại. Tốn thêm lượt Claude.'), nut: 'Nhờ sửa', lam: async () => { const r = await lenh(() => may.lam(ma, 'sua-lech')); location.hash = `#dang-ve/${r.id}`; } }), { kieu: 'can-mang', hinh: 'but' });
  return el('div', { class: 'cv-cot cv-cham' }, el('section', {}, el('h2', {}, 'Bảng điểm'), el('p', { class: 'mo nho' }, 'Điểm chưa tính cử chỉ của nhân vật, bạn xem hai phim cạnh nhau để so.'), c.chua_do && el('p', { class: 'cv-nhac' }, 'Mới chấm trên bảng phân cảnh. Vẽ xong phim app chấm lại cho chắc.'), c.nhac?.length > 0 && el('ul', { class: 'cv-nhac' }, [c.nhac].flat().map((t) => el('li', {}, t))), el('p', { class: 'cv-tong-diem' }, el('b', {}, Math.round(c.tong)), el('span', {}, 'trên 100', el('small', {}, NHAN_DIEM(c.tong, c.muc)))), el('ul', { class: 'cv-diem' }, c.muc.map((m) => el('li', {}, el('div', {}, el('b', {}, m.ten), el('span', {}, Math.round(m.diem))), el('div', { class: 'thanh', style: { '--p': m.diem } }, el('i')), m.ta && el('small', { class: 'mo' }, m.ta)))), khiBam && cham('Chấm lại', '')),
    el('section', {}, el('h2', {}, 'Chỗ lệch', lech.length > 0 && el('small', {}, `${lech.length} chỗ${khiBam ? ', bấm để xem' : ''}`)), lech.length ? el('ul', { class: 'cv-lech' }, lech.map((l) => el('li', {}, khiBam ? el('button', { type: 'button', onclick: () => khiBam(l) }, trong(l)) : el('div', {}, trong(l))))) : el('p', { class: 'mo' }, 'Không thấy chỗ nào lệch đáng kể.'), khiBam && nSua));
}
/** Tiêu đề theo đúng việc đang làm: app có thể tự nhờ Claude sửa bảng phân cảnh trước khi vẽ. */
function capSo() {
  const o = $('#cv-ve-so'), v = o && layViec(ct.phim); if (!v) return; const p = phanTram(v), gd = giaiDoan(v), lan = ct.cham?.sua_lan;
  $('.trong h2', khung).textContent = { cho: 'Đang chờ tới lượt', viet: v.yeu_cau ? 'Claude đang sửa cho sát video gốc' : 'Claude đang viết cảnh', dung: 'Đang dựng cảnh', ghep: 'Đang ghép tiếng vào phim' }[gd] ?? 'Đang vẽ phim';
  o.textContent = gd === 've' ? `Đã vẽ ${p}%` : v.buoc ?? (lan ? `App tự nhờ sửa lần ${lan}` : ''); const t = $('#cv-ve-thanh'); t.style.setProperty('--p', p); t.classList.toggle('go', gd !== 've'); t.classList.toggle('thanh', gd === 've');
}
