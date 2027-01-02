// Phim dài viết nhiều chương cùng lúc: chia khối, số chương cùng lúc theo bộ nhớ, ước giờ, bảng chung của nhân vật, lượt soi cuối phim.
// Khối là các chương liền nhau ở một nơi và cắt thẳng: chương sau cần khung cuối, làn xe, tốc độ của chương trước nên viết lần lượt.
// Sang nơi khác hoặc nối bằng hiệu ứng là khối mới, viết được khi chương trước chưa xong. Phần chạy nằm ở PhimDai.chaySong (phim_dai.mjs).
import { freemem } from 'node:os';
import { nhacAnh } from './kho.mjs';

export const gon = (s, n) => { const c = String(['string', 'number'].includes(typeof s) ? s : '').toWellFormed().normalize('NFC').replace(/\s+/g, ' ').trim(); return c.length > n ? c.slice(0, n).replace(/[\ud800-\udbff]$/, '') : c; };
/** Lỗi trong câu trả lời của Claude: gửi lại đúng câu này để Claude sửa. */
export class SaiDanY extends Error {}
export const docJson = (chu) => { try { const j = JSON.parse(chu.slice(chu.indexOf('{'), chu.lastIndexOf('}') + 1)); if (j && typeof j === 'object') return j; } catch { /* báo ngay dưới */ } throw new SaiDanY('Câu trả lời không phải một khối JSON đúng cú pháp.'); };

/* ── Chia khối, số luồng ── */

/** Chương i mở một khối mới: đầu phim, nối bằng hiệu ứng, hoặc khác nơi với lúc hết chương trước. */
export const dauKhoi = (ds, i) => i === 0 || ds[i].vao !== 'cat' || (ds[i - 1].noi_them?.at(-1) ?? ds[i - 1].noi) !== ds[i].noi;
export const chiaKhoi = (ds) => ds.reduce((r, _, i) => { if (dauKhoi(ds, i)) r.push([]); r.at(-1).push(i); return r; }, []);

/** Số chương viết cùng lúc mà bộ nhớ máy cho phép. Card liền bộ xử lý giữ riêng một hai GB, nên máy 16 GB có khi báo 14, máy 24 GB báo 22.
 *  Đo trên máy 16 GB của người dùng: viết 2 chương mới hết một nửa bộ nhớ, nên cho 4. Lúc chạy thật còn có duRam chặn. */
export function luongTheoRam(gb, diem = 0) {
  const n = gb < 13 ? 1 : gb < 22 ? 4 : 5; return diem > 1920 * 1080 && gb < 30 ? Math.max(1, n - 1) : n; // vẽ 2K, 4K tốn thêm bộ nhớ
}
const TRONG_IT = 3, MOI_CHUONG = 2; // GB phải còn trống mới mở thêm một chương; GB mỗi chương vừa mở sẽ dùng mà máy chưa kịp báo
/** vuaMo: số chương mới mở chưa lâu, phần bộ nhớ của chúng còn đang được tính là trống. */
export const duRam = (vuaMo = 0) => (Number(process.env.NTV_RAM_TRONG_GB) || freemem() / 2 ** 30) >= TRONG_IT + MOI_CHUONG * vuaMo || process.platform === 'darwin'; // macOS báo bộ nhớ trống rất thấp dù còn lấy lại được

/** Giây còn lại khi viết `so` chương cùng lúc, vẽ từng chương một. khoi: [[{ viet, ve }]] giây từng chương còn phải làm, theo thứ tự trong khối (viet 0: đã viết). */
export function uocSong(khoi, so) {
  const may = Array(Math.max(1, so)).fill(0), day = khoi.map((k) => ({ k, i: 0, tu: 0 })); let ve = 0, het = 0;
  for (;;) {
    const con = day.filter((d) => d.i < d.k.length); if (!con.length) return Math.round(het);
    const m = may.indexOf(Math.min(...may)), t = Math.max(may[m], Math.min(...con.map((d) => d.tu))), d = con.filter((x) => x.tu <= t).reduce((a, b) => (b.k.length - b.i > a.k.length - a.i ? b : a)), c = d.k[d.i++];
    if (c.viet > 0) may[m] = t + c.viet; const xong = c.viet > 0 ? may[m] : t; d.tu = Math.max(xong, ve); ve = d.tu + c.ve; het = Math.max(het, ve);
  }
}

/* ── Bảng chung: nhân vật nào cũng một công thức suốt phim ── */

const MAU = /^#[0-9a-f]{6}$/i;
const py = (x) => (typeof x === 'number' ? String(x) : typeof x === 'boolean' ? (x ? 'True' : 'False') : `'${x.replace(/[\\']/g, '\\$&')}'`);
/** Mã mọi nhân vật trong dàn ý -> 'xe' (gọi p.them) hoặc 'dv' (gọi p.dien_vien). */
export function dsVai(ds) { const m = new Map(); for (const c of ds) { for (const n of c.nhan_vat) for (const k of [n.cuoi, n.ten]) if (k) m.set(k, 'xe'); for (const k of c.dien_vien ?? []) m.set(k, 'dv'); } return m; }
/** Lời gọi Python đúng của một nhân vật. Giọng đọc của app đi theo công thức này nên cùng lời gọi là cùng màu, cùng giọng. */
export const goiVai = (x) => { const doi = Object.entries(x.doi ?? {}); return x.loai === 'dv' ? `p.dien_vien(${doi.length ? `{'mau': ${py(x.ma)}, ${doi.map(([k, y]) => `${py(k)}: ${py(y)}`).join(', ')}}` : py(x.ma)}, ...)` : `p.them(${py(x.ma)}, ...${x.mau ? `, mau='${x.mau}'` : ''})`; };

const dongCanh = (ma) => ma.split('\n').filter((l) => /\.(them|dien_vien|doi_hinh)\(/.test(l) && !/^\s*#/.test(l)).slice(0, 12).map((l) => l.trim().slice(0, 300)).join('\n');
/** ten(mã): tên để đọc. canh(i): mã cảnh đã viết của chương i, null khi chưa có. */
export function nhacVai(v, dy, { ten, canh, loi, cu } = {}) {
  const vai = dsVai(dy.chuong), co = dy.chuong.map((c, i) => [i, canh?.(i)]).filter(([, m]) => m).map(([i, m]) => [i, dongCanh(m)]).filter(([, m]) => m).slice(-12), thieu = dy.chuong.map((c, i) => [c, i]).filter(([c]) => !c.ket);
  return `Bạn là đạo diễn hình ảnh của một phim hoạt hình ${dy.chuong.length} chương. Nhiều người sẽ viết các chương cùng lúc, không ai thấy bài của ai. Hãy chốt một bảng chung để nhân vật không đổi màu, đổi giọng, đổi cách xưng hô giữa phim. Không dùng công cụ nào, chỉ trả lời bằng một khối JSON.
<bang_vai>
Nhân vật, phải có đủ và dùng đúng mã:
${[...vai].map(([m, l]) => `- "${m}": ${ten(m)}${l === 'dv' ? ', diễn viên có tay chân' : ', xe biết nói hoặc thú lái xe'}`).join('\n')}
</bang_vai>

Dàn ý:
${dy.chuong.map((c, i) => `${i + 1}. "${c.ten}", ở ${c.noi}, có ${[...c.nhan_vat.map((n) => [n.cuoi, n.ten].filter(Boolean).join('+')), ...(c.dien_vien ?? [])].join(', ')}: ${c.viec}${c.ket ? ` Kết: ${c.ket}` : ''}`).join('\n')}

Câu chuyện người dùng kể:
<ca_phim>
${(v.prompt ?? '').slice(0, 12000)}
</ca_phim>
${co.length ? `
Các chương đã viết xong, bảng phải theo đúng màu và công thức đang có ở đây:
${co.map(([i, m]) => `Chương ${i + 1}:\n${m}`).join('\n')}
` : ''}${v.yeu_cau ? `
Người dùng vừa xin sửa phim: ${gon(v.yeu_cau, 2000)}. Chỗ nào yêu cầu này nói tới thì bảng theo yêu cầu.
` : ''}${loi ? `
Lần trước bạn trả lời chưa dùng được: ${loi} Sửa đúng chỗ đó rồi gửi lại cả khối JSON.
<lan_truoc>
${cu.slice(0, 20000)}
</lan_truoc>
` : ''}
Trả lời đúng mẫu: {"vai": [{"ma": mã, "mau": với xe và thú lái xe: mã màu "#rrggbb" chỉ khi câu chuyện tả màu xe khác mẫu, không thì "", "doi": với diễn viên có tay chân: các trường đổi so với mẫu khi câu chuyện tả người đó khác mẫu, ví dụ {"ten": "Bạn Tí", "mau_ao": "#3fa7ff"}, không thì {}, "xung": tự xưng là gì, gọi từng nhân vật khác là gì, "net": tính nết và cách nói, một câu}], "chung": [tối đa 6 điều mọi chương phải giống nhau: tên riêng, đồ vật mang theo và màu của nó, thời tiết], "ket": [${thieu.length ? `{"so": số chương, "ket": hình ảnh và tư thế cuối} cho các chương ${thieu.map(([, i]) => i + 1).join(', ')}` : ''}]}
Trường dùng được trong "doi": ten, tuoi, beo, mau_da, mau_toc, mau_ao, mau_ao2, mau_quan, mau_giay. Mã màu dùng chung: đỏ #d8262c, cam #f08a24, vàng #f2c21a, xanh lá #2e9e4f, xanh dương #2f6fd6, xanh ngọc #1fb5b0, tím #7a3fb0. Câu chuyện không tả thì để trống, đừng tự đổi.${nhacAnh(v, ' "xung" ghi tên tiếng Anh mà các nhân vật gọi nhau.')}`;
}
const DOI = { ten: 'chu', tuoi: 'so', beo: 'so', mau_da: 'mau', mau_toc: 'mau', mau_ao: 'mau', mau_ao2: 'mau', mau_quan: 'mau', mau_giay: 'mau' };
/** Câu trả lời của Claude -> { vai, chung, ket: Map(số thứ tự chương -> câu) }. */
export function docVai(chu, ds) {
  const j = docJson(chu), can = dsVai(ds), co = new Map(), mang = (x) => (Array.isArray(x) ? x : []);
  for (const x of mang(j.vai)) {
    const ma = String(x?.ma ?? '').trim(), loai = can.get(ma); if (!loai || co.has(ma)) continue; const mau = String(x.mau ?? '').trim().toLowerCase(), doi = {};
    if (loai === 'xe' && mau && !MAU.test(mau)) throw new SaiDanY(`"mau" của "${ma}" phải là mã màu như "#d8262c", hoặc để trống.`);
    if (loai === 'dv') for (const [k, y] of Object.entries(x.doi && typeof x.doi === 'object' ? x.doi : {})) {
      const l = DOI[k]; if (!l || y === '' || y === null) continue; if (l === 'mau' && !MAU.test(String(y))) throw new SaiDanY(`"${k}" của "${ma}" phải là mã màu như "#d8262c".`);
      if (l === 'so' && !Number.isFinite(Number(y))) throw new SaiDanY(`"${k}" của "${ma}" phải là một số.`); doi[k] = l === 'so' ? Number(y) : l === 'mau' ? String(y).toLowerCase() : gon(y, 40);
    }
    co.set(ma, { ma, loai, ...(loai === 'xe' && mau ? { mau } : {}), ...(Object.keys(doi).length ? { doi } : {}), xung: gon(x.xung, 300), net: gon(x.net, 300) });
  }
  const thieu = [...can.keys()].filter((m) => !co.has(m)); if (thieu.length) throw new SaiDanY(`Bảng còn thiếu: ${thieu.map((m) => `"${m}"`).join(', ')}.`);
  return { vai: [...can.keys()].map((m) => co.get(m)), chung: mang(j.chung).map((s) => gon(s, 300)).filter(Boolean).slice(0, 6), ket: new Map(mang(j.ket).map((x) => [Number(x?.so) - 1, gon(x?.ket, 600)]).filter(([i, k]) => k && ds[i])) };
}
/** Phần bảng chung trong lời nhắc viết một chương. */
export function phanVai(bang, c, ten, sua) {
  const co = dsVai([c]), ds = bang.vai.filter((x) => co.has(x.ma)); return `BẢNG CHUNG CẢ PHIM
Các chương được viết cùng lúc nên mọi chương chép y bảng này: cùng lời gọi thì nhân vật cùng màu, cùng giọng.${sua ? ' Yêu cầu sửa của người dùng nói khác bảng thì theo yêu cầu.' : ''}
${ds.map((x) => `- ${ten(x.ma)}: ${goiVai(x)}${x.xung ? `. Xưng hô: ${x.xung.replace(/\.$/, '')}` : ''}${x.net ? `. ${x.net.replace(/\.$/, '')}` : ''}.`).join('\n')}${bang.chung.length ? `\n${bang.chung.map((s) => `- ${s}`).join('\n')}` : ''}
`;
}

/* ── Soi cả phim khi mọi chương đã viết ── */

/** Nội dung trong ngoặc của mọi lời gọi .ten(...) trong mã Python, bỏ dòng ghi chú. */
function loiGoi(ma, ten) {
  const s = ma.replace(/^\s*#.*$/gm, ''), ra = [];
  for (const m of s.matchAll(new RegExp(`\\.${ten}\\(`, 'g'))) {
    let i = m.index + m[0].length, sau = 1, trong = null; const tu = i;
    for (; i < s.length && sau; i++) { const k = s[i]; if (trong) { if (k === '\\') i++; else if (k === trong) trong = null; } else if (k === '\'' || k === '"') trong = k; else if ('([{'.includes(k)) sau++; else if (')]}'.includes(k)) sau--; }
    ra.push(s.slice(tu, i - 1));
  }
  return ra;
}
/** Chỗ màu nhân vật trong cảnh khác bảng chung: [{ ma, cau }]. Lời gọi qua biến thì không đoán. */
export function lechVai(bang, c, ma) {
  const co = dsVai([c]), ra = [], them = loiGoi(ma, 'them'), dv = loiGoi(ma, 'dien_vien'), chuoi = (s, k) => new RegExp(`(['"])${k.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}\\1`).test(s);
  for (const x of bang.vai) {
    if (!co.has(x.ma)) continue; const g = (x.loai === 'dv' ? dv : them).filter((s) => chuoi(s, x.ma)); if (!g.length) continue;
    const sai = g.some((s) => { if (x.loai === 'xe') { const m = /\bmau\s*=\s*(['"])(#[0-9a-f]{6})\1/i.exec(s)?.[2]?.toLowerCase(); return m === undefined ? !!x.mau && !/\bmau\s*=/.test(s) : m !== x.mau; }
      const thay = Object.fromEntries([...s.matchAll(/(['"])(mau_\w+|tuoi)\1\s*:\s*(?:(['"])(#[0-9a-f]{6})\3|(\d+(?:\.\d+)?))/gi)].map((m) => [m[2], (m[4] ?? m[5]).toLowerCase()])), can = Object.fromEntries(Object.entries(x.doi ?? {}).filter(([k]) => k === 'tuoi' || k.startsWith('mau_')).map(([k, y]) => [k, String(y)]));
      return [...new Set([...Object.keys(thay), ...Object.keys(can)])].some((k) => thay[k] !== can[k]); });
    if (sai) ra.push({ ma: x.ma, cau: `Gọi đúng theo bảng chung: ${goiVai(x)}` });
  }
  return ra;
}
export const soiNhieu = (n) => Math.min(5, Math.max(1, Math.ceil(n / 4)));
/** chuong: [{ ten, noi, cu: [câu tả], loi: [{ ai, chu }] }]. */
export function nhacSoi(bang, chuong, { ten = (m) => m, loi, cu } = {}) {
  return `Bạn là biên tập phim hoạt hình. Các chương dưới đây được nhiều người viết cùng lúc. Hãy đọc liền một mạch như người xem và tìm chỗ hỏng chỉ lộ ra khi ghép lại: hai chương diễn cùng một trò hoặc nói cùng một câu đùa, nhân vật đổi cách xưng hô, chương sau trái với việc đã xảy ra ở chương trước, lời chào hay lời kết nói hai lần. Câu cửa miệng cố ý lặp thì không phải lỗi. Không chê chuyện nhỏ: mỗi chương sửa lại đều tốn thời gian của người dùng. Không dùng công cụ nào, chỉ trả lời bằng một khối JSON.
<soi_phim>
${bang.vai.map((x) => `${ten(x.ma)}: ${x.xung || 'không ghi xưng hô'}`).join('\n')}

${chuong.map((c, i) => `CHƯƠNG ${i + 1} "${c.ten}", ở ${c.noi}\nHình: ${c.cu.join(' | ') || 'không rõ'}\nLời: ${c.loi.map((l) => `${l.ai}: "${l.chu}"`).join(' | ') || 'không có'}`).join('\n\n')}
</soi_phim>
${loi ? `
Lần trước bạn trả lời chưa dùng được: ${loi} Gửi lại cả khối JSON.
<lan_truoc>
${cu.slice(0, 8000)}
</lan_truoc>
` : ''}
Trả lời đúng mẫu: {"sua": [{"so": số chương, "yeu_cau": đổi cụ thể chỗ nào trong chương đó thành gì, kể đủ để người viết cảnh làm được ngay, giữ nguyên phần còn lại}]}
Tối đa ${soiNhieu(chuong.length)} chương. Hai chương trùng nhau thì chỉ sửa một. Phim đã liền mạch thì trả lời {"sua": []}.`;
}
export function docSoi(chu, n) {
  const j = docJson(chu), m = new Map(); if (!Array.isArray(j.sua)) throw new SaiDanY('Thiếu danh sách "sua".');
  for (const x of j.sua) { const i = Number(x?.so) - 1, yc = gon(x?.yeu_cau, 2000); if (!Number.isInteger(i) || i < 0 || i >= n) throw new SaiDanY(`Không có chương số ${x?.so}.`); if (yc && !m.has(i) && m.size < soiNhieu(n)) m.set(i, yc); }
  return m;
}
/** "2", "2 và 5", "2, 5 và 8" */
export const keSo = (ds) => (ds.length < 2 ? ds.join('') : `${ds.slice(0, -1).join(', ')} và ${ds.at(-1)}`);
