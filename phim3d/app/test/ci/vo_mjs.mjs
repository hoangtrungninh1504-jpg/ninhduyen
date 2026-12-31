// Nạp trước khi thử trên Windows: Windows không chạy thẳng tệp .mjs (trình render giả) nên cho đi qua node.
// Chỉ dùng cho bài thử; app thật luôn gọi python.exe.
import cp from 'node:child_process';
import { syncBuiltinESMExports } from 'node:module';

if (process.platform === 'win32' || process.env.NTV_THU_VO) {
  const goc = cp.spawn;
  cp.spawn = (lenh, ts = [], tc) => /\.mjs$/i.test(lenh) ? goc(process.execPath, [lenh, ...ts], tc) : goc(lenh, ts, tc);
  syncBuiltinESMExports();
}
