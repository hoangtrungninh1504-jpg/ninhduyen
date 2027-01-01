// Cho một tiến trình đứng hẳn rồi chạy tiếp, để thử lúc app bị treo. Windows không có SIGSTOP nên gọi thẳng hàm của hệ điều hành qua Python.
import { execFileSync } from 'node:child_process';
import { symlinkSync } from 'node:fs';

const WIN = process.platform === 'win32', PY = process.env.NTV_PY_THAT || process.env.NTV_PYTHON || 'python';
const MA = `import ctypes,sys
k=ctypes.WinDLL('kernel32',use_last_error=True); n=ctypes.WinDLL('ntdll'); k.OpenProcess.restype=ctypes.c_void_p
h=k.OpenProcess(0x0800,False,int(sys.argv[2])); assert h,ctypes.get_last_error()
r=getattr(n,sys.argv[1])(ctypes.c_void_p(h)); assert r==0,hex(r&0xffffffff)`;
const goi = (c, ham, hieu) => { if (WIN) execFileSync(PY, ['-c', MA, ham, String(c.pid)], { stdio: ['ignore', 'ignore', 'inherit'], timeout: 30e3 }); else if (!c.kill(hieu)) throw new Error(`Không gửi được ${hieu}`); };
export const dungHinh = (c) => goi(c, 'NtSuspendProcess', 'SIGSTOP'), chayTiep = (c) => goi(c, 'NtResumeProcess', 'SIGCONT');

/** Tạo lối tắt tới tệp. Windows đòi quyền riêng: máy kiểm có quyền nên phải tạo được, máy cá nhân thiếu quyền thì trả về false. */
export function loiTat(dich, tep) { try { symlinkSync(dich, tep, 'file'); return true; } catch (e) { if (WIN && e.code === 'EPERM' && !process.env.CI) return false; throw e; } }
