// Trang Làm phim: bên trái kể chuyện và chọn yếu tố, bên phải bảng "Phim này sẽ có" luôn hiện đủ mọi thứ, dưới là cảnh mẫu và phim đã làm. Mọi lựa chọn tự lưu nháp trên trình duyệt.
import { api } from './api.js';
import { $, $$, NETNEN, bao, baoLoi, baoGio, boDau, congTac, daiPhim, dangNghe, docTo, el, giay, hoi, ic, icPhat, itDong, keo, lam, lau, nang, nho, nut, nutHinh, nutNghe, oChon, oDoan, sangWav, tatNghe, truong } from './chung.js';
import { KHO, TT, baBuoc, conThieu, dangLam, dsAm, dsBoiCanh, dsNhanVat, layBC, layNV, lenh, monNgan, nganNV, nhomPhim, phimXong, taiKho, tenNet, tenPhim, giayThoai, gioiHan as gioiHanChung, laDai, uocPhim, uocVe, uocViet, HINH_DU, chuCai } from './trang_thai.js';
import { TIM, cachLogo, oAmKho, oLogo, oModel, oTaiNguyen, oThe, oTim } from './tuy_chon.js';
import { moChieu } from './phong_chieu.js';
import { MO, hoiLoiTat, nhoKe, thoiChao } from './mo_app.js';
import { lamBuoc } from './cai_dat.js';
import { NHOM, hinhDT, layDT } from './dong_tac.js';
import { moXuong } from './xuong.js';
import { moNan } from './nan.js';

export const TEN = 'Làm phim';
const CAU_MAU = 'Đã điền chuyện mẫu. Bấm Làm phim để bắt đầu.';
const TRANG = () => ({ ke: '', nv: [], bc: [], tn: [], thoai: [], ngon_ngu: 'vi', giong: true, tu_dong: true, phu_de: true, am: [], ti_le: 'ngang', dai: 15, chat_luong: 'nhap', hieu_ung: 'vua', kieu_quay: 'tu_dong', chuyen_canh: 'tu_chon', model: 'tu_dong', duyet: false, mau: null });
/* nv: [{ ten, cuoi }]; bc: [mã nơi mở phim, nơi tiếp...]; thoai: [{ ai, loi, wav, tep, cu }], cu: { tu_phim, tep } là giọng thu nằm sẵn trong phim cũ. Phần tính cách làm phim (khung, nét, model...) giữ lại cho phim sau. */
/* mau: { ke, ma: [mã nhân vật, bối cảnh], dai, dai_cu } là những thứ do cảnh mẫu điền sẵn, chưa ai đụng tới; dai_cu là độ dài trước khi lấy mẫu. */
const NHAP = nho.doc('nhap'), nhapCu = !!NHAP && !('mau' in NHAP); // bản nháp của bản app chưa biết ghi mau
export const S = Object.assign(TRANG(), NHAP ?? {});
const GIU = ['ngon_ngu', 'giong', 'tu_dong', 'phu_de', 'ti_le', 'dai', 'chat_luong', 'hieu_ung', 'kieu_quay', 'chuyen_canh', 'model', 'duyet'];

/** Mức nhập của phim dài S.dai: phim càng dài càng nhận nhiều câu thoại, nhiều chữ. Bảng mức do máy chủ đưa. */
function gioiHan(dai) { const g = gioiHanChung(dai), m = g.muc?.find(([d]) => dai <= d) ?? g.muc?.at(-1); return m ? { ...g, thoai: m[1], ke: m[2] } : g; }
const keNhieuNhat = () => Math.max(...(KHO.gioi_han.dai.muc ?? [[0, 0, KHO.gioi_han.dai.ke]]).map((m) => m[2]));
/** Một đoạn vài trăm nghìn chữ không xuống dòng làm trình duyệt ngắt dòng mất gần nửa giây mỗi phím; kiểu ngắt này nhanh gấp sáu, nhìn như cũ. */
const capO = (o) => { o.style.whiteSpace = o.value.length > 20000 ? 'break-spaces' : ''; };
let hLuu, chuaGhi = false;
/** Bản để cất vào trình duyệt: giọng thu quá nặng nên chỉ nhớ là câu đó từng có giọng. */
const gon = ({ thoai, ...r }) => ({ ...r, thoai: thoai.map(({ ai, loi, tung, wav, cu }) => ({ ai, loi, cu, tung: tung || !!wav })) });
const ghiNhap = () => { clearTimeout(hLuu); chuaGhi = false; const khong = !nho.ghi('nhap', gon(S)); const o = $('#da-luu'); if (o) o.textContent = khong ? '' : 'Đã lưu nháp'; if (S.ke.length < 6000) nhoKe(S.ke); };   // máy chủ chỉ giữ hộ lời kể ngắn
export const luu = () => { clearTimeout(hLuu); chuaGhi = true; const o = $('#da-luu'); if (o) o.textContent = ''; hLuu = setTimeout(ghiNhap, 500); };
addEventListener('pagehide', () => { if (chuaGhi) ghiNhap(); });
// App mở ở hai cửa sổ: cửa sổ kia vừa lưu thì lấy theo, để không ghi đè chuyện mới bằng chuyện cũ. Giọng thu đã gắn ở đây vẫn giữ.
addEventListener('storage', (e) => { if (e.key !== 'ntv-nhap' || chuaGhi || !KHO) return; const m = nho.doc('nhap'); if (!m) return; const cu = S.thoai; Object.assign(S, m); S.thoai = S.thoai.map((c) => (c.tung && cu.find((x) => x.wav && x.ai === c.ai && x.loi === c.loi)) || c); don(); capForm(); });

/** Bỏ những món không còn trong kho, để bản nháp cũ không làm hỏng yêu cầu. */
function don() {
  const nv = new Map(dsNhanVat({ caAn: true }).map((x) => [x.ma, x])), bc = new Set(dsBoiCanh({ caAn: true }).map((x) => x.ma)), am = new Set(dsAm().map((x) => x.ma)), tn = new Set([...monNgan('do_vat'), ...monNgan('hinh_anh'), ...monNgan('dong_tac')].map((x) => x.ma));
  S.nv = S.nv.filter((n) => nv.has(n.ten)).map((n) => ({ ten: n.ten, cuoi: n.cuoi && nv.has(n.cuoi) ? n.cuoi : null })).slice(0, KHO.gioi_han.dai.nhan_vat);
  S.bc = S.bc.filter((m) => bc.has(m)).slice(0, KHO.gioi_han.dai.boi_canh); S.am = S.am.filter((m) => am.has(m)); S.tn = S.tn.filter((m) => tn.has(m));
  const co = (k, b) => { if (b && !Object.hasOwn(b, S[k])) S[k] = Object.keys(b)[0]; };
  co('chat_luong', KHO.chat_luong); co('ti_le', KHO.ti_le); co('kieu_quay', KHO.kieu_quay); co('chuyen_canh', KHO.chuyen_canh); co('model', KHO.model); if (!KHO.hieu_ung[S.hieu_ung]) S.hieu_ung = 'vua'; if (S.ngon_ngu !== 'en') S.ngon_ngu = 'vi';
  const { min, max } = KHO.dai; S.dai = Math.min(max, Math.max(min, Math.round(S.dai) || 15));
}
const nhieuBC = () => gioiHan(S.dai).boi_canh, nhieuNV = () => gioiHan(S.dai).dien_vien, nhieuXe = () => gioiHan(S.dai).nhan_vat;
/** Câu báo khi không mời thêm được nhân vật x; còn chỗ thì rỗng. Nhân vật đi xe nặng máy hơn nên ít hơn diễn viên. */
const hetCho = (x) => (S.nv.length >= nhieuNV() ? `Mỗi phim tối đa ${nhieuNV()} nhân vật.` : !x.dv && S.nv.filter((n) => !layNV(n.ten).dv).length >= nhieuXe() ? `Phim này tối đa ${nhieuXe()} nhân vật đi xe để máy vẽ nổi.` : '');
const trongPhim = () => S.nv.flatMap((n) => [n.ten, n.cuoi]).filter(Boolean);

/** Lời kể lần trước máy chủ còn giữ: chỉ dùng khi trình duyệt này chưa có gì. */
export function nhanKe(ke) { if (S.ke || S.nv.length || S.thoai.length) return; S.ke = ke; if ($('#loi-ke')) capForm(); }

/* Thay biểu mẫu thì không hỏi, nhưng luôn lấy lại được: truoc giữ nguyên bài người dùng tự làm, kể cả giọng thu đã gắn; dauDien nhận ra biểu mẫu còn y như lúc điền. Tải lại trang vẫn còn cả hai. */
let [truoc, dauDien] = nho.doc('nhap-truoc') ?? [null, ''];
const ghiTruoc = () => nho.ghi('nhap-truoc', truoc && [gon(truoc), dauDien]);
const dauBai = () => JSON.stringify([S.ke.trim(), S.nv, S.bc, S.tn, S.am, S.thoai.map((c) => [c.ai, c.loi, c.tep, c.cu])]), RONG = JSON.stringify(['', [], [], [], [], []]);
const veHoanTac = () => { const o = $('#lay-lai'); if (o) o.hidden = !truoc; };
function hoanTac() { if (!truoc) return; Object.assign(S, truoc); truoc = null; dauDien = ''; don(); ghiNhap(); ghiTruoc(); veHoanTac(); if ($('#loi-ke')) { capForm(); $('#loi-ke').focus(); } else location.hash = '#lam-phim'; docTo('Đã trả lại bài trước'); }

/** Độ dài của chính người dùng: cảnh mẫu đặt số khác mà chưa ai đổi lại thì lấy số trước khi lấy mẫu. */
const daiRieng = () => (S.mau?.dai_cu && S.dai === S.mau.dai ? S.mau.dai_cu : S.dai);

/** Điền biểu mẫu từ cảnh mẫu hay phim cũ. Bài đang làm dở được cất lại, có nút Hoàn tác. cau: câu báo khi không thay mất gì. */
export function dienForm(v, { hoiTruoc = true, cau = '', goiY = false } = {}) {
  if (v.cat_dai) { const { cat_dai: id, ...r } = v; return void lam(async () => { const k = await api.kichBan(id); dienForm({ ...r, ke: k.prompt ?? r.ke, thoai: thoaiCu(id, k.loi_thoai) }, { hoiTruoc, cau, goiY }); }); } // lời kể rất dài: danh sách phim chỉ có đoạn đầu, lấy bản đủ trước
  const bai = dauBai(), do_ = hoiTruoc && bai !== RONG && bai !== dauDien;
  if (do_) truoc = structuredClone(S);
  const daiCu = daiRieng(); Object.assign(S, { nv: [], bc: [], tn: [], thoai: [], am: [], mau: null }, v); if (S.mau) S.mau = { ...S.mau, dai: S.dai, dai_cu: daiCu }; don(); ghiNhap();
  if ($('#loi-ke')) { capForm(); const o = $('#loi-ke'); scrollTo({ top: 0, behavior: itDong() ? 'auto' : 'smooth' }); o?.focus({ preventScroll: true }); } else location.hash = '#lam-phim';
  if (hoiTruoc) { dauDien = dauBai(); ghiTruoc(); } veHoanTac(); const mat = S.thoai.filter((c) => c.tung && !c.wav).length;
  const them = mat ? ` ${mat} câu thoại từng có giọng thu, hãy gắn lại tệp ở mục Lời và tiếng.` : '';
  if (do_) setTimeout(() => bao(`${goiY ? 'Đã thay bằng gợi ý.' : 'Đã thay bằng chuyện khác.'}${them}`, { nut: 'Hoàn tác', lam: hoanTac })); else if (them || cau) setTimeout(() => bao(them.trim() || cau, { xau: !!them }));
}
const thoaiCu = (id, ds) => (ds ?? []).filter((t) => t.loi || t.tep).map((t) => ({ ai: t.ai ?? '', loi: t.loi ?? '', cu: t.tep ? { tu_phim: id, tep: t.tep } : undefined }));
/** Yêu cầu cũ của một phim -> biểu mẫu. Phim đã xong thì không lấy độ nét, vì bản xuất 4K kể lại vẫn nên bắt đầu bằng nháp. */
export const tuPhim = (v) => ({ ...(v.cat_dai ? { cat_dai: v.id } : {}), ke: v.prompt ?? '', nv: (v.nhan_vat ?? []).map((n) => ({ ten: n.ten, cuoi: n.cuoi ?? null })), bc: v.boi_canh && v.boi_canh !== 'tu_chon' ? [v.boi_canh, ...(v.boi_canh_them ?? [])] : [], tn: Object.entries(v.tai_nguyen ?? {}).filter(([, x]) => x.chon).map(([m]) => m), am: Object.entries(v.am_thanh?.mon ?? {}).filter(([, x]) => x.chon).map(([m]) => m), thoai: thoaiCu(v.id, v.loi_thoai), ngon_ngu: v.am_thanh?.ngon_ngu ?? 'vi', ...(v.am_thanh ? { giong: v.am_thanh.giong !== false, tu_dong: v.am_thanh.tu_dong !== false } : {}), ...(v.trang_thai !== 'xong' ? { chat_luong: v.chat_luong ?? 'nhap', duyet: !!v.duyet } : {}), ...Object.fromEntries(['dai', 'ti_le', 'hieu_ung', 'kieu_quay', 'chuyen_canh', 'model', 'phu_de'].filter((k) => v[k] !== undefined).map((k) => [k, v[k]])) });

/** Giọng đọc của thứ tiếng đang chọn: { co, ly_do }, null khi chưa xem xong máy. */
const giongNay = () => (S.ngon_ngu !== 'en' ? TT.giong : TT.giong && { co: TT.giong.anh?.co !== false, ly_do: 'Máy chưa có giọng đọc tiếng Anh, nhân vật chỉ mấp máy miệng' });
const yeuCau = () => ({
  prompt: S.ke, chat_luong: S.chat_luong, model: S.model, dai: S.dai, duyet: S.duyet, ti_le: S.ti_le, kieu_quay: S.kieu_quay, phu_de: S.phu_de, chuyen_canh: S.chuyen_canh, hieu_ung: S.hieu_ung,
  boi_canh: S.bc[0] ?? 'tu_chon', boi_canh_them: S.bc.slice(1), nhan_vat: S.nv.map((n) => (n.cuoi ? { ten: n.ten, cuoi: n.cuoi } : { ten: n.ten })), tai_nguyen: S.tn, logo: cachLogo(),
  am_thanh: { giong: S.giong && giongNay()?.co !== false, tu_dong: S.tu_dong, chon: S.am, ...(S.ngon_ngu === 'en' ? { ngon_ngu: 'en' } : {}) },
  loi_thoai: S.thoai.filter((t) => t.loi.trim() || t.wav || t.cu).map((t) => ({ ai: t.ai || null, loi: t.loi, ...(t.wav ? { wav: t.wav } : t.cu) })),
});

/** Lời kể, câu thoại nhiều hơn mức phim dài chừng này nhận được: câu báo, hoặc rỗng. Ô gõ nhận dư ra (chỉ chặn mức làm đơ trang), để người dùng biết mà bớt. */
function quaMuc() {
  const g = gioiHan(S.dai), chu = (s) => s.normalize('NFC').trim().length, ke = chu(S.ke), thoai = yeuCau().loi_thoai.length, dai = S.thoai.findIndex((t) => chu(t.loi) > 400), ai = laDai(S.dai) ? g.ke >= keNhieuNhat() ? 'Mỗi phim' : `Phim dài ${daiPhim(S.dai)}` : `Phim từ ${KHO.dai.canh} giây trở xuống`;
  const c = [thoai > g.thoai && `${g.thoai} câu thoại, đang có ${thoai}`, ke > g.ke && `lời kể ${g.ke} chữ cái, đang có ${ke}`].filter(Boolean);
  if (dai >= 0) return `Câu thoại ${dai + 1} chỉ được tới 400 chữ cái, đang có ${chu(S.thoai[dai].loi)}. Tách thành nhiều câu.`;
  return c.length ? `${ai} chỉ nhận ${c.join('; ')}. Bỏ bớt${laDai(S.dai) ? '' : ', hoặc đặt phim dài hơn'}.` : '';
}

/* ── Cảnh mẫu ── */
const MAU = [
  { t: 'Rượt đuổi trên phố', a: 'ruot-duoi', ke: 'Hổ Vằn Lửa đuổi theo Bến Út qua ba con phố chỉ để xin một ổ bánh mì.', nv: ['ho', 'ben_ut'], bc: ['pho'], dai: 12 },
  { t: 'Lời chúc năm mới', a: 'chuc-tet', ke: 'Gấu Trúc chở quà qua cổng chào phố Tết, dừng lại chúc cả nhà năm mới bình an.', nv: ['mau_gau_truc', 'mau_xe_kem'], bc: ['mau_pho_tet'], thay: { nv: ['te', 'lam_lam'], bc: ['pho'], ke: 'Tê Đá Tảng chở quà cùng Lam Lam đi qua phố, dừng lại chúc cả nhà năm mới bình an.' }, dai: 12 },
  { t: 'Cãi nhau ở ngã tư', a: 'cai-nhau', ke: 'Lam Lam và Gió cùng tới ngã tư, ai cũng đòi đi trước, cuối cùng Bác Buýt đi qua mất.', nv: ['lam_lam', 'gio', 'bac_buyt'], bc: ['pho'], dai: 15 },
  { t: 'Cứu hộ trên núi', a: 'cuu-ho', ke: 'Đom Đóm trượt bánh giữa đường tuyết, Lửa Nhỏ hú còi lao lên núi kéo bạn về.', nv: ['cuu_hoa', 'dom_dom'], bc: ['mau_rung_tuyet'], thay: { bc: ['rung'], ke: 'Đom Đóm trượt bánh giữa đường rừng, Lửa Nhỏ hú còi lao lên núi kéo bạn về.' }, dai: 12 },
];
/** Mẫu cần món chưa có trong kho thì dùng bản thay bằng món gốc. */
const mauDung = (m) => { const co = new Set([...dsNhanVat(), ...dsBoiCanh()].map((x) => x.ma)), du = [...m.nv, ...m.bc].every((x) => co.has(x)); return { ...m, ...(du ? {} : m.thay) }; };
const tuMau = (m) => { const x = mauDung(m); return { ke: x.ke, nv: x.nv.map((ten) => ({ ten, cuoi: null })), bc: x.bc, dai: x.dai, mau: { ke: x.ke, ma: [...x.nv, ...x.bc] } }; };
/** Lời kể đã thành chuyện khác với cảnh mẫu: dưới một phần ba số cặp chữ liền nhau của mẫu còn lại. Sửa vài chữ thì vẫn là chuyện cũ. */
export function laChuyenKhac(mau, ke) { const cap = (t) => { const c = boDau(t).match(/[a-z0-9]+/g) ?? []; return new Set(c.slice(1).map((x, i) => `${c[i]} ${x}`)); }, a = cap(mau), b = cap(ke); return [...a].filter((x) => b.has(x)).length < a.size / 3; }
let hMau, dangNhan = false;
// Bỏ món của cảnh mẫu làm hàng thẻ co lại, nút bên dưới nhảy chỗ: không làm giữa lúc đang nhấn chuột, kẻo cú bấm rơi ra ngoài nút.
for (const [k, v] of [['pointerdown', true], ['pointerup', false], ['pointercancel', false], ['blur', false]]) addEventListener(k, (e) => { if (k !== 'blur' || e.target === window) dangNhan = v; }, true); // ô kể mất con trỏ cũng phát blur: chỉ tính khi cả cửa sổ mất
/** App tự bớt món thì bảng giữ nguyên bề cao tới khi người dùng gõ hay bấm tiếp: nút Làm phim không nhảy khỏi con trỏ đang đưa tới. */
function giuCho() {
  const ds = ['#bang', '#uoc'].map((x) => $(x)).filter(Boolean); for (const o of ds) Object.assign(o.style, { transition: 'none', minHeight: `${o.getBoundingClientRect().height}px` }); // giữ ngay, không chờ chuyển động
  const tha = () => { for (const k of ['input', 'click']) removeEventListener(k, tha); for (const o of ds) o.style.transition = o.style.minHeight = ''; }; for (const k of ['input', 'click']) addEventListener(k, tha);
}
/** Kể chuyện khác thì bỏ những món cảnh mẫu đã điền; món người dùng tự chọn và món lời kể mới có nhắc tên thì giữ. */
function boMonMau() {
  clearTimeout(hMau); if (!S.mau || !S.ke.trim() || !laChuyenKhac(S.mau.ke, S.ke)) return;
  const nhac = new Set(timGoi(S.ke).map((g) => g.x.ma)), bo = S.mau.ma.filter((m) => !nhac.has(m) && (trongPhim().includes(m) || S.bc.includes(m))), ten = bo.map((m) => (S.bc.includes(m) ? layBC(m) : layNV(m))?.ten), cu = structuredClone({ nv: S.nv, bc: S.bc, dai: S.dai }); S.dai = daiRieng(); S.mau = null;
  for (const m of bo) { boNV(m); S.bc = S.bc.filter((k) => k !== m); }
  const viec = [bo.length && `bỏ ${ten.join(', ')} của cảnh mẫu`, S.dai !== cu.dai && `đặt lại phim dài ${daiPhim(S.dai)}`].filter(Boolean);
  giuCho(); doiCa(); if (viec.length) bao(`Bạn kể chuyện khác nên app đã ${viec.join(' và ')}.`, { nut: 'Giữ lại', lam: () => { Object.assign(S, cu); doiCa(); } });
}
const boKhiNha = () => { clearTimeout(hMau); if (dangNhan) hMau = setTimeout(boKhiNha, 150); else boMonMau(); };
const choBoMau = () => { clearTimeout(hMau); if (S.mau) hMau = setTimeout(() => { if (S.ke.trim().split(/\s+/).length >= 4) boKhiNha(); }, 1200); };
let gy = 0; const TIEU_MAU = 'Chưa nghĩ ra chuyện? Lấy một cảnh mẫu';

/* ── Trang ── */
let giua = 0, khoaMan = '', goKhung = null;
export function dung(k) {
  goKhung = k; don(); if (nhapCu && !S.mau && S.ke) { const m = MAU.map(tuMau).find((x) => JSON.stringify([x.nv, x.bc]) === JSON.stringify([S.nv, S.bc])); if (m) S.mau = { ...m.mau, dai: m.dai, dai_cu: TRANG().dai }; } giua = 0; khoaMan = '';
  const loiKe = el('textarea', { id: 'loi-ke', maxlength: keNhieuNhat() + 200000, 'aria-describedby': 'loi-loi da-luu', placeholder: 'Ví dụ: Hổ Vằn Lửa đòi vượt Bác Buýt trên đường rừng, bị bác nhắc khéo nên ngượng ngùng chạy theo sau.', value: S.ke, oninput: (e) => { S.ke = e.target.value; $('#loi-loi').hidden = true; e.target.removeAttribute('aria-invalid'); capO(e.target); luu(); goiAm(); goiMon(); choBoMau(); }, onchange: boKhiNha, onkeydown: (e) => { if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) $('#ke').requestSubmit(); } });
  capO(loiKe);
  S.thoai = S.thoai.filter(coCau);
  k.append(el('h1', { class: 'an' }, 'Làm phim'),
    el('div', { class: 'lp' }, el('div', { class: 'lp-ke' }, el('div', { class: 'lp-chao', id: 'chao', hidden: true }),
      el('section', { class: 'phim-do', id: 'phim-do', 'aria-label': 'Phim đang làm dở', hidden: true }),
      el('form', { class: 'ke vat', id: 'ke', novalidate: true, onsubmit: gui },
        el('div', { class: 'ke-tren' }, el('label', { class: 'tieu', for: 'loi-ke' }, 'Hôm nay kể chuyện gì?'), el('span', { class: 'mo nho', id: 'da-luu', 'aria-live': 'off' }), el('button', { type: 'button', class: 'lay-lai', id: 'lay-lai', hidden: !truoc, onclick: hoanTac }, 'Lấy lại bài trước')), loiKe,
        el('p', { class: 'mo nho', id: 'nhac-am', hidden: true }),
        el('div', { class: 'ke-chan' }, el('button', { type: 'button', class: 'nut vat', onclick: () => dienForm(tuMau(MAU[gy++ % MAU.length]), { cau: CAU_MAU, goiY: true }) }, ic('y'), 'Gợi ý cho tôi'), el('ul', { class: 'goi-kho', id: 'goi-kho', 'aria-label': 'Món trong kho hợp với lời kể', hidden: true })))),
      el('aside', { class: 'bang', 'aria-labelledby': 'ten-bang' }, el('h2', { id: 'ten-bang' }, 'Phim này sẽ có'), el('div', { class: 'bang-ds', id: 'bang' }),
        el('div', { class: 'bang-cuoi' }, el('p', { class: 'loi', id: 'loi-loi', role: 'alert', hidden: true }),
          el('label', { class: 'ct', title: 'Claude chia cảnh xong thì dừng lại cho bạn xem từng cú máy, ưng mới vẽ cả phim.' }, el('input', { type: 'checkbox', role: 'switch', id: 'duyet', checked: S.duyet, onchange: (e) => { S.duyet = e.target.checked; luu(); capUoc(); } }), 'Duyệt phân cảnh trước'),
          el('p', { class: 'uoc', id: 'uoc' }), el('button', { class: 'nut chinh to can-mang', id: 'lam', type: 'submit', form: 'ke', title: 'Bấm Ctrl + Enter cũng được' }, 'Làm phim'))),
      el('section', { class: 'chon-yt', 'aria-labelledby': 'ten-chon' }, el('h2', { id: 'ten-chon' }, 'Chọn yếu tố cho phim'), el('div', { class: 'yt', id: 'chon-kho', role: 'tablist', 'aria-labelledby': 'ten-chon' }),
        el('div', { class: 'o-chon', id: 'o-chon', role: 'tabpanel' }, el('div', { class: 'to-than' })))),
    el('section', { class: 'muc-duoi' }, el('div', { class: 'dau-muc' }, el('h2', { id: 'ten-mau' }, TIEU_MAU)), el('div', { class: 'mau-ds' }, MAU.map((m) => { const x = mauDung(m); return el('button', { type: 'button', class: 'mau vat trong-clip', onclick: () => dienForm(tuMau(m), { cau: CAU_MAU }) }, el('img', { src: `hinh/mau-${m.a}.jpg`, alt: '', loading: 'lazy' }), el('span', {}, m.t, el('small', {}, x.nv.map((n) => layNV(n).ten).join(', ')))); }))),
    el('section', { class: 'phim-cua', id: 'phim-cua', 'aria-label': 'Phim của bạn', hidden: true }, el('h2', {}, 'Phim của bạn'), el('div', { class: 'san' }, NETNEN(), el('div', { class: 'man-ds', id: 'man-ds' }))));
  veMan(); veDo(); capThe(); moYT(toDang || 'nv', false); goiAm(); goiMon(0);
}
export function capNhat(loai) { if (!goKhung?.isConnected) return; if (loai === 'kho') { don(); capThe(); veTo(); } else { capBang(); capAnh(); } veMan(); veDo(); capUoc(); }
export function roi() { if (chuaGhi) ghiNhap(); tatNghe(); }
function capForm() { if (!$('#loi-ke')) return; $('#loi-ke').value = S.ke; capO($('#loi-ke')); $('#loi-loi').hidden = true; const d = $('#duyet'); if (d) d.checked = S.duyet; clearTimeout(hMau); capThe(); veTo(); goiAm(); goiMon(0); }

/* Màn chiếu: phim của bạn, chưa có phim thì ẩn. Máy chưa đủ thì khung chào ở đầu trang. */
const dsMan = () => { const p = nhomPhim().slice(0, 9).map(({ ban: [v] }) => ({ id: v.id, ten: tenPhim(v), ta: `${daiPhim(v.dai)}, ${tenNet(v)}, ${baoGio(v.xong_luc ?? v.tao_luc).toLowerCase()}`, hinh: v.co_bia ? api.uBia(v) : 'hinh/khung.jpg', v })); return p; };
function veMan() {
  const o = $('#man-ds'); if (!o) return; const ds = dsMan(), b3 = TT.moi_truong && !TT.moi_truong.san ? baBuoc() : MO?.chao && !phimXong().length && TT.moi_truong && !dangLam() ? [] : null, kh = JSON.stringify([ds.map((p) => [p.id, p.ten, p.ta, p.hinh]), b3?.map((b) => b.xong), TT.cai.chay, MO?.hoi_loi_tat]);
  const td = $('#chao-td'); if (td) capCai(td); // tiến độ tải đổi mỗi giây: chỉ đổi số, không dựng lại khung
  if (kh === khoaMan) return; khoaMan = kh; giua = Math.max(0, Math.min(giua, ds.length - 1)); $('#chao').hidden = !b3; $('#chao').replaceChildren(...(b3 ? [b3.length ? khungChao(b3) : khungThu()] : [])); $('#phim-cua').hidden = !ds.length;
  const coF = o.contains(document.activeElement);
  o.replaceChildren(...ds.map((p, i) => el('button', { type: 'button', class: 'man vat trong-clip', onclick: () => (i !== giua ? toi(i) : moChieu(p.id)), onkeydown: (e) => { const s = { ArrowRight: 1, ArrowLeft: -1 }[e.key]; if (s) { e.preventDefault(); toi(giua + s); $$('.man', o)[giua].focus({ preventScroll: true }); } } }, el('img', { src: p.hinh, alt: '' }), el('span', { class: 'ten' }, el('span', { class: 'phat vat' }, icPhat()), el('span', {}, el('b', {}, p.ten), el('small', {}, p.ta))))));
  toi(giua); if (coF) $$('.man', o)[giua]?.focus({ preventScroll: true });
  $('#ten-mau').textContent = !phimXong().length && TT.moi_truong?.san ? 'Máy đã sẵn sàng. Lấy một cảnh mẫu để bắt đầu' : TIEU_MAU;
}
function toi(i) {
  const ds = dsMan(), n = ds.length; if (!n) return; giua = ((i % n) + n) % n;
  $$('#man-ds .man').forEach((b, k) => {
    let d = (((k - giua) % n) + n) % n; if (d > n / 2) d -= n; const x = Math.min(3, Math.abs(d)), p = ds[k];
    b.dataset.x = x; b.style.setProperty('--d', Math.max(-3, Math.min(3, d))); b.style.setProperty('--x', x); b.tabIndex = x > 1 ? -1 : 0; if (x > 2) b.setAttribute('aria-hidden', 'true'); else b.removeAttribute('aria-hidden');
    b.setAttribute('aria-label', `${x ? 'Đưa ra giữa' : 'Xem phim'}: ${p.ten}`);
    const vd = $('video', b), nhe = p.v && ['nhap', 'dep'].includes(p.v.chat_luong) && !itDong(); // bản 2K, 4K không tự chạy cho đỡ nặng máy
    if ((x || !nhe) && vd) { vd.removeAttribute('src'); vd.load(); vd.remove(); }
    if (!x && nhe && !vd) { const m = el('video', { src: api.uPhim(p.v), muted: true, loop: true, autoplay: true, playsInline: true, preload: 'metadata', 'aria-hidden': 'true', onplaying: () => m.classList.add('co'), onerror: () => m.remove() }); $('img', b).after(m); }
  });
}
/** Phim bị ngắt giữa chừng (tắt app, mất điện): nhắc ngay ở trang chính. Bấm Để sau thì thôi nhắc tới lần mở app sau. */
const deSau = new Set((() => { try { return JSON.parse(sessionStorage.getItem('ntv-de-sau')) ?? []; } catch { return []; } })());
function veDo() {
  const o = $('#phim-do'); if (!o) return; const ds = TT.viec.filter((v) => v.trang_thai === 'gian_doan' && !v.xoa_luc && !deSau.has(v.id)).sort((a, b) => b.tao_luc - a.tao_luc), v = ds[0], kh = JSON.stringify([v?.id, v && tenPhim(v), v?.chuong?.xong, ds.length]);
  if (o.dataset.kh === kh) return; o.dataset.kh = kh; o.hidden = !v; if (!v) return o.replaceChildren();
  const toi_ = v.chuong?.tong ? `Đã xong ${v.chuong.xong} trên ${v.chuong.tong} chương, phần đã làm còn nguyên.` : v.co_canh ? 'Claude đã viết cảnh, app chỉ làm nốt phần còn lại.' : 'Lời kể còn nguyên, Claude viết lại cảnh từ đầu.';
  o.replaceChildren(el('p', {}, el('b', {}, `Phim “${tenPhim(v)}” đang làm dở`), el('span', {}, toi_)),
    el('div', { class: 'nut-hang' }, nut(v.co_canh || v.chuong ? 'Làm tiếp' : 'Làm lại', (e) => lam(async () => { await lenh(() => api.lamLai(v.id)); location.hash = `#dang-ve/${v.id}`; }, e.currentTarget), { kieu: 'chinh can-mang' }),
      ds.length > 1 && el('a', { class: 'nut', href: '#thu-vien' }, `Xem cả ${ds.length} phim dở`), nut('Để sau', () => { for (const x of ds) deSau.add(x.id); try { sessionStorage.setItem('ntv-de-sau', JSON.stringify([...deSau])); } catch { /* trình duyệt không cho nhớ */ } veDo(); })));
}
const capCai = (o) => { const t = TT.cai.tien_do, p = t?.phan; o.replaceChildren(...[p != null && el('span', { class: 'thanh', style: { '--p': p * 100 } }, el('i')), el('span', { class: 'nho' }, p != null ? chuCai(t) : t ? `${t.buoc}. ${chuCai(t)}` : 'Đang chuẩn bị')].filter(Boolean)); };
const khungChao = (b3) => { const con = b3.filter((b) => !b.xong), dau = con[0]; return el('div', { class: 'chao vat' }, el('h2', {}, `Còn ${con.length} bước nữa là làm phim được`), el('ol', {}, b3.map((b) => el('li', { class: b.xong ? 'xong' : b === dau ? 'nay' : '' }, b.xong ? ic('v') : el('i', {}, b3.indexOf(b) + 1), el('span', {}, b.ten), TT.cai.chay && b.viec === 'bo' && !b.xong ? (() => { const o = el('span', { class: 'chao-td', id: 'chao-td' }); capCai(o); return o; })() : b === dau && nut(b.chu, () => lamBuoc(b), { kieu: 'chinh can-mang' })))), dau?.viec === 'bo' && !TT.cai.chay && el('p', { class: 'mo nho' }, 'Tải một lần, khoảng 250 đến 450 MB.'), chanChao()); };
const chanChao = () => el('p', { class: 'chao-chan' }, MO?.win && MO.hoi_loi_tat && el('button', { type: 'button', onclick: hoiLoiTat }, 'Tạo lối tắt mở app'), el('a', { href: '#cai-dat/ban-cu' }, 'Tôi có phim ở bản app cũ'));
/** Máy vừa đủ mà chưa có phim nào: mời làm một phim thử ngắn. */
const khungThu = () => el('div', { class: 'chao vat' }, el('h2', {}, 'Máy đã sẵn sàng'), el('p', {}, 'Thử một phim 4 giây: Hổ Vằn Lửa vẫy chào bạn trên đường rừng.'), el('div', { class: 'nut-hang' }, nut('Làm phim thử', (e) => { const n = e.currentTarget; lam(async () => { const r = await lenh(() => api.taoPhim(PHIM_THU)); location.hash = `#dang-ve/${r.id}`; }, n); }, { kieu: 'chinh can-mang' }), nut('Để sau', thoiChao)), chanChao());
const PHIM_THU = { prompt: 'Hổ Vằn Lửa lái xe chạy trên đường rừng buổi trưa, nhìn sang máy quay cười thật tươi rồi vẫy chào.', boi_canh: 'rung', chat_luong: 'nhap', dai: 4, nhan_vat: [{ ten: 'ho' }], loi_thoai: [], am_thanh: { giong: false, tu_dong: true, chon: [] } };

/* ── Bảy yếu tố của phim: hàng nút chọn bên trái, bảng tóm tắt bên phải ── */
const YT = { nv: 'Nhân vật', bc: 'Bối cảnh', dv: 'Đồ vật', dt: 'Động tác', am: 'Lời và tiếng', kh: 'Khung hình', ph: 'Phong cách' };
const nhapHoa = { nhap: 'Nháp' }, tenKho = (kho, ma) => kho?.[ma]?.ten ?? kho?.[ma];
const laDT = (m) => /^d[st]_/.test(m), laDV = (m) => layNV(m).ngan === 'Đồ vật sống', coCau = (c) => c.loi.trim() || c.wav || c.cu || c.tung;
const mon = (x, them) => x && { x, ...them };
/** Mỗi yếu tố đang có gì. mon: món bấm × để bỏ; chu: cách làm đã chọn; cl: phần để Claude lo. */
const DANG_CO = {
  nv: () => ({ mon: S.nv.filter((n) => !laDV(n.ten)).flatMap((n) => [n.ten, n.cuoi && [n.cuoi, n.ten]]).filter(Boolean).map((m) => { const [ma, xe] = [m].flat(); return mon(layNV(ma), { lop: 'nv', phu: xe ? `trên ${layNV(xe).ten}` : '', bo: () => boNV(ma) }); }), cl: 'Claude tự chọn' }),
  bc: () => ({ mon: S.bc.map((m) => mon(layBC(m), { ic: 'nui', bo: () => { S.bc = S.bc.filter((k) => k !== m); } })), cl: 'Claude tự chọn' }),
  dv: () => ({ mon: [...trongPhim().filter(laDV).map((m) => mon(layNV(m), { lop: 'nv', bo: () => boNV(m) })), ...S.tn.filter((m) => !laDT(m)).map((m) => mon([...monNgan('do_vat'), ...monNgan('hinh_anh')].find((a) => a.ma === m), { ic: 'kho', bo: () => boTN(m) }))], cl: 'Không thêm' }),
  dt: () => ({ mon: S.tn.filter(laDT).map((m) => mon(layDT(m), { dt: true, bo: () => boTN(m) })), cl: 'Claude tự chọn' }),
  am: () => { const n = S.thoai.filter(coCau).length; return { mon: S.am.map((m) => mon(dsAm().find((a) => a.ma === m), { ic: 'loa', bo: () => { S.am = S.am.filter((k) => k !== m); } })), chu: [n && `${n} câu thoại`, S.ngon_ngu === 'en' ? 'Nói tiếng Anh' : 'Nói tiếng Việt', S.giong && giongNay()?.co !== false ? 'Nói thành tiếng' : 'Không đọc lời', S.phu_de && 'Phụ đề', S.tu_dong ? 'Tiếng động tự động' : 'Tắt tiếng động'], cl: [!n && (S.ngon_ngu === 'en' ? 'Claude viết lời tiếng Anh' : 'Claude viết lời'), !S.am.length && 'Claude chọn nhạc'] }; },
  kh: () => ({ chu: [{ ngang: 'Ngang', doc: 'Dọc', vuong: 'Vuông' }[S.ti_le], daiPhim(S.dai), nhapHoa[S.chat_luong] ?? KHO.chat_luong[S.chat_luong].ten] }),
  ph: () => { const q = S.kieu_quay === 'tu_dong', c = S.chuyen_canh === 'tu_chon', lg = KHO.logo && (KHO.logo.goc !== 'khong' || KHO.logo.mo_dau || KHO.logo.ket); return { chu: [`Hiệu ứng ${KHO.hieu_ung[S.hieu_ung].ten.toLowerCase()}`, !q && `Quay: ${tenKho(KHO.kieu_quay, S.kieu_quay).toLowerCase()}`, !c && `Chuyển cảnh: ${tenKho(KHO.chuyen_canh, S.chuyen_canh).toLowerCase()}`, lg && 'Có logo', S.model !== 'tu_dong' && tenKho(KHO.model, S.model)], cl: [(q || c) && `Claude chọn ${[q && 'cách quay', c && 'chuyển cảnh'].filter(Boolean).join(', ')}`, !lg && 'Không logo'] }; },
};
const dangCo = (k) => { const r = DANG_CO[k](); return { mon: (r.mon ?? []).filter(Boolean), chu: (r.chu ?? []).filter(Boolean), cl: [r.cl].flat().filter(Boolean) }; };
/** Câu ngắn dưới tên mỗi yếu tố ở hàng nút chọn. */
const tomYT = (k) => { const r = dangCo(k); return k === 'kh' ? r.chu.slice(0, 2).join(', ') : k === 'ph' ? r.chu[0] : k === 'am' && S.ngon_ngu === 'en' ? 'Nói tiếng Anh' : r.mon.length ? `Đã chọn ${r.mon.length}` : k === 'am' && /câu thoại/.test(r.chu[0]) ? r.chu[0] : r.cl[0]; };
const boTN = (m) => { S.tn = S.tn.filter((k) => k !== m); };
/** Đổi từ bên ngoài ngăn đang chọn (bảng bên phải, gợi ý): ngăn phải vẽ lại theo. */
const doiCa = () => { doi(); veTo(); };
let khoaBang = '';
function capThe() { capYT(); capBang(); capGoi(); capUoc(); }
function capYT() {
  const o = $('#chon-kho'); if (!o) return; const f = o.contains(document.activeElement);
  o.replaceChildren(...Object.keys(YT).map((k) => el('button', { type: 'button', role: 'tab', class: 'vat', 'data-chon': k, 'aria-selected': String(k === toDang), 'aria-controls': 'o-chon', tabIndex: k === toDang ? 0 : -1, onclick: () => moYT(k), onkeydown: (e) => { const ds = Object.keys(YT), i = { ArrowRight: 1, ArrowLeft: -1 }[e.key]; if (!i) return; e.preventDefault(); moYT(ds[(ds.indexOf(k) + i + ds.length) % ds.length]); $('#chon-kho [aria-selected=true]').focus(); } }, el('b', {}, YT[k]), el('small', {}, tomYT(k)))));
  if (f) $('#chon-kho [aria-selected=true]')?.focus({ preventScroll: true });
}
/** Bảng "Phim này sẽ có". Chỉ dựng lại khi có gì đổi, để nút × không mất dưới con trỏ. */
function capBang() {
  const o = $('#bang'); if (!o) return; const tat = Object.keys(YT).map((k) => [k, dangCo(k)]), kh = JSON.stringify(tat.map(([k, r]) => [k, r.mon.map((c) => [c.x.ma, c.x.ten, c.x.hinh, c.phu, S.mau?.ma.includes(c.x.ma)]), r.chu, r.cl]));
  if (o.childElementCount && kh === khoaBang) return; khoaBang = kh; const y = o.scrollTop, f = document.activeElement?.dataset?.doi;
  o.replaceChildren(...tat.map(([k, r]) => el('section', { class: 'bang-h', 'data-yt': k, 'aria-label': YT[k] }, el('div', { class: 'bang-d' }, el('h3', {}, `${YT[k]}${r.mon.length && k !== 'am' ? ` (${r.mon.length})` : ''}`), !r.mon.length && !r.chu.length && el('span', { class: 'mo' }, r.cl.join('. ')), el('button', { type: 'button', 'data-doi': k, 'aria-label': `${r.mon.length || r.chu.length ? 'Đổi' : 'Thêm'} ${YT[k].toLowerCase()}`, onclick: () => { moYT(k); $('.chon-yt').scrollIntoView({ block: 'nearest', behavior: itDong() ? 'auto' : 'smooth' }); $('#chon-kho [aria-selected=true]').focus({ preventScroll: true }); } }, r.mon.length || r.chu.length ? 'Đổi' : 'Thêm')),
    (r.mon.length > 0 || r.chu.length > 0) && el('ul', { class: 'mon-chon' }, r.mon.map((c, i) => el('li', { class: 'co-bo' }, hinhMon(c), el('span', { class: 'ten-mon' }, c.x.ten, c.phu && el('small', {}, ` ${c.phu}`)), S.mau?.ma.includes(c.x.ma) && el('small', { class: 'tu-mau', title: 'Cảnh mẫu chọn sẵn, bỏ được' }, 'cảnh mẫu'), nutHinh('dong', `Bỏ ${c.x.ten}`, () => { c.bo(); doiCa(); const h = $(`[data-yt=${k}]`, o); ($$('.tron', h)[Math.min(i, r.mon.length - 2)] ?? $('[data-doi]', h)).focus({ preventScroll: true }); docTo(`Đã bỏ ${c.x.ten}`); }))), r.chu.map((t) => el('li', {}, t))),
    (r.mon.length > 0 || r.chu.length > 0) && ['am', 'ph'].includes(k) && r.cl.length > 0 && el('p', { class: 'mo' }, r.cl.join('. ')))));
  o.scrollTop = y; if (f) $(`[data-doi=${f}]`, o)?.focus({ preventScroll: true });
}
/** Bỏ một nhân vật khỏi phim: người ngồi lên xe đó đi theo, câu thoại của ai không còn thì trả về Claude chọn. */
function boNV(ma) { S.nv = S.nv.filter((n) => n.ten !== ma).map((n) => (n.cuoi === ma ? { ten: n.ten, cuoi: null } : n)); const con = new Set(trongPhim()); for (const c of S.thoai) if (c.ai && !con.has(c.ai)) c.ai = ''; }
const hinhMon = (c) => (c.dt ? hinhDT(c.x) : c.x.hinh ? el('img', { src: c.x.hinh, alt: '', class: c.lop ?? '' }) : ic(c.ic ?? 'nguoi'));
/** Lời kể nhắc tới món có trong kho thì mời thêm, ngay dưới lời kể. */
function capGoi() {
  const d = $('#goi-kho'); if (!d) return; const co = new Set([...trongPhim(), ...S.bc, ...S.am, ...S.tn]), goi = goiDang.filter((g) => !co.has(g.x.ma)).slice(0, 4); d.hidden = !goi.length;
  d.replaceChildren(...(goi.length ? [el('li', { class: 'goi-nhan' }, 'Có trong kho:'), ...goi.map((g) => el('li', { class: 'goi' }, el('button', { type: 'button', 'aria-label': `Thêm ${g.x.ten} vào phim`, onclick: () => { if (!duaVao(g.x, g.muc)) return; doiCa(); docTo(`Đã thêm ${g.x.ten}`); $('#loi-ke').focus({ preventScroll: true }); } }, hinhMon({ ...g, lop: g.muc === 'nhan_vat' ? 'nv' : '' }), el('span', {}, g.x.ten), ic('them'))))] : []));
}

/* Lời kể nhắc tới thứ có trong kho (hổ, gấu, xe buýt, rừng) thì mời thêm đúng món đó. So chữ có dấu, trọn tiếng, để "họ" không thành "hổ". */
const TU_NV = 'hổ,gấu trúc,gấu,thỏ,mèo,cún,chó,heo,lợn,bò sữa,trâu,ngựa vằn,ngựa,dê,cừu,voi,sư tử,cáo,khỉ,sói,tê giác,hươu cao cổ,hươu,lạc đà,sóc,chuột,nhím,hà mã,cá sấu,khủng long,rồng,kỳ lân,ếch,cóc,rùa,rắn,vịt,gà trống,gà mái,gà con,ngỗng,chim cánh cụt,vẹt,cú,đại bàng,cá heo,cá mập,cá voi,bạch tuộc,tôm,cua,sứa,ong,bướm,kiến,nhện,ốc sên,chuồn chuồn,buýt,cứu hỏa,cứu thương,xe ben,xe đua,xe máy,xe đạp,máy xúc,tàu hỏa,máy bay,thuyền,cảnh sát,bác sĩ,cô giáo,đầu bếp,ca sĩ,công nhân,nông dân,bộ đội,siêu nhân,công chúa,ông nội,bà ngoại,cô dâu,chú rể,robot,quái vật'.split(','), TU_BC = 'rừng,phố,biển,tuyết,tết,núi,làng,sa mạc,chợ,trường,nông trại,đảo,kẹo,thành phố'.split(',');
const DONG_NGHIA = { 'cứu hỏa': ['cuu_hoa'], 'cá sấu': ['sau'], 'tê giác': ['te'], 'xe ben': ['ben_ut'], 'máy xúc': ['may_xuc'], 'tàu hỏa': ['tau_hoa'], 'xe quái thú': ['quai_thu'], 'xe quái vật': ['quai_thu', 'quai_buyt'], 'máy bay': ['may_bay'], 'cứu thương': ['cuu_thuong'], 'thành phố': ['pho'] };
let goiDang = [], hGoi;
const coTu = (cau, tu) => new RegExp(`(?<![\\p{L}\\p{N}])${tu}(?![\\p{L}\\p{N}])`, 'u').test(cau);
export function timGoi(ke) {
  let cau = ke.slice(0, 6000).normalize('NFC').toLowerCase(); const ra = new Map(), sau = [], them = (x, muc) => { if (x && !ra.has(x.ma)) ra.set(x.ma, { x, muc }); }; // mỗi từ một món trước, món thứ hai xếp sau
  const thuong = (t) => t.normalize('NFC').toLowerCase(), bo = (t) => { cau = cau.replaceAll(t, ' , '); }, nv = dsNhanVat(), bc = dsBoiCanh();
  // Gọi đúng tên trước, tên dài trước, để "người tuyết", "biển dừng" là đồ vật chứ không thành nơi có tuyết, có biển.
  const ten = [...nv.map((x) => [thuong(x.ten), x, 'nhan_vat']), ...bc.map((x) => [thuong(x.ten), x, 'boi_canh']), ...monNgan('do_vat').flatMap((x) => [x.ten, ...(x.goi ?? [])].map((t) => [thuong(t), x, 'do_vat']))].sort((a, b) => b[0].length - a[0].length);
  for (const [t, x, muc] of ten) if (coTu(cau, t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'))) { them(x, muc); bo(t); }
  for (const [ds, tu, muc] of [[nv, TU_NV, 'nhan_vat'], [bc, TU_BC, 'boi_canh']]) for (const t of tu) if (coTu(cau, t)) { const [a, b] = [...new Set([...ds.filter((x) => DONG_NGHIA[t]?.includes(x.ma)), ...ds.filter((x) => coTu(thuong(x.ten), t))])]; them(a, muc); if (b) sau.push([b, muc]); bo(t); }
  const dau = [...ra.values()], co = new Set(ra.keys()); for (const k of sau) them(...k); return [...dau.filter((g) => g.muc !== 'do_vat'), ...dau.filter((g) => g.muc === 'do_vat'), ...[...ra.values()].filter((g) => !co.has(g.x.ma))];
}
function goiMon(cho = 350) { clearTimeout(hGoi); hGoi = setTimeout(() => { if (dangNhan) return goiMon(150); const moi = S.ke.trim() ? timGoi(S.ke) : []; if (moi.map((g) => g.x.ma).join() === goiDang.map((g) => g.x.ma).join()) return; goiDang = moi; capGoi(); }, cho); }
function capUoc() {
  const u = $('#uoc'); if (!u) return; const x = uocPhim(S), cho = TT.viec.filter((v) => ['cho', 'claude', 'render'].includes(v.trang_thai)).length;
  const b = x.giay === null ? laDai(S.dai) ? `Phim ${daiPhim(S.dai)}, chừng ${x.chuong} chương` : 'Phim đầu tiên trên máy này' : `Xong sau khoảng ${lau(Math.max(60, Math.round(x.giay / 60) * 60))}`;
  u.replaceChildren(el('b', {}, S.duyet ? 'Claude chia cảnh trước' : b), cho ? `Đang có ${cho} phim, phim này làm sau` : S.duyet ? 'Bạn xem rồi mới vẽ' : 'Vẽ xong app sẽ báo');
}

/* Lời kể gọi tên âm trong kho: nói rõ đã nhận âm nào, để người dùng khỏi đoán. */
let hAm, dungAm;
function goiAm() {
  clearTimeout(hAm); dungAm?.abort(); const o = $('#nhac-am'); if (!o) return;
  if (!S.ke.trim() || !(dsAm().length || /kho/i.test(S.ke))) { o.hidden = true; return; }
  hAm = setTimeout(async () => { dungAm = new AbortController(); try { const g = await api.amGoiTen(S.ke.slice(0, 6000), dungAm.signal), c = [g.dung.length && `Sẽ dùng âm trong kho: ${g.dung.join(', ')}.`, g.thieu.length && `Kho chưa có “${g.thieu.join('”, “')}”, Claude sẽ tự tạo${g.gan.length ? ` hoặc dùng ${g.gan.join(', ')}` : ''}.`].filter(Boolean).join(' '); o.textContent = c; o.hidden = !c; } catch { /* chỉ là lời nhắc thêm */ } }, 600);
}

/* ── Ngăn chọn ── */
let toDang = '';
const doi = () => { if (S.mau) { S.mau.ma = S.mau.ma.filter((m) => trongPhim().includes(m) || S.bc.includes(m)); } luu(); capThe(); };
/** Mở ngăn chọn một yếu tố, ngay trên trang. */
function moYT(k, tuBam = true) {
  tatNghe(); if (tuBam && toDang === 'am' && k !== 'am') { S.thoai = S.thoai.filter(coCau); luu(); }
  toDang = k; TIM.q = ''; trangCau = 0; danCau = ''; const o = $('#o-chon'); if (!o) return; o.setAttribute('aria-label', YT[k]); capYT(); capBang(); $('.to-than', o).replaceChildren(...than(k)); $('.to-than', o).scrollTop = 0;
}
const than = (k) => [THAN[k]()].flat(9).filter(Boolean);
/** Đưa một món của kho vào phim đang kể. Trả về false khi phim đã đủ chỗ. */
export function duaVao(x, muc = x.muc) {
  if (muc === 'nhan_vat') { if (S.nv.some((n) => n.ten === x.ma || n.cuoi === x.ma)) return true; if (hetCho(layNV(x.ma))) { bao('Phim đã đủ nhân vật. Bỏ bớt ở trang Làm phim trước.', { xau: true }); return false; } S.nv.push({ ten: x.ma, cuoi: null }); }
  else if (muc === 'boi_canh') { if (S.bc.includes(x.ma)) return true; if (nhieuBC() === 1) S.bc = [x.ma]; else if (S.bc.length >= nhieuBC()) { bao(`Mỗi phim tối đa ${nhieuBC()} nơi. Bỏ bớt ở trang Làm phim trước.`, { xau: true }); return false; } else S.bc.push(x.ma); }
  else { const k = muc === 'am_thanh' ? 'am' : 'tn'; if (S[k].includes(x.ma)) return true; if (k === 'tn' && S.tn.length >= 8) { bao('Mỗi phim chọn tối đa 8 đồ vật, ảnh và động tác. Bỏ bớt trước đã.', { xau: true }); return false; } S[k].push(x.ma); }
  return true;
}
/** Mở xưởng ngay trên trang Làm phim; lưu xong thì món mới vào phim luôn và quay lại tờ đang chọn. */
const taoRoiDung = (muc, to) => (muc === 'nhan_vat' ? moNan : moXuong)({ nhom: muc, xong: (m) => { const vao = duaVao(m, muc); doi(); moYT(to); if (vao) bao(`${m.ten} đã vào kho và vào phim này`); } });
/** Dựng lại ngăn đang mở. Phần phía trên có thể dài thêm (Dàn diễn viên) nên cuộn theo, để thẻ vừa bấm vẫn nằm dưới con trỏ. */
const veTo = () => { const t = $('#o-chon .to-than'); if (!t || !toDang) return; const y = t.scrollTop, f = document.activeElement, dau = f && t.contains(f) ? [f.name, f.value, f.getBoundingClientRect().top] : null; t.replaceChildren(...than(toDang)); t.scrollTop = y; const o = dau?.[0] && $$('input,select', t).find((x) => x.name === dau[0] && x.value === dau[1]); if (o) { o.focus({ preventScroll: true }); t.scrollTop += o.getBoundingClientRect().top - dau[2]; } };

/** Máy chưa có giọng tiếng Anh: nói rõ, cho tải ngay, đang tải thì hiện tiến độ. */
function oGiongAnh() {
  const a = TT.giong?.anh, loi = /tiếng Anh/.test(TT.cai.tien_do?.buoc ?? '') ? TT.cai.loi : null; khoaAnh = JSON.stringify([S.ngon_ngu, a, TT.cai.chay, loi]); if (S.ngon_ngu !== 'en' || a?.co !== false) return [];
  if (TT.cai.chay) { const o = el('p', { class: 'chao-td', id: 'anh-td' }); capCai(o); return [o]; }
  return [el('p', { class: 'loi' }, `Máy chưa có giọng đọc tiếng Anh.${loi ? ` ${loi}` : ''}`), a.tai_duoc ? nut('Tải giọng tiếng Anh, khoảng 65 MB', () => lam(() => lenh(() => api.taiGiongAnh())), { kieu: 'can-mang', hinh: 'them' }) : null, el('p', { class: 'mo nho cach' }, 'Không tải vẫn làm được phim tiếng Anh: có phụ đề, nhân vật mấp máy miệng.')].filter(Boolean);
}
let khoaAnh = '';
/** Gọi mỗi lần hỏi máy chủ: chỉ vẽ lại ngăn khi tình trạng giọng đổi, để chữ đang gõ không mất. */
function capAnh() { if (!$('#giong-anh')) return; const cu = khoaAnh, moi = oGiongAnh(); if (cu !== khoaAnh) veTo(); else if ($('#anh-td')) $('#giong-anh').replaceChildren(...moi); }

/* Lời thoại nhiều câu: hiện từng trang để phim vài nghìn câu vẫn gõ mượt; dán cả bài thì mỗi dòng một câu. */
const MOI_TRANG = 30; let trangCau = 0, danCau = '', hCau = 0;
/** "Hổ Vằn Lửa: Chào!" -> câu của nhân vật đó, khi người ấy có trong phim. Dòng không nhận ra tên thì giữ nguyên chữ. */
export function tachCau(chu, vai) {
  const k = (s) => boDau(s).replace(/\s+/g, ' ').trim(), ten = new Map(vai.map((x) => [k(x.ten), x.ma]));
  return chu.split(/\r?\n/).map((d) => d.trim()).filter(Boolean).map((d) => { const m = /^[-–•*]?\s*([^:：]{1,40})[:：]\s*(.+)$/.exec(d), ai = m && ten.get(k(m[1])); return { ai: ai ?? '', loi: (ai ? m[2] : d).replace(/^["“](.*)["”]$/, '$1').slice(0, 400) }; });
}
/** Các dòng có chữ của một bài dán, cùng thứ tự và số lượng với tachCau. */
const dongCau = (chu) => chu.split(/\r?\n/).map((d) => d.trim()).filter(Boolean);
/** Chèn các câu trong chu vào sau câu thứ vt, tới mức của phim. Câu chưa vào thì nằm lại ở ô Dán nhiều câu, không mất. */
function themCau(chu, vai, vt) {
  const ds = tachCau(chu, vai), nhieu = gioiHan(S.dai).thoai, cho = Math.max(0, nhieu - S.thoai.length), them = ds.slice(0, cho), thua = ds.length - them.length; S.thoai.splice(vt, 0, ...them); danCau = dongCau(chu).slice(them.length).join('\n'); trangCau = Math.floor((vt + Math.max(0, them.length - 1)) / MOI_TRANG); doi(); veTo();
  bao(thua ? `${them.length ? `Đã thêm ${them.length} câu. ` : ''}Phim dài ${daiPhim(S.dai)} nhận tối đa ${nhieu} câu thoại. Còn ${thua} câu nằm lại ở ô Dán nhiều câu: đặt phim dài hơn rồi bấm Thêm các câu này.` : `Đã thêm ${them.length} câu thoại.`, { xau: thua > 0 });
}
function thanhTrang(n) {
  const so = Math.ceil(n / MOI_TRANG); if (so < 2) return null; const sang = (k) => { trangCau = Math.min(so - 1, Math.max(0, k)); veTo(); $('#cau-ds')?.scrollIntoView({ block: 'nearest' }); };
  return el('div', { class: 'can-noi', id: 'cau-trang', style: { display: 'flex', 'align-items': 'center', gap: '8px', 'flex-wrap': 'wrap' } }, nut('Trước', () => sang(trangCau - 1), { disabled: trangCau === 0 }), el('label', {}, 'Trang ', el('input', { class: 'o', type: 'number', min: 1, max: so, value: trangCau + 1, style: { width: '76px' }, 'aria-label': `Trang câu thoại, từ 1 đến ${so}`, onchange: (e) => sang((Math.floor(+e.target.value) || 1) - 1) }), ` trên ${so}`), nut('Sau', () => sang(trangCau + 1), { disabled: trangCau >= so - 1 }), el('span', { class: 'mo nho' }, `${n} câu`));
}

/* Âm thanh: kho của bạn trước, rồi nhạc và tiếng app làm sẵn. Nghe thử không cất gì; chọn thì âm vào kho và vào phim luôn. */
const AM_NHOM = [['nhac', 'khong_khi', 'Nhạc nền', (t) => `Nhạc ${t[0].toLowerCase()}${t.slice(1)}`], ['moi_truong', 'kieu', 'Tiếng nơi chốn', (t) => t], ['tieng_dong', 'kieu', 'Tiếng động', (t) => t]];
const moAm = new Set(['nhac']);
/** Âm có sẵn đang được tạo để đưa vào phim: bấm Làm phim lúc này thì chờ cho xong, kẻo phim thiếu nhạc vừa chọn. */
const dangDua = new Set();
/** Hàng âm có sẵn: nút đang nằm trên màn và tiếng đã tạo của từng âm. Danh sách có thể vẽ lại lúc đang tạo hay đang phát. */
const thuNay = new Map(), thuSrc = new Map(), dangTao = new Set();
function oAmPhim() {
  const co = dsAm(), ten = new Set(co.map((x) => boDau(x.ten))), sap = (x) => (S.am.includes(x.ma) ? 0 : 1);
  const san = !KHO.am.tao_duoc ? [] : AM_NHOM.map(([loai, truong_, nhan, goi]) => [loai, truong_, nhan, (KHO.am.bang.loai[loai]?.truong.find((t) => t.ma === truong_)?.chon ?? []).map((c) => ({ ma: c.ma, ten: goi(c.ten) })).filter((c) => !ten.has(boDau(c.ten)))]).filter(([, , , d]) => d.length);
  const hang = (loai, truong_, c) => {
    const d = { loai, gia_tri: { [truong_]: c.ma } }, kh = `${loai}-${c.ma}`, tin = el('small', { class: 'mo nho khoi', role: 'status' }, dangTao.has(kh) && 'Đang tạo tiếng, chờ vài giây'), li = el('li', { class: 'giong' });
    const nghe = nutNghe('', c.ten), dangPhat = thuSrc.has(kh) && thuSrc.get(kh) === dangNghe(), thu = dangPhat ? nutNghe(thuSrc.get(kh), c.ten) : nutHinh('phat', `Nghe thử ${c.ten}`, () => dangTao.has(kh) || lam(async () => { dangTao.add(kh); tin.textContent = 'Đang tạo tiếng, chờ vài giây'; try { const k = await api.amThanh('xem', d), src = api.uAmThu(k.khoa), nay = thuNay.get(kh); if (nay.thu.isConnected) { const n = nutNghe(src, c.ten); thuSrc.set(kh, src); nay.thu.replaceWith(n); nay.thu = n; n.click(); n.focus(); } } finally { dangTao.delete(kh); tin.textContent = thuNay.get(kh).tin.textContent = ''; } }, thu)); if (!dangPhat) { thu.className = nghe.className; thu.replaceChildren(...nghe.childNodes); } thuNay.set(kh, { thu, tin });
    const o = el('input', { type: 'checkbox', name: 'am-san', value: `${loai}-${c.ma}`, onchange: () => { if (S.am.length >= 12) { o.checked = false; return bao('Mỗi lần chọn tối đa 12 âm.', { xau: true }); } o.disabled = true; tin.textContent = 'Đang đưa vào phim'; let xong; const cho = new Promise((r) => { xong = r; }); dangDua.add(cho); lam(async () => { let hong = null; try { const r = await api.amThanh('luu', { ...d, ten: c.ten, ngan: loai }); S.am.push(r.ma); luu(); await taiKho(); doi(); veTo(); docTo(`Đã thêm ${c.ten}`); } catch (e) { hong = e; o.checked = false; o.disabled = false; tin.textContent = ''; throw e; } finally { dangDua.delete(cho); xong(hong && `Chưa đưa được “${c.ten}” vào phim: ${hong.message} Chọn lại, hoặc bấm Làm phim lần nữa để làm không có âm này.`); } }); } });
    li.append(el('label', {}, o, el('span', {}, c.ten, tin)), thu); return li;
  };
  return [el('fieldset', { class: 'am-kho' }, el('legend', {}, 'Nhạc và tiếng'), el('p', { class: 'mo nho' }, 'Bấm nút tam giác để nghe thử, đánh dấu để dùng trong phim. Không chọn thì Claude tự chọn cho hợp cảnh.'),
    co.length > 0 && el('h3', {}, 'Trong kho của bạn'), co.length > 0 && oAmKho(S.am, doi),
    ...san.map(([loai, t, nhan, d]) => el('details', { open: moAm.has(loai), ontoggle: (e) => { moAm[e.target.open ? 'add' : 'delete'](loai); } }, el('summary', {}, `${nhan} có sẵn (${d.length})`), el('ul', { class: 'giong-ds' }, d.map((c) => hang(loai, t, c))))),
    el('a', { class: 'nut', href: '#kho/am_thanh' }, ic('them'), 'Thêm nhạc của bạn từ máy'))];
}

const THAN = {
  dv: () => {
    const dung = trongPhim(), song = dsNhanVat().filter((x) => x.ngan === 'Đồ vật sống').map((x) => oThe({ kieu: 'checkbox', ten: 'dv', ma: x.ma, chon: dung.includes(x.ma), hinh: x.hinh, chu: x.ten, tim: x.tinh, dau: '✓', doi: (o) => { if (!o.checked) boNV(x.ma); else if (hetCho(x)) { o.checked = false; return bao(hetCho(x), { xau: true }); } else S.nv.push({ ten: x.ma, cuoi: null }); doi(); } }));
    return [el('p', { class: 'mo' }, 'Chọn thì phim chắc chắn có món đó. Để ở đâu, ai dùng thì viết trong lời kể.'), oTaiNguyen(S.tn, doi, { khac: song.length ? [['Đồ vật biết nói', 'Có mắt, miệng, tay chân, đóng phim như một nhân vật.', song]] : [] }), el('a', { class: 'nut', href: '#kho/do_vat' }, ic('them'), 'Thêm đồ vật của bạn từ máy'),
      el('p', { class: 'mo nho' }, 'Đồ cầm tay như ô, hoa, điện thoại thì viết vào lời kể, ví dụ “Bé Na cầm ô đi dưới mưa”.')];
  },
  dt: () => {
    const ds = monNgan('dong_tac').filter((x) => !x.an), cua = ds.filter((x) => x.nguon === 'rieng');
    const luoi = (ten, l) => l.length > 0 && el('fieldset', {}, el('legend', {}, ten), el('div', { class: 'luoi dt' }, l.map((x) => oThe({ kieu: 'checkbox', ten: 'dt', ma: x.ma, chon: S.tn.includes(x.ma), trong: hinhDT(x), chu: x.ten, tim: x.tinh, dau: '✓', doi: (o) => { if (!o.checked) S.tn = S.tn.filter((m) => m !== x.ma); else if (S.tn.length >= 8) { o.checked = false; return bao('Mỗi phim chọn tối đa 8 đồ vật, ảnh và động tác.', { xau: true }); } else S.tn.push(x.ma); doi(); } }))));
    return [el('p', { class: 'mo' }, 'Phim chắc chắn có các động tác được chọn. Ai làm thì viết trong lời kể, không viết thì Claude chọn người hợp.'), ...oTim('Tìm động tác', [luoi('Của bạn', cua), ...NHOM.map((k) => { const l = ds.filter((x) => x.loai === k && x.nguon !== 'rieng'); return luoi(l[0]?.tinh, l); })])];
  },
  nv: () => {
    const nhieu = nhieuNV(), ds = dsNhanVat(), dung = trongPhim(), thu = ds.filter((x) => !x.xe && !x.dv);
    const doiNv = (x, o) => { if (!o.checked) boNV(x.ma); else if (hetCho(x)) { o.checked = false; return bao(hetCho(x), { xau: true }); } else S.nv.push({ ten: x.ma, cuoi: null }); doi(); veTo(); };
    const luoi = (ten, l) => l.length > 0 && el('fieldset', {}, el('legend', {}, ten), el('div', { class: 'luoi nv' }, l.map((x) => oThe({ kieu: 'checkbox', ten: 'nv', ma: x.ma, chon: dung.includes(x.ma), hinh: x.hinh, trong: ic('nguoi'), chu: x.ten, tim: `${x.tinh} ${x.kieu || x.ngan}`, nhom: x.ngan, dau: '✓', doi: (o) => doiNv(x, o) }))));
    return [el('p', { class: 'mo' }, `Bấm để mời vào phim, tối đa ${nhieu}. Bỏ trống thì Claude chọn theo lời kể.`),
      S.nv.some((n) => layNV(n.ten).xe) && el('section', {}, el('h3', {}, 'Ai ngồi lên xe'), el('ul', { class: 'dan' }, S.nv.filter((n) => layNV(n.ten).xe).map((n) => { const x = layNV(n.ten); return el('li', {}, el('img', { src: x.hinh ?? HINH_DU, alt: '' }), el('b', {}, x.ten), oChon([['', 'Không ai ngồi lên'], ...thu.filter((t) => t.ma === n.cuoi || !trongPhim().includes(t.ma)).map((t) => [t.ma, `${t.ten} ngồi lên`])], n.cuoi ?? '', (v) => { n.cuoi = v || null; doi(); veTo(); }, { name: `cuoi-${n.ten}`, 'aria-label': `Ai ngồi lên ${x.ten}` })); }))),
      el('div', { class: 'toi-nhom', role: 'group', 'aria-label': 'Tới nhóm nhân vật' }, nganNV(ds).map((k) => el('button', { type: 'button', onclick: (e) => { const t = e.currentTarget.closest('.to-than'), g = $$('legend', t).find((l) => l.textContent === k)?.parentElement; if (g && !g.hidden) t.scrollTo({ top: t.scrollTop + g.getBoundingClientRect().top - t.getBoundingClientRect().top - 8, behavior: itDong() ? 'auto' : 'smooth' }); } }, k))),
      ...oTim('Tìm nhân vật', [luoi('Của bạn', ds.filter((x) => x.nguon === 'rieng')), ...nganNV(ds).map((k) => luoi(k, ds.filter((x) => x.ngan === k && x.nguon !== 'rieng')))]),
      nut('Tạo nhân vật của bạn', () => taoRoiDung('nhan_vat', 'nv'), { hinh: 'them' })];
  },
  bc: () => {
    const nhieu = nhieuBC(), ds = dsBoiCanh();
    const luoi = (ten, l) => l.length > 0 && el('fieldset', {}, el('legend', {}, ten), el('div', { class: 'luoi' }, l.map((x) => oThe({ kieu: 'checkbox', ten: 'bc', ma: x.ma, chon: S.bc.includes(x.ma), hinh: x.hinh, trong: ic('nui'), chu: x.ten, dau: nhieu > 1 ? String(S.bc.indexOf(x.ma) + 1 || '') : '✓', doi: (o) => { if (!o.checked) S.bc = S.bc.filter((m) => m !== x.ma); else if (nhieu === 1) S.bc = [x.ma]; else if (S.bc.length >= nhieu) { o.checked = false; return bao(`Mỗi phim tối đa ${nhieu} nơi.`, { xau: true }); } else S.bc.push(x.ma); doi(); veTo(); } }))));
    return [el('p', { class: 'mo' }, nhieu > 1 ? `Chọn tới ${nhieu} nơi, phim đi qua theo số thứ tự. Bỏ trống thì Claude chọn.` : 'Bỏ trống thì Claude chọn.'), ...oTim('Tìm bối cảnh', [luoi('Của bạn', ds.filter((x) => x.nguon === 'rieng')), luoi('Thiên nhiên', ds.filter((x) => !x.pho && x.nguon !== 'rieng')), luoi('Phố xá', ds.filter((x) => x.pho && x.nguon !== 'rieng'))]), nut('Tạo bối cảnh của bạn', () => taoRoiDung('boi_canh', 'bc'), { hinh: 'them' })];
  },
  am: () => {
    const co = trongPhim(), g = giongNay(), anh = S.ngon_ngu === 'en', oGiay = el('div', { class: 'can-noi', 'aria-live': 'polite' });
    /** Lời thoại nói hết bao lâu, dài hơn phim thì mời đặt lại độ dài. */
    const veGiay = () => { const n = Math.ceil(giayThoai(S.thoai, S.ngon_ngu === 'en')), thua = n + 1 > S.dai; oGiay.replaceChildren(...(n ? [el('p', { class: thua ? 'loi' : 'mo nho' }, `Lời thoại cần khoảng ${daiPhim(n)}, phim đang dài ${daiPhim(S.dai)}.`), ...(thua ? [nut(`Đặt phim dài ${daiPhim(n + 2)}`, () => { S.dai = Math.min(KHO.dai.max, n + 2); doi(); veGiay(); })] : [])] : [])); }; veGiay();
    // Tính giờ nói và vẽ lại thẻ đi qua mọi câu, nên gõ nhanh thì chỉ làm khi ngừng tay.
    const goCau = () => { luu(); clearTimeout(hCau); hCau = setTimeout(() => { doi(); veGiay(); }, S.thoai.length > 100 ? 250 : 0); }, vai = co.map((m) => ({ ma: m, ten: layNV(m).ten }));
    trangCau = Math.min(trangCau, Math.max(0, Math.ceil(S.thoai.length / MOI_TRANG) - 1)); const dau = trangCau * MOI_TRANG;
    const oDan = el('textarea', { class: 'o', id: 'dan-cau', rows: 5, value: danCau, placeholder: 'Mỗi dòng một câu. Ghi tên trước dấu hai chấm để chọn người nói, ví dụ:\nHổ Vằn Lửa: Chào bác!', 'aria-label': 'Dán nhiều câu thoại, mỗi dòng một câu', oninput: (e) => { danCau = e.target.value; } });
    return [...oAmPhim(), el('section', {}, el('fieldset', { class: 'truong' }, el('legend', {}, el('h3', {}, 'Phim nói tiếng gì')), oDoan('ngon_ngu', [['vi', 'Tiếng Việt'], ['en', 'Tiếng Anh']], S.ngon_ngu, (m) => { S.ngon_ngu = m; doi(); veTo(); })),
      anh && el('p', { class: 'mo nho cach' }, 'Cứ kể chuyện bằng tiếng Việt, Claude viết lời tiếng Anh, phụ đề cũng tiếng Anh. Câu thoại bạn tự gõ thì giữ nguyên chữ. Nhân vật hát được cả tiếng Anh.'), el('div', { id: 'giong-anh', 'aria-live': 'polite' }, ...oGiongAnh())),
    el('section', {}, el('h3', {}, 'Lời thoại'), el('p', { class: 'mo nho' }, 'Không ghi thì Claude tự viết lời cho hợp cảnh. Có giọng thu sẵn thì gắn vào câu, miệng nhân vật khớp theo.'),
      el('div', { id: 'cau-ds' }, S.thoai.slice(dau, dau + MOI_TRANG).map((c, k) => [c, dau + k]).map(([c, i]) => el('div', { class: 'cau' }, oChon([['', 'Claude chọn'], ...co.map((m) => [m, layNV(m).ten])], co.includes(c.ai) ? c.ai : '', (v) => { c.ai = v; luu(); }, { name: `ai-${i}`, 'aria-label': `Ai nói câu ${i + 1}` }), el('input', { class: 'o', name: `noi-${i}`, value: c.loi, maxlength: 4000, placeholder: 'Nói gì?', 'aria-label': `Câu thoại ${i + 1}`, oninput: (e) => { c.loi = e.target.value; goCau(); }, onpaste: (e) => { const t = e.clipboardData?.getData('text') ?? ''; if (!/\n\s*\S/.test(t.trim())) return; e.preventDefault(); if (!c.loi.trim() && !c.wav && !c.cu) { S.thoai.splice(i, 1); themCau(t, vai, i); } else themCau(t, vai, i + 1); } }), nutHinh('dong', `Bỏ câu thoại ${i + 1}`, () => { S.thoai.splice(i, 1); doi(); veTo(); }), tepGiong(c, i)))), thanhTrang(S.thoai.length), oGiay,
      el('button', { type: 'button', class: 'nut', onclick: () => { if (S.thoai.length >= gioiHan(S.dai).thoai) return bao(`Tối đa ${gioiHan(S.dai).thoai} câu thoại.`, { xau: true }); S.thoai.push({ ai: co[0] ?? '', loi: '' }); trangCau = Math.floor((S.thoai.length - 1) / MOI_TRANG); doi(); veTo(); $('#cau-ds .cau:last-child input')?.focus(); } }, ic('them'), 'Thêm câu thoại'), el('details', { id: 'dan-nhieu', open: !!danCau }, el('summary', {}, 'Dán nhiều câu một lần'), oDan, nut('Thêm các câu này', () => { if (!dongCau(oDan.value).length) return oDan.focus(); themCau(oDan.value, vai, S.thoai.length); })), !co.length && S.thoai.length > 0 && el('p', { class: 'mo nho' }, 'Muốn chọn người nói thì mời nhân vật vào phim trước.')),
    el('section', {}, congTac('Nhân vật nói thành tiếng', g ? (g.co ? `${anh ? 'Tiếng Anh' : 'Tiếng Việt'}, miệng khớp theo lời` : g.ly_do) : 'Đang xem máy có giọng đọc không', S.giong && g?.co !== false, (v) => { S.giong = v; doi(); }, { disabled: g?.co === false }),
      congTac('Tiếng động tự động', 'Tiếng máy, phanh, va chạm khớp với hình', S.tu_dong, (v) => { S.tu_dong = v; doi(); }), congTac('Phụ đề', 'Hiện lời thoại ở cuối hình', S.phu_de, (v) => { S.phu_de = v; doi(); }))];
  },
  kh: () => {
    const dd = oDai(), veTa = dd.ve;
    return [el('fieldset', {}, el('legend', {}, 'Khung hình'), el('div', { class: 'luoi' }, [['ngang', 88, 50], ['doc', 46, 82], ['vuong', 66, 66]].map(([k, w, h]) => oThe({ ten: 'khung', ma: k, chon: S.ti_le === k, trong: el('i', { style: { width: `${w}px`, height: `${h}px` } }), lopHinh: 'kieu', chu: { ngang: 'Ngang', doc: 'Dọc', vuong: 'Vuông' }[k], ta: KHO.ti_le[k].ta, doi: () => { S.ti_le = k; doi(); veTa(); } })))),
      dd.o,
      el('fieldset', {}, el('legend', {}, 'Độ nét'), oDoan('net', Object.entries(KHO.chat_luong).map(([m, c]) => [m, nhapHoa[m] ?? c.ten]), S.chat_luong, (m) => { S.chat_luong = m; veTa(); doi(); }), el('p', { class: 'mo nho cach' }, 'Nên vẽ nháp trước. Ưng rồi xuất nét hơn trong Thư viện, không tốn thêm lượt Claude.'))];
  },
  ph: () => {
    const x = cachLogo() ?? { goc: 'phai', mo_dau: false, ket: false };
    return [el('fieldset', {}, el('legend', {}, 'Hiệu ứng'), el('div', { class: 'luoi' }, Object.entries(KHO.hieu_ung).map(([k, h]) => oThe({ ten: 'hu', ma: k, chon: S.hieu_ung === k, hinh: `hinh/hu-${k}.jpg`, chu: h.ten, ta: { nhe: 'Hình sạch, êm mắt', vua: 'Bụi, tuyết, khói', ruc_ro: 'Chữ nổ, tia, pháo' }[k], dau: '✓', doi: () => { S.hieu_ung = k; doi(); } })))),
      KHO.chuyen_canh && el('fieldset', {}, el('legend', {}, 'Chuyển cảnh'), oDoan('cc', Object.entries(KHO.chuyen_canh).map(([m, t]) => [m, t.ten ?? t]), S.chuyen_canh, (m) => { S.chuyen_canh = m; doi(); })),
      truong('Kiểu quay', oChon(Object.entries(KHO.kieu_quay).map(([m, k]) => [m, k.ten]), S.kieu_quay, (m) => { S.kieu_quay = m; doi(); }, { name: 'kieu_quay' })),
      el('section', {}, el('h3', {}, 'Logo của bạn'), oLogo(x, () => { if (KHO.logo) Object.assign(KHO.logo, x); doi(); })), oModel(S.model, (m) => { S.model = m; doi(); })];
  },
};
/* Độ dài: chọn nhanh hoặc tự gõ phút và giây, không giới hạn. Nói trước số chương, giờ làm và chỗ trống cần có. */
const DAI_NHANH = [15, 30, 60, 180, 300, 600];
function oDai() {
  const ta = el('div', { class: 'dai-ta', id: 'dai-ta', 'aria-live': 'polite' }), chu = el('output', {}), so_ = (nhan, max, id) => el('input', { class: 'o', type: 'number', id, name: id, min: 0, max, step: 1, inputmode: 'numeric', 'aria-label': nhan });
  const phut = so_('Phút', 1440, 'dai-phut'), gi = so_('Giây', 59, 'dai-giay'), nhanh = el('div', { class: 'dai-nhanh', role: 'group', 'aria-label': 'Chọn nhanh độ dài' });
  const dienO = () => { phut.value = Math.floor(S.dai / 60); gi.value = S.dai % 60; };
  const ve = () => {
    const u = uocPhim(S), dai = laDai(S.dai), con = TT.trong_gb, thieu = con !== undefined && con !== null && u.byte / 1e9 > con - 1;
    chu.textContent = daiPhim(S.dai); nhanh.replaceChildren(...DAI_NHANH.map((d) => el('button', { type: 'button', class: 'nut', 'aria-pressed': String(S.dai === d), onclick: (e) => { dat(d); dienO(); $$('button', nhanh)[DAI_NHANH.indexOf(d)].focus(); } }, daiPhim(d))));
    ta.replaceChildren(...[
      el('p', { class: 'mo nho' }, dai ? `Phim dài được chia chừng ${u.chuong} chương. Claude lập dàn ý cả phim, viết rồi vẽ từng chương, sau đó app nối lại thành một phim. Chương nào xong được cất ngay, tắt máy giữa chừng vẫn làm tiếp được.` : `Chừng ${Math.max(1, Math.round(S.dai / 2.5))} cú máy.`),
      el('p', { class: 'nho' }, `${u.giay === null ? `${dai ? `Riêng phần Claude viết chừng ${lau(u.viet)}. ` : ''}Giờ vẽ thì chưa ước được vì máy này chưa vẽ phim nào.` : `Làm mất khoảng ${lau(Math.max(60, Math.round(u.giay / 60) * 60))} trên máy này.`} Cần khoảng ${nang(u.byte)} ổ đĩa${con ? `, máy còn ${nang(con * 2 ** 30)}` : ''}.${dai ? ` Dùng khoảng ${u.chuong + 1} lượt Claude.` : ''}`),
      KHO.chat_luong[S.chat_luong].nhac_nho && el('p', { class: KHO.chat_luong[S.chat_luong].nhac_nho.nang ? 'loi' : 'nho', id: 'nhac-nho' }, KHO.chat_luong[S.chat_luong].nhac_nho.chu),
      quaMuc() && el('p', { class: 'loi' }, quaMuc()),
      thieu && el('p', { class: 'loi' }, 'Ổ đĩa có thể không đủ chỗ. Dọn bớt, giảm độ nét, hoặc làm phim ngắn hơn.'),
      S.dai > 600 && el('p', { class: 'dai-canh' }, `Phim rất dài: máy phải bật suốt ${u.giay === null ? 'nhiều giờ' : `khoảng ${lau(u.giay)}`}, tài khoản Claude có thể hết lượt giữa chừng. Khi đó app dừng ở chương đang làm, có lượt lại thì bấm Làm lại để đi tiếp. Nên thử một phim 1 phút trước.`),
    ].filter(Boolean));
  };
  const dat = (n) => { S.dai = Math.min(KHO.dai.max, Math.max(KHO.dai.min, n)); ve(); doi(); }, go = () => { const n = (Math.floor(+phut.value) || 0) * 60 + (Math.floor(+gi.value) || 0); ngan.hidden = n >= KHO.dai.min; if (ngan.hidden) dat(n); };
  // Gõ phút 0 rồi mới sang ô giây: chỉ điền lại số khi đã rời cả hai ô.
  const ngan = el('p', { class: 'loi', role: 'status', hidden: true }, `Phim ngắn nhất ${KHO.dai.min} giây.`), cum = el('div', { class: 'dai-go', oninput: go, onfocusout: (e) => { if (!cum.contains(e.relatedTarget)) { dienO(); ngan.hidden = true; } } }, el('label', {}, phut, el('span', {}, 'phút')), el('label', {}, gi, el('span', {}, 'giây')));
  dienO(); ve();
  return { ve, o: el('section', { class: 'o-dai' }, el('h3', {}, 'Độ dài: ', chu), nhanh, cum, ngan, ta) };
}
function tepGiong(c, i) {
  const f = el('input', { type: 'file', accept: 'audio/*,.wav', 'aria-label': `Gắn giọng thu cho câu ${i + 1}`, onchange: async () => { const t = f.files[0]; if (!t) return; chu.textContent = 'Đang đọc tệp'; try { c.wav = await sangWav(t); c.tep = t.name; c.tung = false; c.cu = undefined; const nang = S.thoai.reduce((a, x) => a + (x.wav?.length ?? 0), 0); if (nang > 38e6) { c.wav = null; c.tep = ''; throw new Error('Tổng giọng thu của một phim tối đa khoảng 5 phút. Hãy cắt ngắn câu này rồi gắn lại.'); } } catch (e) { c.wav = null; c.tep = ''; baoLoi(e); } doi(); veTo(); } }), chu = el('span', {}, c.wav ? c.tep : c.cu ? 'Dùng lại giọng thu của phim cũ' : c.tung ? 'Câu này từng có giọng thu, bấm để gắn lại' : 'Gắn giọng thu sẵn');
  return el('div', { class: `cau-tep${c.tung && !c.wav ? ' thieu' : ''}` }, el('label', { class: 'tep-nut' }, ic(c.wav || c.cu ? 'v' : 'loa'), chu, f), (c.wav || c.cu) && el('button', { type: 'button', class: 'nut trong-nen', onclick: () => { c.wav = null; c.tep = ''; c.cu = undefined; doi(); veTo(); } }, 'Bỏ giọng này'), c.tung && !c.wav && el('button', { type: 'button', class: 'nut trong-nen', onclick: () => { c.tung = false; doi(); veTo(); } }, 'Thôi, không cần giọng'));
}

/* ── Gửi ── */
async function gui(e, chapNhan = false) {
  e?.preventDefault(); const loi = $('#loi-loi'), n = $('#lam'); if (n.disabled) return; // đang gửi mà bấm Ctrl + Enter lần nữa
  boMonMau(); const bl = (t) => { loi.textContent = t; loi.hidden = false; };
  if (!S.ke.trim()) { bl('Kể một câu trước đã, ví dụ ai làm gì, ở đâu.'); $('#loi-ke').setAttribute('aria-invalid', 'true'); return $('#loi-ke').focus(); }
  if (TT.mat) return bl('App đang mất kết nối. Mở lại app rồi bấm Làm phim, lời kể vẫn còn.');
  if (TT.moi_truong && !TT.moi_truong.san && conThieu().length) { // vừa cài hoặc đăng nhập xong ở cửa sổ khác thì app chưa biết: xem lại rồi mới nói là thiếu
    n.disabled = true; n.textContent = 'Đang xem lại máy'; try { await lenh(() => api.kiemMay()); } catch (x) { return bl(x.message); } finally { n.disabled = false; n.textContent = 'Làm phim'; }
    if (!TT.moi_truong.san && conThieu().length) return hoiThieu();
  }
  if (dangDua.size) {
    n.disabled = true; n.textContent = 'Đang đưa nhạc vào phim'; let hong; try { hong = (await Promise.all(dangDua)).find(Boolean); } finally { n.disabled = false; n.textContent = 'Làm phim'; } if (hong) return bl(hong);
  }
  const qua = quaMuc(); if (qua) return bl(qua);
  const mat = S.thoai.filter((c) => c.tung && !c.wav).length;
  if (mat && !chapNhan) return hoi({ ten: 'Còn câu chưa có giọng thu', than: el('p', {}, `${mat} câu thoại từng gắn giọng thu, giờ chưa có tệp. Làm luôn thì ${TT.giong?.co === false ? 'câu đó không có tiếng' : 'app tự đọc câu có chữ và bỏ câu không có chữ'}.`), nut: 'Cứ làm phim', dong: 'Để gắn lại', lam: () => { setTimeout(() => gui(null, true)); } });
  n.disabled = true; n.textContent = 'Đang gửi';
  try {
    const r = await lenh(() => api.taoPhim(yeuCau())), giu = { ...Object.fromEntries(GIU.map((k) => [k, S[k]])), dai: daiRieng() };
    Object.assign(S, TRANG(), giu); truoc = null; dauDien = ''; ghiNhap(); ghiTruoc(); docTo('Đã nhận chuyện của bạn'); location.hash = `#dang-ve/${r.id}`;
  } catch (x) { bl(x.message); } finally { n.disabled = false; n.textContent = 'Làm phim'; }
}
function hoiThieu() {
  const b3 = baBuoc().filter((b) => !b.xong), dau = b3[0];
  hoi({ ten: `Còn ${b3.length} bước nữa`, than: [el('p', {}, 'Máy chưa đủ để làm phim. Lời kể của bạn đã được lưu, xong các bước này bấm Làm phim là chạy.'), el('ol', { class: 'buoc-ds' }, b3.map((b) => el('li', {}, b.ten)))], nut: TT.cai.chay && dau.viec === 'bo' ? 'Xem tiến độ cài' : dau.chu, lam: () => (TT.cai.chay ? void (location.hash = '#cai-dat') : lamBuoc(dau)) });
}
