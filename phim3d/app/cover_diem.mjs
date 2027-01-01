// Bảng điểm: so phim cover với bản dựng đã duyệt và với video mẫu. Chỉ dùng số đo được, chỗ nào không đo được thì nói là không đo được.
import { CO, FPS, canPhan, so3 } from './cover_viet.mjs';

/** Cỡ cảnh trong bảng phân cảnh của app là đo từ hình thật; mỗi cỡ của mẫu chấp nhận những cỡ đo này.
 *  Thước của app đo theo chiều cao nhân vật nên khá thô: cú 'trung' do chính app đặt máy hay đo ra 'Cận cảnh', xe thấp thì đo ra xa hơn mắt thấy. Vì vậy chỉ bắt lỗi khi lệch hẳn. */
const CO_DO = { dai_canh: ['Toàn cảnh', 'Toàn thân'], toan: ['Toàn cảnh', 'Toàn thân', 'Trung cảnh'], trung: ['Toàn thân', 'Trung cảnh', 'Cận cảnh'], can: ['Trung cảnh', 'Cận cảnh'], dac_ta: ['Cận cảnh'] };
/** Câu nói vắt qua hai đoạn phim phải tách làm hai lệnh nói liền nhau: nối lại rồi mới so chữ. */
function noiCau(loi, muon) {
  const ra = [], du = new Set(muon.map((l) => gon(l.chu))); for (const l of [...loi].sort((a, b) => a.tu - b.tu)) { const c = ra.at(-1), k = c && gon(c.chu + l.chu); if (c && c.ai === l.ai && l.tu - c.den < .8 && !du.has(gon(c.chu)) && !du.has(gon(l.chu)) && [...du].some((d) => d.startsWith(k))) { c.chu += ` ${l.chu}`; c.den = l.den; } else ra.push({ ...l }); }
  return ra;
}
export const LECH_CAT = 2; // khung
const s = (x) => String(+Number(x).toFixed(2)).replace('.', ',');
const gon = (x) => String(x ?? '').normalize('NFC').toLowerCase().replace(/[^\p{L}\p{N}]+/gu, '');
const cung = (a, b) => (a < 0) === (b < 0);

/** pc: { cu, loi } của phan_canh.json. do_: số đo của chính tệp phim (null khi phim chưa vẽ). sl: số đo của mẫu. canh: nội dung canh.py. edit: có giữ cách cắt của mẫu không. */
export function chamDiem({ bd, pc, do_ = null, sl = null, canh = '', edit = true, them: phu = null }) {
  const muc = [], them = (ma, ten, tong, lech, ghi) => muc.push({ ma, ten, tong, dat: Math.max(0, tong - lech.length), lech, ...(ghi ? { ghi } : {}) });
  const n = bd.cu.length, m = pc.cu.length;
  them('so_cu', 'Số cú máy', 1, n === m ? [] : [{ giay: 0, chu: `Phim có ${m} cú, bản dựng có ${n} cú.` }]);
  // Chỗ cắt: giờ trong cảnh là chính; phim đã vẽ thì lấy giờ đo trên hình nếu thấy chỗ cắt ở gần đó.
  const lechCat = []; let mo = 0; const thay = do_ ? do_.cu.slice(1).filter((c) => c.vao === 'cat').map((c) => c.tu) : []; // chỗ hòa mờ đo trên hình không chắc tới từng khung: lấy giờ trong cảnh
  bd.cu.slice(1).forEach((c, i) => {
    const gan = pc.cu.slice(1).reduce((a, x) => (a === null || Math.abs(x.tu - c.tu) < Math.abs(a - c.tu) ? x.tu : a), null); let that = gan;
    if (do_ && gan !== null) { const h = thay.find((t) => Math.abs(t - gan) <= 6 / FPS); if (h === undefined) mo++; else that = h; }
    const lech = that === null ? Infinity : Math.round((that - c.tu) * FPS);
    if (Math.abs(lech) > LECH_CAT) lechCat.push({ giay: c.tu, chu: that === null || Math.abs(lech) > FPS ? `Thiếu chỗ cắt ở giây ${s(c.tu)}, vào cú ${i + 2}.` : `Cú ${i + 2} phải vào ở giây ${s(c.tu)}, đang ${lech > 0 ? 'trễ' : 'sớm'} ${Math.abs(lech)} khung.` });
  });
  if (n > 1) them('cat', `Giây cắt, lệch tối đa ${LECH_CAT} khung`, n - 1, lechCat, mo ? `${mo} chỗ cắt không thấy rõ trên hình, lấy giờ ghi trong cảnh.` : '');
  const ung = (c) => pc.cu.reduce((a, x) => { const chung = Math.min(x.den, c.den) - Math.max(x.tu, c.tu); return chung > (a?.chung ?? 0) ? { x, chung } : a; }, null)?.x;
  them('co', 'Cỡ cảnh', n, bd.cu.flatMap((c) => { const x = ung(c); if (x && canPhan(c, sl?.cu?.find((g) => (g.goc ?? g.so) === c.goc))) return []; /* cận tay, cận chân: thước đo cỡ theo mặt nên không chấm được */ return x && CO_DO[c.co].includes(x.co) ? [] : [{ giay: c.tu, chu: `Cú ${c.so} ở giây ${s(c.tu)} cần ${CO[c.co]}, đang là ${x?.co ?? 'không có hình'}.`, cho_claude: `Cú ${c.so} ở giây ${s(c.tu)} cần co='${c.co}', đang là ${x?.co ?? 'không có hình'}.` }]; }));
  if (do_ && sl && edit && !phu?.muc.some((m) => m.ma === 'may_quay')) { // có phần đo máy quay kỹ hơn thì thôi mục này
    const co = sl.cu.map((c, i) => [c, bd.cu.find((b) => b.goc && b.goc === (c.goc ?? c.so)) ?? (bd.cu[i]?.goc ? null : bd.cu[i])]).filter(([c, b]) => b && c.may && Math.abs(c.may.ngang) > .07);
    if (co.length) them('huong', 'Hướng hình trôi', co.length, co.flatMap(([c, b]) => { const x = do_.cu.reduce((a, y) => { const q = Math.min(y.den, b.den) - Math.max(y.tu, b.tu); return q > (a?.q ?? 0) ? { y, q } : a; }, null)?.y; return x?.may && Math.abs(x.may.ngang) > .02 && cung(x.may.ngang, c.may.ngang) ? [] : [{ giay: b.tu, chu: `Cú ${b.so} ở giây ${s(b.tu)}: mẫu trôi sang ${c.may.ngang > 0 ? 'phải' : 'trái'}, phim ${!x?.may ? 'không đo được' : Math.abs(x.may.ngang) <= .02 ? 'gần như đứng yên' : 'trôi ngược lại'}.` }]; }));
  }
  const coChu = bd.cu.filter((c) => c.chu), ma = gon(canh); if (coChu.length) them('chu', 'Chữ trên hình', coChu.length, coChu.filter((c) => !ma.includes(gon(c.chu))).map((c) => ({ giay: c.tu, chu: `Thiếu chữ "${c.chu}" ở giây ${s(c.tu)}.` })));
  if (bd.loi.length) {
    const con = noiCau(pc.loi, bd.loi); them('loi', 'Lời thoại đúng câu, đúng giây', bd.loi.length, bd.loi.flatMap((l, i) => {
      const k = con.reduce((a, x, j) => { const d = Math.abs(x.tu - l.tu) + (x.chu && gon(x.chu) !== gon(l.chu) ? 3 : 0); return d < a.d ? { d, j } : a; }, { d: 9, j: -1 }), x = con[k.j]; if (!x) return [{ giay: l.tu, chu: `Thiếu câu ${i + 1} ở giây ${s(l.tu)}.` }]; con.splice(k.j, 1);
      if (Math.abs(x.tu - l.tu) > .25) return [{ giay: l.tu, chu: `Câu ${i + 1} phải bắt đầu ở giây ${s(l.tu)}, đang ở giây ${s(x.tu)}.` }]; return x.chu && gon(x.chu) !== gon(l.chu) ? [{ giay: l.tu, chu: `Câu ${i + 1} ở giây ${s(l.tu)} sai chữ.` }] : [];
    }));
    // Người đang nói phải thấy mặt: chỉ xét những lúc bản dựng có người đó trong cú, cú cận tay, cận chân thì thôi.
    const xet = pc.loi.flatMap((x) => {
      if (!Array.isArray(x.thay)) return []; const l = bd.loi.reduce((a, y) => (Math.abs(y.tu - x.tu) < Math.abs((a?.tu ?? Infinity) - x.tu) ? y : a), null); if (!l || Math.abs(l.tu - x.tu) > 1) return [];
      const luc = x.thay.filter(([t]) => { const c = bd.cu.find((y) => x.tu + t >= y.tu && x.tu + t < y.den); return c?.nv.includes(l.ai) && !canPhan(c, sl?.cu?.find((g) => (g.goc ?? g.so) === c.goc)); }); return luc.length ? [{ x, khuat: luc.filter(([, p]) => p < .5), n: luc.length }] : [];
    });
    if (xet.length) them('mat_noi', 'Thấy mặt người đang nói', xet.length, xet.filter((o) => o.khuat.length >= Math.max(1, o.n * .3)).map(({ x, khuat }) => ({ giay: x.tu + khuat[0][0], chu: `Giây ${s(x.tu + khuat[0][0])} tới ${s(x.tu + khuat.at(-1)[0])}: ${x.ai} đang nói mà không thấy mặt, bị che, quay lưng hoặc ra ngoài hình.`, cho_claude: `Giây ${s(x.tu + khuat[0][0])} tới ${s(x.tu + khuat.at(-1)[0])}: ${x.ai} đang nói mà không thấy mặt. Dời chỗ đứng trên mặt đất cho không ai che mặt nhau, hoặc đổi goc, ben của cú đó; không đổi giây cắt, không đổi co.` })));
    if (do_) { const to = do_.to ?? []; them('tieng', 'Nghe được tiếng ở mỗi câu', bd.loi.length, to.length ? bd.loi.filter((l) => !(Math.max(-99, ...to.slice(Math.floor(l.tu * 10), Math.ceil(l.den * 10) + 1)) > -40)).map((l) => ({ giay: l.tu, chu: `Không nghe thấy tiếng ở câu bắt đầu giây ${s(l.tu)}.` })) : [{ giay: 0, chu: 'Phim không có tiếng.' }]); }
  }
  else if (pc.loi?.length) them('loi', 'Lời thoại đúng câu, đúng giây', 1, [{ giay: pc.loi[0].tu, chu: `Phim có ${pc.loi.length} câu nói mà bản dựng không có. Bỏ các câu đó.` }]);
  const NANG = { so_cu: 2, cat: 3, co: 2, huong: 1, chu: 1, loi: 2, mat_noi: 2, tieng: 1 }, tong = muc.reduce((a, x) => a + NANG[x.ma], 0) + (phu?.muc ?? []).reduce((a, x) => a + x.he_so, 0);
  return { diem: Math.round((muc.reduce((a, x) => a + NANG[x.ma] * x.dat / x.tong, 0) + (phu?.muc ?? []).reduce((a, x) => a + x.he_so * x.diem / 100, 0)) / tong * 100), ...(phu ? { them: phu } : {}), muc, giai_doan: do_ ? 'phim' : 'phan_canh' };
}

/** Những lỗi đáng cho Claude sửa ngay trước khi vẽ, thành lời sửa. null khi không có gì phải sửa. */
export function loiSua(d, bd, { caPhim = false } = {}) {
  const ds = [...d.muc.flatMap((m) => m.lech.map((l) => l.cho_claude ?? l.chu)), ...(d.them?.lech ?? []).map((l) => `Giây ${s(l.giay)}: ${l.chu}`)]; if (!ds.length) return null;
  if (caPhim) return `App vừa so phim với bảng dựng và thấy các chỗ lệch sau, giờ tính theo cả phim. Sửa đúng những chỗ này, giữ nguyên phần còn lại, không đổi độ dài chương nào:\n${ds.slice(0, 40).map((x) => `- ${x}`).join('\n')}`.slice(0, 3900);
  const moc = bd.cu.map((c) => `${so3(c.tu)}-${so3(c.den)}`).join(', ');
  return `App vừa so cảnh với bảng dựng đã duyệt và thấy các chỗ lệch sau. Sửa đúng những chỗ này, giữ nguyên phần còn lại:\n${ds.slice(0, 24).map((x) => `- ${x}`).join('\n')}\nPhim phải có đúng ${bd.cu.length} cú, tu-den lần lượt là: ${moc} (giờ cả phim). Cỡ cảnh sai thì đổi co hoặc tieu_cu của cú đó, không đổi giây.`.slice(0, 3900);
}

/** Phần đo thêm trên hình của nguon/cover_cham.py: máy quay, tông màu, lỗi hoạt ảnh. d: bang_diem.json. edit: phim có giữ cách dựng của mẫu không. */
export function docCham(d, { edit }) {
  const so_ = (x) => (typeof x === 'number' && Number.isFinite(x) ? Math.max(0, Math.min(100, x)) : null), muc = [], lech = [], cau = (x) => String(x ?? '').slice(0, 240); if (!d || typeof d !== 'object') return null;
  if (edit) for (const [ma, he] of [['may_quay', 2], ['mau', 1]]) { const diem = so_(d.muc?.[ma]?.diem); if (diem !== null) muc.push({ ma, ten: ma === 'mau' ? 'Tông màu' : 'Máy quay', diem, he_so: he }); }
  if (muc.length) for (const l of Array.isArray(d.lech) ? d.lech : []) if (['may_quay', 'mau'].includes(l?.muc) && Number.isFinite(l.tu)) lech.push({ giay: l.tu, ten: l.muc === 'mau' ? 'Tông màu' : 'Máy quay', chu: cau(l.cau).replace(/^Giây [^:]{1,30}: */, '').replace(/^./, (c) => c.toUpperCase()), nang: l.nang > .55 ? 2 : 1 });
  const ha = so_(d.diem_hoat_anh); if (ha !== null) { muc.push({ ma: 'hoat_anh', ten: 'Hoạt ảnh không lỗi', diem: ha, he_so: 2 }); for (const l of (Array.isArray(d.loi_hoat_anh) ? d.loi_hoat_anh : []).slice(0, 20)) if (Number.isFinite(l?.tu)) lech.push({ giay: l.tu, ten: 'Lỗi hoạt ảnh', chu: cau(l.cau), nang: l.nang < .45 ? 1 : 3, hoat_anh: so_((l.nang ?? 0) * 100) ?? 0 }); }
  return muc.length ? { muc, lech } : null;
}

/** Lời nhờ Claude sửa lỗi hoạt ảnh thấy trên phim đã vẽ xong. loi: [{ giay, chu }]. */
export const loiSuaHinh = (loi) => `App xem lại phim đã vẽ xong và thấy lỗi hoạt ảnh ở các chỗ sau:\n${loi.slice(0, 20).map((l) => `- Giây ${s(l.giay)}: ${l.chu.replace(/^Giây [^:]{1,30}: */, '')}`).join('\n')}\nTìm nguyên nhân trong cảnh: hai vật nằm trùng chỗ, vật che sát máy, khói hay chớp sáng quá gắt, nhân vật đổi chỗ đột ngột, máy giật. Sửa đúng những chỗ đó; chớp sáng hay khói cố ý thì làm dịu đi. Giữ nguyên số cú máy, giây cắt, lời thoại và độ dài.`;

/** Khuôn trang So hai phim cần: mỗi mục trên 100, chỗ lệch có giây và mức nặng 1..3. */
export function choTrang(d, bd) {
  const NANG = { so_cu: 3, cat: 3, loi: 3, mat_noi: 3, tieng: 3, chu: 2, co: 2, huong: 1 }, cuCua = (t) => bd.cu.find((c) => t >= c.tu - .01 && t < c.den - .01) ?? bd.cu.at(-1);
  return { trang_thai: 'xong', chua_do: d.giai_doan !== 'phim' || d.chua_do === true, tong: d.diem, muc: [...d.muc.map((m) => ({ ma: m.ma, ten: m.ten, diem: Math.round(m.dat / m.tong * 100), ta: [`${m.dat} trên ${m.tong} đạt`, m.ghi].filter(Boolean).join('. ') })), ...(d.them?.muc ?? []).map((m) => ({ ma: m.ma, ten: m.ten, diem: Math.round(m.diem), ta: '' }))], lech: [...d.muc.flatMap((m) => m.lech.map((l) => ({ tu: l.giay, den: cuCua(l.giay).den, ten: m.ten, ta: l.chu, nang: NANG[m.ma] ?? 2 }))), ...(d.them?.lech ?? []).map((l) => ({ tu: l.giay, den: cuCua(l.giay).den, ten: l.ten, ta: l.chu, nang: l.nang }))].sort((a, b) => a.tu - b.tu) };
}
