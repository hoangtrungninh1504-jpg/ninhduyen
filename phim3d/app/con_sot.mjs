// Nhớ tiến trình vẽ đang chạy để lần mở sau dừng nốt nếu app bị tắt ngang.
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { DU_AN, MOI_TRUONG } from './moi_truong.mjs';
import { heThong, hoi } from './tien_trinh.mjs';

const TEP = path.join(MOI_TRUONG, 'dang_ve.json'), WIN = process.platform === 'win32'; // { ds: [{ pid, ma, lenh, luc }] }
const doc = () => { try { const d = JSON.parse(readFileSync(TEP, 'utf8')).ds; return Array.isArray(d) ? d : []; } catch { return []; } };
const ghi = (ds) => { try { mkdirSync(MOI_TRUONG, { recursive: true }); writeFileSync(TEP, JSON.stringify({ ds })); } catch (e) { console.error('Chưa ghi được dang_ve.json:', e.message); } };

/** Gọi khi vừa mở một tiến trình; chỉ nhớ chay_canh.py. Trả về hàm quên, gọi khi tiến trình đã thoát. */
export function nhoVe(pid, thamSo = []) {
  if (!pid || path.basename(String(thamSo[0])) !== 'chay_canh.py') return () => {};
  ghi([...doc(), { pid, ma: path.relative(DU_AN, path.dirname(thamSo[2])).split(path.sep).join('/'), lenh: thamSo.slice(0, 3), luc: Date.now() }]);
  return () => ghi(doc().filter((x) => x?.pid !== pid));
}

/** Dòng lệnh của một tiến trình đang chạy, rỗng khi đã thoát hoặc không xem được. */
async function dongLenh(pid) {
  if (process.platform === 'linux') try { return readFileSync(`/proc/${pid}/cmdline`, 'utf8').replace(/\0/g, ' '); } catch { return ''; }
  const [l, ts] = WIN ? [heThong('WindowsPowerShell', 'v1.0', 'powershell.exe'), ['-NoProfile', '-NonInteractive', '-Command', `[Console]::OutputEncoding=[Text.Encoding]::UTF8; (Get-CimInstance Win32_Process -Filter 'ProcessId=${pid}').CommandLine`]] : ['ps', ['-o', 'command=', '-p', String(pid)]];
  const r = await hoi(l, ts, { hanGiay: 20 }); return r.ma === 0 ? r.ra : '';
}
/** So cả đường dẫn đủ: bản app chép sang chỗ khác có cùng mã phim nhưng không phải của app này. */
const dungLenh = (s, ma) => { const [a, b] = [s, path.join(DU_AN, ma, 'canh.py')].map((x) => (WIN ? x.toLowerCase() : x)); return /[\\/ "]chay_canh\.py["\s]/.test(a) && a.includes(b); };
const song = (pid) => { try { process.kill(pid, 0); return true; } catch (e) { return e.code === 'EPERM'; } };

/** Chỉ dừng khi pid còn sống và dòng lệnh đúng là chay_canh.py của đúng phim đó: số pid có thể đã sang chương trình khác. */
export async function dungConSot() {
  const ds = doc(); if (!ds.length) return;
  await Promise.all(ds.map(async (x) => {
    const pid = x?.pid, ma = x?.ma; if (!Number.isInteger(pid) || pid <= 1 || pid === process.pid || !/^[a-z0-9_]{6,40}(\/chuong_\d{4})?$/.test(ma) || !song(pid) || !dungLenh(await dongLenh(pid), ma)) return;
    if (WIN) await hoi(heThong('taskkill.exe'), ['/pid', String(pid), '/T', '/F']);
    else try { process.kill(-pid, 'SIGKILL'); } catch { try { process.kill(pid, 'SIGKILL'); } catch { /* vừa thoát */ } }
    for (let i = 0; i < 50 && song(pid) && (WIN || dungLenh(await dongLenh(pid), ma)); i++) await new Promise((r) => setTimeout(r, 60)); // tắt hẳn rồi mới cho vẽ tiếp vào cùng thư mục
    console.error(`Đã dừng tiến trình vẽ còn sót của phim ${ma}.`);
  }));
  ghi([]);
}
