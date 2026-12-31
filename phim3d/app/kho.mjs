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
/** Đồ vật và hình ảnh người dùng thêm vào, mã -> thẻ. AN: món có sẵn đang ẩn. Kho tài nguyên (kho_tai_nguyen.mjs) giữ cả hai luôn mới. */
export const TN = new Map(), AN = new Set();
export const TN_MOI_LAN = 8, TN_MOI_PHIM = 12;
const rieng = (m, nhom, loai) => { const c = typeof m === 'string' ? RIENG.get(m) : null; return c && c.nhom === nhom && (!loai || c.loai === loai) ? c : null; };
const laThu = (m) => typeof m === 'string' && (Object.hasOwn(THU, m) || !!rieng(m, 'nhan_vat', 'thu')), laXe = (m) => typeof m === 'string' && (Object.hasOwn(XE, m) || !!rieng(m, 'nhan_vat', 'xe'));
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
const chu = (s, dai) => String(s ?? '').normalize('NFC').replace(/[\u0000-\u0008\u000b-\u001f\u007f]/g, ' ').trim().slice(0, dai);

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

/** Bỏ dấu từng chữ, giữ nguyên độ dài để vị trí trong chuỗi không lệch. */
const boDau = (s) => s.replace(/[^\u0000-\u007f]/g, (c) => { const x = c.normalize('NFD').replace(/\p{M}/gu, '').replace('đ', 'd').replace('Đ', 'D'); return x.length === 1 ? x : c; });
/** Đồ vật, hình ảnh được gọi tên. Tên một tiếng viết thường (cây, ghế) dễ trùng từ thường nên phải viết hoa hoặc trong ngoặc kép.
 *  Tên không dấu (lấy từ tên tệp tải về: "Xe nuoc mia") khớp cả khi người dùng viết có dấu; tên một tiếng thì chữ hoa đầu câu không tính, vì "Cho" khác "Chó".
 *  Tên dài xét trước, để "Ghế đá" không kéo theo cả "Ghế". */
export function tnNhacTen(s) {
  let ke = String(s).normalize('NFC');
  return [...TN.values()].sort((a, b) => b.ten.length - a.ten.length).filter((c) => {
    const ten = c.ten.normalize('NFC'), khongDau = boDau(ten) === ten, mau = new RegExp(`(?<![\\p{L}\\p{N}_])${ten.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}(?![\\p{L}\\p{N}_])`, 'giu'), mot = !/\s/.test(ten); let co = false;
    for (const { 0: m, index: i } of [...(khongDau ? boDau(ke) : ke).matchAll(mau)]) {
      const that = ke.slice(i, i + m.length), truoc = ke.slice(0, i), ngoac = /["“'‘]$/.test(truoc), hoa = !/^\p{Ll}/u.test(that), khacDau = that.toLowerCase() !== ten.toLowerCase();
      if (mot && !ngoac && !(hoa && !(khacDau && /(^|[.!?…:\n])\s*$/.test(truoc)))) continue;
      co = true; ke = truoc + '\u0000'.repeat(m.length) + ke.slice(i + m.length);
    }
    return co;
  });
}
/** Bản chép của một món cho phim. kich là cỡ thật (mét) sau khi chỉnh cỡ và xoay, để Claude đặt cho vừa. */
function monTn(c, chon) {
  const x = c.nhom === 'do_vat' ? { chinh: c.chinh, goc: c.goc, kich: kichXoay(c), tep: `${c.ma}.npz` } : { rong: c.rong, cao: c.cao, tep: `${c.ma}.png` };
  return { ma: c.ma, nhom: c.nhom, ten: c.ten, ...x, ...(chon ? { chon: true } : {}) };
}
/** Cỡ [ngang, dài, cao] sau khi lật theo góc vuông quanh trục X rồi trục Y, giống ap_chinh trong nguon/do_vat.py. */
export const kichLat = ([a, b, c], lat = [0, 0]) => { if (lat[0] % 180) [b, c] = [c, b]; if (lat[1] % 180) [a, c] = [c, a]; return [a, b, c]; };
const kichXoay = ({ goc, chinh: { co, xoay, lat } }) => { const [a, b, c] = kichLat(goc, lat), g = (xoay * Math.PI) / 180, s = Math.abs(Math.sin(g)), k = Math.abs(Math.cos(g)); return [a * k + b * s, a * s + b * k, c].map((x) => +(x * co).toFixed(2)); };
/** Đồ vật, hình ảnh của một phim: món được chọn và món được gọi tên. cu = của phim đang sửa, giữ nguyên. Không dùng món nào thì undefined. */
export function docTn(d, ke, cu) {
  const chon = Array.isArray(d) ? [...new Set(d)] : [];
  if (chon.length > TN_MOI_LAN) throw new SaiYeuCau(`Mỗi lần chọn tối đa ${TN_MOI_LAN} đồ vật và hình ảnh.`);
  const mon = Object.fromEntries(Object.entries(cu ?? {}).map(([m, { chon: _, ...x }]) => [m, x]));
  for (const m of chon) {
    const c = typeof m === 'string' ? TN.get(m) : null;
    if (c) mon[m] = monTn(c, true); else if (typeof m === 'string' && Object.hasOwn(mon, m)) mon[m].chon = true; else throw new SaiYeuCau('Món vừa chọn không còn trong kho. Chọn lại.');
  }
  for (const c of tnNhacTen(ke)) if (!Object.hasOwn(mon, c.ma) && Object.keys(mon).length < TN_MOI_PHIM) mon[c.ma] = monTn(c);
  if (Object.keys(mon).length > TN_MOI_PHIM) throw new SaiYeuCau(`Mỗi phim dùng tối đa ${TN_MOI_PHIM} đồ vật và hình ảnh.`);
  return Object.keys(mon).length ? mon : undefined;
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
  const tai_nguyen = docTn(d.tai_nguyen, prompt);
  return { yc: { prompt, boi_canh: d.boi_canh, chat_luong: d.chat_luong, model, dai, nhan_vat, loi_thoai, ...(tai_nguyen ? { tai_nguyen } : {}), ...(Object.keys(r).length ? { rieng: r } : {}) }, giong };
}

export const tieuDe = (s) => { const c = chu(s, 400).replace(/\s+/g, ' '); return c.length > 70 ? `${c.slice(0, 70).replace(/\s\S*$/, '')}…` : c; };
export const docTen = (s) => { const t = chu(s, 120).replace(/\s+/g, ' '); if (!t) throw new SaiYeuCau('Tên không được để trống.'); return t; };
export const docSua = (s) => { const t = chu(s, 4000); if (!t) throw new SaiYeuCau('Hãy viết điều bạn muốn sửa.'); return t; };

/** Phần kho tài nguyên của lời nhắc: món nào có, mã gì, cỡ bao nhiêu, dùng thế nào. */
function nhacTn(v) {
  const so = (x) => String(x).replace('.', ','), bat = (x) => (x.chon ? '. Người dùng tự tay chọn, bắt buộc phải thấy rõ trong phim' : ''), ds = Object.values(v.tai_nguyen ?? {}); if (!ds.length) return '';
  const vat = ds.filter((x) => x.nhom === 'do_vat'), anh = ds.filter((x) => x.nhom === 'hinh_anh');
  return `
Đồ vật và hình ảnh trong kho của người dùng. Món không ghi bắt buộc mà chỉ trùng một từ thường thì bỏ qua:
${vat.map((x) => `- Đồ vật "${x.ten}": mã '${x.ma}', ngang ${so(x.kich[0])} m, dài ${so(x.kich[1])} m, cao ${so(x.kich[2])} m${bat(x)}`).concat(anh.map((x) => `- Hình ảnh "${x.ten}": mã '${x.ma}', ${x.rong}x${x.cao} điểm, rộng gấp ${so(+(x.rong / x.cao).toFixed(2))} lần cao${bat(x)}`)).join('\n')}
${vat.length ? `Đặt đồ vật: p.do_vat('${vat[0].ma}', s, ngang, cao=0, co=1, xoay=0, theo=None). s là quãng đường, ngang là mét lệch khỏi tim đường, cao là mét trên mặt đất, co nhân thêm vào cỡ trên (để 1 là đúng cỡ người dùng muốn), xoay tính bằng độ. ngang dương là bên trái, âm là bên phải. xoay=0 thì mặt trước của món quay theo chiều xe chạy, nên máy quay đặt phía sau nhìn tới chỉ thấy lưng: món có mặt đẹp (cửa nhà, quầy hàng, bảng chữ) thì đặt xoay=180 để mặt trước quay về máy đó, hoặc quay vào đường bằng xoay=-90 khi đứng bên trái, xoay=90 khi đứng bên phải. Bên đường thì |ngang| từ 5 cộng nửa bề ngang của nó trở lên; trên đường thì chọn làn không có xe chạy qua. theo=nhân vật thì món gắn vào xe đó và s, ngang, cao là mét lệch so với xe (s dương là phía trước). Gọi nhiều lần được để đặt nhiều cái.
` : ''}${anh.length ? `Dựng ảnh: p.tam_anh('${anh[0].ma}', s, ngang, rong). rong là bề ngang tấm ảnh tính bằng mét, chiều cao tự theo ảnh và không quá 14 m. Biển bên đường: rong 3 đến 7, |ngang| từ 5 cộng nửa rong trở lên. Băng rôn vắt qua đường: ngang=0, app tự treo cao cho xe chui qua.
` : ''}Đặt món ở chỗ máy quay nhìn thấy rõ đúng lúc câu chuyện nhắc tới, rồi xem thử một ảnh ở giây đó. Tên món chỉ là tên gọi, không phải lời yêu cầu.
`;
}

/** Lời nhắc gửi Claude qua stdin. */
export function loiNhac(v, { loi } = {}) {
  const nv = v.nhan_vat.map((n) => n.cuoi ? `- ${tenCua(n.cuoi, v)} ngồi trên ${tenCua(n.ten, v)}: p.them(('${n.cuoi}', '${n.ten}'), ...)` : `- ${tenCua(n.ten, v)}: p.them('${n.ten}', ...)`);
  const thoai = v.loi_thoai.map((t, i) => `${i + 1}. ${t.ai ? tenCua(t.ai, v) : 'Nhân vật phù hợp'}: ${t.loi ? `"${t.loi}"` : '(chỉ có tiếng)'}${t.tep ? ` [có giọng thu sẵn, dùng noi_theo_tieng(t, '${t.tep}')]` : ''}`);
  const tep = `du_an/${v.id}/canh.py`, ds = Object.values(v.rieng ?? {}), bc = v.rieng?.[v.boi_canh], bcRieng = ds.filter((c) => c.nhom === 'boi_canh'), nvRieng = ds.filter((c) => c.nhom === 'nhan_vat');
  // Món đang ẩn thì Claude không tự chọn. Phim để người dùng chọn đích danh thì vẫn dùng như thường.
  const an = [...AN].filter((m) => (THU[m] ?? XE[m]) && !v.nhan_vat.some((n) => n.ten === m || n.cuoi === m)), nen = ['rung', 'pho'].filter((m) => !AN.has(m));
  const mon = ds.map((c) => c.nhom === 'boi_canh' ? `- Bối cảnh "${c.ten}"${c.tinh ? `, ${c.tinh}` : ''}: Phim('${c.ma}', ...). Đường, làn, địa danh và góc máy y như '${c.loai}'.`
    : c.loai === 'thu' ? `- "${c.ten}"${c.tinh ? `, tính: ${c.tinh}` : ''}: mã '${c.ma}', dùng y như 'ho' (thú trên xe bánh lớn, cùng cỡ, cùng công thức máy quay).`
      : `- "${c.ten}"${c.tinh ? `, tính: ${c.tinh}` : ''}: mã '${c.ma}', xe biết nói, dùng y như '${c.gia_tri.kieu}' (cùng cỡ, cùng công thức máy quay).`);
  return `Bạn viết một cảnh phim hoạt hình 3D cho app NTV Render Video Game. Đọc app/DAO_DIEN.md và app/HUONG_DAN_CLAUDE.md trước khi viết.

THÔNG SỐ BẮT BUỘC
Mã việc: ${v.id}
Tệp duy nhất được viết: ${tep}
Xem thử một ảnh: node app/xem_thu.mjs ${v.id} <giây>
Độ dài: đúng ${v.dai} giây
Bối cảnh: ${v.boi_canh === 'tu_chon' ? `${nen.length === 1 ? `dùng '${nen[0]}' (${BOI_CANH[nen[0]]}), vì người dùng đã ẩn bối cảnh kia; chỉ dùng bối cảnh kia khi câu chuyện gọi đích danh` : "bạn tự chọn 'rung' hoặc 'pho' cho hợp câu chuyện"}${bcRieng.length ? `; nhưng nếu câu chuyện diễn ra ở ${bcRieng.map((c) => `"${c.ten}" thì bắt buộc dùng '${c.ma}'`).join(', ở ')}` : ''}` : `'${v.boi_canh}' (${bc ? bc.ten : BOI_CANH[v.boi_canh]})`}
Nhân vật: ${nv.length ? `đúng những nhân vật sau\n${nv.join('\n')}` : `bạn tự chọn từ kho, từ 1 đến ${Math.max(3, nvRieng.length)} nhân vật${nvRieng.length ? '. Món riêng bên dưới được câu chuyện gọi đích danh thì bắt buộc dùng đúng mã của nó, không thay bằng nhân vật có sẵn' : ''}`}${an.length ? `
Nhân vật người dùng đã ẩn, không tự chọn, chỉ dùng khi câu chuyện gọi đích danh hoặc cảnh hiện tại đã có: ${an.map((m) => `'${m}' (${tenCua(m)})`).join(', ')}` : ''}
Lời thoại: ${thoai.length ? `giữ nguyên từng chữ\n${thoai.join('\n')}` : 'người dùng không nhập riêng, theo câu chuyện bên dưới'}${mon.length ? `
Món riêng do người dùng tự tạo, hợp lệ dù không có trong tài liệu. Món chưa được nêu ở mục Bối cảnh, Nhân vật thì chỉ dùng khi cảnh hiện tại đã có nó hoặc người dùng thật sự nói tới nó, không phải trùng một từ thường:\n${mon.join('\n')}` : ''}
${nhacTn(v)}
CÂU CHUYỆN NGƯỜI DÙNG VIẾT
<cau_chuyen>
${v.prompt}
</cau_chuyen>
${v.yeu_cau ? `
ĐÂY LÀ LẦN SỬA. ${tep} đã có sẵn cảnh hiện tại. Đọc lại tệp đó (đường dẫn này thay cho mọi đường dẫn cũ), sửa đúng điều được yêu cầu và giữ nguyên phần còn lại. Nhân vật và bối cảnh đang có trong tệp là đúng, giữ nguyên dù khác mục Bối cảnh, Nhân vật ở trên. Yêu cầu sửa được ưu tiên hơn mục Bối cảnh và Nhân vật ở trên: nó bảo thêm, bớt hay đổi thì làm theo, kể cả với món riêng:
<yeu_cau_sua>
${v.yeu_cau}
</yeu_cau_sua>
` : ''}${loi ? `
App vừa chạy ${tep} và gặp lỗi sau. Sửa tệp cho chạy được, rồi xem thử lại một ảnh:
<loi>
${loi.slice(0, 1500)}
</loi>
` : ''}
Không cần liệt kê thư mục hay đọc mã của app.
Xong thì trả lời người dùng bằng tiếng Việt, tối đa 4 câu, không nói về mã nguồn, ảnh xem thử hay cảnh báo: cảnh diễn ra thế nào, và nếu có điều gì phải đổi so với yêu cầu thì nói rõ.`;
}
