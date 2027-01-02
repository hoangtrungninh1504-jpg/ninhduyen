// Kho nhân vật gốc và cách kiểm tra yêu cầu người dùng gửi lên.
import { BANG_DV, laLoaiDV, MAU, nhacMau } from './mau_san.mjs';

import { duongViec } from './ma_viec.mjs';
import { monDongTac, nhacDongTac } from './dong_tac_kho.mjs';
import { nhacDoSan } from './do_san.mjs';
export const THU = {
  ho: { ten: 'Hổ Vằn Lửa', tinh: 'Gầm gừ, thích thể hiện' },
  soi: { ten: 'Sói Khói', tinh: 'Ranh mãnh, hay cười nham hiểm' },
  te: { ten: 'Tê Đá Tảng', tinh: 'Chậm mà chắc, nóng tính' },
  sau: { ten: 'Sấu Đầm Lầy', tinh: 'Lì lợm, khoái rình rập' },
};
export const XE = {
  dom_dom: { ten: 'Đom Đóm', tinh: 'Xe bọ tí hon dũng cảm' },
  lam_lam: { ten: 'Lam Lam', tinh: 'Xe lam hay chuyện' },
  bac_buyt: { ten: 'Bác Buýt', tinh: 'Buýt già hiền hậu, ria mép' },
  cuu_hoa: { ten: 'Lửa Nhỏ', tinh: 'Xe cứu hỏa hăng hái' },
  ben_ut: { ten: 'Bến Út', tinh: 'Xe ben cau có' },
  gio: { ten: 'Gió', tinh: 'Xe mui trần điệu đà' },
  xe_may: { ten: 'Bé Ga', tinh: 'Xe máy tay ga nhí nhảnh' },
  xe_dap: { ten: 'Cút Kít', tinh: 'Xe đạp có giỏ hoa, hiền lành' },
  canh_sat: { ten: 'Chú Tuần Tra', tinh: 'Xe cảnh sát nghiêm mà tốt bụng' },
  cuu_thuong: { ten: 'Cô Cứu Thương', tinh: 'Xe cứu thương ân cần, luôn vội' },
  may_xuc: { ten: 'Bác Máy Xúc', tinh: 'Máy xúc khỏe, thật thà' },
  quai_thu: { ten: 'Quái Lửa', tinh: 'Xe quái thú bánh lớn, mặt dữ, thích đua và gầm' },
  quai_buyt: { ten: 'Buýt Ác Mộng', tinh: 'Xe buýt quái vật khổng lồ, hai tay cưa, cười khùng khục' },
  quai_ham_doc: { ten: 'Hàm Độc', tinh: 'Quái vật hàm há khổng lồ, háu ăn, rít lên' },
  quai_cop: { ten: 'Võ Sĩ Cọp', tinh: 'Xe cẩu quái vật sọc cọp, lì lợm mà thật thà' },
  quai_bac_do: { ten: 'Bác Đỏ', tinh: 'Bán tải già khổng lồ, gắt gỏng mà tốt bụng' },
  tau_hoa: { ten: 'Xình Xịch', tinh: 'Tàu hỏa vui tính, đúng giờ' },
  may_bay: { ten: 'Bồng Bềnh', tinh: 'Máy bay cánh quạt mơ mộng' },
  thuyen: { ten: 'Lướt Sóng', tinh: 'Thuyền gỗ cưỡi con sóng riêng' },
};
/** Món người dùng tự tạo, mã -> công thức. Xưởng (tu_tao.mjs) giữ bảng này luôn mới. */
export const RIENG = new Map();
/** Đồ vật và hình ảnh người dùng thêm vào, mã -> thẻ. AN: món có sẵn đang ẩn. Kho tài nguyên (kho_tai_nguyen.mjs) giữ cả hai luôn mới. */
export const TN = new Map(), AN = new Set();
export const TN_MOI_LAN = 8, TN_MOI_PHIM = 12;
/** Món tự tạo hoặc mẫu có sẵn (mã mau_...): cả hai đều là công thức. */
const monCua = (m) => RIENG.get(m) ?? MAU.get(m);
const rieng = (m, nhom, loai) => { const c = typeof m === 'string' ? monCua(m) : null; return c && c.nhom === nhom && (!loai || c.loai === loai) ? c : null; };
const laThu = (m) => typeof m === 'string' && (Object.hasOwn(THU, m) || !!rieng(m, 'nhan_vat', 'thu')), laXe = (m) => typeof m === 'string' && (Object.hasOwn(XE, m) || !!rieng(m, 'nhan_vat', 'xe'));
export const loaiDV = (m) => { const l = rieng(m, 'nhan_vat')?.loai; return laLoaiDV(l) ? l : null; };
export const laDV = (m, v) => laLoaiDV((v?.rieng?.[m] ?? rieng(m, 'nhan_vat'))?.loai);
/** Mã này là nhân vật dùng được trong phim v không, kể cả món tự tạo đã xóa khỏi kho mà phim còn giữ bản chép. loai: thu | xe. */
export const laNhanVat = (m, v, loai) => (loai === 'thu' ? laThu(m) : laXe(m)) || (v.rieng?.[m]?.nhom === 'nhan_vat' && v.rieng[m].loai === loai);
/** Âm trong kho, mã -> { ma, ten, loai, dai }. Kho âm (am_thanh.mjs) giữ bảng này luôn mới. */
export const AM = new Map();
export const LOAI_AM = { nhac: 'Nhạc', tieng_dong: 'Tiếng động', moi_truong: 'Môi trường', giong: 'Giọng ghi âm' };
/** Tiếng có sẵn trong bộ tạo âm, loại -> [{ ma, ten }]; am_thanh.mjs điền lúc mở app. */
export const AM_SAN = {};
export const AM_MOI_LAN = 12, AM_MOI_PHIM = 24;
export const BOI_CANH = { rung: 'đường rừng', pho: 'thành phố', tu_chon: 'để Claude chọn' };
/** Ô "Chuyển cảnh" trong Làm phim; nhac là câu đưa vào lời nhắc cho Claude. */
export const CHUYEN_CANH = {
  tu_chon: { ten: 'Claude chọn', nhac: 'bạn tự chọn theo mục 7 của hướng dẫn; trong một hành động liền mạch vẫn cắt thẳng' },
  cat: { ten: 'Cắt thẳng', nhac: "chỉ cắt thẳng: không gọi p.chuyen, không ghi vao, trừ khi câu chuyện hoặc yêu cầu sửa nói rõ một kiểu khác" },
  mo: { ten: 'Mờ dần', nhac: "êm và mờ dần: chỉ dùng 'hoa', 'den', 'trang' ở chỗ đổi nơi, qua thời gian, mở phim và kết phim; trong một hành động liền mạch vẫn cắt thẳng" },
  vui: { ten: 'Vui nhộn', nhac: "vui nhộn kiểu hoạt hình: dùng 'son', 'sao', 'soc', 'tron', 'lia' ở chỗ đổi nơi, đổi nhịp, mở phim và kết phim; mỗi phim 1 đến 3 kiểu, trong một hành động liền mạch vẫn cắt thẳng" },
};
/** Số bối cảnh nhiều nhất trong một phim: mỗi nơi phải dựng riêng nên thêm một lần chờ. */
export const NHIEU_BOI_CANH = 3;
export const CHAT_LUONG = {
  nhap: { ten: 'Nháp nhanh', rong: 640, cao: 360, mau: 8 },
  // Bản xuất từ 1080p trở lên. Hình càng to càng ít mẫu mỗi điểm vì bộ khử nhiễu có nhiều điểm hơn để dựa vào.
  dep: { ten: '1080p', rong: 1920, cao: 1080, mau: 32 },
  '2k': { ten: '2K', rong: 2560, cao: 1440, mau: 24 },
  '4k': { ten: '4K', rong: 3840, cao: 2160, mau: 16 },
};
/** Khung hình. Cỡ trong CHAT_LUONG là của khung ngang; khung dọc xoay lại, khung vuông lấy cạnh ngắn (nháp lấy 480 cho đủ rõ). */
export const TI_LE = { ngang: { ten: 'Ngang 16:9', ta: 'YouTube, tivi' }, doc: { ten: 'Dọc 9:16', ta: 'TikTok, Shorts, Reels' }, vuong: { ten: 'Vuông 1:1', ta: 'Facebook, Instagram' } };
export function coHinh(v) {
  const { rong, cao, mau } = v.nhap_net && v.chat_luong === 'nhap' ? { ...CHAT_LUONG.nhap, rong: 1280, cao: 720 } : CHAT_LUONG[v.chat_luong]; // nhap_net: máy có card vẽ nhanh thì bản nháp nét gấp đôi
  return v.ti_le === 'doc' ? [cao, rong, mau] : v.ti_le === 'vuong' ? [Math.max(cao, 480), Math.max(cao, 480), mau] : [rong, cao, mau];
}
/** Kiểu quay người dùng chọn; nhac là gợi ý cho Claude. */
export const KIEU_QUAY = {
  tu_dong: { ten: 'Tự động', nhac: '' },
  kich_tinh: { ten: 'Rượt đuổi kịch tính', nhac: 'cú ngắn 1 đến 2 giây, máy thấp sát đường, bám ngang và vụt qua, càng gần cao trào cắt càng nhanh. Hợp nhất: sat_banh, bam_ngang, ne_xe, vuot_dau, vut_qua, gan_xe' },
  dien_anh: { ten: 'Điện ảnh êm', nhac: 'cú 2,5 đến 4 giây, máy trượt chậm, đẩy vào hoặc vòng quanh nhẹ, không rung. Hợp nhất: bay, cau_xuong, day_vao, vong_quanh, qua_vai, keo_ra, cau_len' },
  hai_nhanh: { ten: 'Hài nhanh', nhac: 'cú 1 đến 2,5 giây, phóng nhanh vào mặt đúng lúc bất ngờ, xen cú phản ứng ngắn, giữ yên một nhịp trước câu chốt. Hợp nhất: zoom_nhanh, lia_nhanh, nghieng, ngang_mat, chong_mat' },
  tro_chuyen: { ten: 'Trò chuyện', nhac: 'mở bằng cú hai nhân vật, rồi mặt người nói xen mặt người nghe, máy gần như đứng yên khi đang nói. Hợp nhất: hai_nguoi, qua_vai, ngang_mat, day_vao, doi_net' },
};
/** Mức hiệu ứng của máy vẽ (nguon/hieu_ung.py). 'tat' chỉ dành cho phim cũ làm từ trước khi có hiệu ứng. */
export const HIEU_UNG = {
  nhe: { ten: 'Nhẹ', ta: 'ít khói bụi, ít nhòe; chỉ 1 hoặc 2 pha hành động, không quá 1 chữ lớn' },
  vua: { ten: 'Vừa', ta: 'cân bằng, theo đúng nhịp ở mục 5 của hướng dẫn' },
  ruc_ro: { ten: 'Rực rỡ', ta: 'nhiều khói lửa, màu mạnh; mỗi cú máy nên có một pha hành động hoặc hiệu ứng' },
};
/** Model viết cảnh, khóa là mã model truyền cho --model. Có bản mới thì thêm một dòng ở đây; mac_dinh thì không truyền --model. */
export const MODEL = {
  tu_dong: { ten: 'Tự động', nhom: '', ta: 'Cảnh ngắn dùng Sonnet 5.6; phim từ 12 giây, nhiều nhân vật hoặc nhiều chi tiết dùng Opus 5.6.' },
  'claude-opus-5-6': { ten: 'Opus 5.6', nhom: 'Opus', ta: 'Kỹ, hợp cảnh nhiều nhân vật và nhiều chi tiết. Thường lâu hơn và tốn hạn mức hơn Sonnet.' },
  'claude-opus-5-5': { ten: 'Opus 5.5', nhom: 'Opus', ta: 'Bản Opus trước.' },
  'claude-sonnet-5-6': { ten: 'Sonnet 5.6', nhom: 'Sonnet', ta: 'Cân bằng, hợp phần lớn cảnh phim.' },
  'claude-sonnet-5-5': { ten: 'Sonnet 5.5', nhom: 'Sonnet', ta: 'Bản Sonnet trước.' },
  'claude-fable-5-2': { ten: 'Fable 5.2', nhom: 'Fable', ta: 'Mạnh nhất, tốn hạn mức nhất. Chỉ nên dùng cho cảnh thật khó.' },
  mac_dinh: { ten: 'Theo Claude Code trên máy', nhom: '', ta: 'Dùng model đang đặt trong Claude Code của bạn.' },
  'claude-haiku-5-5': { ten: 'Haiku 5.5', nhom: 'Model nhẹ, ít dùng', ta: 'Nhanh và nhẹ, hợp cảnh ngắn, đơn giản.' },
  'claude-haiku-4-5': { ten: 'Haiku 4.5', nhom: 'Model nhẹ, ít dùng', ta: 'Bản Haiku trước.' },
};
export const docModel = (m) => { if (m === undefined || m === null || m === '') return 'tu_dong'; if (typeof m !== 'string' || !Object.hasOwn(MODEL, m)) throw new SaiYeuCau('Model không hợp lệ.'); return m; };

const BAC = ['claude-sonnet-5-6', 'claude-opus-5-6'];
/** Chế độ Tự động: chấm độ khó từ chính yêu cầu, không gọi thêm Claude. Lời tả ngắn không phải cảnh dễ: Claude phải tự nghĩ phần còn lại, nên không dùng model nhẹ nhất. loi = cảnh vừa hỏng. */
export function chonModel(v, { loi } = {}) {
  if (v.model !== 'tu_dong') return { model: v.model ?? 'mac_dinh', vi: '' };
  if (loi) return { model: BAC[1], vi: 'cảnh vừa gặp lỗi nên cần model kỹ hơn' };
  const so = v.nhan_vat.reduce((n, x) => n + (x.cuoi ? 2 : 1), 0), chu = v.prompt.length + (v.yeu_cau?.length ?? 0), thoai = v.loi_thoai.length;
  const diem = [
    [so >= 4 ? 2 : so === 3 ? 1 : 0, `${so} nhân vật`],
    [v.dai >= 12 ? 2 : 0, `dài ${v.dai} giây`],
    [thoai >= 5 ? 2 : thoai >= 3 ? 1 : 0, `${thoai} câu thoại`],
    [v.boi_canh_them?.length ? 1 : 0, `${1 + (v.boi_canh_them?.length ?? 0)} bối cảnh`],
    [chu >= 600 ? 2 : chu >= 300 ? 1 : 0, 'lời kể nhiều chi tiết'],
  ];
  const tong = diem.reduce((s, [d]) => s + d, 0), co = diem.filter(([d]) => d).map(([, t]) => t).join(', ');
  if (tong >= 2) return { model: BAC[1], vi: co };
  return { model: BAC[0], vi: co || 'cảnh ngắn' };
}
/** Một cảnh vẽ liền tối đa ngần này giây; phim dài hơn thì chia chương (phim_dai.mjs). max chỉ để chặn gõ nhầm. */
export const CANH_DAI = 30, DAI = { min: 2, max: 86400, canh: CANH_DAI };
export const laDai = (giay) => giay > CANH_DAI;
export const NHIEU_NHAT = 4;
/** Phim dài đi qua nhiều chương nên được nhiều diễn viên, nhiều nơi, nhiều câu thoại và lời kể dài hơn. */
/** Phim dài: [tới bao nhiêu giây, số câu thoại nhập tay, số chữ lời kể]. Phim càng dài càng nhận nhiều; trang Làm phim dùng đúng bảng này. */
const MUC_DAI = [[300, 100, 40000], [600, 250, 60000], [1800, 600, 100000], [3600, 1200, 200000], [DAI.max, 3000, 400000]];
export const gioiHan = (giay) => (laDai(giay) ? (([, thoai, ke]) => ({ nhan_vat: 12, dien_vien: 12, boi_canh: 12, thoai, ke, muc: MUC_DAI }))(MUC_DAI.find(([d]) => giay <= d) ?? MUC_DAI.at(-1)) : { nhan_vat: NHIEU_NHAT, dien_vien: 8, boi_canh: NHIEU_BOI_CANH, thoai: 12, ke: 6000 });
const saiDai = () => new SaiYeuCau('Độ dài phim phải là số giây chẵn, từ 2 giây đến 24 giờ.');
export const docDai = (n) => { const x = Number(n); if (!Number.isInteger(x) || x < DAI.min || x > DAI.max) throw saiDai(); return x; };
/** Phim giữ bản chép công thức (v.rieng), nên vẫn đọc được tên sau khi món gốc bị xóa. */
export const tenCua = (m, v) => (v?.rieng?.[m] ?? THU[m] ?? XE[m] ?? monCua(m)).ten;

export class SaiYeuCau extends Error {}
/** Cắt chữ mà không chẻ đôi biểu tượng cảm xúc nằm đúng chỗ cắt. */
export const catChu = (s, dai) => s.slice(0, dai).replace(/[\ud800-\udbff]$/, '');
const chu = (s, dai) => catChu(String(['string', 'number'].includes(typeof s) ? s : '').toWellFormed().normalize('NFC').replace(/[\u0000-\u0008\u000b-\u001f\u007f]/g, ' ').trim(), dai);

/** Chỉ nhận WAV PCM 16-bit vì noi_theo_tieng() đọc đúng loại đó. */
export function laWav16(b) {
  if (b.length < 44 || b.toString('latin1', 0, 4) !== 'RIFF' || b.toString('latin1', 8, 12) !== 'WAVE') return false;
  for (let i = 12; i + 24 <= b.length;) {
    const n = b.readUInt32LE(i + 4);
    if (b.toString('latin1', i, i + 4) === 'fmt ') return b.readUInt16LE(i + 8) === 1 && b.readUInt16LE(i + 22) === 16;
    i += 8 + n + (n & 1);
  }
  return false;
}

/** Tên dùng để dò trong lời kể: bỏ biểu tượng cảm xúc, vì tệp tên "Biển hội chợ 🎪.png" thì người ta vẫn kể là "Biển hội chợ". Tên chỉ có biểu tượng thì giữ nguyên. */
const HINH_CHU = '\\p{Extended_Pictographic}\\p{Emoji_Modifier}\\p{Regional_Indicator}\\u200d\\ufe0f\\u20e3';
const tenGoi = (ten) => { const n = ten.normalize('NFC'), g = n.replace(new RegExp(`[${HINH_CHU}]+`, 'gu'), ' ').replace(/\s+/g, ' ').trim(); return /[\p{L}\p{N}]/u.test(g) ? g : n; };
/** Mẫu tìm một tên; giữa hai chữ có thể xen biểu tượng. */
const mauTen = (ten) => ten.split(/\s+/).map((x) => x.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join(`[\\s${HINH_CHU}]+`);

/** Món tự tạo được gọi tên trong lời kể. Tên một tiếng (Bông, Đêm) dễ trùng từ thường nên chỉ nhận khi viết hoa, đúng dấu; tên từ hai tiếng thì gõ không dấu cũng nhận. */
export function monNhacTen(s) {
  const ke = String(s).normalize('NFC'), tron = boDauDai(ke);
  return [...RIENG.values()].filter((c) => {
    const ten = tenGoi(c.ten), mot = !/\s/.test(ten);
    if (mot) return [...ke.matchAll(new RegExp(`(?<![\\p{L}\\p{N}])${mauTen(ten)}(?![\\p{L}\\p{N}])`, 'giu'))].some(([m]) => !/^\p{Ll}/u.test(m));
    return [...tron.matchAll(new RegExp(`(?<![\\p{L}\\p{N}])${mauTen(boDauDai(ten))}(?![\\p{L}\\p{N}])`, 'giu'))].some(({ 0: m, index: i }) => cungTen(ke.slice(i, i + m.length), ten));
  });
}

/* ── Âm trong kho được gọi tên trong lời kể ──
   So từng tiếng một. Người dùng gõ có dấu hay không dấu, tên tệp dùng dấu cách, "_" hay "-" đều coi như nhau. */
const boDau = (s) => s.normalize('NFD').replace(/\p{M}/gu, '').replace(/đ/g, 'd').replace(/Đ/g, 'D').toLowerCase();
/** Dấu xếp theo thứ tự, để "hòa" và "hoà" là một. */
const coDau = (s) => boDau(s) + (s.normalize('NFD').match(/\p{M}|đ/giu) ?? []).map((c) => c.toLowerCase()).sort().join('');
const tachTieng = (s) => [...s.matchAll(/[\p{L}\p{M}\p{N}]+/gu)].map((m) => { const k = boDau(m[0]), d = coDau(m[0]); return { chu: m[0], k, d, tron: k === d, a: m.index, b: m.index + m[0].length }; });
/** Hai tiếng đều có dấu mà khác dấu thì là hai chữ khác nhau: "mưa" không phải "mùa". */
const giong = (x, y) => x.d === y.d || (x.k === y.k && (x.tron || y.tron));
/** Người này gõ có dấu: từ ba phần mười số tiếng trở lên mang dấu. Khi đó một chữ không dấu là viết đúng như vậy ("ngồi coi xe cộ"), không phải gõ tắt của "còi xe". */
const goCoDau = (T) => T.filter((t) => !t.tron).length >= Math.max(1, T.length * .3);
/** Chữ trong lời kể có phải đúng tên đó không, tính cả khi gõ không dấu. */
const cungTen = (chu, ten) => { const a = tachTieng(chu), b = tachTieng(ten); return a.length === b.length && a.every((x, i) => giong(x, b[i])); };
const CHI_AM = 'am|tieng|nhac|bai|hat|tep|file|giong|thanh', CHI_AM_CO_DAU = /^(?:tiếng|tieng|âm|am|thanh|nhạc|nhac|bài|bai|hát|hat|tệp|tep|file|giọng|giong)$/iu, LAY = /^(?:lay|dung|them|mo|bat|phat|chon|chen|ghep)$/, NOI = /^(?:và|va|với|cùng|cung|hoặc|hoac|rồi|roi|cả|lẫn)$/iu;
const DUOI_AM = /^\.(?:mp[234]|mpga|m4[abrv]|wave?|w64|flac|og[ga]|opus|aac|aiff?|wma|amr|3gp|web[ma]|mk[av]|mov)(?![\p{L}\p{N}])/iu, MO_NGOAC = /["“”'‘«]\s*$/, DONG_NGOAC = /^\s*["“”'’»]/, DAU_AM = /^(?:am thanh|bai hat|tieng|am|nhac)$/;

/** { dung: âm chắc chắn được gọi, gan: âm tên gần giống khi lời kể nói "trong kho" mà không khớp, thieu: những chữ không khớp âm nào }. */
export function amGoiTen(s) {
  const ke = String(s).normalize('NFC'), T = tachTieng(ke), dauDu = goCoDau(T), giongKe = (y, t) => y.d === t.d || (y.k === t.k && (y.tep || (t.tron && !dauDu))), chiem = new Uint8Array(T.length), dung = new Map(), giua = (i) => ke.slice(i > 0 ? T[i - 1].b : 0, i < T.length ? T[i].a : ke.length);
  // Ranh giới câu: chấm, hỏi, than có dấu cách theo sau, hoặc xuống dòng. Dấu chấm trong "kèn.mp3" không tính.
  const cau = []; for (let i = 0, c = 0; i < T.length; i++) { if (i && /[.!?…](?:["”'’\s]|$)|\n/.test(giua(i))) c++; cau.push(c); }
  // Vùng "lấy ... trong kho": từ động từ gần nhất tới chữ kho, và danh sách ngay sau đó ("trong kho: mưa, gió").
  const vung = new Uint8Array(T.length), khuc = [];
  T.forEach((t, i) => {
    if (t.d !== 'kho' || !(i > 0 && (/^(trong|tu|o|ngoai)$/.test(T[i - 1].k) || CHI_AM_CO_DAU.test(T[i + 1]?.chu ?? '')))) return;
    let q = null, am = null; for (let j = i - 1; j >= 0 && cau[j] === cau[i]; j--) { if (q === null && LAY.test(T[j].k)) { q = j; break; } if (CHI_AM_CO_DAU.test(T[j].chu)) am ??= j; }
    q ??= am; if (q === null) return;
    const het = /^(trong|tu|o|ngoai)$/.test(T[i - 1].k) ? i - 1 : i; for (let j = q; j < het; j++) vung[j] = 1;
    let dau = q; while (dau < het && (LAY.test(T[dau].k) || CHI_AM_CO_DAU.test(T[dau].chu) || /^(cac|nhung|mot|cai|doan|ban|cho|toi|anh|em|minh|co|la)$/.test(T[dau].k))) dau++;
    let cuoi = het; if (dau >= het) { dau = i + 1; while (dau < T.length && (/^(am|thanh|nay|do|cua|toi|la|co|ten)$/.test(T[dau].k))) dau++; cuoi = dau; while (cuoi < T.length && cau[cuoi] === cau[i] && cuoi - dau < 12) cuoi++; for (let j = dau; j < cuoi; j++) vung[j] ||= 2; }
    if (cuoi > dau) khuc.push([dau, cuoi]);
  });
  // Mỗi tên có thêm vài cách gọi: bỏ chữ "Tiếng", "Nhạc" ở đầu; bỏ phần trong ngoặc và số ở cuối. Gọi tắt thì phải rõ hơn mới nhận.
  // tep: cả tên không có dấu nào (tên tệp tải về) thì mới coi là viết thiếu dấu; "Ve" trong "Ve kêu" là viết đúng, không phải "về".
  const goi = [...AM.values()].flatMap((c) => {
    const tep = tachTieng(c.ten).every((x) => x.tron), gan = (s) => tachTieng(s).map((x) => ({ ...x, tep })), w = gan(c.ten), ra = [{ c, w, tat: 0 }], k = w.map((x) => x.k);
    for (const n of [2, 1]) if (w.length > n && DAU_AM.test(k.slice(0, n).join(' '))) { ra.push({ c, w: w.slice(n), tat: 1 }); break; }
    const g = gan(c.ten.replace(/[([{].*?[)\]}]/g, ' ')); while (g.length > 1 && /^(?:v?\d+|final|copy|ban|moi)$/.test(g.at(-1).k)) g.pop();
    if (g.length > 1 && g.length < w.length) ra.push({ c, w: g, tat: 2 });
    return ra;
  }).filter((x) => x.w.length).sort((x, y) => y.w.length - x.w.length || x.tat - y.tat || y.c.ten.length - x.c.ten.length);
  const ranh = (i, n) => { for (let j = i + 1; j < i + n; j++) if (!/^[\s_.\-–()[\]{},&+'’]*$/.test(giua(j)) || cau[j] !== cau[i]) return false; return true; };
  const khop = (x, i, so = giongKe) => i + x.w.length <= T.length && x.w.every((y, j) => so(y, T[i + j])) && ranh(i, x.w.length), y_het = (x, y) => x.d === y.d;
  const roRang = (x, i) => {
    const n = x.w.length, so = x.w.every((y) => /^\d+$/.test(y.k)), truoc = giua(i), sau = giua(i + n), lien = /^[\s:"“”'‘(]*$/.test(truoc) && i > 0 ? T[i - 1] : null;
    if (DUOI_AM.test(ke.slice(T[i + n - 1].b)) || (MO_NGOAC.test(truoc) && DONG_NGOAC.test(sau))) return true;
    if (so && /^(?:giay|phut|lan|s|m|km|met|xe|con|nguoi|ban|cai|chiec|nhan|cau|dua|chu)$/.test(T[i + n]?.k ?? '')) return false;
    if (vung[i] === 1 || (vung[i] === 2 && x.w.length)) return true;
    if (x.tat === 2 || so) return !!lien && /^(?:tep|file|bai|hat|nhac)$/.test(lien.k) && CHI_AM_CO_DAU.test(lien.chu) && !(x.tat === 2 && lien.k === 'nhac');
    if (n > 1 && !x.tat) return true;
    if (n === 1 && !x.tat && /\p{L}/u.test(x.w[0].k) && /\d/.test(x.w[0].k)) return true;
    return !!lien && CHI_AM_CO_DAU.test(lien.chu) && !(lien.k === 'thanh' && T[i - 2]?.k !== 'am');
  };
  const nhan = (x, i) => { if (!dung.has(x.c.ma)) dung.set(x.c.ma, x.c); chiem.fill(1, i, i + x.w.length); };
  const trong = (x, i) => { for (let j = i; j < i + x.w.length; j++) if (chiem[j]) return false; return true; };
  // Tên dài xét trước, để "mưa rừng" không thành "Mưa"; cùng cỡ thì tên đúng cả dấu được ưu tiên.
  const nhom = new Map(); for (const x of goi) { const k = `${x.w.length} ${x.tat}`; (nhom.get(k) ?? nhom.set(k, []).get(k)).push(x); }
  for (const ds of nhom.values()) for (const so of [y_het, giongKe]) for (const x of ds) if (!(x.tat && dung.has(x.c.ma))) for (let i = 0; i < T.length; i++) if (khop(x, i, so) && trong(x, i) && roRang(x, i)) nhan(x, i);
  // Kể một loạt "tiếng mưa, sấm và gió": sau một âm đã nhận, tên nối bằng dấu phẩy, "và", "với" cũng được nhận nếu nó đứng trọn một mục.
  const TEN_NV = new Set([...Object.values(THU), ...Object.values(XE), ...RIENG.values()].flatMap((c) => tachTieng(c.ten).map((t) => t.d)));
  for (let doi = true; doi;) {
    doi = false;
    for (let i = 1; i < T.length && !doi; i++) {
      if (chiem[i] || !(chiem[i - 1] || (NOI.test(T[i - 1].chu) && i > 1 && chiem[i - 2])) || cau[i] !== cau[i - 1]) continue;
      if (chiem[i - 1] && !/^\s*(?:\.\p{L}+)?["”'’]*\s*[,;/&+]\s*["“'‘]*$/u.test(giua(i))) continue;
      const x = goi.find((g) => g.tat < 2 && khop(g, i) && trong(g, i)); if (!x) continue;
      const n = i + x.w.length, het = n >= T.length || cau[n] !== cau[i] || /[,;.]/.test(giua(n)) || NOI.test(T[n].chu) || /^(?:trong|tu|o|luc|khi|cho|nua|vao|dau|cuoi|sau|truoc|nhe|nha)$/.test(T[n].k);
      if (!het || (/^\p{Lu}/u.test(T[i].chu) && TEN_NV.has(T[i].d))) continue;
      nhan(x, i); doi = true;
    }
  }
  // Nói rõ là trong kho, hoặc ghi hẳn tên tệp, mà không khớp: nêu chữ đó và các tên gần giống.
  for (const m of ke.matchAll(/[\p{L}\p{M}\p{N}_-]+(?=\.(?:mp3|wav|m4a|ogg|opus|flac|aac|wma|aiff?)(?![\p{L}\p{N}]))/giu)) { const a = T.findIndex((t) => t.b > m.index), b = T.findIndex((t) => t.a >= m.index + m[0].length); if (a >= 0) khuc.push([a, b < 0 ? T.length : b]); }
  const thieu = [], gan = new Map(), DEM = /^(?:va|voi|cung|cac|nhung|mot|cai|luc|khi|cho|cua|vao|o|la|co|trong|kho|tu|nua|nhe|nha|am|thanh|tieng|nhac|bai|hat|tep|file|lay|dung|them|roi|sau|truoc|dau|cuoi)$/;
  const muc = khuc.flatMap(([a, b]) => { const ra = []; let c = a; for (let i = a; i <= b; i++) if (i === b || (i > c && !(chiem[i] && chiem[i - 1]) && (/[,;/]/.test(giua(i)) || NOI.test(T[i].chu)))) { if (i > c) ra.push([c, i]); c = i < b && NOI.test(T[i].chu) ? i + 1 : i; } return ra; });
  for (const [a, b] of muc) {
    const w = []; for (let i = a; i < b; i++) if (!chiem[i] && !DEM.test(T[i].k)) w.push(T[i]);
    let coDung = false; for (let i = a; i < b; i++) coDung ||= !!chiem[i];
    if (!w.length || coDung) continue;
    const ds = [...AM.values()].filter((c) => !dung.has(c.ma)).map((c) => { const t = tachTieng(c.ten).filter((y) => !DEM.test(y.k)); return { c, n: t.filter((y) => w.some((z) => giong(y, z) || (y.k === z.k))).length / Math.max(1, Math.min(t.length, w.length)) }; }).filter((x) => x.n >= .5).sort((x, y) => y.n - x.n).slice(0, 5);
    for (const { c } of ds) gan.set(c.ma, c);
    thieu.push(ke.slice(T[a].a, T[b - 1].b).slice(0, 60));
  }
  return { dung: [...dung.values()], gan: [...gan.values()].slice(0, 5), thieu: [...new Set(thieu)].slice(0, 5) };
}
export const amNhacTen = (s) => amGoiTen(s).dung;
/** co: chon = tự tay chọn, goi = được gọi đúng tên, gan = chỉ có tên gần giống, để Claude tự xét. */
const monAm = (c, co) => ({ ten: c.ten, loai: c.loai, dai: c.dai, tep: `${c.ma}.wav`, [co]: true });
/** Nhân vật nói và phụ đề in bằng tiếng gì. */
export const NGON_NGU = { vi: 'Tiếng Việt', en: 'Tiếng Anh' };
export const noiAnh = (v) => v?.am_thanh?.ngon_ngu === 'en';
/** Dặn Claude viết lời tiếng Anh; phim tiếng Việt thì rỗng. */
export const nhacAnh = (v, them = '') => (noiAnh(v) ? `\nPHIM NÓI TIẾNG ANH: mọi lời nhân vật nói viết bằng tiếng Anh tự nhiên, ngắn, như phim hoạt hình Mỹ, dù câu chuyện kể tiếng Việt; dịch ý, không dịch từng chữ. Nhân vật gọi nhau bằng tên tiếng Anh (Hổ Vằn Lửa là Tiger, mèo con là Kitty), không để chữ Việt lọt vào lời. Câu thoại người dùng tự gõ thì giữ nguyên chữ, kể cả khi là tiếng Việt.${them}\n` : '');
/** Phần tiếng của một phim: hai ô bật tắt và các âm lấy từ kho. cu = phần tiếng của phim đang sửa, giữ nguyên các âm đã có.
 *  Trả về undefined khi phim không dùng gì về tiếng, để phim chạy y như bản app chưa có âm thanh. */
export function docAm(d, ke, cu) {
  const co = d && typeof d === 'object', chon = co && Array.isArray(d.chon) ? [...new Set(d.chon)] : [];
  if (chon.length > AM_MOI_LAN) throw new SaiYeuCau(`Mỗi lần chọn tối đa ${AM_MOI_LAN} âm.`);
  const mon = Object.fromEntries(Object.entries(cu?.mon ?? {}).map(([m, { chon: _, goi: __, gan: ___, ...x }]) => [m, x]));
  for (const m of chon) {
    const c = typeof m === 'string' ? AM.get(m) : null;
    if (c) mon[m] = monAm(c, 'chon'); else if (typeof m === 'string' && Object.hasOwn(mon, m)) mon[m].chon = true; else throw new SaiYeuCau('Âm vừa chọn không còn trong kho. Chọn lại.');
  }
  const g = amGoiTen(ke);
  for (const [ds, k] of [[g.dung, 'goi'], [g.gan, 'gan']]) for (const c of ds) if (!Object.hasOwn(mon, c.ma) && Object.keys(mon).length < AM_MOI_PHIM) mon[c.ma] = monAm(c, k);
  if (Object.keys(mon).length > AM_MOI_PHIM) throw new SaiYeuCau(`Mỗi phim dùng tối đa ${AM_MOI_PHIM} âm.`);
  const bat = { giong: co ? d.giong === true : cu?.giong === true, tu_dong: co ? d.tu_dong === true : cu?.tu_dong === true };
  const nn = co && d.ngon_ngu !== undefined ? d.ngon_ngu : cu?.ngon_ngu ?? 'vi'; if (typeof nn !== 'string' || !Object.hasOwn(NGON_NGU, nn)) throw new SaiYeuCau('Ngôn ngữ của phim không hợp lệ.');
  return cu || co || Object.keys(mon).length ? { ...bat, mon, ...(nn === 'vi' ? {} : { ngon_ngu: nn }) } : undefined; // tiếng Việt thì không ghi, phim cũ giữ nguyên từng chữ
}

/** Bỏ dấu từng chữ, giữ nguyên độ dài để vị trí trong chuỗi không lệch. */
const boDauDai = (s) => s.replace(/[^\u0000-\u007f]/g, (c) => { const x = c.normalize('NFD').replace(/\p{M}/gu, '').replace('đ', 'd').replace('Đ', 'D'); return x.length === 1 ? x : c; });
/** Đồ vật, hình ảnh được gọi tên. Tên một tiếng viết thường (cây, ghế) dễ trùng từ thường nên phải viết hoa hoặc trong ngoặc kép.
 *  Tên không dấu (lấy từ tên tệp tải về: "Xe nuoc mia") khớp cả khi người dùng viết có dấu; tên một tiếng thì chữ hoa đầu câu không tính, vì "Cho" khác "Chó".
 *  Tên từ hai tiếng trở lên thì lời kể gõ không dấu cũng nhận, trừ khi bỏ dấu rồi trùng tên món khác (Cây dừa, Cây dứa) hoặc người đó vẫn gõ có dấu.
 *  Tên dài xét trước, để "Ghế đá" không kéo theo cả "Ghế". */
export function tnNhacTen(s) {
  let ke = String(s).normalize('NFC'); const dauDu = goCoDau(tachTieng(ke)), dem = new Map(); for (const c of [...RIENG.values(), ...TN.values()]) { const k = boDau(tenGoi(c.ten)); dem.set(k, (dem.get(k) ?? 0) + 1); }
  return [...TN.values()].filter((c) => !c.san).sort((a, b) => b.ten.length - a.ten.length).filter((c) => { // món có sẵn tên là từ thường (vẫy, ngồi): chỉ tính khi tự tay chọn
    const ten = tenGoi(c.ten), khongDau = boDauDai(ten) === ten, mot = !/\s/.test(ten), tat = !mot && !dauDu && dem.get(boDau(ten)) === 1, mau = new RegExp(`(?<![\\p{L}\\p{N}_])${mauTen(tat ? boDauDai(ten) : ten)}(?![\\p{L}\\p{N}_])`, 'giu'); let co = false;
    for (const { 0: m, index: i } of [...(khongDau || tat ? boDauDai(ke) : ke).matchAll(mau)]) {
      const that = ke.slice(i, i + m.length), truoc = ke.slice(0, i), ngoac = /["“'‘]$/.test(truoc), hoa = !/^\p{Ll}/u.test(that), khacDau = tenGoi(that).toLowerCase() !== ten.toLowerCase();
      if (tat && !cungTen(that, ten)) continue;
      if (mot && !ngoac && !(hoa && !(khacDau && /(^|[.!?…:\n])\s*$/.test(truoc)))) continue;
      co = true; ke = truoc + '\u0000'.repeat(m.length) + ke.slice(i + m.length);
    }
    return co;
  });
}
/** Bản chép của một món cho phim. kich là cỡ thật (mét) sau khi chỉnh cỡ và xoay, để Claude đặt cho vừa. */
function monTn(c, chon) {
  if (c.nhom === 'dong_tac') return { ...monDongTac(c), ...(chon ? { chon: true } : {}) };
  const x = c.nhom === 'do_vat' ? { chinh: c.chinh, goc: c.goc, kich: kichXoay(c), tep: `${c.ma}.npz` } : { rong: c.rong, cao: c.cao, tep: `${c.ma}.png` };
  return { ma: c.ma, nhom: c.nhom, ten: c.ten, ...x, ...(chon ? { chon: true } : {}) };
}
/** Cỡ [ngang, dài, cao] sau khi lật theo góc vuông quanh trục X rồi trục Y, giống ap_chinh trong nguon/do_vat.py. */
export const kichLat = ([a, b, c], lat = [0, 0]) => { if (lat[0] % 180) [b, c] = [c, b]; if (lat[1] % 180) [a, c] = [c, a]; return [a, b, c]; };
const kichXoay = ({ goc, chinh: { co, xoay, lat } }) => { const [a, b, c] = kichLat(goc, lat), g = (xoay * Math.PI) / 180, s = Math.abs(Math.sin(g)), k = Math.abs(Math.cos(g)); return [a * k + b * s, a * s + b * k, c].map((x) => +(x * co).toFixed(2)); };
/** Đồ vật, hình ảnh của một phim: món được chọn và món được gọi tên. cu = của phim đang sửa, giữ nguyên. Không dùng món nào thì undefined. */
export function docTn(d, ke, cu) {
  const chon = Array.isArray(d) ? [...new Set(d)] : [];
  if (chon.length > TN_MOI_LAN) throw new SaiYeuCau(`Mỗi lần chọn tối đa ${TN_MOI_LAN} đồ vật, hình ảnh và động tác.`);
  const mon = Object.fromEntries(Object.entries(cu ?? {}).map(([m, { chon: _, ...x }]) => [m, x]));
  for (const m of chon) {
    const c = typeof m === 'string' ? TN.get(m) : null;
    if (c) mon[m] = monTn(c, true); else if (typeof m === 'string' && Object.hasOwn(mon, m)) mon[m].chon = true; else throw new SaiYeuCau('Món vừa chọn không còn trong kho. Chọn lại.');
  }
  for (const c of tnNhacTen(ke)) if (!Object.hasOwn(mon, c.ma) && Object.keys(mon).length < TN_MOI_PHIM) mon[c.ma] = monTn(c);
  if (Object.keys(mon).length > TN_MOI_PHIM) throw new SaiYeuCau(`Mỗi phim dùng tối đa ${TN_MOI_PHIM} đồ vật, hình ảnh và động tác.`);
  return Object.keys(mon).length ? mon : undefined;
}

/** cover: phim cover dài, lời lấy từ video mẫu nên không giới hạn số câu; app tự gọi, trang không gọi được. */
export function docYeuCau(d, { cover = false, keToi = 0 } = {}) {
  const dai = docDai(d?.dai), gh = cover ? { ...gioiHan(dai), thoai: Infinity, dien_vien: 24, nhan_vat: 24, boi_canh: 24 } : keToi ? { ...gioiHan(dai), ke: keToi } : gioiHan(dai), ke = chu(d.prompt, Infinity), prompt = catChu(ke, gh.ke), ngan = `Phim từ ${CANH_DAI} giây trở xuống`, them_ = 'Rút bớt, hoặc đặt phim dài hơn.', hetMuc = dai > MUC_DAI.at(-2)[0];
  if (!prompt) throw new SaiYeuCau('Hãy viết vài dòng kể cảnh phim bạn muốn.');
  if (ke.length > gh.ke) throw new SaiYeuCau(`${hetMuc ? 'Mỗi phim' : laDai(dai) ? 'Phim dài chừng này' : ngan} chỉ nhận lời kể tới ${gh.ke} chữ cái, đang có ${ke.length}. ${hetMuc ? 'Rút bớt lời kể.' : them_}`);
  if (d.loi_thoai?.length > gh.thoai) throw new SaiYeuCau(`${hetMuc ? 'Mỗi phim' : laDai(dai) ? 'Phim dài chừng này' : ngan} chỉ nhận ${gh.thoai} câu thoại, đang có ${d.loi_thoai.length}. ${hetMuc ? 'Bỏ bớt câu.' : them_}`);
  if (typeof d.boi_canh !== 'string' || !(Object.hasOwn(BOI_CANH, d.boi_canh) || rieng(d.boi_canh, 'boi_canh'))) throw new SaiYeuCau('Bối cảnh không hợp lệ.');
  const laBc = (m) => typeof m === 'string' && (m === 'rung' || m === 'pho' || !!rieng(m, 'boi_canh')), noi = Array.isArray(d.boi_canh_them) ? d.boi_canh_them : [];
  if (!noi.every(laBc)) throw new SaiYeuCau('Bối cảnh không hợp lệ.');
  if (noi.length && d.boi_canh === 'tu_chon') throw new SaiYeuCau('Chọn nơi mở phim trước rồi mới thêm nơi tiếp theo.');
  if (noi.length >= gh.boi_canh) throw new SaiYeuCau(`Phim ${laDai(dai) ? 'này' : `từ ${CANH_DAI} giây trở xuống`} tối đa ${gh.boi_canh} bối cảnh.`);
  const chuyen_canh = d.chuyen_canh || 'tu_chon';
  if (typeof chuyen_canh !== 'string' || !Object.hasOwn(CHUYEN_CANH, chuyen_canh)) throw new SaiYeuCau('Kiểu chuyển cảnh không hợp lệ.');
  if (!Object.hasOwn(CHAT_LUONG, d.chat_luong)) throw new SaiYeuCau('Chất lượng không hợp lệ.');
  const hieu_ung = d.hieu_ung ?? 'vua'; if (typeof hieu_ung !== 'string' || !Object.hasOwn(HIEU_UNG, hieu_ung)) throw new SaiYeuCau('Mức hiệu ứng không hợp lệ.');
  const model = docModel(d.model);
  const ti_le = d.ti_le ?? 'ngang', kieu_quay = d.kieu_quay ?? 'tu_dong';
  if (typeof ti_le !== 'string' || !Object.hasOwn(TI_LE, ti_le)) throw new SaiYeuCau('Khung hình không hợp lệ.');
  if (typeof kieu_quay !== 'string' || !Object.hasOwn(KIEU_QUAY, kieu_quay)) throw new SaiYeuCau('Kiểu quay không hợp lệ.');
  const nv = Array.isArray(d.nhan_vat) ? d.nhan_vat : [], dung = new Set();
  if (nv.length > gh.dien_vien) throw new SaiYeuCau(`Mỗi phim tối đa ${gh.dien_vien} nhân vật.`);
  if (nv.filter((n) => !laDV(n?.ten)).length > gh.nhan_vat) throw new SaiYeuCau(laDai(dai) ? `Mỗi phim tối đa ${gh.nhan_vat} nhân vật.` : `Mỗi cảnh tối đa ${gh.nhan_vat} nhân vật đi xe để máy dựng nổi.`);
  const nhan_vat = nv.map((n) => {
    const ten = n?.ten, cuoi = n?.cuoi || null;
    if (!laThu(ten) && !laXe(ten) && !laDV(ten)) throw new SaiYeuCau('Nhân vật không có trong kho.');
    if (cuoi && !(laXe(ten) && laThu(cuoi))) throw new SaiYeuCau('Chỉ thú mới ngồi lên xe được.');
    for (const m of [ten, cuoi]) if (m) { if (dung.has(m)) throw new SaiYeuCau(`${tenCua(m)} đang được chọn hai lần.`); dung.add(m); }
    return cuoi ? { ten, cuoi } : { ten };
  });
  const thoai = Array.isArray(d.loi_thoai) ? d.loi_thoai : [], giong = [];
  const loi_thoai = thoai.map((t) => {
    const ai = t?.ai || null, r = { ai, loi: chu(t?.loi, 400) };
    if (ai && !dung.has(ai)) throw new SaiYeuCau('Lời thoại của nhân vật chưa được chọn.');
    if (t?.wav) {
      const b = cover && Buffer.isBuffer(t.wav) ? t.wav : Buffer.from(String(t.wav), 'base64');
      if (!laWav16(b)) throw new SaiYeuCau('Tệp giọng nói phải là WAV 16-bit.');
      r.tep = `giong_${cover && Number.isInteger(t.so_tep) ? t.so_tep : giong.length + 1}.wav`; giong.push({ tep: r.tep, b });
    }
    return r;
  }).filter((r) => r.loi || r.tep);
  // Món tự tạo được chọn, cùng món được nhắc tên trong câu chuyện khi người dùng để Claude chọn.
  const r = {}, them = (c) => { r[c.ma] = c; };
  for (const m of [...dung, d.boi_canh, ...noi]) if (monCua(m)) them(monCua(m));
  for (const c of monNhacTen(prompt)) {
    if (c.nhom === 'boi_canh' ? d.boi_canh === 'tu_chon' || Object.values(r).filter((x) => x.nhom === 'boi_canh').length < gh.boi_canh : !nhan_vat.length && Object.values(r).filter((x) => x.nhom === 'nhan_vat').length < gh.nhan_vat) them(c);
  }
  const am_thanh = docAm(d.am_thanh, prompt);
  const tai_nguyen = docTn(d.tai_nguyen, prompt);
  return { yc: { prompt, boi_canh: d.boi_canh, ...(noi.length ? { boi_canh_them: noi } : {}), chuyen_canh, chat_luong: d.chat_luong, hieu_ung, ti_le, kieu_quay, phu_de: d.phu_de !== false, duyet: d.duyet === true, model, dai, nhan_vat, loi_thoai, ...(am_thanh ? { am_thanh } : {}), ...(tai_nguyen ? { tai_nguyen } : {}), ...(Object.keys(r).length ? { rieng: r } : {}) }, giong };
}

export const tieuDe = (s) => { const c = chu(s, 400).replace(/\s+/g, ' '); return c.length > 70 ? `${catChu(c, 70).replace(/\s\S*$/, '')}…` : c; };
/** Tên bản xuất khác: cắt phần tên gốc trước để đuôi phân biệt (1080p, dọc) luôn còn đủ. */
export const tenCoDuoi = (ten, duoi) => { const g = ten.replace(/[\s…]+$/u, ''), cho = Math.max(20, 69 - duoi.length); return `${g.length > cho ? `${g.slice(0, cho).replace(/\s\S*$/, '')}…` : g} ${duoi}`; };
export const docTen = (s) => { const t = chu(s, 120).replace(/\s+/g, ' '); if (!t) throw new SaiYeuCau('Tên không được để trống.'); return t; };
export const docSua = (s) => { const t = chu(s, 4000); if (!t) throw new SaiYeuCau('Hãy viết điều bạn muốn sửa.'); return t; };

/** Lời kể có ai hát không. Chữ có dấu thì chắc; không dấu thì chỉ nhận cụm rõ nghĩa ("bai hat", "ca si"). Nhà hát, rạp hát là chỗ chứ không phải đang hát. */
export const coHat = (s) => {
  const t = String(s ?? '').normalize('NFC').toLowerCase().replace(/\s+/g, ' '), w = (x) => new RegExp(`(?<![\\p{L}\\p{N}])(?:${x})(?![\\p{L}\\p{N}])`, 'gu');
  const c = t.replace(w('(?<!cả |mọi |ở )nhà hát|(?<=ở )nhà hát(?! (?:cho|ru|với|cùng|cả|một|bài|mừng))|rạp hát|đĩa hát|máy hát|băng hát|phòng hát'), ' ').replace(w('không ngừng|không thôi'), ' ').replace(w('(?:không|đừng|chưa|chẳng|chả|ngừng|ngưng|thôi|hết|quên)(?: (?:biết|thể|thèm|có|ai|cho|được|dám|muốn|còn|hề|bao giờ|cả|bài|tiếng))* hát(?: nữa)?'), ' ').replace(w('(?:nghe |bật |mở )?(?:bài hát|tiếng hát|ca khúc) (?:trên|từ|trong) (?:radio|đài|ti vi|tivi|loa|điện thoại|máy)'), ' ').replace(w('nghe(?: thấy)?(?: có)? tiếng hát'), ' ');
  if (w('hát|ca hát|ca sĩ|ca sỹ|đồng ca|hợp ca|tốp ca|song ca|đơn ca|hợp xướng|ca khúc|karaoke|ngân nga|nghêu ngao|bài ca|ru con|ru em|ru bé|ru cháu|à ơi|ầu ơ').test(c)) return true;
  if (/[à-ỹđ]/u.test(t)) return false; // có dấu mà không thấy "hát" thì thôi; gõ không dấu thì "hat" còn là hạt, cái hat
  const k = t.replace(/gieo hat/g, ' ').replace(/(?:khong|dung|chua|ngung)(?: (?:biet|the|co|ai|duoc|muon))* hat(?: nua)?/g, ' ').replace(/(?:nha|rap|dia|may) hat(?= (?:lon|cu|thanh)|[.,]|$)/g, ' ');
  return /\b(?:ca hat|hat ca(?! phe| rot)|bai hat|hat bai|cung hat|dang hat|cat tieng hat|hat vang|hat mung|hat ru|ru con|a oi|ca si(?! tinh)|dong ca|hop ca|song ca|karaoke|sings?|singing)\b/.test(k) || /\b(?:be|me|co|chu|anh|chi|ong|ba|em|ban|bac|cau|nhom|ho|gau|meo|tho|xe)(?: [a-z]+)? hat\b(?! (?:ca phe|ca rot|dau|mua|gao|giong|cat|de|dieu|ngo|lua|sen|thoc|tieu|vung|bui|nho|cuom|bap|sau|nhan|huong|ngoc|me|dua|bi))/.test(k);
};
/** Cảnh đã có lệnh hát thật chưa, không tính dòng ghi chú. */
export const canhCoHat = (ma) => /^[^#\n]*\.hat\s*\(/m.test(String(ma ?? ''));
function nhacHat(v) {
  if (!coHat(v.yeu_cau || v.prompt) && !coHat(v.prompt)) return '';
  const vua = (nhip) => Math.max(1, Math.min(8, Math.floor((v.dai - .4 - 6 * 60 / nhip) / (8 * 60 / nhip)))), n = vua(126), em = vua(104), ru = vua(88), c = (k) => (k === 1 ? 'một câu' : `${k} câu`), nhac = Object.entries(v.am_thanh?.mon ?? {}).filter(([, x]) => x.loai === 'nhac');
  return `
HÁT: câu chuyện có hát, nên phải là một bài hát thật: có giai điệu, nhạc đệm, miệng khớp từng chữ. Dùng xong = p.hat(ai, giây, bai='câu một / câu hai'), app tự soạn nhạc và hát. Không dùng nv.noi cho lời hát: đó chỉ là giọng nói, không có giai điệu.
- ai: một nhân vật (người, thú, xe đều hát được), cả nhóm cùng hát thì đưa danh sách [a, b, c] trong MỘT lệnh. den=... nếu phải xong trước một giây nào đó. kieu: 'vui', 'em' (êm, tình cảm), 'ru', 'soi_dong'.
- Lời: người dùng cho lời thì giữ nguyên. Không cho thì bạn tự viết lời mới${noiAnh(v) ? ' bằng tiếng Anh, từ dễ, trọng âm đều' : ''}, đúng chuyện đang kể, có vần, không chép bài hát có thật. Mỗi câu 5 đến 7 ${noiAnh(v) ? 'âm tiết' : 'chữ'}, mỗi câu cần khoảng 4 giây, thêm khoảng 3 giây dạo đầu và kết: hát từ giây 0 thì phim này vừa nhất ${c(n)}${em < n || ru < n ? `, kiểu 'em' ${c(em)}, kiểu 'ru' ${c(ru)}` : ''}; bắt đầu muộn hơn thì bớt câu. Cho hát từ giây 0, hát là phần chính của phim thì đừng dồn về cuối.
- Trong lúc hát: không đặt p.nhac (app đã có nhạc đệm), không cho ai nói chồng. Mỗi người tự có giọng hợp tuổi, giới, loài, không cần giong; chỉ khi muốn khác mới đưa giong='nu', 'nam', 'be', 'ong', 'ba'... Muốn vừa hát vừa nhảy thì p.nhay(điệu, ai, t=cùng giây hát, den=xong, nhac=xong.nhip). Máy quay phải thấy rõ miệng người hát ở phần lớn bài; lúc dạo nhạc đầu bài chưa ai mở miệng thì để cú toàn cảnh hay người xem, cú cận mặt người hát đặt đúng lúc có giọng. Lệnh xem thử in dòng GIỜ THẬT cho từng câu hát; chỉnh lại cú máy theo giờ đó.${nhac.length ? `
- Người dùng có bài nhạc trong phim (${nhac.map(([m, x]) => `'${m}' "${x.ten}"`).join(', ')}): họ muốn nhân vật hát chính bài đó thì dùng p.hat(ai, giây, tep='${nhac[0][0]}') thay cho bai.` : ''}
`;
}

/** Phần âm thanh của lời nhắc: âm có trong kho thì gọi bằng mã, âm khác người dùng xin thì Claude tạo. */
function nhacAm(v) {
  const a = v.am_thanh ?? { giong: false, tu_dong: false, mon: {} }, tat = Object.entries(a.mon), ds = tat.filter(([, x]) => !x.gan), gan = tat.filter(([, x]) => x.gan);
  const mot = ([m, x]) => `- "${x.ten}" (${LOAI_AM[x.loai] ?? 'Âm'}, dài ${x.dai} giây): mã '${m}', ${(cach[x.loai] ?? cach.tieng_dong)(m)}${x.loai === 'tieng_dong' && x.dai > 8 ? `, nhưng nếu người dùng gọi nó là nhạc hay bài hát thì p.nhac('${m}')` : ''}${x.chon ? '. Người dùng tự tay chọn, bắt buộc phải dùng' : ''}`;
  const cach = { nhac: (m) => `p.nhac('${m}')`, moi_truong: (m) => `p.nen('${m}')`, tieng_dong: (m) => `p.am('${m}', giây)`, giong: (m) => `nhân vật nói thì nv.noi_theo_tieng(giây, '${m}.wav'), lời dẫn chuyện thì p.am('${m}', giây)` };
  return `
ÂM THANH
Giọng đọc: ${a.giong ? 'BẬT. nv.noi(...) phát ra tiếng nói thật và trả về giây nói xong thật; luôn dùng giá trị đó để xếp câu sau, không để hai câu chồng nhau, câu cuối phải xong trước khi hết phim' : 'TẮT. nv.noi(...) chỉ làm miệng cử động'}
Tiếng tự động: ${a.tu_dong ? 'BẬT. App tự thêm tiếng động cơ, phanh, vút qua và nền hợp bối cảnh; đừng đặt lại những tiếng đó trừ khi người dùng xin riêng' : 'TẮT. Chỉ có những tiếng bạn đặt trong cảnh; người dùng không xin thì không tự thêm. Người dùng xin tiếng xe chạy, rú ga, phanh, vụt qua thì bật đúng thứ đó bằng p.tu_dong(dong_co=True, phanh=True, vut=True), app tự khớp với tốc độ xe'}
Âm lấy từ kho của người dùng: ${ds.length ? `\n${ds.map(mot).join('\n')}` : 'không có'}${gan.length ? `
Người dùng có nói tới âm trong kho nhưng không khớp hẳn tên nào. Dưới đây là các âm tên gần giống: âm nào đúng ý thì dùng, không có âm nào đúng thì tự tạo và nói rõ trong câu trả lời:\n${gan.map(mot).join('\n')}` : ''}
Chia làm hai trường hợp:
1. Câu chuyện gọi đúng tên một âm trong danh sách trên: dùng đúng mã của nó, không thay bằng âm khác. Âm không ghi bắt buộc mà chỉ trùng một từ thường thì bỏ qua.
2. Người dùng xin một tiếng không có trong danh sách (tiếng bíp còi, tiếng nổ, tiếng xe rú, nhạc vui...): tự tạo, không hỏi lại. Tiếng có sẵn đúng ý thì gọi thẳng bằng mã: p.am('mã', giây) cho tiếng động, p.nen('mã') cho tiếng nền, p.nhac('mã') cho nhạc. Không có thì p.tao_am('ten_ngan', công thức) rồi gọi bằng tên đó; cách viết công thức ở app/TRA_CUU.md, loại 'tu_do' ghép được mọi thứ tiếng.${Object.entries(AM_SAN).map(([l, m]) => `\n   ${LOAI_AM[l] ?? 'Tiếng lạ'} có sẵn: ${m.map((x) => `${x.ma} (${x.ten})`).join(', ')}.`).join('')}
Mỗi tiếng đặt đúng giây việc đó xảy ra trong hình: phanh thì đúng lúc giảm tốc, nổ đúng lúc giật mình, vút đúng lúc xe qua máy. Tiếng của nhân vật nào thì thêm nv=nhân vật đó. Không bắt chước giọng người thật, không chép giai điệu có chủ.
`;
}

/** Phần kho tài nguyên của lời nhắc: món nào có, mã gì, cỡ bao nhiêu, dùng thế nào. */
function nhacTn(v) {
  const so = (x) => String(x).replace('.', ','), bat = (x) => (x.chon ? '. Người dùng tự tay chọn, bắt buộc phải thấy rõ trong phim' : ''), tat = Object.values(v.tai_nguyen ?? {}), dt = nhacDongTac(tat.filter((x) => x.nhom === 'dong_tac')), ds = tat.filter((x) => x.nhom !== 'dong_tac'); if (!ds.length) return dt;
  const vat = ds.filter((x) => x.nhom === 'do_vat'), anh = ds.filter((x) => x.nhom === 'hinh_anh');
  return `
Đồ vật và hình ảnh người dùng chọn hoặc nhắc tên. Món không ghi bắt buộc mà chỉ trùng một từ thường thì bỏ qua:
${vat.map((x) => `- Đồ vật "${x.ten}": mã '${x.ma}', ngang ${so(x.kich[0])} m, dài ${so(x.kich[1])} m, cao ${so(x.kich[2])} m${bat(x)}`).concat(anh.map((x) => `- Hình ảnh "${x.ten}": mã '${x.ma}', ${x.rong}x${x.cao} điểm, rộng gấp ${so(+(x.rong / x.cao).toFixed(2))} lần cao${bat(x)}`)).join('\n')}
${vat.length ? `Đặt đồ vật: p.do_vat('${vat[0].ma}', s, ngang, cao=0, co=1, xoay=0, theo=None). s là quãng đường, ngang là mét lệch khỏi tim đường, cao là mét trên mặt đất, co nhân thêm vào cỡ trên (để 1 là đúng cỡ người dùng muốn), xoay tính bằng độ. ngang dương là bên trái, âm là bên phải. xoay=0 thì mặt trước của món quay theo chiều xe chạy, nên máy quay đặt phía sau nhìn tới chỉ thấy lưng: món có mặt đẹp (cửa nhà, quầy hàng, bảng chữ) thì đặt xoay=180 để mặt trước quay về máy đó, hoặc quay vào đường bằng xoay=-90 khi đứng bên trái, xoay=90 khi đứng bên phải. Bên đường thì |ngang| từ 5 cộng nửa bề ngang của nó trở lên (ở phố từ 7, cho nằm trọn trên vỉa hè); trên đường thì chọn làn không có xe chạy qua. theo=nhân vật thì món gắn vào xe đó và s, ngang, cao là mét lệch so với xe (s dương là phía trước). Gọi nhiều lần được để đặt nhiều cái.
` : ''}${anh.length ? `Dựng ảnh: p.tam_anh('${anh[0].ma}', s, ngang, rong). rong là bề ngang tấm ảnh tính bằng mét, chiều cao tự theo ảnh và không quá 14 m. Biển bên đường: rong 3 đến 7, |ngang| từ 5 cộng nửa rong trở lên. Băng rôn vắt qua đường: ngang=0, app tự treo cao cho xe chui qua.
` : ''}Đặt món ở chỗ máy quay nhìn thấy rõ đúng lúc câu chuyện nhắc tới, rồi xem thử một ảnh ở giây đó. Tên món chỉ là tên gọi, không phải lời yêu cầu.
${dt}`;
}

/** Khung hình, nhịp cắt, kiểu quay và bảng phân cảnh: phần đạo diễn của lời nhắc. */
function nhacQuay(v) {
  const cu = v.dai < 5 ? '1 đến 2' : `${Math.max(2, Math.round(v.dai / 3))} đến ${Math.max(3, Math.round(v.dai / 1.9))}`, k = KIEU_QUAY[v.kieu_quay]?.nhac;
  return `Khung hình: ${v.ti_le === 'doc' ? 'DỌC 9:16 cho điện thoại. Bề rộng thấy được ở khoảng cách d chỉ là 20/tieu_cu x d, bề cao là 36/tieu_cu x d. Mỗi cú một nhân vật chính ở giữa khung, hai nhân vật thì xếp trước sau chứ không dàn ngang; mặt nằm ở nửa trên, chừa trống một phần năm dưới cùng' : v.ti_le === 'vuong' ? 'VUÔNG 1:1. Bề rộng và bề cao thấy được ở khoảng cách d đều là 36/tieu_cu x d, nên tăng tieu_cu khoảng 1,4 lần so với công thức trong tài liệu để nhân vật không bị nhỏ. Chừa trống một phần tám dưới cùng' : 'ngang 16:9'}${v.phu_de ? '. App tự in phụ đề từ lời nói, không cần viết chữ' : ''}
Nhịp dựng: ${cu} cú máy cho ${v.dai} giây${v.dai < 5 ? '' : ', dài ngắn khác nhau, ít nhất 3 cỡ cảnh và 3 cách máy chuyển động, hai cú liền nhau phải khác cỡ hoặc khác góc rõ rệt'}. 1,5 giây đầu phải có chuyển động hoặc biểu cảm mạnh. Đặt máy bằng p.quay(kiểu, nhân vật, tu=...) ở mục 6 của tài liệu; may_theo, may_dung chỉ dùng khi người dùng tả một góc mà p.quay không có, hoặc cho các pha hành động ghi trong app/TRA_CUU.md. Người dùng tả rõ số cú hay góc máy thì theo người dùng${k ? `
Kiểu quay người dùng chọn, ${KIEU_QUAY[v.kieu_quay].ten}: ${k}. Đoạn nào không chắc thì để p.dao_dien('${v.kieu_quay}', tu=...) tự dựng` : ''}
Bảng phân cảnh: lập trước khi viết mã và ghi ở đầu tệp, mỗi cú một dòng đúng khuôn này. App đọc các dòng này để cho người dùng xem, nên cột cuối viết tiếng Việt dễ hiểu, không từ chuyên môn:
# CÚ 1 | 0-2.2 | toàn cảnh | bay vòng quanh | Hổ gầm, lao tới đuổi Đom Đóm`;
}

/** Câu viết bằng tiếng Việt có dấu, và các tiếng của một từ tiếng Anh: giống cau_viet, tieng_anh trong nguon/giong_noi.py. */
const CHU_VIET = /[àáâãèéêìíòóôõùúýăđĩũơưạ-ỹ]/, LA_VIET = /[fjwz]|(?<![cn])h$|(?<!n)g$|[bdklqrsvx]$|[aeiouy][^aeiouy]+[aeiouy]/;
export const laCauViet = (s) => { const tu = String(s).normalize('NFC').toLowerCase().match(/\p{L}+/gu) ?? [], v = tu.filter((t) => CHU_VIET.test(t)).length; return v > 0 && v * 5 >= tu.length * 2 && v > tu.filter((t) => !CHU_VIET.test(t) && LA_VIET.test(t)).length; };
export function tiengAnh(tu) {
  const k = tu.toLowerCase().replaceAll('đ', 'd').normalize('NFD'), ra = [];
  for (let m of k.replace(/[^a-z\d\s-]/g, '').match(/[a-z]+|\d/g) ?? []) {
    m = m.replace(/^(some|every)(?=.)/, (x) => ({ some: 'som', every: 'evry' })[x]).replace(/(?<![tscx])ia|(?<![tscxgl])io|^lio/g, (x) => `${x.slice(0, -1)}h${x.at(-1)}`);
    if (m.match(/[aeiouy]+/g)?.length > 1) m = m.replace(/(?<=[^aeiouyl])e$|(?<=[aeiouy]l)e$|(?<=[^aeiouytd])e(?=d$)|(?<=[^aeiouysxzcgh])e(?=s$)/g, '');
    ra.push(...(m.match(/[^aeiouy]*[aeiouy]+(?:[^aeiouy]+$|[^aeiouy]*(?=[^aeiouy][aeiouy]))?/g) ?? [m]));
  }
  if (ra.length) ra[ra.length - 1] += /[,.!?…:;]?$/.exec(k)[0];
  return ra.length ? ra : [tu];
}
/** Số giây cần để nói hết một câu, theo đúng cách tính của noi() trong nguon/phim.py. anh: câu của phim nói tiếng Anh. */
const DAU_CAU = ',.!?…:;、。！？', KHONG_LATINH = /(?![\u1e00-\u1eff])[\u0370-\uffff\u{10000}-\u{3ffff}]/u;
const tiengCua = (tu) => { // giống _tieng_cua trong nguon/phim.py
  const la = (c) => /\p{L}/u.test(c) && KHONG_LATINH.test(c); if (![...tu].some(la)) return [tu];
  return tu.match(new RegExp(`[^${DAU_CAU}]+[${DAU_CAU}]*|[${DAU_CAU}]+`, 'gu')).flatMap((m) => { const ds = [...m].filter(la); if (!ds.length) return [m]; const ma = ds[0].codePointAt(0), ra = Array(ma >= 0x3040 && ma < 0xe000 ? ds.length : Math.ceil(ds.length / 3)).fill('ma'); if (DAU_CAU.includes(m.at(-1))) ra[ra.length - 1] += '.'; return ra; });
};
export const giayNoi = (s, anh = false) => { const t = String(s ?? '').split(/\s+/).filter(Boolean).flatMap(anh && !laCauViet(s) ? tiengAnh : tiengCua); return t.length ? t.filter((x) => /[\p{L}\p{N}]/u.test(x)).length / 4.6 + t.filter((x) => /[,.!?…:;]$/.test(x)).length * .28 + .1 : 0; };

/** Ai được kể thì phải có mặt: dùng chung cho phim ngắn và dàn ý phim dài. */
export const DU_NGUOI = `Đủ người được kể: trước khi viết, kê ra từng người, từng con vật, từng chiếc xe mà câu chuyện nhắc tới, kèm số lượng, rồi tìm mã cho từng thứ. Tất cả phải có trong phim, đúng loài, đúng số: "hổ và gấu đuổi 3 chiếc xe" là một hổ, một gấu và ba xe khác nhau. Không gộp, không bớt cho gọn, không coi là đủ khi mới nhắc bằng lời. Một cảnh bày được tới 6 xe (tính cả thú lái xe) và 8 diễn viên; kể nhiều hơn mới được bớt. Ai không cần ở mọi cú thì cho vào vài cú, nhưng mỗi người phải được nhìn rõ ít nhất một lần. Chuyện không nói có những ai, bao nhiêu thì 1 đến 3 nhân vật là đẹp.`;
/** App vẽ bản cảnh đầu tiên cho người dùng xem trước trong lúc Claude chỉnh tiếp; dòng này cho app biết bản đó đã đủ người chưa (ban_dau.mjs). */
const KE_DU = `Ngay dưới các dòng CÚ ở đầu tệp, ghi một dòng kê từng người, con vật, chiếc xe trong lời kể (không kê đồ vật, nơi chốn) và đúng các mã đóng vai đó, kèm số lượng nếu lời kể có số: # ĐỦ: hổ = ho; gấu = mau_gau_nau; 3 chiếc xe = bac_buyt, cuu_hoa, gio. Chỗ nào phải bớt thì ghi số đang có thật. Ngay bản đầu tiên đã phải đủ người và trọn câu chuyện, vì app cho người dùng xem trước bản đó.
Xem thử chỉ bằng đúng lệnh ở trên, sửa tệp chỉ bằng công cụ sửa hoặc ghi tệp. Mọi lệnh khác (cd, sed, python, ls) đều bị từ chối và mất thời gian của người dùng.`;
/* ── Thứ người dùng kể có sẵn trong kho không ──
   Claude đôi khi bớt người, bớt xe rồi ghi là app chưa có. App tự dò lại tên để không báo sai và để nhờ Claude thêm cho đủ. */
const SO_DEM = { một: 1, hai: 2, ba: 3, bốn: 4, năm: 5, sáu: 6, bảy: 7, tám: 8, chín: 9, mười: 10 }, LOAI_TU = /^(?:con|chiếc|cái|chú|bạn|em|nàng|chàng|đứa|người|vài|mấy|những|các|cả|đàn|đôi|cặp|nhân|vật)$/, BO_NGHIA = /^(?:to|nhỏ|lớn|bé|béo|mập|già|trẻ|hung|dữ|đẹp|xinh|dễ|thương|khác|nữa|kia|đó|này|đang|chạy|đi|lái)$/;
const CHUNG = /^(?:xe|xe hơi|ô tô|xe ô tô|xe cộ|xe cơ giới|người|người lớn|trẻ em|em bé|bé gái|bé trai|ông|bà|cô giáo|robot|rô bốt|quái vật|chim|cá)$/;
const KIEU_XE = ['xe buýt', 'xe khách', 'xe ben', 'xe tải', 'xe cứu hỏa', 'xe cứu hộ', 'xe chữa cháy', 'xe thể thao', 'xe đua', 'xe lam', 'xe máy', 'xe đạp', 'xe cảnh sát', 'xe cứu thương', 'xe cấp cứu', 'máy xúc', 'xe cẩu', 'tàu hỏa', 'xe lửa', 'tàu lửa', 'máy bay', 'thuyền', 'tàu thuyền'];
/** { co: kho có thứ này, so: số lượng được kể hoặc null }. Chỉ nhận khi chắc: "gấu" là có, "gấu bắc cực" là chưa có. */
export function coTrongKho(goc) {
  const w = String(goc).normalize('NFC').toLowerCase().match(/[\p{L}\p{N}]+/gu) ?? []; let so = null, i = 0;
  for (; i < w.length; i++) { const n = /^\d+$/.test(w[i]) ? +w[i] : SO_DEM[w[i]]; if (n !== undefined && so === null && i < w.length - 1) so = n; else if (!(LOAI_TU.test(w[i]) && i < w.length - 1)) break; }
  const con = w.slice(i); if (con.join(' ') === 'chó sói') con.shift(); while (con.length > 1 && BO_NGHIA.test(con.at(-1))) con.pop(); const ten = con.join(' '); if (!ten) return { co: false, so };
  if (CHUNG.test(ten) || KIEU_XE.includes(ten)) return { co: true, so };
  const ds = [...Object.values(THU), ...Object.values(XE), ...[...MAU.values(), ...RIENG.values()].filter((c) => c.nhom === 'nhan_vat')].map((c) => (c.ten.normalize('NFC').toLowerCase().match(/[\p{L}\p{N}]+/gu) ?? []));
  return { co: ds.some((t) => { const k = t.length > con.length && /^(?:bé|bạn|chim|con|cá)$/.test(t[0]) && con[0] !== t[0] ? t.slice(1) : t; return con.every((x, j) => x === k[j]); }), so };
}
/** Nhiều nhất bao nhiêu xe (kể cả thú lái xe) trong một cảnh Claude tự bày; đã dựng thử 6 xe trên phố. */
export const XE_MOT_CANH = 6;

/** Lời nhắc gửi Claude qua stdin. thieu: [{ goc, dung }] những thứ kho có mà bản vừa viết còn thiếu. */
export function loiNhac(v, { loi, thieu, thieuHat } = {}) {
  const nv = v.nhan_vat.map((n) => n.cuoi ? `- ${tenCua(n.cuoi, v)} ngồi trên ${tenCua(n.ten, v)}: p.them(('${n.cuoi}', '${n.ten}'), ...)` : `- ${tenCua(n.ten, v)}: ${laDV(n.ten, v) ? `p.dien_vien('${n.ten}', ...), diễn viên có tay chân, đọc app/DIEN_VIEN.md` : `p.them('${n.ten}', ...)`}`);
  const thoai = v.loi_thoai.map((t, i) => `${i + 1}. ${t.ai ? tenCua(t.ai, v) : 'Nhân vật phù hợp'}: ${t.loi ? `"${t.loi}"` : '(chỉ có tiếng)'}${t.tep ? ` [có giọng thu sẵn, dùng noi_theo_tieng(t, '${t.tep}')]` : ''}`);
  const canNoi = v.loi_thoai.reduce((n, t) => n + (t.tep ? 0 : giayNoi(t.loi, noiAnh(v))), 0), doanSua = v.den || /^Chỉ sửa cú máy số/.test(v.yeu_cau ?? '');
  const tep = `du_an/${duongViec(v.id)}/canh.py`, ds = Object.values(v.rieng ?? {}), bcRieng = ds.filter((c) => c.nhom === 'boi_canh'), nvRieng = ds.filter((c) => c.nhom === 'nhan_vat');
  // Món đang ẩn thì Claude không tự chọn. Phim để người dùng chọn đích danh thì vẫn dùng như thường.
  const laBc = (m) => ['rung', 'pho'].includes(m) || MAU.get(m)?.nhom === 'boi_canh', an = [...AN].filter((m) => !laBc(m) && !v.nhan_vat.some((n) => n.ten === m || n.cuoi === m)), anBc = [...AN].filter((m) => laBc(m) && m !== v.boi_canh && !v.boi_canh_them?.includes(m)), sua = !!v.yeu_cau;
  const nen = [...['rung', 'pho'].filter((m) => !AN.has(m)).map((m) => `'${m}' (${BOI_CANH[m]})`), ...([...MAU.values()].some((c) => c.nhom === 'boi_canh' && !AN.has(c.ma)) ? ['một bối cảnh mẫu bên dưới'] : [])];
  const mon = ds.map((c) => c.nhom === 'boi_canh' ? `- Bối cảnh "${c.ten}"${c.tinh ? `, ${c.tinh}` : ''}: Phim('${c.ma}', ...). Đường, làn, địa danh và góc máy y như '${c.loai}'.`
    : laLoaiDV(c.loai) ? `- "${c.ten}"${c.tinh ? `, tính: ${c.tinh}` : ''}: mã '${c.ma}', diễn viên có tay chân (${BANG_DV.loai[c.loai].ten}), dùng p.dien_vien('${c.ma}', ...), đọc app/DIEN_VIEN.md.`
    : c.loai === 'thu' ? `- "${c.ten}"${c.tinh ? `, tính: ${c.tinh}` : ''}: mã '${c.ma}', dùng y như 'ho' (thú trên xe bánh lớn, cùng cỡ, cùng công thức máy quay).`
      : `- "${c.ten}"${c.tinh ? `, tính: ${c.tinh}` : ''}: mã '${c.ma}', xe biết nói, dùng y như '${c.gia_tri.kieu}' (cùng cỡ, cùng công thức máy quay).`);
  const tenBc = (m) => `'${m}' (${v.rieng?.[m]?.ten ?? BOI_CANH[m]})`;
  return `Bạn viết một phim ngắn hoạt hình 3D cho app NTV Render Video Game. Đọc app/DAO_DIEN.md và app/HUONG_DAN_CLAUDE.md trước khi viết.

THÔNG SỐ BẮT BUỘC
Mã việc: ${v.id}
Tệp duy nhất được viết: ${tep}
Trong du_an chỉ mở thư mục của chính phim này (du_an/${duongViec(v.id).split('/')[0]}). Các thư mục khác là phim khác của người dùng: không đọc, không chép cảnh từ đó; công thức đã đủ trong app/
Xem thử cả phim, mỗi cú ba ảnh ghép chung: node app/xem_thu.mjs ${v.id} dai
Soi kỹ thêm tới 6 giây trong cùng một lần: node app/xem_thu.mjs ${v.id} dai 4.5 12.8 (bỏ chữ dai nếu chỉ cần soi các giây đó)
Độ dài: đúng ${Number.isInteger(v.dai) ? `${v.dai} giây` : `${Math.round(v.dai * 24)}/24 giây (chừng ${+v.dai.toFixed(2)}), viết nguyên phân số ${Math.round(v.dai * 24)}/24 trong Phim(...), đừng làm tròn`}
${nhacQuay(v)}
Bối cảnh: ${v.boi_canh === 'tu_chon' ? `bạn tự chọn ${nen.join(' hoặc ')} cho hợp câu chuyện${bcRieng.length ? `; nhưng nếu câu chuyện diễn ra ở ${bcRieng.map((c) => `"${c.ten}" thì bắt buộc dùng '${c.ma}'`).join(', ở ')}` : ''}. Câu chuyện đi qua nhiều nơi thì làm nhiều đoạn (mục 7), mỗi nơi một Doan` : v.boi_canh_them?.length ? `phim đi qua đúng các nơi sau theo thứ tự, mỗi nơi một Doan (mục 7): ${[v.boi_canh, ...v.boi_canh_them].map(tenBc).join(', rồi ')}` : `${tenBc(v.boi_canh)}; chỉ thêm nơi khác khi câu chuyện nói rõ là sang nơi đó`}${anBc.length ? `
Bối cảnh người dùng đã ẩn, không tự chọn dù tài liệu có ghi, chỉ dùng khi câu chuyện gọi đích danh hoặc cảnh hiện tại đã có: ${anBc.map((m) => `'${m}' (${BOI_CANH[m] ?? tenCua(m)})`).join(', ')}` : ''}
Chuyển cảnh: ${(CHUYEN_CANH[v.chuyen_canh] ?? CHUYEN_CANH.tu_chon).nhac}. Người dùng tả cách chuyển trong câu chuyện thì theo lời họ: "mờ dần", "chuyển cảnh mờ" là 'hoa'; "tối dần", "màn hình đen" là 'den'; "sang phố", "về rừng" là thêm một Doan ở nơi đó; "một lúc sau", "hôm sau", "cuối cùng cũng tới nơi" là một Doan mới, kể cả cùng bối cảnh; "lia máy" là 'lia'; "vòng tròn khép lại" là 'tron'
Nhân vật: ${nv.length ? v.cha ? `đúng những nhân vật sau\n${nv.join('\n')}` : `người dùng chọn sẵn những nhân vật sau, bắt buộc có mặt\n${nv.join('\n')}\nCâu chuyện còn kể ai khác, con gì khác, xe nào khác thì thêm vào cho đủ từ kho; danh sách trên không phải là lý do để bỏ họ` : `bạn tự chọn từ kho${nvRieng.length ? '. Món riêng bên dưới được câu chuyện gọi đích danh thì bắt buộc dùng đúng mã của nó, không thay bằng nhân vật có sẵn' : ''}. Câu chuyện có người, con vật đứng trên chân mình, robot, đồ vật biết đi, hay cần đi bộ, nhảy múa, hát, ôm, bắt tay, cầm đồ thì đọc app/DIEN_VIEN.md rồi dùng p.dien_vien; nhóm nhảy được tới 8 diễn viên`}
${DU_NGUOI}${v.cha ? '' : `
${KE_DU}`}${an.length ? `
Nhân vật người dùng đã ẩn, không tự chọn, chỉ dùng khi câu chuyện gọi đích danh hoặc cảnh hiện tại đã có: ${an.map((m) => `'${m}' (${tenCua(m)})`).join(', ')}` : ''}
Hiệu ứng: người dùng chọn mức "${(HIEU_UNG[v.hieu_ung] ?? HIEU_UNG.vua).ten}" (${(HIEU_UNG[v.hieu_ung] ?? HIEU_UNG.vua).ta})
Lời thoại: ${thoai.length ? `giữ nguyên từng chữ\n${thoai.join('\n')}${canNoi > v.dai - .5 ? `\nLời thoại này cần khoảng ${Math.ceil(canNoi)} giây mà cảnh chỉ dài ${v.dai} giây. Làm lần lượt tới khi vừa: câu đầu nói ngay trong nửa giây đầu, các câu nối sát nhau; tăng toc của noi() tới 5.5; vẫn thừa thì bỏ trọn câu ít cần nhất cho câu chuyện, không cắt giữa câu, rồi nói rõ trong câu trả lời đã bỏ câu nào và cần bao nhiêu giây để đủ` : ''}` : 'người dùng không nhập riêng, theo câu chuyện bên dưới'}${mon.length ? `
Món người dùng tự tạo hoặc đã chọn, hợp lệ dù không có trong tài liệu. Món chưa được nêu ở mục Bối cảnh, Nhân vật thì chỉ dùng khi cảnh hiện tại đã có nó hoặc người dùng thật sự nói tới nó, không phải trùng một từ thường:\n${mon.join('\n')}` : ''}
${nhacMau({ boi_canh: sua || v.boi_canh === 'tu_chon', nhan_vat: sua || !nv.length, an: AN })}${nhacAnh(v, ' toc của noi() là số âm tiết tiếng Anh mỗi giây, để mặc định. Câu nói trong ngoặc kép của câu chuyện thì chuyển sang tiếng Anh, đã là tiếng Anh thì giữ nguyên. Câu trả lời cho người dùng và cột cuối của bảng CÚ vẫn viết tiếng Việt.')}${nhacAm(v)}${nhacHat(v)}
${nhacTn(v)}${nhacDoSan(AN, [v.prompt, v.yeu_cau].filter(Boolean).join('\n'))}${v.phan_dai ?? ''}
CÂU CHUYỆN NGƯỜI DÙNG VIẾT
<cau_chuyen>
${v.prompt}
</cau_chuyen>
${v.yeu_cau ? `
ĐÂY LÀ LẦN SỬA. ${tep} đã có sẵn cảnh hiện tại. Đọc lại tệp đó (đường dẫn này thay cho mọi đường dẫn cũ). ${doanSua ? 'Sửa đúng chỗ được chỉ và giữ nguyên phần còn lại.' : `Trước hết xem yêu cầu thuộc loại nào:
- Nói một chỗ cụ thể (một cú, một câu, một nhân vật, một tiếng, một lúc): sửa đúng chỗ đó, giữ nguyên phần còn lại.
- Góp ý chung (nhạt quá, chậm quá, chưa buồn cười, làm hay hơn, kịch tính hơn): đừng chỉ chỉnh vài con số. Phân cảnh lại như một đạo diễn: đổi nhịp cắt, cỡ cảnh, góc máy, diễn xuất, pha hành động, hiệu ứng và tiếng cho đúng ý góp ý; chỉ giữ nhân vật, bối cảnh, lời thoại người dùng viết, cốt chuyện và độ dài.`}
Nhân vật và bối cảnh đang có trong tệp là đúng, giữ nguyên dù khác mục Bối cảnh, Nhân vật ở trên. Yêu cầu sửa được ưu tiên hơn mục Bối cảnh và Nhân vật ở trên: nó bảo thêm, bớt hay đổi thì làm theo, kể cả với món riêng:
<yeu_cau_sua>
${v.yeu_cau}
</yeu_cau_sua>
${v.den ? `Chỉ sửa từ giây ${v.tu} đến giây ${v.den}, giữ nguyên các đoạn khác của phim.\n` : ''}${v.dai_cu ? `Độ dài phim đổi từ ${v.dai_cu} thành ${v.dai} giây: đặt lại giay trong Phim(...) và chỉnh các mốc thời gian cho vừa.\n` : ''}` : ''}${loi ? `
App vừa chạy ${tep} và gặp lỗi sau. Sửa tệp cho chạy được, rồi xem thử lại một ảnh:
<loi>
${loi.slice(0, 1500)}
</loi>
` : ''}${thieu?.length ? `
Bản vừa viết còn thiếu thứ người dùng kể đích danh mà kho CÓ SẴN. Sửa ${tep}: thêm vào cho đủ đúng loài, đúng số lượng, cho họ có việc trong câu chuyện và được máy quay nhìn rõ ít nhất một lần; giữ những gì đang hay. Rồi xem thử lại:
<con_thieu>
${thieu.map((t) => `- ${t.goc}${t.dung ? ` (bản vừa viết chỉ có: ${t.dung})` : ' (bản vừa viết đã bỏ)'}`).join('\n')}
</con_thieu>
` : ''}${thieuHat ? `
Bản vừa viết chưa có ai hát thật: trong ${tep} không có lệnh p.hat nào, nên người xem chỉ nghe giọng nói. Sửa ${tep} theo mục HÁT ở trên: đổi phần hát sang p.hat, chỉnh giờ và cú máy cho khớp, giữ những gì đang hay. Rồi xem thử lại.
` : ''}
Không cần liệt kê thư mục hay đọc mã của app.
Xong thì trả lời người dùng bằng tiếng Việt, tối đa 4 câu, không nói về mã nguồn, ảnh xem thử hay cảnh báo: cảnh diễn ra thế nào, và nếu có điều gì phải đổi so với yêu cầu thì nói rõ. Chỉ kể việc có trong bảng cú máy, có lệnh làm thật trong canh.py và nhìn thấy được ở ảnh xem thử: đặt hộp quà cạnh bé rồi cắt cảnh thì không được kể là bé mở quà hay được trao quà. Người dùng kể một việc mà cảnh chưa diễn được thì nói thẳng là phim chưa có việc đó. Con vật, đồ vật hay người nào trong câu chuyện mà app không có nên phải thay hoặc bỏ thì phải nói tên: app chưa có con gì, đã dùng con gì thay.
Sau câu trả lời, mỗi thứ như vậy ghi thêm một dòng riêng đúng khuôn \`THAY: thứ trong lời kể => thứ đã dùng\`, bỏ hẳn thì \`THAY: thứ trong lời kể => bỏ\`. App đọc các dòng này để báo cho người dùng, nên cả tên lẫn thứ thay viết bằng chữ dễ hiểu, không viết mã. Ví dụ: \`THAY: thú mỏ vịt => vịt vàng\`. Chỉ ghi khi hình dáng trong phim khác thứ người dùng kể: có đúng con đó trong kho dù mang tên riêng khác thì không phải là thay. Không thay gì thì không ghi dòng nào.
Thứ app CÓ mà bạn phải bớt (không đủ số, hoặc bỏ hẳn) thì không được ghi là THAY, không được nói app chưa có. Chỉ bớt khi vượt giới hạn ở mục Nhân vật, và ghi một dòng \`BOT: thứ trong lời kể => phim đang có gì | lý do ngắn, dễ hiểu\`. Ví dụ: \`BOT: 20 chiếc xe => 6 chiếc xe | một cảnh chỉ đủ chỗ cho 6 xe\`.${v.da_thay?.length ? `\nBản trước đang thay: ${v.da_thay.map((t) => `${t.goc} => ${t.dung || 'bỏ'}`).join('; ')}. Thứ nào bản này vẫn thay thì ghi lại.` : ''}`;
}
