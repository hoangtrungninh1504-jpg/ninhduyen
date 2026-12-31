// Nhật ký trên máy: .moi_truong/nhat_ky/ntv.log, xoay ba tệp 1 MB. Không gửi đi đâu, không ghi lời kể.
import { appendFileSync, closeSync, fstatSync, mkdirSync, openSync, readSync, renameSync, rmSync, statSync } from 'node:fs';
import path from 'node:path';
import { format } from 'node:util';
import { MOI_TRUONG } from './moi_truong.mjs';

const SO = 3; let mo = null; // { d, gioi, goc } khi đang ghi
const ten = (i) => path.join(mo.d, i ? `ntv.${i}.log` : 'ntv.log');
const co = (f) => { try { return statSync(f).size; } catch { return 0; } };

/** Ghi một dòng. Không bao giờ ném lỗi: nhật ký hỏng không được làm hỏng việc đang chạy. */
export function ghi(muc, ...x) {
  if (!mo) return;
  try {
    const dong = `${new Date().toISOString()} ${muc} ${format(...x).slice(0, 4000).replace(/\r?\n/g, '\n    ')}\n`;
    mkdirSync(mo.d, { recursive: true });
    if (co(ten(0)) + Buffer.byteLength(dong) > mo.gioi) {
      rmSync(ten(SO - 1), { force: true });
      for (let i = SO - 2; i >= 0; i--) if (co(ten(i))) renameSync(ten(i), ten(i + 1));
    }
    appendFileSync(ten(0), dong);
  } catch { /* ổ đầy hoặc tệp bị giữ */ }
}

/** Mở nhật ký; mọi console.log và console.error của app cũng được ghi lại. */
export function moNhatKy({ thuMuc = path.join(MOI_TRUONG, 'nhat_ky'), gioi = 1e6, batConsole = true } = {}) {
  dongNhatKy(); mo = { d: thuMuc, gioi, goc: batConsole ? { log: console.log, error: console.error } : {} };
  for (const [k, goc] of Object.entries(mo.goc)) console[k] = (...x) => { ghi(k === 'error' ? 'LỖI' : 'TIN', ...x); try { goc.call(console, ...x); } catch { /* cửa sổ đen đã đóng */ } };
}
export function dongNhatKy() { if (mo) Object.assign(console, mo.goc); mo = null; }

/** Phần cuối của nhật ký, tối đa chừng ấy byte, từ cũ tới mới. */
export function docNhatKy(nhieu = 300e3) {
  if (!mo) return '';
  const khuc = []; let con = nhieu;
  for (let i = 0; i < SO && con > 0; i++) {
    let h; try { h = openSync(ten(i), 'r'); const n = fstatSync(h).size, b = Buffer.alloc(Math.min(n, con)); readSync(h, b, 0, b.length, n - b.length); khuc.unshift(b); con -= b.length; } catch { /* chưa có tệp này */ } finally { if (h !== undefined) closeSync(h); }
  }
  const b = Buffer.concat(khuc), a = b.length >= nhieu ? b.indexOf(10) + 1 : 0; return b.toString('utf8', a); // bỏ dòng đầu bị cắt
}

/** Ghi mốc đổi trạng thái của phim, chỉ có số liệu, không có lời kể hay tên phim. */
const truoc = new Map();
export function ghiViec(v) {
  if (!mo || truoc.get(v.id) === v.trang_thai) return; truoc.set(v.id, v.trang_thai);
  ghi('PHIM', `${v.id} ${v.trang_thai}, ${v.dai} giây, ${v.chat_luong}${v.may ? `, ${v.may}` : ''}${v.trang_thai === 'xong' && v.giay_lam ? `, vẽ ${v.giay_lam} giây` : ''}${v.trang_thai === 'loi' && v.loi ? `: ${v.loi.replace(/(Claude trả lời:).*/s, '$1 [đã ẩn]').replace(/\s*\n\s*/g, ' ').slice(0, 500)}` : ''}`);
}

/** Lỗi không ai bắt. App đã mở thì ghi lại rồi chạy tiếp để không mất phim đang vẽ; chưa mở được, hoặc lỗi dồn dập, thì thoát để tệp .bat báo. */
export function batLoiLa(daMo) {
  const luc = [];
  process.stdout.on('error', () => {}); process.stderr.on('error', () => {});
  process.on('uncaughtException', (e, nguon) => {
    const t = Date.now(); luc.push(t); while (luc[0] < t - 10e3) luc.shift();
    const thoat = !daMo() || luc.length > 20;
    console.error(thoat ? 'App gặp lỗi và phải dừng:' : `App vừa gặp một lỗi lạ, đã ghi lại và vẫn chạy tiếp (${nguon}):`, e);
    if (thoat) process.exit(1);
  });
}
