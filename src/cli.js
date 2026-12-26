import { run } from './run.js';
// npm run bao-cao -- "từ khóa 1, từ khóa 2" VN 5000000 20
const [kw, country = 'VN', minPrice = '0', minutes = '20'] = process.argv.slice(2);
if (!kw || !Number.isFinite(Number(minutes))) {
  console.error('Cách dùng: npm run bao-cao -- "từ khóa 1, từ khóa 2" VN [giá tối thiểu] [số phút, 0 = chỉ dựng lại báo cáo]');
  process.exit(1);
}
const signal = { stop: false };
process.on('SIGINT', () => {
  if (signal.stop) process.exit(130);
  signal.stop = true;
  console.log('Đang dừng và tạo báo cáo từ phần đã lấy. Bấm Ctrl+C lần nữa để thoát ngay.');
});
const { id, report } = await run({
  keywords: kw.split(',').map((s) => s.trim()).filter(Boolean), country: country.toUpperCase(),
  minPrice: Number(minPrice) || 0, minutes: Number(minutes), signal,
});
console.log(`${report.ads.length} quảng cáo đúng sản phẩm từ ${report.pages.length} page. Báo cáo: data/${id}.html`);
