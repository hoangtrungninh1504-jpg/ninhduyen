// Phòng chiếu: xem phim, chọn bản, so hai bản, sửa cả phim hay một đoạn, xuất nét hơn, phụ đề và logo, tải về, đổi tên, xóa.
import { api } from './api.js';
import { $, $$, bao, congTac, daiPhim, el, giay, hoi, ic, icDung, icPhat, keGon, keo, lam, lau, nang, nho, nut, nutHinh, oChon, oDoan, phutGiay, so, truong } from './chung.js';
import { capNhat as hoiMay, DANG, KHO, TT, TV, cungPhim, daXem, layViec, lenh, matTep, nangPhim, nhanBan, nhomCua, phimXong, taiThuVien, tenNet, tenPhim, uocVe } from './trang_thai.js';
import { oAmKho, oLogo, oModel, oTaiNguyen } from './tuy_chon.js';
import { S, dienForm, tuPhim } from './lam_phim.js';
import { boVaoRac, datSao, veLai } from './thu_vien.js';
import { amPhim } from './dang_ve.js';

const FPS = 24;
let CH = null;   // { id, video: [thẻ video đang chiếu], buoc(khung) }: đang mở phòng chiếu
const banXong = (v) => phimXong().filter((x) => nhomCua(x) === nhomCua(v)).sort((a, b) => b.tao_luc - a.tao_luc);
/** Phim làm từ bản app trước còn ghi tên nút cũ trong lời báo. */
const tenNutMoi = (t) => t.replace('Bấm Sửa cảnh này', 'Bấm Sửa phim').replace('“Phụ đề, logo”', '“Phụ đề và logo”');

/** Sửa hay xuất phim dài thì app chép các chương sang bản mới trước, máy chậm có thể lâu: nút nói rõ đang chép tới đâu. */
export async function choChep(v, n, f) {
  if (!n || !(v.chuong || v.dai > KHO.dai.canh)) return f(); const cu = [...n.childNodes], ghi = (p) => { n.textContent = p > 0 ? `Đang chép phim, ${p}%` : 'Đang chép phim'; }; n.setAttribute('aria-busy', 'true'); ghi(0);
  const nhip = setInterval(async () => { const p = (await api.trangThai().catch(() => null))?.dang_chep?.[v.id]; if (p != null && n.hasAttribute('aria-busy')) ghi(p); }, 1000);
  try { return await f(); } finally { clearInterval(nhip); n.removeAttribute('aria-busy'); if (n.textContent.startsWith('Đang chép phim')) n.replaceChildren(...cu); }
}
const nutHop = () => $('#hop .nut-hang .nut:last-child');

/* ── Xuất nét hơn, sửa bằng lời, phụ đề và logo ── */
export function hoiXuat(v, ly) {
  const muc = Object.entries(KHO.chat_luong).filter(([m]) => m !== 'nhap'), cao = KHO.chat_luong[v.chat_luong].cao; let cl = muc.find(([, c]) => c.cao > cao)?.[0] ?? muc.at(-1)[0], tl = v.ti_le ?? 'ngang';
  const nho_ = el('p', { id: 'xuat-nho', 'aria-live': 'polite', hidden: true }), ta = el('p', { class: 'mo nho cach' }), ve = () => { const u = uocVe({ dai: v.dai, chat_luong: cl, ti_le: tl }); ta.textContent = `${u ? `Mất khoảng ${lau(u)} trên máy này. ` : ''}Bản cũ vẫn được giữ.`; const n = KHO.chat_luong[cl].nhac_nho; nho_.hidden = !n; nho_.className = n?.nang ? 'loi' : 'mo nho'; nho_.textContent = n?.chu ?? ''; }; ve();
  hoi({ ten: 'Xuất nét hơn', than: [el('p', { class: 'mo' }, ly ?? 'Dùng lại cảnh đã viết, không tốn thêm lượt Claude.'), el('fieldset', { class: 'truong' }, el('legend', {}, 'Độ nét'), oDoan('xk', muc.map(([m, c]) => [m, c.ten]), cl, (m) => { cl = m; ve(); })), truong('Khung hình', oChon(Object.entries(KHO.ti_le).map(([m, c]) => [m, `${c.ten} (${c.ta})`]), tl, (m) => { tl = m; ve(); })), ta, nho_], nut: 'Xuất phim', lam: async () => { const r = await choChep(v, nutHop(), () => lenh(() => api.xuat(v.id, cl, tl))); location.hash = `#dang-ve/${r.id}`; } });
}

const GOI_Y = ['Máy quay gần nhân vật hơn', 'Nét mặt rõ hơn', 'Chuyển động chậm lại', 'Cười to hơn', 'Kết thúc bất ngờ hơn'];
/** Chữ đang gõ dở của từng phim: đóng hộp hay tải lại trang vẫn còn. */
const nhoSua = (nhom, chu) => { const m = nho.doc('sua') ?? {}; delete m[nhom]; if (chu.trim()) m[nhom] = chu; nho.ghi('sua', Object.fromEntries(Object.entries(m).slice(-20))); };
/** t: giây trong phim lúc bấm Sửa, để điền sẵn khi chọn sửa một đoạn. */
function hoiSua(v, t) {
  const nhom = nhomCua(v), o = el('textarea', { class: 'o', maxlength: 4000, value: nho.doc('sua')?.[nhom] ?? '', placeholder: 'Ví dụ: cho Hổ chạy nhanh hơn, thêm tiếng còi lúc vượt', oninput: () => nhoSua(nhom, o.value) }), a = v.am_thanh ?? {}, g = a.ngon_ngu !== 'en' ? TT.giong : TT.giong?.anh?.co === false ? { co: false, ly_do: 'Máy chưa có giọng đọc tiếng Anh. Tải ở trang Làm phim, ngăn Lời và tiếng.' } : null, am = { giong: a.giong === true, tu_dong: a.tu_dong === true, chon: [] }, tn = [];
  const x = { model: v.model ?? S.model, chat_luong: 'nhap', hieu_ung: v.hieu_ung ?? 'tat', doan: false }; let doiKhac = false;
  const oGiay = (gia) => el('input', { class: 'o', type: 'text', inputmode: v.dai > 60 ? 'text' : 'decimal', maxlength: 9, value: v.dai > 60 ? phutGiay(gia) : so(gia, 2).replace('.', '') }), tu = oGiay(t < v.dai - .2 ? t : 0), den = oGiay(v.dai), dai = el('input', { class: 'o', type: 'number', min: KHO.dai.min, max: KHO.dai.max, step: 1, value: Math.round(v.dai) }), pg = v.dai > 60;
  const oD = el('div', { class: 'hai cach', hidden: true }, truong(pg ? 'Từ phút:giây' : 'Từ giây', tu), truong(pg ? 'Đến phút:giây' : 'Đến giây', den)), mucHu = Object.entries(KHO.hieu_ung).map(([m, h]) => [m, h.ten]);
  hoi({ ten: 'Muốn sửa điều gì?', than: [el('p', { class: 'mo' }, v.chuong ? 'Claude tìm đúng những chương cần sửa rồi chỉ làm lại các chương đó thành bản mới. Biết rõ chỗ thì chọn Một đoạn cho nhanh. Bản này vẫn còn.' : 'Claude sửa tiếp từ phim này thành bản mới, bản này vẫn còn.'), truong('Nói cho Claude biết', o), el('div', { class: 'goi-ds', role: 'group', 'aria-label': 'Gợi ý nhanh' }, GOI_Y.map((g) => el('button', { type: 'button', onclick: () => { const c = o.value.trim(); o.value = c ? `${c.replace(/[.,;]$/, '')}. ${g}` : g; nhoSua(nhom, o.value); o.focus(); } }, g))),
    el('fieldset', { class: 'truong' }, el('legend', {}, 'Sửa ở đâu'), oDoan('sua-dau', [['het', 'Cả phim'], ['doan', 'Một đoạn']], 'het', (m) => { x.doan = m === 'doan'; oD.hidden = !x.doan; }), oD),
    v.co_phan_canh && el('p', { class: 'nho cach' }, el('a', { href: `#phan-canh/${v.id}@${t.toFixed(1)}` }, 'Hoặc sửa từng cú máy (từng cảnh quay ngắn)')),
    el('details', {}, el('summary', {}, 'Tùy chọn thêm'), el('div', { class: 'hai' }, truong('Độ dài phim, giây', dai), truong('Độ nét bản mới', oChon(Object.entries(KHO.chat_luong).map(([m, c]) => [m, c.ten]), 'nhap', (m) => { x.chat_luong = m; }))), truong('Hiệu ứng', oChon(x.hieu_ung === 'tat' ? [['tat', 'Không có'], ...mucHu] : mucHu, x.hieu_ung, (m) => { x.hieu_ung = m; doiKhac = true; })),
      congTac('Nhân vật nói thành tiếng', g?.co === false ? g.ly_do : '', am.giong, (c) => { am.giong = c; doiKhac = true; }, { disabled: g?.co === false && !am.giong }), congTac('Tiếng động tự động', '', am.tu_dong, (c) => { am.tu_dong = c; doiKhac = true; }), oAmKho(am.chon, () => { doiKhac = true; }), oTaiNguyen(tn, () => { doiKhac = true; }), oModel(x.model, (m) => { x.model = m; }), el('p', { class: 'mo nho' }, 'Chỉ tắt giọng, đổi tiếng động tự động hay hiệu ứng thì để trống ô trên: app dựng lại, không tốn lượt Claude.'))],
  nut: 'Làm bản mới', lam: async () => {
    const doiDai = dai.value !== '' && +dai.value !== Math.round(v.dai), loi = o.value.trim() || (doiDai ? `Đổi cả phim thành dài ${daiPhim(+dai.value)}, co giãn các cú cho vừa, giữ nguyên nội dung.` : '');
    if (x.doan && !o.value.trim()) { o.focus(); throw new Error('Viết điều muốn sửa trong đoạn này trước đã.'); }
    if (!loi && !doiKhac) { o.focus(); throw new Error('Viết điều bạn muốn sửa trước đã.'); }
    const r = await choChep(v, nutHop(), () => lenh(() => api.suaPhim(v.id, { yeu_cau: loi, model: x.model, chat_luong: x.chat_luong, am_thanh: am, ...(x.hieu_ung === (v.hieu_ung ?? 'tat') ? {} : { hieu_ung: x.hieu_ung }), ...(tn.length ? { tai_nguyen: tn } : {}), ...(doiDai ? { dai: dai.value } : {}), ...(x.doan ? { tu: tu.value.trim(), den: den.value.trim() } : {}) })));
    nhoSua(nhom, ''); location.hash = `#dang-ve/${r.id}`;
  } }); o.focus();
}
function hoiLop(v) {
  const x = { goc: v.logo?.goc ?? 'khong', mo_dau: v.logo?.mo_dau ?? false, ket: v.logo?.ket ?? false }; let pd = v.phu_de === true && v.co_srt;
  const tien = el('p', { class: 'mo nho cach', role: 'status' }, 'Không phải vẽ lại phim, chỉ ghép lại. Phim dài hoặc 2K, 4K có thể mất vài phút.');
  hoi({ ten: 'Phụ đề và logo', than: [congTac('Phụ đề', v.co_srt ? 'In lời thoại lên phim' : 'Phim này không có lời thoại', pd, (c) => { pd = c; }, { disabled: !v.co_srt }), oLogo(x, () => {}), tien], nut: 'Ghép lại', lam: async () => {
    thaVideo(); // Windows không cho thay tệp đang mở
    tien.textContent = 'Đang ghép, đừng tắt app.'; const nhip = setInterval(async () => { const p = (await api.trangThai().catch(() => null))?.dang_ghep?.[v.id]; if (p != null) tien.textContent = `Đang ghép, ${p}%. Đừng tắt app.`; }, 1000);
    try { await lenh(() => api.hoanThien(v.id, { phu_de: !!pd, logo: KHO.logo || v.logo ? x : null })); } finally { clearInterval(nhip); if (CH) moChieu(v.id, false); } bao('Đã ghép lại phim');
  } });
}
/** Hai loại tách riêng: app thật sự chưa có nên đã thay hoặc bỏ; app có mà phim phải bớt, kèm lý do và nút làm lại cho đủ. Không có gì, hoặc Claude còn đang viết (danh sách là của bản trước), thì trả về null. */
export function khungThay(v, lop = '') {
  const ds = v.da_thay ?? [], chua = ds.filter((t) => !t.bot), bot = ds.filter((t) => t.bot); if (!ds.length || ['cho', 'claude'].includes(v.trang_thai)) return null; const dam = (x) => el('i', {}, x);
  const lamDu = (e) => lam(async () => { const r = await lenh(() => api.suaPhim(v.id, { yeu_cau: `Thêm cho đủ như lời kể: ${bot.map((t) => (t.dung ? `${t.goc} (phim đang chỉ có ${t.dung})` : t.goc)).join('; ')}. Kho có sẵn, cho họ tham gia câu chuyện và được nhìn rõ.`, chat_luong: v.chat_luong })); if (CH) $('#chieu').close(); location.hash = `#dang-ve/${r.id}`; }, e.currentTarget);
  return el('div', { class: `da-thay ${lop}`.trim(), role: 'note' },
    chua.length ? [el('b', {}, 'App chưa có vài thứ bạn kể'), el('ul', {}, chua.map((t) => el('li', {}, t.dung ? [dam(t.goc), ': đã thay bằng ', dam(t.dung)] : [dam(t.goc), ': đã bỏ khỏi phim'])))] : null,
    bot.length ? [el('b', {}, 'Phim này chưa đủ như bạn kể'), el('ul', {}, bot.map((t) => el('li', {}, dam(t.goc), t.dung ? [': phim chỉ có ', dam(t.dung)] : ': chưa có trong phim', t.vi ? `, vì ${t.vi}` : ', dù app có sẵn'))), ['xong', 'duyet'].includes(v.trang_thai) ? nut('Làm lại cho đủ', lamDu, { kieu: 'can-mang' }) : null] : null);
}
export async function xemKichBan(v) {
  let k; try { k = await api.kichBan(v.id); } catch (e) { return bao(e.message, { xau: true }); } const am = amPhim(v), muc = (ten, chu) => chu && [el('h3', {}, ten), el('p', { class: 'dan' }, chu)];
  hoi({ ten: 'Lời kể và ghi chú', than: [el('div', { class: 'kb' }, muc('Bạn kể', keGon(k.prompt)), muc(v.den ? `Bạn nhờ sửa, từ giây ${so(v.tu, 2)} đến giây ${so(v.den, 2)}` : 'Bạn nhờ sửa', k.yeu_cau), muc('Claude trả lời', k.ghi_chu), muc('Cần bạn xem lại', k.ghi_ngo?.length && `Claude kể có ${k.ghi_ngo.join(', ')}, nhưng app không thấy việc đó trong cảnh.`), muc('Âm lấy từ kho', am.join(', ')), el('details', {}, el('summary', {}, 'Phần mã của cảnh'), el('pre', { class: 'ma', tabindex: 0 }, k.ma)))], dong: 'Quay lại' });
}
function hoiTen(v) {
  const i = el('input', { class: 'o', type: 'text', maxlength: 120, value: tenPhim(layViec(v.id) ?? v) }), n = cungPhim(nhomCua(v)).length;
  hoi({ ten: 'Đổi tên phim', than: [truong('Tên phim', i), n > 1 && el('p', { class: 'mo nho cach' }, `Đổi cho cả ${n} bản của phim này.`)], nut: 'Lưu tên', lam: async () => { if (!i.value.trim()) throw new Error('Tên không được để trống.'); await lenh(() => api.doiTenPhim(v.id, i.value.trim())); $('#chieu-ten').textContent = i.value.trim(); } }); i.select();
}

/* ── Nút điều khiển dùng chung cho một phim và cho so hai bản ── */
const khungCua = (o) => Math.floor(o.currentTime * FPS + 1e-3), toiKhung = (o, k, dai) => { o.pause(); o.currentTime = (Math.max(0, Math.min(Math.round(dai * FPS) - 1, k)) + .5) / FPS; };
/** cac: các video chạy cùng nhịp, cac[0] cầm nhịp. dai: độ dài của cac[0]. them: nút thêm ở cuối hàng. */
function dieuKhien(cac, dai, them = []) {
  const [vd] = cac, nP = el('button', { type: 'button', class: 'phat vat trong-clip', id: 'ch-phat', onclick: () => batTat() }), gio = el('time'), t = el('input', { type: 'range', min: 0, max: dai, step: .01, value: 0, 'aria-label': 'Vị trí trong phim', oninput: () => { for (const o of cac) o.currentTime = Math.min(+t.value, o.duration || dai); ve(); } });
  const batTat = () => { if (!vd.paused) return vd.pause(); if (vd.ended) vd.currentTime = 0; for (const o of cac) { if (o !== vd) o.currentTime = vd.currentTime; o.play().catch(() => {}); } };
  const buoc = (d) => { const k = khungCua(vd) + d; for (const o of cac) toiKhung(o, k, +t.max); };
  const ve = () => {
    t.max = vd.duration || dai; if (document.activeElement !== t || !vd.paused) t.value = vd.currentTime; keo(t); t.setAttribute('aria-valuetext', `${Math.floor(vd.currentTime)} trên ${Math.floor(t.max)} giây`); gio.textContent = `${phutGiay(vd.currentTime)} / ${phutGiay(+t.max)}`; gio.title = `Giây ${so(vd.currentTime, 2)}, hình thứ ${khungCua(vd) + 1}`;
    for (const o of cac.slice(1)) { if (vd.paused) { if (!o.paused) o.pause(); } else if (!o.ended && Math.abs(o.currentTime - vd.currentTime) > .12) o.currentTime = vd.currentTime; }
    const c = String(vd.paused); if (nP.dataset.c !== c) { nP.dataset.c = c; nP.replaceChildren(vd.paused ? icPhat() : icDung()); nP.setAttribute('aria-label', vd.paused ? 'Phát' : 'Dừng'); }
  };
  for (const s of ['play', 'pause', 'timeupdate', 'seeked', 'loadedmetadata', 'ended']) vd.addEventListener(s, ve); for (const o of cac) o.addEventListener('click', batTat); ve();
  return { batTat, buoc, nP, o: el('div', { class: 'chieu-dk' }, nP, t, gio, el('div', { class: 'chieu-khung' }, nutHinh('lui', 'Lùi một hình (phím dấu phẩy)', () => buoc(-1)), nutHinh('toi', 'Tới một hình (phím dấu chấm)', () => buoc(1)), oChon([['0.25', 'Chậm 4 lần'], ['0.5', 'Chậm 2 lần'], ['1', 'Bình thường']], '1', (m) => { for (const o of cac) o.playbackRate = o.defaultPlaybackRate = +m; }, { 'aria-label': 'Tốc độ chiếu' }), them)) };
}
const theVideo = (v, tt = {}) => el('video', { src: api.uPhim(v), poster: v.co_bia ? api.uBia(v) : null, playsInline: true, preload: 'metadata', 'aria-label': `Phim ${tenPhim(v)}`, ...tt });
function thaVideo() { for (const o of CH?.video ?? []) { o.pause(); o.removeAttribute('src'); o.load(); } }
function moHop(ch, ...con) { const d = $('#chieu'); thaVideo(); CH = ch; d.replaceChildren(...con); if (!d.open) d.showModal(); }

/* ── Xem một phim ── */
export function moChieu(id, tuPhat = true) {
  const v = layViec(id); if (!v) return; const d = $('#chieu'), ban = banXong(v), lamF = (f) => (e) => lam(f, e.currentTarget), hong = matTep(v), nhom = cungPhim(nhomCua(v)); daXem(v.id);
  const vd = hong ? null : theVideo(v), loi = el('p', { class: 'ch-loi', id: 'ch-loi', role: 'alert', hidden: true }), man = el('div', { class: `chieu-man vat ${v.ti_le && v.ti_le !== 'ngang' ? 'hep' : ''}`, id: 'ch-man' }, vd ?? el('div', { class: 'ch-mat' }, el('p', {}, 'Tệp video bị mất hoặc hỏng. App dựng lại được từ cảnh đã có, không tốn lượt Claude.'), nut('Vẽ lại', () => { d.close(); veLai(v); }, { kieu: 'chinh can-mang' })));
  vd?.addEventListener('error', () => { if (!vd.getAttribute('src')) return; loi.hidden = false; capChieu('mang'); hoiMay().then(async () => { if (TT.mat) return; await taiThuVien(); if (CH?.id === v.id && CH.video[0] === vd && matTep(v)) moChieu(v.id, false); }); }); // hỏi lại máy chủ ngay để biết là phim hỏng, tệp đã mất hay app đã dừng
  const dk = vd && dieuKhien([vd], v.dai, [nutHinh('loa', 'Tắt tiếng', (e) => { vd.muted = !vd.muted; const n = e.currentTarget; n.replaceChildren(ic(vd.muted ? 'cam' : 'loa')); n.title = vd.muted ? 'Bật tiếng' : 'Tắt tiếng'; n.setAttribute('aria-label', n.title); }), nutHinh('rong', 'Chiếu kín màn hình', () => vd.requestFullscreen?.().catch(() => {}))]);
  const giayNay = () => (vd && !vd.ended ? Math.min(v.dai, Math.max(0, vd.currentTime - (v.mo_dau_s ?? 0))) : 0), tepVe = (chu, gi) => el('a', { class: 'nut', href: api.uTai(v, gi), download: '' }, chu), sao = nhom.some((x) => x.sao);
  const nSao = nutHinh('sao', '', () => { const c = nSao.getAttribute('aria-pressed') !== 'true'; datSao([v.id], c).then(() => veSao(cungPhim(nhomCua(v)).some((x) => x.sao))); }), veSao = (c) => { nSao.className = `tron sao${c ? ' co' : ''}`; nSao.setAttribute('aria-pressed', String(c)); nSao.title = c ? 'Bỏ dấu sao' : 'Đánh dấu sao'; nSao.setAttribute('aria-label', nSao.title); }; veSao(sao);
  const nLogo = !v.ghep && !hong && nut('Phụ đề và logo', () => hoiLop(v), { kieu: 'can-mang' });
  const dang = nhom.filter((x) => DANG.has(x.trang_thai) || ['duyet', 'gian_doan'].includes(x.trang_thai)), con = [nang(nangPhim([v])), (v.giay_cho || v.giay_lam) && `${v.giay_cho ? 'làm trong' : 'vẽ trong'} ${lau(v.giay_cho || v.giay_lam)}${v.card ? `${v.giay_cho ? ', vẽ' : ''} bằng ${v.card}` : ''}`].filter(Boolean).join(', ');
  moHop({ id: v.id, video: vd ? [vd] : [], buoc: dk?.buoc, batTat: dk?.batTat }, el('div', { class: 'chieu' }, el('div', { class: 'chieu-trai' }, man, loi, dk?.o),
    el('aside', { class: 'chieu-phai' }, el('div', { class: 'ch-dau' }, nSao, nutHinh('dong', 'Đóng phòng chiếu', () => d.close())), el('h2', { id: 'chieu-ten' }, tenPhim(v)), el('p', { class: 'ch-ke' }, keGon(v.prompt)), khungThay(v), v.nhac_hau && nLogo && [el('p', { class: 'ch-nhac' }, tenNutMoi(v.nhac_hau)), nLogo], v.nhac_am && el('p', { class: 'ch-nhac' }, tenNutMoi(v.nhac_am)),
      el('fieldset', { class: 'ban' }, el('legend', { class: 'an' }, 'Bản phim'), ban.map((b) => el('label', { title: b.yeu_cau ?? null }, el('input', { type: 'radio', name: 'ban', checked: b.id === v.id, onchange: () => moChieu(b.id) }), el('i', {}, `Bản ${b.ban ?? 1}${b.xuat ? ', xuất nét' : b.yeu_cau ? `, ${b.yeu_cau.split('\n')[0]}` : ''}`), el('span', {}, tenNet(b))))),
      dang.map((x) => el('a', { class: 'ch-dang', href: `#${x.trang_thai === 'duyet' ? 'phan-canh' : 'dang-ve'}/${x.id}` }, `${nhanBan(x)} ${{ cho: 'đang chờ', duyet: 'chờ bạn duyệt', gian_doan: 'đang dở, bấm để làm tiếp' }[x.trang_thai] ?? 'đang làm'}`)), ban.filter((x) => !matTep(x)).length > 1 && nut('So hai bản', () => soSanh(v), { hinh: 'canh' }),
      !v.ghep && nut('Sửa phim', () => { const t = giayNay(); vd?.pause(); hoiSua(v, t); }, { kieu: 'chinh can-mang', hinh: 'but' }), !hong && el('a', { class: 'nut can-mang', id: 'ch-tai', href: api.uTai(v), download: '' }, ic('xuat'), v.chat_luong === 'nhap' ? 'Tải bản nháp' : 'Tải về'), !v.ghep && nut('Xuất nét hơn', () => hoiXuat(v), { kieu: 'can-mang', hinh: 'nhap' }), !v.ghep && nut('Dùng lại lời kể', () => { d.close(); dienForm(tuPhim(v)); }, { hinh: 'lai' }), nut('Mở thư mục phim', lamF(() => api.moThuMuc(v.id)), { kieu: 'can-mang', hinh: 'muc' }),
      el('details', { class: 'ch-them' }, el('summary', {}, 'Việc khác'), !v.nhac_hau && nLogo, vd && nut('Lấy khung này làm ảnh bìa', lamF(async () => { const s = vd.currentTime; vd.pause(); await lenh(() => api.datBia(v.id, s)); bao(`Đã lấy khung ở ${giay(s)} làm ảnh bìa`); })), v.co_srt && tepVe('Tải phụ đề .srt', 'srt'), v.co_bia && tepVe('Tải ảnh bìa', 'tai-bia'), !v.ghep && nut('Lời kể và ghi chú', () => xemKichBan(v)), nut('Đổi tên', () => hoiTen(v)),
        nut(ban.length > 1 ? 'Xóa bản này' : 'Xóa phim', lamF(async () => { d.close(); await boVaoRac([v.id], `Đã bỏ “${tenPhim(v)}”${ban.length > 1 ? ` (${nhanBan(v)})` : ''} vào Thùng rác`); }), { kieu: 'can-mang' })),
      el('p', { class: 'ch-so' }, con, v.nhac_ve && `. ${v.nhac_ve}`))));
  capChieu('mang'); (dk?.nP ?? $('.ch-dau .tron:last-child')).focus(); if (tuPhat) vd?.play().catch(() => {});
}
/** Mất kết nối giữa lúc xem: nói đúng lý do, nối lại thì tự nạp lại phim. */
export function capChieu(loai) {
  const l = $('#ch-loi'), vd = CH?.video[0]; if (loai !== 'mang' || !vd || !l) return;
  l.textContent = TT.mat ? 'App đã dừng. Mở lại tệp NTVRenderVideoGame, phim sẽ phát lại được.' : 'Không phát được phim này. Bấm Tải về rồi mở bằng trình xem phim của máy.';
  if (!TT.mat && !l.hidden && l.dataset.mat) { l.hidden = true; const t = vd.currentTime; vd.load(); vd.currentTime = t; } if (TT.mat) l.dataset.mat = '1'; else delete l.dataset.mat;
}

/* ── So hai bản cạnh nhau, chạy cùng nhịp theo bản dài hơn. Tiếng lấy của bản bên phải. ── */
function soSanh(v, chon) {
  const ds = banXong(v).filter((x) => !matTep(x)); chon ??= v.id === ds.at(-1).id ? [v, ds[0]] : [ds[ds.findIndex((x) => x.id === v.id) + 1] ?? ds[1], v];
  const cac = chon.map((x) => theVideo(x, { preload: 'auto', 'aria-label': nhanBan(x) })); cac[0].muted = true; const j = chon[0].dai > chon[1].dai ? 0 : 1, dk = dieuKhien([cac[j], cac[1 - j]], chon[j].dai), d = $('#chieu');
  moHop({ id: v.id, video: cac, buoc: dk.buoc, batTat: dk.batTat }, el('div', { class: 'so-sanh' }, el('div', { class: 'so-dau' }, el('h2', { id: 'chieu-ten' }, 'So hai bản'), nut('Quay lại phim', () => moChieu(v.id, false)), nutHinh('dong', 'Đóng phòng chiếu', () => d.close())),
    el('div', { class: 'so-hai' }, chon.map((x, i) => el('div', {}, oChon(ds.map((y) => [y.id, `Bản ${y.ban ?? 1}, ${tenNet(y)}`]), x.id, (m) => { const y = layViec(m); soSanh(v, i ? [chon[0], y] : [y, chon[1]]); $$('.so-hai select')[i].focus(); }, { 'aria-label': i ? 'Bản bên phải' : 'Bản bên trái' }), cac[i], el('p', {}, [giay(x.dai), x.yeu_cau && `sửa: ${x.yeu_cau}`].filter(Boolean).join(', '))))), dk.o)); dk.nP.focus();
}

$('#chieu').addEventListener('close', () => { thaVideo(); CH = null; $('#chieu').replaceChildren(); });
$('#chieu').addEventListener('keydown', (e) => {
  if (!CH?.buoc || e.ctrlKey || e.metaKey || e.altKey || e.target.closest('#hop,textarea,select,input[type=text]')) return; const d = { ',': -1, '.': 1 }[e.key];
  if (d) { e.preventDefault(); CH.buoc(d); } else if (e.key === ' ' && !e.target.closest('button,label,summary,a,input:not([type=range])')) { e.preventDefault(); CH.batTat(); }
});
