// Kho nhân vật gốc và cách kiểm tra yêu cầu người dùng gửi lên.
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
};
/** Món người dùng tự tạo, mã -> công thức. Xưởng (tu_tao.mjs) giữ bảng này luôn mới. */
export const RIENG = new Map();
const rieng = (m, nhom, loai) => { const c = typeof m === 'string' ? RIENG.get(m) : null; return c && c.nhom === nhom && (!loai || c.loai === loai) ? c : null; };
const laThu = (m) => typeof m === 'string' && (Object.hasOwn(THU, m) || !!rieng(m, 'nhan_vat', 'thu')), laXe = (m) => typeof m === 'string' && (Object.hasOwn(XE, m) || !!rieng(m, 'nhan_vat', 'xe'));
/** Âm trong kho, mã -> { ma, ten, loai, dai }. Kho âm (am_thanh.mjs) giữ bảng này luôn mới. */
export const AM = new Map();
export const LOAI_AM = { nhac: 'Nhạc', tieng_dong: 'Tiếng động', moi_truong: 'Môi trường', giong: 'Giọng ghi âm' };
/** Tiếng có sẵn trong bộ tạo âm, loại -> [{ ma, ten }]; am_thanh.mjs điền lúc mở app. */
export const AM_SAN = {};
export const AM_MOI_LAN = 12, AM_MOI_PHIM = 24;
export const BOI_CANH = { rung: 'đường rừng', pho: 'thành phố', tu_chon: 'để Claude chọn' };
export const CHAT_LUONG = {
  nhap: { ten: 'Nháp nhanh', rong: 640, cao: 360, mau: 8 },
  // Bản xuất từ 1080p trở lên. Hình càng to càng ít mẫu mỗi điểm vì bộ khử nhiễu có nhiều điểm hơn để dựa vào.
  dep: { ten: '1080p', rong: 1920, cao: 1080, mau: 32 },
  '2k': { ten: '2K', rong: 2560, cao: 1440, mau: 24 },
  '4k': { ten: '4K', rong: 3840, cao: 2160, mau: 16 },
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
    [chu >= 600 ? 2 : chu >= 300 ? 1 : 0, 'lời kể nhiều chi tiết'],
  ];
  const tong = diem.reduce((s, [d]) => s + d, 0), co = diem.filter(([d]) => d).map(([, t]) => t).join(', ');
  if (tong >= 2) return { model: BAC[1], vi: co };
  return { model: BAC[0], vi: co || 'cảnh ngắn' };
}
export const DAI = { min: 2, max: 30 };
export const NHIEU_NHAT = 4;
/** Phim giữ bản chép công thức (v.rieng), nên vẫn đọc được tên sau khi món gốc bị xóa. */
const tenCua = (m, v) => (v?.rieng?.[m] ?? THU[m] ?? XE[m] ?? RIENG.get(m)).ten;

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

/** Món tự tạo được gọi tên trong lời kể. Tên một tiếng (Bông, Đêm) dễ trùng từ thường nên chỉ nhận khi viết hoa. */
export function monNhacTen(s) {
  const ke = String(s).normalize('NFC');
  return [...RIENG.values()].filter((c) => {
    const mau = c.ten.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'), mot = !/\s/.test(c.ten);
    return [...ke.matchAll(new RegExp(`(?<![\\p{L}\\p{N}])${mau}(?![\\p{L}\\p{N}])`, 'giu'))].some(([m]) => !mot || !/^\p{Ll}/u.test(m));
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
const CHI_AM = 'am|tieng|nhac|bai|hat|tep|file|giong|thanh', CHI_AM_CO_DAU = /^(?:tiếng|tieng|âm|am|thanh|nhạc|nhac|bài|bai|hát|hat|tệp|tep|file|giọng|giong)$/iu, LAY = /^(?:lay|dung|them|mo|bat|phat|chon|chen|ghep)$/, NOI = /^(?:và|va|với|cùng|cung|hoặc|hoac|rồi|roi|cả|lẫn)$/iu;
const DUOI_AM = /^\.(?:mp[234]|mpga|m4[abrv]|wave?|w64|flac|og[ga]|opus|aac|aiff?|wma|amr|3gp|web[ma]|mk[av]|mov)(?![\p{L}\p{N}])/iu, MO_NGOAC = /["“”'‘«]\s*$/, DONG_NGOAC = /^\s*["“”'’»]/, DAU_AM = /^(?:am thanh|bai hat|tieng|am|nhac)$/;

/** { dung: âm chắc chắn được gọi, gan: âm tên gần giống khi lời kể nói "trong kho" mà không khớp, thieu: những chữ không khớp âm nào }. */
export function amGoiTen(s) {
  const ke = String(s).normalize('NFC'), T = tachTieng(ke), chiem = new Uint8Array(T.length), dung = new Map(), giua = (i) => ke.slice(i > 0 ? T[i - 1].b : 0, i < T.length ? T[i].a : ke.length);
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
  const goi = [...AM.values()].flatMap((c) => {
    const w = tachTieng(c.ten), ra = [{ c, w, tat: 0 }], k = w.map((x) => x.k);
    for (const n of [2, 1]) if (w.length > n && DAU_AM.test(k.slice(0, n).join(' '))) { ra.push({ c, w: w.slice(n), tat: 1 }); break; }
    const g = tachTieng(c.ten.replace(/[([{].*?[)\]}]/g, ' ')); while (g.length > 1 && /^(?:v?\d+|final|copy|ban|moi)$/.test(g.at(-1).k)) g.pop();
    if (g.length > 1 && g.length < w.length) ra.push({ c, w: g, tat: 2 });
    return ra;
  }).filter((x) => x.w.length).sort((x, y) => y.w.length - x.w.length || x.tat - y.tat || y.c.ten.length - x.c.ten.length);
  const ranh = (i, n) => { for (let j = i + 1; j < i + n; j++) if (!/^[\s_.\-–()[\]{},&+'’]*$/.test(giua(j)) || cau[j] !== cau[i]) return false; return true; };
  const khop = (x, i, so = giong) => i + x.w.length <= T.length && x.w.every((y, j) => so(y, T[i + j])) && ranh(i, x.w.length), y_het = (x, y) => x.d === y.d;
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
  for (const ds of nhom.values()) for (const so of [y_het, giong]) for (const x of ds) if (!(x.tat && dung.has(x.c.ma))) for (let i = 0; i < T.length; i++) if (khop(x, i, so) && trong(x, i) && roRang(x, i)) nhan(x, i);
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
  return cu || co || Object.keys(mon).length ? { ...bat, mon } : undefined;
}

export function docYeuCau(d) {
  const prompt = chu(d?.prompt, 6000);
  if (!prompt) throw new SaiYeuCau('Hãy viết vài dòng kể cảnh phim bạn muốn.');
  if (typeof d.boi_canh !== 'string' || !(Object.hasOwn(BOI_CANH, d.boi_canh) || rieng(d.boi_canh, 'boi_canh'))) throw new SaiYeuCau('Bối cảnh không hợp lệ.');
  if (!Object.hasOwn(CHAT_LUONG, d.chat_luong)) throw new SaiYeuCau('Chất lượng không hợp lệ.');
  const model = docModel(d.model), dai = Number(d.dai);
  if (!Number.isInteger(dai) || dai < DAI.min || dai > DAI.max) throw new SaiYeuCau(`Độ dài phải từ ${DAI.min} đến ${DAI.max} giây.`);
  const nv = Array.isArray(d.nhan_vat) ? d.nhan_vat : [], dung = new Set();
  if (nv.length > NHIEU_NHAT) throw new SaiYeuCau(`Mỗi cảnh tối đa ${NHIEU_NHAT} nhân vật để máy dựng nổi.`);
  const nhan_vat = nv.map((n) => {
    const ten = n?.ten, cuoi = n?.cuoi || null;
    if (!laThu(ten) && !laXe(ten)) throw new SaiYeuCau('Nhân vật không có trong kho.');
    if (cuoi && !(laXe(ten) && laThu(cuoi))) throw new SaiYeuCau('Chỉ thú mới ngồi lên xe được.');
    for (const m of [ten, cuoi]) if (m) { if (dung.has(m)) throw new SaiYeuCau(`${tenCua(m)} đang được chọn hai lần.`); dung.add(m); }
    return cuoi ? { ten, cuoi } : { ten };
  });
  const thoai = Array.isArray(d.loi_thoai) ? d.loi_thoai.slice(0, 12) : [], giong = [];
  const loi_thoai = thoai.map((t) => {
    const ai = t?.ai || null, r = { ai, loi: chu(t?.loi, 400) };
    if (ai && !dung.has(ai)) throw new SaiYeuCau('Lời thoại của nhân vật chưa được chọn.');
    if (t?.wav) {
      const b = Buffer.from(String(t.wav), 'base64');
      if (!laWav16(b)) throw new SaiYeuCau('Tệp giọng nói phải là WAV 16-bit.');
      r.tep = `giong_${giong.length + 1}.wav`; giong.push({ tep: r.tep, b });
    }
    return r;
  }).filter((r) => r.loi || r.tep);
  // Món tự tạo được chọn, cùng món được nhắc tên trong câu chuyện khi người dùng để Claude chọn.
  const r = {}, them = (c) => { r[c.ma] = c; };
  for (const m of [...dung, d.boi_canh]) if (RIENG.has(m)) them(RIENG.get(m));
  for (const c of monNhacTen(prompt)) {
    if (c.nhom === 'boi_canh' ? d.boi_canh === 'tu_chon' : !nhan_vat.length && Object.values(r).filter((x) => x.nhom === 'nhan_vat').length < NHIEU_NHAT) them(c);
  }
  const am_thanh = docAm(d.am_thanh, prompt);
  return { yc: { prompt, boi_canh: d.boi_canh, chat_luong: d.chat_luong, model, dai, nhan_vat, loi_thoai, ...(am_thanh ? { am_thanh } : {}), ...(Object.keys(r).length ? { rieng: r } : {}) }, giong };
}

export const tieuDe = (s) => { const c = chu(s, 400).replace(/\s+/g, ' '); return c.length > 70 ? `${c.slice(0, 70).replace(/\s\S*$/, '')}…` : c; };
export const docTen = (s) => { const t = chu(s, 120).replace(/\s+/g, ' '); if (!t) throw new SaiYeuCau('Tên không được để trống.'); return t; };
export const docSua = (s) => { const t = chu(s, 4000); if (!t) throw new SaiYeuCau('Hãy viết điều bạn muốn sửa.'); return t; };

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
2. Người dùng xin một tiếng không có trong danh sách (tiếng bíp còi, tiếng nổ, tiếng xe rú, nhạc vui...): tự tạo, không hỏi lại. Tiếng có sẵn đúng ý thì gọi thẳng bằng mã: p.am('mã', giây) cho tiếng động, p.nen('mã') cho tiếng nền, p.nhac('mã') cho nhạc. Không có thì p.tao_am('ten_ngan', công thức) rồi gọi bằng tên đó; cách viết công thức ở mục 10 của app/HUONG_DAN_CLAUDE.md, loại 'tu_do' ghép được mọi thứ tiếng.${Object.entries(AM_SAN).map(([l, m]) => `\n   ${LOAI_AM[l] ?? 'Tiếng lạ'} có sẵn: ${m.map((x) => `${x.ma} (${x.ten})`).join(', ')}.`).join('')}
Mỗi tiếng đặt đúng giây việc đó xảy ra trong hình: phanh thì đúng lúc giảm tốc, nổ đúng lúc giật mình, vút đúng lúc xe qua máy. Tiếng của nhân vật nào thì thêm nv=nhân vật đó. Không bắt chước giọng người thật, không chép giai điệu có chủ.
`;
}

/** Lời nhắc gửi Claude qua stdin. */
export function loiNhac(v, { loi } = {}) {
  const nv = v.nhan_vat.map((n) => n.cuoi ? `- ${tenCua(n.cuoi, v)} ngồi trên ${tenCua(n.ten, v)}: p.them(('${n.cuoi}', '${n.ten}'), ...)` : `- ${tenCua(n.ten, v)}: p.them('${n.ten}', ...)`);
  const thoai = v.loi_thoai.map((t, i) => `${i + 1}. ${t.ai ? tenCua(t.ai, v) : 'Nhân vật phù hợp'}: ${t.loi ? `"${t.loi}"` : '(chỉ có tiếng)'}${t.tep ? ` [có giọng thu sẵn, dùng noi_theo_tieng(t, '${t.tep}')]` : ''}`);
  const tep = `du_an/${v.id}/canh.py`, ds = Object.values(v.rieng ?? {}), bc = v.rieng?.[v.boi_canh], bcRieng = ds.filter((c) => c.nhom === 'boi_canh'), nvRieng = ds.filter((c) => c.nhom === 'nhan_vat');
  const mon = ds.map((c) => c.nhom === 'boi_canh' ? `- Bối cảnh "${c.ten}"${c.tinh ? `, ${c.tinh}` : ''}: Phim('${c.ma}', ...). Đường, làn, địa danh và góc máy y như '${c.loai}'.`
    : c.loai === 'thu' ? `- "${c.ten}"${c.tinh ? `, tính: ${c.tinh}` : ''}: mã '${c.ma}', dùng y như 'ho' (thú trên xe bánh lớn, cùng cỡ, cùng công thức máy quay).`
      : `- "${c.ten}"${c.tinh ? `, tính: ${c.tinh}` : ''}: mã '${c.ma}', xe biết nói, dùng y như '${c.gia_tri.kieu}' (cùng cỡ, cùng công thức máy quay).`);
  return `Bạn viết một cảnh phim hoạt hình 3D cho app NTV Render Video Game. Đọc app/DAO_DIEN.md và app/HUONG_DAN_CLAUDE.md trước khi viết.

THÔNG SỐ BẮT BUỘC
Mã việc: ${v.id}
Tệp duy nhất được viết: ${tep}
Xem thử một ảnh: node app/xem_thu.mjs ${v.id} <giây>
Độ dài: đúng ${v.dai} giây
Bối cảnh: ${v.boi_canh === 'tu_chon' ? `bạn tự chọn 'rung' hoặc 'pho' cho hợp câu chuyện${bcRieng.length ? `; nhưng nếu câu chuyện diễn ra ở ${bcRieng.map((c) => `"${c.ten}" thì bắt buộc dùng '${c.ma}'`).join(', ở ')}` : ''}` : `'${v.boi_canh}' (${bc ? bc.ten : BOI_CANH[v.boi_canh]})`}
Nhân vật: ${nv.length ? `đúng những nhân vật sau\n${nv.join('\n')}` : `bạn tự chọn từ kho, từ 1 đến ${Math.max(3, nvRieng.length)} nhân vật${nvRieng.length ? '. Món riêng bên dưới được câu chuyện gọi đích danh thì bắt buộc dùng đúng mã của nó, không thay bằng nhân vật có sẵn' : ''}`}
Lời thoại: ${thoai.length ? `giữ nguyên từng chữ\n${thoai.join('\n')}` : 'người dùng không nhập riêng, theo câu chuyện bên dưới'}${mon.length ? `
Món riêng do người dùng tự tạo, hợp lệ dù không có trong tài liệu. Món chưa được nêu ở mục Bối cảnh, Nhân vật thì chỉ dùng khi cảnh hiện tại đã có nó hoặc người dùng thật sự nói tới nó, không phải trùng một từ thường:\n${mon.join('\n')}` : ''}
${nhacAm(v)}
CÂU CHUYỆN NGƯỜI DÙNG VIẾT
<cau_chuyen>
${v.prompt}
</cau_chuyen>
${v.yeu_cau ? `
ĐÂY LÀ LẦN SỬA. ${tep} đã có sẵn cảnh hiện tại. Đọc lại tệp đó (đường dẫn này thay cho mọi đường dẫn cũ), sửa đúng điều được yêu cầu và giữ nguyên phần còn lại. Nhân vật và bối cảnh đang có trong tệp là đúng, giữ nguyên dù khác mục Bối cảnh, Nhân vật ở trên. Yêu cầu sửa được ưu tiên hơn mục Bối cảnh và Nhân vật ở trên: nó bảo thêm, bớt hay đổi thì làm theo, kể cả với món riêng:
<yeu_cau_sua>
${v.yeu_cau}
</yeu_cau_sua>
${v.den ? `Chỉ sửa từ giây ${v.tu} đến giây ${v.den}, giữ nguyên các đoạn khác của phim.\n` : ''}${v.dai_cu ? `Độ dài phim đổi từ ${v.dai_cu} thành ${v.dai} giây: đặt lại giay trong Phim(...) và chỉnh các mốc thời gian cho vừa.\n` : ''}` : ''}${loi ? `
App vừa chạy ${tep} và gặp lỗi sau. Sửa tệp cho chạy được, rồi xem thử lại một ảnh:
<loi>
${loi.slice(0, 1500)}
</loi>
` : ''}
Không cần liệt kê thư mục hay đọc mã của app.
Xong thì trả lời người dùng bằng tiếng Việt, tối đa 4 câu, không nói về mã nguồn, ảnh xem thử hay cảnh báo: cảnh diễn ra thế nào, và nếu có điều gì phải đổi so với yêu cầu thì nói rõ.`;
}
