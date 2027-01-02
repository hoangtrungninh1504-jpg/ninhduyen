// Trạng thái chung: danh sách phim, tình trạng máy, kho. Hỏi máy chủ theo nhịp rồi báo cho trang đang mở.
import { LoiMang, api } from './api.js';
import { bao, hoaDau, lau, locTim, nho } from './chung.js';

export const TT = { viec: [], moi_truong: null, dang_kiem: false, cai: { chay: false }, giong: null, mat: false, dang_xoa: null };
export let KHO = null, TN = { mon: [], rac: [], gioi_han: {} };
/** Phim đã xong, dung lượng, phim mất tệp video, thùng rác. Chỉ tải lại khi máy chủ báo thư viện đổi. */
export let TV = { dung_luong: {}, mat_tep: [], thung_rac: [], giu_ngay: 30, viec: [], phien_ban: null };
const nghe = new Set();
/** f(loại): 'trang-thai' mỗi nhịp, 'kho' khi kho đổi, 'mang' khi mất hoặc nối lại. Trả về hàm gỡ. */
export const theoDoi = (f) => { nghe.add(f); return () => nghe.delete(f); };
export const phat = (loai) => { for (const f of [...nghe]) try { f(loai); } catch (e) { console.error(e); } };

/** Chữ dưới thanh cài: có phần trăm thì ghi phần trăm, không thì đếm giây đang chạy và nói thường mất bao lâu. */
export function chuCai(t, nay = Date.now()) {
  if (!t) return ''; if (t.phan != null) return `${Math.round(t.phan * 100)}%${t.chu ? `, ${t.chu}` : ''}`;
  const s = Math.max(0, Math.floor((nay - (t.tu ?? nay)) / 1000)); return [t.chu && t.chu.replace(/[^.!?]$/, '$&.'), `Đang chạy, đã ${s < 60 ? `${s} giây` : `${Math.floor(s / 60)} phút ${s % 60} giây`}.`, t.thuong].filter(Boolean).join(' ');
}

/* ── Phim ── */
export const DANG = new Set(['cho', 'claude', 'render']);
export const layViec = (id) => TT.viec.find((v) => v.id === id);
export const dangLam = () => TT.viec.find((v) => v.trang_thai === 'claude' || v.trang_thai === 'render') ?? TT.viec.filter((v) => v.trang_thai === 'cho').sort((a, b) => (a.cho_thu ?? 0) - (b.cho_thu ?? 0))[0];
export const phimXong = () => TT.viec.filter((v) => v.trang_thai === 'xong').sort((a, b) => (b.xong_luc ?? b.tao_luc) - (a.xong_luc ?? a.tao_luc));
export const tenPhim = (v) => v.tieu_de || 'Phim';
/** Mọi bản sửa, bản xuất của một phim chung một nhóm. */
export const nhomCua = (v) => v.nhom ?? v.id;
export const cungPhim = (nhom) => TT.viec.filter((x) => nhomCua(x) === nhom);
/** Gom các bản của cùng một phim: ban là bản đã xong, bản làm sau đứng trước (vẽ lại một bản cũ thì nó vẫn là bản cũ); dang là bản đang làm hoặc đang chờ. */
export function nhomPhim() {
  const m = new Map(); for (const v of phimXong()) (m.get(nhomCua(v)) ?? m.set(nhomCua(v), []).get(nhomCua(v))).push(v);
  const dang = new Map(TT.viec.filter((v) => DANG.has(v.trang_thai)).map((v) => [nhomCua(v), v])); return [...m].map(([nhom, ban]) => ({ nhom, ban: ban.sort((a, b) => b.tao_luc - a.tao_luc), dang: dang.get(nhom) }));
}
/** "Bản 2", hoặc "Bản 2, 1080p" cho bản xuất. Rỗng khi phim chỉ có một bản. */
export function nhanBan(v) { return cungPhim(nhomCua(v)).length > 1 ? `Bản ${v.ban ?? 1}${v.xuat ? `, ${tenNet(v)}` : ''}` : ''; }
export const matTep = (v) => TV.mat_tep.includes(v.id);
export const nangPhim = (ds) => ds.reduce((n, v) => n + (TV.dung_luong[v.id] ?? 0), 0);
export const tenNet = (v) => ({ nhap: 'Nháp' })[v.chat_luong] ?? KHO?.chat_luong?.[v.chat_luong]?.ten ?? v.chat_luong;
export const tiLe = (v) => ({ doc: 9 / 16, vuong: 1 })[v?.ti_le] ?? 16 / 9;
/** Giai đoạn để vẽ màn: cho | viet | dung | ve | ghep | duyet | xong | loi | huy | gian_doan */
export function giaiDoan(v) {
  if (v.trang_thai === 'claude') return 'viet';
  if (v.trang_thai !== 'render') return v.trang_thai;
  if (v.chuong) return /ghép|trộn/i.test(v.buoc ?? '') ? 'ghep' : /vẽ từng khung|đang cất/i.test(v.buoc ?? '') ? 've' : 'dung';
  if (v.ghep || /ghép|trộn/i.test(v.buoc ?? '') || (v.tong && v.khung >= v.tong)) return 'ghep';
  return v.khung > 0 ? 've' : 'dung';
}
export const phanTram = (v) => (v.trang_thai === 'xong' ? 100 : v.tong ? Math.min(99, Math.floor(((v.khung ?? 0) / v.tong) * 100)) : 0);

/* ── Kho: nhân vật, bối cảnh thành một danh sách chung ── */
const MAU_HINH = /^(?:mau_[a-z_]+|ho|soi|te|sau|dom_dom|lam_lam|bac_buyt|cuu_hoa|ben_ut|gio|xe_may|xe_dap|canh_sat|cuu_thuong|may_xuc|tau_hoa|may_bay|thuyen|quai_[a-z_]+|rung|pho)$/;
/** Ngăn của diễn viên có tay chân (Người, Thú đi hai chân...); thú trên xe và xe biết nói thì rỗng. */
const nganDV = (loai) => KHO?.bang?.nhan_vat?.loai?.[loai]?.ngan ?? '';
const hinhSan = (ma, bc) => (MAU_HINH.test(ma) ? `hinh/${bc ? 'bc' : 'nv'}-${ma}.${bc ? 'jpg' : 'webp'}` : null);
const hinhRieng = (x) => (x.anh_trong ? `/anh-rieng/${x.ma}.trong.png?l=${x.luc}` : x.anh ? `/anh-rieng/${x.ma}.png?l=${x.luc}` : null);
const an = (ma) => !!KHO?.an?.includes(ma) || TN.mon.some((x) => x.ma === ma && x.an);
export function dsNhanVat({ caAn = false } = {}) {
  if (!KHO) return [];
  const m = (x, xe, nguon, dv = nganDV(x.loai)) => ({ ma: x.ma, ten: x.ten, tinh: x.tinh ?? '', xe, nguon, ngan: dv || (xe ? 'Xe biết nói' : 'Thú trên xe bánh lớn'), kieu: KHO.bang?.nhan_vat?.loai?.[x.loai]?.ten ?? '', dv: !!dv, pc: nguon === 'rieng' ? x.phong_cach ?? (x.loai === 'nan_mau' || x.nan_xe ? '' : 'ntv') : /^(qv_|mau_quai|quai_)/.test(x.ma) ? 'quai_vat' : 'ntv', hinh: nguon === 'rieng' ? hinhRieng(x) : dv ? `hinh/nv-${x.ma}.webp` : hinhSan(x.ma) ?? (x.anh ? `/anh/${x.ma}.png` : null), dung: nguon === 'rieng' ? !!x.anh_trong : !!dv || !!hinhSan(x.ma) }); // dung: hình tách nền, đứng được trên kệ và mép ô
  const mau = (KHO.mau ?? []).filter((x) => x.nhom === 'nhan_vat'), r = (KHO.rieng ?? []).filter((x) => x.nhom === 'nhan_vat');
  return [...r.map((x) => m(x, x.loai === 'xe', 'rieng')), ...KHO.thu.map((x) => m(x, false, 'san')), ...mau.filter((x) => x.loai === 'thu').map((x) => m(x, false, 'mau')), ...KHO.xe.map((x) => m(x, true, 'san')), ...mau.filter((x) => x.loai === 'xe').map((x) => m(x, true, 'mau')), ...mau.filter((x) => nganDV(x.loai)).map((x) => m(x, false, 'mau'))].filter((x) => caAn || !an(x.ma));
}
export function dsBoiCanh({ caAn = false } = {}) {
  if (!KHO) return [];
  const r = (KHO.rieng ?? []).filter((x) => x.nhom === 'boi_canh'), mau = (KHO.mau ?? []).filter((x) => x.nhom === 'boi_canh');
  return [...r.map((x) => ({ ma: x.ma, ten: x.ten, tinh: x.tinh ?? '', nguon: 'rieng', pho: x.loai === 'pho', hinh: hinhRieng(x) })), ...Object.entries(KHO.boi_canh ?? {}).filter(([m]) => m !== 'tu_chon').map(([ma, ten]) => ({ ma, ten: hoaDau(ten), tinh: '', nguon: 'san', pho: ma === 'pho', hinh: hinhSan(ma, true) })), ...mau.map((x) => ({ ma: x.ma, ten: x.ten, tinh: x.tinh, nguon: 'mau', pho: x.loai === 'pho', hinh: hinhSan(x.ma, true) }))].filter((x) => caAn || !an(x.ma));
}
/** Tìm cả trong bản chép công thức của phim, để phim cũ vẫn có tên sau khi món gốc bị xóa. */
export const layNV = (ma, v) => dsNhanVat({ caAn: true }).find((x) => x.ma === ma) ?? { ma, ten: v?.rieng?.[ma]?.ten ?? 'Nhân vật đã xóa', hinh: null, tinh: '' };
export const layBC = (ma) => dsBoiCanh({ caAn: true }).find((x) => x.ma === ma);
/** Tên các ngăn nhân vật đang có món, theo thứ tự hiện ra. */
export const nganNV = (ds) => { const co = new Set(ds.map((x) => x.ngan)); return [...new Set(['Người', 'Thú trên xe bánh lớn', 'Xe biết nói', ...Object.values(KHO.bang.nhan_vat.loai).map((l) => l.ngan)])].filter((k) => k && co.has(k)); };
export const HINH_DU = 'hinh/nv-ho.webp';

export const NGAN = [['nhan_vat', 'Nhân vật', 'nguoi', 'Tạo nhân vật'], ['boi_canh', 'Bối cảnh', 'nui', 'Tạo bối cảnh'], ['do_vat', 'Đồ vật 3D', 'kho', 'Thêm đồ vật'], ['dong_tac', 'Động tác', 'chay', 'Thêm động tác'], ['hinh_anh', 'Ảnh', 'anh', 'Thêm ảnh'], ['am_thanh', 'Âm thanh', 'loa', 'Thêm âm thanh'], ['logo', 'Logo', 'logo', 'Chọn ảnh logo']];
/** Các món của một ngăn. */
export function monNgan(k) {
  if (k === 'nhan_vat' || k === 'boi_canh') { const luc = new Map(TN.mon.map((x) => [x.ma, x])); return (k === 'nhan_vat' ? dsNhanVat() : dsBoiCanh()).map((x) => ({ ...luc.get(x.ma), ...x, muc: k })); }
  if (k === 'logo') return KHO.logo ? [{ ma: 'logo', muc: k, ten: 'Logo của bạn', nguon: 'rieng', hinh: api.uLogo(KHO.logo) }] : [];
  if (k === 'am_thanh') { const ct = new Map(dsAm().map((x) => [x.ma, x])); return TN.mon.filter((x) => x.muc === k).map((x) => ({ ...ct.get(x.ma), ...x })); }
  return TN.mon.filter((x) => x.muc === k && !(k === 'do_vat' && x.an)).map((x) => ({ ...x, hinh: x.anh })).sort((a, b) => (b.nguon === 'rieng') - (a.nguon === 'rieng')); // món của người dùng đứng trước món có sẵn
}
export const dsAm = () => KHO?.am.ds ?? [];
/** Ngăn nhân vật gộp nhiều loại ("Robot, quái vật, khách vũ trụ") nên tên ngăn chỉ dùng khi không món nào khớp tên, tính cách hay đúng loại của nó. */
export const timMon = (ds, q) => { const ra = locTim(ds, q, (x) => `${x.ten} ${x.tinh ?? ''} ${x.kieu || (x.ngan ?? '')}`); return ra.length ? ra : locTim(ds, q, (x) => x.ngan ?? ''); };

export async function taiKho() {
  [KHO, TN] = await Promise.all([api.kho(), api.khoTn()]); phat('kho');
}

/** Máy ít bộ nhớ làm từng việc nặng một: câu cho chỗ đang phải chờ. */
export const cauCho = (ten) => `Đang chờ ${ten} xong. Máy này ít bộ nhớ nên app làm từng việc nặng một.`;

/* ── Máy đã đủ chưa ── */
export const conThieu = () => (TT.moi_truong?.muc ?? []).filter((m) => !m.tot && m.ma !== 'may_ve');
/** Ba bước cho người mở app lần đầu. */
export function baBuoc() {
  const m = TT.moi_truong?.muc; if (!m) return null;
  const c = m.find((x) => x.ma === 'claude'), chuaCai = c && !c.tot && c.nut?.viec !== 'dang-nhap', khac = conThieu().filter((x) => x.ma !== 'claude');
  return [{ ten: 'Cài Claude Code', xong: !chuaCai, viec: 'cai', chu: c?.nut?.chu ?? 'Xem cách cài', muc: c }, { ten: 'Đăng nhập Claude', xong: !!c?.tot, viec: 'dang-nhap', chu: 'Đăng nhập Claude', muc: c }, { ten: 'Tải bộ dựng hình', xong: !khac.length, viec: 'bo', chu: 'Cài phần còn thiếu', muc: khac[0] }];
}

/* ── Hỏi máy chủ theo nhịp ── */
let hen = null, dangHoi = false, thoi = false, truoc = new Map(), lanDau = true;
export let chuaXem = nho.doc('chua-xem');
export const daXem = (id) => { if (!id || chuaXem === id) { chuaXem = null; nho.ghi('chua-xem', null); phat('trang-thai'); } };
let khiXong = () => {}; export const datKhiXong = (f) => { khiXong = f; };

/** Mở Thư viện thì đọc lại dung lượng và tệp còn hay mất, vì người dùng có thể vừa dọn thư mục phim. */
export async function taiThuVien() { try { TV = await api.thuVien(); phat('trang-thai'); } catch { /* lượt hỏi sau báo mất kết nối */ } }

export async function capNhat() {
  if (dangHoi) return; dangHoi = true; clearTimeout(hen);
  try {
    const m = await api.trangThai();
    // Máy chậm, nhiều phim: đọc cả thư viện mất hàng chục giây. Trang không cần phim cũ thì hiện trước, phim cũ tới sau.
    if (!KHO && /^(#(lam-phim|kho|cai-dat)?(\/.*)?)?$/.test(location.hash)) { Object.assign(TT, m); await taiKho(); }
    if (m.thu_vien !== TV.phien_ban) TV = await api.thuVien();
    const xong = new Set(TV.viec.map((v) => v.id)); Object.assign(TT, m, { viec: [...m.viec.filter((v) => !xong.has(v.id)), ...TV.viec] }); // phim vừa xong giữa hai lần hỏi có thể nằm ở cả hai
    if (!KHO) await taiKho();
    if (TT.mat) { TT.mat = false; phat('mang'); bao('Đã nối lại với app.'); taiKho().catch(() => {}); }
    if (!lanDau) for (const v of TT.viec) { const c = truoc.get(v.id); if (c && c !== v.trang_thai && ['xong', 'loi', 'duyet'].includes(v.trang_thai) && DANG.has(c)) { if (v.trang_thai === 'xong') { chuaXem = v.id; nho.ghi('chua-xem', v.id); } khiXong(v); } }
    truoc = new Map(TT.viec.map((v) => [v.id, v.trang_thai])); lanDau = false;
    phat('trang-thai');
  } catch (e) {
    if (!TT.mat) { TT.mat = true; phat('mang'); }
    if (!(e instanceof LoiMang)) console.error(e);
  } finally { dangHoi = false; if (!thoi) hen = setTimeout(capNhat, TT.mat ? 2000 : dangLam() || TT.dang_xoa || TT.cai.chay || TT.dang_kiem || !TT.moi_truong ? 1000 : 4000); }
}
document.addEventListener('visibilitychange', () => { if (!document.hidden && !thoi) capNhat(); });
/** App đã tắt thì thôi hỏi. */
export function thoiHoi() { thoi = true; clearTimeout(hen); }
/** Gửi lệnh xong thì hỏi lại ngay để trang không đứng yên. Đang có lượt hỏi dở thì chờ nó, để chắc chắn thấy dữ liệu sau lệnh. */
export async function lenh(f) { const r = await f(); while (dangHoi) await new Promise((x) => setTimeout(x, 20)); await capNhat(); return r; }

/** Giờ từng chặng của một phim vừa làm, để người dùng thấy lâu ở đâu. Phim cũ chưa có số đo thì để trống. */
export function tachGio(v) {
  const c = v.chang; if (!c) return ''; const ds = [['Claude viết', c.viet], ['chờ xem thử', c.xem], ['dựng cảnh', c.dung], ['vẽ', c.ve], ['ghép tiếng, phụ đề', c.ghep]].filter(([, x]) => x > 0).map(([t, x]) => `${t} ${lau(x)}`);
  return ds.length ? `Từng chặng: ${ds.join(', ')}.${c.dau ? ` Bản xem trước có sau ${lau(c.dau)}.` : ''}` : '';
}

/** Số giây cần để nói hết các câu thoại, cùng cách tính với giayNoi trong kho.mjs của máy chủ. anh: phim nói tiếng Anh, một từ có thể nhiều tiếng. */
const CHU_VIET = /[àáâãèéêìíòóôõùúýăđĩũơưạ-ỹ]/, LA_VIET = /[fjwz]|(?<![cn])h$|(?<!n)g$|[bdklqrsvx]$|[aeiouy][^aeiouy]+[aeiouy]/;
const laCauViet = (s) => { const tu = s.normalize('NFC').toLowerCase().match(/\p{L}+/gu) ?? [], v = tu.filter((t) => CHU_VIET.test(t)).length; return v > 0 && v * 5 >= tu.length * 2 && v > tu.filter((t) => !CHU_VIET.test(t) && LA_VIET.test(t)).length; };
const soTiengAnh = (tu) => (tu.toLowerCase().replaceAll('đ', 'd').normalize('NFD').replace(/[^a-z\d\s-]/g, '').match(/[a-z]+|\d/g) ?? [tu]).reduce((n, m) => {
  m = m.replace(/^(some|every)(?=.)/, (x) => ({ some: 'som', every: 'evry' })[x]).replace(/(?<![tscx])ia|(?<![tscxgl])io|^lio/g, (x) => `${x.slice(0, -1)}h${x.at(-1)}`); const k = (s) => s.match(/[aeiouy]+/g)?.length ?? 1;
  return n + (k(m) > 1 ? k(m.replace(/(?<=[^aeiouyl])e$|(?<=[aeiouy]l)e$|(?<=[^aeiouytd])e(?=d$)|(?<=[^aeiouysxzcgh])e(?=s$)/g, '')) : 1); }, 0);
export const giayThoai = (ds, anh = false) => ds.reduce((n, { loi, wav, cu }) => { const t = wav || cu ? [] : loi.split(/\s+/).filter(Boolean), dem = anh && !laCauViet(loi) ? soTiengAnh : () => 1; return n + (t.length ? t.filter((x) => /[\p{L}\p{N}]/u.test(x)).reduce((a, x) => a + dem(x), 0) / 4.6 + t.filter((x) => /[,.!?…:;]$/.test(x)).length * .28 + .1 : 0); }, 0);

/** Phim dài hơn một cảnh thì chia chương. */
export const laDai = (dai) => dai > (KHO?.dai.canh ?? 30);
export const gioiHan = (dai) => KHO.gioi_han[laDai(dai) ? 'dai' : 'ngan'];
const soChuong = (dai) => (laDai(dai) ? Math.max(Math.ceil(dai / KHO.dai.canh), Math.round(dai / 22)) : 1);
/** Megabyte cho mỗi phút phim khi máy chưa có phim nào cùng độ nét để đo. */
const NANG_PHUT = { nhap: 25, dep: 130, '2k': 220, '4k': 400 };
/** Ước cả phim trước khi bấm: { giay (null khi máy chưa vẽ phim nào), viet, byte, chuong }. Phim dài giữ thêm một bản của từng chương để sau này sửa chương nào vẽ lại chương đó. */
export function uocPhim(x) {
  const n = soChuong(x.dai), ve = uocVe(x), viet = uocViet() ?? 240, do_ = TT.viec.filter((v) => v.trang_thai === 'xong' && !v.ghep && v.chat_luong === x.chat_luong && v.dai >= 5 && TV.dung_luong[v.id] > 1e5).slice(0, 6).map((v) => TV.dung_luong[v.id] / v.dai / (v.chuong ? 2 : 1));
  const cung = n > 1 ? Math.max(1, Math.min(TT.so_luong?.chon ?? 1, TT.so_luong?.may ?? 1, n / 3)) : 1; // chừng ba chương mới đổi nơi một lần, mà chương cùng nơi phải viết lần lượt
  const moi = do_.length ? do_.reduce((a, b) => a + b, 0) / do_.length : (NANG_PHUT[x.chat_luong] ?? 130) * 1e6 / 60;
  return { chuong: n, viet: Math.round(viet * (n > 1 ? n / cung + .5 : 1) / 60) * 60, giay: ve === null ? null : ve + viet * n / cung + (n > 1 ? viet / 2 + x.dai * .15 : 0), byte: moi * x.dai * (n > 1 ? 2.1 : 1) };
}

/** Ước thời gian vẽ theo phim cùng kiểu máy vẽ đã làm trên máy này. */
export function uocVe({ dai, chat_luong, ti_le }) {
  if (!KHO) return null;
  const mt = TT.moi_truong, nhanh = mt ? mt.kieu_ve !== 'ky' && mt.ve_nhanh !== false : true, C = KHO.chat_luong, cung = TT.viec.filter((v) => v.giay_khung && (v.may === 'NHANH') === nhanh && C[v.chat_luong]);
  const nang = (m, net) => C[m].rong * C[m].cao * (nhanh ? 1 : C[m].mau) * (m === 'nhap' && net ? 4 : 1), x = cung.find((v) => v.chat_luong === chat_luong) ?? cung[0]; if (!x || !C[chat_luong]) return null;
  return (x.giay_dung ?? 0) * soChuong(dai) + dai * 24 * x.giay_khung * (x.chat_luong === chat_luong && !!x.nhap_net === !!TT.nhap_net ? 1 : Math.max(1, nang(chat_luong, TT.nhap_net) / nang(x.chat_luong, x.nhap_net))) * (ti_le === 'vuong' ? .7 : 1);
}
export const uocViet = () => { const ds = TT.viec.filter((v) => v.giay_viet > 5).slice(0, 5); return ds.length ? ds.reduce((a, v) => a + v.giay_viet, 0) / ds.length : null; };

/** Claude ghi giờ có lượt lại bằng tiếng Anh ("resets 3pm", "resets Jan 5, 3:30pm") hoặc bằng số giây. */
function gioLai(s) {
  const m = /resets?\s+(?:at\s+)?(?:([a-z]{3})[a-z]*\s+(\d{1,2}),?\s+(?:at\s+)?)?(\d{1,2})(?::(\d\d))?\s*(am|pm)/i.exec(s), e = /\|(\d{10})\b/.exec(s), th = m?.[1] ? 'janfebmaraprmayjunjulaugsepoctnovdec'.indexOf(m[1].toLowerCase()) / 3 + 1 : 0; let g = '';
  if (m) g = `${m[3] % 12 + (/pm/i.test(m[5]) ? 12 : 0)} giờ${+m[4] ? ` ${m[4]}` : ''}${th >= 1 ? ` ngày ${m[2]} tháng ${th}` : ''}`;
  else if (e) { const d = new Date(e[1] * 1000); g = `${d.getHours()} giờ${d.getMinutes() ? ` ${d.getMinutes()}` : ''} ngày ${d.getDate()} tháng ${d.getMonth() + 1}`; }
  return g ? `Có lượt lại lúc ${g}, tới giờ đó thì bấm Làm lại.` : 'Chờ tới giờ có lượt lại rồi bấm Làm lại.';
}
/** Mã lỗi của máy chủ thành { mã, câu ngắn, chi tiết }. Mã lạ, phim lỗi từ bản cũ chưa có mã: hiện nguyên câu máy chủ. */
export function docLoi(v) {
  const CAU = { dung: 'Claude dừng giữa chừng. Chờ một chút rồi bấm Làm lại.', dang_nhap: 'Claude chưa đăng nhập, hoặc lần đăng nhập trước đã hết hạn.', chua_cai: 'Máy còn thiếu một phần nên chưa làm phim được.', het_luot: `Tài khoản Claude đã dùng hết lượt cho lúc này. ${gioLai(`${v.loi} ${v.loi_ky_thuat ?? ''}`)}`, model: 'Tài khoản chưa dùng được loại Claude đã chọn. Để app tự chọn là được.', mang: 'Chưa nối được tới Claude. Xem lại mạng, chờ vài phút rồi bấm Làm lại.', het_dia: 'Ổ đĩa đã đầy. Dọn bớt chỗ trống rồi bấm Làm lại.', canh: 'Claude viết cảnh này chưa chạy được, dù đã tự sửa một lần. Bấm Làm lại để viết lại, hoặc kể ngắn hơn.' };
  if (v.chuong?.tong) { // phim dài: nói rõ chương nào, và phần đã xong không mất
    const giu = v.chuong.xong ? ` ${v.chuong.xong} trên ${v.chuong.tong} chương đã xong vẫn còn nguyên.` : '';
    CAU.canh = v.chuong.nay ? `Chương ${v.chuong.nay} (${v.chuong.ten}) chưa chạy được, dù Claude đã tự sửa một lần.${giu} Bấm Làm tiếp để viết lại riêng chương này.` : v.loi; for (const k of ['het_luot', 'mang', 'dung', 'het_dia']) CAU[k] += giu;
  }
  const cau = CAU[v.ma_loi] ?? v.loi; return { ma: v.ma_loi, cau: v.chuong && v.co_canh ? cau?.replaceAll('Làm lại', 'Làm tiếp') : cau, chiTiet: v.loi_ky_thuat ?? '' };
}
