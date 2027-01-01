// App chết kiểu nào (đóng cửa sổ, Task Manager, kill -9) thì claude, python, ffmpeg, trình duyệt vẽ do app mở cũng dừng, không chạy ngầm tốn lượt Claude.
// Windows: canh_con.py gom vào một nhóm, Windows tự dừng cả nhóm. Linux: mỗi tiến trình mang một dấu riêng của thư mục app trong biến môi trường, dừng theo dấu.
// Chương trình người dùng tự mở, kể cả claude, không ở trong nhóm và không có dấu nên không bao giờ bị đụng tới.
import { spawn } from 'node:child_process';
import { createHash, randomBytes } from 'node:crypto';
import { mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const APP = path.dirname(fileURLToPath(import.meta.url)), HE = process.platform;
export const BIEN = 'NTV_DAU_APP';
const S = { bat: false, dau: null, python: null, con: null, hong: 0 };
const ngu = (ms) => new Promise((r) => { setTimeout(r, ms); });

/** Tiến trình đang chạy mang đúng dấu này. Chỉ Linux. */
export function timTheoDau(dau) {
  if (HE !== 'linux' || !/^[a-f0-9]{32}$/.test(dau ?? '')) return [];
  const can = `${BIEN}=${dau}`;
  return readdirSync('/proc').filter((p) => /^\d+$/.test(p) && Number(p) !== process.pid).filter((p) => { try { return readFileSync(`/proc/${p}/environ`, 'latin1').split('\0').includes(can) && !/^State:\s+Z/m.test(readFileSync(`/proc/${p}/status`, 'utf8')); } catch { return false; } }).map(Number);
}
/** Xin dừng trước, sau 2 giây còn thì dừng hẳn. Tìm lại nhiều lần vì tiến trình sắp chết có thể vừa mở thêm con. Trả về số tiến trình đã gặp. */
export async function dungTheoDau(dau) {
  const gap = new Set();
  for (let i = 0; i < 60; i++) {
    const ds = timTheoDau(dau); if (!ds.length) break;
    for (const p of ds) { const moi = !gap.has(p); gap.add(p); if (moi || i >= 20) try { process.kill(p, i >= 20 ? 'SIGKILL' : 'SIGTERM'); } catch { /* vừa thoát */ } }
    await ngu(100);
  }
  return gap.size;
}

/** Gọi một lần khi app mở. Dọn tiến trình sót của chính thư mục app này rồi mới bật canh. python(): đường dẫn Python, chỉ Windows cần. */
export async function batCanh({ thuMuc, python }) {
  let sot = 0;
  if (HE === 'linux') {
    const f = path.join(thuMuc, 'dau_app.txt'); let so = ''; try { so = readFileSync(f, 'utf8').trim(); } catch { /* lần đầu */ }
    if (!/^[a-f0-9]{32}$/.test(so)) { so = randomBytes(16).toString('hex'); try { mkdirSync(thuMuc, { recursive: true }); writeFileSync(f, so); } catch (e) { console.error('Chưa ghi được dau_app.txt:', e.message); } }
    S.dau = createHash('sha256').update(`${so}|${path.resolve(thuMuc)}`).digest('hex').slice(0, 32); // kèm đường dẫn: chép cả thư mục app sang chỗ khác thì hai bản không dọn nhầm của nhau
    sot = await dungTheoDau(S.dau);
  }
  Object.assign(S, { bat: HE === 'linux' || HE === 'win32', python }); moCanh(); return sot;
}
function moCanh() {
  if (!S.bat || S.con || S.hong >= 5) return;
  const py = HE === 'win32' ? S.python?.() : null; if (HE === 'win32' && !py) return; // bản nhẹ chưa cài Python: lần sau thử lại
  let c; try { c = spawn(...(py ? [py, [path.join(APP, 'canh_con.py'), String(process.pid)]] : [process.execPath, [path.join(APP, 'canh_con_linux.mjs'), S.dau]]), { cwd: APP, env: { ...process.env, PYTHONDONTWRITEBYTECODE: '1' }, windowsHide: true, detached: HE === 'linux', stdio: ['pipe', 'pipe', 'ignore'] }); } catch { S.hong++; return; }
  S.con = c; const thoi = () => { if (S.con === c) { S.con = null; S.hong++; } };
  c.on('error', thoi).on('exit', thoi); c.stdin.on('error', () => {}); c.stdout.on('data', (b) => { if (/KHONG_GOM/.test(b)) console.error('Chưa canh được một tiến trình con:', String(b).trim()); });
  c.unref(); c.stdin.unref?.(); c.stdout.unref?.(); // không giữ app lại khi app muốn thoát
}
/** Môi trường cho tiến trình con, có kèm dấu. */
export const envCoDau = (env) => (S.dau ? { ...(env ?? process.env), [BIEN]: S.dau } : env);
/** Gọi ngay sau khi mở một tiến trình con. */
export function canhCon(pid) { if (!S.bat || !pid) return; moCanh(); if (HE === 'win32') S.con?.stdin.write(`${pid}\n`); }
