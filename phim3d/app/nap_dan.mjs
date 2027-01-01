// Đọc các kho lúc mở app mà không chặn máy chủ: cứ vài phần trăm giây lại nhường một nhịp để trả lời trình duyệt và lần mở thứ hai.
import { open, readFile, readdir, stat } from 'node:fs/promises';
import path from 'node:path';

const NHIP = 12; // ms làm liền một mạch trước khi nhường
const nhip = () => new Promise((r) => { setImmediate(r); });

/** Trả về hàm nhuong(): gọi sau mỗi phần việc nhỏ, chỉ thật sự nhường khi đã làm liền đủ lâu nên kho nhỏ không chậm đi. */
export function taoNhuong() { let tu = performance.now(); return async () => { if (performance.now() - tu < NHIP) return; await nhip(); tu = performance.now(); }; }

/** Chạy một việc dọn viết dạng từng phần (function*), nhường giữa các phần. */
export async function chayDan(viec) { const nhuong = taoNhuong(); for (const _ of viec) await nhuong(); }

/** Đọc trước các tệp thông tin nhỏ của mấy kho để hệ điều hành giữ sẵn trong bộ nhớ. Sau đó kho đọc lại kiểu chặn thì không còn phải chờ ổ đĩa quay.
 *  Chỉ đọc; hỏng thì bỏ qua, kho tự xử lý lúc đọc thật. */
export async function lamNong(thuMuc, cungLuc = 4) {
  const mon = []; for (const d of thuMuc) try { for (const t of await readdir(d)) if (!t.startsWith('tam_')) mon.push(path.join(d, t)); } catch { /* kho chưa có */ }
  const mot = async (d) => {
    for (const t of await readdir(d)) try {
      const f = path.join(d, t); if (/\.json(\.cu)?$/.test(t)) { if ((await stat(f)).size < 2e6) await readFile(f); } else if (t.endsWith('.wav')) { const h = await open(f); try { await h.read(Buffer.alloc(4096), 0, 4096, 0); } finally { await h.close(); } }
    } catch { /* đang bị giữ hoặc vừa mất */ }
  };
  await Promise.all(Array.from({ length: cungLuc }, async () => { for (let d; (d = mon.shift());) await mot(d).catch(() => {}); }));
}
