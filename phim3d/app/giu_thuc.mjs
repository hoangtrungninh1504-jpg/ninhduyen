// Windows: không để máy tự ngủ khi đang làm phim. Một tiến trình Python nhỏ giữ máy thức, app tắt kiểu gì nó cũng tự thôi.
import { spawn } from 'node:child_process';
import path from 'node:path';
import { APP, envDung, pythonMoiTruong } from './moi_truong.mjs';

/** Chạy viec() và giữ máy thức trong lúc đó. Không giữ được thì vẫn làm phim bình thường. */
export async function giuThuc(viec, { nen = process.platform, python = pythonMoiTruong() } = {}) {
  let con = null; giuThuc.pid = null;
  if (nen === 'win32') try {
    con = spawn(python, [path.join(APP, 'giu_thuc.py')], { env: envDung(), windowsHide: true, stdio: ['pipe', 'ignore', 'ignore'] });
    con.on('error', () => {}); con.stdin.on('error', () => {}); giuThuc.pid = con.pid ?? null;
  } catch { con = null; }
  try { return await viec(); } finally { con?.stdin.end(); } // đóng ống là nó thoát
}
