// Ghi và đọc tệp thông tin sao cho mất điện, tắt ngang hay Windows giữ tệp cũng không làm mất phim.
// Mỗi tệp f có thêm f.cu (bản liền trước) và f.hong (bản hỏng, giữ lại để xem, không bao giờ đọc).
import { closeSync, fsyncSync, openSync, readFileSync, renameSync, writeFileSync } from 'node:fs';
import { doiTen } from './tien_trinh.mjs';
import { SaiYeuCau } from './kho.mjs';

const BAN = ['EPERM', 'EACCES', 'EBUSY'], dangCho = new Map(); // tệp đang chờ Windows nhả -> { chu: bản mới hơn, xong }
const ngu = (ms) => Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, ms);

const xuongDia = (h) => { try { fsyncSync(h); } catch (e) { if (['ENOSPC', 'EIO'].includes(e.code)) throw e; } }; // vài ổ mạng không có fsync

/** Ổ đầy thì báo bằng lời, lỗi khác giữ nguyên. */
export const loiDia = (e) => (e?.code === 'ENOSPC' ? Object.assign(new SaiYeuCau('Ổ đĩa đã đầy nên không ghi được. Dọn bớt chỗ trống rồi thử lại.'), { hetDia: true }) : e);

/** Chờ các tệp vừa ghi nằm hẳn trên đĩa. Gọi trước khi viec.json ghi là đã xong, kẻo mất điện thì còn mỗi tệp rỗng. */
export function chac(...ds) {
  for (const f of ds) { let h; try { h = openSync(f, 'r+'); } catch { continue; } try { xuongDia(h); } finally { closeSync(h); } }
}

function ghiTam(f, chu) {
  let h;
  try {
    h = openSync(`${f}.tam`, 'w'); writeFileSync(h, chu);
    xuongDia(h);
  } catch (e) {
    throw loiDia(e);
  } finally { if (h !== undefined) closeSync(h); }
}

/** Chép chứ không đổi tên, để lúc nào f cũng có mặt. f hỏng thì không chép, kẻo đè mất bản lành. */
function giuCu(f) {
  try { const chu = readFileSync(f, 'utf8'); JSON.parse(chu); writeFileSync(`${f}.cu`, chu); } catch { /* chưa có f, f hỏng hoặc bị giữ: bản .cu trước đó vẫn còn */ }
}

/** Ghi chữ JSON. Lỗi ghi thì ném ngay; Windows đang giữ tệp thì trả về lời hứa, chờ rồi đổi tên sau. */
export function ghiBen(f, chu) {
  const d = dangCho.get(f);
  if (d) { d.chu = chu; return d.xong; }
  ghiTam(f, chu); giuCu(f);
  try { renameSync(`${f}.tam`, f); return Promise.resolve(); } catch (e) { if (!BAN.includes(e.code)) throw e; }
  const m = { chu: null }; dangCho.set(f, m);
  m.xong = (async () => {
    try {
      for (;;) {
        await doiTen(`${f}.tam`, f);
        if (m.chu === null) return;
        const moi = m.chu; m.chu = null; ghiTam(f, moi); giuCu(f);
      }
    } finally { dangCho.delete(f); }
  })();
  return m.xong;
}

/** Tệp bị giữ (trình diệt virus quét lúc mở máy) thì chờ một chút; đó không phải tệp hỏng. */
function docCho(f) {
  for (let i = 1; ; i++) try { return readFileSync(f, 'utf8'); } catch (e) { if (i >= 6 || !BAN.includes(e.code)) throw e; ngu(40 * i); }
}

/** Trả về { du, cu, hong, giu }: cu = lấy từ bản .cu; hong = f có mà nội dung sai; giu = f hoặc f.cu đang bị giữ nên chưa đọc được. */
export function docBen(f, hop = () => true) {
  const kq = { du: null, cu: false, hong: false, giu: false };
  for (const cu of [false, true]) {
    let chu;
    try { chu = docCho(cu ? `${f}.cu` : f); } catch (e) { if (e.code !== 'ENOENT') kq.giu = true; continue; }
    try { const d = JSON.parse(chu); if (d && typeof d === 'object' && hop(d)) return Object.assign(kq, { du: d, cu }); } catch { /* xử lý ngay dưới */ }
    if (!cu) kq.hong = true;
  }
  return kq;
}

/** Ghi lại bản lành sau khi f hỏng; bản hỏng để riêng thành f.hong. */
export function thayHong(f, du, hong) {
  try { if (hong) renameSync(f, `${f}.hong`); ghiBen(f, JSON.stringify(du, null, 1)).catch(() => {}); } catch (e) { console.error('Chưa ghi lại được tệp vừa cứu:', e.message); }
}
