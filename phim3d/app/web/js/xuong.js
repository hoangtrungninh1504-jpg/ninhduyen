// Xưởng tự tạo: nhân vật, bối cảnh và âm thanh. Tả bằng lời cho Claude điền, chọn mẫu, rồi chỉnh từng nét; bảng chỉnh dựng theo KHO.bang.
import { api } from './api.js';
import { $, $$, bao, congTac, docTo, el, hoi, keo, moTo, nut, oChon, oDoan, so, truong } from './chung.js';
import { TT, cauCho, KHO, taiKho } from './trang_thai.js';
import { S as FORM, dienForm, duaVao } from './lam_phim.js';

const CFG = {
  nhan_vat: { ten: 'Tạo nhân vật', bang: () => KHO.bang.nhan_vat, tenO: 'Tên nhân vật', viDu: 'Ví dụ: chú gấu con xanh dương, đội nón lá, hay ngại', hieu: 'nguoi', goi: (l, d, th) => api.tuTao(l, d, th), xem: (r) => api.uAnhThu(r.khoa) },
  boi_canh: { ten: 'Tạo bối cảnh', bang: () => KHO.bang.boi_canh, tenO: 'Tên bối cảnh', viDu: 'Ví dụ: phố nhỏ lúc hoàng hôn, có dừa, dây cờ và quán kem', hieu: 'nui', goi: (l, d, th) => api.tuTao(l, d, th), xem: (r) => api.uAnhThu(r.khoa) },
  am: { ten: 'Tạo âm thanh', bang: () => KHO.am.bang, tenO: 'Tên âm', viDu: 'Ví dụ: tiếng còi tàu xa xa, vang trong núi', hieu: 'loa', goi: (l, d, th) => api.amThanh(l, d, th), xem: (r) => api.uAmThu(r.khoa) },
};
/** Chữ thay cho số trên thanh kéo; món đếm được (thang: "dem") thì giữ số. */
const THANG = { luong: ['Không', 'Ít', 'Vừa', 'Nhiều', 'Rất nhiều'], co: ['Nhỏ nhất', 'Nhỏ', 'Vừa', 'To', 'To nhất'] };
const chuThang = (t, v) => { const ds = THANG[t.thang]; if (!ds) return so(v, 2); const k = Math.round(((v - t.min) / (t.max - t.min)) * (ds.length - 1)); return !k && +v > 0 && t.thang === 'luong' ? 'Rất ít' : ds[k]; };
/** x: { nhom, loai?, ma?, ten?, tinh?, gia_tri?, hinhCu?, xong? }. xong(món) gọi sau khi lưu; không có thì báo kèm nút Đưa vào phim. */
export function moXuong(x) {
  const C = CFG[x.nhom], B = C.bang(), laAm = x.nhom === 'am'; 
  const macDinh = (l) => Object.fromEntries(B.loai[l].truong.map((t) => [t.ma, t.mac_dinh])), dauLoai = x.loai && B.loai[x.loai] ? x.loai : Object.keys(B.loai)[0];
  const hinhMau = (m) => (laAm || !m?.ma ? null : `hinh/${x.nhom === 'nhan_vat' ? 'nv' : 'bc'}-${m.ma}.${x.nhom === 'nhan_vat' ? 'webp' : 'jpg'}`), mauDau = !laAm && !x.ma && !x.gia_tri ? B.loai[dauLoai].mau_san?.find(hinhMau) : null; // mở ra đã có hình, không để khung trống
  const M = { ma: x.ma, loai: dauLoai, gia_tri: { ...macDinh(dauLoai), ...mauDau?.gia_tri, ...x.gia_tri }, ngan: x.ngan }, theoLoai = {}; let chuaLuu = false, dung = null, daTa = !!x.gia_tri, lanXem = '';
  const gui = () => (laAm ? { ma: M.ma, loai: M.loai, ten: ten.value, gia_tri: M.gia_tri, ...(M.ngan ? { ngan: M.ngan } : {}) } : { ma: M.ma, nhom: x.nhom, loai: M.loai, ten: ten.value, tinh: tinh.value, gia_tri: M.gia_tri });
  const ten = el('input', { class: 'o', type: 'text', maxlength: laAm ? 60 : 40, value: x.ten ?? '', oninput: () => { chuaLuu = true; } }), tinh = el('input', { class: 'o', type: 'text', maxlength: 120, value: x.tinh ?? '', placeholder: x.nhom === 'nhan_vat' ? 'Ví dụ: nhút nhát nhưng tốt bụng' : 'Ví dụ: thị trấn kẹo ngọt buổi sáng', oninput: () => { chuaLuu = true; } }), ta = el('textarea', { class: 'o', maxlength: 2000, placeholder: C.viDu, oninput: () => { chuaLuu = true; } });
  const khung = el('div', { class: laAm ? 'xg-am' : 'xg-khung' }), nhac = el('p', { class: 'mo nho', role: 'status' }), loi = el('p', { class: 'loi', role: 'alert', hidden: true }), bang = el('div', { class: 'xg-bang' });
  const datXem = (src) => khung.replaceChildren(src ? (laAm ? el('audio', { src, controls: true }) : el('img', { src, alt: 'Hình xem thử' })) : el('p', { class: 'mo' }, laAm ? 'Bấm Nghe thử để nghe âm này.' : 'Bấm Xem thử để thấy hình.'));
  const coSan = !laAm && (x.hinhCu ?? hinhMau(mauDau)); datXem(coSan); if (mauDau) nhac.textContent = `Đang dựa trên mẫu ${mauDau.ten}.`;
  const dau = () => JSON.stringify([M.loai, M.gia_tri]), doi = () => { chuaLuu = true; if (khung.querySelector('img,audio') && dau() !== lanXem) nhac.textContent = laAm ? 'Đã đổi vài nét. Bấm Nghe thử để nghe lại.' : 'Đã đổi vài nét. Bấm Xem thử để cập nhật hình.'; };
  /** Mỗi lúc một việc; việc mới thay việc cũ. */
  const cho = async (n, chu, f) => {
    dung?.abort(); const a = dung = new AbortController(), goc = n.textContent, t0 = Date.now(), nut3 = [nXem, nLuu, nTa]; loi.hidden = true; for (const b of nut3) b.disabled = true;
    const dh = setInterval(() => { const w = !laAm && TT.cho_nang?.find((c) => c.loai === 'xuong'); n.lastChild.textContent = `${w ? 'Đang chờ' : chu} ${Math.round((Date.now() - t0) / 1000)} giây`; if (w) { cho_ = true; nhac.textContent = cauCho(w.cho); } else if (cho_) { cho_ = false; nhac.textContent = ''; } }, 1000); let cho_ = false; n.lastChild.textContent = chu;
    try { await f(a.signal, (c) => { chu = c; }); } catch (e) { if (e.name !== 'AbortError') { loi.textContent = e.message; loi.hidden = false; } } finally { clearInterval(dh); n.lastChild.textContent = goc; for (const b of nut3) b.disabled = false; if (dung === a) dung = null; }
  };
  const xem = async (th) => { const d = dau(), r = await C.goi('xem', gui(), th); lanXem = d; datXem(C.xem(r)); nhac.textContent = laAm && r.dai ? `Dài ${so(r.dai)} giây` : ''; docTo(laAm ? 'Có tiếng rồi' : 'Có hình rồi'); };
  const nXem = nut(laAm ? 'Nghe thử' : 'Xem thử', () => cho(nXem, laAm ? 'Đang tạo tiếng' : 'Đang dựng hình', xem));
  const nTa = nut('Để Claude tạo', () => { if (!ta.value.trim()) { loi.textContent = 'Hãy tả vài chữ trước.'; loi.hidden = false; return ta.focus(); } cho(nTa, 'Claude đang nghĩ', async (th, doiChu) => {
    const r = await C.goi('goi-y', { ...gui(), mo_ta: ta.value, sua: daTa, model: FORM.model }, th); if (r.loai !== M.loai) theoLoai[M.loai] = M.gia_tri; M.loai = r.loai; M.gia_tri = r.gia_tri; if (r.ngan) M.ngan = r.ngan; if (!ten.value.trim() && r.ten) ten.value = r.ten; if (!laAm && !tinh.value.trim() && r.tinh) tinh.value = r.tinh; daTa = true; veBang(); doi();
    doiChu(laAm ? 'Đang tạo tiếng' : 'Đang dựng hình'); await xem(th); if (r.loi_nhan) nhac.textContent = r.loi_nhan;
  }); }, { kieu: 'chinh' });
  const nLuu = nut('Lưu vào kho', () => { if (!ten.value.trim()) { loi.textContent = 'Đặt tên trước đã.'; loi.hidden = false; return ten.focus(); } cho(nLuu, 'Đang lưu', async (th) => {
    const cua = () => (laAm ? KHO.am.ds : KHO.rieng), cu = new Set(cua().map((m) => m.ma)), r = await C.goi('luu', gui(), th); chuaLuu = false; if (x.phong_cach && !M.ma && r?.ma) await api.phongCach({ chuyen: r.ma, vao: x.phong_cach }); await taiKho(); $('#to').close();
    const t = ten.value.trim(), mon = cua().find((m) => m.ma === (r?.ma ?? M.ma)) ?? cua().find((m) => !cu.has(m.ma)), muc = laAm ? 'am_thanh' : x.nhom;
    if (mon && x.xong && !M.ma) return setTimeout(() => x.xong(mon)); // chờ tờ này đóng hẳn rồi mới mở tờ sau
    bao(`${t} đã vào kho`, mon && !M.ma ? { nut: 'Đưa vào phim', lam: () => { if (!duaVao(mon, muc)) return; dienForm({ ...FORM }, { hoiTruoc: false }); setTimeout(() => bao(`Đã đưa ${t} vào phim`)); } } : {});
  }); }, { kieu: 'chinh can-mang' });
  const oT = (t) => {
    const v = M.gia_tri[t.ma], dat = (y) => { M.gia_tri[t.ma] = y; daTa = true; doi(); }, chu = el('output', {}, t.kieu === 'so' ? chuThang(t, v) : '');
    if (t.kieu === 'bat') return congTac(t.ten, t.ta, v, dat);
    if (t.kieu === 'chon') return truong(t.ten, oChon(t.chon.map((c) => [c.ma, c.ten]), v, dat));
    if (t.kieu === 'mau') return el('label', { class: 'truong xg-mau' }, el('input', { type: 'color', value: v, oninput: (e) => dat(e.target.value) }), el('span', {}, t.ten));
    if (t.kieu === 'so') return el('label', { class: 'truong' }, el('span', { class: 'pc-dong' }, t.ten, chu), keo(el('input', { type: 'range', 'aria-label': t.ten, min: t.min, max: t.max, step: t.buoc ?? 'any', value: v, 'aria-valuetext': chuThang(t, v), oninput: (e) => { keo(e.target); chu.textContent = chuThang(t, e.target.value); e.target.setAttribute('aria-valuetext', chu.textContent); dat(+e.target.value); } })), t.ta && !(t.thang && /^(Phần trăm|0 là)/.test(t.ta)) && el('small', { class: 'mo nho' }, t.ta));
    return truong(t.ten, el('input', { class: 'o', type: 'text', maxlength: t.dai ?? 20, value: v, oninput: (e) => dat(e.target.value) }));
  };
  function veBang() {
    const L = B.loai[M.loai], nhom = new Map(), mo = new Set($$('details', bang).filter((d) => d.open).map((d) => d.dataset.nhom)); for (const t of L.truong) (nhom.get(t.nhom) ?? nhom.set(t.nhom, []).get(t.nhom)).push(t);
    bang.replaceChildren(...[!M.ma && el('fieldset', {}, el('legend', {}, 'Loại'), (Object.keys(B.loai).length > 5 ? (_, ...a) => oChon(...a, { 'aria-label': 'Loại' }) : oDoan)('xg-loai', Object.entries(B.loai).filter(([, l]) => !l.chi_anh).map(([k, l]) => [k, l.ten]), M.loai, (k) => { theoLoai[M.loai] = M.gia_tri; M.loai = k; M.gia_tri = theoLoai[k] ?? macDinh(k); { const m0 = !M.ma && !theoLoai[k] ? B.loai[k].mau_san?.find(hinhMau) : null; if (m0) { Object.assign(M.gia_tri, m0.gia_tri); datXem(hinhMau(m0)); } } veBang(); doi(); if (!laAm && !M.ma) nhac.textContent = ''; })),
      el('fieldset', {}, el('legend', {}, 'Bắt đầu từ mẫu'), el('div', { class: `xg-ds${laAm ? ' chu' : ''}` }, (L.mau_san ?? []).filter((m) => !m.chi_dung).map((m) => el('button', { type: 'button', class: 'xg-m', onclick: () => { M.gia_tri = { ...macDinh(M.loai), ...m.gia_tri }; daTa = true; if (hinhMau(m)) datXem(hinhMau(m)); veBang(); lanXem = ''; doi(); nhac.textContent = hinhMau(m) ? `Đang dựa trên mẫu ${m.ten}. Chỉnh rồi bấm Xem thử.` : nhac.textContent; if (!hinhMau(m)) cho(nXem, laAm ? 'Đang tạo tiếng' : 'Đang dựng hình', xem); } }, hinhMau(m) && el('img', { src: hinhMau(m), alt: '', loading: 'lazy' }), m.ten)))),
      ...[...nhom].map(([k, ds], i) => el('details', { 'data-nhom': k, open: mo.size ? mo.has(k) : i === 0 }, el('summary', {}, k), el('div', { class: 'xg-o' }, ds.map(oT))))].filter(Boolean));
  }
  veBang();
  moTo({ ten: x.ma ? `Chỉnh ${x.ten}` : C.ten, rong: true, than: el('div', { class: 'xg' }, el('div', { class: 'xg-trai' }, khung, nhac, el('div', { class: 'nut-hang' }, nXem), truong(C.tenO, ten), !laAm && truong(x.nhom === 'nhan_vat' ? 'Tính cách' : 'Tả ngắn', tinh)), el('div', { class: 'xg-phai' }, el('div', { class: 'truong xg-ta' }, el('label', { class: 'truong' }, el('span', {}, 'Tả bằng lời, Claude điền giúp'), ta), el('div', { class: 'nut-hang cach' }, nTa)), bang)), chan: [loi, el('p', { class: 'mo nho' }, x.ma ? 'Phim đã làm không đổi theo.' : 'Lưu rồi, viết đúng tên trong lời kể là phim dùng.'), nLuu], khiDong: () => { dung?.abort(); $('#to').removeEventListener('cancel', chan); removeEventListener('beforeunload', giu); } });
  const giu = (e) => { if (chuaLuu) e.preventDefault(); }; addEventListener('beforeunload', giu);
  const chan = (e) => { if (!chuaLuu) return; e.preventDefault(); hoi({ ten: 'Rời đi mà không lưu?', than: el('p', {}, 'Những gì bạn vừa chỉnh chưa vào kho.'), nut: 'Rời đi, không lưu', dong: 'Ở lại', xau: true, lam: () => { chuaLuu = false; $('#to').close(); } }); };
  $('#to').addEventListener('cancel', chan); $('#to').dataset.giu = '1';
}
