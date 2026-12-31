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
export const BOI_CANH = { rung: 'đường rừng', pho: 'thành phố', tu_chon: 'để Claude chọn' };
/** Ô "Chuyển cảnh" trong Làm phim; nhac là câu đưa vào lời nhắc cho Claude. */
export const CHUYEN_CANH = {
  tu_chon: { ten: 'Claude chọn', nhac: 'bạn tự chọn theo mục 6b của hướng dẫn; trong một hành động liền mạch vẫn cắt thẳng' },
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
/** Model viết cảnh, khóa là mã model truyền cho --model. Có bản mới thì thêm một dòng ở đây; mac_dinh thì không truyền --model. */
export const MODEL = {
  tu_dong: { ten: 'Tự động', nhom: '', ta: 'App xét độ khó của cảnh: đơn giản dùng Haiku 5.5, vừa phải dùng Sonnet 5.6, nhiều chi tiết dùng Opus 5.6.' },
  'claude-opus-5-6': { ten: 'Opus 5.6', nhom: 'Opus', ta: 'Kỹ, hợp cảnh nhiều nhân vật và nhiều chi tiết. Thường lâu hơn và tốn hạn mức hơn Sonnet.' },
  'claude-opus-5-5': { ten: 'Opus 5.5', nhom: 'Opus', ta: 'Bản Opus trước.' },
  'claude-sonnet-5-6': { ten: 'Sonnet 5.6', nhom: 'Sonnet', ta: 'Cân bằng, hợp phần lớn cảnh phim.' },
  'claude-sonnet-5-5': { ten: 'Sonnet 5.5', nhom: 'Sonnet', ta: 'Bản Sonnet trước.' },
  'claude-haiku-5-5': { ten: 'Haiku 5.5', nhom: 'Haiku', ta: 'Nhanh và nhẹ, hợp cảnh ngắn, đơn giản.' },
  'claude-haiku-4-5': { ten: 'Haiku 4.5', nhom: 'Haiku', ta: 'Bản Haiku trước.' },
  'claude-fable-5-2': { ten: 'Fable 5.2', nhom: 'Fable', ta: 'Mạnh nhất, tốn hạn mức nhất. Chỉ nên dùng cho cảnh thật khó.' },
  mac_dinh: { ten: 'Theo Claude Code trên máy', nhom: '', ta: 'Dùng model đang đặt trong Claude Code của bạn.' },
};
export const docModel = (m) => { if (m === undefined || m === null || m === '') return 'tu_dong'; if (typeof m !== 'string' || !Object.hasOwn(MODEL, m)) throw new SaiYeuCau('Model không hợp lệ.'); return m; };

const BAC = ['claude-haiku-5-5', 'claude-sonnet-5-6', 'claude-opus-5-6'];
/** Chế độ Tự động: chấm độ khó từ chính yêu cầu, không gọi thêm Claude. loi = cảnh vừa hỏng thì lên một bậc so với lần trước. */
export function chonModel(v, { loi, truoc } = {}) {
  if (v.model !== 'tu_dong') return { model: v.model ?? 'mac_dinh', vi: '' };
  if (loi) return { model: BAC[Math.min(2, Math.max(0, BAC.indexOf(truoc)) + 1)], vi: 'cảnh vừa gặp lỗi nên cần model kỹ hơn' };
  const so = v.nhan_vat.reduce((n, x) => n + (x.cuoi ? 2 : 1), 0), chu = v.prompt.length + (v.yeu_cau?.length ?? 0), thoai = v.loi_thoai.length;
  const diem = [
    [so >= 4 ? 2 : so === 3 ? 1 : 0, `${so} nhân vật`],
    [v.dai >= 20 ? 2 : v.dai >= 12 ? 1 : 0, `dài ${v.dai} giây`],
    [thoai >= 5 ? 2 : thoai >= 3 ? 1 : 0, `${thoai} câu thoại`],
    [v.boi_canh_them?.length ? 1 : 0, `${1 + (v.boi_canh_them?.length ?? 0)} bối cảnh`],
    [chu >= 600 ? 2 : chu >= 300 ? 1 : 0, 'lời kể nhiều chi tiết'],
  ];
  const tong = diem.reduce((s, [d]) => s + d, 0), co = diem.filter(([d]) => d).map(([, t]) => t).join(', ');
  if (tong >= 2) return { model: BAC[2], vi: co };
  // Sửa cảnh có sẵn phải hiểu đúng mã cũ nên không dùng model nhẹ nhất.
  if (tong === 0 && !v.yeu_cau && v.dai <= 6 && so === 1 && thoai <= 1 && chu <= 160) return { model: BAC[0], vi: 'cảnh ngắn, đơn giản' };
  return { model: BAC[1], vi: co || 'cảnh vừa phải' };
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

export function docYeuCau(d) {
  const prompt = chu(d?.prompt, 6000);
  if (!prompt) throw new SaiYeuCau('Hãy viết vài dòng kể cảnh phim bạn muốn.');
  if (typeof d.boi_canh !== 'string' || !(Object.hasOwn(BOI_CANH, d.boi_canh) || rieng(d.boi_canh, 'boi_canh'))) throw new SaiYeuCau('Bối cảnh không hợp lệ.');
  const laBc = (m) => typeof m === 'string' && (m === 'rung' || m === 'pho' || !!rieng(m, 'boi_canh')), noi = Array.isArray(d.boi_canh_them) ? d.boi_canh_them : [];
  if (!noi.every(laBc)) throw new SaiYeuCau('Bối cảnh không hợp lệ.');
  if (noi.length && d.boi_canh === 'tu_chon') throw new SaiYeuCau('Chọn nơi mở phim trước rồi mới thêm nơi tiếp theo.');
  if (noi.length >= NHIEU_BOI_CANH) throw new SaiYeuCau(`Mỗi phim tối đa ${NHIEU_BOI_CANH} bối cảnh.`);
  const chuyen_canh = d.chuyen_canh || 'tu_chon';
  if (typeof chuyen_canh !== 'string' || !Object.hasOwn(CHUYEN_CANH, chuyen_canh)) throw new SaiYeuCau('Kiểu chuyển cảnh không hợp lệ.');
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
  for (const m of [...dung, d.boi_canh, ...noi]) if (RIENG.has(m)) them(RIENG.get(m));
  for (const c of monNhacTen(prompt)) {
    if (c.nhom === 'boi_canh' ? d.boi_canh === 'tu_chon' || Object.values(r).filter((x) => x.nhom === 'boi_canh').length < NHIEU_BOI_CANH : !nhan_vat.length && Object.values(r).filter((x) => x.nhom === 'nhan_vat').length < NHIEU_NHAT) them(c);
  }
  return { yc: { prompt, boi_canh: d.boi_canh, ...(noi.length ? { boi_canh_them: noi } : {}), chuyen_canh, chat_luong: d.chat_luong, model, dai, nhan_vat, loi_thoai, ...(Object.keys(r).length ? { rieng: r } : {}) }, giong };
}

export const tieuDe = (s) => { const c = chu(s, 400).replace(/\s+/g, ' '); return c.length > 70 ? `${c.slice(0, 70).replace(/\s\S*$/, '')}…` : c; };
export const docTen = (s) => { const t = chu(s, 120).replace(/\s+/g, ' '); if (!t) throw new SaiYeuCau('Tên không được để trống.'); return t; };
export const docSua = (s) => { const t = chu(s, 4000); if (!t) throw new SaiYeuCau('Hãy viết điều bạn muốn sửa.'); return t; };

/** Lời nhắc gửi Claude qua stdin. */
export function loiNhac(v, { loi } = {}) {
  const nv = v.nhan_vat.map((n) => n.cuoi ? `- ${tenCua(n.cuoi, v)} ngồi trên ${tenCua(n.ten, v)}: p.them(('${n.cuoi}', '${n.ten}'), ...)` : `- ${tenCua(n.ten, v)}: p.them('${n.ten}', ...)`);
  const thoai = v.loi_thoai.map((t, i) => `${i + 1}. ${t.ai ? tenCua(t.ai, v) : 'Nhân vật phù hợp'}: ${t.loi ? `"${t.loi}"` : '(chỉ có tiếng)'}${t.tep ? ` [có giọng thu sẵn, dùng noi_theo_tieng(t, '${t.tep}')]` : ''}`);
  const tep = `du_an/${v.id}/canh.py`, ds = Object.values(v.rieng ?? {}), bcRieng = ds.filter((c) => c.nhom === 'boi_canh'), nvRieng = ds.filter((c) => c.nhom === 'nhan_vat');
  const mon = ds.map((c) => c.nhom === 'boi_canh' ? `- Bối cảnh "${c.ten}"${c.tinh ? `, ${c.tinh}` : ''}: Phim('${c.ma}', ...). Đường, làn, địa danh và góc máy y như '${c.loai}'.`
    : c.loai === 'thu' ? `- "${c.ten}"${c.tinh ? `, tính: ${c.tinh}` : ''}: mã '${c.ma}', dùng y như 'ho' (thú trên xe bánh lớn, cùng cỡ, cùng công thức máy quay).`
      : `- "${c.ten}"${c.tinh ? `, tính: ${c.tinh}` : ''}: mã '${c.ma}', xe biết nói, dùng y như '${c.gia_tri.kieu}' (cùng cỡ, cùng công thức máy quay).`);
  const tenBc = (m) => `'${m}' (${v.rieng?.[m]?.ten ?? BOI_CANH[m]})`;
  return `Bạn viết một phim ngắn hoạt hình 3D cho app NTV Render Video Game. Đọc app/HUONG_DAN_CLAUDE.md trước khi viết.

THÔNG SỐ BẮT BUỘC
Mã việc: ${v.id}
Tệp duy nhất được viết: ${tep}
Xem thử một ảnh: node app/xem_thu.mjs ${v.id} <giây>
Độ dài: đúng ${v.dai} giây
Bối cảnh: ${v.boi_canh === 'tu_chon' ? `bạn tự chọn 'rung' hoặc 'pho' cho hợp câu chuyện${bcRieng.length ? `; nhưng nếu câu chuyện diễn ra ở ${bcRieng.map((c) => `"${c.ten}" thì bắt buộc dùng '${c.ma}'`).join(', ở ')}` : ''}. Câu chuyện đi qua nhiều nơi thì làm nhiều đoạn (mục 6b), mỗi nơi một Doan` : v.boi_canh_them?.length ? `phim đi qua đúng các nơi sau theo thứ tự, mỗi nơi một Doan (mục 6b): ${[v.boi_canh, ...v.boi_canh_them].map(tenBc).join(', rồi ')}` : `${tenBc(v.boi_canh)}; chỉ thêm nơi khác khi câu chuyện nói rõ là sang nơi đó`}
Chuyển cảnh: ${(CHUYEN_CANH[v.chuyen_canh] ?? CHUYEN_CANH.tu_chon).nhac}. Người dùng tả cách chuyển trong câu chuyện thì theo lời họ: "mờ dần", "chuyển cảnh mờ" là 'hoa'; "tối dần", "màn hình đen" là 'den'; "sang phố", "về rừng" là thêm một Doan ở nơi đó; "một lúc sau", "hôm sau", "cuối cùng cũng tới nơi" là một Doan mới, kể cả cùng bối cảnh; "lia máy" là 'lia'; "vòng tròn khép lại" là 'tron'
Nhân vật: ${nv.length ? `đúng những nhân vật sau\n${nv.join('\n')}` : `bạn tự chọn từ kho, từ 1 đến ${Math.max(3, nvRieng.length)} nhân vật${nvRieng.length ? '. Món riêng bên dưới được câu chuyện gọi đích danh thì bắt buộc dùng đúng mã của nó, không thay bằng nhân vật có sẵn' : ''}`}
Lời thoại: ${thoai.length ? `giữ nguyên từng chữ\n${thoai.join('\n')}` : 'người dùng không nhập riêng, theo câu chuyện bên dưới'}${mon.length ? `
Món riêng do người dùng tự tạo, hợp lệ dù không có trong tài liệu. Món chưa được nêu ở mục Bối cảnh, Nhân vật thì chỉ dùng khi cảnh hiện tại đã có nó hoặc người dùng thật sự nói tới nó, không phải trùng một từ thường:\n${mon.join('\n')}` : ''}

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
