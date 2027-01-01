// Tệp hỗ trợ: gom thông tin máy và nhật ký thành một tệp chữ để người dùng tự gửi cho người giúp.
// App không gửi đi đâu. Lời kể, lời thoại, tên phim, tên người dùng và đường dẫn nhà đều bị bỏ trước khi ghi.
import { readFileSync } from 'node:fs';
import { readFile } from 'node:fs/promises';
import { cpus, homedir, hostname, release, tmpdir, totalmem, userInfo } from 'node:os';
import path from 'node:path';
import { MOI_TRUONG, PHIM3D } from './moi_truong.mjs';
import { nhipNghi } from './khong_dung.mjs';
import { docNhatKy } from './nhat_ky.mjs';
import { trongGB } from './o_dia.mjs';

const AN = '[đã ẩn]', thoat = (s) => s.replace(/[.*+?^${}()|[\]\\/]/g, '\\$&');

/** phien_ban.json do dong_goi.py ghi vào gói; chạy từ mã nguồn thì không có. */
export function docPhienBan(goc = PHIM3D) {
  try {
    const { ban, ngay, commit } = JSON.parse(readFileSync(path.join(goc, 'phien_ban.json'), 'utf8')); if (typeof ban !== 'string' || !ban) throw new Error();
    return { ban, ngay, commit, chu: `Bản ${ban}${ngay ? `, đóng gói ngày ${String(ngay).split('-').reverse().join('/')}` : ''}${commit ? `, mã ${commit}` : ''}` };
  } catch { return { ban: null, chu: 'Bản chạy từ mã nguồn' }; }
}

/** Mẫu khớp một đường dẫn dù viết bằng \ hay \\ hay /, chữ thường hay hoa, hay mã hóa %. */
const mauDuong = (d) => {
  const p = d.split(/[\\/]+/).filter(Boolean), url = (x) => encodeURI(x).replace(/[#?]/g, encodeURIComponent), du = (x) => encodeURIComponent(x).replace(/%3A/gi, ':');
  const cach = [(x) => x.normalize('NFC'), ...['NFC', 'NFD'].flatMap((n) => [url, du].map((f) => (x) => f(x.normalize(n)))), url]; // s đã là NFC, trừ phần mã hóa %
  return `[\\\\/]*(?:${[...new Set(cach.map((f) => p.map((x) => thoat(f(x))).join('[\\\\/]+')))].join('|')})(?![\\p{L}\\p{N}])`;
};

/** Bỏ mọi thứ nói lên người dùng là ai và họ kể chuyện gì. nha, app: thư mục; ten: tên người, tên máy; rieng: câu chữ của người dùng. */
export function cheRiengTu(s, tc) { const b = buocChe(s, tc); for (;;) { const r = b.next(); if (r.done) return r.value; } }
/** Như trên nhưng làm từng đoạn ngắn: kho nhiều phim có hàng chục nghìn câu phải tìm. */
export async function cheRiengTuDan(s, tc) { const b = buocChe(s, tc), nghi = nhipNghi(); for (;;) { const r = b.next(); if (r.done) return r.value; await nghi(); } }
/** Các bước che, yield ở mỗi chỗ nghỉ được. */
function* buocChe(s, { nha = '', app = '', ten = [], rieng = [] } = {}) {
  s = String(s).normalize('NFC');
  // Claude kể lại câu chuyện bằng lời của nó: giữ câu báo lỗi tiếng Anh, bỏ phần tiếng Việt.
  s = s.replace(/(Claude trả lời: )[^\n]*(?:\n {4}[^\n]*)*/g, `$1${AN}`).replace(/(Claude dừng giữa chừng: )([^\n]*(?:\n {4}[^\n]*)*)/g, (m, a, b) => (/[^\x00-\x7f]/.test(b.replace(/[·…’‘“”–—]/g, '')) ? a + AN : m)); yield;
  const duong = [[app, '<thư mục app>'], [nha, '<thư mục nhà>']].filter(([d]) => d && d.split(/[\\/]+/).filter(Boolean).length > (/^[a-z]:/i.test(d) ? 1 : 0)).sort((a, b) => b[0].length - a[0].length);
  for (const [d, thay] of duong) { s = s.replace(new RegExp(mauDuong(d), 'giu'), thay); yield; }
  s = s.replace(/[a-z]:[\\/]+users[\\/]+[^\\/\r\n"'<>|:*?]+/gi, '<thư mục nhà>').replace(/\/(?:home|Users)\/[^/\s"':]+/g, '<thư mục nhà>'); yield;
  // Câu dài thay trước tên ngắn, kẻo thay một nửa rồi phần còn lại không khớp nữa.
  const cum = new Map([...rieng.map((x) => [x, AN]), ...ten.filter(Boolean).map((x) => [x, '<tên>'])].map(([x, thay]) => [String(x).normalize('NFC'), thay]));
  const TU = /[\p{L}\p{N}]+/gu, tu = new Set(s.toLowerCase().match(TU)); // lọc nhanh: có từ không xuất hiện thì khỏi tìm cả câu
  yield;
  for (const [x, thay] of [...cum].filter(([x]) => x.length >= 2).sort((a, b) => b[0].length - a[0].length)) {
    yield; if (!(x.toLowerCase().match(TU) ?? []).every((w) => tu.has(w)) || (thay === AN && !s.includes(x))) continue; // câu của người dùng phải khớp đúng từng chữ: tìm thẳng nhanh gấp trăm lần biểu thức, có mới thay
    s = s.replace(new RegExp(thay === AN ? `(?<![\\p{L}\\p{N}_])${thoat(x)}(?![\\p{L}\\p{N}_])` : `(?<![\\p{L}\\p{N}])${thoat(x)}(?![\\p{L}\\p{N}])`, thay === AN ? 'gu' : 'giu'), thay);
  }
  return s.replace(/:\/\/[^/\s@]+@/g, '://<mã>@').replace(/[\p{L}\p{N}_.%+-]+@[\w-]+(?:\.[\w-]+)+/gu, '<thư điện tử>').replace(/\bgithub_pat_\w+|\bAIza[\w-]{20,}|\beyJ[\w-]{10,}\.[\w.-]+/g, '<mã>').replace(/\b(?:sk|pk|gh[pousr]|xox[abprs])[-_][\w-]{8,}/g, '<mã>').replace(/(Bearer\s+)\S+/gi, '$1<mã>').replace(/\b[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}\b/gi, '<mã phiên>');
}

/** Chữ tiếng Việt trong dấu nháy của một dòng lỗi thường là lời thoại hay tên riêng, có thể của phim đã xóa nên không còn gì để so. */
export const anTrich = (s) => s && String(s).replace(/(?<![\p{L}\p{N}])(["'])((?:\\.|(?!\1)[^\\\n])*)(\1|(?=\\?\n|\\?$))/gu, (m, q, t, z) => (/\s|[^\x00-\x7f]/.test(t) ? q + AN + z : m));

/** Mọi câu chữ người dùng đã gõ hay Claude viết theo: cả câu lẫn từng vế, vì lỗi có thể chỉ in một đoạn. */
async function chuNguoiDung(hang, xuong) {
  const nghi = nhipNghi(), ra = new Set(), them = (s) => { s = String(s ?? '').trim(); if (!s) return; ra.add(s); for (const c of s.split(/[\n.!?…;:,"“”]+/)) if (c.trim().length >= 4) ra.add(c.trim()); };
  const mon = (c) => { them(c.ten); them(c.tinh); for (const x of Object.values(c.gia_tri ?? {})) if (typeof x === 'string' && /\s|[^\x00-\x7f]/.test(x)) them(x); };
  for (const v of [...hang.ds.values()]) {
    await nghi(); for (const s of [v.prompt, v.yeu_cau, v.tieu_de, v.ghi_chu, ...(v.loi_thoai ?? []).map((t) => t.loi)]) them(s);
    Object.values(v.rieng ?? {}).forEach(mon);
    let ma = ''; try { ma = await readFile(hang.d(v.id, 'canh.py'), 'utf8'); } catch { /* chưa có cảnh */ }
    for (const m of ma.matchAll(/(["'])((?:\\.|(?!\1)[^\\\n])*)\1|#([^\n]*)/g)) { const s = m[2] ?? m[3]; if (/\s|[^\x00-\x7f]/.test(s.trim())) them(s); }
  }
  for (const c of xuong.ds.values()) mon(c);
  return [...ra];
}

/** Nội dung tệp hỗ trợ. */
export async function tepHoTro({ hang, xuong, moiTruong, cai }) {
  const gb = (x) => (x === null ? 'không đo được' : `${x.toFixed(1)} GB`), ds = [...hang.ds.values()].sort((a, b) => b.tao_luc - a.tao_luc), dem = {}; for (const v of ds) dem[v.trang_thai] = (dem[v.trang_thai] ?? 0) + 1;
  const dong = [
    'NTV Render Video Game: tệp hỗ trợ', `Lúc tạo: ${new Date().toISOString()}`, `Phiên bản: ${docPhienBan().chu}`, '',
    '== Máy ==', `Hệ điều hành: ${process.platform} ${release()} ${process.arch}`, `Bộ xử lý: ${cpus()[0]?.model?.trim() ?? '?'}, ${cpus().length} luồng`, `Bộ nhớ: ${gb(totalmem() / 2 ** 30)}`, `Node: ${process.version}`,
    `Ổ đĩa còn trống: phim ${gb(trongGB(hang.goc))}, bộ dựng hình ${gb(trongGB(MOI_TRUONG))}, tệp tạm ${gb(trongGB(tmpdir()))}`, '',
    '== Kiểm tra trong Cài đặt ==', ...(moiTruong?.muc ?? []).map((m) => `${m.tot ? '[đạt]' : '[thiếu]'} ${m.ten}: ${m.chu}`), ...(moiTruong?.loi ? [moiTruong.loi] : []), ...(cai?.loi ? [`Lần cài gần nhất lỗi: ${anTrich(cai.loi)}`] : []), '',
    `== Phim: ${ds.length} (${Object.entries(dem).map(([k, n]) => `${k} ${n}`).join(', ')}), món tự tạo: ${xuong.ds.size} ==`,
    ...ds.slice(0, 40).map((v) => JSON.stringify({ id: v.id, trang_thai: v.trang_thai, dai: v.dai, chat_luong: v.chat_luong, model: v.model_that, may: v.may, card: v.card, khung: v.khung, tong: v.tong, giay_khung: v.giay_khung, giay_lam: v.giay_lam, do_ve: v.do_ve, khoi_phuc: v.khoi_phuc, ma_loi: v.ma_loi, loi: anTrich(v.loi?.slice(0, 4000)), nhac_ve: anTrich(v.nhac_ve) })), '',
    '== Nhật ký ==',
  ], nghi = nhipNghi(); // nhật ký che từng dòng: mẫu tìm dấu nháy không bao giờ đi qua chỗ xuống dòng
  const nk = []; for (const d of docNhatKy().split('\n')) { nk.push(anTrich(d)); await nghi(); } dong.push(nk.join('\n'));
  let u = ''; try { u = userInfo().username; } catch { /* máy không cho biết */ }
  const nha = homedir(), e = process.env;
  const s = await cheRiengTuDan(dong.join('\n'), { nha, app: PHIM3D, ten: [u, path.basename(nha), e.USERNAME, e.USER, hostname(), e.COMPUTERNAME], rieng: await chuNguoiDung(hang, xuong) });
  return { ten: `ntv-ho-tro-${new Date().toISOString().slice(0, 16).replace(/[T:]/g, '-')}.txt`, than: `\ufeff${s.replace(/\n/g, process.platform === 'win32' ? '\r\n' : '\n')}` };
}
