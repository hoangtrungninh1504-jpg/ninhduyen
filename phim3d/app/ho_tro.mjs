// Tệp hỗ trợ: gom thông tin máy và nhật ký thành một tệp chữ để người dùng tự gửi cho người giúp.
// App không gửi đi đâu. Lời kể, lời thoại, tên phim, tên người dùng và đường dẫn nhà đều bị bỏ trước khi ghi.
import { readFileSync } from 'node:fs';
import { cpus, homedir, hostname, release, tmpdir, totalmem, userInfo } from 'node:os';
import path from 'node:path';
import { MOI_TRUONG, PHIM3D } from './moi_truong.mjs';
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
const mauDuong = (d) => { const p = d.split(/[\\/]+/).filter(Boolean), k = (f) => p.map((x) => thoat(f(x))).join('[\\\\/]+'); return `[\\\\/]*(?:${[...new Set([k((x) => x), k((x) => encodeURIComponent(x).replace(/%3A/gi, ':'))])].join('|')})(?![\\p{L}\\p{N}])`; };
const RANH = ['(?<![\\p{L}\\p{N}])', '(?![\\p{L}\\p{N}])'];

/** Bỏ mọi thứ nói lên người dùng là ai và họ kể chuyện gì. nha, app: thư mục; ten: tên người, tên máy; rieng: câu chữ của người dùng. */
export function cheRiengTu(s, { nha = '', app = '', ten = [], rieng = [] } = {}) {
  s = String(s).normalize('NFC');
  for (const c of [...new Set(rieng.map((x) => String(x).normalize('NFC')))].filter((x) => x.length >= 2).sort((a, b) => b.length - a.length)) if (s.includes(c)) s = s.replace(new RegExp(`(?<![\\p{L}\\p{N}])${thoat(c)}(?![\\p{L}\\p{N}])`, 'gu'), AN);
  // Claude kể lại câu chuyện bằng lời của nó: giữ câu báo lỗi tiếng Anh, bỏ phần tiếng Việt.
  s = s.replace(/(Claude trả lời: )[^\n]*/g, `$1${AN}`).replace(/(Claude dừng giữa chừng: )([^\n]*)/g, (m, a, b) => (/[^\x00-\x7f]/.test(b.replace(/[·…’‘“”–—]/g, '')) ? a + AN : m));
  const duong = [[app, '<thư mục app>'], [nha, '<thư mục nhà>']].filter(([d]) => d && d.split(/[\\/]+/).filter(Boolean).length > (/^[a-z]:/i.test(d) ? 1 : 0)).sort((a, b) => b[0].length - a[0].length);
  for (const [d, thay] of duong) s = s.replace(new RegExp(mauDuong(d.normalize('NFC')), 'giu'), thay);
  s = s.replace(/[a-z]:[\\/]+users[\\/]+[^\\/\r\n"'<>|:*?]+/gi, '<thư mục nhà>').replace(/\/(?:home|Users)\/[^/\s"':]+/g, '<thư mục nhà>');
  for (const t of [...new Set(ten.filter(Boolean).map((x) => x.normalize('NFC')))].filter((x) => x.length >= 2).sort((a, b) => b.length - a.length)) s = s.replace(new RegExp(RANH[0] + thoat(t) + RANH[1], 'giu'), '<tên>');
  return s.replace(/[\w.%+-]+@[\w-]+(?:\.[\w-]+)+/g, '<thư điện tử>').replace(/\b(?:sk|pk|gh[pousr]|xox[abprs])[-_][\w-]{8,}/g, '<mã>').replace(/(Bearer\s+)\S+/gi, '$1<mã>').replace(/\b[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}\b/gi, '<mã phiên>');
}

/** Chữ tiếng Việt trong dấu nháy của một dòng lỗi thường là lời thoại hay tên riêng, có thể của phim đã xóa nên không còn gì để so. */
export const anTrich = (s) => s && String(s).replace(/(["'])((?:(?!\1)[^\n])*)\1/g, (m, q, t) => (/[^\x00-\x7f]/.test(t) ? q + AN + q : m));

/** Mọi câu chữ người dùng đã gõ hay Claude viết theo: cả câu lẫn từng vế, vì lỗi có thể chỉ in một đoạn. */
function chuNguoiDung(hang, xuong) {
  const ra = new Set(), them = (s) => { s = String(s ?? '').trim(); if (!s) return; ra.add(s); for (const c of s.split(/[\n.!?…;:,"“”]+/)) if (c.trim().length >= 4) ra.add(c.trim()); };
  const mon = (c) => { them(c.ten); them(c.tinh); for (const x of Object.values(c.gia_tri ?? {})) if (typeof x === 'string' && /\s|[^\x00-\x7f]/.test(x)) them(x); };
  for (const v of hang.ds.values()) {
    for (const s of [v.prompt, v.yeu_cau, v.tieu_de, v.ghi_chu, ...(v.loi_thoai ?? []).map((t) => t.loi)]) them(s);
    Object.values(v.rieng ?? {}).forEach(mon);
    let ma = ''; try { ma = readFileSync(hang.d(v.id, 'canh.py'), 'utf8'); } catch { /* chưa có cảnh */ }
    for (const m of ma.matchAll(/(["'])((?:\\.|(?!\1)[^\\\n])*)\1|#([^\n]*)/g)) { const s = m[2] ?? m[3]; if (/\s|[^\x00-\x7f]/.test(s.trim())) them(s); }
  }
  for (const c of xuong.ds.values()) mon(c);
  return [...ra];
}

/** Nội dung tệp hỗ trợ. */
export function tepHoTro({ hang, xuong, moiTruong, cai }) {
  const gb = (x) => (x === null ? 'không đo được' : `${x.toFixed(1)} GB`), ds = [...hang.ds.values()].sort((a, b) => b.tao_luc - a.tao_luc), dem = {}; for (const v of ds) dem[v.trang_thai] = (dem[v.trang_thai] ?? 0) + 1;
  const dong = [
    'NTV Render Video Game: tệp hỗ trợ', `Lúc tạo: ${new Date().toISOString()}`, `Phiên bản: ${docPhienBan().chu}`, '',
    '== Máy ==', `Hệ điều hành: ${process.platform} ${release()} ${process.arch}`, `Bộ xử lý: ${cpus()[0]?.model?.trim() ?? '?'}, ${cpus().length} luồng`, `Bộ nhớ: ${gb(totalmem() / 2 ** 30)}`, `Node: ${process.version}`,
    `Ổ đĩa còn trống: phim ${gb(trongGB(hang.goc))}, bộ dựng hình ${gb(trongGB(MOI_TRUONG))}, tệp tạm ${gb(trongGB(tmpdir()))}`, '',
    '== Kiểm tra trong Cài đặt ==', ...(moiTruong?.muc ?? []).map((m) => `${m.tot ? '[đạt]' : '[thiếu]'} ${m.ten}: ${m.chu}`), ...(moiTruong?.loi ? [moiTruong.loi] : []), ...(cai?.loi ? [`Lần cài gần nhất lỗi: ${anTrich(cai.loi)}`] : []), '',
    `== Phim: ${ds.length} (${Object.entries(dem).map(([k, n]) => `${k} ${n}`).join(', ')}), món tự tạo: ${xuong.ds.size} ==`,
    ...ds.slice(0, 40).map((v) => JSON.stringify({ id: v.id, trang_thai: v.trang_thai, dai: v.dai, chat_luong: v.chat_luong, model: v.model_that, may: v.may, card: v.card, khung: v.khung, tong: v.tong, giay_khung: v.giay_khung, giay_lam: v.giay_lam, do_ve: v.do_ve, khoi_phuc: v.khoi_phuc, loi: anTrich(v.loi), nhac_ve: anTrich(v.nhac_ve) })), '',
    '== Nhật ký ==', anTrich(docNhatKy()),
  ];
  let u = ''; try { u = userInfo().username; } catch { /* máy không cho biết */ }
  const nha = homedir(), e = process.env;
  const s = cheRiengTu(dong.join('\n'), { nha, app: PHIM3D, ten: [u, path.basename(nha), e.USERNAME, e.USER, hostname(), e.COMPUTERNAME], rieng: chuNguoiDung(hang, xuong) });
  return { ten: `ntv-ho-tro-${new Date().toISOString().slice(0, 16).replace(/[T:]/g, '-')}.txt`, than: `\ufeff${s.replace(/\n/g, process.platform === 'win32' ? '\r\n' : '\n')}` };
}
