import { run } from './run.js';
// npm run bao-cao -- "từ khóa 1, từ khóa 2" VN 5000000
const [kw, country = 'VN', minPrice = '0'] = process.argv.slice(2);
if (!kw) { console.error('Cách dùng: npm run bao-cao -- "từ khóa 1, từ khóa 2" VN [giá tối thiểu]'); process.exit(1); }
const { id, report } = await run({ keywords: kw.split(',').map((s) => s.trim()).filter(Boolean), country, minPrice: Number(minPrice) || 0 });
console.log(`${report.ads.length} quảng cáo đúng sản phẩm từ ${report.pages.length} page. Báo cáo: data/${id}.html`);
