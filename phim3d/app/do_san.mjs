// Kho đồ vật 3D có sẵn của app: lưới, ảnh trong phim3d/do_san, do nguon/do_san.py dựng ra. Cảnh gọi thẳng p.do_vat('mã', ...), không cần khai trước.
import { existsSync, readFileSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

export const THU_MUC_SAN = path.join(path.dirname(fileURLToPath(import.meta.url)), '..', 'do_san');
/** Mã -> { ma, ten, ngan, tinh, kich: [ngang, dài, cao] mét, goi: cách gọi khác, dau }. Thiếu thư mục thì kho trống, app vẫn chạy. */
export const DO_SAN = new Map();
try { for (const x of JSON.parse(readFileSync(path.join(THU_MUC_SAN, 'do_san.json'), 'utf8'))) DO_SAN.set(x.ma, x); } catch (e) { console.error('Không đọc được kho đồ vật có sẵn:', e.message); }

/** Tệp của một món; mã lạ thì null, nên đường dẫn của trang web không bao giờ ra ngoài thư mục này. */
export const tepDoSan = (ma, duoi) => { const f = DO_SAN.has(ma) ? path.join(THU_MUC_SAN, `${ma}.${duoi}`) : null; return f && existsSync(f) ? f : null; };
/** Thẻ để chép vào phim khi người dùng tự tay chọn, cùng dạng với đồ vật người dùng nhập. */
export const theDoSan = () => [...DO_SAN.values()].map((x) => ({ ma: x.ma, nhom: 'do_vat', san: true, ten: x.ten, goc: x.kich, chinh: { co: 1, xoay: 0, lat: [0, 0], mau: null }, duong: path.join(THU_MUC_SAN, `${x.ma}.npz`) }));
/** Món cho trang web. */
export const dsDoSan = (an) => [...DO_SAN.values()].map((x) => ({ ma: x.ma, muc: 'do_vat', loai: x.ngan, ngan: x.ngan, ten: x.ten, tinh: x.tinh, goi: x.goi ?? [], kich: x.kich, nguon: 'san', an: an.has(x.ma), anh: `/do-san/${x.ma}.webp`, luc: 0 }));

const nhom = (an) => { const ra = new Map(); for (const x of DO_SAN.values()) if (!an.has(x.ma)) ra.set(x.ngan, [...(ra.get(x.ngan) ?? []), x]); return [...ra]; };
const boDau = (s) => s.normalize('NFD').replace(/\p{M}/gu, '').replace(/đ/g, 'd');
/** Món có sẵn mà lời kể nhắc tới, theo tên hoặc cách gọi khác; tên dài xét trước. Cả lời kể gõ không dấu thì so không dấu. */
export function doSanNhacTen(ke, an = new Set()) {
  let s = String(ke ?? '').normalize('NFC').toLowerCase(); const tron = boDau(s) === s, ra = new Set();
  const ds = [...DO_SAN.values()].filter((x) => !an.has(x.ma)).flatMap((x) => [x.ten, ...(x.goi ?? [])].map((t) => [x, t.normalize('NFC').toLowerCase()])).sort((a, b) => b[1].length - a[1].length);
  for (const [x, t] of ds) { const mau = new RegExp(`(?<![\\p{L}\\p{N}])${(tron ? boDau(t) : t).replace(/\s+/g, '\\s+')}(?![\\p{L}\\p{N}])`, 'gu'), moi = s.replace(mau, ' , '); if (moi !== s) { s = moi; ra.add(x); } }
  return [...ra];
}
/** Danh sách cho Claude viết cảnh: mã, tên, cỡ; món nào câu chuyện đã nhắc thì nói riêng. */
export function nhacDoSan(an, ke = '') {
  const ds = nhom(an), nhac = doSanNhacTen(ke, an); if (!ds.length) return '';
  return `\nĐỒ VẬT CÓ SẴN, đặt bằng p.do_vat('mã', s, ngang, ...), cách đặt ở mục 8 của tài liệu. Bóng, quà, hoa, bóng bay, bánh, ô, ba lô, lì xì, pháo bông thì nhân vật có tay chân cầm, trao, ném, đá, mở quà, thổi nến được bằng p.mon_do; món cũng tự lăn, nảy, bay theo gió, trôi theo sóng, rơi được. Trong ngoặc là ngang x dài x cao, mét. Câu chuyện nhắc tới món nào, hoặc cảnh cần món nào cho đúng chuyện (sinh nhật, cắm trại, sân chơi, chợ...), thì tự đặt, không phải xin phép; chuyện không cần thì thôi. Người dùng có món riêng trùng tên thì dùng món riêng.\n${ds.map(([t, l]) => `- ${t}: ${l.map((x) => `'${x.ma}' ${x.ten} (${x.kich.map((k) => +k.toFixed(1)).join('x')})`).join(', ')}`).join('\n')}${nhac.length ? `\nCâu chuyện có nhắc: ${nhac.map((x) => `'${x.ma}' ${x.ten}`).join(', ')}. Đặt món đó ở chỗ máy quay thấy rõ, trừ khi từ ấy trong câu chuyện mang nghĩa khác. Nhân vật cầm, tặng, ném, đá món đó thì dùng p.mon_do, không dùng p.do_vat.` : ''}\n`;
}
/** Bản gọn cho lượt lập dàn ý phim dài: chỉ tên, để biết chuyện đặt được đồ gì. */
export const keDoSan = (an) => { const ds = nhom(an); return ds.length ? `ĐỒ VẬT CÓ SẴN để bày trong cảnh, cần món nào thì nhắc tên trong "viec": ${ds.flatMap(([, l]) => l.map((x) => x.ten.toLowerCase())).join(', ')}.` : ''; };
