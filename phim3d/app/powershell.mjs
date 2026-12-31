// Vài việc chỉ Windows làm được (tạo lối tắt, hộp chọn thư mục) nhờ PowerShell có sẵn. Đường dẫn đi qua biến môi trường,
// không ghép vào lệnh; không mã hóa lệnh, không đổi quy tắc chạy tập lệnh, không cần quyền quản trị.
import { hoi, heThong } from './tien_trinh.mjs';

export async function powershell(lenh, bien = {}, { hanGiay = 60 } = {}) {
  const env = { ...process.env, ...bien }; for (const k of Object.keys(env)) if (/^PSModulePath$/i.test(k)) delete env[k]; // của PowerShell 7 thì bản có sẵn không dùng được
  const r = await hoi(heThong('WindowsPowerShell', 'v1.0', 'powershell.exe'), ['-NoProfile', '-NonInteractive', '-Command', `$ErrorActionPreference = 'Stop'\n[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding $false\n${lenh}`], { env, hanGiay });
  if (r.ma !== 0) throw new Error(r.loi ?? (r.duoi.slice(0, 4).join(' ') || `PowerShell thoát mã ${r.ma}`));
  return r.ra.trim();
}
