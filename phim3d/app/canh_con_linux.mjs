// Linux: chờ app đóng ống (app tắt kiểu gì ống cũng đóng) rồi dừng mọi tiến trình mang dấu của app.
import { dungTheoDau } from './canh_con.mjs';

for (const s of ['SIGINT', 'SIGTERM', 'SIGHUP']) process.on(s, () => {}); // đóng cửa sổ dòng lệnh thì vẫn phải ở lại dọn cho xong
process.stdin.on('error', () => {}); process.stdin.resume(); await new Promise((r) => process.stdin.once('close', r));
await dungTheoDau(process.argv[2]);
