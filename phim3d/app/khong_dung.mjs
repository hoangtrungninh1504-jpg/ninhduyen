// Chép, xóa, chờ xuống đĩa mà không làm đứng máy chủ: máy chủ này còn trả lời mọi trang và đưa từng khung hình cho ffmpeg.
import { constants } from 'node:fs';
import { copyFile, link, open, rm } from 'node:fs/promises';

const BAN = ['EPERM', 'EACCES', 'EBUSY'], ngu = (ms) => new Promise((r) => setTimeout(r, ms));

/** Vòng lặp dài gọi `await nghi()` ở mỗi lượt: chạy liền quá ms thì nhường cho việc khác rồi mới chạy tiếp. */
export function nhipNghi(ms = 12) { let t = performance.now(); return () => (performance.now() - t < ms ? undefined : new Promise((r) => setImmediate(() => { t = performance.now(); r(); }))); }

/** Chép một tệp; Windows đang giữ tệp (trình diệt virus quét) thì chờ rồi thử lại. */
export async function chepTep(tu, den, { lan = 6 } = {}) {
  for (let i = 1; ; i++) try { return await copyFile(tu, den, constants.COPYFILE_FICLONE); } catch (e) { if (i >= lan || !BAN.includes(e.code)) throw e; await ngu(50 * i); }
}
/** Hai tên cho cùng một tệp, khỏi tốn chỗ; ổ không cho thì chép. */
export async function noiTep(tu, den) { await rm(den, { force: true }); try { await link(tu, den); } catch { await chepTep(tu, den); } }

/** Xóa cả thư mục hay một tệp; Windows báo đang bận thì tự thử lại. */
export const xoaDan = (f, { maxRetries = 5, retryDelay = 200 } = {}) => rm(f, { recursive: true, force: true, maxRetries, retryDelay });

/** Như chac() của ben_vung.mjs: chờ tệp nằm hẳn trên đĩa. Phim nặng trên ổ chậm có khi mất cả chục giây. */
export async function chacDan(...ds) {
  for (const f of ds) { let h; try { h = await open(f, 'r+'); } catch { continue; } try { await h.sync(); } catch (e) { if (['ENOSPC', 'EIO'].includes(e.code)) throw e; } finally { await h.close(); } }
}
