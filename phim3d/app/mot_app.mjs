// Bảo đảm mỗi thư mục chỉ có một app chạy, kể cả khi người dùng bấm mở hai lần liền.
import { readFileSync, rmSync, writeFileSync, mkdirSync } from 'node:fs';
import path from 'node:path';
import { MOI_TRUONG } from './moi_truong.mjs';

const TEP = path.join(MOI_TRUONG, 'dang_mo.json'); // app đang mở: { pid, cong, nap }; app đóng êm thì tệp này được xóa
const conSong = (pid) => { try { process.kill(pid, 0); return true; } catch (e) { return e.code === 'EPERM'; } };

/** { cong, song, nap } của app mở gần nhất chưa đóng êm, nap khi nó còn đang đọc kho phim; null khi không có. */
export function docDangMo() {
  try { const { pid, cong, nap } = JSON.parse(readFileSync(TEP, 'utf8')); return Number.isInteger(pid) && pid > 1 && Number.isInteger(cong) && cong > 0 && cong < 65536 ? { cong, song: pid !== process.pid && conSong(pid), nap: nap === true } : null; } catch { return null; }
}

/** Giữ cổng ngay từ lúc dò được. Trong khi app còn đọc kho phim, chỉ trả lời "tôi đang mở" và bắt các yêu cầu khác chờ.
 *  tra: { đường dẫn: (q, s) => trả lời }. duoc(q): cùng phép thử Host và Origin với máy chủ thật, không qua thì từ chối ngay.
 *  Trả về hàm thả, gọi sau khi máy chủ thật đã gắn vào cùng cổng này. */
export function giuCho(may, { tra, duoc, tuChoi }) {
  const cho = [];
  const som = (q, s) => { if (!duoc(q)) return tuChoi(s); const u = q.url.split('?')[0]; if (['GET', 'HEAD'].includes(q.method) && Object.hasOwn(tra, u)) tra[u](q, s); else cho.push([q, s]); };
  may.on('request', som);
  return () => { may.off('request', som); for (const x of cho.splice(0)) may.emit('request', ...x); };
}

const ghiTep = (x) => { try { mkdirSync(MOI_TRUONG, { recursive: true }); writeFileSync(TEP, JSON.stringify({ pid: process.pid, ...x })); } catch (e) { console.error('Chưa ghi được dang_mo.json:', e.message); } };
/** Đọc kho xong: từ giờ app phải trả lời nhanh, lần mở sau không cần chờ lâu như lúc đang đọc. */
export const ghiDaNap = (cong) => ghiTep({ cong });

/** Ghi lại app này đang mở ở cổng nào; đóng êm thì xóa. Trả về true khi lần trước app bị tắt ngang. */
export function ghiDangMo(cong) {
  const cu = docDangMo(); ghiTep({ cong, nap: true });
  process.on('exit', () => { try { if (JSON.parse(readFileSync(TEP, 'utf8')).pid === process.pid) rmSync(TEP, { force: true }); } catch { /* đã mất */ } });
  return cu !== null && !cu.song;
}
