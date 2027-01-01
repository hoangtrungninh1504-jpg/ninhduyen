// Chỗ trống trên ổ đĩa: đo trước việc nặng, và dọn khung hình của phim đã hủy.
import fs, { existsSync, readdirSync, rmSync, rmdirSync, statSync } from 'node:fs';
import path from 'node:path';
import { SaiYeuCau } from './kho.mjs';
import { taoNhuong } from './nap_dan.mjs';

/** GB còn trống ở ổ chứa d; null khi máy không cho đo (Node cũ, ổ mạng lạ) và khi đó không chặn. */
export function trongGB(d) {
  if (process.env.NTV_THU_TRONG_GB) return Number(process.env.NTV_THU_TRONG_GB); // chỉ để thử
  try {
    let t = path.resolve(d); while (!existsSync(t) && path.dirname(t) !== t) t = path.dirname(t);
    const s = fs.statfsSync(t); return s.blocks > 0 ? (s.bavail * s.bsize) / 2 ** 30 : null;
  } catch { return null; }
}

/** Ném lỗi dễ hiểu khi một trong các thư mục nằm trên ổ còn dưới can GB. */
export function canTrong(can, thuMuc, viec, sau) {
  for (const d of [thuMuc].flat()) {
    const co = trongGB(d); if (co === null || co >= can) continue;
    const o = /^[a-z]:/i.exec(path.resolve(d))?.[0].toUpperCase();
    throw Object.assign(new SaiYeuCau(`Ổ đĩa${o ? ` ${o}` : ''} chỉ còn ${(Math.floor(co * 10) / 10).toFixed(1).replace('.', ',')} GB trống, cần ít nhất ${String(can).replace(".", ",")} GB để ${viec}. Dọn bớt chỗ (Thùng rác, thư mục Tải xuống, phim không cần nữa) rồi ${sau}.`), { hetDia: true });
  }
}

/** Mở app thì bỏ khung PNG của phim người dùng đã hủy quá một ngày. Chỉ xóa đúng tệp khung app tạo ra; bấm Làm lại vẫn được, chỉ phải vẽ từ đầu.
 *  Chạy dần ở phía sau: giữa chừng người dùng bấm Làm lại hay xóa phim thì thôi ngay phim đó. */
export async function donKhungHuy(hang, quaMs = 24 * 3600e3) {
  let so = 0; const nhuong = taoNhuong();
  for (const v of [...hang.ds.values()]) {
    const con = () => v.trang_thai === 'huy' && hang.ds.get(v.id) === v; if (!con()) continue;
    let ds = [v.id]; try { ds.push(...readdirSync(hang.d(v.id)).filter((t) => /^chuong_\d{4}$/.test(t)).map((t) => `${v.id}c${t.slice(-4)}`)); } catch { /* thư mục đã mất */ }
    for (const id of ds) { const kho = hang.d(id, 'phim'); try {
      if (!con()) break; if (!existsSync(kho) || Date.now() - Math.max(statSync(kho).mtimeMs, statSync(hang.d(id, 'viec.json')).mtimeMs) < quaMs) continue;
      rmSync(hang.d(id, 'khung.txt'), { force: true });
      const dan = path.join(kho, 'dan'), bo = async (d, mau) => { for (const f of readdirSync(d)) if (mau.test(f)) { rmSync(path.join(d, f), { force: true }); if (d === kho && /^f_\d{4}\.png$/.test(f)) so++; await nhuong(); if (!con()) return false; } if (!readdirSync(d).length) rmdirSync(d); return true; };
      if (existsSync(dan) && !await bo(dan, /^f_\d{4}\.png(\.tam)?$/)) break; // bản chép các khung đã dán chữ
      if (!await bo(kho, /^(f_\d{4}|duoi_\d+_\d{3}|tam_nguon|tam_ve)\.png(\.tam)?$|^doan_\d+\.json(\.tam)?$/)) break;
    } catch (e) { console.error(`Chưa dọn được khung của phim ${id}:`, e.message); } await nhuong(); }
  }
  if (so) console.log(`Đã dọn ${so} khung hình của phim đã hủy.`);
}
