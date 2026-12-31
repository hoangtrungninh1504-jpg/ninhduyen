// Trang Cover video: nạp video mẫu, xem số liệu mổ ra, sửa lời, chọn cách cover, gán vai, duyệt bản dựng, so phim với mẫu.
import { api } from './api.js';
import { $, $$, bao, baoGio, congTac, el, giay, hoi, ic, khoiTrong, lam, nang, nut, nutHinh, oChon, oDoan, phutGiay, so, truong } from './chung.js';
import { DANG, KHO, TT, dsBoiCanh, dsNhanVat, layViec, lenh, tiLe } from './trang_thai.js';
import { oModel } from './tuy_chon.js';
import { S } from './lam_phim.js';

export const TEN = 'Cover video';
let khung = null, ma = '', CV = null, DS = null, khoa = '', hen = null, lan = 0;
const NHAP = new Map();      // mã video -> lựa chọn và chữ đang sửa dở, còn nguyên khi sang trang khác
const N = () => NHAP.get(ma) ?? NHAP.set(ma, {}).get(ma);
const TA_CD = { noi_dung: 'Kể lại chuyện của mẫu bằng nhân vật của bạn', kich_ban: 'Giữ thứ tự nhịp, ai nói lúc nào, câu dài ngắn ra sao', edit: 'Giữ đúng giây cắt, cỡ cảnh, máy quay; chuyện thì mới', toan_bo: 'Gồm cả ba cách trên', viet_them: 'Claude thêm ý, thêm đoạn theo yêu cầu của bạn' };
const HUONG = { trai: 'chạy sang trái', phai: 'chạy sang phải', vao: 'tiến về máy', ra: 'xa dần máy' };

export function dung(k, m) { khung = k; ma = /^cv_[a-z0-9]{8}$/.test(m) ? m : ''; khoa = ''; CV = null; khung.append(el('div', { class: 'trang' }, el('div', { class: 'go cv-cho' }))); hoiMay(); }
export function roi() { khung = null; clearTimeout(hen); lan++; }
export function capNhat(loai) { if (loai === 'kho') { khoa = ''; hoiMay(); } }

async function hoiMay() {
  clearTimeout(hen); const l = ++lan, m = ma;
  try {
    const [ds, cv] = await Promise.all([api.cover(), m ? api.coverXem(m) : null]); if (!khung || l !== lan) return; DS = ds; CV = cv; ve();
  } catch (e) {
    if (!khung || l !== lan) return; if (e.ma === 404) { location.hash = '#cover'; return bao('Video này không còn nữa.', { xau: true }); }
    if (!DS) khung.replaceChildren(el('div', { class: 'trang' }, khoiTrong('hinh/nv-gio.webp', 'Chưa mở được trang này', e.message, nut('Thử lại', hoiMay, { kieu: 'chinh' }))));
  }
  if (khung && l === lan) hen = setTimeout(hoiMay, DS?.dang || CV?.dang ? 1000 : CV?.phim?.some((p) => DANG.has(p.trang_thai) || !p.diem) ? 2500 : 5000);
}
/** Gửi lệnh rồi hỏi lại ngay. */
const gui = (f, n) => lam(async () => { const r = await f(); await hoiMay(); return r ?? true; }, n);

function ve() {
  if (!ma) { const k = JSON.stringify([DS.ds, DS.cong_thuc, DS.cong_cu.phan, !!DS.dang]); if (k === khoa) return veTienDo(DS.dang); khoa = k; veDanhSach(); return veTienDo(DS.dang); }
  const { dang, buoc: _, ...x } = CV, k = JSON.stringify([x, DS.cong_cu.phan.map((p) => p.co)]); if (k !== khoa) { const cuon = scrollY; khoa = k; veChiTiet(); scrollTo(0, cuon); } veTienDo(dang);
}
function veTienDo(d) {
  const o = $('#cv-tien'); if (!o) return; o.hidden = !d; if (!d) return;
  $('p', o).textContent = `${d.buoc}${d.phan === null ? '' : `, ${Math.round(d.phan * 100)}%`}`; const t = $('.cv-thanh', o); t.className = `cv-thanh ${d.phan === null ? 'go' : 'thanh'}`; t.style.setProperty('--p', (d.phan ?? 0) * 100);
}
const oTien = () => el('div', { id: 'cv-tien', class: 'cv-tien', role: 'status', hidden: true }, el('p', {}), el('div', { class: 'cv-thanh go' }, el('i')), ma && nut('Dừng', (e) => gui(() => api.coverLenh(ma, 'dung'), e.currentTarget), { kieu: 'can-mang' }));

/* ── Danh sách ── */
function veDanhSach() {
  const thieu = DS.cong_cu.phan.filter((p) => !p.co);
  const the = (x) => el('a', { class: 'cv-the', href: `#cover/${x.ma}` }, el('span', { class: 'cv-anh vat' }, x.co_anh ? el('img', { src: api.uCoverCu(x.ma, 1), alt: '', loading: 'lazy' }) : ic('cover')), el('b', {}, x.ten), el('small', {}, [x.trang_thai === 'dang' ? x.buoc || 'Đang làm' : x.trang_thai === 'loi' ? 'Có lỗi, bấm để xem' : x.trang_thai === 'do_dang' ? 'Còn dở' : x.dai && phutGiay(x.dai), x.so_phim > 0 && `${x.so_phim} phim`, x.nguon === 'cong_thuc' && 'từ công thức', baoGio(x.tao_luc)].filter(Boolean).join(' · ')));
  khung.replaceChildren(el('div', { class: 'trang' }, el('div', { class: 'tren' }, el('h1', { tabindex: -1 }, 'Cover video'), nut('Thêm video mẫu', hoiThem, { kieu: 'chinh can-mang', hinh: 'them' })), oTien(),
    thieu.length > 0 && el('div', { class: 'viec-can cv-nhac' }, el('div', {}, el('b', {}, `Còn thiếu ${thieu.length} công cụ`), el('p', {}, `${thieu.map((p) => p.ten).join(', ')}. Chưa có thì app vẫn mổ được chỗ cắt, máy quay, màu, nhịp nhạc.`)), el('a', { class: 'nut', href: '#cai-dat/cover' }, 'Tải trong Cài đặt')),
    DS.ds.length ? el('div', { class: 'cv-ds' }, DS.ds.map(the)) : khoiTrong('hinh/nv-gio.webp', 'Chưa có video mẫu nào', 'Thêm một video. App tách ra từng cú máy, lời thoại, nhịp nhạc, rồi dựng phim mới bằng nhân vật trong kho của bạn.', nut('Thêm video mẫu', hoiThem, { kieu: 'chinh can-mang', hinh: 'them' })),
    DS.cong_thuc.length > 0 && el('section', { class: 'cv-muc' }, el('h2', {}, 'Công thức đã lưu'), el('ul', { class: 'cv-ct' }, DS.cong_thuc.map((c) => el('li', {}, el('div', {}, el('b', {}, c.ten), el('small', {}, `${c.so_cu} cú máy, ${giay(c.dai)}`)), nut('Dùng', (e) => dungCt(c, e.currentTarget), { kieu: 'can-mang' }), nutHinh('xoa', `Xóa công thức ${c.ten}`, () => hoi({ ten: 'Xóa công thức này?', than: [el('p', { class: 'mo' }, `“${c.ten}” sẽ mất hẳn. Phim đã làm từ nó vẫn còn.`)], nut: 'Xóa', xau: true, lam: async () => { await api.coverCongThuc(c.ma, 'xoa'); await hoiMay(); } }), {})))))));
}
const dungCt = (c, n) => lam(async () => { const r = await api.coverCongThuc(c.ma, 'dung'); location.hash = `#cover/${r.ma}`; }, n);
const oCua = (v, doi) => el('fieldset', { class: 'truong' }, el('legend', {}, 'Video này của ai?'), oDoan('cv-cua', [['toi', 'Của tôi hoặc được phép'], ['khac', 'Của người khác']], v, doi));
const TA_CUA = { toi: 'App giữ nguyên lời, và dùng lại được tiếng, nhạc gốc nếu bạn muốn.', khac: 'App chỉ học cách dựng: lời và tình tiết viết lại, không lấy nhân vật, nhạc, logo.', '': 'Chọn một ô để app biết được dùng gì trong video.' };
function hoiThem() {
  let cua = ''; const o = el('input', { type: 'file', accept: 'video/*,.mkv,.avi,.flv,.ts,.wmv', required: true, class: 'o' }), ta = el('p', { class: 'mo nho cach', role: 'status' }, TA_CUA['']), th = el('div', { class: 'thanh cach', hidden: true }, el('i'));
  hoi({ ten: 'Thêm video mẫu', than: [truong('Tệp video, tối đa 10 phút', o), oCua('', (m) => { cua = m; ta.textContent = TA_CUA[m]; }), ta, th], nut: 'Mổ video', lam: async () => {
    const tep = o.files[0]; if (!tep) throw new Error('Chọn một tệp video.'); if (!cua) throw new Error('Chọn video này của ai trước đã.'); if (tep.size > 2 ** 31) throw new Error('Video này nặng hơn 2 GB. Cắt ngắn hoặc giảm độ nét rồi thêm lại.');
    th.hidden = false; try { const r = await api.coverNhap(tep, cua, (p) => th.style.setProperty('--p', p * 100)); location.hash = `#cover/${r.ma}`; } finally { th.hidden = true; }
  } });
}

/* ── Một video ── */
function veChiTiet() {
  const x = CV, sl = x.so_lieu, ban = x.trang_thai === 'dang', video = x.nguon === 'video' && sl;
  khung.replaceChildren(el('div', { class: 'trang cv' }, el('div', { class: 'tren' }, el('a', { class: 'tron', href: '#cover', 'aria-label': 'Về danh sách video', title: 'Về danh sách video' }, ic('trai')), el('h1', { tabindex: -1 }, x.ten), nut('Đổi tên', hoiTen, { kieu: 'can-mang', hinh: 'but' }), nutHinh('xoa', 'Xóa video này', hoiXoa)), oTien(),
    x.loi && el('p', { class: 'loi-khoi', role: 'alert' }, x.loi), ['loi', 'do_dang'].includes(x.trang_thai) && x.nguon === 'video' && !(sl && x.loi_thoai) && el('div', { class: 'cach' }, nut('Làm tiếp', (e) => gui(() => api.coverLenh(ma, 'mo'), e.currentTarget), { kieu: 'chinh can-mang', hinh: 'lai' })),
    video && mucMau(x, sl), video && x.co_tieng && mucLoi(x, ban), sl && mucXem(x, ban), x.phan_tich && mucChon(x, ban), x.ban_dung && mucDung(x, ban), x.phim.length > 0 && mucPhim(x)));
}
function hoiTen() {
  let cua = CV.cua; const i = el('input', { class: 'o', type: 'text', maxlength: 70, value: CV.ten });
  hoi({ ten: 'Tên và chủ của video', than: [truong('Tên', i), CV.nguon === 'video' && oCua(cua, (m) => { cua = m; }), CV.nguon === 'video' && el('p', { class: 'mo nho cach' }, 'Đổi chủ video thì phải viết lại kịch bản.')], nut: 'Lưu', lam: async () => { await api.coverLenh(ma, 'ten', { ten: i.value, cua }); await hoiMay(); } });
}
const hoiXoa = () => hoi({ ten: 'Xóa video mẫu này?', than: [el('p', { class: 'mo' }, 'Video, ảnh và số liệu mổ ra sẽ mất hẳn. Phim đã làm vẫn còn trong Thư viện.')], nut: 'Xóa', xau: true, lam: async () => { await api.coverLenh(ma, 'xoa'); NHAP.delete(ma); location.hash = '#cover'; } });
const muc = (ten, ta, ...con) => el('section', { class: 'cv-muc' }, el('h2', {}, ten), ta && el('p', { class: 'mo' }, ta), con);

function mucMau(x, sl) {
  const v = el('video', { src: api.uCover(ma, 'xem.mp4'), controls: true, preload: 'metadata', playsInline: true }), trong = (c) => c.den > x.doan.tu + .04 && c.tu < x.doan.den - .04, tb = sl.dai / sl.cu.length;
  const n = el('ol', { class: 'cv-cuon' }, sl.cu.map((c) => el('li', { class: trong(c) ? '' : 'ngoai' }, el('button', { type: 'button', 'aria-label': `Cú ${c.so}, từ giây ${so(c.tu, 2)}, ${c.ten_may}`, onclick: () => { v.currentTime = c.tu + .02; } }, el('img', { src: api.uCoverCu(ma, c.so), alt: '', loading: 'lazy' }), el('b', {}, `${c.so}. ${so(c.den - c.tu, 2)} giây`), el('small', {}, c.ten_may)))));
  const dong = (ten, chu) => chu && el('li', {}, el('span', {}, ten), el('b', {}, chu)), tu = el('input', { class: 'o', type: 'number', min: 0, max: sl.dai, step: 'any', value: +x.doan.tu.toFixed(2) }), den = el('input', { class: 'o', type: 'number', min: 0, max: sl.dai, step: 'any', value: +x.doan.den.toFixed(2) });
  const chonDoan = (n) => gui(() => api.coverLenh(ma, 'doan', { tu: +tu.value, den: +den.value }), n), khop = sl.cu.find((c) => c.den > x.doan.den + .04);
  return muc('Video mẫu', '', el('div', { class: 'cv-mau' }, el('div', { class: 'cv-xem' }, v), el('ul', { class: 'cv-so' }, dong('Dài', giay(+sl.dai.toFixed(1))), dong('Cú máy', `${sl.cu.length}, trung bình ${so(tb, 1)} giây`), dong('Nhịp nhạc', sl.nhip?.tin >= .45 ? `${so(sl.nhip.nhip, 0)} nhịp mỗi phút` : x.co_tieng ? 'Không rõ' : ''), dong('Cắt theo nhạc', x.cat_theo_nhip !== null && `${Math.round(x.cat_theo_nhip * 100)}% số chỗ cắt`), dong('Tiếng nói', x.tieng ? DS.tieng[x.tieng] ?? x.tieng : x.co_tieng ? 'Chưa nghe' : 'Video không có tiếng'), el('li', {}, el('span', {}, 'Màu chính'), el('span', { class: 'cv-mau-ds' }, sl.mau.mau.map((m) => el('i', { style: { background: m } }))))),
  ), n, el('div', { class: 'cv-doan' }, truong('Cover từ giây', tu), truong('đến giây', den), nut('Chọn đoạn này', (e) => chonDoan(e.currentTarget), { kieu: 'can-mang' }), khop && nut('Sang đoạn sau', (e) => { const a = x.doan.den, sau = sl.cu.filter((c) => c.tu >= a - .05 && c.den <= a + DS.dai_nhat + .01).at(-1); tu.value = a; den.value = sau && sau.den - a >= 2 ? sau.den : Math.min(sl.dai, a + DS.dai_nhat); chonDoan(e.currentTarget); }, { kieu: 'can-mang' })), el('p', { class: 'mo nho cach' }, `Mỗi phim dài tối đa ${DS.dai_nhat} giây. Video dài thì làm từng đoạn, rồi ghép trong Thư viện.`));
}

function mucLoi(x, ban) {
  const co = x.loi_thoai; if (!co && ban) return null;
  if (!co && !DS.cong_cu.phan.find((p) => p.ma === 'nghe').co) return muc('Lời trong video', 'Chưa có công cụ nghe lời. Tải trong Cài đặt, hoặc tự gõ lời vào đây.', el('div', { class: 'nut-hang' }, el('a', { class: 'nut', href: '#cai-dat/cover' }, 'Mở Cài đặt'), nut('Tự gõ lời', () => { N().loi = { tieng: 'vi', cau: [{ tu: x.doan.tu, den: x.doan.tu + 2, chu: '' }] }; CV.loi_thoai = { tieng: 'vi', cau: [] }; veChiTiet(); })));
  if (!co) return muc('Lời trong video', 'Công cụ nghe lời đã có. Bấm để nghe.', nut('Nghe lời', (e) => gui(() => api.coverLenh(ma, 'mo'), e.currentTarget), { kieu: 'can-mang' }));
  const n = N().loi ??= structuredClone(co), ds = el('div', { class: 'cv-loi' }), luu = nut('Lưu lời', async (e) => { const ok = await gui(() => api.coverLenh(ma, 'loi', n), e.currentTarget); if (ok) { delete N().loi; bao('Đã lưu lời'); khoa = ''; hoiMay(); } }, { kieu: 'can-mang', hidden: JSON.stringify(n) === JSON.stringify(co) }), doi = () => { luu.hidden = JSON.stringify(n) === JSON.stringify(co); };
  const oSo = (l, k, nhan) => el('input', { class: 'o', type: 'number', step: '.05', min: 0, max: x.dai, value: l[k], 'aria-label': nhan, oninput: (e) => { l[k] = +e.target.value; doi(); } });
  const veDs = () => ds.replaceChildren(...n.cau.map((l, i) => el('div', { class: 'cv-cau' }, oSo(l, 'tu', `Câu ${i + 1} bắt đầu ở giây`), oSo(l, 'den', `Câu ${i + 1} hết ở giây`), el('input', { class: 'o', type: 'text', maxlength: 400, value: l.chu, 'aria-label': `Lời câu ${i + 1}`, oninput: (e) => { l.chu = e.target.value; doi(); } }), nutHinh('xoa', `Xóa câu ${i + 1}`, () => { n.cau.splice(i, 1); veDs(); doi(); }))), ...(n.cau.length ? [] : [el('p', { class: 'mo' }, 'Không nghe thấy lời nào trong video này.')]));
  const lt = [...new Set([n.tieng, ...Object.keys(DS.tieng)].filter(Boolean))].map((t) => [t, DS.tieng[t] ?? t]); veDs();
  return muc('Lời trong video', 'Máy nghe có thể sai tên riêng. Sửa lại cho đúng trước khi để Claude xem.', el('details', { open: n.cau.length <= 12 }, el('summary', {}, `${n.cau.length} câu`), el('div', { class: 'cv-cot mo nho', 'aria-hidden': 'true' }, el('span', {}, 'Từ giây'), el('span', {}, 'Đến giây'), el('span', {}, 'Lời')), ds), el('div', { class: 'cv-doan' }, truong('Thứ tiếng', oChon(n.tieng ? lt : [['', 'Chưa rõ'], ...lt], n.tieng ?? '', (v) => { n.tieng = v; doi(); })), nut('Thêm câu', () => { const c = n.cau.at(-1); n.cau.push({ tu: c ? c.den : x.doan.tu, den: Math.min(x.dai, (c ? c.den : x.doan.tu) + 2), chu: '' }); veDs(); doi(); $('.cv-cau:last-child input[type=text]', ds)?.focus(); }, { hinh: 'them' }), luu));
}

function mucXem(x, ban) {
  const p = x.phan_tich, nutXem = nut(p ? 'Để Claude xem lại' : 'Để Claude xem video', (e) => gui(() => api.coverLenh(ma, 'phan-tich', { model: S.model }), e.currentTarget), { kieu: `can-mang${p ? '' : ' chinh to'}`, disabled: ban, hinh: p ? 'lai' : 'y' });
  if (x.nguon !== 'video') return null;
  if (!p) return muc('Claude xem video', 'Claude xem ảnh từng cú máy cùng số liệu, rồi tả nội dung, kịch bản, cách dựng và gợi ý vai. Ảnh được gửi tới Claude qua tài khoản của bạn.', oModel(S.model, (m) => { S.model = m; }), el('div', { class: 'cach' }, nutXem));
  const TAB = [['nd', 'Nội dung'], ['kb', 'Kịch bản'], ['cd', 'Cách dựng'], ['cu', 'Từng cú']], than = el('div', { class: 'cv-tab' }), t = N().tab ?? 'nd';
  const cu = el('ol', { class: 'cv-tung' }, p.cu.map((c) => el('li', {}, el('img', { src: api.uCoverCu(ma, x.so_lieu.cu.filter((k) => k.den > x.doan.tu + .07 && k.tu < x.doan.den - .07)[c.so - 1]?.so ?? c.so), alt: '', loading: 'lazy' }), el('div', {}, el('b', {}, `${c.so}. ${DS.co[c.co]}${HUONG[c.huong] ? `, ${HUONG[c.huong]}` : ''}`), el('p', {}, c.ke), el('small', {}, `${c.may}${c.chu ? `. Chữ trên hình: “${c.chu}”` : ''}`)))));
  const ND = { nd: () => [el('p', {}, p.tom_tat), el('p', { class: 'mo' }, [p.the_loai, p.khong_khi].filter(Boolean).join('. '))], kb: () => el('ol', { class: 'cv-kb' }, p.kich_ban.map((k) => el('li', {}, el('b', {}, `${so(k.tu)} đến ${so(k.den)} giây`), el('span', {}, k.y)))), cd: () => el('p', {}, p.cach_dung), cu: () => cu };
  const mo = (m) => { N().tab = m; than.replaceChildren(...[ND[m]()].flat()); }; mo(t);
  return muc('Claude thấy gì trong video', '', oDoan('cv-tab', TAB, t, mo), than, el('div', { class: 'cach' }, nutXem));
}

function mucChon(x, ban) {
  const p = x.phan_tich, c = N().chon ??= { che_do: x.chon?.che_do ?? ['toan_bo'], vai: { ...x.chon?.vai }, noi: { ...x.chon?.noi }, tieng: x.chon?.tieng ?? x.tieng ?? 'vi', them: x.chon?.them ?? 0, yeu_cau: x.chon?.yeu_cau ?? '', tieng_goc: x.chon?.tieng_goc ?? false, nhac_goc: x.chon?.nhac_goc ?? false, phu_de: x.chon?.phu_de ?? false, chat_luong: x.chon?.chat_luong ?? 'nhap', hieu_ung: x.chon?.hieu_ung ?? 'vua', ti_le: x.chon?.ti_le ?? tiLeMau() };
  for (const v of p.vai) if (c.vai[v.ma] === undefined) c.vai[v.ma] = v.goi_y; for (const n of p.noi) if (c.noi[n.ma] === undefined) c.noi[n.ma] = n.goi_y;
  const nv = dsNhanVat(), bc = dsBoiCanh(), hinh = (m) => nv.find((n) => n.ma === m)?.hinh, cua = x.cua === 'toi' && x.nguon === 'video';
  const cd = el('fieldset', { class: 'cv-cd' }, el('legend', { class: 'an' }, 'Cách cover, chọn được nhiều'), Object.entries(DS.che_do).filter(([m]) => x.nguon === 'video' || ['edit', 'viet_them'].includes(m)).map(([m, t]) => el('label', { class: 'cv-o' }, el('input', { type: 'checkbox', value: m, checked: c.che_do.includes(m), onchange: (e) => { c.che_do = e.target.checked ? [...new Set([...c.che_do, m])] : c.che_do.filter((y) => y !== m && !(y === 'toan_bo' && m !== 'viet_them')); if (m === 'toan_bo' && !e.target.checked) c.che_do = c.che_do.filter((y) => y === 'viet_them'); for (const o of $$('input', cd)) o.checked = c.che_do.includes(o.value) || (c.che_do.includes('toan_bo') && o.value !== 'viet_them'); veThem(); } }), el('span', {}, el('b', {}, t), el('small', {}, TA_CD[m])))));
  for (const o of $$('input', cd)) if (c.che_do.includes('toan_bo') && o.value !== 'viet_them') o.checked = true;
  const them = el('div', { class: 'cv-them' }); const veThem = () => them.replaceChildren(...(c.che_do.includes('viet_them') ? [truong('Nối dài thêm mấy giây', el('input', { class: 'o', type: 'number', min: 0, max: 20, step: 1, value: c.them, oninput: (e) => { c.them = +e.target.value; } }))] : [])); veThem();
  const vai = p.vai.map((v) => { const a = el('span', { class: 'cv-mat' }), dat = () => a.replaceChildren(...(hinh(c.vai[v.ma]) ? [el('img', { src: hinh(c.vai[v.ma]), alt: '' })] : [])); dat(); return el('li', {}, el('div', {}, el('b', {}, v.ten), el('small', {}, v.ta)), a, oChon([['', 'Bỏ vai này'], ...nv.map((n) => [n.ma, n.ten])], c.vai[v.ma] ?? '', (m) => { c.vai[v.ma] = m; dat(); }, { 'aria-label': `Nhân vật đóng vai ${v.ten}` })); });
  const noi = p.noi.map((v) => el('li', {}, el('div', {}, el('b', {}, v.ten), el('small', {}, v.ta)), oChon(bc.map((n) => [n.ma, n.ten]), c.noi[v.ma] ?? 'rung', (m) => { c.noi[v.ma] = m; }, { 'aria-label': `Bối cảnh thay cho ${v.ten}` })));
  const coDoc = DS.cong_cu.phan.find((q) => q.ma === 'doc').co, taTieng = el('p', { class: 'mo nho' }), datTieng = () => { taTieng.textContent = c.tieng === 'vi' && TT.giong?.co ? 'Mỗi nhân vật có giọng tiếng Việt riêng của app.' : !DS.doc_duoc.includes(c.tieng) ? 'App chưa có giọng đọc thứ tiếng này, nhân vật chỉ mấp máy miệng.' : coDoc ? 'Tiếng nói do máy tạo. Khi đăng phim, hãy ghi rõ điều đó.' : 'Chưa có giọng đọc. Tải phần Giọng đọc 31 thứ tiếng trong Cài đặt.'; }; datTieng();
  const viet = nut(x.ban_dung ? 'Viết lại kịch bản' : 'Viết kịch bản', (e) => gui(async () => { await api.coverLenh(ma, 'viet', { ...c, model: S.model }); delete N().bd; }, e.currentTarget), { kieu: `can-mang${x.ban_dung ? '' : ' chinh to'}`, disabled: ban, hinh: x.ban_dung ? 'lai' : 'y' });
  return muc('Cover thế nào', cua ? 'Video của bạn: lời được giữ nguyên khi cover kịch bản.' : x.nguon === 'video' ? 'Video của người khác: Claude viết lại lời và tình tiết, không dùng tiếng, nhạc, logo của mẫu.' : 'Bảng dựng lấy từ công thức. Kể câu chuyện mới ở ô yêu cầu.', cd, them,
    truong('Yêu cầu thêm cho Claude', el('textarea', { class: 'o', maxlength: 1500, value: c.yeu_cau, placeholder: 'Ví dụ: đổi cái kết thành làm hòa, thêm một câu đùa ở giữa', oninput: (e) => { c.yeu_cau = e.target.value; } })),
    el('div', { class: 'cv-hai' }, el('div', {}, el('h3', {}, 'Ai đóng vai nào'), el('ul', { class: 'cv-vai' }, vai)), el('div', {}, el('h3', {}, 'Diễn ra ở đâu'), el('ul', { class: 'cv-vai noi' }, noi))),
    el('div', { class: 'cv-doan' }, truong('Nhân vật nói', oChon(Object.entries(DS.tieng), c.tieng, (m) => { c.tieng = m; datTieng(); })), truong('Khung hình', oChon(Object.entries(KHO.ti_le).map(([m, t]) => [m, t.ten]), c.ti_le, (m) => { c.ti_le = m; })), truong('Độ nét', oChon(Object.entries(KHO.chat_luong).map(([m, t]) => [m, t.ten]), c.chat_luong, (m) => { c.chat_luong = m; })), truong('Hiệu ứng', oChon(Object.entries(KHO.hieu_ung).map(([m, t]) => [m, t.ten]), c.hieu_ung, (m) => { c.hieu_ung = m; }))), taTieng,
    cua && x.loi_thoai?.cau.length > 0 && congTac('Dùng tiếng nói trong video gốc', 'Khi giữ nguyên lời và thứ tiếng của video', c.tieng_goc, (v) => { c.tieng_goc = v; }), cua && x.co_nhac && congTac('Dùng nhạc của video gốc', 'Nhạc đã tách khỏi giọng, cất vào Kho tài nguyên', c.nhac_goc, (v) => { c.nhac_goc = v; }), congTac('In phụ đề lên phim', '', c.phu_de, (v) => { c.phu_de = v; }), el('div', { class: 'cach' }, viet));
}
/** Khung phim theo dáng video mẫu. */
const tiLeMau = () => { const v = $('.cv-xem video'), r = v?.videoWidth ? v.videoWidth / v.videoHeight : 16 / 9; return r < .8 ? 'doc' : r < 1.25 ? 'vuong' : 'ngang'; };

function mucDung(x, ban) {
  const goc = x.ban_dung, b = N().bd ??= structuredClone(goc), ten = Object.fromEntries(dsNhanVat({ caAn: true }).map((n) => [n.ma, n.ten])), nv = [...new Set(Object.values(x.chon.vai))], bc = [...new Set(Object.values(x.chon.noi))], tenBc = Object.fromEntries(dsBoiCanh({ caAn: true }).map((n) => [n.ma, n.ten]));
  const khac = () => JSON.stringify(b) !== JSON.stringify(goc), nutLam = nut('Làm phim', () => lamPhim(), { kieu: 'chinh to can-mang', disabled: ban, hinh: 'phim' }), nhac = el('p', { class: 'mo nho' }), doi = () => { nhac.textContent = khac() ? 'Có chỗ vừa sửa, app lưu khi bạn bấm Làm phim.' : 'App lập bảng phân cảnh có hình trước, bạn duyệt rồi mới vẽ cả phim.'; };
  const lamPhim = () => gui(async () => { if (khac()) await api.coverLenh(ma, 'ban-dung', b); delete N().bd; await api.coverLenh(ma, 'lam'); }, nutLam);
  const cu = b.cu.map((c, i) => el('li', {}, el('div', { class: 'cv-cu-dau' }, el('b', {}, `Cú ${i + 1}`), el('span', { class: 'mo nho' }, `${so(c.tu, 2)} đến ${so(c.den, 2)} giây`)), el('textarea', { class: 'o', maxlength: 240, value: c.ke, 'aria-label': `Cú ${i + 1}: chuyện xảy ra`, oninput: (e) => { c.ke = e.target.value; doi(); } }), el('div', { class: 'cv-ba' }, oChon(Object.entries(DS.co), c.co, (v) => { c.co = v; doi(); }, { 'aria-label': `Cú ${i + 1}: cỡ cảnh` }), oChon(Object.entries(DS.kieu), c.kieu, (v) => { c.kieu = v; doi(); }, { 'aria-label': `Cú ${i + 1}: máy quay` }), oChon(bc.map((m) => [m, tenBc[m] ?? m]), c.noi, (v) => { c.noi = v; doi(); }, { 'aria-label': `Cú ${i + 1}: bối cảnh` })), el('small', { class: 'mo' }, `${c.nv.map((m) => ten[m] ?? m).join(', ')}${c.chu ? `. Chữ trên hình: “${c.chu}”` : ''}`)));
  const loi = el('div', { class: 'cv-loi' }), veLoi = () => loi.replaceChildren(...b.loi.map((l, i) => el('div', { class: 'cv-cau kb' }, el('span', { class: 'mo nho' }, `${so(l.tu, 1)} giây`), oChon(nv.map((m) => [m, ten[m] ?? m]), l.ai, (v) => { l.ai = v; doi(); }, { 'aria-label': `Ai nói câu ${i + 1}` }), el('input', { class: 'o', type: 'text', maxlength: 300, value: l.chu, 'aria-label': `Câu ${i + 1}`, oninput: (e) => { l.chu = e.target.value; doi(); } }), nutHinh('xoa', `Xóa câu ${i + 1}`, () => { b.loi.splice(i, 1); veLoi(); doi(); })))); veLoi(); doi();
  return muc('Kịch bản và bảng phân cảnh', '', truong('Tên phim', el('input', { class: 'o', type: 'text', maxlength: 70, value: b.ten, oninput: (e) => { b.ten = e.target.value; doi(); } })), truong('Chuyện phim', el('textarea', { class: 'o', maxlength: 700, value: b.tom_tat, oninput: (e) => { b.tom_tat = e.target.value; doi(); } })),
    goc.bo_cau && el('p', { class: 'loi-khoi' }, `Đã bỏ ${goc.bo_cau} câu vì còn giống lời của video người khác.`), b.loi.length > 0 && el('div', {}, el('h3', {}, 'Lời thoại'), loi), el('h3', {}, `${b.cu.length} cú máy, ${giay(b.dai)}`), el('ol', { class: 'cv-bang' }, cu), nhac, el('div', { class: 'nut-hang' }, nutLam, nut('Lưu công thức', luuCt, { kieu: 'can-mang' })));
}
const luuCt = () => { const i = el('input', { class: 'o', type: 'text', maxlength: 60, value: CV.ten }); hoi({ ten: 'Lưu công thức', than: [el('p', { class: 'mo' }, 'Giữ lại số cú, giây cắt, cỡ cảnh, máy quay, vai và nơi để làm phim khác. Không giữ lời hay hình của video mẫu.'), truong('Tên công thức', i)], nut: 'Lưu', lam: async () => { await api.coverLenh(ma, 'cong-thuc', { ten: i.value }); bao('Đã lưu công thức. Xem ở trang Cover video.'); } }); };

/* ── Phim đã làm, bảng điểm ── */
function mucPhim(x) {
  const TEN_TT = { cho: 'Đang chờ tới lượt', claude: 'Claude đang viết cảnh', render: 'Đang dựng', duyet: 'Chờ bạn duyệt phân cảnh', xong: 'Đã xong', loi: 'Có lỗi', huy: 'Đã hủy', gian_doan: 'Còn dở' };
  return muc('Phim đã làm', '', [...x.phim].reverse().map((p) => {
    const d = p.diem, ds = d?.muc.flatMap((m) => m.lech) ?? [], v = layViec(p.id), xong = p.trang_thai === 'xong';
    return el('article', { class: 'cv-phim' }, el('div', { class: 'cv-phim-dau' }, el('div', {}, el('b', {}, p.ten), el('small', {}, p.trang_thai ? TEN_TT[p.trang_thai] ?? '' : 'Không còn trong Thư viện')), p.id && el('a', { class: 'nut', href: p.trang_thai === 'duyet' ? `#phan-canh/${p.id}` : xong ? '#thu-vien' : `#dang-ve/${p.id}` }, p.trang_thai === 'duyet' ? 'Duyệt phân cảnh' : xong ? 'Mở Thư viện' : 'Xem tiến độ'), xong && x.nguon === 'video' && nut('Chiếu cạnh mẫu', () => chieuDoi(x, p, v), { hinh: 'canh' })),
      p.nhac?.length > 0 && el('p', { class: 'loi-khoi' }, p.nhac.join(' ')), p.may_doc && el('p', { class: 'mo nho' }, 'Tiếng nói trong phim do máy tạo. Ghi rõ điều đó khi đăng.'),
      d && el('div', { class: 'cv-diem' }, el('p', { class: 'cv-so-diem' }, el('b', {}, String(d.diem)), el('span', {}, d.giai_doan === 'phim' ? 'điểm giống mẫu, đo trên phim đã vẽ' : 'điểm giống bản dựng, chấm trên phân cảnh')), el('ul', {}, d.muc.map((m) => el('li', { class: m.lech.length ? 'thieu' : '' }, ic(m.lech.length ? 'canh_bao' : 'v'), el('span', {}, m.ten), el('b', {}, `${m.dat}/${m.tong}`), m.ghi && el('small', { class: 'mo' }, m.ghi)))),
        d.chua_do && el('p', { class: 'loi-khoi' }, 'Chưa đo được hình của phim đã vẽ, điểm này tính từ phân cảnh.'), p.sua_lan > 0 && el('p', { class: 'mo nho' }, `App đã nhờ Claude tự sửa ${p.sua_lan} lần.`), ds.length > 0 && el('details', { open: ds.length <= 4 }, el('summary', {}, `${ds.length} chỗ còn lệch`), el('ul', { class: 'cv-lech' }, ds.map((l) => el('li', {}, l.chu)))), ds.length > 0 && ['xong', 'duyet'].includes(p.trang_thai) && nut('Nhờ Claude sửa các chỗ lệch', (e) => gui(() => lenh(() => api.coverLenh(ma, 'sua-lech', { id: p.id })), e.currentTarget), { kieu: 'can-mang', hinh: 'lai' })));
  }), x.nguon === 'video' && mucDongTac(x));
}
/** Hai phim chạy cùng lúc, cùng một nút; phim mẫu bắt đầu từ đầu đoạn đã chọn. */
function chieuDoi(x, p, v) {
  const a = el('video', { src: api.uCover(ma, 'xem.mp4'), preload: 'auto', playsInline: true, muted: true }), b = el('video', { src: api.uPhim(v ?? { id: p.id }), preload: 'auto', playsInline: true }), dau = v?.mo_dau_s ?? 0, dai = p.doan.den - p.doan.tu, k = el('input', { type: 'range', min: 0, max: dai, step: 1 / 24, value: 0, 'aria-label': 'Giây đang chiếu' }), chu = el('output', {}, '0 giây'); let chay = false, nhip = 0;
  const dat = (t) => { a.currentTime = p.doan.tu + t; b.currentTime = dau + t; }, veGiay = () => { const t = Math.max(0, b.currentTime - dau); k.value = t; k.style.setProperty('--p', t / dai * 100); chu.textContent = giay(+t.toFixed(1)); };
  const dung = () => { chay = false; a.pause(); b.pause(); cancelAnimationFrame(nhip); n.textContent = 'Phát'; }, buoc = () => { if (!chay) return; if (!n.isConnected || b.currentTime - dau >= dai - .03 || b.ended) { veGiay(); return dung(); } if (Math.abs(a.currentTime - p.doan.tu - (b.currentTime - dau)) > .12) a.currentTime = p.doan.tu + b.currentTime - dau; veGiay(); nhip = requestAnimationFrame(buoc); };
  const n = nut('Phát', async () => { if (chay) return dung(); if (b.currentTime - dau >= dai - .1) dat(0); try { await Promise.all([a.play(), b.play()]); } catch { return bao('Trình duyệt chưa phát được. Bấm lại lần nữa.', { xau: true }); } chay = true; n.textContent = 'Dừng'; buoc(); }, { kieu: 'chinh' });
  k.oninput = () => { dung(); dat(+k.value); chu.textContent = giay(+(+k.value).toFixed(1)); k.style.setProperty('--p', k.value / dai * 100); }; const r = tiLe(v), tieng = oDoan('cv-tieng', [['b', 'Tiếng phim mới'], ['a', 'Tiếng mẫu']], 'b', (m) => { a.muted = m !== 'a'; b.muted = m === 'a'; });
  const h = hoi({ ten: 'Mẫu và phim mới', than: [el('div', { class: `cv-doi${r < 1 ? ' hep' : ''}` }, el('figure', {}, a, el('figcaption', {}, 'Video mẫu')), el('figure', {}, b, el('figcaption', {}, p.ten))), el('div', { class: 'cv-dk' }, n, k, chu), tieng], dong: 'Đóng' }); h.classList.add('cv-rong'); h.addEventListener('close', () => { dung(); a.removeAttribute('src'); b.removeAttribute('src'); a.load(); b.load(); h.classList.remove('cv-rong'); }, { once: true });
  b.addEventListener('loadedmetadata', () => dat(0), { once: true });
}
function mucDongTac(x) {
  const co = DS.cong_cu.phan.find((p) => p.ma === 'dong_tac').co;
  return el('details', { class: 'cv-dt' }, el('summary', {}, 'Bắt chuyển động người trong video'), el('p', { class: 'mo' }, 'Xuất dáng người trong đoạn đã chọn thành tệp động tác 33 khớp, để dùng cho nhân vật có tay chân.'), x.dong_tac && (x.dong_tac.length ? el('ul', { class: 'cv-ct' }, x.dong_tac.map((n, i) => el('li', {}, el('div', {}, el('b', {}, `Người ${i + 1}`), el('small', {}, `Giây ${so(n.tu)} đến ${so(n.den)}, thấy rõ ${Math.round(n.tin * 100)}%`)), el('a', { class: 'nut', href: api.uCover(ma, n.tep), download: '' }, ic('xuat'), 'Lưu tệp')))) : el('p', {}, 'Không thấy người nào đủ rõ trong đoạn này.')), co ? nut(x.dong_tac ? 'Bắt lại' : 'Bắt chuyển động', (e) => gui(() => api.coverLenh(ma, 'dong-tac'), e.currentTarget), { kieu: 'can-mang' }) : el('a', { class: 'nut', href: '#cai-dat/cover' }, 'Tải công cụ này trong Cài đặt'));
}

/* ── Ô trong Cài đặt: tải công cụ riêng một lần ── */
export function phanCongCu() {
  const o = el('section', { id: 'cd-cover' }, el('h2', {}, 'Công cụ Cover video')), than = el('div', {}, el('div', { class: 'go' })); o.append(than); let k = '';
  const buoc = async () => {
    let c; try { c = (await api.cover()).cong_cu; } catch { /* mất kết nối: lượt sau hỏi lại */ }
    if (c) { const nay = JSON.stringify([c.phan, !!c.dang, c.loi]); if (nay !== k) { k = nay; ve(c); } const d = c.dang, t = $('.cv-tai', than); if (d && t) { $('p', t).textContent = `${d.buoc}, ${nang(d.da)} trên ${nang(d.tong)}`; $('.thanh', t).style.setProperty('--p', d.phan * 100); } }
    if (o.isConnected) setTimeout(buoc, c?.dang ? 1000 : 5000);
  };
  const goi = (viec, phan) => (e) => lam(async () => { await api.coverCongCu(viec, phan); k = ''; await buoc1(); }, e.currentTarget), buoc1 = async () => { ve((await api.cover()).cong_cu); };
  const ve = (c) => than.replaceChildren(...[el('p', { class: 'mo' }, c.dung_duoc ? 'Tải riêng một lần. Mạng đứt thì bấm Tải lại, app tải tiếp từ chỗ dở. Mọi công cụ chạy trên máy bạn, không gửi video đi đâu.' : 'Phần này chỉ có cho Windows và Linux 64-bit.'), c.loi && !c.dang && el('p', { class: 'loi-khoi', role: 'alert' }, c.loi),
    c.dang && el('div', { class: 'cv-tai' }, el('p', { role: 'status' }, c.dang.buoc), el('div', { class: 'thanh' }, el('i')), nut('Dừng tải', goi('dung'), { kieu: 'can-mang' })), el('ul', {}, c.phan.map((p) => el('li', { class: p.co ? '' : 'nhe' }, ic(p.co ? 'v' : 'xuat'), el('div', { class: 'cv-pt' }, el('b', {}, p.ten), el('small', { class: 'mo' }, p.ta)), p.co ? el('span', {}, 'Đã có') : !c.dang && c.dung_duoc ? nut(`Tải ${nang(p.nang)}`, goi('tai', [p.ma]), { kieu: 'can-mang' }) : el('span', {}, nang(p.nang))))), c.con > 0 && !c.dang && c.dung_duoc && c.phan.filter((p) => !p.co).length > 1 && nut(`${c.loi ? 'Tải lại' : 'Tải tất cả'}, ${nang(c.con)}`, goi('tai'), { kieu: 'chinh can-mang' })].filter(Boolean));
  setTimeout(() => { buoc(); if (location.hash === '#cai-dat/cover') o.scrollIntoView({ block: 'start' }); }); return o;
}
