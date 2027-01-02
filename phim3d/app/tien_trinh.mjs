// Chạy tiến trình con: không bao giờ qua shell, đọc từng dòng, dừng được cả cây tiến trình.
import { spawn, execFile } from 'node:child_process';
import { readFileSync, renameSync } from 'node:fs';
import path from 'node:path';
import { StringDecoder } from 'node:string_decoder';
import { canhCon, envCoDau } from './canh_con.mjs';
import { gioThuc, henThuc } from './gio_thuc.mjs';

const WIN = process.platform === 'win32';
/** Công cụ của Windows gọi bằng đường dẫn đủ: không phụ thuộc PATH, không nhầm tệp trùng tên. */
export const heThong = (...t) => path.win32.join(process.env.SystemRoot || 'C:\\Windows', 'System32', ...t);

/** Đổi tên, chờ và thử lại khi Windows báo tệp đang bị giữ (trình diệt virus hay quét tệp vừa ghi xong). */
export async function doiTen(cu, moi, { lan = 12, doi = renameSync } = {}) {
  for (let i = 1; ; i++) {
    try { return doi(cu, moi); } catch (e) {
      if (i >= lan || !['EPERM', 'EACCES', 'EBUSY'].includes(e.code)) throw e;
      await new Promise((r) => setTimeout(r, Math.min(1000, 50 * i)));
    }
  }
}

/** Ảnh xem thử (xem_thu.mjs) do Claude gọi đang chạy trong thư mục phim này không: nó ghi số tiến trình của mình vào tệp. */
export const TEP_XEM = 'dang_xem_thu.txt';
export function dangXemThu(d) { try { const pid = Number(readFileSync(path.join(d, TEP_XEM), 'utf8')); process.kill(pid, 0); return pid > 0; } catch (e) { return e.code === 'EPERM'; } }

/** Trả về { xong: Promise<{ma, tinHieu, duoi}>, huy() }. duoi = những dòng cuối để giải thích lỗi. */
export function chay(lenh, thamSo, { cwd, env, vao, dong, hanGiay, tamDung, tinHieu } = {}) {
  let con, hen, ep, hetGio = false;
  const duoi = [];
  const xong = new Promise((xongViec) => {
    try {
      con = spawn(lenh, thamSo, { cwd, env: envCoDau(env), shell: false, windowsHide: true, detached: !WIN, stdio: ['pipe', 'pipe', 'pipe'] }); canhCon(con.pid);
    } catch (e) { return xongViec({ ma: -1, loi: e.message, duoi }); }
    const noi = (luong, ten) => {
      const giai = new StringDecoder('utf8');
      let con_lai = '';
      luong.on('data', (b) => {
        const ds = (con_lai + giai.write(b)).split(/\r\n|\n|\r/);
        con_lai = ds.pop();
        for (const d of ds) nhan(d, ten);
      });
      luong.on('end', () => { if (con_lai) nhan(con_lai, ten); });
    };
    const nhan = (d, ten) => {
      if (!d.trim()) return;
      duoi.push(d.slice(0, 600));
      if (duoi.length > 40) duoi.shift();
      try { dong?.(d, ten); } catch (e) { console.error('Lỗi đọc dòng:', e.message); }
    };
    noi(con.stdout, 'ra');
    noi(con.stderr, 'loi');
    con.on('error', (e) => { clearTimeout(hen); clearTimeout(ep); xongViec({ ma: -1, loi: e.message, duoi }); });
    con.on('close', (ma, tinHieu) => { clearTimeout(hen); clearTimeout(ep); xongViec({ ma, tinHieu, duoi, hetGio }); });
    con.stdin.on('error', () => {});
    con.stdin.end(vao ?? '');
    // tamDung(): những lúc này không tính vào hạn. Vẫn có trần gấp ba hạn để không bao giờ chờ mãi.
    if (hanGiay && tamDung) { let truoc = gioThuc(), tinh = 0, tat = 0; hen = setInterval(() => { const n = gioThuc(), d = n - truoc; truoc = n; tat += d; if (!tamDung()) tinh += d; if (tinh >= hanGiay * 1000 || tat >= hanGiay * 3000) { clearInterval(hen); hetGio = true; huy(); } }, Math.min(1000, hanGiay * 100)); } else if (hanGiay) hen = henThuc(() => { hetGio = true; huy(); }, hanGiay * 1000);
  });
  function huy() {
    if (!con?.pid || con.exitCode !== null || con.signalCode !== null) return;
    if (WIN) return void execFile(heThong('taskkill.exe'), ['/pid', String(con.pid), '/T', '/F'], { windowsHide: true }, () => {});
    const gui = (s) => { try { process.kill(-con.pid, s); } catch { try { con.kill(s); } catch { /* đã thoát */ } } };
    gui('SIGTERM');
    ep = setTimeout(() => gui('SIGKILL'), 3000);
  }
  if (tinHieu) {
    if (tinHieu.aborted) huy();
    else { tinHieu.addEventListener('abort', huy, { once: true }); xong.then(() => tinHieu.removeEventListener('abort', huy)); }
  }
  return { xong, huy, pid: con?.pid };
}

/** Chạy lệnh ngắn, gom kết quả. */
export async function hoi(lenh, thamSo, tuyChon = {}) {
  const ra = [];
  const kq = await chay(lenh, thamSo, { hanGiay: 20, ...tuyChon, dong: (d) => ra.push(d) }).xong;
  return { ...kq, ra: ra.join('\n') };
}
