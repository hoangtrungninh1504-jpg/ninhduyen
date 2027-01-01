// Khung app: chuyển trang theo #địa-chỉ, thanh đầu, nền sáng tối, báo mất kết nối, báo phim xong.
import { $, $$, bao, docTo, el, ic, itDong, nho, sangTrang } from './chung.js';
import { KHO, TT, capNhat, chuaXem, dangLam, datKhiXong, giaiDoan, layViec, phanTram, tenPhim, theoDoi } from './trang_thai.js';
import * as lamPhim from './lam_phim.js';
import * as dangVe from './dang_ve.js';
import * as phanCanh from './phan_canh.js';
import * as thuVien from './thu_vien.js';
import { capChieu, moChieu } from './phong_chieu.js';
import { hoiTat } from './mo_app.js';
import * as kho from './kho.js';
import * as cover from './cover.js';
import * as caiDat from './cai_dat.js';

/* Mỗi trang: { TEN, dung(khung, tham), capNhat(loại)?, roi()? } */
const TRANG = { 'lam-phim': lamPhim, 'dang-ve': dangVe, 'phan-canh': phanCanh, cover, 'thu-vien': thuVien, kho, 'cai-dat': caiDat };
const MENU = [['lam-phim', 'Làm phim', 'phim'], ['phan-canh', 'Phân cảnh', 'canh'], ['cover', 'Cover video', 'cop'], ['thu-vien', 'Thư viện', 'tv'], ['kho', 'Kho tài nguyên', 'kho'], ['cai-dat', 'Cài đặt', 'cd']];
const doc = () => { const [t, id = ''] = location.hash.slice(1).split('/'); let ma = ''; try { ma = decodeURIComponent(id); } catch { /* địa chỉ gõ sai thì coi như không có mã */ } return [Object.hasOwn(TRANG, t) ? t : 'lam-phim', ma]; };
let nay = null, dau = true;

function ve() {
  const [t, id] = doc(), T = TRANG[t];
  if (!KHO) return veCho();
  $$('dialog[open]').forEach((d) => d.close());
  TRANG[nay]?.roi?.(); nay = t;
  $('#nav').replaceChildren(...MENU.map(([m, ten, i]) => el('a', { href: `#${m}`, 'aria-current': m === t || (m === 'lam-phim' && t === 'dang-ve') ? 'page' : null }, ic(i), el('span', {}, ten))));
  const k = $('#noi-dung'); k.replaceChildren(); k.dataset.trang = t; T.dung(k, id);
  scrollTo(0, 0); if (!dau) (k.querySelector('h1[tabindex]') ?? k).focus({ preventScroll: true }); dau = false; veDau();
}
/** Chưa nối được với app thì vẫn có chữ, không để trang trắng. */
function veCho() { $('#noi-dung').replaceChildren(el('div', { class: 'trang' }, el('div', { class: 'trong' }, el('img', { src: 'hinh/nv-dom_dom.webp', alt: '' }), el('h1', {}, TT.mat ? 'App chưa chạy' : 'Đang mở xưởng phim'), el('p', { class: 'mo' }, TT.mat ? 'Mở tệp NTVRenderVideoGame trên máy. Trang này tự nối lại khi app chạy.' : 'App đang đọc phim và kho trên máy. Máy chậm hoặc nhiều phim thì lâu hơn.'), !TT.mat && el('div', { class: 'go pc-go' })))); }

function veDau() {
  const v = dangLam(), x = !v && chuaXem ? layViec(chuaXem) : null, c = $('#chip-ve'), gd = v && giaiDoan(v), p = v ? phanTram(v) : 100;
  c.hidden = !(v || x) || nay === 'dang-ve'; const chu = v ? ({ cho: 'Đang chờ tới lượt', viet: 'Claude đang viết', dung: 'Đang dựng cảnh', ghep: 'Đang ghép phim' })[gd] ?? `Đang vẽ ${p}%` : 'Phim xong rồi';
  if (!c.hidden) { c.href = `#dang-ve/${(v ?? x).id}`; c.style.setProperty('--p', p); if (c.dataset.chu !== chu) { c.dataset.chu = chu; c.replaceChildren(chu, el('i')); } }
  const ten = nay === 'dang-ve' ? 'Đang vẽ phim' : MENU.find(([m]) => m === nay)?.[1] ?? 'Làm phim';
  document.title = v && gd === 've' ? `${p}% · ${ten} | NTV` : x ? `Phim đã xong | NTV` : `${ten} | NTV Render Video Game`;
}
function veMang() {
  const m = $('#mat'); m.hidden = !(TT.mat && KHO); document.body.toggleAttribute('data-mat', TT.mat); for (const n of $$('.can-mang')) if (TT.mat) n.setAttribute('aria-disabled', 'true'); else n.removeAttribute('aria-disabled');
  if (!m.hidden) m.replaceChildren(ic('mang'), el('span', {}, 'Mất kết nối với app. Mở lại tệp NTVRenderVideoGame, trang này tự nối lại. Chữ bạn đang gõ vẫn còn.'));
}

let coKho = false;
theoDoi((loai) => {
  if (loai === 'mang') { veMang(); if (!KHO) veCho(); }
  if (KHO && !coKho) { coKho = true; ve(); return; }
  if (!KHO) return;
  veDau(); TRANG[nay]?.capNhat?.(loai); capChieu(loai);
});
datKhiXong((v) => {
  const t = tenPhim(v), hong = v.trang_thai === 'duyet' && v.sua_hong, dangXem = !document.hidden && (nay === 'dang-ve' || nay === 'phan-canh' && doc()[1].startsWith(v.id));
  if (v.trang_thai === 'xong' && !dangXem) bao(`“${t}” xong rồi`, { nut: 'Xem phim', lam: () => moChieu(v.id) });
  if (v.trang_thai === 'duyet' && !dangXem) bao(hong ? `Claude chưa sửa được phân cảnh của “${t}”` : `Phân cảnh của “${t}” đã sẵn sàng`, { xau: !!hong, nut: hong ? 'Xem lý do' : 'Xem phân cảnh', lam: () => { location.hash = `#phan-canh/${v.id}`; } });
  if (v.trang_thai === 'loi' && !dangXem) bao(`Chưa làm được “${t}”`, { xau: true, nut: 'Xem lý do', lam: () => { location.hash = `#dang-ve/${v.id}`; } });
  if (dangXem) docTo(v.trang_thai === 'xong' ? 'Phim xong rồi' : v.trang_thai === 'loi' ? 'Chưa làm được phim' : hong ? 'Claude chưa sửa được phân cảnh' : 'Phân cảnh đã sẵn sàng');
  if (nho.doc('bao-may') && document.hidden && globalThis.Notification?.permission === 'granted') try { const n = new Notification(v.trang_thai === 'loi' ? 'Chưa làm được phim' : hong ? 'Claude chưa sửa được phân cảnh' : v.trang_thai === 'duyet' ? 'Phân cảnh đã sẵn sàng' : 'Phim xong rồi', { body: t, icon: 'logo.png' }); n.onclick = () => { window.focus(); location.hash = `#dang-ve/${v.id}`; }; } catch { /* trình duyệt không cho */ }
});

const veNen = () => { const toi = document.documentElement.dataset.nen === 'toi', b = $('#doi-nen'); b.setAttribute('aria-pressed', toi); b.replaceChildren(ic(toi ? 'nang' : 'trang')); };
$('#doi-nen').onclick = () => { const n = document.documentElement.dataset.nen === 'toi' ? 'sang' : 'toi'; document.documentElement.dataset.nen = n; try { localStorage.setItem('ntv-nen', n); } catch { /* bỏ qua */ } veNen(); };
$('#tat-app').append(ic('tat')); $('#tat-app').onclick = hoiTat;
$('#nhay').onclick = (e) => { e.preventDefault(); $('#noi-dung').focus(); };
$('.hieu').onclick = () => { if (nay === 'lam-phim') scrollTo({ top: 0, behavior: itDong() ? 'auto' : 'smooth' }); };
// Bấm Quay lại khi tờ đang mở có việc chưa lưu: ở lại trang cũ, tờ tự hỏi có rời đi không.
addEventListener('hashchange', (e) => { const d = $('#to'); if (d.open && !d.dispatchEvent(new Event('cancel', { cancelable: true }))) return history.replaceState(null, '', e.oldURL); ve(); sangTrang(); });
// Mất kết nối thì mọi nút cần máy chủ đều khóa, kể cả bấm bằng bàn phím. Nút Làm phim tự báo ngay dưới ô kể nên bỏ qua.
document.addEventListener('click', (e) => { const n = TT.mat && e.target.closest?.('.can-mang'); if (!n || n.id === 'lam') return; e.preventDefault(); e.stopImmediatePropagation(); bao('App đang mất kết nối. Mở lại tệp NTVRenderVideoGame rồi bấm lại.', { xau: true }); }, true);
// Thả nhầm tệp ở trang nào cũng không làm trình duyệt rời khỏi app; trang Kho tự nhận tệp.
for (const s of ['dragover', 'drop']) addEventListener(s, (e) => { if ([...(e.dataTransfer?.types ?? [])].includes('Files')) e.preventDefault(); });
veNen(); veCho(); capNhat();
